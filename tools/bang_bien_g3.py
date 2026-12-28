#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BẢNG BỘ BIẾN G3 CHO PI DUYỆT — `exports/<mã>/G3_BO_BIEN_SO_<mã>.md` (G3-T2, bác sĩ chọn 15/11/2026).

Vì sao: G5-AUTO-11 (`doi_chieu_bien_de_cuong.py`) đòi bộ biến máy khớp một NGUỒN NGƯỜI DUYỆT — bảng biến số của đề cương
nộp Hội đồng hoặc `G3_BO_BIEN_SO_<mã>.md`. Giả lập trọn lần 3 (15/11/2026) đo được: không công cụ nào sinh tệp `.md` đó,
không agent nào được dạy, nên đề tài mới kẹt ở G5. Bác sĩ chọn: «Agent bien-so-nghien-cuu soạn thêm
G3_BO_BIEN_SO_<mã>.md cho PI đọc và duyệt … Giữ nguyên ý của #266: dữ liệu máy phải khớp một nguồn do người duyệt.»

Công cụ dựng bảng từ bộ biến máy (`_bo-bien-rieng.csv` + `_bien-phai-sinh.csv` + `_ma-tran-muc-tieu-bien.csv` +
`_ma-thieu-theo-bien.csv`). Đối chiếu máy với bảng do chính máy sinh ra là vòng tròn, nên:
  • bảng có DẤU MÁY SOẠN (`<!-- BANG-BIEN-G3: … -->`) chỉ được tính là nguồn người duyệt khi PI đã ghi
    `study_meta.json → gate_params.G3.bo_bien_so_duyet = {"reviewed_at": "<ISO-8601>", "dau_van_tay": "<dấu>"}`, với dấu
    trùng nội dung HIỆN TẠI (cùng cơ chế với G3-HUMAN-06, `cong_song.xac_nhan_gan_noi_dung`). Sửa bảng sau khi ghi thì
    xác nhận mất hiệu lực. AGENT KHÔNG GHI xác nhận này;
  • bảng KHÔNG có dấu máy soạn (người soạn tay, vd bảng btm 28/10/2026 chủ nhiệm đã duyệt trong văn bản) vẫn được tính
    như trước (#266);
  • khung trạng thái giữa `<!-- TRANG-THAI:BAT-DAU -->` và `<!-- TRANG-THAI:KET-THUC -->` KHÔNG tính vào dấu, nên PI đổi
    dòng «[CẦN PI DUYỆT]» thành «ĐÃ DUYỆT <ngày>» mà không phải ghi lại dấu.

Trạng thái (`trang_thai()`): KHONG_CO · NGUOI_SOAN · CHUA_DUYET · XAC_NHAN_LECH · DA_DUYET.
Chỉ NGUOI_SOAN và DA_DUYET là nguồn người duyệt.

Ghi tệp: chỉ khi chưa có, hoặc bản máy soạn CHƯA duyệt mà nội dung không bị sửa tay. Không bao giờ ghi đè bảng do người
soạn, bảng đã được duyệt, hay bảng đã bị sửa tay (`--ghi-de` chỉ mở được trường hợp sửa tay/xác nhận lệch của bản máy
soạn; bảng đang có xác nhận hợp lệ thì PI phải gỡ xác nhận trước). Ngoại lệ DUY NHẤT cho bảng người soạn
(`--thay-ban-da-luu`, 12/12/2026): thay đổi bộ biến đã được quyết qua CAPA và bảng cũ đã nằm NGUYÊN VẸN trong bản lưu
bất biến P-13 — xem `cho_thay_bang_nguoi_soan()`; bản thay vào là bản nháp máy CHƯA DUYỆT, PI duyệt lại.

KẾ THỪA bảng đã duyệt (12/12/2026, CAPA-20261212-01 BTM): bảng người soạn v1 có những phần máy KHÔNG sinh được từ
nguồn — bốn cột «Nhóm · Vai trò · Mã chuẩn · Lý do» của từng trường, quy tắc trích chung, bảng ánh xạ tên xét nghiệm,
danh mục mã trích, lịch sử quyết định của chủ nhiệm. Lần thay đầu tiên bản máy soạn bỏ hết các phần đó: PI duyệt một
bảng mất nội dung đã duyệt mà gói trình không nói, và `sinh_bo_bien_xlsx` không còn nguồn cho sheet Danh_muc_ma /
Anh_xa_xet_nghiem (CI đỏ ở chốt xlsx dữ liệu thật). Nay khi sổ khoá có bản lưu bất biến của phiên bản G3 hiện hành
(`ban_luu_hien_hanh()`, SHA khớp sổ), `soan` chép NGUYÊN VĂN mọi mục cấp 2 của bản lưu mà máy không sinh lại
(`MUC_MAY_SINH_LAI`) và bốn cột theo tên trường (trường đại diện nhóm lặp lấy dòng ô 1 của bảng cũ); thiếu thì để «—»
và đưa vào «Điểm PI cần xem tay». Phần kế thừa nằm trong vùng tính dấu ⇒ PI duyệt cả nó.

CHỖ KẾ THỪA ĐÃ LỖI THỜI (28/12/2026): chép nguyên văn thì chép cả điều đã được quyết khác sau khi khoá bản trước, và
PI duyệt một bảng tự nói hai điều. Agent khai từng chỗ ở `_dinh-chinh-ke-thua.csv` (cột `chu_cu,nay_la,theo`); máy giữ
chữ cũ, ghi «[nay là: …]» ngay sau nó và liệt kê mọi chỗ ở đầu phần kế thừa (tệp xlsx dựng từ bảng nên mang theo).
`chu_cu` phải nằm trọn trong một dòng của phần chép; sai một dòng khai thì không soạn, vì đính chính không trỏ vào đâu
làm PI tưởng đã đọc hết chỗ cũ. Trường MỚI (bảng trước không có) khai bốn cột ngay ở «Field Annotation» của bộ biến:
«Nhóm: …; Vai trò: …; Mã chuẩn: …; Lý do: …»; khai thiếu một cột thì để «—».

Lệnh:
  python3 tools/bang_bien_g3.py soan --study <mã> [--ghi] [--ghi-de] [--thay-ban-da-luu]
      mã 0 đã ghi/xem trước · 1 từ chối · 2 thiếu đầu vào
  python3 tools/bang_bien_g3.py trang-thai --study <mã> [--json]
      mã 0 là nguồn người duyệt · 1 chưa · 2 chưa có bảng
  python3 tools/bang_bien_g3.py duyet --study <mã> [--xac-nhan]
      gói trình PI duyệt (chỉ đọc: chỗ khác bản đã duyệt, việc phải làm trước). `--xac-nhan`: CHỈ PI tự chạy ở terminal,
      gõ DONG-Y thì công cụ ghi xác nhận gắn dấu — thay cho sửa tay `study_meta.json` (26/12/2026). Còn công thức chưa
      duyệt ⇒ chưa mời duyệt bảng, vì duyệt công thức làm bảng đổi và phải duyệt lại. Không gõ DONG-Y ⇒ mọi tệp nguyên
      vẹn, kể cả bảng vừa soạn lại để PI đọc.
      mã 0 sẵn sàng/đã duyệt · 1 còn việc trước hoặc không gõ DONG-Y · 2 không đo được · 3 không có terminal

Chỉ đọc bộ biến máy; không ký, không đổi cổng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

try:  # stdout UTF-8 trên Windows
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, ValueError):
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cong_song as CS  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

TEP_MA_THIEU = "_ma-thieu-theo-bien.csv"
DAU_MAY = "<!-- BANG-BIEN-G3:"
MOC_TT_BD = "<!-- TRANG-THAI:BAT-DAU -->"
MOC_TT_KT = "<!-- TRANG-THAI:KET-THUC -->"
KHOA_DUYET = "bo_bien_so_duyet"
NHAN_CHO_DUYET = "[CẦN PI DUYỆT]"

KHONG_CO = "KHONG_CO"
NGUOI_SOAN = "NGUOI_SOAN"
CHUA_DUYET = "CHUA_DUYET"
XAC_NHAN_LECH = "XAC_NHAN_LECH"
DA_DUYET = "DA_DUYET"
LA_NGUON_NGUOI_DUYET = frozenset({NGUOI_SOAN, DA_DUYET})

_DAU_NGUON_RE = re.compile(r"dau_nguon=([0-9a-f]{8,64})")
_DAU_SOAN_RE = re.compile(r"dau_soan=([0-9a-f]{8,64})")
_DAU_KHUNG_RE = re.compile(r"dau_khung=([0-9a-f]{8,64})")
_CHO_DAU_SOAN = "dau_soan=0000000000000000"
_CHO_DAU_KHUNG = "dau_khung=0000000000000000"
#: Dấu CẤU TRÚC mà chỉ bộ soạn này đặt vào tệp — còn bất kỳ dấu nào mà mất dòng dấu máy ⇒ dấu máy bị gỡ (không phải
#: bảng người soạn). KHÔNG dùng câu chữ («Máy soạn ngày…»): bảng btm người duyệt 28/10 có câu đó mà không có dấu nào.
_DAU_CAU_TRUC_MAY = (MOC_TT_BD, MOC_TT_KT, NHAN_CHO_DUYET, "dau_soan=", "dau_nguon=")

#: Đầu tiêu đề (bỏ số mục, chữ thường) của các mục cấp 2 mà máy SINH LẠI từ nguồn — không kế thừa từ bản lưu.
MUC_MAY_SINH_LAI = ("cách dùng", "tóm tắt", "bảng bộ biến", "biến phái sinh", "ma trận mục tiêu", "mã thiếu",
                    "điểm pi cần xem tay", "nội dung kế thừa")
#: Bốn cột người soạn của bảng trường — `sinh_bo_bien_xlsx.COT_THEM_BO_BIEN` đọc đúng các tên này.
COT_KE_THUA = ("Nhóm", "Vai trò", "Mã chuẩn", "Lý do")
TEP_NHOM_LAP = "_nhom-lap.csv"
#: Chỗ của phần kế thừa đã được thay sau khi khoá bản trước (tệp tuỳ chọn, agent khai).
TEP_DINH_CHINH = "_dinh-chinh-ke-thua.csv"
COT_DINH_CHINH = ("chu_cu", "nay_la", "theo")
_BON_COT_RE = re.compile(r"(?:^|;)\s*(Nhóm|Vai trò|Mã chuẩn|Lý do):\s*(.*?)\s*"
                         r"(?=;\s*(?:Nhóm|Vai trò|Mã chuẩn|Lý do|Tên SPSS):|;?\s*$)")
