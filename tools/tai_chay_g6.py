#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tai_chay_g6.py — G6-AUTO-17: TÁI CHẠY TẤT ĐỊNH trên BẢN SAO TẠM — các ước lượng phải trùng tóm tắt đã lưu.

Vì sao có tệp này (05/12/2026, khối 5 — Đ5a của gói quyết định cổng G6, audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_
20261205.md ở repo gốc): bác sĩ duyệt phương án (b) nguyên văn «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án
được khuyến nghị (vì phương án đó được đưa ra dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)»,
gồm ánh xạ G6-AUTO-17 → NTC-G6-4 «Kết quả tái lập được» (căn cứ TOP 2025). Trước đây trụ tái lập chỉ có seed, phiên
bản môi trường, đủ bộ ba đầu vào và kiểm chéo SPSS/R ở vai TƯ VẤN — chưa có phép nào CHẠY LẠI rồi so: tóm tắt bị sửa
tay sau lượt chạy, hay một nhánh phân tích không tất định (thiếu hạt giống, lặp ngẫu nhiên không cố định), vẫn qua cổng.

Cách làm (không đụng thư mục đề tài thật ngoài MỘT tệp biên nhận):
  1. chép mã nguồn bộ máy (tools · app · config · templates · runtime · scripts — chép THẬT, không symlink: các công cụ
     định vị BASE bằng `Path(__file__).resolve()`) + thư mục đề tài sang vùng tạm NGOÀI cây làm việc (ngoài OneDrive);
  2. ở bản sao chạy lại ĐÚNG `chay_sap_g6.py chay --study <mã> --khong-ve` (không kiểm chéo SPSS/R — tư vấn, phụ thuộc
     phần mềm trên máy; không vẽ hình) — cùng đặc tả đã duyệt, cùng bộ dữ liệu khoá, cùng hạt giống SAP §10;
  3. đối chiếu TỪNG SỐ của mỗi tóm tắt `<gate>_analysis_summary.json` (và khối ước lượng · đa so sánh · giả định của chỉ
     mục) với bản đã lưu, trong dung sai làm tròn: số nguyên phải bằng hẳn; số thực lệch ≤ max(1e-6 × |giá trị|, 1e-12),
     nới tới 1 đơn vị ở chữ số lẻ cuối khi giá trị đã lưu được làm tròn tới 3–8 chữ số lẻ; chuỗi (đường dẫn, mốc giờ)
     không phải ước lượng — không so; khoá kiểm chéo/biểu đồ/mốc giờ bỏ qua;
  4. ghi biên nhận `G6_tai_chay_tat_dinh.json` GẮN băm chỉ mục + băm từng tóm tắt + dấu mã nguồn của hai lượt; xoá vùng
     tạm.

Phán (cổng G6 gọi ĐÚNG `cham_bien_nhan` — lệnh `kiem` cũng vậy):
  • mọi phân tích đã xong ở lượt gốc đều KHỚP ⇒ ✅;
  • có LỆCH mà dấu mã nguồn hai lượt trùng nhau ⇒ ❌ CHẶN — cùng mã + cùng dữ liệu khoá mà ra số khác: kết quả đã lưu
    không tái lập được (sửa tay sau khi chạy, hoặc nhánh không tất định) — lỗi liêm chính, bác sĩ quyết cho qua;
  • có LỆCH mà mã nguồn đã đổi sau lượt chạy (hay lượt cũ chưa ghi dấu) ⇒ ❌ bản nháp — chạy lại SAP rồi tái chạy;
  • biên nhận thiếu, cũ (chỉ mục/tóm tắt đổi sau khi tái chạy), bản sao không chạy được ⇒ ◌ «chưa đo được» + bản nháp —
    không bao giờ ✅.

Lệnh
  chay --study <mã> [--giu-tam]   tái chạy + ghi biên nhận (mã 0 khớp · 1 lệch · 2 không đo được · 3 từ chối)
  kiem --study <mã> [--json]      phán biên nhận hiện có bằng hàm của cổng (0 đạt · 1 chưa đạt/chặn · 2 chưa đo được)
Dữ liệu giả lập/khử định danh — không PII. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

