#!/usr/bin/env python3
"""Giả lập TRỌN VÒNG G0→G10 như MỘT ĐỀ TÀI THẬT, xuyên suốt và thống nhất — cho cả 8 thiết kế.

VÌ SAO CÓ (bác sĩ 15/11/2026)
------------------------------
«Việc giả lập phải được thực hiện như một đề tài thật xuyên suốt thống nhất từ đó mới đánh giá và hoàn thiện được hệ
thống.» Canary tháng (`gia_lap_dinh_ky.py`) chỉ đi tới G5 (chờ ký SAP). Diễn tập RCT lần 2–3 (14–15/11) đi G2→G7 nhưng
điền MỌI ô [CẦN] bằng một nhãn chung — cách đó che mất đúng loại lỗi cần tìm: cổng sau HỎI LẠI điều cổng trước đã chốt,
hỏi CÙNG một thông tin nhiều lần, hay đòi phần KHÔNG ÁP DỤNG cho thiết kế.

LÀM GÌ
------
Mỗi thiết kế là MỘT hồ sơ đề tài (`gia_lap_kich_ban_them` + `gia_lap_dinh_ky.KICH_BAN`): nội dung G0/G1/G3, bộ biến, ma
trận mục tiêu → biến, câu trả lời của từng vai ở G2/G4/G5… Mọi vai mô phỏng (PI, IRB, thống kê viên, quản lý dữ liệu,
phản biện độc lập) CHỈ điền từ hồ sơ đó.

1. Phần A (G0→G4): chạy canary `GiaLap` trên bản sao tạm — PI điền nội dung + xác nhận dấu vân tay G0/G1/G3.
2. Phần B (G2, G4, G5, G6, G6.5, G7) và Phần C (G8, G9, G10): chạy công cụ THẬT của hệ trên cùng thư mục đề tài tạm; mỗi
   tài liệu người phải hoàn thiện được QUÉT ô [CẦN]/[TO BE COMPLETED] và phân loại TRƯỚC khi điền:
     hoi_lai_da_chot · ô hỏi điều cổng trước đã chốt (giá trị lấy được từ gate_params/checkpoint) ⇒ KHIẾM KHUYẾT MÁY;
     hoi_lap         · cùng nhãn đã hỏi ở chỗ khác của cùng cổng ⇒ KHIẾM KHUYẾT MÁY (hỏi một lần, dùng nhiều nơi);
     khong_ap_dung   · phần không thuộc thiết kế/đề tài (mẫu sinh học cho đề tài hồ sơ, «Mục tiêu 2» khi chỉ có 1…);
     moi_dung_vai    · thông tin MỚI đúng vai người điền (số IRB, phần mềm, tác giả…) — đúng thiết kế;
     chua_co_ho_so   · hồ sơ chưa có câu trả lời (bổ sung hồ sơ, không phải lỗi máy).
   Điền xong mới chấm cổng; cổng cứng ký bằng KHOÁ GIẢ của pytest.
3. Sau MỖI cổng đo trục nhất quán xuyên cổng (`nhat_quan_xuyen_cong.doi_chieu`) — lệch xuất hiện ở cổng nào ghi ở
cổng đó.

RANH GIỚI
---------
- Chỉ chạy dưới pytest (khoá giả của conftest, `EBM_GATE_KEY_PATH` ngoài `~/.ebm-secrets`); ngoài pytest ⇒ từ chối ký,
  chuỗi dừng ở cổng cứng đầu tiên và báo «không đo được». Không đọc/sửa `exports/` thật, `~/.ebm-secrets`, `.env`.
- Đề tài tạm mang tiền tố `ZZCANARY-` trong thư mục tạm; đánh dấu `synthetic_test` trong bản sao. Dữ liệu là MÔ PHỎNG.
- Chỉ ĐO và BÁO: không sửa mã hệ thống.

Dùng: `GIA_LAP_TRON_VONG=1 python -B -m pytest -q -s tests/test_gia_lap_tron_vong_20261115.py [-k cohort]`.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import calendar
import csv
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import statistics
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import gia_lap_dinh_ky as GL  # noqa: E402
from bieu_do_chung import DAU_CHU_DE  # noqa: E402

NHAN_MO_PHONG = "DỮ LIỆU MÔ PHỎNG — không dùng lâm sàng (giả lập trọn vòng)"
NHOM_KHOA = ("IRB", "STATISTICIAN", "PI", "DATA_MANAGER", "INDEPENDENT_PEER_REVIEWER", "METHODOLOGIST",
             "DATA_GOVERNANCE", "PI_PROJECT_OWNER")
O_RE = re.compile(r"\[(?:CẦN|CẦN|TO BE COMPLETED)[^\]\n]*\]")
LOAI_O = ("hoi_lai_da_chot", "hoi_lap", "khong_ap_dung", "moi_dung_vai", "chua_co_ho_so", "dien_sai_kieu")
#: 23/11/2026: «dien_sai_kieu» — câu trả lời của hồ sơ sai KIỂU với điều ô hỏi (ô hỏi người/vai trò mà giá trị là một mã
#: số đơn lẻ — ô «ai thực hiện can thiệp» của RCT từng bị điền «6» vì quy tắc khớp đuôi nhãn bị cắt) ⇒ lỗi máy
LOAI_O_LOI_MAY = ("hoi_lai_da_chot", "hoi_lap", "dien_sai_kieu")


# 23/11/2026: hai phép phân loại kiểu ô của agent G7 (`hoi_nguoi_vai_tro`, `la_ma_so_don_le`) chuyển sang chốt chung
# «điền sai kiểu» (tools/quet_dien_sai_kieu.py) — MỘT bản cho bộ giả lập lẫn chốt quét văn bản đầu ra
from quet_dien_sai_kieu import hoi_chu, hoi_nguoi_vai_tro, la_ma_so_don_le  # noqa: E402,F401

#: Bảng trích xuất cấp nghiên cứu của tổng quan (G5-T2) — PHẢI trùng `hoi_dong_cong.TEP_TRICH_XUAT_SR` (test khoá).
TEP_TRICH_XUAT_SR = "06_phan_tich_R/study_level_extraction.csv"


# ══════════════════════════════════════════════════════════════════════════════════════════════ tiện ích
def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or ""))


def bo_dau(s: Any) -> str:
    t = unicodedata.normalize("NFD", _nfc(s).replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip().lower()


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _ghi_json(p: Path, obj: Any) -> None:
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def _phan_so_gan(x: float) -> str:
    """Phân số quen dùng gần `x` nhất, viết bằng chữ — lời văn «giảm khoảng …» phải theo số thật của lượt chạy."""
    ds = ((0.1, "một phần mười"), (0.2, "một phần năm"), (0.25, "một phần tư"), (1 / 3, "một phần ba"),
          (0.4, "hai phần năm"), (0.5, "một nửa"), (0.6, "ba phần năm"), (2 / 3, "hai phần ba"), (0.75, "ba phần tư"))
    return min(ds, key=lambda d: abs(d[0] - x))[1]


def _text(v: Any) -> str:
    if isinstance(v, (list, tuple)):
        return "; ".join(_text(x) for x in v if _text(x))
    if isinstance(v, Mapping):
        return "; ".join(f"{k}: {_text(x)}" for k, x in v.items() if _text(x))
    return re.sub(r"\s*\(GIẢ LẬP CANARY[^)]*\)", "", _nfc(v)).strip()


def hang_quan_the(tep: Path, loc: Any, out_dir: Path, study: str) -> List[Dict[str, str]]:
    """Hàng của tệp dữ liệu khoá thuộc quần thể phân tích `loc`, lọc bằng đúng hàm mà G6 dùng; không khai lọc ⇒ mọi
    hàng. Cột lọc là biến phái sinh (tệp khoá không có) ⇒ tính bằng công thức đã duyệt rồi thêm vào từng hàng.

    27/12/2026: hàm này từng chỉ hiểu «cột == giá trị»; gặp «du_tieu_chuan == 1 and gioi == 1» nó trả mọi hàng, nên số
    nam, số nữ rút lui của bốn bài mẫu là số chia đôi chứ không phải số đếm."""
    with tep.open(encoding="utf-8", newline="") as f:
        hang = [{k: str(v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    if not str(loc or "").strip() or not hang:
        return hang
    import bien_phai_sinh as BPS  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    can = BPS.cot_cua_cay(BPS.phan_tich(str(loc)))
    df, _ = BPS.ap_dung_cho_phan_tich(pd.read_csv(tep), Path(out_dir), study, can)
    for cot in (c for c in can if c not in hang[0]):
        for r, v in zip(hang, df[cot]):
            r[cot] = "" if v != v else f"{v:g}"
    giu, _ = BPS.loc_python(df, Path(out_dir), study, str(loc))
    return [r for r, co in zip(hang, giu) if co]


def hang_du_bien(hang: List[Dict[str, str]], ts: Mapping[str, Any]) -> List[Dict[str, str]]:
    """Các hàng có đủ mọi cột mà tham số phân tích `ts` nhắc tới (phân tích ca đầy đủ)."""
    cot = {x for v in ts.values() for x in (v if isinstance(v, list) else [v])
           if isinstance(x, str) and x in (hang[0] if hang else {})}
    return [r for r in hang if all(r[c] for c in cot)]


def moi_truong_ky() -> Dict[str, str]:
    """Môi trường tiến trình con của PHẦN B/C: như canary (UTF-8, nguồn giả lập) NHƯNG GIỮ `PYTEST_CURRENT_TEST` và
    `EBM_GATE_KEY_PATH`. `GL.moi_truong` bỏ mọi biến PYTEST_* (canary chạy như phiên thường) — dùng nguyên nó thì
    `approve_gate` trong tiến trình con không biết đang kiểm thử và rơi về khoá THẬT ở ~/.ebm-secrets."""
    env = GL.moi_truong(False)
    for k in ("PYTEST_CURRENT_TEST", "EBM_GATE_KEY_PATH"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def duoi_pytest_khoa_gia() -> bool:
    """Chỉ ký khi đang trong pytest VÀ khoá trỏ ra ngoài thư mục bí mật thật."""
    k = os.environ.get("EBM_GATE_KEY_PATH", "")
    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and bool(k) and "ebm-secrets" not in k


# ══════════════════════════════════════════════════════════════════════════════════════════════ phân loại ô
def nhan_cua_o(dong: str, vi_tri: int) -> str:
    """Nhãn đứng TRƯỚC ô trên cùng dòng (bỏ ký hiệu markdown/bảng), hoặc nội dung trong ô khi trước ô trống."""
    truoc = re.sub(r"[*_`>#|☐☑]+", " ", dong[:vi_tri])
    truoc = re.sub(r"^\s*(?:[-•]|\d+[.)]|[a-z][.)])\s*", "", truoc).strip(" :–—-\t")
    nhan = truoc.split(":")[-1].strip() if ":" in truoc else truoc
    return nhan[-80:] or re.sub(r"[\[\]]", "", O_RE.search(dong[vi_tri:]).group(0))[:80]  # type: ignore[union-attr]


def _gp(meta: Mapping[str, Any], cong: str) -> Dict[str, Any]:
    return dict(((meta.get("gate_params") or {}).get(cong) or {}))


def gia_tri_da_chot(meta: Mapping[str, Any], cps: Mapping[str, Mapping[str, Any]]) -> List[Tuple[re.Pattern, str, str]]:
    """Bảng (mẫu nhãn, giá trị đã chốt, tên trường) — chỉ trường CÓ giá trị. Mẫu so trên nhãn đã bỏ dấu."""
    g0, g1, g3 = _gp(meta, "G0"), _gp(meta, "G1"), _gp(meta, "G3")
    po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), Mapping) else {}
    cp3 = cps.get("G3") or {}
    n = cp3.get("confirmed_n") or cp3.get("n_adjusted")
    est = g1.get("estimand") if isinstance(g1.get("estimand"), Mapping) else {}
    bang = [
        (r"^tieu de", meta.get("title") or meta.get("topic"), "title"),
        (r"phan mem", (cps.get("_SAP") or {}).get("phan_mem"), "SAP.§10"),
        (r"tieu chi (nhan|chon|lua chon|thu nhan)|inclusion", g1.get("inclusion_criteria"), "G1.inclusion_criteria"),
        (r"tieu chi loai|exclusion", g1.get("exclusion_criteria"), "G1.exclusion_criteria"),
        (r"ket cuc chinh|kq chinh|primary outcome",
         " — ".join(_text(po.get(k)) for k in ("name", "measure", "timepoint") if po.get(k)), "G1.primary_outcome"),
        (r"ket cuc phu|secondary outcome", g1.get("secondary_outcomes"), "G1.secondary_outcomes"),
        # 17/11/2026 (diễn tập BTM): «Mục tiêu chung» là G1.aim — quyết định KHÁC danh sách mục tiêu cụ thể; bản cũ
        # khớp mọi nhãn «mục tiêu…» với G1.objectives ⇒ ô mục tiêu chung của đề tài chưa khai aim bị đếm «hỏi lại».
        (r"^muc tieu chung|^aim\b|^general objective", g1.get("aim"), "G1.aim"),
        (r"^muc tieu(?! chung)|^objective|muc tieu 1", g1.get("objectives"), "G1.objectives"),
        (r"doi tuong nghien cuu|quan the nghien cuu|^population", g1.get("population"), "G1.population"),
        (r"dia diem|noi (nghien cuu|thuc hien)|co so nghien cuu|setting", g1.get("setting"), "G1.setting"),
        (r"thoi gian nghien cuu|thoi gian thu thap|study period", g1.get("study_period"), "G1.study_period"),
        (r"(^|\s)co mau|sample size|so nguoi tham gia du kien", n, "G3.n"),
        (r"ten de tai|^title|public title", meta.get("title") or meta.get("topic"), "title"),
        (r"dinh nghia (bien co|benh dich)", po.get("measure"), "G1.primary_outcome.measure"),
        (r"gia thuyet|hypothes", " / ".join(_text(g0.get(k)) for k in ("hypothesis_h0", "hypothesis_h1") if g0.get(k)),
         "G0.hypothesis"),
        # 16/11/2026: neo đầu nhãn — «post-trial access to the intervention» (ICF tiếng Anh) không hỏi lại can thiệp
        # 08/12/2026: «Interventional ·» là GIÁ TRỊ loại nghiên cứu đứng trước ô mục đích chính (TRDS 15), không phải
        # nhãn hỏi can thiệp — bản cũ khớp «^intervention» ⇒ chép tên can thiệp vào ô mục đích, đếm nhầm «hỏi lại»
        (r"^can thiep|^phoi nhiem|^intervention(?!al)|^exposure|mo ta chi tiet tu pico i",
         g1.get("intervention_or_exposure"),
         "G1.intervention"),
        (r"so sanh|doi chung|comparator", g1.get("comparator"), "G1.comparator"),
        (r"chien luoc tuyen|tuyen chon|recruitment", g1.get("recruitment_strategy"), "G1.recruitment_strategy"),
        # «follow-up contact for safety» sau khi RÚT khỏi nghiên cứu ≠ lịch theo dõi của đề cương
        (r"lich theo doi|follow.?up schedule|schedule of (visits|follow)", g1.get("follow_up_schedule"),
         "G1.follow_up_schedule"),
        (r"quy trinh.*pico|so do nghien cuu|tien trinh nghien cuu|schema", g1.get("study_schema_timeline"),
         "G1.study_schema_timeline"),
        (r"ngau nhien hoa|randomi", g1.get("randomisation"), "G1.randomisation"),
        (r"che giau|concealment", g1.get("allocation_concealment"), "G1.allocation_concealment"),
        (r"lam mu|blinding", g1.get("blinding"), "G1.blinding"),
        (r"quan the phan tich", est.get("population_summary_measure") and
         f"{_text(est.get('population'))}; {_text(est.get('intercurrent_events_strategy'))}", "G1.estimand"),
        (r"(^|\s)alpha|muc y nghia", g3.get("alpha"), "G3.alpha"),
        (r"(^|\s)luc thong ke|(^|\s)power", g3.get("power"), "G3.power"),
        # G1.stopping_rescue_rules là tiêu chí ngừng/cứu trợ cho TỪNG người (SPIRIT 15b — SAP §15); quy tắc dừng CẢ thử
        # nghiệm (SAP §13, phân tích giữa kỳ) là quyết định MỚI của thống kê viên/DMC, không phải điều G1 đã chốt
        (r"ngung.{0,20}(mot nguoi|nguoi tham gia)|tieu chi ngung|rescue", g1.get("stopping_rescue_rules"),
         "G1.stopping_rescue_rules"),
        (r"ke hoach giam sat|monitoring", g1.get("monitoring_plan"), "G1.monitoring_plan"),
        (r"phien ban de cuong|protocol version", g1.get("protocol_version"), "G1.protocol_version"),
        (r"loi ich.*nguy co|benefit.?risk", g1.get("benefit_risk_rationale"), "G1.benefit_risk_rationale"),
        (r"khoang trong|ly do can nghien cuu", g1.get("knowledge_gap"), "G1.knowledge_gap"),
        # 17/11/2026 (G2 BTM thật): PI đã chốt KHÔNG bắt buộc đăng ký / quy trình lưu trữ–huỷ trong
        # _quy-trinh-du-lieu.csv mà khuôn G2 vẫn hỏi lại — bộ giả lập trước đây không biết hai nguồn này nên không đếm
        # là lỗi máy
        (r"^dang ky nghien cuu", "Không bắt buộc đăng ký" if _gp(meta, "G2").get("registration_required") is False
         else None, "G2.registration_required"),
        (r"^thoi gian luu", (cps.get("_QT") or {}).get("luu_tru"), "quy_trinh.luu_tru"),
        (r"^du lieu nhan dang", (cps.get("_QT") or {}).get("huy_bang_noi"), "quy_trinh.huy_bang_noi"),
    ]
    return [(re.compile(m), _text(v), ten) for m, v, ten in bang if _text(v)]


def khong_ap_dung(nhan: str, dong: str, thiet_ke: str, meta: Mapping[str, Any]) -> Optional[str]:
    """Lý do phần này KHÔNG áp dụng cho đề tài (None = có áp dụng)."""
    t = bo_dau(dong)
    g1 = _gp(meta, "G1")
    # 01/12/2026 (CI gia-lap rct_cum, PR #453): «lấy mẫu lại» là tái chọn mẫu THỐNG KÊ (bootstrap) — dòng khuôn SAP §5
    # cho thiết kế cụm nêu «lấy mẫu lại cả cụm có hoàn lại» bị luật cũ «lay mau» coi là thu mẫu sinh học ⇒ điền ô biến
    # cố hiếm thành «Không áp dụng — đề tài không thu mẫu sinh học», G4-AUTO-04 REVIEW, G4 dừng ở bản nháp
    if re.search(r"mau sinh hoc|lay mau(?!\s+lai)|biological sample|5 ml mau", t) and thiet_ke != "diagnostic":
        return "đề tài không thu mẫu sinh học"
    if re.search(r"muc tieu 2", t) and len(g1.get("objectives") or []) < 2:
        return "đề tài chỉ có 1 mục tiêu"
    if thiet_ke != "rct" and re.search(r"ngau nhien hoa|dsmb|dmc|phan tich giua ky|randomi", t):
        return "chỉ áp dụng cho thử nghiệm ngẫu nhiên"
    if thiet_ke in ("sr_ma", "qualitative") and re.search(r"ket cuc an toan|bien co bat loi", t):
        return "thiết kế không có biến cố bất lợi do can thiệp"
    if re.search(r"prospero", t) and thiet_ke != "sr_ma":
        return "PROSPERO chỉ cho tổng quan hệ thống"
    if _gp(meta, "G2").get("registration_required") is False and re.search(
            r"nct_|anzctr|ma dang ky|so dang ky|dang ky thanh cong|ngay dang ky|registration|registry|"
            r"dang ky nghien cuu|tuyen sau phe duyet va dang ky", t):
        return "PI đã chốt đề tài không bắt buộc đăng ký"
    return None


# Ô có thể XUỐNG DÒNG và LỒNG một cấp ngoặc («[CẦN, máy chủ nội bộ … tại [đơn vị]]»).
O_DA_DONG_RE = re.compile(
    r"\[(?:CẦN|CẦN|TO BE COMPLETED)(?:[^\[\]]|\[[^\[\]]{0,80}\]){0,600}\]"   # ô [CẦN…] (xuống dòng, lồng 1 cấp)
    r"|\[[^\[\]\n]{1,60}(?:CẦN|CẦN)[^\[\]\n]{0,80}\]"                      # «[TÊN ĐƠN VỊ — CẦN BỔ SUNG]»
    r"|_{3,}(?:\s*/\s*_{2,}\s*/\s*_{2,})?",                                  # ô gạch dưới «___», «___/___/____»
    re.S)


# 17/11/2026 (bác sĩ: văn bản không mang dấu vết máy): ô mà hồ sơ giả lập KHÔNG có câu trả lời (số phê duyệt, chữ ký,
# ORCID, số đếm từ dữ liệu thật…) điền lời trung tính của biểu mẫu thật — không bịa giá trị, không nhãn «GIẢ LẬP».
# Loại ô vẫn được đếm là «chua_co_ho_so» trong báo cáo giả lập.
DIEN_CHUA_CO_HO_SO = "chưa có thông tin"
# Dòng ký/ngày điền tay của phiếu đồng ý G2 (khớp cách g2_quality_gate che chỗ ký trước khi đếm ô trống).
_DONG_KY_G2_RE = re.compile(r"(?i)\b(?:họ(?: và)? tên|ký tên|chữ ký|ký, ghi rõ|participant|witness|investigator|"
                            r"signature|điện thoại|email|phone)\b|_{3,}\s*/\s*_{2,}\s*/")


# Từ không mang nghĩa của nhãn ô: nhãn chỉ gồm chúng («N =», «/», «Ngày», «___», «[CẦN BỔ SUNG]») là nhãn CHUNG của
# khuôn — nhiều ô khác nhau cùng nhãn (N của từng hộp sơ đồ luồng, ngày/tháng của từng dòng ký) không phải «hỏi lặp».
_TU_CHUNG = {"n", "ngay", "thang", "nam", "bo", "sung", "can", "ky", "ten", "ho", "o", "trong", "va", "vd", "xac",
             "nhan", "change", "response", "the", "to", "be", "completed", "date", "neu", "co"}


#: Ô chỉ ghi VAI người điền («[CẦN — chủ nhiệm điền]» đứng riêng dưới một tiêu đề mục): nội dung ô nói AI điền, không
#: nói điền GÌ. 09/12/2026: khung kế hoạch an toàn G2 (`g2_quality_gate.khung_ke_hoach_an_toan`) có 5 ô như vậy; nhãn
#: lấy từ nội dung ô («chu nhiem dien») khớp mẫu «chu nhiem» của TRA_LOI_CHUNG ⇒ giả lập điền TÊN chủ nhiệm vào cả 5 mục
#: (định nghĩa biến cố, quy tắc dừng, DSMB…) và G2 vẫn PASS. Nhãn đúng của ô là TIÊU ĐỀ MỤC phía trên.
_O_VAI_DIEN_RE = re.compile(r"^(?:chu nhiem|pi|nghien cuu vien|thong ke vien|nha tai tro|bac si)\s+dien$")


def tieu_de_muc_truoc(tep_text: str, vi_tri: int) -> str:
    """Tiêu đề Markdown gần nhất phía trên ``vi_tri`` (bỏ dấu ``#`` và số mục «1.»), tối đa 80 ký tự; rỗng nếu
    không có tiêu đề nào."""
    for dong in reversed(tep_text[:vi_tri].splitlines()):
        m = re.match(r"^#{1,6}\s+(.*\S)", dong)
        if m:
            return re.sub(r"^\d+[a-z]?[.)]\s*", "", m.group(1)).strip()[:80]
    return ""


def nhan_co_nghia(k: str) -> bool:
    """Nhãn ô đủ nghĩa để so «hỏi lặp» (17/11/2026 — bộ đếm cũ tính «N =», «/», «Ngày» là hỏi lặp ⇒ 18–39 ô «lỗi
    máy» mỗi đề tài toàn là nhiễu): còn ≥ 2 từ (≥ 2 chữ cái) ngoài các từ chung của khuôn. Cùng với điều kiện nhãn
    là NHÃN TRƯỜNG đứng trước ô (không phải lời dặn bên trong ô như «[CHỦ NHIỆM ĐIỀN]», «[CẦN KẾT QUẢ THẬT]»)."""
    return len([t for t in re.findall(r"[a-z]{2,}", k or "") if t not in _TU_CHUNG]) >= 2


def ly_do_giu_nguyen(o_txt: str, dong: str, cong: str = "", tep: str = "") -> Optional[str]:
    """Ô KHÔNG thuộc vai đang điền — giữ nguyên chữ: lời hướng dẫn «[CẦN...]» của khuôn; ô KẾT QUẢ của bảng khung (điền
    sau phân tích, G6.5); ô gạch dưới trong dòng bảng (ô kết quả/chữ ký người tham gia — không phải ô người soạn)."""
    if cong == "G9" and tep.startswith("G9_A10") and re.fullmatch(r"_{3,}(?:\s*/\s*_{2,}\s*/\s*\S*)?", o_txt.strip()):
        return "ô ký/ngày điền tay trên bản in — người thật ký (G9 không đếm «___» của gói A10)"
    if cong and cong not in ("G4", "G6", "G7"):  # hồ sơ G2/G5/G8/G9: cổng đếm MỌI ô, kể cả ô bảng ⇒ vai điền hết
        return None
    gon = o_txt.strip()
    if re.fullmatch(r"\[\s*(?:CẦN|CẦN)\s*(?:\.\.\.|…)\s*\]", gon):
        return "lời hướng dẫn của khuôn"
    if "ket qua that" in bo_dau(gon) and cong in ("G4", "G6"):
        return "ô kết quả — điền sau phân tích"
    if re.fullmatch(r"_{3,}", gon) and dong.lstrip().startswith("|"):
        return "ô trống của bảng khung (kết quả/chữ ký) — điền sau"
    return None


def phan_loai_o(tep_text: str, cong: str, tep: str, meta: Mapping[str, Any], cps: Mapping[str, Mapping[str, Any]],
                thiet_ke: str, tra_loi: Sequence[Tuple[str, str]], da_hoi: Dict[str, str]) -> List[Dict[str, Any]]:
    """Mọi ô (kể cả ô XUỐNG DÒNG — khuôn ICF «[CẦN, chức danh/trình độ chuyên\\n môn…]») kèm loại + giá trị sẽ điền.
    `da_hoi` (nhãn đã bỏ dấu → giá trị) dùng chung trong CÙNG cổng."""
    bang = gia_tri_da_chot(meta, cps)
    ra: List[Dict[str, Any]] = []
    for m in O_DA_DONG_RE.finditer(tep_text):
        dau_dong = tep_text.rfind("\n", 0, m.start()) + 1
        cuoi_dong = tep_text.find("\n", m.start())
        dong = tep_text[dau_dong:cuoi_dong if cuoi_dong >= 0 else len(tep_text)]
        so = tep_text.count("\n", 0, m.start()) + 1
        o_txt = m.group(0)
        truoc = re.sub(r"[*_`>#|☐☑]+", " ", dong[:m.start() - dau_dong])
        truoc = re.sub(r"^\s*(?:[-•]|\d+[.)]|[a-z][.)])\s*", "", truoc).strip(" :–—-\t")
        nhan = (truoc.split(":")[-1].strip() if ":" in truoc else ("" if len(truoc) > 60 else truoc))[-80:]
        trong_o = re.sub(r"^\[\s*(?:cần|can|to be completed)[\s,.—:–-]*", "", bo_dau(o_txt)).rstrip("] ").strip()
        nhan_truoc = bool(nhan) and "]" not in nhan and "[" not in nhan  # nhãn trường thật đứng trước ô
        # ô chỉ ghi vai người điền ⇒ nhãn là tiêu đề mục; không có tiêu đề thì để trống nhãn (ô «chưa có hồ sơ»)
        vai_dien = not nhan_truoc and bool(_O_VAI_DIEN_RE.match(trong_o))
        if vai_dien:
            nhan = tieu_de_muc_truoc(tep_text, m.start())
        elif not nhan_truoc:
            nhan = trong_o[:80] or nhan  # nhãn trước ô lẫn đuôi ô khác ⇒ dùng nội dung trong ô
        k = bo_dau(nhan)
        o = {"cong": cong, "tep": tep, "dong": so, "nhan": nhan, "o": o_txt, "vi_tri": m.start()}
        giu = ly_do_giu_nguyen(o_txt, dong, cong, tep)
        if giu:  # không phải ô của vai này: lời hướng dẫn khuôn, ô kết quả của bảng khung — để nguyên
            ra.append({**o, "loai": "khong_ap_dung", "dien": o_txt, "ly_do": giu})
            continue
        o_tich = tep_text.rfind("☐", dau_dong, m.start())
        if (dong.lstrip().startswith("|") and o_tich >= 0 and not tep_text[o_tich + 1:m.start()].strip()
                and re.match(r"\s*\|\s*\d+[a-z]?(?:-[A-Z]{2,})?\s*\|", dong)):
            # dòng bảng kiểm chuẩn báo cáo («| 7a |», cả mục mở rộng «| 2a-NI |» — 17/11/2026: trước đây mã có hậu
            # tố không khớp ⇒ ô bị điền nhầm giá trị đã chốt hoặc «hồ sơ chưa có»): tác giả đánh dấu đã báo cáo
            ra.append({**o, "vi_tri": o_tich, "o": tep_text[o_tich:m.end()], "loai": "moi_dung_vai",
                       "dien": "☑ đã báo cáo trong bản thảo"})
            continue
        # 23/11/2026: bản thảo in số G6 theo quy ước tiếng Việt («0,0») — nhận cả hai dấu
        so_0 = re.search(r"(?<![\d.,])0(?:[.,]0+)?\s*$", tep_text[dau_dong:m.start()])
        if "lam tron ve 0" in trong_o and so_0:
            # p mà G6 làm tròn về 0 kèm ô «báo cáo p < 0,001 theo chuẩn tạp chí» (17/11/2026): tác giả viết lại
            # ĐÚNG ngưỡng báo cáo thay cả «0.0 [ô]» — trước đây chữ «tạp chí» trong ô khớp câu trả lời tạp chí đích
            # ⇒ bảng ghi «0.0 Tạp chí Y học Việt Nam» ở cột p
            a0 = dau_dong + so_0.start()
            ra.append({**o, "vi_tri": a0, "o": tep_text[a0:m.end()], "loai": "moi_dung_vai", "dien": "< 0,001"})
            continue
        if trong_o == "ket qua that — doi chieu g6" or (
                "doi chieu g6" in trong_o and re.search(r"\d", dong[:m.start() - dau_dong])):
            # bản thảo chép NGUYÊN VĂN số từ G6 rồi gắn nhãn đối chiếu — tác giả đối chiếu xong thì gỡ nhãn.
            # 22/12/2026: nhãn đứng ở dòng TÊN BẢNG không có chữ số từng bị điền «chưa có thông tin»
            ra.append({**o, "loai": "moi_dung_vai", "dien": ""})
            continue
        if cong == "G2" and re.fullmatch(r"_{3,}", o_txt.strip()) and _DONG_KY_G2_RE.search(dong):
            # chỗ ký/ngày điền tay của người tham gia/người chứng kiến/nghiên cứu viên — cổng G2 che khi đếm; điền chữ
            # vào đó làm phiếu đồng ý mất chỗ ký (16/11/2026)
            ra.append({**o, "loai": "khong_ap_dung", "dien": o_txt, "ly_do": "chỗ ký/ngày điền tay trên bản in"})
            continue
        if unicodedata.normalize("NFC", o_txt.strip()) == "[CẦN]" and re.search(
                r"(?:con|day du|moi o|cac o|khong con|het|vs)\s*\(?\s*$",
                                                              bo_dau(dong[:m.start() - dau_dong])):
            # câu HƯỚNG DẪN nhắc tới nhãn («Điền trường còn [CẦN] trước khi gửi», «không còn [CẦN]»): người soạn đã
            # điền xong ⇒ đọc thành «còn ô trống», không phải một ô để chép câu trả lời vào
            ra.append({**o, "loai": "moi_dung_vai", "dien": "ô trống"})
            continue
        if re.fullmatch(r"\[\s*(?:CẦN|CẦN)\s+(?:CHỦ NHIỆM|BÁC SĨ|PI)\s+XÁC NHẬN\s*\]", o_txt.strip()) \
                and tep_text[m.end():m.end() + 1] == ":":
            # dấu nhắc «[CẦN CHỦ NHIỆM XÁC NHẬN]: <câu>» — chủ nhiệm đã xác nhận ⇒ gỡ cả dấu nhắc lẫn dấu hai chấm
            duoi = re.match(r":\s*", tep_text[m.end():]).group(0)
            ra.append({**o, "o": o_txt + duoi, "loai": "moi_dung_vai", "dien": ""})
            continue
        # 22/11/2026 (phiên K18 đo bản thảo G7): câu GỢI Ý trong ô («Ví dụ với cohort: thiếu ngẫu nhiên hóa…») không
        # phải câu hỏi — trước đây chữ «ngẫu nhiên hóa» trong ví dụ làm ô «§5 Hạn chế» của thuần tập bị xếp «chỉ áp dụng
        # cho thử nghiệm ngẫu nhiên», câu trả lời hạn chế của tác giả bị đè ⇒ STROBE 19 trượt. Bỏ phần ví dụ khi xét.
        ly_do = khong_ap_dung(nhan, re.split(r"\b[Vv][íi]\s+d[ụu]\b", dong + " " + o_txt, maxsplit=1)[0], thiet_ke,
                              meta)
        # ô KẾT QUẢ không hỏi điều đã chốt (tên kết cục ≠ kết quả của kết cục) ⇒ không lấy bảng đã chốt
        # (16/11/2026) cùng lẽ: ô đòi nhận định «sau khi có dữ liệu thật» (vd tính đại diện quần thể) là nội dung
        # MỚI của tác giả — dòng có chữ «cỡ mẫu» không biến nó thành câu hỏi lại G3.n
        # ô kết quả của bảng giả «để trống» trước khi có dữ liệu cũng không phải câu hỏi lại kết cục đã chốt
        chot = None if re.search(r"ket qua that|sau khi co du lieu|so lieu de trong", trong_o + " " + k) else next(
            ((v, ten) for mau, v, ten in bang if mau.search(k)), None)
        tl = next((v for mau, v in tra_loi if k and re.search(mau, k)), None)
        if tl is None and not vai_dien:  # nhãn không khớp mẫu nào ⇒ mới so nội dung trong ô (trừ ô chỉ ghi vai)
            tl = next((v for mau, v in tra_loi if re.search(mau, trong_o)), None)
        if ly_do:
            o.update(loai="khong_ap_dung", dien=f"Không áp dụng — {ly_do}")
        elif chot:
            o.update(loai="hoi_lai_da_chot", dien=chot[0], nguon=chot[1])
        elif k and k in da_hoi and nhan_truoc and nhan_co_nghia(k):
            o.update(loai="hoi_lap", dien=da_hoi[k])
        elif tl is not None:
            # 23/11/2026: ô hỏi người/vai trò mà câu trả lời là mã số đơn lẻ ⇒ quy tắc khớp nhầm (lỗi máy), không phải
            # nội dung đúng vai
            # 23/11/2026: mở rộng sang ô hỏi MÔ TẢ (chốt chung «điền sai kiểu» Q2 — `hoi_chu`)
            sai_kieu = la_ma_so_don_le(tl) and hoi_chu(f"{k} {trong_o}")
            o.update(loai="dien_sai_kieu" if sai_kieu else "moi_dung_vai", dien=tl)
        elif re.fullmatch(r"_{3,}(?:\s*/\s*_{2,}\s*/\s*_{2,})?", o_txt.strip()) and "/" in o_txt:
            o.update(loai="moi_dung_vai", dien=date.today().strftime("%d/%m/%Y"))
        else:
            o.update(loai="chua_co_ho_so", dien=DIEN_CHUA_CO_HO_SO)
        if k and nhan_truoc and nhan_co_nghia(k) and o["loai"] in ("moi_dung_vai", "chua_co_ho_so"):
            da_hoi.setdefault(k, o["dien"])
        ra.append(o)
    return ra


def dien_o(tep_text: str, cac_o: Sequence[Mapping[str, Any]]) -> str:
    """Thay từng ô bằng giá trị đã phân loại — theo VỊ TRÍ trong cả tệp (từ cuối lên để vị trí không trôi)."""
    s = tep_text
    for o in sorted(cac_o, key=lambda x: x["vi_tri"], reverse=True):
        a, b = o["vi_tri"], o["vi_tri"] + len(o["o"])
        if s[a:b] == o["o"] and o["dien"] != o["o"]:
            s = s[:a] + str(o["dien"]).replace("\n", " ") + s[b:]
    return s


def tom_tat_o(cac_o: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    dem = {k: 0 for k in LOAI_O}
    for o in cac_o:
        dem[o["loai"]] = dem.get(o["loai"], 0) + 1
    vi_du = {k: sorted({f"{o['tep']}:{o['dong']} «{o['nhan']}»" + (f" ← {o['nguon']}" if o.get("nguon") else "")
                        for o in cac_o if o["loai"] == k})[:60] for k in LOAI_O}
    return {"tong": len(cac_o), **dem, "vi_du": vi_du}


# ══════════════════════════════════════════════════════════════════════════════════════════════ dữ liệu mô phỏng
def _bern(rng: random.Random, p: float) -> int:
    return 1 if rng.random() < max(0.0, min(1.0, p)) else 0


def _ap_bien_the(rows: List[Dict[str, Any]], bien_the: Mapping[str, Any], kc: Optional[str], pn: Optional[str],
                 g3: Mapping[str, Any], rng: random.Random,
                 khoang: Optional[Mapping[str, Tuple[Optional[float], Optional[float]]]] = None) -> None:
    """Dữ liệu ĐẶC THÙ của kịch bản biến thể khó (`gia_lap_bien_the_kho`, 16/11/2026) — sửa tại chỗ.

    khong_kem: p_test = effect_size, p_control = p0 (không kém hơn). cum: mã cụm theo khối co_cum người, phân bổ THEO
    CỤM, hiệu ứng ngẫu nhiên cụm trên thang logit. song_con: thời gian mũ (nguy cơ nền từ p_event trong toi_da tháng,
    HR = effect_size), kiểm duyệt hành chính đều 6–toi_da. thieu: hiệp biến thiếu MAR — xác suất thiếu tăng theo biến
    phu_thuoc (tuổi). ghep_cap (23/11/2026): bệnh–chứng ghép cặp cá thể 1 ca : so_chung chứng — dòng ca (sinh_du_lieu
    đặt ở mỗi (so_chung + 1) dòng) cùng so_chung dòng sau là MỘT bộ ghép (mã ở cột `cot`); chứng chép đúng biến `dung`
    của ca và lệch không quá `lech[biến]` đơn vị ở biến liên tục. buoc_thang (04/12/2026): RCT cụm bậc thang — xem
    `_sinh_buoc_thang`. bat_cheo (04/12/2026): RCT bắt chéo 2 × 2, mỗi người một dòng — xem `_sinh_bat_cheo`.
    chuoi_thoi_gian (04/12/2026): chuỗi thời gian ngắt quãng, mỗi dòng MỘT thời điểm — xem `_sinh_chuoi_thoi_gian`.
    truoc_sau (05/12/2026): trước–sau ghép cặp, mỗi dòng MỘT người đo hai lần — xem `_sinh_truoc_sau`. do_lap
    (06/12/2026): RCT đo lặp dạng rộng, mỗi dòng MỘT người đo ở mọi mốc — xem `_sinh_do_lap`. canh_tranh (06/12/2026):
    thời gian đến biến cố quan tâm khi có biến cố cạnh tranh, mã 0/1/2 — xem `_sinh_canh_tranh`. diem_xu_huong
    (06/12/2026): thuần tập có nhiễu do chỉ định cho phân tích IPTW — xem `_sinh_diem_xu_huong`. nhi_thuc_am
    (06/12/2026): RCT kết cục ĐẾM quá phân tán, thời gian theo dõi khác nhau giữa người — xem `_sinh_nhi_thuc_am`.
    dong_thuan (06/12/2026): cắt ngang đồng thuận hai phương pháp đo trên cùng người — xem `_sinh_dong_thuan`.
    mot_nhanh (08/12/2026): thử nghiệm một nhánh hai giai đoạn Simon, mỗi dòng MỘT người — xem `_sinh_mot_nhanh`.
    ban_thuc_nghiem (06/12/2026): can thiệp có nhóm chứng không ngẫu nhiên, phân nhóm theo tuần — xem
    `_sinh_ban_thuc_nghiem`. n_cua_1 (11/12/2026, YC-06): loạt thử nghiệm N-of-1, mỗi dòng MỘT người qua k chu kỳ — xem
    `_sinh_n_cua_1`. ca_thuan_tap (17/12/2026, loại 8/23): ca–thuần tập — sinh toàn thuần tập nguồn rồi chỉ giữ tiểu
    thuần tập ngẫu nhiên cùng mọi ca, xem `_sinh_ca_thuan_tap`. sccs (17/12/2026, loại 10/23): chuỗi ca tự đối chứng —
    mỗi dòng MỘT ca, ba cột ngày theo mô hình Farrington, xem `_sinh_sccs`. sinh_thai (17/12/2026, loại 11/23):
    nghiên cứu sinh thái — mỗi dòng MỘT khu vực, số ca theo nhị thức âm với offset số ca kỳ vọng, xem
    `_sinh_sinh_thai`. di_truyen (17/12/2026, loại 12/23): liên quan di truyền — mỗi dòng MỘT người, kiểu gen rút
    theo tần số của nhóm ca và nhóm chứng, xem `_sinh_di_truyen`. giai_thua (17/12/2026, loại 13/23): thử nghiệm
    giai thừa 2 × 2 — mỗi dòng MỘT người, hai yếu tố phân bổ ngẫu nhiên 1:1:1:1, kết cục liên tục có giá trị nền, xem
    `_sinh_giai_thua`. so_do (27/12/2026): thử nghiệm song song hoặc thuần tập có kết cục là SỐ ĐO kèm giá trị nền, mỗi
    dòng MỘT người, xem `_sinh_so_do`."""
    p0 = float(g3.get("p0") or 0.3)
    eff = float(g3.get("effect_size") or 1.0)
    if bien_the.get("khong_kem") and kc and pn:
        for r in rows:
            r[kc] = _bern(rng, eff if r[pn] else p0)
    cum = bien_the.get("cum")
    if cum and kc and pn:
        m = int(cum.get("co_cum") or 20)
        so_cum = max(2, math.ceil(len(rows) / m))
        nhanh = [k % 2 for k in range(so_cum)]
        rng.shuffle(nhanh)
        u = [rng.gauss(0, float(cum.get("sd_cum") or 0.3)) for _ in range(so_cum)]
        for i, r in enumerate(rows):
            k = i // m
            r[cum["cot"]] = k + 1
            r[pn] = nhanh[k]
            p = min(0.95, p0 * (eff if r[pn] else 1.0))
            lg = math.log(p / (1 - p)) + u[k]
            r[kc] = _bern(rng, 1 / (1 + math.exp(-lg)))
    bt = bien_the.get("buoc_thang")
    if bt and kc and pn:
        _sinh_buoc_thang(rows, bt, kc, pn, p0, eff, rng)
    bc = bien_the.get("bat_cheo")
    if bc and pn:
        _sinh_bat_cheo(rows, bc, pn, rng)
    n1 = bien_the.get("n_cua_1")
    if n1:
        _sinh_n_cua_1(rows, n1, rng)
    ct = bien_the.get("chuoi_thoi_gian")
    if ct and kc and pn:
        _sinh_chuoi_thoi_gian(rows, ct, kc, pn, rng)
    ts = bien_the.get("truoc_sau")
    if ts:
        _sinh_truoc_sau(rows, ts, rng)
    dl = bien_the.get("do_lap")
    if dl and pn:
        _sinh_do_lap(rows, dl, pn, rng)
    ctr = bien_the.get("canh_tranh")
    if ctr and pn:
        _sinh_canh_tranh(rows, ctr, pn, rng)
    ctt = bien_the.get("ca_thuan_tap")
    if ctt and pn:  # 17/12/2026 (loại 8/23): thuần tập nguồn → tiểu thuần tập ∪ mọi ca
        _sinh_ca_thuan_tap(rows, ctt, pn, rng)
    scs = bien_the.get("sccs")
    if scs:  # 17/12/2026 (loại 10/23): mỗi dòng một ca — giai đoạn quan sát, ngày phơi nhiễm, ngày biến cố
        _sinh_sccs(rows, scs, rng)
    sth = bien_the.get("sinh_thai")
    if sth:  # 17/12/2026 (loại 11/23): mỗi dòng một KHU VỰC — số ca, số ca kỳ vọng, phơi nhiễm và hiệp biến khu vực
        _sinh_sinh_thai(rows, sth, rng)
    dtr = bien_the.get("di_truyen")
    if dtr:  # 17/12/2026 (loại 12/23): mỗi dòng một NGƯỜI — kiểu gen theo tần số của nhóm ca và nhóm chứng
        _sinh_di_truyen(rows, dtr, rng)
    gtt = bien_the.get("giai_thua")
    if gtt:  # 17/12/2026 (loại 13/23): mỗi dòng một NGƯỜI — hai yếu tố 0/1 cân bằng 1:1:1:1, giá trị nền, kết cục
        _sinh_giai_thua(rows, gtt, rng)
    sdo = bien_the.get("so_do")
    if sdo and pn:  # 27/12/2026: hai nhóm, kết cục là số đo có giá trị nền
        _sinh_so_do(rows, sdo, pn, rng)
    dx = bien_the.get("diem_xu_huong")
    if dx:
        _sinh_diem_xu_huong(rows, dx, rng)
    nb = bien_the.get("nhi_thuc_am")
    if nb and pn:
        _sinh_nhi_thuc_am(rows, nb, pn, rng)
    dt = bien_the.get("dong_thuan")
    if dt:
        _sinh_dong_thuan(rows, dt, rng)
    mn = bien_the.get("mot_nhanh")
    if mn:
        _sinh_mot_nhanh(rows, mn, rng)
    td = bien_the.get("thi_diem")
    if td and pn:
        _sinh_thi_diem(rows, td, pn, rng)
    btn = bien_the.get("ban_thuc_nghiem")
    if btn:
        _sinh_ban_thuc_nghiem(rows, btn, rng)
    sc = bien_the.get("song_con")
    if sc and pn:
        toi_da = float(sc.get("toi_da") or 36)
        p_ev = float(sc.get("p_nen") or g3.get("p_event") or 0.1)
        lam0 = -math.log(1 - p_ev) / toi_da
        md, ph = sc.get("mat_dau"), sc.get("phu")
        for r in rows:
            lam = lam0 * (eff if r.get(pn) else 1.0)
            t = rng.expovariate(lam)
            # 27/12/2026: thử nghiệm theo dõi mọi người cùng một hạn ⇒ kiểm duyệt ở tháng cuối, chỉ người mất dấu ra
            # sớm; hồ sơ hồi cứu (không khai `mat_dau`) giữ cách rút cũ
            roi = bool(md) and bool(_bern(rng, float(md["ty_le"])))
            c = (rng.uniform(0.5, toi_da) if roi else toi_da) if md else rng.uniform(6, toi_da)
            r[sc["thoi_gian"]] = max(0.1, round(min(t, c), 1)) if md else round(min(t, c), 1)
            r[sc["bien_co"]] = int(t <= c)
            if md:
                r[md["co"]] = int(roi and t > c)
            if ph:  # kết cục phụ hai mức ở tháng cuối, theo việc biến cố đã xảy ra hay chưa; mất dấu thì không có số đo
                r[ph["cot"]] = None if md and r[md["co"]] else _bern(
                    rng, float(ph["sau_bien_co" if r[sc["bien_co"]] else "con_lai"]))
    kt = bien_the.get("kinh_te")
    if kt and kc and pn:  # chi phí 6 tháng: nền + chi phí chương trình (nhánh can thiệp) − tiết kiệm khi đạt kiểm soát
        for r in rows:
            cp = rng.gauss(float(kt["nen"]), float(kt["sd"])) + float(kt["chuong_trinh"]) * (1 if r[pn] else 0) \
                - float(kt["tiet_kiem"]) * (1 if r[kc] else 0)
            r[kt["cot"]] = int(round(max(0.0, cp), -3))
    gc = bien_the.get("ghep_cap")
    if gc and kc:
        k = int(gc.get("so_chung") or 2) + 1
        odds0 = p0 / (1 - p0)
        for i, r in enumerate(rows):
            r[gc["cot"]] = i // k + 1
            if gc.get("cot_thu_tu"):  # 0 = cửa sổ nguy cơ, 1…M = cửa sổ đối chứng từ gần tới xa ngày chỉ điểm
                r[gc["cot_thu_tu"]] = i % k
            # 23/11/2026: 1 ca : M chứng — đặt lại ca/chứng theo M, sinh phơi nhiễm đúng giả định G3 (như sinh_du_lieu)
            r[kc] = 1 if i % k == 0 else 0
            if pn:
                r[pn] = _bern(rng, (odds0 * eff) / (1 + odds0 * eff) if r[kc] else p0)
            ca = rows[i - i % k]
            if i % k == 0:
                continue
            for b in gc.get("dung") or []:
                r[b] = ca.get(b)
            for b, lech in (gc.get("lech") or {}).items():
                if isinstance(ca.get(b), (int, float)):
                    d = rng.randint(-int(lech), int(lech))
                    # 24/12/2026: chứng cũng phải đạt tiêu chí nhận; ca 60 tuổi không ghép được với chứng 58 tuổi khi
                    # chỉ nhận từ 60 ⇒ lấy phía bên kia của ca, vẫn trong khoảng ghép
                    thap, cao = (khoang or {}).get(b) or (None, None)
                    ra_ngoai = (thap is not None and ca[b] + d < thap) or (cao is not None and ca[b] + d > cao)
                    r[b] = ca[b] + (-d if ra_ngoai else d)
    if bien_the.get("pls_sem"):
        _sinh_pls_sem(rows, bien_the["pls_sem"], rng)
    th = bien_the.get("thieu")
    if th:
        pt = th.get("phu_thuoc")
        for r in rows:
            nen = float(th.get("ty_le") or 0.15)
            if pt and isinstance(r.get(pt), (int, float)):
                nen = min(0.6, nen * (0.4 + 1.2 * max(0.0, (r[pt] - 60) / 25)))
            for cot in th.get("cot") or []:
                if rng.random() < nen:
                    r[cot] = None


def _sinh_buoc_thang(rows: List[Dict[str, Any]], bt: Mapping[str, Any], kc: str, pn: str, p0: float, eff: float,
                     rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho RCT cụm bậc thang (04/12/2026): `so_cum` cụm × (`so_buoc` + 1) giai đoạn, cắt ngang lặp
    lại — dòng i thuộc cụm i // (T·m), giai đoạn (i % (T·m)) // m với m = số người mỗi cụm mỗi giai đoạn. Lịch chuyển
    ngẫu nhiên: mỗi bước nhận đúng so_cum / so_buoc cụm (cân bằng rồi xáo); phơi nhiễm = 1 khi giai đoạn ≥ bước của
    cụm. Kết cục: logit(p) = logit(p0 · eff^X) + xu_huong · giai đoạn + u_cụm (hiệu ứng thời gian chung — yếu tố gây
    nhiễu của thiết kế bậc thang). Huyết áp tháng 6 khớp lại kết cục; ngày vào nghiên cứu nằm trong giai đoạn
    6 tháng."""
    so_cum = int(bt["so_cum"])
    so_gd = int(bt["so_buoc"]) + 1
    m = max(1, len(rows) // (so_cum * so_gd))
    buoc = [1 + k % int(bt["so_buoc"]) for k in range(so_cum)]
    rng.shuffle(buoc)
    u = [rng.gauss(0, float(bt.get("sd_cum") or 0.3)) for _ in range(so_cum)]
    xu = float(bt.get("xu_huong") or 0.0)
    for i, r in enumerate(rows):
        k = min(i // (so_gd * m), so_cum - 1)
        j = min((i % (so_gd * m)) // m, so_gd - 1)
        r[bt["cot_cum"]] = k + 1
        r[bt["cot_giai_doan"]] = j
        r[pn] = 1 if j >= buoc[k] else 0
        p = min(0.95, p0 * (eff if r[pn] else 1.0))
        lg = math.log(p / (1 - p)) + xu * j + u[k]
        r[kc] = _bern(rng, 1 / (1 + math.exp(-lg)))
        if "ha_tt_t6" in r:
            r["ha_tt_t6"] = (rng.randint(112, 139) if r[kc] else rng.randint(140, 172)) - (3 if r[pn] else 0)
            r["ha_tt_t6"] = min(r["ha_tt_t6"], 139) if r[kc] else max(r["ha_tt_t6"], 140)
        if "ngay_ngau_nhien" in r:
            r["ngay_ngau_nhien"] = (date.fromisoformat(bt.get("bat_dau") or "2027-03-01")
                                    + timedelta(days=182 * j + rng.randint(0, 150))).isoformat()


def _sinh_bat_cheo(rows: List[Dict[str, Any]], bc: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho RCT bắt chéo 2 trình tự × 2 giai đoạn (04/12/2026), mỗi người MỘT dòng.

    Trình tự (`pn`: 1 = tối → sáng, 0 = sáng → tối) cân bằng 1:1 rồi xáo. Với mỗi chỉ số k (khai ở `bc["cot"]`: hai
    cột giai đoạn 1, 2): Y_gđ = nền + π·[gđ 2] + τ·[đang uống buổi tối] + s_người + e, s_người ~ N(0, sd_giua), e ~ N(0,
    sd_trong) — đúng mô hình mà bộ tính Julious 2004 giả định (σw = sd_trong). Hiệu ứng người của các chỉ số tương quan
    qua một nhân tố chung (huyết áp tâm thu và tâm trương cùng người). Làm tròn số nguyên, ép vào khoảng khai ở từ điển.
    Trường calc (nửa hiệu số) để trống — tính SAU khoá ở G6 bằng công thức phái sinh đã duyệt. Biến cố bất lợi theo
    từng điều kiện là Bernoulli với tỷ lệ khai ở `bc["bien_co"]`."""
    n = len(rows)
    tt = [k % 2 for k in range(n)]
    rng.shuffle(tt)
    for r, t in zip(rows, tt):
        r[pn] = t
        z = rng.gauss(0, 1)
        for k, (cot1, cot2) in bc["cot"].items():
            s = float(bc["sd_giua"][k]) * (z if k == "ha_ttr" else 0.6 * z + 0.8 * rng.gauss(0, 1))
            lo, hi = bc["khoang"][k]
            for gd, cot in ((1, cot1), (2, cot2)):
                toi = (gd == 1) == (t == 1)
                y = (float(bc["nen"][k]) + (float(bc["giai_doan"][k]) if gd == 2 else 0.0)
                     + (float(bc["hieu_ung"][k]) if toi else 0.0) + s + rng.gauss(0, float(bc["sd_trong"][k])))
                r[cot] = int(min(max(round(y), lo), hi))
        for cot in bc.get("calc") or []:
            r[cot] = None
        for cot, ty_le in (bc.get("bien_co") or {}).items():
            r[cot] = _bern(rng, float(ty_le))


def _sinh_n_cua_1(rows: List[Dict[str, Any]], n1: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho loạt thử nghiệm N-of-1 (11/12/2026, YC-06), mỗi người MỘT dòng qua k chu kỳ.

    Đúng mô hình hai tầng mà bộ tính G3 (`co_mau_bien_the._tinh_n_cua_1`) và bộ máy G6 (`mo_hinh_n_cua_1`) giả định
    (Jiang 2025, PMID 40690192): người i có mức nền s_i ~ N(0, sd_giua) và hiệu điều trị riêng τ_i ~ N(T, ψ) với T =
    `hieu_ung` (B − A), ψ = `sd_tuong_tac`; mỗi giai đoạn của chu kỳ j: Y_A = nền + s_i + e, Y_B = nền + s_i + τ_i +
    e, e ~ N(0, σ = `sd_trong`) độc lập ⇒ hiệu chu kỳ d_ij = τ_i + (e_B − e_A), Var = 2σ². Thứ tự A/B mỗi chu kỳ
    ngẫu nhiên (cột `cot_thu_tu`, 1 = B trước). Làm tròn số nguyên, ép vào `khoang`. Trường calc (hiệu từng chu kỳ) để
    trống — tính SAU khoá ở G6 bằng công thức phái sinh đã duyệt. `thieu` người (chọn ngẫu nhiên) lỡ hẹn đo ở MỘT chu
    kỳ ngẫu nhiên: cờ `cot_do_du` của chu kỳ đó = 0 và cả hai lần đo để trống (từ điển chỉ hỏi lần đo khi cờ = 1) ⇒ ra
    khỏi phân tích chính complete case. Biến cố bất lợi theo từng điều kiện: Bernoulli với tỷ lệ khai ở `bien_co`.
    Không dùng lâm sàng."""
    lo, hi = n1["khoang"]
    for r in rows:
        s = rng.gauss(0, float(n1["sd_giua"]))
        tau = rng.gauss(float(n1["hieu_ung"]), float(n1["sd_tuong_tac"]))
        for ca, cb, ct in zip(n1["cot_a"], n1["cot_b"], n1["cot_thu_tu"]):
            r[ct] = _bern(rng, 0.5)
            for cot, them in ((ca, 0.0), (cb, tau)):
                y = float(n1["nen"]) + s + them + rng.gauss(0, float(n1["sd_trong"]))
                r[cot] = int(min(max(round(y), lo), hi))
        for cot in n1.get("calc") or []:
            r[cot] = None
        for cot, ty_le in (n1.get("bien_co") or {}).items():
            r[cot] = _bern(rng, float(ty_le))
    cot_du = n1.get("cot_do_du") or []
    for r in rows:
        for cot in cot_du:
            r[cot] = 1
    for r in rng.sample(rows, min(int(n1.get("thieu") or 0), len(rows))):
        j = rng.randrange(len(n1["cot_a"]))
        if cot_du:
            r[cot_du[j]] = 0
            r[n1["cot_a"][j]] = r[n1["cot_b"][j]] = None
        else:
            r[(n1["cot_a"], n1["cot_b"])[rng.randrange(2)][j]] = None


def _sinh_chuoi_thoi_gian(rows: List[Dict[str, Any]], ct: Mapping[str, Any], kc: str, pn: str,
                          rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho chuỗi thời gian ngắt quãng (04/12/2026), mỗi dòng MỘT thời điểm t = 1…n (tháng).

    Mô hình hồi quy phân đoạn (Bernal 2017, PMID 27283160) với sai số AR(1) — đúng giả định của bộ tính G3
    (`co_mau_bien_the._tinh_its`, `sd` là độ lệch chuẩn sai số ĐỔI MỚI u_t):
    Y_t = nền + β1·t + β2·X_t + β3·(t − (n0 + 1))·X_t + e_t, X_t = [t > n0], e_t = ρ·e_(t−1) + u_t, u_t ~ N(0, sd);
    e_1 lấy từ phân phối dừng N(0, sd/√(1 − ρ²)). Kết cục ép vào `khoang`, làm tròn 1 chữ số. Cột phụ (nếu khai):
    huyết áp tâm thu trung bình = nền + he_so·(Y − nền_Y) + nhiễu (định nghĩa thay thế cùng chiều), số người khám mỗi
    tháng là số nguyên đều trong khoảng. Mã dòng giữ nguyên. Không dùng lâm sàng."""
    n0 = int(ct["so_diem_truoc"])
    sd = float(ct["sd"])
    rho = float(ct["rho"])
    nen = float(ct["nen"])
    lo, hi = (float(x) for x in ct["khoang"])
    ha = ct.get("ha_tt")
    sn = ct.get("so_nguoi")
    e = rng.gauss(0, sd / math.sqrt(1 - rho ** 2))
    for i, r in enumerate(rows):
        t = i + 1
        if i:
            e = rho * e + rng.gauss(0, sd)
        x = 1 if t > n0 else 0
        y = (nen + float(ct["doc_truoc"]) * t + float(ct["muc"]) * x
             + float(ct["doi_doc"]) * (t - (n0 + 1)) * x + e)
        r[ct["thoi_diem"]] = t
        r[pn] = x
        r[kc] = round(min(max(y, lo), hi), 1)
        if ha:
            h_lo, h_hi = (float(v) for v in ha["khoang"])
            h = float(ha["nen"]) + float(ha["he_so"]) * (y - nen) + rng.gauss(0, float(ha["sd"]))
            r[ha["cot"]] = round(min(max(h, h_lo), h_hi), 1)
        if sn:
            s_lo, s_hi = (int(v) for v in sn["khoang"])
            r[sn["cot"]] = rng.randint(s_lo, s_hi)


def _sinh_truoc_sau(rows: List[Dict[str, Any]], ts: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho trước–sau ghép cặp (05/12/2026), mỗi dòng MỘT người đo hai lần.

    Huyết áp tâm thu lúc vào ~ N(nen; sd_nen), lần sau = lúc vào + N(doi; sd_doi) — hai lần đo tương quan qua trị số
    lúc vào, đúng giả định ghép cặp của bộ tính G3 (McNemar: tỷ lệ cặp bất tương hợp sinh từ chính cấu trúc này); số
    nguyên, ép vào `khoang`. Kiểm soát = trị số < `nguong` ở từng lần đo (dữ liệu không tự mâu thuẫn). Đúng
    `so_mat_dau` người (chọn ngẫu nhiên) không đo được lần sau: cột theo dõi = 0, hai cột lần sau để trống (logic
    nhánh của bộ biến ẩn câu hỏi); người còn lại cột theo dõi = 1. Không dùng lâm sàng."""
    lo, hi = (int(v) for v in ts["khoang"])
    nguong = float(ts["nguong"])
    mat = set(rng.sample(range(len(rows)), min(int(ts.get("so_mat_dau") or 0), len(rows))))
    for i, r in enumerate(rows):
        h0 = min(max(int(round(rng.gauss(float(ts["nen"]), float(ts["sd_nen"])))), lo), hi)
        h1 = min(max(int(round(h0 + rng.gauss(float(ts["doi"]), float(ts["sd_doi"])))), lo), hi)
        r[ts["ha_truoc"]], r[ts["ks_truoc"]] = h0, int(h0 < nguong)
        if i in mat:
            r[ts["theo_doi"]], r[ts["ha_sau"]], r[ts["ks_sau"]] = 0, None, None
        else:
            r[ts["theo_doi"]], r[ts["ha_sau"]], r[ts["ks_sau"]] = 1, h1, int(h1 < nguong)


def _sinh_do_lap(rows: List[Dict[str, Any]], dl: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho RCT đo lặp dạng RỘNG (06/12/2026), mỗi dòng MỘT người, một cột cho mỗi mốc đo.

    Nhóm (`pn`: 1 = can thiệp, 0 = chứng) cân bằng 1:1 rồi xáo. Mô hình hệ số chặn ngẫu nhiên — đúng cấu trúc đối xứng
    phức hợp mà bộ tính G3 (Heo & Leon, `co_mau_bien_the._tinh_do_lap`) giả định với ρ = sd_giua² / (sd_giua² +
    sd_trong²): Y_ij = nền + độc_chung·t_j + hiệu_độ_dốc·nhóm·t_j + b_i + e_ij, b_i ~ N(0, sd_giua), e_ij ~ N(0,
    sd_trong); số nguyên, ép vào `khoang`. Bỏ cuộc ĐƠN ĐIỆU: đúng round(bo_cuoc·n) người (chọn ngẫu nhiên) dừng sau một
    mốc trước mốc cuối (chọn đều) — các mốc sau để trống; cột `theo_doi` ghi mốc cuối cùng đo được (logic nhánh của bộ
    biến ẩn các lần đo sau). Lần đo đầu (trước ngẫu nhiên hoá) luôn có. Không dùng lâm sàng."""
    cot = list(dl["cot"])
    moc = [float(x) for x in dl["moc"]]
    lo, hi = (int(v) for v in dl["khoang"])
    n = len(rows)
    nhom = [k % 2 for k in range(n)]
    rng.shuffle(nhom)
    bo = set(rng.sample(range(n), min(n, round(float(dl.get("bo_cuoc") or 0.0) * n))))
    for i, (r, g) in enumerate(zip(rows, nhom)):
        r[pn] = g
        b = rng.gauss(0, float(dl["sd_giua"]))
        cuoi = rng.randrange(len(cot) - 1) if i in bo else len(cot) - 1
        for j, (c, t) in enumerate(zip(cot, moc)):
            if j > cuoi:
                r[c] = None
                continue
            y = (float(dl["nen"]) + float(dl["doc_chung"]) * t + float(dl["hieu_doc"]) * g * t + b
                 + rng.gauss(0, float(dl["sd_trong"])))
            r[c] = int(min(max(round(y), lo), hi))
        r[dl["theo_doi"]] = int(moc[cuoi])


def _sinh_canh_tranh(rows: List[Dict[str, Any]], ct: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho thuần tập có NGUY CƠ CẠNH TRANH (06/12/2026), mỗi dòng MỘT người.

    Sinh ĐÚNG mô hình hazard dưới phân phối tỷ lệ của Fine & Gray 1999 (thiết kế mô phỏng §5 của bài): tỷ lệ mắc tích
    luỹ biến cố quan tâm F₁(t | x) = 1 − [1 − q·(1 − e^(−t/τ))]^(SHR^x), τ = `toi_da`, q chọn để F₁(τ | 0) = `cif0`.
    Loại biến cố: 1 với xác suất F₁(∞ | x) = 1 − (1 − q)^(SHR^x) — thời gian rút từ phân phối có điều kiện
    F₁(t | x)/F₁(∞ | x) (nghịch đảo dạng đóng); còn lại là biến cố cạnh tranh, thời gian mũ với tốc độ λ₂ chọn để tỷ lệ
    tử vong trong τ tháng ở nhóm không phơi nhiễm ≈ `chet`. Kiểm duyệt hành chính ở τ; `mat_dau` người (chọn ngẫu
    nhiên) mất dấu ở thời điểm đều trong (1, τ). Thời gian làm tròn 0,1 tháng (≥ 0,1); mã sự kiện 0 kiểm duyệt · 1
    quan tâm · 2 cạnh tranh. Phơi nhiễm `pn` giữ như bộ sinh chung. Không dùng lâm sàng."""
    tau = float(ct.get("toi_da") or 36)
    shr = float(ct["shr"])
    q = float(ct["cif0"]) / (1 - math.exp(-1.0))
    lam2 = -math.log(1 - float(ct["chet"]) / (1 - q)) / tau
    n = len(rows)
    mat = set(rng.sample(range(n), min(n, round(float(ct.get("mat_dau") or 0.0) * n))))
    for i, r in enumerate(rows):
        h = shr ** (1 if r.get(pn) else 0)
        f_vo_han = 1 - (1 - q) ** h
        if rng.random() < f_vo_han:
            u = rng.random()
            x = (1 - (1 - u * f_vo_han) ** (1 / h)) / q
            t, loai = -tau * math.log(max(1e-12, 1 - x)), 1
        else:
            t, loai = rng.expovariate(lam2), 2
        c = rng.uniform(1, tau) if i in mat else tau
        if t > c:
            t, loai = c, 0
        r[ct["thoi_gian"]] = max(0.1, round(t, 1))
        r[ct["su_kien"]] = loai


def _sinh_ca_thuan_tap(rows: List[Dict[str, Any]], ctt: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho thiết kế CA–THUẦN TẬP (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 8/23). Sửa tại chỗ.

    `rows` vào là TOÀN thuần tập nguồn N = `n_thuan_tap` người (sinh_du_lieu đã đặt N thay cho cỡ mẫu G3). Phơi nhiễm
    `pn` Bernoulli(`ty_le_nhom`); kiểm duyệt hành chính ở τ = `toi_da` tháng, `mat_dau` người (chọn ngẫu nhiên) mất dấu
    ở thời điểm đều trong (1, τ). Thời gian đến biến cố mũ với hazard λᵢ = λ₀·HR^xᵢ·exp(Σ βₖ(zₖᵢ − z̄ₖ)) (`he_so` trên
    các hiệp biến có trong dữ liệu; phơi nhiễm độc lập hiệp biến ⇒ HR có điều kiện = `hr`), λ₀ chọn bằng chia đôi để
    tỷ lệ người CÓ biến cố quan sát được trong thuần tập đúng `p_d` (giả định G3 của Hu 2014). Tiểu thuần tập: mẫu ngẫu
    nhiên đơn đúng `n_tieu` người từ toàn thuần tập, không phụ thuộc biến cố (gồm cả người về sau thành ca). Chỉ giữ
    tiểu thuần tập ∪ mọi ca — đúng tập người được đo phơi nhiễm của thiết kế; cờ `tieu_thuan_tap` 1/0; mã người đánh lại
    từ R0001. Thời gian làm tròn 0,1 tháng (≥ 0,1). Không dùng lâm sàng."""
    tau = float(ctt.get("toi_da") or 36)
    hr, p_d = float(ctt["hr"]), float(ctt["p_d"])
    n = len(rows)
    gam = float(ctt["ty_le_nhom"])
    for r in rows:
        r[pn] = 1 if rng.random() < gam else 0
    mat = set(rng.sample(range(n), min(n, round(float(ctt.get("mat_dau") or 0.0) * n))))
    c = [rng.uniform(1, tau) if i in mat else tau for i in range(n)]
    hs = {k: float(b) for k, b in (ctt.get("he_so") or {}).items() if all(isinstance(r.get(k), (int, float))
                                                                          for r in rows)}
    tam = {k: sum(float(r[k]) for r in rows) / n for k in hs}
    tuong_doi = [hr ** (1 if r[pn] else 0) * math.exp(sum(b * (float(r[k]) - tam[k]) for k, b in hs.items()))
                 for r in rows]

    def _ty_le(lam0: float) -> float:
        return sum(1 - math.exp(-lam0 * h * ci) for h, ci in zip(tuong_doi, c)) / n

    duoi, tren = 0.0, 1.0
    while _ty_le(tren) < p_d:
        tren *= 2
    for _ in range(200):
        giua = (duoi + tren) / 2
        duoi, tren = (giua, tren) if _ty_le(giua) < p_d else (duoi, giua)
    lam0 = (duoi + tren) / 2
    su_kien = []
    for r, h, ci in zip(rows, tuong_doi, c):
        t = rng.expovariate(lam0 * h)
        su_kien.append(int(t <= ci))
        r[ctt["thoi_gian"]] = max(0.1, round(min(t, ci), 1))
        r[ctt["bien_co"]] = su_kien[-1]
    tieu = set(rng.sample(range(n), min(n, int(ctt["n_tieu"]))))
    giu = []
    for i, r in enumerate(rows):
        r[ctt["tieu_thuan_tap"]] = 1 if i in tieu else 0
        if i in tieu or su_kien[i]:
            giu.append(r)
    rows[:] = giu
    for i, r in enumerate(rows):
        for ten in ("record_id", "ma_nguoi_tham_gia"):
            if ten in r:
                r[ten] = f"R{i + 1:04d}"


def _sinh_sccs(rows: List[Dict[str, Any]], sc: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho CHUỖI CA TỰ ĐỐI CHỨNG (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 10/23). Sửa tại chỗ.

    Mỗi dòng MỘT ca có phơi nhiễm bắt đầu trong giai đoạn quan sát. Giai đoạn quan sát T = `quan_sat` ngày (định trước,
    như nhau mọi ca, không phụ thuộc biến cố); ngày bắt đầu phơi nhiễm e đều trong [`e_min`, `e_max`] (khai sao cho
    cửa sổ nguy cơ và cửa sổ trước nằm trọn trong giai đoạn quan sát); ngày biến cố d rút theo đúng mô hình SCCS lấy
    điều kiện một biến cố mỗi ca (Farrington 1995): P(d) ∝ `irr` nếu e + `cua_so_dau` ≤ d ≤ e + `cua_so_cuoi`, ∝
    `irr_truoc` nếu d thuộc `truoc` ngày ngay trước e, ∝ 1 ở ngày khác (tỷ suất nền không đổi trong giai đoạn quan
    sát). Không dùng lâm sàng."""
    T = int(sc["quan_sat"])
    a, b = int(sc["cua_so_dau"]), int(sc["cua_so_cuoi"])
    rho, rho_tr, w = float(sc["irr"]), float(sc.get("irr_truoc") or 1.0), int(sc.get("truoc") or 0)
    lo, hi = int(sc["e_min"]), int(sc["e_max"])
    ngay = range(1, T + 1)
    for r in rows:
        e = rng.randint(lo, hi)
        trong = [rho if e + a <= d <= e + b else rho_tr if e - w <= d <= e - 1 else 1.0 for d in ngay]
        r[sc["cot_quan_sat"]] = T
        r[sc["cot_phoi_nhiem"]] = e
        r[sc["cot_bien_co"]] = rng.choices(ngay, weights=trong)[0]


def _sinh_sinh_thai(rows: List[Dict[str, Any]], st: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho NGHIÊN CỨU SINH THÁI (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 11/23). Sửa tại chỗ.

    Mỗi dòng MỘT khu vực. Dân số đích Nᵢ đều trong [`dan_min`, `dan_max`]; số ca kỳ vọng chuẩn hoá gián tiếp Eᵢ = Nᵢ ×
    `so_nam` × `ty_suat_chuan` (làm tròn 2 chữ số); phơi nhiễm khu vực xᵢ ~ N(`tb_x`, `sd_x`) cắt trong [`x_min`,
    `x_max`]; hai hiệp biến khu vực tương quan dương với phơi nhiễm (hệ số `he_so_hiep_bien`: (trung bình, độ dốc
    theo x, độ lệch chuẩn, sàn)). Số ca sinh ĐÚNG mô hình NB2 mà bộ máy G6 (`mo_hinh_sinh_thai`) ước lượng và bộ tính G3
    (Lyles 2007) giả định: γᵢ ~ Gamma(1/α, α), Yᵢ | γᵢ ~ Poisson(Eᵢ·exp(β₁(xᵢ − tb_x) + Σ γₖ(zₖᵢ − z̄ₖ))·γᵢ),
    β₁ = ln(`rr`)/`delta`, α = `qua_phan_tan`. Không dùng lâm sàng."""
    b1 = math.log(float(st["rr"])) / float(st["delta"])
    tb, sd = float(st["tb_x"]), float(st["sd_x"])
    lo, hi = float(st["x_min"]), float(st["x_max"])
    a = float(st["qua_phan_tan"])
    hs = {k: tuple(float(v) for v in t) for k, t in dict(st["he_so_hiep_bien"]).items()}
    gk = {k: float(v) for k, v in dict(st.get("he_so_ket_cuc") or {}).items()}
    for r in rows:
        dan = rng.randint(int(st["dan_min"]), int(st["dan_max"]))
        e = round(dan * float(st["so_nam"]) * float(st["ty_suat_chuan"]), 2)
        x = min(hi, max(lo, rng.gauss(tb, sd)))
        lp = b1 * (x - tb)
        for k, (m, doc, s_, san) in hs.items():
            z = max(san, m + doc * (x - tb) + rng.gauss(0, s_))
            r[k] = round(z, 1)
            lp += gk.get(k, 0.0) * (r[k] - m)
        gamma = rng.gammavariate(1 / a, a) if a > 0 else 1.0
        r[st["cot_dan_so"]] = dan
        r[st["cot_ky_vong"]] = e
        r[st["cot_phoi_nhiem"]] = round(x, 1)
        r[st["cot_ket_cuc"]] = _poisson(rng, e * math.exp(lp) * gamma)


def _sinh_di_truyen(rows: List[Dict[str, Any]], dt: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho NGHIÊN CỨU LIÊN QUAN DI TRUYỀN (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 12/23).
    Sửa tại chỗ.

    Mỗi dòng MỘT người đã có sẵn nhóm bệnh–chứng (`cot_nhom`: 1 = ca, 0 = chứng) do khuôn bệnh–chứng sinh. Kiểu gen
    (`cot_kieu_gen`: số bản sao alen thứ yếu 0/1/2) rút theo ĐÚNG phân bố mà bộ tính G3
    (`co_mau_bien_the.co_mau_di_truyen`, Slager & Schaid 2001) giả định — một nguồn sự thật cho cả hai: tần số kiểu gen
    ở nhóm CHỨNG theo Wright với hệ số nội phối F (`hwe_f`; 0 ⇒ đúng cân bằng Hardy–Weinberg), ở nhóm CA tỷ lệ với
    qᵢ·OR^i (mô hình log-cộng tính, `or_moi_alen`). Không dùng lâm sàng."""
    import co_mau_bien_the as CM  # noqa: PLC0415 — bộ tính G3 là nguồn của tần số kiểu gen

    q = CM.tan_so_kieu_gen_chung(float(dt["maf"]), float(dt.get("hwe_f") or 0.0))
    pc = CM.tan_so_kieu_gen_ca(q, float(dt["or_moi_alen"]))
    nh, cot = str(dt["cot_nhom"]), str(dt["cot_kieu_gen"])
    cot_dt, ty_le = dt.get("cot_dan_toc"), float(dt.get("ty_le_kinh") or 0.0)
    for r in rows:
        v = str(r.get(nh, "")).strip()
        ca = v in ("1", "1.0") or v.lower() in ("ca", "case")
        r[cot] = rng.choices((0, 1, 2), weights=(pc if ca else q))[0]
        if cot_dt:  # dân tộc tự khai — rút ĐỘC LẬP với nhóm và với kiểu gen (ghép theo dân tộc ⇒ cùng phân bố hai nhóm)
            r[str(cot_dt)] = 1 if rng.random() < ty_le else 0


def _sinh_giai_thua(rows: List[Dict[str, Any]], gt: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho THỬ NGHIỆM GIAI THỪA 2 × 2 (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 13/23). Sửa
    tại chỗ.

    Mỗi dòng MỘT người. Bốn nhóm điều trị (A, B) ∈ {0, 1}² cân bằng 1:1:1:1 rồi xáo (phân bổ MỘT lần cho cả hai yếu
    tố). Giá trị nền X ~ N(`nen_tb`, `nen_sd`) cắt cụt trong `khoang_nen` bằng rút lại (không dồn ở biên). Kết cục
    Y = `kq_tb` + ρ(X − `nen_tb`) + βA·A + βB·B + βAB·A·B + e, e ~ N(0, `sd_du`) — đúng mô hình tuyến tính có tương
    tác mà bộ máy G6 (`mo_hinh_giai_thua`) ước lượng; βAB = `tuong_tac` (0 ⇒ đúng giả định không tương tác của cỡ mẫu
    G3 `co_mau_bien_the.co_mau_giai_thua`). Làm tròn số nguyên, ép vào `khoang_kq`. Không dùng lâm sàng."""
    ca, cb, cn, ck = (str(gt[k]) for k in ("cot_a", "cot_b", "cot_nen", "cot_kq"))
    nen_tb, nen_sd = float(gt["nen_tb"]), float(gt["nen_sd"])
    lo_n, hi_n = (float(x) for x in gt["khoang_nen"])
    lo_k, hi_k = (float(x) for x in gt["khoang_kq"])
    rho, sd_du = float(gt["rho"]), float(gt["sd_du"])
    ba, bb, bab = float(gt["hieu_a"]), float(gt["hieu_b"]), float(gt.get("tuong_tac") or 0.0)
    o = [k % 4 for k in range(len(rows))]
    rng.shuffle(o)
    for r, m in zip(rows, o):
        a, b = m // 2, m % 2
        r[ca], r[cb] = a, b
        x0 = rng.gauss(nen_tb, nen_sd)
        while not lo_n <= x0 <= hi_n:
            x0 = rng.gauss(nen_tb, nen_sd)
        r[cn] = int(round(x0))
        y = float(gt["kq_tb"]) + rho * (r[cn] - nen_tb) + ba * a + bb * b + bab * a * b + rng.gauss(0, sd_du)
        r[ck] = int(min(max(round(y), lo_k), hi_k))


def _sinh_so_do(rows: List[Dict[str, Any]], sd: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho kết cục là SỐ ĐO có giá trị nền, so hai nhóm (27/12/2026). Sửa tại chỗ, mỗi dòng MỘT người;
    nhóm `pn` đã sinh theo thiết kế (1:1 ở thử nghiệm, theo tỷ lệ phơi nhiễm ở thuần tập).

    Giá trị nền X = `nen["tb"]` + Σ a·(h − mốc) + N(0, `nen["sd"]`), cắt cụt trong `nen["khoang"]` bằng rút lại (không
    dồn ở biên); `nen["theo"]` = {biến: (a, mốc)} có thể chứa cả biến nhóm khi hai nhóm của thuần tập khác nhau từ đầu.
    Kết cục Y = `kq["tb"]` + Σ b·(h − mốc) + `kq["hieu"]`·nhóm + N(0, `kq["sd_du"]`), h gồm cả X — đúng mô hình hồi quy
    tuyến tính hiệu chỉnh giá trị nền mà khâu phân tích ước lượng. Làm tròn `so_le` chữ số thập phân, ép vào khoảng.
    `khoang_cach` (tuỳ chọn): số tháng giữa hai lần đo. `mat_dau` (tuỳ chọn): {"co": cột cờ, "ty_le"} — cờ 0 thì ô kết
    cục để trống như người không quay lại đo. Không dùng lâm sàng."""
    le = int(sd.get("so_le") or 0)

    def tron(x: float) -> Any:
        return int(round(x)) if le == 0 else round(x, le)

    def cong(theo: Mapping[str, Sequence[float]], r: Mapping[str, Any]) -> float:
        return sum(float(b) * (float(r[h]) - float(moc)) for h, (b, moc) in theo.items())

    nen, kq, kc, md = sd["nen"], sd["kq"], sd.get("khoang_cach"), sd.get("mat_dau")
    lo_n, hi_n = (float(x) for x in nen["khoang"])
    lo_k, hi_k = (float(x) for x in kq["khoang"])
    for r in rows:
        tam = float(nen["tb"]) + cong(nen.get("theo") or {}, r)
        x0 = rng.gauss(tam, float(nen["sd"]))
        while not lo_n <= x0 <= hi_n:
            x0 = rng.gauss(tam, float(nen["sd"]))
        r[nen["cot"]] = tron(x0)
        y = (float(kq["tb"]) + cong(kq.get("theo") or {}, r) + float(kq["hieu"]) * (1 if r[pn] else 0)
             + rng.gauss(0, float(kq["sd_du"])))
        r[kq["cot"]] = tron(min(max(y, lo_k), hi_k))
        if kc:
            lo, hi = (int(x) for x in kc["khoang"])
            r[kc["cot"]] = min(max(int(round(rng.gauss(float(kc["tb"]), float(kc["sd"])))), lo), hi)
        if md:
            r[md["co"]] = 1 - _bern(rng, float(md["ty_le"]))
            if not r[md["co"]]:
                r[kq["cot"]] = None


def _sinh_diem_xu_huong(rows: List[Dict[str, Any]], dx: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho thuần tập có NHIỄU DO CHỈ ĐỊNH, phân tích bằng điểm xu hướng IPTW (06/12/2026), mỗi dòng MỘT
    người. Sinh LẠI nhóm `nhom` và kết cục nhị phân `ket_cuc` từ các hiệp biến đã sinh (giữ nguyên hiệp biến):
    điểm xu hướng logit e = a₀ + Σ βₖ(xₖ − x̄ₖ) (`he_so_xu_huong`; a₀ chọn bằng Newton để trung bình e của mẫu đúng
    `ty_le_dieu_tri`); nguy cơ kết cục theo mô hình log-risk p = b₀·exp(Σ γₖ(xₖ − x̄ₖ))·RR^nhóm (`he_so_ket_cuc`; b₀
    chọn để nguy cơ trung bình khi KHÔNG điều trị đúng `p0`, chặn trên 0,95). Không có tương tác nhóm × hiệp biến ⇒ RR
    có điều kiện = RR biên = `rr`; hiệu nguy cơ ATE của mẫu = (rr − 1)·p0. Hiệp biến cùng chiều ở hai mô hình ⇒ RR thô
    lệch lên (người dễ được điều trị cũng dễ có kết cục) — IPTW phải kéo về `rr`. Không dùng lâm sàng."""
    nhom, kc = dx["nhom"], dx["ket_cuc"]
    hx, hk = dict(dx["he_so_xu_huong"]), dict(dx["he_so_ket_cuc"])
    n = len(rows)
    tam = {k: sum(float(r[k]) for r in rows) / n for k in set(hx) | set(hk)}
    lp_x = [sum(b * (float(r[k]) - tam[k]) for k, b in hx.items()) for r in rows]
    lp_k = [sum(g * (float(r[k]) - tam[k]) for k, g in hk.items()) for r in rows]
    pi = float(dx["ty_le_dieu_tri"])
    a0 = math.log(pi / (1 - pi))
    for _ in range(100):
        e = [1 / (1 + math.exp(-(a0 + x))) for x in lp_x]
        buoc = (sum(e) / n - pi) / (sum(ei * (1 - ei) for ei in e) / n)
        a0 -= buoc
        if abs(buoc) < 1e-12:
            break
    b0 = float(dx["p0"]) / (sum(math.exp(x) for x in lp_k) / n)
    rr = float(dx["rr"])
    for r, lx, lk in zip(rows, lp_x, lp_k):
        r[nhom] = 1 if rng.random() < 1 / (1 + math.exp(-(a0 + lx))) else 0
        r[kc] = 1 if rng.random() < min(0.95, b0 * math.exp(lk) * (rr if r[nhom] else 1.0)) else 0


def _poisson(rng: random.Random, lam: float) -> int:
    """Số đếm Poisson(λ) bằng đếm số lần đến của quá trình Poisson trong khoảng dài λ (khoảng cách giữa hai lần đến ~
    mũ(1)) — chính xác, O(λ); λ của bộ sinh kết cục đếm vài chục nên đủ nhanh, không cần numpy."""
    k, t = 0, rng.expovariate(1.0)
    while t <= lam:
        k += 1
        t += rng.expovariate(1.0)
    return k


def _sinh_nhi_thuc_am(rows: List[Dict[str, Any]], nb: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho RCT kết cục ĐẾM phân tích bằng hồi quy nhị thức âm (06/12/2026), mỗi dòng MỘT người.

    Nhóm (`pn`: 1 = can thiệp, 0 = chứng) cân bằng 1:1 rồi xáo. Thời gian theo dõi: `toi_da` ngày, trừ đúng
    round(bo_cuoc·n) người (chọn ngẫu nhiên) ngừng ở ngày đều trong [bo_cuoc_som, toi_da) — cột `hoan_thanh` 1/0.
    Kết cục sinh ĐÚNG mô hình NB2 mà bộ máy G6 ước lượng và bộ tính G3 (Zhu & Lakkis 2014) giả định: γᵢ ~ Gamma(1/k,
    k) (trung bình 1, phương sai k), Yᵢ | γᵢ ~ Poisson(r₀·IRR^nhóm·tᵢ·γᵢ) ⇒ Var(Yᵢ) = μᵢ + k·μᵢ² (k = α = 1/θ của
    MASS::glm.nb). Số biến cố là số LIỀU bỏ lỡ của phác đồ một liều mỗi ngày nên không vượt số ngày theo dõi (chặn —
    với r₀ = 0,10, k = 1 xác suất chạm chặn cỡ 1e-5, không làm lệch phân phối). Hiệp biến không vào mô hình sinh (thử
    nghiệm ngẫu nhiên: hiệu chỉnh chỉ tăng độ chính xác). Không dùng lâm sàng."""
    n = len(rows)
    nhom = [i % 2 for i in range(n)]
    rng.shuffle(nhom)
    toi_da = int(nb["toi_da"])
    som = int(nb.get("bo_cuoc_som") or 1)
    bo = set(rng.sample(range(n), min(n, round(float(nb.get("bo_cuoc") or 0.0) * n))))
    r0, irr, k = float(nb["r0"]), float(nb["irr"]), float(nb["k"])
    for i, (r, g) in enumerate(zip(rows, nhom)):
        r[pn] = g
        t = rng.randrange(som, toi_da) if i in bo else toi_da
        gamma = rng.gammavariate(1 / k, k) if k > 0 else 1.0
        r[nb["thoi_gian"]] = t
        r[nb["ket_cuc"]] = min(t, _poisson(rng, r0 * (irr if g else 1.0) * t * gamma))
        if nb.get("hoan_thanh"):
            r[nb["hoan_thanh"]] = 0 if i in bo else 1


def _sinh_dong_thuan(rows: List[Dict[str, Any]], dt: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho nghiên cứu ĐỒNG THUẬN hai phương pháp đo (06/12/2026), mỗi dòng MỘT người đo bằng cả hai.

    Giá trị thật Tᵢ ~ N(tb_that, sd_that) cắt trong [min_that, max_that] (phủ phạm vi đo — người tuyển liên tiếp).
    Phương pháp so sánh Bᵢ = làm tròn(Tᵢ + e_bᵢ); phương pháp cần đánh giá Aᵢ = làm tròn(Tᵢ + chech + e_aᵢ), e_a, e_b ~
    N(0, s) độc lập. Hiệu Aᵢ − Bᵢ có trung bình `chech` (độ chệch Bland–Altman) và độ lệch chuẩn ĐÚNG `sd_hieu` sau làm
    tròn: mỗi lần làm tròn đến số nguyên cộng phương sai 1/12 ⇒ 2s² + 2/12 = sd_hieu² ⇒ s = √((sd_hieu² − 1/6) / 2).
    Không chệch tỷ lệ (sai số không phụ thuộc mức giá trị) ⇒ đúng giả định của bộ tính Lu 2016 (PMID 27838682) mà G3
    dùng. Không dữ liệu thiếu (máy báo lỗi thì đo lại tại chỗ). Không dùng lâm sàng."""
    s2 = (float(dt["sd_hieu"]) ** 2 - 1 / 6) / 2
    s = math.sqrt(s2) if s2 > 0 else 0.0
    tb, sd = float(dt["tb_that"]), float(dt["sd_that"])
    lo, hi = float(dt["min_that"]), float(dt["max_that"])
    mu = float(dt.get("chech") or 0.0)
    for r in rows:
        t = min(hi, max(lo, rng.gauss(tb, sd)))
        r[dt["phuong_phap_b"]] = int(round(t + rng.gauss(0, s)))
        r[dt["phuong_phap_a"]] = int(round(t + mu + rng.gauss(0, s)))


def _sinh_mot_nhanh(rows: List[Dict[str, Any]], mn: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho thử nghiệm MỘT NHÁNH hai giai đoạn Simon (08/12/2026), mỗi dòng MỘT người.

    `n1` dòng đầu là giai đoạn 1, các dòng sau giai đoạn 2 (tuyển nối tiếp). Huyết áp tâm thu lúc vào ~ N(nen; sd_nen)
    rút lại tới khi ≥ `nguong` (tiêu chuẩn chọn: chưa kiểm soát); tháng 6 = lúc vào + N(doi; sd_doi), số nguyên ép vào
    `khoang`. Đúng round(n × ty_le_mat_dau) người (chọn ngẫu nhiên) không đo được tháng 6: cột theo dõi = 0, hai cột
    tháng 6 trống (logic nhánh), đáp ứng = 0 theo định nghĩa kết cục (quy ước ITT của thiết kế Simon). Người còn lại
    đáp ứng = 1 khi trị số tháng 6 < `nguong` (dữ liệu không tự mâu thuẫn). Áp ĐÚNG quy tắc dừng của thiết kế: số đáp
    ứng giai đoạn 1 ≤ `r1` ⇒ thử nghiệm dừng, bỏ các dòng giai đoạn 2 (không tuyển tiếp). Không dùng lâm sàng."""
    lo, hi = (int(v) for v in mn["khoang"])
    nguong, n1 = int(mn["nguong"]), int(mn["n1"])
    mat = set(rng.sample(range(len(rows)), min(len(rows), round(float(mn.get("ty_le_mat_dau") or 0) * len(rows)))))
    for i, r in enumerate(rows):
        h0 = int(round(rng.gauss(float(mn["nen"]), float(mn["sd_nen"]))))
        while h0 < nguong:
            h0 = int(round(rng.gauss(float(mn["nen"]), float(mn["sd_nen"]))))
        h0 = min(h0, hi)
        h1 = min(max(int(round(h0 + rng.gauss(float(mn["doi"]), float(mn["sd_doi"])))), lo), hi)
        r[mn["giai_doan"]], r[mn["ha_vao"]] = (1 if i < n1 else 2), h0
        if i in mat:
            r[mn["theo_doi"]], r[mn["ha_sau"]], r[mn["dap_ung"]] = 0, None, 0
        else:
            r[mn["theo_doi"]], r[mn["ha_sau"]], r[mn["dap_ung"]] = 1, h1, int(h1 < nguong)
    if mn.get("ngay_vao"):  # tuyển nối tiếp: ngày vào tăng theo thứ tự tuyển (giai đoạn 2 sau giai đoạn 1)
        ngay = sorted(str(r[mn["ngay_vao"]]) for r in rows if r.get(mn["ngay_vao"]))
        for r, d in zip((r for r in rows if r.get(mn["ngay_vao"])), ngay):
            r[mn["ngay_vao"]] = d
    if sum(int(r[mn["dap_ung"]]) for r in rows[:n1]) <= int(mn["r1"]):
        del rows[n1:]


def _sinh_thi_diem(rows: List[Dict[str, Any]], td: Mapping[str, Any], pn: str, rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI (15/12/2026), mỗi dòng MỘT người đã ngẫu nhiên hoá.

    Nhóm phân bổ xen kẽ 1:1 rồi xáo (khối cân bằng). Đúng round(n × (1 − giu_chan)) người (chọn ngẫu nhiên) không ở lại
    tới mốc đánh giá: cột giữ chân = 0, cột đủ dữ liệu và mọi cột của `mat_khi_khong_giu` để trống (logic nhánh chỉ hỏi
    người ở lại — điền 0 làm cổng nhập liệu báo «có giá trị dù logic nhánh đang ẩn câu này»). Người ở
    lại: tuân thủ ~ Bernoulli(`tuan_thu`) chỉ ở nhóm can thiệp (nhóm chứng không nhận can thiệp ⇒ trống); đủ dữ liệu
    kết cục ~ Bernoulli(`du_du_lieu`), thiếu ⇒ cột kết cục trống. Kết cục lâm sàng ~ Bernoulli(p theo nhóm) và huyết áp
    tâm thu khớp kết cục (< `nguong` khi đạt). Không dùng lâm sàng."""
    n = len(rows)
    nhom = [k % 2 for k in range(n)]
    rng.shuffle(nhom)
    mat = set(rng.sample(range(n), min(n, round((1 - float(td["giu_chan"])) * n))))
    kc, ha, nguong = td["ket_cuc"], td.get("ha"), int(td.get("nguong") or 140)
    for i, r in enumerate(rows):
        r[pn] = nhom[i]
        if i in mat:
            r[td["cot_giu_chan"]], r[td["cot_du_du_lieu"]] = 0, None
            for c in td.get("mat_khi_khong_giu") or ():
                r[c] = None
            continue
        r[td["cot_giu_chan"]] = 1
        r[td["cot_tuan_thu"]] = _bern(rng, float(td["tuan_thu"])) if r[pn] else None
        du = _bern(rng, float(td["du_du_lieu"]))
        r[td["cot_du_du_lieu"]] = du
        if not du:
            r[kc] = None
            if ha:
                r[ha] = None
            continue
        r[kc] = _bern(rng, float(td["p_nhom"][str(r[pn])]))
        if ha:
            r[ha] = rng.randint(112, nguong - 1) if r[kc] else rng.randint(nguong, 172)


def _sinh_ban_thuc_nghiem(rows: List[Dict[str, Any]], bt: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho can thiệp có nhóm chứng KHÔNG ngẫu nhiên (06/12/2026), mỗi dòng MỘT người.

    Tuần vào ~ đều 1…`so_tuan`; nhóm = tuần lẻ (chương trình) / tuần chẵn (chăm sóc thường quy); ngày vào nằm trong
    tuần đó. Huyết áp tâm thu lúc vào ~ N(nen + lech_nen × nhóm; sd_nen) cắt dưới ở `nguong` bằng rút lại (tiêu chuẩn
    chọn ≥ ngưỡng) — `lech_nen` mô phỏng chọn người có chủ đích khi phân nhóm đoán trước được (ROBINS-I miền 1). Kiểm
    soát tháng 6 ~ Bernoulli(logit⁻¹(logit(p_nhóm) − he_so_nen × (huyết áp lúc vào − nen))) với p_nhóm = p0 hoặc
    p0 × rr. Mốc trừ là mức nền CHUNG `nen`, không phải trung bình của từng nhóm: trừ theo nhóm thì độ lệch nền giữa
    hai nhóm bị triệt tiêu khỏi kết cục (huyết áp lúc vào chỉ tiên lượng TRONG nhóm, không gây nhiễu) — trừ theo mốc
    chung thì huyết áp lúc vào vừa lệch giữa hai nhóm vừa tiên lượng kết cục ⇒ biến nhiễu thật, so sánh thô kéo hiệu
    về phía không so với mô hình hiệu chỉnh. Huyết áp tháng 6 khớp kết cục (< ngưỡng khi đạt). Đúng
    round(n × bo_cuoc) người (chọn ngẫu nhiên) mất dấu: cột theo dõi = 0, hai cột tháng 6 để trống (logic nhánh).
    Không dùng lâm sàng."""
    lo, hi = (int(v) for v in bt["khoang"])
    nguong = int(bt["nguong"])
    p0 = float(bt["p0"])
    p1 = min(0.95, p0 * float(bt["rr"]))
    b = float(bt["he_so_nen"])
    so_tuan = int(bt["so_tuan"])
    mat = set(rng.sample(range(len(rows)), min(int(round(len(rows) * float(bt.get("bo_cuoc") or 0))), len(rows))))
    bat_dau = date.fromisoformat(bt.get("bat_dau") or "2027-04-05")
    for i, r in enumerate(rows):
        tuan = rng.randint(1, so_tuan)
        nhom = tuan % 2
        tb = float(bt["nen"]) + float(bt["lech_nen"]) * nhom
        h0 = int(round(rng.gauss(tb, float(bt["sd_nen"]))))
        while not (max(lo, nguong) <= h0 <= hi):
            h0 = int(round(rng.gauss(tb, float(bt["sd_nen"]))))
        p = p1 if nhom else p0
        lg = math.log(p / (1 - p)) - b * (h0 - float(bt["nen"]))
        ks = _bern(rng, 1 / (1 + math.exp(-lg)))
        r[bt["tuan"]], r[bt["nhom"]], r[bt["ha_vao"]] = tuan, nhom, h0
        r[bt["ngay"]] = (bat_dau + timedelta(days=7 * (tuan - 1) + rng.randint(0, 4))).isoformat()
        if i in mat:
            r[bt["theo_doi"]], r[bt["ha_sau"]], r[bt["ks_sau"]] = 0, None, None
        else:
            r[bt["theo_doi"]], r[bt["ks_sau"]] = 1, ks
            r[bt["ha_sau"]] = rng.randint(max(lo, 110), nguong - 1) if ks else rng.randint(nguong, min(hi, 175))


def _sinh_pls_sem(rows: List[Dict[str, Any]], ps: Mapping[str, Any], rng: random.Random) -> None:
    """Dữ liệu MÔ PHỎNG cho kịch bản PLS-SEM (23/11/2026): biến tiềm ẩn chuẩn hoá theo mô hình cấu trúc khai ở `ps` —
    cấu trúc ngoại sinh tương quan r_ngoai qua một nhân tố chung; cấu trúc cấu tạo (Mode B) = tổ hợp trọng số của chỉ
    báo (chỉ báo tương quan với nhau); cấu trúc nội sinh = Σ β·tiền tố + nhiễu; chỉ báo kết quả (Mode A) = λ·η + nhiễu.
    Mọi chỉ báo quy về thang Likert 1–5 theo ngưỡng `nguong`. Không dùng lâm sàng."""
    nguong = list(ps.get("nguong") or (-1.5, -0.5, 0.5, 1.5))
    r = float(ps.get("r_ngoai") or 0.3)
    dd = list(ps["duong_dan"])  # [[nội sinh, {tiền tố: β}], …] theo thứ tự đệ quy
    noi = {y for y, _b in dd}

    def likert(x: float) -> int:
        return 1 + sum(1 for t in nguong if x > t)

    for row in rows:
        z = rng.gauss(0, 1)
        an: Dict[str, float] = {}
        for c in ps["cau_truc"]:
            if c["ma"] in noi:
                continue
            if c["mode"] == "B":
                rc = float(c.get("r_chi_bao") or 0.3)
                u = rng.gauss(0, 1)
                x = [math.sqrt(r) * z + math.sqrt(1 - r) * (math.sqrt(rc) * u + math.sqrt(1 - rc) * rng.gauss(0, 1))
                     for _ in c["muc"]]
                w = list(c["trong_so"])
                tuong_quan = r + (1 - r) * rc  # tương quan giữa hai chỉ báo cấu tạo
                var = sum(a * a for a in w) + sum(w[i] * w[j] * tuong_quan for i in range(len(w))
                                                  for j in range(len(w)) if i != j)
                an[c["ma"]] = sum(a * b for a, b in zip(w, x)) / math.sqrt(var)
                for m, v in zip(c["muc"], x):
                    row[m] = likert(v)
            else:
                an[c["ma"]] = math.sqrt(r) * z + math.sqrt(1 - r) * rng.gauss(0, 1)
        for y, beta in dd:
            an[y] = sum(b * an[p] for p, b in beta.items()) + float(ps.get("sd_nhieu", 0.8)) * rng.gauss(0, 1)
        for c in ps["cau_truc"]:
            if c["mode"] == "B":
                continue
            lam = float(c.get("tai") or 0.8)
            for m in c["muc"]:
                row[m] = likert(lam * an[c["ma"]] + math.sqrt(1 - lam * lam) * rng.gauss(0, 1))


def _kich_ban_kho() -> Dict[str, Dict[str, Any]]:
    """Sổ biến thể khó (16/11/2026) + kịch bản chân thực (17/11/2026) — nạp khi cần, không nhập vào KICH_BAN của lượt
    giả lập định kỳ."""
    import gia_lap_bien_the_kho as BTK  # noqa: PLC0415
    import gia_lap_chan_thuc as GCT  # noqa: PLC0415

    return {**BTK.kich_ban_kho(), **GCT.kich_ban_chan_thuc()}


def _ma_tran_trich_dan(rows: List[Dict[str, Any]], spec: Mapping[str, Any]) -> None:
    """Tổng quan ô (10/12/2026, YC-06): ma trận trích dẫn MÔ PHỎNG — cột 0/1 «thử nghiệm có trong tổng quan X»; thử
    nghiệm thuộc tổng quan khi năm công bố (trong mã «TNxx-năm») ≤ năm tìm cuối của tổng quan. Tất định, không rút số
    ngẫu nhiên. Tổng quan cuối phải phủ mọi thử nghiệm (đơn vị dữ liệu của tổng quan ô là thử nghiệm CÓ trong ít nhất
    một tổng quan) — khai sai ⇒ dừng ngay, không sinh dữ liệu trái định nghĩa."""
    for r in rows:
        nam = int(str(r["study_id"]).rsplit("-", 1)[-1])
        for cot, nam_tim in spec["cot"]:
            r[cot] = 1 if nam <= int(nam_tim) else 0
        if not any(r[c] for c, _n in spec["cot"]):
            raise ValueError(f"tổng quan ô: thử nghiệm {r['study_id']} không thuộc tổng quan nào")


#: Cặp alen KHÔNG đối xứng (palindrome A/T, C/G bị loại khi hài hoà — luồng chọn SNP của ngẫu nhiên Mendel)
_CAP_ALEN = (("A", "G"), ("G", "A"), ("A", "C"), ("C", "A"), ("G", "T"), ("T", "G"), ("C", "T"), ("T", "C"))


#: |z| tương ứng p = 5 × 10⁻⁸ hai phía (ngưỡng toàn hệ gen)
Z_TOAN_HE_GEN = 5.45


def _sinh_mr(spec: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """10/12/2026 (YC-06 — ngẫu nhiên Mendel hai mẫu): bảng THỐNG KÊ TÓM TẮT MÔ PHỎNG, mỗi dòng một SNP — không có
    người tham gia nên không đi qua vòng sinh theo người (đề tài khai cỡ mẫu GWAS hàng trăm nghìn người).

    Mô hình sinh (alen hiệu ứng = alen tăng phơi nhiễm): tần số alen p ~ U(0,1; 0,5), H = 2p(1 − p); SE SNP–phơi nhiễm
    = 1/√(H·n_X) (phơi nhiễm chuẩn hoá 1 SD); z thật = 5,5 + 1,8·LogNormal(0; 1,1) — đuôi nặng như GWAS thật (vài locus
    hiệu ứng lớn); hạt giống kịch bản cho tổng z²/n_X ≈ 2,6% (G3 khai 2,7% theo Locke 2015). SNP CHỌN THEO β QUAN SÁT
    như GWAS thật: z quan sát chưa đạt ngưỡng toàn hệ gen (|z| ≥ 5,45 ⇔ p < 5 × 10⁻⁸) thì rút lại ⇒ F quan sát ≥ 29,7.
    10/12/2026: bản đầu (z thật = 5,5 + Exp(3,5), chọn theo z THẬT) cho I²GX = 0,875 — vi phạm NOME của MR-Egger
    (Bowden 2016) ⇒ G6 dừng đúng luật; z quan sát lại có thể rơi dưới ngưỡng (không đúng cách chọn công cụ).
    SE SNP–kết cục = SD_Y/√(H·n_Y); đa hiệu ngang α ~ N(0, sd) ở một tỷ lệ SNP định trước; β quan sát = giá trị thật +
    sai số N(0, SE). Hiệu ứng nhân quả, cỡ mẫu hai GWAS, SD kết cục, tỷ lệ và độ lớn đa hiệu do kịch bản khai. Alen rút
    bằng bộ số ngẫu nhiên RIÊNG (hạt giống + 1) ⇒ không xê dịch số của β/SE."""
    rng = random.Random(int(spec["hat_giong"]))
    rng_alen = random.Random(int(spec["hat_giong"]) + 1)
    nx, ny = float(spec["n_phoi_nhiem"]), float(spec["n_ket_cuc"])
    bc, sdy = float(spec["beta_nhan_qua"]), float(spec["sd_ket_cuc"])
    tl_dh, sd_dh = float(spec["ty_le_da_hieu"]), float(spec["sd_da_hieu"])
    rows: List[Dict[str, Any]] = []
    for j in range(int(spec["so_snp"])):
        while True:  # chọn công cụ theo β SNP–phơi nhiễm QUAN SÁT đạt ngưỡng toàn hệ gen
            p = round(rng.uniform(0.1, 0.5), 3)
            h = 2 * p * (1 - p)
            sx = 1 / math.sqrt(h * nx)
            g = (5.5 + 1.8 * rng.lognormvariate(0, 1.1)) * sx
            bx = g + rng.gauss(0, sx)
            if abs(bx) / sx >= Z_TOAN_HE_GEN:
                break
        sy = sdy / math.sqrt(h * ny)
        a = rng.gauss(0, sd_dh) if rng.random() < tl_dh else 0.0
        hieu_ung, khac = rng_alen.choice(_CAP_ALEN)
        rows.append({"record_id": f"R{j + 1:04d}", "snp": f"SNP_GL{j + 1:03d}", "alen_hieu_ung": hieu_ung,
                     "alen_khac": khac, "eaf": p, "beta_x": round(bx, 6), "se_x": round(sx, 6),
                     "beta_y": round(bc * g + a + rng.gauss(0, sy), 6), "se_y": round(sy, 6)})
    return rows


def _sinh_pham_vi(spec: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """11/12/2026 (YC-06 — tổng quan phạm vi): bảng LẬP BẢN ĐỒ MÔ PHỎNG, mỗi dòng một NGUỒN bằng chứng đã biểu đồ hoá —
    không có người tham gia, không qua vòng sinh theo người, không theo N của G3 (tổng quan phạm vi không có cỡ mẫu).

    Loại nguồn rút theo tỷ lệ kịch bản khai; định nghĩa kết cục rút theo bảng xác suất CÓ ĐIỀU KIỆN theo loại nguồn
    (xác suất 0 ⇒ ô trống thật của bản đồ — khoảng trống chứng cứ do kịch bản thiết kế, không ngẫu nhiên). Khu vực, năm
    công bố và tài liệu xám rút độc lập. Mã nguồn «NGxx-năm» hư cấu. Tất định theo hạt giống kịch bản."""
    rng = random.Random(int(spec["hat_giong"]))
    loai, dn = spec["ty_le_loai"], spec["dinh_nghia_theo_loai"]

    def rut(bang: Mapping[str, float]) -> int:
        u, tich = rng.random() * sum(bang.values()), 0.0
        for ma, w in bang.items():
            tich += w
            if u < tich:
                return int(ma)
        return int(list(bang)[-1])

    rows: List[Dict[str, Any]] = []
    for i in range(int(spec["so_nguon"])):
        ln = rut(loai)
        nam = rng.randint(int(spec["nam_tu"]), int(spec["nam_den"]))
        rows.append({"study_id": f"NG{i + 1:02d}-{nam}", "nam_cong_bo": nam, "loai_nguon": ln,
                     "dinh_nghia_ket_cuc": rut(dn[str(ln)]), "khu_vuc": rut(spec["ty_le_khu_vuc"]),
                     "tai_lieu_xam": 1 if rng.random() < float(spec["ty_le_tai_lieu_xam"]) else 0,
                     "trich_dan": f"Nguồn giả lập {i + 1:02d} và cộng sự, {nam}"})
        if spec.get("ty_le_tai_tro"):  # PRISMA-ScR mục 27 — nguồn tài trợ của từng nguồn (rút sau để giữ các cột cũ)
            rows[-1]["nguon_tai_tro"] = rut(spec["ty_le_tai_tro"])
    return rows


def _sinh_gop_mang_luoi(spec: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """11/12/2026 (YC-06 — phân tích gộp mạng lưới): bảng TRÍCH XUẤT MÔ PHỎNG, mỗi dòng một thử nghiệm HAI NHÁNH —
    không có người tham gia, không qua vòng sinh theo người, không theo N của G3.

    Mạng lưới do kịch bản khai (`so_sanh`: [can thiệp 1, can thiệp 2, số thử nghiệm]); hiệu ứng thật là log HR của mỗi
    can thiệp so với tham chiếu (`log_hr_that`) ⇒ mạng lưới NHẤT QUÁN theo cấu trúc (θ₁₂ = θ₁ − θ₂). Mỗi thử nghiệm:
    cỡ mẫu và thời gian theo dõi rút đều trong khoảng khai; số biến cố kỳ vọng E = n × tỷ lệ năm × năm; sai số chuẩn
    log HR = √(4/E) (GIẢ ĐỊNH của kịch bản: xấp xỉ khi phân bổ 1:1, biến cố hai nhánh gần bằng nhau); log HR quan sát
    = θ thật + N(0, τ) (không đồng nhất giữa thử nghiệm) + N(0, SE). RoB 2 rút theo tỷ lệ khai. Mã «TNxx-năm» và mã
    đăng ký hư cấu (dải NCT9999xxxx chưa cấp). Tất định theo hạt giống kịch bản.

    11/12/2026 (lượt trọn vòng 5 — PRISMA 2020 mục 19a): số người và số biến cố TỪNG NHÁNH suy TẤT ĐỊNH, không rút thêm
    số ngẫu nhiên (giữ nguyên chuỗi ngẫu nhiên ⇒ mọi số đã có không đổi): phân bổ 1:1 (nhánh 1 nhận phần lẻ); biến cố
    E chia theo HR quan sát h = exp(log HR) như khi thời gian theo dõi hai nhánh bằng nhau — nhánh 1 ≈ E·h/(1 + h),
    nhánh 2 ≈ E/(1 + h), làm tròn. Đây là GIẢ ĐỊNH của kịch bản (chỉ để trình bày), không vào mô hình."""
    rng = random.Random(int(spec["hat_giong"]))
    th = {k: float(v) for k, v in spec["log_hr_that"].items()}
    tau = float(spec["tau"])
    rows: List[Dict[str, Any]] = []
    i = 0
    for t1, t2, so in spec["so_sanh"]:
        for _ in range(int(so)):
            n = rng.randint(int(spec["n_tu"]), int(spec["n_den"]))
            nam_td = round(rng.uniform(float(spec["theo_doi_tu"]), float(spec["theo_doi_den"])), 1)
            se = math.sqrt(4 / (n * float(spec["ty_le_bien_co_nam"]) * nam_td))
            y = th[t1] - th[t2] + rng.gauss(0, tau) + rng.gauss(0, se)
            u, tich, rob = rng.random(), 0.0, 1
            for ma, w in spec["ty_le_rob"].items():
                tich += float(w)
                if u < tich:
                    rob = int(ma)
                    break
            nam = int(spec["nam_tu"]) + i % (int(spec["nam_den"]) - int(spec["nam_tu"]) + 1)
            e, h = n * float(spec["ty_le_bien_co_nam"]) * nam_td, math.exp(round(y, 4))
            rows.append({"study_id": f"TN{i + 1:02d}-{nam}", "ma_dang_ky": ma_dang_ky_hu_cau(i), "can_thiep_1": t1,
                         "can_thiep_2": t2, "log_hr": round(y, 4), "se_log_hr": round(se, 4), "n_ngau_nhien": n,
                         "n_nhanh_1": (n + 1) // 2, "n_nhanh_2": n // 2, "bien_co_1": round(e * h / (1 + h)),
                         "bien_co_2": round(e / (1 + h)), "theo_doi_nam": nam_td, "rob2_tong": rob})
            i += 1
    return rows


def _danh_sach_khoi(n: int, khai: Any, seed: int) -> List[int]:
    """Danh sách phân bổ hai nhóm (1 can thiệp, 0 chứng) đúng cách ngẫu nhiên hoá mà G1 đã khai: khối hoán vị, cỡ khối
    rút trong các cỡ đã ghi, chia đúng tỷ lệ. [] khi lời khai không nói khối, thiếu cỡ khối, hoặc không phải hai nhóm.
    Bộ số ngẫu nhiên RIÊNG (seed + 47): không xê dịch số của các biến khác."""
    import khung_de_tai as KDT  # noqa: PLC0415

    kh = KDT.khoi_hoan_vi(khai)
    ty_le = (kh or {}).get("ty_le") or (1, 1)
    co = [c for c in (kh or {}).get("co") or [] if c % sum(ty_le) == 0]
    if not co or len(ty_le) != 2:
        return []
    rng, ds = random.Random(seed + 47), []  # type: Tuple[random.Random, List[int]]
    while len(ds) < n:
        lan = rng.choice(co) // sum(ty_le)
        khoi = [1] * (ty_le[0] * lan) + [0] * (ty_le[1] * lan)
        rng.shuffle(khoi)
        ds += khoi
    return ds[:n]


def sinh_du_lieu(thiet_ke: str, bien_so: Mapping[str, Any], g3: Mapping[str, Any], n: int,
                 seed: int = 20261115, bien_the: Optional[Mapping[str, Any]] = None,
                 ky: Tuple[date, date] = (date(2027, 3, 1), date(2027, 12, 26)),
                 khai_phan_bo: Any = None) -> List[Dict[str, Any]]:
    """Dữ liệu MÔ PHỎNG theo bộ biến + giả định G3 (đúng hướng hiệu ứng đã khai). Không dùng lâm sàng. `ky`: (ngày bắt
    đầu, ngày muộn nhất) của cột ngày — đổi kỳ không đổi số ngẫu nhiên đã rút, tức không đổi số liệu nào khác.
    `khai_phan_bo`: lời khai ngẫu nhiên hoá ở G1. 29/12/2026: đề cương giả khai khối 4 tới 6 mà bộ sinh tung đồng xu
    từng người, nên hồ sơ có 100 so với 118 người, điều không thể xảy ra với khối đã khai."""
    rng = random.Random(seed)
    ds_khoi = _danh_sach_khoi(int(n), khai_phan_bo, seed) if thiet_ke == "rct" else []
    ma_tran = bien_so["ma_tran"]
    vai = {d[3]: d[2] for d in ma_tran}
    kc = next((d[3] for d in ma_tran if d[2] == "ket_cuc_chinh"), None)
    pn = next((d[3] for d in ma_tran if d[2] == "phoi_nhiem"), None)
    rows: List[Dict[str, Any]] = []
    co_dang_ky = any(b[0] == "ma_dang_ky" for b in bien_so["bo_bien"])
    if thiet_ke == "sr_ma" and bien_the and bien_the.get("pham_vi"):
        return _sinh_pham_vi(bien_the["pham_vi"])
    if thiet_ke == "sr_ma" and bien_the and bien_the.get("gop_mang_luoi"):
        return _sinh_gop_mang_luoi(bien_the["gop_mang_luoi"])
    if thiet_ke == "sr_ma":
        for i in range(max(8, min(int(n or 12), 15))):
            n1 = rng.randint(800, 5000)
            n0 = n1 + rng.randint(-50, 50)
            p0 = rng.uniform(0.02, 0.05)
            rows.append({"study_id": f"TN{i + 1:02d}-{2016 + i % 9}",
                         # 22/11/2026 (PRISMA 2020 mục 17): thử nghiệm MÔ PHỎNG ⇒ mã đăng ký HƯ CẤU trong dải chưa cấp
                         # (NCT9999xxxx — cùng quy ước mã đăng ký hư cấu của các kịch bản: NCT99999993, CRD42099999999);
                         # sinh tất định theo thứ tự, không rút số ngẫu nhiên ⇒ không đổi số liệu mô phỏng sẵn có
                         **({"ma_dang_ky": ma_dang_ky_hu_cau(i)} if co_dang_ky else {}),
                         "thuoc_sglt2": rng.randint(1, 4),
                         "n_can_thiep": n1, "bien_co_can_thiep": int(round(n1 * p0 * rng.uniform(0.6, 0.85))),
                         "n_chung": n0, "bien_co_chung": int(round(n0 * p0)),
                         "theo_doi_thang": round(rng.uniform(18, 50), 1), "rob2_tong": rng.choice((1, 1, 2))})
        if bien_the and bien_the.get("tong_quan_o"):
            _ma_tran_trich_dan(rows, bien_the["tong_quan_o"])
        return rows
    if bien_the and bien_the.get("mo_ta_ca"):
        # 16/12/2026 (loại 3/23 — báo cáo ca): MỘT dòng, giá trị từng mốc do kịch bản khai sẵn (diễn tiến lâm sàng
        # MÔ PHỎNG của một người bệnh) — không rút số ngẫu nhiên, không theo N của G3
        return [dict(bien_the["mo_ta_ca"]["hang"])]
    if bien_the and bien_the.get("delphi"):
        # 16/12/2026 (loại 4/23 — đồng thuận Delphi): mỗi dòng một thành viên hội đồng, điểm chấm từng mục ở từng vòng
        # do kịch bản khai sẵn (tất định — không rút số ngẫu nhiên, không theo N của G3: G3 là số người MỜI, dữ liệu
        # là người đã chấm ≥ 1 vòng)
        return [dict(r) for r in bien_the["delphi"]["hang"]]
    if bien_the and bien_the.get("mr"):
        return _sinh_mr(bien_the["mr"])
    p0 = float(g3.get("p0") or g3.get("prevalence") or 0.3)
    eff = float(g3.get("effect_size") or 1.0)
    if bien_the and bien_the.get("ca_thuan_tap"):
        # 17/12/2026 (loại 8/23 — ca–thuần tập): sinh TOÀN thuần tập nguồn N người (khai ở kịch bản = G1
        # co_mau.tham_so.n_thuan_tap); `_sinh_ca_thuan_tap` chỉ giữ tiểu thuần tập ∪ ca ⇒ số dòng ≈ cỡ mẫu G3
        n = int(bien_the["ca_thuan_tap"]["n_thuan_tap"])
    for i in range(int(n)):
        r: Dict[str, Any] = {}
        for ten, kieu, nhan, lua, val, lo_kb, hi_kb in bien_so["bo_bien"]:
            if ten in BIEN_TON_HAI_MO_PHONG or ten in BIEN_CHAN_DOAN_KHAC or ten in BIEN_SINH_RIENG:
                continue  # sinh SAU vòng này bằng bộ số ngẫu nhiên riêng — không xê dịch số của các biến sẵn có
            if ten in ("record_id", "ma_nguoi_tham_gia", "study_id"):
                r[ten] = f"R{i + 1:04d}"
            elif ten == "transcript_id":
                r[ten] = f"GB{i + 1:02d}"
            elif kieu == "yesno":
                r[ten] = _bern(rng, 0.3)
            elif kieu in ("radio", "dropdown"):
                so = [int(x.split(",")[0]) for x in lua.split("|")]
                # thứ tự đo là danh sách ngẫu nhiên hai chuỗi bằng nhau ⇒ 1:1, không phải 26% như một biến nền
                r[ten] = so[_bern(rng, 0.5 if ten == "thu_tu_do" else 0.3)] if len(so) == 2 else rng.choice(so)
            elif str(val).startswith("date"):
                r[ten] = (ky[0] + timedelta(days=rng.randint(0, 300) * (ky[1] - ky[0]).days // 300)).isoformat()
            elif kieu == "calc":
                r[ten] = None
            elif kieu == "notes":
                r[ten] = rng.choice(["Sợ kim tiêm; lo phải tiêm suốt đời", "Ngại hạ đường huyết khi đi làm",
                                     "Gia đình hỗ trợ học cách tiêm", "Chi phí và việc bảo quản bút tiêm"])
            elif val in ("integer", "number"):
                lo, hi = {"tuoi": (40, 85), "ha_tt_nen": (125, 175), "ha_tt": (110, 175), "ha_ttr": (65, 105),
                          "lvef": (20, 65), "egfr": (25, 100), "natri": (128, 145), "hb": (9, 16),
                          "ast": (15, 120), "alt": (12, 140), "tieu_cau": (90, 350), "lsm_kpa": (3, 25),
                          "ntprobnp": (100, 6000), "thoi_gian_theo_doi": (6, 36), "so_thuoc_nen": (1, 4),
                          "so_thuoc": (1, 4), "thoi_gian_dtd": (3, 25), "diem_tuan_thu_t6": (0, 10),
                          "ha_tt_t6": (110, 170), "ha_tt_tb": (110, 175)}.get(ten, (None, None))
                # 16/11/2026: biến chưa có khoảng lâm sàng ở bảng trên ⇒ dùng khoảng KHAI trong bộ biến (từ điển G5);
                # luôn ép vào khoảng đã khai — từng sinh ha_tt_tb trong 0–100 ⇒ 217 ô ngoài khoảng, cổng tiếp nhận chặn
                lo_khai = float(lo_kb) if str(lo_kb).strip() else None
                hi_khai = float(hi_kb) if str(hi_kb).strip() else None
                lo, hi = (lo, hi) if lo is not None else (lo_khai if lo_khai is not None else 0,
                                                          hi_khai if hi_khai is not None else 100)
                # 24/12/2026: khoảng khai hẹp hơn khoảng lâm sàng ⇒ rút trong phần GIAO; chỉ ép sau khi rút thì dồn cục
                # ở cận (tuổi 40–85 ép vào ≥ 60 ⇒ 44% người đúng 60 tuổi)
                if lo_khai is not None and lo_khai < hi:
                    lo = max(lo, lo_khai)
                if hi_khai is not None and hi_khai > lo:
                    hi = min(hi, hi_khai)
                x = rng.uniform(lo, hi)
                x = max(x, lo_khai) if lo_khai is not None else x
                x = min(x, hi_khai) if hi_khai is not None else x
                r[ten] = round(x, 1) if val == "number" else int(round(x))
            else:
                r[ten] = f"{ten}-{i + 1}"
        # kết cục theo đúng giả định G3
        if thiet_ke in ("rct", "cohort") and kc and pn:
            r[pn] = _bern(rng, 0.5 if thiet_ke == "rct" else 0.35)
            if ds_khoi:
                r[pn] = ds_khoi[i]
            r[kc] = _bern(rng, p0 * (eff if r[pn] else 1.0))
        elif thiet_ke == "case_control" and kc and pn:
            r[kc] = 1 if i % 3 == 0 else 0
            odds0 = p0 / (1 - p0)
            p_exp = (odds0 * eff) / (1 + odds0 * eff) if r[kc] else p0
            r[pn] = _bern(rng, p_exp)
        elif thiet_ke == "cross_sectional" and kc:
            r[kc] = _bern(rng, p0)
            if "ha_tt_tb" in r:  # kiểm soát huyết áp phải khớp trị số đo (< 140 mmHg) — dữ liệu không tự mâu thuẫn
                r["ha_tt_tb"] = rng.randint(110, 139) if r[kc] else rng.randint(140, 175)
        elif thiet_ke == "diagnostic" and kc:
            r[kc] = _bern(rng, float(g3.get("prevalence") or 0.3))
            d = math.sqrt(2) * _phi_nguoc(eff)
            r["ast"] = int(round(rng.gauss(35 + 25 * d * r[kc], 12)))
            r["ast"] = max(10, r["ast"])
            r["fib4"] = round((r["tuoi"] * r["ast"]) / (max(r["tieu_cau"], 50) * math.sqrt(max(r["alt"], 5))), 2)
            r["lsm_kpa"] = round(rng.uniform(10.5, 22) if r[kc] else rng.uniform(3.5, 9.5), 1)
        elif thiet_ke == "prediction" and kc:
            lp = -1.6 + 0.03 * (r["tuoi"] - 65) - 0.02 * (r["lvef"] - 40) + 0.0002 * (r["ntprobnp"] - 1500)
            r[kc] = _bern(rng, 1 / (1 + math.exp(-lp)))
        if "ha_tt_t6" in r and kc and pn and thiet_ke == "rct":
            # huyết áp tháng 6 khớp kết cục «kiểm soát» (< 140 mmHg); nhóm can thiệp thấp hơn ~5 mmHg trong cùng tầng
            r["ha_tt_t6"] = (rng.randint(112, 139) if r[kc] else rng.randint(140, 172)) - (3 if r[pn] else 0)
            r["ha_tt_t6"] = min(r["ha_tt_t6"], 139) if r[kc] else max(r["ha_tt_t6"], 140)
        _ = vai
        rows.append(r)
    _sinh_ton_hai(rows, bien_so, thiet_ke, pn, seed)
    _sinh_chan_doan_khac(rows, bien_so, thiet_ke, kc, seed)
    if bien_the:
        so = {b[0]: tuple(float(x) if str(x).strip() else None for x in b[5:7])
              for b in bien_so["bo_bien"] if b[4] in ("integer", "number")}
        _ap_bien_the(rows, bien_the, kc, pn, g3, rng, so)
    _sinh_bien_rieng(rows, bien_so, thiet_ke, pn, seed)
    return rows


#: 22/11/2026: biến sinh SAU cùng bằng bộ số ngẫu nhiên RIÊNG (seed + 33) — thêm biến không xê dịch số đã có. Thang đo
#: gốc của phơi nhiễm (định nghĩa thay thế SAP §9) khớp phơi nhiễm nhị phân; tuân thủ đề cương của RCT (per-protocol).
#: Giả định MÔ PHỎNG, không phải số liệu lâm sàng.
BIEN_SINH_RIENG = frozenset({"so_thang_ppi", "so_ngay_nsaid_30", "tuan_thu_de_cuong", "chu_de_nguoi_2",
                             "ngay_do_sau"})


def _sinh_bien_rieng(rows: List[Dict[str, Any]], bien_so: Mapping[str, Any], thiet_ke: str, pn: Optional[str],
                     seed: int) -> None:
    ten = {b[0] for b in bien_so.get("bo_bien") or ()} & BIEN_SINH_RIENG
    if not ten:
        return
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    rng = random.Random(seed + 33)
    ma = sorted({str(r.get("chu_de")) for r in rows if r.get("chu_de")})
    for r in rows:
        co_pn = bool(pn) and str(r.get(pn)) in ("1", "1.0")
        if "so_thang_ppi" in ten:  # PPI kéo dài = ≥ 12 tháng liên tục; người không phơi nhiễm phần lớn không dùng
            r["so_thang_ppi"] = rng.randint(12, 72) if co_pn else (0 if rng.random() < 0.7 else rng.randint(1, 11))
        if "so_ngay_nsaid_30" in ten:  # «có dùng NSAID trong 30 ngày» = ≥ 1 ngày
            r["so_ngay_nsaid_30"] = rng.randint(1, 30) if co_pn else 0
        if "tuan_thu_de_cuong" in ten and thiet_ke == "rct":
            r["tuan_thu_de_cuong"] = _bern(rng, 0.82 if co_pn else 0.9)
        if "ngay_do_sau" in ten:  # 05/12/2026 trước–sau: lần đo 2 ở tháng 6 ± 2 tuần sau ngày vào; mất dấu ⇒ trống
            co = str(r.get("tai_kham_t6")) in ("1", "1.0") and r.get("ngay_vao")
            r["ngay_do_sau"] = (date.fromisoformat(str(r["ngay_vao"])) + timedelta(days=182 + rng.randint(-14, 14))
                                ).isoformat() if co else None
        if "chu_de_nguoi_2" in ten:
            # 24/12/2026: một cuộc phỏng vấn thường nói tới hơn một chủ đề (~2/5 số bản), ngăn bằng «|» trong ô
            cd = [str(r["chu_de"])] if r.get("chu_de") else []
            if cd and len(ma) > 1 and rng.random() < 0.4:
                cd.append(rng.choice([m for m in ma if m not in cd]))
                r["chu_de"] = f" {PTD.NGAN_CHU_DE} ".join(cd)
            # người mã hoá thứ hai: trùng từng chủ đề của người thứ nhất ~85%
            cd2 = [c if rng.random() < 0.85 or len(ma) < 2 else rng.choice([m for m in ma if m != c]) for c in cd]
            r["chu_de_nguoi_2"] = f" {PTD.NGAN_CHU_DE} ".join(dict.fromkeys(cd2)) or None


# 22/11/2026 (CONSORT 2025 mục 27/29): tỷ lệ MÔ PHỎNG (nhóm chứng, nhóm can thiệp) của biến tổn hại trong RCT giả lập —
# giả định của bộ mô phỏng, KHÔNG phải số liệu lâm sàng. Biến cố nghiêm trọng là tập con của biến cố bất lợi.
BIEN_TON_HAI_MO_PHONG: Dict[str, Tuple[float, float]] = {"bien_co_bat_loi": (0.06, 0.11),
                                                         "bien_co_nghiem_trong": (0.35, 0.30)}


def _sinh_ton_hai(rows: List[Dict[str, Any]], bien_so: Mapping[str, Any], thiet_ke: str, pn: Optional[str],
                  seed: int) -> None:
    """Biến tổn hại theo nhóm phân bổ (chỉ RCT có biến phân bổ): bộ số ngẫu nhiên RIÊNG (seed + 27) để thêm biến tổn
    hại không làm đổi bất kỳ giá trị nào khác của dữ liệu mô phỏng đã có. «Nghiêm trọng» chỉ xét ở người đã có biến cố
    bất lợi (tỷ lệ có điều kiện), nên luôn ≤ «bất kỳ biến cố»."""
    ten = {b[0] for b in bien_so.get("bo_bien") or ()}
    if thiet_ke != "rct" or not pn or "bien_co_bat_loi" not in ten:
        return
    rng = random.Random(seed + 27)
    p0, p1 = BIEN_TON_HAI_MO_PHONG["bien_co_bat_loi"]
    q0, q1 = BIEN_TON_HAI_MO_PHONG["bien_co_nghiem_trong"]
    for r in rows:
        nhom = 1 if str(r.get(pn)) in ("1", "1.0") else 0
        r["bien_co_bat_loi"] = _bern(rng, p1 if nhom else p0)
        if "bien_co_nghiem_trong" in ten:
            r["bien_co_nghiem_trong"] = _bern(rng, q1 if nhom else q0) if r["bien_co_bat_loi"] else 0


#: 22/11/2026 (COREQ 29, SRQR S17): lời kể MÔ PHỎNG CÓ KIỂM SOÁT của người tham gia theo chủ đề đã mã hoá — kịch bản
#: định tính «bắt đầu insulin» (cùng bốn chủ đề của dữ liệu mô phỏng, `sinh_du_lieu`/HINH_MAU_DINH_TINH).
LOI_KE_CHU_DE: Dict[str, str] = {
    "Sợ kim tiêm; lo phải tiêm suốt đời": "Tôi sợ kim lắm, cứ nghĩ đã bắt đầu tiêm là phải tiêm cả đời nên chần chừ "
                                          "mãi.",
    "Ngại hạ đường huyết khi đi làm": "Tôi đi làm ca, sợ đang làm thì bị hạ đường huyết mà không ai biết để giúp.",
    "Gia đình hỗ trợ học cách tiêm": "Con gái tôi đi học cách tiêm cùng, tối nào cũng nhắc nên tôi yên tâm hơn nhiều.",
    "Chi phí và việc bảo quản bút tiêm": "Nhà tôi xa, tôi lo tiền thuốc mỗi tháng và không biết cất bút tiêm thế nào "
                                         "cho đúng.",
}


#: 24/12/2026: lời diễn giải nội dung chủ đề của nhóm phân tích giả lập — chỉ nói lại điều lời kể mô phỏng có nói
MO_TA_CHU_DE: Dict[str, str] = {
    "Sợ kim tiêm; lo phải tiêm suốt đời": (
        "Người tham gia gắn mũi tiêm với hai nỗi lo: đau khi tiêm và ý nghĩ đã bắt đầu thì phải tiêm cả đời. "
        "Hai nỗi lo này khiến họ chần chừ sau khi đã được chỉ định"),
    "Ngại hạ đường huyết khi đi làm": (
        "Người đi làm ca lo bị hạ đường huyết ở nơi làm việc mà người xung quanh không biết để giúp. Điều họ "
        "ngại là tình huống không có ai hỗ trợ, không phải bản thân mũi tiêm"),
    "Gia đình hỗ trợ học cách tiêm": (
        "Người thân cùng học cách tiêm và nhắc giờ tiêm làm người bệnh yên tâm hơn. Đây là chủ đề duy nhất "
        "nói về điều giúp bắt đầu insulin, các chủ đề còn lại là rào cản"),
    "Chi phí và việc bảo quản bút tiêm": (
        "Người ở xa lo tiền thuốc hằng tháng và không chắc cách cất giữ bút tiêm. Hai băn khoăn này thuộc về "
        "điều kiện sinh hoạt, chưa được giải đáp khi khám"),
    "Tin nhắn đến đúng giờ giúp hình thành thói quen uống thuốc": (
        "Tin nhắn trùng giờ uống thuốc buổi sáng nên việc uống thuốc dần thành thói quen"),
    "Người nhà cùng đọc tin nhắn và nhắc thêm": (
        "Tin nhắn được người nhà đọc cùng, nên hôm người bệnh quên vẫn có người nhắc trực tiếp"),
    "Quên thuốc khi đi làm xa hoặc đổi ca": (
        "Tin nhắn đến lúc đang lái xe hoặc đang làm ca, không làm theo ngay được nên sau đó quên"),
    "Tự giảm thuốc vì lo tác dụng phụ": (
        "Người bệnh thấy mệt nên tự bớt thuốc. Tin nhắn nhắc giờ uống không giải đáp nỗi lo tác dụng phụ"),
    "Tin nhắn đến lúc không tiện đọc": (
        "Tin nhắn đến giữa giờ làm nên bị bỏ qua, dù người bệnh không phản đối việc được nhắc"),
}


def _loi_ke(chu_de: str) -> str:
    """Lời kể mô phỏng của MỘT chủ đề — bản gỡ băng và tệp trích lời của nhóm mã hoá cùng dùng."""
    return LOI_KE_CHU_DE.get(chu_de) or f"Điều tôi nghĩ nhiều nhất lúc đó là chuyện {chu_de[:1].lower() + chu_de[1:]}."


#: 22/11/2026 — chủ đề và lời kể MÔ PHỎNG CÓ KIỂM SOÁT của cấu phần định tính đề tài hỗn hợp «tin nhắn nhắc uống thuốc»,
#: theo kết quả tháng 6 của người được phỏng vấn (1 = đạt kiểm soát huyết áp, 0 = không đạt).
CHU_DE_DINH_TINH_HON_HOP: Dict[int, Tuple[Tuple[str, str], ...]] = {
    1: (("Tin nhắn đến đúng giờ giúp hình thành thói quen uống thuốc",
         "Tin nhắn đến đúng giờ sáng nên tôi uống thuốc luôn, lâu dần thành thói quen."),
        ("Người nhà cùng đọc tin nhắn và nhắc thêm",
         "Vợ tôi đọc tin nhắn cùng, hôm nào tôi quên là bà ấy nhắc ngay.")),
    0: (("Quên thuốc khi đi làm xa hoặc đổi ca",
         "Tôi chạy xe đường dài, tin nhắn đến lúc đang lái nên về đến nhà là quên mất."),
        ("Tự giảm thuốc vì lo tác dụng phụ",
         "Uống thuốc thấy mệt nên tôi tự bớt một viên, tin nhắn có nhắc nhưng tôi vẫn ngại."),
        ("Tin nhắn đến lúc không tiện đọc",
         "Tin nhắn hay đến giữa giờ làm, tôi không xem được nên cũng bỏ qua.")),
}


def ma_dang_ky_hu_cau(i: int) -> str:
    """Mã đăng ký HƯ CẤU của thử nghiệm mô phỏng thứ `i` (từ 0): «NCT9999» + 4 chữ số — dải NCT chưa được cấp (mã thật
    hiện ở NCT0xxxxxxx), cùng quy ước hư cấu với mã đăng ký của chính các đề tài giả lập (NCT99999993)."""
    return f"NCT9999{i + 1:04d}"


#: 22/11/2026 (STARD 2015 mục 21b): biến «chẩn đoán khác» của kịch bản chẩn đoán — chỉ có giá trị ở người KHÔNG có bệnh
#: đích (logic nhánh của phiếu); mã theo độ đàn hồi gan đã mô phỏng — giả định của bộ mô phỏng, không phải ngưỡng lâm
#: sàng: < 8 kPa ⇒ 1 (không có hoặc xơ hoá nhẹ), ≥ 8 kPa ⇒ 2 (xơ hoá đáng kể chưa tiến triển); 6% ⇒ 3 (bệnh gan khác).
BIEN_CHAN_DOAN_KHAC = frozenset({"chan_doan_khac"})


def _sinh_chan_doan_khac(rows: List[Dict[str, Any]], bien_so: Mapping[str, Any], thiet_ke: str, kc: Optional[str],
                         seed: int) -> None:
    """Điền «chẩn đoán khác» bằng bộ số ngẫu nhiên RIÊNG (seed + 21): thêm biến không đổi giá trị nào khác của dữ liệu
    mô phỏng sẵn có. Người có bệnh đích ⇒ trống (nhánh ẩn) — không bao giờ là một mã."""
    ten = {b[0] for b in bien_so.get("bo_bien") or ()}
    if thiet_ke != "diagnostic" or not kc or not (ten & BIEN_CHAN_DOAN_KHAC):
        return
    rng = random.Random(seed + 21)
    for r in rows:
        if str(r.get(kc)) in ("1", "1.0"):
            r["chan_doan_khac"] = None
            continue
        lsm = float(r.get("lsm_kpa") or 0)
        r["chan_doan_khac"] = 3 if rng.random() < 0.06 else (1 if lsm < 8.0 else 2)


def ten_khoa_ban_ghi(hang: Sequence[Mapping[str, Any]]) -> str:
    for k in ("record_id", "ma_nguoi_tham_gia", "study_id"):
        if hang and k in hang[0]:
            return k
    return next(iter(hang[0])) if hang else "record_id"


def cai_loi_nhap(hang: Sequence[Mapping[str, Any]], toi_da: Tuple[int, int] = (2, 2),
                 ) -> Tuple[Dict[Tuple[str, str], Any], Dict[Tuple[str, str], Any]]:
    """Lỗi nhập CÓ CHỦ Ý, mỗi lỗi chỉ ở MỘT lần nhập (kiểu lỗi nhập kép bắt được): lần 1 đảo chữ số một biến số;
    lần 2 lệch một mã phân loại. `toi_da` = số lỗi tối đa (lần 1, lần 2) — mặc định 2 + 2 cho lượt nhập đầu; lượt
    NHẬP LẠI dùng số nhỏ hơn. Trả {(mã phiếu, biến): giá trị nhập sai}."""
    khoa = ten_khoa_ban_ghi(hang)
    lan1: Dict[Tuple[str, str], Any] = {}
    lan2: Dict[Tuple[str, str], Any] = {}
    for r in hang[3:]:
        if len(lan1) >= toi_da[0] and len(lan2) >= toi_da[1]:
            break
        so = [k for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool) and 10 <= v <= 98
              and k != khoa and str(v)[0] != str(v)[1]]
        if so and len(lan1) < toi_da[0]:
            lan1[(str(r[khoa]), so[0])] = int(str(r[so[0]])[::-1])
        nhi = [k for k, v in r.items() if v in (0, 1) and k != khoa]
        if nhi and len(lan2) < toi_da[1] and (str(r[khoa]), nhi[0]) not in lan1:
            lan2[(str(r[khoa]), nhi[0])] = 1 - int(r[nhi[0]])
    return lan1, lan2


def _doc_csv(p: Path) -> List[Dict[str, str]]:
    try:
        with Path(p).open(encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


# Chạy bằng Python ĐI KÈM SPSS (external mode): mở mẫu .sav của hệ, gõ từng phiếu, lưu — như người nhập trong Data View.
MA_NHAP_SAV = r"""
import json, sys
import spss
mau, dl, ra = sys.argv[1:4]
try:
    spss.Submit("GET FILE='" + mau.replace("'", "''") + "'.")
    hang = json.load(open(dl, encoding="utf-8"))
    spss.StartDataStep()
    ds = spss.Dataset()
    bien = [(v.name, v.type) for v in ds.varlist]
    for r in hang:
        dong = []
        for ten, kieu in bien:
            v = r.get(ten)
            if kieu == 0:
                try:
                    if isinstance(v, str) and len(v) == 10 and v[4] == "-" and v[7] == "-":
                        import datetime as _dt
                        dong.append((_dt.date.fromisoformat(v) - _dt.date(1582, 10, 14)).days * 86400.0)
                    else:
                        dong.append(None if v in (None, "") else float(v))
                except (TypeError, ValueError):
                    dong.append(None)
            else:
                dong.append("" if v is None else str(v)[:kieu])
        ds.cases.append(dong)
    spss.EndDataStep()
    spss.Submit("SAVE OUTFILE='" + ra.replace("'", "''") + "'.")
    print("SO_CA=" + str(len(hang)))
finally:
    try:
        spss.StopSPSS()
    except Exception:
        pass
"""


def _phi_nguoc(p: float) -> float:
    """Φ⁻¹(p) xấp xỉ (Acklam) — đủ cho dựng dữ liệu mô phỏng có AUC đích."""
    from statistics import NormalDist  # noqa: PLC0415

    return NormalDist().inv_cdf(min(max(p, 1e-6), 1 - 1e-6))


def _chen_cuoi_muc(s: str, muc: str, doan: str) -> str:
    """Chèn một đoạn vào CUỐI mục có dòng tiêu đề bắt đầu bằng `muc` (vd «## IV. BÀN LUẬN») — trước tiêu đề «## » kế
    tiếp và dấu «---» ngăn mục. Không thấy mục ⇒ ValueError (không chèn bừa chỗ khác)."""
    dong = s.split("\n")
    i = next((k for k, x in enumerate(dong) if x.strip().startswith(muc.strip())), None)
    if i is None:
        raise ValueError(f"không thấy mục {muc!r} trong bản thảo")
    j = next((k for k in range(i + 1, len(dong)) if dong[k].startswith("## ")), len(dong))
    while j > i + 1 and (not dong[j - 1].strip() or dong[j - 1].strip() == "---"):
        j -= 1
    return "\n".join(dong[:j] + ["", doan] + dong[j:])


def _them_tltk(s: str, tltk: str) -> str:
    """Thêm một mục vào danh mục TÀI LIỆU THAM KHẢO, đánh số tiếp sau mục «[n]» cuối cùng của danh mục."""
    dong = s.split("\n")
    i = next((k for k, x in enumerate(dong) if x.strip().upper().startswith("## TÀI LIỆU THAM KHẢO")), None)
    if i is None:
        raise ValueError("bản thảo không có mục TÀI LIỆU THAM KHẢO")
    j = next((k for k in range(i + 1, len(dong)) if dong[k].startswith("## ")), len(dong))
    so = [(k, int(m.group(1))) for k in range(i + 1, j) if (m := re.match(r"^\[(\d+)\]", dong[k].strip()))]
    k_cuoi, n_cuoi = so[-1] if so else (i, 0)
    return "\n".join(dong[:k_cuoi + 1] + [f"[{n_cuoi + 1}] {tltk}"] + dong[k_cuoi + 1:])


def phuong_phap_sap(hd: Dict[str, Any]) -> str:
    """Cụm chữ NGUYÊN VĂN của phương pháp phân tích chính (§4) — làm `sap_neo` cho phân tích chính. Đọc HỢP ĐỒNG SAP
    (23/11/2026 — thống kê viên giả lập dùng cùng bộ đọc SAP duy nhất với G6/G7)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    goc = HD.nhan_tho(hd, 4, "Phương pháp") or next((d[2:] for d in HD.dong(hd, 4) if d.startswith("- ")), "")
    return goc.strip()[:50].strip()


#: họ mô hình SAP §4 (hợp đồng) → kiểu kết cục của phân tích chính — theo thứ tự ưu tiên
_LOAI_KC_THEO_HO = (("poisson", "poisson_pr"), ("ordinal", "ordinal"), ("logistic_dk", "binary"),
                    ("logistic", "binary"), ("linear", "continuous"))


#: Khoá của từng phân tích G6 chép vào báo cáo giả lập. 01/12/2026: thêm `ma_thoat` (1 = kiểm chéo LỆCH, 2 = không đo
#: được — `cau_noi_spss.MA_*`) và `kiem_cheo_lech` — CI giả lập PLS-SEM đỏ mà báo cáo chỉ còn «LOI» không lý do.
KHOA_PHAN_TICH_G6 = ("id", "vai", "trang_thai", "ma_thoat", "kiem_cheo", "kiem_cheo_lech", "ly_do", "uoc_luong")


def loai_kc_tu_sap(hd: Dict[str, Any]) -> str:
    """Kiểu kết cục của phân tích chính theo họ mô hình SAP §4 của HỢP ĐỒNG (thống kê viên đọc SAP, không đoán)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    ho = set(HD.truong(hd, "phan_tich_chinh", "ho_mo_hinh") or [])
    return next((loai for h, loai in _LOAI_KC_THEO_HO if h in ho), "auto")


# ══════════════════════════════════════════════════════════════════════════════════════════════ chạy trọn vòng
def _luong_du_lieu_that(dong: Sequence[Mapping[str, Any]], n: int) -> List[Dict[str, Any]]:
    """Sổ sàng lọc của kịch bản dùng bộ dữ liệu CÔNG KHAI thật: kho chỉ gửi những người đã tuyển nên mọi hộp chính bằng
    số người của bộ dữ liệu, mọi hộp loại và từng lý do bằng 0 (24/12/2026: máy từng bịa «309 hồ sơ, loại 107» cho bộ
    dữ liệu 202 người). Số người thiếu kết cục báo ở phần dữ liệu thiếu, không tính là bị loại."""
    ra = []
    for r in dong:
        ly = [x.split(":")[0].strip() for x in str(r.get("ly_do") or "").split(";") if x.strip()]
        ra.append({**r, "n": str(n if r["loai"] == "chinh" else 0), "ly_do": "; ".join(f"{a}: 0" for a in ly)})
    return ra


#: mốc từ năm này trở đi trong kịch bản là KẾ HOẠCH của đề tài giả lập (kịch bản viết cuối năm 2026)
NAM_KE_HOACH = 2027
_MOC_LICH = re.compile(r"(?<![\d/.,])(?:(?P<n1>20\d\d)-(?P<t1>0[1-9]|1[0-2])(?:-(?P<d1>[0-3]\d))?"
                       r"|(?:(?P<d2>[0-3]?\d)/)?(?P<t2>0?[1-9]|1[0-2])/(?P<n2>20\d\d)|(?P<n3>20\d\d))(?![\d/])")


def _lui_ngay(d: date, thang: int) -> date:
    """Lùi `thang` tháng; ngày cuối tháng vẫn là ngày cuối tháng."""
    nam, t = divmod(d.year * 12 + d.month - 1 - thang, 12)
    cuoi = calendar.monthrange(nam, t + 1)[1]
    return date(nam, t + 1, cuoi if d.day == calendar.monthrange(d.year, d.month)[1] else min(d.day, cuoi))


def _moc_ke_hoach(chuoi: str, lui: int = 0) -> List[Tuple[date, date]]:
    """[(ngày đầu, ngày cuối) của từng mốc kế hoạch trong chuỗi, đã lùi `lui` tháng] — mốc tháng là cả tháng; năm đứng
    lẻ là cả năm, lùi rồi thì chỉ còn phần nằm trong năm được in ra (`_chuoi` lấy năm của ngày cuối)."""
    ra = []
    for m in _MOC_LICH.finditer(chuoi):
        nam = int(m["n1"] or m["n2"] or m["n3"])
        if nam < NAM_KE_HOACH:
            continue
        thang, ngay = int(m["t1"] or m["t2"] or 0), int(m["d1"] or m["d2"] or 0)
        dau, cuoi = (_lui_ngay(date(nam, thang or 1, ngay or 1), lui),
                     _lui_ngay(date(nam, thang or 12, ngay or calendar.monthrange(nam, thang or 12)[1]), lui))
        ra.append((dau if thang else max(dau, date(cuoi.year, 1, 1)), cuoi))
    return ra


def lich_da_dien_ra(kb: Mapping[str, Any], hom_nay: date) -> Tuple[Dict[str, Any], Dict[str, date]]:
    """(bản sao kịch bản đã lùi lịch, {"tu", "den", "tuyen_den"}): đề tài giả lập chạy tới khoá dữ liệu trong MỘT buổi,
    nên kế hoạch của nó phải đã diễn ra xong vào hôm nay. `tu`–`den` là kỳ thu thập, `tuyen_den` là ngày muộn nhất vào
    nghiên cứu (vế «Tuyển … đến …»; thiết kế có theo dõi mà không nêu thì nửa đầu của kỳ, để người cuối đủ theo dõi).

    24/12/2026 (đọc bài thử nghiệm giả lập như phản biện): dữ liệu khoá ngày chạy mà kỳ thu thập bắt đầu tháng 3/2027;
    mọi bài in một kỳ thu thập chưa diễn ra và ngày Hội đồng chấp thuận trùng ngày khoá dữ liệu. Mọi mốc kế hoạch (từ
    NAM_KE_HOACH) trong kịch bản lùi cùng một số tháng sao cho kỳ nghiên cứu kết thúc ở tháng trước ngày chạy; cửa sổ dữ
    liệu có sẵn (trước 2027) giữ nguyên. Khi kế hoạch tự nó đã ở quá khứ thì không lùi."""
    ve = [v.strip() for v in str(((kb.get("pi") or {}).get("G1") or {}).get("study_period") or "").split(";")]
    moc = [x for v in ve for x in _moc_ke_hoach(v)]
    cuoi = max((b for _, b in moc), default=hom_nay)
    lui = max(0, (cuoi.year * 12 + cuoi.month) - (hom_nay.year * 12 + hom_nay.month - 1)) if moc else 0

    def _chuoi(m: "re.Match[str]") -> str:
        nam = int(m["n1"] or m["n2"] or m["n3"])
        if nam < NAM_KE_HOACH or not lui:
            return m[0]
        thang, ngay = m["t1"] or m["t2"], m["d1"] or m["d2"]
        d = _lui_ngay(date(nam, int(thang or 12), int(ngay or 1)), lui)
        t = f"{d.month:0{len(thang)}d}" if thang else ""
        n = f"{d.day:0{len(ngay)}d}" if ngay else ""
        if m["n1"]:
            return f"{d.year}-{t}" + (f"-{n}" if n else "")
        return (f"{n}/" if n else "") + f"{t}/{d.year}" if m["n2"] else str(d.year)

    def _duyet(x: Any) -> Any:
        if isinstance(x, str):
            return _MOC_LICH.sub(_chuoi, x)
        if isinstance(x, Mapping):
            return {k: _duyet(v) for k, v in x.items()}
        return type(x)(_duyet(v) for v in x) if isinstance(x, (list, tuple)) else x

    hom_qua = hom_nay - timedelta(days=1)
    # kỳ thu thập: vế phân tích chỉ tính khi không có vế nào khác (dữ liệu có sẵn: trích số liệu trong kỳ ấy)
    ky = ([x for v in ve if not v.lower().startswith("phân tích") for x in _moc_ke_hoach(v, lui)]
          or [x for v in ve for x in _moc_ke_hoach(v, lui)])
    if not ky:
        return _duyet(kb), {"tu": hom_nay - timedelta(days=60), "den": hom_qua, "tuyen_den": hom_qua}
    tu, den = min(a for a, _ in ky), min(max(b for _, b in ky), hom_qua)
    tuyen = [b for v in ve if v.lower().startswith("tuyển") for _, b in _moc_ke_hoach(v, lui)]
    tuyen_den = max(tuyen) if tuyen else (
        tu + (den - tu) // 2 if kb.get("thiet_ke") in ("rct", "cohort", "prediction") else den)
    moi = _duyet(kb)
    for ten, ngay in (("buoc_thang", tu), ("ban_thuc_nghiem", tu + timedelta(days=-tu.weekday() % 7))):
        if (moi.get("bien_the") or {}).get(ten):  # bộ sinh riêng của hai loại này tự rải ngày theo bước hoặc theo tuần
            moi["bien_the"][ten]["bat_dau"] = ngay.isoformat()
    return moi, {"tu": tu, "den": den, "tuyen_den": min(tuyen_den, den)}


def _la_thi_diem(kb: Mapping[str, Any]) -> bool:
    """Kịch bản thử nghiệm thí điểm: chỉ ước lượng chỉ số khả thi, không có hiệu quả để cân nhắc cùng tác hại."""
    return bool((kb.get("bien_the") or {}).get("thi_diem"))


def gia_tri_chuyen_tiep(kb: Mapping[str, Any], uoc_luong: Any) -> Dict[str, str]:
    """Mức đạt của từng chỉ số khả thi theo tiêu chí chuyển tiếp định trước (CONSORT Pilot 2016 mục 22a), từ số G6.

    26/12/2026: bài in ngưỡng cạnh số và kết luận «quyết định … theo tiêu chí chuyển tiếp định trước» nhưng không
    nói chỉ số nào đạt mức nào, người đọc phải tự đối chiếu. Khoá `ct_<cột>` cho bảng, `cau_chuyen_tiep` cho lời
    văn."""
    khai = ((kb.get("bien_the") or {}).get("thi_diem") or {}).get("chuyen_tiep") or {}
    muc = ("đạt mức tiến hành", "ở mức tiến hành có sửa đổi", "ở mức không tiến hành")
    theo: Dict[str, List[str]] = {}
    ra = {}
    for cot, (ten, sua, di) in khai.items():
        u = uoc_luong(f"ty_le:{cot}", "G6")
        if not u:
            return {}
        m = muc[0 if u["uoc"] >= di else 1 if u["uoc"] >= sua else 2]
        ra[f"ct_{cot}"] = m[0].upper() + m[1:]
        theo.setdefault(m, []).append(ten)
    if not ra:
        return {}
    ket = ("nên chưa tiến hành thử nghiệm xác định khi chưa thiết kế lại" if muc[2] in theo else
           "nên thử nghiệm xác định được tiến hành sau khi sửa đổi" if muc[1] in theo else
           "nên tiến hành thử nghiệm xác định")
    ra["cau_chuyen_tiep"] = "; ".join(f"tỷ lệ {', '.join([*theo[m][:-2], ' và '.join(theo[m][-2:])])} {m}"
                                      for m in muc if m in theo) + f", {ket}"
    return ra


class TronVong:
    """Một đề tài trên bản sao tạm `repo` (đã có tools/app/config/templates). `chay` tiêm được để test khung."""

    def __init__(self, ma: str, repo: Path, *, hom_nay: Optional[date] = None,
                 chay: Callable[..., Dict[str, Any]] = GL.chay_lenh, nen_g0_dir: Path = GL.NEN_G0_DIR):
        self.ma, self.kb = ma, GL.khai_ket_cuc_phu(GL.KICH_BAN.get(ma) or _kich_ban_kho()[ma])
        self.repo = Path(repo)
        self.study = self.kb["study"]
        self.out = self.repo / "exports" / self.study
        self.thiet_ke = self.kb["thiet_ke"]
        self.hom_nay = hom_nay or date.today()
        self.kb, self.lich = lich_da_dien_ra(self.kb, self.hom_nay)
        self.chay_lenh = chay
        self.env = moi_truong_ky()
        self.nen_g0_dir = Path(nen_g0_dir)
        self.buoc: List[Dict[str, Any]] = []
        self.o: List[Dict[str, Any]] = []
        self.cong: Dict[str, Dict[str, Any]] = {}
        self.truc: Dict[str, Dict[str, Any]] = {}
        self.dung: Optional[str] = None
        self.phan_a: Dict[str, Any] = {}
        self.du_lieu: Dict[str, Any] = {}

    # ── tiện ích
    def _ngay(self, v: Any) -> str:
        """«<HOM_NAY>» → ngày chạy; «<+N>» → ngày chạy + N ngày; «<BAT_DAU>», «<BAT_DAU-N>» → ngày bắt đầu thu thập của
        đề tài giả lập, trừ N ngày; «<NAM_CHAP_THUAN>» → năm của quyết định Hội đồng (21 ngày trước khi bắt đầu)."""
        t = str(v).replace("<NAM_CHAP_THUAN>", str((self.lich["tu"] - timedelta(days=21)).year))
        if t == "<HOM_NAY>":
            return self.hom_nay.isoformat()
        m = re.fullmatch(r"<BAT_DAU(?:-(\d+))?>", t)
        if m:
            return (self.lich["tu"] - timedelta(days=int(m.group(1) or 0))).isoformat()
        m = re.fullmatch(r"<\+(\d+)>", t)
        return (self.hom_nay + timedelta(days=int(m.group(1)))).isoformat() if m else t

    def _meta(self) -> Dict[str, Any]:
        return _doc_json(self.out / "study_meta.json")

    def _ghi_meta(self, meta: Mapping[str, Any]) -> None:
        _ghi_json(self.out / "study_meta.json", meta)

    def _cp(self, g: str) -> Dict[str, Any]:
        return _doc_json(self.out / f"{g}_checkpoint.json")

    def _lenh(self, ten: str, *tham: str) -> List[str]:
        return [sys.executable, "-B", str(self.repo / "tools" / ten), *tham]

    def chay(self, ten_buoc: str, ten_tool: str, *tham: str, timeout: int = 1800) -> Dict[str, Any]:
        kq = self.chay_lenh(self._lenh(ten_tool, *tham), self.repo, self.env, timeout)
        ra = str(kq.get("ra") or "")
        if "KhoaThatKhiKiemThuError" in ra:
            raise RuntimeError(f"DỪNG: {ten_tool} chạm khoá THẬT dưới pytest")
        dong = [x for x in ra.splitlines() if x.strip()]
        self.buoc.append({"buoc": ten_buoc, "lenh": ten_tool, "ma": kq.get("ma"), "crash": bool(kq.get("crash")),
                          "cuoi": dong[-6:]})
        if de := [x.strip() for x in dong if DAU_CHU_DE in x]:
            self.du_lieu.setdefault("chu_de_tren_hinh", []).extend(de)
        return {**kq, "dong": dong}

    def cham(self, g: str) -> str:
        bao = GL.cham_song(g, self.study, self.out, self.repo)
        return str(bao.get("status") or "?")

    def do_truc(self, nhan: str) -> None:
        """Ảnh chụp các trục nhất quán sau một cổng (đếm theo mức + liệt kê trục lệch/cần xem)."""
        try:
            import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

            kq = NQ.doi_chieu(self.out, self.study)
        except Exception as exc:  # noqa: BLE001 — đo không được thì ghi, không đoán
            self.truc[nhan] = {"loi": f"{type(exc).__name__}: {exc}"[:200]}
            return
        dem: Dict[str, int] = {}
        lech: List[str] = []
        for t in kq.get("thong_so") or []:
            muc = str(t.get("muc") or t.get("trang_thai") or "?")
            dem[muc] = dem.get(muc, 0) + 1
            if muc in ("lech_cung", "lech_mem"):
                lech.append(f"{t.get('ma')}:{muc}")
        self.truc[nhan] = {"dem": dem, "lech": lech}

    def _ky(self, g: str, artifact: str, vai: str, ref: str, *them: str) -> Dict[str, Any]:
        k = self.env.get("EBM_GATE_KEY_PATH", "")
        if not duoi_pytest_khoa_gia() or not self.env.get("PYTEST_CURRENT_TEST") or not k or "ebm-secrets" in k:
            self.dung = self.dung or f"{g}:khong_ky_ngoai_pytest"
            return {"ma": None}
        kq = self.chay(f"{g} ký {vai} (khoá giả)", "approve_gate.py", "--study", self.study, "--gate", g,
                       "--artifact", f"exports/{self.study}/{artifact}", "--reviewer-role", vai,
                       "--reviewer-ref", ref, "--scope", "GIẢ LẬP TRỌN VÒNG — khoá giả pytest, thư mục tạm", *them)
        if kq.get("ma") == 0:
            # G10-T3 `so-cai-ghi-nho` (19/11/2026): mỗi lần ký thành công nối một khối vào sổ trạng thái riêng của đề
            # tài — như đề tài thật (bảng trách nhiệm G10 đòi đủ khối cho mọi cổng đã ký).
            import gia_lap_van_ban_tac_tu as VB  # noqa: PLC0415

            VB.noi_so_trang_thai(self.out, self.study, g, self.hom_nay.isoformat(),
                                 f"{artifact} — vai {vai} ký phê duyệt cổng {g}")
        return kq

    def _khoa_vai(self) -> None:
        k = os.environ.get("EBM_GATE_KEY_PATH", "")
        if not duoi_pytest_khoa_gia():
            return
        goc = Path(k)
        for nhom in NHOM_KHOA:
            p = goc.parent / f"{goc.name}_{nhom}"
            if not p.exists():
                p.write_text(secrets.token_hex(32), encoding="utf-8", newline="\n")

    def hoan_thien_tep(self, g: str, tep: Path, tra_loi: Sequence[Tuple[str, str]], da_hoi: Dict[str, str]) -> None:
        if not tep.is_file() or ".bak-" in tep.name:  # bản sao lưu do bộ sinh để lại khi chạy lại — không phải hồ sơ
            return
        s = tep.read_text(encoding="utf-8")
        cps: Dict[str, Any] = {x: self._cp(x) for x in ("G0", "G1", "G3")}
        sap = self.out / f"G4_A5_SAP_FINAL_{self.study}.md"
        if g != "G4" and sap.is_file():  # SAP đã khoá là nguồn đã chốt cho các cổng sau — đọc qua HỢP ĐỒNG SAP
            import hop_dong_sap as HD  # noqa: PLC0415

            pm = HD.nhan(HD.doc_hop_le(self.out, self.study), 10, "Phần mềm")
            if pm and not O_RE.search(pm):
                cps["_SAP"] = {"phan_mem": pm.strip()}
        qt = self.out / "_quy-trinh-du-lieu.csv"  # quy trình dữ liệu đã chốt (G1/G5) — nguồn đã chốt cho G2/G5
        if qt.is_file():
            with qt.open(encoding="utf-8-sig", newline="") as fh:
                cps["_QT"] = {r.get("muc"): r.get("gia_tri") for r in csv.DictReader(fh) if r.get("gia_tri")}
        cac_o = phan_loai_o(s, g, tep.name, self._meta(), cps, self.thiet_ke, tra_loi, da_hoi)
        self.o.extend(cac_o)
        s = dien_o(s, cac_o)
        # Ô LỒNG NHAU (16/11/2026, biến thể NI): ô ngoài «[CẦN THỐNG KÊ VIÊN — diễn giải …: [CẦN … CHIỀU DIỄN GIẢI] …]»
        # chỉ lộ ra sau khi ô trong đã điền ⇒ thêm tối đa 2 lượt, CHỈ điền/đếm ô MỚI lộ ra (không đếm trùng ô cũ).
        da_thay = {c["o"] for c in cac_o}
        for _lan in range(2):
            moi = [c for c in phan_loai_o(s, g, tep.name, self._meta(), cps, self.thiet_ke, tra_loi, da_hoi)
                   if c["o"] not in da_thay]
            if not moi:
                break
            self.o.extend(moi)
            da_thay |= {c["o"] for c in moi}
            s = dien_o(s, moi)
        tep.write_text(s, encoding="utf-8", newline="\n")

    # ── Phần A
    def _nen_g0_tu_goc(self) -> None:
        """Biến thể GIỮ NGUYÊN mã đề tài của kịch bản gốc (khoá `goc`, vd «trích dẫn đã rút», «vòng sửa sau phản biện»)
        ⇒ G0 trùng hệt ⇒ dùng chung nền G0 đã lưu của gốc. Khác mã đề tài thì không chép (nền phải tra riêng)."""
        goc = self.kb.get("goc")
        dich, nguon = self.nen_g0_dir / self.ma, self.nen_g0_dir / str(goc)
        if self.kb.get("nen_g0_tu"):  # kịch bản kế thừa ĐỌC thẳng nền gốc (GiaLap._nen_g0) — không chép bản trùng
            return
        if not goc or goc == self.ma or (dich / "_nen.json").is_file() or not (nguon / "_nen.json").is_file():
            return
        if (GL.KICH_BAN.get(goc) or {}).get("study") == self.kb.get("study"):
            shutil.copytree(nguon, dich, dirs_exist_ok=True)

    def phan_a_chay(self) -> bool:
        self._nen_g0_tu_goc()
        gl = GL.GiaLap(self.ma, self.kb, self.repo, False, chay=self.chay_lenh, nen_g0_dir=self.nen_g0_dir)
        kq = gl.chay_kich_ban()
        self.phan_a = {k: kq.get(k) for k in ("do_duoc", "cong_dung", "cham_song_cuoi", "ket", "khiem_khuyet",
                                              "so_can_thiep_do_may", "crash")}
        self.do_truc("sau_G0_G4")
        if not kq.get("do_duoc"):
            self.dung = "phan_a:khong_do_duoc"
            return False
        return True

    # ── G2
    def _ghi_quy_trinh_du_lieu(self) -> None:
        """PI chốt quy trình thu thập · nhập liệu · lưu trữ (`_quy-trinh-du-lieu.csv`, khuôn tools/quy_trinh_du_lieu.py)
        TRƯỚC khi soạn G2 — như đề tài thật BTM (17/11/2026). Neo G2 của ba điều hứa với người tham gia là cụm nguyên
        văn mà G2 in lại từ chính bảng này. Tổng quan (không thu số liệu trên người) và bảng đã có ⇒ không ghi."""
        tep = self.out / "_quy-trinh-du-lieu.csv"
        tt = str(self._meta().get("gate_params", {}).get("G1", {}).get("data_collection_method") or "").strip()
        if tep.is_file() or not tt or "[" in tt:
            return
        nguon = "G1 data_collection_method; quyết định chủ nhiệm"
        dong = [
            ("thu_thap", tt, "G1 data_collection_method", ""),
            ("an_danh", "Phiếu chỉ mang mã nghiên cứu, không ghi họ tên hay số hồ sơ của người tham gia", nguon,
             "Phiếu chỉ mang mã nghiên cứu"),
            ("nhap_lieu", "Nhập vào REDCap theo từ điển dữ liệu của đề tài, hai lượt nhập độc lập", nguon, ""),
            ("kiem_chung", "Đối chiếu hai lượt nhập; khác biệt được giải quyết theo phiếu gốc", nguon, ""),
            ("huy_bang_noi", "Bảng nối mã nghiên cứu với danh tính lưu riêng trong tệp mã hoá, chỉ chủ nhiệm giữ, huỷ "
                             "sau khi khoá dữ liệu", nguon, "huỷ sau khi khoá dữ liệu"),
            ("luu_tru", "Số liệu điện tử và phiếu giấy lưu 5 năm sau khi kết thúc nghiên cứu", nguon,
             "lưu 5 năm sau khi kết thúc nghiên cứu"),
            ("huy_du_lieu", "Hết thời hạn lưu trữ, tệp điện tử được xoá an toàn và phiếu giấy được huỷ, có biên bản",
             nguon, ""),
        ]
        with tep.open("w", encoding="utf-8", newline="") as fh:  # da-nen: bo-qua (CSV RFC 4180 — khuôn QTD)
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["muc", "gia_tri", "nguon", "neo_de_cuong", "neo_g2", "ghi_chu"])
            for muc, gt, ng, neo in dong:
                w.writerow([muc, gt, ng, "", neo, ""])

    def _dien_ke_hoach_an_toan(self, kh: Optional[Mapping[str, str]]) -> None:
        """Chép kế hoạch an toàn 5 mục chủ nhiệm khai (``ho_so_tron_vong.ke_hoach_an_toan``) vào tệp G2_SAFETY_PLAN.

        08/12/2026: ô khung «[CẦN — chủ nhiệm điền]» của tệp này lấy nhãn từ chính nội dung ô ⇒ khớp mẫu «chủ nhiệm»
        của TRA_LOI_CHUNG và bị điền TÊN chủ nhiệm thay cho nội dung an toàn. Hồ sơ có khai 5 mục thì chép đúng mục theo
        số mục của `g2_quality_gate.MUC_KE_HOACH_AN_TOAN`.

        09/12/2026: tệp còn ô khung sau khi chép ⇒ hồ sơ kịch bản thiếu mục ⇒ DỪNG bằng ValueError (giả lập ghi «bước
        sập», test đỏ) thay vì để bước điền chung lấp «chưa có thông tin»: chủ nhiệm không thể xác nhận một kế hoạch an
        toàn còn trống (safety_plan_confirmed), còn G2-AUTO-07 chỉ soát mục có chữ hay không. Trước đó 11 kịch bản RCT
        không khai mục nào và cả 5 mục bị điền tên chủ nhiệm."""
        import g2_quality_gate as G2Q  # noqa: PLC0415

        tep = self.out / G2Q.ten_ke_hoach_an_toan(self.study)
        if not tep.is_file():  # G2 không đòi kế hoạch an toàn (run_g2_auto chỉ dựng khung khi đòi)
            return
        text = tep.read_text(encoding="utf-8")
        for so, tieu_de in G2Q.MUC_KE_HOACH_AN_TOAN:
            if (kh or {}).get(so):
                text = text.replace(f"## {tieu_de}\n\n[CẦN — chủ nhiệm điền]", f"## {tieu_de}\n\n{kh[so]}", 1)
        tep.write_text(text, encoding="utf-8", newline="\n")
        con = [so for so, tieu_de in G2Q.MUC_KE_HOACH_AN_TOAN if f"## {tieu_de}\n\n[CẦN — chủ nhiệm điền]" in text]
        if con:
            raise ValueError(f"{self.ma}: G2 đòi kế hoạch an toàn nhưng hồ sơ trọn vòng chưa khai mục {', '.join(con)} "
                             "— thêm ho_so_tron_vong.ke_hoach_an_toan đủ 5 mục")

    def _mot_lan_gap(self, meta: Dict[str, Any]) -> bool:
        """Người tham gia chỉ gặp nghiên cứu một lần (phiếu đồng ý ghi «1 lần»)."""
        import run_g2_auto as G2A  # noqa: PLC0415

        return str(G2A._icf_tu_g1(meta, self.thiet_ke).get("so_lan_den") or "").startswith("1 lần")

    def _quyet_dinh_phieu_dong_y(self, meta: Dict[str, Any]) -> None:
        """31/12/2026 (người chấm độc lập): chủ nhiệm giả lập trả lời theo cách ĐỀ TÀI gặp người tham gia — khảo sát một
        lần không hứa trả tiền đi lại mỗi lần tái khám, đơn xin miễn phiếu đồng ý phải có lập luận cho từng điều
        kiện."""
        g2, g1 = meta["gate_params"]["G2"], _gp(meta, "G1")
        if g2.get("icf_waiver_requested") is True:
            if "hồ sơ" in str(g1.get("data_collection_method") or "").lower():
                g2.setdefault("mien_icf_lap_luan", dict(LAP_LUAN_MIEN_HO_SO))
            return
        mot_lan = self._mot_lan_gap(meta)
        g2.setdefault("ho_tro_nguoi_tham_gia",
                      "Không có khoản hỗ trợ nào; việc hỏi và đo làm ngay trong buổi khám đã hẹn nên anh/chị không "
                      "phải đi lại thêm." if mot_lan else
                      "Hỗ trợ chi phí đi lại cho mỗi lần tái khám theo định mức của đơn vị chủ trì.")
        g2.setdefault("du_lieu_khi_rut_lui", "được giữ ở dạng đã khử định danh, trừ khi anh/chị yêu cầu xóa")

    def _tra_loi_g2_theo_de_tai(self, hs: Dict[str, Any]) -> List[Tuple[str, str]]:
        """Câu trả lời G2 phụ thuộc đề tài — đứng TRƯỚC `TRA_LOI_G2_CHUNG` (31/12/2026: hai đề tài khác nhau từng mang
        cùng một số phê duyệt, khác số trong quyết định của chính nó)."""
        import run_g2_auto as G2A  # noqa: PLC0415

        meta = self._meta()
        so = (hs.get("ky_G2") or {}).get("--g2-approval-number")
        ra = [(r"se co so irb", f"Số phê duyệt của Hội đồng: {self._ngay(so)}")] if isinstance(so, str) else []
        truc_tiep = r"loi ich truc tiep|truc tiep voi ntg|xac dinh xem co loi ich truc tiep"
        if G2A._chi_dung_ho_so_co_san(meta):
            ra.append((truc_tiep, "Không có: nghiên cứu chỉ dùng hồ sơ có sẵn, không gặp người bệnh"))
        elif self._mot_lan_gap(meta):
            ra += [(truc_tiep, "Không có lợi ích điều trị nào được bảo đảm; người tham gia được báo kết quả đo ngay "
                               "tại buổi khảo sát"),
                   (r"^tong thoi gian tham gia|vi du: 12 thang", "khoảng 20 phút, ngay trong buổi khám đã hẹn")]
        return ra

    def g2(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        self._ghi_quy_trinh_du_lieu()
        meta = self._meta()
        meta.setdefault("gate_params", {}).setdefault("G2", {}).update(hs.get("G2", {}))
        self._quyet_dinh_phieu_dong_y(meta)
        for k, v in HANH_CHINH.items():  # hành chính PI khai MỘT lần — không ghi đè giá trị đã có
            meta.setdefault("administrative", {}).setdefault(k, v)
        if self.ma == "tong_quan_gop" or self.kb.get("goc") == "tong_quan_gop":  # tổng quan: không có phiếu đồng ý
            meta["gate_params"]["G2"].setdefault(
                "title_en", "SGLT2 inhibitors and hospitalisation for heart failure in type 2 diabetes without heart "
                            "failure at baseline: a systematic review and meta-analysis of randomised trials")
        cd = ICF_EN_CHU_DE.get(self.ma) or ICF_EN_CHU_DE.get(str(self.kb.get("goc") or ""))
        if cd:  # bản dịch tiếng Anh của chủ nhiệm cho phiếu đồng ý (phần chữ tự do)
            meta["gate_params"]["G2"].setdefault("icf_en", {**ICF_EN_CHUNG, **cd})
        self._ghi_meta(meta)
        self._soan_phieu_thu_thap()
        self.chay("G2 sinh hồ sơ đạo đức", "run_g2_auto.py", "--study", self.study)
        self._dien_ke_hoach_an_toan(hs.get("ke_hoach_an_toan"))
        da_hoi: Dict[str, str] = {}
        tra = (list(hs.get("tra_loi_G2", [])) + self._tra_loi_g2_theo_de_tai(hs) + list(TRA_LOI_G2_CHUNG)
               + list(TRA_LOI_CHUNG))
        for tep in sorted(self.out.glob(f"G2_*{self.study}*.md")):
            self.hoan_thien_tep("G2", tep, tra, da_hoi)
        self.cong["G2_truoc_ky"] = {"trang_thai": self.cham("G2")}
        ky = hs.get("ky_G2") or {}
        self._ky("G2", f"G2_A3_ETHICS_PACKAGE_{self.study}.md", "IRB", "GIA-LAP-IRB",
                 *[x for k, v in ky.items() for x in ((k, self._ngay(v)) if v is not True else (k,))])
        self.cong["G2"] = {"trang_thai": self.cham("G2")}
        self._lam_tuoi_g3()
        self.do_truc("sau_G2")

    def _lam_tuoi_g3(self) -> None:
        """G2 sinh lại SAU G3 (hồ sơ đạo đức cần phiếu thu thập số liệu) ⇒ G3/G4 thành «cũ» theo luật độ tươi (G3 đọc
        G2 — pipeline_freshness) và G10 chặn. Như đề tài thật: chạy lại G3 với đúng tham số đã chốt, PI xác nhận lại dấu
        vân tay nếu nội dung đổi; G4 sinh lại sau đó (bước g4)."""
        import run_pipeline as RP  # noqa: PLC0415

        tham = RP._recover_params("G3", self.out, self._meta())
        self.chay("G3 chạy lại sau G2 (độ tươi chuỗi)", "run_g3_auto.py", "--study", self.study, *tham)
        gl = GL.GiaLap(self.ma, self.kb, self.repo, False, chay=self.chay_lenh, nen_g0_dir=self.nen_g0_dir)
        for _ in range(4):
            if gl.mot_buoc_pi() is None:
                break
        self.cong["G3_lam_tuoi"] = {"trang_thai": self.cham("G3")}

    def _tra_loi_khung_sap(self, hs: Dict[str, Any]) -> List[Tuple[str, str]]:
        """Khung quản trị của SAP (§19): thống kê viên giả lập trả lời điều đề tài đã có (31/12/2026: mười mục từng để
        «chưa có thông tin» trong khi số đăng ký, người soạn, ngưỡng tuân thủ nằm ở chỗ khác của chính hồ sơ)."""
        import run_g2_auto as G2A  # noqa: PLC0415

        ho_so = G2A._chi_dung_ho_so_co_san(self._meta())
        so = (hs.get("ky_G2") or {}).get("--g2-registration-id")
        return ([(r"so dang ky \(clinicaltrials", str(self._ngay(so)))] if isinstance(so, str) else []) + [
            (r"moc ket thuc thu du lieu|nguoi tham gia cuoi cung hoan tat",
             "khi trích xong hồ sơ cuối cùng của khoảng thời gian đã định" if ho_so else
             "khi người tham gia cuối cùng hoàn tất lần đánh giá cuối"),
            (r"co ghi so nguoi duoc sang loc", "có: số hồ sơ được xem xét và số không đủ tiêu chuẩn, kèm lý do"
             if ho_so else "có: số người được xem xét, đủ tiêu chuẩn, được mời và đồng ý, kèm lý do không tham gia"),
            *TRA_LOI_G4_KHUNG]

    # ── G4
    def g4(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        sap = self.out / f"G4_A5_SAP_FINAL_{self.study}.md"
        if hs.get("cach_gop"):  # thống kê viên chọn mô hình gộp trước khi sinh SAP (24/12/2026)
            meta = self._meta()
            meta.setdefault("gate_params", {}).setdefault("G4", {})["cach_gop"] = hs["cach_gop"]
            self._ghi_meta(meta)
        self.chay("G4 sinh SAP (sau G3 đã làm tươi)", "run_g4_auto.py", "--study", self.study)
        da_hoi: Dict[str, str] = {}
        them_bien = "; ".join(r[1] for r in (self.kb.get("bien_so") or {}).get("ma_tran", [])
                              if r[2] in ("hiep_bien", "mo_ta", "yeu_to"))
        tl = list(hs.get("tra_loi_G4", [])) + ([(r"them bien", them_bien)] if them_bien else [])
        rct = list(TRA_LOI_G4_RCT) if self.thiet_ke == "rct" else []
        self.hoan_thien_tep("G4", sap, tl + rct + self._tra_loi_khung_sap(hs) + list(TRA_LOI_CHUNG), da_hoi)
        self._bo_sung_epv(sap)
        self._ghi_doi_chieu_sai_lech_sap()
        # 23/11/2026 (hợp đồng SAP máy đọc): thống kê viên lập G4_SAP_CONTRACT_<mã>.json + ghi băm vào chứng chỉ khoá
        # SAU khi điền xong — G4-AUTO-13 chặn ký khi hợp đồng thiếu/cũ; G6/G7 đọc hợp đồng này
        self.chay("G4 lập hợp đồng SAP máy đọc (thống kê viên)", "hop_dong_sap.py", "ghi", "--study", self.study)
        meta = self._meta()
        meta.setdefault("gate_params", {}).setdefault("G4", {}).update({
            "epv_vif_reviewed": True, "missing_data_mechanism_confirmed": True,
            "subgroup_multiplicity_predefined_confirmed": True,
            "subgroup_multiplicity_predefined_at": self.hom_nay.isoformat(),
            "reviewed_by_role": "STATISTICIAN", "reviewed_at": GL._bay_gio()})
        self._ghi_meta(meta)
        import g4_quality_gate as G4Q  # noqa: PLC0415 — dấu nội dung PHẦN 3 (G4-HUMAN-08 nằm ở nhóm phê duyệt)

        dau = G4Q.dau_van_tay_g4(sap.read_text(encoding="utf-8")) if sap.is_file() else None
        if dau:
            meta = self._meta()
            meta["gate_params"]["G4"]["dau_van_tay_chot"] = dau
            self._ghi_meta(meta)
        self.cong["G4_truoc_ky"] = {"trang_thai": self.cham("G4"),
                                    "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G4", self.study, self.out,
                                                                                 self.repo))}
        self._ky("G4", sap.name, "METHODS_STATISTICS_REVIEWER", "GIA-LAP-TKV")
        self._ky("G4", sap.name, "PI", "GIA-LAP-PI")
        self.cong["G4"] = {"trang_thai": self.cham("G4")}
        self.do_truc("sau_G4")

    #: cụm phương pháp (trong biện pháp G1) → các cách SAP có thể viết NGUYÊN VĂN cùng phương pháp đó
    _NEO_PHAN_TICH = (
        ("hồi quy logistic có điều kiện", ("hồi quy logistic có điều kiện", "conditional logistic")),
        # 23/11/2026: bệnh–chứng ghép theo tần suất — biện pháp G1 «hồi quy logistic không điều kiện» (SAP §4 cùng chữ)
        ("hồi quy logistic không điều kiện", ("hồi quy logistic không điều kiện", "logistic không điều kiện",
                                              "unconditional logistic")),
        ("gán đa trị", ("gán đa trị", "Multiple Imputation", "MICE")),
        ("hồi quy logistic", ("hồi quy logistic", "logistic")),
        # 17/12/2026 (loại 8/23, ca–thuần tập): biện pháp G1 «Cox có trọng số Prentice … Barlow … sai số chuẩn vững» neo
        # vào SAP §4 (cùng chữ «Cox có trọng số») — đứng trước «hồi quy Cox» vì biện pháp không có cụm đó
        ("Cox có trọng số", ("Cox có trọng số",)),
        ("hồi quy Cox", ("hồi quy Cox", "Cox")),
        ("hồi quy Poisson", ("hồi quy Poisson", "Poisson")),
        ("hiệu chỉnh đa biến", ("hiệu chỉnh đa biến", "đa biến")),
        ("DAG", ("DAG",)),
        ("phân tầng", ("phân tầng",)),
        # 04/12/2026 (kịch bản ITS): biện pháp «định nghĩa thay thế …» neo vào DÒNG SAP §9 do dinh_nghia_thay_the sinh
        # («Định nghĩa thay thế của kết cục chính `…`») — không neo cụm trơn «định nghĩa thay thế» vì §8 («Điều chỉnh: …
        # định nghĩa thay thế và độ nhạy chỉ diễn giải thăm dò») đứng trước và không phải nơi xử lý sai lệch
        ("định nghĩa thay thế", ("định nghĩa thay thế của kết cục chính",)),
        # 10/12/2026 (YC-06, ngẫu nhiên Mendel): đa hiệu ngang ⇒ MR-Egger/trung vị có trọng số (SAP §4); phân tầng quần
        # thể ⇒ «thành phần chính» đã hiệu chỉnh trong GWAS gốc (SAP §5 «Giả định»)
        ("MR-Egger", ("MR-Egger",)),
        ("trung vị có trọng số", ("trung vị có trọng số",)),
        # 24/12/2026: nhiễu do chỉ định ⇒ trọng số nghịch đảo xác suất điều trị (SAP §4); mất theo dõi ở chuỗi ca ⇒ ca
        # đầy đủ (SAP §6)
        ("trọng số nghịch đảo xác suất điều trị", ("trọng số nghịch đảo xác suất điều trị", "nghịch đảo xác suất")),
        ("ca đầy đủ", ("ca đầy đủ",)),
        ("thành phần chính", ("thành phần chính",)),
        # 17/12/2026 (loại 11/23, sinh thái): nhiễu cấp khu vực ⇒ hiệu chỉnh hiệp biến cấp khu vực định trước và hệ số
        # phóng đại phương sai (cùng chữ ở SAP §4 của biến thể)
        ("hiệp biến cấp khu vực", ("hiệp biến cấp khu vực định trước", "hiệp biến cấp khu vực")),
        ("hệ số phóng đại phương sai", ("hệ số phóng đại phương sai",)),
        # 17/12/2026 (loại 12/23, liên quan di truyền): lỗi định kiểu gen ⇒ mẫu lặp mù và cân bằng Hardy–Weinberg
        # ở nhóm chứng; phân tầng quần thể ⇒ cùng quần thể nguồn và ghép theo dân tộc (cùng chữ ở SAP §5)
        ("mẫu lặp mù", ("mẫu lặp mù",)),
        ("cân bằng Hardy–Weinberg", ("cân bằng Hardy–Weinberg",)),
        ("ghép theo dân tộc", ("ghép theo dân tộc",)),
    )

    @staticmethod
    def _tim_nguyen_van(cum: str, muc: Dict[str, str]) -> Optional[Tuple[str, str]]:
        """(mục, đoạn NGUYÊN VĂN trong SAP) của lần xuất hiện đầu (không phân biệt hoa thường) — để neo đúng chữ SAP."""
        for k in sorted(muc, key=int):
            i = muc[k].casefold().find(cum.casefold())
            if i >= 0:
                return k, muc[k][i:i + len(cum)]
        return None

    def _ghi_doi_chieu_sai_lech_sap(self) -> None:
        """Thống kê viên đối chiếu TỪNG biện pháp kiểm soát sai lệch đã chốt ở G1 với mục SAP xử lý nó
        (`_doi-chieu-sai-lech-sap.csv`, khuôn tools/doi_chieu_sai_lech_sap.py) — như đề tài thật C1a/BTM.

        22/11/2026 (kiểm 13 khâu): ba kịch bản quan sát khai 2–4 sai lệch ở G1 mà không có bảng đối chiếu ⇒ trục
        «Kiểm soát sai lệch G1 ↔ SAP» CHƯA ĐỦ ĐỂ SO. Neo chỉ là cụm phương pháp có NGUYÊN VĂN trong cả biện pháp lẫn mục
        SAP; không tìm được ⇒ để «[CẦN …]» cho bộ kiểm báo lỗi (không đoán mục SAP)."""
        import doi_chieu_sai_lech_sap as DS  # noqa: PLC0415

        tep = self.out / "_doi-chieu-sai-lech-sap.csv"
        meta = self._meta()
        if tep.is_file() or not DS.sai_lech_g1(meta):
            return
        muc = DS.muc_sap(self.out, self.study)
        dong = []
        for r, bc in zip(DS.khung(meta), DS.sai_lech_g1(meta)):
            bp = bc["bien_phap"]
            if r["can_phan_tich"] == "co":
                neo, cac_muc, da_xet = [], [], []
                ung_vien = [cach for cum, cach in self._NEO_PHAN_TICH if cum.casefold() in bp.casefold()]
                # phân tích độ nhạy: neo là ĐIỀU nó làm (đoạn sau cụm, tới dấu ; hoặc .), vd «loại người theo dõi dưới
                # 12 tháng» — tiêu đề §9 «PHÂN TÍCH ĐỘ NHẠY» không nằm trong thân mục nên không làm neo được
                for m in re.finditer(r"phân tích độ nhạy\s+(?:với\s+|bằng\s+)?([^;.]+)", bp, re.IGNORECASE):
                    cau = m.group(1).strip()
                    tu = cau.split()
                    ung_vien.append(tuple(" ".join(tu[i:]) for i in range(0, max(1, len(tu) - 2))))
                for cach in ung_vien:
                    if cach in da_xet:
                        continue
                    da_xet.append(cach)
                    tim = next((t for t in (self._tim_nguyen_van(c, muc) for c in cach) if t), None)
                    if tim and not any(tim[1].casefold() in n.casefold() or n.casefold() in tim[1].casefold()
                                       for n in neo):
                        neo.append(tim[1])
                        cac_muc += [tim[0]] if tim[0] not in cac_muc else []
                r.update(sap_muc="; ".join(f"§{k}" for k in cac_muc) or "[CẦN §]",
                         sap_neo=" | ".join(neo) or "[CẦN NEO]", noi_khac="")
            else:
                r.update(sap_muc="", sap_neo="",
                         noi_khac="đề cương — mục đối tượng và phương pháp (biện pháp ở khâu thiết kế, thu thập)")
            dong.append(r)
        cot = ["sai_lech", "can_phan_tich", "sap_muc", "sap_neo", "noi_khac", "ghi_chu"]
        with tep.open("w", encoding="utf-8", newline="") as fh:  # da-nen: bo-qua (CSV RFC 4180 — khuôn đối chiếu)
            w = csv.DictWriter(fh, fieldnames=cot, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(dong)

    # ── G5: nhập kép (Excel + SPSS) → tiếp nhận → làm sạch → DMP/vận hành → khoá → ký
    def _dong_moi_nguoi(self) -> int:
        """Số dòng dữ liệu của một người: 1, riêng thiết kế tự đối chứng là 1 cửa sổ nguy cơ cộng số cửa sổ đối chứng.
        24/12/2026: bộ giả lập sinh 894 dòng vì G3 đếm nhầm 894 người; G3 nay ghi 298 người."""
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        gc = (self.kb.get("bien_the") or {}).get("ghep_cap") or {}
        return 1 + int(gc.get("so_chung") or 2) if gc and BTTK.tu_doi_chung(self._meta()) else 1

    def _n_g3(self) -> int:
        cp3 = self._cp("G3")
        n = int(cp3.get("confirmed_n") or cp3.get("n_adjusted") or 0)
        return n or 60

    def _ghi_excel(self, mau: Path, ra: Path, hang: Sequence[Mapping[str, Any]],
                   sai: Mapping[Tuple[str, str], Any]) -> None:
        """Người nhập lần 1 gõ phiếu vào mẫu Excel của hệ (mỗi biểu mẫu một trang, tên biến dòng 1, dữ liệu từ dòng 4).

        VÁ 17/11/2026 (diễn tập trên khung BTM, 6 biểu mẫu): bản cũ chỉ ghi trang PHIẾU đầu tiên ⇒ năm trang còn lại
        trống ⇒ so nhập kép báo 25.556 ô lệch giả (lỗi của bộ giả lập, không phải của công cụ). Nay ghi MỌI trang có cột
        mã nghiên cứu ở dòng 1; mỗi mã một hàng ở mọi trang (công cụ nhập đòi vậy — `kiem_trang_thieu`), câu bị nhánh
        ẩn để trống."""
        import openpyxl  # noqa: PLC0415

        wb = openpyxl.load_workbook(mau)
        khoa = ten_khoa_ban_ghi(hang)
        # trang PHIẾU là trang có cột mã nghiên cứu ở dòng 1 (mẫu còn HUONG_DAN, _DANH_MUC, TU_DIEN, _META)
        trang = [w for w in wb.worksheets if khoa in [c.value for c in w[1]]] or [wb.worksheets[0]]
        for ws in trang:
            ten = [c.value for c in ws[1]]
            for i, r in enumerate(hang):
                for j, t in enumerate(ten):
                    if t:
                        v = sai.get((str(r.get(khoa)), t), r.get(t))
                        if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                            v = date.fromisoformat(v)
                        ws.cell(row=4 + i, column=j + 1, value=v)
        wb.save(ra)

    def _ghi_sav(self, mau: Path, ra: Path, hang: Sequence[Mapping[str, Any]],
                 sai: Mapping[Tuple[str, str], Any]) -> Dict[str, Any]:
        """Người nhập lần 2 gõ phiếu vào mẫu .sav của hệ BẰNG SPSS (API spss.Dataset của Python đi kèm SPSS)."""
        import shutil  # noqa: PLC0415
        import tempfile  # noqa: PLC0415

        import cau_noi_spss as SP  # noqa: PLC0415

        tam = Path(tempfile.mkdtemp(prefix="gltv_sav_", dir=str(SP._goc_tam_ngan())))
        try:
            shutil.copy2(mau, tam / "mau.sav")
            khoa = ten_khoa_ban_ghi(hang)
            dl = [{k: sai.get((str(r.get(khoa)), k), v) for k, v in r.items()} for r in hang]
            (tam / "dl.json").write_text(json.dumps(dl, ensure_ascii=False), encoding="utf-8", newline="\n")
            (tam / "nhap.py").write_text(MA_NHAP_SAV, encoding="utf-8", newline="\n")
            ma, out, err = SP.chay_python_spss(SP.tim_spss(), [str(tam / "nhap.py"), str(tam / "mau.sav"),
                                                               str(tam / "dl.json"), str(tam / "ra.sav")],
                                               thu_muc=tam, thoi_han=900)
            if (tam / "ra.sav").is_file():
                shutil.copy2(tam / "ra.sav", ra)
            return {"ma": ma, "loi": [x for x in err.splitlines() if x.strip()][-4:],
                    "ra": out.strip().splitlines()[-2:]}
        finally:
            shutil.rmtree(tam, ignore_errors=True)

    def g5(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        self.chay("G5 sinh bộ công cụ (từ điển REDCap, DMP)", "run_g5_auto.py", "--study", self.study)
        da_hoi: Dict[str, str] = {}
        for tep in sorted(self.out.glob(f"G5_*{self.study}*.md")):
            self.hoan_thien_tep("G5", tep, list(hs.get("tra_loi_G5", [])) + list(TRA_LOI_G5_G9_CHUNG)
                                + list(TRA_LOI_CHUNG), da_hoi)
        # dữ liệu mô phỏng theo bộ biến + giả định G3; ca bắt chéo: N là số người, mỗi người một dòng cho mỗi cửa sổ
        n = self._n_g3() * self._dong_moi_nguoi()
        dl_redcap = self.kb.get("du_lieu_redcap")
        tu_dien_g5 = self.out / f"G5_REDCap_dictionary_{self.study}.csv"
        if (self.kb.get("bien_the") or {}).get("du_lieu_that"):
            # 24/11/2026 (đề tài đối chứng công khai): phiếu gốc = bộ dữ liệu THẬT đã công bố (kiểm SHA-256 trước khi
            # đọc) — đi qua ĐÚNG đường nhập kép, tiếp nhận, làm sạch, khoá như dữ liệu thu thập
            import gia_lap_doi_chung as GDC  # noqa: PLC0415

            hang = GDC.hang_du_lieu_that(self.kb)
        elif dl_redcap and tu_dien_g5.is_file():
            # 17/11/2026 (diễn tập trên khung THẬT): sinh theo đúng từ điển G5 — logic nhánh, calc, khoảng, thứ tự
            # ngày — để dữ liệu mô phỏng đi qua đúng cổng tiếp nhận mà dữ liệu thật sẽ đi qua.
            import sinh_du_lieu_redcap as SR  # noqa: PLC0415

            hm = getattr(SR, dl_redcap["hinh_mau"]) if isinstance(dl_redcap.get("hinh_mau"), str) else dl_redcap.get(
                "hinh_mau")
            # «N_G3» ⇒ đúng cỡ mẫu G3 đã chốt; trần số hồ sơ mở = so_ho_so hoặc hệ số × N (tuyển/trích tới khi đủ N)
            dk = dl_redcap.get("dung_khi")
            if dk:
                dk = [dk[0], n if str(dk[1]) == "N_G3" else int(dk[1])]
            tran = int(dl_redcap.get("so_ho_so") or 0) or int(float(dl_redcap.get("so_ho_so_he_so") or 1) * n)
            hang = SR.sinh(SR.doc_tu_dien(tu_dien_g5), tran, hm, dung_khi=dk)
        else:
            hang = sinh_du_lieu(self.thiet_ke, self.kb["bien_so"], _gp(self._meta(), "G3"), n,
                                bien_the=self.kb.get("bien_the"),
                                ky=(self.lich["tu"], self.lich["tuyen_den"]),
                                khai_phan_bo=_gp(self._meta(), "G1").get("randomisation"))
        self._khai_thoi_gian_thu_thap(hang)
        nl = self.repo.parent / "nhap_lieu"
        nl.mkdir(parents=True, exist_ok=True)
        self._khai_nguong_sai_nhap_lieu(hs)
        # biến thể «dữ liệu thiếu» (16/11/2026): PI khai mã thiếu cho cột hồi cứu hay trống TRƯỚC khi dựng mẫu nhập —
        # ô bắt buộc không được để trống; người nhập ghi mã (Excel: chữ «KDD»; SPSS: nhãn giá trị = mã số thay).
        th = (self.kb.get("bien_the") or {}).get("thieu") or {}
        hang_x, hang_s = hang, hang
        if th.get("ma"):
            import nhap_lieu_excel as NL  # noqa: PLC0415

            mt_p = self.out / "_ma-thieu-theo-bien.csv"
            with mt_p.open("w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["bien", "ma", "nhan"])
                w.writerows([[c, th["ma"], th.get("nhan") or th["ma"]] for c in th.get("cot") or []])
            so = NL.ma_chu_so(NL.SP.doc_ma_thieu(mt_p)).get(th["ma"])
            hang_x = [{k: (th["ma"] if v is None and k in th["cot"] else v) for k, v in r.items()} for r in hang]
            hang_s = [{k: (so if v is None and k in th["cot"] else v) for k, v in r.items()} for r in hang]
            self.buoc.append({"buoc": f"PI khai mã thiếu {th['ma']} cho {', '.join(th['cot'])}",
                              "lenh": "_ma-thieu-theo-bien.csv", "ma": 0, "crash": False,
                              "cuoi": [f"mã số thay trong SPSS: {so}"]})
            self._cap_nhat_bang_bien_g3("PI khai mã thiếu theo biến")
        (nl / "PHIEU_GOC_mo_phong.json").write_text(json.dumps(hang, ensure_ascii=False, indent=1), encoding="utf-8",
                                                    newline="\n")
        self.chay("Nhập liệu — mẫu Excel", "nhap_lieu_excel.py", "mau", "--study", self.study, "--ra",
                  str(nl / "MAU.xlsx"), "--so-dong", str(len(hang) + 10))
        # 17/11/2026 (16 kịch bản vào CI): máy chạy CI không có IBM SPSS Statistics (phần mềm bản quyền) ⇒ người nhập
        # lần 2 dùng Excel thay SPSS; so nhập kép Excel ↔ Excel. Máy có SPSS vẫn đi đường SPSS như cũ.
        import cau_noi_spss as SP  # noqa: PLC0415

        try:
            co_spss = bool(SP.tim_spss())
        except Exception:  # noqa: BLE001 — KhongDoDuoc: máy không cài SPSS
            co_spss = False
        if co_spss:
            self.chay("Nhập liệu — mẫu SPSS (.sav)", "nhap_lieu_excel.py", "mau", "--study", self.study, "--dang",
                      "sav", "--ra", str(nl / "MAU.sav"))
        else:
            self.buoc.append({"buoc": "Nhập liệu — mẫu SPSS (.sav)", "lenh": "—", "ma": None, "crash": False,
                              "cuoi": ["máy không có IBM SPSS Statistics — người nhập lần 2 dùng Excel"]})
        lan1, lan2 = cai_loi_nhap(hang)
        self.du_lieu = {"n": len(hang), "loi_cai_lan1": len(lan1), "loi_cai_lan2": len(lan2)}
        if (self.kb.get("bien_the") or {}).get("du_lieu_that"):
            self.du_lieu["nguon_that"] = self.kb["bien_the"]["du_lieu_that"]
        if not (nl / "MAU.xlsx").is_file():
            # 17/11/2026 (kịch bản chân thực): G5 không dựng được từ điển (vd SAP chưa khoá vì G3 còn REVIEW) ⇒ không có
            # mẫu nhập. Dừng GỌN với lý do của hệ — bản cũ sập FileNotFoundError, che mất cổng thật đang chặn.
            self.dung = self.dung or "g5:khong_co_mau_nhap_lieu"
            return
        self._ghi_excel(nl / "MAU.xlsx", nl / "lan1_excel.xlsx", hang_x, lan1)
        if co_spss:
            sav = self._ghi_sav(nl / "MAU.sav", nl / "lan2_spss.sav", hang_s, lan2)
            self.du_lieu["nhap_spss"] = sav
            lan2_tep, ten_so = nl / "lan2_spss.sav", "Nhập liệu — so nhập kép (Excel ↔ SPSS)"
        else:
            self._ghi_excel(nl / "MAU.xlsx", nl / "lan2_excel.xlsx", hang_x, lan2)
            self.du_lieu["nhap_spss"] = {"ma": None, "loi": ["không có SPSS — lần 2 nhập bằng Excel"]}
            lan2_tep, ten_so = nl / "lan2_excel.xlsx", "Nhập liệu — so nhập kép (Excel ↔ Excel, máy không có SPSS)"
        r = self.chay(ten_so, "nhap_lieu_excel.py", "so-sanh", "--study", self.study,
                      "--excel1", str(nl / "lan1_excel.xlsx"), "--excel2", str(lan2_tep), "--ra",
                      str(nl / "so_sanh_1"))
        lech = _doc_csv(nl / "so_sanh_1" / "NHAP_KEP_chi_tiet.csv")
        self.du_lieu["o_lech_bat_duoc"] = len(lech)
        self._nhap_lai_neu_vuot_nguong(nl, hang_x)
        # đối chiếu phiếu gốc: sửa CẢ hai bản về đúng phiếu gốc, nhập lại bản sạch qua cổng tiếp nhận
        self._ghi_excel(nl / "MAU.xlsx", nl / "lan1_excel_da_sua.xlsx", hang_x, {})
        self.chay("Nhập liệu — tiếp nhận bản đã đối chiếu", "nhap_lieu_excel.py", "nhap", "--study", self.study,
                  "--excel", str(nl / "lan1_excel_da_sua.xlsx"), "--ra", str(nl / "ra_cuoi"), "--tiep-nhan")
        _ = r
        raw = ((self._meta().get("real_data_intake") or {}).get("raw_readonly_path"))
        if not raw:
            self.dung = self.dung or "G5:khong_tiep_nhan_duoc"
            return
        tu_dien = self.out / f"G5_REDCap_dictionary_{self.study}.csv"
        self.chay("G5 làm sạch", "clean_research_dataset.py", "--study", self.study, "--data",
                  str(self.repo / "exports" / self.study / raw) if not Path(raw).is_absolute() else raw,
                  *(["--dictionary", str(tu_dien)] if tu_dien.is_file() else []))
        bc = _doc_json(self.out / "DATA_CLEANING_report.json")
        self.du_lieu["lam_sach"] = {k: bc.get(k) for k in ("status", "open_query_count", "ready_for_lock",
                                                          "clean_dataset_path", "query_log")}
        self._van_hanh_g5()
        self._chot_dmp()
        nay = self._ngay_khoa()
        tham = ["--study", self.study, "--clean-data", str(self.out / str(bc.get("clean_dataset_path") or "")),
                "--dictionary", str(tu_dien), "--cleaning-report", str(self.out / "DATA_CLEANING_report.json"),
                "--operational-readiness", str(self.out / "G5_OPERATIONAL_READINESS.json"), "--lock-date", nay,
                "--reviewer-role", "DATA_GOVERNANCE_QA_REVIEWER", "--reviewer-ref", "GIA-LAP-DM",
                "--sap-version", "1.0",
                "--confirm-deidentified", "--confirm-clean-copy", "--confirm-no-open-query", "--confirm-sap-locked",
                "--confirm-dictionary-crf-aligned", "--confirm-access-control-reviewed",
                "--confirm-backup-restore-tested", "--confirm-retention-plan",
                "--confirm-protocol-deviations-reconciled", "--confirm-audit-trail-reviewed"]
        if bc.get("query_log"):
            tham += ["--query-log", str(self.out / str(bc["query_log"]))]
        if self.thiet_ke == "qualitative":
            self._ban_go_bang(hang)
        self.chay("G5 khoá dữ liệu (quản lý dữ liệu)", "lock_analysis_dataset.py", *tham)
        if self.thiet_ke == "sr_ma":
            self._bang_trich_xuat_sr()
        self.cong["G5_truoc_ky"] = {"trang_thai": self.cham("G5"),
                                    "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G5", self.study, self.out,
                                                                                 self.repo))}
        self._ky("G5", "G5_checkpoint.json", "DATA_GOVERNANCE_QA_REVIEWER", "GIA-LAP-DM")
        self._ky("G5", "G5_checkpoint.json", "PI", "GIA-LAP-PI")
        self.cong["G5"] = {"trang_thai": self.cham("G5")}
        self._go_mu_theo_ke_hoach()
        self.do_truc("sau_G5")

    def _bang_trich_xuat_sr(self) -> None:
        """Tổng quan hệ thống (G5-T2, agent trich-xuat-y-van): từ bộ dữ liệu ĐÃ KHOÁ, ghi bảng trích xuất cấp nghiên cứu
        `06_phan_tich_R/study_level_extraction.csv` mà script gộp G6 đọc (hợp đồng cột ở
        `hoi_dong_cong._kiem_bang_trich_xuat`: study, year + event.e/n.e/event.c/n.c).

        18/11/2026 (đo 24 đề tài giả lập): trước đây bộ giả lập không ghi tệp này ⇒ G5-T2 của cả hai kịch bản tổng quan
        báo thiếu đầu ra. Chỉ lấy nghiên cứu ĐƯỢC ĐƯA VÀO: mọi cột tiêu chuẩn chọn `tc_*` = 1, mọi lý do loại `lt_*` = 0
        (khi phiếu có các cột đó) và đủ bốn số của bảng 2x2. Năm: cột `nam_cong_bo` nếu có, không thì năm trong mã
        nghiên cứu («TN01-2016»)."""
        import hashlib  # noqa: PLC0415

        import bien_the_thiet_ke as BT  # noqa: PLC0415

        _meta = getattr(self, "_meta", None)  # phép thử gọi hàm này với đối tượng giả không có _meta
        if callable(_meta) and BT.khong_gop_dinh_luong(_meta()):
            # 11/12/2026 (YC-06): tổng quan phạm vi không gộp ⇒ không có bảng cho phân tích gộp; bảng lập bản đồ chính
            # là bộ dữ liệu G5 đã khoá (G5-T2 không áp dụng — hoi_dong_cong._ap_dung). Vẫn báo cáo loại toàn văn.
            TronVong._bao_cao_loai_toan_van_sr(self)
            self.buoc.append({"buoc": "G5-T2 bảng trích xuất cấp nghiên cứu", "lenh": "—", "ma": None, "crash": False,
                              "cuoi": ["không áp dụng — biến thể không gộp định lượng; bảng lập bản đồ là bộ dữ liệu "
                                       "G5 đã khoá"]})
            return
        mf = _doc_json(self.out / "DATA_LOCK_manifest.json")
        khoa = self.out / str(mf.get("locked_dataset_path") or "")
        if not mf.get("locked_dataset_path") or not khoa.is_file():
            self.buoc.append({"buoc": "G5-T2 bảng trích xuất cấp nghiên cứu", "lenh": "—", "ma": None,
                              "crash": False, "cuoi": ["chưa có bộ dữ liệu đã khoá — không dựng bảng trích xuất"]})
            return
        cot_so = (("event.e", "bien_co_can_thiep"), ("n.e", "n_can_thiep"), ("event.c", "bien_co_chung"),
                  ("n.c", "n_chung"))
        them = ("thuoc_sglt2", "theo_doi_thang", "rob2_tong")
        # 11/12/2026 (YC-06 — gộp mạng lưới): mỗi thử nghiệm MỘT so sánh — bộ hiệu ứng (TE, seTE) = (log HR, SE) của
        # hợp đồng G5-T2 (`hoi_dong_cong._kiem_bang_trich_xuat`) kèm hai can thiệp (treat1, treat2 — dạng `pairwise()`
        # của netmeta); số thực giữ nguyên, không ép số nguyên như bảng 2x2
        nma = callable(_meta) and BT.thiet_ke_hinh(_meta()) == "gop_mang_luoi"
        if nma:
            cot_so = (("TE", "log_hr"), ("seTE", "se_log_hr"))
            them = ("can_thiep_1", "can_thiep_2", "n_ngau_nhien", "theo_doi_nam", "rob2_tong")
        ra: List[Dict[str, str]] = []
        with khoa.open(encoding="utf-8-sig", newline="") as fh:
            for d in csv.DictReader(fh):
                d = {k: (v or "").strip() for k, v in d.items()}
                if any(d[c] != "1" for c in d if c.startswith("tc_")) or any(
                        d[c] != "0" for c in d if c.startswith("lt_")):
                    continue
                if not all(d.get(c) for _m, c in cot_so):
                    continue
                nam = d.get("nam_cong_bo") or (re.search(r"(?:19|20)\d{2}", d.get("study_id", "")) or [""])[0]
                # 22/11/2026 (PRISMA 2020 mục 17): người trích ghi trích dẫn báo cáo nguồn của từng nghiên cứu — bản
                # ghi đăng ký thử nghiệm (mã + năm); thiếu mã đăng ký thì KHÔNG có cột trích dẫn (bộ sinh G7 để ô [CẦN])
                dk = d.get("ma_dang_ky", "")
                ra.append({"study": d.get("study_id", ""), "year": nam,
                           **{moi: (d[c] if nma else str(int(float(d[c])))) for moi, c in cot_so},
                           **{c: d.get(c, "") for c in them if c in d},
                           **({"trich_dan": f"{dk}, {nam}" if nam else dk} if dk else {})})
        dich = self.out / TEP_TRICH_XUAT_SR
        dich.parent.mkdir(parents=True, exist_ok=True)
        cot_tc = ["trich_dan"] if ra and all("trich_dan" in r for r in ra) else []
        with dich.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["study", "year", *(m for m, _c in cot_so),
                                               *(c for c in them if ra and c in ra[0]), *cot_tc],
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(ra)
        TronVong._bao_cao_loai_toan_van_sr(self)  # gọi qua lớp: phép thử dựng `self` tối giản (out, buoc)
        self.buoc.append({"buoc": "G5-T2 bảng trích xuất cấp nghiên cứu (trích xuất y văn)", "lenh": TEP_TRICH_XUAT_SR,
                          "ma": 0, "crash": False,
                          "cuoi": [f"{len(ra)} nghiên cứu được đưa vào · sha256 "
                                   f"{hashlib.sha256(dich.read_bytes()).hexdigest()[:12]}"]})

    def _bao_cao_loai_toan_van_sr(self) -> None:
        """Tổng quan hệ thống (nhóm sàng lọc, PRISMA 2020 mục 16b): danh sách báo cáo đọc toàn văn có vẻ đạt tiêu chí
        nhưng bị loại — trích dẫn (PMID đã tra) + lý do theo đúng một nhóm lý do của sổ sàng lọc — ghi
        `run_g7_auto.TEP_LOAI_TOAN_VAN_TQ` mà bộ sinh G7 đọc. Nguồn: hồ sơ đề tài `sang_loc_toan_van_loai` (thử nghiệm
        THẬT, lý do loại kiểm được từ tóm tắt bài gốc). Hồ sơ không khai ⇒ không ghi (G7 để ô [CẦN])."""
        import run_g7_auto as G7A  # noqa: PLC0415

        ds = ((getattr(self, "kb", None) or {}).get("ho_so_tron_vong") or {}).get("sang_loc_toan_van_loai") or []
        if not ds:
            return
        dich = self.out / G7A.TEP_LOAI_TOAN_VAN_TQ
        dich.parent.mkdir(parents=True, exist_ok=True)
        with dich.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["bao_cao", "trich_dan", "nhom_ly_do", "ly_do"], lineterminator="\n")
            w.writeheader()
            w.writerows(dict(x) for x in ds)
        self.buoc.append({"buoc": "Nhóm sàng lọc lập danh sách báo cáo toàn văn bị loại (PRISMA 2020 mục 16b)",
                          "lenh": G7A.TEP_LOAI_TOAN_VAN_TQ, "ma": 0, "crash": False,
                          "cuoi": [f"{len(ds)} báo cáo bị loại kèm trích dẫn và lý do"]})

    def _cau_phan_dinh_tinh_hon_hop(self) -> None:
        """Đề tài HỖN HỢP giải thích tuần tự (vai nhóm định tính giả lập, 22/11/2026 — COREQ/SRQR): sau khi khoá phân
        tích định lượng, chọn có chủ đích người nhóm can thiệp theo kết quả tháng 6 (đạt/không đạt) từ dữ liệu đã
        khoá, ghi người từ chối kèm lý do, phỏng vấn, gỡ băng ĐÃ KHỬ ĐỊNH DANH (mã PVnn, không mang mã người tham gia
        của thử nghiệm) và ghi kết quả phân tích chủ đề vào `run_g7_auto.TEP_KET_QUA_DINH_TINH_HH`. Lời kể là DỮ LIỆU
        MÔ PHỎNG CÓ KIỂM SOÁT (`CHU_DE_DINH_TINH_HON_HOP`; nhãn giả lập ở đầu mỗi bản gỡ băng và khoá `nguon` của tệp
        kết quả); số đếm tính từ chính các bản gỡ băng đã sinh. Đề tài không khai hỗn hợp / thiếu dữ liệu khoá ⇒ không
        làm gì."""
        import hon_hop as HH  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415

        if not HH.khoi(self._meta()):
            return
        ts = next((x.get("tham_so") or {} for x in ((self.kb.get("ho_so_tron_vong") or {}).get("g6") or [])
                   if x.get("vai") == "chinh"), {})
        kc, nhom = ts.get("outcome"), ts.get("group")
        mf = _doc_json(self.out / "DATA_LOCK_manifest.json")
        hang = _doc_csv(self.out / str(mf.get("locked_dataset_path") or "")) if mf.get("locked_dataset_path") else []
        if not (kc and nhom and hang):
            return
        cs = sorted((r for r in hang if str(r.get(nhom)).strip() in ("1", "1.0")),
                    key=lambda r: str(r.get("record_id")))
        theo_kq = {1: [r for r in cs if str(r.get(kc)).strip() in ("1", "1.0")],
                   0: [r for r in cs if str(r.get(kc)).strip() in ("0", "0.0")]}
        tu_choi = {1: [("Không sắp xếp được thời gian", 1)],
                   0: [("Không sắp xếp được thời gian", 1), ("Không đồng ý ghi âm", 1)]}
        tu_dien = {r.get("Variable / Field Name"): r
                   for r in _doc_csv(self.out / f"G5_REDCap_dictionary_{self.study}.csv")}
        ma_nu = next((m.split(",")[0].strip() for m in str((tu_dien.get("gioi") or {}).get(
            "Choices, Calculations, OR Slider Labels") or "").split("|") if m.split(",")[-1].strip() == "Nữ"), None)
        thu = self.out / G7A.THU_MUC_BAN_GO_BANG_HH
        thu.mkdir(parents=True, exist_ok=True)
        so_moi = 0
        khong: Dict[str, int] = {}
        pv: List[Tuple[str, int, str, Mapping[str, Any]]] = []
        for kq in (1, 0):
            moi = theo_kq[kq][:10]
            so_moi += len(moi)
            bo = sum(n for _l, n in tu_choi[kq])
            for ly, n in tu_choi[kq]:
                khong[ly] = khong.get(ly, 0) + n
            ds_cd = CHU_DE_DINH_TINH_HON_HOP[kq]
            for i, r in enumerate(moi[:max(0, len(moi) - bo)]):
                pv.append((f"PV{len(pv) + 1:02d}", kq, ds_cd[i % len(ds_cd)][0], r))
        if not pv:
            return
        loi = {ten: ke for kq in CHU_DE_DINH_TINH_HON_HOP for ten, ke in CHU_DE_DINH_TINH_HON_HOP[kq]}
        for ma, kq, cd, _r in pv:
            (thu / f"{ma}.txt").write_text(
                f"BẢN GỠ BĂNG ĐÃ KHỬ ĐỊNH DANH — {ma} ({GL.NHAN}; cấu phần định tính mô phỏng có kiểm soát)\n\n"
                "Người phỏng vấn: Anh/chị có thể kể lại những tháng nhận tin nhắn nhắc uống thuốc?\n"
                f"Người tham gia: {loi[cd]}\n"
                "Người phỏng vấn: Theo anh/chị, tin nhắn có ích ở điểm nào và chưa phù hợp ở điểm nào?\n"
                "Người tham gia: " + ("Tin nhắn ngắn, dễ hiểu; tôi muốn giữ giờ gửi như hiện nay.\n" if kq == 1 else
                                      "Nên gửi vào buổi tối và nhắc lại nếu tôi chưa trả lời.\n"),
                encoding="utf-8", newline="\n")
        tuoi = sorted(float(r["tuoi"]) for *_x, r in pv if str(r.get("tuoi") or "").replace(".", "", 1).isdigit())
        n_nu = sum(1 for *_x, r in pv if ma_nu is not None and str(r.get("gioi")).strip() in (ma_nu, f"{ma_nu}.0"))
        dac = (f"{sum(1 for x in pv if x[1] == 1)} người đạt và {sum(1 for x in pv if x[1] == 0)} người không đạt kiểm "
               "soát huyết áp tại tháng 6, đều thuộc nhóm can thiệp" + (f"; {n_nu} nữ" if ma_nu is not None else "")
               + (f"; tuổi trung vị {int(statistics.median(tuoi))} (khoảng {int(tuoi[0])}–{int(tuoi[-1])})"
                  if tuoi else ""))
        nhom_kq = {1: "người đạt kiểm soát huyết áp tại tháng 6", 0: "người không đạt kiểm soát huyết áp tại tháng 6"}
        chu_de = [{"ten": ten, "so_ban": sum(1 for x in pv if x[2] == ten),
                   "ban_go_bang": [x[0] for x in pv if x[2] == ten], "nhom": nhom_kq[kq]}
                  for kq in (1, 0) for ten, _k in CHU_DE_DINH_TINH_HON_HOP[kq]]
        kq_dt = {"nguon": "MÔ PHỎNG CÓ KIỂM SOÁT — bộ giả lập trọn vòng; không phải dữ liệu người bệnh",
                 "so_moi": so_moi, "khong_tham_gia": khong, "so_phong_van": len(pv), "dac_diem": dac,
                 "chu_de": [c for c in chu_de if c["so_ban"]], "tong_ban": len(pv)}
        kq_dt["bang_tich_hop"] = self._bang_tich_hop_mo_phong(
            *([c["ten"] for c in kq_dt["chu_de"] if c["nhom"] == nhom_kq[k]] for k in (1, 0)))
        (self.out / G7A.TEP_KET_QUA_DINH_TINH_HH).write_text(json.dumps(kq_dt, ensure_ascii=False, indent=2),
                                                             encoding="utf-8", newline="\n")
        with (self.out / G7A.TEP_TRICH_LOI_HH).open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([["transcript_id", "chu_de", "trich_loi"]] + [
                [c["ban_go_bang"][0], c["ten"], loi[c["ten"]]] for c in kq_dt["chu_de"]])
        self.du_lieu["cau_phan_dinh_tinh"] = {"so_moi": so_moi, "so_phong_van": len(pv)}
        self.buoc.append({"buoc": "Nhóm định tính: chọn có chủ đích, phỏng vấn, gỡ băng, phân tích chủ đề (đề tài "
                                  "hỗn hợp)", "lenh": G7A.TEP_KET_QUA_DINH_TINH_HH, "ma": 0, "crash": False,
                          "cuoi": [f"mời {so_moi} · phỏng vấn {len(pv)} · {len(kq_dt['chu_de'])} chủ đề"]})

    def _bang_tich_hop_mo_phong(self, dat: List[str], khong_dat: List[str]) -> List[Dict[str, Any]]:
        """Vai nhóm tích hợp (24/12/2026): đặt kết quả G6 cạnh chủ đề định tính theo từng nội dung G1 đã khai. Số ở ô
        định lượng đọc từ chính tóm tắt G6 của lượt giả lập; chủ đề do kịch bản mô phỏng."""
        import bieu_do_chung as BC  # noqa: PLC0415
        import hon_hop as HH  # noqa: PLC0415

        def nhanh(tep: str) -> List[str]:
            po = _doc_json(self.out / tep).get("primary_outcome") or {}
            return [f"{g['events']}/{g['n']} ({BC.phan_tram(g['events'] / g['n'], 1)})"
                    for g in (po.get("group_1"), po.get("group_0")) if g and g.get("n")]

        chinh, at = nhanh("G6_analysis_summary.json"), nhanh("G6_TH_bien_co_bat_loi_analysis_summary.json")
        nd = [r["chu_de"] for r in HH.chu_de_tich_hop(self._meta())]
        if len(chinh) != 2 or len(at) != 2 or len(nd) != 3:
            return []
        g = (_doc_json(self.out / "G6_analysis_summary.json").get("primary_outcome") or {})["group_1"]
        return [
            {"noi_dung": nd[0], "chu_de": dat,
             "dinh_luong": f"Kiểm soát huyết áp tháng 6: nhóm tin nhắn {chinh[0]}, nhóm chứng {chinh[1]}",
             "nhan_dinh": "Hội tụ: người đạt kiểm soát kể đúng cơ chế mà chương trình nhắm tới, tin nhắn đúng giờ "
                          "thành thói quen uống thuốc"},
            {"noi_dung": nd[1], "chu_de": khong_dat,
             "dinh_luong": f"Không đạt kiểm soát trong nhóm tin nhắn: {g['n'] - g['events']}/{g['n']} "
                           f"({BC.phan_tram((g['n'] - g['events']) / g['n'], 1)})",
             "nhan_dinh": "Bổ sung: số liệu cho biết bao nhiêu người chưa đạt, lời kể cho biết vì sao"},
            {"noi_dung": nd[2], "chu_de": khong_dat[-1:],
             "dinh_luong": f"Biến cố bất lợi: nhóm tin nhắn {at[0]}, nhóm chứng {at[1]}",
             "nhan_dinh": "Bổ sung: số biến cố còn ít để kết luận về an toàn; lời kể cho thấy giờ gửi cần chỉnh theo "
                          "giờ làm của người bệnh trước khi áp dụng rộng"}]

    def _ban_go_bang(self, hang: Sequence[Mapping[str, Any]]) -> None:
        """Đề tài ĐỊNH TÍNH: quản lý dữ liệu nộp bản gỡ băng ĐÃ KHỬ ĐỊNH DANH (mỗi người tham gia một tệp .txt, chỉ
        đọc) và khai TRANSCRIPT_manifest (băm SHA-256, deidentified, mã người rà) — việc ĐÚNG VAI trước khi khoá
        (G5-AUTO-10). Nội dung là lời mô phỏng theo chủ đề đã mã hoá, không chứa mẫu PII (ngày, số điện thoại, email,
        số định danh)."""
        import hashlib  # noqa: PLC0415
        import stat  # noqa: PLC0415

        import g5_quality_gate as G5Q  # noqa: PLC0415
        import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

        thu = self.out / "transcripts"
        thu.mkdir(exist_ok=True)
        muc = []
        for r in hang:
            tid = str(r.get("transcript_id") or "").strip()
            if not tid:
                continue
            tep = thu / f"{tid}.txt"
            if tep.exists():
                tep.chmod(stat.S_IWUSR | stat.S_IRUSR)
            # 22/11/2026 (COREQ 29, SRQR S17 — trích lời minh hoạ): lời người tham gia là LỜI KỂ theo chủ đề đã mã hoá
            # (`LOI_KE_CHU_DE`), không phải nhãn mã của người phân tích — bản cũ ghi chính tên chủ đề vào miệng người
            # tham gia. Vẫn là lời mô phỏng có kiểm soát (đầu tệp mang nhãn giả lập), không chứa mẫu PII.
            ke = [_loi_ke(cd) for cd in PTD.tach_chu_de(r.get("chu_de"))] or ["Lúc đầu tôi còn nhiều băn khoăn."]
            noi_dung = (f"BẢN GỠ BĂNG ĐÃ KHỬ ĐỊNH DANH — {tid} ({GL.NHAN})\n\n"
                        "Người phỏng vấn: Anh/chị cảm thấy thế nào khi được bác sĩ đề nghị bắt đầu tiêm insulin?\n"
                        + "Người phỏng vấn: Còn điều gì khác khiến anh/chị bận tâm không?\n".join(
                            f"Người tham gia: {x}\n" for x in ke) +
                        "Người phỏng vấn: Điều gì giúp anh/chị duy trì việc tiêm?\n"
                        "Người tham gia: Gia đình nhắc nhở và nhân viên y tế giải thích rõ cách tiêm.\n")
            tep.write_text(noi_dung, encoding="utf-8", newline="\n")
            tep.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            muc.append({"transcript_id": tid, "file": f"transcripts/{tep.name}",
                        "sha256": hashlib.sha256(tep.read_bytes()).hexdigest(), "deidentified": True,
                        "reviewer_ref": "GIA-LAP-DM"})
        mf = self.out / G5Q.TRANSCRIPT_MANIFEST_JSON
        du = _doc_json(mf) or {"schema_version": "G5-TRANSCRIPT-2026.1", "disclaimer": "Cần bác sĩ kiểm chứng."}
        du["transcripts"] = muc
        mf.write_text(json.dumps(du, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        self.du_lieu["ban_go_bang"] = len(muc)

    def _soan_phieu_thu_thap(self) -> None:
        """PI soạn PHIẾU THU THẬP SỐ LIỆU nộp Hội đồng (G2) từ bộ biến + mã câu hỏi của ma trận — việc ĐÚNG VAI
        (hệ chưa có lệnh sinh khung phiếu; G5-AUTO-11/13 đối chiếu phiếu này với từ điển nhập liệu).

        17/11/2026 (diễn tập trên khung THẬT BTM): phiếu đã có mà không do bộ giả lập sinh (không mang nhãn giả lập) là
        phiếu chủ nhiệm soạn — KHÔNG ghi đè (bản cũ thay phiếu 6 phần của BTM bằng danh sách biến phẳng)."""
        tep = self.out / f"PHIEU_THU_THAP_SO_LIEU_{self.study}.md"
        if tep.is_file() and GL.NHAN not in tep.read_text(encoding="utf-8"):
            return
        bs = self.kb.get("bien_so") or {}
        ma_cau = {d[3]: d[5] for d in bs.get("ma_tran", ()) if len(d) > 5 and d[5]}
        dong = [f"# PHIẾU THU THẬP SỐ LIỆU — {self._meta().get('title') or self.kb.get('topic')}", "",
                f"Phiên bản 1.0 · nộp kèm hồ sơ Hội đồng Đạo đức · {GL.NHAN}", ""]
        # 17/11/2026 (kịch bản chân thực): có `meta_bien` ⇒ phiếu chia PHẦN theo tiêu đề phần của từ điển, câu có
        # nhánh ghi «chỉ hỏi khi …», câu chọn nhiều ghi «chọn mọi ý đúng», trường calc ghi «máy tự tính».
        meta = bs.get("meta_bien") or {}
        so_cau = {d[0]: (meta.get(d[0]) or {}).get("ma_cau") or ma_cau.get(d[0]) or f"H{i}"
                  for i, d in enumerate(bs.get("bo_bien", ()), 1)}

        def doc_nhanh(bt: str) -> str:
            """«[x] = '1' and [y] >= 2» ⇒ «câu C3 = 1 và câu C7 ≥ 2» (văn bản nộp không mang cú pháp REDCap)."""
            v = re.sub(r"\[(\w+)(?:\((\w+)\))?\]", lambda k: f"câu {so_cau.get(k.group(1), k.group(1))}"
                       + (f" chọn ý {k.group(2)}" if k.group(2) else ""), bt)
            v = re.sub(r"'([^']*)'", r"\1", v).replace(">=", "≥").replace("<=", "≤").replace("<>", "≠")
            return re.sub(r"\s+and\s+", " và ", re.sub(r"\s+or\s+", " hoặc ", v, flags=re.I), flags=re.I)

        for i, (ten, kieu, nhan, lua, _v, _lo, _hi) in enumerate(bs.get("bo_bien", ()), 1):
            m = meta.get(ten) or {}
            if m.get("phan"):
                dong += ["", f"## PHẦN {m['phan']}", ""]
            ma = so_cau[ten]
            lc = f" — lựa chọn: {lua}" if lua and kieu in ("radio", "dropdown") else (
                " — Có/Không" if kieu == "yesno" else f" — chọn mọi ý đúng: {lua}" if kieu == "checkbox" else
                " — máy tự tính, không ghi tay" if kieu == "calc" else "")
            dk = f" *(chỉ hỏi khi {doc_nhanh(m['nhanh'])})*" if m.get("nhanh") else ""
            dong.append(f"- {ma}. {nhan} (`{ten}`){lc}{dk}")
        (self.out / f"PHIEU_THU_THAP_SO_LIEU_{self.study}.md").write_text("\n".join(dong) + "\n", encoding="utf-8",
                                                                         newline="\n")
        self.o.append({"cong": "G2", "tep": f"PHIEU_THU_THAP_SO_LIEU_{self.study}.md", "dong": 0,
                       "nhan": "PI soạn phiếu thu thập (hệ chưa có lệnh sinh khung)", "o": "", "vi_tri": -1,
                       "loai": "moi_dung_vai", "dien": f"{len(bs.get('bo_bien', ()))} câu"})

    def _nhap_lai_neu_vuot_nguong(self, nl: Path, hang: Sequence[Mapping[str, Any]]) -> None:
        """NTC-G5-6 (bác sĩ duyệt 30/11/2026): «vượt ngưỡng ⇒ nhập lại». Lượt so đầu vượt ngưỡng QLDL khai trước (dừng
        ở đây thì G5-AUTO-14 BLOCK — đúng) ⇒ hai người nhập lại TOÀN BỘ từ phiếu gốc rồi so nhập kép lần nữa; cổng đọc
        tóm tắt MỚI NHẤT. Lượt nhập lại vẫn có lỗi thật (⌊số ô × TY_LE_LOI_NHAP_LAI_GIA_LAP⌋) — KHÔNG so lại hai bản
        đã sửa theo phiếu gốc (trùng khớp hiển nhiên, che mất số đo thật). Nhập lại mà vẫn vượt ⇒ ghi dừng, để cổng
        chặn; không hạ ngưỡng."""
        tom = _doc_json(nl / "so_sanh_1" / "NHAP_KEP_tom_tat.json")
        so_o, tl = tom.get("so_o_so_sanh"), tom.get("ty_le_lech")
        ng = ((self._meta().get("gate_params") or {}).get("G5") or {}).get("nguong_sai_nhap_lieu") or {}
        try:
            nguong = float(ng.get("ty_le_toi_da"))
        except (TypeError, ValueError):
            return
        if not isinstance(so_o, int) or so_o <= 0 or not isinstance(tl, (int, float)) or tl <= nguong:
            return
        k = int(so_o * TY_LE_LOI_NHAP_LAI_GIA_LAP)
        lan1, lan2 = cai_loi_nhap(hang, toi_da=((k + 1) // 2, k // 2))
        self.buoc.append({"buoc": "QLDL: lượt so đầu VƯỢT ngưỡng khai trước ⇒ nhập lại toàn bộ từ phiếu gốc (NTC-G5-6)",
                          "lenh": "—", "ma": 0, "crash": False,
                          "cuoi": [f"{tom.get('so_o_lech')}/{so_o} ô = {tl:.4%} > ngưỡng {nguong:.4%}"]})
        self._ghi_excel(nl / "MAU.xlsx", nl / "lan1_nhap_lai.xlsx", hang, lan1)
        self._ghi_excel(nl / "MAU.xlsx", nl / "lan2_nhap_lai.xlsx", hang, lan2)
        self.chay("Nhập liệu — so nhập kép lượt NHẬP LẠI (Excel ↔ Excel)", "nhap_lieu_excel.py", "so-sanh",
                  "--study", self.study, "--excel1", str(nl / "lan1_nhap_lai.xlsx"), "--excel2",
                  str(nl / "lan2_nhap_lai.xlsx"), "--ra", str(nl / "so_sanh_2"))
        tom2 = _doc_json(nl / "so_sanh_2" / "NHAP_KEP_tom_tat.json")
        self.du_lieu["nhap_lai"] = {"luot_dau": {"so_o": so_o, "so_lech": tom.get("so_o_lech")},
                                    "nhap_lai": {"so_o": tom2.get("so_o_so_sanh"), "so_lech": tom2.get("so_o_lech"),
                                                 "loi_cai": len(lan1) + len(lan2)}}
        tl2 = tom2.get("ty_le_lech")
        if not isinstance(tl2, (int, float)) or tl2 > nguong:
            self.dung = self.dung or "G5:sai_nhap_lieu_van_vuot_nguong_sau_nhap_lai"

    def _khai_thoi_gian_thu_thap(self, hang: Sequence[Mapping[str, Any]]) -> None:
        """Chủ nhiệm khai ngày bắt đầu, kết thúc thu thập THẬT trước khi khoá dữ liệu (24/12/2026); thử nghiệm khai thêm
        ngày phân bổ người cuối cùng, đọc từ chính dữ liệu mô phỏng."""
        khai = {k: self.lich[k].isoformat() for k in ("tu", "den")}
        phan_bo = [str(r["ngay_ngau_nhien"]) for r in hang if r.get("ngay_ngau_nhien")]
        if self.thiet_ke == "rct" and phan_bo:
            khai["tuyen_den"] = max(phan_bo)
        self._vao_meta("G5", {"thoi_gian_thu_thap": khai})

    def _khai_nguong_sai_nhap_lieu(self, hs: Mapping[str, Any]) -> None:
        """Quản lý dữ liệu khai ngưỡng sai số nhập liệu theo DMP TRƯỚC lượt nhập đầu (G5-AUTO-14, NTC-G5-6 — bác sĩ
        duyệt 30/11/2026): khai SAU khi đã thấy số đo nhập kép thì cổng chặn, đúng như với đề tài thật. Ngưỡng là
        quyết định của vai QLDL mô phỏng (hồ sơ kịch bản có thể đặt riêng), không phải khuyến cáo của hệ."""
        rieng = hs.get("nguong_sai_nhap_lieu") if isinstance(hs.get("nguong_sai_nhap_lieu"), Mapping) else {}
        ty_le = float(rieng.get("ty_le_toi_da") or NGUONG_SAI_NHAP_LIEU_GIA_LAP)
        self._vao_meta("G5", {"nguong_sai_nhap_lieu": {
            "ty_le_toi_da": ty_le, "khai_luc": GL._bay_gio(),
            "can_cu": str(rieng.get("can_cu") or "DMP mô phỏng: QLDL ấn định ngưỡng chấp nhận sai lệch nhập kép trước "
                                                  "lượt nhập đầu; vượt ngưỡng ⇒ nhập lại phần lệch theo phiếu gốc")}})
        self.buoc.append({"buoc": "QLDL khai ngưỡng sai số nhập liệu TRƯỚC lượt nhập đầu (DMP)",
                          "lenh": "gate_params.G5.nguong_sai_nhap_lieu", "ma": 0, "crash": False,
                          "cuoi": [f"ngưỡng chấp nhận ≤ {ty_le:.2%} số ô so sánh"]})

    def _chot_dmp(self) -> None:
        """Quản lý dữ liệu CHỐT DMP lúc khoá (đúng vai): đánh dấu checklist khoá, bỏ nhãn nháp ở tiêu đề."""
        import g5_quality_gate as G5Q  # noqa: PLC0415

        for p in self.out.glob(f"G5_A6_DATA_MGMT_{self.study}*.md"):
            t = p.read_text(encoding="utf-8")
            khoi = G5Q._dmp_khoi_khoa(t)
            if khoi:
                t = t.replace(khoi, re.sub(r"^(\s*[-*]\s+)\[\s\]", r"\1[x]", khoi, flags=re.M), 1)
            # danh sách việc của DMP (nhập CRF, nạp từ điển, thu thập, kiểm 10% phiếu, làm sạch, ký biên bản) đã làm
            # xong khi khoá ⇒ quản lý dữ liệu đánh dấu
            t = re.sub(r"^(\s*[-*]\s+)\[\s\]", r"\1[x]", t, flags=re.M)
            dong = t.splitlines()
            for i, ln in enumerate(dong[:15]):
                if "**Trạng thái:**" in ln:  # dòng trạng thái nháp («DRAFT — CHỜ … ĐIỀN CÁC [CẦN...]») ⇒ chốt cả dòng
                    chot = f"ĐÃ CHỐT KHI KHOÁ ({self.hom_nay.isoformat()}) — quản lý dữ liệu đã xác nhận"
                    dong[i] = re.sub(r"(\*\*Trạng thái:\*\*).*$", lambda m: f"{m.group(1)} {chot}", ln)
                elif ln.startswith("# "):
                    dong[i] = re.sub(r"\s*\(?\bDRAFT\b\)?", " (ĐÃ CHỐT KHI KHOÁ)", ln)
            p.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")

    def _ngay_khoa(self) -> str:
        """Ngày khoá dữ liệu (ISO) ghi ĐÚNG LÚC khoá: ngày muộn hơn giữa ngày bắt đầu lượt (`hom_nay`, test tiêm được)
        và ngày máy hiện tại.

        07/12/2026 (CI PR #548, kịch bản cohort_its chạy 23:47 → 00:07 UTC): ngày khoá từng là `hom_nay` cố định lúc BẮT
        ĐẦU lượt, còn chữ ký G4 trên sổ cái mang giờ THẬT. Ký G4 sau nửa đêm ⇒ «ký G4 ngày 07/12 SAU ngày khoá dữ liệu
        06/12» ⇒ chốt HARKing G4-HUMAN-06 hạ G4 khỏi PASS ⇒ ký G5 bị từ chối (khâu trước chưa khoá) ⇒ G6.5 sập. Dùng
        ngày MÁY (không phải UTC) vì lock_analysis_dataset chặn ngày khoá ở tương lai theo giờ máy; ngày máy ở múi giờ
        UTC+ không bao giờ sớm hơn ngày UTC của dấu thời gian sổ cái."""
        return max(self.hom_nay, date.today()).isoformat()

    def _van_hanh_g5(self) -> None:
        """Quản lý dữ liệu khai hồ sơ vận hành G5 (phân quyền, sao lưu–phục hồi, lưu trữ, sai lệch đề cương, nhật ký
        kiểm toán, đối chiếu nguồn) — việc ĐÚNG VAI, ghi bằng ngày chạy."""
        nay = self.hom_nay.isoformat()
        p = self.out / "G5_OPERATIONAL_READINESS.json"
        ops = _doc_json(p)
        # 08/12/2026 (G5-OPS-2026.3, bác sĩ duyệt «duyệt A»): thêm thẩm định hệ thống thu thập TRƯỚC khi dùng
        # (G5-AUTO-16) và giữ mù (G5-AUTO-15) — RCT giả lập làm mù người đo kết cục + thống kê viên (G1.blinding).
        if self.thiet_ke == "rct":
            giu_mu = {"applicable": True, "blind_review_completed": True, "blind_review_at": nay,
                      "evidence_ref": "GIA-LAP-BLIND-REVIEW", "status_at_lock": "chua_go_mu",
                      "unblinding_plan": "Gỡ mù nhóm phân bổ cho thống kê viên chỉ sau khi G5 khoá và SAP (G4) đã ký",
                      "unblinding_events": []}
        else:
            giu_mu = {"applicable": False,
                      "not_applicable_reason": f"Thiết kế {self.thiet_ke} không phân bổ can thiệp — không làm mù"}
        ops.update({"schema_version": "G5-OPS-2026.3", "status": "VERIFIED",
                    "system_validation": {"completed": True, "system": "Nhập liệu cục bộ (Excel + SPSS nhập kép)",
                                          "version": "giả lập", "validated_at": nay, "evidence_ref": "GIA-LAP-CSV"},
                    "blinding": giu_mu,
                    "access_control_review": {"completed": True, "reviewed_at": nay, "least_privilege_confirmed": True,
                                              "evidence_ref": "GIA-LAP-ACCESS"},
                    "backup_restore_test": {"completed": True, "tested_at": nay, "restore_verified": True,
                                            "checksum_verified": True, "evidence_ref": "GIA-LAP-BACKUP"},
                    "retention_plan": {"confirmed": True, "retention_rule": "5 năm sau khi kết thúc nghiên cứu"},
                    "protocol_deviations": {"reconciled": True, "open_count": 0, "log_ref": "GIA-LAP-DEV"},
                    "audit_trail_review": {"completed": True, "reviewed_at": nay, "evidence_ref": "GIA-LAP-AUDIT"},
                    "source_data_verification": {"method": "Nhập kép độc lập 100% phiếu (Excel + SPSS) + đối chiếu "
                                                           "phiếu gốc mọi ô lệch", "fraction_or_n": "100%",
                                                 "completed": True, "evidence_ref": "nhap_lieu/so_sanh_1"},
                    "reviewer_role": "DATA_GOVERNANCE_QA_REVIEWER", "reviewer_ref": "GIA-LAP-DM"})
        _ghi_json(p, ops)

    def _go_mu_theo_ke_hoach(self) -> None:
        """RCT có làm mù: gỡ mù theo kế hoạch CHỈ SAU khi G5 khoá + SAP đã ký, ghi `G5_UNBLINDING_RECORD.json`
        (G5-AUTO-15, ICH E6(R3) PL1 §4.1.1/§4.1.4) — thiếu bản ghi thì `locked_analysis_dataset_blockers` chặn mọi
        phân tích G6."""
        if self.thiet_ke != "rct":
            return
        _ghi_json(self.out / "G5_UNBLINDING_RECORD.json",
                  {"unblinded_at_utc": datetime.now(timezone.utc).isoformat(), "authorised_by_role": "PI",
                   "evidence_ref": "GIA-LAP-UNBLIND", "ghi_chu": "Giả lập — gỡ mù theo kế hoạch sau khoá G5"})

    def _bo_sung_epv(self, sap: Path) -> None:
        """Thống kê viên bổ sung EPV/VIF vào §5 (G4-AUTO-04) — tính từ N hiệu lực và tỷ lệ biến cố của G3. Việc ĐÚNG VAI
        (không phải ô máy để lại), ghi `moi_dung_vai` để đếm."""
        if not sap.is_file():
            return
        s = sap.read_text(encoding="utf-8")
        # 16/11/2026: §5 của định tính (chiến lược mã hoá) và tổng quan–gộp (tổng hợp cấp nghiên cứu) không có mô hình
        # hồi quy cá thể — G4-AUTO-04 miễn; thống kê viên không chèn EPV/VIF (bản cũ chèn «EPV ≈ 4 biến cố» vào SAP
        # định tính)
        if re.search(r"### §5 (?:CHIẾN LƯỢC MÃ HÓA|TỔNG HỢP ĐỊNH LƯỢNG)", s):
            return
        # 23/11/2026: PLS-SEM không có EPV — đa cộng tuyến (VIF) đã định trước ở khối PLS-SEM §4/§5 (khối nhận bằng hàm
        # của hợp đồng SAP — bộ đọc SAP duy nhất)
        import hop_dong_sap as HD  # noqa: PLC0415

        if HD.pls_sem_van_ban(s) is not None:
            return
        # 05/12/2026: biến thể không có mô hình đa biến (trước–sau ghép cặp) — G4-AUTO-04 miễn theo lời khai §5 của sổ
        # biến thể; thống kê viên không chèn EPV cho mô hình không tồn tại (bản cũ chèn «EPV ≈ 62 biến cố / 1 tham số»)
        import bien_the_thiet_ke as BT  # noqa: PLC0415

        if BT.sap_g4(self._meta(), "da_bien"):
            return
        than5 = re.search(r"(### §5[^\n]*\n)(.*?)(?=\n### §6|\Z)", s, re.S)
        if not than5 or re.search(r"\b(EPV|EPP|VIF|pmsampsize)\b", than5.group(2)):
            return
        g3, cp3 = _gp(self._meta(), "G3"), self._cp("G3")
        n = float(cp3.get("confirmed_n") or cp3.get("n_adjusted") or 0)
        so_bien = sum(1 for d in (self.kb.get("bien_so") or {}).get("ma_tran", ())
                      if d[2] in ("phoi_nhiem", "hiep_bien", "yeu_to"))
        p = float(g3.get("p0") or g3.get("prevalence") or 0.2)
        bien_co = n * min(p, 1 - p)
        cau = (f"- **EPV/VIF (thống kê viên):** EPV ước tính ≈ {bien_co:.0f} biến cố / {max(so_bien, 1)} tham số ≈ "
               f"{bien_co / max(so_bien, 1):.0f}; kiểm đa cộng tuyến VIF < 5 trước khi chốt mô hình.\n")
        if not so_bien:  # 30/12/2026: đề tài chỉ ước lượng một tỷ lệ từng in «EPV ≈ 214 biến cố / 1 tham số»
            cau = ("- **EPV/VIF (thống kê viên):** không áp dụng, phân tích chính là một ước lượng, không có mô hình "
                   "đa biến.\n")
        s = s[:than5.end(1)] + cau + s[than5.end(1):]
        sap.write_text(s, encoding="utf-8", newline="\n")
        self.o.append({"cong": "G4", "tep": sap.name, "dong": 0, "nhan": "EPV/VIF §5 (thống kê viên bổ sung)",
                       "o": "", "vi_tri": -1, "loai": "moi_dung_vai", "dien": cau.strip()})

    # ── G6: script phân tích → đặc tả SAP (thống kê viên) → chạy trọn SAP + kiểm chéo SPSS/R → .sav → xác nhận
    def _dac_ta_g6(self) -> Optional[Dict[str, Any]]:
        """Thống kê viên giả lập soạn `G6_DAC_TA_SAP.json` từ hồ sơ + SAP đã khoá; mục SAP bắt buộc mà hồ sơ chưa ánh xạ
        ⇒ `chua_tu_dong` (liệt kê «chờ làm tay», không bỏ im). Duyệt kèm dấu đặc tả — CHỈ đề tài tổng hợp trong thư mục
        tạm (người thật ghi `nguoi_duyet` cho đề tài thật)."""
        mau = (self.kb.get("ho_so_tron_vong") or {}).get("g6")
        sap = self.out / f"G4_A5_SAP_FINAL_{self.study}.md"
        if not mau or not sap.is_file():
            return None
        import chay_sap_g6 as CS6  # noqa: PLC0415
        import hop_dong_sap as HD  # noqa: PLC0415

        # 23/11/2026 (hợp đồng SAP máy đọc): thống kê viên giả lập đọc HỢP ĐỒNG SAP đã khoá (cùng nguồn với `kiem`,
        # G6-AUTO-09 và G7) — hợp đồng thiếu/lệch ⇒ không soạn đặc tả (bước G4 phải lập hợp đồng trước khi ký)
        hd, loi_hd = HD.doc(self.out, self.study)
        if hd is None or loi_hd:
            self.dung = self.dung or f"G6:hop_dong_sap:{'; '.join(loi_hd)[:200]}"
            return None
        text = CS6._van_ban_truy_nguyen(hd)
        chinh = next(x for x in mau if x.get("vai") == "chinh")
        ts_chinh = dict(chinh["tham_so"])
        if ts_chinh.get("outcome") and "outcome_type" not in ts_chinh and not ts_chinh.get("loai_dac_thu"):
            ts_chinh["outcome_type"] = loai_kc_tu_sap(hd)
        # 23/11/2026 (G7 phát hiện G6 lệch SAP — thử nghiệm không kém hơn): thống kê viên đọc phương pháp KTC hiệu số
        # nguy cơ SAP §4 khai (cùng hàm chay_sap_g6 `kiem` và cổng G6-AUTO-09 dùng) và truyền vào đặc tả; phân tích kế
        # thừa (nhóm con, độ nhạy) nhận cùng phương pháp. SAP khai phương pháp G6 chưa tính ⇒ `kiem` từ chối đặc tả.
        kc_sap = HD.truong(hd, "khoang_tin_cay", "hieu_so_nguy_co")
        if kc_sap and ts_chinh.get("outcome") and not ts_chinh.get("loai_dac_thu"):
            ts_chinh.setdefault("kc_hieu_so", kc_sap)
        # 23/11/2026: phương pháp biến cố hiếm SAP §5 (rào EPV chặn hồi quy) — mọi phân tích có kết cục mang theo
        import g4_quality_gate as G4Q  # noqa: PLC0415

        bch_sap = HD.truong(hd, "bien_co_hiem", "phuong_phap")
        if bch_sap and G4Q.BIEN_CO_HIEM[bch_sap][1] and ts_chinh.get("outcome") and not ts_chinh.get("loai_dac_thu"):
            ts_chinh.setdefault("bien_co_hiem", bch_sap)
        # 23/11/2026: SAP §4 khoá hồi quy logistic CÓ ĐIỀU KIỆN (bệnh–chứng ghép cặp cá thể) ⇒ thống kê viên khai cột mã
        # bộ ghép theo vai trò bo_ghep của ma trận G3 (cùng hàm chay_sap_g6 `kiem` dùng); phân tích kế thừa nhận theo.
        # Biến dùng để ghép (vai trò bien_ghep) vào mô hình gán đa trị (Seaman & Keogh 2015).
        if (ts_chinh.get("outcome") and not ts_chinh.get("loai_dac_thu")
                and HD.truong(hd, "kieu_ghep") == "ca_the"):
            import ma_tran_muc_tieu_bien as MT0  # noqa: PLC0415

            vt0 = MT0.vai_tro_tu_dong(MT0.doc_ma_tran(self.out)[0] or [])
            if vt0.get("bo_ghep"):
                ts_chinh.setdefault("bo_ghep", vt0["bo_ghep"])
            if vt0.get("bien_ghep"):
                ts_chinh.setdefault("bien_ghep", list(vt0["bien_ghep"]))
        # 23/12/2026: SAP §6 chốt gán đa trị là phân tích CHÍNH ⇒ đặc tả khai đúng số bộ gán; để trống thì ca đầy đủ
        # đứng ở chỗ kết quả chính của bản thảo. 24/12/2026: mô hình Cox (`time` + `event`) cũng vậy.
        if (HD.truong(hd, "du_lieu_thieu", "phan_tich_chinh") == "mi" and not ts_chinh.get("loai_dac_thu")
                and (ts_chinh.get("outcome") or (ts_chinh.get("time") and ts_chinh.get("event")))):
            ts_chinh.setdefault("n_imputations", HD.truong(hd, "du_lieu_thieu", "m") or 20)
        ds: List[Dict[str, Any]] = []
        for x in mau:
            if x.get("tu_ma_tran"):  # 22/11/2026: dựng từ ma trận G3 + SAP §9 ở dưới, không từ hồ sơ
                continue
            pt = {k: v for k, v in x.items() if k != "ke_thua"}
            if x is chinh:
                pt["tham_so"] = ts_chinh
            elif x.get("ke_thua"):
                pt["tham_so"] = {k: v for k, v in {**ts_chinh, **(x.get("tham_so") or {})}.items() if v is not None}
            neo0 = CS6.neo_cua(pt)
            if "<§4>" in neo0:  # 10/12/2026 (MR): «<§4>» có thể đi kèm neo khác, vd «<§4> | MR-Egger»
                pt["sap_neo"] = " | ".join(phuong_phap_sap(hd) if n == "<§4>" else n for n in neo0)
            ds.append(pt)
        if self.thiet_ke == "rct":
            self._dac_ta_rct(ts_chinh, ds)
        # 22/11/2026: định nghĩa thay thế + phân tích theo đề cương ĐÃ KHAI ở ma trận G3 và SAP §9 chép cụ thể ⇒ mục đặc
        # tả dựng tự động bằng cùng mô-đun bộ sinh SAP dùng (không còn «chờ làm tay»)
        import dinh_nghia_thay_the as DTT  # noqa: PLC0415
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        ds += [pt for pt in DTT.phan_tich_g6(DTT.doc(self.out), ts_chinh)
               if pt["sap_neo"].casefold() in text.casefold()]
        tt = DTT.tuan_thu_tu_dong_ma_tran(MT.doc_ma_tran(self.out)[0])
        if (self.thiet_ke == "rct" and tt and DTT.NEO_THEO_DE_CUONG.casefold() in text.casefold()
                and not any(pt.get("id") == "DN_theo_de_cuong" for pt in ds)):
            ds.append(DTT.phan_tich_theo_de_cuong(tt, ts_chinh))
        ds += self._dac_ta_ket_cuc_phu(ts_chinh, ds, hd, self.kb.get("bien_so") or {})
        for i, (muc, dong) in enumerate(CS6.kiem_phu_sap({"phan_tich": ds}, hd)["muc_chua_phu"], 1):
            neo = dong[2:].strip()[:60].strip()
            ds.append({"id": f"CHO_LAM_TAY_{i}", "vai": "do_nhay" if muc == "§9" else "phu", "sap_muc": muc,
                       "mo_ta": neo, "sap_neo": neo,
                       "chua_tu_dong": "hồ sơ chưa ánh xạ mục SAP này sang tham số phân tích — thống kê viên làm tay"})
        if bch_sap and G4Q.BIEN_CO_HIEM[bch_sap][1]:  # SAP §5 áp cho MỌI phân tích nhị phân (kể cả không kế thừa)
            for pt in ds:
                ts = pt.get("tham_so")
                if isinstance(ts, dict) and ts.get("outcome") and not any(
                        ts.get(k) for k in ("loai_dac_thu", "loai_bo_sung", "phan_tich_nhan_to", "bang_chung",
                                            "pls_sem")):
                    ts.setdefault("bien_co_hiem", bch_sap)
        CS6.dien_bien_phu_tro_gan(ds, hd, CS6._bien_da_khai(self.out), CS6._nguon_gan_thu_dong(self.out, ds, hd))
        CS6.dien_mat_theo_doi(self.out, ds)
        dt: Dict[str, Any] = {"nguon_sap": sap.name, "sha256_sap": CS6.sha256_tep(sap), "phan_tich": ds}
        if duoi_pytest_khoa_gia():
            dt["nguoi_duyet"] = f"STATISTICIAN:GIA-LAP-TKV:{self.hom_nay.isoformat()}:{CS6.dau_dac_ta(dt)}"
        _ghi_json(self.out / CS6.TEP_DAC_TA, dt)
        return dt

    #: kiểu biến ở ma trận G3 → kiểu kết cục của run_stats_analysis
    _LOAI_KC_PHU = {"nhi_phan": "binary", "lien_tuc": "continuous", "dem": "continuous"}

    @classmethod
    def _dac_ta_ket_cuc_phu(cls, ts_chinh: Mapping[str, Any], ds: Sequence[Mapping[str, Any]], sap: Any,
                            bien_so: Mapping[str, Any]) -> List[Dict[str, Any]]:
        """Phân tích vai «phu» cho mỗi kết cục phụ SAP §2 gọi tên biến mà `ds` chưa tính (23/12/2026): cùng phép so
        sánh, hiệp biến, cụm và bộ lọc của phân tích chính. `sap` là hợp đồng SAP hoặc văn bản §2. Phân tích chính không
        so sánh hai nhóm bằng mô hình thường hoặc Cox, hoặc kiểu biến chưa có mô hình tương ứng ⇒ không tự thêm:
        `kiem_dac_ta` báo thiếu, người soạn đặc tả khai."""
        import hop_dong_sap as HD  # noqa: PLC0415

        co_ket_cuc = ts_chinh.get("outcome") or (ts_chinh.get("time") and ts_chinh.get("event"))
        if not (co_ket_cuc and ts_chinh.get("group")) or ts_chinh.get("loai_dac_thu"):
            return []
        khai = {str(b[0]) for b in bien_so.get("bo_bien") or ()}
        kieu = {str(d[3]): str(d[4]) for d in bien_so.get("ma_tran") or ()}
        mang = ("group", "covariates", "hiep_bien_phan_loai", "cot_cum", "loc", "n_imputations")
        ra: List[Dict[str, Any]] = []
        for dong in HD.dong_ket_cuc_phu(sap):
            if not HD.kiem_ket_cuc_phu_sap([*ds, *ra], {"noi_dung": {"muc": {"2": {"dong": [dong]}}}}, khai):
                continue
            ten = re.split(r" — biến |; phân tích:|\. Biến `", dong.split(":**", 1)[-1])[0].strip()
            for bien in HD.ket_cuc_phu_bien(dong):
                loai = cls._LOAI_KC_PHU.get(kieu.get(bien, ""))
                if bien not in khai or loai is None:
                    continue
                if loai == "binary":  # SAP §2 hứa RR thì chạy Poisson phương sai vững, hứa OR thì logistic
                    loai = next(iter(HD.thuoc_do_phu(dong)[1]), loai)
                ra.append({"id": f"KP_{bien}", "vai": "phu", "sap_muc": "§2", "sap_neo": ten, "mo_ta": ten,
                           "tham_so": {"outcome": bien, "outcome_type": loai,
                                       **{k: ts_chinh[k] for k in mang if ts_chinh.get(k)}}})
        return ra

    #: đuôi «(tổn hại)» của khái niệm ở ma trận mục tiêu–biến — bỏ khi đặt tên biến cố trong lời văn
    _DUOI_TON_HAI = re.compile(r"\s*\(tổn hại\)\s*$")

    @classmethod
    def _ten_ton_hai(cls, khai_niem: Any) -> str:
        """Tên biến cố để viết lời văn: khái niệm ở ma trận, bỏ đuôi «(tổn hại)»."""
        return cls._DUOI_TON_HAI.sub("", str(khai_niem or "")).strip()

    def _bien_ton_hai(self, co: Iterable[str]) -> List[Tuple[str, str]]:
        """[(biến, khái niệm)] theo thứ tự ma trận cho các dòng vai «ton_hai» có trong bộ biến (05/12/2026).
        Trước đây chọn theo danh sách TÊN cứng (`bien_co_bat_loi`, `co_bien_co`, `bien_co_nghiem_trong`) trong khi
        ma trận khai các biến đó vai «mo_ta» ⇒ biến tổn hại vừa có phân tích §15 vừa bị điền vào Bảng 1 đặc điểm nền
        (CONSORT 2025 mục 25, 27). Nay vai trò của ma trận là nguồn duy nhất."""
        co = set(co)
        ra = [(d[3], str(d[1])) for d in (self.kb.get("bien_so") or {}).get("ma_tran") or ()
              if d[2] == "ton_hai" and d[3] in co]
        return list(dict.fromkeys(ra))

    def _dac_ta_rct(self, ts_chinh: Dict[str, Any], ds: List[Dict[str, Any]]) -> None:
        """Thống kê viên giả lập hoàn thiện đặc tả RCT theo chuẩn báo cáo:
        (1) Bảng 1 CHỈ gồm biến nền (vai «hiep_bien» của ma trận G3) — mặc định engine lấy mọi cột ⇒ số đo SAU ngẫu
            nhiên hoá (huyết áp tháng 6) từng lọt vào bảng đặc điểm nền (CONSORT 2025 mục 25: «baseline»);
        (2) phân tích TỔN HẠI theo nhóm cho từng biến vai «ton_hai» của ma trận có trong dữ liệu (SAP §15 «Cách phân
            tích tổn hại») — CONSORT 2025 mục 27. Mô tả, không hiệu chỉnh; cùng bộ lọc quần thể với phân tích chính.
            Biến đã có phân tích §15 từ hồ sơ (kết cục hoặc cột `ty_le`, vd tác hại theo điều kiện của RCT bắt chéo)
            không dựng thêm."""
        bs = self.kb.get("bien_so") or {}
        co = {b[0] for b in bs.get("bo_bien") or ()}
        nen = [d[3] for d in bs.get("ma_tran") or () if d[2] == "hiep_bien" and d[3] in co]
        if nen and not ts_chinh.get("vars"):
            ts_chinh["vars"] = list(dict.fromkeys(nen))
        # 06/12/2026 (trọn vòng đo lặp): phân tích đặc thù khai cột nhóm bằng «nhom» (do_lap/truoc_sau…), engine thường
        # dùng «group» — chỉ đọc «group» thì phân tích tổn hại của RCT đo lặp bị bỏ im lặng (CONSORT 2025 mục 27)
        nhom = ts_chinh.get("group") or ts_chinh.get("nhom")
        if not nhom:
            return
        da_co = {pt.get("id") for pt in ds}
        da_phan_tich = set()
        for pt in ds:
            ts0 = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
            if str(pt.get("sap_muc") or "").strip() == "§15":
                da_phan_tich.update(b for b in (ts0.get("outcome"), *(ts0.get("ty_le") or ())) if b)
        for bien, khai_niem in self._bien_ton_hai(co):
            pid = f"TH_{bien}"
            if bien in da_phan_tich or pid in da_co:
                continue
            mo_ta = f"Tác hại: người có {self._ten_ton_hai(khai_niem)}, theo nhóm"
            ts = {"outcome": bien, "group": nhom, "outcome_type": "binary",  # 23/12/2026: cùng cách coi biến nhóm
                  **{k: ts_chinh[k] for k in ("kieu_nhom", "don_vi_phoi_nhiem") if ts_chinh.get(k)}}
            if ts_chinh.get("loc"):
                ts["loc"] = ts_chinh["loc"]
            if ts_chinh.get("bien_co_hiem"):  # 23/11/2026: tổn hại hiếm ⇒ rào EPV chặn ⇒ phương pháp SAP §5
                ts["bien_co_hiem"] = ts_chinh["bien_co_hiem"]
            # 23/12/2026: tác hại của thử nghiệm theo cụm cũng phải tính cụm như phân tích chính
            ts.update({k: ts_chinh[k] for k in ("cot_cum", "quy_tac_cum") if ts_chinh.get(k)})
            ds.append({"id": pid, "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại", "mo_ta": mo_ta,
                       "tham_so": ts})

    def _cong_thuc_phai_sinh(self) -> None:
        """Thống kê viên soạn công thức biến PHÁI SINH từ trường calc của từ điển (vd FIB-4) rồi ghi duyệt — đúng quy
        trình bien_phai_sinh (soan-tu-calc → duyet), CHỈ trên đề tài tổng hợp trong thư mục tạm (16/11/2026)."""
        td = self.out / f"G5_REDCap_dictionary_{self.study}.csv"
        if not td.is_file() or ",calc," not in td.read_text(encoding="utf-8"):
            return
        self.chay("G6 soạn công thức phái sinh từ calc", "bien_phai_sinh.py", "soan-tu-calc", "--study", self.study,
                  "--ghi")
        r = self.chay("G6 thống kê viên duyệt công thức phái sinh", "bien_phai_sinh.py", "duyet", "--study",
                      self.study, "--vai", "THONG_KE_VIEN", "--tham-chieu", "GIA-LAP-TKV", "--ap-dung")
        self.du_lieu["phai_sinh"] = {"ma": r.get("ma"), "cuoi": r["dong"][-2:]}
        self._cap_nhat_bang_bien_g3("công thức biến phái sinh soạn từ trường calc")

    def _bat_mo_hinh_chinh(self) -> None:
        """22/11/2026: run_g6_auto đã viết dòng mô hình chính THI HÀNH (bat_dong_thi_hanh) — còn dòng nào khớp mẫu
        «chờ bật» ở đây nghĩa là bộ sinh sót: giả lập ghi lại (g6_thong_ke_vien) để phép đo «việc tay» thấy được."""
        import run_g6_auto as RG6  # noqa: PLC0415 — CÙNG mẫu dòng thi hành của bộ sinh

        p = self.out / "scripts" / "03_analysis.R"
        if p.is_file():
            t = p.read_text(encoding="utf-8")
            moi = RG6.bat_dong_thi_hanh(t)
            if moi != t:
                p.write_text(moi, encoding="utf-8", newline="\n")
                so = sum(1 for a_, b_ in zip(t.split("\n"), moi.split("\n")) if a_ != b_)
                self.du_lieu.setdefault("g6_thong_ke_vien", []).append(
                    f"bật {so} dòng mô hình chính trong 03_analysis.R")

    # Tỷ lệ bị loại ở MỖI hộp loại trừ của sổ sàng lọc mô phỏng (so với hộp chính đứng trước) — theo tên hộp chuẩn.
    _TY_LE_LOAI_LUONG = (("sàng lọc tiêu đề", 0.9), ("trước sàng lọc", 0.3), ("báo cáo bị loại", 0.65),
                         ("không tìm được toàn văn", 0.03), ("không nhận can thiệp", 0.03), ("mất theo dõi", 0.05),
                         # 05/12/2026: hộp lệch lịch của sổ bậc thang (không nhận điều kiện theo lịch đã phân bổ)
                         ("không nhận điều kiện", 0.03),
                         # 11/12/2026 (YC-06): hộp ngừng ở các chu kỳ sau của loạt N-of-1 (sổ tách theo chu kỳ xảy ra)
                         ("ngừng ở các chu kỳ sau", 0.04),
                         ("loại khỏi phân tích", 0.05), ("không có lần đo kết cục", 0.02),
                         ("tiêu chuẩn tham chiếu", 0.06))

    # Hộp loại CUỐI của trục mà số của nó suy được từ dữ liệu đã khoá (người có trong dữ liệu nhưng không vào phân tích
    # chính): thuần tập «Loại khỏi phân tích»; trước–sau ghép cặp «Không có lần đo sau» (05/12/2026 — khuôn riêng của
    # `ve_bieu_do.MAU_SO_DO_LUONG["truoc_sau"]`; số này = người thiếu lần đo sau trong dữ liệu khoá).
    # 06/12/2026: đo lặp «Không có lần đo kết cục nào» (`ve_bieu_do.MAU_SO_DO_LUONG["do_lap_thuan_tap"]`).
    _HOP_LOAI_THEO_DU_LIEU = ("loại khỏi phân tích", "không có lần đo sau", "không có lần đo kết cục")

    def _dien_so_do_luong(self, dt: Optional[Mapping[str, Any]] = None) -> bool:
        """Vai nghiên cứu viên giả lập: điền sổ sàng lọc MÔ PHỎNG vào mẫu `SO_DO_LUONG_<mã>.csv` mà G6 vừa dựng (đề tài
        thật: số THẬT từ sổ sàng lọc, máy không điền). Hộp cuối mỗi nhánh = n phân tích chính G6 (cổng hình đối chiếu);
        nhánh (nhóm can thiệp/chứng, ca bệnh/chứng) chia theo đúng dữ liệu đã khoá; hộp loại trừ mang lý do có số, cộng
        khớp. Trả True khi đã điền (cần chạy lại G6). Không có mẫu / mẫu đã có số ⇒ False (không ghi đè)."""
        import hashlib  # noqa: PLC0415

        import hinh_g6 as HG6  # noqa: PLC0415
        import ve_bieu_do as VB  # noqa: PLC0415

        p = self.out / HG6.TEP_LUONG.format(study=self.study)
        if not p.is_file():
            return False
        with p.open(encoding="utf-8", newline="") as f:
            dong = list(csv.DictReader(f))
        if not dong or any(str(r.get("n") or "").strip() for r in dong):
            return False
        kq = _doc_json(self.out / "G6_SAP_ket_qua.json")
        n_ds = int(self.du_lieu.get("n") or 0)
        n_cuoi = HG6._n_phan_tich_chinh(kq) or n_ds
        # 24/12/2026 (bài dự báo): sơ đồ ghi «thiếu kết cục (27)» trong khi G6 loại 37 người vì thiếu kết cục
        n_thieu = _doc_json(self.out / "G6_analysis_summary.json").get("n_loai_thieu")
        if n_cuoi <= 0:
            return False
        rng = random.Random(int(hashlib.sha256(self.ma.encode("utf-8")).hexdigest()[:8], 16))
        if (self.kb.get("bien_the") or {}).get("du_lieu_that"):
            return self._ghi_so_do_luong(p, _luong_du_lieu_that(dong, n_cuoi), n_cuoi)
        ten_nhanh = [k for k in dict.fromkeys(r.get("nhanh") or "" for r in dong) if k]
        # 05/12/2026: ITS — điểm thời gian đưa vào phân tích và điểm bị loại của TỪNG giai đoạn đếm từ dữ liệu khoá
        its = self._dem_giai_doan_its(ten_nhanh, n_cuoi, dt)
        cuoi = {t: v[0] for t, v in its.items()} if its else self._chia_nhanh_luong(ten_nhanh, n_cuoi, dt)
        bo_cuoc = self._bo_cuoc_do_lap(dt)
        n_moi_dp = int(((self.kb.get("bien_the") or {}).get("delphi") or {}).get("n_moi") or 0)
        # 17/12/2026 (loại 8/23 — ca–thuần tập): N thuần tập nguồn (kịch bản = G1 co_mau) và số người của TỪNG phần mẫu
        # trong dữ liệu khoá ⇒ hộp «không thuộc mẫu» = N − mẫu, hộp «bị loại khỏi phân tích» = phần mẫu − phân tích
        n_ctt = int(((self.kb.get("bien_the") or {}).get("ca_thuan_tap") or {}).get("n_thuan_tap") or 0)
        # 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): số ca xác định trong khung thời gian (kịch bản) ⇒ hộp «không
        # có phơi nhiễm bắt đầu trong giai đoạn quan sát» = số ca xác định − mẫu
        n_sccs = int(((self.kb.get("bien_the") or {}).get("sccs") or {}).get("n_ca_xac_dinh") or 0)
        # 17/12/2026 (loại 11/23 — nghiên cứu sinh thái): số khu vực của khung mẫu (kịch bản) ⇒ hộp «bị loại khỏi phân
        # tích» = khung − số khu vực phân tích
        n_st = int(((self.kb.get("bien_the") or {}).get("sinh_thai") or {}).get("n_khung") or 0)
        ctt_dau = self._dem_phan_mau_ctt(ten_nhanh, dt) if n_ctt else {}
        # 23/12/2026: thử nghiệm ngẫu nhiên theo khuôn CONSORT — ba số của từng nhóm đếm từ dữ liệu đã khoá
        dem_rct = self._dem_nhanh_rct(ten_nhanh, n_cuoi, dt)
        loai_dl = None if ten_nhanh else self._dem_loai_quan_the(n_ds, n_cuoi, dt)
        cuoi.update({t: v["phan_tich"] for t, v in dem_rct.items()})

        def _dien(hop: List[Dict[str, str]], n_hop_cuoi: int, nhanh: str = "") -> int:
            """Điền ngược từ hộp chính cuối; trả n hộp chính ĐẦU của chuỗi."""
            cur = n_hop_cuoi
            hoan: List[Dict[str, str]] = []
            khong_nhan = 0
            for r in reversed(hop):
                if r["loai"] == "chinh":
                    r["n"] = str(cur)
                    continue
                ten = r["buoc"].casefold()
                if its and r.get("nhanh") in its:
                    k = its[r["nhanh"]][1]  # tháng của giai đoạn có trong dữ liệu khoá nhưng thiếu kết cục
                elif r["loai"] == "ghi_nhan" and ten.startswith("nhận can thiệp"):
                    # 15/12/2026 (thí điểm — `ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["thi_diem"]`): số nhận can thiệp =
                    # số được phân bổ − số không nhận; hộp «không nhận» đứng TRƯỚC (điền sau trong vòng ngược) ⇒ hoãn
                    hoan.append(r)
                    continue
                elif r["loai"] == "ghi_nhan" and "không nhận can thiệp" in ten:
                    # 15/12/2026: người không nhận can thiệp vẫn ở mẫu số chỉ số khả thi — số mô phỏng nhỏ (3%)
                    ty = next((t for khoa, t in self._TY_LE_LOAI_LUONG if khoa in ten), 0.03)
                    k = min(cur, max(1, round(cur * ty * rng.uniform(0.8, 1.2))))
                    khong_nhan = k
                elif r["loai"] == "ghi_nhan" and ten == VB.MAT_THEO_DOI_RCT.casefold():
                    # 23/12/2026: người mất theo dõi vẫn ở tập phân tích ý định điều trị. Số lấy từ người THIẾU kết cục
                    # chính trong dữ liệu khoá; đặc tả không khai cột kết cục (thời gian đến biến cố…) ⇒ số mô phỏng nhỏ
                    mat = (dem_rct.get(nhanh) or {}).get("mat")
                    k = min(cur, max(1, round(cur * 0.05 * rng.uniform(0.8, 1.2))) if mat is None else mat)
                elif r["loai"] == "loai" and ten == VB.LOAI_PHAN_TICH_RCT.casefold() and nhanh in dem_rct:
                    k = dem_rct[nhanh]["loai"]
                elif r["loai"] == "ghi_nhan":
                    # 06/12/2026 (đo lặp): bỏ cuộc trước lần đo cuối — ĐẾM TỪ DỮ LIỆU KHOÁ (người thiếu lần đo cuối,
                    # theo nhóm như `_chia_nhanh_luong`: nhánh đầu = giá trị 1); KHÔNG cộng vào luồng (vẫn phân tích).
                    # 15/12/2026 (thí điểm): người mất theo dõi trước mốc cuối (cột giữ chân = 0), theo nhóm
                    k = min(cur, bo_cuoc.get(("1" if ten_nhanh.index(nhanh) == 0 else "0") if nhanh else "", 0))
                elif r["loai"] == "loai" and ten.startswith("không phản hồi vòng 1") and n_moi_dp >= cur:
                    # 16/12/2026 (loại 4/23 — Delphi, ACCORD 2024 mục R3): số người được mời (khoá ở G1) trừ số phản
                    # hồi vòng 1 (= hộp chính kế sau) — không phải tỷ lệ mô phỏng
                    k = n_moi_dp - cur
                elif r["loai"] == "loai" and ten.startswith("không thuộc mẫu ca–thuần tập") and n_ctt >= cur:
                    k = n_ctt - cur
                elif r["loai"] == "loai" and ten.startswith("không có phơi nhiễm bắt đầu") and n_sccs >= cur:
                    k = n_sccs - cur
                elif r["loai"] == "loai" and ten.startswith("bị loại khỏi phân tích") and n_st >= cur:
                    k = n_st - cur
                elif r["loai"] == "loai" and nhanh in ctt_dau:
                    k = max(0, ctt_dau[nhanh] - cur)
                elif (any(x in ten for x in self._HOP_LOAI_THEO_DU_LIEU) and not ten_nhanh and n_ds >= cur
                      and hop is truc):
                    # số người tham gia có trong dữ liệu khoá nhưng không vào phân tích chính; người ngoài điều kiện lọc
                    # (không đủ tiêu chuẩn, từ chối) thuộc hộp «Không tham gia» ở trên
                    k = n_ds - cur - (loai_dl["ngoai"] if loai_dl else 0)
                else:
                    ty = next((t for khoa, t in self._TY_LE_LOAI_LUONG if khoa in ten), 0.2)
                    k = max(1, round(cur * ty / (1 - ty) * rng.uniform(0.8, 1.2)))
                    k = max(k, loai_dl["ngoai"]) if loai_dl and hop is truc else k
                ly = [x.split(":")[0].strip() for x in (r.get("ly_do") or "").split(";") if x.strip()]
                if ly and its and r.get("nhanh") in its:
                    # điểm loại của ITS đếm từ dữ liệu = điểm THIẾU kết cục ⇒ cả vào lý do đầu (thiếu dữ liệu nguồn)
                    r["ly_do"] = "; ".join(f"{a}: {k if i == 0 else 0}" for i, a in enumerate(ly))
                elif ly and r["loai"] == "loai" and nhanh in dem_rct and ten == VB.LOAI_PHAN_TICH_RCT.casefold():
                    thieu = min(k, dem_rct[nhanh]["mat"] or 0)   # lý do đầu của khuôn: thiếu kết cục chính
                    r["ly_do"] = "; ".join(f"{a}: {b}" for a, b in zip(ly, [thieu, k - thieu]))
                elif (ly and hop is truc and r["loai"] == "loai" and isinstance(n_thieu, int) and 0 < n_thieu < k
                      and len(ly) == 2 and ly[1].casefold().startswith("thiếu")):
                    r["ly_do"] = f"{ly[0]}: {k - n_thieu}; {ly[1]}: {n_thieu}"
                elif ly and loai_dl and hop is truc and ten.startswith("loại khỏi phân tích"):
                    r["ly_do"] = "; ".join([f"{ly[0]}: {loai_dl['kc']}",
                                            *([f"Thiếu biến khác của phân tích chính: {loai_dl['khac']}"]
                                              if loai_dl["khac"] else []), *(f"{a}: 0" for a in ly[1:])])
                elif ly:
                    w = [rng.uniform(0.2, 1.0) * (0.55 ** i) for i in range(len(ly))]
                    so = [int(k * x / sum(w)) for x in w]
                    so[0] += k - sum(so)
                    r["ly_do"] = "; ".join(f"{a}: {b}" for a, b in zip(ly, so))
                r["n"] = str(k)
                cur += 0 if r["loai"] == "ghi_nhan" else k
            for r in hoan:  # hộp ghi nhận «Nhận can thiệp…» trên cùng hộp chính đầu (không có hộp loại xen giữa)
                r["n"] = str(max(0, cur - khong_nhan))
            return cur

        truc = [r for r in dong if not r.get("nhanh")]
        dau = {t: _dien([r for r in dong if r.get("nhanh") == t], cuoi[t], t) for t in ten_nhanh}
        if truc:
            _dien(truc, sum(dau.values()) if ten_nhanh else n_cuoi)
        return self._ghi_so_do_luong(p, dong, n_cuoi)

    def _ghi_so_do_luong(self, p: Path, dong: Sequence[Mapping[str, Any]], n_cuoi: int) -> bool:
        """Ghi sổ sàng lọc đã điền (thay cả tệp một lần) và để lại một dòng ở nhật ký các bước."""
        b = io.StringIO()
        w = csv.DictWriter(b, fieldnames=["buoc", "n", "loai", "nhanh", "ly_do"], lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(dong)
        tam = p.with_name(p.name + ".tam")
        tam.write_text(b.getvalue(), encoding="utf-8", newline="\n")
        tam.replace(p)
        self.buoc.append({"buoc": "Nghiên cứu viên điền sổ sàng lọc (sơ đồ luồng)", "lenh": "—", "ma": 0,
                          "crash": False, "cuoi": [f"{len(dong)} hộp · n phân tích = {n_cuoi}"]})
        return True

    def _dem_loai_quan_the(self, n_ds: int, n_cuoi: int, dt: Optional[Mapping[str, Any]]) -> Optional[Dict[str, int]]:
        """Người có trong dữ liệu đã khoá mà không vào phân tích chính, tách theo lý do của CHÍNH dữ liệu: `ngoai` —
        ngoài điều kiện lọc của quần thể; `kc` — thiếu kết cục chính; `khac` — thiếu biến khác của mô hình. Không cộng
        khớp với `n_ds`, `n_cuoi` ⇒ None (lùi về cách chia chung). 25/12/2026: lý do từng là số ngẫu nhiên — bài cắt
        ngang ghi 40 người thiếu kết cục trong khi 62 người ấy không đủ tiêu chuẩn, bài PLS-SEM ghi 15 người trong khi
        dữ liệu có 6."""
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        tep = next(iter(sorted((self.out / "05_clean_locked").glob("*.csv"))), None)
        hang = hang_quan_the(tep, ts.get("loc"), self.out, self.study) if tep else []
        if not hang or not n_cuoi <= len(hang) <= n_ds:
            return None
        if ts.get("pls_sem"):
            mh = (_doc_json(self.out / "G6_analysis_summary.json").get("pls_sem") or {}).get("mo_hinh") or {}
            muc = {c.get("ma"): list(c.get("muc") or []) for c in mh.get("cau_truc") or []}
            kc = [m for d in (mh.get("plspredict") or {}).get("dich") or [] for m in muc.get(d, [])]
            du = [r for r in hang if all(r.get(m) for ds in muc.values() for m in ds)] if muc else []
        else:
            kc = [c for c in (ts.get("outcome"), ts.get("time"), ts.get("event")) if c]
            du = hang_du_bien(hang, ts)
        if n_cuoi == len(hang):
            return {"ngoai": n_ds - len(hang), "kc": 0, "khac": 0}
        if len(du) != n_cuoi:
            return None
        thieu_kc = sum(1 for r in hang if any(not r.get(c) for c in kc))
        return {"ngoai": n_ds - len(hang), "kc": thieu_kc, "khac": len(hang) - n_cuoi - thieu_kc}

    def _dem_nhanh_rct(self, ten_nhanh: Sequence[str], n_cuoi: int,
                       dt: Optional[Mapping[str, Any]]) -> Dict[str, Dict[str, Optional[int]]]:
        """Thử nghiệm ngẫu nhiên hai nhóm (23/12/2026): đếm TỪNG nhóm trong dữ liệu đã khoá — `phan_tich` (mọi người khi
        phân tích chính gán đa trị; người đủ mọi biến của mô hình khi phân tích ca đầy đủ), `loai` (có trong dữ liệu mà
        không vào phân tích chính) và `mat` (thiếu kết cục chính; None khi đặc tả không khai cột kết cục). Không phải
        hai nhánh Can thiệp/Chứng, thiếu cột nhóm, hoặc tổng lệch n phân tích chính ⇒ {} (lùi về cách chia chung)."""
        if tuple(ten_nhanh) != ("Can thiệp", "Chứng"):
            return {}
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        nhom, kc = ts.get("group") or ts.get("nhom"), ts.get("outcome")
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")) if nhom else []:
            hang = hang_quan_the(tep, ts.get("loc"), self.out, self.study)
            if not hang or nhom not in hang[0]:
                return {}
            hang = [r for r in hang if r[nhom]]
            du = hang if n_cuoi == len(hang) else hang_du_bien(hang, ts)
            if len(du) != n_cuoi:
                return {}
            theo = {t: (lambda r, a=a: (r[nhom].removesuffix(".0") == "1") is a)
                    for t, a in zip(ten_nhanh, (True, False))}
            return {t: {"phan_tich": sum(map(la, du)), "loai": sum(map(la, hang)) - sum(map(la, du)),
                        "mat": sum(1 for r in hang if la(r) and not r[kc]) if kc and kc in hang[0] else None}
                    for t, la in theo.items()}
        return {}

    def _bo_cuoc_do_lap(self, dt: Optional[Mapping[str, Any]]) -> Dict[str, int]:
        """Số người BỎ CUỘC trước lần đo cuối trong dữ liệu đã khoá (06/12/2026, đo lặp dạng rộng): có ít nhất một lần
        đo nhưng thiếu cột lần đo CUỐI của `cot_lan_do`. Trả {giá trị nhóm ("1"/"0"): số, "": tổng}; phân tích chính
        không phải đo lặp dạng rộng ⇒ {}."""
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        if ts.get("loai_dac_thu") == "mot_nhanh":
            # 08/12/2026 (single_arm): hộp ghi nhận = người MẤT DẤU (biến theo dõi của kịch bản = 0) đếm từ dữ liệu
            # khoá — họ vẫn vào phân tích ITT (mã không đáp ứng) nên không trừ khỏi luồng
            td = ((self.kb.get("bien_the") or {}).get("mot_nhanh") or {}).get("theo_doi")
            ra = {"": 0}
            for tep in sorted((self.out / "05_clean_locked").glob("*.csv")) if td else []:
                with tep.open(encoding="utf-8", newline="") as f:
                    ra[""] = sum(1 for r in csv.DictReader(f) if str(r.get(td) or "").strip() in ("0", "0.0"))
                break
            return ra
        if ts.get("loai_dac_thu") == "delphi":
            # 16/12/2026 (loại 4/23): hộp ghi nhận «Không phản hồi vòng cuối» = thành viên đã chấm ≥ 1 vòng nhưng trống
            # MỌI cột vòng cuối (cột thứ `so_vong` của mỗi mục — `mo_hinh_delphi.nhom_muc`) trong dữ liệu khoá; họ vẫn
            # ở mẫu số các vòng đã chấm nên không trừ khỏi luồng
            import mo_hinh_delphi as MDP  # noqa: PLC0415

            try:
                nhom = MDP.nhom_muc(list(ts.get("cot_muc") or []), int(ts.get("so_vong") or 0))
            except (MDP.TuChoi, TypeError, ValueError):
                return {}
            cuoi, ra = [g[-1] for g in nhom], {"": 0}
            for tep in sorted((self.out / "05_clean_locked").glob("*.csv")):
                with tep.open(encoding="utf-8", newline="") as f:
                    ra[""] = sum(1 for r in csv.DictReader(f)
                                 if any(str(r.get(c) or "").strip() for g in nhom for c in g)
                                 and not any(str(r.get(c) or "").strip() for c in cuoi))
                break
            return ra
        td = ((getattr(self, "kb", None) or {}).get("bien_the") or {}).get("thi_diem") or {}
        if td.get("cot_giu_chan"):
            # 15/12/2026 (thí điểm/khả thi): hộp ghi nhận «Mất theo dõi trước mốc cuối» = người có cột giữ chân = 0
            # trong dữ liệu khoá, theo nhóm phân bổ (cột nhóm của kịch bản) — họ vẫn ở mẫu số chỉ số giữ chân
            gc, nh, ra = td["cot_giu_chan"], td.get("cot_nhom"), {"": 0}
            for tep in sorted((self.out / "05_clean_locked").glob("*.csv")):
                with tep.open(encoding="utf-8", newline="") as f:
                    for r in csv.DictReader(f):
                        if str(r.get(gc) or "").strip() in ("0", "0.0"):
                            g = str(r.get(nh) or "").strip().replace(".0", "") if nh else ""
                            ra[g] = ra.get(g, 0) + 1
                            ra[""] += 1 if g else 0
                break
            return ra
        cot = ts.get("cot_lan_do") if ts.get("loai_dac_thu") == "do_lap" else None
        if not isinstance(cot, list) or len(cot) < 2:
            return {}
        nhom, ra = ts.get("nhom"), {"": 0}
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")):
            with tep.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    co = [str(r.get(c) or "").strip() for c in cot]
                    if any(co) and not co[-1]:
                        g = str(r.get(nhom) or "").strip().replace(".0", "") if nhom else ""
                        ra[g] = ra.get(g, 0) + 1
                        ra[""] += 1 if g else 0
            break
        return ra

    def _dem_giai_doan_its(self, ten_nhanh: Sequence[str], n_cuoi: int,
                           dt: Optional[Mapping[str, Any]]) -> Dict[str, Tuple[int, int]]:
        """ITS (05/12/2026): {giai đoạn: (điểm đưa vào phân tích, điểm bị loại)} đếm từ dữ liệu đã khoá theo biến giai
        đoạn của phân tích chính (`sau_can_thiep`, mã 0 = nhánh đầu «Trước can thiệp», 1 = nhánh sau — thứ tự của
        `ve_bieu_do.NHANH_ITS`): điểm có kết cục vào phân tích, điểm thiếu kết cục bị loại. Không phải sổ ITS, thiếu
        biến/dữ liệu, hoặc tổng điểm phân tích ≠ N phân tích chính G6 ⇒ {} (lùi về cách chia chung)."""
        import ve_bieu_do as VB  # noqa: PLC0415

        if tuple(ten_nhanh) != VB.NHANH_ITS:
            return {}
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        gd, kc = ts.get("sau_can_thiep"), ts.get("outcome")
        dem = {t: [0, 0] for t in ten_nhanh}
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")) if gd and kc else []:
            with tep.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    v = str(r.get(gd) or "").strip()
                    i = {"0": 0, "0.0": 0, "1": 1, "1.0": 1}.get(v)
                    if i is not None:
                        dem[ten_nhanh[i]][0 if str(r.get(kc) or "").strip() else 1] += 1
            break
        if sum(v[0] for v in dem.values()) != n_cuoi:
            return {}
        return {t: (v[0], v[1]) for t, v in dem.items()}

    def _dem_phan_mau_ctt(self, ten_nhanh: Sequence[str], dt: Optional[Mapping[str, Any]]) -> Dict[str, int]:
        """Ca–thuần tập (17/12/2026): số người của từng phần mẫu trong dữ liệu khoá — nhánh đầu = cờ tiểu thuần tập 1,
        nhánh sau = cờ 0 (ca ngoài tiểu thuần tập). Thiếu cột/dữ liệu ⇒ {}."""
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        cot = ts.get("tieu_thuan_tap")
        if not cot or len(ten_nhanh) != 2:
            return {}
        dem = {"1": 0, "0": 0}
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")):
            with tep.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    v = str(r.get(cot) or "").strip()
                    if v in ("1", "1.0"):
                        dem["1"] += 1
                    elif v in ("0", "0.0"):
                        dem["0"] += 1
            break
        return {ten_nhanh[0]: dem["1"], ten_nhanh[1]: dem["0"]} if sum(dem.values()) else {}

    def _chia_nhanh_luong(self, ten_nhanh: Sequence[str], n_cuoi: int,
                          dt: Optional[Mapping[str, Any]]) -> Dict[str, int]:
        """n phân tích của từng nhánh theo dữ liệu đã khoá: nhánh «Can thiệp»/«Ca bệnh» = giá trị 1 của biến nhóm (RCT)
        hoặc biến kết cục (bệnh–chứng); thiếu biến/dữ liệu ⇒ chia đều. Tổng luôn = n phân tích chính."""
        if not ten_nhanh:
            return {}
        ts = next((x.get("tham_so") or {} for x in ((dt or {}).get("phan_tich") or []) if x.get("vai") == "chinh"),
                  {})
        # 06/12/2026: phân tích đặc thù (đo lặp…) khai cột nhóm bằng «nhom»
        # 24/12/2026: bài liên quan di truyền khai cột ca/chứng bằng «nhom»; bỏ sót thì sơ đồ chia đều 480/480 trong khi
        # phân tích có 320 ca và 640 chứng
        bien = ((ts.get("outcome") or ts.get("nhom")) if self.thiet_ke == "case_control" else
                (ts.get("group") or ts.get("nhom")))
        # 15/12/2026 (thí điểm): phân tích chính là tỷ lệ chỉ số khả thi trên cả mẫu (không khai nhóm) ⇒ chia nhánh theo
        # cột nhóm phân bổ của kịch bản (trước đây chia đều — lệch số người mỗi nhóm của dữ liệu khoá khi không cân)
        bien = bien or ((self.kb.get("bien_the") or {}).get("thi_diem") or {}).get("cot_nhom")
        if ts.get("loai_dac_thu") == "ca_thuan_tap":
            # 17/12/2026 (loại 8/23): nhánh là PHẦN MẪU — tiểu thuần tập (cờ 1) · ca ngoài tiểu thuần tập (cờ 0)
            bien = ts.get("tieu_thuan_tap")
        if ts.get("loai_dac_thu") == "giai_thua":
            # 17/12/2026 (loại 13/23): BỐN nhánh theo `ve_bieu_do.NHANH_GIAI_THUA` — đếm ca đầy đủ từng nhóm điều trị
            return self._chia_nhanh_giai_thua(ten_nhanh, n_cuoi, ts)
        dem1 = dem = 0
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")) if bien else []:
            # 24/12/2026 (bệnh–chứng chân thực): đếm cả người không đủ tiêu chuẩn hoặc thiếu hiệp biến thì sơ đồ ghi
            # 203 ca, 374 chứng trong khi phân tích có 195 ca, 382 chứng
            hang = [r for r in hang_quan_the(tep, ts.get("loc"), self.out, self.study) if r.get(bien)]
            du = hang_du_bien(hang, ts)
            hang = du if len(du) == n_cuoi else hang
            dem, dem1 = len(hang), sum(r[bien] in ("1", "1.0") for r in hang)
            break
        n1 = round(n_cuoi * dem1 / dem) if dem and len(ten_nhanh) == 2 else n_cuoi // len(ten_nhanh)
        ra = {t: (n1 if i == 0 else 0) for i, t in enumerate(ten_nhanh)}
        con = [t for t in ten_nhanh[1:]]
        for i, t in enumerate(con):
            ra[t] = (n_cuoi - n1) // len(con) + (1 if i < (n_cuoi - n1) % len(con) else 0)
        return ra

    def _chia_nhanh_giai_thua(self, ten_nhanh: Sequence[str], n_cuoi: int,
                              ts: Mapping[str, Any]) -> Dict[str, int]:
        """Thử nghiệm giai thừa 2 × 2 (17/12/2026, loại 13/23): n phân tích của TỪNG nhóm điều trị = số người đủ dữ liệu
        (kết cục, hai yếu tố, mọi hiệp biến của phân tích chính) có tổ hợp (A, B) của nhánh trong dữ liệu khoá — mã
        nhánh theo `ve_bieu_do.NHANH_GIAI_THUA` (hợp đồng). Tổng lệch n phân tích chính (dữ liệu chưa khoá…) ⇒ chia
        lại theo phần dư lớn nhất để tổng luôn = n phân tích chính; nhánh lạ ⇒ chia đều."""
        import ve_bieu_do as VB  # noqa: PLC0415

        ma = dict(VB.NHANH_GIAI_THUA)
        if any(t not in ma for t in ten_nhanh):
            return {t: n_cuoi // len(ten_nhanh) + (1 if i < n_cuoi % len(ten_nhanh) else 0)
                    for i, t in enumerate(ten_nhanh)}
        cot = [str(ts.get(k) or "") for k in ("outcome", "yeu_to_a", "yeu_to_b")] + [
            str(c) for c in ts.get("covariates") or []]
        dem = {t: 0 for t in ten_nhanh}
        for tep in sorted((self.out / "05_clean_locked").glob("*.csv")):
            with tep.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    if any(not str(r.get(c) or "").strip() for c in cot):
                        continue
                    to_hop = "".join(str(int(float(r[c]))) for c in cot[1:3])
                    t = next((x for x in ten_nhanh if ma[x] == to_hop), None)
                    if t is not None:
                        dem[t] += 1
            break
        tong = sum(dem.values())
        if tong == n_cuoi:
            return dem
        goc = {t: n_cuoi * (dem[t] / tong if tong else 1 / len(ten_nhanh)) for t in ten_nhanh}
        ra = {t: int(v) for t, v in goc.items()}
        for t in sorted(ten_nhanh, key=lambda x: goc[x] - ra[x], reverse=True)[:n_cuoi - sum(ra.values())]:
            ra[t] += 1
        return ra

    def _ghi_bang_chung_dinh_tinh(self) -> None:
        """Vai nhóm nghiên cứu định tính (22/11/2026): ghi BẰNG CHỨNG THỦ TỤC của độ tin cậy theo khuôn
        `bang_chung_dinh_tinh` — nhật ký kiểm lại với người tham gia (mỗi người đã phỏng vấn trong dữ liệu khoá), nhật
        ký quyết định mã hoá (mỗi mã của bộ mã), bản mô tả dày bối cảnh. Đề tài thật: nhóm ghi trong lúc thu thập và
        phân tích (khuôn trống: `bang_chung_dinh_tinh.py mau`). Tệp đã có thì không ghi đè."""
        import bang_chung_dinh_tinh as BCD  # noqa: PLC0415
        import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

        man = _doc_json(self.out / "DATA_LOCK_manifest.json")
        p_khoa = self.out / str(man.get("locked_dataset_path") or "")
        if not p_khoa.is_file():
            return
        with p_khoa.open(encoding="utf-8-sig", newline="") as f:
            hang = list(csv.DictReader(f))
        nguoi = [r.get("ma_nguoi_tham_gia") or r.get("transcript_id") for r in hang if r.get("chu_de")]
        theo_ban = {str(r.get("transcript_id")): PTD.tach_chu_de(r.get("chu_de")) for r in hang if r.get("chu_de")}
        ma = sorted({cd for ds in theo_ban.values() for cd in ds})
        ngay = self.hom_nay.isoformat()
        ghi = {
            "credibility": [BCD.KHUON["credibility"]["cot"]] + [
                [n, ngay, "gặp lại trực tiếp", "tóm tắt chủ đề của cuộc phỏng vấn",
                 "đồng ý với tóm tắt" if i % 4 else "bổ sung ý về chi phí bút tiêm",
                 "không đổi mã" if i % 4 else "thêm trích dẫn vào mã chi phí"] for i, n in enumerate(nguoi) if n],
            "dependability": [BCD.KHUON["dependability"]["cot"]] + [
                [ngay, "người mã hoá 1 và 2", m, "giữ mã trong bộ mã", "đồng thuận sau thảo luận; định nghĩa mã ghi "
                 "trong bộ mã"] for m in ma],
            # 24/12/2026 (COREQ 29): nhóm mã hoá chọn lời minh hoạ cho từng chủ đề, chép nguyên văn bản gỡ băng
            "trich_loi": [BCD.KHUON["trich_loi"]["cot"]] + [
                [next(t for t, ds in theo_ban.items() if m in ds), m, _loi_ke(m)] for m in ma],
        }
        for loai, dong in ghi.items():
            p = BCD.tep_cua(self.out, self.study, loai)
            if not p.exists():
                with p.open("w", encoding="utf-8", newline="") as f:
                    csv.writer(f, lineterminator="\n").writerows(dong)
        p = BCD.tep_cua(self.out, self.study, "transferability")
        if not p.exists():
            p.write_text(
                "# Mô tả dày bối cảnh và người tham gia\n\n## Bối cảnh nơi nghiên cứu\n\nPhòng khám ngoại trú nội tiết "
                "của bệnh viện; người bệnh được chỉ định bắt đầu insulin tái khám định kỳ 1–3 tháng, có điều dưỡng "
                "hướng dẫn kỹ thuật tiêm.\n\n## Đặc điểm người tham gia\n\n"
                f"{len(nguoi)} người đái tháo đường típ 2 được chỉ định insulin, chọn có chủ đích theo đã/chưa bắt đầu "
                "insulin, giới và thời gian mắc bệnh; đặc điểm từng người ở bảng đặc điểm của dữ liệu đã khoá.\n\n"
                "## Cách thu thập dữ liệu\n\nPhỏng vấn sâu bán cấu trúc tại phòng riêng của phòng khám, ghi âm có "
                "đồng ý, gỡ băng nguyên văn và khử định danh trước khi mã hoá.\n",
                encoding="utf-8", newline="\n")

    def _dong_dau_neo_xuyen_cong(self) -> None:
        """Vai thống kê viên: soát từng phân tích với SAP rồi đóng dấu neo xuyên cổng lần đầu (22/12/2026) — đúng lệnh
        của đề tài thật. Đề tài đã mang cờ tổng hợp thì cổng không đòi dấu."""
        import neo_xuyen_cong as NXC  # noqa: PLC0415

        if NXC.ap_dung_cho(self.out) and not (self.out / NXC.ten_tep(self.study)).exists():
            self.chay("G6 đóng dấu neo xuyên cổng (đã soát từng phân tích với SAP)", "neo_xuyen_cong.py", "ghi",
                      "--study", self.study, "--khoi-tao", "--ly-do",
                      "giả lập: soát từng phân tích của đặc tả với SAP đã khoá, không lệch")

    def g6(self) -> None:
        # 22/11/2026: công thức phái sinh (từ calc) duyệt TRƯỚC khi sinh script — 01_cleaning.R tính biến phái sinh bằng
        # đúng công thức đã duyệt (bien_phai_sinh.ma_r), như đề tài thật có _bien-phai-sinh.csv trước G6
        self._cong_thuc_phai_sinh()
        self.chay("G6 sinh script phân tích", "run_g6_auto.py", "--study", self.study)
        a7 = self.out / f"G6_A7_ANALYSIS_SCRIPTS_{self.study}.md"
        self.hoan_thien_tep("G6", a7, list(TRA_LOI_CHUNG), {})
        if self.thiet_ke == "qualitative":
            self._ghi_bang_chung_dinh_tinh()
        dt = self._dac_ta_g6()
        if dt:
            self._dong_dau_neo_xuyen_cong()
            self.chay("G6 kiểm đặc tả SAP", "chay_sap_g6.py", "kiem", "--study", self.study)
            self.chay("G6 chạy trọn SAP + kiểm chéo SPSS/R", "chay_sap_g6.py", "chay", "--study", self.study,
                      "--kiem-cheo", timeout=7200)
            # 22/11/2026 (kiểm toàn hệ 11 khâu): lượt G6 đầu chỉ dựng MẪU sơ đồ luồng (cột n trống ⇒ CHUA_DU_SO) —
            # 22/24 kịch bản trước đây thiếu hình bắt buộc mà không ai đỏ. Vai nghiên cứu viên điền sổ sàng lọc rồi chạy
            # lại G6 — ĐÚNG đường hướng dẫn cho đề tài thật («điền cột n bằng số THẬT từ sổ sàng lọc rồi chạy lại G6»).
            if self._dien_so_do_luong(dt):
                self.chay("G6 chạy lại sau khi điền sổ sàng lọc (sơ đồ luồng)", "chay_sap_g6.py", "chay", "--study",
                          self.study, "--kiem-cheo", timeout=7200)
            # 05/12/2026 (G6-AUTO-17, NTC-G6-4 — Đ5a): tái chạy tất định trọn SAP trên BẢN SAO TẠM sau lượt chạy CUỐI —
            # đúng đường của đề tài thật (phan-tich-thong-ke chạy sau chay_sap_g6). Lệch ⇒ cổng G6 chặn/bản nháp.
            self.chay("G6 tái chạy tất định trên bản sao tạm (G6-AUTO-17)", "tai_chay_g6.py", "chay", "--study",
                      self.study, timeout=7200)
            kq = _doc_json(self.out / "G6_SAP_ket_qua.json")
            tc = _doc_json(self.out / "G6_tai_chay_tat_dinh.json")
            self.du_lieu["g6"] = {"dem": kq.get("dem"), "phan_tich": [
                {k: x.get(k) for k in KHOA_PHAN_TICH_G6}
                for x in kq.get("phan_tich") or []],
                "tai_chay": {"ket": tc.get("ket"), "co_tep": bool(tc),
                             "khong_khop": [{k: x.get(k) for k in ("id", "trang_thai", "so_lech", "lech", "ly_do")}
                                            for x in tc.get("phan_tich") or [] if x.get("trang_thai") != "KHOP"],
                             "khoi_lech": [k for k, v in (tc.get("khoi_chi_muc") or {}).items() if v.get("so_lech")]}}
            # 21/11/2026 (bác sĩ: mọi biểu đồ phải đầy đủ, chính xác, tự động): chay_sap_g6 tự sinh hình — giả lập ghi
            # lại số hình, hình LỖI và hình bắt buộc còn thiếu để phép thử đỏ khi một hình tự động hỏng.
            bd = _doc_json(self.out / "G6_bieu_do.json")
            self.du_lieu["g6"]["bieu_do"] = {
                "dem": bd.get("dem"),
                "loi": [{k: x.get(k) for k in ("id", "loai", "ly_do")} for x in bd.get("hinh") or []
                        if x.get("trang_thai") == "LOI"],
                "thieu_bat_buoc": (bd.get("kiem_danh_muc") or {}).get("thieu_bat_buoc"),
                "co_tep": bool(bd)}
        else:
            self.du_lieu["g6"] = {"khong_tu_dong": f"thiết kế {self.thiet_ke}: engine phân tích (run_stats_analysis/"
                                                   "chay_sap_g6) chưa có đường cho phân tích chính của thiết kế này"}
        self._bat_mo_hinh_chinh()
        r = self.chay("SPSS — xuất .sav có nhãn từ dữ liệu khoá", "cau_noi_spss.py", "xuat-sav", "--study", self.study)
        self.du_lieu["sav"] = {"ma": r.get("ma"), "cuoi": r["dong"][-2:]}
        import g6_quality_gate as G6Q  # noqa: PLC0415

        meta = self._meta()
        meta.setdefault("gate_params", {})["G6"] = {
            "scripts_match_sap_confirmed": True, "reviewed_by_role": "STATISTICIAN", "reviewed_at": GL._bay_gio(),
            "dau_van_tay_chot": G6Q.dau_van_tay_script(self.out, self.study)}
        # 15/12/2026: khai báo G6 riêng của kịch bản (vd ROB-ME của tổng quan gộp — G6-AUTO-18) do người tổng quan nhập
        meta["gate_params"]["G6"].update((self.kb.get("ho_so_tron_vong") or {}).get("G6") or {})
        self._ghi_meta(meta)
        self.cong["G6"] = {"trang_thai": self.cham("G6"),
                           "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G6", self.study, self.out, self.repo))}
        self.do_truc("sau_G6")

    # ── G6.5: bản diễn giải — người diễn giải chép số TỪ tóm tắt phân tích, dẫn đúng tệp kết quả engine ghi
    # Thước đo người diễn giải có thể chép (16/11/2026 — mở rộng từ thuần tập ra 8 thiết kế): mỗi thước đo đọc ĐÚNG khoá
    # engine ghi và dẫn ĐÚNG tệp kết quả chứa số đó (bản diễn giải đối chiếu số với tệp nguồn).
    THUOC_DO = ("pr_hieu_chinh", "pr_tho", "hieu_so_nguy_co", "or_hieu_chinh", "or_tho", "ty_le", "auc", "do_nhay",
                "do_dac_hieu", "ppv", "npv", "c_statistic", "rr_gop", "rr_gop_co_dinh", "chu_de_1", "hr_hieu_chinh",
                "hr_tho", "hr_mi", "pr_mi", "or_tho_dk", "or_firth", "pls_beta", "md_hieu_chinh", "its_muc", "its_doc",
                "its_doc_truoc", "ts_hieu_ty_le", "ts_hieu_tb", "dl_hieu_doc", "ct_shr", "ct_hr_nn", "dx_rd", "dx_rr",
                "nb_irr", "dt_chech", "dt_loa_duoi", "dt_loa_tren", "dt_icc", "mn_ty_le", "mr_ivw", "mr_egger",
                "md_tho", "mr_trung_vi", "n1_gop", "ctt_hr", "ctt_hr_phu", "sccs_irr", "sccs_irr_truoc", "st_rr",
                "st_rr_qp", "dtr_or", "dtr_or_tho", "dtr_or_troi", "gt_a", "gt_b", "gt_tt", "gt_a_tho", "gt_b_tho")

    def _chinh_gan_da_tri(self) -> bool:
        """Phân tích chính của hồ sơ là gán đa trị mà lời văn không tự gọi tên ước lượng sau gán (`pr_mi`, `hr_mi`)."""
        # 23/12/2026: đọc ĐẶC TẢ G6 đã sinh (hồ sơ kịch bản chân thực không ghi số bộ gán — số đó do hợp đồng SAP đặt)
        ds = _doc_json(self.out / "G6_DAC_TA_SAP.json").get("phan_tich") or []
        hs = self.kb.get("ho_so_tron_vong") or {}
        chinh = next((p for p in ds or hs.get("g6") or [] if p.get("vai") == "chinh"), {})
        return (bool((chinh.get("tham_so") or {}).get("n_imputations"))
                and not any(x in str(hs) for x in ("pr_mi", "hr_mi")))

    def _uoc_luong(self, lay: str, gate: str) -> Optional[Dict[str, Any]]:
        tom = _doc_json(self.out / f"{gate}_analysis_summary.json")
        nhom = (tom.get("dac_ta_phan_tich") or {}).get("group")
        dt = tom.get("dac_thu") or {}
        tep_tom = f"{gate}_analysis_summary.json"

        def kq(uoc: Any, ci: Any, p: Any, nguon: str, so_le: int, he: float = 1.0) -> Optional[Dict[str, Any]]:
            if uoc is None or not ci or None in ci:
                return None
            return {"uoc": he * uoc, "ci": [he * ci[0], he * ci[1]], "p": p, "nguon": nguon, "so_le": so_le}

        def theo_bien(ds: Any, khoa: str) -> Optional[Dict[str, Any]]:
            return next((x for x in ds or [] if x.get("variable") == nhom and x.get(khoa) is not None), None)

        if lay in ("pr_hieu_chinh", "or_hieu_chinh", "md_hieu_chinh", "hr_hieu_chinh") and self._chinh_gan_da_tri():
            # 23/12/2026: SAP chốt gán đa trị thì người diễn giải chép ước lượng SAU GÁN, không phải ca đầy đủ
            r = next((x for x in (tom.get("multiple_imputation") or {}).get("results") or []
                      if x.get("variable") == nhom), None) or {}
            uoc = r.get({"pr": "PR_adj", "or": "OR_adj", "md": "beta", "hr": "HR"}[lay[:2]])
            if uoc is not None:
                return kq(uoc, r.get("CI_95"), r.get("p"), f"{gate}_table5_multiple_imputation.txt", 2)
        if lay in ("pr_hieu_chinh", "pr_tho"):
            khoi = tom.get("poisson_pr") or {}
            r = theo_bien(khoi.get("results" if lay == "pr_hieu_chinh" else "tho"),
                          "PR_adj" if lay == "pr_hieu_chinh" else "PR")
            return r and kq(r.get("PR_adj", r.get("PR")), r.get("CI_95"), r.get("p"),
                            f"{gate}_table4_poisson_pr.txt", 2)
        if lay in ("hr_hieu_chinh", "hr_tho"):
            t = (tom.get("survival") or {}).get("adjusted" if lay == "hr_hieu_chinh" else "crude") or {}
            return kq(t.get("HR"), t.get("CI_95"), t.get("p"), f"{gate}_table3_survival.txt", 2)
        if lay in ("pr_mi", "hr_mi"):
            khoi = tom.get("multiple_imputation") or {}
            r = next((x for x in khoi.get("results") or [] if x.get("variable") == nhom), None) or {}
            return kq(r.get("HR") if lay == "hr_mi" else r.get("PR_adj", r.get("OR_adj")), r.get("CI_95"), r.get("p"),
                      f"{gate}_table5_multiple_imputation.txt", 2)
        if lay == "hieu_so_nguy_co":
            pc = tom.get("primary_outcome") or {}
            cu = pc.get("cum") if isinstance(pc.get("cum"), dict) else {}
            if cu.get("risk_diff_ci_95_cum"):  # 23/12/2026: có cụm ⇒ chép KTC đã tính cụm, không phải KTC hẹp giả
                return kq(cu.get("risk_diff_cum"), cu["risk_diff_ci_95_cum"], cu.get("p_rd_cum"),
                          f"{gate}_table2_main_outcome.txt", 3)
            dd = pc.get("day_du") if isinstance(pc.get("day_du"), dict) else {}
            return kq(dd.get("risk_diff", pc.get("risk_diff")), dd.get("risk_diff_ci_95") or pc.get("risk_diff_ci_95"),
                      pc.get("p_value"),
                      f"{gate}_table2_main_outcome.txt", 3)
        if lay.startswith("ty_le:"):
            # 04/12/2026: tỷ lệ MỘT cột (tác hại theo từng điều kiện của RCT bắt chéo) — %, KTC Wilson, không có p; số
            # chép từ bảng 1b của chính phân tích đó (cùng cách in phần trăm một chữ số thập phân)
            ty = next((x for x in tom.get("ty_le") or [] if isinstance(x, dict) and x.get("cot") == lay[len("ty_le:"):]
                       and not x.get("error")), None) or {}
            ci = ty.get("CI_95") if ty.get("CI_95") is not None else ty.get("CI_95_wilson_doc_lap")
            return kq(ty.get("ty_le"), ci, None, f"{gate}_table1b_proportions.txt", 1, 100.0)
        if lay == "or_hieu_chinh":
            r = theo_bien((tom.get("multivariate") or {}).get("results"), "OR_adj")
            return r and kq(r["OR_adj"], r.get("CI_95"), r.get("p"), f"{gate}_table4_multivariate.txt", 2)
        if lay == "md_hieu_chinh":
            # 04/12/2026: kết cục LIÊN TỤC (kịch bản bắt chéo) — hệ số β của biến nhóm trong hồi quy tuyến tính, đúng
            # đơn vị đo của kết cục. Mô hình không phải tuyến tính (logistic có OR_adj) ⇒ không có thước đo này.
            khoi = tom.get("multivariate") or {}
            r = theo_bien(khoi.get("results"), "beta") if khoi.get("model") == "linear" else None
            return r and kq(r["beta"], r.get("CI_95"), r.get("p"), f"{gate}_table4_multivariate.txt", 2)
        if lay == "md_tho":  # 24/12/2026: nhóm nhỏ quá ít người cho mô hình ⇒ chép hiệu trung bình thô, không bỏ dòng
            pc = tom.get("primary_outcome") or {}
            return kq(pc.get("md_crude"), pc.get("md_crude_ci_95"), pc.get("p_value"),
                      f"{gate}_table2_main_outcome.txt", 2)
        if lay == "or_firth":  # 23/11/2026: OR Firth (có điều kiện hoặc không) thay mô hình bị rào EPV chặn
            r = theo_bien((tom.get("bien_co_hiem") or {}).get("results"), "OR_adj")
            return r and kq(r["OR_adj"], r.get("CI_95"), r.get("p"), f"{gate}_table4b_bien_co_hiem.txt", 2)
        if lay == "or_tho_dk":  # 23/11/2026: OR thô CÓ ĐIỀU KIỆN theo bộ ghép (hồi quy logistic có điều kiện)
            r = theo_bien((tom.get("multivariate") or {}).get("crude"), "OR_adj")
            return r and kq(r["OR_adj"], r.get("CI_95"), r.get("p"), f"{gate}_table4_multivariate.txt", 2)
        if lay == "or_tho":
            pc = tom.get("primary_outcome") or {}
            return kq(pc.get("or_crude"), pc.get("ci_95"), pc.get("p_value"), f"{gate}_table2_main_outcome.txt", 2)
        if lay == "ty_le":
            t = next(iter(tom.get("ty_le") or []), None) or {}
            return kq(t.get("ty_le"), t.get("CI_95_wilson_doc_lap"), None, f"{gate}_table1b_proportions.txt", 1, 100.0)
        if lay in ("do_nhay", "do_dac_hieu", "ppv", "npv"):
            t = dt.get(lay) or {}
            return kq(t.get("uoc_luong"), t.get("ci_95_wilson"), None, tep_tom, 2)
        if lay.startswith("c_statistic:"):
            # 25/12/2026: C-statistic của CÙNG mô hình ở một phân nhóm — «c_statistic:<biến>=<mã>»
            b, _, m = lay[len("c_statistic:"):].partition("=")
            t = next((x.get("c_statistic") for k in dt.get("hieu_nang_theo_nhom") or [] if k.get("bien") == b
                      for x in k.get("nhom") or [] if x.get("muc") == m), None) or {}
            return kq(t.get("auc"), t.get("ci_95"), None, tep_tom, 2)
        if lay in ("auc", "c_statistic"):
            t = dt.get(lay) or {}
            return kq(t.get("auc"), t.get("ci_95"), None, tep_tom, 2)
        if lay == "rr_gop":
            return kq(dt.get("rr_gop_ngau_nhien"), dt.get("ci_95"), None, tep_tom, 2)
        if lay == "rr_gop_co_dinh":
            return kq(dt.get("rr_gop_co_dinh"), dt.get("ci_95_co_dinh"), None, tep_tom, 2)
        if lay == "chu_de_1":
            chinh = _doc_json(self.out / "G6_analysis_summary.json").get("dac_thu") or {}
            ten = (next(iter(chinh.get("chu_de") or []), None) or {}).get("chu_de")
            v = next((x.get("ty_le") for x in dt.get("chu_de") or [] if x.get("chu_de") == ten), None)
            # mẫu chọn có chủ đích không có KTC; nhóm không ai nói tới chủ đề đó ⇒ 0
            v = 0.0 if v is None and ten and dt.get("chu_de") else v
            return None if v is None else {"uoc": v, "ci": None, "p": None, "nguon": tep_tom, "so_le": 2}
        if lay in ("its_muc", "its_doc", "its_doc_truoc"):
            # 04/12/2026: chuỗi thời gian ngắt quãng — thay đổi mức (β2), thay đổi độ dốc (β3), độ dốc trước (β1); KTC
            # theo bậc tự do Satterthwaite ĐÃ chặn sàn 2, đúng đơn vị của kết cục. Chỉ đọc khi tóm tắt là lượt ITS.
            if tom.get("loai_dac_thu") != "chuoi_thoi_gian":
                return None
            t = dt.get(lay[len("its_"):]) or {}
            return kq(t.get("uoc"), t.get("CI_95"), t.get("p"), tep_tom, 2)
        if lay in ("ts_hieu_ty_le", "ts_hieu_tb"):
            # 05/12/2026: trước–sau ghép cặp — hiệu tỷ lệ (sau − trước, điểm %, KTC Newcombe, p McNemar) hoặc hiệu
            # trung bình (sau − trước, đúng đơn vị kết cục, KTC t, p t ghép cặp). Chỉ đọc khi tóm tắt là lượt trước–sau
            # đúng kiểu kết cục (lượt nhị phân không có hiệu trung bình và ngược lại).
            if tom.get("loai_dac_thu") != "truoc_sau":
                return None
            if lay == "ts_hieu_ty_le":
                # điểm % chỉ engine in ở `<gate>_ket_qua.md` (JSON giữ 0–1) ⇒ nguồn là tệp đó, để G6.5 truy được số
                return kq(dt.get("hieu_ty_le"), dt.get("ci_95"), dt.get("p"), f"{gate}_ket_qua.md", 1, 100.0)
            return kq(dt.get("hieu_tb"), dt.get("ci_95"), dt.get("p"), tep_tom, 1)
        if lay == "dl_hieu_doc":
            # 06/12/2026 (trọn vòng rct_do_lap): đo lặp — ước lượng chính của mô hình (hiệu độ dốc nhóm × thời điểm,
            # đúng đơn vị kết cục mỗi đơn vị thời gian; KTC Satterthwaite với LMM, sai số chuẩn vững với GEE). Chỉ đọc
            # khi tóm tắt là lượt đo lặp kết cục liên tục (lượt nhị phân báo OR — thước đo khác).
            if tom.get("loai_dac_thu") != "do_lap" or dt.get("kieu_ket_cuc") != "lien_tuc":
                return None
            t = (dt.get("he_so") or {}).get(dt.get("uoc_luong_chinh")) or {}
            return kq(t.get("uoc"), t.get("ci_95"), t.get("p"), tep_tom, 2)
        if lay in ("ct_shr", "ct_hr_nn"):
            # 06/12/2026 (trọn vòng thuan_tap_canh_tranh): nguy cơ cạnh tranh — SHR Fine–Gray (ước lượng chính, sai số
            # chuẩn vững) hoặc HR theo nguyên nhân của biến cố QUAN TÂM; hệ số của NHÓM, thang tỷ số. Chỉ đọc khi tóm
            # tắt là lượt nguy cơ cạnh tranh.
            if tom.get("loai_dac_thu") != "canh_tranh":
                return None
            khoi = dt.get("fine_gray") if lay == "ct_shr" else (dt.get("nguyen_nhan") or {}).get("quan_tam")
            t = (khoi or {}).get("nhom") or {}
            return kq(t.get("hr"), t.get("hr_ci_95"), t.get("p"), tep_tom, 2)
        if lay in ("sccs_irr", "sccs_irr_truoc"):
            # 17/12/2026 (loại 10/23 — trọn vòng benh_chung_sccs): chuỗi ca tự đối chứng — IRR cửa sổ nguy cơ (sccs_irr)
            # hoặc IRR cửa sổ trước phơi nhiễm (sccs_irr_truoc: tham số của mô hình chính khi có cửa sổ trước, không
            # thì mô hình phụ kiểm phơi nhiễm phụ thuộc biến cố). Chỉ đọc khi tóm tắt là lượt chuỗi ca tự đối chứng.
            if tom.get("loai_dac_thu") != "sccs":
                return None
            bang = dt.get("bang") or {}
            t = bang.get("nguy_co" if lay == "sccs_irr" else "truoc") or (
                {} if lay == "sccs_irr" else dt.get("kiem_truoc") or {})
            return kq(t.get("irr"), t.get("irr_ci_95"), t.get("p"), tep_tom, 2)
        if lay in ("dtr_or", "dtr_or_tho", "dtr_or_troi"):
            # 17/12/2026 (loại 12/23 — trọn vòng benh_chung_di_truyen): liên quan di truyền — tỷ số chênh mỗi bản
            # sao alen thứ yếu của mô hình CỘNG TÍNH hiệu chỉnh (dtr_or, ước lượng chính), của mô hình thô chỉ
            # kiểu gen (dtr_or_tho, STROBE 16a) hoặc của mô hình TRỘI (dtr_or_troi, phân tích bổ sung); thang tỷ
            # số.
            # Chỉ đọc khi tóm tắt là lượt liên quan di truyền.
            if tom.get("loai_dac_thu") != "di_truyen":
                return None
            t = (dt.get("or_moi_alen") if lay == "dtr_or" else
                 (dt.get("tho") or {}).get("or") if lay == "dtr_or_tho" else
                 ((dt.get("mo_hinh_khac") or {}).get("troi") or {}).get("or"))
            return kq((t or {}).get("uoc"), (t or {}).get("ci_95"), (t or {}).get("p"), tep_tom, 2)
        if lay in ("gt_a", "gt_b", "gt_tt", "gt_a_tho", "gt_b_tho"):
            # 17/12/2026 (loại 13/23 — trọn vòng rct_giai_thua): thử nghiệm giai thừa 2 × 2 — hiệu số trung bình của
            # yếu tố A / B «at the margins» trong mô hình CHÍNH hiệu chỉnh (gt_a, gt_b; ước lượng chính), hệ số tương
            # tác A × B của mô hình có tương tác (gt_tt) hoặc hiệu ứng từng yếu tố của mô hình thô chỉ hai yếu tố
            # (gt_a_tho, gt_b_tho); đúng đơn vị kết cục. Chỉ đọc khi tóm tắt là lượt giai thừa.
            if tom.get("loai_dac_thu") != "giai_thua":
                return None
            yt = "yeu_to_a" if lay in ("gt_a", "gt_a_tho") else "yeu_to_b"
            t = (dt.get(f"hieu_ung_{yt[-1]}") if lay in ("gt_a", "gt_b") else
                 (dt.get("tuong_tac") or {}).get("uoc") if lay == "gt_tt" else
                 ((dt.get("tho") or {}).get("he_so") or {}).get(yt))
            return kq((t or {}).get("uoc"), (t or {}).get("ci_95"), (t or {}).get("p"), tep_tom, 2)
        if lay in ("st_rr", "st_rr_qp"):
            # 17/12/2026 (loại 11/23 — trọn vòng cat_ngang_sinh_thai): nghiên cứu sinh thái — tỷ số tỷ suất mỗi Δ
            # đơn vị phơi nhiễm của nhị thức âm (st_rr, ước lượng chính) hoặc quasi-Poisson (st_rr_qp, phân tích bổ
            # sung); thang tỷ số. Chỉ đọc khi tóm tắt là lượt sinh thái.
            if tom.get("loai_dac_thu") != "sinh_thai":
                return None
            t = dt.get("rr") if lay == "st_rr" else (dt.get("quasi_poisson") or {}).get("rr")
            return kq((t or {}).get("uoc"), (t or {}).get("ci_95"), (t or {}).get("p"), tep_tom, 2)
        if lay in ("ctt_hr", "ctt_hr_phu"):
            # 17/12/2026 (loại 8/23 — trọn vòng thuan_tap_ca_thuan_tap): ca–thuần tập — HR Cox có trọng số của NHÓM
            # theo cách CHÍNH khai ở SAP §4 (ctt_hr) hoặc cách còn lại (ctt_hr_phu, độ nhạy); sai số chuẩn vững theo
            # người, thang tỷ số. Chỉ đọc khi tóm tắt là lượt ca–thuần tập.
            if tom.get("loai_dac_thu") != "ca_thuan_tap":
                return None
            chinh = dt.get("phuong_phap_chinh") or "prentice"
            cach = chinh if lay == "ctt_hr" else next(x for x in ("prentice", "barlow") if x != chinh)
            t = (dt.get(cach) or {}).get("nhom") or {}
            return kq(t.get("hr"), t.get("hr_ci_95"), t.get("p"), tep_tom, 2)
        if lay in ("dx_rd", "dx_rr"):
            # 06/12/2026 (trọn vòng thuan_tap_diem_xu_huong): điểm xu hướng IPTW, kết cục nhị phân — hiệu nguy cơ có
            # trọng số (ước lượng chính; điểm %, chỉ engine in ở `<gate>_ket_qua.md` — JSON giữ 0–1) hoặc tỷ số nguy cơ
            # có trọng số (log-Poisson, thang tỷ số). Chỉ đọc khi tóm tắt là lượt IPTW kết cục nhị phân.
            if tom.get("loai_dac_thu") != "diem_xu_huong" or dt.get("kieu_ket_cuc") != "nhi_phan":
                return None
            t = (dt.get("hieu_qua") or {}).get("rd" if lay == "dx_rd" else "rr") or {}
            if lay == "dx_rd":
                return kq(t.get("uoc"), t.get("ci_95"), t.get("p"), f"{gate}_ket_qua.md", 1, 100.0)
            return kq(t.get("ty_so"), t.get("ty_so_ci_95"), t.get("p"), tep_tom, 2)
        if lay == "nb_irr":
            # 06/12/2026 (trọn vòng rct_nhi_thuc_am): hồi quy nhị thức âm — tỷ số tỷ suất (IRR) của NHÓM, KTC 95% Wald
            # thang log. Chỉ đọc khi tóm tắt là lượt nhị thức âm.
            if tom.get("loai_dac_thu") != "nhi_thuc_am":
                return None
            t = dt.get("irr") or {}
            return kq(t.get("uoc"), t.get("ci_95"), t.get("p"), tep_tom, 2)
        if lay in ("dt_chech", "dt_loa_duoi", "dt_loa_tren", "dt_icc"):
            # 06/12/2026 (trọn vòng cat_ngang_dong_thuan): đồng thuận hai phương pháp đo — độ chệch Bland–Altman (KTC
            # 95% theo t), hai giới hạn đồng thuận 95% (KTC theo Bland & Altman 1999), ICC(A,1) (KTC F). Không có giá
            # trị p (ước lượng, không kiểm định). Chỉ đọc khi tóm tắt là lượt đồng thuận.
            if tom.get("loai_dac_thu") != "dong_thuan":
                return None
            if lay == "dt_chech":
                t = dt.get("do_chech") or {}
                return kq(t.get("uoc"), t.get("ci_95"), None, tep_tom, 2)
            if lay == "dt_icc":
                t = dt.get("icc") or {}
                return kq(t.get("uoc"), t.get("ci_95"), None, tep_tom, 3)
            t = (dt.get("gioi_han_dong_thuan") or {}).get("duoi" if lay == "dt_loa_duoi" else "tren") or {}
            return kq(t.get("uoc"), t.get("ci_95"), None, tep_tom, 2)
        if lay in ("mr_ivw", "mr_egger", "mr_trung_vi"):
            # 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel): ước lượng nhân quả trên mỗi SD phơi nhiễm — IVW (chính,
            # KTC theo chuẩn), MR-Egger (độ dốc, KTC theo t với J − 2 bậc tự do), trung vị có trọng số (SE bootstrap).
            # Chỉ đọc khi tóm tắt là lượt ngẫu nhiên Mendel.
            if tom.get("loai_dac_thu") != "mr":
                return None
            t = dt.get({"mr_ivw": "ivw", "mr_egger": "egger", "mr_trung_vi": "trung_vi"}[lay]) or {}
            return kq(t.get("beta"), t.get("ci_95"), t.get("p"), tep_tom, 2)
        if lay.startswith(("ca_cuoi:", "ca_thay_doi:")):
            # 16/12/2026 (loại 3/23 — báo cáo ca): giá trị cuối/thay đổi của chỉ số thứ i (1 = chỉ số chính) theo dòng
            # thời gian — mô tả MỘT người bệnh, không KTC, không p (bảng diễn giải ghi «—»). Chỉ đọc khi tóm tắt là
            # lượt báo cáo ca.
            if tom.get("loai_dac_thu") != "mo_ta_ca":
                return None
            ten, so = lay.split(":", 1)
            c = next((x for x in dt.get("chi_so") or [] if str(x.get("chi_so")) == so), None) or {}
            v = c.get({"ca_cuoi": "cuoi", "ca_thay_doi": "thay_doi"}[ten])
            return None if v is None else {"uoc": v, "ci": None, "p": None, "nguon": tep_tom, "so_le": 1}
        if lay.startswith(("dp_muc:", "dp_so:")) or lay == "dp_phan_hoi":
            # 16/12/2026 (loại 4/23 — đồng thuận Delphi): % chấm 7–9 ở vòng cuối của mục j («dp_muc:j»), số mục theo
            # phân loại cuối («dp_so:dua_vao|loai|chua_dong_thuan»), % phản hồi vòng cuối trên số được mời
            # («dp_phan_hoi») — mô tả ý kiến của hội đồng chọn có chủ đích, không KTC, không p (bảng ghi «—»). Chỉ
            # đọc khi tóm tắt là lượt Delphi. Tỷ lệ giữ ĐÚNG thang 0–1 của tệp kết quả (bảng chính G6.5 đối chiếu số
            # với G6_analysis_summary.json — nhân 100 thì «92,0» không có trong tệp); lời văn vẫn in phần trăm.
            if tom.get("loai_dac_thu") != "delphi":
                return None
            if lay == "dp_phan_hoi":
                v_ = ((dt.get("vong") or [{}])[-1]).get("ty_le_phan_hoi")
                return None if v_ is None else {"uoc": v_, "ci": None, "p": None, "nguon": tep_tom, "so_le": 3}
            ten, so = lay.split(":", 1)
            if ten == "dp_so":
                v_ = dt.get({"dua_vao": "so_dua_vao", "loai": "so_loai",
                             "chua_dong_thuan": "so_chua_dong_thuan"}.get(so, ""))
                return None if v_ is None else {"uoc": v_, "ci": None, "p": None, "nguon": tep_tom, "so_le": 0}
            m_ = next((x for x in dt.get("muc") or [] if str(x.get("muc")) == so), None) or {}
            v_ = ((m_.get("vong") or [{}])[-1]).get("p_dong_y")
            return None if v_ is None else {"uoc": v_, "ci": None, "p": None, "nguon": tep_tom, "so_le": 3}
        if lay == "n1_gop":
            # 11/12/2026 (YC-06 — trọn vòng loạt N-of-1): hiệu B − A gộp = t một mẫu trên trung bình từng người (KTC
            # theo t, df = m − 1; Jiang 2025, PMID 40690192). Chỉ đọc khi tóm tắt là lượt N-of-1.
            if tom.get("loai_dac_thu") != "n_cua_1":
                return None
            g = dt.get("gop") or {}
            return kq(g.get("tb"), g.get("ci_95"), g.get("p"), tep_tom, 2)
        if lay.startswith("nma_so_ref:"):
            # 11/12/2026 (YC-06 — trọn vòng gộp mạng lưới): hiệu ứng NGẪU NHIÊN của một can thiệp so với tham chiếu;
            # thang log ⇒ tỷ số exp(hiệu ứng) và exp(KTC) như bảng G6. Chỉ đọc khi tóm tắt là lượt gộp mạng lưới.
            if tom.get("loai_dac_thu") != "gop_mang_luoi":
                return None
            r = next((x for x in dt.get("ngau_nhien") or [] if x.get("can_thiep") == lay[len("nma_so_ref:"):]
                      and x.get("doi_chung") == dt.get("tham_chieu")), None) or {}
            if r.get("exp"):
                return kq(r["exp"][0], r["exp"][1:], r.get("p"), tep_tom, 2)
            return kq(r.get("te"), r.get("ci_95"), r.get("p"), tep_tom, 2)
        if lay.startswith("bd_nhom:"):
            # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): tỷ lệ nguồn của MỘT nhóm trên bản đồ chứng cứ (%, KTC
            # 95% Wilson, không có p — mô tả). Phần trăm chỉ engine in ở `<gate>_ket_qua.md` (JSON giữ 0–1).
            if tom.get("loai_dac_thu") != "ban_do":
                return None
            g = next((x for x in dt.get("nhom") or [] if str(x.get("ma")) == lay[len("bd_nhom:"):]), None) or {}
            return kq(g.get("ty_le"), g.get("ci_95_wilson"), None, f"{gate}_ket_qua.md", 1, 100.0)
        if lay == "mn_ty_le":
            # 08/12/2026 (trọn vòng thuan_tap_mot_nhanh): thử nghiệm một nhánh — hai giai đoạn: ước lượng không chệch
            # trung vị, KTC 90% và p theo thứ tự giai đoạn (Koyama & Chen 2008); một giai đoạn: tỷ lệ thô, KTC
            # Clopper–Pearson 90%, p nhị thức chính xác. Phần trăm chỉ engine in ở `<gate>_ket_qua.md` (JSON giữ 0–1).
            if tom.get("loai_dac_thu") != "mot_nhanh":
                return None
            hai = dt.get("thiet_ke") == "hai_giai_doan_simon"
            return kq(dt.get("uoc_luong_trung_vi" if hai else "ty_le"), dt.get("ci_chinh"),
                      dt.get("p_thu_tu_giai_doan" if hai else "p_mot_phia"), f"{gate}_ket_qua.md", 1, 100.0)
        if lay == "pls_beta":  # 23/11/2026: hệ số đường dẫn của giả thuyết chính (đường dẫn khai ở bien_the.pls_sem)
            dd = ((self.kb.get("bien_the") or {}).get("pls_sem") or {}).get("duong_dan_chinh")
            x = next((c for c in (((tom.get("pls_sem") or {}).get("danh_gia") or {}).get("cau_truc") or [])
                      if c.get("duong_dan") == dd), None) or {}
            return kq(x.get("he_so"), x.get("ktc"), None, tep_tom, 3)
        if lay in ("delta_c", "nmb"):  # kinh tế: VND, KTC 95% bootstrap
            return kq(dt.get("delta_c" if lay == "delta_c" else "nmb_tai_wtp"),
                      dt.get("ci_95_delta_c" if lay == "delta_c" else "ci_95_nmb"), None, tep_tom, 0)
        if lay == "delta_e":
            return kq(dt.get("delta_e"), dt.get("ci_95_delta_e"), None, tep_tom, 3)
        return None

    def _gia_tri_kinh_te(self) -> Dict[str, Any]:
        """Khoá lời văn của phân tích kinh tế (biến thể khó 16/11/2026) — đọc tóm tắt của phân tích «kinh_te»."""
        g = next((f"G6_{pt['id']}" for pt in (self.kb.get("ho_so_tron_vong") or {}).get("g6") or []
                  if (pt.get("tham_so") or {}).get("loai_dac_thu") == "kinh_te"), None)
        kt = (_doc_json(self.out / f"{g}_analysis_summary.json").get("dac_thu") or {}) if g else {}
        if not kt:
            return {}

        def tien(v: Any) -> str:
            return f"{v:,.0f}".replace(",", ".")

        ceac = next((x["ty_le_chi_phi_hieu_qua"] for x in kt.get("ceac") or [] if x.get("boi_so") == 1.0), None)
        return {"icer": tien(kt["icer"]) if kt.get("icer") is not None else "không xác định (ΔE ≈ 0)",
                "delta_c": tien(kt["delta_c"]), "delta_c_duoi": tien(kt["ci_95_delta_c"][0]),
                "delta_c_tren": tien(kt["ci_95_delta_c"][1]), "delta_e_pt": self._so_vn(100 * kt["delta_e"], 1),
                "nmb": tien(kt["nmb_tai_wtp"]), "nmb_duoi": tien(kt["ci_95_nmb"][0]),
                "nmb_tren": tien(kt["ci_95_nmb"][1]), "wtp": tien(kt["nguong_wtp"]),
                "ceac_wtp": "—" if ceac is None else self._so_vn(100 * ceac, 1),
                "goc_phan_tu": str(kt.get("goc_phan_tu") or "").split(" — ")[0]}

    def _gia_tri_bootstrap(self) -> Dict[str, Any]:
        """Khoá lời văn hiệu chỉnh lạc quan của mô hình dự báo (SAP §9, 22/11/2026) — đọc tóm tắt của phân tích có tham
        số «bootstrap» (engine phan_tich_thiet_ke_dac_thu: Python + R chạy thật, đối chiếu theo sai số Monte Carlo).
        Không có phân tích đó / chưa chạy ⇒ {} (chỗ giữ trong lời văn sẽ KeyError — lộ ngay, không điền rỗng)."""
        g = next((f"G6_{pt['id']}" for pt in (self.kb.get("ho_so_tron_vong") or {}).get("g6") or []
                  if (pt.get("tham_so") or {}).get("bootstrap")), None)
        dt = (_doc_json(self.out / f"{g}_analysis_summary.json").get("dac_thu") or {}) if g else {}
        bt = dt.get("bootstrap") or {}
        if not bt.get("B_hop_le"):
            return {}
        r = bt.get("r") or {}
        dat = bt.get("kiem_cheo_r") == "KHOP" and all(r.get(f"{k}_hieu_chinh") is not None
                                                      for k in ("c", "do_doc", "citl"))
        return {"boot_b": int(bt["B_hop_le"]), "c_hieu_chinh": self._so_vn(bt["c_hieu_chinh"], 3),
                "do_doc_hieu_chinh": self._so_vn(bt["do_doc_hieu_chinh"], 3),
                "citl_hieu_chinh": self._so_vn(bt["citl_hieu_chinh"], 3),
                "boot_doi_chieu_r": (
                    "bản R cùng thuật toán và rms::validate cho cùng kết quả trong sai số Monte Carlo" if dat
                    else "bản R chưa xác nhận kết quả này (hai phần mềm lệch quá sai số Monte Carlo)"
                    if bt.get("kiem_cheo_r") == "LECH"
                    else "phần hiệu chỉnh lạc quan mới tính bằng một phần mềm, chưa tính lại độc lập bằng R")}

    def _nhan_mcid(self, diem: Any, ktc: Any, so_le: int) -> Optional[str]:
        """Nhãn KTC so với ngưỡng MCID ĐÃ KHOÁ ở G3 (vượt hẳn · chồng lấn · dưới ngưỡng) — CÙNG bộ phân loại G6.5 dùng
        để chấm (`dien_giai_ket_qua.phan_loai_mcid`), tính trên số ĐÃ LÀM TRÒN như in ở bảng (đúng số người đọc thấy và
        G6.5 đối chiếu). G3 không khoá MCID có nguồn / thiếu số ⇒ None (chỗ giữ trong lời văn sẽ KeyError — lộ ngay)."""
        import dien_giai_ket_qua as DG  # noqa: PLC0415

        ng = DG.nguong_g3(self.out)
        if not (ng and ng["mcid"]) or not isinstance(diem, (int, float)) or not isinstance(ktc, (list, tuple)) \
                or len(ktc) != 2 or not all(isinstance(x, (int, float)) for x in ktc):
            return None
        in_ra = [float(self._so_vn(x, so_le).replace(",", ".")) for x in (diem, *ktc)]
        nhan = DG.phan_loai_mcid(*in_ra, ng["gia_tri"], ng["loai"] in DG.THANG_TY_SO)
        return DG.NHAN_PHAN_LOAI.get(nhan) if nhan else None

    @staticmethod
    def _so_vn(x: float, le: int) -> str:
        """Số kiểu Việt, làm tròn nửa lên trên chữ số thập phân mà tệp G6 ghi — cùng cách với bản nộp.

        24/12/2026: `f"{0.0115:.3f}"` ra 0,011 (số nhị phân nằm ngay dưới 0,0115) trong khi bản nộp in 0,012, nên cùng
        một hiệu số nguy cơ mà bảng tổng hợp và câu Kết quả lệch nhau."""
        so = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-le), rounding=ROUND_HALF_UP)
        return f"{so:f}".replace(".", ",")

    def _muc_dien_giai(self, dg: Mapping[str, Any], i: int, gt: Mapping[str, Any]) -> str:
        """Mục i của bản diễn giải đã điền số; mục 2 (ý nghĩa lâm sàng) của RCT nối câu cân đối lợi ích–tác hại khi có
        phân tích tổn hại (CONSORT 2025 mục 29) — dùng chung cho G6.5 và phần bàn luận G7, mọi biến thể RCT."""
        mau = str(dg.get(f"muc_{i}", ""))
        if "{nnh}" in mau and str(gt.get("nnh")) == "—":
            # 24/12/2026: engine không tính NNT khi KTC của hiệu số chứa 0; câu «tức cứ khoảng — người» lọt vào bản thảo
            raise ValueError(f"mục {i} của bản diễn giải viết NNT/NNH trong khi G6 không tính (KTC của hiệu số chứa 0, "
                             "hoặc giả thuyết so với biên) — sửa lời văn của hồ sơ giả lập")
        # mẫu viết «p = {…_p}» mà trị số điền vào đã mang dấu («< 0,001»)
        van = re.sub(r"\bp = (?=[<>])", "p ", mau.format(**gt))
        if i == 2 and self.thiet_ke == "rct" and gt.get("cau_ton_hai") and "{cau_ton_hai}" not in mau:
            van = f"{van} {gt['cau_ton_hai']}"
        return van

    def g6_5(self) -> None:
        dg = (self.kb.get("ho_so_tron_vong") or {}).get("dien_giai")
        if not dg:
            self.du_lieu["g6_5"] = {"bo_qua": "hồ sơ chưa có bản diễn giải cho thiết kế này"}
            return
        import dien_giai_ket_qua as DG  # noqa: PLC0415
        import so_sanh_phan_nhom as SPN  # noqa: PLC0415

        hang = []
        gt = self._gia_tri_ket_qua()
        bang_dg = list(dg["bang"])
        if self.thiet_ke == "rct":  # 22/11/2026: tổn hại theo nhóm vào bảng chính — số được G6.5 đối chiếu với tệp G6
            bang_dg += [{"ket_cuc": f"Tác hại: {mo}", "thuoc_do": "Hiệu số nguy cơ thô (can thiệp − chứng)",
                         "lay": "hieu_so_nguy_co", "gate": f"G6_{pid}", "mo_ta": True,
                         "y_nghia": (f"{self._so_vn(g1.get('pct', 0), 1)}% so với {self._so_vn(g0.get('pct', 0), 1)}%"
                                     " — cân nhắc cùng lợi ích")} for pid, mo, g0, g1 in self._ton_hai_g6()]
            # 04/12/2026: tác hại dạng tỷ lệ theo TỪNG điều kiện (RCT bắt chéo) — mỗi điều kiện một dòng
            bang_dg += [{"ket_cuc": f"Tác hại: {ten}", "thuoc_do": "Tỷ lệ người có biến cố (%), KTC 95% Wilson",
                         "lay": f"ty_le:{ty['cot']}", "gate": f"G6_{pid}",
                         "y_nghia": ("Chỉ mô tả, không so sánh giữa hai nhóm" if _la_thi_diem(self.kb) else
                                     "Mô tả theo điều kiện, không kiểm định — cân nhắc cùng lợi ích")}
                        for pid, ten, ty in self._ton_hai_ty_le_g6()]
        khac = DG.do_nhay_khac_ket_luan(self.study, self.out)
        for r in bang_dg:
            u = self._uoc_luong(r["lay"], r["gate"])
            if not u:
                self.du_lieu.setdefault("g6_5_thieu", []).append(f"{r['gate']}:{r['lay']}")
                continue
            # 24/12/2026: lời mẫu viết sẵn trước khi có số («ước lượng ổn định») sai khi độ nhạy đổi kết luận ⇒ nghiên
            # cứu viên giả lập đọc số thật rồi mới viết; ước lượng thô thì lời mẫu nói về nhiễu, giữ nguyên
            x = next((x for x in khac if f"G6_{x['id']}" == r["gate"]
                      and abs(x["do_nhay"]["uoc_luong"] - u["uoc"]) < 0.5 * 10 ** -u["so_le"]), None)
            if x and "thô" not in r["thuoc_do"] and "không hiệu chỉnh" not in r["ket_cuc"]:
                doi = "nay chứa" if SPN._phia(x["do_nhay"]) == 0 else "không còn chứa"
                r = {**r, "y_nghia": f"Khoảng tin cậy {doi} giá trị không khác biệt, khác với phân tích chính: kết quả "
                                     "chính chưa vững ở điểm này"}
            p = None if r.get("mo_ta") else u["p"]  # SAP §15: tổn hại chỉ mô tả, hiệu số kèm KTC
            p_txt = "—" if p is None else ("< 0,001" if p < 0.001 else self._so_vn(p, 3))
            # 16/12/2026 (báo cáo ca): thước đo mô tả không có KTC ⇒ ô «—» (bản diễn giải chỉ nhận «—» ở biến thể
            # báo cáo ca — `dien_giai_ket_qua._kiem_bang_chinh`)
            ktc = ("—" if not u.get("ci") else
                   f"{self._so_vn(u['ci'][0], u['so_le'])}–{self._so_vn(u['ci'][1], u['so_le'])}")
            hang.append(f"| {r['ket_cuc'].format(**gt)} | {r['thuoc_do']} | {self._so_vn(u['uoc'], u['so_le'])} | "
                        f"{ktc} | {p_txt} | "
                        f"{r['y_nghia'].format(**gt)} | `{u['nguon']}` |")
        bang = ("| " + " | ".join(DG.COT_BANG_CHINH) + " |\n|" + "---|" * len(DG.COT_BANG_CHINH) + "\n"
                + "\n".join(hang) + "\n")
        van = (f"# Diễn giải kết quả — {self.study}\n\n"
               f"{DG.MUC[0]}\n\n**Bảng 1.** Kết quả kết cục chính, nhóm nhỏ và độ nhạy (ước lượng, KTC 95%, p — "
               f"đúng như tệp kết quả)\n\n{bang}\n"
               + "".join(f"{DG.MUC[i]}\n\n{self._muc_dien_giai(dg, i + 1, gt)}\n\n" for i in range(1, 5))
               + "> Cần bác sĩ kiểm chứng.\n")
        DG.duong_dan(self.study, self.out).write_text(van, encoding="utf-8", newline="\n")
        r = self.chay("G6.5 kiểm bản diễn giải", "dien_giai_ket_qua.py", "kiem", "--study", self.study)
        self.cong["G6_5"] = {"trang_thai": "DAT" if r.get("ma") == 0 else f"CON_LOI (mã {r.get('ma')})",
                             "loi": [d for d in r["dong"] if d.lstrip().startswith(("✗", "-", "•"))][:12]}

    def _gia_tri_ket_qua(self) -> Dict[str, Any]:
        """Số của phân tích chính để điền lời văn (G6.5, G7…) — luôn đọc lại tệp kết quả, không giữ trong bộ nhớ.

        Mỗi thước đo có trong tóm tắt G6 cho bốn khoá «{ten}», «{ten}_duoi», «{ten}_tren», «{ten}_p» (định dạng Việt,
        đúng số lẻ bản diễn giải dùng) — lời văn của hồ sơ từng thiết kế chỉ dùng chỗ giữ của thước đo thiết kế đó có;
        chỗ giữ không có ⇒ KeyError (lộ ngay, không điền rỗng)."""
        tom = _doc_json(self.out / "G6_analysis_summary.json")
        pc = tom.get("primary_outcome") or {}
        dt = tom.get("dac_thu") or {}
        gt: Dict[str, Any] = {"n": tom.get("n_total")}

        def them(ten: str, u: Optional[Dict[str, Any]]) -> None:
            if not u:
                return
            le = u["so_le"]
            if not u["ci"]:  # 24/12/2026: tần suất chủ đề — lời văn không có chỗ giữ KTC
                gt[ten] = self._so_vn(u["uoc"], le)
                return
            gt.update({ten: self._so_vn(u["uoc"], le), f"{ten}_duoi": self._so_vn(u["ci"][0], le),
                       f"{ten}_tren": self._so_vn(u["ci"][1], le),
                       f"{ten}_p": "—" if u["p"] is None else ("< 0,001" if u["p"] < 0.001
                                                                else self._so_vn(u["p"], 3))})
            # 06/12/2026 (M5): hiệu hai phép đo thường âm ⇒ dấu trừ «−» như bản thảo; 10/12/2026 (YC-06): cận dưới
            # KTC của ước lượng nhân quả ngẫu nhiên Mendel (MR-Egger rộng) cũng có thể âm
            if ten.startswith(("dt_", "mr_")):
                for k_ in (ten, f"{ten}_duoi", f"{ten}_tren"):
                    gt[k_] = gt[k_].replace("-", "−")

        for ten in self.THUOC_DO:
            them(ten, self._uoc_luong(ten, "G6"))
        # 05/12/2026 (trước–sau): thước đo trước–sau không có ở phân tích chính vì khác kiểu kết cục (kết cục chính nhị
        # phân ⇒ không có hiệu trung bình) ⇒ lấy từ phân tích vai «phu» cùng loại của hồ sơ, dẫn đúng tệp của nó
        # 06/12/2026 (bán thực nghiệm): kết cục phụ LIÊN TỤC so hai nhóm bằng hồi quy tuyến tính (phân tích chính nhị
        # phân không có hiệu trung bình hiệu chỉnh) ⇒ «md_hieu_chinh» lấy từ phân tích vai «phu» không đặc thù
        for pt in (self.kb.get("ho_so_tron_vong") or {}).get("g6") or []:
            if pt.get("vai") != "phu":
                continue
            loai = (pt.get("tham_so") or {}).get("loai_dac_thu")
            for ten in (("ts_hieu_ty_le", "ts_hieu_tb") if loai == "truoc_sau"
                        else ("md_hieu_chinh",) if not loai else ()):
                if ten not in gt:
                    them(ten, self._uoc_luong(ten, f"G6_{pt['id']}"))
        # Khoá cũ của thuần tập (hồ sơ 15/11/2026) — giữ nguyên nghĩa
        chinh = self._uoc_luong("pr_hieu_chinh", "G6") or {}
        rd = self._uoc_luong("hieu_so_nguy_co", "G6") or {}
        ci = chinh.get("ci") or [0, 0]
        gt.update({"rr": self._so_vn(chinh.get("uoc", 0), 2), "rr_duoi": self._so_vn(ci[0], 2),
                   "rr_tren": self._so_vn(ci[1], 2), "rd_phan_tram": self._so_vn(100 * rd.get("uoc", 0), 1),
                   "pct1": self._so_vn((pc.get("group_1") or {}).get("pct", 0), 1),
                   "pct0": self._so_vn((pc.get("group_0") or {}).get("pct", 0), 1),
                   **{f"dem{i}": f"{(pc.get(f'group_{i}') or {}).get('events', '—')}/"
                                 f"{(pc.get(f'group_{i}') or {}).get('n', '—')}" for i in (0, 1)},
                   # 05/12/2026 (Đ6): NNT/NNH là số ENGINE ghi (⌈1/|hiệu số|⌉, Altman 1998) — không tự tính lại ở
                   # lời văn; engine không tính (KTC chứa 0, biến thể G1, giả thuyết so với biên) ⇒ «—»
                   "nnh": pc["nnt"] if pc.get("nnt") is not None else "—",
                   "bien_co": (tom.get("poisson_pr") or {}).get("n_bien_co"),
                   "p": "< 0,001" if (chinh.get("p") or 1) < 0.001 else self._so_vn(chinh.get("p") or 0, 3)})
        # Số đếm/thống kê phụ của phân tích đặc thù (đọc thẳng khoá engine ghi)
        bang = dt.get("bang_2x2") or {}
        gt.update({f"so_{k}": v for k, v in bang.items() if k != "nguong"})
        if {"tp", "fn"} <= set(bang):
            gt["so_benh"] = bang["tp"] + bang["fn"]
        # 24/12/2026: lời nhận xét AUC và phép độ nhạy đi theo số liệu — câu viết sẵn «khả năng phân biệt thấp», «kết
        # quả không đổi khi loại» sai nghĩa khi KTC chứa 0,5 hoặc khi không thử nghiệm nào bị loại
        auc = self._uoc_luong("auc", "G6") or {}
        if auc.get("ci"):
            ngau_nhien = auc["ci"][0] <= 0.5 <= auc["ci"][1]
            muc = "thấp" if auc["uoc"] < 0.7 else ("vừa" if auc["uoc"] < 0.8 else "tốt")
            gt["auc_nhan_xet"] = ("Khoảng tin cậy chứa mức đoán ngẫu nhiên (0,5)" if ngau_nhien
                                  else f"Khả năng phân biệt {muc}")
            gt["auc_so_ngau_nhien"] = (
                "Khoảng tin cậy của AUC chứa 0,5 nên chưa loại trừ được khả năng FIB-4 không phân biệt tốt hơn đoán "
                "ngẫu nhiên trong mẫu này." if ngau_nhien else
                f"Khoảng tin cậy của AUC nằm trên 0,5, khả năng phân biệt ở mức {muc}.")
        # bài n-của-1 từng viết sẵn «căn cứ chọn giờ uống cho chính người đó» trong khi 31/33 người có KTC chứa 0
        pl = dt.get("phan_loai") if tom.get("loai_dac_thu") == "n_cua_1" else None
        if isinstance(pl, dict):
            ro, tong = pl.get("duoi_0", 0) + pl.get("tren_0", 0), sum(pl.values())
            gt["n1_cau_ca_nhan"] = (
                f"{ro} trong {tong} người có KTC của hiệu riêng không chứa 0"
                + (", nên với phần lớn người tham gia, số liệu của riêng họ chưa đủ để chọn giờ uống." if 2 * ro < tong
                   else "; ở những người này, kết quả riêng giúp cân nhắc giờ uống cho chính họ."))
        # mức giảm và lời so hai mô hình gộp cũng theo số: RR 0,75 từng bị kể là «giảm một phần ba», I² 5,5% bị kể là
        # «không có không đồng nhất»
        gop = self._uoc_luong("rr_gop", "G6")
        if gop:
            gt["rr_gop_muc"] = _phan_so_gan(1 - gop["uoc"])
            cd = self._uoc_luong("rr_gop_co_dinh", "G6") or gop
            hai = [[round(x, 2) for x in (u["uoc"], *u["ci"])] for u in (gop, cd)]
            gt["co_dinh_nhan_xet"] = (
                "Trùng mô hình ngẫu nhiên do không thấy không đồng nhất" if hai[0] == hai[1] and not dt.get("i2_pct")
                else "Ước lượng gần trùng mô hình ngẫu nhiên, khoảng tin cậy khác nhau"
                if abs(hai[0][0] - hai[1][0]) <= 0.02 else "Cùng chiều với mô hình ngẫu nhiên")
        rob = _doc_json(self.out / "G6_DN_rob_thap_analysis_summary.json")
        if rob:
            gt["rob_thap_nhan_xet"] = (
                "Không có thử nghiệm nguy cơ sai lệch cao để loại nên không thêm thông tin"
                if rob.get("n_total") == tom.get("n_total") else "Cùng chiều với phân tích chính")
        if "nguong" in bang:
            gt["nguong"] = self._so_vn(bang["nguong"], 2)
        for k in ("lr_duong", "lr_am", "brier", "i2_pct", "tau2"):
            if isinstance(dt.get(k), (int, float)):
                gt[k] = self._so_vn(dt[k], 3 if k in ("brier", "tau2") else (1 if k == "i2_pct" else 2))
        for k in ("k", "epv", "n_ban_go_bang", "so_chu_de"):
            if dt.get(k) is not None:  # số lẻ (EPV 45,5) viết dấu phẩy thập phân như mọi số khác của lời văn
                v = dt[k]
                # 23/11/2026 (chốt «điền sai kiểu» Q4): số thực nguyên («41.0») in dạng số nguyên «41»
                gt[k] = (self._so_vn(v, 1) if isinstance(v, float) and not v.is_integer()
                         else int(v) if isinstance(v, float) else v)
        # 10/12/2026 (YC-06 tổng quan ô): độ chồng lấn thử nghiệm gốc giữa các tổng quan (CCA, Pieper 2014) — đọc
        # thẳng khoá engine ghi ở phân tích gộp có ma trận trích dẫn; không có ma trận ⇒ không có khoá (lời văn tổng
        # quan ô dùng chỗ giữ này sẽ KeyError — lộ ngay, không điền rỗng)
        cl = dt.get("chong_lan") or {}
        if isinstance(cl.get("cca_pct"), (int, float)):
            gt.update({"cca_pct": self._so_vn(float(cl["cca_pct"]), 1), "cca_muc": cl.get("muc"),
                       "so_tong_quan": cl.get("so_tong_quan"), "so_tn_goc": cl.get("so_nghien_cuu_goc"),
                       "so_luot_dua_vao": cl.get("tong_luot_dua_vao")})
        # 11/12/2026 (YC-06 tổng quan phạm vi): số của bản đồ chứng cứ — đọc thẳng khoá `mo_hinh_ban_do` ghi; không có
        # bản đồ ⇒ không có khoá (lời văn tổng quan phạm vi dùng chỗ giữ này sẽ KeyError — lộ ngay)
        if isinstance(dt.get("n_nguon"), int) and isinstance(dt.get("nhom"), list):
            ln, dh = dt.get("nhom_nhieu_nhat") or {}, dt.get("nhom_dong_hang") or []
            gt.update({"so_nguon": dt["n_nguon"], "so_nhom": dt.get("so_nhom"),
                       "nhom_nhieu_nhat": "» và «".join(map(str, dh)) or ln.get("nhan"),
                       "nhom_nhieu_nhat_moi": "mỗi nhóm " if dh else "",
                       "nhom_nhieu_nhat_n": ln.get("n"),
                       "nhom_nhieu_nhat_pct": self._so_vn(float(ln.get("pct", 0)), 1)})
            for i, g in enumerate(dt["nhom"], 1):
                gt.update({f"bd_{i}_nhan": g.get("nhan"), f"bd_{i}_n": g.get("n"),
                           f"bd_{i}_pct": self._so_vn(100 * float(g["ty_le"]), 1),
                           f"bd_{i}_duoi": self._so_vn(100 * float(g["ci_95_wilson"][0]), 1),
                           f"bd_{i}_tren": self._so_vn(100 * float(g["ci_95_wilson"][1]), 1)})
            bc = dt.get("bang_cheo") or {}
            if bc:
                gt.update({"so_o_trong": bc.get("so_o_trong"), "so_o": bc.get("so_o"),
                           "o_trong_ds": "; ".join(f"{o.get('nhan_hang')} × {o.get('nhan_cot')}"
                                                   for o in bc.get("o_trong") or [])})
        # 11/12/2026 (YC-06 gộp mạng lưới): số của mạng lưới — đọc thẳng khoá `mo_hinh_gop_mang_luoi` ghi; mỗi can thiệp
        # một bộ «nma_<mã>» (mã = tên viết thường bỏ ký tự không phải chữ/số: «SGLT2i» → «sglt2i»); không có mạng lưới
        # ⇒ không có khoá (lời văn dùng chỗ giữ này sẽ KeyError — lộ ngay)
        if tom.get("loai_dac_thu") == "gop_mang_luoi" and isinstance(dt.get("ngau_nhien"), list):
            kd, kn = dt.get("khong_dong_nhat") or {}, dt.get("khong_nhat_quan") or {}
            tach = kn.get("tach_nut") or []
            gt.update({"so_tn": dt.get("n_nghien_cuu"), "so_can_thiep": dt.get("n_can_thiep"),
                       "so_thiet_ke": dt.get("n_thiet_ke"), "tham_chieu": dt.get("tham_chieu"),
                       "tau2": self._so_vn(float(kd.get("tau2") or 0), 4),
                       "i2_pct": self._so_vn(100 * float(kd.get("I2") or 0), 1),
                       "q_giua": self._so_vn(float(kn.get("Q_giua") or 0), 2), "df_giua": kn.get("df_giua"),
                       "p_giua": ("< 0,001" if (kn.get("p_giua") or 1) < 0.001
                                  else self._so_vn(float(kn.get("p_giua") or 0), 3)),
                       "so_tach_nut": len(tach),
                       "so_tach_nut_lech": sum(1 for t in tach if (t.get("p") or 1) < 0.05),
                       "xep_hang_ds": " > ".join(dt.get("xep_hang") or [])})
            for t in dt.get("can_thiep") or []:
                ma = re.sub(r"[^0-9a-z]", "", str(t).lower())
                gt[f"nma_{ma}_pscore"] = self._so_vn(float((dt.get("p_score") or {}).get(t, 0)), 2)
                if t != dt.get("tham_chieu"):
                    them(f"nma_{ma}", self._uoc_luong(f"nma_so_ref:{t}", "G6"))
        for i, cd in enumerate(dt.get("chu_de") or [], 1):
            gt[f"chu_de_{i}_ten"] = cd.get("chu_de")
            gt[f"chu_de_{i}_n"] = cd.get("n")
        t = next(iter(tom.get("ty_le") or []), None) or {}
        if t:
            gt.update({"so_su_kien": t.get("so_su_kien"), "n_ty_le": t.get("n")})
        # 15/12/2026 (biến thể pilot_feasibility): thí điểm báo NHIỀU chỉ số khả thi — mỗi cột tỷ lệ của phân tích chính
        # một bộ «tl_<cột>» và của phân tích không phải chính có tham số tỷ lệ «tl_<id>_<cột>» (phần trăm, KTC Wilson),
        # kèm «…_n» (mẫu số) và «…_sk» (số người có sự kiện) — đọc thẳng tệp tóm tắt của đúng phân tích
        nguon_tl = [("G6", "tl_", tom)] + [
            (f"G6_{pt['id']}", f"tl_{pt['id']}_", _doc_json(self.out / f"G6_{pt['id']}_analysis_summary.json"))
            for pt in (self.kb.get("ho_so_tron_vong") or {}).get("g6") or []
            if pt.get("vai") != "chinh" and (pt.get("tham_so") or {}).get("ty_le")]
        for gate_, tien, tm in nguon_tl:
            for x in tm.get("ty_le") or []:
                c = x.get("cot") if isinstance(x, dict) else None
                if not c:
                    continue
                them(f"{tien}{c}", self._uoc_luong(f"ty_le:{c}", gate_))
                if f"{tien}{c}" in gt:
                    gt.update({f"{tien}{c}_n": x.get("n"), f"{tien}{c}_sk": x.get("so_su_kien")})
        # biến thể khó (16/11/2026): không kém hơn · cụm · sống còn · dữ liệu thiếu
        if rd:
            gt.update({"hieu_so_phan_tram": self._so_vn(100 * rd["uoc"], 1),
                       "hieu_so_duoi_pt": self._so_vn(100 * rd["ci"][0], 1),
                       "hieu_so_tren_pt": self._so_vn(100 * rd["ci"][1], 1)})
        g3 = _gp(self._meta(), "G3") if hasattr(self, "_meta") else {}
        bien = g3.get("margin")
        if bien and rd:
            gt["bien_ni"] = self._so_vn(100 * float(bien), 0)
            dat_ni = rd["ci"][0] > -float(bien)
            gt["ni_ket_luan"] = ("cận dưới KTC 95% nằm trên biên — đạt tiêu chí không kém hơn" if dat_ni
                                 else "cận dưới KTC 95% chạm hoặc dưới biên — CHƯA chứng minh được không kém hơn")
            gt["ni_ham_y"] = ("tái khám qua điện thoại có thể thay một phần tái khám trực tiếp cho người tăng huyết áp "
                              "ổn định, khi phân tích theo đề cương cũng đạt tiêu chí không kém hơn" if dat_ni else
                              "chưa đủ căn cứ để thay tái khám trực tiếp bằng tái khám qua điện thoại")
        ic = tom.get("icc_cluster") or {}
        if ic.get("icc") is not None:
            gt.update({"icc": self._so_vn(float(ic["icc"]), 3),
                       "de": self._so_vn(float(ic.get("hieu_ung_thiet_ke") or 1), 2)})
        sv = tom.get("survival") or {}
        if sv:
            # 24/12/2026: phân tích chính sau gán đa trị là cả mẫu ⇒ số biến cố của cả mẫu, không phải của ca đủ dữ liệu
            import run_g7_auto as G7  # noqa: PLC0415

            gt["bien_co_sc"] = G7.so_bien_co_g6(tom)
            nc = (tom.get("kaplan_meier") or {}).get("nguy_co_tich_luy") or {}
            if nc.get("hieu"):  # nguy cơ tuyệt đối đi cùng HR ở Tóm tắt và Bàn luận (STROBE 16c)
                pt = [self._so_vn(100 * v["nguy_co"], 1) for v in nc["groups"].values()]
                h = [G7.hien_so_g6(f"{x!r}⟦h⟧") for x in (nc["hieu"]["uoc_luong"], *nc["hieu"]["CI_95"])]
                gt.update({"nc_moc": nc["moc"], "nc_0": pt[0], "nc_1": pt[1], "nc_hieu": h[0], "nc_duoi": h[1],
                           "nc_tren": h[2]})
        if tom.get("loai_dac_thu") == "canh_tranh":
            # 06/12/2026: số biến cố quan tâm/cạnh tranh và tỷ lệ mắc tích luỹ ở mốc CUỐI (Aalen–Johansen, %) — khoá
            # engine
            dem = (dt.get("dem") or {}).get("tong") or {}
            gt.update({"ct_bien_co": dem.get("quan_tam"), "ct_canh_tranh": dem.get("canh_tranh")})
            for g in ("0", "1"):
                cuoi = (((dt.get("cif") or {}).get("nhom") or {}).get(g) or [{}])[-1]
                u = (cuoi.get("quan_tam") or {}).get("uoc")
                if u is not None:
                    gt[f"ct_cif{g}_cuoi"] = self._so_vn(100 * u, 1)
                moc = ((dt.get("cif") or {}).get("nhom") or {}).get(g) or []
                gt[f"ct_cif{g}_moc"] = "; ".join(
                    self._so_vn(100 * (x.get("quan_tam") or {}).get("uoc", 0), 1) + "%" for x in moc)
            # 24/12/2026: kết cục phụ «tử vong trước gãy xương» phải có số ở mục Kết cục phụ
            tv = ((dt.get("nguyen_nhan") or {}).get("canh_tranh") or {}).get("nhom") or {}
            if tv.get("hr") is not None and tv.get("hr_ci_95"):
                gt.update({"ct_hr_tv": self._so_vn(tv["hr"], 2), "ct_hr_tv_duoi": self._so_vn(tv["hr_ci_95"][0], 2),
                           "ct_hr_tv_tren": self._so_vn(tv["hr_ci_95"][1], 2)})
        if tom.get("loai_dac_thu") == "sccs":
            # 17/12/2026 (loại 10/23): số ca, ca mang thông tin, cửa sổ, số biến cố và người–ngày theo khoảng — đọc
            # thẳng khoá engine ghi
            dem = dt.get("dem") or {}
            cs = dt.get("cua_so") or {}
            gt.update({"sccs_n": dt.get("n"), "sccs_n_tt": dt.get("n_thong_tin"), "sccs_dau": cs.get("dau"),
                       "sccs_cuoi": cs.get("cuoi"), "sccs_do_dai": cs.get("do_dai"),
                       "sccs_bc_nc": (dem.get("nguy_co") or {}).get("bien_co"),
                       "sccs_bc_dc": (dem.get("doi_chung") or {}).get("bien_co"),
                       "sccs_kt_do_dai": (dt.get("kiem_truoc") or {}).get("do_dai")})
        if tom.get("loai_dac_thu") == "sinh_thai":
            # 17/12/2026 (loại 11/23): số khu vực, Δ, θ, kiểm định quá phân tán, φ quasi-Poisson, SMR toàn bộ và
            # theo tam phân vị — đọc thẳng khoá engine ghi
            tong = dt.get("tong") or {}
            qpt = dt.get("qua_phan_tan") or {}
            tpv = dt.get("tam_phan_vi") or {}
            gt.update({"st_n": dt.get("n"), "st_delta": dt.get("delta"),
                       "st_theta": self._so_vn(float((dt.get("theta") or {}).get("uoc") or 0), 2),
                       "st_lr": self._so_vn(float(qpt.get("lr") or 0), 2),
                       "st_p_lr": self._so_vn(float(qpt.get("p") or 0), 3),
                       "st_phi": self._so_vn(float((dt.get("quasi_poisson") or {}).get("phi") or 0), 2),
                       "st_smr": self._so_vn(float(tong.get("smr") or 0), 2), "st_o": tong.get("o")})
            for g in ("1", "2", "3"):
                gt[f"st_smr_{g}"] = self._so_vn(float((tpv.get(g) or {}).get("smr") or 0), 2)
        if tom.get("loai_dac_thu") == "ca_thuan_tap":
            # 17/12/2026 (loại 8/23): phần mẫu (thuần tập nguồn, tiểu thuần tập, ca trong/ngoài) và tỷ suất biến cố
            # theo nhóm trên 1000 người–tháng — đọc thẳng khoá engine ghi
            # số đếm từ 5 chữ số nhóm nghìn bằng dấu chấm (K11 «14.000», không «14000»); 4 chữ số giữ nguyên
            def _dem(x: Any) -> Any:
                return f"{int(x):,}".replace(",", ".") if isinstance(x, int) and abs(x) >= 10000 else x

            gt.update({"ctt_n_thuan_tap": _dem(dt.get("n_thuan_tap")), "ctt_n_tieu": _dem(dt.get("n_tieu_thuan_tap")),
                       "ctt_n_ca": _dem(dt.get("n_ca")), "ctt_n_ca_trong": _dem(dt.get("n_ca_trong")),
                       "ctt_n_ca_ngoai": _dem(dt.get("n_ca_ngoai"))})
            if isinstance(dt.get("ty_le_chon"), (int, float)):
                gt["ctt_ty_le_chon"] = self._so_vn(100 * float(dt["ty_le_chon"]), 1)
            for g in ("0", "1"):
                u = ((dt.get("ty_suat") or {}).get(g) or {}).get("ty_suat")
                if isinstance(u, (int, float)):
                    gt[f"ctt_ty_suat{g}"] = self._so_vn(float(u), 1)
        if tom.get("loai_dac_thu") == "diem_xu_huong":
            # 06/12/2026 (M3): IPTW — n theo nhóm, tỷ lệ kết cục CÓ TRỌNG SỐ theo nhóm (%), |SMD| lớn nhất sau trọng số,
            # cỡ mẫu hiệu dụng (ESS) theo nhóm, số người ngoài khoảng chồng lấn — đọc thẳng khoá engine ghi
            nn, tb = dt.get("n_nhom") or {}, dt.get("ket_cuc_co_trong_so") or {}
            ess = (dt.get("trong_so") or {}).get("ess") or {}
            gt.update({"dx_n": dt.get("n"), "dx_n0": nn.get("0"), "dx_n1": nn.get("1"),
                       "dx_ngoai_khoang": (dt.get("diem_xu_huong") or {}).get("ngoai_khoang")})
            if isinstance(dt.get("smd_max_sau"), (int, float)):
                gt["dx_smd_max"] = self._so_vn(float(dt["smd_max_sau"]), 3)
            for g in ("0", "1"):
                if isinstance(tb.get(g), (int, float)):
                    gt[f"dx_pct{g}"] = self._so_vn(100 * float(tb[g]), 1)
                if isinstance(ess.get(g), (int, float)):
                    gt[f"dx_ess{g}"] = int(round(float(ess[g])))
        if tom.get("loai_dac_thu") == "nhi_thuc_am":
            # 06/12/2026 (M4): nhị thức âm — n, số biến cố + tổng thời gian theo dõi + tỷ suất thô theo nhóm, θ và p của
            # kiểm định tỷ số hợp lý so với Poisson — đọc thẳng khoá engine ghi (`mo_hinh_nhi_thuc_am.phan_tich`)
            # số đếm/số ngày vào lời văn theo K11 (từ 10.000 nhóm nghìn — `viet_so`): tổng ngày theo dõi cỡ 60.000 ngày
            # từng in «61964» và bản thảo + báo cáo tổng hợp trượt K11 (lượt trọn vòng 5, 06/12/2026)
            import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

            gt["nb_n"] = dt.get("n")
            for g, t_ in ((dt.get("ty_suat_tho") or {}).items()):
                gt[f"nb_bien_co{g}"] = QDSK.viet_so(t_.get("bien_co"))
                if isinstance(t_.get("thoi_gian"), (int, float)):
                    gt[f"nb_ngay{g}"] = QDSK.viet_so(int(round(float(t_["thoi_gian"]))))
                if isinstance(t_.get("ty_suat"), (int, float)):
                    gt[f"nb_ty_suat{g}"] = self._so_vn(float(t_["ty_suat"]), 4)
            th = (dt.get("theta") or {}).get("uoc")
            if isinstance(th, (int, float)):
                gt["nb_theta"] = self._so_vn(float(th), 3)
            plr = (dt.get("qua_phan_tan") or {}).get("p")
            if isinstance(plr, (int, float)):
                gt["nb_lr_p"] = "p < 0,001" if plr < 0.001 else f"p = {self._so_vn(float(plr), 3)}"
            nhan = self._nhan_mcid((dt.get("irr") or {}).get("uoc"), (dt.get("irr") or {}).get("ci_95"), 2)
            if nhan:
                gt["nb_mcid"] = nhan
        if tom.get("loai_dac_thu") == "dong_thuan":
            gt.update(self._gia_tri_dong_thuan(dt))
        if tom.get("loai_dac_thu") == "mot_nhanh":
            gt.update(self._gia_tri_mot_nhanh(dt))
        if tom.get("loai_dac_thu") == "mr":
            gt.update(self._gia_tri_mr(dt))
        if tom.get("loai_dac_thu") == "mo_ta_ca":
            gt.update(self._gia_tri_mo_ta_ca(dt))
        if tom.get("loai_dac_thu") == "delphi":
            gt.update(self._gia_tri_delphi(dt))
        mi = tom.get("multiple_imputation") or {}
        if mi.get("pct_missing_rows") is not None:
            gt["pct_thieu"] = self._so_vn(float(mi["pct_missing_rows"]), 1)
        gt.update(self._gia_tri_kinh_te())
        gt.update(self._gia_tri_bootstrap())
        for ten, muc in (("c_nu", "0"), ("c_nam", "1")):  # 25/12/2026 (TRIPOD+AI 25): hiệu năng theo giới ở Bàn luận
            u = self._uoc_luong(f"c_statistic:gioi={muc}", "G6_NC_gioi")
            if u:
                gt.update({ten: self._so_vn(u["uoc"], u["so_le"]), f"{ten}_duoi": self._so_vn(u["ci"][0], u["so_le"]),
                           f"{ten}_tren": self._so_vn(u["ci"][1], u["so_le"])})
        gt["cau_ton_hai"] = self._cau_ton_hai()
        gt.update(gia_tri_chuyen_tiep(self.kb, self._uoc_luong))
        gt["kc_phu_khong_phan_tich"] = self._kc_phu_khong_phan_tich()
        if pc.get("group_1"):
            gt.update({"n1": pc["group_1"].get("n"), "n0": (pc.get("group_0") or {}).get("n"),
                       "su_kien1": pc["group_1"].get("events"), "su_kien0": (pc.get("group_0") or {}).get("events")})
        return gt

    def _kc_phu_khong_phan_tich(self) -> str:
        """Câu nêu từng kết cục phụ SAP §2 khai không phân tích và lý do (23/12/2026) — chép từ SAP đã khoá để bản thảo
        không nói «báo cáo riêng» cho một kết cục đề tài không hề phân tích."""
        import hop_dong_sap as HD  # noqa: PLC0415

        hd, loi = HD.doc(self.out, self.study)
        ra = [f"{ten}: {ly_do}" for ten, ly_do in
              (HD.ket_cuc_phu_khong_phan_tich(hd) if hd is not None and not loi else ())]
        if not ra:
            return "Mọi kết cục phụ định trước đều đã được phân tích; số liệu nằm trong các bảng của mục này."
        return "Kết cục phụ không phân tích, kèm lý do đã chốt trước khi khoá dữ liệu — " + "; ".join(ra)

    def _gia_tri_dong_thuan(self, dt: Mapping[str, Any]) -> Dict[str, Any]:
        """06/12/2026 (M5): chỗ giữ lời văn của phân tích đồng thuận — n, số và % người có hiệu ngoài giới hạn, chệch tỷ
        lệ (độ dốc + p), xếp loại ICC theo Koo & Li, câu đối chiếu ngưỡng chấp nhận Δ định trước — đọc thẳng khoá
        engine ghi (`mo_hinh_dong_thuan.phan_tich`). Số âm in dấu trừ «−» (U+2212) như bản thảo — kể cả các chỗ giữ
        «dt_*» của thước đo (hiệu hai phép đo thường âm)."""
        gt: Dict[str, Any] = {"dt_n": dt.get("n")}
        ng = dt.get("ngoai_gioi_han") or {}
        if isinstance(ng.get("so"), int):
            gt["dt_ngoai"] = ng["so"]
        if isinstance(ng.get("ty_le"), (int, float)):
            gt["dt_ngoai_pct"] = self._so_vn(100 * float(ng["ty_le"]), 1)
        ct = dt.get("chech_ty_le") or {}
        if isinstance(ct.get("do_doc"), (int, float)):
            gt["dt_ct_doc"] = self._so_vn(float(ct["do_doc"]), 3).replace("-", "−")
        if isinstance(ct.get("p"), (int, float)):
            gt["dt_ct_p"] = "p < 0,001" if ct["p"] < 0.001 else f"p = {self._so_vn(float(ct['p']), 3)}"
        xl = ((dt.get("icc") or {}).get("xep_loai") or {}).get("uoc")
        if xl:
            gt["dt_icc_xep_loai"] = xl
        nl = dt.get("nguong_lam_sang") or {}
        gh = dt.get("gioi_han_dong_thuan") or {}
        gd, gtr = gh.get("duoi") or {}, gh.get("tren") or {}
        if isinstance(nl.get("delta"), (int, float)) and gd.get("ci_95") and gtr.get("ci_95"):
            d = self._so_vn(float(nl["delta"]), 0 if float(nl["delta"]).is_integer() else 1)
            lo, hi = (self._so_vn(float(gd["ci_95"][0]), 2).replace("-", "−"),
                      self._so_vn(float(gtr["ci_95"][1]), 2).replace("-", "−"))
            if nl.get("ktc_trong_nguong"):
                gt["dt_ket_luan"] = (f"cả hai cận ngoài KTC 95% của giới hạn đồng thuận ({lo} và {hi} mmHg) nằm trong "
                                     f"±{d} mmHg — đạt đồng thuận theo ngưỡng định trước")
                gt["dt_ket_luan_ngan"] = "đạt (cận ngoài KTC 95% nằm trong ngưỡng)"
            elif nl.get("gioi_han_trong_nguong"):
                gt["dt_ket_luan"] = (f"hai giới hạn đồng thuận nằm trong ±{d} mmHg nhưng cận ngoài KTC 95% ({lo} và "
                                     f"{hi} mmHg) vượt ngưỡng — chưa đủ chắc để kết luận đồng thuận")
                gt["dt_ket_luan_ngan"] = "chưa đủ chắc (cận ngoài KTC 95% vượt ngưỡng)"
            else:
                gt["dt_ket_luan"] = (f"giới hạn đồng thuận vượt ±{d} mmHg — không đạt đồng thuận theo ngưỡng định "
                                     "trước")
                gt["dt_ket_luan_ngan"] = "không đạt (giới hạn đồng thuận vượt ngưỡng)"
        return gt

    def _gia_tri_mo_ta_ca(self, dt: Mapping[str, Any]) -> Dict[str, Any]:
        """16/12/2026 (loại 3/23): chỗ giữ lời văn của báo cáo ca — số mốc, thời gian theo dõi (ngày) và với chỉ số
        thứ i (1 = chỉ số chính): đầu, cuối, thay đổi tuyệt đối, thay đổi %, nhỏ nhất, lớn nhất — đọc thẳng khoá engine
        ghi (`mo_hinh_mo_ta_ca.phan_tich`), một chữ số lẻ. Số âm in dấu trừ «−» (U+2212) như bản thảo."""
        def so(x: Any, le: int = 1) -> Optional[str]:
            return self._so_vn(float(x), le).replace("-", "−") if isinstance(x, (int, float)) else None

        gt: Dict[str, Any] = {"ca_so_moc": dt.get("so_moc"), "ca_theo_doi": so(dt.get("thoi_gian_theo_doi"), 0)}
        for c in dt.get("chi_so") or []:
            i = c.get("chi_so")
            for k in ("dau", "cuoi", "thay_doi", "thay_doi_pt", "nho_nhat", "lon_nhat"):
                gt[f"ca{i}_{k}"] = so(c.get(k))
        return {k: v for k, v in gt.items() if v is not None}

    def _gia_tri_delphi(self, dt: Mapping[str, Any]) -> Dict[str, Any]:
        """16/12/2026 (loại 4/23): chỗ giữ lời văn của đồng thuận Delphi — số mời, số thành viên, số vòng, ngưỡng (%),
        số phản hồi + % từng vòng (`dp_ph<r>`, `dp_ph<r>_pt`; `dp_ph_cuoi*` cho vòng cuối), số mục theo phân loại cuối,
        số mục đổi trạng thái ở vòng cuối và % chấm 7–9 vòng cuối của từng mục (`dp_m<j>`) — đọc thẳng khoá engine ghi
        (`mo_hinh_delphi.phan_tich`), một chữ số lẻ."""
        def so(x: Any, le: int = 1) -> Optional[str]:
            return self._so_vn(float(x), le) if isinstance(x, (int, float)) else None

        gt: Dict[str, Any] = {"dp_moi": dt.get("n_moi"), "dp_n": dt.get("n_thanh_vien"), "dp_vong": dt.get("so_vong"),
                              "dp_so_muc": dt.get("so_muc"), "dp_dua_vao": dt.get("so_dua_vao"),
                              "dp_loai": dt.get("so_loai"), "dp_chua": dt.get("so_chua_dong_thuan"),
                              "dp_doi": dt.get("so_doi_trang_thai_cuoi"),
                              "dp_nguong": so(100 * dt["nguong"], 0) if isinstance(dt.get("nguong"), (int, float))
                              else None}
        vong = dt.get("vong") or []
        for v in vong:
            gt[f"dp_ph{v.get('vong')}"] = v.get("n_phan_hoi")
            if isinstance(v.get("ty_le_phan_hoi"), (int, float)):
                gt[f"dp_ph{v.get('vong')}_pt"] = so(100 * v["ty_le_phan_hoi"])
        if vong:
            gt["dp_ph_cuoi"] = vong[-1].get("n_phan_hoi")
            if isinstance(vong[-1].get("ty_le_phan_hoi"), (int, float)):
                gt["dp_ph_cuoi_pt"] = so(100 * vong[-1]["ty_le_phan_hoi"])
        for m in dt.get("muc") or []:
            x = ((m.get("vong") or [{}])[-1]).get("p_dong_y")
            if isinstance(x, (int, float)):
                gt[f"dp_m{m.get('muc')}"] = so(100 * x)
        return {k: v for k, v in gt.items() if v is not None}

    def _gia_tri_mr(self, dt: Mapping[str, Any]) -> Dict[str, Any]:
        """10/12/2026 (YC-06): chỗ giữ lời văn của ngẫu nhiên Mendel hai mẫu — số SNP, F (trung bình, thấp nhất, số SNP
        dưới ngưỡng), Q Cochran + p, hệ số chặn MR-Egger (KTC, p), I²GX và ngưỡng của bộ máy — đọc thẳng khoá engine
        ghi (`mo_hinh_mr.phan_tich`). Số âm in dấu trừ «−» (U+2212) như bản thảo."""
        def so(x: Any, le: int) -> Optional[str]:
            return self._so_vn(float(x), le).replace("-", "−") if isinstance(x, (int, float)) else None

        def p_(x: Any) -> Optional[str]:
            if not isinstance(x, (int, float)):
                return None
            return "p < 0,001" if x < 0.001 else f"p = {self._so_vn(float(x), 3)}"

        f, i_, e_ = dt.get("f") or {}, dt.get("ivw") or {}, dt.get("egger") or {}
        ng = dt.get("nguong") or {}
        ci = e_.get("ci_95_chan") or [None, None]
        gt: Dict[str, Any] = {"mr_n_snp": dt.get("n_snp"), "mr_f_tb": so(f.get("tb"), 1),
                              "mr_f_min": so(f.get("min"), 1),
                              "mr_f_duoi": f"{f.get('so_duoi_10')} SNP" if f.get("so_duoi_10") else "không SNP nào",
                              "mr_nguong_f": ng.get("f"), "mr_q": so(i_.get("q"), 1), "mr_p_q": p_(i_.get("p_q")),
                              "mr_chan": so(e_.get("chan"), 4), "mr_chan_duoi": so(ci[0], 4),
                              "mr_chan_tren": so(ci[1], 4), "mr_p_chan": p_(e_.get("p_chan")),
                              # I²GX giữ dạng tỷ số 0–1 như tóm tắt G6 và bản thảo G7 (không đổi sang %)
                              "mr_i2gx": so(e_.get("i2_gx"), 3), "mr_nguong_i2gx": so(ng.get("i2_gx"), 1)}
        return {k: v for k, v in gt.items() if v is not None}

    def _gia_tri_mot_nhanh(self, dt: Mapping[str, Any]) -> Dict[str, Any]:
        """08/12/2026 (việc 3): chỗ giữ lời văn của thử nghiệm một nhánh — số người, số đáp ứng (từng giai đoạn), tham
        số thiết kế đã khoá, tỷ lệ thô, p và câu kết luận THEO QUY TẮC CỦA THIẾT KẾ (x > r ⇒ bác bỏ H0; dừng sau giai
        đoạn 1 ⇒ không bác bỏ) — đọc thẳng khoá engine ghi (`mo_hinh_mot_nhanh.phan_tich`)."""
        tk = dt.get("tham_so_thiet_ke") or {}
        hai = dt.get("thiet_ke") == "hai_giai_doan_simon"
        p_ = dt.get("p_thu_tu_giai_doan" if hai else "p_mot_phia")
        gt: Dict[str, Any] = {"mn_n": dt.get("n"), "mn_x": dt.get("x"), "mn_x1": dt.get("x1"), "mn_n1": tk.get("n1"),
                              "mn_r1": tk.get("r1"), "mn_r": tk.get("r"), "mn_n_ke_hoach": tk.get("n_ke_hoach")}
        if isinstance(dt.get("ty_le"), (int, float)):
            gt["mn_ty_le_tho"] = self._so_vn(100 * float(dt["ty_le"]), 1)
        if isinstance(dt.get("p0"), (int, float)):
            gt["mn_p0"] = self._so_vn(100 * float(dt["p0"]), 0)
        if isinstance(p_, (int, float)):
            gt["mn_p"] = "p < 0,001" if p_ < 0.001 else f"p = {self._so_vn(float(p_), 3)}"
        if dt.get("bac_bo_h0"):
            gt["mn_ket_luan"] = (f"Số đáp ứng {dt.get('x')} vượt ngưỡng r = {tk.get('r')} của thiết kế nên bác bỏ H0: "
                                 f"tỷ lệ đáp ứng vượt ngưỡng không chấp nhận {gt.get('mn_p0', '—')}%"
                                 if hai else "Bác bỏ H0: tỷ lệ đáp ứng vượt ngưỡng không chấp nhận p0")
            gt["mn_ket_luan_ngan"] = "vượt ngưỡng không chấp nhận (bác bỏ H0 theo quy tắc của thiết kế)"
        elif dt.get("dung_giai_doan_1"):
            gt["mn_ket_luan"] = (f"Giai đoạn 1 chỉ có {dt.get('x1')} người đáp ứng (≤ r1 = {tk.get('r1')}) nên thử "
                                 "nghiệm dừng vì không hiệu quả; không bác bỏ H0")
            gt["mn_ket_luan_ngan"] = "dừng sau giai đoạn 1 (không bác bỏ H0)"
        else:
            gt["mn_ket_luan"] = "Không bác bỏ H0: chưa đủ bằng chứng tỷ lệ đáp ứng vượt ngưỡng không chấp nhận"
            gt["mn_ket_luan_ngan"] = "chưa vượt ngưỡng không chấp nhận (không bác bỏ H0)"
        return gt

    def _ton_hai_g6(self) -> List[Tuple[str, str, Dict[str, Any], Dict[str, Any]]]:
        """[(id, mô tả biến cố, nhóm chứng, nhóm can thiệp)] từ tóm tắt G6 của từng phân tích tổn hại đã chạy
        (22/11/2026) — đọc lại tệp, không giữ số trong bộ nhớ; chưa chạy/lỗi ⇒ bỏ. Danh sách phân tích lấy từ đặc tả G6
        (mục SAP §15 theo nhóm, không phải dạng tỷ lệ từng cột) thay cho danh sách tên cứng (05/12/2026)."""
        import chay_sap_g6 as CS6  # noqa: PLC0415

        ra = []
        for pt in _doc_json(self.out / CS6.TEP_DAC_TA).get("phan_tich") or []:
            ts = pt.get("tham_so") if isinstance(pt, dict) else None
            if not isinstance(ts, dict) or str(pt.get("sap_muc") or "").strip() != "§15" or ts.get("ty_le"):
                continue
            pid, mo_ta = str(pt.get("id")), str(pt.get("mo_ta") or "")
            pc = _doc_json(self.out / f"G6_{pid}_analysis_summary.json").get("primary_outcome") or {}
            if pc.get("outcome_type") == "binary" and pc.get("group_0") and pc.get("group_1"):
                ra.append((pid, mo_ta.split(": ", 1)[-1].replace(", theo nhóm", ""), pc["group_0"], pc["group_1"]))
        return ra

    def _ton_hai_ty_le_g6(self) -> List[Tuple[str, str, Dict[str, Any]]]:
        """[(id phân tích, tên biến cố, mục tỷ lệ G6)] cho phân tích tổn hại dạng TỶ LỆ từng cột của đặc tả G6 (SAP §15,
        tham số `ty_le`) — vd RCT bắt chéo: biến cố trong TỪNG điều kiện, mỗi người nhận cả hai (04/12/2026; CONSORT bắt
        chéo 2019). Tên biến cố = khái niệm ở ma trận mục tiêu–biến (bỏ đuôi «(tổn hại)»), không khai ⇒ tên cột. Đọc lại
        tệp, không giữ số trong bộ nhớ; chưa chạy/lỗi ⇒ bỏ mục đó."""
        import chay_sap_g6 as CS6  # noqa: PLC0415

        khai = {d[3]: self._ten_ton_hai(d[1]) for d in (self.kb.get("bien_so") or {}).get("ma_tran") or ()}
        ra, nhom = [], []
        for pt in _doc_json(self.out / CS6.TEP_DAC_TA).get("phan_tich") or []:
            ts = pt.get("tham_so") if isinstance(pt, dict) else None
            if not isinstance(ts, dict) or str(pt.get("sap_muc") or "").strip() != "§15" or not ts.get("ty_le"):
                continue
            for ty in _doc_json(self.out / f"G6_{pt.get('id')}_analysis_summary.json").get("ty_le") or []:
                if isinstance(ty, dict) and not ty.get("error") and ty.get("ty_le") is not None:
                    ra.append((str(pt.get("id")), khai.get(ty.get("cot"), str(ty.get("cot"))), ty))
                    nhom.append(str(pt.get("mo_ta") or "").partition(" — ")[2].strip())
        # 26/12/2026: một biến cố đo ở nhiều phân tích (mỗi nhóm một phân tích) ⇒ tên kèm nhóm; bài thí điểm từng in
        # hai tỷ lệ «người có biến cố bất lợi» liền nhau mà không nói của nhóm nào
        lap = [sum(x[2]["cot"] == ty["cot"] for x in ra) > 1 for _id, _ten, ty in ra]
        return [(pid, f"{ten} ở {g}" if nhieu and g else ten, ty) for (pid, ten, ty), g, nhieu in zip(ra, nhom, lap)]

    def _cau_ton_hai(self) -> str:
        """Câu cân đối lợi ích–tác hại cho phần bàn luận (CONSORT 2025 mục 29) — số chép từ tóm tắt G6 tổn hại; không có
        phân tích tổn hại ⇒ chuỗi rỗng (lời văn không nói tác hại khi không có số). RCT song song: theo nhóm; tác hại
        dạng tỷ lệ theo TỪNG điều kiện (bắt chéo, 04/12/2026): mỗi điều kiện một tỷ lệ kèm KTC 95% Wilson."""
        th = self._ton_hai_g6()
        if th:
            ve = "; ".join(f"tỷ lệ {mo} là {self._so_vn(g1.get('pct', 0), 1)}% ở nhóm can thiệp và "
                           f"{self._so_vn(g0.get('pct', 0), 1)}% ở nhóm chứng" for _id, mo, g0, g1 in th)
        else:
            ve = "; ".join(self._tom_ty_le_ton_hai(ten, ty) for _id, ten, ty in self._ton_hai_ty_le_g6())
        if not ve:
            return ""
        if _la_thi_diem(self.kb):  # thí điểm không ước lượng hiệu quả nên không có lợi ích để cân nhắc cùng
            return f"Về tác hại, {ve}; các tỷ lệ này chỉ được mô tả, không so sánh giữa hai nhóm."
        return (f"Về tác hại, {ve}; lợi ích về hiệu quả cần được cân nhắc cùng các tác hại này khi áp dụng cho người "
                "bệnh.")

    def _tom_ty_le_ton_hai(self, ten: str, ty: Mapping[str, Any]) -> str:
        """«tỷ lệ người có <biến cố> là x% (KTC 95% a–b%)» — cùng số và cách làm tròn với bảng 1b của G6."""
        ci = ty.get("CI_95") if ty.get("CI_95") is not None else ty.get("CI_95_wilson_doc_lap")
        ktc = (f" (KTC 95% {self._so_vn(100 * ci[0], 1)}–{self._so_vn(100 * ci[1], 1)}%)"
               if isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci else "")
        return f"tỷ lệ người có {ten} là {self._so_vn(100 * float(ty['ty_le']), 1)}%{ktc}"

    def _env_mang(self) -> Dict[str, str]:
        """Môi trường cho bước TRA CỨU mạng (kiểm trích dẫn): như phần A — bỏ biến pytest và khoá giả (bước này không
        ký gì; dưới pytest app.config không nạp cấu hình nguồn ⇒ nguồn giả)."""
        return {k: v for k, v in self.env.items()
                if not k.startswith("PYTEST_") and k not in ("EBM_GATE_KEY_PATH", "USE_MOCK_SOURCES")}

    def _tra_a12(self, pmid: Sequence[str]) -> Dict[str, Any]:
        """Tra rút bài + metadata cho tập PMID (bước mạng DUY NHẤT của giả lập).

        17/11/2026 (bác sĩ: «đưa 16 kịch bản vào CI»): CI không có mạng ổn định lẫn khoá NCBI. `GIA_LAP_A12_KHO=<tệp
        .json>` là kho kết quả THEO TỪNG PMID: đủ mọi PMID trong kho ⇒ dựng lại đúng JSON của `check_citations --json`
        và mã thoát theo CÙNG luật «sạch» (`la_van_de`, metadata «resolved») — không gọi mạng. Lượt có mạng thì ghi
        thêm vào kho các PMID có kết luận dứt khoát (bỏ «unknown_*» — lỗi mạng không được thành dữ kiện).
        `GIA_LAP_A12_CHI_KHO=1` ⇒ thiếu PMID trong kho là LỖI nói rõ cách bổ sung, không lặng lẽ gọi mạng."""
        kho = os.environ.get("GIA_LAP_A12_KHO", "").strip()
        d_kho: Dict[str, Dict[str, Any]] = {"retraction": {}, "metadata": {}}
        if kho and Path(kho).is_file():
            try:
                d_kho = json.loads(Path(kho).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                d_kho = {"retraction": {}, "metadata": {}}
        if kho:
            thieu = [x for x in pmid if x not in d_kho.get("retraction", {}) or x not in d_kho.get("metadata", {})]
            if not thieu:
                import check_citation_retraction as CCR  # noqa: PLC0415

                r = {x: d_kho["retraction"][x] for x in pmid}
                m = {x: d_kho["metadata"][x] for x in pmid}
                van_de = any(CCR.la_van_de(r.get(x)) for x in pmid) or any(
                    not isinstance(m.get(x), dict) or m[x].get("status") != "resolved" for x in pmid)
                return {"ma": 1 if van_de else 0, "crash": False, "tu_kho": True,
                        "ra": json.dumps({"retraction": r, "metadata": m}, ensure_ascii=False, indent=2)}
            if os.environ.get("GIA_LAP_A12_CHI_KHO") == "1":
                return {"ma": 9, "crash": False, "ra": (
                    f"Kho A12 ghi sẵn thiếu {len(thieu)} PMID ({', '.join(thieu[:8])}) — chạy giả lập CÓ MẠNG một lần "
                    f"với GIA_LAP_A12_KHO={kho} để bổ sung kho rồi commit tệp kho.")}
        kq = self.chay_lenh(self._lenh("check_citations.py", "--pmids", ",".join(pmid), "--json"),
                            self.repo, self._env_mang(), 900)
        m_json = re.search(r"^\{.*^\}", str(kq.get("ra") or ""), re.S | re.M)
        if kho and m_json:
            try:
                moi = json.loads(m_json.group(0))
            except ValueError:
                moi = {}
            doi = False
            for x in pmid:
                r, mt = (moi.get("retraction") or {}).get(x), (moi.get("metadata") or {}).get(x)
                if (isinstance(r, dict) and isinstance(mt, dict) and not str(r.get("status")).startswith("unknown")
                        and not str(mt.get("status")).startswith("unknown")):
                    d_kho.setdefault("retraction", {})[x] = r
                    d_kho.setdefault("metadata", {})[x] = mt
                    doi = True
            if doi:
                Path(kho).parent.mkdir(parents=True, exist_ok=True)
                Path(kho).write_text(json.dumps({k: dict(sorted(v.items())) for k, v in d_kho.items()},
                                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return kq

    def _a12(self, *tep: Path, them: Sequence[str] = ()) -> None:
        """Người kiểm trích dẫn: mọi PMID trong các tệp (+ `them`: PMID chuẩn đề cương G10 sẽ chèn) ⇒ check_citations
        (rút bài 3 tầng + metadata, ghi receipt) ⇒ A12 chỉ ghi dòng «đã xác minh» khi lệnh trả 0."""
        pmid = sorted({x for t in tep if t.is_file() for x in re.findall(r"PMID[:\s]*(\d{6,9})",
                                                                         t.read_text(encoding="utf-8"))} | set(them))
        if not pmid:
            return
        # Hai bước TÁCH: (1) tra mạng KHÔNG --study ⇒ không ký gì, dùng cấu hình nguồn thật (dưới pytest app.config
        # không nạp cấu hình ⇒ nguồn giả); (2) ghi receipt bằng ĐÚNG hàm của check_citations trong môi trường KHOÁ GIẢ.
        # Bản đầu
        # gọi thẳng `--study` ngoài biến pytest ⇒ receipt của thư mục giả lập bị ký bằng khoá THẬT (sửa 15/11/2026).
        kq = self._tra_a12(pmid)
        ra = str(kq.get("ra") or "")
        dong = [x for x in ra.splitlines() if x.strip() and "| INFO" not in x]
        self.buoc.append({"buoc": "A12 tra rút bài + metadata (mạng, không ký)", "lenh": "check_citations.py",
                          "ma": kq.get("ma"), "crash": bool(kq.get("crash")), "cuoi": dong[-3:]})
        m = re.search(r"^\{.*^\}", ra, re.S | re.M)
        sach = False
        if m and duoi_pytest_khoa_gia():
            tam = self.repo.parent / "a12_ket_qua.json"
            tam.write_text(m.group(0), encoding="utf-8", newline="\n")
            ky = self.repo.parent / "a12_ky_receipt.py"
            ky.write_text(MA_KY_RECEIPT_A12, encoding="utf-8", newline="\n")
            r2 = self.chay_lenh([sys.executable, "-B", str(ky), self.study, str(tam), ",".join(pmid)], self.repo,
                                self.env, 300)
            self.buoc.append({"buoc": "A12 ghi receipt (khoá giả)", "lenh": "a12_ky_receipt.py", "ma": r2.get("ma"),
                              "crash": bool(r2.get("crash")), "cuoi": str(r2.get("ra") or "").splitlines()[-2:]})
            sach = kq.get("ma") == 0 and r2.get("ma") == 0
        van = (f"# A12 — Xác minh trích dẫn — {self.study}\n\n"
               f"PMID đã kiểm ({len(pmid)}): {', '.join(pmid)}\n\n"
               "Lệnh: `python tools/check_citations.py --pmids <danh sách> --study <mã>` (chuỗi rút bài 3 tầng + "
               "metadata "
               "gốc; receipt `A12_RETRACTION_RECEIPT.json`, `A12_METADATA_RECEIPT.json`).\n\n"
               + ("KẾT QUẢ CỔNG A12: ĐÃ XÁC MINH TOÀN BỘ TRÍCH DẪN\n" if sach else
                  f"Còn vấn đề (mã {kq.get('ma')}) — chưa xác minh xong:\n\n"
                  + "\n".join(f"    {d}" for d in dong[-12:])
                  + "\n")
               + "\nCần bác sĩ kiểm chứng.\n")
        (self.out / f"A12_CITATION_VERIFICATION_{self.study}.md").write_text(van, encoding="utf-8", newline="\n")
        rut: List[str] = []
        if m:
            try:
                rut = sorted(k for k, v in (json.loads(m.group(0)).get("retraction") or {}).items()
                             if isinstance(v, dict) and v.get("status") == "retracted")
            except (ValueError, AttributeError):
                rut = []
        self.du_lieu["a12"] = {"pmid": pmid, "sach": sach, "ma": kq.get("ma"), "rut": rut}

    def _quet_a12(self, cong: str) -> None:
        """Người kiểm trích dẫn quét lại TRƯỚC khi ký `cong` (16/11/2026): PMID trong mọi tệp gói cổng đó đòi
        (run_g10_assemble.tep_phu_a12) + đề cương G10 đã lắp mà biên nhận A12 chưa có ⇒ chạy lại A12 trên HỢP, giữ mọi
        PMID đã kiểm (phạm vi chỉ tăng). Quét ở G8/G9 để G10 không phải ghi lại biên nhận nằm trong manifest G9."""
        import danh_muc_trich_dan as DMT  # noqa: PLC0415
        import run_g10_assemble as G10A  # noqa: PLC0415

        tep = [*G10A.tep_phu_a12(self.study, self.out, cong),
               *[t for t in (self.out / f"DE_CUONG_THONG_NHAT_{self.study}.md",) if t.is_file()]]
        van = [t.read_text(encoding="utf-8") for t in tep]
        pmid = {x for v in van for x in G10A._pmids_from_text(v)}
        # 17/11/2026: + nguồn mà đề cương nộp sẽ dẫn (thiết kế G1 A2, bộ biến G3, SAP, đề cương G10, G3 *_source) và DOI
        # tài liệu chuẩn quy về PMID (Piaggio ở bản thảo G7 chỉ có DOI) — cùng phạm vi trục trich_dan_tong_quan; trước
        # đó A12 không kiểm chúng nên bộ sinh đề cương (chỉ nhận PMID đã kiểm) bỏ khỏi TLTK.
        pmid |= set(DMT.pmid_cua_van_ban(*van, *DMT.van_ban_nguon_cong(
            self.out, self.study, _doc_json(self.out / "study_meta.json"))))
        da_kiem = set(_doc_json(self.out / "A12_RETRACTION_RECEIPT.json").get("pmids_checked") or [])
        moi = sorted(pmid - da_kiem)
        if not moi:
            return
        self.du_lieu.setdefault("a12_quet", []).append({"cong": cong, "pmid_moi": moi})
        self._a12(*tep, them=sorted(da_kiem | pmid))

    def _bien_tap_ban_nop(self, a8: Path) -> None:
        """Tác giả chốt bản NỘP: gỡ khung bản nháp bằng công cụ của hệ (`go_khung_ban_thao_g7.py --ap-dung`, thêm
        16/11/2026 — trước đó tác giả phải xoá tay ~40 dòng) rồi tự viết câu khai báo AI trong bản thảo (ICMJE V.A)."""
        if not a8.is_file():
            return
        import g8_quality_gate as G8Q  # noqa: PLC0415

        r = self.chay("G7 gỡ khung bản nháp (công cụ hệ)", "go_khung_ban_thao_g7.py", "--study", self.study,
                      "--ap-dung")
        go = next((int(m.group(1)) for d in r["dong"] for m in [re.search(r"Đã gỡ (\d+) dòng", d)] if m), 0)
        van = a8.read_text(encoding="utf-8")
        ai = ((self.kb.get("ho_so_tron_vong") or {}).get("tac_gia_G7") or {}).get("ai_manuscript_statement")
        if ai and not any(t in van.casefold() for t in ("trí tuệ nhân tạo", "artificial intelligence")):
            van = van.replace("\nCần bác sĩ kiểm chứng.\n", "") .rstrip() + (
                "\n\n**Khai báo sử dụng trí tuệ nhân tạo:** " + ai + "\n\nCần bác sĩ kiểm chứng.\n")
            a8.write_text(van, encoding="utf-8", newline="\n")
        con = G8Q.manuscript_residues(van) + [f"vệt: {v}" for v in G8Q.scan_internal_traces(van)]
        self.du_lieu["g7_bien_tap"] = {"dong_khung_da_go_boi_cong_cu_he": go, "con_lai": [x[:120] for x in con][:20]}

    def _trich_dan_rut_bai(self, a8: Path, rb: Mapping[str, Any]) -> None:
        """Biến thể «trích dẫn đã rút» (16/11/2026): tác giả trích nhầm một bài ĐÃ RÚT ⇒ người kiểm trích dẫn chạy A12
        (chuỗi rút bài 3 tầng) ⇒ phải CHẶN ⇒ tác giả đọc A12, thay bằng nguồn còn hiệu lực ⇒ A12 lần 2 là bước chung
        của G7 (phủ mọi PMID gói sẽ trích)."""
        s = _them_tltk(_chen_cuoi_muc(a8.read_text(encoding="utf-8"), rb["muc"], rb["cau_rut"]), rb["tltk_rut"])
        a8.write_text(s, encoding="utf-8", newline="\n")
        self._a12(a8)
        self.du_lieu["rut_bai"] = {"pmid_rut": rb["pmid_rut"], "pmid_thay": rb["pmid_thay"],
                                   "lan_1": dict(self.du_lieu.get("a12") or {})}
        s = a8.read_text(encoding="utf-8").replace(rb["cau_rut"], rb["cau_thay"]).replace(rb["tltk_rut"],
                                                                                          rb["tltk_thay"])
        a8.write_text(s, encoding="utf-8", newline="\n")
        self.buoc.append({"buoc": f"Tác giả thay trích dẫn đã rút PMID {rb['pmid_rut']} bằng PMID {rb['pmid_thay']} "
                                  "theo A12", "lenh": "(sửa bản thảo)", "ma": 0, "crash": False,
                          "cuoi": [f"còn PMID {rb['pmid_rut']} trong bản thảo: {rb['pmid_rut'] in s}"]})

    def _khai_truoc_ban_thao(self) -> None:
        """Dữ kiện bản thảo cần có mặt TRƯỚC lượt sinh G7 (22/11/2026, K18 — CONSORT 2025 mục 4, 8, 20b, 24b).

        Đề tài thật: tác giả chốt tuyên bố chia sẻ dữ liệu trước khi viết; sự tham gia của người bệnh/công chúng, chăm
        sóc đồng thời, cách làm mù là điều đề cương định từ đầu. Bản cũ ghi `gate_params.G7.data_sharing_statement` SAU
        lượt sinh và để PI khai đặc tả ở G10 (`_khai_dac_ta_g10`) ⇒ bản thảo cuối thiếu 4, 8, 24b dù gói G10 có đủ dữ
        kiện (docs/K18-PHAN-XU-BAN-THAO-20261122.md §3.3). Không đổi vai, không đổi khoá: tác giả G7 ghi khoá khai báo
        bộ sinh đọc (`run_g7_auto.KHOA_TAC_GIA_BAN_THAO`) vào `gate_params.G7` — xác nhận đã đọc bản thảo vẫn ghi SAU
        lượt sinh; PI ghi khoá đặc tả bộ sinh đọc (`run_g7_auto.KHOA_DAC_TA_BAN_THAO`) vào study_meta. Chỉ ghi khi còn
        trống; `_khai_dac_ta_g10` không khai lại khoá đã có."""
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415

        hs = self.kb.get("ho_so_tron_vong") or {}
        tg, dt = self._tac_gia_g7(), hs.get("dac_ta_G10") or {}
        meta = self._meta()
        g7 = meta.setdefault("gate_params", {}).setdefault("G7", {})
        ghi: Dict[str, str] = {}
        for k in G7A.KHOA_TAC_GIA_BAN_THAO:
            if tg.get(k) and not g7.get(k):
                g7[k] = tg[k]
                ghi[f"gate_params.G7.{k}"] = "tác giả G7"
        # 23/12/2026: tác giả khai ĐÚNG chỗ khác kế hoạch khi tập phân tích hẹp hơn quần thể ý định điều trị đã chốt
        lech = G7A.lech_quan_the_itt_g7(self.out, self.study, self.thiet_ke)
        if lech and str(g7.get("protocol_changes_statement") or "").startswith("Không có thay đổi"):
            g7["protocol_changes_statement"] = (
                f"Phân tích chính chạy trên {lech['phan_tich']} trong {lech['phan_bo']} người đã phân bổ vì những "
                "người còn lại thiếu dữ liệu của mô hình, trong khi kế hoạch chốt phân tích mọi người đã phân bổ; kết "
                "cục, mô hình và ngưỡng ý nghĩa giữ như kế hoạch")
        for k in G7A.KHOA_DAC_TA_BAN_THAO:
            if dt.get(k) and not meta.get(k):
                meta[k] = dt[k]
                ghi[k] = "PI (đặc tả đề cương)"
        # 22/11/2026 (PRISMA 2020 mục 22): nhóm tác giả tổng quan xếp mức chắc chắn GRADE cho kết cục chính SAU khi có
        # kết quả G6 — đúng thứ tự của đề tài thật; chỉ khai khi còn trống
        if self.thiet_ke == "sr_ma" and not (g7.get("grade_certainty") and g7.get("grade_rationale")):
            xep = self._xep_grade_tac_gia()
            if xep:
                g7["grade_certainty"], g7["grade_rationale"] = xep
                ghi["gate_params.G7.grade_certainty"] = ghi["gate_params.G7.grade_rationale"] = "nhóm tác giả (GRADE)"
        # 06/12/2026 (COREQ 2007 mục 32): nhóm phân tích định tính nêu chủ đề phụ SAU khi phân tích xong — đúng thứ tự
        # của đề tài thật; chỉ khai khi còn trống
        if not g7.get("minor_themes_diverse_cases"):
            phu = self._chu_de_phu_tac_gia(meta)
            if phu:
                g7["minor_themes_diverse_cases"] = phu
                ghi["gate_params.G7.minor_themes_diverse_cases"] = "nhóm phân tích định tính"
        if not g7.get("theme_descriptions"):  # 24/12/2026 (SRQR 2014 S16): nhóm phân tích diễn giải từng chủ đề
            mt = self._mo_ta_chu_de_tac_gia(meta)
            if mt:
                g7["theme_descriptions"] = mt
                ghi["gate_params.G7.theme_descriptions"] = "nhóm phân tích định tính"
        if not g7.get("saturation_result"):  # 24/12/2026 (COREQ 2007 mục 22)
            bh = self._bao_hoa_tac_gia(meta)
            if bh:
                g7["saturation_result"] = bh
                ghi["gate_params.G7.saturation_result"] = "nhóm phân tích định tính"
        rut = self._rut_lui_theo_gioi() if BTTK.phan_loai_de_tai(meta, self.thiet_ke)[0] else {}
        if rut and not g7.get("withdrawals_by_sex"):  # 26/12/2026 (SAGER 2016 B1.7c)
            g7["withdrawals_by_sex"] = rut
            ghi["gate_params.G7.withdrawals_by_sex"] = "nhóm tác giả (sổ theo dõi)"
        if hs.get("dem_tu_du_lieu_khoa") and isinstance(g7.get("bien_the_bao_cao"), dict):  # 24/12/2026 (TARGET 10, 11)
            g7["bien_the_bao_cao"] = self._dem_theo_doi(hs["dem_tu_du_lieu_khoa"], g7["bien_the_bao_cao"])
        self._ghi_meta(meta)
        self.du_lieu["khai_truoc_ban_thao"] = ghi

    def _rut_lui_theo_gioi(self) -> Dict[str, Dict[str, int]]:
        """Vai tác giả giả lập (26/12/2026, SAGER 2016 B1.7c): số nam, nữ mất theo dõi hoặc ngừng tham gia ở từng nhóm
        của sổ dòng người. Số của sổ đúng bằng số người thiếu kết cục chính trong dữ liệu đã khoá ⇒ đếm theo giới tính
        của chính những người đó; số của sổ là số mô phỏng ⇒ chia theo tỷ lệ nam, nữ của dữ liệu. Sổ không có hộp mất
        theo dõi (sơ đồ một trục) ⇒ đếm người thiếu kết cục chính của từng nhóm, tên nhóm theo từ điển dữ liệu. Đề tài
        không phân nhóm nam, nữ, hoặc sổ ghi không ai rút lui ⇒ {}."""
        import gioi_tinh_sager as GTS  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415
        import so_sanh_phan_nhom as SPN  # noqa: PLC0415

        ds = [x for x in _doc_json(self.out / "G6_DAC_TA_SAP.json").get("phan_tich") or [] if isinstance(x, dict)]
        loc = {GTS.gioi_cua(SPN.ten_muc(x)): (x.get("tham_so") or {}).get("loc")
               for x in ds if x.get("vai") == "nhom_con"}
        tong = GTS.tong_rut_lui((G7A._so_do_luong_goc_g7(self.out, self.study) or {}).get("nhanh") or {})
        tep = next(iter(sorted((self.out / "05_clean_locked").glob("*.csv"))), None)
        if (tong and not any(tong.values())) or not tep or not all(loc.get(g) for g in GTS.HAI):
            return {}
        chinh = next((x.get("tham_so") or {} for x in ds if x.get("vai") == "chinh"), {})
        nhom, kc = chinh.get("group") or chinh.get("nhom"), chinh.get("outcome")
        hang = {g: hang_quan_the(tep, loc[g], self.out, self.study) for g in GTS.HAI}
        ten_ma = {"Can thiệp": "1", "Chứng": "0"} if tong else {
            ten: ma for ma, ten in ((G7A.nhan_bien_g7(self.out, self.study).get(nhom) or {}).get("ma") or {}).items()}
        ra = {}
        for ten in tong or ten_ma:
            ma, n = ten_ma.get(ten), tong.get(ten)
            dem = {g: sum(r.get(nhom, "").removesuffix(".0") == ma and not r.get(kc) for r in hang[g]) for g in GTS.HAI}
            if n not in (None, sum(dem.values())):
                dem["nam"] = round(n * len(hang["nam"]) / max(1, sum(map(len, hang.values()))))
                dem["nữ"] = n - dem["nam"]
            ra[ten] = {"nam": dem["nam"], "nu": dem["nữ"]}
        return ra

    def _dem_theo_doi(self, kh: Mapping[str, Any], loi: Mapping[str, str]) -> Dict[str, str]:
        """Vai tác giả giả lập (24/12/2026, TARGET 2025 mục 10, 11): điền `{THEO_DOI}` và `{THIEU}` trong lời khai
        bằng số đếm từ bộ dữ liệu đã khoá. Chưa có dữ liệu khoá ⇒ bỏ lời khai còn chỗ trống để bản thảo in ô [CẦN]."""
        khoa = str(_doc_json(self.out / "DATA_LOCK_manifest.json").get("locked_dataset_path") or "")
        hang = _doc_csv(self.out / khoa) if khoa and (self.out / khoa).is_file() else []

        def la(x: Any, ma: str) -> bool:
            return str(x or "").removesuffix(".0") == ma

        theo, thieu = [], []
        for ma, ten in kh["ten_nhom"].items():
            nh = [r for r in hang if la(r.get(kh["nhom"]), ma)]
            tg = sorted(float(r[kh["thoi_gian"]]) for r in nh if r.get(kh["thoi_gian"]))
            if not tg:
                continue
            q1, q2, q3 = (f"{q:g}".replace(".", ",") for q in statistics.quantiles(tg, n=4, method="inclusive"))
            bc = sum(la(r.get(kh["bien_co"]), "1") for r in nh)
            du = sum(not la(r.get(kh["bien_co"]), "1") and float(r.get(kh["thoi_gian"]) or 0) >= kh["han"] for r in nh)
            theo.append(f"nhóm {ten} ({len(nh)} người) có trung vị {q2} {kh['don_vi']} (tứ phân vị {q1}–{q3}), "
                        f"{bc} người dừng theo dõi vì {kh['ten_bien_co']}, {du} người {kh['ten_han']} và "
                        f"{len(nh) - bc - du} người không còn lần khám trước thời hạn đó")
            co = [f"{nhan} {n} người" for cot, nhan in kh["bien"].items() if (n := sum(not r.get(cot) for r in nh))]
            thieu.append(f"nhóm {ten}: " + (", ".join(co) if co else f"không người nào trong {len(nh)} người"))
        dien = {"{THEO_DOI}": "; ".join(theo), "{THIEU}": ("Số người thiếu dữ liệu ở các biến vận hành đề cương ("
                                                          + ", ".join(kh["bien"].values()) + "): " + "; ".join(thieu))}
        ra = {}
        for k, v in loi.items():
            if len(theo) < len(kh["ten_nhom"]) and any(o in v for o in dien):
                continue
            for o, chu in dien.items():
                v = v.replace(o, chu)
            ra[k] = v
        return ra

    def _bao_hoa_tac_gia(self, meta: Mapping[str, Any]) -> str:
        """Vai nhóm phân tích định tính giả lập (24/12/2026, COREQ 2007 mục 22): đếm theo thứ tự phỏng vấn cuộc cuối
        cùng còn có chủ đề mới, đối chiếu tiêu chí «ba cuộc liên tiếp không có mã mới» (và số cuộc tối thiểu nếu
        kịch bản định) đã chốt ở G1."""
        import hon_hop as HH  # noqa: PLC0415
        import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415

        if not HH.nguon_dinh_tinh(meta):
            return ""
        if HH.khoi(meta):
            cd = _doc_json(self.out / G7A.TEP_KET_QUA_DINH_TINH_HH).get("chu_de") or []
            theo: Dict[str, List[str]] = {}
            for c in cd:
                for b in c.get("ban_go_bang") or []:
                    theo.setdefault(str(b), []).append(str(c.get("ten")))
        else:
            mf = _doc_json(self.out / "DATA_LOCK_manifest.json")
            khoa = str(mf.get("locked_dataset_path") or "")
            hang = _doc_csv(self.out / khoa) if khoa else []
            theo = {str(r.get("transcript_id")): PTD.tach_chu_de(r.get("chu_de")) for r in hang if r.get("chu_de")}
        da, cuoi = set(), 0
        for i, b in enumerate(sorted(theo), 1):
            if set(theo[b]) - da:
                da, cuoi = da | set(theo[b]), i
        if not cuoi:
            return ""
        khung = HH.khoi(meta) or (meta.get("gate_params") or {}).get("G1") or {}
        toi_thieu = re.search(r"tối thiểu (\d+)", unicodedata.normalize("NFC", str(khung.get("saturation_criterion"))))
        dat = max(cuoi + 3, int(toi_thieu[1]) if toi_thieu else 0)
        if len(theo) < dat:
            return (f"Chưa đạt tiêu chí bão hoà: chủ đề mới cuối cùng xuất hiện ở cuộc phỏng vấn thứ {cuoi} trong "
                    f"{len(theo)} cuộc đã làm")
        return (f"Chủ đề mới cuối cùng xuất hiện ở cuộc phỏng vấn thứ {cuoi}; tiêu chí dừng đạt ở cuộc thứ {dat}; nhóm "
                f"phỏng vấn đủ {len(theo)} cuộc để giữ các tiêu chí đa dạng đã định")

    def _mo_ta_chu_de_tac_gia(self, meta: Mapping[str, Any]) -> Dict[str, str]:
        """Vai nhóm phân tích định tính giả lập (24/12/2026): lời diễn giải của đúng các chủ đề có trong kết quả
        (`MO_TA_CHU_DE`); chủ đề chưa có lời ⇒ bỏ qua để bộ sinh G7 in ô [CẦN] nêu tên."""
        import hon_hop as HH  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415

        if not HH.nguon_dinh_tinh(meta):
            return {}
        kq = G7A._ket_qua_dinh_tinh_hon_hop(self.out) if HH.khoi(meta) else G7A._ket_qua_dinh_tinh_de_tai(self.out)
        return {c: MO_TA_CHU_DE[c] for c, _n in kq.get("chu_de") or [] if c in MO_TA_CHU_DE}

    def _chu_de_phu_tac_gia(self, meta: Mapping[str, Any]) -> str:
        """Vai nhóm phân tích định tính giả lập (06/12/2026, COREQ 2007 mục 32): xếp chủ đề phụ theo quy tắc ĐỊNH
        TRƯỚC — chủ đề có ở dưới 1/5 số bản gỡ băng — từ đúng nguồn bộ sinh G7 đọc (tệp kết quả cấu phần định tính của
        đề tài hỗn hợp, tóm tắt G6 của đề tài định tính). Không có cấu phần định tính hay chưa có chủ đề ⇒ "" (bộ sinh
        G7 in ô)."""
        import hon_hop as HH  # noqa: PLC0415
        import run_g7_auto as G7A  # noqa: PLC0415

        if not HH.nguon_dinh_tinh(meta):
            return ""
        kq = G7A._ket_qua_dinh_tinh_hon_hop(self.out) if HH.khoi(meta) else G7A._ket_qua_dinh_tinh_de_tai(self.out)
        cd, tong = kq.get("chu_de") or [], kq.get("tong_ban")
        if not cd or not isinstance(tong, int) or tong <= 0:
            return ""
        phu = [(c, n) for c, n in cd if n * 5 < tong]
        if not phu:
            return ("Không tách chủ đề phụ: mọi chủ đề đều có ở ít nhất 1/5 số bản gỡ băng (quy tắc định trước của "
                    "nhóm phân tích)")
        return ("Theo quy tắc định trước, chủ đề có ở dưới 1/5 số bản gỡ băng được trình bày như chủ đề phụ: "
                + "; ".join(f"«{c}» ({n}/{tong} bản gỡ băng)" for c, n in phu))

    #: 22/11/2026 — luật nhóm tác giả giả lập dùng khi xếp GRADE cho kết cục chính của tổng quan RCT (bắt đầu ở mức cao,
    #: hạ một bậc cho mỗi lĩnh vực có lo ngại nghiêm trọng): nguy cơ sai lệch — trên một nửa trọng số gộp đến từ thử
    #: nghiệm RoB 2 «có lo ngại»/«cao», hoặc ≥ 25% trọng số từ thử nghiệm «cao»; không nhất quán — I² ≥ 50%; gián
    #: tiếp — không hạ (mọi thử nghiệm đưa vào đạt đủ tiêu chí PICO đã khoá); thiếu chính xác — KTC 95% của RR gộp chứa
    #: 1 hoặc tổng số người dưới cỡ thông tin cần thiết đã chốt ở G3; sai lệch công bố — kiểm định Egger (k ≥ 10)
    #: p < 0,10.
    MUC_GRADE_THU_TU = ("cao", "trung bình", "thấp", "rất thấp")

    def _xep_grade_tac_gia(self) -> Optional[Tuple[str, str]]:
        """(mức, lý do theo năm lĩnh vực) — nhóm tác giả áp luật ở trên lên kết quả G6 đã có (tóm tắt G6, bảng trích
        xuất, cỡ thông tin G3). Chưa có kết quả gộp ⇒ None (không khai, bộ sinh G7 để ô chờ)."""
        dt = (_doc_json(self.out / "G6_analysis_summary.json").get("dac_thu") or {})
        if dt.get("ngau_nhien") and dt.get("khong_nhat_quan"):  # gộp mạng lưới ⇒ CINeMA từng so sánh
            return self._xep_cinema_tac_gia(dt)
        tung, tong = dt.get("tung_nghien_cuu") or [], dt.get("tong") or {}
        ci = dt.get("ci_95") or []
        if not (tung and tong and len(ci) == 2 and dt.get("i2_pct") is not None):
            return None
        rob: Dict[str, str] = {r.get("study", ""): str(r.get("rob2_tong") or "").strip()
                               for r in _doc_csv(self.out / TEP_TRICH_XUAT_SR)}
        w = {str(t.get("nghien_cuu")): float(t.get("trong_so_ngau_nhien_pct") or 0) for t in tung}
        tong_w = sum(w.values()) or 1.0
        lo_ngai = sum(v for k, v in w.items() if rob.get(k) in ("2", "3")) / tong_w
        cao = sum(v for k, v in w.items() if rob.get(k) == "3") / tong_w
        ris = self._cp("G3").get("confirmed_n")
        nguoi = float(tong.get("nguoi") or 0)
        eg = dt.get("egger") or {}
        ha: List[str] = []
        ly: List[str] = []
        if lo_ngai > 0.5 or cao >= 0.25:
            ha.append("nguy cơ sai lệch")
            ly.append("nguy cơ sai lệch: hạ một bậc — trên một nửa trọng số gộp (hoặc từ một phần tư trở lên với mức "
                      "cao) đến từ thử nghiệm RoB 2 có lo ngại hoặc nguy cơ cao")
        else:
            ly.append("nguy cơ sai lệch: không hạ bậc — phần lớn trọng số gộp đến từ thử nghiệm RoB 2 nguy cơ thấp, "
                      "không thử nghiệm nào nguy cơ cao chi phối kết quả")
        if float(dt["i2_pct"]) >= 50:
            ha.append("không nhất quán")
            ly.append("không nhất quán: hạ một bậc — không đồng nhất giữa các thử nghiệm đáng kể (I² từ 50% trở lên)")
        else:
            ly.append("không nhất quán: không hạ bậc — không đồng nhất giữa các thử nghiệm thấp (I² dưới 50%)")
        ly.append("gián tiếp: không hạ bậc — quần thể, can thiệp, so sánh và kết cục của mọi thử nghiệm đưa vào khớp "
                  "câu hỏi nghiên cứu đã khoá")
        chua_1 = float(ci[0]) <= 1.0 <= float(ci[1])
        du_ris = isinstance(ris, (int, float)) and ris > 0 and nguoi >= float(ris)
        if chua_1 or not du_ris:
            ha.append("thiếu chính xác")
            ly.append("thiếu chính xác: hạ một bậc — " + ("khoảng tin cậy 95% của RR gộp chứa 1" if chua_1 else
                                                         "tổng số người chưa đạt cỡ thông tin cần thiết đã chốt"))
        else:
            ly.append("thiếu chính xác: không hạ bậc — khoảng tin cậy 95% của RR gộp không chứa 1 và tổng số người "
                      "vượt cỡ thông tin cần thiết đã chốt")
        if eg.get("da_chay") and eg.get("p") is not None and float(eg["p"]) < 0.10:
            ha.append("sai lệch công bố")
            ly.append("sai lệch công bố: hạ một bậc — kiểm định Egger gợi ý bất đối xứng biểu đồ phễu")
        elif eg.get("da_chay"):
            ly.append("sai lệch công bố: không hạ bậc — kiểm định Egger không gợi ý bất đối xứng biểu đồ phễu")
        else:
            ly.append("sai lệch công bố: không hạ bậc — chưa đủ 10 thử nghiệm để kiểm định Egger; tìm kiếm gồm cả sổ "
                      "đăng ký thử nghiệm")
        muc = self.MUC_GRADE_THU_TU[min(len(ha), 3)]
        return muc, "bằng chứng từ thử nghiệm ngẫu nhiên, khởi điểm ở mức cao; " + "; ".join(ly)

    def _xep_cinema_tac_gia(self, dt: Mapping[str, Any]) -> Optional[Tuple[str, str]]:
        """Vai nhóm tác giả gộp mạng lưới (11/12/2026, YC-06): chấm độ tin cậy CINeMA (Nikolakopoulou 2020, PMID
        32243458) cho TỪNG so sánh với can thiệp tham chiếu theo luật ĐỊNH TRƯỚC trên kết quả G6 đã có — sai lệch trong
        nghiên cứu (từ một phần tư số thử nghiệm TRỰC TIẾP của so sánh đó có RoB 2 nguy cơ cao ⇒ hạ một bậc; so sánh
        không có thử nghiệm trực tiếp thì xét cả mạng lưới), sai lệch báo cáo (dưới 10 thử nghiệm
        mỗi so sánh: không kiểm được bằng phễu, không hạ — tìm cả sổ đăng ký), gián tiếp (PICO khớp: không hạ), không
        chính xác (KTC 95% của HR chứa 1 ⇒ hạ một bậc), không đồng nhất (I² từ 50% ⇒ hạ một bậc), không nhất quán (p
        giữa thiết kế < 0,05 hoặc tách nút của chính so sánh đó p < 0,05 ⇒ hạ một bậc). Mức của SO SÁNH CHÍNH (can thiệp
        có nhiều thử nghiệm đối đầu trực tiếp với tham chiếu nhất) ghi vào `grade_certainty`; lý do nêu mọi so sánh."""
        ref = str(dt.get("tham_chieu") or "")
        trich = [({str(r.get("can_thiep_1") or "").strip(), str(r.get("can_thiep_2") or "").strip()},
                  str(r.get("rob2_tong") or "").strip()) for r in _doc_csv(self.out / TEP_TRICH_XUAT_SR)]
        rob = [x for _cap, x in trich]
        if not ref or not rob:
            return None
        i2 = float((dt.get("khong_dong_nhat") or {}).get("I2") or 0)
        kn = dt.get("khong_nhat_quan") or {}
        p_giua = kn.get("p_giua")
        tach = {str(t.get("so_sanh")): t.get("p") for t in kn.get("tach_nut") or []}
        canh = dt.get("canh") or {}

        def _so_tt(c: str) -> int:
            return int(next((v for k, v in canh.items() if set(k.split(" vs ")) == {c, ref}), 0))

        dong: List[Tuple[str, str, int]] = []
        for r in dt.get("ngau_nhien") or []:
            if r.get("doi_chung") != ref:
                continue
            c = str(r.get("can_thiep"))
            ha, ly = 0, []
            rob_ss = [x for cap, x in trich if cap == {c, ref}] or rob
            so_cao = sum(x == "3" for x in rob_ss)
            if so_cao / len(rob_ss) >= 0.25:
                ha += 1
                ly.append(f"sai lệch trong nghiên cứu — {so_cao}/{len(rob_ss)} thử nghiệm so trực tiếp có RoB 2 "
                          "nguy cơ cao (hạ một bậc)")
            lo, hi = (r.get("exp") or [None, None, None])[1:3] if r.get("exp") else r.get("ci_95") or [None, None]
            moc = 1.0 if r.get("exp") else 0.0
            if lo is not None and hi is not None and float(lo) <= moc <= float(hi):
                ha += 1
                ly.append("không chính xác — KTC 95% chứa giá trị không hiệu ứng (hạ một bậc)")
            if i2 >= 0.5:
                ha += 1
                ly.append("không đồng nhất — I² từ 50% (hạ một bậc)")
            p_tach = next((v for k, v in tach.items() if set(k.split(" vs ")) == {c, ref}), None)
            if (p_giua is not None and float(p_giua) < 0.05) or (p_tach is not None and float(p_tach) < 0.05):
                ha += 1
                ly.append("không nhất quán (hạ một bậc)")
            muc = self.MUC_GRADE_THU_TU[min(ha, 3)]
            dong.append((c, f"{c} so với {ref}: {muc}" + (f" ({'; '.join(ly)})" if ly else " (không hạ bậc)"),
                         _so_tt(c)))
        if not dong:
            return None
        chinh = max(dong, key=lambda x: x[2])
        muc_chinh = chinh[1].split(": ", 1)[1].split(" (", 1)[0]
        return muc_chinh, ("chấm theo sáu miền CINeMA, khởi điểm cao (thử nghiệm ngẫu nhiên); so sánh chính là "
                           f"{chinh[0]} so với {ref} (nhiều thử nghiệm đối đầu trực tiếp nhất); " +
                           "; ".join(x[1] for x in dong) + "; sai lệch báo cáo và tính gián tiếp không hạ bậc ở mọi "
                           "so sánh — dưới 10 thử nghiệm mỗi so sánh nên không kiểm bằng biểu đồ phễu nhưng tìm kiếm "
                           "gồm cả sổ đăng ký thử nghiệm, và PICO của mọi thử nghiệm khớp câu hỏi đã khoá")

    def _mien_dong_thuan(self) -> bool:
        """Đề tài khai xin miễn phiếu đồng thuận ở G2 (dữ liệu thứ cấp, không tiếp xúc người bệnh)."""
        return _gp(self._meta(), "G2").get("icf_waiver_requested") is True

    def _tac_gia_g7(self) -> Dict[str, Any]:
        """Khai báo của tác giả ở kịch bản. Đề tài miễn phiếu đồng thuận không có «cam kết bảo mật với người tham gia»
        để viện dẫn: lý do không chia sẻ là phạm vi Hội đồng Đạo đức cho dùng hồ sơ (27/12/2026)."""
        tg = dict((self.kb.get("ho_so_tron_vong") or {}).get("tac_gia_G7") or {})
        if self._mien_dong_thuan() and tg.get("data_sharing_statement"):
            tg["data_sharing_statement"] = tg["data_sharing_statement"].replace(*CHIA_SE_HOI_CUU)
        return tg

    def _loi_cam_on_theo_thiet_ke(self) -> List[Tuple[str, str]]:
        """Lời cảm ơn của thiết kế KHÔNG có người bệnh tham gia (25/12/2026: bài gộp mạng lưới, ngẫu nhiên Mendel, sinh
        thái và Delphi từng cảm ơn «người bệnh đã tham gia»); thiết kế khác dùng câu chung. 27/12/2026: đề tài hồi cứu
        được miễn phiếu đồng thuận cũng không có ai «tham gia», bài chỉ dùng hồ sơ có sẵn."""
        ma = str((_gp(self._meta(), "G1").get("bien_the_thiet_ke") or {}).get("ma") or "")
        cau = LOI_CAM_ON_THEO_THIET_KE.get(ma) or LOI_CAM_ON_THEO_THIET_KE.get(self.thiet_ke) or (
            LOI_CAM_ON_HOI_CUU if self._mien_dong_thuan() else "")
        return [(r"ho tro ky thuat", f"{cau}; nghiên cứu không nhận tài trợ bên ngoài")] if cau else []

    def _ban_nop_tac_gia(self, khai: Any, gt: Mapping[str, Any], van: str) -> Any:
        """Phần riêng của bản gửi đi do tác giả viết (`gate_params.G7.ban_nop`): số lấy từ G6, thời gian lấy từ bản
        thảo; khoá «…_en» theo quy ước tiếng Anh (dấu chấm thập phân, tên tháng)."""
        import thu_gui_tap_chi as TG  # noqa: PLC0415

        en = {k: f"{v:,}" if isinstance(v, int) else str(v).translate(str.maketrans(".,", ",."))
              if re.fullmatch(r"[−-]?\d[\d.,]*", str(v)) else v for k, v in gt.items()}
        m = re.search(r"từ ngày (\d+)/(\d+)/(\d{4}) đến ngày (\d+)/(\d+)/(\d{4})", van, re.I)
        moc = [f"{int(m[i])} {TG._THANG_ANH[int(m[i + 1]) - 1]} {m[i + 2]}" for i in (1, 4)] if m else ["", ""]
        en["thoi_gian"] = f"from {moc[0]} to {moc[1]}"

        def dien(v: Any, bang: Mapping[str, Any]) -> Any:
            if isinstance(v, Mapping):
                return {k: dien(x, en if k.endswith("_en") else bang) for k, x in v.items()}
            return [dien(x, bang) for x in v] if isinstance(v, list) else str(v).format(**bang)

        return dien(khai or {}, gt)

    def g7(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        tg = self._tac_gia_g7()
        tap_chi = tg.get("target_journal") or "Tạp chí Y học Việt Nam"
        self._cau_phan_dinh_tinh_hon_hop()  # đề tài hỗn hợp: cấu phần định tính sau khi khoá phân tích định lượng
        self._khai_truoc_ban_thao()
        self.chay("G7 sinh bản thảo", "run_g7_auto.py", "--study", self.study, "--target-journal", tap_chi)
        a8 = self.out / f"G7_A8_MANUSCRIPT_{self.study}.md"
        gt = self._gia_tri_ket_qua()
        dg = hs.get("dien_giai") or {}
        gt.update({f"muc_{i}": self._muc_dien_giai(dg, i, gt) for i in range(2, 6)})
        tl = [(m, v.format(**gt)) for m, v in hs.get("tra_loi_G7", [])]
        ban_nop = self._ban_nop_tac_gia(tg.get("ban_nop"), gt, a8.read_text(encoding="utf-8") if a8.is_file() else "")
        if ban_nop:
            self._vao_meta("G7", {"ban_nop": ban_nop})
        self.hoan_thien_tep("G7", a8, tl + self._loi_cam_on_theo_thiet_ke() + list(TRA_LOI_CHUNG), {})
        self._bien_tap_ban_nop(a8)
        rb = hs.get("rut_bai")
        if rb and a8.is_file():
            self._trich_dan_rut_bai(a8, rb)
        import protocol_checklist_items as PCI  # noqa: PLC0415

        # 16/11/2026: người kiểm trích dẫn phủ MỌI PMID mà gói phát hành sẽ trích TRƯỚC khi G9 khoá — gồm đề cương G10
        # (nguồn cỡ mẫu G3, chuẩn báo cáo, PMID chuẩn đề cương SPIRIT 2025 / PRISMA-P 2015). Kiểm muộn ở G10 thì ghi lại
        # biên nhận A12 làm vỡ manifest G9 đã khoá (RCT: 20332511, 35342691; tổng quan: 25554246). Bản nháp đề cương
        # dựng ở đây chỉ để đọc PMID — G10 dựng lại sau G9.
        self.chay("G7 dựng nháp đề cương G10 (liệt kê PMID gói sẽ trích)", "run_g10_assemble.py", "--study", self.study)
        self._a12(a8, self.out / f"G6_DIEN_GIAI_{self.study}.md", self.out / f"DE_CUONG_THONG_NHAT_{self.study}.md",
                  them=sorted(PCI.pmid_tai_lieu_chuan(self._cp("G1").get("design", {}).get("internal_code")
                                                      or self._cp("G3").get("design_code") or "")))
        # 22/12/2026 (L39): danh mục lấy tên tác giả từ biên nhận metadata A12 ⇒ chạy lại công cụ hệ sau A12
        self.chay("G7 cập nhật danh mục tài liệu tham khảo (sau A12)", "go_khung_ban_thao_g7.py",
                  "--study", self.study, "--ap-dung")
        if rb:
            self.du_lieu.setdefault("rut_bai", {})["lan_2"] = dict(self.du_lieu.get("a12") or {})
        import cong_song as CS  # noqa: PLC0415

        meta = self._meta()
        meta["results_final"] = True  # PI xác nhận số trong bản thảo là số cuối của G6 (đề tài tổng hợp)
        g7_cu = (meta.get("gate_params") or {}).get("G7") or {}
        meta.setdefault("gate_params", {})["G7"] = {
            # 22/11/2026: lời khai GRADE nhóm tác giả xếp trước lượt sinh (không có trong hồ sơ tĩnh) phải còn nguyên
            **{k: g7_cu[k] for k in ("grade_certainty", "grade_rationale", "withdrawals_by_sex") if g7_cu.get(k)},
            **{k: v for k, v in tg.items()}, "target_journal": tap_chi, **({"ban_nop": ban_nop} if ban_nop else {}),
            "title": tg.get("title") or meta.get("title") or meta.get("topic"),
            "manuscript_reviewed_confirmed": True, "reviewed_by_role": "PI", "reviewed_at": GL._bay_gio(),
            "dau_van_tay_chot": CS.dau_van_tay(a8.read_text(encoding="utf-8").replace("\r\n", "\n"))
            if a8.is_file() else None}
        self._ghi_meta(meta)
        self.cong["G7"] = {"trang_thai": self.cham("G7"),
                           "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G7", self.study, self.out, self.repo))}
        self.do_truc("sau_G7")

    # ── G8–G10: bình duyệt độc lập · liêm chính tác giả · khoá gói phát hành
    def _dien_cong(self, g: str, mau_tep: str, tra_loi: Sequence[Tuple[str, str]] = ()) -> None:
        da_hoi: Dict[str, str] = {}
        for tep in sorted(self.out.glob(mau_tep)):
            if "PEER_REVIEW_REPORT" not in tep.name:
                self.hoan_thien_tep(g, tep, list(tra_loi) + list(TRA_LOI_CHUNG), da_hoi)

    def _cap_nhat_bang_bien_g3(self, ly_do: str) -> None:
        """PI cập nhật bảng bộ biến G3 khi bộ biến máy đổi SAU khi bảng đã duyệt (mã thiếu khai lúc nhập liệu, công
        thức phái sinh soạn từ calc ở G6) — 17/11/2026, MT-12 «bộ biến máy đã đổi sau khi soạn bảng». Như nhóm thật:
        PI gỡ xác nhận cũ → agent soạn lại bằng bang_bien_g3 → PI đọc và ghi xác nhận gắn dấu nội dung mới. Bảng do
        người soạn hoặc nguồn không đổi ⇒ không làm gì (công cụ cũng không bao giờ ghi đè bảng người soạn)."""
        import bang_bien_g3 as BB  # noqa: PLC0415

        st = BB.trang_thai(self.out, self.study, self._meta())
        if not st.get("nguon_doi") or st.get("trang_thai") == BB.NGUOI_SOAN:
            return
        meta = self._meta()
        cu = meta.setdefault("gate_params", {}).setdefault("G3", {}).pop(BB.KHOA_DUYET, None)
        self._ghi_meta(meta)
        r = self.chay(f"PI soạn lại bảng bộ biến G3 ({ly_do})", "bang_bien_g3.py", "soan", "--study", self.study,
                      "--ghi")
        st = BB.trang_thai(self.out, self.study, self._meta())
        if r.get("ma") == 0 and st.get("dau_hien_tai") and not st.get("nguon_doi"):
            self._vao_meta("G3", {BB.KHOA_DUYET: {"reviewed_at": GL._bay_gio(), "dau_van_tay": st["dau_hien_tai"]}})
            self.buoc.append({"buoc": f"PI đọc bảng bộ biến G3 soạn lại và ghi dấu {st['dau_hien_tai']}",
                              "lenh": "(PI duyệt bảng G3)", "ma": 0, "crash": False, "cuoi": [ly_do]})
        elif cu is not None:  # công cụ từ chối soạn lại (bảng đã sửa tay…) ⇒ giữ xác nhận cũ, MT-12 còn cảnh báo
            self._vao_meta("G3", {BB.KHOA_DUYET: cu})

    def _vao_meta(self, g: str, gia_tri: Mapping[str, Any]) -> None:
        meta = self._meta()
        meta.setdefault("gate_params", {}).setdefault(g, {}).update(dict(gia_tri))
        self._ghi_meta(meta)

    def _ghi_phan_bien(self, vong: Optional[int] = None) -> None:
        """Người phản biện ĐỘC LẬP (mô phỏng, vai riêng GIA-LAP-PB) viết bản nhận xét theo mẫu binh-duyet.md từ hồ
        sơ. `vong` (biến thể «vòng sửa sau phản biện»): 1 ⇒ «Sửa lớn» + bảng lỗi nghiêm trọng + «cần sửa thêm»; 2 ⇒
        bản vòng sau, đối chiếu từng lỗi vòng 1 đã xử lý; None ⇒ một vòng như mọi kịch bản."""
        hs = self.kb.get("ho_so_tron_vong") or {}
        pb, vs = hs.get("phan_bien_G8"), hs.get("vong_sua_G8") or {}
        if not pb:
            return
        gt = self._gia_tri_ket_qua()
        if vong == 1:
            khuyen, lk1 = "☐ Chấp nhận ☐ Sửa nhỏ ☑ Sửa lớn ☐ Từ chối", "☐ PASS ☐ Lỗi nhỏ ☑ Lỗi nghiêm trọng"
            ly_do = vs["vong_1"]["ly_do"]
            hang = [f"| {i} | {vt} | {lo} | {de} |" for i, (vt, lo, de) in enumerate(vs["vong_1"]["loi"], 1)]
            loi = "| # | Vị trí | Lỗi | Đề xuất sửa |\n|---|--------|-----|-------------|\n" + "\n".join(hang)
            ket_luan = f"cần sửa thêm (xử lý {len(vs['vong_1']['loi'])} lỗi nghiêm trọng rồi gửi lại vòng 2)"
        else:
            khuyen, lk1 = "☐ Chấp nhận ☑ Sửa nhỏ ☐ Sửa lớn ☐ Từ chối", "☐ PASS ☑ Lỗi nhỏ ☐ Lỗi nghiêm trọng"
            ly_do = ((vs["vong_2"]["ly_do"] + " ") if vong == 2 else "") + pb["ly_do"].format(**gt)
            loi = "Không có."
            ket_luan = "sẵn sàng nộp (sau khi xử lý các góp ý nhỏ)"
        doi_chieu = ("\n════════ ĐỐI CHIẾU LỖI VÒNG 1 (người phản biện đọc lại bản sửa) ════════\n"
                     + "\n".join(f"- {d}" for d in vs["vong_2"]["doi_chieu"]) + "\n") if vong == 2 else ""
        nhan_vong = f" — VÒNG {vong}" if vong else ""
        bang_nho = "\n".join(f"| {i} | {vt} | {gy} |" for i, (vt, gy) in enumerate(pb["gop_y_nho"], 1))
        hoi = "\n".join(f"{i}. {c}" for i, c in enumerate(pb["cau_hoi"], 1))
        van = f"""# Bản nhận xét phản biện — {self.study}

════════════════════════════════════════════════════════════════
TÓM TẮT NHẬN XÉT — {pb["ten_bai"]} — {pb["thiet_ke"]} — G8{nhan_vong} / {self.hom_nay.isoformat()}
════════════════════════════════════════════════════════════════

KHUYẾN NGHỊ: {khuyen}
Lý do: {ly_do}

════════ LỖI NGHIÊM TRỌNG (phải sửa trước khi nộp) ════════
{loi}
{doi_chieu}
════════ GÓP Ý NHỎ (nên sửa) ════════
| # | Vị trí | Góp ý |
|---|--------|-------|
{bang_nho}

════════ CÂU HỎI CHO TÁC GIẢ ════════
{hoi}

════════ ĐỐI CHIẾU CHECKLIST {pb["checklist"]} ════════
Tỷ lệ đạt: {pb["checklist_dat"]}
Mục thiếu quan trọng: {pb["checklist_thieu"]}

════════ CỔNG TRÍCH DẪN ════════
Trích dẫn nghi vấn cần xác minh: không có — A12 đã chạy chuỗi rút bài 3 tầng + metadata
Trạng thái tổng thể: ☑ PASS (đã qua kiem-chung-trich-dan) ☐ CẦN XÁC MINH

════════ ĐA LĂNG KÍNH TÓM TẮT ════════
Lăng kính 1 (Phương pháp): {lk1}
Lăng kính 2 (Thống kê): ☑ PASS ☐ Lỗi nhỏ ☐ Lỗi nghiêm trọng
Lăng kính 3 (Liêm chính): ☑ PASS ☐ Lỗi nhỏ ☐ Lỗi nghiêm trọng

════════ KHAI BÁO CỦA NGƯỜI PHẢN BIỆN (bắt buộc — ICMJE Mục V.B + §II.B.1.b) ════════
Xung đột lợi ích với nhóm nghiên cứu: ☑ Không có ☐ Có (ghi rõ):
Có phải đồng tác giả/cấp trên/cấp dưới trực tiếp của tác giả không: ☑ Không ☐ Có
Có dùng AI khi phản biện không: ☐ Không ☑ Có (tên công cụ + mục đích): công cụ hỗ trợ rà soát theo bảng kiểm chuẩn \
báo cáo; người phản biện đọc toàn văn và chịu trách nhiệm nhận xét
Cam kết KHÔNG tải bản thảo lên công cụ AI thiếu bảo đảm bảo mật khi chưa được tạp chí/chủ nhiệm cho phép: ☑ Xác nhận

Kết luận tổng thể: {ket_luan}
════════════════════════════════════════════════════════════════
"""
        (self.out / f"G8_PEER_REVIEW_REPORT_{self.study}.md").write_text(van, encoding="utf-8", newline="\n")

    def _tham_so_g8(self) -> Dict[str, Any]:
        hs = self.kb.get("ho_so_tron_vong") or {}
        po = _gp(self._meta(), "G1").get("primary_outcome") or {}
        return {**(hs.get("tham_so_G8") or {}), "primary_outcome": po.get("name") if isinstance(po, Mapping) else None,
                "reviewer_coi_declared": True, "reviewer_independence_declared": True,
                "reviewer_ai_use_declared": True, "reviewer_confidentiality_declared": True,
                "reviewed_at": GL._bay_gio()}

    def _vong_1_g8(self, vs: Mapping[str, Any], tap_chi: str) -> None:
        """Biến thể «vòng sửa sau phản biện» (16/11/2026): vòng 1 phản biện «Sửa lớn» ⇒ G8 KHÔNG được ký (PI thử ký
        phải bị từ chối) ⇒ tác giả sửa bản thảo ⇒ chấm G7 phải thấy bản thảo đổi sau xác nhận ⇒ PI đọc lại và xác nhận
        bản sửa ⇒ người phản biện viết vòng 2 (bước chung của G8)."""
        hs = self.kb.get("ho_so_tron_vong") or {}
        self._ghi_phan_bien(vong=1)
        self._quet_a12("G8")
        self._vao_meta("G8", self._tham_so_g8())
        self.chay("G8 vòng 1 — sinh hồ sơ trước nộp (A9)", "run_g8_auto.py", "--study", self.study,
                  "--target-journal", tap_chi)
        self._dien_cong("G8", f"G8_*{self.study}*.md", hs.get("tra_loi_G8", []))
        v1: Dict[str, Any] = {"trang_thai": self.cham("G8"),
                              "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G8", self.study, self.out, self.repo))}
        v1["ky_ma"] = self._ky("G8", f"G8_A9_PRESUBMISSION_{self.study}.md", "INDEPENDENT_PEER_REVIEWER",
                               "GIA-LAP-PB").get("ma")
        self.cong["G8_vong_1"] = v1
        a8 = self.out / f"G7_A8_MANUSCRIPT_{self.study}.md"
        s = a8.read_text(encoding="utf-8")
        for muc, doan in vs["sua"]:
            s = _chen_cuoi_muc(s, muc, doan)
        a8.write_text(s, encoding="utf-8", newline="\n")
        self.buoc.append({"buoc": f"Tác giả sửa bản thảo theo {len(vs['sua'])} lỗi nghiêm trọng của phản biện vòng 1",
                          "lenh": "(sửa bản thảo)", "ma": 0, "crash": False, "cuoi": [m for m, _d in vs["sua"]]})
        self.chay("G7 dựng lại Word sau khi sửa theo phản biện", "ban_nop_g7.py", "--study", self.study, "--ghi")
        self.cong["G7_sau_sua_chua_xac_nhan"] = {
            "trang_thai": self.cham("G7"),
            "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G7", self.study, self.out, self.repo))}
        import cong_song as CS  # noqa: PLC0415

        meta = self._meta()  # PI đọc bản sửa và xác nhận lại (dấu vân tay mới của bản thảo)
        meta.setdefault("gate_params", {}).setdefault("G7", {}).update({
            "dau_van_tay_chot": CS.dau_van_tay(s.replace("\r\n", "\n")), "reviewed_at": GL._bay_gio(),
            "manuscript_reviewed_confirmed": True})
        self._ghi_meta(meta)
        self.cong["G7_sau_sua"] = {"trang_thai": self.cham("G7"),
                                   "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G7", self.study, self.out,
                                                                                self.repo))}
        self.du_lieu["vong_sua"] = {"vong_1": v1, "da_sua_du": all(k in s for k in vs["vong_2"]["kiem_co"])}

    def g8(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        tap_chi = (hs.get("tac_gia_G7") or {}).get("target_journal") or "Tạp chí Y học Việt Nam"
        vs = hs.get("vong_sua_G8")
        if vs:
            self._vong_1_g8(vs, tap_chi)
            # giữ vết kiểm toán: bản nhận xét vòng 1 lưu vào thư mục con (tên tệp của cổng là cố định — vòng 2 thay)
            v1 = self.out / f"G8_PEER_REVIEW_REPORT_{self.study}.md"
            if v1.is_file():
                (self.out / "G8_lich_su_phan_bien").mkdir(exist_ok=True)
                shutil.copy2(v1, self.out / "G8_lich_su_phan_bien" / f"VONG_1_{v1.name}")
        self._ghi_phan_bien(vong=2 if vs else None)  # bản nhận xét có TRƯỚC A9 — A9 nhúng băm nó (G8-AUTO-12b)
        self._quet_a12("G8")  # bản nhận xét có thể trích chuẩn báo cáo (vd CONSORT mở rộng) chưa qua A12
        self._vao_meta("G8", self._tham_so_g8())
        self.chay("G8 sinh hồ sơ trước nộp (A9)", "run_g8_auto.py", "--study", self.study, "--target-journal", tap_chi)
        self._dien_cong("G8", f"G8_*{self.study}*.md", hs.get("tra_loi_G8", []))
        self.cong["G8_truoc_ky"] = {"trang_thai": self.cham("G8"),
                                    "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G8", self.study, self.out,
                                                                                 self.repo))}
        self._ky("G8", f"G8_A9_PRESUBMISSION_{self.study}.md", "INDEPENDENT_PEER_REVIEWER", "GIA-LAP-PB")
        self.cong["G8"] = {"trang_thai": self.cham("G8"),
                           "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G8", self.study, self.out, self.repo))}
        if vs:
            self.du_lieu.setdefault("vong_sua", {})["vong_2"] = dict(self.cong["G8"])
        self.do_truc("sau_G8")

    def g9(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        tap_chi = (hs.get("tac_gia_G7") or {}).get("target_journal") or "Tạp chí Y học Việt Nam"
        self.chay("G9 sinh bộ khai báo liêm chính", "run_g9_auto.py", "--study", self.study, "--n-authors", "2",
                  "--target-journal", tap_chi)
        self._khai_g9()
        self._vao_meta("G9", {**(hs.get("tham_so_G9") or {}), "reviewed_by_role": "PI", "reviewed_at": GL._bay_gio()})
        # Quy trình thật: tác giả khai phiếu có cấu trúc rồi sinh lại gói — A10/cover letter lấy CRediT, người truy cập
        # dữ liệu, COI, tài trợ, AI, chia sẻ dữ liệu từ phiếu và từ quyết định đã chốt (run_g9_auto 16/11/2026).
        self.chay("G9 sinh lại gói sau khi tác giả khai phiếu", "run_g9_auto.py", "--study", self.study, "--n-authors",
                  "2", "--target-journal", tap_chi)
        self._dien_cong("G9", f"G9_*{self.study}*.md", list(hs.get("tra_loi_G9", [])) + list(TRA_LOI_G5_G9_CHUNG))
        self._checklist_bao_cao()
        self._quet_a12("G9")  # biên nhận A12 nằm trong manifest G9 ⇒ phủ đủ gói TRƯỚC khi chấm manifest
        # chấm lại SAU khi khai ⇒ manifest SHA-256 của gói ghi vào checkpoint đúng bản đã khai (G9-AUTO-07)
        self.chay("G9 chấm lại sau khai báo (manifest gói)", "g9_quality_gate.py", "--study", self.study)
        self.cong["G9_truoc_ky"] = {"trang_thai": self.cham("G9"),
                                    "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G9", self.study, self.out,
                                                                                 self.repo))}
        self._ky("G9", "G9_checkpoint.json", "PI", "GIA-LAP-PI")
        self.cong["G9"] = {"trang_thai": self.cham("G9"),
                           "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G9", self.study, self.out, self.repo))}
        self.do_truc("sau_G9")

    def _checklist_bao_cao(self) -> Optional[str]:
        """Bảng kiểm nộp kèm do G9 tự dựng từ bản gửi đi (25/12/2026); bản cũ của bộ giả lập tự chép bảng chính của A8
        nên không khâu nào của hệ bị thử, và thiếu mọi chuẩn áp thêm. Không có tệp ⇒ None, cổng G9 báo thiếu."""
        ten = f"REPORTING_CHECKLIST_{self.study}.md"
        return ten if (self.out / ten).is_file() else None

    def _khai_g9(self) -> None:
        """PI và từng tác giả (mã vai, không tên thật) khai `G9_PUBLICATION_READINESS.json` — bằng chứng chữ ký giữ
        ngoài repo nên chỉ ghi mã tham chiếu GIA-LAP-…; đề tài tổng hợp, không tài trợ; thử nghiệm lâm sàng theo MỘT
        nguồn `bien_the_thiet_ke.la_thu_nghiem_lam_sang` (08/12/2026: thử nghiệm một nhánh/can thiệp có nhóm chứng
        không ngẫu nhiên từng khai «không phải thử nghiệm» — cùng lỗi G9-HUMAN-05 đã vá)."""
        p = self.out / "G9_PUBLICATION_READINESS.json"
        d = _doc_json(p)
        if not d:
            return
        tg = self._tac_gia_g7()
        nay, luc = self.hom_nay.isoformat(), GL._bay_gio()
        vai = {"AUTHOR-01": ["Conceptualization", "Investigation", "Writing - original draft"],
               "AUTHOR-02": ["Formal analysis", "Methodology", "Writing - review & editing"]}
        for i, a in enumerate(d.get("authors") or [], 1):
            a.update({"icmje_criteria": {k: True for k in ("substantial_contribution", "drafting_or_critical_revision",
                                                            "final_approval", "accountability")},
                      "credit_roles": vai.get(a.get("author_ref"), ["Writing - review & editing"]),
                      "coi_form_completed": True, "coi_evidence_ref": f"GIA-LAP-COI-{i:02d}",
                      "data_access_confirmed": True, "attested_at": nay,
                      "attestation_evidence_ref": f"GIA-LAP-ICMJE-{i:02d}"})
        d["authorship"] = {"order_confirmed": True, "credit_mapping_confirmed": True,
                           "acknowledgements_permission_confirmed": True, "guarantor_author_ref": "AUTHOR-01",
                           "dispute_absent_or_resolved": True}
        d["coi_funding"] = {"all_author_forms_complete": True,
                            "collective_coi_statement": tg.get("coi_declared") or "Không có xung đột lợi ích",
                            "funding_statement": tg.get("funding_declared") or "Không có tài trợ bên ngoài",
                            "sponsor_role_statement": ("Không có nhà tài trợ; không bên nào tác động thiết kế, "
                                                       "phân tích hay quyết định công bố"),
                            "sponsor_no_publication_restriction_confirmed": True}
        d["ai_disclosure"] = {"ai_used": True, "tools": ["Bộ giả lập trọn vòng của hệ EBM"],
                              "purposes": ["tìm kiếm y văn; viết và chạy mã phân tích số liệu; soạn nháp và "
                                           "kiểm dây chuyền; tác giả đọc lại, đối chiếu số liệu"],
                              "human_verification_confirmed": True, "sensitive_or_confidential_data_uploaded": False,
                              "ai_not_author_confirmed": True, "manuscript_statement_final": True,
                              "cover_letter_statement_final": True, "confirmed_at": nay}
        import bien_the_thiet_ke as BT  # noqa: PLC0415

        thu_nghiem = (self.kb.get("design_code") == "rct" or "rct" in str(self.ma)
                      or BT.la_thu_nghiem_lam_sang(self._meta())[0])
        d["data_availability"] = {**(d.get("data_availability") or {}), "decision": "NOT_SHARED_WITH_JUSTIFICATION",
                                  "statement_final": True, "clinical_trial": thu_nghiem,
                                  "registry_statement_consistent": True if thu_nghiem else None,
                                  # 22/11/2026 (chiều): phiếu G9 chép ĐÚNG tuyên bố tác giả đã khai ở G7 (bản cũ
                                  # là câu riêng «kịch bản phân tích kèm gói phát hành» — hai lời khai lệch nhau)
                                  "access_criteria": tg.get("data_sharing_statement") or (
                                      "Dữ liệu cá thể không chia sẻ công khai theo cam kết bảo mật với người tham "
                                      "gia")}
        d["data_access_governance"] = {**(d.get("data_access_governance") or {}),
                                       "all_authors_can_review_supporting_data": True,
                                       "primary_data_access_author_ref": "AUTHOR-01",
                                       "primary_data_access_confirmed": True, "analysis_participation_confirmed": True,
                                       "academic_nonacademic_collaboration": False, "sponsored_research": False,
                                       "confirmed_at": nay}
        d["publication_integrity"] = {"original_work_confirmed": True, "duplicate_submission_absent": True,
                                      "overlap_disclosed": True, "preprint_status_declared": True,
                                      "plagiarism_review_completed": True, "plagiarism_report_ref": "GIA-LAP-SIM-01",
                                      "journal_or_institution_criterion": "trùng lặp < 15% (tiêu chí đơn vị)",
                                      "human_similarity_review_confirmed": True, "image_integrity_reviewed": True,
                                      "results_match_locked_analysis": True, "analysis_deviations_disclosed": True}
        d["venue_due_diligence"] = {**(d.get("venue_due_diligence") or {}),
                                    "official_journal_url": DIA_CHI_TAP_CHI.get(
                                        str(tg.get("target_journal")), "https://tapchiyhocvietnam.vn"),
                                    **{k: True for k in ("scope_fit_confirmed", "peer_review_process_checked",
                                                         "fees_checked", "archiving_checked",
                                                         "correction_retraction_policy_checked",
                                                         "indexing_verified_from_primary_source")},
                                    "checked_at": nay}
        d["ethics_and_privacy"] = {k: True for k in ("ethics_statement_final", "consent_or_waiver_statement_final",
                                                     "registration_statement_final",
                                                     "no_identifiable_participant_content_confirmed")}
        d["institutional_confirmation"] = {**(d.get("institutional_confirmation") or {}),
                                           "department_head_required": False, "internal_review_required": False,
                                           "sponsor_review_required": False}
        d["final_package"] = {**(d.get("final_package") or {}), "reporting_checklist_path": self._checklist_bao_cao(),
                              "manuscript_version": "1.0", "package_version": "1.0", "finalized_at": luc,
                              "prepared_for_pi_review": True}
        _ghi_json(p, d)

    def _khai_dac_ta_g10(self) -> None:
        """PI khai các thành phần đề cương MỚI (sai lệch, tiến độ–nhân lực–kinh phí, tổng quan, pilot…). Điều ĐÃ CHỐT ở
        SAP/G2/G5/G7/ma trận nay HỆ tự lấp (`quyet_dinh_da_chot`, 16/11/2026) — bộ giả lập ghi khoá hệ đã lấp vào
        `du_lieu.g10_he_tu_lap` để đo, không khai lại thay hệ."""
        import quyet_dinh_da_chot as QD  # noqa: PLC0415

        meta = self._meta()
        hs = (self.kb.get("ho_so_tron_vong") or {}).get("dac_ta_G10") or {}
        _moi, he_lap = QD.lop_phu(meta, self.out, self.study)
        self.du_lieu["g10_he_tu_lap"] = he_lap
        ghi: Dict[str, str] = {}
        truoc_g7 = self.du_lieu.get("khai_truoc_ban_thao") or {}
        for k, v in hs.items():
            if v and not meta.get(k):
                meta[k] = v
                ghi[k] = "mới đúng vai (hồ sơ đề tài)"
            elif k in truoc_g7:
                ghi[k] = "đã khai trước bản thảo G7"
        self._ghi_meta(meta)
        self.du_lieu["g10_khai_lai"] = ghi

    def _khai_g10(self) -> None:
        """PI khai `G10_RELEASE_READINESS.json` cho gói NỘP TẠP CHÍ (mã tham chiếu, không tên/liên hệ thật)."""
        p = self.out / "G10_RELEASE_READINESS.json"
        d = _doc_json(p)
        if not d:
            return
        nay = GL._bay_gio()
        d["release"] = {**(d.get("release") or {}), "purpose": "JOURNAL_SUBMISSION", "package_version": "1.0",
                        "target_system_or_recipient_ref": "GIA-LAP-TAP-CHI-01", "target_requirements_checked": True,
                        "prepared_at": nay, "owner_ref": "GIA-LAP-PI", "change_log_reviewed": True,
                        "final_files_confirmed": True, "no_unresolved_critical_issues": True,
                        "prepared_for_pi_review": True}
        d["cross_document_consistency"] = {k: True for k in (d.get("cross_document_consistency") or {})}
        d["privacy_and_permissions"] = {k: True for k in (d.get("privacy_and_permissions") or {})}
        d["archive_and_reproducibility"] = {
            "archive_location_ref": "GIA-LAP-LUU-TRU-01", "retention_policy_ref": "GIA-LAP-CHINH-SACH-LUU-02",
            "software_environment_captured": True, "data_dictionary_included_or_not_applicable": True,
            "audit_trail_preserved": True, "responsible_owner_ref": "GIA-LAP-PI"}
        _ghi_json(p, d)

    def _de_cuong_nop(self) -> None:
        """PI dùng công cụ soạn ĐỀ CƯƠNG NỘP HỘI ĐỒNG (bản đọc được, không ký hiệu nội bộ) từ quyết định đã chốt rồi
        để G10 ràng buộc vào gói (16/11/2026 — bác sĩ chê bản lắp DE_CUONG_THONG_NHAT có câu chữ không phù hợp với
        một đề cương hoàn chỉnh). Kết quả K1–K7 ghi vào du_lieu để phép thử trọn vòng đòi sạch."""
        kq = self.chay("PI soạn đề cương nộp Hội đồng", "sinh_de_cuong_nop_hoi_dong.py", "--study", self.study,
                       "--ghi", "--json")
        try:
            ra = doc_json_dau_ra(kq.get("dong") or [])
        except ValueError:
            ra = {"ma": kq.get("ma"), "loi": ["không đọc được kết quả JSON của bộ sinh"]}
        import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

        p = self.out / f"DE_CUONG_NOP_HOI_DONG_{self.study}.md"
        dot = KCM.thieu_theo_dot(KCM.doi_chieu(p.read_text(encoding="utf-8"), self.thiet_ke,
                                               bien_the=KCM.bien_the_tu_meta(self._meta()))) if p.is_file() else []
        self.du_lieu["de_cuong_nop"] = {"ma": ra.get("ma"), "loi": ra.get("loi") or [], "thieu_theo_dot": dot,
                                        "trich_dan": ra.get("trich_dan"), "so_dong": ra.get("so_dong")}

    def _bien_nhan_toan_van(self) -> None:
        """Thủ thư (thu-thu-tai-lieu) ghi BIÊN NHẬN TOÀN VĂN cho mọi TLTK của đề cương nộp + bản thảo G7 (18/11/2026 —
        bác sĩ: mọi trích dẫn của đề tài phải có toàn văn; G10-AUTO-12 đọc biên nhận này). Đề tài thật: repo gốc đo trên
        thư viện EndNote thật (`nap_endnote_de_tai.py --ghi-bien-nhan-toan-van`). Giả lập: mọi TLTK do bộ sinh chọn đều
        là bài trong kho A12 đã kiểm ⇒ coi như thủ thư đã gắn toàn văn; biên nhận mang nhãn giả lập."""
        import toan_van_trich_dan as TVT  # noqa: PLC0415

        bn = TVT.dung_bien_nhan(self.out, self.study, toan_van=True, nguon="gia_lap", ghi_chu=GL.NHAN,
                                nguoi_do="thu-thu-tai-lieu (giả lập — không đo trên EndNote thật)")
        TVT.ghi_bien_nhan(self.out, self.study, bn)
        self.buoc.append({"buoc": "Thủ thư ghi biên nhận toàn văn TLTK", "lenh": TVT.TEP_BIEN_NHAN.format(
            study=self.study), "ma": 0, "crash": False,
            "cuoi": [f"{len(bn['muc'])} TLTK · {', '.join(bn['tai_lieu'])}"]})

    def g10(self) -> None:
        hs = self.kb.get("ho_so_tron_vong") or {}
        self._khai_dac_ta_g10()
        self.chay("G10 lắp gói phát hành (lượt dựng)", "run_g10_assemble.py", "--study", self.study)
        self._dien_cong("G10", f"*G10*{self.study}*.md", hs.get("tra_loi_G10", []))
        self._dien_cong("G10", f"DE_CUONG_THONG_NHAT_{self.study}.md", hs.get("tra_loi_G10", []))
        # A12 phủ HỢP mọi PMID của gói — gồm đề cương thống nhất G10 (kiem_ban_g10). Ghi lại biên nhận ở đây làm vỡ
        # manifest G9 đã khoá ⇒ chỉ chạy khi còn PMID CHƯA kiểm (G8/G9 đã quét — lượt này thường không có gì mới)
        self._quet_a12("G10")
        self._khai_g10()
        self._de_cuong_nop()
        self._bien_nhan_toan_van()
        self.chay("G10 lắp lại gói sau khi PI khai", "run_g10_assemble.py", "--study", self.study)
        self.cong["G10_truoc_ky"] = {"trang_thai": self.cham("G10"),
                                     "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G10", self.study, self.out,
                                                                                  self.repo))}
        self._ky("G10", "G10_checkpoint.json", "PI", "GIA-LAP-PI")
        self.cong["G10"] = {"trang_thai": self.cham("G10"),
                            "chua_dat": GL.GiaLap._chua_dat(GL.cham_song("G10", self.study, self.out, self.repo))}
        self.do_truc("sau_G10")

    # ── báo cáo
    def kiem_chinh_xac(self) -> Dict[str, Any]:
        """Kịch bản chân thực (17/11/2026): ước lượng chính G6 phải TÌM LẠI tham số đã dùng sinh dữ liệu
        (`gia_lap_chan_thuc.KIEM_CHINH_XAC`). Kịch bản khác / chưa có kết quả G6 ⇒ «không áp dụng»/«chưa đo»."""
        import gia_lap_chan_thuc as GCT  # noqa: PLC0415

        if self.ma not in GCT.KIEM_CHINH_XAC:
            return {"ket": "KHONG_AP_DUNG"}
        lay, _dich, thang_log = GCT.KIEM_CHINH_XAC[self.ma]
        u = self._uoc_luong(lay, "G6")
        if not u:
            return {"ket": "CHUA_DO", "lay": lay}
        he = 100.0 if lay == "ty_le" else 1.0  # tỷ lệ báo theo %
        try:
            that = GCT.tham_so_that(self.ma) * he
        except Exception as exc:  # noqa: BLE001 — không tính được đích thì nói rõ, không coi là đạt
            return {"ket": "CHUA_DO", "lay": lay, "loi": f"{type(exc).__name__}: {exc}"[:200]}
        return {"lay": lay, **GCT.phan_xet_chinh_xac(that, u["uoc"], tuple(u["ci"]), thang_log)}

    # 22/11/2026 (bác sĩ: «không chỉ ghi định dạng huyết áp đúng mà tất cả phải đúng chuẩn»): MỌI văn bản đề tài hệ sinh
    # ra phải đạt luật trình bày số đo (K11 `loi_so_do`), không riêng đề cương nộp. Không soát: tiêu đề bài báo nguyên
    # văn (A12, sổ chứng cứ G1, tìm bổ sung G0), báo cáo máy đối chiếu SPSS/R, chỉ mục/sổ trạng thái, kịch bản
    # phân tích.
    _KHONG_SOAT_SO_DO = re.compile(r"A12_CITATION|EVIDENCE_LEDGER|G0_TIM_BO_SUNG|_kiem_cheo|_r_doi_chieu|"
                                   r"_spss_doi_chieu|KIEM_CHI_TIET|SO_TRANG_THAI|STUDY_INDEX|G6_SAP_ket_qua|"
                                   r"G6_A7_ANALYSIS_SCRIPTS|\.bak-")

    def _soat_so_do(self) -> List[str]:
        """«tệp: K11 dòng N: …» cho mọi lỗi trình bày số đo trong văn bản .md của đề tài (tối đa 200).

        23/11/2026: mọi văn bản đầu ra của chốt «điền sai kiểu» (`quet_dien_sai_kieu.MAU_TEP` — đề cương nộp/thống
        nhất, SAP, bản thảo G7, hồ sơ đạo đức, phiếu) và báo cáo tổng hợp nghiệm thu soát thêm luật K11 số nguyên từ
        5 chữ số chưa nhóm nghìn, kể cả tử/mẫu số của phân số (bảng GRADE từng in «15 (79845)», SAP «N = 25462»);
        báo cáo tổng hợp (dựng trong bộ nhớ) nay cũng soát luật số đo như mọi văn bản .md."""
        import fnmatch  # noqa: PLC0415

        import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415
        import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

        ra: List[str] = []
        out = getattr(self, "out", None)

        def _loi(ten: str, md: str, so_lon: bool) -> List[str]:
            return [f"{ten}: {x}" for x in KDN.loi_k11(md)
                    if KDN.la_loi_so_do(x) or (so_lon and KDN.la_loi_so_lon(x))]

        for p in sorted(Path(out).rglob("*.md")) if out and Path(out).is_dir() else []:
            if "_dau_may_sinh" in p.parts or self._KHONG_SOAT_SO_DO.search(p.name):
                continue
            try:
                md = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            ra += _loi(str(p.relative_to(out)), md, any(fnmatch.fnmatch(p.name, m) for m in QDSK.MAU_TEP))
        if out and (Path(out) / f"G7_A8_MANUSCRIPT_{self.study}.md").is_file():
            try:
                ra += _loi(f"BAO_CAO_TONG_HOP_{self.study}", self._bao_cao_tong_hop_van(), True)
            except Exception as exc:  # noqa: BLE001 — không dựng được báo cáo ⇒ một dòng lỗi (không đo được ≠ sạch)
                ra.append(f"BAO_CAO_TONG_HOP_{self.study}: không soát được số đo — {type(exc).__name__}: {exc}"[:200])
        return ra[:200]

    def bao_cao(self) -> Dict[str, Any]:
        theo_cong: Dict[str, Any] = {}
        for g in sorted({o["cong"] for o in self.o}):
            theo_cong[g] = tom_tat_o([o for o in self.o if o["cong"] == g])
        loi_may = [f"{self.ma}:{o['cong']}:{o['loai']}:{o['tep']}:«{o['nhan']}»" for o in self.o
                   if o["loai"] in LOAI_O_LOI_MAY]
        # 23/11/2026 (bác sĩ duyệt «bộ quét điền sai kiểu»): lỗi KIỂU của văn bản đầu ra (số đứng lẻ, mã số ở ô hỏi
        # người, số chưa làm tròn, dấu chấm thập phân, ký hiệu nội bộ) tính là ô lỗi máy — bộ sinh hoặc câu trả lời sai
        dsk = self._soat_dien_sai_kieu()
        loi_may += [f"{self.ma}:dien_sai_kieu_van_ban:{x}" for x in dsk]
        return {"ma": self.ma, "study": self.study, "thiet_ke": self.thiet_ke, "phan_a": self.phan_a,
                "cong": self.cong, "o_theo_cong": theo_cong, "du_lieu": self.du_lieu, "truc": self.truc,
                "dung": self.dung,
                "so_o_loi_may": len(loi_may), "o_loi_may": sorted(set(loi_may))[:200], "dien_sai_kieu": dsk[:200],
                "crash": [b["buoc"] for b in self.buoc if b.get("crash")], "buoc": self.buoc,
                "chinh_xac": self._chinh_xac_an_toan(), "doi_chung": self._doi_chung_an_toan(),
                "so_do_sai": self._soat_so_do(), "chu_noi_bo": self._soat_chu_noi_bo(),
                "chuan_bao_cao": self._chuan_bao_cao()}

    def _soat_chu_noi_bo(self) -> Optional[List[str]]:
        """Dòng của bản nộp còn chữ nội bộ của hệ («G6», «K18»…); None khi kịch bản chưa có bản thảo (24/12/2026)."""
        import ban_nop_g7 as BN  # noqa: PLC0415

        out = Path(getattr(self, "out", "") or "")
        if not (out / f"G7_A8_MANUSCRIPT_{self.study}.md").is_file():
            return None
        con = BN.chu_cua_he_ban_nop(out, self.study)
        return ["không dựng được bản nộp để soát"] if con is None else con[:50]

    def _bao_cao_tong_hop_van(self) -> str:
        """Văn bản báo cáo tổng hợp nghiệm thu dựng từ gói đề tài (dựng một lần cho cả K18 lẫn chốt điền sai kiểu)."""
        if getattr(self, "_bc_van", None) is None:
            import bao_cao_tong_hop as BC  # noqa: PLC0415

            bc = BC.sinh(self.study, Path(getattr(self, "out", "") or ""))
            if "van" not in bc:
                raise RuntimeError(f"không dựng được báo cáo tổng hợp: {bc.get('loi')}")
            self._bc_van = str(bc["van"])
        return self._bc_van

    def _soat_dien_sai_kieu(self) -> List[str]:
        """«tệp: Qn dòng N: …» — chốt chung `quet_dien_sai_kieu` trên mọi văn bản đầu ra của đề tài (đề cương nộp,
        đề cương thống nhất, SAP, bản thảo G7, hồ sơ đạo đức, phiếu thu thập) và báo cáo tổng hợp (tối đa 200). Chốt
        sập hoặc không dựng được báo cáo tổng hợp ⇒ một dòng lỗi (không đo được ≠ sạch)."""
        out = Path(getattr(self, "out", "") or "")
        if not out.is_dir():
            return []
        try:
            import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

            them = {}
            if (out / f"G7_A8_MANUSCRIPT_{self.study}.md").is_file():
                them[f"BAO_CAO_TONG_HOP_{self.study}"] = self._bao_cao_tong_hop_van()
            return QDSK.quet_thu_muc(out, them)[:200]
        except Exception as exc:  # noqa: BLE001 — báo cáo không sập; CI phán «chưa đo» là lỗi
            return [f"chốt điền sai kiểu không chạy được: {type(exc).__name__}: {exc}"[:200]]

    def _chuan_bao_cao(self) -> Dict[str, Any]:
        """Đối chiếu chuẩn báo cáo THEO MỤC (K18) cho bản thảo G7 và báo cáo tổng hợp nghiệm thu dựng từ gói đề tài
        (22/11/2026 — bác sĩ giao hoàn thiện SAP/bản thảo/báo cáo cho 8 thiết kế; trước đó không cổng nào đo khâu này
        trong CI). Trả {"ban_thao_thieu", "bao_cao_thieu", "bao_cao_cau_truc"} — mã «CHUẨN mã»; lỗi ⇒ {"loi"}."""
        try:
            import hoi_dong_khoa_hoc as HD  # noqa: PLC0415
            import tieu_chi_ban_thao as K18  # noqa: PLC0415

            out = Path(getattr(self, "out", "") or "")
            p_bt = out / f"G7_A8_MANUSCRIPT_{self.study}.md"
            if not p_bt.is_file():
                return {"loi": "chưa có bản thảo G7"}

            import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

            # 05/12/2026: chuẩn riêng của biến thể thiết kế (CONSORT crossover 2019, CONSORT-SW 2018…) đo cùng chuẩn
            # của mã chuỗi. Chuẩn không có tiêu chí (chưa đo được) ghi riêng theo hai loại, cùng luật với K17
            # (`KCM.chuan_co_so_chua_do`): chuẩn CƠ SỞ của thiết kế/biến thể ⇒ kiem_gia_lap_16 coi là trượt; chuẩn CÓ
            # ĐIỀU KIỆN (RECORD → CONSORT-ROUTINE…) ⇒ in ⚪, không tính đạt, không chặn
            bien_the = KCM.bien_the_tu_meta(self._meta())
            chua_do: Dict[str, List[str]] = {}
            chua_do_dk: Dict[str, List[str]] = {}
            # 06/12/2026: mục «chưa đo» CẤP TỪNG MỤC của chuẩn đã có tiêu chí (mục «chỉ áp khi viết bài báo» chưa có
            # tiêu chí bản thảo, hoặc phần kết quả còn ô [CẦN…]) — trước ngày này `thieu` chỉ đếm «thiếu» nên TREND 1,
            # 20, 22 của kịch bản trước–sau lọt CI như đạt. Mục «không áp dụng» do điều kiện của chính tiêu chí, không
            # tính ở đây.
            chua_do_muc: Dict[str, List[str]] = {}

            def thieu(md: str, loai: str) -> List[str]:
                kq = K18.doi_chieu_ban_thao(md, self.thiet_ke, bien_the=bien_the)
                co_so = KCM.chuan_co_so_chua_do(kq)
                chua_do[loai] = sorted(co_so)
                chua_do_dk[loai] = sorted({c for c, _ly in kq.get("chua_do") or []} - co_so)
                chua_do_muc[loai] = sorted(f"{r.chuan} {r.ma}" for r in kq["ket_qua"] if r.trang_thai == "chua_do")
                return sorted([*(f"{r.chuan} {r.ma}" for r in kq["ket_qua"] if r.trang_thai == "thieu"),
                               *KCM.thieu_theo_dot(kq)])

            ra: Dict[str, Any] = {"ban_thao_thieu": thieu(p_bt.read_text(encoding="utf-8"), "ban_thao"),
                                  "bien_the": bien_the}
            try:
                van = self._bao_cao_tong_hop_van()
            except RuntimeError as exc:
                ra["loi"] = str(exc)
                return ra
            ra["bao_cao_thieu"] = thieu(van, "bao_cao")
            ra["chua_do_chuan"] = chua_do
            ra["chua_do_dieu_kien"] = chua_do_dk
            ra["chua_do_muc"] = chua_do_muc
            ra["bao_cao_cau_truc"] = list(HD.kiem_cau_truc_bao_cao(van).get("canh_bao") or [])
            return ra
        except Exception as exc:  # noqa: BLE001 — báo cáo không được sập vì phép kiểm phụ; CI phán «chưa đo»
            return {"loi": f"{type(exc).__name__}: {exc}"[:200]}

    def _chinh_xac_an_toan(self) -> Dict[str, Any]:
        try:
            return self.kiem_chinh_xac()
        except Exception as exc:  # noqa: BLE001 — báo cáo không được sập vì phép kiểm phụ
            return {"ket": "CHUA_DO", "loi": f"{type(exc).__name__}: {exc}"[:200]}

    def kiem_doi_chung(self) -> Dict[str, Any]:
        """Đề tài đối chứng công khai (24/11/2026): số G6 của CHÍNH lượt chạy (tỷ lệ chính, OR thô từng phân tích đơn
        biến, OR hiệu chỉnh của mô hình đa biến) so với ước lượng đã công bố — doi_chung_cong_khai.doi_chieu. Kịch bản
        không dùng dữ liệu thật ⇒ «không áp dụng»; G6 chưa chạy ⇒ «chưa đo»."""
        if not (self.kb.get("bien_the") or {}).get("du_lieu_that"):
            return {"ket": "KHONG_AP_DUNG"}
        import doi_chung_cong_khai as DC  # noqa: PLC0415

        tom = _doc_json(self.out / "G6_analysis_summary.json")
        if not tom:
            return {"ket": "CHUA_DO", "ly_do": "chưa có G6_analysis_summary.json"}
        he: Dict[str, Any] = {}
        t = next(iter(tom.get("ty_le") or []), None) or {}
        if t:
            he["ty_le:qft_duong"] = {"uoc": t.get("ty_le"), "ci": t.get("CI_95_wilson_doc_lap"),
                                     "so_su_kien": t.get("so_su_kien"), "n": t.get("n")}
        for b in DC.YEU_TO:
            r = next((x for x in ((_doc_json(self.out / f"G6_DB_{b}_analysis_summary.json").get("multivariate") or {})
                                  .get("results") or []) if x.get("variable") == b), None)
            if r:
                he[f"or_tho:{b}"] = {"uoc": r.get("OR_adj"), "ci": r.get("CI_95"), "p": r.get("p")}
        tom_mv = _doc_json(self.out / "G6_MT2_da_bien_analysis_summary.json")
        khoi = tom_mv.get("bien_co_hiem") or tom_mv.get("multivariate") or {}
        for r in khoi.get("results") or []:
            he[f"or_hieu_chinh:{r.get('variable')}"] = {"uoc": r.get("OR_adj"), "ci": r.get("CI_95"), "p": r.get("p")}
        kq = DC.doi_chieu(he)
        return {"ket": kq["ket"], "dem": kq["dem"], "phuong_phap_da_bien": khoi.get("phuong_phap") or "logistic",
                "dong": [{k: x.get(k) for k in ("bien", "loai", "uoc", "ci", "trang_thai", "nguyen_nhan")}
                         | {"he": x.get("he")} for x in kq["dong"]]}

    def _doi_chung_an_toan(self) -> Dict[str, Any]:
        try:
            return self.kiem_doi_chung()
        except Exception as exc:  # noqa: BLE001 — báo cáo không được sập vì phép kiểm phụ
            return {"ket": "CHUA_DO", "loi": f"{type(exc).__name__}: {exc}"[:200]}

    def chay_tron_vong(self, tu_cong: Optional[str] = None, den_cong: Optional[str] = None) -> Dict[str, Any]:
        """`tu_cong` (vd «G6») = chạy TIẾP trên bản sao đã đi qua các cổng trước (cùng khoá giả); `den_cong` = dừng SAU
        cổng đó (vd «G6» khi chỉ cần dữ liệu khoá + phân tích SPSS/R)."""
        self._khoa_vai()
        thu_tu = [("G2", self.g2), ("G4", self.g4), ("G5", self.g5), ("G6", self.g6), ("G6_5", self.g6_5),
                  ("G7", self.g7), ("G8", self.g8), ("G9", self.g9), ("G10", self.g10)]
        if tu_cong:
            ten = [g for g, _ in thu_tu]
            if tu_cong not in ten:
                raise ValueError(f"tu_cong phải thuộc {ten}")
            thu_tu = thu_tu[ten.index(tu_cong):]
            self.phan_a = {"bo_qua": f"chạy tiếp từ {tu_cong}"}
        else:
            if not self.phan_a_chay():
                return self.bao_cao()
            if duoi_pytest_khoa_gia():
                self.chay("Đánh dấu đề tài tổng hợp (bản sao tạm)", "mark_study_synthetic.py", "--study", self.study,
                          "--i-confirm-this-is-synthetic-test-data-not-a-real-study")
        if den_cong:
            ten = [g for g, _ in thu_tu]
            thu_tu = thu_tu[:ten.index(den_cong) + 1] if den_cong in ten else thu_tu
        for _g, buoc in thu_tu:
            try:
                buoc()
            except Exception as exc:  # noqa: BLE001 — giả lập ghi mọi lỗi, không dừng im lặng
                self.buoc.append({"buoc": buoc.__name__, "loi": f"{type(exc).__name__}: {exc}"[:300], "crash": True})
                self.dung = self.dung or f"{buoc.__name__}:loi_noi_bo"
                break
            if self.dung:
                break
        return self.bao_cao()


# Tên VÍ DỤ theo lệ văn bản mẫu tiếng Việt («Nguyễn Văn A») — không phải người thật; trước 16/11/2026 dùng mã vai trò
# «PI-REF-01 (chủ nhiệm — mã vai trò, giả lập)» chèn giữa câu, làm phiếu đồng ý/đề cương đọc như văn bản lỗi.
TEN_CHU_NHIEM = "BS. Nguyễn Văn A"
TEN_HOI_DONG = "Hội đồng Đạo đức trong nghiên cứu y sinh học của bệnh viện chủ trì"
#: trang chính thức của tạp chí đích khác «Tạp chí Y học Việt Nam»
DIA_CHI_TAP_CHI = {"Tạp chí Y Dược Thực hành 175": "https://jpmp175.vn"}
# Hành chính đã chốt của chủ nhiệm (study_meta.administrative) — run_g2_auto điền thẳng vào hồ sơ thay vì để ô.
HANH_CHINH = {"principal_investigator": TEN_CHU_NHIEM, "pi_title": "Bác sĩ chuyên khoa II",
              "pi_unit": "Khoa Khám bệnh", "irb_name": TEN_HOI_DONG, "sponsor": "Không có tài trợ bên ngoài",
              # 22/11/2026 (SPIRIT 2025 mục 3b): địa chỉ liên hệ của đơn vị chủ trì — địa chỉ tổ chức, không phải PII
              "dia_chi_don_vi_chu_tri": "Phòng Nghiên cứu khoa học, bệnh viện chủ trì, TP. Hồ Chí Minh"}

# Bản tiếng Anh của phiếu đồng ý do chủ nhiệm song ngữ soạn (gate_params.G2.icf_en) — phần chữ tự do máy không dịch
# (17/11/2026). Phần chung của đơn vị + phần riêng theo CHỦ ĐỀ (biến thể dùng chủ đề của kịch bản gốc).
ICF_EN_CHUNG = {
    "institution": "Outpatient Department, the sponsoring hospital",
    "pi_qualifications": "MD, Specialist Level II",
    "irb": "Biomedical Research Ethics Committee of the sponsoring hospital",
    "benefits": "No treatment benefit is guaranteed. You will be monitored and advised during the study and told "
                "promptly if any measurement is abnormal. The results may help improve care for other patients.",
    "coi": "no",
    "reimbursement": "Travel costs for each study visit are reimbursed according to the institution's rate.",
    "injury_compensation": "The sponsoring institution covers the full cost of examination and treatment of any "
                           "study-related injury, in line with current regulations",
    "source_access_scope": "Access is limited to records relevant to the study.",
    "post_trial_care": "If the intervention proves beneficial, you will be able to continue receiving it; health "
                       "problems outside the scope of the study will be referred for standard care.",
    "new_info_how": "by telephone and at your next follow-up visit",
    "follow_up_after_withdrawal": "We will contact you for safety follow-up; data collected before withdrawal are kept "
                                  "in de-identified form and analysed according to the intention-to-treat principle",
    "termination": "for your safety, if you no longer meet the eligibility criteria, or if the study is stopped by "
                   "the Ethics Committee or a regulatory authority",
    "samples": "Not applicable — no biological samples are collected in this study.",
    "extra_step": "No blood samples or extra examinations are taken beyond routine care.",
    "location": "Outpatient clinic of the sponsoring hospital",
}
_SMS = {"extra_step": "If you are in the intervention group, you receive one automated text message each day for 6 "
                      "months reminding you to take your blood-pressure medicine, plus usual care; if you are in the "
                      "control group, you receive usual care without messages. We store your phone number for this "
                      "purpose and protect it as identifying information (section 5).",
        "title": "Effect of text-message reminders versus usual care on blood pressure control at 6 months in "
                 "outpatients with hypertension: a randomised controlled trial",
        "purpose": "find out whether daily text-message reminders to take blood-pressure medicines, added to usual "
                   "care, improve blood pressure control compared with usual care alone.",
        "intervention": "daily automated text-message reminders for 6 months, plus usual care",
        "comparator": "usual care without reminder messages", "alternative": "usual care without reminder messages"}
ICF_EN_CHU_DE = {
    "rct_nhi_phan": _SMS, "rct_cum": _SMS, "rct_rut_bai": _SMS, "rct_kinh_te": _SMS,
    "rct_khong_kem": {"title": "Telephone versus in-person monthly follow-up for blood pressure control: a "
                               "non-inferiority randomised controlled trial",
                      "purpose": "find out whether monthly follow-up by telephone keeps blood pressure control at "
                                 "least as good as monthly visits in person.",
                      "intervention": "monthly telephone follow-up for 6 months",
                      "comparator": "monthly in-person follow-up at the clinic",
                      "alternative": "monthly in-person follow-up at the clinic"},
    "cat_ngang_mo_ta": {"reimbursement": "There is no payment; the interview and measurement take place during your "
                                         "scheduled visit, so no extra travel is needed",
                        "benefits": "No treatment benefit is guaranteed. You will be told your blood pressure result "
                                    "at the visit. The results may help improve care for other patients.",
                        "title": "Blood pressure control among outpatients treated for hypertension: a "
                                 "cross-sectional study",
                        "purpose": "estimate how many people treated for high blood pressure at the clinic have their "
                                   "blood pressure under control."},
    # 24/11/2026: đề tài đối chứng công khai — phân tích thứ cấp, miễn phiếu đồng ý; mục này chỉ để bản tiếng Anh (nếu
    # Hội đồng đòi) không mượn chủ đề tăng huyết áp của kịch bản gốc
    "cat_ngang_doi_chung_qft": {"title": "QuantiFERON-TB Gold Plus positivity and associated factors among adult "
                                         "close contacts of pulmonary tuberculosis patients in Kampala, Uganda: a "
                                         "secondary analysis of a public cross-sectional dataset",
                                "purpose": "re-analyse a published, de-identified public dataset to estimate how many "
                                           "close contacts have latent tuberculosis infection and which factors are "
                                           "associated with it."},
    "thuan_tap_phoi_nhiem": {"title": "Long-term proton pump inhibitor use and fracture risk in people aged 60 and "
                                      "over: a cohort study",
                             "purpose": "compare the risk of fractures over 3 years between people aged 60 and over "
                                        "who use stomach-acid-reducing medicines (proton pump inhibitors) long term "
                                        "and those who do not."},
    "benh_chung": {"title": "NSAID use and upper gastrointestinal bleeding in people aged 60 and over: a case-control "
                            "study",
                   "purpose": "find out whether recent use of anti-inflammatory pain medicines (NSAIDs) is linked to "
                              "bleeding in the upper digestive tract in people aged 60 and over."},
    "chan_doan": {"title": "Diagnostic accuracy of the FIB-4 score for advanced liver fibrosis",
                  "purpose": "find out how accurately the FIB-4 score, calculated from routine blood tests, detects "
                             "advanced liver scarring compared with liver stiffness measurement.",
                  "index_test": "The FIB-4 score is calculated from your routine blood test results (no extra blood "
                                "is taken).",
                  "reference_standard": "Liver stiffness is measured with a painless ultrasound-based scan (about 10 "
                                        "minutes)."},
    "mo_hinh_du_bao": {"title": "A model to predict 12-month hospital admission in outpatients with heart failure: "
                                "development and validation",
                       "purpose": "build and test a tool that estimates the risk of hospital admission within 12 "
                                  "months for people with heart failure treated as outpatients."},
    "dinh_tinh": {"title": "Experiences and barriers when starting insulin among people with type 2 diabetes: a "
                           "qualitative study",
                  "purpose": "understand the experiences and difficulties of people with type 2 diabetes when "
                             "starting insulin injections."},
}
for _ma_cd in ("thuan_tap_song_con", "thuan_tap_mi", "thuan_tap_vong_sua"):
    ICF_EN_CHU_DE[_ma_cd] = ICF_EN_CHU_DE["thuan_tap_phoi_nhiem"]

# Câu trả lời của CHỦ NHIỆM cho các ô phiếu đồng ý/hồ sơ đạo đức mà G1 không chốt (chính sách của đơn vị, cam kết với
# người tham gia). Đặt TRƯỚC TRA_LOI_CHUNG: mẫu cụ thể phải thắng mẫu chung «chu nhiem»/«don vi» (16/11/2026 — trước
# đó «[CẦN CHỦ NHIỆM XÁC NHẬN phạm vi truy cập]» bị điền tên chủ nhiệm, «… sẽ [CẦN — sẽ/sẽ không]» thành tên người).
TRA_LOI_G2_CHUNG: Tuple[Tuple[str, str], ...] = (
    (r"chi phi dieu tri bien co", "đơn vị chủ trì chi trả toàn bộ chi phí khám và điều trị biến cố liên quan đến "
                                  "nghiên cứu"),
    (r"loi ich truc tiep|truc tiep voi ntg|xac dinh xem co loi ich truc tiep",
     "Không có lợi ích điều trị nào được bảo đảm; người tham gia được theo dõi, tư vấn và được báo ngay khi kết quả "
     "đo có bất thường"),
    (r"^nhom nghien cuu$", "không"),
    (r"^co ho tro", "hỗ trợ chi phí đi lại cho mỗi lần tái khám theo định mức của đơn vị chủ trì"),
    (r"ghi ro chinh sach", "Dữ liệu đã thu thập trước khi rút lui được giữ ở dạng đã khử định danh và vẫn được phân "
                           "tích, trừ khi anh/chị yêu cầu xoá."),
    (r"xac nhan pham vi truy cap", "Phạm vi truy cập chỉ gồm hồ sơ liên quan đến nghiên cứu."),
    (r"nha tai tro/don vi", "đơn vị chủ trì"),
    (r"^co/khong$", "không"),
    (r"^don vi/chu nhiem", "Đơn vị chủ trì"),
    (r"mo ta chinh sach chi tra|cach chi tra", "chi trả toàn bộ chi phí khám và điều trị tổn hại đó theo quy định "
                                               "hiện hành"),
    (r"chu nhiem chon.*se.*se khong|^se\s*/\s*se khong", "sẽ"),
    (r"vd chuyen tuyen dieu tri", "chuyển tuyến điều trị theo phác đồ chuẩn"),
    # 08/12/2026: thử nghiệm không ngẫu nhiên có mục 6b; nhánh chứng của nó không phải điều trị ngoài nghiên cứu
    (r"thay the san co ngoai", "tiếp tục điều trị theo phác đồ chuẩn hiện hành tại cơ sở"),
    (r"cach thong bao", "qua điện thoại và tại lần tái khám kế tiếp"),
    (r"xu ly the nao", "giữ lại ở dạng đã khử định danh để phân tích theo nguyên tắc ý định điều trị"),
    (r"vi ly do an toan, khong con du tieu chuan", "vì lý do an toàn của anh/chị, khi anh/chị không còn đủ tiêu "
                                                   "chuẩn tham gia, hoặc khi nghiên cứu bị dừng theo quyết định của "
                                                   "Hội đồng Đạo đức hay cơ quan quản lý"),
    (r"bang rui ro phu hop voi de tai", "Chủ nhiệm đã rà và xác nhận bảng rủi ro phù hợp với đề tài."),
    (r"se co so irb", "Số phê duyệt của Hội đồng: HĐĐĐ-GL-2026/01"),
    (r"dang ky nghien cuu", "theo kế hoạch ở mục Đăng ký nghiên cứu; số đăng ký bổ sung khi được cấp"),
    (r"quy trinh cu the cua don vi", "Theo quy trình ứng phó sự cố an toàn thông tin của bệnh viện chủ trì"),
    (r"so hop dong", "Không có hợp đồng tài trợ"),
    (r"bo sung them neu co", "không dùng công cụ nào khác"),
)


# Thống kê viên trả lời §13–§15 của SAP thử nghiệm (giữa kỳ, hội đồng theo dõi dữ liệu, tổn hại/tuân thủ) — chung cho
# các thử nghiệm can thiệp hành vi nguy cơ tối thiểu của bộ giả lập (16/11/2026: trước đó ba mục này còn nguyên
# «(GIẢ LẬP — hồ sơ chưa có)» trong SAP đã khoá của mọi kịch bản RCT).
#: Lập luận từng điều kiện miễn phiếu đồng ý của đề tài trích hồ sơ có sẵn (CIOMS 2016 Hướng dẫn 10; khoá ở
#: `can_cu_dao_duc`)
LAP_LUAN_MIEN_HO_SO = {
    "i_khong_kha_thi": "Hồ sơ trải nhiều năm, nhiều người đã chuyển nơi khám hoặc đổi số liên lạc; liên hệ lại từng "
                       "người để xin đồng ý không làm được và khiến mẫu lệch về người còn tái khám.",
    "ii_gia_tri_xa_hoi": "Câu trả lời giúp người kê đơn và người bệnh cân nhắc lợi ích, nguy cơ trong khám ngoại trú, "
                         "điều chưa có số liệu tại cơ sở.",
    "iii_nguy_co_toi_thieu": "Không tiếp xúc người bệnh, không thêm thủ thuật; phiếu trích chỉ mang mã nghiên cứu và "
                             "kết quả chỉ công bố ở dạng tổng hợp.",
    "doi_chieu_tt43": "Đề tài chỉ dùng hồ sơ bệnh án đã có, được ghi cho mục đích khám chữa bệnh.",
}

#: Khung quản trị của SAP (§19) — phần chung mọi đề tài giả lập
TRA_LOI_G4_KHUNG: Tuple[Tuple[str, str], ...] = (
    (r"ho ten, don vi, vai tro", "ThS. Trần Thị B (thống kê viên, Khoa Khám bệnh) rà và chịu trách nhiệm nội dung; "
                                 f"{TEN_CHU_NHIEM} (chủ nhiệm) góp ý; bản nháp do EBM Copilot sinh từ hồ sơ G1–G3"),
    (r"boi canh va ly do", "xem mục Đặt vấn đề của đề cương phiên bản 1.0"),
    (r"dinh nghia tuan thu", "nhận can thiệp theo nhánh từ 80% số lần trở lên; báo số và tỷ lệ người đạt ở từng nhóm"),
    (r"dinh nghia sai lech quan trong", "vào nghiên cứu khi không đủ tiêu chuẩn, hoặc thiếu kết cục chính"),
    (r"phan biet ngung can thiep|^muc rut", "ngừng can thiệp, ngừng theo dõi và rút đồng ý được ghi riêng"),
    (r"cong thuc tinh bien phai sinh", "kết cục tính theo định nghĩa ở §2, không có biến phái sinh nào khác"),
    (r"bien co bat loi co duoc thu thap", "không thu thập biến cố bất lợi vì nghiên cứu không can thiệp"),
    (r"moi phuong phap khong chuan", "không có"),
    (r"quy trinh thao tac chuan", "không có SOP riêng"),
)

TRA_LOI_G4_RCT: Tuple[Tuple[str, str], ...] = (
    (r"^co phan tich giua ky", "Không"),
    (r"quy tac dung", "Không dừng sớm vì hiệu quả; chỉ dừng khi Hội đồng Đạo đức yêu cầu vì lý do an toàn"),
    (r"ai xem ket qua giua ky", "Không áp dụng — không có phân tích giữa kỳ"),
    (r"neu khong co phan tich giua ky", "Can thiệp hành vi nguy cơ tối thiểu, theo dõi ngắn; phân tích giữa kỳ không "
                                        "đem lại lợi ích cho người tham gia"),
    (r"neu khong can dmc", "Can thiệp nguy cơ tối thiểu; chủ nhiệm theo dõi an toàn qua báo cáo biến cố hằng tháng "
                           "và báo Hội đồng Đạo đức theo quy định"),
    (r"^co dmc|^co dsmb", "Không"),
    (r"thanh phan va vai tro", "Không áp dụng — không lập hội đồng theo dõi dữ liệu"),
    (r"dieu le|charter", "Không áp dụng"),
    (r"dinh nghia ton hai|harms", "Biến cố bất lợi liên quan can thiệp: phàn nàn, lo âu, cơn tăng huyết áp từ "
                                  "180/110 mmHg trở lên"),
    (r"^cach danh gia", "Hỏi chủ động tại mỗi lần tái khám và ghi phiếu biến cố"),
    (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi và có biến cố bất lợi nghiêm trọng "
                                 "ở từng nhóm theo nhóm được phân bổ; hiệu số nguy cơ kèm KTC 95%, mang tính mô tả"),
    (r"cai thien va theo doi tuan thu", "Theo dõi tỷ lệ can thiệp được thực hiện đúng kế hoạch và tự báo cáo dùng "
                                        "thuốc tại tháng 3 và tháng 6"),
)


# Tác giả/quản lý dữ liệu trả lời các ô hồ sơ công bố và quản lý dữ liệu (17/11/2026): ghi THỦ TỤC/KẾ HOẠCH đã định,
# không bịa kết quả đo chưa làm (tỷ lệ trùng lặp, số phê duyệt của tạp chí…).
# 01/12/2026 (G5-AUTO-14): ngưỡng sai số nhập kép mặc định của vai QLDL mô phỏng — ghi TRƯỚC lượt nhập đầu bằng
# `_khai_nguong_sai_nhap_lieu`; hồ sơ kịch bản đặt riêng ở `ho_so_tron_vong.nguong_sai_nhap_lieu`.
NGUONG_SAI_NHAP_LIEU_GIA_LAP = 0.01
# 01/12/2026 (NTC-G5-6 «vượt ngưỡng ⇒ nhập lại»): tham số MÔ PHỎNG của lượt nhập lại — số lỗi cài = ⌊số ô × hệ số⌋
# (kịch bản ít ô ⇒ 0 lỗi). Không phải số liệu y văn; chỉ để bộ giả lập đi trọn đường BLOCK → nhập lại → đo lại.
TY_LE_LOI_NHAP_LAI_GIA_LAP = 0.004

TRA_LOI_G5_G9_CHUNG: Tuple[Tuple[str, str], ...] = (
    (r"du lieu se chia se", "Bộ dữ liệu đã khử định danh dùng cho phân tích chính và từ điển dữ liệu"),
    (r"tai lieu lien quan", "Đề cương, kế hoạch phân tích thống kê và kịch bản phân tích R/SPSS"),
    (r"bat dau/thoi han", "Từ khi bài báo được công bố, trong 5 năm"),
    (r"tieu chi truy cap|co che xet duyet|repository", "Theo đề nghị có đề cương phân tích hợp lý gửi chủ nhiệm đề "
                                                       "tài; ký thoả thuận sử dụng dữ liệu trước khi chia sẻ"),
    (r"cong cu kiem tra", "iThenticate (kiểm tra ngay trước khi nộp tạp chí)"),
    (r"ty le similarity|ty le thuc te", "chưa kiểm tra — thực hiện ngay trước khi nộp; ngưỡng chấp nhận dưới 15%"),
    (r"ngay kiem tra", "ngay trước ngày nộp bài"),
    (r"neu co an pham lien quan", "Không có ấn phẩm liên quan"),
    (r"preprint", "Không đăng bản thảo trước (preprint)"),
    (r"^co ->", "không áp dụng"),
    (r"da ky day du", "đủ chữ ký của các tác giả"),
    (r"ngay khai bao cuoi|ngay g9 passed du kien", date.today().strftime("%d/%m/%Y")),
    (r"db lock date|ngay khoa db", date.today().strftime("%d/%m/%Y")),
    (r"nguoi khoa db", "ThS. Lê Văn C (quản lý dữ liệu)"),
    (r"nguoi chung kien", "BS. Nguyễn Văn A (chủ nhiệm đề tài)"),
    (r"nguong canh bao thieu", "☑ Ngưỡng cảnh báo thiếu: > 5% ở biến trọng yếu ⇒ rà soát nguồn và báo chủ nhiệm"),
)


#: lời cảm ơn của thiết kế không có người bệnh tham gia (mã biến thể trước, rồi mã thiết kế)
LOI_CAM_ON_THEO_THIET_KE: Dict[str, str] = {
    "sr_ma": "Cảm ơn thư viện đơn vị chủ trì đã hỗ trợ truy cập toàn văn",
    "mendelian_randomization": ("Cảm ơn các nhóm nghiên cứu đã công bố số liệu tóm tắt của nghiên cứu tương quan toàn "
                                "bộ gen"),
    "ecological": "Cảm ơn các đơn vị đã cung cấp số liệu tổng hợp theo địa bàn",
    "consensus_delphi": "Cảm ơn các chuyên gia đã tham gia những vòng khảo sát",
}
#: đề tài hồi cứu được miễn phiếu đồng thuận: chỉ dùng hồ sơ có sẵn (27/12/2026)
LOI_CAM_ON_HOI_CUU = "Cảm ơn nhân viên Khoa Khám bệnh đã hỗ trợ trích dữ liệu từ hồ sơ khám bệnh"
CHIA_SE_HOI_CUU = ("theo cam kết bảo mật với người tham gia",
                   "vì Hội đồng Đạo đức chỉ cho dùng hồ sơ khám bệnh trong phạm vi nghiên cứu này")


# Câu trả lời CHUNG của các vai (thông tin hành chính, không PII thật): mẫu nhãn đã bỏ dấu → giá trị.
TRA_LOI_CHUNG: Tuple[Tuple[str, str], ...] = (
    # 30/12/2026: SAP §1 của đề tài quan sát khai biến cố cạnh tranh mà mô hình chính không xử lý ⇒ thống kê viên trả
    # lời đúng dữ liệu đề tài có, không hứa phân tích cần ngày biến cố
    (r"bien co canh tranh vao phan tich", "bộ dữ liệu không ghi ngày xảy ra biến cố nên không làm phân tích nguy cơ "
                                          "cạnh tranh; nêu ở hạn chế và diễn giải ước lượng có tính tới điều này"),
    # 23/11/2026: thống kê viên khai TRƯỚC phương pháp biến cố hiếm ở SAP §5 (rào EPV của G6 chặn hồi quy logistic khi
    # số biến cố < 10 × số tham số — vd tổn hại nghiêm trọng của RCT) — khoá G4 đòi dòng này (G4-AUTO-04)
    (r"bien co hiem", "mô tả số biến cố từng nhóm + KTC chính xác Clopper–Pearson + p chính xác Fisher, không chạy hồi "
                      "quy khi số biến cố dưới 10 × số tham số; áp cho mọi phân tích nhị phân của SAP, kể cả tổn hại"),
    (r"^bac si( \+ doi nc)?$", "Bác sĩ/nhóm nghiên cứu"),  # thẻ NGƯỜI PHỤ TRÁCH ở danh sách việc của DMP
    (r"chu nhiem|ho ten chu nhiem|ten chu nhiem|nghien cuu vien chinh|principal investigator",
     TEN_CHU_NHIEM),
    (r"chuc vu|chuc danh|trinh do", "Bác sĩ chuyên khoa II"),
    (r"^don vi|don vi thuc hien|co quan|institution", "Khoa Khám bệnh, bệnh viện chủ trì"),
    (r"dien thoai|phone", "—"), (r"email", "—"),
    # 14/12/2026 (phản biện G8 bằng Claude API trên ZZCANARY-CAT-NGANG-MO-TA): ô CRediT «[CẦN — Conceptualization…
    # Funding acquisition…]» và ô Lời cảm ơn «[CẦN — tài trợ…; hỗ trợ kỹ thuật…]» từng khớp mẫu «tai tro|funding»
    # ⇒ cả hai bị điền «Không có tài trợ bên ngoài» (người phản biện API bắt: CRediT điền nhầm tài trợ). Mẫu cụ thể
    # đặt TRƯỚC mẫu tài trợ; vai CRediT trùng đúng vai đã khai ở phiếu G9 (_khai_g9).
    (r"conceptualization|credit", f"{TEN_CHU_NHIEM}: Conceptualization, Investigation, Writing - original draft; "
                                  "ThS. Trần Thị B: Formal analysis, Methodology, Writing - review & editing"),
    (r"ho tro ky thuat", "Cảm ơn người bệnh đã tham gia và nhân viên Khoa Khám bệnh đã hỗ trợ thu thập dữ liệu; "
                         "nghiên cứu không nhận tài trợ bên ngoài"),
    (r"tai tro|funding|sponsor", "Không có tài trợ bên ngoài"),
    (r"xung dot loi ich|coi\b|conflict", "Không có xung đột lợi ích"),
    (r"hoi dong dao duc|ethics committee", TEN_HOI_DONG),
    (r"^tinh$|tinh/thanh|tinh thanh|province", "TP. Hồ Chí Minh"),
    (r"noi luu|luu tai|may chu", "Máy chủ nội bộ có mã hoá, phân quyền theo vai trò"),
    (r"sao luu|backup", "Sao lưu hằng ngày, 2 bản độc lập"),
    # 23/11/2026: neo vào CÂU HỎI (thời gian lưu, số năm, xoá/ẩn danh) — không khớp mọi nhãn chỉ vì đuôi bị cắt ở
    # «… năm»/«Việt Nam» (nhãn dài bị cắt 80 ký tự)
    (r"thoi gian luu|(?:so|bao nhieu)\s+nam\]?$|xoa/an danh", "2"),
    # 24/12/2026: mẫu «tac gia» trần khớp cả ô «biến cố bất lợi … — tác giả tổng hợp từ sổ biến cố» ⇒ bản thảo in tên
    # người ở mục biến cố bất lợi (TREND 2004 mục 19) mà bảng kiểm vẫn xanh. Chỉ khớp ô hỏi TÊN tác giả.
    (r"ten (?:dong |cac )?tac gia|^(?:dong |cac )?tac gia\b", "ThS. Trần Thị B"),
    (r"phan mem", "R 4.6 (phân tích chính); kiểm chéo SPSS 31"),
    (r"packages", "stats, sandwich, lmtest, mice"),
    (r"random seed|seed", "20261115"),
    (r"tap chi|hoi nghi", "Tạp chí Y học Việt Nam"),
    (r"nguoi kiem tra dau ra", TEN_CHU_NHIEM),
    (r"so ban nop", "3"),
    (r"thoi gian luu", "2"),
    # 23/11/2026: bỏ nhánh «trong\s*$» — nhãn ô «ai thực hiện can thiệp … không có trong REDCap dictionary» bị cắt ở
    # 80 ký tự kết thúc «… không có trong» nên bị điền «6»; dòng thật («xóa/hủy vật lý trong ___ tháng») đã khớp
    # «xoa/huy|huy vat ly»
    (r"xoa/huy|huy vat ly", "6"),
    (r"ten don vi", "Khoa Khám bệnh, bệnh viện chủ trì"),
)


# Ghi receipt A12 bằng ĐÚNG hàm của check_citations.py từ kết quả tra mạng (JSON) — chạy trong môi trường KHOÁ GIẢ.
MA_KY_RECEIPT_A12 = """import json, sys
sys.path.insert(0, "tools")
import check_citation_metadata as CCM
import check_citation_retraction as CCR
d = json.load(open(sys.argv[2], encoding="utf-8"))
pm = sys.argv[3].split(",")
CCR.write_retraction_receipt(sys.argv[1], pm, d["retraction"])
CCM.write_metadata_receipt(sys.argv[1], pm, d["metadata"])
print("receipt A12 da ghi (khoa gia)")
"""


# Bản sao trọn vòng cần thêm `runtime/` (sổ cái phê duyệt của approve_gate) và `scripts/` so với canary (chỉ G0→G5).
THU_MUC_CHEP_THEM = ("runtime", "scripts")


def dung_ban_sao_tron_vong(goc: Path, dich: Path) -> Path:
    import shutil  # noqa: PLC0415

    repo = GL.dung_ban_sao(goc, dich)
    for ten in THU_MUC_CHEP_THEM:
        nguon = Path(goc) / ten
        if nguon.is_dir() and not (repo / ten).exists():
            shutil.copytree(nguon, repo / ten, ignore=GL.BO_QUA_KHI_CHEP, symlinks=False)
    return repo


def chay_mot(ma: str, repo: Path, tu_cong: Optional[str] = None, den_cong: Optional[str] = None,
             **kw: Any) -> Dict[str, Any]:
    return TronVong(ma, repo, **kw).chay_tron_vong(tu_cong=tu_cong, den_cong=den_cong)


def doc_json_dau_ra(dong: List[str]) -> Dict[str, Any]:
    """Khối JSON trong đầu ra một công cụ: từ dòng «{» ĐẦU tới dòng «}» CUỐI — bỏ cảnh báo phông của md2docx ở trước và
    log ở sau (19/11/2026: matplotlib dựng bộ nhớ đệm phông lần đầu trên CI in INFO SAU khối JSON ⇒ bộ giả lập đọc hỏng
    kết quả dù bộ sinh đạt). Không có «{» ⇒ {}; JSON hỏng ⇒ ValueError."""
    dau = next((i for i, d in enumerate(dong) if d.strip() == "{"), None)
    if dau is None:
        return {}
    cuoi = max((i for i, d in enumerate(dong) if d.rstrip() == "}" and i >= dau), default=len(dong) - 1)
    return json.loads("\n".join(dong[dau:cuoi + 1]))
