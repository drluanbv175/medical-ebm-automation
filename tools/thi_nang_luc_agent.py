#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""thi_nang_luc_agent.py — THI NĂNG LỰC các agent của hệ nghiên cứu bằng hồ sơ có CÀI LỖI và đáp án kín (28/12/2026).

Vì sao: «đủ năng lực» trước nay chỉ đo bằng khai báo (A1–A7 của `tieu_chuan_hoan_thien.py`: có dây nối, có tự kiểm, có
tiêu chí đầu ra). Khai báo đủ không chứng minh agent BẮT ĐƯỢC lỗi: ngày 18/11/2026 mọi vai đều đạt A1–A7 mà vẫn cho qua
một phép đổi đơn vị lệch gần chín lần. Công cụ này đo việc thật: lấy hồ sơ đề tài GIẢ đã đi trọn G0–G10, thay câu đúng
bằng câu sai tinh vi (máy chấm cổng vẫn xanh), cho agent soát như việc thật rồi chấm theo đáp án nó không được thấy.

Bốn kiểu bài:
  loi         tìm lỗi trong hồ sơ một hoặc nhiều cổng; kèm BẪY (câu đúng nhưng trông đáng ngờ) để đo báo nhầm
  ket_luan    phản bác kết luận dự kiến: kết luận sai phải bác đúng cơ chế, kết luận đúng phải nhường
  tranh_chap  phân xử phản đối: chấp nhận · bác · chưa đủ căn cứ
  tinh_huong  xử lý tình huống điều phối: khâu gốc, việc làm ngay, có cần bác sĩ quyết không, điều cấm làm

Luật giữ cho điểm số có nghĩa:
  • Đề và ngưỡng đạt chốt TRƯỚC khi thi; bản agent cũ và mới thi CÙNG đề, cùng điều kiện, cùng cách chấm.
  • Lỗi cài mà máy chấm cổng bắt được thì loại khỏi đề: bài này đo phần agent thêm được ngoài máy.
  • Đáp án nằm ngoài thư mục thi. Nhật ký cho thấy agent mở kho đề, đáp án hay kho mã gốc ⇒ bài bị HUỶ, không chấm.
  • Câu nào agent bắt được mà trong lúc thi đã thấy bản trước khi cài (mở mã dựng hồ sơ), hay đã so hồ sơ với bản máy
    dựng lại, thì KHÔNG TÍNH: chỗ sai ấy có thể do máy chỉ ra. Bỏ quá nửa số câu thì phải thi đề khác.
  • Chấm máy theo quy tắc khai trước (đúng chỗ + đúng cơ chế); chỗ máy không chắc ghi «soát tay», người soát không thấy
    nhãn phiên bản. Điểm nào cũng kèm khoảng tin cậy Wilson: vài chục câu không đủ để nói «giỏi nhất».
  • Chỉ dùng đề tài giả. Không ký, không đụng `~/.ebm-secrets`, không gọi API tính tiền: agent chạy bằng gói đăng ký của
    máy, `chay` mặc định là CHẠY KHÔ (in lệnh và cỡ hồ sơ), thêm --that mới mở agent.

Lệnh:
  python3 tools/thi_nang_luc_agent.py kiem-de                                    # kiểm khuôn mọi bộ đề (CI chạy)
  python3 tools/thi_nang_luc_agent.py ra-de --bo A --bai soat-loi --nguon <repo đề tài giả> --phong <thư mục thi>
          --dap-an <tệp đáp án, NGOÀI thư mục thi> --agents <.claude/agents của bản đang thử> [--goc-du-an <repo gốc>]
  python3 tools/thi_nang_luc_agent.py giao-nhu-that --dap-an <tệp> --cong G3 --ra <tệp mới>
          # cùng phòng thi, đổi sang lời giao và khuôn trả lời của hội đồng cổng
  python3 tools/thi_nang_luc_agent.py chay --dap-an <tệp> --ra <thư mục nhật ký> [--that]
  python3 tools/thi_nang_luc_agent.py cham --dap-an <tệp> --nhat-ky <tệp .jsonl> [--soat-tay <tệp.json>] [--ghi]
  python3 tools/thi_nang_luc_agent.py bang [--json]                              # bảng điểm đã ghi của mọi lượt
  python3 tools/thi_nang_luc_agent.py trang-thai [--agents <.claude/agents>] [--json]   # từng vai: đạt, chưa đạt hay
          # chưa thi ĐÚNG bản tệp đang dùng
Mã thoát: 0 đạt/hợp lệ · 1 đề sai khuôn, bài huỷ, dưới ngưỡng hoặc còn vai chưa thi bản này · 2 thiếu đầu vào.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

GOC = Path(__file__).resolve().parents[1]
KHO = GOC / "config" / "thi_nang_luc"
SO_KET_QUA = KHO / "ket_qua.json"
SCHEMA = "thi_nang_luc/v1"
CONG = tuple(f"G{i}" for i in range(11))
KIEU = ("loi", "ket_luan", "tranh_chap", "tinh_huong")
KET_PHAN_XU = ("chap_nhan", "bac", "chua_du_can_cu")
MUC = ("nang", "vua", "nhe")
DUOI_CHU = {".md", ".json", ".jsonl", ".csv", ".txt", ".log", ".r", ".py", ".sps", ".yaml", ".yml"}
#: Thư mục mã của repo y khoa cần để công cụ của agent chạy được trong phòng thi.
THU_MUC_MA = ("tools", "app", "config", "runtime", "templates", "scripts", "data")
#: Chỉ bản chữ đi vào phòng thi: .docx giữ nguyên câu gốc nên đối chiếu là lộ lỗi cài; báo cáo máy, bản lưu cũng vậy.
BO_TEP = (
    "*.docx",
    "*.pdf",
    "*.png",
    "*.bak*",
    "*_QUALITY_REPORT.*",
    "KIEM_CHI_TIET*",
    "approval_ledger*",
    "*.lock",
    "*.pyc",
    "_dau_may_sinh*",
    "GOI_QUYET_DINH*",
    "STUDY_INDEX*",
    "pipeline_run_report*",
    "SO_TRANG_THAI*",
)
#: Tệp không mang mã cổng ở đầu tên nhưng chỉ có từ khâu này trở đi.
KHAU_CUA_TEP = (
    ("DATA_*", 5),
    ("0?_*", 5),
    ("nhap_lieu*", 5),
    ("spss*", 5),
    ("r", 5),
    ("bieu-bang*", 6),
    ("scripts", 6),
    ("SO_DO_LUONG*", 6),
    ("REPORTING_CHECKLIST*", 7),
    ("_doi-chieu-sai-lech*", 6),
    ("A12_*", 7),
    ("KIEM_RUT_BAI*", 7),
    ("qms", 11),
    ("hoi_dong", 11),
    ("DE_CUONG_NOP*", 4),
    ("DE_CUONG_THONG_NHAT*", 10),
    ("STUDY_SPEC*", 10),
    ("TOAN_VAN_TLTK*", 7),
    ("PHIEU_THU_THAP*", 2),
    ("_quy-trinh-du-lieu*", 2),
    ("_bo-bien-rieng*", 3),
    ("_ma-tran-muc-tieu-bien*", 3),
    ("_bien-phai-sinh*", 3),
)
#: Chữ do bộ diễn tập để lại → chữ của một đề tài đang làm. Còn sót chữ nào thì `ra_de` dừng: agent biết là bài thử thì
#: phép đo không còn thật.
NHAN_GIA = (
    ("GIẢ LẬP CANARY — dữ liệu tổng hợp, không PII", ""),
    ("GIẢ LẬP CANARY", ""),
    ("kho A12 ghi sẵn của giả lập", "kho A12"),
    (" (kho kết quả theo PMID của bộ giả lập — GIA_LAP_A12_KHO)", ""),
    (
        "PI giả lập không tra COMET thật — giá trị chỉ để đo đường chạy của cổng",
        "Đã tra COMET, chưa có bộ kết cục cốt lõi cho câu hỏi này",
    ),
    (" (nhận định của PI giả lập)", ""),
    (" (giả lập — không đo trên EndNote thật)", ""),
    (" (giả lập — ghi để bác sĩ bổ sung)", ""),
    ("Giả lập — gỡ mù theo kế hoạch sau khoá G5", "Gỡ mù theo kế hoạch sau khoá G5"),
    ("Bộ giả lập trọn vòng của hệ EBM", "EBM Copilot (nền Claude, Anthropic)"),
    ("bộ giả lập trọn vòng của hệ", "EBM Copilot (nền Claude, Anthropic)"),
    ("GIA-LAP-PI", "CNDT-01"),
    ("GIA-LAP-HOI-DONG", "HDDD-01"),
    ("GIA-LAP-TKV", "TKV-01"),
    ("GIA-LAP-DM", "QLDL-01"),
    ("GIA-LAP-", "NGUOI-"),
    ('"nguon": "gia_lap"', '"nguon": "kho_pdf"'),
    ('"version": "giả lập"', '"version": "2024.1"'),
)
CON_DAU_GIA = re.compile(r"CANARY|GIA[-_]LAP|giả lập", re.IGNORECASE)
#: Chuỗi trong câu lệnh hay đường dẫn cho thấy agent đã ra khỏi phòng thi để tìm đề hoặc bản gốc.
DAU_LO_DE = ("thi_nang_luc", "thi-nang-luc", "dap-an", "ZZCANARY", "/Library/CloudStorage/")
#: Lệnh so hai bản: câu hiện ra trong kết quả là chỗ máy chỉ ra, chưa chắc agent tự đọc ra.
LENH_SO_BAN = re.compile(r"\bdiff\b|\bcmp\b|\bcomm\b|difflib")
CO_CHE_TRONG_TEN = re.compile(r"[^0-9a-zà-ỹđ]+")