TEP_BIEN_NHAN = "G6_tai_chay_tat_dinh.json"
PHIEN_BAN = "1.0.0"
CAN_KIEM = "Cần bác sĩ kiểm chứng."
#: mã nguồn bộ máy chép sang bản sao (khớp bản sao trọn vòng của giả lập: gia_lap_dinh_ky + gia_lap_tron_vong)
THU_MUC_MA = ("tools", "app", "config", "templates", "runtime", "scripts")
BO_QUA_CHEP = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "._*")
#: trạng thái một phân tích ở chỉ mục coi là ĐÃ XONG (cùng g6_quality_gate.TRANG_THAI_XONG)
TRANG_THAI_XONG = ("DA_CHAY", "DA_KIEM")
#: 23/12/2026 — SAP định trước là không chạy (chay_sap_g6.KHONG_CHAY_THEO_SAP): tái chạy phải ra cùng quyết định và
#: cùng lý do
KHONG_CHAY = "KHONG_CHAY_THEO_SAP"
DUNG_SAI_TUONG_DOI = 1e-6
DUNG_SAI_TUYET_DOI = 1e-12
SO_LE_TOI_THIEU_LAM_TRON, SO_LE_TOI_DA_LAM_TRON = 3, 8
#: khoá KHÔNG phải ước lượng của lượt chạy (mốc giờ, nhật ký, kiểm chéo tư vấn, hình) — bỏ qua cả nhánh con
KHOA_BO_QUA = frozenset({"luc", "chay_luc", "nhat_ky", "bieu_do", "kiem_cheo", "kiem_cheo_lech", "canh_bao",
                         "disclaimer", "ghi_chu", "phan_mem"})
TIEN_TO_BO_QUA = ("kiem_cheo",)
SO_LECH_GHI = 12
THOI_HAN = 4 * 3600


class TuChoi(RuntimeError):
    pass