_MUC2_RE = re.compile(r"^##\s+(?:\d+\.\s*)?(.+?)\s*$")
_DONG_KE_MD_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def ten_tep(study: str) -> str:
    return f"G3_BO_BIEN_SO_{study}.md"


def lenh_duyet_bang(study: str) -> str:
    """Lệnh in gói trình PI duyệt bảng — mọi nơi nhắc PI dùng chung một lối."""
    return f"python3 tools/bang_bien_g3.py duyet --study {study}"


# ───────────────────────────── dấu vân tay ─────────────────────────────
def than_bang(chu: str) -> str:
    """Phần tính dấu: sau khung trạng thái (nếu có), CRLF→LF, bỏ khoảng trắng cuối dòng và dòng trống cuối tệp.
    Bộ đọc G5-AUTO-11 (`doi_chieu_bien_de_cuong.doc_bo_bien_g3`) cũng CHỈ đọc phần này của bảng máy soạn — vùng không
    tính dấu thì không được góp nội dung vào đối chiếu (thẩm định #274, ĐỎ 2)."""
    chu = chu.replace("\r\n", "\n")
    if MOC_TT_KT in chu:
        chu = chu.split(MOC_TT_KT, 1)[1]
    return "\n".join(d.rstrip() for d in chu.split("\n")).strip("\n")


def _vung_ngoai_dau(chu: str) -> str:
    """Phần TRƯỚC thân bảng (tiêu đề + khung trạng thái) — không tính dấu."""
    chu = chu.replace("\r\n", "\n")
    return chu.split(MOC_TT_KT, 1)[0] if MOC_TT_KT in chu else ""


def _khung_trang_thai(chu: str) -> str:
    chu = chu.replace("\r\n", "\n")
    if MOC_TT_BD not in chu or MOC_TT_KT not in chu:
        return ""
    return "\n".join(d.rstrip() for d in chu.split(MOC_TT_BD, 1)[1].split(MOC_TT_KT, 1)[0].split("\n")).strip("\n")


def _bam(van_ban: str) -> str:
    """16 hex SHA-256 giữ NGUYÊN ranh giới dòng và từng ký tự (thẩm định #274, ĐỎ 1: cong_song.dau_van_tay gộp mọi
    khoảng trắng kể cả xuống dòng + NFC ⇒ chèn một dòng trống/nối hàng làm bộ đọc bảng đọc khác mà dấu không đổi)."""
    return hashlib.sha256(van_ban.encode("utf-8")).hexdigest()[:16]


def dau_bang(chu: str) -> str:
    return _bam(than_bang(chu))


# Cột của _bien-phai-sinh.csv KHÔNG thuộc định nghĩa biến: dấu ký duyệt công thức của thống kê viên (bien_phai_sinh
# duyet). Ký duyệt sau khi khoá G5 là đúng quy trình (SPSS/R: khoá G5 → bien_phai_sinh kiem → G6) nên không được làm
# MT-12 báo «bộ biến máy đã đổi sau khi soạn bảng» (đo 17/11/2026 trên giả lập chẩn đoán: chỉ cột này đổi).
_COT_KY_DUYET_PHAI_SINH = ("nguoi_duyet",)


def _sha_csv_bo_cot(p: Path, bo: Sequence[str]) -> str:
    """SHA-256 nội dung CSV sau khi bỏ các cột `bo` (CRLF→LF như cong_song.dau_van_tay_tep); vắng ⇒ «<vắng>»."""
    import csv  # noqa: PLC0415
    import io  # noqa: PLC0415

    try:
        chu = Path(p).read_bytes().replace(b"\r\n", b"\n").decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        try:
            return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        except OSError:
            return "<vắng>"
    dong = list(csv.reader(io.StringIO(chu)))
    if not dong:
        return hashlib.sha256(b"").hexdigest()
    giu = [i for i, c in enumerate(dong[0]) if c.strip() not in bo]
    ra = io.StringIO()
    csv.writer(ra, lineterminator="\n").writerows([[r[i] if i < len(r) else "" for i in giu] for r in dong])
    return hashlib.sha256(ra.getvalue().encode("utf-8")).hexdigest()