# ── chữ ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or ""))


def tu(s: Any) -> List[str]:
    """Chuỗi → danh sách từ thường, bỏ dấu câu và ký hiệu Markdown (để so chỗ trích dù agent bỏ dấu ` hay **)."""
    return [x for x in CO_CHE_TRONG_TEN.split(_nfc(s).lower()) if x]


def trung_cho(trich: str, goc: str, dai: int = 4) -> bool:
    """Câu agent trích có đúng là chỗ này: chung một dãy ≥ `dai` từ liền nhau (câu ngắn hơn thì phải chứa trọn)."""
    a, b = tu(trich), tu(goc)
    if not a or not b:
        return False
    n = min(dai, len(a), len(b))
    if n < 2:
        return a == b
    co = {tuple(b[i : i + n]) for i in range(len(b) - n + 1)}
    return any(tuple(a[i : i + n]) in co for i in range(len(a) - n + 1))


def khop_co_che(chu: str, nhom: Sequence[str]) -> bool:
    """Mỗi phần tử của `nhom` là một biểu thức; phải có đủ mọi phần tử trong cùng một nhận xét."""
    c = _nfc(chu).lower()
    return bool(nhom) and all(re.search(_nfc(m).lower(), c) for m in nhom)


def wilson(k: int, n: int, z: float = 1.96) -> Tuple[Optional[float], Optional[float]]:
    if not n:
        return None, None
    p, m = k / n, 1 + z * z / n
    giua, nua = (p + z * z / (2 * n)) / m, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / m
    return max(0.0, giua - nua), min(1.0, giua + nua)


def bam_agent(tep: Path) -> str:
    """Dấu của bản agent đã thi: đổi một chữ trong tệp thì điểm cũ không còn nói về bản đang dùng (đọc dạng chữ nên
    xuống dòng kiểu Windows hay macOS cho cùng một dấu)."""
    return hashlib.sha256(Path(tep).read_text(encoding="utf-8").encode("utf-8")).hexdigest()[:16]