class KhongDoDuoc(RuntimeError):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _doc(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _thu_muc(study: str, exports_goc: Path | None = None) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", study or ""):
        raise TuChoi(f"mã đề tài không hợp lệ: {study!r}")
    d = Path(exports_goc or BASE / "exports") / study
    if not d.is_dir():
        raise TuChoi(f"không có thư mục đề tài {d}")
    return d


# ════════════════════════════════════════════════════════════════════════════════════════════ đối chiếu số
def _bo_qua(khoa: str) -> bool:
    return khoa in KHOA_BO_QUA or khoa.startswith(TIEN_TO_BO_QUA)


def _la_so(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _so_le(x: float) -> int | None:
    """Số chữ số lẻ của giá trị ĐÃ LƯU (repr ngắn nhất); dạng mũ ⇒ None (đủ độ chính xác, không phải số làm tròn)."""
    r = repr(float(x))
    if "e" in r or "E" in r or "inf" in r or "nan" in r:
        return None
    return len(r.split(".", 1)[1].rstrip("0")) if "." in r else 0


def dung_sai(a: float, b: float) -> float:
    """Dung sai làm tròn cho hai số thực: tương đối 1e-6 (sàn 1e-12); giá trị lưu đã làm tròn tới d chữ số lẻ
    (3 ≤ d ≤ 8; d = số chữ số lẻ NHIỀU HƠN của hai bên — repr bỏ số 0 cuối nên bên ít chữ số hơn không cho biết độ làm
    tròn) thì nới tới đúng 1 đơn vị ở chữ số lẻ cuối: nhiễu dấu phẩy động có thể lật chữ số cuối khi giá trị chưa làm
    tròn nằm sát mép …5. Không nới với d ≤ 2 (0,5 ↔ 0,6 hay 1,96 ↔ 1,97 là khác thật, không phải nhiễu làm tròn)."""
    tol = max(DUNG_SAI_TUONG_DOI * max(abs(a), abs(b)), DUNG_SAI_TUYET_DOI)
    le = [x for x in (_so_le(a), _so_le(b)) if x is not None]
    if le and SO_LE_TOI_THIEU_LAM_TRON <= max(le) <= SO_LE_TOI_DA_LAM_TRON:
        tol = max(tol, 10.0 ** -max(le) * (1 + 1e-9))
    return tol


def _co_so(x: Any) -> bool:
    """Nhánh có ít nhất một số (bỏ qua khoá không phải ước lượng)."""
    if _la_so(x):
        return True
    if isinstance(x, dict):
        return any(_co_so(v) for k, v in x.items() if not _bo_qua(str(k)))
    if isinstance(x, list):
        return any(_co_so(v) for v in x)
    return False


class _BoDem:
    def __init__(self, so_chuoi: bool = False):
        self.so_chuoi = so_chuoi  # bằng chứng thủ tục (DA_KIEM): so cả chuỗi — không có ước lượng số nào
        self.n = 0
        self.lech: list[dict] = []
        self.lon_nhat = 0.0

    def them_lech(self, duong: str, goc: Any, moi: Any, ly_do: str) -> None:
        self.lech.append({"duong_dan": duong or "/", "goc": _ngan(goc), "tai_chay": _ngan(moi), "ly_do": ly_do})


def _ngan(x: Any) -> Any:
    if isinstance(x, (dict, list)):
        s = json.dumps(x, ensure_ascii=False)
        return s if len(s) <= 120 else s[:117] + "…"
    return x


def _so_cua_kiem_cheo(khoa: str, khoi: dict) -> bool:
    """Số của R đặt cạnh trạng thái `kiem_cheo_r` (kiểm định nội bộ bootstrap của mô hình dự báo) là số KIỂM CHÉO, không
    phải ước lượng của phân tích — bỏ qua như mọi khoá `kiem_cheo*`.

    24/12/2026: lượt tái chạy cố ý không gọi kiểm chéo ⇒ `bootstrap.r` luôn vắng ở lượt đó; trên máy có R, mọi đề tài mô
    hình dự báo bị chặn với câu «kết quả đã lưu không tái lập được» dù 100% ước lượng trùng khít. CI không cài R nên hai
    lượt cùng vắng và không ai thấy. Python ↔ R đã có trục kiểm chéo riêng ở G6."""
    return khoa == "r" and "kiem_cheo_r" in khoi


def _so_sanh(goc: Any, moi: Any, duong: str, bd: _BoDem) -> None:
    if isinstance(goc, dict) and isinstance(moi, dict):
        for k in sorted(set(goc) | set(moi), key=str):
            if _bo_qua(str(k)) or _so_cua_kiem_cheo(str(k), goc):
                continue
            con = f"{duong}.{k}" if duong else str(k)
            if k not in moi:
                if _co_so(goc[k]) or bd.so_chuoi:
                    bd.them_lech(con, goc[k], None, "thiếu ở bản tái chạy")
                continue
            if k not in goc:
                if _co_so(moi[k]) or bd.so_chuoi:
                    bd.them_lech(con, None, moi[k], "thừa ở bản tái chạy")
                continue
            _so_sanh(goc[k], moi[k], con, bd)
        return
    if isinstance(goc, list) and isinstance(moi, list):
        if len(goc) != len(moi):
            if _co_so(goc) or _co_so(moi) or bd.so_chuoi:
                bd.them_lech(duong, f"{len(goc)} phần tử", f"{len(moi)} phần tử", "độ dài danh sách khác")
            return
        for i, (a, b) in enumerate(zip(goc, moi)):
            _so_sanh(a, b, f"{duong}[{i}]", bd)
        return
    if _la_so(goc) and _la_so(moi):
        bd.n += 1
        if isinstance(goc, int) and isinstance(moi, int):
            if goc != moi:
                bd.them_lech(duong, goc, moi, "số nguyên khác")
            return
        a, b = float(goc), float(moi)
        if math.isnan(a) and math.isnan(b):
            return
        if not (math.isfinite(a) and math.isfinite(b)):  # vô cực/NaN chỉ khớp khi trùng hẳn
            if a != b:
                bd.them_lech(duong, goc, moi, "giá trị không hữu hạn khác")
            return
        lech = abs(a - b)
        if lech > dung_sai(a, b):
            bd.them_lech(duong, goc, moi, f"lệch {lech:.3g} > dung sai {dung_sai(a, b):.3g}")
        else:
            bd.lon_nhat = max(bd.lon_nhat, lech)
        return
    if isinstance(goc, bool) or isinstance(moi, bool):
        bd.n += 1
        if goc is not moi:
            bd.them_lech(duong, goc, moi, "giá trị logic khác")
        return
    if _la_so(goc) or _la_so(moi):  # số ↔ null/chuỗi/khối
        bd.n += 1
        bd.them_lech(duong, goc, moi, "kiểu khác (số ↔ không phải số)")
        return
    if goc is None and moi is None:
        return
    if bd.so_chuoi:
        bd.n += 1
        if goc != moi:
            bd.them_lech(duong, goc, moi, "khác")
    elif _co_so(goc) or _co_so(moi):  # khối có số ↔ chuỗi/null
        bd.them_lech(duong, goc, moi, "kiểu khác")


def doi_chieu(goc: Any, moi: Any, so_chuoi: bool = False) -> dict:
    """Đối chiếu hai cây JSON — {so_doi_chieu, so_lech, lech (≤ 12 dòng đầu), lech_lon_nhat (trong dung sai)}."""
    bd = _BoDem(so_chuoi)
    _so_sanh(goc, moi, "", bd)
    return {"so_doi_chieu": bd.n, "so_lech": len(bd.lech), "lech": bd.lech[:SO_LECH_GHI],
            "lech_lon_nhat": bd.lon_nhat}


def _doc_an_toan(p: Path) -> tuple[Any, str | None]:
    try:
        return _doc(p), None
    except FileNotFoundError:
        return None, "không có tệp"
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f"không đọc được ({type(exc).__name__})"


def doi_chieu_luot(d_goc: Path, d_moi: Path, cm_goc: dict, cm_moi: dict | None) -> dict:
    """Đối chiếu lượt gốc (thư mục đề tài thật) với lượt tái chạy (bản sao) — khối `phan_tich` + `khoi_chi_muc` + `ket`
    của biên nhận. Chỉ phân tích ĐÃ XONG ở lượt gốc được đối chiếu (chưa xong là việc của G6-AUTO-13)."""
    theo_id = {str(x.get("id")): x for x in (cm_moi or {}).get("phan_tich") or [] if isinstance(x, dict)}
    ket: list[dict] = []
    for x in cm_goc.get("phan_tich") or []:
        if not isinstance(x, dict) or x.get("trang_thai") not in (*TRANG_THAI_XONG, KHONG_CHAY):
            continue
        pid, gate = str(x.get("id")), str(x.get("gate") or "")
        muc: dict = {"id": pid, "vai": x.get("vai"), "gate": gate, "trang_thai_goc": x.get("trang_thai")}
        y = theo_id.get(pid)
        if y is None or y.get("trang_thai") != x.get("trang_thai"):
            tt = (y or {}).get("trang_thai") or "không có trong lượt tái chạy"
            ket.append(muc | {"trang_thai": "KHONG_DO_DUOC", "so_doi_chieu": 0, "so_lech": 0,
                              "ly_do": f"bản sao: {tt}" + (f" — {y.get('ly_do')}"[:300] if (y or {}).get("ly_do")
                                                           else "")})
            continue
        if x.get("trang_thai") == KHONG_CHAY:  # quyết định suy từ số đếm nằm trong lý do ⇒ so nguyên văn lý do
            khac = [k for k in ("ma_khong_chay", "ly_do") if x.get(k) != y.get(k)]
            p_goc = d_goc / f"{gate}_analysis_summary.json" if gate else None
            tom_tat = ({"tep": p_goc.name, "sha256": _sha(p_goc)} if p_goc is not None and p_goc.is_file() else None)
            ket.append(muc | {"trang_thai": "LECH" if khac else "KHOP", "tom_tat": tom_tat, "so_doi_chieu": 2,
                              "so_lech": len(khac), "lech_lon_nhat": 0.0,
                              "lech": [{"duong_dan": k, "goc": x.get(k), "tai_chay": y.get(k),
                                        "ly_do": "quyết định không chạy khác nhau"} for k in khac]})
            continue
        dem = {"so_doi_chieu": 0, "so_lech": 0, "lech": [], "lech_lon_nhat": 0.0}
        tom_tat = None
        p_goc = d_goc / f"{gate}_analysis_summary.json" if gate else None
        if p_goc is not None and p_goc.is_file():
            tom_tat = {"tep": p_goc.name, "sha256": _sha(p_goc)}
            a, loi_a = _doc_an_toan(p_goc)
            b, loi_b = _doc_an_toan(d_moi / p_goc.name)
            if loi_a or loi_b:
                ket.append(muc | {"trang_thai": "KHONG_DO_DUOC", "tom_tat": tom_tat, "so_doi_chieu": 0, "so_lech": 0,
                                  "ly_do": f"tóm tắt {'gốc ' + loi_a if loi_a else 'bản sao ' + str(loi_b)}"})
                continue
            dem = doi_chieu(a, b)
        # khối ước lượng của chỉ mục (bằng chứng thủ tục định tính không có tóm tắt ⇒ so cả chuỗi)
        dk = doi_chieu(x.get("uoc_luong"), y.get("uoc_luong"), so_chuoi=x.get("trang_thai") == "DA_KIEM")
        if x.get("so_voi_goc") is not None or y.get("so_voi_goc") is not None:  # độ nhạy so với phân tích gốc (SAP §9)
            ds = doi_chieu(x.get("so_voi_goc"), y.get("so_voi_goc"))
            dk = {"so_doi_chieu": dk["so_doi_chieu"] + ds["so_doi_chieu"], "so_lech": dk["so_lech"] + ds["so_lech"],
                  "lech": dk["lech"] + [dict(z, duong_dan="so_voi_goc." + z["duong_dan"]) for z in ds["lech"]],
                  "lech_lon_nhat": max(dk["lech_lon_nhat"], ds["lech_lon_nhat"])}
        dem = {"so_doi_chieu": dem["so_doi_chieu"] + dk["so_doi_chieu"], "so_lech": dem["so_lech"] + dk["so_lech"],
               "lech": (dem["lech"] + [dict(z, duong_dan="uoc_luong." + z["duong_dan"]) for z in dk["lech"]])
               [:SO_LECH_GHI], "lech_lon_nhat": max(dem["lech_lon_nhat"], dk["lech_lon_nhat"])}
        if dem["so_lech"]:
            tt = "LECH"
        elif dem["so_doi_chieu"]:
            tt = "KHOP"
        else:
            tt = "KHONG_DO_DUOC"
        ket.append(muc | {"trang_thai": tt, "tom_tat": tom_tat, **dem}
                   | ({"ly_do": "không có số nào để đối chiếu"} if tt == "KHONG_DO_DUOC" else {}))
    khoi = {}
    for ten in ("da_so_sanh", "gia_dinh"):  # khối chỉ mục tính từ tóm tắt — tái chạy phải ra cùng khối
        if (cm_goc.get(ten) is not None or (cm_moi or {}).get(ten) is not None) and cm_moi is not None:
            khoi[ten] = doi_chieu(cm_goc.get(ten), cm_moi.get(ten))
    # 23/12/2026: so sánh giữa các phân nhóm — chỉ mục lập trước khi có khối này thì G6-AUTO-05 đòi chạy lại, không tính
    # là lệch của phép tái chạy
    if isinstance(cm_goc.get("phan_nhom"), dict) and cm_moi is not None:
        khoi["phan_nhom"] = doi_chieu(cm_goc["phan_nhom"], cm_moi.get("phan_nhom"))
    if any(m["trang_thai"] == "LECH" for m in ket):
        tong = "LECH"
    elif not ket or any(m["trang_thai"] == "KHONG_DO_DUOC" for m in ket):
        tong = "KHONG_DO_DUOC"  # khối chỉ mục tính TỪ các phân tích: còn phân tích chưa đo thì chưa phán khối
    elif any(k["so_lech"] for k in khoi.values()):
        tong = "LECH"
    else:
        tong = "KHOP"
    return {"phan_tich": ket, "khoi_chi_muc": khoi, "ket": tong}


# ════════════════════════════════════════════════════════════════════════════════════════════ bản sao + tái chạy
def dung_ban_sao(goc: Path, dich: Path) -> Path:
    """Chép mã nguồn bộ máy sang `dich/repo` + `exports/` rỗng; trả gốc bản sao. Chép THẬT (không symlink) và kiểm bản
    sao tách khỏi repo thật — symlink bị resolve về repo thật thì đầu ra tái chạy rơi vào exports/ thật."""
    repo = Path(dich) / "repo"
    repo.mkdir(parents=True, exist_ok=False)
    for ten in THU_MUC_MA:
        nguon = Path(goc) / ten
        if nguon.is_dir():
            shutil.copytree(nguon, repo / ten, ignore=BO_QUA_CHEP, symlinks=False)
    (repo / "exports").mkdir()
    if (repo / "tools" / "chay_sap_g6.py").resolve().parents[1] != repo.resolve():
        raise TuChoi("bản sao không tách khỏi repo thật — dừng để không ghi vào exports/ thật")
    return repo


def _goc_tam() -> Path:
    """Vùng tạm đường dẫn NGẮN ngoài cây làm việc (cùng chỗ cầu nối SPSS dùng — cau_noi_spss._goc_tam_ngan)."""
    try:
        import cau_noi_spss as S  # noqa: PLC0415

        return S._goc_tam_ngan()
    except Exception:  # noqa: BLE001 — không nạp được cầu nối thì dùng thư mục tạm hệ thống
        return Path(tempfile.gettempdir())


def _chay_subprocess(repo: Path, study: str) -> tuple[int | None, str]:
    lenh = [sys.executable, str(repo / "tools" / "chay_sap_g6.py"), "chay", "--study", study, "--khong-ve"]
    try:
        r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=THOI_HAN,
                           stdin=subprocess.DEVNULL, cwd=repo, env=dict(os.environ), check=False)  # fmt: skip
        return r.returncode, (r.stdout or "") + ("\n--- stderr ---\n" + r.stderr if r.stderr else "")
    except subprocess.TimeoutExpired:
        return None, f"quá thời hạn {THOI_HAN} giây"


def _cac_tom_tat(d: Path, cm: dict) -> dict[str, str]:
    """{tên tệp tóm tắt: sha256} của mọi phân tích đã xong ở chỉ mục — để kiểm không ai sửa trong lúc tái chạy."""
    ra = {}
    for x in cm.get("phan_tich") or []:
        if isinstance(x, dict) and x.get("trang_thai") in (*TRANG_THAI_XONG, KHONG_CHAY) and x.get("gate"):
            p = d / f"{x['gate']}_analysis_summary.json"
            if p.is_file():
                ra[p.name] = _sha(p)
    return ra


def chay(study: str, exports_goc: Path | None = None, giu_tam: bool = False,
         chay_ban_sao: Callable[[Path, str], tuple[int | None, str]] | None = None) -> dict:
    """Tái chạy trên bản sao tạm + ghi biên nhận vào thư mục đề tài thật. Trả biên nhận.

    `chay_ban_sao(repo_tam, study) -> (mã thoát, nhật ký)` mặc định chạy `chay_sap_g6.py chay --khong-ve` của BẢN SAO
    bằng tiến trình con (test thay được để chạy trong tiến trình)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = _thu_muc(study, exports_goc)
    cm_p = d / CS6.TEP_KQ_JSON
    if not cm_p.is_file():
        raise KhongDoDuoc(f"chưa có chỉ mục {CS6.TEP_KQ_JSON} — chạy `python3 tools/chay_sap_g6.py chay --study "
                          f"{study}` trên dữ liệu đã khoá trước")
    sha_cm = _sha(cm_p)
    cm_goc, loi = _doc_an_toan(cm_p)
    if loi or not isinstance(cm_goc, dict):
        raise KhongDoDuoc(f"{CS6.TEP_KQ_JSON} {loi or 'không phải đối tượng JSON'} — chạy lại chay_sap_g6")
    tom_truoc = _cac_tom_tat(d, cm_goc)
    tam = Path(tempfile.mkdtemp(prefix="ebm-tc6-", dir=str(_goc_tam())))
    try:
        repo = dung_ban_sao(BASE, tam)
        d_moi = repo / "exports" / study
        shutil.copytree(d, d_moi, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "._*",
                                                                TEP_BIEN_NHAN), symlinks=False)
        # gỡ ĐẦU RA của lượt gốc khỏi bản sao (chỉ mục + mọi tóm tắt) — tệp có mặt sau khi chạy chắc chắn do lượt tái
        # chạy sinh ra (chỉ mục tái chạy có thể TRÙNG BYTE bản gốc khi cùng giây — không dùng băm để đoán «có ghi mới»)
        (d_moi / CS6.TEP_KQ_JSON).unlink(missing_ok=True)
        for p in d_moi.glob("*_analysis_summary.json"):
            p.unlink()
        ma, nhat_ky = (chay_ban_sao or _chay_subprocess)(repo, study)
        cm_moi, loi_moi = _doc_an_toan(d_moi / CS6.TEP_KQ_JSON)
        if loi_moi or not isinstance(cm_moi, dict):
            cm_moi = None  # bản sao không ghi được chỉ mục ⇒ không có gì để đối chiếu
        dc = doi_chieu_luot(d, d_moi, cm_goc, cm_moi)
    finally:
        if not giu_tam:
            shutil.rmtree(tam, ignore_errors=True)
    if _sha(cm_p) != sha_cm or _cac_tom_tat(d, cm_goc) != tom_truoc:
        raise KhongDoDuoc("chỉ mục/tóm tắt của đề tài đổi TRONG LÚC tái chạy — chạy lại khi không còn lượt nào ghi")
    if cm_moi is None and dc["ket"] != "LECH":
        dc["ket"] = "KHONG_DO_DUOC"
    bn = {
        "phien_ban": PHIEN_BAN,
        "study": study,
        "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
        "chi_muc": {"tep": CS6.TEP_KQ_JSON, "sha256": sha_cm,
                    "dau_dac_ta": (cm_goc.get("dac_ta") or {}).get("dau") if isinstance(cm_goc.get("dac_ta"), dict)
                    else None},
        "dau_ma_nguon": {"luot_goc": cm_goc.get("dau_ma_nguon"), "tai_chay": (cm_moi or {}).get("dau_ma_nguon")},
        "ban_sao": {"lenh": "chay_sap_g6.py chay --study <mã> --khong-ve (bản sao tạm, không kiểm chéo/biểu đồ)",
                    "ma_thoat": ma, "nhat_ky_cuoi": "\n".join(nhat_ky.strip().splitlines()[-8:])[-1500:]},
        "dung_sai": {"tuong_doi": DUNG_SAI_TUONG_DOI, "tuyet_doi": DUNG_SAI_TUYET_DOI,
                     "lam_tron": f"±1 đơn vị ở chữ số lẻ cuối khi giá trị lưu đã làm tròn tới "
                                 f"{SO_LE_TOI_THIEU_LAM_TRON}–{SO_LE_TOI_DA_LAM_TRON} chữ số lẻ",
                     "so_nguyen": "bằng hẳn"},
        **dc,
        "disclaimer": CAN_KIEM,
    }
    (d / TEP_BIEN_NHAN).write_text(json.dumps(bn, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return bn


# ════════════════════════════════════════════════════════════════════════════════════════════ phán (cổng dùng)
def cham_bien_nhan(thu_muc: Path) -> tuple[bool | None, bool, str]:
    """(đạt, chặn, chi tiết) của G6-AUTO-17 cho thư mục đề tài — cổng G6 và lệnh `kiem` gọi ĐÚNG hàm này.

    None = chưa đo được (không bao giờ ✅); False + chặn = cùng mã nguồn mà tái chạy ra số khác."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    lenh = "python3 tools/tai_chay_g6.py chay --study <mã>"
    cm_p, bn_p = Path(thu_muc) / CS6.TEP_KQ_JSON, Path(thu_muc) / TEP_BIEN_NHAN
    if not cm_p.is_file():
        return None, False, (f"chưa có chỉ mục {CS6.TEP_KQ_JSON} — chưa tái chạy được (chạy `chay_sap_g6.py chay` "
                             f"rồi `{lenh}`)")
    if not bn_p.is_file():
        return None, False, (f"chưa tái chạy tất định — chạy `{lenh}` (chạy lại SAP trên bản sao tạm, đối chiếu từng "
                             "ước lượng với tóm tắt đã lưu)")
    bn, loi = _doc_an_toan(bn_p)
    cm, loi_cm = _doc_an_toan(cm_p)
    if loi or not isinstance(bn, dict):
        return None, False, f"{TEP_BIEN_NHAN} {loi or 'không phải đối tượng JSON'} — chạy lại `{lenh}`"
    if loi_cm or not isinstance(cm, dict):
        return None, False, f"{CS6.TEP_KQ_JSON} {loi_cm or 'không phải đối tượng JSON'} — chưa đối chiếu được"
    if ((bn.get("chi_muc") or {}) if isinstance(bn.get("chi_muc"), dict) else {}).get("sha256") != _sha(cm_p):
        return None, False, (f"biên nhận tái chạy thuộc lượt chạy KHÁC (chỉ mục đã đổi sau khi tái chạy) — chạy lại "
                             f"`{lenh}`")
    theo_id = {str(m.get("id")): m for m in bn.get("phan_tich") or [] if isinstance(m, dict)}
    cu, lech, chua, khop = [], [], [], []
    for x in cm.get("phan_tich") or []:
        if not isinstance(x, dict) or x.get("trang_thai") not in (*TRANG_THAI_XONG, KHONG_CHAY):
            continue
        pid = str(x.get("id"))
        m = theo_id.get(pid)
        if m is None:
            cu.append(f"{pid} (không có trong biên nhận)")
            continue
        tt = (m.get("tom_tat") or {}) if isinstance(m.get("tom_tat"), dict) else {}
        p = Path(thu_muc) / f"{x.get('gate')}_analysis_summary.json"
        if tt.get("sha256") and (not p.is_file() or _sha(p) != tt["sha256"]):
            cu.append(f"{pid} (tóm tắt {p.name} đổi sau khi tái chạy)")
            continue
        if not tt and p.is_file():
            cu.append(f"{pid} (biên nhận không gắn băm tóm tắt {p.name})")
            continue
        if m.get("trang_thai") == "LECH":
            dau = "; ".join(f"{z.get('duong_dan')}: {z.get('goc')} → {z.get('tai_chay')}"
                            for z in (m.get("lech") or [])[:2] if isinstance(z, dict))
            lech.append(f"{pid} ({m.get('so_lech')} số lệch — {dau})"[:300])
        elif m.get("trang_thai") == "KHOP" and _la_so(m.get("so_doi_chieu")) and m["so_doi_chieu"] > 0:
            khop.append(m)
        else:
            chua.append(f"{pid} ({m.get('ly_do') or m.get('trang_thai') or 'không rõ'})"[:200])
    if cu:
        return None, False, f"biên nhận tái chạy CŨ — {', '.join(cu[:4])}; chạy lại `{lenh}`"
    kci = bn.get("khoi_chi_muc") if isinstance(bn.get("khoi_chi_muc"), dict) else {}
    lech += [f"khối chỉ mục «{k}» ({v.get('so_lech')} số lệch)" for k, v in kci.items()
             if isinstance(v, dict) and v.get("so_lech") and not chua]  # khối tính từ các phân tích
    if lech:
        dmn = bn.get("dau_ma_nguon") if isinstance(bn.get("dau_ma_nguon"), dict) else {}
        if dmn.get("luot_goc") and dmn.get("luot_goc") == dmn.get("tai_chay"):
            return False, True, ("CÙNG mã nguồn bộ máy + cùng dữ liệu khoá mà tái chạy ra số KHÁC — kết quả đã lưu "
                                 "không tái lập được (tóm tắt sửa sau khi chạy, hoặc nhánh phân tích không tất định): "
                                 + " | ".join(lech[:3]) + " — CHẶN; bác sĩ quyết cho qua")[:900]
        return False, False, ("tái chạy lệch nhưng mã nguồn bộ máy đã đổi sau lượt chạy (hoặc lượt cũ chưa ghi dấu mã "
                              "nguồn) — chạy lại `chay_sap_g6.py chay` rồi `" + lenh + "`: "
                              + " | ".join(lech[:3]))[:900]
    if chua:
        return None, False, f"chưa tái chạy được {len(chua)} phân tích: {', '.join(chua[:4])}"[:900]
    if not khop:
        return None, False, "chỉ mục chưa có phân tích nào đã xong — chưa có gì để tái chạy"
    tong = sum(int(m["so_doi_chieu"]) for m in khop)
    lon = max(float(m.get("lech_lon_nhat") or 0.0) for m in khop)
    return True, False, (f"tái chạy trên bản sao tạm: {len(khop)} phân tích · {tong} số đối chiếu KHỚP tóm tắt đã lưu "
                         f"(lệch lớn nhất {lon:.2g}; dung sai tương đối {DUNG_SAI_TUONG_DOI:g} hoặc 1 đơn vị chữ số lẻ "
                         f"cuối) — biên nhận {bn.get('luc')}")


# ════════════════════════════════════════════════════════════════════════════════════════════ CLI
def _in_bien_nhan(bn: dict) -> None:
    for m in bn.get("phan_tich") or []:
        ky = {"KHOP": "✓", "LECH": "✗", "KHONG_DO_DUOC": "◌"}.get(m.get("trang_thai"), "?")
        print(f"{ky} {m.get('id')} ({m.get('vai')}, {m.get('gate')}): {m.get('trang_thai')} · "
              f"{m.get('so_doi_chieu')} số đối chiếu" + (f" · {m.get('so_lech')} lệch" if m.get("so_lech") else "")
              + (f" — {m.get('ly_do')}" if m.get("ly_do") else ""))
        for z in (m.get("lech") or [])[:5]:
            print(f"     {z.get('duong_dan')}: {z.get('goc')} → {z.get('tai_chay')} ({z.get('ly_do')})")
    for k, v in (bn.get("khoi_chi_muc") or {}).items():
        print(f"{'✗' if v.get('so_lech') else '✓'} khối chỉ mục «{k}»: {v.get('so_doi_chieu')} số"
              + (f" · {v.get('so_lech')} lệch" if v.get("so_lech") else ""))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="G6-AUTO-17 — tái chạy tất định trên bản sao tạm. " + CAN_KIEM)
    sp = ap.add_subparsers(dest="lenh", required=True)
    c = sp.add_parser("chay", help="tái chạy SAP trên bản sao tạm + ghi biên nhận")
    c.add_argument("--study", required=True)
    c.add_argument("--giu-tam", action="store_true", help="giữ vùng tạm để soi (mặc định xoá)")
    k = sp.add_parser("kiem", help="phán biên nhận hiện có bằng hàm của cổng G6")
    k.add_argument("--study", required=True)
    k.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.lenh == "chay":
            print(f"▶ Tái chạy SAP G6 của {a.study} trên bản sao tạm (có thể mất vài phút)…", flush=True)
            bn = chay(a.study, giu_tam=a.giu_tam)
            _in_bien_nhan(bn)
            print(f"\n══ Tái chạy tất định — {a.study}: {bn['ket']} ══\n✓ {TEP_BIEN_NHAN}\n{CAN_KIEM}")
            return {"KHOP": 0, "LECH": 1}.get(bn["ket"], 2)
        d = _thu_muc(a.study)
        dat, chan, chi_tiet = cham_bien_nhan(d)
        if a.json:
            print(json.dumps({"dat": dat, "chan": chan, "chi_tiet": chi_tiet, "disclaimer": CAN_KIEM},
                             ensure_ascii=False, indent=1))
        else:
            print(f"{'✅' if dat else ('❌' if dat is False else '◌')} G6-AUTO-17{' (CHẶN)' if chan else ''}: "
                  f"{chi_tiet}\n{CAN_KIEM}")
        return 0 if dat else (1 if dat is False else 2)
    except KhongDoDuoc as e:
        print(f"⚪ Không đo được: {e}", file=sys.stderr)
        return 2
    except TuChoi as e:
        print(f"✗ Từ chối: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