def dau_nguon(out_dir: Path) -> str:
    """Dấu nguồn của bảng (từ 17/11/2026 bỏ cột ký duyệt công thức phái sinh — `_COT_KY_DUYET_PHAI_SINH`)."""
    d = Path(out_dir)
    phan = []
    for p in (d / MT.TEP_BO_BIEN, d / MT.TEP_PHAI_SINH, d / MT.TEP_MA_TRAN, d / TEP_MA_THIEU):
        if p.name == MT.TEP_PHAI_SINH:
            phan.append(_sha_csv_bo_cot(p, _COT_KY_DUYET_PHAI_SINH))
            continue
        try:
            phan.append(hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
        except OSError:
            phan.append("<vắng>")
    if (d / TEP_DINH_CHINH).is_file():  # chỉ tính khi có, để dấu của mọi bảng đã soạn trước đây giữ nguyên
        phan.append(hashlib.sha256((d / TEP_DINH_CHINH).read_bytes().replace(b"\r\n", b"\n")).hexdigest())
    return CS.dau_van_tay(*phan)


def _dau_nguon_v1(out_dir: Path) -> str:
    """Dấu nguồn kiểu trước 17/11/2026 (băm nguyên tệp) — bảng đã soạn trước đó ghi dấu này, vẫn nhận để không báo đỏ
    giả cho bảng cũ."""
    d = Path(out_dir)
    them = [d / TEP_DINH_CHINH] if (d / TEP_DINH_CHINH).is_file() else []
    return CS.dau_van_tay_tep(d / MT.TEP_BO_BIEN, d / MT.TEP_PHAI_SINH, d / MT.TEP_MA_TRAN, d / TEP_MA_THIEU, *them)


def _bo_dong_dau_may(than: str) -> str:
    return "\n".join(d for d in than.split("\n") if not d.startswith(DAU_MAY))


def dau_noi_dung_khong_dau_may(chu: str) -> str:
    """Dấu phần thân trừ dòng dấu máy — so với `dau_soan` để biết bảng có bị sửa sau khi máy soạn không."""
    return _bam(_bo_dong_dau_may(than_bang(chu)))


def dau_khung(chu: str) -> str:
    """Dấu khung trạng thái — so với `dau_khung` để biết PI/người đã ghi vào khung (thẩm định #274, VÀNG 6)."""
    return _bam(_khung_trang_thai(chu))


def _dau_trong_dong_may(chu: str, mau: "re.Pattern[str]") -> Optional[str]:
    if DAU_MAY not in chu:
        return None
    m = mau.search(chu.split(DAU_MAY, 1)[1].split("-->", 1)[0])
    return m.group(1) if m else None


def bi_sua_sau_khi_soan(chu: str) -> bool:
    """True khi thân bảng HOẶC khung trạng thái khác lúc máy soạn (người đã sửa/ghi chú), hoặc dòng dấu máy thiếu
    dau_soan/dau_khung (không biết ⇒ coi là có)."""
    goc = _dau_trong_dong_may(chu, _DAU_SOAN_RE)
    goc_khung = _dau_trong_dong_may(chu, _DAU_KHUNG_RE)
    return (goc is None or goc != dau_noi_dung_khong_dau_may(chu)
            or goc_khung is None or goc_khung != dau_khung(chu))


# ───────────────────────────── trạng thái duyệt ─────────────────────────────
def trang_thai(out_dir: Path, study: str, meta: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Trạng thái bảng G3 và xác nhận PI. Không đọc được tệp ⇒ coi như CHƯA duyệt (không bao giờ «đạt» im lặng)."""
    p = Path(out_dir) / ten_tep(study)
    ra: Dict[str, Any] = {"tep": p.name, "trang_thai": KHONG_CO, "ly_do": f"chưa có {p.name}", "dau_hien_tai": None,
                          "nguon_doi": None, "sua_sau_khi_soan": None, "la_nguon_nguoi_duyet": False}
    if not p.is_file():
        return ra
    ra["doc_duoc"] = True
    try:
        chu = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        ra.update(trang_thai=XAC_NHAN_LECH, doc_duoc=False,
                  ly_do=f"không đọc được {p.name} dạng UTF-8 ({type(e).__name__}) — lưu lại bằng UTF-8")
        return ra
    if DAU_MAY not in chu:
        con = [x for x in _DAU_CAU_TRUC_MAY if x in chu]
        if con:  # thẩm định #274, VÀNG 3: gỡ một dòng chú thích không biến bản nháp máy thành «người soạn»
            ra.update(trang_thai=CHUA_DUYET,
                      ly_do=(f"dòng dấu máy đã bị gỡ nhưng tệp còn dấu của bản máy soạn ({', '.join(con[:3])}) — vẫn "
                             "là bản nháp máy CHƯA duyệt; soạn lại bằng bang_bien_g3.py rồi PI duyệt, hoặc người soạn "
                             "lại bảng (bỏ hết khung trạng thái của máy)"))
            return ra
        ra.update(trang_thai=NGUOI_SOAN, la_nguon_nguoi_duyet=True,
                  ly_do="bảng do người soạn (không có dấu máy soạn) — tính là nguồn người duyệt như trước")
        return ra
    dau = dau_bang(chu)
    ra["dau_hien_tai"] = dau
    goc_nguon = _dau_trong_dong_may(chu, _DAU_NGUON_RE)
    if goc_nguon:
        ra["nguon_doi"] = goc_nguon not in (dau_nguon(out_dir), _dau_nguon_v1(out_dir))
    ra["sua_sau_khi_soan"] = bi_sua_sau_khi_soan(chu)
    if any(d.lstrip().startswith("|") for d in _vung_ngoai_dau(chu).split("\n")):
        # thẩm định #274, ĐỎ 2: bảng đặt ngoài vùng tính dấu không được lặng lẽ bỏ qua/được đọc — coi là sửa tay.
        ra.update(trang_thai=XAC_NHAN_LECH,
                  ly_do="có bảng nằm NGOÀI vùng tính dấu (tiêu đề/khung trạng thái) — mọi bảng biến phải nằm dưới "
                        "dòng dấu máy; chuyển vào thân bảng rồi PI duyệt lại")
        return ra
    meta = dict(meta) if meta is not None else MT.doc_meta(Path(out_dir))
    xn = MT._gp(meta, "G3").get(KHOA_DUYET)
    if not xn:
        ra.update(trang_thai=CHUA_DUYET,
                  ly_do=(f"bản máy soạn CHƯA được PI duyệt — chưa có gate_params.G3.{KHOA_DUYET} (dấu cần duyệt {dau});"
                         f" PI đọc bảng rồi tự chạy `{lenh_duyet_bang(study)} --xac-nhan`, gõ DONG-Y"))
        return ra
    ok, ly = CS.xac_nhan_gan_noi_dung(xn, dau)
    ra.update(trang_thai=DA_DUYET if ok else XAC_NHAN_LECH, la_nguon_nguoi_duyet=ok,
              ly_do=("PI đã duyệt đúng nội dung hiện tại" if ok else f"xác nhận PI không còn hiệu lực: {ly}"))
    return ra


# ───────────────────────────── dựng bảng ─────────────────────────────
def _o(v: Any) -> str:
    """Ô bảng Markdown: một dòng, không có «|» (bộ đọc bảng tách cột theo «|»)."""
    return " ".join(str(v or "").replace("|", "/").split())


def loai_truong(row: Mapping[str, str]) -> str:
    ft = str(row.get("Field Type") or "").strip().lower()
    val = str(row.get("Text Validation Type OR Show Slider Number") or "").strip().lower()
    if ft == "text":
        if not val:
            return "chữ tự do"
        if val == "integer":
            return "số nguyên"
        m = re.fullmatch(r"number_(\d)dp(?:_comma_decimal)?", val)
        if m:
            return f"số ({m.group(1)} chữ số lẻ)"
        if val.startswith("number"):
            return "số"
        if val.startswith("datetime"):
            return "ngày giờ"
        if val.startswith("date"):
            return "ngày"
        if val.startswith("time"):
            return "giờ"
        return f"chữ ({val})"
    return {"notes": "văn bản dài", "radio": "chọn một", "dropdown": "chọn một (danh sách)", "checkbox": "chọn nhiều",
            "yesno": "có/không", "truefalse": "đúng/sai", "calc": "tính tự động (calc)", "slider": "thanh trượt",
            "descriptive": "mô tả (không nhập)", "file": "tệp đính kèm"}.get(ft, ft or "—")


def _lua_chon(choices: str) -> List[Tuple[str, str]]:
    ra = []
    for doan in str(choices or "").split("|"):
        if "," in doan:
            ma, nhan = doan.split(",", 1)
            ra.append((ma.strip(), nhan.strip()))
        elif doan.strip():
            ra.append((doan.strip(), ""))
    return ra


def gia_tri_hop_le(row: Mapping[str, str]) -> str:
    """Cách viết bộ đọc G5-AUTO-11 hiểu: ô chọn «1, Có; 0, Không»; ô số «min – max»."""
    ft = str(row.get("Field Type") or "").strip().lower()
    if ft in ("radio", "dropdown", "checkbox"):
        return "; ".join(f"{m}, {n}" for m, n in _lua_chon(row.get("Choices, Calculations, OR Slider Labels") or ""))
    if ft == "yesno":
        return "1, Có; 0, Không"
    if ft == "truefalse":
        return "1, Đúng; 0, Sai"
    if ft == "calc":
        return "công thức: " + str(row.get("Choices, Calculations, OR Slider Labels") or "").strip()
    if ft == "slider":
        # thẩm định #274, VÀNG 5: nhãn thanh trượt «0 = … | 100 = …» trong ô này làm G5-AUTO-11 đọc «100 =» thành mã đặc
        # biệt chưa khai ⇒ LỆCH giả kéo dài sau khi PI duyệt. Ô chỉ ghi khoảng; nhãn sang cột Ghi chú.
        lo = str(row.get("Text Validation Min") or "").strip() or "0"
        hi = str(row.get("Text Validation Max") or "").strip() or "100"
        return f"{lo} – {hi}"
    if ft == "text":
        val = str(row.get("Text Validation Type OR Show Slider Number") or "").strip().lower()
        lo = str(row.get("Text Validation Min") or "").strip()
        hi = str(row.get("Text Validation Max") or "").strip()
        if lo and hi:
            return f"{lo} – {hi}"
        if lo:
            return f"≥ {lo}"
        if hi:
            return f"≤ {hi}"
        if val.startswith("date"):
            return "ngày hợp lệ (YYYY-MM-DD)"
        if val.startswith(("number", "integer")):
            return "số bất kỳ (chưa khai khoảng)"
        return "chữ tự do"
    if ft == "notes":
        return "văn bản tự do"
    return "—"


def _ma_tran_theo_bien(dong: Optional[Sequence[Mapping[str, str]]]) -> Dict[str, List[Mapping[str, str]]]:
    ra: Dict[str, List[Mapping[str, str]]] = {}
    for r in dong or []:
        b = str(r.get("bien") or "").strip()
        if b:
            ra.setdefault(b, []).append(r)
    return ra


def _gop(ds: Sequence[str]) -> str:
    ra: List[str] = []
    for x in ds:
        x = str(x or "").strip()
        if x and x not in ra:
            ra.append(x)
    return "; ".join(ra) or "—"


def _tu_kiem_ma(ten: str, row: Mapping[str, str], o_gia_tri: str) -> Optional[str]:
    """Đọc lại ô «Giá trị hợp lệ» bằng CHÍNH bộ đọc của G5-AUTO-11; lệch mã ⇒ ghi để PI xem tay (không sửa nhãn)."""
    ft = str(row.get("Field Type") or "").strip().lower()
    if ft not in ("radio", "dropdown", "checkbox", "yesno", "truefalse"):
        dac_biet = re.findall(r"(?<![\d.])(\d{3,})\s*=", o_gia_tri or "")
        if dac_biet:  # cùng mẫu «mã đặc biệt» của G5-AUTO-11 cho ô không phải ô chọn
            return (f"`{ten}`: ô «Giá trị hợp lệ» chứa «{dac_biet[0]} =» mà bộ đọc G5-AUTO-11 coi là mã đặc biệt — "
                    "khai ở _ma-thieu-theo-bien.csv hoặc PI sửa ô")
        return None
    try:
        import doi_chieu_bien_de_cuong as DC  # noqa: PLC0415
    except Exception as e:  # noqa: BLE001
        return f"`{ten}`: không tự kiểm được mã ({type(e).__name__})"
    doc, _ = DC.doc_ma(o_gia_tri)
    can = {0, 1} if ft in ("yesno", "truefalse") else DC.ma_tu_dien(
        row.get("Choices, Calculations, OR Slider Labels") or "")
    if doc != can:
        doc_ra = sorted(doc) if doc else "không đọc được"
        return (f"`{ten}`: nhãn lựa chọn làm bộ đọc G5-AUTO-11 đọc ra mã {doc_ra} ≠ từ điển {sorted(can)} "
                "(thường do nhãn chứa «=» hoặc «;») — PI đối chiếu tay mã ↔ nhãn")
    return None


# ───────────────────────────── kế thừa bảng đã duyệt ─────────────────────────────
def _tach_o_md(dong: str) -> List[str]:
    """Tách một dòng bảng Markdown thành ô; `\\|` là ký tự «|» trong ô, không phải vách ngăn."""
    s = dong.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [o.replace("\x00", "|").strip() for o in s.replace("\\|", "\x00").split("|")]


def _muc_cap2(chu: str) -> Tuple[List[str], List[Tuple[str, List[str]]]]:
    """(các dòng TRƯỚC mục «## » đầu tiên, [(tiêu đề bỏ số mục, các dòng thân của mục)])."""
    dau: List[str] = []
    muc: List[Tuple[str, List[str]]] = []
    for d in chu.replace("\r\n", "\n").split("\n"):
        m = _MUC2_RE.match(d) if d.startswith("## ") else None
        if m:
            muc.append((m.group(1), []))
        elif muc:
            muc[-1][1].append(d)
        else:
            dau.append(d)
    return dau, muc


_MIEN_TRU_RE = re.compile(r"^\*?\s*Cần bác sĩ kiểm chứng\.?\s*\*?$")


def _bo_duoi_mien_tru(than: List[str]) -> List[str]:
    """Bỏ dòng trống và dòng «Cần bác sĩ kiểm chứng.» ở CUỐI thân mục: đó là chân trang của bảng cũ — bảng mới tự có
    chân trang; giữ lại thì mỗi lần kế thừa lại từ bản máy đã khoá cộng thêm một dòng (đo 12/12/2026)."""
    ra = list(than)
    while ra and (not ra[-1].strip() or _MIEN_TRU_RE.match(ra[-1].strip())):
        ra.pop()
    return ra


def _may_sinh_lai(tieu_de: str) -> bool:
    t = tieu_de.strip().lower()
    return any(t.startswith(x) for x in MUC_MAY_SINH_LAI)


def ban_luu_hien_hanh(out_dir: Path, study: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """(bản lưu bất biến của bảng G3 ở phiên bản hiện hành | None, cảnh báo | None).

    Đọc sổ khoá: G3 → `phien_ban_hien_hanh` → bản ghi phiên bản có `luu_tru` và SHA-256 của bảng. Chỉ trả bản lưu khi
    tệp có thật và trùng SHA ghi sổ. Không có sổ/không có G3/không ghi bản lưu ⇒ (None, None): đề tài chưa từng khoá
    bảng, không có gì để kế thừa. Sổ ghi bản lưu mà tệp thiếu hoặc lệch SHA ⇒ (None, cảnh báo) — không kế thừa từ bản
    không xác minh được, và PI phải thấy điều đó."""
    import so_khoa as SK  # noqa: PLC0415 — nạp muộn: chỉ cần khi có sổ khoá

    ten = ten_tep(study)
    qms = Path(out_dir) / "qms"
    if not SK.tep_so(qms).is_file():
        return None, None
    try:
        so = SK.doc_so(qms)
    except (OSError, ValueError) as exc:
        return None, f"sổ khoá không đọc được ({exc.__class__.__name__}) — không kế thừa bảng đã duyệt"
    e = (so.get("cong") or {}).get("G3") if isinstance(so, dict) else None
    if not isinstance(e, dict):
        return None, None
    n = e.get("phien_ban_hien_hanh")
    pb = next((r for r in e.get("phien_ban") or [] if isinstance(r, dict) and r.get("so") == n), None)
    sha = str(((pb or {}).get("tep_sha256") or {}).get(ten) or "")
    if not pb or not pb.get("luu_tru") or not sha:
        return None, None
    p = qms / str(pb["luu_tru"]) / ten
    if not p.is_file() or _sha256_tep(p) != sha:
        return None, (f"sổ khoá ghi bản lưu G3 v{n} ({pb['luu_tru']}/{ten}) nhưng tệp thiếu hoặc lệch SHA-256 — KHÔNG "
                      "kế thừa phần người soạn; khôi phục bản lưu trước khi PI duyệt")
    try:
        chu = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"bản lưu G3 v{n} không đọc được ({exc.__class__.__name__}) — không kế thừa"
    return {"chu": chu, "nguon": f"qms/{pb['luu_tru']}/{ten}", "sha": sha, "so": n,
            "capa": str(e.get("mo_boi_capa") or "")}, None


def _cot_ke_thua(chu: str) -> Dict[str, Dict[str, str]]:
    """Tên trường → {Nhóm, Vai trò, Mã chuẩn, Lý do} từ mọi bảng của mục «Bảng bộ biến» có đủ bốn cột + «Tên biến»."""
    _, muc = _muc_cap2(chu)
    ket: Dict[str, Dict[str, str]] = {}
    can = ("Tên biến",) + COT_KE_THUA
    for tieu_de, than in muc:
        if not tieu_de.lower().startswith("bảng bộ biến"):
            continue
        i = 0
        while i < len(than):
            if than[i].lstrip().startswith("|") and i + 1 < len(than) and _DONG_KE_MD_RE.match(than[i + 1].strip()):
                td = _tach_o_md(than[i])
                i += 2
                co = all(c in td for c in can)
                while i < len(than) and than[i].lstrip().startswith("|"):
                    o = _tach_o_md(than[i])
                    if co and len(o) == len(td):
                        ten = o[td.index("Tên biến")].strip("`")
                        ket.setdefault(ten, {c: o[td.index(c)] for c in COT_KE_THUA})
                    i += 1
                continue
            i += 1
    return ket


def _dai_dien_nhom_lap(out_dir: Path, bo: Mapping[str, Mapping[str, str]]) -> Dict[str, str]:
    """Trường form lặp → tên ô 1 dạng rộng cũ của nó (`creat_ngay` → `creat_1_ngay`) theo `_nhom-lap.csv`."""
    import csv  # noqa: PLC0415

    p = Path(out_dir) / TEP_NHOM_LAP
    if not p.is_file():
        return {}
    try:
        dong = list(csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines()))
    except (OSError, UnicodeDecodeError, csv.Error):
        return {}
    form_nhom = {str(r.get("form") or "").strip(): str(r.get("nhom") or "").strip() for r in dong}
    ra: Dict[str, str] = {}
    for ten, row in bo.items():
        g = form_nhom.get(str(row.get("Form Name") or "").strip())
        if g and ten.startswith(g + "_"):
            ra[ten] = f"{g}_1_{ten[len(g) + 1:]}"
    return ra


def _bon_cot_khai(row: Mapping[str, str]) -> Tuple[Dict[str, str], str]:
    """(bốn cột khai ở «Field Annotation» của trường | {} khi thiếu một cột, phần ghi chú còn lại)."""
    chu = str(row.get("Field Annotation") or "").strip()
    co = dict(_BON_COT_RE.findall(chu))
    if any(not co.get(c) for c in COT_KE_THUA):
        return {}, chu
    return {c: co[c] for c in COT_KE_THUA}, _BON_COT_RE.sub("", chu).strip("; ")


def doc_dinh_chinh(out_dir: Path, muc: Sequence[Tuple[str, List[str]]]
                   ) -> Tuple[List[Tuple[str, List[str]]], List[Dict[str, Any]], List[str]]:
    """(phần kế thừa đã ghi «[nay là: …]» sau từng chữ cũ, các chỗ đã được thay kèm thứ tự mục từ 0, lỗi khai).

    Dùng ngoặc vuông chứ không dùng mũi tên: ra Word thì «→» thành « đến », lời ghi thêm đọc thành «… đến nay là: …».
    Ngoặc cũng cho thấy lời ghi thêm dừng ở đâu trong câu cũ.
    Chạy lại trên bản đã ghi sẵn (bảng mới khoá rồi được kế thừa tiếp) thì không ghi lần hai."""
    goc = [(t, list(than)) for t, than in muc]
    try:
        dong, _, loi_doc = MT._doc_csv(Path(out_dir) / TEP_DINH_CHINH)
    except AttributeError:  # csv trả danh sách cho phần thừa khi một dòng nhiều ô hơn tiêu đề
        dong, loi_doc = None, f"{TEP_DINH_CHINH} có dòng nhiều ô hơn tiêu đề — bọc ô có dấu phẩy trong ngoặc kép"
    if loi_doc:
        return goc, [], [loi_doc]
    moi = [(t, list(than)) for t, than in muc]
    ra: List[Dict[str, Any]] = []
    loi: List[str] = []
    for i, r in enumerate(dong or [], 2):
        cu, nay, theo = (str(r.get(c) or "").strip() for c in COT_DINH_CHINH)
        noi = [(k, j) for k, (_, than) in enumerate(goc) for j, d in enumerate(than) if cu and cu in d]
        if not (cu and nay and theo):
            loi.append(f"{TEP_DINH_CHINH} dòng {i}: phải có đủ {', '.join(COT_DINH_CHINH)}")
            continue
        if not noi:
            loi.append(f"{TEP_DINH_CHINH} dòng {i}: không dòng nào của phần kế thừa có chữ «{cu[:80]}»")
            continue
        ghi_moi = f"{cu} [nay là: {_o(nay)} ({_o(theo)})]"
        for k, j in noi:
            than = moi[k][1]
            if than[j].count(cu) != goc[k][1][j].count(cu):
                loi.append(f"{TEP_DINH_CHINH} dòng {i}: chữ «{cu[:80]}» trùng với chữ của một dòng khai trước đó")
                break
            if ghi_moi not in than[j]:
                than[j] = than[j].replace(cu, ghi_moi)
        ra.append({"chu_cu": cu, "nay_la": nay, "theo": theo, "muc": sorted({k for k, _ in noi})})
    return moi, ra, loi


def ke_thua(out_dir: Path, study: str, bo: Mapping[str, Mapping[str, str]]) -> Dict[str, Any]:
    """Phần người soạn của bản lưu G3 hiện hành để chép sang bản máy soạn (xem docstring đầu tệp).

    Trả {"cot": tên → 4 ô | None khi bản lưu không có bốn cột, "muc": [(tiêu đề, thân)], "dinh_chinh": các chỗ đã được
    thay, "loi": lỗi khai đính chính (có thì không soạn), "nguon", "sha", "so", "xem": [việc PI cần xem tay]}. Không có
    bản lưu ⇒ cot None, muc rỗng (bảng như trước)."""
    ra: Dict[str, Any] = {"cot": None, "muc": [], "dinh_chinh": [], "loi": [], "nguon": None, "sha": None, "so": None,
                          "capa": "", "xem": []}
    bl, canh_bao = ban_luu_hien_hanh(out_dir, study)
    if canh_bao:
        ra["xem"].append(canh_bao)
    if not bl:
        return ra
    ra.update(nguon=bl["nguon"], sha=bl["sha"], so=bl["so"], capa=bl.get("capa") or "")
    chu = bl["chu"]
    dau, muc = _muc_cap2(chu)
    if DAU_MAY not in chu:  # bảng NGƯỜI SOẠN: phần ghi chú duyệt trước mục đầu tiên cũng là nội dung đã duyệt
        ghi_chu = [d for d in dau if not d.startswith("# ")]
        if any(d.strip() for d in ghi_chu):
            muc.insert(0, ("Ghi chú duyệt của bảng trước", ghi_chu))
    ra["muc"] = [(t, _bo_duoi_mien_tru(than)) for t, than in muc if not _may_sinh_lai(t)]
    cot = _cot_ke_thua(chu)
    if cot:
        dai_dien = _dai_dien_nhom_lap(out_dir, bo)
        ra["cot"] = {}
        thieu: List[str] = []
        lay_o1: List[str] = []
        khai: List[str] = []
        for ten in bo:
            if ten in cot:
                ra["cot"][ten] = cot[ten]
            elif dai_dien.get(ten) in cot:
                ra["cot"][ten] = cot[dai_dien[ten]]
                lay_o1.append(f"`{ten}`←`{dai_dien[ten]}`")
            elif bon_cot := _bon_cot_khai(bo[ten])[0]:
                ra["cot"][ten] = bon_cot
                khai.append(f"`{ten}`")
            else:
                thieu.append(f"`{ten}`")
        if lay_o1:
            ra["xem"].append(f"{len(lay_o1)} trường form lặp lấy Nhóm/Vai trò/Mã chuẩn/Lý do của ô 1 ở bảng "
                             f"v{bl['so']}: " + ", ".join(lay_o1) + " — PI xem lại cho dạng dài")
        if khai:
            ra["xem"].append(f"{len(khai)} trường mới so với bảng v{bl['so']}, Nhóm/Vai trò/Mã chuẩn/Lý do lấy ở bộ "
                             "biến: " + ", ".join(khai) + " — PI đọc bốn cột này")
        if thieu:
            ra["xem"].append(f"{len(thieu)} trường không có ở bảng v{bl['so']} nên Nhóm/Vai trò/Mã chuẩn/Lý do để «—»: "
                             + ", ".join(thieu) + " — PI điền")
        khong_con = [t for t in cot if t not in bo]
        if khong_con:
            ra["xem"].append(f"{len(khong_con)} trường của bảng v{bl['so']} không còn trong bộ biến: "
                             + ", ".join(f"`{t}`" for t in khong_con[:20]) + (" …" if len(khong_con) > 20 else ""))
    if ra["muc"]:
        ra["muc"], ra["dinh_chinh"], ra["loi"] = doc_dinh_chinh(out_dir, ra["muc"])
        ra["xem"].append(f"{len(ra['muc'])} mục chép NGUYÊN VĂN từ bảng v{bl['so']} (cuối bảng) — " + (
            f"{len(ra['dinh_chinh'])} chỗ trong đó đã được thay, liệt kê ở đầu phần chép và ghi «nay là» tại chỗ; PI "
            "đọc các chỗ này" if ra["dinh_chinh"] else
            f"quyết định sau khi khoá v{bl['so']} có thể đã thay một phần: agent đối chiếu, khai từng chỗ ở "
            f"`{TEP_DINH_CHINH}` rồi soạn lại; không khai thì PI phải tự đối chiếu và sửa"))
    return ra


def _nguon_bien_tinh(out_dir: Path, bo: Mapping[str, Mapping[str, str]],
                     phai_sinh: Mapping[str, Mapping[str, str]]) -> set:
    """Các trường nhập đi vào một biến tính (ô calc hoặc biến phái sinh). Trường của biểu mẫu lặp và ô đánh số được
    nhận qua tên ô lặp của công thức: «x_k_gt» lấy từ «x_gt» (dạng dài) hoặc «x_1_gt», «x_2_gt» (dạng rộng)."""
    def dang_k(ten: str) -> str:
        return re.sub(r"(?<=_)\d{1,3}(?=_|$)", "k", ten)

    nguon = {dang_k(x) for r in (*bo.values(), *phai_sinh.values()) for x in (
        *MT._nguon_cong_thuc(r), *re.findall(r"\w+", str(r.get("cong_thuc") or "").replace("{k}", "k")))}
    o1 = _dai_dien_nhom_lap(out_dir, bo)
    return {t for t in bo if {dang_k(t), dang_k(o1.get(t, t))} & nguon}


def soan(out_dir: Path, study: str, *, meta: Optional[Mapping[str, Any]] = None,
         ngay: Optional[str] = None) -> Tuple[Optional[str], List[str]]:
    """(nội dung Markdown | None khi thiếu bộ biến, danh sách việc PI cần xem tay)."""
    import doi_chieu_bien_de_cuong as DC  # noqa: PLC0415 — DC nạp mô-đun này ở đầu tệp

    out_dir = Path(out_dir)
    bo, loi = MT.doc_bo_bien(out_dir)
    if loi or not bo:
        return None, [loi or f"chưa có {MT.TEP_BO_BIEN} — chưa có gì để soạn bảng"]
    dong_mt, loi_mt = MT.doc_ma_tran(out_dir)
    theo_bien = _ma_tran_theo_bien(dong_mt)
    phai_sinh = MT.doc_phai_sinh(out_dir)
    ma_thieu, _, _ = MT._doc_csv(out_dir / TEP_MA_THIEU)
    ngay = ngay or date.today().isoformat()
    xem: List[str] = []
    if loi_mt:
        xem += [f"ma trận: {x}" for x in loi_mt]
    elif dong_mt is None:
        xem.append(f"chưa có {MT.TEP_MA_TRAN} — cột vai trò/mục tiêu để trống; dựng ma trận trước (G3-AUTO-19)")

    theo_mau: Dict[str, List[Tuple[str, Mapping[str, str]]]] = {}
    for ten, row in bo.items():
        theo_mau.setdefault(str(row.get("Form Name") or "").strip() or "(không tên)", []).append((ten, row))
    ngoai_ma_tran = [t for t in bo if t not in theo_bien and t.lower() != "record_id"
                     and str(bo[t].get("Field Type") or "").strip().lower() != "descriptive"]
    kt = ke_thua(out_dir, study, bo)
    if kt["loi"]:
        return None, kt["loi"]
    cot_kt: Optional[Dict[str, Dict[str, str]]] = kt["cot"]

    dl: List[str] = [
        f"# Bộ biến số đề tài (G3-T2) · {study}", "", MOC_TT_BD,
        f"> **{NHAN_CHO_DUYET}** Máy soạn ngày {ngay} từ bộ biến máy của đề tài (`{MT.TEP_BO_BIEN}`, "
        f"`{MT.TEP_PHAI_SINH}`, `{MT.TEP_MA_TRAN}`, `{TEP_MA_THIEU}`). Khi PI đã duyệt, bảng này là NGUỒN NGƯỜI DUYỆT: "
        "từ điển nhập liệu G5, mẫu nhập Excel/SPSS và tệp SPSS/R phải khớp bảng này (G5-AUTO-11). Bản nháp CHƯA duyệt "
        "KHÔNG được tính là nguồn người duyệt, vì máy so với bảng do chính nó sinh ra là vòng tròn.",
        ">",
        "> **PI làm:** (1) đọc từng dòng — tên, nhãn, loại, giá trị hợp lệ, vai trò, mục tiêu, bắt buộc, điều kiện "
        "hiện; (2) sai ở đâu thì sửa thẳng trong tệp này, hoặc yêu cầu sửa bộ biến máy rồi soạn lại; "
        f"(3) khi đồng ý, tự chạy ở terminal `{lenh_duyet_bang(study)} --xac-nhan` và gõ DONG-Y: công cụ ghi "
        f"`gate_params.G3.{KHOA_DUYET}` gắn đúng dấu nội dung lúc đó (sửa bảng sau khi duyệt thì phải duyệt lại). "
        "Agent KHÔNG ghi xác nhận này. Khung trạng thái này không tính vào dấu — "
        "PI có thể đổi dòng "
        f"«{NHAN_CHO_DUYET}» thành «ĐÃ DUYỆT <ngày>».",
        MOC_TT_KT, "",
        f"{DAU_MAY} may-soan ngay={ngay} dau_nguon={dau_nguon(out_dir)} {_CHO_DAU_SOAN} {_CHO_DAU_KHUNG} -->", "",
        "## 1. Tóm tắt", "",
        f"- **{len(bo)} trường nhập** trong {len(theo_mau)} biểu mẫu: "
        + ", ".join(f"`{m}` ({len(v)})" for m, v in theo_mau.items()) + ".",
        f"- **{len(phai_sinh)} biến phái sinh** tính ở bước phân tích (không nhập tay).",
        (f"- **Ma trận mục tiêu → biến:** {len(dong_mt)} dòng, "
         f"{len({str(r.get('muc_tieu')) for r in dong_mt})} mục tiêu." if dong_mt else
         f"- **Ma trận mục tiêu → biến:** chưa có `{MT.TEP_MA_TRAN}`."),
        "- Không có trường định danh: "
        + ("đúng." if not [t for t, r in bo.items() if MT._chuan_thuoc_tinh("Identifier?", r.get("Identifier?"))]
           else "**SAI — có trường gắn cờ định danh, xem mục 6.**"),
        "", "## 2. Bảng bộ biến (trường nhập)", "",
    ]
    tieu_de = ("| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | "
               "Bắt buộc | Hiện khi | Ghi chú |")
    so_cot = 11
    if cot_kt is not None:  # bốn cột người soạn kế thừa từ bản lưu (sinh_bo_bien_xlsx đọc theo tên cột)
        tieu_de += " " + " | ".join(COT_KE_THUA) + " |"
        so_cot += len(COT_KE_THUA)
    for mau, ds in theo_mau.items():
        dl += [f"**Biểu mẫu `{mau}`**", "", tieu_de, "|" + "---|" * so_cot]
        for ten, row in ds:
            mt = theo_bien.get(ten, [])
            gt = gia_tri_hop_le(row)
            loi_ma = _tu_kiem_ma(ten, row, gt)
            if loi_ma:
                xem.append(loi_ma)
            ghi_chu = [x for x in (str(row.get("Field Note") or "").strip(), _bon_cot_khai(row)[1]) if x]
            if str(row.get("Field Type") or "").strip().lower() == "slider" and str(
                    row.get("Choices, Calculations, OR Slider Labels") or "").strip():
                ghi_chu.append("nhãn thanh trượt: " + str(row["Choices, Calculations, OR Slider Labels"]).strip())
            if MT._chuan_thuoc_tinh("Identifier?", row.get("Identifier?")):
                ghi_chu.insert(0, "ĐỊNH DANH")
                xem.append(f"`{ten}`: gắn cờ định danh — G5-AUTO-02 sẽ chặn; bỏ hoặc thay bằng mã nghiên cứu")
            o_kt = ([(cot_kt.get(ten) or {}).get(c) or "—" for c in COT_KE_THUA] if cot_kt is not None else [])
            dl.append("| " + " | ".join(_o(x) for x in (
                f"`{ten}`", row.get("Field Label"), loai_truong(row), gt, mau,
                _gop([r.get("vai_tro", "") for r in mt]), _gop([r.get("muc_tieu", "") for r in mt]),
                _gop([r.get("cau_hoi", "") for r in mt]),
                "có" if MT._chuan_thuoc_tinh("Required Field?", row.get("Required Field?")) == "y" else "không",
                row.get("Branching Logic (Show field only if...)") or "—", "; ".join(ghi_chu) or "—", *o_kt)) + " |")
        dl.append("")

    dl += ["## 3. Biến phái sinh (tính ở bước phân tích)", ""]
    if phai_sinh:
        # «Định nghĩa / công thức» = định nghĩa NGƯỜI viết (cột dinh_nghia) nếu có — G5-AUTO-11 đặt nó cạnh công thức
        # máy và báo số ngưỡng của định nghĩa vắng trong công thức (V5); thiếu định nghĩa thì chép công thức.
        dl += ["| Tên | Nhãn | Kiểu | Định nghĩa / công thức | Công thức máy | Biến nguồn | Lặp k | Nhãn giá trị | "
               "Người duyệt công thức |", "|" + "---|" * 9]
        for ten, r in phai_sinh.items():
            dl.append("| " + " | ".join(_o(x) for x in (
                f"`{ten}`", r.get("nhan"), r.get("kieu"), r.get("dinh_nghia") or r.get("cong_thuc"),
                r.get("cong_thuc"), r.get("bien_nguon") or "—", r.get("lap_k") or "—",
                r.get("nhan_gia_tri") or "—", r.get("nguoi_duyet") or "chưa duyệt")) + " |")
            if not str(r.get("nguoi_duyet") or "").strip():
                xem.append(f"`{ten}`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)")
            ct = str(r.get("cong_thuc") or "").strip()
            so = DC.so_ngoai_cong_thuc(str(r.get("dinh_nghia") or ""), ct) if ct and not ct.startswith("@") else []
            if so:
                xem.append(DC.cau_pi_xem_so(ten, so))
    else:
        dl.append(f"Không có (`{MT.TEP_PHAI_SINH}` vắng hoặc rỗng).")
    dl += ["", "## 4. Ma trận mục tiêu → biến → câu hỏi → phân tích", ""]
    if dong_mt:
        dl += ["| Mục tiêu | Khái niệm | Vai trò | Biến | Kiểu | Câu hỏi | Công cụ | Phân tích SAP |", "|" + "---|" * 8]
        for r in dong_mt:
            dl.append("| " + " | ".join(_o(r.get(c)) or "—" for c in (
                "muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap")) + " |")
    else:
        dl.append("Chưa có ma trận.")
    dl += ["", "## 5. Mã thiếu theo biến", ""]
    if ma_thieu:
        dl += ["| Biến (hoặc mẫu) | Mã | Nhãn |", "|---|---|---|"]
        dl += [f"| {_o(r.get('bien'))} | {_o(r.get('ma'))} | {_o(r.get('nhan'))} |" for r in ma_thieu]
    else:
        dl.append(f"Không khai (`{TEP_MA_THIEU}` vắng) — ô trống là dữ liệu thiếu.")
    if ngoai_ma_tran:
        goc = _nguon_bien_tinh(out_dir, bo, phai_sinh)
        roi = [t for t in ngoai_ma_tran if t not in goc]
        xem.append(f"{len(ngoai_ma_tran)} trường không gắn thẳng mục tiêu nào trong ma trận: "
                   f"{len(ngoai_ma_tran) - len(roi)} trường đi vào một biến tính (ô tính sẵn hoặc biến phái sinh)"
                   + (f"; {len(roi)} trường còn lại PI xem thu để làm gì: " + ", ".join(f"`{t}`" for t in roi)
                      if roi else ""))
    xem += kt["xem"]
    dl += ["", "## 6. Điểm PI cần xem tay", ""]
    dl += [f"- {x}" for x in xem] or ["- Máy không thấy điểm nào cần xem tay (vẫn cần PI đọc toàn bảng)."]
    if kt["muc"]:
        so_muc = 7
        dau = (f"Các mục {so_muc + 1}–{so_muc + len(kt['muc'])} chép NGUYÊN VĂN từ bản lưu bất biến `{kt['nguon']}` "
               f"(SHA-256 `{str(kt['sha'])[:16]}…`); máy không sửa chữ nào, chỉ đánh lại số mục và bỏ chân trang "
               f"«Cần bác sĩ kiểm chứng» của bảng cũ. Quyết định sau khi khoá v{kt['so']}"
               + (f" — nhất là quyết định của {kt['capa']}, CAPA đang mở G3 —" if kt["capa"] else ""))
        if kt["dinh_chinh"]:
            dl += ["", f"## {so_muc}. Nội dung kế thừa từ bảng đã duyệt v{kt['so']}", "",
                   dau + f" đã thay {len(kt['dinh_chinh'])} chỗ dưới đây. Ở các mục chép, chữ cũ được giữ và ghi thêm "
                         "«[nay là: …]» ngay sau nó; chỗ không có trong bảng này vẫn dùng như cũ.", "",
                   "| Mục | Chữ trong bảng cũ | Nay là | Theo |", "|---|---|---|---|"]
            dl += ["| " + " | ".join((", ".join(str(so_muc + 1 + k) for k in r["muc"]),
                                      *(_o(r[c]) for c in COT_DINH_CHINH))) + " |" for r in kt["dinh_chinh"]]
        else:
            dl += ["", f"## {so_muc}. Nội dung kế thừa từ bảng đã duyệt v{kt['so']}", "",
                   dau + " có thể đã thay một phần: PI đối chiếu và sửa trước khi duyệt."]
        for i, (tieu, than) in enumerate(kt["muc"], start=so_muc + 1):
            dl += ["", f"## {i}. {tieu}"] + [d.rstrip() for d in than]
            while dl and not dl[-1].strip():
                dl.pop()
    dl += ["", "Cần bác sĩ kiểm chứng.", ""]
    chu = "\n".join(dl)
    chu = chu.replace(_CHO_DAU_SOAN, f"dau_soan={dau_noi_dung_khong_dau_may(chu)}", 1)
    return chu.replace(_CHO_DAU_KHUNG, f"dau_khung={dau_khung(chu)}", 1), xem


def _sha256_tep(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cho_thay_bang_nguoi_soan(out_dir: Path, study: str) -> Tuple[bool, str]:
    """Bảng NGƯỜI SOẠN chỉ được thay bằng bản máy soạn khi thay đổi đã được quyết qua quy trình có kiểm soát (P-13) và
    không chữ nào của bảng cũ bị mất. Vì sao (12/12/2026): BTM mở G3 phiên bản 2 qua CAPA-20261212-01 theo QĐ-2 của chủ
    nhiệm (ghi mọi kết quả creatinin/UACR dạng dài); bảng người soạn v1 chặn mọi đường sinh bảng v2, còn sửa tay bảng là
    sửa ngoài bộ sinh.

    Đủ CẢ bốn điều kiện: ① G3 có trong sổ khoá và đang MỞ bởi một CAPA (`mo_boi_capa`) còn ở trạng thái mở;
    ② phiên bản hiện hành của G3 có bản lưu bất biến (`luu_tru`) ghi SHA-256 của bảng; ③ bản lưu có thật và trùng SHA
    ghi sổ; ④ bảng đang dùng trùng SHA đó (thay không làm mất phần sửa nào sau khi khoá). Thiếu một ⇒ (False, lý do)."""
    import capa as CP  # noqa: PLC0415 — nạp muộn: chỉ cần khi thay bảng người soạn
    import so_khoa as SK  # noqa: PLC0415

    ten = ten_tep(study)
    qms = Path(out_dir) / "qms"
    if not SK.tep_so(qms).is_file():
        return False, "chưa có sổ khoá — bảng người soạn chưa từng được lưu bất biến"
    try:
        so = SK.doc_so(qms)
    except (OSError, ValueError) as exc:
        return False, f"sổ khoá không đọc được ({exc.__class__.__name__})"
    e = (so.get("cong") or {}).get("G3") if isinstance(so, dict) else None
    if not isinstance(e, dict):
        return False, "G3 chưa vào sổ khoá — bảng người soạn chưa có bản lưu bất biến"
    ma_capa = str(e.get("mo_boi_capa") or "")
    if not ma_capa:
        return False, ("G3 đang KHOÁ — thay đổi bộ biến phải mở phiên bản mới qua CAPA trước "
                       "(capa.py mo → so_khoa.py mo --cong G3)")
    try:
        tt = str(CP.doc_capa(qms, ma_capa).get("trang_thai") or "")
    except (OSError, ValueError) as exc:
        return False, f"không đọc được {ma_capa} ({exc})"
    if tt not in SK.CAPA_MO_DUOC:
        return False, f"{ma_capa} ở trạng thái {tt or '?'} — không còn mở để sửa"
    n = e.get("phien_ban_hien_hanh")
    pb = next((r for r in e.get("phien_ban") or [] if isinstance(r, dict) and r.get("so") == n), None)
    sha = str(((pb or {}).get("tep_sha256") or {}).get(ten) or "")
    if not pb or not pb.get("luu_tru") or not sha:
        return False, f"phiên bản G3 hiện hành (v{n}) không ghi bản lưu bất biến của {ten}"
    ban_luu = qms / str(pb["luu_tru"]) / ten
    if not ban_luu.is_file() or _sha256_tep(ban_luu) != sha:
        return False, f"bản lưu {pb['luu_tru']}/{ten} thiếu hoặc lệch SHA-256 ghi sổ"
    if _sha256_tep(Path(out_dir) / ten) != sha:
        return False, (f"bảng đang dùng đã khác bản lưu v{n} (sửa sau khi khoá) — thay sẽ làm mất phần sửa; người "
                       "đưa phần sửa vào bộ biến máy trước")
    return True, (f"bảng người soạn trùng bản lưu bất biến {pb['luu_tru']} (SHA-256 {sha[:12]}…), G3 đang mở bởi "
                  f"{ma_capa} ({tt})")


def ghi(out_dir: Path, study: str, *, ghi_de: bool = False, thay_ban_da_luu: bool = False,
        meta: Optional[Mapping[str, Any]] = None) -> Tuple[Optional[Path], str, int]:
    """(tệp đã ghi | None, thông điệp, mã thoát 0/1/2) — luật không ghi đè ở docstring đầu tệp."""
    out_dir = Path(out_dir)
    p = out_dir / ten_tep(study)
    chu, xem = soan(out_dir, study, meta=meta)
    if chu is None:
        return None, "; ".join(xem), 2
    if p.is_file():
        st = trang_thai(out_dir, study, meta)
        if not st.get("doc_duoc", True):  # thẩm định #274, XÁM 8: tệp không đọc được KHÔNG BAO GIỜ bị ghi đè
            return None, f"{p.name} không đọc được dạng UTF-8 — không ghi đè; người lưu lại bằng UTF-8 rồi chạy lại", 1
        if st["trang_thai"] == NGUOI_SOAN:
            if not thay_ban_da_luu:
                return None, f"{p.name} do người soạn — KHÔNG BAO GIỜ ghi đè nguồn người duyệt", 1
            duoc, ly = cho_thay_bang_nguoi_soan(out_dir, study)
            if not duoc:
                return None, f"{p.name} do người soạn — không thay: {ly}", 1
            p.write_text(chu, encoding="utf-8", newline="\n")
            return p, (f"đã thay {p.name}: {ly} — bản máy soạn CHƯA DUYỆT ({len(xem)} điểm PI cần xem tay), dấu nội "
                       f"dung {dau_bang(chu)}; PI duyệt lại mới là nguồn người duyệt"), 0
        if st["trang_thai"] == DA_DUYET:
            return None, (f"{p.name} đang có xác nhận PI hợp lệ — không ghi đè; bộ biến đổi thì xem việc phải làm bằng "
                          f"`{lenh_duyet_bang(study)}`"), 1
        cu = p.read_text(encoding="utf-8")
        sua_tay = bi_sua_sau_khi_soan(cu)
        if (sua_tay or st["trang_thai"] == XAC_NHAN_LECH) and not ghi_de:
            ly = ("bảng hoặc khung trạng thái đã bị sửa sau khi máy soạn (PI/người sửa tay, ghi chú?)" if sua_tay
                  else st["ly_do"])
            return None, f"{p.name}: {ly} — không ghi đè; xem lại rồi chạy với --ghi-de nếu chắc", 1
        if dau_noi_dung_khong_dau_may(cu) == dau_noi_dung_khong_dau_may(chu):
            return None, f"{p.name} đã đúng bản máy soạn hiện tại — không đổi", 0
    p.write_text(chu, encoding="utf-8", newline="\n")
    return p, f"đã ghi {p.name} ({len(xem)} điểm PI cần xem tay) — dấu nội dung {dau_bang(chu)}", 0


# ───────────────────────────── PI duyệt bảng ở terminal (26/12/2026) ─────────────────────────────
COT_KY_CONG_THUC = "Người duyệt công thức"


def cong_thuc_chua_duyet(out_dir: Path) -> Tuple[List[str], str]:
    """(tên biến tự tính mà công thức chưa có người duyệt hoặc lần duyệt đã hết hiệu lực, «<VAI>:<mã>» của người duyệt
    hay gặp nhất trong tệp). Công thức trỏ mô-đun khác («@…») không qua cột ký duyệt nên không tính."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    chua, nguoi = [], []
    for ten, r in MT.doc_phai_sinh(Path(out_dir)).items():
        ct = str(r.get("cong_thuc") or "").strip()
        if not ct or ct.startswith("@"):
            continue
        ky = str(r.get("nguoi_duyet") or "").strip()
        if BPS.trang_thai_duyet(ky, BPS.dau_cong_thuc(ten, ct, r.get("lap_k") or "")) == "DA_DUYET":
            nguoi.append(":".join(ky.split(":")[:2]))
        else:
            chua.append(ten)
    return chua, (max(sorted(set(nguoi)), key=nguoi.count) if nguoi else "")


def _g3_dang_khoa(out_dir: Path) -> Optional[bool]:
    """G3 đang khoá trong sổ khoá (không CAPA nào mở)? Sổ có mà không đọc được ⇒ None (không đo được)."""
    import so_khoa as SK  # noqa: PLC0415

    qms = Path(out_dir) / "qms"
    if not SK.tep_so(qms).is_file():
        return False
    try:
        so = SK.doc_so(qms)
    except (OSError, ValueError):
        return None
    e = (so.get("cong") or {}).get("G3") if isinstance(so, dict) else None
    return isinstance(e, dict) and not str(e.get("mo_boi_capa") or "").strip()


def _hang_bien(chu: str) -> Dict[str, Dict[str, Dict[str, str]]]:
    """{"truong" | "phai_sinh": {tên biến: {cột: ô}}} đọc từ hai mục «Bảng bộ biến» và «Biến phái sinh»."""
    ra: Dict[str, Dict[str, Dict[str, str]]] = {"truong": {}, "phai_sinh": {}}
    for tieu_de, than in _muc_cap2(chu)[1]:
        t = tieu_de.lower()
        loai = "truong" if t.startswith("bảng bộ biến") else "phai_sinh" if t.startswith("biến phái sinh") else ""
        td: List[str] = []
        for i, d in enumerate(than if loai else []):
            if not d.lstrip().startswith("|"):
                td = []
            elif i + 1 < len(than) and _DONG_KE_MD_RE.match(than[i + 1].strip()):
                td = _tach_o_md(d)
            elif td and td[0] in ("Tên biến", "Tên") and not _DONG_KE_MD_RE.match(d.strip()):
                o = _tach_o_md(d)
                if len(o) == len(td):
                    ra[loai][o[0].strip("`")] = dict(zip(td[1:], o[1:]))
    return ra


def khac_ban_da_duyet(cu: str, moi: str) -> Dict[str, Dict[str, Any]]:
    """Chỗ bảng mới khác bảng đã duyệt, theo từng biến: tên thêm · tên bỏ · ô đổi. Cột ký duyệt công thức không tính:
    đó là chữ ký, không phải định nghĩa biến."""
    a, b = _hang_bien(cu), _hang_bien(moi)
    ra = {}
    for loai in ("truong", "phai_sinh"):
        doi = {}
        for ten in b[loai]:
            if ten in a[loai]:
                o = [(c, a[loai][ten].get(c, "—"), v) for c, v in b[loai][ten].items()
                     if c != COT_KY_CONG_THUC and a[loai][ten].get(c, "—") != v]
                if o:
                    doi[ten] = o
        ra[loai] = {"them": {t: v for t, v in b[loai].items() if t not in a[loai]},
                    "bo": [t for t in a[loai] if t not in b[loai]], "doi": doi}
    return ra


def _doan_khac(a: str, b: str, le: int = 40) -> Tuple[str, str]:
    """Phần khác nhau của hai ô kèm ít chữ hai bên, để đọc được ngay trong terminal."""
    dau = len(os.path.commonprefix([a, b]))
    cuoi = len(os.path.commonprefix([a[dau:][::-1], b[dau:][::-1]]))

    def cat(s: str) -> str:
        i, j = max(0, dau - le), len(s) - max(0, cuoi - le)
        return ("…" if i else "") + s[i:j] + ("…" if j < len(s) else "")
    return cat(a), cat(b)


def diem_pi_xem(chu: str) -> List[str]:
    """Các điểm ở mục «Điểm PI cần xem tay» của bảng (bỏ dấu gạch đầu dòng)."""
    return [d[2:].strip() for t, than in _muc_cap2(than_bang(chu))[1] if t.lower().startswith("điểm pi cần xem")
            for d in than if d.startswith("- ")]


def goi_duyet(out_dir: Path, study: str) -> Dict[str, Any]:
    """Gói trình PI duyệt bảng (CHỈ ĐỌC). `chan` = việc phải làm trước nên chưa mời PI; `xong` = không cần duyệt.

    Thứ tự kiểm là thứ tự việc phải làm: có bảng đọc được → G3 không đang khoá → bảng khớp bộ biến hiện tại → đối chiếu
    biến không còn điểm nào khiến sổ khoá từ chối G3 (việc của agent, làm trước khi mời PI) → công thức đã duyệt hết.
    Bảng máy soạn chưa ai sửa tay mà cũ hơn bộ biến ⇒ `bang_moi` = bản soạn lại, gói tính trên bản đó. Bảng ĐÃ duyệt chỉ
    được thay khi bản lưu của sổ khoá có đúng bảng ấy (thay xong không mất gì)."""
    import doi_chieu_bien_de_cuong as DC  # noqa: PLC0415 — DC nạp mô-đun này ở đầu tệp

    out_dir = Path(out_dir)
    st = trang_thai(out_dir, study)
    ra: Dict[str, Any] = {"study": study, "tep": st["tep"], "trang_thai": st["trang_thai"], "xong": None, "chan": None,
                          "khong_do": False, "bang_moi": None, "dau": None, "so_cu": None, "khac": None, "lech": [],
                          "xem": []}
    if st["trang_thai"] == KHONG_CO:
        ra.update(khong_do=True,
                  chan=f"chưa có bảng — soạn trước: `python3 tools/bang_bien_g3.py soan --study {study} --ghi`")
        return ra
    if not st.get("doc_duoc", True):
        ra.update(khong_do=True, chan=st["ly_do"])
        return ra
    if st["la_nguon_nguoi_duyet"] and not st["nguon_doi"]:
        ra["xong"] = st["ly_do"]
        return ra
    khoa = _g3_dang_khoa(out_dir)
    if khoa is None:
        ra.update(khong_do=True, chan="sổ khoá không đọc được — chưa biết G3 có đang khoá không")
        return ra
    if khoa:
        ra["chan"] = ("G3 đang KHOÁ — đưa bộ biến máy về đúng bảng đã khoá, hoặc mở phiên bản mới qua CAPA trước "
                      "(capa.py mo → so_khoa.py mo --cong G3)")
        return ra
    ban_luu, _ = ban_luu_hien_hanh(out_dir, study)
    if st["trang_thai"] == DA_DUYET and (not ban_luu or dau_bang(ban_luu["chu"]) != st["dau_hien_tai"]):
        ra["chan"] = ("bảng đã duyệt mà bộ biến máy đổi sau đó, và sổ khoá chưa lưu bảng này nên chưa thay được — sửa "
                      f"bộ biến máy theo bảng; muốn đổi bảng thì PI gỡ gate_params.G3.{KHOA_DUYET} rồi soạn lại")
        return ra
    chu = (out_dir / st["tep"]).read_text(encoding="utf-8")
    if st["sua_sau_khi_soan"]:
        if st["nguon_doi"]:
            ra["chan"] = ("bảng đã bị sửa tay mà bộ biến máy cũng đổi sau khi soạn — đưa phần sửa tay vào bộ biến máy "
                          "rồi soạn lại (`soan --ghi --ghi-de`), không duyệt một bảng lệch bộ biến")
            return ra
        thu = trang_thai(out_dir, study, {"gate_params": {"G3": {KHOA_DUYET: {
            "reviewed_at": "2020-01-01T00:00:00+07:00", "dau_van_tay": st["dau_hien_tai"]}}}})
        if thu["trang_thai"] != DA_DUYET:
            ra["chan"] = f"ghi xác nhận mà bảng vẫn chưa thành nguồn người duyệt: {thu['ly_do']}"
            return ra
    else:
        moi, ly_do = soan(out_dir, study)
        if moi is None:
            ra.update(khong_do=True, chan=f"không soạn lại được bảng từ bộ biến máy: {'; '.join(ly_do)}")
            return ra
        if dau_noi_dung_khong_dau_may(moi) != dau_noi_dung_khong_dau_may(chu):
            ra["bang_moi"] = chu = moi
    dc = DC.doi_chieu(out_dir, study, bang_sap_duyet=chu)
    ra["lech"] = [f"{p.luat} `{p.bien}`: {p.chi_tiet}" for p in dc.phat_hien]
    if dc.khong_do_duoc:
        ra["lech"].append(str(dc.khong_do_duoc))
    if ra["lech"] and not st["sua_sau_khi_soan"]:
        ra["chan"] = (f"duyệt xong G3 vẫn không khoá được vì đối chiếu biến còn {len(ra['lech'])} điểm — agent xử lý "
                      "trước rồi mới mời PI: " + " · ".join(ra["lech"][:5]) + (" …" if len(ra["lech"]) > 5 else ""))
        return ra
    chua, nguoi = cong_thuc_chua_duyet(out_dir)
    if chua:
        vai, _, ref = nguoi.partition(":")
        ra["chan"] = (f"còn {len(chua)} công thức biến phái sinh chưa duyệt; duyệt công thức làm bảng đổi, nên duyệt "
                      "công thức TRƯỚC rồi mới duyệt bảng. PI/thống kê viên tự chạy: `python3 tools/bien_phai_sinh.py "
                      f"duyet --study {study} --vai {vai or 'PI'} --tham-chieu {ref or '<mã người duyệt>'} "
                      f"--bien {','.join(chua)} --ap-dung`")
        return ra
    ra.update(dau=dau_bang(chu), xem=diem_pi_xem(chu))
    if ban_luu:
        ra.update(so_cu=ban_luu["so"], khac=khac_ban_da_duyet(ban_luu["chu"], chu))
    return ra


def in_goi_duyet(goi: Mapping[str, Any]) -> None:
    study = goi["study"]
    print(f"GÓI DUYỆT BẢNG BỘ BIẾN G3 — {study} · exports/{study}/{goi['tep']}")
    if goi["xong"]:
        print(f"⇒ không cần duyệt lại: {goi['xong']}")
    elif goi["chan"]:
        print(f"⇒ CHƯA mời duyệt: {goi['chan']}")
    else:
        if goi["bang_moi"]:
            print("- Bảng trên đĩa cũ hơn bộ biến hiện tại; khi PI chạy `--xac-nhan`, công cụ soạn lại trước khi hỏi.")
        print(f"- Dấu nội dung sẽ duyệt: {goi['dau']}")
        if goi["khac"] is None:
            print("- Chưa có bản nào được duyệt và khoá để so — PI đọc toàn bảng.")
        else:
            print(f"- So với bản v{goi['so_cu']} đã duyệt (không kể cột ký duyệt công thức):")
            for loai, ten in (("truong", "trường nhập"), ("phai_sinh", "biến phái sinh")):
                k = goi["khac"][loai]
                print(f"    {ten}: đổi {len(k['doi'])} · thêm {len(k['them'])} · bỏ {len(k['bo'])}"
                      + (f" ({', '.join(k['bo'])})" if k["bo"] else ""))
                for bien, o in k["them"].items():
                    print(f"      + {bien}: {o.get('Nhãn')} — "
                          f"{o.get('Định nghĩa / công thức') or o.get('Giá trị hợp lệ')}")
                for bien, o in k["doi"].items():
                    for cot, cu, moi in o:
                        a, b = _doan_khac(cu, moi)
                        print(f"      {bien} · {cot}\n        cũ : {a}\n        mới: {b}")
        if goi["lech"]:
            print(f"- Bảng PI sửa tay còn khác bộ biến máy ở {len(goi['lech'])} điểm; duyệt xong agent phải sửa bộ "
                  "biến máy theo bảng thì G3 mới khoá được:")
            for x in goi["lech"]:
                print(f"    · {x}")
        if goi["xem"]:
            print(f"- {len(goi['xem'])} điểm máy nhờ PI xem tay (mục 6 của bảng):")
            for x in goi["xem"]:
                print(f"    · {x}")
        print(f"⇒ sẵn sàng: PI đọc bảng rồi tự chạy `{lenh_duyet_bang(study)} --xac-nhan` và gõ DONG-Y")
    print("Chỉ ghi xác nhận của PI, không ký sổ cái, không đổi nội dung biến. Cần bác sĩ kiểm chứng.")


def duyet_bang(out_dir: Path, study: str, *, nhap: Callable[[str], str] = input) -> int:
    """PI tự chạy: gói → soạn lại bảng nếu cũ → gõ DONG-Y → ghi xác nhận gắn dấu → đo lại phải thành nguồn người duyệt.
    Dừng ở bất kỳ bước nào (kể cả Ctrl-C) ⇒ bảng và `study_meta.json` trở lại từng byte. Dùng chung câu xác nhận, giờ
    ghi và biên nhận với `xac_nhan_lai_cong.py`."""
    import xac_nhan_lai_cong as XNL  # noqa: PLC0415

    out_dir = Path(out_dir)
    goi = goi_duyet(out_dir, study)
    in_goi_duyet(goi)
    if goi["xong"]:
        return 0
    if goi["chan"]:
        return 2 if goi["khong_do"] else 1
    tep_bang, tep_meta = out_dir / goi["tep"], out_dir / "study_meta.json"
    tra_lai: Dict[Path, bytes] = {}
    try:
        if goi["bang_moi"]:
            tra_lai[tep_bang] = tep_bang.read_bytes()
            tep_bang.write_text(goi["bang_moi"], encoding="utf-8", newline="\n")
            print(f"• Đã soạn lại {tep_bang.name} theo bộ biến hiện tại để PI đọc; không duyệt thì bảng cũ trở lại.")
        tra_loi = nhap(f"\nĐã đọc exports/{study}/{goi['tep']} và duyệt bảng này? Gõ {XNL.CAU_DONG_Y} để ghi: ")
        if str(tra_loi).strip() != XNL.CAU_DONG_Y:
            print("Không gõ đúng câu xác nhận ⇒ KHÔNG ghi gì.")
            return 1
        try:
            goc, meta = XNL._doc_meta(out_dir)
        except XNL.KhongDoDuoc as exc:
            print(f"⚪ {exc} ⇒ KHÔNG ghi gì.")
            return 2
        g3 = meta.setdefault("gate_params", {}).setdefault("G3", {})
        luc, dau_cu = XNL._thoi_diem_bay_gio(), (g3.get(KHOA_DUYET) or {}).get("dau_van_tay")
        g3[KHOA_DUYET] = {"reviewed_at": luc, "dau_van_tay": goi["dau"]}
        tra_lai[tep_meta] = goc
        tep_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + ("\n" if goc.endswith(b"\n") else ""),
                            encoding="utf-8", newline="\n")
        st = trang_thai(out_dir, study)
        if st["trang_thai"] != DA_DUYET:
            print(f"Đo lại: {st['trang_thai']} — {st['ly_do']} ⇒ ĐÃ HOÀN NGUYÊN.")
            return 1
        tra_lai.clear()
    finally:
        for tep, cu in tra_lai.items():
            tep.write_bytes(cu)
    bien_nhan = {"thoi_diem": luc, "gate": "G3", "tieu_chi": KHOA_DUYET, "dau_cu": dau_cu, "dau_moi": goi["dau"],
                 "cong_cu": "tools/bang_bien_g3.py duyet"}
    with (out_dir / XNL.TEP_BIEN_NHAN).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(bien_nhan, ensure_ascii=False) + "\n")
    print(f"✅ PI đã duyệt bảng bộ biến lúc {luc} (dấu {goi['dau']}); biên nhận: exports/{study}/{XNL.TEP_BIEN_NHAN}.")
    return 0


# ───────────────────────────── CLI ─────────────────────────────
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bảng bộ biến G3 cho PI duyệt (G3_BO_BIEN_SO_<mã>.md).")
    sub = ap.add_subparsers(dest="lenh", required=True)
    s = sub.add_parser("soan", help="soạn bảng từ bộ biến máy (mặc định chỉ xem trước)")
    s.add_argument("--study", required=True)
    s.add_argument("--ghi", action="store_true", help="ghi tệp (không ghi đè bảng người soạn/đã duyệt/sửa tay)")
    s.add_argument("--ghi-de", action="store_true", help="cho ghi đè bản máy soạn đã bị sửa tay / xác nhận lệch")
    s.add_argument("--thay-ban-da-luu", action="store_true",
                   help="thay bảng NGƯỜI SOẠN khi G3 đang mở qua CAPA và bảng trùng bản lưu bất biến P-13")
    t = sub.add_parser("trang-thai", help="bảng có phải nguồn người duyệt không + dấu nội dung cho PI")
    t.add_argument("--study", required=True)
    t.add_argument("--json", action="store_true")
    d = sub.add_parser("duyet", help="gói trình PI duyệt bảng (chỉ đọc); --xac-nhan: PI tự chạy ở terminal, gõ DONG-Y")
    d.add_argument("--study", required=True)
    d.add_argument("--xac-nhan", action="store_true", help="PI tự chạy ở terminal: gõ DONG-Y để ghi xác nhận gắn dấu")
    a = ap.parse_args(argv)
    study = re.sub(r"[^\w\-]", "_", a.study.strip())
    out = BASE / "exports" / study
    if a.lenh == "duyet":
        if a.xac_nhan:
            if not sys.stdin.isatty():
                print("Từ chối: --xac-nhan chỉ chạy ở terminal có người gõ (agent/pipe không được duyệt thay PI). Chạy "
                      "không có --xac-nhan để xem gói.", file=sys.stderr)
                return 3
            return duyet_bang(out, study)
        goi = goi_duyet(out, study)
        in_goi_duyet(goi)
        return 0 if not goi["chan"] else (2 if goi["khong_do"] else 1)
    if a.lenh == "trang-thai":
        st = trang_thai(out, study)
        if a.json:
            print(json.dumps(st, ensure_ascii=False, indent=1))
        else:
            bieu = {DA_DUYET: "🟢", NGUOI_SOAN: "🟢", CHUA_DUYET: "🟡", XAC_NHAN_LECH: "🔴", KHONG_CO: "⚪"}
            print(f"BẢNG BỘ BIẾN G3 — {study}: {bieu.get(st['trang_thai'], '•')} {st['trang_thai']} — {st['ly_do']}")
            if st["dau_hien_tai"]:
                print(f"  dấu nội dung hiện tại: {st['dau_hien_tai']}")
            if st["nguon_doi"]:
                print("  🟡 bộ biến máy đã đổi sau khi soạn bảng — chạy doi_chieu_bien_de_cuong để xem lệch")
            print("Chỉ ĐỌC. Agent không ghi xác nhận PI. Cần bác sĩ kiểm chứng.")
        return 0 if st["la_nguon_nguoi_duyet"] else (2 if st["trang_thai"] == KHONG_CO else 1)
    if not a.ghi:
        chu, xem = soan(out, study)
        if chu is None:
            print("• " + "; ".join(xem))
            return 2
        sys.stdout.write(chu)
        return 0
    p, tb, ma = ghi(out, study, ghi_de=a.ghi_de, thay_ban_da_luu=a.thay_ban_da_luu)
    print(("✓ " if p else "• ") + tb + (f": {p.as_posix()}" if p else ""))
    return ma


if __name__ == "__main__":
    import moi_truong_venv as _MV  # PI chạy bằng python3 hệ thống: thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