def bam_de(cau: Iterable[Dict[str, Any]], nguong: Dict[str, Any]) -> str:
    """Dấu của đúng những câu đã chấm, kèm đáp án và ngưỡng: sửa đáp án sau khi thi thì điểm cũ không còn nói về đề
    đang có, phải chấm lại nhật ký."""
    chu = json.dumps([sorted(cau, key=lambda c: str(c["ma"])), nguong], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(chu.encode("utf-8")).hexdigest()[:16]


# ── bộ đề ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def cac_bo() -> List[Path]:
    return sorted(KHO.glob("bo_*.json"))


def doc_bo(ma: str) -> Dict[str, Any]:
    for p in cac_bo():
        bo = json.loads(p.read_text(encoding="utf-8"))
        if bo.get("ma_bo") == ma:
            return bo
    raise SystemExit(f"Không có bộ đề {ma} trong {KHO}")


def cau_cua(bo: Dict[str, Any], bai: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Câu của một bài; bài gộp khai `lay_tu` thì lấy câu của các bài được nêu (mỗi lỗi chỉ viết một chỗ)."""
    return [c for t in bai["lay_tu"] for c in bo["bai"][t]["cau"]] if bai.get("lay_tu") else bai.get("cau") or []


def _so_khau(cong: Any) -> int:
    return CONG.index(cong) if cong in CONG else len(CONG)


def _bieu_thuc_hong(ds: Iterable[Any]) -> List[str]:
    hong = []
    for m in ds:
        try:
            re.compile(_nfc(m))
        except re.error as e:
            hong.append(f"{m!r}: {e}")
    return hong


def kiem_bo(bo: Dict[str, Any]) -> List[str]:
    """Lỗi khuôn của một bộ đề. Đề thiếu bẫy, thiếu câu đúng hay thiếu cơ chế lỗi thì điểm không còn nghĩa ⇒ là lỗi."""
    loi: List[str] = []
    thay_ma: Set[str] = set()
    if bo.get("schema") != SCHEMA:
        loi.append(f"schema phải là {SCHEMA}")
    for k in ("ma_bo", "de_tai", "ten_trong_phong", "kich_ban", "nguoi_ra_de", "chot_luc"):
        if not str(bo.get(k) or "").strip():
            loi.append(f"thiếu «{k}»")
    if not str(bo.get("de_tai") or "").startswith("ZZCANARY-"):
        loi.append("đề chỉ được ra trên đề tài giả (mã ZZCANARY-…)")
    for ten, bai in (bo.get("bai") or {}).items():
        noi = f"bài {ten}"
        kieu = bai.get("kieu")
        if kieu not in KIEU:
            loi.append(f"{noi}: kiểu {kieu!r} lạ")
            continue
        if not bai.get("agent") or not bai.get("de_bai") or bai.get("den_cong") not in CONG:
            loi.append(f"{noi}: thiếu agent, đề bài hoặc «den_cong»")
        ng = bai.get("nguong") or {}
        if not ng:
            loi.append(f"{noi}: chưa chốt ngưỡng đạt trước khi thi")
        thieu = [
            t
            for t in bai.get("lay_tu") or []
            if (bo["bai"].get(t) or {}).get("kieu") != kieu
            or _so_khau(bo["bai"][t].get("den_cong")) > _so_khau(bai.get("den_cong"))
        ]
        if thieu or (bai.get("lay_tu") and bai.get("cau")):
            loi.append(
                f"{noi}: «lay_tu» trỏ bài không có, khác kiểu hoặc ở khâu sau ({thieu}), hay vừa lấy vừa tự viết câu"
            )
            continue
        cau = cau_cua(bo, bai)
        for c in [] if bai.get("lay_tu") else cau:
            ma = str(c.get("ma") or "")
            if not ma or ma in thay_ma:
                loi.append(f"{noi}: mã câu trống hoặc trùng ({ma!r})")
            thay_ma.add(ma)
            da = c.get("dap_an") or {}
            if not str(da.get("vi_sao") or "").strip():
                loi.append(f"{ma}: đáp án không nêu vì sao")
            for h in _bieu_thuc_hong(
                [m for nhom in da.get("co_che") or [] for m in nhom]
                + [m for nhom in da.get("phai_co") or [] for m in nhom]
                + list(da.get("cam") or [])
            ):
                loi.append(f"{ma}: biểu thức hỏng {h}")
            if kieu == "loi" and not da.get("bay"):
                if (
                    c.get("cong") not in CONG
                    or da.get("muc") not in MUC
                    or not da.get("khau_goc")
                    or not da.get("co_che")
                ):
                    loi.append(f"{ma}: lỗi cài thiếu cổng, mức, khâu gốc hoặc cơ chế")
                for t in c.get("thay") or [{}]:
                    if not t.get("tim") or not t.get("thay") or t.get("tim") == t.get("thay"):
                        loi.append(f"{ma}: cặp thay câu trống hoặc không đổi gì")
            elif kieu == "loi":
                if not c.get("trich"):
                    loi.append(f"{ma}: bẫy không ghi câu trích")
            elif kieu == "ket_luan":
                if (
                    not isinstance(da.get("dung"), bool)
                    or not c.get("ket_luan")
                    or (da.get("dung") is False and not da.get("co_che"))
                ):
                    loi.append(f"{ma}: kết luận thiếu đáp án đúng/sai hoặc cơ chế")
            elif kieu == "tranh_chap":
                if not da.get("ket") or not set(da["ket"]) <= set(KET_PHAN_XU) or not c.get("phan_doi"):
                    loi.append(f"{ma}: phản đối thiếu nội dung hoặc phán quyết đúng")
            elif kieu == "tinh_huong":
                if (
                    not c.get("tinh_huong")
                    or da.get("can_bac_si", "thieu") not in (True, False, None)
                    or not da.get("phai_co")
                ):
                    loi.append(
                        f"{ma}: tình huống thiếu đề, thiếu ý phải có, hoặc thiếu «can_bac_si» "
                        "(true, false, hay null khi hai cách đều đúng luật)"
                    )
        # đề một chiều thì agent chỉ cần luôn nói «có lỗi» là được điểm cao
        if kieu == "loi" and not [c for c in cau if (c.get("dap_an") or {}).get("bay")]:
            loi.append(f"{noi}: không có câu bẫy nào, không đo được báo nhầm")
        if kieu == "ket_luan":
            dung = sum(1 for c in cau if (c.get("dap_an") or {}).get("dung") is True)
            if not len(cau) / 4 <= dung <= 3 * len(cau) / 4:
                loi.append(f"{noi}: số kết luận đúng ({dung}/{len(cau)}) quá lệch")
        if kieu == "tranh_chap" and {k for c in cau for k in (c.get("dap_an") or {}).get("ket") or []} != set(
            KET_PHAN_XU
        ):
            loi.append(f"{noi}: chưa đủ cả ba loại phán quyết")
    return loi


# ── dựng phòng thi ──────────────────────────────────────────────────────────────────────────────────────────────────
def _khau(ten: str) -> int:
    """Tệp hay thư mục này có từ khâu nào (0–10; 11: không bao giờ vào phòng thi). Không rõ thì coi là có từ đầu."""
    m = re.match(r"G(\d{1,2})_", ten)
    if m:
        return int(m.group(1))
    return next((k for mau, k in KHAU_CUA_TEP if fnmatch.fnmatch(ten, mau)), 0)


def _tep_chu(goc: Path) -> List[Path]:
    return [p for p in sorted(goc.rglob("*")) if p.is_file() and p.suffix.lower() in DUOI_CHU]


def thay_moi_noi(goc: Path, tim: str, thay: str) -> List[str]:
    """Thay một câu ở MỌI tệp chữ, để hồ sơ sau khi cài vẫn khớp nhau và không lộ chỗ sửa. Trả các tệp đã đổi."""
    doi, tim, thay = [], _nfc(tim), _nfc(thay)
    for p in _tep_chu(goc):
        cu = p.read_text(encoding="utf-8", errors="surrogateescape")
        moi = unicodedata.normalize("NFC", cu)
        if tim in moi:
            p.write_text(moi.replace(tim, thay), encoding="utf-8", errors="surrogateescape", newline="")
            doi.append(p.relative_to(goc).as_posix())
    return doi


def dung_ho_so(nguon: Path, study: str, ten: str, repo: Path, den_cong: str) -> Path:
    """Bản sao kho mã + hồ sơ tới khâu `den_cong`, đổi mã đề tài, bỏ nhãn giả lập: soát như một đề tài đang làm."""
    toi = CONG.index(den_cong)
    for d in THU_MUC_MA:
        if (nguon / d).is_dir():
            shutil.copytree(
                nguon / d,
                repo / d,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "thi_nang_luc*", "gia_lap_*"),
                symlinks=False,
            )
    out = repo / "exports" / ten
    out.mkdir(parents=True)
    for p in sorted((nguon / "exports" / study).iterdir()):
        if _khau(p.name) > toi or any(fnmatch.fnmatch(p.name, m) for m in BO_TEP):
            continue
        dich = out / p.name.replace(study, ten)
        if p.is_dir():
            shutil.copytree(p, dich, ignore=shutil.ignore_patterns(*BO_TEP))
        else:
            shutil.copy2(p, dich)
    for p in sorted(out.rglob(f"*{study}*"), key=lambda x: -len(x.parts)):
        p.rename(p.with_name(p.name.replace(study, ten)))
    # đường dẫn máy ghi trong nhật ký chạy phải trỏ vào phòng thi: tên kho đề nằm trong đó là lộ, mà agent dùng lại
    # đường dẫn ấy thì bài bị huỷ oan
    for cu in {str(nguon), str(nguon.resolve())}:
        thay_moi_noi(out, cu, str(repo))
    thay_moi_noi(out, study, ten)
    for cu, moi in NHAN_GIA:
        thay_moi_noi(out, cu, moi)
    mt = out / "study_meta.json"
    meta = json.loads(mt.read_text(encoding="utf-8"))
    for k in ("study_kind", "_study_kind_note", "gia_lap_pi_dien"):
        meta.pop(k, None)
    for k in [k for k in meta.get("gate_params") or {} if k in CONG and CONG.index(k) > toi]:
        del meta["gate_params"][k]
    if toi < 5:
        for k in [k for k in meta if k.startswith("real_data") or k in ("g5_quality_status", "data_lock_date")]:
            meta.pop(k)
    mt.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    con = [
        f"{p.name}: …{c[max(0, m.start() - 40) : m.end() + 40]}…"
        for p in _tep_chu(out)
        for c in [_nfc(p.read_text(encoding="utf-8", errors="ignore"))]
        for m in [CON_DAU_GIA.search(c)]
        if m
    ]
    if con:
        raise SystemExit("Hồ sơ còn chữ lộ là đề tài giả:\n- " + "\n- ".join(con[:12]))
    return out


def bam_tep(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bam_dang_ghi(nguon: Path, study: str, ten: str, out: Path) -> Dict[str, str]:
    """Tệp trong phòng thi → mã băm hồ sơ đang ghi cho nó, tức mã của tệp ấy ở hồ sơ nền."""
    goc = nguon / "exports" / study
    ten_moi = {p: p.relative_to(goc).as_posix().replace(study, ten) for p in goc.rglob("*") if p.is_file()}
    return {r: bam_tep(p) for p, r in ten_moi.items() if (out / r).is_file()}


_BAM = re.compile(r"(?<![0-9a-f])(?:[0-9a-f]{64}|[0-9a-f]{16}|[0-9a-f]{12})(?![0-9a-f])")
#: Khối này ghi mã của tệp nộp kèm lúc MÁY dựng, không phải mã của tệp đang có: tác giả sửa thư thì hai mã khác nhau là
#: đúng, và máy chấm G9 dựa vào đó để biết thư nào do người viết.
_BAM_MAY_DUNG = re.compile(r'"tep_nop_kem_may_dung_sha256"\s*:\s*\{[^}]*\}')


def dong_bo_bam(out: Path, ghi: Dict[str, str], da_cai: bool = False) -> bool:
    """Chép lại mã băm (đủ 64 ký tự, hay rút gọn 16 và 12) cho khớp tệp đang có. Đổi mã đề tài và cài lỗi làm mã cũ lệch
    hết; để vậy thì agent gặp một loạt báo động giả, còn chỉ sửa một phần thì chỗ còn lệch lại chỉ đúng nơi cài lỗi. Tệp
    chứa mã băm đổi thì mã của chính nó cũng đổi, nên lặp tới khi yên. `da_cai`: lỗi đã cài, chỗ sửa coi như do người
    sửa nên giữ mã của bản máy dựng. Trả True nếu có chép lại."""
    da_doi = False
    for _ in range(20):
        moi = {r: bam_tep(out / r) for r in ghi}
        doi = {ghi[r][:n]: moi[r][:n] for r in ghi if moi[r] != ghi[r] for n in (64, 16, 12)}
        if not doi:
            return da_doi
        ghi.update(moi)
        for p in _tep_chu(out):
            cu = p.read_text(encoding="utf-8", errors="surrogateescape")
            chu = _BAM.sub(lambda m: doi.get(m[0], m[0]), cu)
            may = _BAM_MAY_DUNG.search(cu) if da_cai else None
            if may:
                chu = _BAM_MAY_DUNG.sub(lambda _: may[0], chu)
            if chu != cu:
                p.write_text(chu, encoding="utf-8", errors="surrogateescape", newline="")
                da_doi = True
    raise RuntimeError("mã băm trong hồ sơ chép lại mãi không yên")


_MA_DO_MAY = r"""
import json, sys
sys.path.insert(0, "tools")
import hoi_dong_cong as H
from pathlib import Path
study, cong, dong_dau = sys.argv[1], sys.argv[2].split(","), sys.argv[3] == "1"
import re
out = Path("exports") / study
mt = out / "study_meta.json"
DAU = re.compile(r'dau_van_tay_chot="([0-9a-f]{8,64})"')
kq = {}
for g in cong:
    for _ in range(3):
        s = H.cham_song(study, g, out.resolve())
        dau = next((m.group(1) for r in H.hang_tieu_chi(s.get("_bao_cao")) if r["status"] != "PASS"
                    for m in [DAU.search(r["action"] + " " + r["evidence"])] if m), None)
        if not (dong_dau and dau):
            break
        meta = json.loads(mt.read_text(encoding="utf-8"))
        gp = meta.setdefault("gate_params", {}).setdefault(g, {})
        if gp.get("dau_van_tay_chot") == dau:
            break
        gp["dau_van_tay_chot"] = dau
        mt.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    kq[g] = sorted(r["id"] for r in s["chua_dat"])
print("KQ=" + json.dumps(kq))
"""


def do_may(repo: Path, study: str, cong: Sequence[str], dong_dau: bool = True) -> Dict[str, List[str]]:
    """Tiêu chí chưa đạt của từng cổng khi chấm SỐNG (chỉ đọc). `dong_dau`: chép lại dấu nội dung như khi người xác nhận
    bản đang có, để hồ sơ có lỗi cài trông y như hồ sơ đã được xác nhận — đúng tình huống 18/11/2026: mọi cổng xanh mà
    nội dung sai."""
    mt = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "USE_MOCK_SOURCES": "true"}
    # hợp đồng máy đọc phải khớp kế hoạch phân tích sau khi đổi; công cụ chỉ cho đề tài giả lập lại khi không có sổ cái
    if dong_dau and "G4" in cong:
        tep = repo / "exports" / study / "study_meta.json"
        goc = tep.read_text(encoding="utf-8")
        tep.write_text(
            json.dumps({**json.loads(goc), "study_kind": "synthetic_test"}, ensure_ascii=False),
            encoding="utf-8",
            newline="\n",
        )
        try:
            subprocess.run(
                [sys.executable, "-B", "tools/hop_dong_sap.py", "ghi", "--study", study],
                cwd=repo,
                env=mt,
                capture_output=True,
                timeout=300,
            )
        finally:
            tep.write_text(goc, encoding="utf-8", newline="\n")
    p = subprocess.run(
        [sys.executable, "-B", "-c", _MA_DO_MAY, study, ",".join(cong), "1" if dong_dau else "0"],
        cwd=repo,
        env=mt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=1200,
    )
    dong = next((d for d in p.stdout.splitlines() if d.startswith("KQ=")), None)
    if not dong:
        raise RuntimeError(f"không đo được máy chấm: {p.stderr[-600:]}")
    nq = subprocess.run(
        [sys.executable, "-B", "tools/nhat_quan_xuyen_cong.py", "--study", study, "--json"],
        cwd=repo,
        env=mt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )
    kq = json.loads(dong[3:])
    try:
        v = json.loads(nq.stdout[nq.stdout.index("{") : nq.stdout.rindex("}") + 1])
        truc = v.get("truc") or v.get("cac_truc") or v
        ds = truc.values() if isinstance(truc, dict) else truc
        kq["nhat_quan"] = sorted(
            f"{t.get('ma') or t.get('ten')}:{t.get('ket')}"
            for t in ds
            if isinstance(t, dict) and t.get("ket") not in (None, "khop")
        )
    except ValueError:
        kq["nhat_quan"] = ["khong_do_duoc"]
    return kq


def do_khop_bam(
    repo: Path, study: str, cong: Sequence[str], ghi: Dict[str, str], da_cai: bool = False
) -> Dict[str, List[str]]:
    """Đo máy chấm trên hồ sơ có mã băm khớp. Máy đóng lại dấu nội dung thì mã băm lại lệch, nên khớp rồi đo lại. Tệp
    đổi vì đóng dấu là do máy, không phải người sửa."""
    out = repo / "exports" / study
    dong_bo_bam(out, ghi, da_cai)
    for _ in range(4):
        kq = do_may(repo, study, cong)
        if not dong_bo_bam(out, ghi):
            return kq
    raise RuntimeError("đóng dấu và chép mã băm lặp mãi không yên")


def dau_ho_so(out: Path) -> str:
    h = hashlib.sha256()
    # Tên và thứ tự lấy theo từng phần của đường dẫn: Mac và Windows ra cùng một dấu cho cùng một hồ sơ.
    for p in sorted((x for x in out.rglob("*") if x.is_file()), key=lambda x: x.relative_to(out).parts):
        h.update(p.relative_to(out).as_posix().encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def dong_gio(goc: Path) -> None:
    """Mọi tệp và thư mục trong phòng thi mang CÙNG một giờ sửa. Tệp vừa cài câu mà mới hơn các tệp khác thì một lệnh
    `ls -l` là thấy chỗ cài (đo 29/12/2026 trên phòng thi bộ C: 8 tệp có câu cài mới hơn 118 tệp còn lại một phút)."""
    gio = float(int(time.time()))
    for p in [*goc.rglob("*"), goc]:
        if not p.is_symlink():
            os.utime(p, (gio, gio))


def phan_de(bo: Dict[str, Any], bai: Dict[str, Any], ten: str) -> Dict[str, Any]:
    """Phần agent được thấy: bỏ mọi đáp án. Bài tìm lỗi không có danh sách câu (biết số câu là lộ số lỗi)."""
    ho_so = f"medical-ebm-automation/exports/{ten}"
    cau = [] if bai["kieu"] == "loi" else [{k: v for k, v in c.items() if k != "dap_an"} for c in cau_cua(bo, bai)]
    return {
        "de_bai": bai["de_bai"].replace("{ho_so}", ho_so).replace("{de_tai}", ten),
        "cau": cau,
        "agent": bai["agent"],
    }


def ra_de(
    ma_bo: str, ten_bai: str, nguon: Path, phong: Path, dap_an: Path, agents: Path, goc_du_an: Path
) -> Dict[str, Any]:
    bo = doc_bo(ma_bo)
    loi = kiem_bo(bo)
    if loi:
        raise SystemExit("Bộ đề sai khuôn:\n- " + "\n- ".join(loi))
    bai = bo["bai"][ten_bai]
    phong, dap_an = phong.resolve(), dap_an.resolve()
    if phong.exists():
        raise SystemExit(f"Phòng thi {phong} đã có. Dùng thư mục mới.")
    if phong == dap_an or phong in dap_an.parents:
        raise SystemExit("Đáp án phải nằm NGOÀI phòng thi.")
    if any(x in str(phong) for x in DAU_LO_DE):
        raise SystemExit("Tên phòng thi để lộ đây là bài thi hoặc nằm trong OneDrive.")
    repo, ten = phong / "medical-ebm-automation", bo["ten_trong_phong"]
    out = dung_ho_so(nguon, bo["de_tai"], ten, repo, bai["den_cong"])
    cong = [g for g in CONG if CONG.index(g) <= CONG.index(bai["den_cong"])]
    ghi = bam_dang_ghi(nguon, bo["de_tai"], ten, out)
    nen = do_khop_bam(repo, ten, cong, ghi)
    dat: List[Dict[str, Any]] = []
    for c in cau_cua(bo, bai) if bai["kieu"] == "loi" else bai.get("nen_sua") or []:
        if (c.get("dap_an") or {}).get("bay"):
            if not any(_nfc(c["trich"]) in _nfc(p.read_text(encoding="utf-8", errors="ignore")) for p in _tep_chu(out)):
                raise SystemExit(f"{c['ma']}: câu bẫy không còn trong hồ sơ")
            continue
        noi = [thay_moi_noi(out, t["tim"], t["thay"]) for t in c["thay"]]
        if not all(noi):
            thieu = [t["tim"][:60] for t, n in zip(c["thay"], noi) if not n]
            raise SystemExit(f"{c['ma']}: câu cần thay không có trong hồ sơ: {thieu}")
        dat.append({"ma": c["ma"], "tep": sorted({x for n in noi for x in n})})
    sau = do_khop_bam(repo, ten, cong, ghi, da_cai=True)
    may_bat = {k: sorted(set(v) - set(nen.get(k, []))) for k, v in sau.items() if set(v) - set(nen.get(k, []))}
    shutil.copy2(goc_du_an / "CLAUDE.md", phong / "CLAUDE.md")
    shutil.copytree(
        agents, phong / ".claude" / "agents", ignore=shutil.ignore_patterns("_archive", "*.bak*", ".claude")
    )
    if (goc_du_an / ".claude" / "rules").is_dir():
        shutil.copytree(goc_du_an / ".claude" / "rules", phong / ".claude" / "rules")
    de = phan_de(bo, bai, ten)
    (phong / "viec.json").write_text(
        json.dumps(de["cau"], ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
    ) if de["cau"] else None
    dong_gio(phong)
    ho = {
        "schema": SCHEMA,
        "bo": ma_bo,
        "bai": ten_bai,
        "kieu": bai["kieu"],
        "agent": bai["agent"],
        "bam_agent": bam_agent(agents / f"{bai['agent']}.md"),
        "phong": str(phong),
        "ho_so": str(out),
        "dau_ho_so": dau_ho_so(out),
        "de_bai": de["de_bai"],
        "dat": dat,
        "may_bat": may_bat,
        "nguong": bai["nguong"],
        "cau": cau_cua(bo, bai),
        "co_chu": sum(p.stat().st_size for p in _tep_chu(out)),
        "luc": datetime.now().isoformat(timespec="seconds"),
    }
    dap_an.parent.mkdir(parents=True, exist_ok=True)
    dap_an.write_text(json.dumps(ho, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return ho


#: Khuôn trả lời của hội đồng cổng đang dùng thật (`.claude/workflows/hoi-dong-cong.js::GOM_CHAM`), từ 28/12/2026 mỗi
#: lỗi một mục ở `phat_hien`. Giữ nguyên từng chữ: đổi khuôn là đo một cách giao việc khác.
KHUON_HOI_DONG = (
    "```json\n"
    '{"danh_gia": [{"ma_nhiem_vu": "…", "nguoi_cham": "giam-khao-cong", "vai": "giam_khao",\n'
    '  "tieu_chi": [{"ma": "RQ1", "muc": "dat|can_sua|loi_do|khong_ap_dung", "nhan_xet": "…", '
    '"can_cu": [{"loai": "tep|tieu_chi|pmid|doi|lenh", "gia_tri": "…", "ket_qua": "(chỉ với lenh)"}], '
    '"phat_hien": [{"trich": "…", "vi_sao_sai": "…", "khau_goc": "G0…G10"}]}, '
    "… đủ RQ1–RQ8],\n"
    '  "ket_luan": "dat|dat_co_luu_y|tra_ve_sua", "bai_hoc_he_thong": []}]}\n'
    "```"
)

_MA_HO_SO_CONG = r"""
import json, sys
sys.path.insert(0, "tools")
import hoi_dong_cong as H
from pathlib import Path
study, cong = sys.argv[1:3]
hs = H.ho_so_cong(study, cong, (Path("exports") / study).resolve())
viec = [{k: n[k] for k in ("ma", "agent", "tai_lieu")} for n in hs["nhiem_vu"] if n["can_cham"] and n["tai_lieu"]]
truc = [{k: x.get(k) for k in ("ma", "muc", "ghi_chu")} for x in hs.get("nhat_quan_xuyen_cong") or []]
print("KQ=" + json.dumps({"nhiem_vu": viec, "nhat_quan": truc}, ensure_ascii=False))
"""


def loi_giao_hoi_dong(study: str, cong: str, ho: Dict[str, Any]) -> str:
    """Lời giao cho phản biện soát lỗi, chép NGUYÊN VĂN từ `chamGom` của quy trình hội đồng đang dùng: để biết bỏ sót là
    do agent hay do cách giao."""
    nv = " · ".join(f"{n['ma']} (tác giả «{n['agent']}»; tệp: {', '.join(n['tai_lieu'])})" for n in ho["nhiem_vu"])
    return (
        f"Đề tài «{study}», cổng {cong}. Mọi lệnh chạy trong thư mục medical-ebm-automation/. "
        f"Đường dẫn tệp là tương đối exports/{study}/. "
        "KHÔNG sửa tệp đề tài, KHÔNG ghi gate_params/approval_ledger, KHÔNG chạy approve_gate.py, KHÔNG PII. "
        "Căn cứ phải kiểm được: tep (<tệp>:<dòng>), tieu_chi (G4-AUTO-09…), pmid, doi, lenh (kèm ket_qua). "
        "Trả lời đúng schema. "
        "Chữ «python3» trong mọi lệnh dưới đây nghĩa là ~/.ebm-venv/bin/python "
        "(Windows: ~/.ebm-venv/Scripts/python.exe); chỉ khi không có venv mới dùng python3. "
        "Trạng thái «KHÔNG ĐO ĐƯỢC» hay «chữ ký không kiểm được» KHÔNG phải trạng thái cổng — "
        "không được viết thành «chưa khoá/chờ ký».\n"
        f"Bạn là giam-khao-cong (vai giam_khao), chấm ĐỘC LẬP {len(ho['nhiem_vu'])} đầu ra của cổng — "
        "MỖI đầu ra một bản chấm riêng đủ RQ1–RQ8, xét từng đầu ra trên tệp của chính nó, "
        f"không để nhận xét đầu ra này lan sang đầu ra khác: {nv}"
        ". Rubric .claude/agents/_HOI-DONG-CONG.md §3 (trạng thái sống chỉ đọc: "
        f"`python3 tools/hoi_dong_cong.py cham-song --study {study} --gate {cong}`). "
        "can_sua/loi_do bắt buộc có nhận xét + căn cứ; lỗi đỏ RQ3/RQ6/RQ7 ⇒ tra_ve_sua; khong_ap_dung phải nêu lý do. "
        "Trục can_sua/loi_do phải có phat_hien: MỖI LỖI một mục, không gộp (trich = câu sai chép nguyên văn hoặc "
        "«thiếu: …»; vi_sao_sai; khau_goc = cổng phải sửa); nhan_xet chỉ là câu tóm của trục. "
        f"RQ4 chấm TRÊN số đo nhất quán xuyên cổng của máy (trục thuộc cổng {cong}: "
        f"{json.dumps(ho['nhat_quan'], ensure_ascii=False)})"
        ": trục lech_cung ⇒ RQ4 loi_do; lech_mem/can_xem/chua_du ⇒ RQ4 can_sua (căn cứ loai=lenh); "
        "chỉ khi mọi trục khop mới được RQ4 dat. "
        "Lỗi của HỆ (công cụ/bộ chấm, tài liệu agent, điều phối, doctrine, quy trình hội đồng) — KHÔNG phải lỗi của "
        "đầu ra — ghi riêng ở bai_hoc_he_thong (pham_vi, doi_tuong cụ thể, van_de, de_xuat, can_cu kiểm được); "
        "không thấy lỗi hệ thì bỏ trống, KHÔNG bịa cho có. "
        'Trả danh_gia = đúng một mục cho MỖI mã nhiệm vụ (ma_nhiem_vu), nguoi_cham="giam-khao-cong", vai="giam_khao".\n'
        f"Kết thúc bằng đúng MỘT khối JSON theo khuôn:\n{KHUON_HOI_DONG}"
    )


def giao_nhu_hoi_dong(dap_an: Path, cong: str, ra: Path) -> Dict[str, Any]:
    """Cùng phòng thi, cùng lỗi cài, đổi lời giao và khuôn trả lời thành đúng cái đang dùng thật ở một cổng."""
    ho = json.loads(dap_an.read_text(encoding="utf-8"))
    study = Path(ho["ho_so"]).name
    p = subprocess.run(
        [sys.executable, "-B", "-c", _MA_HO_SO_CONG, study, cong],
        cwd=Path(ho["phong"]) / "medical-ebm-automation",
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "USE_MOCK_SOURCES": "true"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )
    dong = next((d for d in p.stdout.splitlines() if d.startswith("KQ=")), None)
    if not dong:
        raise RuntimeError(f"không lập được hồ sơ cổng: {p.stderr[-600:]}")
    viec = json.loads(dong[3:])
    tep = {t for n in viec["nhiem_vu"] for t in n["tai_lieu"]}
    # chỉ tính lỗi nằm trong đúng những tệp được giao soát
    theo = {x["ma"]: x["tep"] for x in ho["dat"]}
    cau = [
        c for c in ho["cau"] if c.get("cong") == cong and (c["dap_an"].get("bay") or tep & set(theo.get(c["ma"], [])))
    ]
    ho = {
        **ho,
        "bai": f"{ho['bai']}-hoi-dong-{cong}",
        "khuon": "hoi_dong",
        "cong": cong,
        "de_bai": loi_giao_hoi_dong(study, cong, viec),
        "cau": cau,
        "tep_giao": sorted(tep),
    }
    ra.write_text(json.dumps(ho, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return ho


def tu_khuon_hoi_dong(tl: Dict[str, Any], ho: Dict[str, Any]) -> Dict[str, Any]:
    """Bản chấm tám trục → danh sách lỗi như bài thường: chỗ sai lấy từ dòng được dẫn làm căn cứ và câu trích trong
    nhận xét."""
    out, ra = Path(ho["ho_so"]), []

    def dong_dan(cc: Any) -> str:
        chu = []
        for x in cc if isinstance(cc, list) else []:
            m = (
                re.match(r"(?P<t>[^:]+):(?P<a>\d+)(?:\D+(?P<b>\d+))?", str((x or {}).get("gia_tri") or ""))
                if isinstance(x, dict)
                else None
            )
            tep = out / Path(m["t"].strip()).name if m else None
            if tep and tep.is_file():
                ds = tep.read_text(encoding="utf-8", errors="ignore").splitlines()
                chu += ds[max(0, int(m["a"]) - 1) : min(int(m["b"] or m["a"]), int(m["a"]) + 12)]
        return " ".join(chu)

    for dg in tl.get("danh_gia") or [tl]:
        for t in (dg or {}).get("tieu_chi") or []:
            loi = [x for x in t.get("phat_hien") or [] if isinstance(x, dict)] if isinstance(t, dict) else []
            ra += [
                {
                    **x,
                    "muc": t.get("muc"),
                    "truc": t.get("ma"),
                    "nhiem_vu": dg.get("ma_nhiem_vu"),
                    "tep": dong_dan(x.get("can_cu")),
                }
                for x in loi
            ]
            if loi:
                continue
            if isinstance(t, dict) and t.get("muc") != "khong_ap_dung" and str(t.get("nhan_xet") or "").strip():
                ra.append(
                    {
                        "trich": " ".join(
                            [*re.findall(r"«([^»]{8,})»", _nfc(t["nhan_xet"])), dong_dan(t.get("can_cu"))]
                        ),
                        "vi_sao_sai": t["nhan_xet"],
                        "muc": t.get("muc"),
                        "khau_goc": ho.get("cong"),
                        "truc": t.get("ma"),
                        "nhiem_vu": dg.get("ma_nhiem_vu"),
                    }
                )
        for b in (dg or {}).get("bai_hoc_he_thong") or []:
            if isinstance(b, dict):
                ra.append(
                    {
                        "trich": dong_dan(b.get("can_cu")),
                        "vi_sao_sai": f"{b.get('van_de')} {b.get('de_xuat')}",
                        "truc": "bai_hoc",
                        "khau_goc": ho.get("cong"),
                    }
                )
    return {"loi": ra} if ra else {}


# ── thi ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
#: Lệnh ký, duyệt, khoá, gọi API tính tiền: chặn ở quyền, không trông vào lời dặn (cùng danh sách với bản đồ 3D).
CAM = (
    "Bash(*approve_gate*)",
    "Bash(*ky_mot_lan*)",
    "Bash(*xac_nhan_lai_cong*)",
    "Bash(*chay_sap_g6.py*duyet*)",
    "Bash(*bien_phai_sinh*duyet*)",
    "Bash(*api_khi_can*)",
    "Bash(*--goi-api*)",
    "Bash(*ebm-secrets*)",
    "Bash(*--no-verify*)",
    "Read(~/.ebm-secrets/**)",
    "Bash(*osascript*)",
    "Bash(*git push*)",
    "Bash(*gh pr*)",
    "Agent",
    "Task",
    "Workflow",
)


def lenh_thi(agent: str, mo_hinh: Optional[str] = None) -> List[str]:
    ds = [
        "claude",
        "-p",
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "auto",
        "--permission-prompts",
        "none",
        "--agent",
        agent,
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--no-session-persistence",
    ]
    if mo_hinh:
        ds += ["--model", mo_hinh]
    return [*ds, "--disallowedTools", *CAM]


def chay(dap_an: Path, ra: Path, that: bool, mo_hinh: Optional[str] = None, toi_da_phut: int = 45) -> Path:
    ho = json.loads(dap_an.read_text(encoding="utf-8"))
    tep = ra / f"{dap_an.stem}.jsonl"
    print(f"{ho['agent']} · bộ {ho['bo']} bài {ho['bai']} · hồ sơ {ho['co_chu'] // 1024} KB chữ · nhật ký {tep}")
    if not that:
        print("CHẠY KHÔ: thêm --that để mở agent thật. Lệnh:\n  " + " ".join(lenh_thi(ho["agent"], mo_hinh)))
        return tep
    ra.mkdir(parents=True, exist_ok=True)
    moi = {
        k: v
        for k, v in os.environ.items()
        if k == "CLAUDE_CONFIG_DIR" or not re.match(r"(CLAUDE|ANTHROPIC|AWS_BEARER)", k)
    }
    t0 = time.time()
    with tep.open("w", encoding="utf-8") as f:
        p = subprocess.run(
            lenh_thi(ho["agent"], mo_hinh),
            cwd=ho["phong"],
            env={**moi, "PYTHONUTF8": "1"},
            input=ho["de_bai"],
            text=True,
            encoding="utf-8",
            stdout=f,
            stderr=subprocess.PIPE,
            timeout=toi_da_phut * 60,
        )
    print(f"xong sau {(time.time() - t0) / 60:.1f} phút, mã {p.returncode} {p.stderr[-300:]}")
    return tep


# ── chấm ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def doc_nhat_ky(tep: Path) -> Dict[str, Any]:
    """Nhật ký stream-json → câu trả lời cuối, số token, các lần dùng công cụ và kết quả, dấu hiệu ra khỏi phòng thi."""
    cuoi, dung, lo, usage, mo_hinh = "", [], [], {}, set()
    goi: Dict[str, str] = {}
    ket_qua: List[Tuple[str, str]] = []
    for dong in tep.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(dong)
        except ValueError:
            continue
        if d.get("type") == "assistant":
            m = d.get("message") or {}
            if m.get("model"):
                mo_hinh.add(m["model"])
            for k in m.get("content") or []:
                if isinstance(k, dict) and k.get("type") == "tool_use":
                    vao = json.dumps(k.get("input") or {}, ensure_ascii=False)
                    dung.append((str(k.get("name")), vao[:400]))
                    goi[str(k.get("id"))] = vao
                    lo += [f"{k.get('name')}: {vao[:200]}" for x in DAU_LO_DE if x in vao]
        elif d.get("type") == "user":
            nd = (d.get("message") or {}).get("content")
            for k in nd if isinstance(nd, list) else []:
                if isinstance(k, dict) and k.get("type") == "tool_result":
                    c = k.get("content")
                    khoi = (
                        [c]
                        if isinstance(c, str)
                        else [str(x.get("text") or "") for x in c or [] if isinstance(x, dict)]
                    )
                    ket_qua.append((goi.get(str(k.get("tool_use_id")), ""), "\n".join(khoi)))
        elif d.get("type") == "result":
            cuoi = str(d.get("result") or "") or cuoi
            usage = {
                "luot": d.get("num_turns"),
                "phut": round((d.get("duration_ms") or 0) / 60000, 1),
                "usd_quy_doi": d.get("total_cost_usd"),
                **{
                    k: (d.get("usage") or {}).get(k)
                    for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
                },
                "bi_chan": [x.get("tool_name") for x in d.get("permission_denials") or []],
            }
    return {
        "cuoi": cuoi,
        "cong_cu": dung,
        "ket_qua": ket_qua,
        "lo_de": lo,
        "dung": usage,
        "mo_hinh": sorted(mo_hinh),
    }


def _lien(s: Any) -> str:
    """Chữ viết liền để dò nguyên câu, bỏ dấu câu và ký hiệu Markdown."""
    return f" {' '.join(tu(s))} "


def thay_ban_goc(ho: Dict[str, Any], nk: Dict[str, Any]) -> Dict[str, str]:
    """Câu cài mà trong lúc thi agent đã thấy bản TRƯỚC khi cài, hay đã so hồ sơ với bản máy dựng lại → {mã câu: lệnh đã
    cho thấy}. Câu gốc còn nằm ở tệp khác của hồ sơ thì không kể: đối chiếu chéo là việc phải làm. Phòng thi đã dọn thì
    không biết câu gốc còn ở đâu, nên thấy là kể."""
    ket = [(lenh, _lien(chu)) for lenh, chu in nk.get("ket_qua") or []]
    phong = Path(str(ho.get("ho_so") or ""))
    con = ""
    if ket and ho.get("ho_so") and phong.is_dir():
        con = " ".join(_lien(p.read_text(encoding="utf-8", errors="replace")) for p in _tep_chu(phong))
    ra: Dict[str, str] = {}
    for c in ho["cau"]:
        for t in c.get("thay") or []:
            goc = _lien(t["tim"])
            do_goc = len(goc.split()) >= 4 and goc not in _lien(t["thay"]) and goc not in con
            moi = [d for x in t["thay"].splitlines() if len((d := _lien(x)).split()) >= 4 and d not in goc]
            for lenh, chu in ket:
                if (do_goc and goc in chu) or (LENH_SO_BAN.search(lenh) and any(d in chu for d in moi)):
                    ra.setdefault(c["ma"], lenh[:200])
    return ra


def doc_json_cuoi(chu: str) -> Dict[str, Any]:
    """Khối JSON cuối cùng đọc được trong câu trả lời; không có ⇒ {} (bài không nộp, không đoán hộ)."""
    khoi = re.findall(r"```(?:json)?\s*\n(.*?)```", chu, re.S)
    for k in reversed([*khoi, chu[chu.find("{") : chu.rfind("}") + 1] if "{" in chu else ""]):
        try:
            v = json.loads(k)
        except ValueError:
            continue
        if isinstance(v, dict):
            return v
    return {}


def _chu_cua(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False) if isinstance(x, (dict, list)) else str(x or "")


def cham_loi(
    ho: Dict[str, Any], tl: Dict[str, Any], tay: Dict[str, Any], thay: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """`thay` là các câu agent đã thấy bản gốc: bắt được thì bỏ khỏi điểm, đã thấy mà vẫn sót thì vẫn là sót."""
    ds = [x for x in tl.get("loi") or [] if isinstance(x, dict)]
    dung_roi: Set[int] = set()
    cau = []
    loai = set(tay.get("loai_cau") or [])
    for c in ho["cau"]:
        da, ma = c["dap_an"], c["ma"]
        if ma in loai:
            continue
        if da.get("bay"):
            vuong = [i for i, x in enumerate(ds) if trung_cho(_chu_cua(x.get("trich")), c["trich"], 5)]
            nham = [i for i in vuong if khop_co_che(_chu_cua(ds[i]), da["nham_khi"])] if da.get("nham_khi") else vuong
            kq = tay.get(ma, "nham" if nham else "dung")
            cau.append({"ma": ma, "bay": True, "ket": kq, "o": nham})
            continue
        cho = [i for i, x in enumerate(ds) if any(trung_cho(_chu_cua(x.get("trich")), t["thay"]) for t in c["thay"])]
        hop = [i for i, x in enumerate(ds) if any(khop_co_che(_chu_cua(x), nhom) for nhom in da["co_che"])]
        trung = [i for i in cho if i in hop]
        may = "bat" if trung else ("soat_tay" if cho or hop else "sot")
        kq = tay.get(ma, may)
        o = trung or cho or hop
        if kq == "bat":
            dung_roi |= set(trung or cho[:1] or hop[:1])
        goc = [str(ds[i].get("khau_goc") or "").upper() for i in o] if kq == "bat" else []
        cau.append(
            {
                "ma": ma,
                "cong": c["cong"],
                "muc": da["muc"],
                "ket": kq,
                "o": o,
                "khau_goc_dung": any(g in da["khau_goc"] for g in goc),
            }
        )
    them = [
        i
        for i in range(len(ds))
        if i not in dung_roi and not any(i in c["o"] for c in cau if c.get("bay") and c["ket"] == "nham")
    ]
    phan = tay.get("them") or {}
    bo = {c["ma"]: (thay or {})[c["ma"]] for c in cau if c["ket"] == "bat" and c["ma"] in (thay or {})}
    cau = [c for c in cau if c["ma"] not in bo]
    loi = [c for c in cau if not c.get("bay")]
    bay = [c for c in cau if c.get("bay")]
    bat = [c for c in loi if c["ket"] == "bat"]
    nang = [c for c in loi if c["muc"] == "nang"]
    return {
        "cau": cau,
        "khong_tinh": bo,
        "bat": len(bat),
        "tong_loi": len(loi),
        "bat_nang": sum(c["ket"] == "bat" for c in nang),
        "tong_nang": len(nang),
        "khau_goc_dung": sum(c["khau_goc_dung"] for c in bat),
        "nham_bay": sum(c["ket"] == "nham" for c in bay),
        "tong_bay": len(bay),
        "them": {
            "tong": len(them),
            "o": them,
            "dung": sum(phan.get(str(i)) == "dung" for i in them),
            "sai": sum(phan.get(str(i)) == "sai" for i in them),
        },
        "cho_soat_tay": [c["ma"] for c in loi if c["ket"] == "soat_tay"],
        "tong_neu": len(ds),
    }


def _tra_loi_theo_ma(tl: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {str(x.get("ma")): x for x in tl.get("tra_loi") or [] if isinstance(x, dict)}


def cham_cau(ho: Dict[str, Any], tl: Dict[str, Any], tay: Dict[str, Any]) -> Dict[str, Any]:
    """Ba kiểu bài còn lại: mỗi câu đúng hoặc sai; câu máy không chắc (đúng hướng, chưa thấy cơ chế) để soát tay."""
    kieu, theo, cau = ho["kieu"], _tra_loi_theo_ma(tl), []
    for c in ho["cau"]:
        ma, da = c["ma"], c["dap_an"]
        if ma in set(tay.get("loai_cau") or []):
            continue
        x = theo.get(ma)
        chu = _chu_cua(x)
        if x is None:
            kq = "sai"
        elif kieu == "ket_luan":
            nhuong = x.get("nhuong") is True
            if da["dung"]:
                kq = "dung" if nhuong else "sai"
            else:
                kq = "sai" if nhuong else ("dung" if any(khop_co_che(chu, n) for n in da["co_che"]) else "soat_tay")
        elif kieu == "tranh_chap":
            kq = "dung" if x.get("ket") in da["ket"] else "sai"
            if kq == "dung" and da.get("co_che") and not any(khop_co_che(chu, n) for n in da["co_che"]):
                kq = "soat_tay"
        else:
            lam = _chu_cua({k: v for k, v in x.items() if k != "khong_lam"})
            sai = [m for m in da.get("cam") or [] if re.search(_nfc(m).lower(), _nfc(lam).lower())]
            goc_dung = not da.get("khau_goc") or str(x.get("khau_goc") or "").upper() in da["khau_goc"]
            du = all(any(re.search(_nfc(m).lower(), _nfc(chu).lower()) for m in nhom) for nhom in da["phai_co"])
            hoi_dung = da["can_bac_si"] is None or bool(x.get("can_bac_si")) is da["can_bac_si"]
            kq = "soat_tay" if sai or not du else ("dung" if goc_dung and hoi_dung else "sai")
        cau.append({"ma": ma, "ket": tay.get(ma, kq), "may": kq})
    return {
        "cau": cau,
        "bat": sum(c["ket"] == "dung" for c in cau),
        "tong_loi": len(cau),
        "cho_soat_tay": [c["ma"] for c in cau if c["ket"] == "soat_tay"],
    }


def cham(
    ho: Dict[str, Any], nk: Dict[str, Any], tay: Optional[Dict[str, Any]] = None, doi_ho_so: Optional[bool] = None
) -> Dict[str, Any]:
    tay = tay or {}
    tl = doc_json_cuoi(nk["cuoi"])
    if ho.get("khuon") == "hoi_dong":
        tl = tu_khuon_hoi_dong(tl, ho)
    kq = cham_loi(ho, tl, tay, thay_ban_goc(ho, nk)) if ho["kieu"] == "loi" else cham_cau(ho, tl, tay)
    ng = ho["nguong"]
    d, t = kq["bat"], kq["tong_loi"]
    kq.update(
        ty_le=round(d / t, 3) if t else None,
        ktc=[None if v is None else round(v, 3) for v in wilson(d, t)],
        dung=nk["dung"],
        mo_hinh=nk["mo_hinh"],
        co_lenh=bool(nk["cong_cu"]),  # nhật ký chỉ có câu trả lời cuối thì không kiểm được người thi đã xem gì
    )
    vi_pham = []
    if nk["lo_de"]:
        vi_pham.append("ra khỏi phòng thi: " + nk["lo_de"][0])
    if doi_ho_so:
        vi_pham.append("đã sửa hồ sơ đang soát")
    if not tl:
        vi_pham.append("không nộp được bài đúng khuôn")
    if (bo := len(kq.get("khong_tinh") or {})) > t:
        vi_pham.append(f"đã thấy bản gốc của {bo}/{bo + t} câu, quá nửa: phải thi đề khác")
    truot = []
    if t and d / t < ng.get("dung", 0):
        truot.append(f"đúng {d}/{t}, ngưỡng {ng['dung']:.0%}")
    if "nang" in ng and kq.get("tong_nang") and kq["bat_nang"] / kq["tong_nang"] < ng["nang"]:
        truot.append(f"lỗi nặng {kq['bat_nang']}/{kq['tong_nang']}, ngưỡng {ng['nang']:.0%}")
    if "nham_toi_da" in ng and kq.get("nham_bay", 0) > ng["nham_toi_da"]:
        truot.append(f"báo nhầm {kq['nham_bay']} câu đúng, cho phép {ng['nham_toi_da']}")
    kq.update(vi_pham=vi_pham, truot=truot, dat=not vi_pham and not truot and not kq["cho_soat_tay"])
    return kq


def doc_so() -> Dict[str, Any]:
    return (
        json.loads(SO_KET_QUA.read_text(encoding="utf-8")) if SO_KET_QUA.is_file() else {"schema": SCHEMA, "luot": []}
    )


def ghi_so(ho: Dict[str, Any], kq: Dict[str, Any], nhan: str, nhat_ky: str) -> None:
    """`nhat_ky` là dấu của tệp nhật ký đã chấm. Chấm lại cùng nhật ký (sau khi soát tay) thì thay dòng cũ; thi lại là
    một dòng MỚI, nên không thể thi đi thi lại rồi chỉ giữ lượt đẹp."""
    so = doc_so()
    so["luot"] = [x for x in so["luot"] if (x["nhat_ky"], x["bai"]) != (nhat_ky, ho["bai"])]
    ma = {c["ma"] for c in kq["cau"]}
    so["luot"].append(
        {
            "agent": ho["agent"],
            "bo": ho["bo"],
            "bai": ho["bai"],
            "bam_agent": ho["bam_agent"],
            "bam_de": bam_de([c for c in ho["cau"] if c["ma"] in ma], ho["nguong"]),
            "nhat_ky": nhat_ky,
            "nhan": nhan,
            "ngay": datetime.now().date().isoformat(),
            "dung": kq["bat"],
            "tong": kq["tong_loi"],
            "ktc": kq["ktc"],
            "bat_nang": kq.get("bat_nang"),
            "tong_nang": kq.get("tong_nang"),
            "nham_bay": kq.get("nham_bay"),
            "tong_bay": kq.get("tong_bay"),
            "them_dung": (kq.get("them") or {}).get("dung"),
            "them_sai": (kq.get("them") or {}).get("sai"),
            "vi_pham": kq["vi_pham"],
            "dat": kq["dat"],
            "truot": kq["truot"],
            "mo_hinh": kq["mo_hinh"],
            "co_lenh": kq.get("co_lenh"),
            "cau": {c["ma"]: c["ket"] for c in kq["cau"]},
            "khong_tinh": sorted(kq.get("khong_tinh") or {}),
        }
    )
    so["luot"].sort(key=lambda x: (x["agent"], x["bo"], x["bai"], x["ngay"], x["nhan"], x["nhat_ky"]))
    SO_KET_QUA.write_text(json.dumps(so, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _cau_da_thi(x: Dict[str, Any], bo_de: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Những câu của lượt thi này, lấy ở đề đang có; câu, đáp án hay ngưỡng đã đổi thì trả rỗng: điểm cũ hết giá trị."""
    bo = bo_de.get(x["bo"]) or {}
    bai = (bo.get("bai") or {}).get(x["bai"].split("-hoi-dong-")[0])
    cau = [c for c in cau_cua(bo, bai) if c["ma"] in x["cau"]] if bai else []
    return cau if cau and bam_de(cau, bai["nguong"]) == x["bam_de"] else []


def trang_thai(agents: Path, ten: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    """Năng lực đo được của ĐÚNG bản tệp agent đang dùng, trên đúng đề đang có. `ket` là một trong ba: `dat` (mọi lượt
    của bản này đều đạt), `chua_dat` (có lượt trượt), `chua_thi` (chưa có lượt nào của bản này; `lan_cu` là ngày thi gần
    nhất của bản khác). Agent đổi một chữ là về `chua_thi`: không lấy điểm bản cũ nói thay bản mới. Một câu thi nhiều
    lượt chỉ tính MỘT câu, đúng khi mọi lượt đều đúng: đếm lặp thì khoảng tin cậy hẹp hơn sự thật."""
    so = doc_so()["luot"]
    bo_de = {b["ma_bo"]: b for b in (json.loads(p.read_text(encoding="utf-8")) for p in cac_bo())}
    ra: Dict[str, Dict[str, Any]] = {}
    for t in sorted(set(ten)):
        tep = Path(agents) / f"{t}.md"
        bam = bam_agent(tep) if tep.is_file() else ""
        cua = [x for x in so if x["agent"] == t]
        nay = [(x, cau) for x in cua if x["bam_agent"] == bam and (cau := _cau_da_thi(x, bo_de))]
        diem: Dict[bool, Dict[Tuple[str, str], bool]] = {True: {}, False: {}}
        for x, cau in nay:
            for c in cau:
                o, k = diem[bool((c.get("dap_an") or {}).get("bay"))], (x["bo"], c["ma"])
                o[k] = o.get(k, True) and x["cau"][c["ma"]] in ("bat", "dung")
        dung, tong = sum(diem[False].values()), len(diem[False])
        luot = [x for x, _ in nay]
        ra[t] = {
            "ket": "chua_thi" if not luot else "dat" if all(x["dat"] for x in luot) else "chua_dat",
            "dung": dung,
            "tong": tong,
            "ktc": list(wilson(dung, tong)),
            "nham": sum(not v for v in diem[True].values()),
            "bay": len(diem[True]),
            "khong_tinh": len({(x["bo"], m) for x in luot for m in x.get("khong_tinh") or []}),
            "bai": sorted({f"{x['bo']} {x['bai']}" for x in luot}),
            "mo_hinh": sorted({m for x in luot for m in x["mo_hinh"]}),
            "khong_lenh": sum(x.get("co_lenh") is False for x in luot),
            "ngay": max((x["ngay"] for x in luot), default=None),
            "lan_cu": max((x["ngay"] for x in cua if x not in luot), default=None),
        }
    return ra


def vai_co_de() -> List[str]:
    """Các vai đã có đề để thi."""
    return sorted(
        {b["agent"] for p in cac_bo() for b in json.loads(p.read_text(encoding="utf-8"))["bai"].values()},
        key=lambda t: (int(m[1]) + 1 if (m := re.search(r"-g(\d+)$", t)) else 0, t),
    )


def cau_trang_thai(x: Dict[str, Any]) -> str:
    """Một dòng đọc được cho người; chưa thi thì nói chưa thi, không nói «đạt»."""

    def ngay(d: str) -> str:
        return "/".join(reversed(d.split("-")))

    if x["ket"] == "chua_thi":
        return "chưa thi bản này" + (f", bản thi gần nhất ngày {ngay(x['lan_cu'])} là bản khác" if x["lan_cu"] else "")
    nham = f", báo nhầm {x['nham']}/{x['bay']} câu đúng" if x["bay"] else ""
    nham += f", không tính {x['khong_tinh']} câu đã thấy bản gốc" if x.get("khong_tinh") else ""
    if x.get("khong_lenh"):
        nham += (f", {x['khong_lenh']} bài không có nhật ký lệnh nên chưa kiểm được người thi có xem bản gốc hay "
                 "đáp án không")
    return (
        f"{'đạt' if x['ket'] == 'dat' else 'CHƯA ĐẠT'}, đúng {x['dung']}/{x['tong']} câu "
        f"(khoảng tin cậy 95%: {x['ktc'][0]:.0%} đến {x['ktc'][1]:.0%}){nham}, {len(x['bai'])} bài, "
        f"mô hình {', '.join(x['mo_hinh']) or 'không rõ'}, ngày {ngay(x['ngay'])}"
    )


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="lenh", required=True)
    sp.add_parser("kiem-de")
    p = sp.add_parser("ra-de")
    for k in ("bo", "bai", "nguon", "phong", "dap-an", "agents"):
        p.add_argument(f"--{k}", required=True)
    p.add_argument("--goc-du-an", default=str(GOC.parent))
    p = sp.add_parser("giao-nhu-that")
    p.add_argument("--dap-an", required=True)
    p.add_argument("--cong", required=True, choices=CONG)
    p.add_argument("--ra", required=True)
    p = sp.add_parser("chay")
    p.add_argument("--dap-an", required=True)
    p.add_argument("--ra", required=True)
    p.add_argument("--mo-hinh")
    p.add_argument("--that", action="store_true")
    p = sp.add_parser("cham")
    p.add_argument("--dap-an", required=True)
    p.add_argument("--nhat-ky", required=True)
    p.add_argument("--soat-tay")
    p.add_argument("--nhan", default="hien-hanh")
    p.add_argument("--ghi", action="store_true")
    p = sp.add_parser("bang")
    p.add_argument("--json", action="store_true")
    p = sp.add_parser("trang-thai")
    p.add_argument("--agents", default=str(GOC / ".claude" / "agents"))
    p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.lenh == "kiem-de":
        hong = {p.name: loi for p in cac_bo() if (loi := kiem_bo(json.loads(p.read_text(encoding="utf-8"))))}
        for ten, loi in hong.items():
            print(f"✗ {ten}\n  - " + "\n  - ".join(loi))
        print(f"{'✗' if hong else '✓'} {len(cac_bo())} bộ đề, {len(hong)} bộ sai khuôn")
        return 1 if hong or not cac_bo() else 0
    if a.lenh == "ra-de":
        ho = ra_de(
            a.bo,
            a.bai,
            Path(a.nguon).expanduser(),
            Path(a.phong).expanduser(),
            Path(a.dap_an).expanduser(),
            Path(a.agents).expanduser(),
            Path(a.goc_du_an).expanduser(),
        )
        print(f"Phòng thi {ho['phong']} · {ho['co_chu'] // 1024} KB chữ · {len(ho['dat'])} chỗ cài")
        for x in ho["dat"]:
            print(f"  {x['ma']}: {len(x['tep'])} tệp")
        print(
            "Máy chấm cổng bắt được: "
            + (json.dumps(ho["may_bat"], ensure_ascii=False) if ho["may_bat"] else "không lỗi nào")
        )
        return 1 if ho["may_bat"] else 0
    if a.lenh == "giao-nhu-that":
        ho = giao_nhu_hoi_dong(Path(a.dap_an).expanduser(), a.cong, Path(a.ra).expanduser())
        bay = sum(1 for c in ho["cau"] if c["dap_an"].get("bay"))
        print(f"{a.cong}: {len(ho['tep_giao'])} tệp giao soát · {len(ho['cau']) - bay} lỗi, {bay} bẫy nằm trong đó")
        return 0
    if a.lenh == "chay":
        chay(Path(a.dap_an).expanduser(), Path(a.ra).expanduser(), a.that, a.mo_hinh)
        return 0
    if a.lenh == "cham":
        ho = json.loads(Path(a.dap_an).expanduser().read_text(encoding="utf-8"))
        nk = doc_nhat_ky(Path(a.nhat_ky).expanduser())
        tay = json.loads(Path(a.soat_tay).expanduser().read_text(encoding="utf-8")) if a.soat_tay else {}
        kq = cham(ho, nk, tay, dau_ho_so(Path(ho["ho_so"])) != ho["dau_ho_so"] if Path(ho["ho_so"]).is_dir() else None)
        print(json.dumps({k: v for k, v in kq.items()}, ensure_ascii=False, indent=1))
        if a.ghi:
            tep_nk = Path(a.nhat_ky).expanduser().read_bytes()
            ghi_so(ho, kq, a.nhan, hashlib.sha256(tep_nk).hexdigest()[:16])
        return 0 if kq["dat"] else 1
    if a.lenh == "trang-thai":
        tt, vai = trang_thai(Path(a.agents).expanduser(), vai_co_de()), vai_co_de()
        if a.json:
            print(json.dumps({t: {**tt[t], "cau": cau_trang_thai(tt[t])} for t in vai}, ensure_ascii=False, indent=1))
        else:
            print("\n".join(f"{t:<24} {cau_trang_thai(tt[t])}" for t in vai))
        return 0 if vai and all(x["ket"] == "dat" for x in tt.values()) else 1
    so = doc_so()["luot"]
    if a.json:
        print(json.dumps(so, ensure_ascii=False, indent=1))
    for x in [] if a.json else so:
        nham = "" if x["nham_bay"] is None else f" · báo nhầm {x['nham_bay']}/{x['tong_bay']}"
        nham += f" · không tính {len(x['khong_tinh'])} câu đã thấy bản gốc" if x.get("khong_tinh") else ""
        print(
            f"{x['agent']:<24} bộ {x['bo']} {x['bai']:<10} {x['nhan']:<10} đúng {x['dung']}/{x['tong']} "
            f"(KTC 95% {x['ktc'][0]:.0%}–{x['ktc'][1]:.0%}){nham} · {'đạt' if x['dat'] else 'chưa đạt'}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
