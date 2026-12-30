#!/usr/bin/env python3
"""Cầu nối IBM SPSS Statistics ↔ hệ nghiên cứu G5–G6.

Bác sĩ giao 14/11/2026: «xây dựng kết nối với SPSS giúp tôi một cách tốt nhất».

SPSS chạy ở CHẾ ĐỘ NỀN (external mode của Python đi kèm SPSS — không mở giao diện, không cần bấm). Công cụ luôn sinh cú
pháp `.sps` đọc được, chạy tay được trong SPSS ở bất kỳ máy nào; máy có SPSS thì chạy luôn qua `tools/spss_chay_nen.py`.

Sáu lệnh:
  kiem        Tìm SPSS, phiên bản, chạy thử một lệnh (giấy phép), liệt kê mô-đun được cấp phép.
  xuat-sav    Bộ dữ liệu ĐÃ KHOÁ (manifest khoá, đối chiếu SHA-256) + từ điển REDCap G5 + mã thiếu cấp dự án
              ⇒ `exports/<mã>/spss/<mã>_nhan_bien.sps` + `<mã>_khoa.sav` (nhãn biến · nhãn giá trị · mức đo ·
              MISSING VALUES · tên theo «Tên SPSS: …» trong Field Annotation) + manifest. Mỗi lượt TỰ ĐỘNG đọc lại
              .sav vừa tạo (trước khi nhận) và so TỪNG ô với CSV nguồn qua cùng kế hoạch biến (E3 — khứ hồi) + so từ
              điển .sav với kế hoạch (E2); lệch ⇒ bỏ tệp, mã 1, ghi `khu_hoi`/`kiem_tu_dien` vào manifest.
  cu-phap     Cú pháp phân tích `<mã>_phan_tich.sps` khớp ĐẶC TẢ của run_stats_analysis.py (khoá `dac_ta_phan_tich`
              trong G6_analysis_summary.json, hoặc --outcome/--group/… như lệnh đó): Bảng 1, kết cục chính, mô hình đa
              biến (logistic · tuyến tính · thứ tự), hiệu chỉnh cụm (GENLIN robust), sống còn (Cox + Kaplan–Meier).
              Mọi bảng ghi qua OMS (OXML) + một tệp `.spv` mở được trong SPSS.
  chay        Chạy cú pháp phân tích trong SPSS ⇒ `spss/ket_qua/*.xml`, `.spv`, nhật ký, `G6_spss_ket_qua.json`.
  doi-chieu   So ước lượng SPSS với kết quả Python (G6_analysis_summary.json) ⇒ `G6_spss_doi_chieu.json/.md`.
  nhap-sav    Tệp .sav của bác sĩ ⇒ CSV + từ điển nhãn (JSON) ở thư mục NGOÀI repo, quét tên cột nghi PII, rồi in lệnh
              nhập chuẩn `import_real_dataset.py` (cổng tiếp nhận vẫn là công cụ đó).

RANH GIỚI (CLAUDE.md §1.1): SPSS là phần mềm KIỂM CHÉO — chủ G6 vẫn là `run_stats_analysis.py`. Công cụ này không đổi
trạng thái cổng, không ký, không ghi study_meta/approval_ledger; dữ liệu không PII (biến «Identifier?=y» ⇒ từ chối).

Đo thật 14/11/2026 trên SPSS 31.0.1 (Mac): logistic, OLS, OR thô, t-test khớp statsmodels/scipy tới 6 chữ số; hồi quy
thứ tự lệch KTC ~0,3% (statsmodels lấy SE từ Hessian xấp xỉ); Cox của SPSS xử lý thời điểm trùng bằng Breslow
(lifelines dùng Efron).

Mã thoát: 0 xong/khớp · 1 lệch hoặc SPSS lỗi · 2 không đo được (máy không có SPSS, thiếu tệp đầu vào) · 3 từ chối (PII,
dữ liệu không khớp manifest khoá, tham số sai). Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import fnmatch
import hashlib
import json
import math
import os
import plistlib
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

for _s in (sys.stdout, sys.stderr):  # Windows cp1252 (BH55/R4)
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
EXPORTS = BASE / "exports"
TRINH_CHAY = Path(__file__).resolve().parent / "spss_chay_nen.py"
MA_OK, MA_LECH, MA_KHONG_DO, MA_TU_CHOI = 0, 1, 2, 3
CAN_KIEM = "Cần bác sĩ kiểm chứng."
TU_KHOA_SPSS = {"ALL", "AND", "BY", "EQ", "GE", "GT", "LE", "LT", "NE", "NOT", "OR", "TO", "WITH"}
MA_CHU_BAT_DAU = -9991  # mã số thay cho mã thiếu dạng CHỮ (BTR, KDD…) trong biến số — xem _ke_hoach_bien
TRAN_NHAN_BIEN, TRAN_NHAN_GIA_TRI = 255, 120  # byte UTF-8 (giới hạn SPSS)
TRAN_MUC_LIET_KE = 20


class TuChoi(Exception):
    """Điều kiện chặn (mã 3): PII, dữ liệu không khớp manifest khoá, tham số sai."""


class KhongDoDuoc(Exception):
    """Không đo được (mã 2): thiếu SPSS hoặc thiếu tệp đầu vào — không phải «đạt»."""


# ───────────────────────────── tiện ích ─────────────────────────────


def sha256_tep(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def khoi_data_lock(man: dict | None, tep: Path) -> dict:
    """Khối `data_lock` của tóm tắt G6 do bộ máy R ghi (nhân tố EFA/CFA, PLS-SEM) — 05/12/2026 (G6-AUTO-14).

    Siêu dữ liệu chép từ manifest khoá + `sha256_do_luc_chay` ĐO LẠI trên chính tệp khoá vừa đọc lúc chạy. Cổng G6 đối
    chiếu ba bên (đo lúc chạy · manifest · tệp khoá đo lại). Tệp không còn ⇒ None (cổng coi là THIẾU ⇒ chặn) — không bao
    giờ chép sha của manifest sang ô «đo lúc chạy» (chép là tự xác nhận, mất ý nghĩa đối chiếu)."""
    man = man or {}
    tep = Path(tep)
    return {"locked_dataset_path": man.get("locked_dataset_path"), "sha256": man.get("sha256"),
            "sha256_do_luc_chay": sha256_tep(tep) if tep.is_file() else None,
            "lock_date": man.get("lock_date"), "approved_by": man.get("approved_by"),
            "sap_version": man.get("sap_version")}


def cat_byte(s: str, tran: int) -> str:
    """Cắt chuỗi theo số byte UTF-8, không cắt giữa một ký tự."""
    b = s.encode("utf-8")
    if len(b) <= tran:
        return s
    return b[:tran].decode("utf-8", errors="ignore").rstrip()


def chuoi_spss(s: str, tran_dong: int = 100, *, gop_trang: bool = True) -> str:
    """Chuỗi trích dẫn SPSS ('…', nháy đơn nhân đôi), tách thành nhiều đoạn nối bằng «+» để không dòng nào quá dài.

    gop_trang=False cho ĐƯỜNG DẪN: không gộp khoảng trắng (thư mục có hai dấu cách liền nhau vẫn đúng)."""
    s = re.sub(r"\s+", " ", str(s)).strip() if gop_trang else str(s)
    doan, cur = [], ""
    for ch in s:
        if len((cur + ch).encode("utf-8")) > tran_dong:
            doan.append(cur)
            cur = ""
        cur += ch
    doan.append(cur)
    return " +\n    ".join("'" + d.replace("'", "''") + "'" for d in doan)


#: dòng cú pháp dài hơn mức này thì ngắt. Đo SPSS 31 ngày 28/12/2026: một dòng 1.024 ký tự chạy đúng, 2.047 ký tự bị cắt
#: đuôi và SPSS báo «syntax is incomplete»; cùng lệnh đó ngắt thành nhiều dòng ngắn thì chạy đúng
DONG_SPSS_TOI_DA, DONG_SPSS_NGAT = 1000, 200
#: Đo 28/12/2026 trên SPSS 31: một lệnh CROSSTABS nhận tối đa 200 biến kể cả biến nhóm (199 biến × nhóm chạy, 200 thì
#: «Serious error» và mất cả lượt). Bảng rộng của đề tài có biểu mẫu lặp có hơn 300 cột. MEANS với 400 biến vẫn chạy.
CROSSTABS_TOI_DA = 150
_TU_CU_PHAP = re.compile(r"""(?:'[^']*'|"[^"]*"|[^\s'"])+""")


def ngat_dong_dai(cu_phap: str) -> str:
    """Ngắt mỗi dòng dài hơn `DONG_SPSS_TOI_DA` ở khoảng trắng nằm ngoài nháy, dòng nối thụt vào hai dấu cách.

    28/12/2026: đề tài có biểu mẫu lặp xoay rộng sinh lệnh xoá gần 800 biến tạm trên MỘT dòng 9.485 ký tự, nên mọi phân
    tích dùng biến đọc cả nhóm đều không kiểm chéo được bằng SPSS. Không ngắt ngay sau dấu chấm (SPSS coi dấu chấm cuối
    dòng là hết lệnh) và không ngắt trước dấu sao (đầu dòng thành chú thích). Khối BEGIN DATA, BEGIN PROGRAM và dòng
    không tách được trọn chữ thì giữ nguyên."""
    ra: list[str] = []
    khoi = ""
    for dong in cu_phap.split("\n"):
        dau = dong.strip().upper()
        if khoi or len(dong) <= DONG_SPSS_TOI_DA:
            ra.append(dong)
            if khoi and dau.startswith(f"END {khoi}"):
                khoi = ""
            elif not khoi and (m := re.match(r"BEGIN (DATA|PROGRAM)\b", dau)):
                khoi = m[1]
            continue
        tu = _TU_CU_PHAP.findall(dong)
        if re.sub(r"\s", "", "".join(tu)) != re.sub(r"\s", "", dong):
            ra.append(dong)
            continue
        thut = dong[: len(dong) - len(dong.lstrip())]
        nay = thut + tu[0]
        for x in tu[1:]:
            if len(nay) + 1 + len(x) > DONG_SPSS_NGAT and not nay.endswith(".") and not x.startswith("*"):
                ra.append(nay)
                nay = f"{thut}  {x}"
            else:
                nay += f" {x}"
        ra.append(nay)
    return "\n".join(ra)


#: Thẻ HTML thật của nhãn REDCap: «<» dính liền tên thẻ, thuộc tính nào cũng có dấu «=». 28/12/2026 — mẫu cũ «<[^>]+>»
#: coi mọi chữ nằm giữa dấu nhỏ hơn và dấu lớn hơn kế sau là thẻ: ghi chú «dạng «< X»: ghi 0. Dạng «> X»: ghi X + 1»
#: hiện trên trang nhập liệu và tệp Excel thành «dạng « X»: ghi X + 1»: mất luật đầu, luật sau đọc sai.
THE_HTML_RE = re.compile(
    r"""<!--.*?-->|</?[A-Za-z][\w:-]*(?:\s+[\w:-]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>]+))*\s*/?>""", re.S)


def bo_html(s: str) -> str:
    """Bỏ thẻ HTML của nhãn, ghi chú; GIỮ dấu so sánh («< 3», «<30 và >300», «a<b và c>d»)."""
    return THE_HTML_RE.sub("", s or "").strip()


def dd_spss(p: Path | str) -> str:
    """Đường dẫn tệp trong cú pháp SPSS."""
    return chuoi_spss(str(p), 240, gop_trang=False)


def goi_ds(ds: list[str], *, thut: str = "    ", tran: int = 200) -> str:
    """Danh sách tên biến gói thành nhiều dòng ≤ `tran` byte. Đo 14/11/2026: SPSS báo «syntax is incomplete» khi một
    dòng cú pháp dài quá ~1024 byte (bộ 70 biến tên dài)."""
    dong, cur = [], ""
    for v in ds:
        if cur and len((cur + " " + v).encode("utf-8")) > tran:
            dong.append(cur)
            cur = v
        else:
            cur = (cur + " " + v).strip()
    if cur:
        dong.append(cur)
    return ("\n" + thut).join(dong)


def ten_hop_le(ten: str) -> bool:
    # Tên bắt đầu bằng # là biến NHÁP (mất khi lưu), $ là biến hệ thống — không dùng cho biến của bộ dữ liệu.
    return (
        bool(re.fullmatch(r"[A-Za-z@][A-Za-z0-9_.@#$]*", ten))
        and not ten.endswith(".")
        and ten.upper() not in TU_KHOA_SPSS
        and len(ten.encode("utf-8")) <= 64
    )


def chuan_ten(ten: str) -> str:
    t = re.sub(r"[^A-Za-z0-9_.@#$]", "_", ten).rstrip(".")
    if not t or not re.match(r"[A-Za-z]", t):
        t = "v_" + t
    if t.upper() in TU_KHOA_SPSS:
        t += "_"
    return cat_byte(t, 64).rstrip(".")


def _so(s: str) -> float | None:
    try:
        x = float(s)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _doc_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def thu_muc_de_tai(study: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", study or ""):
        raise TuChoi(f"mã đề tài không hợp lệ: {study!r}")
    return EXPORTS / study


# ───────────────────────────── tìm và chạy SPSS ─────────────────────────────


def ung_vien_python_spss(thu_muc_ung_dung: Path = Path("/Applications")) -> list[Path]:
    """Python ĐI KÈM SPSS (có gói `spss`). Biến môi trường EBM_SPSS_PYTHON thắng mọi dò tìm."""
    env = os.environ.get("EBM_SPSS_PYTHON", "").strip()
    if env:
        # 17/11/2026: biến trỏ tệp KHÔNG có (máy CI, cài lệch) ⇒ «không tìm thấy SPSS» (KhongDoDuoc) như máy không cài,
        # thay vì đưa đường hỏng cho subprocess rồi sập bằng FileNotFoundError.
        return [Path(env)] if Path(env).is_file() else []
    ra: list[Path] = []
    if sys.platform == "darwin":
        for goc in sorted(thu_muc_ung_dung.glob("IBM SPSS Statistics*"), reverse=True):
            # Dùng `python3.13`, KHÔNG dùng `python3`: ở SPSS 31.0.1 `python3` liên kết libintl theo đường Homebrew
            # /usr/local/opt/gettext (đo 14/11/2026: dyld «Library not loaded»), còn `python3.X` dùng @executable_path.
            bin_ = goc / "Resources" / "Python3" / "bin"
            ds = [p for p in bin_.glob("python3.*") if re.fullmatch(r"python3\.\d+", p.name)]
            ra += sorted(ds, key=lambda p: int(p.name.split(".")[1]), reverse=True)
    elif os.name == "nt":
        for pf in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", "")}:
            if not pf:
                continue
            ra.append(Path(pf) / "IBM" / "SPSS Statistics" / "Python3" / "python.exe")
            ra += sorted(Path(pf, "IBM", "SPSS", "Statistics").glob("*/Python3/python.exe"), reverse=True)
    return [p for p in ra if p.is_file()]


def phien_ban_tu_goi(py: Path) -> str | None:
    """Phiên bản SPSS đọc từ Info.plist của gói ứng dụng (Mac). Windows: None (lấy từ lượt chạy)."""
    try:
        goc = py.resolve().parents[3]
    except IndexError:
        return None
    for app in goc.glob("*.app/Contents/Info.plist"):
        try:
            d = plistlib.loads(app.read_bytes())
        except (OSError, ValueError, plistlib.InvalidFileException):
            continue
        # gói ứng dụng chính — gói «Python3 for SPSS Statistics» cũng mang id com.ibm.spss…
        if d.get("CFBundleExecutable") == "stats":
            return str(d.get("CFBundleShortVersionString") or "") or None
    return None


def _dung_nhom_tien_trinh(p: subprocess.Popen) -> None:
    """Dừng trình nền VÀ mọi tiến trình con SPSS nó sinh ra (cùng nhóm/phiên)."""
    try:
        if os.name != "nt":
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        else:  # Windows: p.kill() chỉ dừng trình nền — /T dừng cả cây tiến trình con
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, check=False)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def _don_con_sot(p: subprocess.Popen, *, cho_giay: float = 3.0) -> None:
    """Trình nền đã thoát mà còn tiến trình con cùng nhóm (lõi SPSS mồ côi — giữ tệp, có thể giữ giấy phép) ⇒ dừng.

    24/12/2026: lõi treo bỏ qua SIGTERM thì còn sống sang lượt sau, vẫn giữ ống dẫn mang mã tiến trình cũ ⇒ chờ ngắn
    rồi SIGKILL."""
    if os.name == "nt":
        return
    try:
        os.killpg(p.pid, signal.SIGTERM)
        han = time.monotonic() + cho_giay
        while time.monotonic() < han:
            os.killpg(p.pid, 0)  # nhóm đã hết ⇒ ProcessLookupError
            time.sleep(0.05)
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass


def _chay_lenh(lenh: list[str], *, thu_muc: Path, thoi_han: int, nhan: str) -> tuple[int, str, str]:
    """Chạy một tiến trình ngoài (Python của SPSS, Rscript). Trả (mã, stdout, stderr); hết hạn ⇒ mã 1 kèm lý do.

    Đầu ra ghi vào TỆP tạm, KHÔNG qua ống dẫn (pipe): đo 14/11/2026, khi SPSS gặp lỗi nghiêm trọng một tiến trình con
    của nó vẫn giữ ống stdout nên `subprocess.run(capture_output=True)` chờ tới hết thời hạn (20 phút) dù trình nền đã
    dừng. Chỉ chờ CHÍNH tiến trình đã gọi; hết hạn hoặc nó đã thoát ⇒ dừng cả nhóm tiến trình."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")}
    nhom = {"start_new_session": True} if os.name != "nt" else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    with tempfile.TemporaryDirectory(prefix="ebm-spss-log-") as tam:
        p_out, p_err = Path(tam) / "out.txt", Path(tam) / "err.txt"
        with open(p_out, "wb") as f_out, open(p_err, "wb") as f_err:
            try:
                p = subprocess.Popen(
                    lenh,
                    stdout=f_out,
                    stderr=f_err,
                    stdin=subprocess.DEVNULL,
                    env=env,
                    cwd=str(thu_muc),
                    **nhom,
                )
            except OSError as e:
                return 1, "", f"{nhan} không chạy được: {e}"
            try:
                ma: int | None = p.wait(timeout=thoi_han)
            except subprocess.TimeoutExpired:
                _dung_nhom_tien_trinh(p)
                ma = None
            else:
                _don_con_sot(p)
        out = p_out.read_text(encoding="utf-8", errors="replace")
        err = p_err.read_text(encoding="utf-8", errors="replace")
    if ma is None:
        return 1, out, err + f"\n{nhan} quá thời hạn {thoi_han} giây"
    return ma, out, err


def tep_khoa_luot_spss() -> Path:
    """Tệp khoá chung cho MỌI tiến trình của người dùng trên máy. Mac/Linux đặt ở /tmp (cùng chỗ lõi SPSS đặt ống dẫn),
    không theo TMPDIR: mỗi phiên làm việc có thể mang một TMPDIR riêng, khoá theo đó thì hai phiên không thấy nhau."""
    if os.name == "nt":
        return Path(tempfile.gettempdir()) / "ebm-spss-luot.khoa"
    return Path("/tmp") / f"ebm-spss-luot-{os.getuid()}.khoa"


def _giu_khoa(f) -> bool:
    """Thử giữ khoá, không chờ. True khi giữ được."""
    try:
        if os.name == "nt":
            import msvcrt  # noqa: PLC0415

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl  # noqa: PLC0415

            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


@contextlib.contextmanager
def mot_luot_spss(cho_toi_da: float = 3600.0):
    """Mỗi lúc chỉ MỘT lượt SPSS nền của hệ chạy trên máy. Trả True khi giữ được lượt, False khi chờ quá hạn.

    Đo 24/12/2026: bốn lượt chạy cùng lúc thì có lượt SPSS báo lỗi khởi động (errLevel 99103), có lượt trả hệ số không
    phải của tệp đã đưa vào; chạy từng lượt thì khớp mọi lần. Khoá tự nhả khi tiến trình giữ nó thoát hay sập."""
    f = open(tep_khoa_luot_spss(), "a+b")  # noqa: SIM115 — giữ mở suốt lượt chạy
    try:
        han = time.monotonic() + cho_toi_da
        duoc = _giu_khoa(f)
        while not duoc and time.monotonic() < han:
            time.sleep(0.2)
            duoc = _giu_khoa(f)
        yield duoc
    finally:
        f.close()


def chay_spss(py: Path, doi_so: list[str], *, thu_muc: Path, thoi_han: int = 1200) -> tuple[int, str, str]:
    """Chạy trình nền `spss_chay_nen.py` bằng Python của SPSS (xem `chay_python_spss`)."""
    return chay_python_spss(py, [str(TRINH_CHAY), *doi_so], thu_muc=thu_muc, thoi_han=thoi_han)


def chay_python_spss(py: Path, lenh: list[str], *, thu_muc: Path, thoi_han: int = 1200) -> tuple[int, str, str]:
    """Chạy một tệp mã bằng Python của SPSS, lần lượt từng lượt trên máy — CỬA DUY NHẤT gọi SPSS từ `tools/`.

    Thời gian chờ tới lượt KHÔNG tính vào `thoi_han`. Trình thông dịch không phải của SPSS (bản đóng vai trong phép thử)
    không đụng lõi SPSS nên không xếp hàng: đo 24/12/2026, phép thử hết hạn 3 giây chờ khoá của một lượt SPSS thật."""
    day_du = [str(py), "-I", *lenh]
    if Path(py) not in ung_vien_python_spss():
        return _chay_lenh(day_du, thu_muc=thu_muc, thoi_han=thoi_han, nhan="LOI_SPSS")
    with mot_luot_spss() as duoc:
        if not duoc:
            return 1, "", "LOI_SPSS chờ quá lâu mà chưa tới lượt: một lượt SPSS khác trên máy chưa xong"
        return _chay_lenh(day_du, thu_muc=thu_muc, thoi_han=thoi_han, nhan="LOI_SPSS")


def tim_spss() -> Path:
    ds = ung_vien_python_spss()
    if not ds:
        raise KhongDoDuoc(
            "không tìm thấy Python đi kèm IBM SPSS Statistics (Mac: /Applications/IBM SPSS Statistics/Resources/"
            "Python3/bin/python3.X · Windows: C:\\Program Files\\IBM\\SPSS Statistics\\Python3\\python.exe) — "
            "đặt EBM_SPSS_PYTHON nếu cài chỗ khác; cú pháp .sps vẫn sinh được để chạy tay trong SPSS"
        )
    return ds[0]


def _goc_tam_ngan() -> Path:
    """Gốc thư mục tạm có đường dẫn NGẮN. Đo 14/11/2026: SPSS báo «Serious error» khi đường dẫn tệp dài quá ~255 byte
    (FILE HANDLE cũng không cứu được) — đường OneDrive + worktree dễ vượt. Mọi lượt chạy tự động nên làm việc trong
    vùng tạm ngắn rồi chép kết quả về; tệp .sps người đọc vẫn ghi đường dẫn thật."""
    g = Path(tempfile.gettempdir())
    if len(str(g).encode("utf-8")) > 60 and os.name != "nt" and Path("/tmp").is_dir():
        g = Path("/tmp")
    return g


def vung_tam() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix="ebm-spss-", dir=_goc_tam_ngan())


def _gia_tri_dong(out: str, khoa: str) -> str | None:
    for dong in out.splitlines():
        if dong.startswith(khoa + "="):
            return dong.split("=", 1)[1].strip()
    return None


def phang_oxml(tep: Path) -> list[dict]:
    """Mọi bảng của một tệp OXML ⇒ [{bang (subType), tieu_de, o: [{hang: [...], cot: [...], so, chu}]}]."""
    goc = ET.parse(tep).getroot()
    ns = goc.tag.split("}")[0] + "}" if goc.tag.startswith("{") else ""
    ra = []
    for pt in goc.iter(ns + "pivotTable"):
        cha = {c: p for p in pt.iter() for c in p}

        def truc(e):
            p = cha.get(e)
            while p is not None and p.tag != ns + "dimension":
                p = cha.get(p)
            return p.get("axis") if p is not None else None

        o: list[dict] = []

        def di(e, hang, cot):
            for c in e:
                if c.tag == ns + "cell":
                    o.append({"hang": hang, "cot": cot, "so": _so(c.get("number")), "chu": c.get("text")})
                elif c.tag in (ns + "category", ns + "group"):
                    t = c.get("text") or ""
                    ax = truc(c)
                    di(c, hang + [t] if ax == "row" else hang, cot + [t] if ax == "column" else cot)
                else:
                    di(c, hang, cot)

        di(pt, [], [])
        ra.append({"bang": pt.get("subType") or "", "tieu_de": pt.get("text") or "", "o": o})
    return ra


def _chuan_bang(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


# ───────────────────────────── lệnh kiem ─────────────────────────────


def lenh_kiem(_args) -> int:
    try:
        py = tim_spss()
    except KhongDoDuoc as e:
        print(f"⚪ {e}")
        return MA_KHONG_DO
    print(f"• Python của SPSS: {py}")
    pb = phien_ban_tu_goi(py)
    if pb:
        print(f"• Phiên bản (gói ứng dụng): {pb}")

    with vung_tam() as tam:
        xml = Path(tam) / "giay_phep.xml"
        ma, out, err = chay_spss(py, ["--kiem", str(xml)], thu_muc=Path(tam), thoi_han=300)
        if ma != 0 or not xml.exists():
            print("🔴 SPSS không chạy được ở chế độ nền:", (err or out).strip()[-600:])
            return MA_LECH
        print(f"• Phiên bản (lõi SPSS): {_gia_tri_dong(out, 'PHIEN_BAN') or '?'}")
        mo_dun = []
        for b in phang_oxml(xml):
            for x in b["o"]:
                if x["hang"] and x["cot"] and "Expiration" in " ".join(x["cot"]):
                    mo_dun.append((x["hang"][0], x["chu"]))
        for ten, han in dict(mo_dun).items():
            print(f"  ✓ {ten} — hạn {han}")
        can = {
            "IBM SPSS Statistics": "lõi (CROSSTABS, T-TEST, MEANS, UNIANOVA)",
            "IBM SPSS Regression": "LOGISTIC REGRESSION, PLUM",
            "IBM SPSS Advanced Statistics": "COXREG, KM, GENLIN",
        }
        thieu = [f"{k} ({v})" for k, v in can.items() if k not in dict(mo_dun)]
        if thieu:
            print("⚠ Chưa thấy giấy phép:", "; ".join(thieu), "— lệnh dùng mô-đun đó sẽ báo lỗi khi chạy")
    print("✓ SPSS sẵn sàng cho cầu nối (chế độ nền).")
    return MA_OK


# ───────────────────────────── từ điển, mã thiếu, kế hoạch biến ─────────────────────────────

_TEN_COT_TD = {
    "ten": ("Variable / Field Name", "field_name"),
    "loai": ("Field Type", "field_type"),
    "nhan": ("Field Label", "field_label"),
    "lua_chon": ("Choices, Calculations, OR Slider Labels", "select_choices_or_calculations"),
    "kiem_tra": ("Text Validation Type OR Show Slider Number", "text_validation_type_or_show_slider_number"),
    "dinh_danh": ("Identifier?", "identifier"),
    "chu_thich": ("Field Annotation", "field_annotation"),
    # 15/11/2026 (E5): khoảng hợp lệ của trường số — thuộc tính của biến phải theo sang .sav/.rds và được kiểm.
    "min": ("Text Validation Min", "text_validation_min"),
    "max": ("Text Validation Max", "text_validation_max"),
}


def doc_tu_dien(p: Path) -> dict[str, dict]:
    """Từ điển REDCap (G5) ⇒ {tên_trường: {...}}; chấp nhận cả tiêu đề cột dạng hiển thị lẫn dạng API."""
    with open(p, encoding="utf-8-sig", newline="") as f:
        dr = csv.DictReader(f)
        tieu_de = dr.fieldnames or []
        cot = {k: next((t for t in tieu_de if t in v), None) for k, v in _TEN_COT_TD.items()}
        if not cot["ten"]:
            raise TuChoi(f"{p.name}: không thấy cột tên trường (Variable / Field Name)")
        ra = {}
        for r in dr:
            ten = (r.get(cot["ten"]) or "").strip()
            if ten:
                ra[ten] = {k: (r.get(c) or "").strip() if c else "" for k, c in cot.items()}
    return ra


def them_cot_rong(td: dict[str, dict], td_p: Path) -> dict[str, dict]:
    """Từ điển kèm một mục cho từng CỘT RỘNG của biểu mẫu lặp khai ở `_nhom-lap.csv` cạnh từ điển.

    28/12/2026 (diễn tập trọn 64 phân tích của một đề tài có biểu mẫu lặp): từ điển khai `creat_gt`, bộ dữ liệu khoá là
    bảng rộng sau xoay (`creat_1_gt` … `creat_100_gt`). Bộ làm sạch, bộ khoá và cổng G5 hiểu quan hệ này từ 22/12/2026;
    cầu nối R thì từ chối cả bộ («380 cột không có trong từ điển»), cầu nối SPSS lấy tên cột làm nhãn và không thấy dấu
    định danh của trường gốc. Cột rộng mang đúng kiểu, lựa chọn, khoảng hợp lệ, dấu định danh của trường gốc, nhãn thêm
    «lần k». Danh sách cột rộng lấy từ `clean_research_dataset._mo_rong_nhom_lap`, nơi duy nhất mở rộng nhóm lặp."""
    import clean_research_dataset as CRD  # noqa: PLC0415 — chỉ đề tài có biểu mẫu lặp mới cần

    if not Path(td_p).with_name(CRD.TEP_NHOM_LAP).is_file():
        return td
    luat = CRD._load_dictionary(Path(td_p))
    if luat.get("blocker"):
        raise TuChoi(f"{CRD.TEP_NHOM_LAP}: {luat['blocker']}")
    ra = dict(td)
    for r in luat["variables"]:
        if not r.get("o_lap"):
            continue
        goc, ten = (re.sub(r"___[^_].*$", "", r[k]) for k in ("truong_dai", "name"))  # checkbox: <trường>___<mã>
        if goc in td and ten not in ra:  # «Tên SPSS» của trường gốc không chép: mọi lần sẽ mang cùng một tên
            ra[ten] = {**td[goc], "ten": ten, "chu_thich": "",
                       "nhan": f"{td[goc]['nhan'] or goc} (lần {r['o_lap'][1]})"}
    return ra


def lua_chon(td: dict) -> dict[str, str]:
    loai = td.get("loai", "").lower()
    if loai == "yesno":
        return {"1": "Có", "0": "Không"}
    if loai == "truefalse":
        return {"1": "Đúng", "0": "Sai"}
    if loai not in ("radio", "dropdown", "checkbox"):
        return {}
    ra = {}
    for phan in td.get("lua_chon", "").split("|"):
        if "," in phan:
            ma, nhan = phan.split(",", 1)
            ra[ma.strip()] = bo_html(nhan)
    return ra


def ten_spss_tu_chu_thich(td: dict) -> str | None:
    m = re.search(r"Tên SPSS:\s*([A-Za-z@#$][A-Za-z0-9_.@#$]*)", td.get("chu_thich", ""))
    return m.group(1).rstrip(".") if m else None


def doc_ma_thieu(p: Path | None) -> list[dict]:
    """Tệp mã thiếu cấp dự án (cột bien, ma, nhan).

    bien='*' áp MỌI trường nhưng CHỈ cho mã CHỮ (BTR, KDD…) — mã số như 9 có thể là giá trị hợp lệ ở trường khác.
    bien là mẫu glob (vd `[a-f]1`, `a?`) ⇒ áp cho mọi cột khớp mẫu, cả mã số. Còn lại: tên đúng một trường."""
    if not p or not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [
            {
                "bien": (r.get("bien") or "").strip(),
                "ma": (r.get("ma") or "").strip(),
                "nhan": (r.get("nhan") or "").strip(),
            }
            for r in csv.DictReader(f)
            if (r.get("ma") or "").strip()
        ]


def _ap_cho_cot(m: dict, cot: str, goc: str) -> bool:
    b = m["bien"]
    if b == "*":
        return _so(m["ma"]) is None
    if b in (cot, goc):
        return True
    return bool(re.search(r"[*?\[]", b)) and (fnmatch.fnmatchcase(goc, b) or fnmatch.fnmatchcase(cot, b))


def _ma_so_gon(ma: str) -> str:
    x = _so(ma)
    return str(int(x)) if x is not None and x.is_integer() else ma


def thong_ke_cot(**dat) -> dict:
    """Bản ghi thống kê MỘT cột ở trạng thái đầu — khuôn DUY NHẤT cho đường đọc CSV và đường dựng từ từ điển.

    22/12/2026: `man_tu_tu_dien` chép tay khuôn này, thiếu khoá «co_so» thêm sau ⇒ đề tài có trường NGÀY thì cú pháp
    SPSS xem trước không sinh được (`KeyError: 'co_so'`) mà chỉ in một dòng cảnh báo."""
    mac = {"rong": 1, "le": 0, "nguyen": 1, "khong_so": set(), "gia_tri": set(), "nhieu_muc": False, "co_so": False}
    la = set(dat) - set(mac)
    if la:
        raise KeyError(f"thống kê cột không có khoá {sorted(la)}")
    return {**mac, **dat}


def quet_csv(p: Path) -> tuple[list[str], list[dict], int]:
    """Đọc tiêu đề + thống kê từng cột: số hay chuỗi, độ rộng, số lẻ, tập giá trị (≤ 20), giá trị không phải số."""
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        tieu_de = next(r, None)
        if not tieu_de:
            raise TuChoi(f"{p.name}: tệp rỗng")
        tk = [thong_ke_cot() for _ in tieu_de]
        n = 0
        for dong in r:
            n += 1
            for i, v in enumerate(dong[: len(tieu_de)]):
                t = tk[i]
                # Độ rộng A tính trên ô GỐC chỉ bỏ dấu cách CUỐI: đo 14/11/2026, GET DATA giữ nguyên khoảng trắng ĐẦU
                # (và tab) của ô chuỗi, chỉ dấu cách cuối mất. Bản cũ đo trên ô đã strip() ⇒ «  Nguyễn Văn  » (A13)
                # bị SPSS cắt thành «  Nguyễn V» — phép khứ hồi từng ô (E3) bắt được lỗi này.
                t["rong"] = max(t["rong"], len(v.rstrip(" ").encode("utf-8")))
                v = v.strip()
                if v == "":
                    continue
                x = _so(v)
                if x is None:
                    t["khong_so"].add(v)
                else:
                    t["co_so"] = True
                    if "." in v and "e" not in v.lower():
                        t["le"] = max(t["le"], len(v.split(".")[1]))
                    t["nguyen"] = max(t["nguyen"], len(str(int(abs(x)))) + (1 if x < 0 else 0))
                if not t["nhieu_muc"]:
                    t["gia_tri"].add(v)
                    if len(t["gia_tri"]) > TRAN_MUC_LIET_KE:
                        t["nhieu_muc"] = True
                        t["gia_tri"] = set()
    return tieu_de, tk, n


# Nhãn lựa chọn «giống mã thiếu» (Không biết/Không nhớ/Từ chối/Không áp dụng…) — máy chỉ ĐỀ XUẤT, không tự khai thiếu:
# quyết định mã nào là thiếu thuộc SAP/thống kê viên (C1a: Bảng E.1).
_NHAN_GIONG_THIEU = re.compile(
    r"^\s*(không\s+biết|không\s+nhớ|không\s+trả\s+lời|từ\s+chối|không\s+muốn\s+trả\s+lời|không\s+áp\s+dụng|"
    r"không\s+sử\s+dụng|don'?t\s+know|refused|not\s+applicable|no\s+answer|prefer\s+not)",
    re.I,
)
_DAU_THU_TU = re.compile(
    r"\b(rất|hài\s+lòng|bình\s+thường|kém|tốt|trung\s+bình|chắc\s+chắn|đồng\s+ý|nhẹ|vừa|nặng|thường\s+xuyên|"
    r"thỉnh\s+thoảng|hiếm\s+khi|không\s+bao\s+giờ|luôn\s+luôn|dưới|trên|trở\s+lên|lần|very|poor|fair|good|"
    r"excellent|agree|satisf\w*|never|rarely|sometimes|often|always|mild|moderate|severe|less\s+than|more\s+than)\b",
    re.I,
)


def la_thang_thu_tu(nhan_gt: dict[str, str], bo: set[str]) -> bool:
    """≥ 3 mã nguyên LIÊN TIẾP (sau khi bỏ mã thiếu/giống-thiếu) VÀ ≥ một nửa nhãn mang dấu hiệu thứ bậc (rất · kém ·
    tốt · hài lòng · dưới · trên…, hoặc nhãn là số/khoảng như «2», «5–10 km»).

    Đo 14/11/2026 trên từ điển C1a: luật cũ («≥ 4 mã liên tiếp») gán ORDINAL cho nghề nghiệp, hôn nhân, phương tiện,
    ngày trong tuần và NOMINAL cho 30 câu Likert có thêm mã 8/9. Mức đo chỉ là siêu dữ liệu — không đổi mô hình."""
    cap = {k: v for k, v in nhan_gt.items() if k not in bo and _so(k) is not None and float(k).is_integer()}
    ma = sorted(int(float(k)) for k in cap)
    if len(ma) < 3 or ma != list(range(ma[0], ma[0] + len(ma))):
        return False
    dau = sum(1 for v in cap.values() if _DAU_THU_TU.search(v) or re.match(r"\s*[<>≤≥]?\s*\d", v))
    return dau * 2 >= len(cap)


#: Ngày gốc của giá trị ngày SPSS (số giây tính từ 14/10/1582) và của Date R (số ngày tính từ 01/01/1970).
NGAY_GOC_SPSS = __import__("datetime").date(1582, 10, 14)
_NGAY_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def dinh_dang_ngay(kt: str) -> str:
    """Định dạng HIỂN THỊ ngày của SPSS theo kiểu kiểm REDCap — DÙNG CHUNG với mẫu nhập SPSS (nhap_lieu_excel)."""
    return {"date_mdy": "ADATE10", "date_ymd": "SDATE10"}.get(str(kt or "").lower(), "EDATE10")


def ngay_iso(s: str):
    """«YYYY-MM-DD» hợp lệ ⇒ date; còn lại ⇒ None (REDCap/nhap_lieu_excel luôn xuất ngày dạng ISO)."""
    from datetime import date  # noqa: PLC0415

    s = str(s or "").strip()
    if not _NGAY_ISO.fullmatch(s):
        return None
    try:
        return date(int(s[:4]), int(s[5:7]), int(s[8:]))
    except ValueError:
        return None


#: Độ rộng chuỗi của biến VĂN BẢN TỰ DO («khác, ghi rõ», ghi chú…) — đủ chứa câu trả lời dù dữ liệu hiện trống/ngắn
#: (Variable View mẫu bác sĩ gửi 15/11/2026 dùng 500 cho các ô «khác, ghi rõ»).
RONG_VAN_BAN_TU_DO = 500
RONG_GHI_CHU = 1000  # trường notes (chỉ vào .sav khi --giu-ghi-chu) — như mẫu nhập SPSS


def kieu_dinh_nghia(d: dict) -> str | None:
    """Kiểu lưu của biến THEO ĐỊNH NGHĨA trong từ điển G5 (bác sĩ 15/11/2026: «phần định nghĩa biến, khai báo biến phải
    đảm bảo sự hoàn thiện cả ở spss và R»): "so" · "chuoi" · "ngay" · None (không có định nghĩa hoặc mơ hồ — vd danh
    mục lẫn mã số và mã chữ ⇒ suy từ dữ liệu, có cảnh báo)."""
    if not d:
        return None
    loai, kt = str(d.get("loai") or "").lower(), str(d.get("kiem_tra") or "").lower()
    if loai in ("yesno", "truefalse", "checkbox", "slider", "calc"):
        return "so"
    if loai in ("radio", "dropdown"):
        ma = list(lua_chon(d))
        if ma and all(_so(k) is not None for k in ma):
            return "so"
        if ma and all(_so(k) is None for k in ma):
            return "chuoi"
        return None
    if loai == "notes":
        return "chuoi"
    if loai == "text":
        if kt == "integer" or kt.startswith("number"):
            return "so"
        if kt.startswith(("date", "time", "datetime")):
            return "ngay"
        return "chuoi"
    return None


def la_van_ban_tu_do(d: dict, cot: str) -> bool:
    """Văn bản tự do theo định nghĩa: notes, hoặc text không kiểm số/ngày và không có danh mục (trừ mã bản ghi)."""
    if not d or cot.lower() == "record_id":
        return False
    loai, kt = str(d.get("loai") or "").lower(), str(d.get("kiem_tra") or "").lower()
    return loai == "notes" or (loai == "text" and not (kt == "integer" or kt.startswith(("number", "date", "time"))))


def so_le_dinh_nghia(d: dict, *, la_hop: bool = False) -> int | None:
    """Số lẻ (Decimals) THEO ĐỊNH NGHĨA: mã lựa chọn / có-không / checkbox / số nguyên ⇒ 0; number_Ndp ⇒ N; còn lại
    (number không nói số lẻ, calc) ⇒ None = theo dữ liệu."""
    if la_hop:
        return 0
    loai, kt = str(d.get("loai") or "").lower(), str(d.get("kiem_tra") or "").lower()
    if loai in ("radio", "dropdown", "yesno", "truefalse", "slider") or kt == "integer":
        return 0
    m = re.match(r"number_(\d)dp", kt)
    return int(m[1]) if m else None


def muc_do_lua_chon(nhan_gt: dict[str, str], ma_so_thieu: set[str]) -> str:
    """Mức đo SUY LUẬN của biến chọn một (radio/dropdown, mã số) — DÙNG CHUNG cho .sav và mẫu nhập SPSS (E5)."""
    giong_thieu = {k for k, v in nhan_gt.items() if _NHAN_GIONG_THIEU.search(v)}
    return "ORDINAL" if la_thang_thu_tu(nhan_gt, giong_thieu | set(ma_so_thieu)) else "NOMINAL"


def menh_de_thieu_so(ten: str, ma_so: list[str], ma_chu_so: list[int]) -> str | None:
    """Phần trong ngoặc của MISSING VALUES cho biến SỐ.

    SPSS nhận tối đa 3 giá trị rời, HOẶC một khoảng, HOẶC một khoảng + một giá trị rời. Mã chữ đã đổi về ≤ −9991 nên gom
    thành khoảng «LO THRU −9991». Không khai được hết ⇒ TuChoi (bản cũ giữ 3 mã đầu, mã thứ tư thành giá trị HỢP LỆ)."""
    gia = [*ma_so, *(str(x) for x in ma_chu_so)]
    if not gia:
        return None
    if len(gia) <= 3:
        return ", ".join(gia)
    if ma_chu_so and len(ma_so) <= 1:
        return ", ".join([f"LO THRU {MA_CHU_BAT_DAU}", *ma_so])
    so = [_so(x) for x in ma_so]
    if not ma_chu_so and all(x is not None and x.is_integer() for x in so):
        nguyen = sorted(int(x) for x in so)  # type: ignore[union-attr]
        if nguyen == list(range(nguyen[0], nguyen[-1] + 1)):
            return f"{nguyen[0]} THRU {nguyen[-1]}"
    raise TuChoi(
        f"{ten}: {len(gia)} mã thiếu ({', '.join(gia)}) — SPSS chỉ khai được 3 giá trị rời hoặc một khoảng + một giá "
        "trị; gộp bớt mã trong _ma-thieu-theo-bien.csv (quyết định của thống kê viên)"
    )


def bien_phan_tich_g6(out_dir: Path) -> set[str]:
    """Tên cột mà đặc tả G6 đã duyệt dùng làm biến PHÂN TÍCH (mọi giá trị chuỗi trong `tham_so`).

    16/11/2026 (giả lập trọn vòng — định tính): mã chủ đề `chu_de` khai là trường notes nên bị bỏ khỏi .sav ⇒ gói SPSS
    không tái lặp được phân tích (R chạy trên cột rỗng vẫn «xong»). Trường văn bản là biến phân tích thì GIỮ (đã khử
    định danh ở G5), các trường ghi chú khác vẫn bỏ như cũ."""
    try:
        dac_ta = json.loads((Path(out_dir) / "G6_DAC_TA_SAP.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    ra: set[str] = set()
    for pt in dac_ta.get("phan_tich") or []:
        for v in (pt.get("tham_so") or {}).values():
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", x):
                    ra.add(x)
    return ra


LOAI_PHAN_LOAI_CO_MA = ("radio", "dropdown", "yesno", "truefalse", "checkbox")


def ke_hoach_bien(
    tieu_de: list[str], tk: list[dict], td: dict[str, dict], ma_thieu: list[dict], *, giu_ghi_chu: bool = False,
    giu_cot: set[str] | None = None,
) -> tuple[list[dict], list[str], list[dict]]:
    """Mỗi cột CSV ⇒ một biến SPSS. Trả (kế hoạch, cảnh báo, đề xuất mã thiếu).

    Ném TuChoi khi cột là định danh (Identifier?=y) hoặc tên cột nghi PII. Trường «notes» (văn bản tự do — dễ chứa tên,
    số điện thoại) bị bỏ khỏi .sav trừ khi giu_ghi_chu."""
    canh_bao: list[str] = []
    ke: list[dict] = []
    de_xuat: list[dict] = []
    dung: set[str] = set()
    so_ma_chu: dict[str, int] = {}
    for m in ma_thieu:  # BTR ⇒ −9991, KDD ⇒ −9992… GIỐNG NHAU ở mọi biến
        if _so(m["ma"]) is None and m["ma"] not in so_ma_chu:
            so_ma_chu[m["ma"]] = MA_CHU_BAT_DAU - len(so_ma_chu)
    for i, cot in enumerate(tieu_de):
        t = tk[i]
        goc = re.sub(r"___[^_].*$", "", cot)  # REDCap checkbox xuất thành <trường>___<mã>
        d = td.get(cot) or td.get(goc) or {}
        if d.get("dinh_danh", "").lower() in ("y", "yes", "1"):
            raise TuChoi(
                f"cột «{cot}» là trường ĐỊNH DANH (Identifier?=y) trong từ điển — "
                "bộ dữ liệu xuất SPSS phải khử định danh"
            )
        loai = d.get("loai", "").lower()
        bo_cot = loai == "notes" and not giu_ghi_chu and cot not in (giu_cot or set())
        if loai == "notes" and not giu_ghi_chu and cot in (giu_cot or set()):
            canh_bao.append(f"cột «{cot}» là văn bản tự do nhưng là BIẾN PHÂN TÍCH của đặc tả G6 — GIỮ trong .sav "
                            "(đã khử định danh ở G5; rà lại không có PII trước khi chia sẻ)")
        ten = ten_spss_tu_chu_thich(d) if d and cot == goc else None
        if ten and not ten_hop_le(ten):
            canh_bao.append(f"«Tên SPSS: {ten}» của {cot} không hợp lệ — dùng tên gốc")
            ten = None
        ten = ten or chuan_ten(cot)
        if ten.upper() in dung:
            canh_bao.append(f"tên {ten} trùng — {cot} giữ tên chuẩn hoá có hậu tố")
            ten = chuan_ten(ten + "_" + str(i))
        dung.add(ten.upper())
        ap = [m for m in ma_thieu if _ap_cho_cot(m, cot, goc)]
        if "@NOMISSING" in str(d.get("chu_thich") or "").upper():  # trường không nhận mã thiếu cấp dự án (như mẫu nhập)
            ap = [m for m in ap if m["bien"] != "*"]
        if cot != goc or cot.lower() == "record_id":  # ô checkbox / mã bản ghi: không mã thiếu cấp dự án (như mẫu nhập)
            ap = [m for m in ap if m["bien"] != "*"]
        chu_co_mat = []  # mã chữ xuất hiện trong cột (thứ tự theo tệp mã thiếu, không trùng)
        for m in ap:
            if _so(m["ma"]) is None and m["ma"] in t["khong_so"] and m not in chu_co_mat:
                chu_co_mat.append(m)
        khong_so_con = t["khong_so"] - {m["ma"] for m in chu_co_mat}
        la_so = not khong_so_con
        # KHAI BÁO THEO ĐỊNH NGHĨA (15/11/2026): văn bản tự do / danh mục mã chữ luôn là CHUỖI dù cột đang trống hoặc
        # toàn số (Variable View từng khai «khác, ghi rõ» là Numeric 2 số lẻ); định nghĩa SỐ mà dữ liệu có chữ ⇒ E5
        # chặn.
        kdn = "so" if (d and cot != goc) else kieu_dinh_nghia(d)
        lech_dinh_nghia = None
        if kdn == "chuoi" and la_so:
            la_so = False
            chu_co_mat = [m for m in ap if _so(m["ma"]) is None and m["ma"] in t["khong_so"]]
        elif kdn == "so" and not la_so:
            lech_dinh_nghia = f"định nghĩa là biến SỐ nhưng dữ liệu có chữ: {', '.join(sorted(khong_so_con)[:5])}"
        tu_do = la_van_ban_tu_do(d, cot)
        # NGÀY theo định nghĩa (date_ymd/dmy/mdy, không gồm datetime) và MỌI ô là ngày ISO hợp lệ, không mã chữ ⇒ lưu
        # KIỂU NGÀY (SPSS: đọc SDATE10, hiển thị theo định nghĩa; R: Date) — như mẫu nhập SPSS. Ô không phải ngày ⇒ E5.
        kt_d = str(d.get("kiem_tra") or "").lower() if d else ""
        la_ngay = False
        if kdn == "ngay" and kt_d.startswith("date") and not kt_d.startswith("datetime"):
            sai_ngay = sorted(v for v in t["khong_so"] - {m["ma"] for m in chu_co_mat} if ngay_iso(v) is None)
            if t["co_so"] or sai_ngay:
                lech_dinh_nghia = ("định nghĩa là NGÀY nhưng dữ liệu có ô không phải ngày «YYYY-MM-DD»: "
                                   + ", ".join(sorted(sai_ngay)[:5] or ["(ô số)"]))
            elif not chu_co_mat:
                la_ngay, la_so = True, True
                ap = [m for m in ap if m["bien"] != "*"]  # ngày không mang mã thiếu cấp dự án (ô trống = thiếu)
        ma_so_ap: dict[str, str] = {}
        for m in ap:
            if _so(m["ma"]) is not None:
                ma_so_ap.setdefault(_ma_so_gon(m["ma"]), m["nhan"])
        if d and cot != goc:  # cột checkbox
            lc = lua_chon(d)
            ma_cb = cot[len(goc) + 3 :]
            nhan = f"{bo_html(d.get('nhan', ''))}: {lc.get(ma_cb, ma_cb)}"
            nhan_gt = {"1": "Có", "0": "Không"}
            muc = "NOMINAL"
        else:
            nhan = bo_html(d.get("nhan", "")) or cot
            nhan_gt = lua_chon(d)
            giong_thieu = {k for k, v in nhan_gt.items() if _NHAN_GIONG_THIEU.search(v)}
            for k in sorted(giong_thieu - set(ma_so_ap), key=lambda x: (_so(x) is None, _so(x) or 0, x)):
                de_xuat.append({"bien": cot, "ma": k, "nhan": nhan_gt[k], "ly_do": "nhãn lựa chọn giống mã thiếu"})
            if not la_so:
                muc = "NOMINAL"
            elif loai in ("radio", "dropdown"):
                muc = muc_do_lua_chon(nhan_gt, set(ma_so_ap))
            elif loai in ("yesno", "truefalse", "checkbox"):
                muc = "NOMINAL"
            elif not d and not t["nhieu_muc"] and len(t["gia_tri"]) <= 2:
                muc = "NOMINAL"
            else:
                muc = "SCALE"
        if not d:
            canh_bao.append(f"cột «{cot}» không có trong từ điển G5 — nhãn = tên cột")
        if bo_cot:
            canh_bao.append(f"cột «{cot}» là văn bản tự do (notes) — KHÔNG đưa vào .sav (dùng --giu-ghi-chu nếu cần)")
        rong = t["rong"]
        # Mã thiếu chữ ĐÃ KHAI áp cho biến (theo tệp mã thiếu) — khai ĐỦ ở Missing/Values dù chưa có trong dữ liệu
        chu_khai = list({m["ma"]: m for m in ap if _so(m["ma"]) is None}.values())
        so_le_dn = so_le_dinh_nghia(d, la_hop=cot != goc) if d else None
        if la_so:
            ma_chu = {m["ma"]: so_ma_chu[m["ma"]] for m in chu_co_mat}  # mã CÓ MẶT ⇒ đọc chuỗi rồi RECODE
            try:
                menh_de = None if bo_cot else menh_de_thieu_so(ten, list(ma_so_ap), [so_ma_chu[m["ma"]]
                                                                                      for m in chu_khai])
            except TuChoi:
                # SPSS chỉ khai được 3 mã rời HOẶC một khoảng + một mã: ≥ 2 mã số riêng + mã chữ cấp dự án vượt giới hạn
                # ⇒ khai mã chữ CÓ MẶT như trước (không chặn cả lượt) và nói rõ phần không khai được.
                canh_bao.append(f"{ten}: không khai ĐỦ mã thiếu chữ ({', '.join(m['ma'] for m in chu_khai)}) vì giới "
                                "hạn MISSING VALUES của SPSS — chỉ khai mã có trong dữ liệu; thống kê viên gộp bớt mã")
                chu_khai = list(chu_co_mat)
                menh_de = None if bo_cot else menh_de_thieu_so(ten, list(ma_so_ap), list(ma_chu.values()))
            cap_thieu = [(k, v) for k, v in ma_so_ap.items()]
            cap_thieu += [(str(so_ma_chu[m["ma"]]), f"{m['ma']} — {m['nhan']}") for m in chu_khai]
            thieu_chuoi: list[str] = []
            if (
                ma_chu
            ):  # đọc dạng chuỗi rồi RECODE: độ rộng phải chứa được mã thay («-9991») — bản cũ A3 cắt thành «-99»
                rong = max(rong, *(len(str(v)) for v in ma_chu.values()))
        else:
            ma_chu = {}
            # Biến CHUỖI: ô rỗng là giá trị HỢP LỆ trong SPSS nhưng là thiếu (NaN) trong pandas ⇒ khai '' là thiếu.
            # Khai MỌI mã thiếu đã khai cho biến khi SPSS chứa được (≤ 3 giá trị rời); không thì như cũ (mã có mặt).
            thieu_chuoi = ["", *[m["ma"] for m in chu_khai], *ma_so_ap]
            if len(thieu_chuoi) > 3:
                thieu_chuoi = ["", *[m["ma"] for m in chu_co_mat], *ma_so_ap]
            else:
                chu_co_mat = chu_khai
            if len(thieu_chuoi) > 3 and not bo_cot:
                raise TuChoi(
                    f"{ten}: biến chuỗi có {len(thieu_chuoi)} mã thiếu (gồm ô rỗng) — SPSS chỉ khai được 3 giá trị rời"
                )
            dai = [x for x in thieu_chuoi if len(x.encode("utf-8")) > 8]
            if dai and not bo_cot:  # SPSS: mã thiếu CHUỖI tối đa 8 byte (vượt ⇒ lỗi khó hiểu «syntax is incomplete»)
                raise TuChoi(f"{ten}: mã thiếu chuỗi dài hơn 8 byte ({', '.join(dai)}) — SPSS không khai được; rút "
                             "ngắn mã ở _ma-thieu-theo-bien.csv (vd ≤ 8 ký tự ASCII)")
            cap_thieu = [(m["ma"], m["nhan"]) for m in chu_co_mat] + list(ma_so_ap.items())
            menh_de = None
            # nhãn giá trị dài hơn độ rộng biến bị SPSS bỏ (Warning #4487)
            rong = max(rong, *(len(k.encode("utf-8")) for k in [*nhan_gt, *(k for k, _ in cap_thieu)] or ["x"]))
            if tu_do:
                rong = max(rong, RONG_GHI_CHU if loai == "notes" else RONG_VAN_BAN_TU_DO)
        ke.append(
            {
                "cot": cot,
                "ten": ten,
                "so": la_so,
                "bo": bo_cot,
                "doc_chuoi_roi_doi": la_so and bool(ma_chu),
                "rong": rong,
                # Decimals THEO ĐỊNH NGHĨA khi định nghĩa nói rõ (mã/số nguyên ⇒ 0, number_Ndp ⇒ N); «1.00» trong dữ
                # liệu không làm biến mã hoá thành 2 số lẻ. le_du_lieu giữ độ rộng ĐỌC đủ cho ô gõ «1.00».
                "le": min(t["le"], 8) if so_le_dn is None else so_le_dn,
                "le_du_lieu": min(t["le"], 8),
                "nguyen": t["nguyen"],
                "kieu_dinh_nghia": kdn,
                "la_ma_ban_ghi": i == 0 or cot.lower() == "record_id",  # REDCap: trường ĐẦU là mã bản ghi
                "lech_dinh_nghia": lech_dinh_nghia,
                "tu_do": tu_do,
                "ngay": la_ngay,
                "dinh_dang_ngay": dinh_dang_ngay(kt_d) if la_ngay else None,
                "co_dinh_nghia": bool(d),
                # 19/11/2026: trường PHÂN LOẠI CÓ MÃ (radio/dropdown/yesno/truefalse/checkbox) chỉ chứa mã đã định
                # nghĩa — không chứa được số điện thoại/họ tên ⇒ miễn phép chặn theo TÊN cột, đúng luật cổng
                # tiếp nhận/làm sạch/khoá (`import_real_dataset.cot_phan_loai_tu_variables`).
                "phan_loai_co_ma": bool(d) and (cot != goc or loai in LOAI_PHAN_LOAI_CO_MA) and bool(nhan_gt)
                and not tu_do,
                "nhan": cat_byte(nhan, TRAN_NHAN_BIEN),
                "nhan_gia_tri": {k: cat_byte(v, TRAN_NHAN_GIA_TRI) for k, v in nhan_gt.items()},
                "muc_do": muc,
                "ma_chu": ma_chu,
                "ma_thieu": [(k, cat_byte(v, TRAN_NHAN_GIA_TRI)) for k, v in cap_thieu],
                "menh_de_thieu": menh_de,
                "thieu_chuoi": thieu_chuoi,
                "ma_thieu_so": list(ma_so_ap),
                "muc": sorted(t["gia_tri"], key=lambda v: (_so(v) is None, _so(v) or 0, v))
                if not t["nhieu_muc"]
                else None,
            }
        )
        if khong_so_con and d.get("kiem_tra", "") in ("integer", "number"):
            canh_bao.append(
                f"{cot}: từ điển ghi kiểu số nhưng có giá trị chữ ngoài mã thiếu "
                f"({len(khong_so_con)} giá trị) — đọc dạng chuỗi"
            )
    # Kiểm toàn diện 19/11/2026: RCT chân thực có tiêu chí chọn «tc_dien_thoai» (Có điện thoại — yesno) ⇒ bản cũ chặn
    # xuat-sav (mã 3) ⇒ nửa SPSS của kiểm chéo G6 «TU_CHOI» cho MỌI phân tích dù R khớp 8/8. Cột văn bản/số mang tên
    # nghi định danh vẫn bị chặn.
    pii = _quet_pii_ten([b["cot"] for b in ke if not b["bo"] and not b["phan_loai_co_ma"]])
    if pii:
        raise TuChoi("tên cột nghi định danh — khử định danh trước khi xuất SPSS: " + "; ".join(pii))
    if de_xuat:
        canh_bao.append(
            f"{len(de_xuat)} mã lựa chọn có nhãn giống mã thiếu (Không biết/Không nhớ/Từ chối…) CHƯA khai thiếu — "
            "xem spss/de-xuat-ma-thieu.csv; thống kê viên quyết, ghi vào _ma-thieu-theo-bien.csv (mẫu glob được)"
        )
    return ke, canh_bao, de_xuat


def _rong_so(b: dict) -> int:
    """Độ rộng định dạng số: đủ cho phần nguyên + số lẻ LỚN NHẤT giữa định nghĩa và dữ liệu (đọc «1.00» không cụt)."""
    return max(8, b["nguyen"] + max(b["le"], b.get("le_du_lieu", b["le"])) + 2)


def _dinh_dang(b: dict) -> str:
    if b.get("ngay"):
        return "SDATE10"  # đọc ngày ISO (đo SPSS 31: «2026-01-15» ⇒ đúng ngày)
    if b["so"] and not b["doc_chuoi_roi_doi"]:
        return f"F{_rong_so(b)}.{b['le']}"
    return f"A{max(1, b['rong'])}"


def dinh_dang_cuoi(b: dict) -> str:
    """Định dạng SPSS CUỐI CÙNG của biến trong .sav (sau ALTER TYPE nếu đọc chuỗi rồi đổi) — cho format.spss .rds."""
    if b.get("ngay"):
        return b.get("dinh_dang_ngay") or "SDATE10"
    if b["so"]:
        return f"F{_rong_so(b)}.{b['le']}"
    return f"A{max(1, b['rong'])}"


def nhom_cu_phap(lenh: str, cap: list[tuple[str, str]]) -> list[str]:
    """«VARIABLE WIDTH a b (8) /c (12).» — gom biến cùng giá trị (thứ tự xuất hiện), mỗi nhóm một mệnh đề."""
    nhom: dict[str, list[str]] = {}
    for ten, gt in cap:
        nhom.setdefault(gt, []).append(ten)
    if not nhom:
        return []
    # MỖI nhóm một dòng vật lý: SPSS báo «syntax is incomplete» khi một dòng dài quá ~1024 byte (đo 15/11/2026: 50
    # biến trên một dòng 1120 byte ⇒ xuat-sav hỏng)
    return [f"{lenh} " + "\n  /".join(f"{goi_ds(ds)} ({gt})" for gt, ds in nhom.items()) + "."]


def _chu_thich(s: str) -> str:
    """Một dòng chú thích SPSS. PHẢI kết thúc bằng dấu chấm: chú thích không có dấu chấm nuốt luôn lệnh kế tiếp (đo
    14/11/2026 — `SET UNICODE=ON.` của bản cũ không bao giờ chạy)."""
    s = re.sub(r"\s+", " ", s).strip()
    return "* " + (s if s.endswith(".") else s + ".")


def cu_phap_nhan_bien(csv_p: Path, sav_p: Path, ke: list[dict], *, ghi_chu: list[str]) -> str:
    dong = [
        _chu_thich("Sinh bởi tools/cau_noi_spss.py xuat-sav — KHÔNG sửa tay (sinh lại từ từ điển G5)."),
        *[_chu_thich(g) for g in ghi_chu],
        "SET UNICODE=ON.",
        "SET OLANG=ENGLISH.",
        f"GET DATA /TYPE=TXT /FILE={dd_spss(csv_p)} /ENCODING='UTF8'",
        '  /DELCASE=LINE /DELIMITERS="," /QUALIFIER=\'"\' /ARRANGEMENT=DELIMITED /FIRSTCASE=2',
        "  /VARIABLES=",
    ]
    dong += [f"    {b['ten']} {_dinh_dang(b)}" for b in ke]
    dong[-1] += "."
    giu = [b for b in ke if not b["bo"]]
    ngay_khac = [b for b in giu if b.get("ngay") and dinh_dang_cuoi(b) != "SDATE10"]
    if ngay_khac:
        dong.append("FORMATS " + " /".join(f"{b['ten']} ({dinh_dang_cuoi(b)})" for b in ngay_khac) + ".")
    for b in giu:
        if b["doc_chuoi_roi_doi"]:
            ma = " ".join(f"('{k}'='{v}')" for k, v in b["ma_chu"].items())
            dong += [
                f"RECODE {b['ten']} {ma}.",
                f"ALTER TYPE {b['ten']} (F{_rong_so(b)}.{b['le']}).",
            ]
    dong.append("VARIABLE LABELS")
    dong += [f"  {'/' if k else ''}{b['ten']} {chuoi_spss(b['nhan'])}" for k, b in enumerate(giu)]
    dong[-1] += "."
    khoi_nhan = []
    for b in giu:
        cap = dict(b["nhan_gia_tri"])
        cap.update(dict(b["ma_thieu"]))
        gia = []
        for ma, nhan in cap.items():
            if b["so"] and _so(ma) is None:
                continue  # mã chữ không gắn được cho biến số
            ma_s = ma if b["so"] else "'" + ma.replace("'", "''") + "'"
            gia.append(f"    {ma_s} {chuoi_spss(nhan)}")
        if gia:
            khoi_nhan.append((b["ten"], gia))
    if khoi_nhan:
        dong.append("VALUE LABELS")
        for k, (ten, gia) in enumerate(khoi_nhan):
            dong.append(f"  {'/' if k else ''}{ten}")
            dong += gia
        dong[-1] += "."
    for muc in ("SCALE", "ORDINAL", "NOMINAL"):
        ds = [b["ten"] for b in giu if b["muc_do"] == muc]
        if ds:
            dong.append(f"VARIABLE LEVEL {goi_ds(ds)} ({muc}).")
    # E5 (15/11/2026): vai trò / mục tiêu / mã câu (ma trận) và khoảng hợp lệ (từ điển) theo biến vào .sav.
    for b in giu:
        tt = [f"{k}({chuoi_spss(v)})" for k, v in thuoc_tinh_ky_vong(b).items()]
        if tt:
            dong.append(f"VARIABLE ATTRIBUTE VARIABLES={b['ten']} ATTRIBUTE={' '.join(tt)}.")
    # 11 thuộc tính (15/11/2026): Columns + Align + Role đặt TƯỜNG MINH cho MỌI biến (không để mặc định ngầm).
    dong += nhom_cu_phap("VARIABLE WIDTH", [(b["ten"], str(cot_hien(b))) for b in giu])
    dong += nhom_cu_phap("VARIABLE ALIGNMENT", [(b["ten"], can_le(b)) for b in giu])
    vai: dict[str, list[str]] = {}
    for b in giu:
        vai.setdefault(vai_tro_spss(b), []).append(b["ten"])
    if vai:
        dong.append("VARIABLE ROLE " + "\n  ".join(f"/{k} {goi_ds(v)}" for k, v in vai.items()) + ".")
    for b in giu:
        if b["so"] and b["menh_de_thieu"]:
            dong.append(f"MISSING VALUES {b['ten']} ({b['menh_de_thieu']}).")
        elif not b["so"] and b["thieu_chuoi"]:
            gia = ", ".join("'" + x.replace("'", "''") + "'" for x in b["thieu_chuoi"])
            dong.append(f"MISSING VALUES {b['ten']} ({gia}).")
    bo = [b["ten"] for b in ke if b["bo"]]
    luu = f"SAVE OUTFILE={dd_spss(sav_p)} /COMPRESSED"
    luu += f"\n  /DROP={goi_ds(bo)}." if bo else "."
    dong += ["EXECUTE.", luu, ""]
    return ngat_dong_dai("\n".join(dong))


# ───────────────────────────── khứ hồi từng ô (E3) + kiểm từ điển .sav (E2) ─────────────────────────────
#
# Luật GET DATA /TYPE=TXT (SPSS 31.0.1, SET UNICODE=ON, ENCODING='UTF8', DELIMITED) — ĐO THẬT 14/11/2026 bằng
# `spss_chay_nen.py --du-lieu`, không đoán:
#   · biến SỐ (F): độ rộng/số lẻ của định dạng KHÔNG cắt/làm tròn giá trị (F3.0 vẫn đọc đủ 123456789012 và
#     1.2345678901234567); ô rỗng hoặc chỉ dấu cách ⇒ SYSMIS; dấu cách đầu/cuối bỏ qua (« 2 » ⇒ 2); TAB không bỏ
#     («\t3» ⇒ SYSMIS); «NA», «nan», «Inf», «1_000», «3,5», «1,000», «$5», «5%», chữ số Ả Rập, số ngoài miền double
#     ⇒ SYSMIS; «1e3», «1E+02», «+5», «.5», «5.», «007», «-0» ⇒ như float(); «1d3» ⇒ 1000 (Python từ chối «1d3» nên
#     cột đó không bao giờ là biến số trong kế hoạch).
#   · bộ đọc số của SPSS KHÔNG làm tròn đúng tuyệt đối: 662/3000 số ngẫu nhiên 15–17 chữ số có nghĩa (hoặc số mũ lớn)
#     lệch float() của Python 1–6 ulp (R 4.6.2 lệch y hệt) ⇒ so số theo SAI_SO_ULP — lệch thật do hỏng dữ liệu không
#     bao giờ ở cỡ 1e-15 tương đối.
#   · biến CHUỖI (A): giữ khoảng trắng ĐẦU và tab; dấu cách CUỐI mất (đệm); quá độ rộng ⇒ cắt theo BYTE nhưng không cắt
#     giữa một ký tự («Việt» trong A4 ⇒ «Vi»); ô có nháy kép ("a""b", "x,y") đọc đúng.
#   · cấu trúc: dòng TRỐNG bị BỎ (csv.reader của Python trả một dòng rỗng ⇒ số ca lệch); dòng thiếu ô ⇒ ô cuối rỗng;
#     dòng thừa ô ⇒ phần thừa bị bỏ; ô có XUỐNG DÒNG trong nháy ⇒ SPSS TÁCH thành hai ca (dịch dòng) — Python đọc một ô.
#   · ALTER TYPE chuỗi → số dùng CÙNG bộ đọc số (kết quả trùng từng bit với đọc thẳng F).
SAI_SO_ULP = 8
TRAN_MAU_LECH = 20


def _gop(s) -> str:
    """Chuỗi đúng như SPSS nhận qua chuoi_spss(): gộp mọi khoảng trắng thành một dấu cách, bỏ đầu/cuối."""
    return re.sub(r"\s+", " ", str(s)).strip()


def doc_hang_csv(p: Path) -> tuple[list[str], list[list[str]]]:
    """Tiêu đề + mọi dòng dữ liệu, đọc ĐÚNG như quet_csv (utf-8-sig, csv.reader) — cùng số dòng với `so_ca_csv`."""
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        return next(r, []), list(r)


def gia_tri_ky_vong(b: dict, o: str | None, *, ngay_r: bool = False) -> float | str | None:
    """Giá trị .sav/.rds PHẢI chứa cho ô nguồn `o` theo kế hoạch biến `b` (None = SYSMIS/NA).

    Biến số: ô rỗng/khoảng trắng ⇒ None; mã thiếu CHỮ (ma_chu) ⇒ mã số thay (−9991…); còn lại float(ô) — kế hoạch chỉ
    gọi một cột là SỐ khi MỌI giá trị (đã strip, như quet_csv) là số hữu hạn hoặc mã chữ đã khai. Biến chuỗi: ô gốc bỏ
    dấu cách CUỐI (SPSS đệm/bỏ dấu cách cuối; khoảng trắng đầu giữ nguyên); dòng thiếu ô ⇒ «»."""
    if b.get("ngay"):  # SPSS: số giây từ 14/10/1582; R (ngay_r): số ngày từ 01/01/1970
        dt = ngay_iso(o)
        if dt is None:
            return None
        if ngay_r:
            return float((dt - __import__("datetime").date(1970, 1, 1)).days)
        return float((dt - NGAY_GOC_SPSS).days * 86400)
    if b["so"]:
        s = (o or "").strip()
        if s == "":
            return None
        if s in b.get("ma_chu", {}):
            return float(b["ma_chu"][s])
        x = _so(s)
        return x
    return (o or "").rstrip(" ")


def _khop_so(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if a == b:
        return True
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= SAI_SO_ULP * math.ulp(max(abs(a), abs(b)))


_SO_NGUYEN_15 = re.compile(r"[+-]?[0-9]{1,15}")


def vuot_do_chinh_xac(o: str | None) -> bool:
    """Ô SỐ mà double (SPSS/R/pandas) KHÔNG lưu đúng được: giá trị thập phân ≠ giá trị của double gần nhất
    (vd 12345678901234567 ⇒ 12345678901234568). Ngưỡng ulp sẽ che lệch này ⇒ phải báo riêng. «0.1» không tính."""
    s = (o or "").strip()
    try:
        return Decimal(s) != Decimal(repr(float(s)))
    except (InvalidOperation, ValueError, OverflowError):
        return False


def khop_o(b: dict, ky_vong, nhan_duoc, o: str | None = None) -> bool:
    """`o` = ô nguồn: số NGUYÊN ≤ 15 chữ số (mã, số đếm) phải trùng TUYỆT ĐỐI — ngưỡng ulp chỉ cho số thực dài, nơi bộ
    đọc của SPSS/R lệch float() vài ulp (ở 1e15, 8 ulp = 1 đơn vị: 999999999999999 không được «khớp» 1e15)."""
    if b["so"]:
        if isinstance(nhan_duoc, str):
            return False
        nd = None if nhan_duoc is None else float(nhan_duoc)
        if o is not None and _SO_NGUYEN_15.fullmatch(o.strip()) and ky_vong is not None and nd is not None:
            return ky_vong == nd
        return _khop_so(ky_vong, nd)
    return isinstance(nhan_duoc, str) and nhan_duoc == ky_vong


def la_chu_tu_do(b: dict) -> bool:
    """Biến chuỗi KHÔNG có nhãn giá trị (văn bản tự do, mã phiếu…) ⇒ che giá trị trong báo cáo (có thể chứa PII)."""
    return not b["so"] and not b.get("nhan_gia_tri")


def _hien(b: dict, x) -> str:
    if x is None:
        return "SYSMIS/NA" if b["so"] else "∅"
    if isinstance(x, str):
        if la_chu_tu_do(b):
            return f"‹chuỗi {len(x)} ký tự · {len(x.encode('utf-8'))} byte›"
        return repr(x)
    return repr(float(x))


def _loai_lech(b: dict, ky_vong, nhan_duoc) -> str:
    if b["so"]:
        if isinstance(nhan_duoc, str):
            return "biến số thành chuỗi"
        if ky_vong is not None and nhan_duoc is None:
            return "mất số (đọc thành SYSMIS — ký tự lạ, dấu phẩy thập phân, tab, chữ số không phải ASCII?)"
        if ky_vong is None:
            return "ô trống thành số"
        return "lệch số"
    if not isinstance(nhan_duoc, str):
        return "mất chuỗi"
    kv_b, nd_b = ky_vong.encode("utf-8"), nhan_duoc.encode("utf-8")
    if len(nd_b) < len(kv_b) and ky_vong.startswith(nhan_duoc):
        return f"cắt cụt theo độ rộng (A{b.get('rong', '?')}: {len(kv_b)} → {len(nd_b)} byte)"
    if "�" in nhan_duoc:
        return "hỏng mã hoá (ký tự thay U+FFFD)"
    for ma in ("cp1252", "latin-1"):
        try:
            if kv_b.decode(ma) == nhan_duoc:
                return f"hỏng mã hoá tiếng Việt (UTF-8 đọc thành {ma})"
        except UnicodeDecodeError:
            continue
    import unicodedata

    if unicodedata.normalize("NFC", ky_vong) == unicodedata.normalize("NFC", nhan_duoc):
        return "khác dạng chuẩn hoá Unicode (NFC/NFD)"
    if nhan_duoc.strip() == ky_vong.strip():
        return "khác khoảng trắng đầu"
    return "lệch chuỗi"


def so_sanh_gia_tri(
    csv_p: Path, ke: list[dict], bien: list[str], ca: list[list], *, tran_mau: int = TRAN_MAU_LECH,
    ngay_r: bool = False,
) -> dict:
    """So TỪNG biến giữ lại × TỪNG ca của bản đọc lại (.sav qua spss.Cursor, hoặc .rds qua R) với giá trị kỳ vọng suy từ
    CSV nguồn qua CÙNG kế hoạch biến `ke`. Ca i của bản đọc lại phải khớp dòng dữ liệu i của CSV (thứ tự giữ nguyên).

    Trả {trang_thai KHOP|LECH, so_o, so_lech, so_ca_nguon, so_ca_doc, so_bien, mau_lech[≤ tran_mau] (giá trị biến chữ tự
    do đã che), lech_theo_bien, ghi_chu}."""
    giu = [b for b in ke if not b["bo"]]
    tieu_de, hang = doc_hang_csv(csv_p)
    cot = {c: i for i, c in enumerate(tieu_de)}
    vi_tri = {t: j for j, t in enumerate(bien)}
    so_o, so_lech, mau, theo_bien, ghi_chu = len(hang) * len(giu), 0, [], {}, []

    def ghi(i: int, b: dict, kv, nd, loai: str | None = None) -> None:
        nonlocal so_lech
        so_lech += 1
        theo_bien[b["ten"]] = theo_bien.get(b["ten"], 0) + 1
        if len(mau) < tran_mau:
            mau.append(
                {
                    "ca": i + 1,
                    "bien": b["ten"],
                    "ky_vong": _hien(b, kv),
                    "nhan_duoc": _hien(b, nd) if loai is None else "—",
                    "loai": loai or _loai_lech(b, kv, nd),
                }
            )

    thieu_bien = [b["ten"] for b in giu if b["ten"] not in vi_tri or b["cot"] not in cot]
    if thieu_bien:
        ghi_chu.append("biến có trong kế hoạch nhưng KHÔNG có trong bản đọc lại: " + ", ".join(thieu_bien[:12]))
    dau_lech: int | None = None
    for i, dong in enumerate(hang):
        hang_doc = ca[i] if i < len(ca) else None
        for b in giu:
            ci = cot.get(b["cot"])
            o = dong[ci] if ci is not None and ci < len(dong) else None
            kv = gia_tri_ky_vong(b, o, ngay_r=ngay_r)
            if hang_doc is None:
                ghi(i, b, kv, None, "thiếu ca trong bản đọc lại")
            elif b["ten"] not in vi_tri:
                ghi(i, b, kv, None, "thiếu biến trong bản đọc lại")
            elif b["so"] and not b.get("ngay") and o is not None and o.strip() not in b.get("ma_chu", {}) \
                    and vuot_do_chinh_xac(o):
                ghi(i, b, kv, hang_doc[vi_tri[b["ten"]]], "vượt độ chính xác double (> 15 chữ số có nghĩa) — .sav/.rds "
                    "lưu giá trị KHÁC nguồn; nếu là MÃ, giữ dạng chữ ở nguồn")  # fmt: skip
            elif not khop_o(b, kv, hang_doc[vi_tri[b["ten"]]], o):
                ghi(i, b, kv, hang_doc[vi_tri[b["ten"]]])
            else:
                continue
            if dau_lech is None:
                dau_lech = i
    for i in range(len(hang), len(ca)):  # bản đọc lại THỪA ca (ô nhiều dòng bị tách, …)
        so_lech += 1
        if len(mau) < tran_mau:
            mau.append({"ca": i + 1, "bien": "*", "ky_vong": "—", "nhan_duoc": "ca thừa", "loai": "thừa ca"})
        dau_lech = len(hang) if dau_lech is None else dau_lech
    if len(ca) != len(hang):
        ghi_chu.append(f"số ca: CSV {len(hang)} dòng dữ liệu, bản đọc lại {len(ca)} ca")

    def khop_hang(i_ca: int, i_nguon: int) -> bool:
        """Ca i_ca của bản đọc lại khớp TRỌN dòng nguồn i_nguon (mọi biến)?"""
        if not (0 <= i_ca < len(ca) and 0 <= i_nguon < len(hang)):
            return False
        d = hang[i_nguon]
        return all(
            b["ten"] in vi_tri
            and khop_o(
                b,
                gia_tri_ky_vong(b, d[cot[b["cot"]]] if cot[b["cot"]] < len(d) else None, ngay_r=ngay_r),
                ca[i_ca][vi_tri[b["ten"]]],
                d[cot[b["cot"]]] if cot[b["cot"]] < len(d) else None,
            )
            for b in giu
            if b["cot"] in cot
        )

    if dau_lech is not None and dau_lech < min(len(hang), len(ca)):
        r = dau_lech
        if khop_hang(r, r + 1) or khop_hang(r + 1, r + 2):  # bản đọc lại thiếu một dòng nguồn
            ghi_chu.append(f"nghi DỊCH DÒNG từ ca {r + 1}: bản đọc lại đã BỎ một dòng (dòng trống?)")
        elif khop_hang(r + 1, r) or khop_hang(r + 2, r + 1):  # bản đọc lại thêm một ca (một ô bị tách đôi)
            ghi_chu.append(f"nghi DỊCH DÒNG từ ca {r + 1}: bản đọc lại đã CHÈN thêm một ca (ô có xuống dòng bị tách?)")
    so_0_dau = [
        b["ten"]
        for b in giu
        if b["so"]
        and b["cot"] in cot
        and any(
            re.match(r"[+-]?0\d", (d[cot[b["cot"]]] if cot[b["cot"]] < len(d) else "").strip())
            and (d[cot[b["cot"]]].strip() not in b.get("ma_chu", {}))
            for d in hang
        )
    ]
    if so_0_dau:  # TƯ VẤN, không tính lệch: pandas cũng đọc «007» thành 7
        ghi_chu.append(
            "biến SỐ có giá trị mang số 0 đứng đầu (vd «007») — .sav/.rds lưu dạng số nên mất số 0 đầu; nếu đó là MÃ "
            "(mã vùng, mã phiếu) hãy giữ dạng chữ ở nguồn: " + ", ".join(so_0_dau[:12])
        )
    return {
        "trang_thai": "KHOP" if so_lech == 0 else "LECH",
        "so_o": so_o,
        "so_lech": so_lech,
        "so_ca_nguon": len(hang),
        "so_ca_doc": len(ca),
        "so_bien": len(giu),
        "sai_so_ulp": SAI_SO_ULP,
        "mau_lech": mau,
        "lech_theo_bien": theo_bien,
        "ghi_chu": ghi_chu,
    }


def bao_cao_lech(kq: dict, *, tieu_de: str, tran: int = 10) -> list[str]:
    """Báo cáo gọn: N lệch đầu (ca · biến · kỳ vọng · nhận được · loại) + ghi chú. Giá trị biến chữ tự do đã che."""
    dong = [f"{tieu_de}: {kq.get('so_lech', 0)} ô lệch / {kq.get('so_o', 0)} ô"]
    for m in (kq.get("mau_lech") or [])[:tran]:
        dong.append(f"   ca {m['ca']} · {m['bien']}: kỳ vọng {m['ky_vong']} — nhận {m['nhan_duoc']} ({m['loai']})")
    con = kq.get("so_lech", 0) - min(tran, len(kq.get("mau_lech") or []))
    if con > 0:
        dong.append(f"   … còn {con} ô lệch (theo biến: {kq.get('lech_theo_bien')})")
    dong += [f"   • {g}" for g in kq.get("ghi_chu") or []]
    return dong


def ky_vong_nhan_gia_tri(b: dict) -> dict:
    """Nhãn giá trị .sav PHẢI có theo kế hoạch — cùng luật cu_phap_nhan_bien(): nhãn lựa chọn + nhãn mã thiếu (mã thiếu
    ghi sau nên thắng khi trùng mã); biến số bỏ mã chữ; nhãn gộp khoảng trắng như chuoi_spss()."""
    cap = dict(b["nhan_gia_tri"])
    cap.update(dict(b["ma_thieu"]))
    ra: dict = {}
    for ma, nhan in cap.items():
        if b["so"]:
            x = _so(ma)
            if x is not None:
                ra[x] = _gop(nhan)
        else:
            ra[ma.rstrip(" ")] = _gop(nhan)
    return ra


def _gia_tri_thieu(x, so: bool):
    if isinstance(x, str) and x.strip() in ("LO", "HI", "LOWEST", "HIGHEST"):
        return "LO" if x.strip().startswith("LO") else "HI"
    return float(x) if so else str(x).rstrip(" ")


def ky_vong_thieu(b: dict) -> dict:
    """MISSING VALUES theo kế hoạch ⇒ {roi: [giá trị rời, đã xếp], khoang: [thấp, cao] | None} (LO/HI giữ chữ)."""
    if not b["so"]:
        return {"roi": sorted(x.rstrip(" ") for x in b.get("thieu_chuoi") or []), "khoang": None}
    roi, khoang = [], None
    for t in (b.get("menh_de_thieu") or "").split(","):
        t = t.strip()
        if not t:
            continue
        if " THRU " in t:
            lo, hi = t.split(" THRU ", 1)
            khoang = [_gia_tri_thieu(lo, True), _gia_tri_thieu(hi, True)]
        else:
            roi.append(float(t))
    return {"roi": sorted(roi), "khoang": khoang}


def thieu_tu_spss(th: list | None, so: bool) -> dict:
    """missingValues của spss.Dataset ([kiểu, a, b, c] — kiểu 1–3 rời, −2 khoảng, −3 khoảng + rời) ⇒ cùng khuôn
    ky_vong_thieu. Chuỗi bỏ dấu cách đệm (SPSS lưu mã thiếu chuỗi đệm tới 8 byte)."""
    th = list(th or [0])
    k = int(th[0] or 0)
    if k in (-2, -3):
        roi = [_gia_tri_thieu(th[3], so)] if k == -3 and len(th) > 3 and th[3] is not None else []
        return {"roi": sorted(roi), "khoang": [_gia_tri_thieu(th[1], so), _gia_tri_thieu(th[2], so)]}
    return {"roi": sorted(_gia_tri_thieu(x, so) for x in th[1 : 1 + max(0, k)] if x is not None), "khoang": None}


def kiem_tu_dien_sav(ke: list[dict], td: dict) -> dict:
    """Từ điển .sav (dump `--tu-dien`, đọc bằng SPSS) so với kế hoạch theo ĐỦ 11 thuộc tính Variable View của SPSS
    (bác sĩ 15/11/2026) — Name (tên + thứ tự) · Type (số/chuỗi) · Width · Decimals · Label · Values (cả nhãn mã thiếu) ·
    Missing · Columns · Align · Measure · Role — cộng thuộc tính tuỳ biến (VaiTro · MucTieu · CauHoi · KhoangHopLe ·
    NguonMucDo).

    Trả {trang_thai KHOP|LECH, so_lech, lech[...], chua_do[...], theo_bien{tên: {thuộc tính: True|False|None}}};
    None = bản SPSS/dump không trả thuộc tính đó (CHƯA ĐO — không phải khớp)."""
    giu = [b for b in ke if not b["bo"]]
    ds = td.get("bien") or []
    lech: list[str] = []
    chua_do: set[str] = set()
    theo_bien: dict[str, dict] = {}
    ten_ke, ten_sav = [b["ten"] for b in giu], [v.get("ten") for v in ds]
    if ten_ke != ten_sav:
        thieu = [t for t in ten_ke if t not in ten_sav]
        thua = [t for t in ten_sav if t not in ten_ke]
        lech.append(
            "tên/thứ tự biến khác kế hoạch"
            + (f" — thiếu: {', '.join(thieu[:8])}" if thieu else "")
            + (f" — thừa: {', '.join(str(t) for t in thua[:8])}" if thua else "")
            + (" — cùng tập biến nhưng KHÁC thứ tự" if not thieu and not thua else "")
        )
    theo_ten = {v.get("ten"): v for v in ds}
    for vi, b in enumerate(giu):
        v = theo_ten.get(b["ten"])
        kt: dict[str, bool | None] = dict.fromkeys(THUOC_TINH_11)
        theo_bien[b["ten"]] = kt
        if v is None:
            kt["Name"] = False
            continue
        kt["Name"] = vi < len(ten_sav) and ten_sav[vi] == b["ten"]
        kieu = v.get("kieu")
        if b["so"] and kieu != 0:
            lech.append(f"{b['ten']}: kế hoạch là biến SỐ nhưng .sav là chuỗi (A{kieu})")
            kt["Type"] = False
            continue
        kt["Type"] = True
        if not b["so"] and kieu == 0:
            lech.append(f"{b['ten']}: kế hoạch là biến CHUỖI nhưng .sav là số")
            kt["Type"] = False
            continue
        if not b["so"]:
            kt["Width"] = kieu == max(1, b["rong"])
            if not kt["Width"]:
                lech.append(f"{b['ten']}: kế hoạch là chuỗi A{max(1, b['rong'])} nhưng .sav có kiểu {kieu}")
        # Width + Decimals từ định dạng SPSS trả về (SPSS ghi «F8» khi 0 số lẻ — so theo số, không so chuỗi)
        if "dinh_dang" in v:
            ky_vong, co = dinh_dang_tach(dinh_dang_cuoi(b)), dinh_dang_tach(v.get("dinh_dang"))
            if kt["Width"] is None:
                kt["Width"] = co is not None and co[:2] == ky_vong[:2]
                if not kt["Width"]:
                    lech.append(f"{b['ten']}: định dạng (Width) {v.get('dinh_dang')} — kỳ vọng {dinh_dang_cuoi(b)}")
            kt["Decimals"] = co is not None and co[2] == ky_vong[2]
            if not kt["Decimals"]:
                lech.append(f"{b['ten']}: số lẻ (Decimals) {v.get('dinh_dang')} — kỳ vọng {dinh_dang_cuoi(b)}")
        else:
            chua_do.add("Width/Decimals (định dạng)")
        kt["Label"] = (v.get("nhan") or "") == _gop(b["nhan"])
        if not kt["Label"]:
            lech.append(f"{b['ten']}: nhãn biến khác kế hoạch")
        ngt = {}
        for k, nhan in (v.get("nhan_gia_tri") or {}).items():
            ngt[float(k) if b["so"] else str(k).rstrip(" ")] = nhan
        kv = ky_vong_nhan_gia_tri(b)
        kt["Values"] = ngt == kv
        if not kt["Values"]:
            thieu = sorted(str(k) for k in set(kv) - set(ngt))
            thua = sorted(str(k) for k in set(ngt) - set(kv))
            sai = sorted(str(k) for k in set(kv) & set(ngt) if kv[k] != ngt[k])
            lech.append(
                f"{b['ten']}: nhãn giá trị khác kế hoạch"
                + (f" — thiếu mã {', '.join(thieu[:8])}" if thieu else "")
                + (f" — thừa mã {', '.join(thua[:8])}" if thua else "")
                + (f" — sai nhãn mã {', '.join(sai[:8])}" if sai else "")
            )
        kt["Missing"] = thieu_tu_spss(v.get("thieu"), b["so"]) == ky_vong_thieu(b)
        if not kt["Missing"]:
            lech.append(
                f"{b['ten']}: MISSING VALUES khác kế hoạch (kỳ vọng {ky_vong_thieu(b)} — .sav "
                f"{thieu_tu_spss(v.get('thieu'), b['so'])})"
            )
        if "cot_hien" in v:
            kt["Columns"] = int(v.get("cot_hien") or 0) == cot_hien(b)
            if not kt["Columns"]:
                lech.append(f"{b['ten']}: cột hiển thị (Columns) {v.get('cot_hien')} — kỳ vọng {cot_hien(b)}")
        else:
            chua_do.add("Columns (độ rộng cột hiển thị)")
        if "can_le" in v:
            kt["Align"] = can_le_spss(v.get("can_le")) == can_le(b)
            if not kt["Align"]:
                lech.append(f"{b['ten']}: căn lề (Align) {v.get('can_le')} — kỳ vọng {can_le(b)}")
        else:
            chua_do.add("Align (căn lề)")
        kt["Measure"] = str(v.get("muc_do") or "").upper() == b["muc_do"]
        if not kt["Measure"]:
            lech.append(f"{b['ten']}: mức đo {v.get('muc_do')} khác kế hoạch {b['muc_do']}")
        vt = vai_tro_spss(b)
        if "vai_tro" in v:
            kt["Role"] = str(v.get("vai_tro") or "").strip().upper() == vt
            if not kt["Role"]:
                lech.append(f"{b['ten']}: vai trò SPSS (Role) {v.get('vai_tro')} — kỳ vọng {vt.title()}")
        else:
            chua_do.add("Role (vai trò SPSS)")
        # Thuộc tính tuỳ biến (E5). Bản dump cũ / SPSS không có API ⇒ khoá vắng ⇒ CHƯA ĐO (ghi rõ).
        kv_tt = thuoc_tinh_ky_vong(b)
        if "thuoc_tinh" in v and isinstance(v.get("thuoc_tinh"), dict):
            co_tt = {k: (x[0] if isinstance(x, list) and x else x) for k, x in v["thuoc_tinh"].items()}
            sai_tt = [k for k, x in kv_tt.items() if str(co_tt.get(k, "")).rstrip(" ") != x]
            kt["ThuocTinh"] = not sai_tt
            if sai_tt:
                lech.append(f"{b['ten']}: thuộc tính biến khác kế hoạch ở {', '.join(sai_tt)}")
        elif kv_tt:
            kt["ThuocTinh"] = None
            chua_do.add("thuộc tính tuỳ biến (VARIABLE ATTRIBUTE)")
    return {"trang_thai": "KHOP" if not lech else "LECH", "so_lech": len(lech), "lech": lech,
            "chua_do": sorted(chua_do), "theo_bien": theo_bien}


def doc_lai_sav(py: Path, thu_muc: Path, sav: Path, csv_p: Path, ke: list[dict]) -> dict:
    """MỘT lượt SPSS đọc lại .sav vừa tạo (`--du-lieu` kèm từ điển) ⇒ {khu_hoi, kiem_tu_dien, loi, out, err}."""
    p_dl, p_td = thu_muc / "doc_lai_du_lieu.json", thu_muc / "doc_lai_tu_dien.json"
    ma, out, err = chay_spss(py, ["--du-lieu", str(sav), str(p_dl), str(p_td)], thu_muc=thu_muc)
    luc = datetime.now().astimezone().isoformat(timespec="seconds")
    dl, td = _doc_json(p_dl), _doc_json(p_td)
    if ma != 0 or not dl or not td:
        ly_do = "SPSS không đọc lại được .sav vừa tạo — " + ((err or out).strip()[-400:] or f"mã {ma}")
        loi = {"trang_thai": "LOI", "ly_do": ly_do, "luc": luc}
        return {"khu_hoi": loi, "kiem_tu_dien": dict(loi), "loi": ly_do, "out": out, "err": err}
    kh = so_sanh_gia_tri(csv_p, ke, list(dl.get("bien") or []), list(dl.get("ca") or []))
    ktd = kiem_tu_dien_sav(ke, td)
    kh["luc"] = ktd["luc"] = luc
    return {"khu_hoi": kh, "kiem_tu_dien": ktd, "loi": None, "out": out, "err": err}


# ───────────────────────────── lệnh xuat-sav ─────────────────────────────


def tim_du_lieu_khoa(study: str) -> tuple[Path, dict]:
    """Bộ dữ liệu đã khoá + manifest khoá — kiểm bằng ĐÚNG hàm của cổng (gate_contract.locked_analysis_dataset_blockers,
    dùng chung với run_stats_analysis.py): status LOCKED_FOR_ANALYSIS · analysis_allowed · có và khớp SHA-256."""
    d = thu_muc_de_tai(study)
    meta = _doc_json(d / "study_meta.json")
    rel = (meta.get("real_data_lock") or {}).get("manifest")
    man_p = d / rel if rel else d / "DATA_LOCK_manifest.json"
    man = _doc_json(man_p)
    if not man:
        raise KhongDoDuoc(
            f"chưa có manifest khoá dữ liệu ({man_p.relative_to(BASE) if man_p.is_relative_to(BASE) else man_p}) — "
            "khoá bằng tools/lock_analysis_dataset.py trước, hoặc dùng --data … --ban-nhap cho bản nháp"
        )
    p = Path(man.get("locked_dataset_path") or "")
    if not p.is_absolute():
        p = d / p
    if not p.exists():
        raise KhongDoDuoc(f"manifest khoá trỏ tới {p} nhưng tệp không có trên máy này")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate_contract import locked_analysis_dataset_blockers

    chan, _ = locked_analysis_dataset_blockers(study, str(p), repo_root=EXPORTS.parent)
    if chan:
        if "locked_dataset_checksum_mismatch" in chan:
            raise TuChoi("SHA-256 bộ dữ liệu khoá KHÔNG khớp manifest — dữ liệu đã bị đổi sau khi khoá; dừng")
        raise TuChoi("bộ dữ liệu chưa qua cổng khoá (" + ", ".join(chan) + ") — dùng --data … --ban-nhap cho bản nháp")
    return p, man


# ───────────────────────────── E5 — THUỘC TÍNH TỪNG BIẾN (bác sĩ 15/11/2026) ─────────────────────────────
#: Kiểu biến đã chốt ở ma trận mục tiêu–biến ⇒ mức đo SPSS (thay suy luận từ nhãn lựa chọn).
KIEU_SANG_MUC_DO = {"nhi_phan": "NOMINAL", "danh_dinh": "NOMINAL", "thu_tu": "ORDINAL", "lien_tuc": "SCALE",
                    "dem": "SCALE", "thoi_gian_den_su_kien": "SCALE", "ngay": "SCALE"}
#: Vai trò ma trận ⇒ Role SPSS. Kết cục (cả thời gian/biến cố của sống còn) ⇒ TARGET; biến giải thích/mô tả ⇒ INPUT;
#: cụm/trọng số ⇒ NONE (SPLIT của SPSS chỉ là nhãn tương thích Modeler, không phải split-file — dễ hiểu nhầm).
#: 05/12/2026: «ton_hai» (biến cố bất lợi, SAP §15) là KẾT CỤC an toàn ⇒ TARGET như kết cục phụ.
_VAI_TRO_SPSS = {"ket_cuc_chinh": "TARGET", "ket_cuc_phu": "TARGET", "thoi_gian": "TARGET", "su_kien": "TARGET",
                 "ton_hai": "TARGET",
                 "phoi_nhiem": "INPUT", "yeu_to": "INPUT", "hiep_bien": "INPUT", "phan_tang": "INPUT",
                 "mo_ta": "INPUT", "dinh_nghia_thay_the": "INPUT", "tuan_thu_de_cuong": "INPUT", "cum": "NONE",
                 "trong_so": "NONE", "bo_ghep": "NONE", "bien_ghep": "INPUT", "do_truoc": "INPUT",
                 "lan_do": "TARGET",
                 # 06/12/2026 (M5): phép đo bằng phương pháp so sánh — cùng đại lượng với kết cục chính (Bland–Altman)
                 "phep_do_so_sanh": "TARGET",
                 # 08/12/2026 (việc 3): giai đoạn tuyển Simon — biến thiết kế, không phải dự báo hay kết cục
                 "giai_doan": "NONE",
                 # 10/12/2026 (YC-06): ngẫu nhiên Mendel — mã SNP là khoá dòng; SE ghép cặp với β (không phải dự báo)
                 "ma_bien_the": "NONE", "sai_so_phoi_nhiem": "NONE", "sai_so_ket_cuc": "NONE",
                 # 17/12/2026 (loại 8/23): cờ tiểu thuần tập — biến thiết kế lấy mẫu, không phải dự báo hay kết cục
                 "tieu_thuan_tap": "NONE"}


def _so_hay_none(x) -> float | None:
    """Số hữu hạn hoặc None (ô từ điển REDCap có thể dùng dấu phẩy thập phân)."""
    return _so(str(x).strip().replace(",", ".")) if x is not None else None


def khoang_chu(kh: list | None) -> str:
    """[lo, hi] ⇒ «lo–hi» (đầu mở ghi «…»); None ⇒ «—»."""
    if not kh:
        return "—"
    return "–".join("…" if v is None else (str(int(v)) if float(v).is_integer() else str(v)) for v in kh)


#: 11 thuộc tính một biến trong Variable View của SPSS (bác sĩ 15/11/2026: «biến nhập liệu vào spss phải đảm bảo hoàn
#: thiện đúng, đồng bộ với 11 thuộc tính của biến, với R cũng phải hoàn thiện và đồng bộ»). Mọi biến .sav đặt TƯỜNG MINH
#: cả 11, SPSS đọc lại kiểm cả 11 (E2), .rds mang 11 thuộc tính tương ứng (THUOC_TINH_11_R) và R đọc lại kiểm.
THUOC_TINH_11 = ("Name", "Type", "Width", "Decimals", "Label", "Values", "Missing", "Columns", "Align", "Measure",
                 "Role")
#: Thuộc tính R tương ứng (haven + attr) — bảng dùng cho tài liệu và bảng thuộc tính từng biến.
THUOC_TINH_11_R = {"Name": "tên cột", "Type": "typeof/class", "Width": "format.spss (độ rộng)",
                   "Decimals": "format.spss (số lẻ)", "Label": "label", "Values": "labels",
                   "Missing": "na_values / na_range", "Columns": "display_width", "Align": "align",
                   "Measure": "measure", "Role": "role"}
#: VARIABLE ROLE ⇒ giá trị `Variable.role` SPSS trả khi đọc lại (so không phân biệt hoa thường).
VAI_TRO_SPSS_DOC = {"TARGET": "target", "INPUT": "input", "SPLIT": "split", "NONE": "none", "BOTH": "both"}
_CAN_LE_SO = {0: "LEFT", 1: "RIGHT", 2: "CENTER"}


def dinh_dang_tach(fmt) -> tuple[str, int, int] | None:
    """«F8.2» ⇒ ("F", 8, 2); «F8» ⇒ ("F", 8, 0); «A10» ⇒ ("A", 10, 0); không đọc được ⇒ None."""
    m = re.fullmatch(r"\s*([A-Za-z]+)(\d+)(?:\.(\d+))?\s*", str(fmt or ""))
    return (m[1].upper(), int(m[2]), int(m[3] or 0)) if m else None


def cot_hien_tu_dinh_dang(fmt, ten: str) -> int:
    """Columns (độ rộng cột hiển thị) — đủ thấy cả tên lẫn giá trị: max(8, độ rộng định dạng, độ dài tên), trần 40."""
    tach = dinh_dang_tach(fmt)
    return min(40, max(8, tach[1] if tach else 8, len(str(ten or ""))))


def cot_hien(b: dict) -> int:
    """Columns của một biến trong kế hoạch .sav/.rds (cùng luật với mẫu nhập: cot_hien_tu_dinh_dang)."""
    return cot_hien_tu_dinh_dang(dinh_dang_cuoi(b), b.get("ten"))


def can_le(b: dict) -> str:
    """Align — như mặc định SPSS: biến số căn PHẢI, biến chuỗi căn TRÁI (đặt tường minh để đọc lại kiểm được)."""
    return "RIGHT" if b["so"] else "LEFT"


def can_le_spss(x) -> str:
    """`Variable.alignment` SPSS trả (0/1/2 hoặc chữ) ⇒ LEFT/RIGHT/CENTER."""
    if isinstance(x, int) or str(x).strip().isdigit():
        return _CAN_LE_SO.get(int(x), str(x))
    return str(x or "").strip().upper()


def thuoc_tinh_ky_vong(b: dict) -> dict[str, str]:
    """Thuộc tính tuỳ biến (VARIABLE ATTRIBUTE) một biến PHẢI mang trong .sav — MỘT nguồn cho cú pháp, E2 đọc lại và R
    (`role`/`objective`/`item`/`valid_range`). Chỉ khoá có giá trị."""
    muc_tieu = ";".join(f"MT{x.strip()}" for x in str(b.get("muc_tieu") or "").split(";") if x.strip())
    tt = {"VaiTro": b.get("vai_tro") or "", "MucTieu": muc_tieu, "CauHoi": b.get("cau_hoi") or "",
          "KhoangHopLe": khoang_chu(b["khoang_hop_le"]) if b.get("khoang_hop_le") else "",
          "NguonMucDo": b.get("nguon_muc_do") or ""}
    # gộp khoảng trắng ĐÚNG như SPSS nhận qua chuoi_spss() — .sav, E2 đọc lại và .rds phải cùng một chuỗi
    return {k: _gop(v) for k, v in tt.items() if _gop(v)}


#: Một biến có thể nằm ở nhiều dòng ma trận (vd tuổi: mô tả ở MT1, yếu tố ở MT3) ⇒ vai trò gộp theo thứ tự ưu tiên;
#: vai trò ĐẦU quyết định VARIABLE ROLE. Vai TARGET (kết cục chính/phụ, tổn hại) đứng trước «do_truoc» (INPUT).
UU_TIEN_VAI_TRO = ("ket_cuc_chinh", "ket_cuc_phu", "ton_hai", "lan_do", "do_truoc", "phep_do_so_sanh", "phoi_nhiem",
                   "yeu_to", "hiep_bien", "phan_tang", "cum", "thoi_gian", "su_kien", "trong_so",
                   "dinh_nghia_thay_the", "tuan_thu_de_cuong", "bo_ghep", "bien_ghep", "giai_doan", "ma_bien_the",
                   "sai_so_phoi_nhiem", "sai_so_ket_cuc", "tieu_thuan_tap", "mo_ta")


def vai_tro_spss(b: dict) -> str:
    """Role SPSS của MỌI biến (11 thuộc tính): theo vai trò ưu tiên nhất trong ma trận; mã bản ghi (record_id) ⇒ NONE;
    còn lại ⇒ INPUT (mặc định của SPSS, ghi tường minh để đọc lại kiểm được)."""
    vt = _VAI_TRO_SPSS.get(str(b.get("vai_tro") or "").split(";")[0].strip())
    if vt:
        return vt
    if b.get("la_ma_ban_ghi") or str(b.get("cot") or b.get("ten") or "").lower() == "record_id" or b.get("tu_do"):
        return "NONE"  # mã bản ghi, văn bản tự do («khác, ghi rõ») — không phải biến phân tích
    return "INPUT"


def dong_ma_tran_dat(d: Path, study: str) -> dict[str, dict]:
    """{biến: dòng ma trận GỘP} khi ma trận mục tiêu–biến ĐẠT; chưa đạt/không đọc được ⇒ {}.

    Biến nằm ở nhiều dòng: vai_tro gộp theo UU_TIEN_VAI_TRO («ket_cuc_chinh;mo_ta»), muc_tieu «1;3», cau_hoi gộp; kieu
    khác nhau giữa các dòng ⇒ `kieu` rỗng + `kieu_xung_dot` (E5 chặn; ma trận cũng không ĐẠT — MT-07). MỘT nguồn thuộc
    tính cho .sav (xuat-sav), .rds (xuat-rds) và mẫu nhập SPSS (nhap_lieu_excel mau --dang sav)."""
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        if MT.kiem(Path(d), study)["trang_thai"] != MT.TRANG_THAI_DAT:
            return {}
        dong = MT.doc_ma_tran(Path(d))[0] or []
    except Exception:  # noqa: BLE001 — E4 chặn riêng khi ma trận không dùng được
        return {}
    nhom: dict[str, list[dict]] = {}
    for r in dong:
        ten = str(r.get("bien") or "").strip()
        if ten:
            nhom.setdefault(ten, []).append(r)
    ra: dict[str, dict] = {}
    for ten, ds in nhom.items():
        def gop(cot: str, *, thu_tu=None) -> str:
            gt = list(dict.fromkeys(str(r.get(cot) or "").strip() for r in ds if str(r.get(cot) or "").strip()))
            if thu_tu:
                gt.sort(key=lambda v: thu_tu.index(v) if v in thu_tu else len(thu_tu))
            elif all(v.isdigit() for v in gt):
                gt.sort(key=int)  # mục tiêu theo số thứ tự — không phụ thuộc thứ tự dòng của ma trận
            return ";".join(gt)

        kieu = sorted({str(r.get("kieu") or "").strip() for r in ds} - {""})
        # CẶP (vai trò, mục tiêu) giữ nguyên — sắp theo ưu tiên vai trò rồi số mục tiêu (thẩm định: «yeu_to;mo_ta» đi
        # với «MT1;MT2» trong khi yeu_to thuộc MT2)
        cap = sorted({(str(r.get("vai_tro") or "").strip(), str(r.get("muc_tieu") or "").strip()) for r in ds},
                     key=lambda c: (UU_TIEN_VAI_TRO.index(c[0]) if c[0] in UU_TIEN_VAI_TRO else 99,
                                    int(c[1]) if c[1].isdigit() else 999, c[1]))
        ra[ten] = {"bien": ten, "vai_tro": ";".join(c[0] for c in cap), "muc_tieu": ";".join(c[1] for c in cap),
                   "cau_hoi": gop("cau_hoi"), "kieu": kieu[0] if len(kieu) == 1 else "",
                   "kieu_xung_dot": kieu if len(kieu) > 1 else []}
    return ra


def thuoc_tinh_tu_dong(r: dict, *, kieu_so: bool, la_hop: bool, lo, hi, muc_cu: str) -> dict:
    """Thuộc tính một cột từ dòng ma trận + min/max từ điển: {muc_do, nguon_muc_do, vai_tro, muc_tieu, cau_hoi,
    khoang_hop_le} — luật CHUNG của kế hoạch .sav/.rds và mẫu nhập SPSS (để hai tệp không lệch mức đo/thuộc tính)."""
    kieu = str(r.get("kieu") or "")
    # Chỉ SCALE đòi biến SỐ; thứ bậc/danh định mã chữ (nhe|vua|nang) vẫn mang mức đo của ma trận (SPSS/R đều nhận).
    if not la_hop and kieu in KIEU_SANG_MUC_DO and (kieu_so or KIEU_SANG_MUC_DO[kieu] != "SCALE"):
        muc, nguon = KIEU_SANG_MUC_DO[kieu], "ma_tran"
    else:
        muc, nguon = muc_cu, "suy_luan"
    lo, hi = _so_hay_none(lo), _so_hay_none(hi)
    return {"muc_do": muc, "nguon_muc_do": nguon, "vai_tro": str(r.get("vai_tro") or ""),
            "muc_tieu": str(r.get("muc_tieu") or ""), "cau_hoi": str(r.get("cau_hoi") or ""),
            "khoang_hop_le": [lo, hi] if (lo is not None or hi is not None) else None}


def ap_thuoc_tinh_bien(d: Path, study: str, ke: list[dict], td: dict[str, dict], csv_p: Path) -> dict:
    """E5 — mọi THUỘC TÍNH của từng biến phải đúng khi vào SPSS/R (bác sĩ 15/11/2026: «Với mỗi biến đều có các thuộc
    tính của từng biến hãy đảm bảo nhập đúng vào spss và R; phải luôn đảm bảo sự đồng bộ và thống nhất»).

    Gắn vào kế hoạch: mức đo THEO KIỂU đã chốt ở ma trận (thay suy luận từ nhãn — vd trình độ học vấn thứ bậc từng
    thành danh định), vai trò / mục tiêu / mã câu của ma trận, khoảng hợp lệ của từ điển. Kiểm DỮ LIỆU theo thuộc tính:
    kiểu số mà có chữ, số nguyên mà có số lẻ, ngoài khoảng hợp lệ, mã lựa chọn không có trong danh mục, checkbox khác
    0/1 (mã thiếu khai báo được loại trừ). Trả {"loi": [...], "canh_bao": [...], "bang": [...]}."""
    theo_bien = dong_ma_tran_dat(d, study)
    tieu_de, hang = doc_hang_csv(csv_p)
    vi_tri = {c: i for i, c in enumerate(tieu_de)}
    loi: list[str] = []
    canh_bao: list[str] = []
    bang: list[dict] = []
    for b in ke:
        if b["bo"]:
            continue
        cot = b["cot"]
        goc = re.sub(r"___[^_].*$", "", cot)
        dd = td.get(cot) or td.get(goc) or {}
        r = theo_bien.get(goc) or {}
        kieu = str(r.get("kieu") or "")
        muc_cu = b["muc_do"]
        lo_td, hi_td = dd.get("min"), dd.get("max")
        if str(dd.get("loai") or "").lower() == "slider":  # REDCap: thanh trượt không khai ⇒ 0–100 (như mẫu nhập)
            lo_td, hi_td = lo_td or "0", hi_td or "100"
        b.update(thuoc_tinh_tu_dong(r, kieu_so=b["so"], la_hop=cot != goc, lo=lo_td, hi=hi_td, muc_cu=muc_cu))
        if muc_cu != b["muc_do"]:
            canh_bao.append(f"{b['ten']}: mức đo theo ma trận «{kieu}» ⇒ {b['muc_do']} (suy luận cũ: {muc_cu})")
        lo, hi = b["khoang_hop_le"] or (None, None)
        ma_so = {_ma_so_gon(str(x)) for x in b.get("ma_thieu_so") or []}
        # mã thiếu ĐÃ KHAI: mã chữ của biến số (ma_chu) và mọi mã thiếu của biến CHUỖI (thieu_chuoi: BTR, 99…)
        ma_chu = set((b.get("ma_chu") or {}).keys()) | {x for x in b.get("thieu_chuoi") or [] if x}
        gia_tri = [str(h[vi_tri[cot]]).strip() for h in hang if cot in vi_tri and vi_tri[cot] < len(h)]
        gia_tri = [g for g in gia_tri if g and g not in ma_chu and not (_so(g) is not None and _ma_so_gon(g) in ma_so)]
        van_de: list[str] = []
        if r.get("kieu_xung_dot"):
            van_de.append(f"ma trận khai kiểu KHÁC nhau ở các dòng ({', '.join(r['kieu_xung_dot'])}) — sửa ở G3")
        kt = str(dd.get("kiem_tra") or "").lower()
        # Khai báo THEO ĐỊNH NGHĨA (15/11/2026): định nghĩa số mà dữ liệu có chữ; số lẻ vượt number_Ndp; không có
        # định nghĩa ⇒ khai báo chỉ là suy luận từ dữ liệu (cảnh báo, ghi rõ trong bảng).
        if b.get("lech_dinh_nghia"):
            van_de.append(b["lech_dinh_nghia"])
        m_dp = re.match(r"number_(\d)dp", kt)
        if b["so"] and m_dp:
            vuot = sorted({g for g in gia_tri if "." in g and len(g.split(".", 1)[1].rstrip("0")) > int(m_dp[1])})
            if vuot:
                van_de.append(f"định nghĩa {m_dp[1]} số lẻ nhưng dữ liệu có nhiều hơn: {', '.join(vuot[:5])}")
        if not b.get("co_dinh_nghia", True):
            canh_bao.append(f"{b['ten']} ({cot}): KHÔNG có định nghĩa trong từ điển G5 — khai báo chỉ SUY LUẬN từ "
                            "dữ liệu")
        can_so = kieu in ("lien_tuc", "dem") or (kieu == "thoi_gian_den_su_kien" and not kt.startswith("date"))
        if not b["so"] and can_so:
            van_de.append(f"ma trận khai kiểu số «{kieu}» nhưng dữ liệu có giá trị chữ")
        so = [x for x in (_so(g) for g in gia_tri) if x is not None]
        if b["so"] and (kt == "integer" or kieu == "dem") and any(x != int(x) for x in so):
            van_de.append("biến số NGUYÊN nhưng có giá trị lẻ")
        if b["khoang_hop_le"] and so:
            ngoai = [x for x in so if (lo is not None and x < lo) or (hi is not None and x > hi)]
            if ngoai:  # REDCap: min/max là kiểm MỀM (người nhập được xác nhận giữ) ⇒ CẢNH BÁO, không chặn
                canh_bao.append(f"{b['ten']}: {len(ngoai)} giá trị ngoài khoảng hợp lệ "
                                f"{khoang_chu(b['khoang_hop_le'])} — đối chiếu phiếu gốc / nhật ký truy vấn G5")
                ngoai_kh = f"⚠ {len(ngoai)} giá trị ngoài khoảng {khoang_chu(b['khoang_hop_le'])} (cần đối chiếu)"
            else:
                ngoai_kh = ""
        else:
            ngoai_kh = ""
        if cot != goc:
            sai = sorted({g for g in gia_tri if _ma_so_gon(g) not in ("0", "1")})
            if sai:
                van_de.append(f"checkbox nhận giá trị ngoài 0/1: {', '.join(sai[:5])}")
        elif str(dd.get("loai") or "").lower() in ("radio", "dropdown", "yesno", "truefalse") and b["nhan_gia_tri"]:
            hop_le = {_ma_so_gon(k) for k in b["nhan_gia_tri"]}
            sai = sorted({g for g in gia_tri if _ma_so_gon(g) not in hop_le})
            if sai:
                van_de.append(f"mã lựa chọn không có trong danh mục nhãn giá trị: {', '.join(sai[:5])}")
        for v in van_de:
            loi.append(f"{b['ten']} ({cot}): {v}")
        kiem_dl = [f"✗ {v}" for v in van_de] + ([ngoai_kh] if ngoai_kh else [])
        # VÀNG 6 (thẩm định): khoảng «LO THRU −9991» của mã thiếu chữ không được nuốt giá trị HỢP LỆ
        kh_thieu = ky_vong_thieu(b).get("khoang") if b["so"] else None
        if kh_thieu and so:
            tran = kh_thieu[1] if isinstance(kh_thieu[1], (int, float)) else None
            nuot = sorted({x for x in so if tran is not None and x <= tran})
            if nuot:
                loi.append(f"{b['ten']} ({cot}): giá trị hợp lệ {', '.join(str(x) for x in nuot[:5])} rơi vào "
                           f"khoảng mã thiếu (≤ {tran}) — SPSS/R sẽ coi là thiếu")
        # Biến NGÀY: .sav/.rds lưu chuỗi ISO (chưa lưu kiểu ngày SPSS/R Date) — nói thẳng, không để ✓ che
        if b.get("kieu_dinh_nghia") == "ngay" and not b.get("ngay"):  # ngày-giờ/giờ, hoặc ngày có mã thiếu chữ
            canh_bao.append(f"{b['ten']} ({cot}): biến NGÀY/GIỜ theo định nghĩa nhưng .sav/.rds lưu CHUỖI (ngày-giờ, "
                            "giờ, hoặc có mã thiếu chữ trong cột) — mẫu nhập SPSS lưu kiểu ngày; đổi kiểu trước khi "
                            "tính khoảng thời gian")
        dd_tach = dinh_dang_tach(dinh_dang_cuoi(b)) or ("", 0, 0)
        bang.append({"bien": cot,
                     # ── 11 thuộc tính Variable View của SPSS (cùng giá trị .rds mang theo) ──
                     "ten_spss": b["ten"], "kieu_du_lieu": "số" if b["so"] else "chuỗi", "do_rong": dd_tach[1],
                     # Values = MỌI nhãn giá trị của .sav/.rds (lựa chọn + nhãn mã thiếu)
                     "so_le": dd_tach[2], "nhan": _gop(b["nhan"]),
                     "nhan_gia_tri": {_ma_hien(k): v for k, v in ky_vong_nhan_gia_tri(b).items()},
                     # Missing đúng như MISSING VALUES của .sav — biến chuỗi khai cả ô trống («trống»)
                     "ma_thieu": ([f"MISSING VALUES ({b['menh_de_thieu']})"] if b["so"] and "THRU" in str(
                                     b.get("menh_de_thieu") or "") else [k for k, _ in b["ma_thieu"]] if b["so"] else
                                  ["«trống»" if x == "" else x for x in ky_vong_thieu(b)["roi"]]),
                     "cot_hien": cot_hien(b), "can_le": can_le(b),
                     "muc_do": b["muc_do"], "vai_tro_spss": vai_tro_spss(b),
                     # ── thuộc tính của ma trận/từ điển (VARIABLE ATTRIBUTE / attr .rds) ──
                     "dinh_dang": dinh_dang_cuoi(b), "nguon_muc_do": b["nguon_muc_do"], "kieu_ma_tran": kieu or None,
                     "khoang_hop_le": b["khoang_hop_le"], "vai_tro": b["vai_tro"] or None,
                     "muc_tieu": b["muc_tieu"] or None, "cau_hoi": b["cau_hoi"] or None,
                     "khai_bao_theo": ((f"định nghĩa ({dd.get('loai')}{'/' + kt if kt else ''})"
                                        + (" — ⚠ ngày lưu CHUỖI" if b.get("kieu_dinh_nghia") == "ngay"
                                           and not b.get("ngay") else ""))
                                       if b.get("co_dinh_nghia", True) and dd
                                       else "⚠ suy luận từ dữ liệu (không có định nghĩa)"),
                     "kiem_du_lieu": kiem_dl or ["✓ đạt"]})
    return {"loi": loi, "canh_bao": canh_bao, "bang": bang}


def ap_va_chan_e5(d: Path, study: str, ke: list[dict], td: dict[str, dict], csv_p: Path) -> dict:
    """E5 cho CẢ .sav lẫn .rds (cùng hàm ⇒ cùng mức đo/vai trò/khoảng): in cảnh báo, chặn khi dữ liệu sai thuộc tính."""
    e5 = ap_thuoc_tinh_bien(d, study, ke, td, csv_p)
    for c in e5["canh_bao"]:
        print(f"  ↻ {c}")
    if e5["loi"]:
        raise TuChoi(
            "E5 — THUỘC TÍNH BIẾN không khớp dữ liệu (nhập chưa đúng): " + " · ".join(e5["loi"][:8])
            + (" …" if len(e5["loi"]) > 8 else "") + ". Đối chiếu PHIẾU GỐC, sửa ở nguồn nhập rồi xuất lại"
        )
    return e5


def _ma_hien(k) -> str:
    """Mã giá trị để HIỂN THỊ (1.0 ⇒ «1», −9991.0 ⇒ «-9991», chuỗi giữ nguyên)."""
    if isinstance(k, float) and k.is_integer():
        return str(int(k))
    return str(k)


def trang_thai_11(kt: dict | None) -> str:
    """{thuộc tính: True|False|None} của một biến ⇒ «✓ 11/11» · «✗ Role, Missing» · «⚪ chưa đo: Columns»."""
    if not kt:
        return "⚪ chưa đọc lại"
    sai = [k for k, v in kt.items() if v is False]
    chua = [k for k in THUOC_TINH_11 if kt.get(k) is None]
    if sai:
        return "✗ " + ", ".join(sai)
    dat = sum(1 for k in THUOC_TINH_11 if kt.get(k) is True)
    return f"✓ {dat}/11" + (f" · ⚪ chưa đo: {', '.join(chua)}" if chua else "")


def ghi_bang_thuoc_tinh(ra: Path, study: str, bang: list[dict], *, ban_nhap: bool,
                        kiem: dict | None = None, nhan_kiem: str = "SPSS đọc lại") -> Path:
    """Bảng 11 thuộc tính × từng biến (+ thuộc tính ma trận) — .md cho bác sĩ đọc + .json cho máy. `kiem` = theo_bien
    của phép đọc lại (E2 cho .sav, kiem_thuoc_tinh_rds cho .rds) ⇒ thêm cột trạng thái từng biến."""
    hau = "_ban-nhap" if ban_nhap else ""
    js = ra / f"{study}_THUOC_TINH_BIEN{hau}.json"
    ra_js = [dict(x, **({"doc_lai": (kiem or {}).get(x["ten_spss"])} if kiem is not None else {})) for x in bang]
    js.write_text(json.dumps(ra_js, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    dong = [f"# 11 thuộc tính từng biến — {study}{' (BẢN NHÁP)' if ban_nhap else ''}", "",
            "Kế hoạch biến DÙNG CHUNG cho .sav (SPSS) và .rds (R): bộ biến riêng (G3) + ma trận mục tiêu–biến + từ "
            "điển G5 + mã thiếu. 11 thuộc tính Variable View của SPSS ↔ attr R: "
            + " · ".join(f"{k} ↔ {v}" for k, v in THUOC_TINH_11_R.items())
            + ". Cột cuối: kết quả ĐỌC LẠI bằng chính phần mềm (" + nhan_kiem + "). Cần bác sĩ kiểm chứng.", "",
            "| Biến | Khai báo theo | Name | Type | Width | Decimals | Label | Values | Missing | Columns | Align | "
            "Measure (nguồn) | Role | Vai trò · mục tiêu · câu (ma trận) | Khoảng hợp lệ | Kiểm dữ liệu | "
            + nhan_kiem + " |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in bang:
        gt = "; ".join(f"{k}={v}" for k, v in list(x["nhan_gia_tri"].items())[:6]) + (
            " …" if len(x["nhan_gia_tri"]) > 6 else "") or "—"
        mt = x["muc_tieu"] and "MT" + str(x["muc_tieu"]).replace(";", ";MT")
        vt = " · ".join(str(v) for v in (x["vai_tro"], mt, x["cau_hoi"]) if v)
        trang = trang_thai_11((kiem or {}).get(x["ten_spss"])) if kiem is not None else "⚪ chưa đọc lại"
        dong.append(f"| `{x['bien']}` | {x.get('khai_bao_theo', '—')} | `{x['ten_spss']}` | {x['kieu_du_lieu']} | "
                    f"{x['do_rong']} | {x['so_le']} | "
                    f"{x['nhan']} | {gt or '—'} | {', '.join(x['ma_thieu']) or '—'} | {x['cot_hien']} | "
                    f"{x['can_le']} | {x['muc_do']} ({x['nguon_muc_do']}) | {x['vai_tro_spss']} | {vt or '—'} | "
                    f"{khoang_chu(x['khoang_hop_le'])} | {'; '.join(x['kiem_du_lieu'])} | {trang} |")
    md = ra / f"{study}_THUOC_TINH_BIEN{hau}.md"
    md.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    return md


def kiem_noi_dung_bien(d: Path, study: str, td_p: Path, ke: list) -> None:
    """E4 — kiểm NỘI DUNG biến trước khi xuất .sav/.rds (bác sĩ duyệt 15/11/2026).

    E2/E3 chỉ chứng minh .sav/.rds trung thành với từ điển; giả lập trung thực «tuân thủ thuốc hạ áp» cho thấy cả ba
    báo «✓ khớp» trên một từ điển SAI (bộ mẫu chung: thiếu 8 câu tuân thủ, 6/9 yếu tố mục tiêu, kết cục chính là ô chữ
    giữ chỗ). Nay từ chối khi từ điển còn biến giữ chỗ, dựng từ bộ mẫu chung, lệch bộ biến riêng, ma trận mục
    tiêu–biến chưa ĐẠT, hoặc biến của ma trận vắng trong tệp xuất (tools/ma_tran_muc_tieu_bien.py)."""
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415
    except Exception as e:  # noqa: BLE001 — không kiểm được nội dung thì không xuất (fail-closed)
        raise KhongDoDuoc(f"không nạp được bộ kiểm ma trận: {type(e).__name__}") from e
    loi = MT.kiem_noi_dung_xuat(Path(d), study, Path(td_p), [b["cot"] for b in ke if not b["bo"]])
    if loi:
        raise TuChoi(
            "E4 — NỘI DUNG BIẾN chưa đúng mục tiêu đề tài (khớp từ điển KHÔNG đủ): "
            + " · ".join(loi[:6])
            + f". Sửa: agent bien-so-nghien-cuu hoàn tất bộ biến + ma trận; kiểm python tools/ma_tran_muc_tieu_bien.py "
            f"kiem --study {study}"
        )
    print("✓ Nội dung biến (E4): từ điển từ bộ biến riêng, ma trận mục tiêu–biến ĐẠT, đủ biến của ma trận")


def lenh_xuat_sav(args) -> int:
    d = thu_muc_de_tai(args.study)
    if args.data:
        csv_p = Path(args.data).expanduser().resolve()
        if not args.ban_nhap:
            raise TuChoi(
                "--data chỉ dùng cùng --ban-nhap (bản nháp, KHÔNG phải dữ liệu khoá); bỏ --data để dùng bộ đã khoá"
            )
        man = {"locked": False}
    else:
        csv_p, man = tim_du_lieu_khoa(args.study)
    if csv_p.suffix.lower() != ".csv":
        raise TuChoi(f"chỉ nhận CSV (đang là {csv_p.suffix})")
    td_p = Path(args.dictionary).expanduser() if args.dictionary else d / f"G5_REDCap_dictionary_{args.study}.csv"
    if not td_p.exists():
        raise KhongDoDuoc(f"không thấy từ điển G5: {td_p}")
    mt_p = Path(args.ma_thieu).expanduser() if args.ma_thieu else d / "_ma-thieu-theo-bien.csv"
    td, mt = them_cot_rong(doc_tu_dien(td_p), td_p), doc_ma_thieu(mt_p)
    tieu_de, tk, n = quet_csv(csv_p)
    _, hang_csv = doc_hang_csv(csv_p)
    nhieu_dong = [
        f"dòng {i + 1} · {tieu_de[j] if j < len(tieu_de) else f'cột {j + 1}'}"
        for i, d in enumerate(hang_csv)
        for j, o in enumerate(d)
        if "\n" in o or "\r" in o
    ]
    # SPSS GET DATA tách ô nhiều dòng thành HAI ca ⇒ dịch dòng (đo thật 14/11/2026) — chặn TRƯỚC khi chạy
    if nhieu_dong:
        raise TuChoi(
            f"{len(nhieu_dong)} ô có XUỐNG DÒNG — SPSS sẽ tách thành hai ca: "
            + "; ".join(nhieu_dong[:10])
            + (" …" if len(nhieu_dong) > 10 else "")
            + ". Thay xuống dòng ở nguồn (nhap_lieu_excel báo «xuong_dong_trong_o») rồi chạy lại"
        )
    ke, canh_bao, de_xuat = ke_hoach_bien(tieu_de, tk, td, mt, giu_ghi_chu=getattr(args, "giu_ghi_chu", False),
                                          giu_cot=bien_phan_tich_g6(d))
    kiem_noi_dung_bien(d, args.study, td_p, ke)
    e5 = ap_va_chan_e5(d, args.study, ke, td, csv_p)
    ra = d / "spss"
    ra.mkdir(parents=True, exist_ok=True)
    hau_to = "_BAN-NHAP" if args.ban_nhap else "_khoa"
    sav_p, sps_p = (
        ra / f"{args.study}{hau_to}.sav",
        ra / f"{args.study}_nhan_bien{'_ban-nhap' if args.ban_nhap else ''}.sps",
    )
    sha_nguon = sha256_tep(csv_p)
    ghi_chu = [
        f"Nguồn: {csv_p.name} · SHA-256 {sha_nguon[:16]}… · {n} ca · {sum(1 for b in ke if not b['bo'])} biến",
        "Bản NHÁP — chưa khoá"
        if args.ban_nhap
        else f"Khoá ngày {man.get('lock_date', '?')} · SAP {man.get('sap_version', '?')}",
    ]
    sps_p.write_text(cu_phap_nhan_bien(csv_p, sav_p, ke, ghi_chu=ghi_chu), encoding="utf-8", newline="\n")
    print(f"✓ Cú pháp nhãn biến: {sps_p}")
    print(f"✓ Thuộc tính từng biến (E5): {ghi_bang_thuoc_tinh(ra, args.study, e5['bang'], ban_nhap=args.ban_nhap)}")
    dx_p = ra / "de-xuat-ma-thieu.csv"
    if de_xuat:
        with open(dx_p, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, ["bien", "ma", "nhan", "ly_do"], lineterminator="\n")
            w.writeheader()
            w.writerows(de_xuat)
    elif dx_p.exists():
        dx_p.unlink()
    for c in canh_bao:
        print(f"  ⚠ {c}")
    ket = {
        "study": args.study,
        "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
        "ban_nhap": bool(args.ban_nhap),
        "thuoc_tinh_bien": {"canh_bao": e5["canh_bao"], "bang": e5["bang"]},  # E5 (15/11/2026)
        "nguon_csv": str(csv_p),
        "sha256_nguon": sha_nguon,
        "manifest_khoa": {k: man.get(k) for k in ("lock_date", "sap_version", "sha256", "approved_by")},
        "tu_dien": str(td_p),
        "sha256_tu_dien": sha256_tep(td_p),
        "ma_thieu": str(mt_p) if mt else None,
        "so_ca_csv": n,
        "cu_phap": str(sps_p),
        "sav": str(sav_p),
        "sav_da_tao": False,
        "canh_bao": canh_bao,
        "bien": [
            {k: b[k] for k in ("cot", "ten", "so", "muc_do", "nhan", "muc", "ma_chu", "ma_thieu_so")}
            for b in ke
            if not b["bo"]
        ],
        "bien_bo": [b["cot"] for b in ke if b["bo"]],
        "disclaimer": CAN_KIEM,
    }
    man_sav = ra / f"{sav_p.name}.manifest.json"
    try:
        py = tim_spss()
    except KhongDoDuoc as e:
        man_sav.write_text(json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"⚪ {e}\n   Mở {sps_p.name} trong SPSS và Run All để tạo {sav_p.name}.")
        return MA_KHONG_DO
    if sav_p.exists():
        os.chmod(sav_p, stat.S_IWUSR | stat.S_IRUSR)
        sav_p.unlink()
    if man_sav.exists():
        man_sav.unlink()  # manifest cũ không được sống sót qua một lượt tạo .sav hỏng
    doc_lai: dict | None = None
    da_tao = False
    with vung_tam() as tam_s:
        tam = Path(tam_s)
        shutil.copyfile(csv_p, tam / "du_lieu.csv")
        (tam / "nhan_bien.sps").write_text(
            cu_phap_nhan_bien(tam / "du_lieu.csv", tam / "ra.sav", ke, ghi_chu=ghi_chu), encoding="utf-8", newline="\n"
        )
        ma, out, err = chay_spss(py, ["--cu-phap", str(tam / "nhan_bien.sps")], thu_muc=tam)
        so_ca = _gia_tri_dong(out, "SO_CA")
        da_tao = ma == 0 and (tam / "ra.sav").exists()
        if da_tao and (so_ca is None or so_ca == str(n)):
            # E3 + E2: đọc lại .sav NGAY TRONG vùng tạm — chỉ tệp qua cả hai phép kiểm mới được chuyển về exports/.
            doc_lai = doc_lai_sav(py, tam, tam / "ra.sav", tam / "du_lieu.csv", ke)
            if doc_lai["khu_hoi"]["trang_thai"] == "KHOP" and doc_lai["kiem_tu_dien"]["trang_thai"] == "KHOP":
                shutil.move(str(tam / "ra.sav"), sav_p)
    nhat_ky = out + ("\n--- stderr ---\n" + err if err else "")
    if doc_lai:
        nhat_ky += "\n--- đọc lại .sav (--du-lieu) ---\n" + doc_lai["out"]
        nhat_ky += "\n--- stderr ---\n" + doc_lai["err"] if doc_lai["err"] else ""
    (ra / f"{sps_p.stem}.log").write_text(nhat_ky, encoding="utf-8", newline="\n")
    if not da_tao:
        print("🔴 SPSS báo lỗi khi tạo .sav —", (err or out).strip()[-800:])
        return MA_LECH
    if so_ca is not None and so_ca != str(n):
        print(f"🔴 Số ca trong .sav ({so_ca}) khác số dòng CSV ({n}) — không dùng tệp này")
        return MA_LECH
    if doc_lai is None:  # không thể xảy ra (đã tạo + đúng số ca ⇒ đã đọc lại) — giữ cho chắc, không nhận tệp
        return MA_LECH
    ket.update({"khu_hoi": doc_lai["khu_hoi"], "kiem_tu_dien": doc_lai["kiem_tu_dien"]})
    if not sav_p.exists():  # khứ hồi/từ điển LỆCH hoặc không đọc lại được ⇒ .sav đã bị bỏ cùng vùng tạm
        man_sav.write_text(json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        if doc_lai["loi"]:
            print(f"🔴 {doc_lai['loi']} — không nhận tệp chưa kiểm được")
            return MA_LECH
        if doc_lai["kiem_tu_dien"].get("theo_bien") is not None:
            ghi_bang_thuoc_tinh(ra, args.study, e5["bang"], ban_nhap=args.ban_nhap,
                                kiem=doc_lai["kiem_tu_dien"]["theo_bien"], nhan_kiem="SPSS đọc lại (lượt HỎNG)")
        print("🔴 .sav KHÔNG khớp nguồn — đã bỏ tệp, không dùng (chi tiết trong manifest, mục khu_hoi/kiem_tu_dien):")
        if doc_lai["khu_hoi"]["trang_thai"] != "KHOP":
            print("\n".join(bao_cao_lech(doc_lai["khu_hoi"], tieu_de="  Khứ hồi từng ô (E3)")))
        if doc_lai["kiem_tu_dien"]["trang_thai"] != "KHOP":
            print(f"  Từ điển .sav ↔ kế hoạch (E2): {doc_lai['kiem_tu_dien']['so_lech']} điểm lệch")
            print("\n".join(f"   • {x}" for x in doc_lai["kiem_tu_dien"]["lech"][:12]))
        return MA_LECH
    os.chmod(sav_p, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    ket.update(
        {
            "sav_da_tao": True,
            "sha256_sav": sha256_tep(sav_p),
            "so_ca_sav": int(so_ca) if so_ca else None,
            "spss_phien_ban": _gia_tri_dong(out, "PHIEN_BAN") or phien_ban_tu_goi(py),
        }
    )
    man_sav.write_text(json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    kh = doc_lai["khu_hoi"]
    print(f"✓ {sav_p} — {so_ca} ca · {len(ket['bien'])} biến (chỉ đọc) · manifest {man_sav.name}")
    ghi_bang_thuoc_tinh(ra, args.study, e5["bang"], ban_nhap=args.ban_nhap,
                        kiem=doc_lai["kiem_tu_dien"].get("theo_bien") or {})
    chua_do = doc_lai["kiem_tu_dien"].get("chua_do") or []
    da_do = ("đủ 11 thuộc tính Name…Role + thuộc tính tuỳ biến" if not chua_do
             else "các thuộc tính đo được — xem dòng ⚪ CHƯA ĐO")
    print(f"✓ Khứ hồi từng ô (E3): {kh['so_o']} ô khớp nguồn · từ điển .sav khớp kế hoạch (E2: {da_do})")
    so_du = sum(1 for kt in (doc_lai["kiem_tu_dien"].get("theo_bien") or {}).values()
                if all(kt.get(k) is True for k in THUOC_TINH_11))
    print(f"✓ 11 thuộc tính SPSS đọc lại đủ ở {so_du}/{len(e5['bang'])} biến — bảng {args.study}_THUOC_TINH_BIEN*.md")
    for g in chua_do:
        print(f"  ⚪ E2 CHƯA ĐO {g}: bản SPSS này không trả thông tin đó khi đọc lại — đã ghi cú pháp, chưa xác minh")
    for g in kh.get("ghi_chu") or []:
        print(f"  ⚠ {g}")
    return MA_OK


# ───────────────────────────── lệnh cu-phap ─────────────────────────────


def _doc_manifest_sav(study: str, *, can_sav: bool = True) -> dict:
    """Manifest của .sav đã tạo — ưu tiên bản KHOÁ. can_sav: tệp .sav phải thật sự đã tạo (khớp SHA-256)."""
    d = thu_muc_de_tai(study) / "spss"
    for ten in (f"{study}_khoa.sav.manifest.json", f"{study}_BAN-NHAP.sav.manifest.json"):
        m = _doc_json(d / ten)
        if not m:
            continue
        sav = Path(m.get("sav") or "")
        if can_sav and not (m.get("sav_da_tao", True) and sav.is_file()):
            continue
        return m
    raise KhongDoDuoc(f"chưa có .sav của {study} — chạy `cau_noi_spss.py xuat-sav --study {study}` trước")


def them_bien_phai_sinh(study: str, man: dict, gate: str) -> dict:
    """F1 (14/11/2026): lượt Python dùng biến phái sinh (khoá bien_phai_sinh của <gate>_analysis_summary.json) ⇒ trả
    manifest MỞ RỘNG: thêm các biến đó như thể có trong .sav (tên = tên biến, biến số, mức giá trị tính từ dữ liệu khoá)
    và khoá `khoi_phai_sinh` = cú pháp SPSS tự tính lại ĐỘC LẬP từ cùng công thức (chèn ngay sau GET FILE). Không dùng
    ⇒ trả nguyên manifest. Công thức đổi sau lượt Python ⇒ TuChoi."""
    tom = _doc_json(thu_muc_de_tai(study) / f"{gate}_analysis_summary.json")
    if not ((tom.get("bien_phai_sinh") or {}).get("bien")):
        return man
    import bien_phai_sinh as BPS  # noqa: PLC0415

    csv_khoa = Path(man.get("nguon_csv") or "")
    if not csv_khoa.is_file():
        raise KhongDoDuoc(f"manifest .sav không trỏ tới CSV nguồn đọc được ({csv_khoa}) — không tính biến phái sinh")
    ten_spss = {b["cot"]: (b["ten"], bool(b["so"])) for b in man["bien"] if not b.get("bo")}
    try:
        khoi, ds, muc = BPS.khoi_cho_cau_noi(
            thu_muc_de_tai(study), tom, "spss", csv_khoa, ten_spss=ten_spss, dang_co={b["ten"] for b in man["bien"]}
        )
    except (BPS.TuChoi, BPS.LoiCongThuc) as e:
        raise TuChoi(f"biến phái sinh: {e}") from e
    trung = sorted(t for t in ds if t.upper() in {b["ten"].upper() for b in man["bien"]})
    if trung:
        raise TuChoi(f"biến phái sinh trùng tên biến SPSS đã có trong .sav: {', '.join(trung)}")
    man2 = dict(man)
    man2["bien"] = list(man["bien"]) + [
        {"cot": t, "ten": t, "so": True, "bo": False, "muc": muc.get(t), "nhan": t, "nhan_gia_tri": {}, "ma_chu": {},
         "ma_thieu_so": [], "phai_sinh": True}
        for t in ds
    ]  # fmt: skip
    man2["khoi_phai_sinh"] = khoi
    return man2


def them_loc(study: str, man: dict, gate: str) -> dict:
    """F3 (14/11/2026): lượt Python lọc quần thể (dac_ta_phan_tich.loc) ⇒ manifest có khoá `khoi_loc` = cú pháp SPSS lọc
    Y HỆT (cùng biểu thức, cùng cột ngày; SELECT IF giữ ca = 1) — chèn sau khối biến phái sinh, trước biến giả."""
    tom = _doc_json(thu_muc_de_tai(study) / f"{gate}_analysis_summary.json")
    if not ((tom.get("dac_ta_phan_tich") or {}).get("loc")):
        return man
    import bien_phai_sinh as BPS  # noqa: PLC0415

    ten_spss = {b["cot"]: (b["ten"], bool(b["so"])) for b in man["bien"] if not b.get("bo")}
    try:
        khoi = BPS.khoi_loc_cau_noi(tom, "spss", ten_spss=ten_spss, dang_co={b["ten"] for b in man["bien"]})
    except (BPS.TuChoi, BPS.LoiCongThuc) as e:
        raise TuChoi(f"lọc quần thể: {e}") from e
    man2 = dict(man)
    man2["khoi_loc"] = khoi
    return man2


def bien_phan_loai_mh(dt: dict) -> dict:
    """{cột: {tham_chieu, muc, ten}} mọi biến phân loại của mô hình: hiệp biến và (23/12/2026) biến nhóm phân loại —
    một chỗ cho cả hai cầu nối SPSS và R."""
    nhom = {dt["group"]: dt["nhom_phan_loai"]} if dt.get("group") and dt.get("nhom_phan_loai") else {}
    return {**nhom, **(dt.get("hiep_bien_phan_loai") or {})}


def nhom_mo_hinh(dt: dict) -> list[str]:
    """Cột của nhóm trong mô hình (tên cột nguồn): các biến giả khi nhóm là phân loại, còn lại chính nó."""
    if not dt.get("group"):
        return []
    return list((dt.get("nhom_phan_loai") or {}).get("ten") or [dt["group"]])


def them_bien_gia(man: dict, dt: dict) -> dict:
    """F2 (14/11/2026): biến giả TƯỜNG MINH cho nhóm và hiệp biến phân loại (`bien_phan_loai_mh`, từ tóm tắt Python) ⇒
    manifest mở rộng (biến giả như biến số trong .sav) + khoá `khoi_bien_gia` = cú pháp COMPUTE chèn sau GET FILE (sau
    khối biến phái sinh — biến phái sinh cũng có thể là biến phân loại). Biến giả thiếu khi biến gốc thiếu."""
    bg = bien_phan_loai_mh(dt)
    if not bg:
        return man
    bien = {b["cot"]: b for b in man["bien"]}
    co = {b["ten"].upper() for b in man["bien"]}
    lenh: list[str] = []
    them: list[dict] = []
    for c, v in bg.items():
        b = bien.get(c)
        if b is None:
            raise TuChoi(f"biến phân loại «{c}» không có trong .sav")
        if not b["so"]:
            raise TuChoi(f"biến phân loại «{c}» là biến CHUỖI trong .sav — cần mã số")
        for muc, t in zip(v["muc"], v["ten"]):
            if not ten_hop_le(t) or t.upper() in co:
                raise TuChoi(f"biến giả «{t}» không hợp lệ hoặc trùng tên biến đã có trong .sav")
            lenh += [f"COMPUTE {t} = $SYSMIS.", f"IF (NOT MISSING({b['ten']})) {t} = ({b['ten']} = {muc})."]
            them.append({"cot": t, "ten": t, "so": True, "bo": False, "muc": ["0", "1"],
                         "nhan": f"{c} = {muc} (so với {v['tham_chieu']})", "nhan_gia_tri": {}, "ma_chu": {},
                         "ma_thieu_so": [], "bien_gia": True})  # fmt: skip
            co.add(t.upper())
    man2 = dict(man)
    man2["bien"] = list(man["bien"]) + them
    man2["khoi_bien_gia"] = "\n".join(
        ["* Biến giả hiệp biến phân loại (tham chiếu = mã nhỏ nhất) — khớp run_stats_analysis.py.", *lenh, "EXECUTE."]
    )
    return man2


def ty_le_tu_tom_tat(tom: dict) -> tuple[list[str], float | None]:
    """(cột tỷ lệ, ngưỡng) của lượt Python: đặc tả mới ghi thẳng; tóm tắt cũ ⇒ suy từ khoá ty_le (định nghĩa
    «cột ≥ x»). Dùng chung cho cầu nối SPSS và R (`cau_noi_r.ty_le_tu_tom_tat`)."""
    dt = (tom or {}).get("dac_ta_phan_tich") or {}
    if dt.get("ty_le"):
        return list(dt["ty_le"]), dt.get("nguong_ty_le")
    ds = [x for x in (tom or {}).get("ty_le") or [] if isinstance(x, dict) and x.get("cot")]
    nguong = None
    for x in ds:
        m = re.search(r"≥\s*(-?[\d.]+)\s*$", str(x.get("dinh_nghia") or ""))
        if m:
            nguong = float(m.group(1))
    return [x["cot"] for x in ds], nguong


#: khoá cách tính Cox SAP định trước và giá trị khi đặc tả không ghi (kết quả sinh trước 23/12/2026)
CACH_TINH_COX = (("trung_thoi_diem", "efron"), ("cox_nhieu_nhanh", None))


def muc_cox_chung(sv: dict | None) -> list[str]:
    """Các mức nhóm của mô hình Cox chung (mã chữ, tăng dần) đọc từ các cặp HR Python đã ra; [] khi Python không
    ra số."""
    for khoa in ("crude", "adjusted"):
        cap = ((sv or {}).get(khoa) or {}).get("cap") or []
        if cap:
            return sorted({c[x] for c in cap for x in ("nhom", "chuan")}, key=float)
    return []


def dac_ta(args) -> dict:
    tom_day_du = _doc_json(thu_muc_de_tai(args.study) / f"{args.gate}_analysis_summary.json")
    tom = tom_day_du.get("dac_ta_phan_tich") or {}
    dt = {
        k: getattr(args, k, None) or tom.get(k)
        for k in ("outcome", "group", "outcome_type", "time", "event", "cot_cum")
    }
    cov = getattr(args, "covariates", None)
    dt["covariates"] = [c.strip() for c in cov.split(",") if c.strip()] if cov else list(tom.get("covariates") or [])
    dt["outcome_type"] = dt["outcome_type"] or "auto"
    # F2: biến giả của hiệp biến phân loại — đúng các mức Python đã dùng (tên hệ số trùng nhau ở cả ba phần mềm)
    bg = tom.get("hiep_bien_phan_loai") or {}
    dt["hiep_bien_phan_loai"] = {c: v for c, v in bg.items() if c in dt["covariates"]}
    dt["loc"] = tom.get("loc")  # F3: quần thể phân tích của lượt Python (để kiểm lệch đặc tả)
    dt["ty_le"], dt["nguong_ty_le"] = ty_le_tu_tom_tat(tom_day_du)  # 23/11/2026: Bảng 1b (tỷ lệ + KTC Wilson)
    # 23/11/2026: phương pháp KTC hiệu số nguy cơ của lượt Python (SAP §4) — SPSS/R tính lại đúng phương pháp này.
    # Tóm tắt cũ không ghi (engine cũ luôn Wald) ⇒ None; cú pháp/script coi None là Wald.
    dt["kc_hieu_so"] = tom.get("kc_hieu_so")
    # 23/11/2026: Python đã chạy phương pháp biến cố hiếm (rào EPV chặn hồi quy) ⇒ SPSS/R tính lại cùng phương pháp —
    # giá trị = mã phương pháp đã chạy (mo_ta_chinh_xac | firth | firth_dk | firth_bootstrap_cum), None khi không chạy
    # hoặc lỗi
    bch = tom_day_du.get("bien_co_hiem")
    dt["bien_co_hiem_da_chay"] = (bch.get("phuong_phap") or None) if isinstance(bch, dict) and not bch.get("error") \
        else None
    # 23/12/2026: cách tính Cox SAP định trước — SPSS/R tính lại ĐÚNG cách đó. Mô hình chung: các mức nhóm lấy từ kết
    # quả Python (cùng tập ca) để biết HR nào của COXREG là cặp nào.
    dt["trung_thoi_diem"], dt["cox_nhieu_nhanh"] = tom.get("trung_thoi_diem"), tom.get("cox_nhieu_nhanh")
    # 23/12/2026: nhóm từ ba mức khai phân loại ⇒ cùng biến giả với Python, Cox báo từng cặp
    cung_nhom = dt["group"] == tom.get("group")
    dt["kieu_nhom"] = tom.get("kieu_nhom") if cung_nhom else None
    dt["nhom_phan_loai"] = tom.get("nhom_phan_loai") if cung_nhom else None
    if dt["cox_nhieu_nhanh"] or dt["kieu_nhom"] == "phan_loai":
        dt["cox_muc"] = muc_cox_chung(tom_day_du.get("survival"))
    dt["bo_ghep"] = tom.get("bo_ghep")  # 23/11/2026: mã bộ ghép ⇒ logistic có điều kiện (COXREG theo STRATA)
    dt["bien_ghep"] = list(tom.get("bien_ghep") or []) or None  # biến dùng để ghép (mô hình gán đa trị)
    # 22/12/2026: SAP cho người thiếu mã cụm một cụm riêng ⇒ SPSS/R cho mỗi người một mã, như Python
    dt["cum_thieu_ma"] = tom.get("cum_thieu_ma") if dt.get("cot_cum") else None
    dt["cox_cap_nguoi"] = bool(tom.get("cox_cap_nguoi")) and not dt.get("cot_cum")  # 24/12/2026: Cox vững cấp người
    # 23/12/2026: quy tắc cụm `luon_theo_cum` ⇒ hệ số mẫu nhỏ và bậc tự do chỉ đếm cụm có mã
    dt["cum_dem_co_ma"] = bool(dt.get("cot_cum")) and (
        ((tom_day_du.get("quy_tac_cum") or {}).get("quy_tac") or {}).get("kieu") == "luon_theo_cum")
    pl = dt["hiep_bien_phan_loai"]
    dt["covariates_mo_hinh"] = [t for c in dt["covariates"] for t in (pl[c]["ten"] if c in pl else [c])]
    # OR theo MỖI k đơn vị phơi nhiễm (C1a: mỗi 15 phút chờ) — thiếu thì SPSS tính theo mỗi phút ⇒ «lệch» giả
    dv = getattr(args, "don_vi_phoi_nhiem", None)
    if dv is None:
        dv = tom.get("don_vi_phoi_nhiem")
    if dv is None:
        dv = ((tom_day_du.get("ordinal") or {}).get("don_vi_phoi_nhiem") or {}).get("don_vi")
    if dv is not None and (not isinstance(dv, (int, float)) or dv <= 0):
        raise TuChoi(f"đơn vị phơi nhiễm phải > 0 (đang là {dv!r})")
    dt["don_vi_phoi_nhiem"] = dv
    # Phân tích bổ sung (mở rộng 14/11/2026)
    thang: dict[str, list[str]] = {}
    for x in getattr(args, "thang_do", None) or []:
        if ":" not in x:
            raise TuChoi(f"--thang-do cần dạng «TÊN:mục1,mục2,…» (đang là {x!r})")
        tn, ds = x.split(":", 1)
        thang[tn.strip()] = [c.strip() for c in ds.split(",") if c.strip()]
    dt["thang_do"] = thang
    dt["hon_hop"] = not getattr(args, "khong_hon_hop", False)
    ts = (_doc_json(thu_muc_de_tai(args.study) / f"{args.gate}_checkpoint.json").get("trong_so")) or {}
    dt["trong_so"] = None
    if ts.get("can_trong_so") and not getattr(args, "khong_trong_so", False):
        if ts.get("thieu"):
            print(f"  ⚠ trọng số: SAP/dictionary chưa cho {', '.join(ts['thieu'])} — bỏ khối Complex Samples")
        else:
            dt["trong_so"] = {k: v for k, v in ts.items() if k not in ("thieu", "can_trong_so")}
            if dt["nhom_phan_loai"]:  # mô hình có trọng số chỉ nhận một cột phơi nhiễm dạng số
                dt["trong_so"]["chay_svyolr"] = False
    return dt


def cum_rieng_spss(cum: str | None, dt: dict, so: dict[str, bool]) -> tuple[str | None, list[str]]:
    """Biến cụm dùng trong lệnh SPSS + lệnh tạo nó: người thiếu mã cụm nhận mã riêng khi SAP định «thiếu mã là một cụm
    riêng» (`dt["cum_thieu_ma"]`); không thì giữ nguyên biến gốc."""
    if not cum or dt.get("cum_thieu_ma") not in ("cum_rieng", "cum_mot_nguoi"):
        return cum, []
    moi = chuan_ten(f"{cum[:50]}_rieng")
    while moi.upper() in {t.upper() for t in so}:
        moi = chuan_ten(moi + "_")
    if so.get(cum):
        lenh = [f"COMPUTE {moi} = {cum}.", f"IF (MISSING({cum})) {moi} = -1000000 - $CASENUM."]
    else:
        lenh = [f"STRING {moi} (A64).", f"COMPUTE {moi} = {cum}.",
                f"IF (RTRIM({cum}) = '') {moi} = CONCAT('thieu_ma_', LTRIM(STRING($CASENUM, F8.0)))."]
    so[moi] = bool(so.get(cum))
    return moi, [*lenh, f"VARIABLE LABELS {moi} {chuoi_spss(f'{cum}: người thiếu mã là một cụm riêng (SAP)')}."]


def cu_phap_phan_tich(
    study: str,
    man: dict,
    dt: dict,
    thu_muc_kq: Path,
    *,
    sav: Path | str | None = None,
    bien_bang1: list[str] | None = None,
) -> tuple[str, list[str], dict]:
    """Cú pháp phân tích SPSS khớp đặc tả G6. Trả (cú pháp, cảnh báo, phụ: {ten_phoi_nhiem_mo_hinh})."""
    bien = {b["cot"]: b for b in man["bien"]}
    canh_bao: list[str] = []
    phu: dict = {}

    def ten(cot: str | None) -> str | None:
        if not cot:
            return None
        if cot not in bien:
            raise TuChoi(f"biến «{cot}» không có trong .sav của {study}")
        return bien[cot]["ten"]

    y, g, t, e, cum = ten(dt["outcome"]), ten(dt["group"]), ten(dt["time"]), ten(dt["event"]), ten(dt["cot_cum"])
    cov = [ten(c) for c in (dt.get("covariates_mo_hinh") or dt["covariates"])]
    so = {b["ten"]: b["so"] for b in man["bien"]}
    cum_goc = cum
    cum, lenh_cum = cum_rieng_spss(cum, dt, so)
    if dt.get("ty_le"):
        trung = sorted(b["ten"] for b in man["bien"] if b["ten"].lower() in _BIEN_TAM_TY_LE)
        if trung:
            raise TuChoi(f"biến trong .sav trùng biến tạm của khối Bảng 1b: {', '.join(trung)} — đổi tên trước")
    loai = dt["outcome_type"]
    if y and loai == "auto":
        m = bien[dt["outcome"]].get("muc")
        loai = "binary" if (m is not None and len(m) == 2) else "continuous"
    muc_g = bien[dt["group"]].get("muc") if g else None
    # Cùng luật với run_stats_analysis.phoi_nhiem_khong_chia_cot: phơi nhiễm > 10 giá trị ⇒ LIÊN TỤC (C1a: thời gian
    # chờ) — không có Bảng 1 phân nhóm, không có so sánh thô 2 nhóm. 28/12/2026: mọi loại kết cục, không riêng thứ bậc.
    nhom_phan_loai = dt.get("kieu_nhom") == "phan_loai" or bool(dt.get("cox_nhieu_nhanh"))
    phoi_lien_tuc = bool(g) and (muc_g is None or len(muc_g) > 10) and (
        loai == "ordinal" or (bool(y or (t and e)) and bool(so.get(g)) and not nhom_phan_loai))
    dong = [
        _chu_thich("Sinh bởi tools/cau_noi_spss.py cu-phap — khớp đặc tả G6 (run_stats_analysis.py). Cần bác sĩ kiểm."),
        "SET OLANG=ENGLISH TVARS=NAMES TNUMBERS=VALUES.",
        f"GET FILE={dd_spss(sav or man['sav'])}.",
        *([man["khoi_phai_sinh"].rstrip("\n")] if man.get("khoi_phai_sinh") else []),
        *([man["khoi_loc"].rstrip("\n")] if man.get("khoi_loc") else []),
        *([man["khoi_bien_gia"]] if man.get("khoi_bien_gia") else []),
        *lenh_cum,
        f"OMS /SELECT ALL /DESTINATION FORMAT=SPV OUTFILE={dd_spss(thu_muc_kq / (study + '_phan_tich.spv'))}"
        " /TAG='ebm_spv'.",
    ]
    g_mh = g  # tên phơi nhiễm dùng trong mô hình thứ tự
    dv = dt.get("don_vi_phoi_nhiem")
    if dv and g:  # 22/11/2026: mọi họ mô hình (như run_stats_analysis.py)
        if not so.get(g):
            raise TuChoi(f"đơn vị phơi nhiễm cần biến số, {g} là chuỗi")
        else:
            g_mh = chuan_ten(f"{g}_dv")
            while g_mh.upper() in {b["ten"].upper() for b in man["bien"]}:
                g_mh = chuan_ten(g_mh + "_")
            dong += [
                f"COMPUTE {g_mh} = {g} / {dv:g}.",
                f"VARIABLE LABELS {g_mh} {chuoi_spss(f'{g} chia {dv:g} (hiệu ứng cho mỗi {dv:g} đơn vị)')}.",
            ]
            phu["ten_phoi_nhiem_mo_hinh"] = g_mh
            so[g_mh] = True

    def khoi(tag: str, lenh: list[str]):
        dong.append(
            f"OMS /SELECT TABLES /DESTINATION FORMAT=OXML OUTFILE={dd_spss(thu_muc_kq / ('oms_' + tag + '.xml'))}"
            f" /TAG='{tag}'."
        )
        dong.extend(lenh)
        dong.append(f"OMSEND TAG='{tag}'.")

    def tach(ds: list[str]) -> tuple[list[str], list[str]]:
        return [v for v in ds if so.get(v)], [v for v in ds if not so.get(v)]

    # Bảng 1
    ma_ghep = ten(dt["bo_ghep"]) if dt.get("bo_ghep") else None  # mã bộ ghép không phải đặc điểm (như Python)
    loai_tru = {x for x in (y, g, t, e, cum_goc, ma_ghep) if x}
    b1 = [v for v in ([ten(c) for c in bien_bang1] if bien_bang1 else
                      [b["ten"] for b in man["bien"] if b["ten"] not in loai_tru]) if v != ma_ghep]
    lt = [v for v in b1 if bien_ten(man, v).get("muc_do") == "SCALE" and so.get(v)]
    pl = [v for v in b1 if v not in lt and bien_ten(man, v).get("muc") is not None]
    bo = [v for v in b1 if v not in lt and v not in pl]
    if phoi_lien_tuc:
        canh_bao.append(f"Bảng 1: bỏ phân nhóm theo {g} (phơi nhiễm liên tục — như run_stats_analysis.py)")
    elif g:
        if bo:
            canh_bao.append(f"Bảng 1 bỏ {len(bo)} biến chuỗi/nhiều mức (vd mã phiếu): {', '.join(bo[:6])}")
        lenh = []
        if lt:
            lenh.append(f"MEANS TABLES={goi_ds(lt)}\n    BY {g} /CELLS=MEAN STDDEV COUNT.")
        for i in range(0, len(pl), CROSSTABS_TOI_DA):
            lenh.append(f"CROSSTABS /TABLES={goi_ds(pl[i:i + CROSSTABS_TOI_DA])}\n    BY {g} /CELLS=COUNT COLUMN "
                        "/STATISTICS=CHISQ.")
        if lenh:
            khoi("bang1", lenh)
    # Kết cục chính — Poisson (F2) so thô như NHỊ PHÂN, đúng như Python (compare_primary_outcome «binary»)
    if y and g:
        loai_kc = "binary" if loai == "poisson_pr" else loai
        if loai_kc in ("binary", "continuous") and len(muc_g or []) != 2:
            # F3: phơi nhiễm liên tục/nhiều mức — Python cũng BỎ so sánh thô hai nhóm (có chủ đích, không phải lỗi)
            canh_bao.append(f"biến nhóm {g} không có đúng 2 mức — bỏ so sánh thô hai nhóm (như Python)")
        elif loai_kc in ("binary", "continuous"):
            if loai_kc == "binary":
                khoi("ket_cuc_chinh", [f"CROSSTABS /TABLES={g} BY {y} /STATISTICS=CHISQ RISK /CELLS=COUNT ROW."])
                khoi("hieu_so", cu_phap_hieu_so(y, g, muc_g, so.get(g), dt.get("kc_hieu_so")))
                if dt.get("bien_co_hiem_da_chay"):  # 23/11/2026: Python chạy phương pháp biến cố hiếm (rào EPV)
                    khoi("bien_co_hiem", cu_phap_bien_co_hiem(y, g))
            else:
                g0, g1 = (v if so.get(g) else "'" + v + "'" for v in muc_g or [])
                khoi("ket_cuc_chinh", [f"T-TEST GROUPS={g}({g0} {g1}) /VARIABLES={y} /CRITERIA=CI(.95)."])
        nhom_mh = [ten(x) for x in nhom_mo_hinh(dt)] if dt.get("nhom_phan_loai") else [g_mh]
        pred = nhom_mh + cov
        ps, pc = tach(pred)
        by = f"\n    BY {goi_ds(pc)}" if pc else ""
        wi = f"\n    WITH {goi_ds(ps)}" if ps else ""
        if loai == "binary" and dt.get("bo_ghep"):
            # 23/11/2026: bệnh–chứng ghép cặp cá thể — hồi quy logistic có điều kiện = Cox phân tầng theo bộ ghép
            # (thời gian giả: ca 1, chứng 2 — mọi người trong bộ cùng tập nguy cơ tại thời điểm của ca)
            dong_dk, cb_dk = cu_phap_clogit(y, ten(dt["bo_ghep"]), pred, cov, bien[dt["outcome"]], so, man)
            khoi("da_bien", dong_dk[0])
            khoi("da_bien_tho", dong_dk[1])
            canh_bao.extend(cb_dk)
        elif loai == "binary":
            cat = [f"  /CATEGORICAL={goi_ds(pc)}"] + [f"  /CONTRAST({v})=Indicator(1)" for v in pc] if pc else []
            khoi(
                "da_bien",
                [
                    f"LOGISTIC REGRESSION VARIABLES {y}",
                    f"  /METHOD=ENTER {goi_ds(pred)}",
                    *cat,
                    "  /PRINT=CI(95) /CRITERIA=ITERATE(50) CUT(.5).",
                ],
            )
        elif loai == "continuous":
            khoi(
                "da_bien",
                [f"UNIANOVA {y}{by}{wi}", "  /PRINT=PARAMETER /CRITERIA=ALPHA(.05)", f"  /DESIGN={goi_ds(pred)}."],
            )
        elif loai == "ordinal":
            khoi("da_bien", [f"PLUM {y}{by}{wi} /LINK=LOGIT", "  /PRINT=FIT PARAMETER SUMMARY TPARALLEL."])
        elif loai == "poisson_pr":
            # F2: GENLIN Poisson log-link, SE vững (COVB=ROBUST = sandwich HC0, như statsmodels cov_type="HC0" và R
            # sandwich::vcovHC type "HC0"). PR thô từng biến trên CÙNG tập ca của mô hình đầy đủ (TEMPORARY + SELECT
            # IF).
            if pc:
                raise TuChoi(f"Poisson vững cần biến dự báo dạng số (biến chuỗi: {', '.join(pc)}) — khai hiệp biến "
                             "phân loại để thành biến giả")  # fmt: skip
            bg = dt.get("hiep_bien_phan_loai") or {}
            # 22/11/2026: phơi nhiễm đã chia đơn vị (g_mh) — như run_stats_analysis áp đơn vị cho mọi họ mô hình
            nhom_bien = [nhom_mh] + [[ten(x) for x in bg[c]["ten"]] if c in bg else [ten(c)]
                                    for c in dt["covariates"]]  # fmt: skip
            tat = [v for ds in nhom_bien for v in ds]
            dk = "\n    AND ".join(f"NOT MISSING({v})" for v in [y, *tat])

            def genlin(ds: list[str]) -> list[str]:
                if cum:  # 16/11/2026: thử nghiệm cụm — GEE độc lập SE robust theo cụm (Python: sandwich CR1 + t)
                    return [f"GENLIN {y} WITH {goi_ds(ds)}",
                            f"  /MODEL {goi_ds(ds)}\n    INTERCEPT=YES DISTRIBUTION=POISSON LINK=LOG",
                            f"  /REPEATED SUBJECT={cum} CORRTYPE=INDEPENDENT ADJUSTCORR=NO COVB=ROBUST",
                            "  /PRINT SOLUTION (EXPONENTIATED)."]  # fmt: skip
                return [f"GENLIN {y} WITH {goi_ds(ds)}",
                        f"  /MODEL {goi_ds(ds)}\n    INTERCEPT=YES DISTRIBUTION=POISSON LINK=LOG",
                        "  /CRITERIA COVB=ROBUST", "  /PRINT SOLUTION (EXPONENTIATED)."]  # fmt: skip

            for i, ds in enumerate(nhom_bien):
                khoi(f"poisson_tho_{i}", ["TEMPORARY.", f"SELECT IF ({dk}).", *genlin(ds)])
            khoi("poisson_hieu_chinh", genlin(tat))
            phu["poisson_nhom_bien"] = nhom_bien
        else:
            raise TuChoi(f"outcome_type không hỗ trợ: {loai}")
        if cum and loai == "poisson_pr":
            canh_bao.append("Poisson vững theo cụm: GENLIN (GEE độc lập, SE robust theo cụm) — Python dùng sandwich "
                            "CR1 + phân phối t(G−1) ⇒ PR phải trùng, KTC/p có thể lệch nhẹ")
        elif cum:
            phan_phoi = {
                "binary": "DISTRIBUTION=BINOMIAL LINK=LOGIT",
                "continuous": "DISTRIBUTION=NORMAL LINK=IDENTITY",
                "ordinal": "DISTRIBUTION=MULTINOMIAL LINK=CUMLOGIT",
            }[loai]
            tham_chieu = " (REFERENCE=FIRST)" if loai == "binary" else ""
            khoi(
                "da_bien_cum",
                [
                    f"GENLIN {y}{tham_chieu}{by}{wi}",
                    f"  /MODEL {goi_ds(pred)}\n    INTERCEPT=YES {phan_phoi}",
                    f"  /REPEATED SUBJECT={cum} CORRTYPE=INDEPENDENT ADJUSTCORR=NO COVB=ROBUST",
                    "  /PRINT SOLUTION (EXPONENTIATED).",
                ],
            )
            canh_bao.append(
                "Hiệu chỉnh cụm: GENLIN (GEE độc lập, SE robust) — Python dùng sandwich theo cụm có hiệu chỉnh mẫu nhỏ "
                "và phân phối t ⇒ ước lượng phải trùng, KTC/p có thể lệch nhẹ"
            )
    # Sống còn
    if t and e and g:
        # run_stats_analysis.survival_model tính HR «thô» trên CÙNG tập ca đầy đủ hiệp biến với mô hình hiệu chỉnh
        # (dropna trên thời gian · biến cố · nhóm · hiệp biến) — đo 14/11/2026: không lọc thì SPSS dùng nhiều ca
        # hơn, HR thô lệch.
        dk = [f"{'AND ' if k else ''}NOT MISSING({v})" for k, v in enumerate(cov)]
        loc = ["TEMPORARY.", f"SELECT IF ({goi_ds(dk)})."] if cov else []
        if dt.get("cox_nhieu_nhanh") or dt.get("kieu_nhom") == "phan_loai":
            # 23/12/2026: mô hình chung — COXREG in HR so với MỘT mức chuẩn, nên chạy lại cùng mô hình cho từng mức
            # chuẩn
            for r in range(1, len(dt.get("cox_muc") or [])):
                pl = f"/CATEGORICAL={g}\n  /CONTRAST ({g})=INDICATOR({r})"
                khoi(f"song_con_tho_chuan{r}", [*loc, f"COXREG {t} /STATUS={e}(1)\n  {pl}\n  /METHOD=ENTER {g}\n"
                                                      "  /PRINT=CI(95)."])
                if cov:
                    khoi(f"song_con_hieu_chinh_chuan{r}", [f"COXREG {t} /STATUS={e}(1)\n  {pl}\n  /METHOD=ENTER "
                                                           f"{goi_ds([g] + cov)}\n  /PRINT=CI(95)."])
        else:
            khoi("song_con_tho", [*loc, f"COXREG {t} /STATUS={e}(1) /METHOD=ENTER {g_mh} /PRINT=CI(95)."])
            if cov:
                khoi(
                    "song_con_hieu_chinh",
                    [f"COXREG {t} /STATUS={e}(1)\n  /METHOD=ENTER {goi_ds([g_mh] + cov)}\n  /PRINT=CI(95)."],
                )
        khoi("kaplan_meier", [f"KM {t} BY {g} /STATUS={e}(1) /PRINT TABLE MEAN /TEST LOGRANK /COMPARE OVERALL POOLED."])
        if dt.get("trung_thoi_diem") != "breslow":
            canh_bao.append(
                "Cox: SPSS xử lý thời điểm trùng bằng Breslow, lifelines bằng Efron ⇒ HR lệch rất nhỏ "
                "khi có nhiều thời điểm trùng"
            )
    if dt.get("ty_le"):
        dong += _cu_phap_ty_le(dt, ten, so, cum, thu_muc_kq)
    dong += ["OMSEND TAG='ebm_spv'.", ""]
    return ngat_dong_dai("\n".join(dong)), canh_bao, phu


#: Biến tạm của khối Bảng 1b (tiền tố ebm_ — .sav có biến trùng tên thì từ chối, như khối bổ sung).
_BIEN_TAM_TY_LE = ("ebm_x", "ebm_y", "ebm_w", "ebm_khoa", "ebm_moi", "ebm_n", "ebm_e", "ebm_k", "ebm_p", "ebm_vs",
                   "ebm_de", "ebm_z", "ebm_hs", "ebm_nh", "ebm_mau", "ebm_tam", "ebm_nua", "ebm_lo", "ebm_hi")


def _cu_phap_ty_le(dt: dict, ten, so: dict, cum: str | None, thu_muc_kq: Path) -> list[str]:
    """Bảng 1b bằng SPSS (23/11/2026) — tỷ lệ + KTC 95 % Wilson của run_stats_analysis.ty_le_wilson_cum.

    - Wilson độc lập: thủ tục PROPORTIONS /ONESAMPLE … CITYPES=WILSON_SCORE (cài đặt riêng của SPSS).
    - Có cụm: SPSS không có Wilson theo cụm sẵn ⇒ tính từ thành phần. Phương sai thiết kế của tỷ lệ lấy từ
      CSDESCRIPTIVES (Complex Samples, kế hoạch CLUSTER=<cụm> ESTIMATOR=WR, trọng số 1 — tuyến tính hoá:
      K/(K−1)·Σ(t_c − p·m_c)²/n², đo 23/11/2026 trùng Python tới 15 chữ số); DE = SE²/[p(1−p)/n] chặn dưới 1;
      n hiệu dụng = n/DE × (z/t_{K−1})² (Dean & Pagano 2015) rồi KTC Wilson trên n hiệu dụng — đúng công thức Python.
    Quần thể: bộ dữ liệu đang mở (đã qua biến phái sinh và lọc F3) bỏ ca thiếu cột tỷ lệ (và cột cụm) — như
    `df[[cot, cum]].dropna()` của Python. Mỗi cột chạy trên BẢN SAO bộ dữ liệu, xong trở về bản gốc."""
    dong = ["DATASET NAME ebm_goc WINDOW=FRONT."]

    def khoi(tag: str, lenh: list[str]) -> None:  # cùng dạng khối OMS của cu_phap_phan_tich
        tep = dd_spss(thu_muc_kq / ("oms_" + tag + ".xml"))
        dong.append(f"OMS /SELECT TABLES /DESTINATION FORMAT=OXML OUTFILE={tep} /TAG='{tag}'.")
        dong.extend(lenh)
        dong.append(f"OMSEND TAG='{tag}'.")

    ng = dt.get("nguong_ty_le")
    for i, cot in enumerate(dt["ty_le"], 1):
        x = ten(cot)
        doi_so = [] if so.get(x) else [f"COMPUTE ebm_x = NUMBER({x}, F40.0)."]  # cột chữ mang số ⇒ như pd.to_numeric
        x = x if so.get(x) else "ebm_x"
        dk = " AND ".join(f"NOT MISSING({v})" for v in [x, *([cum] if cum else [])])
        dong += [f"DATASET COPY ebm_tl_{i}.", f"DATASET ACTIVATE ebm_tl_{i}.", *doi_so, f"SELECT IF ({dk}).",
                 f"COMPUTE ebm_y = ({x} >= {ng!r})." if ng is not None else f"COMPUTE ebm_y = {x}.",
                 "COMPUTE ebm_w = 1.", "COMPUTE ebm_khoa = 1.", "EXECUTE."]  # fmt: skip
        khoi(f"ty_le_{i}", ["PROPORTIONS /ONESAMPLE ebm_y TESTVAL=0.5 TESTTYPES=NONE CITYPES=WILSON_SCORE",
                            "  /SUCCESS VALUE=LEVEL(1) /CRITERIA CILEVEL=95 /MISSING SCOPE=ANALYSIS"
                            " USERMISSING=EXCLUDE."])  # fmt: skip
        if cum:
            ke = dd_spss(thu_muc_kq / f"ty_le_{i}.csaplan")
            dong += [
                f"CSPLAN ANALYSIS /PLAN FILE={ke}",
                f"  /PLANVARS ANALYSISWEIGHT=ebm_w /DESIGN CLUSTER={cum} /ESTIMATOR TYPE=WR.",
                f"DATASET DECLARE ebm_cs_{i}.",
                "OMS /SELECT TABLES /IF COMMANDS=['CSDescriptives'] SUBTYPES=['Univariate Statistics']",
                f"  /DESTINATION FORMAT=SAV OUTFILE=ebm_cs_{i} VIEWER=NO /TAG='ebm_cs_{i}'.",
                f"CSDESCRIPTIVES /PLAN FILE={ke} /SUMMARY VARIABLES=ebm_y /MEAN /STATISTICS SE COUNT.",
                f"OMSEND TAG='ebm_cs_{i}'.",
                f"DATASET ACTIVATE ebm_cs_{i}.", "COMPUTE ebm_khoa = 1.", "EXECUTE.",
                f"DATASET ACTIVATE ebm_tl_{i}.", f"SORT CASES BY {cum}.", "COMPUTE ebm_moi = 1.",
                f"IF ($CASENUM > 1) ebm_moi = ({cum} <> LAG({cum})).",
                "AGGREGATE /OUTFILE=* /BREAK=ebm_khoa /ebm_n = N /ebm_e = SUM(ebm_y) /ebm_k = SUM(ebm_moi).",
                # chiều ghép: bộ đã gộp là /FILE, bảng OMS là /TABLE (chiều ngược lại SPSS 31 báo lỗi cú pháp)
                f"MATCH FILES /FILE=* /TABLE=ebm_cs_{i} /BY ebm_khoa.",
                "COMPUTE ebm_p = ebm_e / ebm_n.",
                "COMPUTE ebm_vs = ebm_p * (1 - ebm_p) / ebm_n.",
                "COMPUTE ebm_de = 1.",
                "IF (ebm_vs > 0) ebm_de = MAX(1, StandardError ** 2 / ebm_vs).",
                "COMPUTE ebm_z = IDF.NORMAL(0.975, 0, 1).",
                "COMPUTE ebm_hs = (ebm_z / IDF.T(0.975, ebm_k - 1)) ** 2.",
                "COMPUTE ebm_nh = ebm_n / ebm_de * ebm_hs.",
                "COMPUTE ebm_mau = 1 + ebm_z ** 2 / ebm_nh.",
                "COMPUTE ebm_tam = (ebm_p + ebm_z ** 2 / (2 * ebm_nh)) / ebm_mau.",
                "COMPUTE ebm_nua = ebm_z * SQRT(ebm_p * (1 - ebm_p) / ebm_nh + ebm_z ** 2 / (4 * ebm_nh ** 2))"
                " / ebm_mau.",
                "COMPUTE ebm_lo = MAX(0, ebm_tam - ebm_nua).",
                "COMPUTE ebm_hi = MIN(1, ebm_tam + ebm_nua).",
            ]
            khoi(f"ty_le_cum_{i}", ["SUMMARIZE /TABLES=ebm_n ebm_e ebm_k ebm_p StandardError ebm_de ebm_lo ebm_hi",
                                    "  /FORMAT=LIST NOCASENUM NOTOTAL /CELLS=NONE."])  # fmt: skip
            dong.append(f"DATASET CLOSE ebm_cs_{i}.")
        dong += ["DATASET ACTIVATE ebm_goc.", f"DATASET CLOSE ebm_tl_{i}."]
    return dong


def bien_ten(man: dict, ten: str) -> dict:
    return next((b for b in man["bien"] if b["ten"] == ten), {})


def _xoa_ket_qua_cu(d: Path, gate: str) -> None:
    """Kết quả SPSS / đối chiếu của lượt trước không được sống sót khi đặc tả đổi hoặc lượt chạy mới hỏng."""
    for ten in (f"{gate}_spss_ket_qua.json", f"{gate}_spss_doi_chieu.json", f"{gate}_spss_doi_chieu.md"):
        if (d / ten).exists():
            (d / ten).unlink()


def lenh_cu_phap(args) -> int:
    man = _doc_manifest_sav(args.study, can_sav=False)  # máy không có SPSS vẫn sinh cú pháp để chạy tay
    man = them_loc(args.study, them_bien_phai_sinh(args.study, man, args.gate), args.gate)
    dt = dac_ta(args)
    man = them_bien_gia(man, dt)
    if not dt["outcome"] and not (dt["time"] and dt["event"]) and not dt.get("ty_le"):
        raise TuChoi(
            "thiếu đặc tả: chưa có G6_analysis_summary.json với khoá dac_ta_phan_tich — truyền --outcome/--group/"
            "--covariates (hoặc --time/--event, hoặc tỷ lệ --ty-le) như run_stats_analysis.py"
        )
    d = thu_muc_de_tai(args.study)
    kq = d / "spss" / "ket_qua"
    kq.mkdir(parents=True, exist_ok=True)
    dt["vars_bang1"] = [v.strip() for v in (args.vars or "").split(",") if v.strip()] or None
    vb, canh_bao, phu = cu_phap_phan_tich(args.study, man, dt, kq, bien_bang1=dt["vars_bang1"])
    dt.update(phu)
    dt["sav"] = man.get("sav")
    dt["trong_so_tang"] = None
    if dt.get("trong_so"):
        try:
            dt["trong_so_tang"] = tinh_tang_trong_so(
                Path(man["nguon_csv"]), dt["trong_so"], d / "his_tong_hop" / "N_tang_HIS.csv", _ma_thieu_theo_cot(man)
            )
            if dt["trong_so_tang"]["phieu_co_ket_cuc_thieu_tang"]:
                canh_bao.append(
                    f"trọng số: {dt['trong_so_tang']['phieu_co_ket_cuc_thieu_tang']} phiếu có kết cục nhưng thiếu "
                    "ngày/khung giờ — R postStratify sẽ báo lỗi; SPSS loại các phiếu này"
                )
        except KhongDoDuoc as e:
            canh_bao.append(f"trọng số: {e} — bỏ khối Complex Samples")
    vb_bs, cb_bs, phu_bs = cu_phap_bo_sung(args.study, man, dt, kq)
    canh_bao += cb_bs
    dt.update(
        {
            "po_nguong": phu_bs.get("po_nguong"),
            "hon_hop_da_sinh": bool(phu_bs.get("hon_hop")),
            "tin_cay": phu_bs.get("tin_cay"),
        }
    )
    sps = d / "spss" / f"{args.study}_phan_tich.sps"
    sps.write_text(vb, encoding="utf-8", newline="\n")
    sps_bs = d / "spss" / f"{args.study}_phan_tich_bo_sung.sps"
    if vb_bs:
        sps_bs.write_text(vb_bs, encoding="utf-8", newline="\n")
    elif sps_bs.exists():
        sps_bs.unlink()
    (kq / "dac_ta.json").write_text(json.dumps(dt, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    _xoa_ket_qua_cu(d, args.gate)
    print(f"✓ Cú pháp phân tích: {sps}" + (f"\n✓ Cú pháp bổ sung: {sps_bs}" if vb_bs else ""))
    for c in canh_bao:
        print(f"  ⚠ {c}")
    return MA_OK


def _ma_thieu_theo_cot(man: dict) -> dict[str, set[str]]:
    """Mã thiếu của từng cột (mã chữ + mã số khai) như GIÁ TRỊ CHUỖI trong CSV nguồn."""
    return {b["cot"]: set(b.get("ma_chu") or {}) | set(b.get("ma_thieu_so") or []) for b in man["bien"]}


# ───────────────────────────── lệnh chay + đọc OXML ─────────────────────────────


def _hang_theo_bien(bang: dict) -> dict[tuple, dict[str, float | None]]:
    ra: dict[tuple, dict] = {}
    for o in bang["o"]:
        ra.setdefault(tuple(o["hang"]), {})[" | ".join(o["cot"])] = o["so"]
    return ra


def _lay(cot: dict[str, float | None], *mau: str, tru: tuple[str, ...] = ()) -> float | None:
    for k, v in cot.items():
        if all(re.search(m, k, re.I) for m in mau) and not any(re.search(t, k, re.I) for t in tru):
            return v
    return None


_KHONG_PHAI_BIEN = re.compile(
    r"^(constant|intercept|\(intercept\)|\(scale\)|threshold|n of valid cases|\[.*=.*\])$", re.I
)


def he_so(bang: dict, *, mu: bool) -> dict[str, dict]:
    """Bảng hệ số (Variables in the Equation / Parameter Estimates) ⇒ {biến: {uoc_luong, ci, p, b}}.

    mu=True ⇒ thang Exp(B) (OR/HR); PLUM chỉ in B nên lấy mũ của B và hai cận KTC."""
    ra = {}
    for hang, cot in _hang_theo_bien(bang).items():
        if not hang or _KHONG_PHAI_BIEN.match(hang[-1].strip()) or hang[0].lower().startswith("threshold"):
            continue
        buoc = re.match(r"step\s*(\d+)", hang[0], re.I)
        if len(hang) > 1 and buoc and buoc.group(1) != "1":  # chỉ bảng LOGISTIC nhiều bước (Step 0/1…)
            continue
        b = _lay(cot, r"^(B|Estimate|Coefficient)$")
        se = _lay(cot, r"^(Std\. Error|Standard Error)$")
        if b is not None and se is None and b == 0 and any("Error" in k for k in cot):
            continue  # hệ số dư (mức tham chiếu của biến phân loại GENLINMIXED) — không phải ước lượng
        p = _lay(cot, r"(^|\| )Sig\.?$")
        exp = _lay(cot, r"^Exp\((B|Coefficient)\)$")
        lo_e, hi_e = _lay(cot, r"exp\((b|coefficient)\)", r"lower"), _lay(cot, r"exp\((b|coefficient)\)", r"upper")
        lo, hi = _lay(cot, r"lower", tru=(r"exp\(",)), _lay(cot, r"upper", tru=(r"exp\(",))
        if mu:
            uoc = exp if exp is not None else (math.exp(b) if b is not None else None)
            ci = (
                [lo_e, hi_e]
                if lo_e is not None
                else ([math.exp(lo), math.exp(hi)] if lo is not None and hi is not None else None)
            )
        else:
            uoc, ci = b, ([lo, hi] if lo is not None else None)
        if uoc is not None:
            ra[hang[-1].strip()] = {"uoc_luong": uoc, "ci": ci, "p": p, "b": b, "se": se}
    return ra


#: phương pháp KTC hiệu số nguy cơ (mã của run_stats_analysis.KC_HIEU_SO) ⇒ từ khoá CITYPES của SPSS PROPORTIONS
CITYPES_HIEU_SO = {"newcombe": "NEWCOMBE", "wald": "WALD"}


def cu_phap_hieu_so(y: str, g: str, muc_g: list | None, g_la_so: bool | None, kc: str | None) -> list[str]:
    """Hiệu số nguy cơ p(nhóm sau) − p(nhóm trước) + KTC 95 % theo ĐÚNG phương pháp lượt Python (23/11/2026).

    Thủ tục PROPORTIONS /INDEPENDENTSAMPLES (cài đặt riêng của SPSS, có Newcombe hybrid score — đo 23/11/2026 trên
    SPSS 31: ví dụ (a) của Newcombe 1998 ra 0,05243–0,33387, trùng bảng II của bài gốc và DescTools). SELECT=LEVEL(sau
    trước) ⇒ hiệu = nhóm sau − nhóm trước như Python; SUCCESS VALUE=LAST ⇒ giá trị LỚN là biến cố như Python.
    Phương pháp ngoài danh sách ⇒ TuChoi (không tự lùi về Wald). `kc` None (tóm tắt cũ) ⇒ Wald — engine cũ luôn Wald."""
    kc = kc or "wald"
    if kc not in CITYPES_HIEU_SO:
        raise TuChoi(f"phương pháp KTC hiệu số nguy cơ «{kc}» chưa có cú pháp SPSS — không tự lùi về Wald")
    if len(muc_g or []) != 2:
        raise TuChoi(f"hiệu số nguy cơ cần biến nhóm {g} đúng 2 mức")
    g0, g1 = (str(v) if g_la_so else "'" + str(v).replace("'", "''") + "'" for v in muc_g or [])
    return [
        f"PROPORTIONS /INDEPENDENTSAMPLES {y} BY {g} SELECT=LEVEL({g1} {g0}) CITYPES={CITYPES_HIEU_SO[kc]}"
        " TESTTYPES=NONE",
        "  /SUCCESS VALUE=LAST /CRITERIA CILEVEL=95 /MISSING SCOPE=ANALYSIS USERMISSING=EXCLUDE.",
    ]


#: biến tạm thời gian giả của COXREG cho hồi quy logistic có điều kiện (.sav có biến trùng tên ⇒ từ chối)
BIEN_TAM_CLOGIT = "ebm_tg"


def cu_phap_clogit(y: str, bo: str, pred: list[str], cov: list[str], b_y: dict, so: dict,
                   man: dict) -> tuple[tuple[list[str], list[str]], list[str]]:
    """Hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép bằng SPSS (23/11/2026): COXREG phân tầng theo mã bộ ghép, thời gian
    giả = 2 − (ca) ⇒ ca có biến cố ở thời điểm 1, chứng kiểm duyệt ở 2 — hợp lý từng phần trong mỗi tầng chính là hợp lý
    có điều kiện của bộ ghép. Mỗi bộ ĐÚNG MỘT ca: không có thời điểm trùng ⇒ Breslow của COXREG = hợp lý có điều kiện
    chính xác (Python/R); bộ nhiều ca thì khác (đối chiếu ghi rõ). Trả ((lệnh hiệu chỉnh, lệnh thô), cảnh báo).
    Thô = chỉ phơi nhiễm, CÙNG tập ca đầy đủ hiệp biến (TEMPORARY + SELECT IF) như Python."""
    if not so.get(y):
        raise TuChoi(f"logistic có điều kiện cần kết cục (ca/chứng) dạng số — {y} là chuỗi")
    if any(not so.get(v) for v in pred):
        raise TuChoi(f"logistic có điều kiện cần biến dự báo dạng số (biến chuỗi: "
                     f"{', '.join(v for v in pred if not so.get(v))}) — khai hiệp biến phân loại để thành biến giả")
    if BIEN_TAM_CLOGIT.upper() in {b["ten"].upper() for b in man["bien"]}:
        raise TuChoi(f"biến trong .sav trùng biến tạm «{BIEN_TAM_CLOGIT}» của khối logistic có điều kiện — đổi tên")
    muc = b_y.get("muc") or []
    if len(muc) != 2:
        raise TuChoi(f"logistic có điều kiện cần kết cục đúng 2 mức (ca/chứng) — {y} có {len(muc)}")
    bc = max(float(m) for m in muc)
    bc_s = f"{bc:g}"
    tinh = f"COMPUTE {BIEN_TAM_CLOGIT} = 2 - ({y} = {bc_s})."

    def cox(ds: list[str]) -> str:
        return (f"COXREG {BIEN_TAM_CLOGIT} /STATUS={y}({bc_s}) /STRATA={bo}\n  /METHOD=ENTER {goi_ds(ds)}\n"
                "  /PRINT=CI(95) /CRITERIA=ITERATE(100) LCON(0.00000001) BCON(0.00000001).")

    dk = " AND ".join(f"NOT MISSING({v})" for v in cov)
    tho = [tinh, *(["TEMPORARY.", f"SELECT IF ({dk})."] if cov else []), cox(pred[:len(pred) - len(cov)])]
    return ([tinh, cox(pred)], tho), [
        "Logistic có điều kiện: SPSS COXREG phân tầng theo bộ ghép (Breslow) — trùng hợp lý có điều kiện chính xác khi "
        "mỗi bộ ghép có đúng một ca"]


def cu_phap_bien_co_hiem(y: str, g: str) -> list[str]:
    """Biến cố hiếm (23/11/2026): KTC 95% chính xác Clopper–Pearson của tỷ lệ biến cố TỪNG nhóm (PROPORTIONS
    /ONESAMPLE theo SPLIT FILE nhóm). p chính xác Fisher lấy từ bảng Chi-Square Tests của CROSSTABS kết cục chính (bảng
    2×2 luôn có dòng Fisher's Exact Test). Đo 23/11/2026 trên SPSS 31: 1/160 ⇒ 0,000158–0,034329, trùng R binom.test."""
    return [
        f"SORT CASES BY {g}.",
        f"SPLIT FILE LAYERED BY {g}.",
        f"PROPORTIONS /ONESAMPLE {y} TESTVAL=0.5 TESTTYPES=NONE CITYPES=CLOPPER_PEARSON",
        "  /SUCCESS VALUE=LAST /CRITERIA CILEVEL=95 /MISSING SCOPE=ANALYSIS USERMISSING=EXCLUDE.",
        "SPLIT FILE OFF.",
    ]


def doc_bien_co_hiem(thu_muc_kq: Path) -> dict | None:
    """oms_bien_co_hiem.xml ⇒ {nhóm: {n, so_bien_co, ty_le, ci}} — None khi SPSS không ra bảng."""
    p = thu_muc_kq / "oms_bien_co_hiem.xml"
    if not p.exists():
        return None
    ra: dict = {}
    for b in phang_oxml(p):
        if _chuan_bang(b["bang"]) != "onesampleproportionsconfidenceintervals":
            continue
        for hang, cot in _hang_theo_bien(b).items():
            if not hang or "clopper" not in str(hang[-1]).lower():
                continue
            ra[_ma_so_gon(str(hang[0]))] = {"n": _lay(cot, "Trials"), "so_bien_co": _lay(cot, "Successes"),
                                            "ty_le": _lay(cot, "Proportion"),
                                            "ci": [_lay(cot, "Lower"), _lay(cot, "Upper")]}
    return ra or None


def doc_hieu_so(thu_muc_kq: Path) -> dict | None:
    """Đọc oms_hieu_so.xml ⇒ {rd, ci, phuong_phap (mã), n} — None khi SPSS không ra bảng."""
    p = thu_muc_kq / "oms_hieu_so.xml"
    if not p.exists():
        return None
    bangs = phang_oxml(p)
    ci = [b for b in bangs if _chuan_bang(b["bang"]) == "independentsamplesproportionsconfidenceintervals"]
    ra: dict | None = None
    if ci:
        ten_ma = {v.lower(): k for k, v in CITYPES_HIEU_SO.items()}
        for hang, cot in _hang_theo_bien(ci[-1]).items():
            ma = ten_ma.get(str(hang[-1] if hang else "").strip().lower())
            if ma:
                ra = {"rd": _lay(cot, r"^Difference in Proportions$"), "ci": [_lay(cot, "lower"), _lay(cot, "upper")],
                      "phuong_phap": ma}
                break
    tk = [b for b in bangs if _chuan_bang(b["bang"]) == "independentsamplesproportionsgroupstatistics"]
    if ra is not None and tk:
        ra["n"] = int(sum(o["so"] or 0 for o in tk[-1]["o"] if o["cot"] and o["cot"][-1] == "Trials"))
    return ra


def doc_ket_qua(thu_muc_kq: Path, dt: dict, man: dict) -> dict:
    nguoc = {b["ten"]: b["cot"] for b in man["bien"]}
    if dt.get("ten_phoi_nhiem_mo_hinh") and dt.get("group"):
        nguoc[dt["ten_phoi_nhiem_mo_hinh"]] = dt["group"]
    ra: dict = {}

    def bang(tag: str, loai: str) -> list[dict]:
        p = thu_muc_kq / f"oms_{tag}.xml"
        return [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) == loai] if p.exists() else []

    def doi_ten(d: dict) -> dict:
        return {nguoc.get(k, k): v for k, v in d.items()}

    loai = dt.get("outcome_type_da_xac_dinh") or dt.get("outcome_type")
    rk = bang("ket_cuc_chinh", "riskestimate")
    if rk:
        for hang, cot in _hang_theo_bien(rk[-1]).items():
            if hang and hang[-1].lower().startswith("odds ratio"):
                ra["ket_cuc_chinh"] = {
                    "loai": "binary",
                    "or": _lay(cot, r"^Value$"),
                    "ci": [_lay(cot, "lower"), _lay(cot, "upper")],
                }
        cs = bang("ket_cuc_chinh", "chisquaretests")
        if cs and "ket_cuc_chinh" in ra:
            for hang, cot in _hang_theo_bien(cs[-1]).items():
                if hang and hang[-1] == "Pearson Chi-Square":
                    ra["ket_cuc_chinh"]["p_pearson"] = _lay(cot, "asymptotic")
                if hang and hang[-1] == "Continuity Correction":
                    ra["ket_cuc_chinh"]["p_yates"] = _lay(cot, "asymptotic")
                if hang and hang[-1] == "Fisher's Exact Test":  # 23/11/2026: p chính xác Fisher (biến cố hiếm)
                    ra["ket_cuc_chinh"]["p_fisher"] = _lay(cot, r"Exact Sig\. \(2-sided\)")
    hs = doc_hieu_so(thu_muc_kq)
    if hs is not None:
        ra["hieu_so"] = hs
    bch = doc_bien_co_hiem(thu_muc_kq)
    if bch is not None:
        ra["bien_co_hiem"] = bch
    tt = bang("ket_cuc_chinh", "independentsamplestest")
    if tt:
        kq = {"loai": "continuous"}
        for hang, cot in _hang_theo_bien(tt[-1]).items():
            khoa = "welch" if hang and "not assumed" in hang[-1] else "student"
            md = _lay(cot, r"mean difference")
            # SPSS: nhóm (mã nhỏ) − nhóm (mã lớn); Python: g1 − g0 ⇒ đổi dấu để cùng chiều
            kq[khoa] = {
                "md_g1_tru_g0": -md if md is not None else None,
                "p": _lay(cot, r"two-sided p"),
                "ci": [-x for x in (_lay(cot, "upper"), _lay(cot, "lower")) if x is not None] or None,
            }
        ra["ket_cuc_chinh"] = kq
    for tag, khoa in (("da_bien", "da_bien"), ("da_bien_cum", "da_bien_cum"), ("da_bien_tho", "da_bien_tho")):
        p = thu_muc_kq / f"oms_{tag}.xml"
        if not p.exists():
            continue
        bs = [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) in ("variablesintheequation", "parameterestimates")]
        if not bs:
            continue
        mu = loai in ("binary", "ordinal")
        ra[khoa] = {"thang": "OR" if mu else "B", "he_so": doi_ten(he_so(bs[-1], mu=mu))}
    for tag in ("song_con_tho", "song_con_hieu_chinh"):
        bs = bang(tag, "variablesintheequation")
        if bs:
            ra[tag] = {"thang": "HR", "he_so": doi_ten(he_so(bs[-1], mu=True))}
        muc, cap = dt.get("cox_muc") or [], []
        for r in range(1, len(muc)):  # mô hình chung: «nhóm(i)» = mức thứ i trong các mức KHÔNG phải mức chuẩn r
            bs = bang(f"{tag}_chuan{r}", "variablesintheequation")
            for ten_hang, so_ in (he_so(bs[-1], mu=True) if bs else {}).items():
                m = re.search(r"\((\d+)\)$", ten_hang)
                if m and int(m.group(1)) >= r:
                    cap.append({"nhom": muc[int(m.group(1))], "chuan": muc[r - 1], **so_})
        if cap:
            ra[tag] = {"thang": "HR", "cap": cap}
    # F2: Poisson vững — PR thô (mỗi biến một tệp OXML) + PR hiệu chỉnh
    tho: dict = {}
    for p in sorted(thu_muc_kq.glob("oms_poisson_tho_*.xml")):
        bs = [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) == "parameterestimates"]
        if bs:
            tho.update(doi_ten(he_so(bs[-1], mu=True)))
    if tho:
        ra["poisson_tho"] = {"thang": "PR", "he_so": tho}
    bs = bang("poisson_hieu_chinh", "parameterestimates")
    if bs:
        ra["poisson_hieu_chinh"] = {"thang": "PR", "he_so": doi_ten(he_so(bs[-1], mu=True))}
    tl = doc_ty_le(thu_muc_kq, dt)
    if tl:
        ra["ty_le"] = tl
    return ra


def doc_ty_le(thu_muc_kq: Path, dt: dict) -> dict:
    """Bảng 1b từ OXML: PROPORTIONS (Wilson độc lập) + bảng SUMMARIZE của khối theo cụm ⇒ {cột: {...}}."""
    ra: dict = {}
    for i, cot in enumerate(dt.get("ty_le") or [], 1):
        mot: dict = {}
        p = thu_muc_kq / f"oms_ty_le_{i}.xml"
        bs = [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) == "onesampleproportionsconfidenceintervals"] \
            if p.exists() else []
        if bs:
            o = {tuple(x["cot"]): x["so"] for x in bs[-1]["o"]}
            n, e = o.get(("Observed", "Trials")), o.get(("Observed", "Successes"))
            mot.update(n=int(n) if n is not None else None, so_su_kien=int(e) if e is not None else None,
                       ty_le=o.get(("Observed", "Proportion")),
                       ci_doc_lap=[o.get(("95% Confidence Interval", "Lower")),
                                   o.get(("95% Confidence Interval", "Upper"))])  # fmt: skip
        p = thu_muc_kq / f"oms_ty_le_cum_{i}.xml"
        bs = [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) == "report"] if p.exists() else []
        if bs:
            o = {(x["cot"] or [""])[-1].strip(): x["so"] for x in bs[-1]["o"]}
            mot.update(n_cum=int(o["ebm_n"]) if o.get("ebm_n") is not None else None,
                       so_cum=int(o["ebm_k"]) if o.get("ebm_k") is not None else None, ty_le_cum=o.get("ebm_p"),
                       se_thiet_ke=o.get("StandardError"), de=o.get("ebm_de"), ci=[o.get("ebm_lo"), o.get("ebm_hi")])
        if mot:
            ra[cot] = mot
    return ra


def _kiem_truoc_chay(args) -> dict:
    """Mọi chốt TRƯỚC khi chạy (dùng chung chế độ nền và chế độ giao diện SPSS): cú pháp đúng bản sinh từ đặc tả + .sav
    hiện tại, .sav chưa đổi sau xuất, bảng Nₕ HIS chưa đổi."""
    d = thu_muc_de_tai(args.study)
    sps = d / "spss" / f"{args.study}_phan_tich.sps"
    kq = d / "spss" / "ket_qua"
    if not sps.exists() or not (kq / "dac_ta.json").exists():
        raise KhongDoDuoc(f"chưa có {sps.name} — chạy `cau_noi_spss.py cu-phap --study {args.study}` trước")
    man = them_loc(args.study, them_bien_phai_sinh(args.study, _doc_manifest_sav(args.study), args.gate), args.gate)
    dt = _doc_json(kq / "dac_ta.json")
    man = them_bien_gia(man, dt)  # F2: cùng biến giả như lúc sinh cú pháp (dac_ta.json giữ hiep_bien_phan_loai)
    sav = Path(man["sav"])
    if man.get("sha256_sav") and sha256_tep(sav) != man["sha256_sav"]:
        raise TuChoi(f"{sav.name} đã bị đổi sau khi xuất (SHA-256 khác manifest) — xuất lại bằng xuat-sav")
    # Lượt chạy dùng cú pháp SINH LẠI từ đặc tả (trong vùng tạm đường dẫn ngắn) — phải trùng tệp .sps người đọc.
    vb_that, _, _ = cu_phap_phan_tich(args.study, man, dt, kq, bien_bang1=dt.get("vars_bang1"))
    if sps.read_text(encoding="utf-8") != vb_that:
        raise TuChoi(
            f"{sps.name} khác bản sinh từ đặc tả + .sav hiện tại (sửa tay, hoặc đã xuất lại .sav) — chạy lại cu-phap; "
            "muốn chạy bản sửa tay thì mở tệp trong SPSS"
        )
    sps_bs = d / "spss" / f"{args.study}_phan_tich_bo_sung.sps"
    vb_bs_that, _, _ = cu_phap_bo_sung(args.study, man, dt, kq)
    if (sps_bs.read_text(encoding="utf-8") if sps_bs.exists() else "") != vb_bs_that:
        raise TuChoi(f"{sps_bs.name} khác bản sinh từ đặc tả (sửa tay/thiếu/thừa) — chạy lại cu-phap")
    tang = dt.get("trong_so_tang") or {}
    his = d / "his_tong_hop" / "N_tang_HIS.csv"
    if tang and (not his.exists() or sha256_tep(his) != tang.get("sha256_his")):
        raise TuChoi("bảng Nₕ HIS đã đổi (hoặc mất) sau khi sinh cú pháp — chạy lại cu-phap")
    return {"d": d, "sps": sps, "kq": kq, "man": man, "dt": dt, "sav": sav, "sps_bs": sps_bs, "vb_bs_that": vb_bs_that,
            "tang": tang, "his": his}  # fmt: skip


def _xoa_dau_ra_lan_truoc(c: dict, study: str) -> None:
    kq = c["kq"]
    for cu in [*kq.glob("oms_*.xml"), *kq.glob(f"{study}_phan_tich*.spv"), *kq.glob("r_*")]:
        if cu.exists():
            cu.unlink()


def _r_tham_chieu(args, c: dict, sav_dung: Path, tam: Path) -> dict:
    """R làm tham chiếu cho khối BỔ SUNG của SPSS (mô hình hỗn hợp, trọng số) — chạy nền bằng Rscript."""
    (tam / "r").mkdir(exist_ok=True)
    man, dt = c["man"], c["dt"]
    dt_r = dict(dt)
    m = next((b.get("muc") for b in man["bien"] if b["cot"] == dt.get("outcome")), None)
    if dt_r.get("outcome_type") in (None, "auto"):
        dt_r["outcome_type"] = "binary" if m is not None and len(m) == 2 else "continuous"
    r_kq = chay_r_tham_chieu(man, dt_r, sav_dung, tam / "r", his=c["his"] if c["tang"] else None,
                             khoi_r=ma_r_chuan_bi_tham_chieu(args.study, args.gate, man, dt_r))  # fmt: skip
    for f in (tam / "r").iterdir():
        if f.name in ("r_doi_chieu.R", "r_kq.json"):
            shutil.copyfile(f, c["kq"] / f.name)
    return r_kq


def _ghi_ket_qua(args, c: dict, *, ma: int, out: str, err: str, ma_bs, out_bs: str, err_bs: str, r_kq: dict,
                 phien_ban: str | None, chay_bang: str) -> int:  # fmt: skip
    """Nhật ký + G6_spss_ket_qua.json từ các tệp OMS đã có trong spss/ket_qua (chung hai chế độ)."""
    d, kq, man, dt = c["d"], c["kq"], c["man"], c["dt"]
    (kq / f"{args.study}_phan_tich.log").write_text(
        out + ("\n--- stderr ---\n" + err if err else ""), encoding="utf-8", newline="\n"
    )
    if ma_bs is not None:
        (kq / f"{args.study}_phan_tich_bo_sung.log").write_text(
            out_bs + ("\n--- stderr ---\n" + err_bs if err_bs else ""), encoding="utf-8", newline="\n"
        )
    if ma != 0:
        print("🔴 SPSS báo lỗi —", (err or out).strip()[-800:], f"\n   nhật ký: {kq / (args.study + '_phan_tich.log')}")
        return MA_LECH
    if ma_bs not in (None, 0):
        print("⚠ Phân tích BỔ SUNG của SPSS lỗi (phân tích chính vẫn dùng được) —", (err_bs or out_bs).strip()[-400:])
    if r_kq.get("loi"):
        print(f"⚪ Tham chiếu R: {r_kq['loi']}")
    m = next((b.get("muc") for b in man["bien"] if b["cot"] == dt.get("outcome")), None)
    dt["outcome_type_da_xac_dinh"] = (
        dt.get("outcome_type")
        if dt.get("outcome_type") not in (None, "auto")
        else ("binary" if m is not None and len(m) == 2 else "continuous")
    )
    ket = {
        "study": args.study,
        "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
        "spss_phien_ban": phien_ban,
        "chay_bang": chay_bang,
        "sav": man.get("sav"),
        "sha256_sav": man.get("sha256_sav"),
        "sha256_nguon": man.get("sha256_nguon"),
        "dac_ta": dt,
        "ket_qua": {**doc_ket_qua(kq, dt, man), "bo_sung": doc_ket_qua_bo_sung(kq, dt, man)},
        "bo_sung_loi": (err_bs or out_bs).strip()[-600:] if ma_bs not in (None, 0) else None,
        "r_tham_chieu": r_kq,
        "spv": str(kq / f"{args.study}_phan_tich.spv"),
        "disclaimer": CAN_KIEM,
    }
    (d / f"{args.gate}_spss_ket_qua.json").write_text(
        json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
    )
    print(f"✓ SPSS chạy xong ({chay_bang}) · kết quả {d / (args.gate + '_spss_ket_qua.json')} · bảng: {ket['spv']}")
    return MA_OK


# ── chạy trong GIAO DIỆN IBM SPSS Statistics (15/11/2026 — bác sĩ: «đúng phần mềm SPSS đang chạy») ──
TEP_DAU_CHO = ".cho_giao_dien_{gate}.json"


def ung_dung_spss(py: Path) -> Path | None:
    """Ứng dụng IBM SPSS Statistics CÙNG BỘ CÀI với Python mà cầu nối dùng (macOS: thư mục gốc chứa
    Resources/Python3 — vd /Applications/IBM SPSS Statistics/IBM SPSS Statistics.app; Windows: stats.exe cạnh Python3).
    Không tìm thấy ⇒ None — KHÔNG mở một bản SPSS khác (bác sĩ đòi đúng phần mềm đang dùng).

    Dò theo BỐ CỤC bộ cài, không theo hệ điều hành (15/11/2026 — CI Windows của #254: phép thử dựng bố cục macOS bị
    nhánh `os.name == "nt"` bỏ qua). Bộ cài Windows thật không có `.app`, bộ cài macOS thật không có `stats.exe` ⇒
    hành vi thật không đổi, còn cùng một phép thử chạy được trên cả hai máy."""
    p = py.parent.parent / "stats.exe"
    if p.is_file():
        return p
    try:
        goc = py.resolve().parents[3]
    except IndexError:
        return None
    ds = [a for a in goc.glob("*.app") if (a / "Contents" / "Info.plist").is_file() and "SPSS Statistics" in a.name]
    uu_tien = [a for a in ds if a.name == "IBM SPSS Statistics.app"]
    return (uu_tien or sorted(ds))[0] if ds else None


def phien_ban_ung_dung(app: Path) -> str | None:
    try:
        return plistlib.loads((app / "Contents" / "Info.plist").read_bytes()).get("CFBundleShortVersionString")
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None


def mo_trong_ung_dung(app: Path, tep: Path) -> bool:
    """Mở tệp bằng ĐÚNG ứng dụng (đường dẫn đầy đủ, không theo tên — tránh mở bản SPSS khác)."""
    try:
        if sys.platform == "darwin":
            return subprocess.run(["open", "-a", str(app), str(tep)], check=False).returncode == 0
        if os.name == "nt":
            subprocess.Popen([str(app), str(tep)])  # noqa: S603 — stats.exe của bộ cài, đường dẫn đã kiểm
            return True
    except OSError:
        return False
    return False


def _mo_trong_giao_dien(args, c: dict) -> int:
    py = tim_spss()
    app = ung_dung_spss(py)
    if app is None:
        raise KhongDoDuoc(f"không thấy ứng dụng IBM SPSS Statistics cùng bộ cài với {py} — không mở bản SPSS khác; "
                          "chạy chế độ nền (bỏ --trong-spss) hoặc mở tay tệp cú pháp")  # fmt: skip
    _xoa_ket_qua_cu(c["d"], args.gate)
    _xoa_dau_ra_lan_truoc(c, args.study)
    vo = c["d"] / "spss" / f"chay_trong_spss_{args.gate}.sps"
    dong = [f"* Chạy trong IBM SPSS Statistics: menu Run > All. Sinh bởi cau_noi_spss.py chay --trong-spss "
            f"({datetime.now().astimezone().isoformat(timespec='seconds')}).",
            f"* Xong quay lại: python3 tools/cau_noi_spss.py nhan-ket-qua --study {args.study} --gate {args.gate}.",
            f"INSERT FILE={dd_spss(c['sps'])}."]  # fmt: skip
    if c["vb_bs_that"]:
        dong.append(f"INSERT FILE={dd_spss(c['sps_bs'])}.")
    vo.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    ver = phien_ban_ung_dung(app)  # stats.exe (Windows) không có Info.plist ⇒ None
    (c["kq"] / TEP_DAU_CHO.format(gate=args.gate)).write_text(json.dumps({
        "t": time.time(), "luc": datetime.now().astimezone().isoformat(timespec="seconds"), "ung_dung": str(app),
        "phien_ban": ver, "sha256_sps": sha256_tep(c["sps"]),
        "sha256_sps_bo_sung": sha256_tep(c["sps_bs"]) if c["vb_bs_that"] else None, "tep_chay": str(vo)},
        ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")  # fmt: skip
    if not mo_trong_ung_dung(app, vo):
        print(f"⚪ Không mở được {app.name} — mở tay {vo} trong SPSS rồi Run > All")
        return MA_KHONG_DO
    print(f"✓ Đã mở trong {app.name} {ver or ''} (cùng bộ cài với cầu nối): {vo.name}\n"
          f"   Trong SPSS: menu Run > All (chạy phân tích chính + bổ sung, bảng hiện ở cửa sổ Viewer).\n"
          f"   Xong: python3 tools/cau_noi_spss.py nhan-ket-qua --study {args.study} --gate {args.gate}"
          "  (rồi doi-chieu)")  # fmt: skip
    return MA_OK


def lenh_nhan_ket_qua(args) -> int:
    """Đọc kết quả lượt chạy trong GIAO DIỆN SPSS (tệp OMS mà cú pháp tự ghi) ⇒ G6_spss_ket_qua.json như chế độ nền."""
    c = _kiem_truoc_chay(args)
    dau_p = c["kq"] / TEP_DAU_CHO.format(gate=args.gate)
    dau = _doc_json(dau_p)
    if not dau:
        raise KhongDoDuoc(f"chưa có lượt mở trong SPSS cho {args.gate} — chạy `cau_noi_spss.py chay --study "
                          f"{args.study} --trong-spss` trước")  # fmt: skip
    if sha256_tep(c["sps"]) != dau.get("sha256_sps"):
        raise TuChoi("cú pháp đã đổi sau khi mở trong SPSS — chạy lại `chay --trong-spss`")
    moi = [p for p in c["kq"].glob("oms_*.xml") if p.stat().st_mtime >= float(dau.get("t") or 0)]
    if not moi:
        raise KhongDoDuoc("chưa thấy kết quả OMS mới trong spss/ket_qua — trong SPSS chạy Run > All cho tới hết, rồi "
                          "gọi lại; SPSS báo lỗi thì xem cửa sổ Viewer")  # fmt: skip
    co_bs = bool(c["vb_bs_that"])
    spv_bs = c["kq"] / f"{args.study}_phan_tich_bo_sung.spv"
    ma_bs = (0 if spv_bs.exists() and spv_bs.stat().st_mtime >= float(dau.get("t") or 0) else 1) if co_bs else None
    r_kq: dict = {}
    if not getattr(args, "khong_r", False):
        with vung_tam() as tam_s:
            tam = Path(tam_s)
            shutil.copyfile(c["sav"], tam / "vao.sav")
            r_kq = _r_tham_chieu(args, c, tam / "vao.sav", tam)
    ten_app = Path(dau.get("ung_dung") or "SPSS").name
    ghi_chu = f"Chạy trong giao diện {ten_app} — nhật ký đầy đủ ở cửa sổ Viewer / tệp .spv."
    return _ghi_ket_qua(args, c, ma=0, out=ghi_chu, err="", ma_bs=ma_bs, out_bs=ghi_chu if co_bs else "",
                        err_bs="" if ma_bs in (None, 0) else "không thấy .spv bổ sung mới — khối bổ sung chưa xong",
                        r_kq=r_kq, phien_ban=dau.get("phien_ban"),
                        chay_bang=f"giao diện {Path(dau.get('ung_dung') or 'IBM SPSS Statistics').stem} "
                                  f"{dau.get('phien_ban') or ''}".strip())  # fmt: skip


def lenh_chay(args) -> int:
    c = _kiem_truoc_chay(args)
    if getattr(args, "trong_spss", False):
        return _mo_trong_giao_dien(args, c)
    _xoa_ket_qua_cu(c["d"], args.gate)  # lượt hỏng không được để lại kết quả của lượt trước cho doi-chieu đọc nhầm
    py = tim_spss()
    _xoa_dau_ra_lan_truoc(c, args.study)
    man, dt, kq = c["man"], c["dt"], c["kq"]
    ma_bs, out_bs, err_bs, r_kq = None, "", "", {}
    with vung_tam() as tam_s:
        tam = Path(tam_s)
        (tam / "kq").mkdir()
        shutil.copyfile(c["sav"], tam / "vao.sav")
        vb, _, _ = cu_phap_phan_tich(
            args.study, man, dt, tam / "kq", sav=tam / "vao.sav", bien_bang1=dt.get("vars_bang1")
        )
        (tam / "phan_tich.sps").write_text(vb, encoding="utf-8", newline="\n")
        ma, out, err = chay_spss(py, ["--cu-phap", str(tam / "phan_tich.sps")], thu_muc=tam, thoi_han=args.thoi_han)
        if ma == 0 and c["vb_bs_that"]:
            vb_bs, _, _ = cu_phap_bo_sung(args.study, man, dt, tam / "kq", sav=tam / "vao.sav")
            (tam / "phan_tich_bo_sung.sps").write_text(vb_bs, encoding="utf-8", newline="\n")
            ma_bs, out_bs, err_bs = chay_spss(
                py, ["--cu-phap", str(tam / "phan_tich_bo_sung.sps")], thu_muc=tam, thoi_han=args.thoi_han
            )
        if ma == 0 and not getattr(args, "khong_r", False):
            r_kq = _r_tham_chieu(args, c, tam / "vao.sav", tam)
        for f in (tam / "kq").iterdir():
            shutil.move(str(f), kq / f.name)
    return _ghi_ket_qua(args, c, ma=ma, out=out, err=err, ma_bs=ma_bs, out_bs=out_bs, err_bs=err_bs, r_kq=r_kq,
                        phien_ban=_gia_tri_dong(out, "PHIEN_BAN") or phien_ban_tu_goi(py),
                        chay_bang="nền (Python của SPSS)")  # fmt: skip

# ───────────────────────────── lệnh doi-chieu ─────────────────────────────

TOL_UOC, TOL_CI, TOL_P = 0.005, 0.015, 0.005


def _beta(x: float | None, ty_so: bool) -> float | None:
    if x is None:
        return None
    if not ty_so:
        return x
    return math.log(x) if x > 0 else None


def _se(ci: list | None, ty_so: bool) -> float | None:
    if not ci or None in ci:
        return None
    lo, hi = _beta(ci[0], ty_so), _beta(ci[1], ty_so)
    return (hi - lo) / 3.92 if lo is not None and hi is not None and hi > lo else None


def _gan(
    a: float | None,
    b: float | None,
    tuong_doi: float | None = None,
    tuyet_doi: float = 0.0006,
    *,
    tran: float | None = None,
) -> bool | None:
    """|a − b| ≤ `tran` (dung sai tuyệt đối đã tính sẵn — so_mot dùng). Gọi kiểu CŨ `_gan(a, b, tương_đối)` vẫn chạy:
    |a − b| ≤ max(tuyet_doi, tương_đối·|b|) — tools/cau_noi_r.py (phiên khác, 14/11/2026) dùng chữ ký này."""
    if a is None or b is None:
        return None
    if tran is None:
        tran = max(tuyet_doi, (tuong_doi or 0.0) * abs(b))
    return abs(a - b) <= tran + 1e-9


def _so_p(a: float | None, b: float | None) -> bool | None:
    if a is None or b is None:
        return None
    return (a < 0.001 and b < 0.001) or abs(a - b) <= TOL_P


# Python (run_stats_analysis.py) LÀM TRÒN trước khi ghi tóm tắt: OR/HR/KTC tỷ số 3 chữ số lẻ, β 4 chữ số, hiệu trung
# bình
# 3 chữ số ⇒ dung sai phải cộng nửa đơn vị làm tròn, không thì hai phần mềm khớp tuyệt đối vẫn bị báo «lệch».
LAM_TRON = {"ty_so": 0.0005, "beta": 0.00005, "md": 0.0005}


def so_mot(
    ten: str, py: dict, sp: dict, *, phuong_phap_khac: str | None = None, ty_so: bool = False, lam_tron: float = 0.0
) -> dict:
    """Một dòng đối chiếu: py/sp = {uoc_luong, ci, p}. Trạng thái khop · lech_nho · lech · khong_so_duoc.

    ty_so=True (OR/HR): so trên thang LOG (β) — dung sai tương đối trên thang OR quá lỏng khi OR gần 1 (rà độc lập
    14/11/2026: OR 1,030 so 1,035 «khớp» dù β lệch 16 %). Dung sai gắn theo SE của Python: «khớp» ≤ 0,2 % SE (ước lượng)
    và ≤ 1 % SE (cận KTC), cộng nửa đơn vị làm tròn; khác phương pháp ĐÃ BIẾT thì «lệch nhỏ» khi ước lượng lệch
    ≤ 10 % SE.
    p hai bên KHÁC PHÍA ngưỡng 0,05 thì không bao giờ «khớp»."""
    se = _se(py.get("ci"), ty_so)

    def tron(x: float | None) -> float:  # nửa đơn vị làm tròn của Python, quy về thang so
        if not lam_tron or x is None:
            return 0.0
        return lam_tron / x if ty_so and x > 0 else lam_tron

    b_sp, b_py = _beta(sp.get("uoc_luong"), ty_so), _beta(py.get("uoc_luong"), ty_so)
    goc = abs(b_py) if b_py is not None else 0.0
    t_uoc = tron(py.get("uoc_luong"))
    kt = {"uoc_luong": _gan(b_sp, b_py, tran=(0.002 * se if se else TOL_UOC * goc) + t_uoc)}
    gan_long = _gan(b_sp, b_py, tran=(0.1 * se if se else 0.02 * goc) + t_uoc)
    ci_py, ci_sp = py.get("ci") or [None, None], sp.get("ci") or [None, None]
    if None in (*ci_py, *ci_sp):
        kt["ci"] = None
    else:
        kt["ci"] = all(
            _gan(
                _beta(a, ty_so),
                _beta(b, ty_so),
                tran=(0.01 * se if se else TOL_CI * abs(_beta(b, ty_so) or 0.0)) + tron(b),
            )
            for a, b in zip(ci_sp, ci_py)
        )
    kt["p"] = _so_p(sp.get("p"), py.get("p"))
    ghi = [phuong_phap_khac] if phuong_phap_khac else []
    p_s, p_p = sp.get("p"), py.get("p")
    if p_s is not None and p_p is not None and (p_s < 0.05) != (p_p < 0.05) and abs(p_s - p_p) > 0.0001:
        kt["p"] = False
        ghi.append("⚠ p hai bên KHÁC PHÍA ngưỡng 0,05 — kết luận ý nghĩa thống kê đổi chiều")
    co = [v for v in kt.values() if v is not None]
    if kt["uoc_luong"] is None:
        tt = "khong_so_duoc"
    elif all(co):
        tt = "khop"
    elif phuong_phap_khac and gan_long:
        tt = "lech_nho"
    else:
        tt = "lech"
    return {"muc": ten, "python": py, "spss": sp, "kiem": kt, "trang_thai": tt, "ghi_chu": " · ".join(ghi)}


def _khong_so(muc: str, ly_do: str, *, py: dict | None = None, sp: dict | None = None) -> dict:
    return {"muc": muc, "python": py, "spss": sp, "kiem": {}, "trang_thai": "khong_so_duoc", "ghi_chu": ly_do}


#: (22/11/2026, việc H — truy 5 dòng «lệch nhỏ» của giả lập rct_cum) GENLIN /REPEATED CORRTYPE=INDEPENDENT COVB=ROBUST
#: của SPSS cho SE sandwich theo cụm KHÔNG hiệu chỉnh mẫu nhỏ (CR0) và KTC/p theo z. Đo trên dữ liệu khoá rct_cum
#: (N = 320, G = 40): KTC SPSS của PR thô «nhom» [1,20328; 1,78771] trùng đúng sandwich::vcovCL(type = "HC0",
#: cadjust = FALSE) + z [1,203275; 1,787713]. Python (statsmodels cov_type="cluster") và R (vc_cum) dùng CR1 =
#: CR0·G/(G−1)·(N−1)/(N−K) + t(G−1). Hai phép khác nhau bằng một hệ số đóng ⇒ QUY ĐỔI kết quả SPSS rồi so với dung sai
#: CHẶT (không còn miễn «khác phương pháp»): SE₁ = SE₀·√(G/(G−1)·(N−1)/(N−K)), SE₀ = nửa độ rộng KTC Wald z / 1,95996.
Z_975 = 1.959963984540054


def quy_doi_cr0_cr1(sp: dict, so_cum: int, n: int, k: int, ty_so: bool) -> dict | None:
    """Kết quả GEE robust của SPSS (CR0, KTC/p theo z) ⇒ CR1 + t(G−1) như Python. None khi thiếu số để quy đổi."""
    from scipy import stats as st  # noqa: PLC0415

    ci = sp.get("ci") or [None, None]
    b = _beta(sp.get("uoc_luong"), ty_so)
    lo, hi = (_beta(x, ty_so) for x in ci) if None not in ci else (None, None)
    if b is None or lo is None or hi is None or not so_cum or so_cum < 2 or not n or n <= k:
        return None
    se1 = (hi - lo) / (2 * Z_975) * ((so_cum / (so_cum - 1)) * ((n - 1) / (n - k))) ** 0.5
    q = float(st.t.ppf(0.975, so_cum - 1))
    f = (lambda x: float(__import__("math").exp(x))) if ty_so else float
    p_moi = float(2 * st.t.sf(abs(b / se1), so_cum - 1)) if se1 > 0 else None
    return {"uoc_luong": sp.get("uoc_luong"), "ci": [f(b - q * se1), f(b + q * se1)], "p": p_moi}


GHI_CHU_CR0_CR1 = "SPSS GEE robust (CR0 + z) đã quy đổi sang CR1 + t(G−1): SE × √(G/(G−1)·(N−1)/(N−K))"


#: (23/11/2026, việc (2)) Hồi quy THỨ TỰ theo cụm: SPSS GENLIN MULTINOMIAL CUMLOGIT /REPEATED CORRTYPE=INDEPENDENT
#: COVB=ROBUST cho β trùng statsmodels nhưng SE KHÔNG phải CR0 của Python: đo trên dữ liệu 600 ca, 30 cụm — SPSS
#: nhom 0,2055564 · tuoi 0,0070874; statsmodels CR0 0,2083790 · 0,0068475 (tỷ số 0,986 và 1,035 — ngược chiều, không
#: có hệ số đóng nào quy đổi được). Tái lập bằng tay: sandwich CR0 với bánh mì THÔNG TIN KỲ VỌNG (Fisher) cho đúng số
#: SPSS tới 7–8 chữ số; bánh mì −Hessian QUAN SÁT cho đúng statsmodels. Liên kết cumulative logit không chính tắc nên
#: hai bánh mì khác nhau theo dữ liệu ⇒ công thức quy đổi riêng: Python ghi kèm SE bánh mì Fisher CR0
#: (run_stats_analysis.se_cr0_fisher_thu_tu) ⇒ SE_qđ = SE_SPSS × SE_Python / SE_Fisher_CR0_Python, KTC/p theo t(G−1).
#: SE_qđ trùng SE Python ⇔ SE của SPSS trùng SE bánh mì Fisher mà Python tính từ CÙNG điểm số theo cụm — vẫn so với
#: dung sai chặt như mọi dòng.
GHI_CHU_THU_TU_CUM = ("SPSS GEE thứ tự (sandwich CR0, bánh mì Fisher, z) đã quy đổi sang bánh mì Hessian quan sát CR1 "
                      "+ t(G−1) của Python: SE × SE_Python / SE_Fisher_CR0_Python")


def quy_doi_thu_tu_cum(sp: dict, r_py: dict, so_cum: int) -> dict | None:
    """Kết quả GEE thứ tự theo cụm của SPSS ⇒ cùng phương pháp Python. None khi tóm tắt Python thiếu SE để quy đổi."""
    from scipy import stats as st  # noqa: PLC0415

    se_py, se_f = r_py.get("se"), r_py.get("se_cr0_fisher")
    ci = sp.get("ci") or [None, None]
    if not se_py or not se_f or not so_cum or so_cum < 2 or None in ci or not sp.get("uoc_luong"):
        return None
    b, lo, hi = (math.log(x) for x in (sp["uoc_luong"], *ci))
    se1 = (hi - lo) / (2 * Z_975) * float(se_py) / float(se_f)
    q = float(st.t.ppf(0.975, so_cum - 1))
    return {"uoc_luong": sp["uoc_luong"], "ci": [math.exp(b - q * se1), math.exp(b + q * se1)],
            "p": float(2 * st.t.sf(abs(b / se1), so_cum - 1)) if se1 > 0 else None}


#: Bảng 1b là phép TẤT ĐỊNH (không lấy mẫu, không lặp): SPSS/R và Python phải trùng tới đơn vị làm tròn của tóm tắt
#: Python — tỷ lệ/KTC làm tròn 4 chữ số lẻ (nửa đơn vị 0,00005), DE 3 chữ số (0,0005). Dung sai chung TOL_UOC/TOL_CI
#: (0,5 %/1,5 %) quá lỏng cho phép này: bỏ K/(K−1) chỉ dời cận KTC ≈ 0,001 — vẫn lọt dung sai chung.
DUNG_SAI_TY_LE, DUNG_SAI_DE = 0.00005, 0.0005


def _dong_tat_dinh(muc: str, py: dict, sp: dict, tran: float, n_py=None, n_sp=None) -> dict:
    """Một dòng phép tất định: ước lượng và cận KTC lệch ≤ `tran` (đơn vị làm tròn của Python), cùng SỐ CA."""
    kt = {"uoc_luong": _gan(sp.get("uoc_luong"), py.get("uoc_luong"), tran=tran)}
    ci_py, ci_sp = py.get("ci"), sp.get("ci")
    co_py = bool(ci_py) and None not in ci_py
    co_sp = bool(ci_sp) and None not in ci_sp
    kt["ci"] = all(_gan(a, b, tran=tran) for a, b in zip(ci_sp, ci_py)) if co_py and co_sp else None
    ghi = []
    if kt["uoc_luong"] is None or (co_py != co_sp):
        tt = "khong_so_duoc"
        ghi.append("một phía thiếu số" + (" (KTC)" if co_py != co_sp else ""))
    elif all(v for v in kt.values() if v is not None):
        tt = "khop"
    else:
        tt = "lech"
    if n_py is not None and n_sp is not None and int(n_py) != int(n_sp):
        tt = "lech"
        ghi.append(f"SỐ CA KHÁC: Python {n_py}, SPSS {n_sp}")
    ghi.append(f"phép tất định — dung sai đơn vị làm tròn của Python ±{tran:g}")
    return {"muc": muc, "python": py, "spss": sp, "kiem": kt, "trang_thai": tt, "ghi_chu": " · ".join(ghi),
            "n": {"python": n_py, "spss": n_sp}}


def doi_chieu_bien_co_hiem(b: dict | None, sp: dict | None, p_fisher: float | None) -> list[dict]:
    """Biến cố hiếm (23/11/2026): tỷ lệ + KTC Clopper–Pearson từng nhóm và p Fisher, Python ↔ SPSS; tất định."""
    if not isinstance(b, dict) or b.get("error"):
        return []
    if not sp:
        return [_khong_so("Biến cố hiếm — KTC chính xác Clopper–Pearson", "SPSS không ra bảng PROPORTIONS theo nhóm")]
    ra = []
    for g in b.get("nhom") or []:
        s = sp.get(_ma_so_gon(str(g.get("gia_tri")))) or {}
        ra.append(_dong_tat_dinh(f"Biến cố hiếm — tỷ lệ + KTC 95% Clopper–Pearson, nhóm `{g.get('gia_tri')}`",
                                 {"uoc_luong": g.get("ty_le"), "ci": g.get("ci_95_clopper_pearson")},
                                 {"uoc_luong": s.get("ty_le"), "ci": s.get("ci")}, DUNG_SAI_TY_LE, g.get("n"),
                                 s.get("n")))
    if "fisher_p_hai_phia" in b:
        ra.append(_dong_tat_dinh("Biến cố hiếm — p chính xác Fisher (hai phía)", {"uoc_luong": b["fisher_p_hai_phia"]},
                                 {"uoc_luong": p_fisher}, DUNG_SAI_TY_LE))
    return ra


#: SPSS không có hồi quy logistic Firth (hợp lý phạt) sẵn — như phép bootstrap: ghi rõ, đối chiếu bằng R
KHONG_SO_FIRTH_SPSS = "không đối chiếu được bằng SPSS (SPSS không có hồi quy Firth sẵn) — đối chiếu bằng R (logistf)"
KHONG_SO_FIRTH_DK_SPSS = ("không đối chiếu được bằng SPSS (SPSS không có hồi quy logistic có điều kiện có phạt "
                          "Firth) — đối chiếu bằng R (survival::clogit, hợp lý phạt có điều kiện)")
#: 30/11/2026 — Firth + KTC bootstrap theo cụm: R khớp logistf trên ĐÚNG kế hoạch lấy mẫu lại Python ghi
KHONG_SO_FIRTH_BOOT_SPSS = ("không đối chiếu được bằng SPSS (SPSS không có hồi quy Firth sẵn) — đối chiếu bằng R "
                            "(logistf trên cùng kế hoạch lấy mẫu lại cụm)")


def doi_chieu_firth(b: dict | None) -> list[dict]:
    """Biến cố hiếm theo Firth (23/11/2026): mỗi hệ số một dòng «không so được» có lý do — không bỏ dòng im lặng, không
    chấm khớp giả; con số được đối chiếu ở cầu nối R (logistf)."""
    if not isinstance(b, dict) or b.get("phuong_phap") not in ("firth", "firth_dk", "firth_bootstrap_cum"):
        return []
    if b.get("error"):
        return [_khong_so("Biến cố hiếm — Firth", f"Python lỗi: {b['error']}")]
    ly_do = {"firth_dk": KHONG_SO_FIRTH_DK_SPSS, "firth_bootstrap_cum": KHONG_SO_FIRTH_BOOT_SPSS}.get(
        b["phuong_phap"], KHONG_SO_FIRTH_SPSS)
    return [_khong_so(f"Biến cố hiếm — Firth{nhan} — {r.get('variable')}", ly_do,
                      py={"uoc_luong": r.get("OR_adj"), "ci": r.get("CI_95"), "p": r.get("p")})
            for nhan, khoa in (("", "results"), (", OR thô (chỉ phơi nhiễm)", "crude")) for r in b.get(khoa) or []]


def doi_chieu_hieu_so(pc: dict, hs: dict | None) -> list[dict]:
    """Hiệu số nguy cơ thô + KTC (23/11/2026): SPSS PROPORTIONS cùng phương pháp Python ghi; phép tất định ⇒ dung sai
    = đơn vị làm tròn của Python. Khác phương pháp ⇒ không so được (không chấm khớp hai phương pháp khác nhau)."""
    if pc.get("risk_diff") is None:
        return []  # bệnh–chứng: Python không ước lượng hiệu số nguy cơ
    pp_py = pc.get("risk_diff_ci_method") or "wald"
    ten = f"Kết cục chính — hiệu số nguy cơ thô (nhóm sau − nhóm trước), KTC 95 % {pp_py}"
    py = {"uoc_luong": pc.get("risk_diff"), "ci": list(pc.get("risk_diff_ci_95") or []) or None}
    n_py = sum(int((pc.get(k) or {}).get("n") or 0) for k in ("group_0", "group_1")) or None
    if not hs:
        return [_khong_so(ten, "SPSS không ra bảng PROPORTIONS (xem nhật ký chạy)", py=py)]
    if hs.get("phuong_phap") != pp_py:
        return [_khong_so(ten, f"phương pháp KTC khác nhau: Python «{pp_py}», SPSS «{hs.get('phuong_phap')}»", py=py,
                          sp={"uoc_luong": hs.get("rd"), "ci": hs.get("ci")})]
    return [_dong_tat_dinh(ten, py, {"uoc_luong": hs.get("rd"), "ci": hs.get("ci")}, DUNG_SAI_TY_LE, n_py,
                           hs.get("n"))]


def doi_chieu_ty_le(tom: dict, kq: dict) -> list[dict]:
    """Bảng 1b: tỷ lệ + KTC Wilson độc lập (PROPORTIONS) và theo cụm (CSDESCRIPTIVES + n/DE·(z/t)²) + DE."""
    ds, sk = [x for x in tom.get("ty_le") or [] if isinstance(x, dict)], kq.get("ty_le")
    if not ds:
        return [] if not sk else [_khong_so("Tỷ lệ Wilson (Bảng 1b)", "SPSS tính tỷ lệ mà Python không có")]
    if not sk:
        return [_khong_so("Tỷ lệ Wilson (Bảng 1b) — toàn bộ", "SPSS không ra bảng tỷ lệ (xem nhật ký chạy)")]
    ra = []
    for x in ds:
        cot = x.get("cot")
        s = sk.get(cot) or {}
        if x.get("error"):
            ra.append(_khong_so(f"Tỷ lệ — {cot}", f"Python lỗi: {x['error']}", sp={"uoc_luong": s.get("ty_le")}))
            continue
        if not s:
            ra.append(_khong_so(f"Tỷ lệ — {cot}", "SPSS không có cột này", py={"uoc_luong": x.get("ty_le")}))
            continue
        if x.get("chi_dem"):  # 28/12/2026: mẫu số dưới mức SAP ⇒ Python chỉ báo n/N ⇒ so số đếm, như cầu nối R
            ra.append(_dong_tat_dinh(f"Số đếm (mẫu số dưới mức SAP, không báo tỷ lệ) — {cot}",
                                     {"uoc_luong": x.get("so_su_kien")}, {"uoc_luong": s.get("so_su_kien")}, 0,
                                     x.get("n"), s.get("n")))  # fmt: skip
            continue
        ra.append(_dong_tat_dinh(f"Tỷ lệ + KTC Wilson độc lập — {cot}",
                                 {"uoc_luong": x.get("ty_le"), "ci": x.get("CI_95_wilson_doc_lap")},
                                 {"uoc_luong": s.get("ty_le"), "ci": s.get("ci_doc_lap")}, DUNG_SAI_TY_LE,
                                 x.get("n"), s.get("n")))  # fmt: skip
        if x.get("CI_95") is not None or s.get("ci") is not None:
            ra.append(_dong_tat_dinh(f"Tỷ lệ + KTC Wilson theo cụm (n/DE·(z/t)²) — {cot}",
                                     {"uoc_luong": x.get("ty_le"), "ci": x.get("CI_95")},
                                     {"uoc_luong": s.get("ty_le_cum"), "ci": s.get("ci")}, DUNG_SAI_TY_LE,
                                     x.get("n"), s.get("n_cum")))  # fmt: skip
            ra.append(_dong_tat_dinh(f"Hiệu ứng thiết kế (DE) — {cot}", {"uoc_luong": x.get("hieu_ung_thiet_ke")},
                                     {"uoc_luong": s.get("de")}, DUNG_SAI_DE, x.get("n"), s.get("n_cum")))
    return ra


def doi_chieu(tom: dict, kq: dict) -> list[dict]:
    """Mọi mục Python CÓ (hoặc báo lỗi/bỏ qua) đều sinh một dòng — không bỏ dòng im lặng (bản cũ báo «1 khớp, mã 0»
    khi Python lỗi hoặc SPSS thiếu bảng)."""
    dong: list[dict] = []
    pc, sc = tom.get("primary_outcome") or {}, kq.get("ket_cuc_chinh") or {}
    loai_pc = pc.get("outcome_type")
    if pc.get("error"):
        dong.append(_khong_so("Kết cục chính", f"Python lỗi: {pc['error']}"))
    elif loai_pc == "binary" and sc.get("loai") == "binary":
        dong.append(
            so_mot(
                "Kết cục chính — OR thô (nhóm sau so nhóm trước)",
                {"uoc_luong": pc.get("or_crude"), "ci": list(pc.get("ci_95") or []) or None,
                 "p": pc.get("p_chi2_yates", pc.get("p_value"))},
                {"uoc_luong": sc.get("or"), "ci": sc.get("ci"), "p": sc.get("p_yates")},
                ty_so=True,
                lam_tron=LAM_TRON["ty_so"],
            )
        )
        dong += doi_chieu_hieu_so(pc, kq.get("hieu_so"))
        dong += doi_chieu_bien_co_hiem(tom.get("bien_co_hiem"), kq.get("bien_co_hiem"), sc.get("p_fisher"))
    elif loai_pc == "continuous" and sc.get("loai") == "continuous":
        welch = "welch" in str(pc.get("test", "")).lower()
        s = sc.get("welch" if welch else "student") or {}
        p_py = pc.get("p_value") if (welch or "t-test" in str(pc.get("test", "")).lower()) else None
        dong.append(
            so_mot(
                "Kết cục chính — hiệu trung bình (nhóm sau − nhóm trước)",
                {"uoc_luong": pc.get("md_crude"), "ci": None, "p": p_py},
                {"uoc_luong": s.get("md_g1_tru_g0"), "ci": None, "p": s.get("p") if p_py is not None else None},
                phuong_phap_khac=None if p_py is not None else f"Python dùng {pc.get('test')} — chỉ so hiệu trung bình",
                lam_tron=LAM_TRON["md"],
            )
        )
    elif loai_pc or sc:
        dong.append(
            _khong_so(
                "Kết cục chính",
                f"Python «{loai_pc or 'không có'}» · SPSS «{sc.get('loai') or 'không có'}» — không cùng loại để so",
            )
        )
    dong += doi_chieu_firth(tom.get("bien_co_hiem"))
    co_thu_tu = "ordinal" in tom
    mv = (tom.get("ordinal") if co_thu_tu else tom.get("multivariate")) or {}
    pp_dk = ("bộ ghép có tới " + str(mv.get("ca_toi_da_moi_bo")) + " ca: SPSS COXREG xử lý thời điểm trùng bằng "
             "Breslow, Python/R dùng hợp lý có điều kiện chính xác"
             if mv.get("model") == "logistic_dk" and int(mv.get("ca_toi_da_moi_bo") or 1) > 1 else None)
    ten_mv = "Hồi quy thứ tự" if co_thu_tu else "Đa biến"
    cum = (mv.get("cov_type") == "cluster") or bool((tom.get("dac_ta_phan_tich") or {}).get("cot_cum"))
    nguon = kq.get("da_bien_cum") if cum else kq.get("da_bien")
    if mv.get("error") or mv.get("skipped"):
        dong.append(_khong_so(ten_mv, f"Python không có ước lượng: {mv.get('error') or mv.get('reason') or 'bỏ qua'}"))
    elif mv.get("results") and not nguon:
        dong.append(
            _khong_so(
                ten_mv,
                "SPSS thiếu kết quả GENLIN (hiệu chỉnh cụm) — không so với mô hình KHÔNG hiệu chỉnh cụm"
                if cum
                else "SPSS thiếu bảng hệ số (xem nhật ký chạy)",
            )
        )
    else:
        ty_so = "OR_adj" in (mv.get("results") or [{}])[0] or co_thu_tu
        for r in mv.get("results") or []:
            v = r.get("variable")
            uoc = r.get("OR_adj", r.get("beta"))
            sp = (nguon or {}).get("he_so", {}).get(v)
            if sp is None:
                dong.append(
                    _khong_so(
                        f"{ten_mv} — {v}",
                        "SPSS không có hệ số cùng tên (biến phân loại mã hoá khác?)",
                        py={"uoc_luong": uoc},
                    )
                )
                continue
            sp_so = {"uoc_luong": sp["uoc_luong"], "ci": sp["ci"], "p": sp["p"]}
            so_cum_mv = int((mv.get("cluster") or {}).get("so_cum") or 0)
            if cum and co_thu_tu:  # 23/11/2026: GEE thứ tự — bánh mì Fisher CR0 + z ⇒ quy đổi theo SE Python ghi
                qd = quy_doi_thu_tu_cum(sp_so, r, so_cum_mv)
                ghi_qd = GHI_CHU_THU_TU_CUM
            else:
                qd = (quy_doi_cr0_cr1(sp_so, so_cum_mv, int(mv.get("n") or 0), len(mv.get("results") or []) + 1,
                                      ty_so) if cum else None)
                ghi_qd = GHI_CHU_CR0_CR1
            dong.append(
                so_mot(
                    f"{ten_mv} ({mv.get('model', '?')}) — {v}",
                    {"uoc_luong": uoc, "ci": r.get("CI_95"), "p": r.get("p")},
                    qd or sp_so,
                    phuong_phap_khac=(
                        pp_dk
                        if pp_dk
                        else None
                        if qd is not None
                        else "hiệu chỉnh cụm: GEE robust (SPSS) ≠ sandwich có hiệu chỉnh mẫu nhỏ (Python) — tóm tắt "
                        "thiếu số để quy đổi (chạy lại run_stats_analysis bản ≥ 23/11/2026)"
                        if cum
                        else "statsmodels lấy SE từ Hessian xấp xỉ"
                        if mv.get("model") == "ordinal_logit_po"
                        else None
                    ),
                    ty_so=ty_so,
                    lam_tron=LAM_TRON["ty_so" if ty_so else "beta"],
                )
            )
            if qd is not None:
                dong[-1]["ghi_chu"] = " · ".join(x for x in (dong[-1]["ghi_chu"], ghi_qd) if x)
                dong[-1]["spss_goc"] = sp_so
    if mv.get("model") == "logistic_dk":
        nguon_tho = (kq.get("da_bien_tho") or {}).get("he_so") or {}
        for r in mv.get("crude") or []:
            v, sp = r.get("variable"), nguon_tho.get(r.get("variable"))
            ten_tho = f"Logistic có điều kiện theo bộ ghép — OR thô (chỉ phơi nhiễm) — {v}"
            if sp is None:
                dong.append(_khong_so(ten_tho, "SPSS không có hệ số thô cùng tên (xem nhật ký chạy)",
                                      py={"uoc_luong": r.get("OR_adj")}))
                continue
            dong.append(so_mot(ten_tho, {"uoc_luong": r.get("OR_adj"), "ci": r.get("CI_95"), "p": r.get("p")},
                               {"uoc_luong": sp["uoc_luong"], "ci": sp["ci"], "p": sp["p"]}, phuong_phap_khac=pp_dk,
                               ty_so=True, lam_tron=LAM_TRON["ty_so"]))
    pr = tom.get("poisson_pr")
    if pr is not None:
        from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

        do = ten_ty_so(pr)
        if pr.get("error"):
            dong.append(_khong_so(f"Poisson vững ({do})", f"Python lỗi: {pr['error']}"))
        for nhan, ds, khoa_py, khoa_sp in (
                (f"{do} thô", pr.get("tho") or [], "PR", "poisson_tho"),
                (f"{do} hiệu chỉnh", pr.get("results") or [], "PR_adj", "poisson_hieu_chinh")):
            nguon_pr = (kq.get(khoa_sp) or {}).get("he_so") or {}
            for r in ds:
                v, sp = r.get("variable"), nguon_pr.get(r.get("variable"))
                if sp is None:
                    dong.append(_khong_so(f"Poisson — {nhan} — {v}", "SPSS không có hệ số cùng tên",
                                          py={"uoc_luong": r.get(khoa_py)}))  # fmt: skip
                    continue
                pr_cum = pr.get("cov_type") == "cluster"
                sp_so = {"uoc_luong": sp["uoc_luong"], "ci": sp["ci"], "p": sp["p"]}
                ghi_qd = None
                if pr_cum:  # K = số tham số của CHÍNH mô hình (PR thô: nhóm biến của v; hiệu chỉnh: mọi biến) + hằng số
                    nb = pr.get("nhom_bien") or {}
                    k = (1 + (len(next((ds for ds in nb.values() if v in ds), [v])) if khoa_py == "PR"
                              else len(pr.get("results") or [])))
                    qd = quy_doi_cr0_cr1(sp_so, int((pr.get("cluster") or {}).get("so_cum") or 0),
                                         int(pr.get("n") or 0), k, True)
                    if qd is not None:
                        sp_so, ghi_qd = qd, GHI_CHU_CR0_CR1
                dong.append(
                    so_mot(
                        f"Poisson {'theo cụm' if pr_cum else 'HC0'} — {nhan} — {v}",
                        {"uoc_luong": r.get(khoa_py), "ci": r.get("CI_95"), "p": r.get("p")},
                        sp_so,
                        phuong_phap_khac=(None if ghi_qd or not pr_cum
                                          else "hiệu chỉnh cụm: GEE robust (SPSS) ≠ sandwich CR1 + t(G−1) (Python) — "
                                               "thiếu N/G để quy đổi"),
                        ty_so=True,
                        lam_tron=LAM_TRON["ty_so"],
                    )
                )
                if ghi_qd:
                    dong[-1]["ghi_chu"] = " · ".join(x for x in (dong[-1]["ghi_chu"], ghi_qd) if x)
                    dong[-1]["spss_goc"] = {"uoc_luong": sp["uoc_luong"], "ci": sp["ci"], "p": sp["p"]}
    sv = tom.get("survival") or {}
    nhom = (tom.get("dac_ta_phan_tich") or {}).get("group")
    if sv.get("error"):
        dong.append(_khong_so("Cox", f"Python lỗi: {sv['error']}"))
    # 24/12/2026: COXREG không có phương sai sandwich ⇒ phân tích theo cụm chỉ so HR; KTC và p đã so ở R (coxph cluster)
    cox_vung = bool(sv.get("cum"))
    ghi_vung = "SPSS COXREG không có phương sai theo cụm: chỉ so HR, KTC và p so ở R" if cox_vung else ""

    def _sp_cox(x: dict) -> dict:
        return {"uoc_luong": x["uoc_luong"], "ci": None if cox_vung else x["ci"], "p": None if cox_vung else x["p"]}

    def _them_ghi(d: dict) -> dict:
        return {**d, "ghi_chu": " · ".join(x for x in (d["ghi_chu"], ghi_vung) if x)}
    for khoa_py, khoa_sp, nhan in (("crude", "song_con_tho", "thô"), ("adjusted", "song_con_hieu_chinh", "hiệu chỉnh")):
        r = sv.get(khoa_py) or {}
        # 23/12/2026: SAP định trước Breslow ⇒ hai phần mềm CÙNG cách xử lý trùng thời điểm, lệch là lệch thật
        khac = None if sv.get("trung_thoi_diem") == "breslow" else "thời điểm trùng: Breslow (SPSS) ≠ Efron (lifelines)"
        for c in r.get("cap") or []:  # mô hình Cox chung: từng cặp nhóm
            ten_cap = f"Cox chung — HR {nhan} ({nhom}: {c['nhom']} so với {c['chuan']})"
            sp = next((x for x in (kq.get(khoa_sp) or {}).get("cap") or []
                       if (x["nhom"], x["chuan"]) == (c["nhom"], c["chuan"])), None)
            dong.append(_them_ghi(so_mot(
                ten_cap, {"uoc_luong": c.get("HR"), "ci": c.get("CI_95"), "p": c.get("p")}, _sp_cox(sp),
                phuong_phap_khac=khac, ty_so=True, lam_tron=LAM_TRON["ty_so"])) if sp else
                        _khong_so(ten_cap, "SPSS thiếu HR của cặp này", py={"uoc_luong": c.get("HR")}))
        sp = ((kq.get(khoa_sp) or {}).get("he_so") or {}).get(nhom) if nhom else None
        if r.get("HR") is None:
            continue
        if not sp:
            dong.append(_khong_so(f"Cox — HR {nhan} ({nhom})", "SPSS thiếu bảng Cox", py={"uoc_luong": r.get("HR")}))
            continue
        dong.append(_them_ghi(so_mot(
            f"Cox — HR {nhan} ({nhom})", {"uoc_luong": r.get("HR"), "ci": r.get("CI_95"), "p": r.get("p")},
            _sp_cox(sp), phuong_phap_khac=khac, ty_so=True, lam_tron=LAM_TRON["ty_so"])))
    dong += doi_chieu_ty_le(tom, kq)
    return dong


def lech_dac_ta(dt_spss: dict, dt_py: dict, tom: dict) -> list[str]:
    """Đặc tả SPSS đã chạy khác đặc tả Python ở đâu (rỗng = trùng)."""
    ra = []
    for k in ("outcome", "group", "time", "event", "cot_cum", "cum_thieu_ma", "loc", "nguong_ty_le"):
        if (dt_spss.get(k) or None) != (dt_py.get(k) or None):
            ra.append(f"{k}: SPSS {dt_spss.get(k)!r} · Python {dt_py.get(k)!r}")
    if (dt_spss.get("nhom_phan_loai") or None) != (dt_py.get("nhom_phan_loai") or None):
        ra.append(f"kiểu biến nhóm: SPSS {dt_spss.get('nhom_phan_loai')!r} · Python {dt_py.get('nhom_phan_loai')!r}")
    ra += [f"{k}: SPSS {dt_spss.get(k)!r} · Python {dt_py.get(k)!r}" for k, mac_dinh in CACH_TINH_COX
           if (dt_spss.get(k) or mac_dinh) != (dt_py.get(k) or mac_dinh)]
    if dt_py.get("ty_le") is not None and list(dt_spss.get("ty_le") or []) != list(dt_py.get("ty_le") or []):
        ra.append(f"ty_le: SPSS {dt_spss.get('ty_le')} · Python {dt_py.get('ty_le')}")
    if sorted(dt_spss.get("covariates") or []) != sorted(dt_py.get("covariates") or []):
        ra.append(f"covariates: SPSS {dt_spss.get('covariates')} · Python {dt_py.get('covariates')}")
    lo_s, lo_p = dt_spss.get("outcome_type"), dt_py.get("outcome_type")
    if lo_s not in (None, "auto") and lo_p not in (None, "auto") and lo_s != lo_p:
        ra.append(f"outcome_type: SPSS {lo_s} · Python {lo_p}")
    dv_p = dt_py.get("don_vi_phoi_nhiem")
    if dv_p is None:
        dv_p = ((tom.get("ordinal") or {}).get("don_vi_phoi_nhiem") or {}).get("don_vi")
    if (dt_spss.get("don_vi_phoi_nhiem") or None) != (dv_p or None):
        ra.append(f"don_vi_phoi_nhiem: SPSS {dt_spss.get('don_vi_phoi_nhiem')} · Python {dv_p}")
    return ra


def _fmt(x) -> str:
    if x is None:
        return "—"
    if isinstance(x, (list, tuple)):
        return "–".join(_fmt(v) for v in x)
    return f"{x:.4g}" if isinstance(x, float) else str(x)


def lenh_doi_chieu(args) -> int:
    d = thu_muc_de_tai(args.study)
    tom = _doc_json(d / f"{args.gate}_analysis_summary.json")
    kq = _doc_json(d / f"{args.gate}_spss_ket_qua.json")
    if not tom:
        raise KhongDoDuoc(f"chưa có {args.gate}_analysis_summary.json (chạy run_stats_analysis.py trước)")
    if not kq:
        raise KhongDoDuoc(f"chưa có {args.gate}_spss_ket_qua.json (chạy `cau_noi_spss.py chay` trước)")
    # Chuỗi SHA-256 bắt buộc (rà độc lập 14/11/2026: bản cũ bỏ qua khi thiếu khoá, và không so kết quả SPSS với .sav
    # hiện tại ⇒ lượt `chay` hỏng sau khi khoá lại vẫn để doi-chieu so kết quả SPSS CŨ với Python mới).
    sha_py = (tom.get("data_lock") or {}).get("sha256")
    if not sha_py:
        raise KhongDoDuoc(
            "tóm tắt Python không ghi SHA-256 dữ liệu khoá (data_lock.sha256) — không xác nhận được cùng dữ liệu"
        )
    man = them_bien_phai_sinh(args.study, _doc_manifest_sav(args.study), args.gate)
    if not kq.get("sha256_sav") or kq["sha256_sav"] != man.get("sha256_sav"):
        raise TuChoi(
            "kết quả SPSS không thuộc tệp .sav hiện tại (SHA-256 khác/thiếu) — chạy lại `cau_noi_spss.py chay`"
        )
    if man.get("sha256_nguon") != sha_py:
        raise TuChoi("SPSS và Python KHÔNG phân tích cùng một bộ dữ liệu khoá (SHA-256 nguồn khác) — xuất lại .sav")
    dt_py = tom.get("dac_ta_phan_tich")
    if not dt_py:
        raise KhongDoDuoc(
            "tóm tắt Python chưa có dac_ta_phan_tich — chạy lại run_stats_analysis.py (bản ≥ 14/11/2026) để so đặc tả"
        )
    lech = lech_dac_ta(kq.get("dac_ta") or {}, dt_py, tom)
    if lech:
        raise TuChoi(
            "đặc tả SPSS đã chạy KHÁC đặc tả Python — sinh lại cú pháp (cu-phap) rồi chạy lại:\n   "
            + "\n   ".join(lech)
        )
    dong = doi_chieu(tom, kq.get("ket_qua") or {})
    dt_sp = kq.get("dac_ta") or {}
    tin_cay_py = (
        tin_cay_python(man, {x["ten"]: x["muc"] for x in dt_sp.get("tin_cay") or []}) if dt_sp.get("tin_cay") else {}
    )
    dong_bs, thong_tin = doi_chieu_bo_sung(
        tom, kq.get("ket_qua") or {}, dt_sp, r=kq.get("r_tham_chieu"), tin_cay_py=tin_cay_py
    )
    if kq.get("bo_sung_loi"):
        dong_bs.insert(0, _khong_so("Phân tích bổ sung", f"SPSS lỗi ở tệp bổ sung: {kq['bo_sung_loi'][-200:]}"))
    dong += dong_bs
    dem = {k: sum(1 for x in dong if x["trang_thai"] == k) for k in ("khop", "lech_nho", "lech", "khong_so_duoc")}
    ket = {
        "study": args.study,
        "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
        "nguong": {
            "khop_uoc_luong": "≤ 0,2 % SE (thang log cho OR/HR) + nửa đơn vị làm tròn của Python",
            "khop_ci": "≤ 1 % SE + nửa đơn vị làm tròn",
            "lech_nho": "khác phương pháp đã biết và ước lượng lệch ≤ 10 % SE",
            "p_tuyet_doi": TOL_P,
        },
        "spss_phien_ban": kq.get("spss_phien_ban"),
        "dem": dem,
        "dong": dong,
        "thong_tin": thong_tin,
        "r_phien_ban": (kq.get("r_tham_chieu") or {}).get("phien_ban_r"),
        "disclaimer": CAN_KIEM,
    }
    (d / f"{args.gate}_spss_doi_chieu.json").write_text(
        json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
    )
    ky = {
        "khop": "✓ khớp",
        "lech_nho": "⚠ lệch nhỏ (khác phương pháp)",
        "lech": "✗ LỆCH",
        "khong_so_duoc": "⚪ không so được",
    }
    md = [
        f"# Đối chiếu SPSS ↔ Python — {args.study}",
        "",
        f"SPSS {kq.get('spss_phien_ban') or '?'} · {ket['luc']} · ngưỡng khớp: ước lượng ≤ 0,2 % SE (OR/HR so trên "
        f"thang log), KTC ≤ 1 % SE, cộng nửa đơn vị làm tròn của Python; p ±{TOL_P} (hai bên < 0,001 coi là khớp; khác "
        "phía 0,05 thì không khớp). «Lệch nhỏ»: khác phương pháp đã biết, ước lượng lệch ≤ 10 % SE.",
        "",
        f"Tổng: {dem['khop']} khớp · {dem['lech_nho']} lệch nhỏ · {dem['lech']} lệch · "
        f"{dem['khong_so_duoc']} không so được.",
        "",
        "| Mục | Tham chiếu: Python, hoặc R ở dòng ghi «tham chiếu R»/«R …» (ước lượng · KTC 95% · p) "
        "| SPSS (ước lượng · KTC 95% · p) | Kết quả | Ghi chú |",
        "|---|---|---|---|---|",
    ]
    for x in dong:
        py, sp = x.get("python") or {}, x.get("spss") or {}
        md.append(
            f"| {x['muc']} | {_fmt(py.get('uoc_luong'))} · {_fmt(py.get('ci'))} · {_fmt(py.get('p'))} | "
            f"{_fmt(sp.get('uoc_luong'))} · {_fmt(sp.get('ci'))} · {_fmt(sp.get('p'))} | "
            f"{ky[x['trang_thai']]} | {x['ghi_chu']} |"
        )
    if thong_tin:
        md += ["", "Thông tin thêm (không so tự động):", "", *[f"- {x}" for x in thong_tin]]
    if ket["r_phien_ban"]:
        md += ["", f"Tham chiếu R: {ket['r_phien_ban']} — chạy trên CÙNG tệp .sav (haven, mã thiếu người dùng ⇒ NA)."]
    md += [
        "",
        "Đối chiếu bằng phần mềm thứ hai là KIỂM CHÉO kỹ thuật — không thay thống kê viên, "
        "không đổi trạng thái cổng G6.",
        "",
        CAN_KIEM,
        "",
    ]
    (d / f"{args.gate}_spss_doi_chieu.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print("\n".join(md[4:5]))
    print(f"✓ {d / (args.gate + '_spss_doi_chieu.md')}")
    if dem["lech"]:
        return MA_LECH
    return MA_OK if (dem["khop"] + dem["lech_nho"]) else MA_KHONG_DO


# ───────────────────────────── phân tích BỔ SUNG (mở rộng 14/11/2026) ─────────────────────────────
#
# Bác sĩ chọn 14/11/2026: (1) mô hình hỗn hợp intercept ngẫu nhiên theo cụm — SAP C1a lấy làm phân tích CHÍNH khi < 15
# cụm; (2) Complex Samples có trọng số hậu phân tầng; (3) RELIABILITY (Cronbach α); (4) kiểm giả định tỷ lệ odds tại
# từng ngưỡng; (5) tự sinh .sps cùng script R ở run_g6_auto.py. Các khối này nằm trong tệp cú pháp RIÊNG
# `<mã>_phan_tich_bo_sung.sps`, chạy SAU phân tích chính: một khối hỏng (vd GENLINMIXED không hội tụ) không làm mất
# phần đối chiếu chính.
#
# Tham chiếu của từng khối: (1)(2) là phân tích mà G6 chỉ có dạng script R (ordinal::clmm / lme4::glmer, survey) —
# công cụ chạy R TRÊN CÙNG tệp .sav (haven, mã thiếu người dùng ⇒ NA) để có số tham chiếu; (3) công cụ tin cậy của hệ
# `kiem_tin_cay_thang_do.py`; (4) bảng OR theo ngưỡng của `run_stats_analysis.ordinal_model`.
#
# Đo thật 14/11/2026 (SPSS 31.0.1, R 4.6.2, dữ liệu giả 400 ca, 10 cụm): CSORDINAL/CSDESCRIPTIVES trùng svyolr/svymean
# (trọng số cố định) tới 5 chữ số, KỂ CẢ SE và DEFF; PLUM trùng MASS::polr; GENLINMIXED (giả khả dĩ tuyến tính hoá) lệch
# clmm (Laplace) ~2 % SE; GENLINMIXED nhị phân cần REFERENCE=<mã thấp> để mô hình hoá P(mã cao) như glmer. GENLINMIXED
# chỉ ra bảng qua OMS khi `SET MDISPLAY=TABLES` (mặc định là Model Viewer). Biến số mức NOMINAL bị GENLINMIXED coi là
# YẾU TỐ (mức cuối làm tham chiếu) — Python coi là biến số ⇒ cú pháp tạm đặt mọi biến dự báo dạng số về SCALE.

TEP_HAM_TRONG_SO = "ham_trong_so.R"


def _ten_g_mh(man: dict, g: str, dv) -> str:
    """Tên biến phơi nhiễm đã chia đơn vị — CÙNG luật với cu_phap_phan_tich (hai tệp cú pháp dùng chung tên)."""
    g_mh = chuan_ten(f"{g}_dv")
    while g_mh.upper() in {b["ten"].upper() for b in man["bien"]}:
        g_mh = chuan_ten(g_mh + "_")
    return g_mh


def _so_r(x: float) -> str:
    """Số in như `sprintf("%s", x)` của R cho mã ô (1 ⇒ «1», 1.5 ⇒ «1.5») — nhãn tầng phải trùng nhãn 04a."""
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def _gia_tri_ma(v: str | None, thieu: set[str]) -> float | None:
    v = (v or "").strip()
    if v == "" or v in thieu:
        return None
    return _so(v)


def tinh_tang_trong_so(csv_p: Path, ts: dict, his_p: Path, ma_thieu_cot: dict[str, set[str]]) -> dict:
    """Bản Python của `bang_tang` + `gop_tang_nho` + `bang_kich_hoat` (04a_ham_trong_so.R, g6_trong_so_survey.py).

    Cùng quy tắc: nₕ đếm trên MỌI phiếu có đủ ngày + khung (NA bị bỏ như table() của R); ô có phiếu mà HIS không có
    lượt khám ⇒ dừng; tầng nₕ < n_toi_thieu gộp với khung giờ liền kề CÙNG NGÀY, chưa có thì cùng khung giờ của ngày
    liền kề; chọn tầng nhỏ nhất (nₕ rồi nhãn) để gộp trước, gộp vào tầng liền kề có nₕ nhỏ nhất. doi-chieu so kết quả
    này với chính hàm R (04a) ⇒ hai bản của cùng thuật toán phải cho cùng bảng tầng."""
    bn, bk = ts.get("bien_ngay"), ts.get("bien_khung")
    if not bn or not bk:
        raise TuChoi("trọng số: SAP/dictionary chưa cho tên biến ngày/khung giờ (G6_checkpoint.trong_so)")
    dem: dict[tuple[float, float], int] = {}
    thieu_tang = 0
    with open(csv_p, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            a = _gia_tri_ma(r.get(bn), ma_thieu_cot.get(bn, set()))
            b = _gia_tri_ma(r.get(bk), ma_thieu_cot.get(bk, set()))
            if a is None or b is None:
                kc = _gia_tri_ma(r.get(ts.get("ket_cuc") or ""), ma_thieu_cot.get(ts.get("ket_cuc") or "", set()))
                thieu_tang += kc is not None
                continue
            dem[(a, b)] = dem.get((a, b), 0) + 1
    if not his_p.exists():
        raise KhongDoDuoc(f"CHƯA CÓ SỐ LIỆU HIS: {his_p} — PI cung cấp Nₕ theo ô ngày × khung giờ (SAP §4)")
    his: dict[tuple[float, float], float] = {}
    with open(his_p, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            a, b, nh = _so(r.get(bn) or ""), _so(r.get(bk) or ""), _so(r.get("N_h") or "")
            if a is None or b is None:
                raise TuChoi(f"bảng Nₕ HIS: mã ngày/khung phải là số ({r.get(bn)!r}, {r.get(bk)!r})")
            if (a, b) in his:
                raise TuChoi("bảng Nₕ HIS có ô ngày × khung giờ bị trùng")
            his[(a, b)] = nh if nh is not None else float("nan")
    o_lech = [k for k, n in dem.items() if n > 0 and not (his.get(k, float("nan")) > 0)]
    if o_lech:
        raise TuChoi(
            "có phiếu ở ô không có lượt khám trong bảng Nₕ HIS: "
            + ", ".join(f"{_so_r(a)}×{_so_r(b)}" for a, b in sorted(o_lech))
        )
    o = sorted(
        ({"ngay": a, "khung": b, "nhom": f"N{_so_r(a)}_K{_so_r(b)}", "n_h": dem.get((a, b), 0), "N_h": nh}
         for (a, b), nh in his.items() if nh > 0),
        key=lambda x: (x["ngay"], x["khung"]),
    )  # fmt: skip
    so_o = len(o)

    def tong() -> dict[str, list[float]]:
        t: dict[str, list[float]] = {}
        for x in o:
            t.setdefault(x["nhom"], [0, 0.0])
            t[x["nhom"]][0] += x["n_h"]
            t[x["nhom"]][1] += x["N_h"]
        return t

    def ke(g: str, cap: int) -> set[str]:
        cua_g = [x for x in o if x["nhom"] == g]
        ra = set()
        for x in o:
            if x["nhom"] == g:
                continue
            for y in cua_g:
                if (cap == 1 and y["ngay"] == x["ngay"] and abs(y["khung"] - x["khung"]) == 1) or (
                    cap == 2 and y["khung"] == x["khung"] and abs(y["ngay"] - x["ngay"]) == 1
                ):
                    ra.add(x["nhom"])
        return ra

    n_min = ts.get("n_toi_thieu")
    if n_min is None:
        raise TuChoi("trọng số: SAP chưa cho ngưỡng gộp tầng nₕ")
    nhat_ky = []
    while True:
        t = tong()
        nho = sorted(((v[0], g) for g, v in t.items() if v[0] < n_min))
        if not nho or len(t) == 1:
            break
        n_g, g = nho[0]
        ung, cap = ke(g, 1), 1
        if not ung:
            ung, cap = ke(g, 2), 2
        if not ung:
            raise TuChoi(f"không gộp được tầng {g} (không có ô liền kề theo quy tắc SAP §4)")
        dich = sorted((t[u][0], u) for u in ung)[0][1]
        nhat_ky.append(
            f"gộp {g} (nₕ={int(n_g)}) vào {dich} — "
            + ("khung giờ liền kề cùng ngày" if cap == 1 else "cùng khung giờ, ngày liền kề")
        )
        for x in o:
            if x["nhom"] == g:
                x["nhom"] = dich
    t = tong()
    n, N = sum(v[0] for v in t.values()), sum(v[1] for v in t.values())
    tang = []
    for g in sorted(t):
        nh, Nh = t[g]
        ty = (nh / n) / (Nh / N) if n and N else float("nan")
        tang.append({"nhom": g, "n_h": nh, "N_h": Nh, "lech": abs(ty - 1)})
    nguong = ts.get("nguong_lech")
    lech_max = max((x["lech"] for x in tang), default=float("nan"))
    return {
        "o": [{k: x[k] for k in ("ngay", "khung", "nhom", "N_h")} for x in o],
        "tang": tang,
        "nhat_ky": nhat_ky,
        "so_o_truoc_gop": so_o,
        "so_tang_sau_gop": len(tang),
        "lech_max": lech_max,
        "kich_hoat": bool(nguong is not None and any(x["lech"] > nguong for x in tang)),
        "phieu_co_ket_cuc_thieu_tang": thieu_tang,
        "sha256_his": sha256_tep(his_p),
    }


def cu_phap_bo_sung(
    study: str, man: dict, dt: dict, thu_muc_kq: Path, *, sav: Path | str | None = None
) -> tuple[str, list[str], dict]:
    """Cú pháp `<mã>_phan_tich_bo_sung.sps` (rỗng nếu không có khối nào áp dụng). Trả (cú pháp, cảnh báo, phụ)."""
    bien = {b["cot"]: b for b in man["bien"]}
    so = {b["ten"]: b["so"] for b in man["bien"]}
    canh_bao: list[str] = []
    phu: dict = {}

    def ten(cot: str | None) -> str | None:
        if not cot:
            return None
        if cot not in bien:
            raise TuChoi(f"biến «{cot}» không có trong .sav của {study}")
        return bien[cot]["ten"]

    trung = sorted(b["ten"] for b in man["bien"] if b["ten"].upper().startswith("EBM_"))
    if trung:
        raise TuChoi(f"biến trong .sav trùng tiền tố biến tạm của cầu nối (ebm_…): {', '.join(trung)} — đổi tên trước")
    y, g, cum = ten(dt.get("outcome")), ten(dt.get("group")), ten(dt.get("cot_cum"))
    cum, lenh_cum = cum_rieng_spss(cum, dt, so)
    cov = [ten(c) for c in (dt.get("covariates_mo_hinh") or dt.get("covariates") or [])]
    loai = dt.get("outcome_type") or "auto"
    muc_y = bien[dt["outcome"]].get("muc") if y else None
    if y and loai == "auto":
        loai = "binary" if (muc_y is not None and len(muc_y) == 2) else "continuous"
    dv = dt.get("don_vi_phoi_nhiem")
    dau = [
        _chu_thich(
            "Sinh bởi tools/cau_noi_spss.py cu-phap — phân tích BỔ SUNG (chạy sau phân tích chính). Cần bác sĩ kiểm."
        ),
        "SET OLANG=ENGLISH TVARS=NAMES TNUMBERS=VALUES.",
        "SET MDISPLAY=TABLES.",
        f"GET FILE={dd_spss(sav or man['sav'])}.",
        *([man["khoi_phai_sinh"].rstrip("\n")] if man.get("khoi_phai_sinh") else []),
        *([man["khoi_loc"].rstrip("\n")] if man.get("khoi_loc") else []),
        *([man["khoi_bien_gia"]] if man.get("khoi_bien_gia") else []),
        *lenh_cum,
        f"OMS /SELECT ALL /DESTINATION FORMAT=SPV OUTFILE={dd_spss(thu_muc_kq / (study + '_phan_tich_bo_sung.spv'))}"
        " /TAG='ebm_spv_bs'.",
    ]
    dong: list[str] = []
    g_mh = g
    if dv and g and loai == "ordinal" and so.get(g):
        g_mh = _ten_g_mh(man, g, dv)
        dong.append(f"COMPUTE {g_mh} = {g} / {dv:g}.")
        so = {**so, g_mh: True}

    def khoi(tag: str, lenh: list[str]):
        dong.append(
            f"OMS /SELECT TABLES /DESTINATION FORMAT=OXML OUTFILE={dd_spss(thu_muc_kq / ('oms_' + tag + '.xml'))}"
            f" /TAG='{tag}'."
        )
        dong.extend(lenh)
        dong.append(f"OMSEND TAG='{tag}'.")

    nhom_mh = [ten(x) for x in nhom_mo_hinh(dt)] if dt.get("nhom_phan_loai") else [g_mh if loai == "ordinal" else g]
    pred = (nhom_mh if g else []) + cov
    so_pred = [v for v in pred if so.get(v)]
    chu_pred = [v for v in pred if not so.get(v)]

    # (4) Giả định tỷ lệ odds: logistic nhị phân tại TỪNG ngưỡng Y > k — cùng phép của ordinal_model (Python)
    if y and g and loai == "ordinal" and dt.get("kiem_po", True):
        muc = sorted((_so(m) for m in muc_y or [] if _so(m) is not None)) if muc_y else []
        if len(muc) >= 3:
            ds = []
            for i, k in enumerate(muc[:-1], 1):
                v = chuan_ten(f"ebm_po{i}")
                ds.append({"i": i, "k": k, "ten": v})
                dong.append(f"COMPUTE {v} = ({y} > {k:g}).")
                cat = [f"  /CATEGORICAL={goi_ds(chu_pred)}"] + [f"  /CONTRAST({c})=Indicator(1)" for c in chu_pred]
                khoi(
                    f"po_nguong_{i}",
                    [
                        f"LOGISTIC REGRESSION VARIABLES {v}",
                        f"  /METHOD=ENTER {goi_ds(pred)}",
                        *(cat if chu_pred else []),
                        "  /PRINT=CI(95) /CRITERIA=ITERATE(50) CUT(.5).",
                    ],
                )
            phu["po_nguong"] = ds
        else:
            canh_bao.append("giả định tỷ lệ odds: kết cục thứ tự cần ≥ 3 mức đọc được trong .sav — bỏ qua")

    # (1) Mô hình hỗn hợp: intercept ngẫu nhiên theo cụm (GENLINMIXED) — SAP C1a: phân tích CHÍNH khi < 15 cụm
    if dt.get("nhom_phan_loai") and ((cum and dt.get("hon_hop", True)) or dt.get("trong_so")):
        # 23/12/2026: hai mô hình này nhận MỘT cột phơi nhiễm — đưa mã nhóm vào như một số là đúng lỗi đang chặn
        canh_bao.append(f"biến nhóm {g} là phân loại từ ba mức — bỏ mô hình hỗn hợp và mô hình thứ tự có trọng số (hai "
                        "mô hình này chỉ nhận một hệ số phơi nhiễm)")
    if y and g and cum and loai in ("ordinal", "binary") and dt.get("hon_hop", True) and not dt.get("nhom_phan_loai"):
        tuy_chon = "DISTRIBUTION=MULTINOMIAL LINK=LOGIT"
        if loai == "binary":
            ma0 = sorted(muc_y or [], key=lambda m: (_so(m) is None, _so(m) or 0, m))
            if not so.get(y) or not ma0:
                canh_bao.append("mô hình hỗn hợp: kết cục nhị phân cần mã số đọc được — bỏ qua GENLINMIXED")
                tuy_chon = ""
            else:
                tuy_chon = f"REFERENCE={ma0[0]} DISTRIBUTION=BINOMIAL LINK=LOGIT"
        if tuy_chon:
            muc_do = [f"VARIABLE LEVEL {y} ({'ORDINAL' if loai == 'ordinal' else 'NOMINAL'})", f"/{cum} (NOMINAL)"]
            if so_pred:
                muc_do.append(f"/{goi_ds(so_pred)} (SCALE)")
            khoi(
                "da_bien_hon_hop",
                [
                    "\n  ".join(muc_do) + ".",
                    "GENLINMIXED",
                    f"  /DATA_STRUCTURE SUBJECTS={cum}",
                    f"  /FIELDS TARGET={y} TRIALS=NONE OFFSET=NONE",
                    f"  /TARGET_OPTIONS {tuy_chon}",
                    f"  /FIXED EFFECTS={goi_ds(pred)}\n    USE_INTERCEPT=TRUE",
                    f"  /RANDOM USE_INTERCEPT=TRUE SUBJECTS={cum} COVARIANCE_TYPE=VARIANCE_COMPONENTS",
                    "  /BUILD_OPTIONS TARGET_CATEGORY_ORDER=ASCENDING INPUTS_CATEGORY_ORDER=ASCENDING"
                    " MAX_ITERATIONS=100\n    CONFIDENCE_LEVEL=95 DF_METHOD=RESIDUAL COVB=MODEL.",
                ],
            )
            phu["hon_hop"] = {"loai": loai}
            canh_bao.append(
                "Mô hình hỗn hợp: GENLINMIXED chỉ ước lượng bằng giả khả dĩ phần dư (RSPL) ⇒ tham chiếu R dùng "
                "đúng RSPL và phải KHỚP; bản Laplace của phân tích chính (clmm/glmer) in kèm, không so với SPSS"
            )

    # (2) Complex Samples: trọng số hậu phân tầng theo SAP §4 (tầng đã gộp tính sẵn — dt["trong_so_tang"])
    ts, tang = dt.get("trong_so") or {}, dt.get("trong_so_tang") or {}
    if ts and tang:
        bn, bk, kc = ten(ts["bien_ngay"]), ten(ts["bien_khung"]), ten(ts["ket_cuc"])
        cum_ts = ten(ts.get("bien_cum"))
        if not (so.get(bn) and so.get(bk) and so.get(kc)) or not cum_ts:
            raise TuChoi("trọng số: biến ngày/khung giờ/kết cục phải là biến số và phải có biến cụm (SAP §4)")
        nhom = sorted({x["nhom"] for x in tang["o"]})
        so_tang = {nh: i for i, nh in enumerate(nhom, 1)}
        lenh = ["COMPUTE ebm_tang = $SYSMIS."]
        lenh += [
            f"IF ({bn} = {_so_r(x['ngay'])} AND {bk} = {_so_r(x['khung'])}) ebm_tang = {so_tang[x['nhom']]}."
            for x in tang["o"]
        ]
        lenh.append("COMPUTE ebm_n_tong_the = $SYSMIS.")
        lenh += [f"IF (ebm_tang = {so_tang[t_['nhom']]}) ebm_n_tong_the = {t_['N_h']:g}." for t_ in tang["tang"]]
        lenh += [
            f"COMPUTE ebm_co_kq = NOT MISSING({kc}).",
            "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES OVERWRITE=YES /BREAK=ebm_tang /ebm_n_mau = SUM(ebm_co_kq).",
            # postStratify của R cho mỗi phiếu có kết cục trọng số Nₕ / nₕ (nₕ đếm trên phiếu CÓ kết cục). Tên biến
            # SPSS KHÔNG phân biệt hoa/thường — bản thử đầu dùng ebm_Nh + ebm_nh (cùng một biến) ⇒ mọi trọng số = 1.
            "COMPUTE ebm_w = ebm_n_tong_the / ebm_n_mau.",
            f"COMPUTE ebm_hl = ({kc} >= {ts['nguong_hai_long']:g}).",
            f"CSPLAN ANALYSIS /PLAN FILE={dd_spss(thu_muc_kq / 'trong_so.csaplan')}",
            f"  /PLANVARS ANALYSISWEIGHT=ebm_w /DESIGN CLUSTER={cum_ts} /ESTIMATOR TYPE=WR.",
        ]
        dong.extend(lenh)
        khoi(
            "trong_so_ty_le",
            [
                f"CSDESCRIPTIVES /PLAN FILE={dd_spss(thu_muc_kq / 'trong_so.csaplan')}",
                "  /SUMMARY VARIABLES=ebm_hl /MEAN /STATISTICS SE CIN(95) DEFF COUNT.",
            ],
        )
        phu["trong_so"] = {"so_tang": so_tang}
        pn = ten(ts.get("phoi_nhiem")) if ts.get("chay_svyolr") else None
        if pn:
            if not so.get(pn):
                raise TuChoi(f"trọng số: phơi nhiễm {pn} của svyolr phải là biến số")
            hb = [ten(c) for c in ts.get("hiep_bien") or []]
            dong.append(f"COMPUTE ebm_pn = {pn} / {float(ts.get('don_vi_phoi_nhiem') or 1):g}.")
            wi = ["ebm_pn"] + [v for v in hb if so.get(v)]
            by = [v for v in hb if not so.get(v)]
            khoi(
                "trong_so_thu_tu",
                [
                    f"CSORDINAL {kc}" + (f" BY {goi_ds(by)}" if by else "") + f"\n    WITH {goi_ds(wi)}",
                    f"  /PLAN FILE={dd_spss(thu_muc_kq / 'trong_so.csaplan')}",
                    "  /LINK FUNCTION=LOGIT /STATISTICS PARAMETER EXP SE CINTERVAL TTEST /PRINT SUMMARY.",
                ],
            )
            phu["trong_so"]["phoi_nhiem"] = ts.get("phoi_nhiem")
        canh_bao.append(
            "Trọng số: SPSS Complex Samples coi trọng số là CỐ ĐỊNH; R postStratify hiệu chỉnh theo tổng thể ⇒ ước "
            "lượng trùng, SE/KTC khác (so cả với R trọng số cố định — phải khớp)"
        )
    elif ts and not tang:
        canh_bao.append("trọng số: chưa tính được bảng tầng (thiếu số liệu HIS?) — bỏ khối Complex Samples")

    # (3) Độ tin cậy thang đo (Cronbach α + KTC Feldt qua ICC nhất quán, trung bình k mục)
    for i, (tn, cot_td) in enumerate((dt.get("thang_do") or {}).items(), 1):
        muc_td = [ten(c) for c in cot_td]
        chu = [c for c, v in zip(cot_td, muc_td) if not so.get(v)]
        if chu:
            raise TuChoi(f"thang đo «{tn}»: mục không phải biến số trong .sav: {', '.join(chu)}")
        if len(muc_td) < 2:
            raise TuChoi(f"thang đo «{tn}» cần ít nhất 2 mục")
        khoi(
            f"tin_cay_{i}",
            [
                f"RELIABILITY /VARIABLES={goi_ds(muc_td)}",
                f"  /SCALE({chuoi_spss(tn)}) ALL /MODEL=ALPHA /SUMMARY=TOTAL",
                "  /ICC=MODEL(MIXED) TYPE(CONSISTENCY) CIN=95 TESTVAL=0.",
            ],
        )
        phu.setdefault("tin_cay", []).append({"i": i, "ten": tn, "muc": list(cot_td)})

    if not dong or not any(x.startswith("OMSEND") for x in dong):
        return "", canh_bao, phu
    return ngat_dong_dai("\n".join(dau + dong + ["OMSEND TAG='ebm_spv_bs'.", ""])), canh_bao, phu


def doc_ket_qua_bo_sung(thu_muc_kq: Path, dt: dict, man: dict) -> dict:
    """Đọc OXML của các khối bổ sung (+ bảng Test of Parallel Lines của PLUM ở phân tích chính)."""
    nguoc = {b["ten"]: b["cot"] for b in man["bien"]}
    if dt.get("ten_phoi_nhiem_mo_hinh") and dt.get("group"):
        nguoc[dt["ten_phoi_nhiem_mo_hinh"]] = dt["group"]
    ts = dt.get("trong_so") or {}
    if ts.get("phoi_nhiem"):
        nguoc["ebm_pn"] = ts["phoi_nhiem"]
    ra: dict = {}

    def bang(tag: str, *loai: str) -> list[dict]:
        p = thu_muc_kq / f"oms_{tag}.xml"
        return [b for b in phang_oxml(p) if _chuan_bang(b["bang"]) in loai] if p.exists() else []

    def doi_ten(d: dict) -> dict:
        return {nguoc.get(k, k): v for k, v in d.items()}

    tp = bang("da_bien", "testofparallellines")
    if tp:
        for hang, cot in _hang_theo_bien(tp[-1]).items():
            if hang and hang[-1].lower().startswith("general"):
                ra["po_tparallel"] = {"chi2": _lay(cot, "chi-square"), "df": _lay(cot, r"^df$"), "p": _lay(cot, "sig")}
    for x in dt.get("po_nguong") or []:
        bs = bang(f"po_nguong_{x['i']}", "variablesintheequation")
        if bs:
            ra.setdefault("po_nguong", {})[f"{x['k']:g}"] = doi_ten(he_so(bs[-1], mu=True))
    bs = bang("da_bien_hon_hop", "fixedcoefficients")
    if bs:
        hs = doi_ten(he_so(bs[-1], mu=True))
        for v in hs.values():  # KTC Wald chuẩn từ SE (R cũng dùng z) — bảng SPSS dùng t bậc tự do phần dư
            if v.get("b") is not None and v.get("se"):
                v["ci"] = [math.exp(v["b"] - 1.959964 * v["se"]), math.exp(v["b"] + 1.959964 * v["se"])]
        ra["hon_hop"] = {"thang": "OR", "he_so": hs}
        cp = bang("da_bien_hon_hop", "covarianceparameters")
        if cp:
            for hang, cot in _hang_theo_bien(cp[-1]).items():
                if hang and "intercept" in hang[-1].lower():
                    ra["hon_hop"]["phuong_sai_ngau_nhien"] = _lay(cot, r"^Estimate$")
    us = bang("trong_so_ty_le", "univariatestatistics")
    if us:
        for hang, cot in _hang_theo_bien(us[-1]).items():
            if hang and hang[-1] == "ebm_hl":
                ra.setdefault("trong_so", {})["ty_le"] = {
                    "p": _lay(cot, r"^Estimate$"),
                    "se": _lay(cot, r"^Standard Error$"),
                    "deff": _lay(cot, r"^Design Effect$"),
                    "n": _lay(cot, r"^Unweighted Count$"),
                }
    pe = bang("trong_so_thu_tu", "parameterestimates")
    if pe:
        hs = doi_ten(he_so(pe[-1], mu=True))
        for v in hs.values():  # so với R trên thang z: KTC/p dựng lại từ SE (bảng SPSS dùng t, bậc tự do = số cụm − 1)
            if v.get("b") is not None and v.get("se"):
                v["ci"] = [math.exp(v["b"] - 1.959964 * v["se"]), math.exp(v["b"] + 1.959964 * v["se"])]
                v["p"] = math.erfc(abs(v["b"] / v["se"]) / math.sqrt(2))
        ra.setdefault("trong_so", {})["thu_tu"] = hs
    for x in dt.get("tin_cay") or []:
        p = thu_muc_kq / f"oms_tin_cay_{x['i']}.xml"
        if not p.exists():
            continue
        kq: dict = {"muc": {}}
        for b in phang_oxml(p):
            loai, hang_cot = _chuan_bang(b["bang"]), _hang_theo_bien(b)
            if loai == "reliabilitystatistics":
                for cot in hang_cot.values():
                    kq["alpha"] = _lay(cot, "cronbach")
            elif loai == "intraclasscorrelationcoefficient":
                for hang, cot in hang_cot.items():
                    if hang and hang[-1].lower().startswith("average"):
                        kq["ktc95"] = [_lay(cot, "lower"), _lay(cot, "upper")]
            elif loai == "itemtotalstatistics":
                for hang, cot in hang_cot.items():
                    if hang:
                        kq["muc"][nguoc.get(hang[-1], hang[-1])] = {
                            "r_muc_tong": _lay(cot, "corrected item-total"),
                            "alpha_neu_bo": _lay(cot, "if item deleted", tru=("mean", "variance")),
                        }
            elif loai == "caseprocessingsummary":
                for hang, cot in hang_cot.items():
                    if hang and hang[-1].lower() == "valid":
                        kq["n"] = _lay(cot, r"^N$")
        ra.setdefault("tin_cay", {})[x["ten"]] = kq
    return ra


R_DOI_CHIEU = r"""# Sinh bởi tools/cau_noi_spss.py — số THAM CHIẾU bằng R cho phân tích bổ sung của SPSS
# (không phải phân tích chính).
# Đọc ĐÚNG tệp .sav SPSS dùng (haven, mã thiếu người dùng ⇒ NA), không đọc dữ liệu nào khác ngoài bảng Nₕ HIS tổng hợp.
suppressPackageStartupMessages({library(jsonlite); library(haven)})
a <- commandArgs(trailingOnly = TRUE)
P <- fromJSON(a[1], simplifyVector = TRUE)
d <- as.data.frame(zap_labels(read_sav(P$sav, user_na = FALSE)))
ten_spss <- unlist(P$ten_theo_cot)
i <- match(names(d), ten_spss)
names(d) <- ifelse(is.na(i), names(d), names(ten_spss)[i])
# @@KHOI_CHUAN_BI@@
hs_ra <- function(est, se, ten) {
  z <- qnorm(0.975); out <- list()
  for (v in ten) if (v %in% names(est) && v %in% names(se)) {
    b <- unname(est[[v]]); s <- unname(se[[v]])
    out[[v]] <- list(uoc_luong = exp(b), ci = c(exp(b - z * s), exp(b + z * s)),
                     p = 2 * pnorm(-abs(b / s)), b = b, se = s)
  }
  out
}
# Giả khả dĩ PHẦN DƯ theo cá thể (RSPL — Wolfinger & O'Connell 1993) cho logit (tích luỹ) + intercept ngẫu nhiên theo
# cụm: CÙNG phương pháp ước lượng của SPSS GENLINMIXED (SPSS 31 không có tuỳ chọn Laplace/cầu phương — đặc tả cú pháp
# GENLINMIXED.xml không có từ khoá phương pháp ước lượng). Mỗi vòng: tuyến tính hoá quanh (β, θ, u) hiện tại ⇒ giả đáp
# ứng z = η + D⁻¹(y* − γ) với y*_j = 1{Y ≤ j}, γ_j = P(Y ≤ j), D = diag(γ(1 − γ)), phương sai phần dư D⁻¹ V D⁻¹ (V =
# hiệp phương sai đa thức tích luỹ, thang đo cố định 1) ⇒ mô hình hỗn hợp tuyến tính z = Xβ − u + e; σ² ước lượng bằng
# REML (Woodbury theo cụm), β, θ bằng GLS, u bằng BLUP; lặp tới hội tụ. p theo t bậc tự do phần dư n − (số ngưỡng + số
# hệ số) như DF_METHOD=RESIDUAL. Đo 24/11/2026: khớp SPSS 31.0.1 tới ≥ 7 chữ số (thứ bậc 5 mức và nhị phân).
# Hội tụ: thay đổi lớn nhất của (θ, β) và thay đổi TƯƠNG ĐỐI của σ² < 1e-6 (như PCONVERGE mặc định 1e-6 của SPSS);
# ngưỡng chặt hơn vô nghĩa vì σ² từ optimize() dao động ~1e-7 tương đối (đo 24/11/2026).
pl_rspl <- function(y, X, cum, max_it = 300, tol = 1e-6) {
  y <- as.integer(factor(y, ordered = TRUE)); K <- max(y) - 1L
  X <- as.matrix(X); p <- ncol(X); n <- length(y); q <- K + p
  cum <- as.integer(factor(cum)); C <- max(cum)
  if (K > 1) {
    f0 <- ordinal::clm(factor(y, ordered = TRUE) ~ X); th <- unname(f0$alpha); be <- unname(f0$beta)
  } else {
    g0 <- stats::glm((y == 2L) ~ X, family = stats::binomial)
    th <- -unname(stats::coef(g0)[1]); be <- unname(stats::coef(g0)[-1])
  }
  u <- rep(0, C); s2 <- 0.1; hoi_tu <- FALSE; jj <- seq_len(K)
  for (vong in seq_len(max_it)) {
    A <- array(0, c(q, q, C)); b <- matrix(0, q, C); a <- numeric(C)
    zR1 <- numeric(C); XRz <- matrix(0, q, C); zRz <- numeric(C); ldR <- 0
    for (i in seq_len(n)) {
      eta <- th - sum(X[i, ] * be) - u[cum[i]]
      g <- stats::plogis(eta); dg <- g * (1 - g)
      z <- eta + (as.numeric(y[i] <= jj) - g) / dg
      V <- outer(jj, jj, function(r, s) g[pmin(r, s)] * (1 - g[pmax(r, s)]))
      Ri <- dg * t(dg * solve(V))
      ldR <- ldR - as.numeric(determinant(Ri)$modulus)
      Xi <- cbind(diag(K), matrix(-X[i, ], K, p, byrow = TRUE))
      R1 <- rowSums(Ri); k <- cum[i]
      A[, , k] <- A[, , k] + crossprod(Xi, Ri %*% Xi)
      b[, k] <- b[, k] + drop(crossprod(Xi, R1)); a[k] <- a[k] + sum(R1)
      zR1[k] <- zR1[k] + sum(R1 * z); XRz[, k] <- XRz[, k] + drop(crossprod(Xi, Ri %*% z))
      zRz[k] <- zRz[k] + sum(z * (Ri %*% z))
    }
    tong <- function(s2) {
      den <- 1 + s2 * a
      XVX <- apply(A, c(1, 2), sum) - s2 * (b %*% (t(b) / den))
      XVz <- rowSums(XRz) - s2 * drop(b %*% (zR1 / den))
      bh <- solve(XVX, XVz)
      rVr <- sum(zRz) - s2 * sum(zR1^2 / den) - 2 * sum(bh * XVz) + sum(bh * (XVX %*% bh))
      list(bh = bh, XVX = XVX, ld = ldR + sum(log(den)), rVr = rVr, den = den)
    }
    nll <- function(l) { G <- tong(exp(l)); 0.5 * (G$ld + G$rVr + as.numeric(determinant(G$XVX)$modulus)) }
    o <- stats::optimize(nll, c(log(1e-8), log(100)), tol = 1e-12)
    s2n <- exp(o$minimum); G <- tong(s2n)
    un <- -s2n * (zR1 - drop(crossprod(b, G$bh))) / G$den
    dlt <- max(abs(G$bh - c(th, be)), abs(s2n - s2) / max(s2n, 1e-4))
    th <- G$bh[jj]; be <- G$bh[(K + 1):q]; s2 <- s2n; u <- un
    if (dlt < tol) { hoi_tu <- TRUE; break }
  }
  se <- sqrt(diag(solve(G$XVX)))[(K + 1):q]
  list(beta = stats::setNames(be, colnames(X)), se = stats::setNames(se, colnames(X)), s2 = s2, n = n, df = n - q,
       hoi_tu = hoi_tu, so_vong = vong)
}
hs_ra_t <- function(est, se, ten, df) {
  z <- qnorm(0.975); out <- list()
  for (v in ten) if (v %in% names(est) && v %in% names(se)) {
    b <- unname(est[[v]]); s <- unname(se[[v]])
    out[[v]] <- list(uoc_luong = exp(b), ci = c(exp(b - z * s), exp(b + z * s)),
                     p = 2 * stats::pt(-abs(b / s), df), b = b, se = s)
  }
  out
}
ra <- list(phien_ban_r = R.version.string)
du_bao <- c(P$group, P$covariates)
if (isTRUE(P$hon_hop)) {
  X <- data.frame(.y = d[[P$outcome]], .cum = d[[P$cot_cum]])
  for (v in du_bao) X[[v]] <- if (is.numeric(d[[v]])) d[[v]] else factor(d[[v]])
  if (!is.null(P$don_vi_phoi_nhiem)) X[[P$group]] <- X[[P$group]] / P$don_vi_phoi_nhiem
  X <- X[stats::complete.cases(X), , drop = FALSE]
  X$.cum <- factor(X$.cum)
  vp <- paste(sprintf("`%s`", du_bao), collapse = " + ")
  if (P$loai != "ordinal") { lv <- sort(unique(X$.y)); X$.y <- as.integer(X$.y == lv[length(lv)]) }
  ra$hon_hop <- tryCatch({
    MM <- stats::model.matrix(stats::as.formula(paste("~", vp)), X)[, -1, drop = FALSE]
    f <- pl_rspl(X$.y, MM, X$.cum)
    if (!f$hoi_tu) stop(sprintf("RSPL chưa hội tụ sau %d vòng", f$so_vong))
    list(phuong_phap = "giả khả dĩ phần dư RSPL (Wolfinger–O'Connell 1993) — cùng phương pháp GENLINMIXED",
         he_so = hs_ra_t(f$beta, f$se, du_bao, f$df), phuong_sai_ngau_nhien = f$s2, n = f$n, df = f$df,
         so_vong = f$so_vong)
  }, error = function(e) list(loi = conditionMessage(e)))
  # Laplace — phương pháp của phân tích chính theo SAP (ordinal::clmm / lme4::glmer): KHÔNG so với SPSS (khác phương
  # pháp); in kèm để người đọc thấy chênh lệch do phương pháp ước lượng.
  ra$hon_hop_laplace <- tryCatch({
    if (P$loai == "ordinal") {
      suppressPackageStartupMessages(library(ordinal))
      X$.y <- factor(X$.y, ordered = TRUE)
      m <- clmm(stats::as.formula(paste(".y ~", vp, "+ (1 | .cum)")), data = X)
      est <- coef(m); se <- sqrt(diag(stats::vcov(m)))
      list(phuong_phap = "ordinal::clmm (Laplace)", he_so = hs_ra(est, se, du_bao),
           phuong_sai_ngau_nhien = as.numeric(ordinal::VarCorr(m)[[1]][1]), n = nrow(X))
    } else {
      suppressPackageStartupMessages(library(lme4))
      m <- glmer(stats::as.formula(paste(".y ~", vp, "+ (1 | .cum)")), data = X, family = stats::binomial)
      est <- lme4::fixef(m); v <- as.matrix(stats::vcov(m)); se <- stats::setNames(sqrt(diag(v)), rownames(v))
      list(phuong_phap = "lme4::glmer (Laplace)", he_so = hs_ra(est, se, du_bao),
           phuong_sai_ngau_nhien = as.numeric(lme4::VarCorr(m)[[1]][1]), n = nrow(X))
    }
  }, error = function(e) list(loi = conditionMessage(e)))
}
if (!is.null(P$trong_so)) ra$trong_so <- tryCatch({
  suppressPackageStartupMessages(library(survey))
  source(P$ham_r, encoding = "UTF-8")
  ts <- P$trong_so
  N_his <- utils::read.csv(P$his, stringsAsFactors = FALSE)
  b0 <- bang_tang(d, N_his, ts$bien_ngay, ts$bien_khung)
  gop <- gop_tang_nho(b0, ts$n_toi_thieu)
  kh <- bang_kich_hoat(gop$bang, ts$nguong_lech)
  diem <- suppressWarnings(as.numeric(d[[ts$ket_cuc]]))
  dd <- d[!is.na(diem), , drop = FALSE]
  dd$.hl <- as.integer(diem[!is.na(diem)] >= ts$nguong_hai_long)
  o <- sprintf("N%s_K%s", dd[[ts$bien_ngay]], dd[[ts$bien_khung]])
  dd$.tang <- gop$bang$nhom[match(o, sprintf("N%s_K%s", gop$bang$ngay, gop$bang$khung))]
  dd$.w <- kh$bang$N_h[match(dd$.tang, kh$bang$nhom)] / as.numeric(table(dd$.tang)[dd$.tang])
  co_tt <- isTRUE(ts$chay_svyolr) && !is.null(ts$phoi_nhiem) && nzchar(ts$phoi_nhiem)
  if (co_tt) {
    dd$.yo <- factor(diem[!is.na(diem)], ordered = TRUE)
    dd$.pn <- as.numeric(dd[[ts$phoi_nhiem]]) / ts$don_vi_phoi_nhiem
  }
  ids <- stats::as.formula(paste0("~", ts$bien_cum))
  tk0 <- svydesign(ids = ids, data = dd)
  pop <- stats::setNames(data.frame(kh$bang$nhom, kh$bang$N_h), c(".tang", "Freq"))
  tk_ps <- postStratify(tk0, strata = ~.tang, population = pop)
  tk_cd <- svydesign(ids = ids, weights = ~.w, data = dd)
  ty_le <- function(tk) {
    m <- svymean(~.hl, tk, deff = "replace")  # như 04a (n hiệu dụng cho KTC Wilson)
    m2 <- svymean(~.hl, tk, deff = TRUE)       # định nghĩa SPSS CSDESCRIPTIVES dùng (đo 14/11/2026: trùng)
    list(p = unname(coef(m)[1]), se = unname(SE(m)[1]), deff = unname(deff(m)[1]), deff_spss = unname(deff(m2)[1]))
  }
  out <- list(bang = gop$bang[, c("ngay", "khung", "nhom", "N_h")], nhat_ky = I(gop$nhat_ky),
              kich_hoat = kh$kich_hoat, lech_max = kh$lech_max, so_tang = nrow(kh$bang),
              ty_le = list(hau_phan_tang = ty_le(tk_ps), co_dinh = ty_le(tk_cd)))
  if (co_tt) {
    hb <- ts$hiep_bien
    f <- stats::as.formula(paste(".yo ~", paste(c(".pn", sprintf("`%s`", hb)), collapse = " + ")))
    tt <- function(tk) {
      fit <- svyolr(f, design = tk)
      V <- stats::vcov(fit)  # không tên khi có ca trọng số 0 (survey::svyolr) — đặt lại: hệ số rồi ngưỡng
      if (is.null(rownames(V))) dimnames(V) <- rep(list(c(names(fit$coefficients), names(fit$zeta))), 2)
      est <- coef(fit); se <- sqrt(diag(V))
      names(est)[names(est) == ".pn"] <- ts$phoi_nhiem; names(se)[names(se) == ".pn"] <- ts$phoi_nhiem
      hs_ra(est, se, c(ts$phoi_nhiem, hb))
    }
    out$thu_tu <- list(hau_phan_tang = tt(tk_ps), co_dinh = tt(tk_cd))
  }
  out
}, error = function(e) list(loi = conditionMessage(e)))
write_json(ra, a[2], auto_unbox = TRUE, digits = NA, null = "null", na = "null", pretty = TRUE)
"""


def tim_rscript() -> str | None:
    env = os.environ.get("EBM_RSCRIPT", "").strip()
    return env or shutil.which("Rscript")


def ma_r_chuan_bi_tham_chieu(study: str, gate: str, man: dict, dt: dict) -> str:
    """F3 (14/11/2026): R tham chiếu của khối bổ sung đọc .sav (không có biến phái sinh, chưa lọc, chưa có biến giả) —
    sinh ĐÚNG ba khối như SPSS/Python: biến phái sinh → lọc quần thể → biến giả (dữ liệu R tên `d`). Trước bản vá: số
    tham chiếu R tính trên dữ liệu CHƯA lọc và cột mã số ⇒ «LỆCH» giả khi SAP có lọc/biến phân loại."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    tom = _doc_json(thu_muc_de_tai(study) / f"{gate}_analysis_summary.json")
    csv_khoa = Path(man.get("nguon_csv") or "")
    ma = ""
    if (tom.get("bien_phai_sinh") or {}).get("bien"):
        ma, _ds, _muc = BPS.khoi_cho_cau_noi(thu_muc_de_tai(study), tom, "r", csv_khoa, bien_d="d")
    ma += BPS.khoi_loc_cau_noi(tom, "r", bien_d="d")
    for c, v in bien_phan_loai_mh(dt).items():
        for muc, t in zip(v["muc"], v["ten"]):
            ma += (f"d[[{json.dumps(t)}]] <- ifelse(is.na(d[[{json.dumps(c)}]]), NA_real_, "
                   f"as.numeric(d[[{json.dumps(c)}]] == {float(muc)!r}))\n")  # fmt: skip
    return ma


def chay_r_tham_chieu(
    man: dict, dt: dict, sav: Path, thu_muc: Path, *, his: Path | None, thoi_han: int = 900, khoi_r: str = ""
) -> dict:
    """Chạy R (clmm/glmer + survey) trên CÙNG tệp .sav ⇒ {hon_hop, trong_so} hoặc {"loi": …}. Không có R ⇒ «loi».
    khoi_r = mã chuẩn bị (biến phái sinh · lọc · biến giả — ma_r_chuan_bi_tham_chieu) chèn ngay sau khi đọc .sav."""
    can_hh = bool((dt.get("hon_hop_da_sinh")) and dt.get("cot_cum"))
    can_ts = bool(dt.get("trong_so") and dt.get("trong_so_tang") and his)
    if not (can_hh or can_ts):
        return {}
    rs = tim_rscript()
    if not rs:
        return {"loi": "máy không có Rscript (đặt EBM_RSCRIPT nếu cài chỗ khác) — chưa có số tham chiếu R"}
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import g6_trong_so_survey as TSS  # noqa: PLC0415 — hàm R thuần CHÍNH THỨC của SAP (bang_tang, gop_tang_nho…)

    loai = dt.get("outcome_type_da_xac_dinh") or dt.get("outcome_type")
    tham_so = {
        "sav": str(sav),
        "ten_theo_cot": {b["cot"]: b["ten"] for b in man["bien"]},
        "loai": loai,
        "outcome": dt.get("outcome"),
        "group": dt.get("group"),
        "covariates": list(dt.get("covariates_mo_hinh") or dt.get("covariates") or []),
        "cot_cum": dt.get("cot_cum"),
        "don_vi_phoi_nhiem": dt.get("don_vi_phoi_nhiem") if loai == "ordinal" else None,
        "hon_hop": can_hh,
        "trong_so": dt.get("trong_so") if can_ts else None,
        "his": str(his) if can_ts else None,
        "ham_r": str(thu_muc / TEP_HAM_TRONG_SO),
    }
    (thu_muc / TEP_HAM_TRONG_SO).write_text(TSS.R_HAM, encoding="utf-8", newline="\n")
    (thu_muc / "r_tham_so.json").write_text(json.dumps(tham_so, ensure_ascii=False), encoding="utf-8", newline="\n")
    (thu_muc / "r_doi_chieu.R").write_text(R_DOI_CHIEU.replace("# @@KHOI_CHUAN_BI@@\n", khoi_r), encoding="utf-8",
                                           newline="\n")  # fmt: skip
    ma, out, err = _chay_lenh(
        [rs, "--vanilla", str(thu_muc / "r_doi_chieu.R"), str(thu_muc / "r_tham_so.json"), str(thu_muc / "r_kq.json")],
        thu_muc=thu_muc,
        thoi_han=thoi_han,
        nhan="LOI_R",
    )
    kq = _doc_json(thu_muc / "r_kq.json")
    if ma != 0 or not kq:
        return {"loi": "R báo lỗi: " + (err or out).strip()[-600:]}
    return kq


def tin_cay_python(man: dict, thang_do: dict[str, list[str]]) -> dict:
    """Cronbach α, KTC Feldt, r mục–tổng hiệu chỉnh, α nếu bỏ mục bằng `kiem_tin_cay_thang_do.py` trên CÙNG dữ liệu
    nguồn của .sav, với CÙNG mã thiếu (mã chữ ⇒ NaN, mã số khai trong _ma-thieu-theo-bien.csv ⇒ NaN)."""
    import pandas as pd  # noqa: PLC0415

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import kiem_tin_cay_thang_do as K  # noqa: PLC0415

    bien = {b["cot"]: b for b in man["bien"]}
    df = pd.read_csv(man["nguon_csv"], dtype=str, encoding="utf-8-sig", keep_default_na=False)
    ra: dict = {}
    for tn, cot in thang_do.items():
        try:
            sub = df[cot].copy()
            ma_so: set[float] = set()
            for c in cot:
                for ma in (bien.get(c) or {}).get("ma_chu") or {}:
                    sub[c] = sub[c].mask(sub[c].str.strip() == ma, "")
                ma_so |= {float(x) for x in (bien.get(c) or {}).get("ma_thieu_so") or []}
            sub = sub.replace("", None)
            kq = K.phan_tich_thang(tn, K.chuan_hoa_muc(sub, cot, sorted(ma_so)), None, None)
            ra[tn] = {
                "alpha": kq.get("alpha"),
                "ktc95": kq.get("alpha_ktc95"),
                "n": kq.get("n_dung"),
                "muc": {m["muc"]: {"r_muc_tong": m["r_muc_tong_hieu_chinh"], "alpha_neu_bo": m["alpha_neu_bo_muc"]}
                        for m in kq.get("muc") or []},
                "ma_thieu_so": sorted(ma_so),
            }  # fmt: skip
        except (K.LoiDauVao, KeyError, ValueError) as e:
            ra[tn] = {"loi": str(e)}
    return ra


def _dong_tu_so(muc: str, py, sp, *, khop: bool, ghi_chu: str = "", lech_nho: bool = False) -> dict:
    return {
        "muc": muc,
        "python": py,
        "spss": sp,
        "kiem": {},
        "trang_thai": "khop" if khop else ("lech_nho" if lech_nho else "lech"),
        "ghi_chu": ghi_chu,
    }


def doi_chieu_bo_sung(tom: dict, kq: dict, dt: dict, *, r: dict | None = None, tin_cay_py: dict | None = None) -> tuple:
    """Dòng đối chiếu của phân tích bổ sung + thông tin không so được. Trả (dòng, thông tin)."""
    dong: list[dict] = []
    tt: list[str] = []
    bs = kq.get("bo_sung") or {}
    r = r or {}

    # (4) Giả định tỷ lệ odds tại từng ngưỡng: SPSS LOGISTIC ↔ ordinal_model (Python)
    od = tom.get("ordinal") or {}
    if dt.get("po_nguong"):
        sp_ng = bs.get("po_nguong") or {}
        for x in od.get("kiem_gia_dinh_ty_le_odds") or []:
            k = x.get("nguong", "").replace("Y >", "").strip()
            if x.get("loi"):
                dong.append(_khong_so(f"Giả định tỷ lệ odds — {x.get('nguong')}", f"Python lỗi: {x['loi']}"))
                continue
            for v, or_py in (x.get("OR") or {}).items():
                sp = (sp_ng.get(k) or {}).get(v)
                if sp is None:
                    dong.append(
                        _khong_so(f"Giả định tỷ lệ odds — OR tại {x.get('nguong')} — {v}", "SPSS không có hệ số này")
                    )
                    continue
                dong.append(
                    so_mot(
                        f"Giả định tỷ lệ odds — OR tại {x.get('nguong')} — {v}",
                        {"uoc_luong": or_py, "ci": None},
                        {"uoc_luong": sp["uoc_luong"], "ci": None},
                        ty_so=True,
                        lam_tron=LAM_TRON["ty_so"],
                    )
                )
        br, tp = (od.get("brant") or {}).get("tong") or {}, bs.get("po_tparallel") or {}
        if br.get("p") is not None and tp.get("p") is not None:
            cung = (br["p"] < 0.05) == (tp["p"] < 0.05)
            dong.append(
                _dong_tu_so(
                    "Giả định tỷ lệ odds — kiểm định tổng (kết luận ở 0,05)",
                    {"uoc_luong": br["p"]},
                    {"uoc_luong": tp["p"]},
                    khop=cung,
                    lech_nho=not cung,
                    ghi_chu=f"Brant (Wald, Python) χ²={br.get('chi2')} df={br.get('df')} ≠ Test of Parallel Lines (LR, "
                    f"SPSS) χ²={_fmt(tp.get('chi2'))} df={_fmt(tp.get('df'))} — hai kiểm định khác nhau, "
                    "chỉ so kết luận",
                )
            )

    # (1) Mô hình hỗn hợp: SPSS GENLINMIXED ↔ R RSPL — CÙNG phương pháp (24/11/2026). SPSS 31 GENLINMIXED chỉ ước lượng
    # bằng giả khả dĩ phần dư (đặc tả cú pháp không có tuỳ chọn Laplace/cầu phương) ⇒ R mô phỏng đúng RSPL (pl_rspl
    # trong R_DOI_CHIEU) và hai bên phải KHỚP như mọi dòng khác. Bản Laplace (clmm/glmer — phương pháp phân tích chính
    # theo SAP) chỉ in kèm, không so với SPSS. Tham chiếu R không phải RSPL (bản R cũ) ⇒ «không so được».
    if dt.get("hon_hop_da_sinh"):
        hh_r, hh_sp = r.get("hon_hop") or {}, bs.get("hon_hop") or {}
        ten_hh = f"Mô hình hỗn hợp — intercept ngẫu nhiên theo {dt.get('cot_cum')}"
        if r.get("loi") or hh_r.get("loi") or not hh_r:
            dong.append(_khong_so(ten_hh, f"chưa có tham chiếu R: {r.get('loi') or hh_r.get('loi') or 'không chạy'}"))
        elif "RSPL" not in str(hh_r.get("phuong_phap") or ""):
            dong.append(_khong_so(ten_hh, f"tham chiếu R «{hh_r.get('phuong_phap')}» không cùng phương pháp "
                                          "GENLINMIXED (RSPL) — chạy lại với bản cầu nối hiện hành"))
        elif not hh_sp:
            dong.append(_khong_so(ten_hh, "SPSS thiếu bảng GENLINMIXED (xem nhật ký bổ sung)"))
        else:
            for v in [dt.get("group"), *(dt.get("covariates_mo_hinh") or dt.get("covariates") or [])]:  # F3: biến giả
                a, b = (hh_r.get("he_so") or {}).get(v), (hh_sp.get("he_so") or {}).get(v)
                if not a or not b:
                    dong.append(_khong_so(f"{ten_hh} — {v}", "không có hệ số cùng tên ở một bên (biến phân loại?)"))
                    continue
                dong.append(
                    so_mot(
                        f"{ten_hh} — {v} (tham chiếu R cùng phương pháp RSPL)",
                        {"uoc_luong": a["uoc_luong"], "ci": a["ci"], "p": a["p"]},
                        {"uoc_luong": b["uoc_luong"], "ci": b["ci"], "p": b["p"]},
                        ty_so=True,
                    )
                )
            dong.append(
                so_mot(
                    f"{ten_hh} — phương sai intercept ngẫu nhiên (tham chiếu R cùng phương pháp RSPL)",
                    {"uoc_luong": hh_r.get("phuong_sai_ngau_nhien")},
                    {"uoc_luong": hh_sp.get("phuong_sai_ngau_nhien")},
                )
            )
            lap = r.get("hon_hop_laplace") or {}
            if lap.get("he_so"):
                hs = "; ".join(f"{v} OR {_fmt(x.get('uoc_luong'))}" for v, x in lap["he_so"].items())
                tt.append(
                    f"Mô hình hỗn hợp — {lap.get('phuong_phap')} (phương pháp phân tích chính theo SAP; KHÁC phương "
                    f"pháp GENLINMIXED nên không so với SPSS): {hs}; phương sai intercept "
                    f"{_fmt(lap.get('phuong_sai_ngau_nhien'))}"
                )

    # (2) Trọng số hậu phân tầng: bảng tầng Python ↔ R 04a; SPSS CS ↔ R (cố định: phải khớp; postStratify: lệch nhỏ)
    if dt.get("trong_so_tang"):
        ts_r, ts_sp, tang_py = r.get("trong_so") or {}, bs.get("trong_so") or {}, dt["trong_so_tang"]
        if r.get("loi") or ts_r.get("loi") or not ts_r:
            dong.append(
                _khong_so("Trọng số hậu phân tầng", f"chưa có tham chiếu R: {r.get('loi') or ts_r.get('loi') or '—'}")
            )
        else:
            o_r = {(float(x["ngay"]), float(x["khung"])): x["nhom"] for x in _hang_r(ts_r.get("bang"))}
            o_py = {(float(x["ngay"]), float(x["khung"])): x["nhom"] for x in tang_py["o"]}
            cung = o_r == o_py and bool(ts_r.get("kich_hoat")) == bool(tang_py["kich_hoat"])
            dong.append(
                _dong_tu_so(
                    "Trọng số — bảng tầng sau gộp + quy tắc kích hoạt (cầu nối Python ↔ hàm R 04a)",
                    {"uoc_luong": f"{tang_py['so_tang_sau_gop']} tầng, kích hoạt={tang_py['kich_hoat']}"},
                    {"uoc_luong": f"{ts_r.get('so_tang')} tầng, kích hoạt={ts_r.get('kich_hoat')}"},
                    khop=cung,
                    ghi_chu=""
                    if cung
                    else "hai bản của cùng thuật toán gộp tầng cho kết quả KHÁC — dừng, báo thống kê viên",
                )
            )
            tl = ts_sp.get("ty_le") or {}

            def _ci(x: dict) -> list | None:
                return [x["p"] - 1.959964 * x["se"], x["p"] + 1.959964 * x["se"]] if x.get("se") is not None else None

            for khoa, nhan, khac in (
                ("co_dinh", "R trọng số cố định", None),
                (
                    "hau_phan_tang",
                    "R postStratify",
                    "R hậu phân tầng hiệu chỉnh SE theo tổng thể ≠ SPSS trọng số cố định",
                ),
            ):
                rr = (ts_r.get("ty_le") or {}).get(khoa) or {}
                if tl.get("p") is None or rr.get("p") is None:
                    dong.append(_khong_so(f"Tỷ lệ hài lòng có trọng số — {nhan}", "thiếu ước lượng ở một bên"))
                    continue
                dong.append(
                    so_mot(
                        f"Tỷ lệ hài lòng có trọng số (SE ⇒ KTC Wald) — {nhan}",
                        {"uoc_luong": rr["p"], "ci": _ci(rr)},
                        {"uoc_luong": tl["p"], "ci": _ci(tl)},
                        phuong_phap_khac=khac,
                    )
                )
                tt.append(
                    f"DEFF tỷ lệ có trọng số — SPSS {_fmt(tl.get('deff'))} · {nhan}: cùng định nghĩa SPSS "
                    f"{_fmt(rr.get('deff_spss'))}, deff='replace' của 04a (n hiệu dụng Wilson) {_fmt(rr.get('deff'))}"
                )
            for khoa, nhan, khac in (
                ("co_dinh", "R svyolr trọng số cố định", None),
                ("hau_phan_tang", "R svyolr postStratify", "R hậu phân tầng ≠ SPSS trọng số cố định (SE)"),
            ):
                hr = ((ts_r.get("thu_tu") or {}).get(khoa)) or {}
                hs = ts_sp.get("thu_tu") or {}
                for v in hr:
                    if v not in hs:
                        dong.append(_khong_so(f"Thứ tự có trọng số — {v} — {nhan}", "SPSS không có hệ số cùng tên"))
                        continue
                    dong.append(
                        so_mot(
                            f"Thứ tự có trọng số — {v} — {nhan}",
                            {"uoc_luong": hr[v]["uoc_luong"], "ci": hr[v]["ci"], "p": hr[v]["p"]},
                            {"uoc_luong": hs[v]["uoc_luong"], "ci": hs[v]["ci"], "p": hs[v]["p"]},
                            phuong_phap_khac=khac,
                            ty_so=True,
                        )
                    )

    # (3) Độ tin cậy: SPSS RELIABILITY ↔ kiem_tin_cay_thang_do.py
    for x in dt.get("tin_cay") or []:
        tn = x["ten"]
        py, sp = (tin_cay_py or {}).get(tn) or {}, (bs.get("tin_cay") or {}).get(tn) or {}
        if py.get("loi") or not py:
            dong.append(_khong_so(f"Tin cậy — {tn}", f"Python: {py.get('loi') or 'không tính được'}"))
            continue
        if not sp.get("alpha"):
            dong.append(_khong_so(f"Tin cậy — {tn}", "SPSS thiếu bảng RELIABILITY"))
            continue
        d1 = so_mot(
            f"Tin cậy — {tn} — Cronbach α (KTC Feldt)",
            {"uoc_luong": py["alpha"], "ci": py.get("ktc95")},
            {"uoc_luong": sp["alpha"], "ci": sp.get("ktc95")},
        )
        if py.get("n") is not None and sp.get("n") is not None and int(py["n"]) != int(sp["n"]):
            d1["trang_thai"] = "lech"
            d1["ghi_chu"] = f"số ca dùng KHÁC: Python {py['n']} · SPSS {int(sp['n'])} — mã thiếu xử lý khác nhau?"
        dong.append(d1)
        lech_max, thieu = 0.0, []
        for m, a in (py.get("muc") or {}).items():
            b = (sp.get("muc") or {}).get(m)
            if not b:
                thieu.append(m)
                continue
            for k in ("r_muc_tong", "alpha_neu_bo"):
                if a.get(k) is not None and b.get(k) is not None:
                    lech_max = max(lech_max, abs(a[k] - b[k]))
        dong.append(
            _dong_tu_so(
                f"Tin cậy — {tn} — r mục–tổng hiệu chỉnh + α nếu bỏ mục ({len(py.get('muc') or {})} mục)",
                {"uoc_luong": f"{len(py.get('muc') or {})} mục"},
                {"uoc_luong": f"lệch lớn nhất {lech_max:.2g}"},
                khop=lech_max <= 0.0005 and not thieu,
                ghi_chu=(f"SPSS thiếu mục: {', '.join(thieu)}" if thieu else ""),
            )
        )
    return dong, tt


def _hang_r(bang) -> list[dict]:
    """jsonlite ghi data.frame thành danh sách bản ghi (hoặc cột) — chuẩn hoá về danh sách bản ghi."""
    if isinstance(bang, list):
        return bang
    if isinstance(bang, dict) and bang:
        k = list(bang)
        return [dict(zip(k, v)) for v in zip(*(bang[x] for x in k))]
    return []


# ───────────────────────────── (5) cú pháp xem trước cho run_g6_auto.py ─────────────────────────────

TEP_SPS_G6, TEP_SPS_G6_BS = "05_spss_phan_tich.sps", "05b_spss_bo_sung.sps"
_THIET_KE_SPS = ("rct", "cohort", "cross_sectional", "case_control")


def man_tu_tu_dien(td: dict[str, dict], ma_thieu: list[dict], sav: Path) -> tuple[dict, list[str]]:
    """Manifest «giả» dựng từ RIÊNG từ điển G5 (G6 sinh script TRƯỚC khi có dữ liệu): tên SPSS theo «Tên SPSS: …»,
    mã mức theo lựa chọn, biến số theo kiểu kiểm tra. Trường định danh/descriptive bị bỏ (bộ khoá đã khử định danh)."""
    tieu_de: list[str] = []
    tk: list[dict] = []
    for ten, d in td.items():
        loai = d.get("loai", "").lower()
        if loai == "descriptive" or d.get("dinh_danh", "").lower() in ("y", "yes", "1"):
            continue
        lc = lua_chon(d)
        if loai == "checkbox":
            for ma in lc:
                tieu_de.append(f"{ten}___{ma}")
                tk.append(thong_ke_cot(gia_tri={"0", "1"}, co_so=True))
            continue
        kiem = d.get("kiem_tra", "")
        if lc:
            ma = set(lc)
            tk.append(thong_ke_cot(
                rong=max(len(m.encode("utf-8")) for m in ma), nguyen=max(len(m) for m in ma),
                khong_so={m for m in ma if _so(m) is None}, gia_tri=ma, nhieu_muc=len(ma) > TRAN_MUC_LIET_KE,
                co_so=any(_so(m) is not None for m in ma)))
        elif kiem in ("integer", "number") or loai == "calc" or kiem.startswith("number"):
            tk.append(thong_ke_cot(rong=8, le=0 if kiem == "integer" else 2, nguyen=6, nhieu_muc=True, co_so=True))
        elif kiem.lower().startswith("date") and not kiem.lower().startswith("datetime"):
            tk.append(thong_ke_cot(rong=10, nhieu_muc=True))  # trường ngày: chưa có dữ liệu ⇒ không có ô sai kiểu
        else:
            tk.append(thong_ke_cot(rong=255, khong_so={"chữ"}, nhieu_muc=True))
        tieu_de.append(ten)
    ke, canh_bao, _ = ke_hoach_bien(tieu_de, tk, td, ma_thieu)
    bien = [
        {k: b[k] for k in ("cot", "ten", "so", "muc_do", "nhan", "muc", "ma_chu", "ma_thieu_so")}
        for b in ke
        if not b["bo"]
    ]
    return {"bien": bien, "sav": str(sav)}, canh_bao


def sps_tu_tu_dien(
    study: str, thu_muc: Path, v: dict, ts: dict | None, design_code: str, *, sinh_ton: bool = False
) -> tuple[dict[str, str], list[str]]:
    """Cú pháp SPSS XEM TRƯỚC (tên biến thật, đặc tả theo SAP/dictionary) để run_g6_auto ghi cạnh script R.

    Trả ({tên tệp: nội dung}, cảnh báo). Thiết kế không có mô hình hồi quy tương ứng (chẩn đoán, dự báo, tổng quan,
    định tính) ⇒ rỗng. Sau khi KHOÁ dữ liệu: `xuat-sav` → `cu-phap` sinh lại bản khớp dữ liệu (độ rộng, mức thật)."""
    if design_code not in _THIET_KE_SPS:
        return {}, [f"thiết kế {design_code}: không có cú pháp SPSS tương ứng — bỏ qua"]
    td_p = thu_muc / f"G5_REDCap_dictionary_{study}.csv"
    td = doc_tu_dien(td_p)
    man, canh_bao = man_tu_tu_dien(
        td, doc_ma_thieu(thu_muc / "_ma-thieu-theo-bien.csv"), thu_muc / "spss" / f"{study}_khoa.sav"
    )
    sinh_ton = sinh_ton and bool(v.get("time_col"))  # cùng cờ _is_cox_like của run_g6_auto
    thu_tu = bool(v.get("outcome_ordinal"))
    dv = (ts or {}).get("don_vi_phoi_nhiem")
    dt = {
        "outcome": None if sinh_ton else v.get("outcome"),
        "group": v.get("exposure"),
        "covariates": [c for c in v.get("covariates") or [] if c],
        "outcome_type": "ordinal" if thu_tu else "auto",
        "time": v.get("time_col") if sinh_ton else None,
        # 06/12/2026: cột biến cố theo ma trận (vai «su_kien») khi kết cục chính là biến thời gian — trước bản vá
        # /STATUS lấy chính biến thời gian (run_g6_auto.ap_su_kien_cox)
        "event": (v.get("su_kien_col") or v.get("outcome")) if sinh_ton else None,
        "cot_cum": v.get("cluster_col"),
        "don_vi_phoi_nhiem": float(dv) if thu_tu and dv and float(dv) > 1 else None,
        "thang_do": {},
        "hon_hop": True,
        "trong_so": None,
        "trong_so_tang": None,
    }
    kq = thu_muc / "spss" / "ket_qua"
    dau = [
        _chu_thich(
            "BẢN XEM TRƯỚC do run_g6_auto.py sinh TỪ từ điển G5 + SAP, TRƯỚC khi có dữ liệu — cùng đặc tả với script R"
        ),
        _chu_thich(
            f"Sau khi khoá dữ liệu: python3 tools/cau_noi_spss.py xuat-sav --study {study} rồi cu-phap sinh lại bản "
            "khớp dữ liệu; kiểm chéo bằng phần mềm thứ hai, KHÔNG phải phân tích chính G6"
        ),
    ]
    vb, cb, _ = cu_phap_phan_tich(study, man, dt, kq)
    vb_bs, cb_bs, _ = cu_phap_bo_sung(study, man, dt, kq)
    ra = {TEP_SPS_G6: "\n".join(dau) + "\n" + vb}
    if vb_bs:
        ra[TEP_SPS_G6_BS] = "\n".join(dau) + "\n" + vb_bs
    return ra, canh_bao + cb + cb_bs


def doan_a7_spss(ten_tep: list[str], canh_bao: list[str]) -> str:
    """Khối mô tả cho artifact A7 của G6."""
    dong = [
        "",
        "## Cú pháp SPSS xem trước (cầu nối IBM SPSS — kiểm chéo bằng phần mềm thứ hai)",
        "",
        f"- Tệp: {', '.join(f'`scripts/{t}`' for t in ten_tep)} — cùng đặc tả với script R (biến thật, SAP).",
        "- Sinh TỪ từ điển G5 trước khi có dữ liệu. Sau khi khoá: `tools/cau_noi_spss.py xuat-sav` → `cu-phap` → `chay`"
        " → `doi-chieu` (đối chiếu từng ước lượng với Python; mô hình hỗn hợp / Complex Samples có tham chiếu R).",
        "- Không thay script R/Python là phân tích chính; bộ chấm G6 không đọc tệp .sps.",
    ]
    dong += [f"- ⚠️ {c}" for c in canh_bao[:6]]
    return "\n".join(dong) + "\n"


# ───────────────────────────── lệnh nhap-sav ─────────────────────────────


def _quet_pii_ten(ten_cot: list[str]) -> list[str]:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import import_real_dataset as rdi  # cùng luật quét tiêu đề với cổng tiếp nhận

        ham = getattr(rdi, "_header_issue", None)
    except ImportError:
        ham = None
    ra = []
    for c in ten_cot:
        ly_do = ham(c) if ham else None
        # «cobhyt» (có BHYT — có/không) KHÔNG phải số thẻ: chỉ bắt so/ma/the_bhyt (đo trên từ điển C1a 14/11/2026)
        if not ly_do and re.search(
            r"(ho_?ten|hoten|ten_?bn|dien_?thoai|(^|_)sdt|cccd|cmnd|(so|ma|the)_?bhyt|dia_?chi|ngay_?sinh|email|phone"
            r"|(^|_)name($|_))",
            c.lower(),
        ):
            ly_do = "tên cột nghi định danh"
        if ly_do:
            ra.append(f"{c}: {ly_do}")
    return ra


COT_REDCAP = [
    "Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
    "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
    "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
    "Required Field?", "Custom Alignment", "Question Number (surveys only)", "Matrix Group Name", "Matrix Ranking?",
    "Field Annotation",
]  # fmt: skip


def _ma_gon(k: str) -> str:
    x = _so(k)
    return str(int(x)) if x is not None and float(x).is_integer() else str(k).strip()


def mo_ta_thieu(thieu: list) -> str:
    """[kiểu, a, b, c] của spss.Dataset().varlist[i].missingValues ⇒ chữ. kiểu 1–3: giá trị rời; −2: khoảng a..b;
    −3: khoảng a..b + giá trị c. Cận vô hạn của khoảng (LO/HI) ghi «LO»/«HI» — bản cũ in số 309 chữ số."""

    def mot(x) -> str:
        if isinstance(x, str) and x in ("LO", "HI"):
            return x
        so = _so(str(x))
        if so is not None and abs(so) >= 1e300:
            return "LO" if so < 0 else "HI"
        return _ma_gon(str(x))

    k = thieu[0] if thieu else 0
    if k in (-2, -3):
        ra = f"{mot(thieu[1])} THRU {mot(thieu[2])}"
        return ra + (f", {mot(thieu[3])}" if k == -3 and thieu[3] is not None else "")
    return ", ".join(mot(x) for x in thieu[1 : 1 + max(0, int(k))] if x is not None)


def ghi_tu_dien_redcap(bien: list[dict], p: Path) -> None:
    """Từ điển biến của .sav ⇒ khuôn từ điển REDCap (G5). Cột «Identifier?» để TRỐNG — bác sĩ tự đánh dấu."""
    dung: set[str] = set()
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COT_REDCAP)
        w.writeheader()
        for b in bien:
            ten = re.sub(r"[^a-z0-9_]", "_", b["ten"].lower()).strip("_") or "bien"
            ten = ten if re.match(r"[a-z]", ten) else "v_" + ten
            goc, k = ten, 2
            while ten in dung:
                ten, k = f"{goc}_{k}", k + 1
            dung.add(ten)
            ngl = {_ma_gon(m): v for m, v in (b.get("nhan_gia_tri") or {}).items()}
            thieu = b.get("thieu") or [0]
            dd = str(b.get("dinh_dang") or "")
            loai, kt = "text", ""
            if ngl:
                loai = "radio" if b.get("kieu") == 0 else "dropdown"
            elif re.fullmatch(r"F\d+(\.\d+)?", dd):
                kt = "number" if re.fullmatch(r"F\d+\.[1-9]\d*", dd) else "integer"
            ghi = f"Tên SPSS: {b['ten']}. Mức đo SPSS: {b.get('muc_do') or '?'}."
            if thieu[0]:
                ghi += " Mã thiếu SPSS: " + mo_ta_thieu(thieu) + "."
            dong = dict.fromkeys(COT_REDCAP, "")
            dong.update({COT_REDCAP[0]: ten, COT_REDCAP[1]: "nhap_tu_spss", COT_REDCAP[3]: loai,
                         COT_REDCAP[4]: b.get("nhan") or b["ten"],
                         COT_REDCAP[5]: " | ".join(f"{m}, {v}" for m, v in ngl.items()), COT_REDCAP[7]: kt,
                         COT_REDCAP[17]: ghi})  # fmt: skip
            w.writerow(dong)


def _trong_repo_git(p: Path) -> Path | None:
    """Thư mục `p` nằm trong một cây git nào (BẤT KỲ repo nào, không chỉ checkout đang chạy) — so không phân biệt
    hoa/thường (ổ đĩa Mac/Windows mặc định không phân biệt: `/users/…` cũng là `/Users/…`)."""
    p = Path(os.path.normcase(os.path.realpath(p)))
    goc = Path(os.path.normcase(os.path.realpath(BASE)))
    if p == goc or goc in p.parents:
        return goc
    for cha in [p, *p.parents]:
        if (cha / ".git").exists():
            return cha
    return None


def lenh_nhap_sav(args) -> int:
    sav = Path(args.sav).expanduser().resolve()
    if not sav.exists() or sav.suffix.lower() != ".sav":
        raise TuChoi(f"không thấy tệp .sav: {sav}")
    ra = Path(args.ra).expanduser().resolve() if args.ra else sav.parent / f"{sav.stem}_tu_spss"
    repo = _trong_repo_git(ra if ra.exists() else ra.parent)
    if repo:
        raise TuChoi(
            f"thư mục ra nằm TRONG một repo git ({repo}) — dữ liệu chưa qua cổng tiếp nhận phải ở ngoài repo "
            "(chọn --ra khác)"
        )
    py = tim_spss()
    with vung_tam() as tam_s:
        tam = Path(tam_s)
        shutil.copyfile(sav, tam / "vao.sav")
        ma, out, err = chay_spss(py, ["--tu-dien", str(tam / "vao.sav"), str(tam / "tu_dien.json")], thu_muc=tam)
        if ma != 0 or not (tam / "tu_dien.json").exists():
            print("🔴 SPSS không đọc được tệp .sav —", (err or out).strip()[-600:])
            return MA_LECH
        td = _doc_json(tam / "tu_dien.json")
        # Quét tên/nhãn nghi PII TRƯỚC khi ghi bất kỳ tệp dữ liệu nào ra đĩa (bản cũ ghi CSV rồi mới từ chối).
        pii = _quet_pii_ten([b["ten"] for b in td.get("bien", [])] + [b.get("nhan", "") for b in td.get("bien", [])])
        if pii:
            print("🔴 Nghi PII — KHÔNG xuất dữ liệu trước khi khử định danh:\n   " + "\n   ".join(pii))
            return MA_TU_CHOI
        ra.mkdir(parents=True, exist_ok=True)
        csv_p, td_p = ra / f"{sav.stem}.csv", ra / f"{sav.stem}_tu_dien.json"
        shutil.copyfile(tam / "tu_dien.json", td_p)
        lenh = [
            "GET FILE={}.",
            "SAVE TRANSLATE OUTFILE={} /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE.",
            "",
        ]
        (ra / f"{sav.stem}_xuat_csv.sps").write_text(  # bản người đọc (đường dẫn thật)
            "\n".join(lenh).format(dd_spss(sav), dd_spss(csv_p)), encoding="utf-8", newline="\n"
        )
        (tam / "xuat_csv.sps").write_text(
            "\n".join(lenh).format(dd_spss(tam / "vao.sav"), dd_spss(tam / "ra.csv")), encoding="utf-8", newline="\n"
        )
        ma, out, err = chay_spss(py, ["--cu-phap", str(tam / "xuat_csv.sps")], thu_muc=tam)
        if ma != 0 or not (tam / "ra.csv").exists():
            print("🔴 SPSS không xuất được CSV —", (err or out).strip()[-600:])
            return MA_LECH
        b = (tam / "ra.csv").read_bytes()
        # SAVE TRANSLATE /ENCODING='UTF8' ghi BOM — cổng tiếp nhận đọc tiêu đề nguyên văn
        csv_p.write_bytes(b[3:] if b.startswith(b"\xef\xbb\xbf") else b)
    rc_p = ra / f"{sav.stem}_tu_dien_redcap.csv"
    ghi_tu_dien_redcap(td.get("bien", []), rc_p)
    print(f"✓ {csv_p} ({td.get('so_ca')} ca · {len(td.get('bien', []))} biến) + từ điển nhãn {td_p.name}")
    print(f"✓ Từ điển dạng REDCap (khuôn G5, tên gốc giữ ở «Tên SPSS: …»): {rc_p.name}")
    co_thieu = [b["ten"] for b in td.get("bien", []) if (b.get("thieu") or [0])[0]]
    if co_thieu:
        print(
            f"⚠ {len(co_thieu)} biến có mã thiếu do người dùng định nghĩa (CSV giữ NGUYÊN giá trị mã — "
            f"bước làm sạch phải xử lý theo từ điển): {', '.join(co_thieu[:12])}"
        )
    print(
        "→ Bước kế (cổng tiếp nhận chuẩn, quét PII theo giá trị): "
        f'python3 tools/import_real_dataset.py --study <mã> --data "{csv_p}"'
    )
    return MA_OK


# ───────────────────────────── CLI ─────────────────────────────


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Cầu nối IBM SPSS Statistics ↔ hệ nghiên cứu G5–G6 (chế độ nền). " + CAN_KIEM
    )
    sub = ap.add_subparsers(dest="lenh", required=True)
    sub.add_parser("kiem", help="tìm SPSS, chạy thử, liệt kê mô-đun được cấp phép")
    x = sub.add_parser("xuat-sav", help="bộ dữ liệu khoá + từ điển G5 ⇒ .sps nhãn biến + .sav")
    x.add_argument("--study", required=True)
    x.add_argument("--data", help="CSV khác bộ đã khoá (bắt buộc kèm --ban-nhap)")
    x.add_argument("--ban-nhap", action="store_true", help="bản nháp, KHÔNG phải dữ liệu khoá")
    x.add_argument("--dictionary", help="từ điển REDCap (mặc định exports/<mã>/G5_REDCap_dictionary_<mã>.csv)")
    x.add_argument("--ma-thieu", help="tệp mã thiếu cấp dự án (mặc định exports/<mã>/_ma-thieu-theo-bien.csv)")
    x.add_argument("--giu-ghi-chu", action="store_true", help="giữ trường văn bản tự do (notes) trong .sav")
    for ten, giup in (
        ("cu-phap", "sinh cú pháp phân tích khớp đặc tả G6"),
        ("chay", "chạy cú pháp phân tích trong SPSS"),
        ("doi-chieu", "so kết quả SPSS với Python (G6_analysis_summary.json)"),
    ):
        p = sub.add_parser(ten, help=giup)
        p.add_argument("--study", required=True)
        p.add_argument("--gate", default="G6")
        if ten == "cu-phap":
            for opt in ("--outcome", "--group", "--covariates", "--time", "--event", "--cot-cum", "--vars"):
                p.add_argument(opt)
            p.add_argument("--outcome-type", choices=["auto", "binary", "continuous", "ordinal"])
            p.add_argument(
                "--don-vi-phoi-nhiem", type=float, help="OR cho MỖI k đơn vị phơi nhiễm (như run_stats_analysis)"
            )
            p.add_argument("--thang-do", action="append", help="thang đo cho RELIABILITY: «TÊN:mục1,mục2,…» (lặp được)")
            p.add_argument("--khong-hon-hop", action="store_true", help="không chạy mô hình hỗn hợp (GENLINMIXED)")
            p.add_argument("--khong-trong-so", action="store_true", help="không chạy Complex Samples có trọng số")
        if ten == "chay":
            p.add_argument("--thoi-han", type=int, default=1200, help="giây (mặc định 1200)")
            p.add_argument("--khong-r", action="store_true", help="không chạy R làm tham chiếu cho phân tích bổ sung")
            p.add_argument("--trong-spss", action="store_true",
                           help="MỞ cú pháp trong giao diện IBM SPSS Statistics (cùng bộ cài) để bác sĩ Run > All; "
                                "xong gọi nhan-ket-qua")  # fmt: skip
    nk = sub.add_parser("nhan-ket-qua", help="đọc kết quả lượt chạy trong giao diện SPSS ⇒ G6_spss_ket_qua.json")
    nk.add_argument("--study", required=True)
    nk.add_argument("--gate", default="G6")
    nk.add_argument("--khong-r", action="store_true", help="không chạy R làm tham chiếu cho phân tích bổ sung")
    n = sub.add_parser("nhap-sav", help=".sav của bác sĩ ⇒ CSV + từ điển nhãn (ngoài repo) cho cổng tiếp nhận")
    n.add_argument("--sav", required=True)
    n.add_argument("--ra", help="thư mục ra (NGOÀI repo; mặc định cạnh tệp .sav)")
    args = ap.parse_args(argv)
    ham = {
        "kiem": lenh_kiem,
        "xuat-sav": lenh_xuat_sav,
        "cu-phap": lenh_cu_phap,
        "chay": lenh_chay,
        "nhan-ket-qua": lenh_nhan_ket_qua,
        "doi-chieu": lenh_doi_chieu,
        "nhap-sav": lenh_nhap_sav,
    }[args.lenh]
    try:
        return ham(args)
    except TuChoi as e:
        print(f"⛔ {e}")
        return MA_TU_CHOI
    except KhongDoDuoc as e:
        print(f"⚪ {e}")
        return MA_KHONG_DO


if __name__ == "__main__":
    sys.exit(main())
