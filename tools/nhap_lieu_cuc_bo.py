#!/usr/bin/env python3
"""HỆ NHẬP LIỆU CỤC BỘ theo từ điển REDCap của G5 — nhập lại PHIẾU GIẤY trên máy người nhập (23/11/2026).

VÌ SAO: bệnh viện chưa có REDCap và không có giấy phép. Bác sĩ chủ nhiệm chọn (23/11/2026) xây hệ nhập liệu CỤC BỘ
theo ĐÚNG khuôn từ điển dữ liệu mà G5 đã sinh (`exports/<mã>/G5_REDCap_dictionary_<mã>.csv`). Công cụ KHÔNG sao chép
phần mềm REDCap — chỉ đọc khuôn tệp từ điển; sau này bệnh viện có REDCap thật thì nạp đúng từ điển đó là chuyển sang.

PHẠM VI: CHỈ nhập lại từ phiếu giấy, trên máy người nhập: web cục bộ chỉ nghe 127.0.0.1, không mở mạng, không có chế
độ người bệnh tự điền. Đường nhập kép bằng Excel/SPSS (`tools/nhap_lieu_excel.py`) giữ nguyên, ngang hàng.

DÙNG LẠI, KHÔNG VIẾT BỘ ĐÁNH GIÁ THỨ HAI: đọc từ điển, kế hoạch cột, logic nhánh (`danh_gia_logic`), trường calc
(`tinh_calc`), luật DQ, mã thiếu, kiểm giá trị (`kiem_gia_tri`), so nhập kép (`so_sanh_bang`), ghi CSV + tự kiểm đọc
lại (`ghi_csv`, `tu_kiem_csv`) đều là hàm của `nhap_lieu_excel.py`; luật định danh là luật của cổng tiếp nhận
`import_real_dataset.py`.

LỆNH (chạy bằng Python của môi trường dự án ~/.ebm-venv):
  khoi-tao         tạo kho SQLite ngoài OneDrive/ngoài git (mặc định ~/NhapLieu/<mã>/), ràng vào dấu vân tay từ
                   điển, khai người quản lý dữ liệu đầu tiên
  nguoi-them       khai người nhập (mã/chữ viết tắt + vai nhap_lieu_1 | nhap_lieu_2 | quan_ly_du_lieu), PIN tuỳ chọn
  mo               mở giao diện web cục bộ (127.0.0.1, cổng tự chọn) và trình duyệt
  trang-thai       số phiếu/lượt/ô lệch/truy vấn/khoá — không in giá trị
  kiem-nhat-ky     tính lại cả chuỗi băm của nhật ký kiểm toán + đối chiếu neo + phát lại trạng thái kho
  bao-cao-lech     tỷ lệ lệch nhập kép theo biến (không chứa giá trị) → exports/<mã>/nhap_lieu/
  xuat             CSV khuôn xuất REDCap (ngoài repo) + tự kiểm + tóm tắt bằng chứng cho G5; --tiep-nhan gọi cổng
  sao-luu          sao lưu kho (API backup của SQLite) ra thư mục ngoài repo/ngoài đám mây + kiểm bản sao
  tu-dien-kho      ghi lại bản từ điển mà kho đang ràng (khi từ điển G5 đã đổi)
  ho-so-tham-dinh  hồ sơ thẩm định hệ thống máy tính (yêu cầu, ma trận truy vết, kết quả test, giới hạn, ICH/ALCOA+)
  khai-lop-his     khai biểu mẫu LỚP HIS (không nhập tay, không nhập kép — chỉ nạp từ tệp HIS)
  nhap-his         nạp lớp HIS từ CSV: tệp mang mã nghiên cứu, hoặc tệp mang khoá HIS + BẢNG NỐI (ghép trong bộ nhớ,
                   khoá HIS không vào kho/nhật ký; nhật ký giữ SHA-256 bảng nối + hạn huỷ 30 ngày — SOP-DL-01 §8.4)
  huy-bang-noi     ghi nhận đã huỷ bảng nối (kèm biên bản) — máy không tự xoá tệp
  rut-phieu        rút dữ liệu theo yêu cầu của người tham gia (kèm số biên bản, HAI người: quản lý dữ liệu và giám
                   sát chất lượng): xoá HẲN mọi giá trị của
                   phiếu ở kho và trong nhật ký, tính lại chuỗi băm, giữ một bản ghi về việc xoá, ghi mốc chuỗi mới; mã
                   phiếu không dùng lại được
  don-tep-kho      chạy lại bước dọn tệp kho khi lần rút phiếu trước báo chưa dọn xong (hết đĩa, kho đang mở nơi khác)

BIỂU MẪU LẶP (19/12/2026): đề tài có `exports/<mã>/_nhom-lap.csv` (hoặc --nhom-lap) ⇒ form lặp nhập từng lần lặp
(ngày bắt buộc), nhập kép ghép lần lặp hai lượt theo NGÀY, kiểm số lần lặp với trường đếm và trần số ô, xuất CSV REDCap
DẠNG DÀI (redcap_repeat_instrument/instance) tự kiểm bằng chính lệnh `bien_phai_sinh.py xoay`; --tiep-nhan đưa bảng
RỘNG sau xoay qua cổng tiếp nhận. Lõi dùng chung với đường Excel: `tools/nhap_lieu_lap.py`.

QUY TRÁCH: phiên làm việc gắn MỘT người đã khai; PIN (nếu có) băm PBKDF2 có muối. Đây là QUY TRÁCH PHIÊN CỤC BỘ —
KHÔNG phải chữ ký điện tử theo chuẩn nào. Mã thoát: 0 đạt · 1 còn việc/ĐỎ · 2 không đo được · 3 từ chối.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import csv
import getpass
import hashlib
import hmac
import json
import os
import platform
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import threading
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import cau_noi_spss as SP  # noqa: E402 — thư mục đề tài, mã thiếu, luật «trong repo git»
import import_real_dataset as RDI  # noqa: E402 — luật định danh của cổng tiếp nhận (một nguồn)
import nhap_lieu_excel as NLE  # noqa: E402 — bộ đọc từ điển/đánh giá/kiểm giá trị/so nhập kép/ghi CSV dùng chung
import nhap_lieu_lap as NLL  # noqa: E402 — biểu mẫu lặp: khai báo, kiểm từng lần lặp, ghép nhập kép, xuất dạng dài

TuChoi = NLE.TuChoi
KhongDoDuoc = NLE.KhongDoDuoc

MA_OK, MA_LOI, MA_KHONG_DO, MA_TU_CHOI = 0, 1, 2, 3
CAN_KIEM = "Cần bác sĩ kiểm chứng — mọi giá trị nghi sai phải đối chiếu PHIẾU GỐC, máy không tự sửa."
QUY_TRACH = (
    "Quy trách phiên cục bộ: mỗi thao tác gắn mã người đã đăng nhập trên máy này. Đây KHÔNG phải chữ ký điện tử "
    "theo chuẩn nào."
)
PHIEN_BAN_LUOC_DO = 1
TEN_KHO = "kho_nhap_lieu.sqlite3"
TEN_NEO = "neo_nhat_ky.jsonl"
HASH_GOC = "0" * 64
VONG_BAM_PIN = 200_000
VAI = ("nhap_lieu_1", "nhap_lieu_2", "quan_ly_du_lieu", "giam_sat_chat_luong")
LAN_CUA_VAI = {"nhap_lieu_1": "lan1", "nhap_lieu_2": "lan2"}
LAN = ("lan1", "lan2")
CHOT = "chot"
HIS = "his"  # «lượt» của lớp HIS: chỉ ghi bằng lệnh nhap-his (người quản lý dữ liệu), không nhập tay, không nhập kép
HAN_HUY_BANG_NOI_NGAY = 30  # SOP-DL-01 §8.4: bảng nối (mã nghiên cứu ↔ khoá HIS) huỷ trong 30 ngày, có biên bản
QLDL = "quan_ly_du_lieu"
GSCL = "giam_sat_chat_luong"  # chỉ xác nhận việc rút phiếu — không nhập, không xem, không xuất
TIEN_TO_BANG_CHUNG = "NHAP_LIEU_CUC_BO_bang_chung_"
TIEN_TO_MOC_RUT = "NHAP_LIEU_CUC_BO_moc_sau_rut_"  # mốc chuỗi ngay sau khi rút phiếu: không mã phiếu, không giá trị
# Thành phần đường dẫn của thư mục ĐỒNG BỘ ĐÁM MÂY (so không phân biệt hoa/thường; «onedrive» khớp cả
# «OneDrive - Personal», «OneDrive-Personal»). Dữ liệu chưa qua cổng tiếp nhận không được nằm ở đó.
_DONG_BO_BAT_DAU = ("onedrive",)
_DONG_BO_DUNG = ("cloudstorage", "mobile documents", "icloud drive", "dropbox", "google drive", "googledrive")
_MA_PHIEU_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
_MA_NGUOI_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,15}")
_THAM_CHIEU_RE = re.compile(r"\[([A-Za-z0-9_]+)(?:\(([A-Za-z0-9_-]+)\))?\]")
# Hành động ghi giá trị — `kiem-nhat-ky` PHÁT LẠI các bản ghi này để dựng lại bảng giá trị và so với kho.
HANH_DONG_GIA_TRI = ("NHAP", "CHOT_KHOP", "GIAI_QUYET_LECH", "SUA_CHOT", "NHAP_HIS")
# Rút dữ liệu theo yêu cầu (22/12/2026): cột chứa nội dung bị xoá ở MỌI bản ghi nhật ký của phiếu; giữ thời điểm, người,
# hành động, mã phiếu, lượt. Băm cũ từng dòng KHÔNG được giữ (giá trị ít khả năng ⇒ dò ngược ra được từ băm).
DAU_RUT = "nội dung đã xoá theo yêu cầu rút dữ liệu"
_XOA_KHI_RUT = {"cot": "", "cu": "", "moi": "", "ly_do": DAU_RUT, "tham_chieu": ""}
CO_DON_TEP = "can_don_tep"  # meta: đã xoá phiếu nhưng tệp kho chưa dựng lại ⇒ byte cũ có thể còn trong trang trống
_BANG_CUA_PHIEU = ("gia_tri", "bieu_mau", "luot", "doi_chieu", "lech", "truy_van", "phieu")
_COT_NHAT_KY = ("luc", "nguoi", "hanh_dong", "record_id", "lan", "cot", "cu", "moi", "ly_do", "tham_chieu")

_LUOC_DO = """
CREATE TABLE meta (khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL);
CREATE TABLE nguoi (ma TEXT PRIMARY KEY, vai TEXT NOT NULL, pin_bam TEXT, pin_muoi TEXT, pin_vong INTEGER,
    tao_luc TEXT NOT NULL, tao_boi TEXT NOT NULL);
CREATE TABLE phieu (record_id TEXT PRIMARY KEY, tao_luc TEXT NOT NULL, tao_boi TEXT NOT NULL,
    khoa INTEGER NOT NULL DEFAULT 0, nham INTEGER NOT NULL DEFAULT 0);
CREATE TABLE luot (record_id TEXT NOT NULL, lan TEXT NOT NULL, nguoi TEXT NOT NULL, xong INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (record_id, lan));
CREATE TABLE bieu_mau (record_id TEXT NOT NULL, lan TEXT NOT NULL, form TEXT NOT NULL,
    PRIMARY KEY (record_id, lan, form));
CREATE TABLE gia_tri (record_id TEXT NOT NULL, lan TEXT NOT NULL, cot TEXT NOT NULL, gia_tri TEXT NOT NULL,
    PRIMARY KEY (record_id, lan, cot));
CREATE TABLE doi_chieu (record_id TEXT PRIMARY KEY, so_o INTEGER NOT NULL, so_lech INTEGER NOT NULL,
    luc TEXT NOT NULL, nguoi TEXT NOT NULL);
CREATE TABLE lech (record_id TEXT NOT NULL, cot TEXT NOT NULL, gia_tri_lan1 TEXT NOT NULL, gia_tri_lan2 TEXT NOT NULL,
    giai_quyet INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (record_id, cot));
CREATE TABLE truy_van (id INTEGER PRIMARY KEY AUTOINCREMENT, record_id TEXT NOT NULL, cot TEXT NOT NULL,
    nguon TEXT NOT NULL, ma TEXT NOT NULL, noi_dung TEXT NOT NULL, gia_tri TEXT NOT NULL, trang_thai TEXT NOT NULL,
    tao_luc TEXT NOT NULL, tao_boi TEXT NOT NULL, tra_loi TEXT NOT NULL DEFAULT '',
    dong_ly_do TEXT NOT NULL DEFAULT '');
CREATE TABLE nhat_ky (stt INTEGER PRIMARY KEY, luc TEXT NOT NULL, nguoi TEXT NOT NULL, hanh_dong TEXT NOT NULL,
    record_id TEXT NOT NULL, lan TEXT NOT NULL, cot TEXT NOT NULL, cu TEXT NOT NULL, moi TEXT NOT NULL,
    ly_do TEXT NOT NULL, tham_chieu TEXT NOT NULL, prev_hash TEXT NOT NULL, hash TEXT NOT NULL);
"""
_TRIGGER_CHAN_SUA = """CREATE TRIGGER nhat_ky_khong_sua BEFORE UPDATE ON nhat_ky
    BEGIN SELECT RAISE(ABORT, 'nhat_ky chi ghi them — khong sua'); END;"""
_LUOC_DO += _TRIGGER_CHAN_SUA + """
CREATE TRIGGER nhat_ky_khong_xoa BEFORE DELETE ON nhat_ky
    BEGIN SELECT RAISE(ABORT, 'nhat_ky chi ghi them — khong xoa'); END;
"""
_TRIGGER_BAT_BUOC = ("nhat_ky_khong_sua", "nhat_ky_khong_xoa")


# ───────────────────────────── vị trí kho ─────────────────────────────


def bay_gio() -> str:
    """Thời điểm có MÚI GIỜ (ALCOA+ Contemporaneous) — đồng hồ của máy nhập liệu."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def thu_muc_kho_mac_dinh(study: str) -> Path:
    """~/NhapLieu/<mã> (Windows: %USERPROFILE%\\NhapLieu\\<mã>) — ngoài OneDrive, ngoài repo."""
    SP.thu_muc_de_tai(study)  # kiểm mã đề tài hợp lệ (không chứa / .. )
    return Path.home() / "NhapLieu" / study


def la_thu_muc_dong_bo(p: Path) -> str | None:
    """Thành phần đường dẫn (sau khi giải symlink) thuộc thư mục đồng bộ đám mây; None nếu không."""
    thuc = Path(os.path.realpath(p))
    for phan in (*thuc.parts, *p.parts):
        thap = phan.lower()
        if thap.startswith(_DONG_BO_BAT_DAU) or thap in _DONG_BO_DUNG:
            return phan
    if os.name == "nt":  # Windows: OneDrive có thể đổi tên thư mục — so với biến môi trường của chính OneDrive
        for bien in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            goc = os.environ.get(bien)
            if goc:
                g = os.path.normcase(os.path.realpath(goc))
                t = os.path.normcase(str(thuc))
                if t == g or t.startswith(g.rstrip("\\/") + os.sep):
                    return goc
    return None


def _to_tien_ton_tai(p: Path) -> Path:
    q = Path(os.path.abspath(p))
    while not q.exists() and q.parent != q:
        q = q.parent
    return q


def kiem_vi_tri_du_lieu(p: Path, *, nhan: str = "kho dữ liệu") -> None:
    """TỪ CHỐI thư mục trong OneDrive/thư mục đồng bộ đám mây hoặc trong một repo git (BẤT KỲ repo nào)."""
    dong_bo = la_thu_muc_dong_bo(p)
    if dong_bo:
        raise TuChoi(
            f"{nhan} nằm trong thư mục ĐỒNG BỘ ĐÁM MÂY («{dong_bo}») — dữ liệu phiếu chưa qua cổng tiếp nhận "
            "không được đồng bộ lên đám mây và hay xung đột bản sao. Chọn thư mục ngoài OneDrive "
            "(mặc định ~/NhapLieu/<mã>)."
        )
    repo = SP._trong_repo_git(_to_tien_ton_tai(p))
    if repo:
        raise TuChoi(f"{nhan} nằm TRONG một repo git ({repo.name}) — dữ liệu phải ở ngoài mọi repo.")


# ───────────────────────────── từ điển → kế hoạch nhập ─────────────────────────────


def _doc_co_dinh_danh(td_p: Path) -> dict[str, bool]:
    """Cột «Identifier?» (hoặc «identifier» của API REDCap) — `doc_tu_dien_day_du` không đọc cột này."""
    with open(td_p, encoding="utf-8-sig", newline="") as f:
        dr = csv.DictReader(f)
        ten_cot = next((t for t in (dr.fieldnames or []) if t in ("Variable / Field Name", "field_name")), None)
        cot_dd = next((t for t in (dr.fieldnames or []) if t in ("Identifier?", "identifier")), None)
        if not ten_cot or not cot_dd:
            return {}
        return {(r.get(ten_cot) or "").strip(): (r.get(cot_dd) or "").strip().lower() in ("y", "yes", "1")
                for r in dr}  # fmt: skip


def _sha256_tep(p: Path) -> str:
    return NLE._sha256(p)


def _sha256_chuoi(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


@dataclass
class KeHoach:
    """Từ điển G5 đã đọc + kế hoạch cột (dùng CHUNG `ke_hoach_cot`) + phần loại trừ định danh."""

    study: str
    td_p: Path
    mt_p: Path | None
    luat_p: Path | None
    td: list[dict]
    cot_tat_ca: list  # list[NLE.Cot]
    bo_qua: list[str]
    dinh_danh: dict[str, str]  # tên cột → lý do KHÔNG lưu
    cot: list  # cột ĐƯỢC lưu, theo thứ tự từ điển (cột mã bản ghi đứng đầu)
    ds_calc: list[tuple[str, str]]
    luat_dq: list[dict]
    cot_ngay_mien: frozenset
    dau_van_tay: str
    dac_ta_sha256: str
    td_theo_ten: dict[str, dict] = field(default_factory=dict)
    cot_theo_ten: dict = field(default_factory=dict)
    forms: list[str] = field(default_factory=list)
    # 19/12/2026 — biểu mẫu LẶP (nhap_lieu_lap.py): {form lặp: NhomLapNL}; cột của form lặp KHÔNG nằm trong `cot`
    # (hàng gốc), mà ở `cot_lap_theo_ten`; `forms` chỉ gồm form gốc, `forms_lap` theo thứ tự từ điển.
    nhom_lap: dict = field(default_factory=dict)
    nhom_lap_p: Path | None = None
    dm_xoay: object = None
    luat_lap: dict = field(default_factory=dict)
    cot_lap_theo_ten: dict = field(default_factory=dict)
    forms_lap: list[str] = field(default_factory=list)

    @property
    def cid(self):
        return self.cot[0]

    def cot_cua_form(self, form: str) -> list:
        return [c for c in self.cot[1:] if c.form == form]

    def form_cua_cot(self, ten: str) -> str:
        c = self.cot_theo_ten.get(ten)
        return c.form if c else ""

    def cot_cua_o(self, o: str):
        """Cột của một ô: tên cột gốc, hoặc «<trường lặp>#k» ⇒ (Cot, k). Không có ⇒ (None, None)."""
        t = NLL.tach_o_lap(o)
        if t:
            return self.cot_lap_theo_ten.get(t[0]), t[1]
        return self.cot_theo_ten.get(o), None


def doc_ke_hoach(study: str, tu_dien: str | Path | None = None, ma_thieu: str | Path | None = None,
                 luat_dq: str | Path | None = None, nhom_lap: str | Path | None = None) -> KeHoach:
    td_p, mt_p = NLE.tim_tu_dien(study, str(tu_dien) if tu_dien else None, str(ma_thieu) if ma_thieu else None)
    luat_p = Path(luat_dq).expanduser() if luat_dq else SP.thu_muc_de_tai(study) / "_luat-dq.csv"
    td = NLE.doc_tu_dien_day_du(td_p)
    mt = SP.doc_ma_thieu(mt_p) if mt_p else []
    cot_tat_ca, bo_qua = NLE.ke_hoach_cot(td, mt)
    nl_p = NLL.tim_tep_nhom_lap(study, nhom_lap)
    nhom, dm_xoay = NLL.doc_nhom_lap(study, td_p, cot_tat_ca, nl_p)
    co_dd = _doc_co_dinh_danh(td_p)
    phan_loai_mien = RDI.cot_phan_loai_tu_dien(td_p)  # ĐÚNG miễn trừ mà cổng tiếp nhận áp khi có --dictionary
    cid = cot_tat_ca[0]
    if co_dd.get(cid.truong):
        raise TuChoi(f"trường mã bản ghi «{cid.ten}» bị đánh dấu Identifier? = y — mã bản ghi phải là MÃ NGHIÊN CỨU")
    if RDI._header_issue(cid.ten):
        raise TuChoi(f"trường mã bản ghi «{cid.ten}» có tên gợi ý định danh theo luật cổng tiếp nhận — đổi thành "
                     "mã nghiên cứu (vd record_id) trong bộ biến rồi sinh lại từ điển G5")  # fmt: skip
    dinh_danh: dict[str, str] = {}
    for c in cot_tat_ca[1:]:
        if co_dd.get(c.truong):
            dinh_danh[c.ten] = "từ điển đánh dấu Identifier? = y"
        elif RDI._normalize_header(c.ten) not in phan_loai_mien and RDI._header_issue(c.ten):
            dinh_danh[c.ten] = f"tên cột gợi ý định danh theo luật cổng tiếp nhận ({RDI._header_issue(c.ten)})"
    luu = [c for c in cot_tat_ca if c.ten not in dinh_danh]
    cot = [c for c in luu if c.form not in nhom]
    for f, x in list(nhom.items()):  # trường lặp bị đánh dấu định danh ⇒ không lưu; nhóm giữ các cột còn lại
        x_luu = tuple(c for c in x.cot if c.ten not in dinh_danh)
        if x.truong_ngay not in {c.ten for c in x_luu}:
            raise TuChoi(f"trường ngày «{x.truong_ngay}» của form lặp «{f}» bị đánh dấu định danh — không ghép được")
        nhom[f] = NLL.NhomLapNL(x.nhom, x.form, x.truong_ngay, x.so_o, x.truong_dem, x_luu)
    ds_calc = NLE.truong_calc_tu_dien(td)
    dac_ta = NLE.dau_van_tay_dac_ta(cot_tat_ca)
    goi_vt: dict = {"dac_ta": dac_ta, "calc": ds_calc, "dinh_danh": sorted(dinh_danh)}
    if nhom:  # chỉ đề tài CÓ form lặp mới thêm khoá này ⇒ kho cũ (không lặp) giữ nguyên dấu vân tay
        goi_vt["nhom_lap"] = NLL.dac_ta_nhom_lap(nhom)
    van_tay = _sha256_chuoi(json.dumps(goi_vt, ensure_ascii=False, sort_keys=True))
    luat_goc, luat_lap = NLL.chia_luat(NLE.doc_luat_dq(luat_p), nhom)
    kh = KeHoach(
        study=study, td_p=td_p, mt_p=mt_p, luat_p=luat_p if luat_p.exists() else None, td=td, cot_tat_ca=cot_tat_ca,
        bo_qua=bo_qua, dinh_danh=dinh_danh, cot=cot, ds_calc=ds_calc, luat_dq=luat_goc,
        cot_ngay_mien=RDI.cot_ngay_tu_dien(td_p), dau_van_tay=van_tay, dac_ta_sha256=dac_ta,
    )  # fmt: skip
    kh.td_theo_ten = {t["ten"]: t for t in td}
    kh.cot_theo_ten = {c.ten: c for c in cot}
    kh.nhom_lap, kh.nhom_lap_p, kh.dm_xoay, kh.luat_lap = nhom, nl_p, dm_xoay, luat_lap
    kh.cot_lap_theo_ten = {c.ten: c for c in luu if c.form in nhom}
    for t in td[1:]:
        form = t["form"] or "du_lieu"
        ds = kh.forms_lap if form in nhom else kh.forms
        if form not in ds:
            ds.append(form)
    return kh


# ───────────────────────────── chuẩn hoá + định danh ─────────────────────────────


def quet_pii_gia_tri(kh: KeHoach, ten_cot: str, v: str, *, ma_thieu: dict | None = None) -> list[str]:
    """Mẫu định danh mà CỔNG TIẾP NHẬN sẽ chặn trong ô này — chặn ngay lúc nhập để dữ liệu định danh không vào kho.
    Cùng mẫu (`RDI.VALUE_PATTERNS`), cùng miễn trừ mẫu «date» cho cột từ điển khai kiểu ngày, cùng luật cột BHYT."""
    v = (v or "").strip()
    if not v or (ma_thieu and v in ma_thieu):
        return []
    norm = RDI._normalize_header(ten_cot)
    ra = []
    if RDI._BHYT_COT_RE.search(norm) and RDI._BHYT_MA_RE.match(v):
        ra.append("ma_bhyt_bhxh")
    for nhan, mau in RDI.VALUE_PATTERNS.items():
        if nhan == "date" and norm in kh.cot_ngay_mien:
            continue
        if mau.search(v):
            ra.append(nhan)
    return ra


def quet_pii_van_ban(s: str) -> list[str]:
    """Lý do/tham chiếu/nội dung truy vấn là chữ tự do: chặn SĐT, CCCD/CMND, email, mã thẻ BHYT (không chặn ngày —
    «theo phiếu ngày …» là chuyện thường; nhật ký nằm trong kho cục bộ, không xuất ra)."""
    return [n for n, m in RDI.VALUE_PATTERNS.items() if n != "date" and m.search(s or "")]


def kiem_ma_phieu(rid: str) -> str:
    rid = (rid or "").strip()
    if not _MA_PHIEU_RE.fullmatch(rid):
        raise TuChoi("mã phiếu chỉ gồm chữ không dấu, số, «-», «_» (1–40 ký tự), bắt đầu bằng chữ/số — vd BN-001")
    trung = [n for n, m in RDI.VALUE_PATTERNS.items() if m.search(rid)]
    if trung:
        raise TuChoi(f"mã phiếu trông giống định danh ({', '.join(trung)}) — chỉ dùng MÃ NGHIÊN CỨU")
    return rid


def _ly_do_hop_le(s: str | None, nhan: str) -> str:
    s = (s or "").strip()
    if len(s) < 2:
        raise TuChoi(f"thiếu {nhan}")
    pii = quet_pii_van_ban(s)
    if pii:
        raise TuChoi(f"{nhan} chứa chuỗi giống định danh ({', '.join(pii)}) — không ghi định danh vào hệ")
    return s


_NGAY_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_NGAY_GIO_RE = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?")
_GIO_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


def chuan_hoa_nhap(c, raw) -> tuple[str, str | None, str | None]:
    """Giá trị gõ trên biểu mẫu ⇒ (chuỗi chuẩn, mức NLE.LOI|NLE.TRUY_VAN|None, thông điệp tiếng Việt).

    Chữ/số/mã đi qua ĐÚNG `nhap_lieu_excel.chuyen_o` (NFC, ký tự ẩn, chữ số không ASCII, «1,5», «01»…). Ngày/giờ đến
    từ ô ngày của trình duyệt nên kiểm riêng theo dạng ISO (Excel lưu ngày là đối tượng ngày, web gửi chuỗi)."""
    s = "" if raw is None else str(raw)
    if c.kieu == "hop":
        s = s.strip()
        if s in ("", "0"):
            return "0", None, None
        if s == "1":
            return "1", None, None
        return s, NLE.LOI, "ô chọn nhiều chỉ nhận 0/1"
    if c.kieu in ("ngay", "ngay_gio", "gio"):
        s = NLE._chuan_chuoi(s, {})
        if not s:
            return "", None, None
        khop = [m for m in c.ma_thieu if m.casefold() == s.casefold()]
        if khop:
            return khop[0], None, None
        if c.kieu == "ngay":
            if _NGAY_RE.fullmatch(s):
                try:
                    date.fromisoformat(s)
                    return s, None, None
                except ValueError:
                    pass
            return s, NLE.LOI, "ngày phải theo dạng năm-tháng-ngày (vd 2026-03-12) và là ngày có thật"
        if c.kieu == "ngay_gio":
            m = _NGAY_GIO_RE.fullmatch(s)
            if m:
                try:
                    datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4) or '00'}")
                except ValueError:
                    m = None
            if not m:
                return s, NLE.LOI, "ngày-giờ phải dạng năm-tháng-ngày giờ:phút (vd 2026-03-12 14:30)"
            if "seconds" in c.kiem_tra:
                return f"{m.group(1)} {m.group(2)}:{m.group(3)}:{m.group(4) or '00'}", None, None
            if m.group(4) and m.group(4) != "00":
                return s, NLE.LOI, "trường này không ghi giây"
            return f"{m.group(1)} {m.group(2)}:{m.group(3)}", None, None
        if _GIO_RE.fullmatch(s):
            return s, None, None
        return s, NLE.LOI, "giờ phải dạng giờ:phút 24 giờ (vd 07:45)"
    v, ma, muc = NLE.chuyen_o(c, s, "General", {})
    if muc:
        return v, muc, NLE._GIAI_THICH.get(ma, ma)
    return v, None, None


# ───────────────────────────── nhật ký chuỗi băm ─────────────────────────────


def bam_ban_ghi(stt: int, prev_hash: str, d: dict) -> str:
    """Băm SHA-256 của MỘT bản ghi nhật ký: số thứ tự + băm bản trước + mọi trường (JSON chuẩn tắc)."""
    goi = {"stt": int(stt), "prev_hash": prev_hash, **{k: str(d.get(k, "")) for k in _COT_NHAT_KY}}
    return _sha256_chuoi(json.dumps(goi, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def bam_pin(pin: str, muoi: bytes, vong: int = VONG_BAM_PIN) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), muoi, int(vong)).hex()


@dataclass(frozen=True)
class Phien:
    """Phiên làm việc gắn MỘT người đã khai (quy trách phiên cục bộ)."""

    ma: str
    vai: str


class _GiaoDich:
    def __init__(self, cn: sqlite3.Connection):
        self.cn = cn
        self.neo: tuple[int, str] | None = None
        self.bam_doi: dict[int, str] = {}  # rut-phieu: băm MỚI của các bản ghi được tính lại ⇒ viết lại tệp neo


@dataclass
class KetQuaBieuMau:
    luu: bool = False
    loi: dict = field(default_factory=dict)  # cột → [thông điệp chặn lưu]
    canh_bao: dict = field(default_factory=dict)  # cột → [truy vấn/cảnh báo không chặn]
    loi_chung: list = field(default_factory=list)
    canh_bao_chung: list = field(default_factory=list)
    hien_thi: dict = field(default_factory=dict)  # cột → True | False | None (không đánh giá được)
    gia_tri: dict = field(default_factory=dict)  # giá trị hiện hành (đã chuẩn hoá) của MỌI cột lượt này
    da_luu: dict = field(default_factory=dict)  # giá trị đang lưu trong kho
    calc: dict = field(default_factory=dict)  # trường calc → giá trị | None
    loi_calc: dict = field(default_factory=dict)
    can_ly_do: list = field(default_factory=list)
    so_thay_doi: int = 0
    k: int | None = None  # biểu mẫu lặp: số lần lặp (mã ổn định trong lượt) đã lưu/đang xem

    def co_loi(self) -> bool:
        return bool(self.loi or self.loi_chung)


def _them(d: dict, k: str, s: str) -> None:
    d.setdefault(k, [])
    if s not in d[k]:
        d[k].append(s)


# ───────────────────────────── kho ─────────────────────────────


class Kho:
    """Kho SQLite của MỘT đề tài — mọi thay đổi đi qua đây, mỗi thay đổi một bản ghi nhật ký chuỗi băm."""

    def __init__(self, thu_muc: Path, kh: KeHoach):
        self.thu_muc = Path(thu_muc)
        self.duong_dan = self.thu_muc / TEN_KHO
        self.tep_neo = self.thu_muc / TEN_NEO
        self.kh = kh
        self._khoa = threading.RLock()

    # ── mở / tạo ──
    @classmethod
    def khoi_tao(cls, study: str, thu_muc: Path | None, quan_ly: str, *, pin: str | None = None,
                 tu_dien=None, ma_thieu=None, luat_dq=None, nhom_lap=None, lop_his: list[str] | None = None) -> Kho:
        thu_muc = Path(thu_muc).expanduser() if thu_muc else thu_muc_kho_mac_dinh(study)
        kiem_vi_tri_du_lieu(thu_muc)
        kh = doc_ke_hoach(study, tu_dien, ma_thieu, luat_dq, nhom_lap)
        if lop_his:
            Kho._kiem_forms_his(kh, lop_his)
        if (thu_muc / TEN_KHO).exists():
            raise TuChoi(f"đã có kho ở {thu_muc} — không tạo đè (mở bằng lệnh «mo»)")
        thu_muc.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(thu_muc, 0o700)
        kho = cls(thu_muc, kh)
        cn = sqlite3.connect(kho.duong_dan, isolation_level=None)
        try:
            cn.executescript(_LUOC_DO)
        finally:
            cn.close()
        if os.name != "nt":
            os.chmod(kho.duong_dan, 0o600)
        kho.tep_neo.write_text("", encoding="utf-8", newline="\n")
        ma_ql = kho._kiem_ma_nguoi(quan_ly)
        with kho._gd() as gd:
            meta = {
                "study": study, "phien_ban_luoc_do": str(PHIEN_BAN_LUOC_DO), "ma_kho": uuid.uuid4().hex,
                "dau_van_tay": kh.dau_van_tay, "dac_ta_sha256": kh.dac_ta_sha256, "tu_dien_ten": kh.td_p.name,
                "tu_dien_sha256": _sha256_tep(kh.td_p), "tu_dien_csv": kh.td_p.read_text(encoding="utf-8-sig"),
                "ma_thieu_csv": kh.mt_p.read_text(encoding="utf-8-sig") if kh.mt_p else "", "tao_luc": bay_gio(),
            }  # fmt: skip
            if kh.nhom_lap_p:
                meta["nhom_lap_csv"] = kh.nhom_lap_p.read_text(encoding="utf-8-sig")
            gd.cn.executemany("INSERT INTO meta(khoa, gia_tri) VALUES (?, ?)", list(meta.items()))
            kho._ghi(gd, ma_ql, "KHOI_TAO", moi=kh.dau_van_tay, ly_do=f"từ điển {kh.td_p.name}")
            kho._them_nguoi(gd, ma_ql, QLDL, pin, ma_ql)
            if lop_his:
                kho._dat_lop_his(gd, ma_ql, lop_his, "khai lúc tạo kho")
        return kho

    @classmethod
    def mo(cls, study: str, thu_muc: Path | None = None, *, tu_dien=None, ma_thieu=None, luat_dq=None,
           nhom_lap=None) -> Kho:
        thu_muc = Path(thu_muc).expanduser() if thu_muc else thu_muc_kho_mac_dinh(study)
        kiem_vi_tri_du_lieu(thu_muc)
        if not (thu_muc / TEN_KHO).exists():
            raise KhongDoDuoc(f"chưa có kho ở {thu_muc} — chạy «khoi-tao» trước")
        kh = doc_ke_hoach(study, tu_dien, ma_thieu, luat_dq, nhom_lap)
        kho = cls(thu_muc, kh)
        meta = kho.meta()
        if meta.get("study") != study:
            raise TuChoi(f"kho này thuộc đề tài «{meta.get('study')}», không phải «{study}»")
        if meta.get("dau_van_tay") != kh.dau_van_tay:
            raise TuChoi(
                "TỪ ĐIỂN ĐÃ ĐỔI sau khi tạo kho (dấu vân tay kho "
                f"{str(meta.get('dau_van_tay'))[:12]}… ≠ từ điển hiện tại {kh.dau_van_tay[:12]}…). Kho KHÔNG tự di trú "
                "và giữ nguyên dữ liệu cũ. Cách xử lý: (1) đổi từ điển là nhầm ⇒ khôi phục bản từ điển cũ; (2) đổi có "
                "chủ đích (đề cương sửa đổi đã duyệt) ⇒ ghi bản từ điển mà kho đang ràng bằng «tu-dien-kho --ra <tệp>»,"
                " mở kho cũ bằng «--dictionary <tệp đó>» để xuất/khoá phần đã nhập, rồi tạo kho MỚI cho từ điển mới — "
                "mọi chuyển dữ liệu giữa hai kho do người quản lý dữ liệu làm và ghi nhật ký."
            )
        return kho

    # ── kết nối ──
    def _ket_noi(self) -> sqlite3.Connection:
        cn = sqlite3.connect(self.duong_dan, isolation_level=None, timeout=30)
        cn.row_factory = sqlite3.Row
        cn.execute("PRAGMA synchronous=FULL")
        return cn

    @contextlib.contextmanager
    def _gd(self):
        """Giao dịch ghi (BEGIN IMMEDIATE — tuần tự hoá); neo nhật ký ghi ra tệp SAU KHI commit."""
        with self._khoa:
            cn = self._ket_noi()
            gd = _GiaoDich(cn)
            try:
                cn.execute("BEGIN IMMEDIATE")
                yield gd
                cn.execute("COMMIT")
            except BaseException:
                if cn.in_transaction:
                    cn.execute("ROLLBACK")
                raise
            finally:
                cn.close()
            if gd.bam_doi:
                dong = [json.loads(x) for x in self.tep_neo.read_text(encoding="utf-8").splitlines() if x.strip()]
                dong = [{"stt": n["stt"], "hash": gd.bam_doi.get(int(n["stt"]), n["hash"])} for n in dong]
                dong.append({"stt": gd.neo[0], "hash": gd.neo[1]})
                ghi_an_toan(self.tep_neo, "".join(json.dumps(n) + "\n" for n in dong))
            elif gd.neo:
                with open(self.tep_neo, "a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps({"stt": gd.neo[0], "hash": gd.neo[1]}) + "\n")

    @contextlib.contextmanager
    def _doc(self):
        cn = self._ket_noi()
        try:
            yield cn
        finally:
            cn.close()

    def meta(self) -> dict[str, str]:
        with self._doc() as cn:
            return {r["khoa"]: r["gia_tri"] for r in cn.execute("SELECT khoa, gia_tri FROM meta")}

    # ── nhật ký ──
    def _ghi(self, gd: _GiaoDich, nguoi: str, hanh_dong: str, *, record_id: str = "", lan: str = "", cot: str = "",
             cu: str = "", moi: str = "", ly_do: str = "", tham_chieu: str = "") -> None:
        cuoi = gd.cn.execute("SELECT stt, hash FROM nhat_ky ORDER BY stt DESC LIMIT 1").fetchone()
        stt, prev = (cuoi["stt"] + 1, cuoi["hash"]) if cuoi else (1, HASH_GOC)
        d = {"luc": bay_gio(), "nguoi": nguoi, "hanh_dong": hanh_dong, "record_id": record_id, "lan": lan, "cot": cot,
             "cu": cu, "moi": moi, "ly_do": ly_do, "tham_chieu": tham_chieu}  # fmt: skip
        h = bam_ban_ghi(stt, prev, d)
        gd.cn.execute(
            "INSERT INTO nhat_ky(stt, luc, nguoi, hanh_dong, record_id, lan, cot, cu, moi, ly_do, tham_chieu, "
            "prev_hash, hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (stt, *[d[k] for k in _COT_NHAT_KY], prev, h),
        )
        gd.neo = (stt, h)

    # ── người ──
    @staticmethod
    def _kiem_ma_nguoi(ma: str) -> str:
        ma = (ma or "").strip()
        if not _MA_NGUOI_RE.fullmatch(ma):
            raise TuChoi("mã người nhập: 2–16 ký tự chữ không dấu/số/«._-» (mã hoặc chữ viết tắt, không ghi họ tên)")
        if quet_pii_van_ban(ma):
            raise TuChoi("mã người nhập trông giống định danh — dùng mã/chữ viết tắt")
        return ma

    def _them_nguoi(self, gd: _GiaoDich, ma: str, vai: str, pin: str | None, boi: str) -> None:
        if vai not in VAI:
            raise TuChoi(f"vai phải là một trong {', '.join(VAI)}")
        if gd.cn.execute("SELECT 1 FROM nguoi WHERE ma = ?", (ma,)).fetchone():
            raise TuChoi(f"đã có người mã «{ma}»")
        muoi = bam = vong = None
        if pin:
            if not (4 <= len(pin) <= 32):
                raise TuChoi("PIN dài 4–32 ký tự")
            muoi_b = secrets.token_bytes(16)
            muoi, bam, vong = muoi_b.hex(), bam_pin(pin, muoi_b), VONG_BAM_PIN
        gd.cn.execute("INSERT INTO nguoi(ma, vai, pin_bam, pin_muoi, pin_vong, tao_luc, tao_boi) "
                      "VALUES (?,?,?,?,?,?,?)", (ma, vai, bam, muoi, vong, bay_gio(), boi))  # fmt: skip
        self._ghi(gd, boi, "THEM_NGUOI", cot=ma, moi=vai, ly_do="có PIN" if pin else "không PIN")

    def them_nguoi(self, phien: Phien, ma: str, vai: str, pin: str | None = None) -> None:
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            self._them_nguoi(gd, self._kiem_ma_nguoi(ma), vai, pin, phien.ma)

    def danh_sach_nguoi(self) -> list[dict]:
        with self._doc() as cn:
            return [{"ma": r["ma"], "vai": r["vai"], "co_pin": bool(r["pin_bam"])}
                    for r in cn.execute("SELECT ma, vai, pin_bam FROM nguoi ORDER BY ma")]  # fmt: skip

    def can_pin(self, ma: str) -> bool:
        with self._doc() as cn:
            r = cn.execute("SELECT pin_bam FROM nguoi WHERE ma = ?", ((ma or "").strip(),)).fetchone()
        return bool(r and r["pin_bam"])

    def dang_nhap(self, ma: str, pin: str | None = None) -> Phien:
        ma = (ma or "").strip()
        with self._gd() as gd:
            r = gd.cn.execute("SELECT * FROM nguoi WHERE ma = ?", (ma,)).fetchone()
            dung = False
            if r is not None:
                if r["pin_bam"]:
                    dung = bool(pin) and hmac.compare_digest(
                        bam_pin(pin, bytes.fromhex(r["pin_muoi"]), r["pin_vong"]), r["pin_bam"])
                else:
                    dung = not pin
            if not dung:
                self._ghi(gd, ma if r is not None else "?", "DANG_NHAP_SAI",
                          ly_do="sai PIN" if r is not None else "mã không có")  # fmt: skip
                loi = True
            else:
                self._ghi(gd, ma, "DANG_NHAP", moi=r["vai"])
                loi = False
        if loi:
            raise TuChoi("mã người nhập hoặc PIN không đúng")
        return Phien(ma, r["vai"])

    def dang_xuat(self, phien: Phien) -> None:
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, *VAI)
            self._ghi(gd, phien.ma, "DANG_XUAT")

    def _kiem_phien(self, cn: sqlite3.Connection, phien: Phien, *vai: str) -> None:
        r = cn.execute("SELECT vai FROM nguoi WHERE ma = ?", (phien.ma,)).fetchone()
        if r is None or r["vai"] != phien.vai:
            raise TuChoi("phiên không còn hợp lệ — đăng nhập lại")
        if phien.vai == GSCL and GSCL not in vai:
            raise TuChoi("vai giám sát chất lượng chỉ xác nhận việc rút phiếu (lệnh «rut-phieu»)")
        if vai and phien.vai not in vai:
            raise TuChoi(f"thao tác này chỉ dành cho vai {', '.join(vai)} (bạn: {phien.vai})")

    # ── phiếu ──
    def tao_phieu(self, phien: Phien, record_id: str) -> str:
        rid = kiem_ma_phieu(record_id)
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien)
            if gd.cn.execute("SELECT 1 FROM phieu WHERE record_id = ?", (rid,)).fetchone():
                raise TuChoi(f"đã có phiếu «{rid}»")
            if rid in self._ma_da_rut(gd.cn):
                raise TuChoi(f"phiếu «{rid}» đã rút theo yêu cầu của người tham gia — không nhập lại hay dùng lại mã")
            gd.cn.execute("INSERT INTO phieu(record_id, tao_luc, tao_boi) VALUES (?,?,?)", (rid, bay_gio(), phien.ma))
            self._ghi(gd, phien.ma, "TAO_PHIEU", record_id=rid)
        return rid

    def danh_dau_nham(self, phien: Phien, record_id: str, ly_do: str, *, nham: bool = True) -> None:
        """Phiếu tạo NHẦM mã (gõ sai mã): loại khỏi xuất/khoá — KHÔNG xoá (dữ liệu và nhật ký giữ nguyên)."""
        ly_do = _ly_do_hop_le(ly_do, "lý do")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            p = self._phieu(gd.cn, record_id)
            if p["khoa"]:
                raise TuChoi("phiếu đang khoá — mở khoá trước")
            gd.cn.execute("UPDATE phieu SET nham = ? WHERE record_id = ?", (int(nham), record_id))
            self._ghi(gd, phien.ma, "NHAM_MA" if nham else "BO_NHAM_MA", record_id=record_id, moi=str(int(nham)),
                      ly_do=ly_do)  # fmt: skip

    # ── rút dữ liệu theo yêu cầu của người tham gia ──
    @staticmethod
    def _ma_da_rut(cn: sqlite3.Connection) -> set[str]:
        return {r["record_id"] for r in cn.execute("SELECT record_id FROM nhat_ky WHERE hanh_dong = 'RUT_PHIEU'")}

    def rut_phieu(self, phien: Phien, record_id: str, bien_ban: str, *, phien_2: Phien, xac_nhan_ma: str,
                  chua_nhap: bool = False, thu_muc_bang_chung: Path | None = None) -> dict:
        """Người tham gia rút dữ liệu khi bảng đối chiếu còn: xoá HẲN phiếu khỏi kho, xoá nội dung mọi bản ghi nhật ký
        của phiếu, tính lại chuỗi băm từ bản ghi đầu tiên bị xoá, ghi một bản ghi RUT_PHIEU (số biên bản, số bản ghi,
        các mốc chuỗi cũ còn nằm trong tóm tắt bằng chứng). KHÔNG hoàn tác được ⇒ phải gõ lại mã phiếu và có giám sát
        chất lượng (`phien_2`, tự đăng nhập) cùng đọc mã trên biên bản. Chỉ chạy khi nhật ký đang KHỚP: không để việc
        rút che một lần sửa ngầm có trước. Rút xong ghi ngay một mốc chuỗi mới ra ngoài kho: mốc cũ hết tác dụng từ
        đoạn tính lại, không có mốc mới thì sửa phiếu KHÁC trong đoạn đó sẽ không bị bắt."""
        rid = kiem_ma_phieu(record_id)
        bien_ban = _ly_do_hop_le(bien_ban, "số biên bản rút dữ liệu")
        if (xac_nhan_ma or "").strip() != rid:
            raise TuChoi("mã xác nhận không trùng mã phiếu — việc xoá không hoàn tác được, gõ lại đúng mã phiếu")
        bc = thu_muc_bang_chung or SP.thu_muc_de_tai(self.kh.study) / "nhap_lieu"
        with self._khoa:
            with self._gd() as gd:
                self._kiem_phien(gd.cn, phien, QLDL)
                self._kiem_phien(gd.cn, phien_2, GSCL)
                if rid in self._ma_da_rut(gd.cn):
                    raise TuChoi(f"phiếu «{rid}» đã rút trước đó")
                p = gd.cn.execute("SELECT * FROM phieu WHERE record_id = ?", (rid,)).fetchone()
                if p is None and not chua_nhap:
                    raise TuChoi(f"không có phiếu «{rid}» trong kho — kiểm lại mã; người bệnh rút TRƯỚC khi phiếu "
                                 "được nhập thì khai rõ --chua-nhap")
                if p is not None and chua_nhap:
                    raise TuChoi(f"phiếu «{rid}» ĐÃ có trong kho — bỏ --chua-nhap")
                if p is not None and p["khoa"]:
                    raise TuChoi("phiếu đang khoá — mở khoá (kèm lý do) trước khi rút")
                kt = kiem_kho_tep(self.duong_dan, self.tep_neo, thu_muc_bang_chung=bc)
                if not kt["dat"]:
                    raise TuChoi("nhật ký KHÔNG đạt từ trước khi rút — làm rõ trước: " + "; ".join(kt["loi"][:3]))
                ds = [dict(r) for r in gd.cn.execute("SELECT * FROM nhat_ky ORDER BY stt")]
                dau = next((r["stt"] for r in ds if r["record_id"] == rid), None)
                moc: set[tuple[int, str]] = set()
                ban_sao: list[str] = []
                so_ban_ghi = 0
                if dau is not None:
                    moc = {(kt["dau_chuoi"]["stt"], kt["dau_chuoi"]["hash"])}
                    moc |= {(m["stt"], m["hash"]) for m in _moc_bang_chung(bc, self._ma_kho(gd.cn)) if m["stt"] >= dau}
                    ban_sao = [r["tham_chieu"] for r in ds if r["stt"] > dau and r["hanh_dong"] in ("SAO_LUU", "XUAT")]
                    gd.bam_doi, so_ban_ghi = self._xoa_noi_dung_nhat_ky(gd.cn, ds, rid, dau)
                for bang in _BANG_CUA_PHIEU:
                    gd.cn.execute(f"DELETE FROM {bang} WHERE record_id = ?", (rid,))  # noqa: S608 — tên bảng hằng
                self._ghi(gd, phien.ma, "RUT_PHIEU", record_id=rid, cu=json.dumps(sorted(moc)), moi=str(so_ban_ghi),
                          ly_do="rút dữ liệu theo yêu cầu của người tham gia" + (" (phiếu chưa nhập)" if chua_nhap
                                                                                else "")
                          + f" · giám sát chất lượng: {phien_2.ma}",
                          tham_chieu=bien_ban)  # fmt: skip
                gd.cn.execute("INSERT OR REPLACE INTO meta(khoa, gia_tri) VALUES (?, '1')", (CO_DON_TEP,))
            loi_don = self._don_tep()
        moc_p = self._ghi_moc_sau_rut(bc)
        sau = self.kiem_nhat_ky(thu_muc_bang_chung=bc)
        return {"record_id": rid, "so_ban_ghi_nhat_ky": so_ban_ghi, "ban_sao_can_huy": ban_sao, "kiem": sau,
                "so_phieu_rut": len(sau["phieu_rut"]), "loi_don_tep": loi_don, "moc": moc_p}  # fmt: skip

    def _don_tep(self) -> str:
        """Trang trống của SQLite còn giữ byte cũ ⇒ dựng lại tệp kho. Trả "" khi xong; lỗi (hết đĩa, kho đang mở ở nơi
        khác) thì trả thông điệp và GIỮ dấu `CO_DON_TEP`: việc xoá chưa trọn, kiểm nhật ký còn đỏ, chạy lại được."""
        cn = self._ket_noi()
        try:
            cn.execute("VACUUM")
            cn.execute("DELETE FROM meta WHERE khoa = ?", (CO_DON_TEP,))
        except sqlite3.Error as e:
            return str(e)
        finally:
            cn.close()
        return ""

    def don_tep_kho(self, phien: Phien) -> str:
        """Chạy lại riêng bước dọn tệp sau một lần rút phiếu bị lỗi giữa chừng."""
        with self._khoa:
            with self._doc() as cn:
                self._kiem_phien(cn, phien, QLDL)
            return self._don_tep()

    def _ghi_moc_sau_rut(self, thu_muc: Path) -> Path:
        with self._doc() as cn:
            dau = cn.execute("SELECT stt, hash FROM nhat_ky ORDER BY stt DESC LIMIT 1").fetchone()
            ma_kho = self._ma_kho(cn)
        thu_muc.mkdir(parents=True, exist_ok=True)
        p = thu_muc / f"{TIEN_TO_MOC_RUT}{dau['stt']:06d}.json"
        ghi_an_toan(p, json.dumps({
            "kind": "nhap_lieu_cuc_bo_moc_sau_rut", "study": self.kh.study, "luc": bay_gio(), "ma_kho": ma_kho,
            "nhat_ky": {"dau_chuoi": {"stt": dau["stt"], "hash": dau["hash"]}},
            "ghi_chu": "Mốc chuỗi nhật ký ngay sau một lần rút phiếu; không chứa mã phiếu hay giá trị dữ liệu.",
        }, ensure_ascii=False, indent=1) + "\n")  # fmt: skip
        return p

    @staticmethod
    def _xoa_noi_dung_nhat_ky(cn: sqlite3.Connection, ds: list[dict], rid: str, dau: int) -> tuple[dict[int, str], int]:
        """Xoá nội dung các bản ghi của phiếu `rid` rồi tính lại băm từ bản ghi `dau`. Trigger chặn sửa chỉ gỡ TRONG
        giao dịch này và dựng lại trước khi commit (lỗi giữa chừng ⇒ ROLLBACK trả lại nguyên trạng)."""
        cn.execute("DROP TRIGGER nhat_ky_khong_sua")
        truoc = ds[dau - 2]["hash"] if dau > 1 else HASH_GOC
        bam: dict[int, str] = {}
        n = 0
        for r in ds[dau - 1:]:
            if r["record_id"] == rid:
                r.update(_XOA_KHI_RUT)
                n += 1
            r["prev_hash"], r["hash"] = truoc, bam_ban_ghi(r["stt"], truoc, r)
            cn.execute("UPDATE nhat_ky SET cot = ?, cu = ?, moi = ?, ly_do = ?, tham_chieu = ?, prev_hash = ?, "
                       "hash = ? WHERE stt = ?", (*[r[k] for k in _XOA_KHI_RUT], r["prev_hash"], r["hash"], r["stt"]))
            truoc = bam[r["stt"]] = r["hash"]
        cn.execute(_TRIGGER_CHAN_SUA)
        return bam, n

    @staticmethod
    def _ma_kho(cn: sqlite3.Connection) -> str:
        return cn.execute("SELECT gia_tri FROM meta WHERE khoa = 'ma_kho'").fetchone()["gia_tri"]

    def _phieu(self, cn: sqlite3.Connection, record_id: str) -> sqlite3.Row:
        p = cn.execute("SELECT * FROM phieu WHERE record_id = ?", (record_id,)).fetchone()
        if p is None:
            raise TuChoi(f"không có phiếu «{record_id}»")
        return p

    def danh_sach_phieu(self) -> list[dict]:
        """Trạng thái từng phiếu — KHÔNG có giá trị dữ liệu (người lượt 2 xem được mà không thấy giá trị lượt 1)."""
        with self._doc() as cn:
            luot = {(r["record_id"], r["lan"]): dict(r) for r in cn.execute("SELECT * FROM luot")}
            dc = {r["record_id"] for r in cn.execute("SELECT record_id FROM doi_chieu")}
            lech_mo = {r["record_id"]: r["n"] for r in cn.execute(
                "SELECT record_id, COUNT(*) n FROM lech WHERE giai_quyet = 0 GROUP BY record_id")}
            tv_mo = {r["record_id"]: r["n"] for r in cn.execute(
                "SELECT record_id, COUNT(*) n FROM truy_van WHERE trang_thai != 'dong' GROUP BY record_id")}
            ra = []
            for p in cn.execute("SELECT * FROM phieu ORDER BY record_id"):
                rid = p["record_id"]
                ra.append({
                    "record_id": rid, "khoa": bool(p["khoa"]), "nham": bool(p["nham"]),
                    **{f"{lan}_nguoi": (luot.get((rid, lan)) or {}).get("nguoi", "") for lan in LAN},
                    **{f"{lan}_xong": bool((luot.get((rid, lan)) or {}).get("xong")) for lan in LAN},
                    "da_doi_chieu": rid in dc, "lech_mo": lech_mo.get(rid, 0), "truy_van_mo": tv_mo.get(rid, 0),
                })  # fmt: skip
            return ra

    # ── giá trị ──
    def _gia_tri(self, cn: sqlite3.Connection, record_id: str, lan: str) -> dict[str, str]:
        return {r["cot"]: r["gia_tri"] for r in cn.execute(
            "SELECT cot, gia_tri FROM gia_tri WHERE record_id = ? AND lan = ?", (record_id, lan))}

    def _forms_da_luu(self, cn: sqlite3.Connection, record_id: str, lan: str) -> set[str]:
        return {r["form"] for r in cn.execute(
            "SELECT form FROM bieu_mau WHERE record_id = ? AND lan = ?", (record_id, lan))}

    # ── biểu mẫu lặp: ô «<trường>#k» trong bảng gia_tri ──
    def _nl(self, form: str):
        nl = self.kh.nhom_lap.get(form)
        if nl is None:
            raise TuChoi(f"«{form}» không phải biểu mẫu lặp khai ở {NLL.TEP_NHOM_LAP}")
        return nl

    def _lan_lap(self, cn, record_id: str, lan: str, form: str) -> dict[int, dict[str, str]]:
        """{k: {trường: giá trị đã lưu}} các lần lặp ĐANG CÓ (≥ 1 ô lưu) của một form lặp. Lượt nhập: k là mã ổn
        định của lần lặp trong lượt (không dùng lại); bản chốt: k là vị trí lần lặp sau đối chiếu."""
        ten = set(self._nl(form).ten_cot)
        ra: dict[int, dict[str, str]] = {}
        for cot, v in self._gia_tri(cn, record_id, lan).items():
            t = NLL.tach_o_lap(cot)
            if t and t[0] in ten:
                ra.setdefault(t[1], {})[t[0]] = v
        return dict(sorted(ra.items()))

    def _xep(self, form: str, ds: dict[int, dict[str, str]]) -> list[tuple[int, dict[str, str]]]:
        """Lần lặp theo thứ tự CHUẨN (ngày, rồi các giá trị còn lại) — thứ tự nhập không quan trọng."""
        ks = list(ds)
        return [(ks[i], ds[ks[i]]) for i in NLL.xep_lan_lap(self._nl(form), [ds[k] for k in ks])]

    def _k_moi(self, cn, record_id: str, lan: str, form: str) -> int:
        """Mã lần lặp mới = lớn nhất từng dùng (kể cả lần đã xoá, theo nhật ký) + 1 — không dùng lại mã đã xoá."""
        ten = set(self._nl(form).ten_cot)
        ks = [0]
        for r in cn.execute("SELECT cot FROM nhat_ky WHERE record_id = ? AND lan = ? AND cot LIKE ?",
                            (record_id, lan, f"%{NLL.KY_LAP}%")):  # fmt: skip
            t = NLL.tach_o_lap(r["cot"])
            if t and t[0] in ten:
                ks.append(t[1])
        return max(ks) + 1

    @staticmethod
    def _gia_tri_luu(c, k: int | None, v: str) -> str:
        """Ô của lần lặp lưu khi KHÁC mặc định (checkbox «0», còn lại trống) — tồn tại lần lặp = có ≥ 1 ô lưu."""
        if k is not None and v == ("0" if c.kieu == "hop" else ""):
            return ""
        return v

    def _phat_hien_lap(self, cn, record_id: str, lan: str, dong_goc: dict[str, str]) -> list:
        """Kiểm MỌI lần lặp (từng ô + cấu trúc so với trường đếm và trần số ô) của một lượt/bản chốt."""
        ra: list = []
        for form, nl in self.kh.nhom_lap.items():
            ds = self._xep(form, self._lan_lap(cn, record_id, lan, form))
            ra += NLL.kiem_lan_lap(nl, self.kh.cid, record_id, dong_goc, [(k, g, {}) for k, g in ds],
                                   self.kh.luat_lap.get(form, []), self.kh.ds_calc)  # fmt: skip
        return ra

    # ── lớp HIS: «lượt» riêng, chỉ ghi bằng nhap-his ──
    def _forms_his(self, cn) -> list[str]:
        r = cn.execute("SELECT gia_tri FROM meta WHERE khoa = 'forms_his'").fetchone()
        return list(json.loads(r["gia_tri"])) if r else []

    def forms_his(self) -> list[str]:
        with self._doc() as cn:
            return self._forms_his(cn)

    def _cot_his(self, cn) -> list:
        f = set(self._forms_his(cn))
        return [c for c in self.kh.cot[1:] if c.form in f]

    def _dong_chot(self, cn, record_id: str) -> dict[str, str]:
        """Hàng bản chốt ĐỦ cột = bản chốt nhập kép ∪ lớp HIS (hai tập cột rời nhau)."""
        return self.dong_day_du(record_id, {**self._gia_tri(cn, record_id, CHOT), **self._gia_tri(cn, record_id, HIS)})

    def dong_day_du(self, record_id: str, luu: dict[str, str]) -> dict[str, str]:
        """Hàng ĐỦ mọi cột được lưu: ô chưa nhập = '' (như REDCap), ô chọn nhiều chưa chọn = '0'."""
        ra = {}
        for c in self.kh.cot:
            if c.kieu == "id":
                ra[c.ten] = record_id
            else:
                ra[c.ten] = luu.get(c.ten, "0" if c.kieu == "hop" else "")
        return ra

    def danh_gia_hien_thi(self, dong: dict[str, str]) -> tuple[dict, dict, dict]:
        """(hiển thị từng cột, giá trị calc, lỗi calc) — nhánh đánh giá bằng ĐÚNG `danh_gia_logic`, calc bằng
        `tinh_calc`. Không đánh giá được ⇒ None (KHÔNG BAO GIỜ âm thầm coi là hiện/ẩn)."""
        dong_c, loi_calc = NLE.dong_kem_calc(dong, self.kh.ds_calc)
        hien: dict[str, bool | None] = {}
        for c in self.kh.cot[1:]:
            if not c.nhanh:
                hien[c.ten] = True
                continue
            try:
                hien[c.ten] = bool(NLE.danh_gia_logic(c.nhanh, dong_c))
            except NLE.LogicKhongHo:
                hien[c.ten] = None
        calc = {ten: (dong_c.get(ten) if ten not in loi_calc else None) for ten, _ in self.kh.ds_calc}
        return hien, calc, loi_calc

    def _bang(self, hang: dict[str, dict[str, str]]):
        """`NLE.Bang` dựng từ kho để dùng ĐÚNG `kiem_gia_tri`/`so_sanh_bang`/`ghi_csv`/`tu_kiem_csv`."""
        vi_tri = {rid: {c.ten: f"{c.form}!{c.ten}" for c in self.kh.cot} for rid in hang}
        return NLE.Bang(self.kh.cot, hang, vi_tri, {rid: set(self.kh.forms) for rid in hang}, [], {}, {},
                        [c.ten for c in self.kh.cot])  # fmt: skip

    def _kiem_dong(self, rid: str, dong: dict[str, str]) -> list:
        b = self._bang({rid: dong})
        NLE.kiem_gia_tri(b, self.kh.luat_dq, self.kh.ds_calc)
        return b.phat_hien

    def _cot_cua_luat(self, ma_luat: str) -> list[str]:
        for luat in [*self.kh.luat_dq, *(x for ds in self.kh.luat_lap.values() for x in ds)]:
            if luat["ma_luat"] == ma_luat:
                ra = []
                for m in _THAM_CHIEU_RE.finditer(luat["bieu_thuc_redcap"]):
                    ten = f"{m.group(1)}___{m.group(2)}" if m.group(2) else m.group(1)
                    ra.append(ten)
                return ra
        return []

    def _kiem_luot(self, cn: sqlite3.Connection, phien: Phien, record_id: str, lan: str, *, ghi: bool) -> None:
        if lan not in LAN:
            raise TuChoi("lượt phải là lan1 hoặc lan2")
        self._kiem_phien(cn, phien, "nhap_lieu_1", "nhap_lieu_2")
        if LAN_CUA_VAI.get(phien.vai) != lan:
            raise TuChoi(f"vai {phien.vai} chỉ nhập {LAN_CUA_VAI.get(phien.vai)} — nhập kép phải độc lập")
        p = self._phieu(cn, record_id)
        if ghi and p["khoa"]:
            raise TuChoi("phiếu đã KHOÁ — người quản lý dữ liệu mở khoá (kèm lý do) trước khi sửa")
        if ghi and p["nham"]:
            raise TuChoi("phiếu đã đánh dấu nhầm mã")
        chu = cn.execute("SELECT nguoi FROM luot WHERE record_id = ? AND lan = ?", (record_id, lan)).fetchone()
        if chu and chu["nguoi"] != phien.ma:
            raise TuChoi(f"lượt {lan} của phiếu này do người khác nhập — mỗi lượt một người (quy trách)")
        khac = cn.execute("SELECT nguoi FROM luot WHERE record_id = ? AND lan != ?", (record_id, lan)).fetchone()
        if khac and khac["nguoi"] == phien.ma:
            raise TuChoi("cùng một người không được nhập cả hai lượt của một phiếu")
        if ghi and cn.execute("SELECT 1 FROM doi_chieu WHERE record_id = ?", (record_id,)).fetchone():
            raise TuChoi("phiếu đã đối chiếu nhập kép — mọi sửa đổi làm ở bản chốt (người quản lý dữ liệu)")

    def xem_bieu_mau(self, phien: Phien, record_id: str, lan: str, form: str,
                     gia_tri_moi: dict[str, str] | None = None, ly_do: dict[str, str] | None = None
                     ) -> KetQuaBieuMau:
        """Đánh giá biểu mẫu (KHÔNG lưu): chuẩn hoá giá trị gõ, logic nhánh, calc, kiểm giá trị — lỗi tại chỗ.
        Biểu mẫu chưa lưu lần nào và chưa gõ gì ⇒ chưa nhắc «câu bắt buộc bị trống» (trang mới mở không nhiễu)."""
        with self._doc() as cn:
            self._kiem_luot(cn, phien, record_id, lan, ghi=False)
            bao = bool(gia_tri_moi) or form in self._forms_da_luu(cn, record_id, lan)
            return self._danh_gia(cn, record_id, lan, form, gia_tri_moi or {}, ly_do or {}, bao_bat_buoc=bao)

    def _danh_gia(self, cn, record_id: str, lan: str, form: str, moi: dict[str, str], ly_do: dict[str, str],
                  *, bao_bat_buoc: bool = True) -> KetQuaBieuMau:
        if form in self.kh.nhom_lap:
            raise TuChoi(f"«{form}» là biểu mẫu LẶP — nhập từng lần lặp (thêm/sửa/xoá lần lặp)")
        if form not in self.kh.forms:
            raise TuChoi(f"không có biểu mẫu «{form}» trong từ điển")
        if form in self._forms_his(cn):
            raise TuChoi(f"«{form}» là LỚP HIS — chỉ nạp bằng lệnh «nhap-his» (người quản lý dữ liệu), không nhập tay")
        kq = KetQuaBieuMau()
        luu = self._gia_tri(cn, record_id, lan)
        kq.da_luu = dict(luu)
        cot_form = {c.ten: c for c in self.kh.cot_cua_form(form)}
        hien_tai = dict(luu)
        for ten, raw in moi.items():
            if ten in self.kh.dinh_danh:
                raise TuChoi(f"«{ten}» là trường ĐỊNH DANH ({self.kh.dinh_danh[ten]}) — hệ không lưu định danh; "
                             "chỉ ghi trên phiếu giấy")  # fmt: skip
            if ten not in cot_form:
                raise TuChoi(f"«{ten}» không thuộc biểu mẫu «{form}» (hoặc không phải cột nhập tay)")
            c = cot_form[ten]
            v, muc, tb = chuan_hoa_nhap(c, raw)
            if muc == NLE.LOI:
                _them(kq.loi, ten, tb)
            elif muc:
                _them(kq.canh_bao, ten, tb)
            pii = quet_pii_gia_tri(self.kh, ten, v, ma_thieu=c.ma_thieu)
            if pii:
                _them(kq.loi, ten, f"giá trị giống định danh ({', '.join(pii)}) — cổng tiếp nhận sẽ chặn; không ghi "
                                   "định danh vào hệ")  # fmt: skip
            if c.kieu == "hop":
                hien_tai[ten] = v  # «0»/«1» — ô chọn nhiều đã hiện trên trang luôn có giá trị
            elif v == "":
                hien_tai.pop(ten, None)
            else:
                hien_tai[ten] = v
        dong = self.dong_day_du(record_id, hien_tai)
        kq.gia_tri = dong
        kq.hien_thi, kq.calc, kq.loi_calc = self.danh_gia_hien_thi(dong)
        for ten, c in cot_form.items():
            cu, moi_v = luu.get(ten, ""), hien_tai.get(ten, "")
            if c.kieu == "hop":
                cu, moi_v = luu.get(ten, "0"), hien_tai.get(ten, "0")
            if cu != moi_v:
                kq.so_thay_doi += 1
                if luu.get(ten, "") != "" and not (c.kieu == "hop" and luu.get(ten) == "0" and moi_v == "1"):
                    kq.can_ly_do.append(ten)
                    ld = (ly_do.get(ten) or "").strip()
                    if len(ld) < 2:
                        _them(kq.loi, ten, "đổi giá trị ĐÃ LƯU phải ghi lý do sửa (vd «gõ nhầm, đối chiếu phiếu gốc»)")
                    elif quet_pii_van_ban(ld):
                        _them(kq.loi, ten, "lý do sửa chứa chuỗi giống định danh — không ghi định danh vào hệ")
            if kq.hien_thi.get(ten) is None and c.nhanh:
                _them(kq.canh_bao, ten, f"máy không đánh giá được logic nhánh «{c.nhanh}» — câu được hiện để nhập; "
                                        "đối chiếu tay theo phiếu gốc")  # fmt: skip
        cot_trong_form = set(cot_form)
        for p in self._kiem_dong(record_id, dong):
            if p.muc == NLE.CANH_BAO:
                if p.ma == "logic_nhanh_khong_danh_gia_duoc":
                    continue  # đã báo tại chỗ ở trên
                if p.ma == "luat_dq_khong_danh_gia_duoc":
                    if set(self._cot_cua_luat(p.cot)) & cot_trong_form:
                        kq.canh_bao_chung.append(f"luật {p.cot}: máy không đánh giá được ({p.chi_tiet})")
                continue
            if p.ma.startswith("luat_"):
                lien_quan = [x for x in self._cot_cua_luat(p.ma[5:]) if x in cot_trong_form]
                if lien_quan:
                    _them(kq.canh_bao, lien_quan[0], f"{p.chi_tiet} — đối chiếu phiếu gốc, nhập ĐÚNG như phiếu")
                continue
            if p.ma == "thieu_bat_buoc" and not bao_bat_buoc:
                continue
            if p.cot in cot_trong_form:
                _them(kq.canh_bao, p.cot, p.chi_tiet + (" — nhập đúng như phiếu gốc" if p.ma != "thieu_bat_buoc"
                                                        else ""))  # fmt: skip
        return kq

    def luu_bieu_mau(self, phien: Phien, record_id: str, lan: str, form: str, gia_tri_moi: dict[str, str],
                     ly_do: dict[str, str] | None = None) -> KetQuaBieuMau:
        """Lưu MỘT biểu mẫu của MỘT lượt. Có lỗi chặn ⇒ không lưu ô nào (cả biểu mẫu hoặc không). Mỗi ô đổi một bản
        ghi nhật ký (cũ → mới, lý do bắt buộc khi đổi giá trị đã lưu)."""
        ly_do = ly_do or {}
        with self._gd() as gd:
            self._kiem_luot(gd.cn, phien, record_id, lan, ghi=True)
            kq = self._danh_gia(gd.cn, record_id, lan, form, gia_tri_moi, ly_do)
            if kq.co_loi():
                return kq
            luu = kq.da_luu
            if not gd.cn.execute("SELECT 1 FROM luot WHERE record_id = ? AND lan = ?", (record_id, lan)).fetchone():
                gd.cn.execute("INSERT INTO luot(record_id, lan, nguoi) VALUES (?,?,?)", (record_id, lan, phien.ma))
                self._ghi(gd, phien.ma, "BAT_DAU_LUOT", record_id=record_id, lan=lan)
            for c in self.kh.cot_cua_form(form):
                cu = luu.get(c.ten, "")
                moi_v = kq.gia_tri.get(c.ten, "")
                if c.kieu == "hop" and c.ten not in gia_tri_moi and c.ten not in luu:
                    continue  # nhóm chọn nhiều không hiện trên trang ⇒ không ghi '0' thay người nhập
                if c.ten not in gia_tri_moi and c.kieu != "hop":
                    continue
                if cu == moi_v:
                    continue
                if moi_v == "":
                    gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?",
                                  (record_id, lan, c.ten))  # fmt: skip
                else:
                    gd.cn.execute("INSERT OR REPLACE INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                                  (record_id, lan, c.ten, moi_v))  # fmt: skip
                self._ghi(gd, phien.ma, "NHAP", record_id=record_id, lan=lan, cot=c.ten, cu=cu, moi=moi_v,
                          ly_do=(ly_do.get(c.ten) or "").strip() if c.ten in kq.can_ly_do else "")  # fmt: skip
            if form not in self._forms_da_luu(gd.cn, record_id, lan):
                gd.cn.execute("INSERT INTO bieu_mau(record_id, lan, form) VALUES (?,?,?)", (record_id, lan, form))
                self._ghi(gd, phien.ma, "LUU_BIEU_MAU", record_id=record_id, lan=lan, cot=form)
            kq.luu = True
            kq.da_luu = self._gia_tri(gd.cn, record_id, lan)
        return kq

    def hoan_tat_luot(self, phien: Phien, record_id: str, lan: str) -> None:
        """Đánh dấu lượt nhập XONG: mọi biểu mẫu đã lưu ít nhất một lần và không còn câu bắt buộc đang hiện mà trống
        (phiếu bỏ trống ⇒ ghi mã thiếu)."""
        with self._gd() as gd:
            self._kiem_luot(gd.cn, phien, record_id, lan, ghi=True)
            chu = gd.cn.execute("SELECT xong FROM luot WHERE record_id = ? AND lan = ?", (record_id, lan)).fetchone()
            if chu is None:
                raise TuChoi("lượt này chưa nhập biểu mẫu nào")
            his = set(self._forms_his(gd.cn))
            cot_his = {c.ten for c in self._cot_his(gd.cn)}
            thieu_form = [f for f in self.kh.forms
                          if f not in his and f not in self._forms_da_luu(gd.cn, record_id, lan)]  # fmt: skip
            if thieu_form:
                raise TuChoi("còn biểu mẫu chưa lưu: " + ", ".join(thieu_form))
            dong = self.dong_day_du(record_id, self._gia_tri(gd.cn, record_id, lan))
            thieu = [p.cot for p in self._kiem_dong(record_id, dong)
                     if p.ma == "thieu_bat_buoc" and p.cot not in cot_his]  # fmt: skip
            if thieu:
                raise TuChoi("còn câu bắt buộc đang hiện mà trống (ghi mã thiếu nếu phiếu bỏ trống): "
                             + ", ".join(thieu))  # fmt: skip
            lap = [p for p in self._phat_hien_lap(gd.cn, record_id, lan, dong)
                   if p.muc == NLE.LOI or p.ma == "thieu_bat_buoc"]  # fmt: skip
            if lap:
                raise TuChoi("biểu mẫu lặp chưa đạt: " + "; ".join(f"{p.cot}: {p.chi_tiet}" for p in lap[:8])
                             + (" …" if len(lap) > 8 else ""))  # fmt: skip
            if chu["xong"]:
                return
            gd.cn.execute("UPDATE luot SET xong = 1 WHERE record_id = ? AND lan = ?", (record_id, lan))
            self._ghi(gd, phien.ma, "HOAN_TAT_LUOT", record_id=record_id, lan=lan)

    # ── biểu mẫu lặp: từng lần lặp của một lượt ──
    def ds_lan_lap(self, phien: Phien, record_id: str, lan: str, form: str) -> list[tuple[int, dict[str, str]]]:
        """Các lần lặp của LƯỢT MÌNH theo thứ tự chuẩn (ngày) — người lượt 2 không thấy lượt 1."""
        with self._doc() as cn:
            self._kiem_luot(cn, phien, record_id, lan, ghi=False)
            return self._xep(form, self._lan_lap(cn, record_id, lan, form))

    def xem_lan_lap(self, phien: Phien, record_id: str, lan: str, form: str, k: int | None = None,
                    gia_tri_moi: dict[str, str] | None = None, ly_do: dict[str, str] | None = None) -> KetQuaBieuMau:
        """Đánh giá MỘT lần lặp (KHÔNG lưu). k=None ⇒ lần lặp mới."""
        with self._doc() as cn:
            self._kiem_luot(cn, phien, record_id, lan, ghi=False)
            return self._danh_gia_lap(cn, record_id, lan, form, k, gia_tri_moi or {}, ly_do or {},
                                      bao_bat_buoc=bool(gia_tri_moi) or k is not None)  # fmt: skip

    def _danh_gia_lap(self, cn, record_id: str, lan: str, form: str, k: int | None, moi: dict[str, str],
                      ly_do: dict[str, str], *, bao_bat_buoc: bool = True) -> KetQuaBieuMau:
        """Như `_danh_gia` nhưng cho MỘT lần lặp: chuẩn hoá ô, định danh, logic nhánh/calc/luật trên hàng «gốc của
        lượt + lần lặp», lý do khi đổi ô đã lưu. Chặn lưu: lỗi kiểu, định danh, thiếu ngày, vượt trần số lần lặp."""
        nl = self._nl(form)
        ds = self._lan_lap(cn, record_id, lan, form)
        if k is not None and k not in ds:
            raise TuChoi(f"không có lần lặp {k} của «{form}» ở lượt này")
        kq = KetQuaBieuMau(k=k)
        luu = dict(ds.get(k, {})) if k is not None else {}
        kq.da_luu = dict(luu)
        cot_form = {c.ten: c for c in nl.cot}
        hien_tai = {c.ten: luu.get(c.ten, nl.mac_dinh(c)) for c in nl.cot}
        for ten, raw in moi.items():
            if ten in self.kh.dinh_danh:
                raise TuChoi(f"«{ten}» là trường ĐỊNH DANH ({self.kh.dinh_danh[ten]}) — hệ không lưu định danh; "
                             "chỉ ghi trên phiếu giấy")  # fmt: skip
            if ten not in cot_form:
                raise TuChoi(f"«{ten}» không thuộc biểu mẫu lặp «{form}» (hoặc không phải cột nhập tay)")
            c = cot_form[ten]
            v, muc, tb = chuan_hoa_nhap(c, raw)
            if muc == NLE.LOI:
                _them(kq.loi, ten, tb)
            elif muc:
                _them(kq.canh_bao, ten, tb)
            pii = quet_pii_gia_tri(self.kh, ten, v, ma_thieu=c.ma_thieu)
            if pii:
                _them(kq.loi, ten, f"giá trị giống định danh ({', '.join(pii)}) — cổng tiếp nhận sẽ chặn; không ghi "
                                   "định danh vào hệ")  # fmt: skip
            hien_tai[ten] = v
        if bao_bat_buoc and not hien_tai.get(nl.truong_ngay):
            _them(kq.loi, nl.truong_ngay, "lần lặp phải có NGÀY (khoá ghép nhập kép, khoá xếp thứ tự) — bỏ cả lần "
                                          "lặp thì dùng «xoá lần lặp» kèm lý do")  # fmt: skip
        if k is None and len(ds) >= nl.so_o:
            kq.loi_chung.append(f"đã đủ {nl.so_o} lần lặp «{form}» (trần khai ở {NLL.TEP_NHOM_LAP}) — không thêm được; "
                                "số lần thật nhiều hơn ⇒ báo người quản lý dữ liệu (sửa khai báo qua đề cương)")
        dong_goc = self.dong_day_du(record_id, self._gia_tri(cn, record_id, lan))
        kq.gia_tri = dict(hien_tai)
        dong_c, kq.loi_calc = NLE.dong_kem_calc(NLL.dong_lan_lap(nl, dong_goc, hien_tai), self.kh.ds_calc)
        for c in nl.cot:
            if not c.nhanh:
                kq.hien_thi[c.ten] = True
                continue
            try:
                kq.hien_thi[c.ten] = bool(NLE.danh_gia_logic(c.nhanh, dong_c))
            except NLE.LogicKhongHo:
                kq.hien_thi[c.ten] = None
        kq.calc = {ten: (dong_c.get(ten) if ten not in kq.loi_calc else None) for ten, _ in self.kh.ds_calc}
        for ten, c in cot_form.items():
            if self._gia_tri_luu(c, 0, luu.get(ten, "")) != self._gia_tri_luu(c, 0, hien_tai.get(ten, "")):
                kq.so_thay_doi += 1
                if luu.get(ten, "") != "":
                    kq.can_ly_do.append(ten)
                    ly_do_lan = (ly_do.get(ten) or "").strip()
                    if len(ly_do_lan) < 2:
                        _them(kq.loi, ten, "đổi giá trị ĐÃ LƯU phải ghi lý do sửa (vd «gõ nhầm, đối chiếu phiếu gốc»)")
                    elif quet_pii_van_ban(ly_do_lan):
                        _them(kq.loi, ten, "lý do sửa chứa chuỗi giống định danh — không ghi định danh vào hệ")
            if kq.hien_thi.get(ten) is None and c.nhanh:
                _them(kq.canh_bao, ten, f"máy không đánh giá được logic nhánh «{c.nhanh}» — câu được hiện để nhập; "
                                        "đối chiếu tay theo phiếu gốc")  # fmt: skip
        for p in NLL.kiem_mot_lan(nl, self.kh.cid, record_id, dong_goc, k or 1, hien_tai, {},
                                  self.kh.luat_lap.get(form, []), self.kh.ds_calc):  # fmt: skip
            ten = p.cot.partition(NLL.KY_LAP)[0]
            if p.ma == "lan_lap_thieu_ngay" or (p.ma == "thieu_bat_buoc" and not bao_bat_buoc):
                continue
            if p.muc == NLE.CANH_BAO:
                if p.ma == "luat_dq_khong_danh_gia_duoc":
                    kq.canh_bao_chung.append(f"luật {p.cot}: máy không đánh giá được ({p.chi_tiet})")
                continue
            if p.ma.startswith("luat_"):
                lien_quan = [x for x in self._cot_cua_luat(p.ma[5:]) if x in cot_form]
                if lien_quan:
                    _them(kq.canh_bao, lien_quan[0], f"{p.chi_tiet} — đối chiếu phiếu gốc, nhập ĐÚNG như phiếu")
                continue
            if ten in cot_form:
                _them(kq.canh_bao, ten, p.chi_tiet + (" — nhập đúng như phiếu gốc" if p.ma != "thieu_bat_buoc" else ""))
        return kq

    def luu_lan_lap(self, phien: Phien, record_id: str, lan: str, form: str, k: int | None,
                    gia_tri_moi: dict[str, str], ly_do: dict[str, str] | None = None) -> KetQuaBieuMau:
        """Lưu MỘT lần lặp (k=None ⇒ thêm lần lặp mới, mã k cấp mới, không dùng lại mã đã xoá). Có lỗi chặn ⇒ không
        lưu ô nào. Mỗi ô đổi một bản ghi nhật ký «<trường>#k» (cũ → mới, lý do khi đổi ô đã lưu)."""
        ly_do = ly_do or {}
        with self._gd() as gd:
            self._kiem_luot(gd.cn, phien, record_id, lan, ghi=True)
            kq = self._danh_gia_lap(gd.cn, record_id, lan, form, k, gia_tri_moi, ly_do)
            if kq.co_loi():
                return kq
            nl = self._nl(form)
            if k is None:
                k = self._k_moi(gd.cn, record_id, lan, form)
            if not gd.cn.execute("SELECT 1 FROM luot WHERE record_id = ? AND lan = ?", (record_id, lan)).fetchone():
                gd.cn.execute("INSERT INTO luot(record_id, lan, nguoi) VALUES (?,?,?)", (record_id, lan, phien.ma))
                self._ghi(gd, phien.ma, "BAT_DAU_LUOT", record_id=record_id, lan=lan)
            for c in nl.cot:
                cu = kq.da_luu.get(c.ten, "")
                moi_v = self._gia_tri_luu(c, k, kq.gia_tri.get(c.ten, ""))
                if cu == moi_v:
                    continue
                o = NLL.o_lap(c.ten, k)
                if moi_v == "":
                    gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?",
                                  (record_id, lan, o))  # fmt: skip
                else:
                    gd.cn.execute("INSERT OR REPLACE INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                                  (record_id, lan, o, moi_v))  # fmt: skip
                self._ghi(gd, phien.ma, "NHAP", record_id=record_id, lan=lan, cot=o, cu=cu, moi=moi_v,
                          ly_do=(ly_do.get(c.ten) or "").strip() if c.ten in kq.can_ly_do else "")  # fmt: skip
            kq.luu, kq.k = True, k
            kq.da_luu = self._lan_lap(gd.cn, record_id, lan, form).get(k, {})
        return kq

    def xoa_lan_lap(self, phien: Phien, record_id: str, lan: str, form: str, k: int, ly_do: str) -> None:
        """Xoá MỘT lần lặp nhập nhầm (vd nhập trùng) — bắt buộc lý do; mỗi ô xoá một bản ghi nhật ký (cũ → trống)."""
        ly_do = _ly_do_hop_le(ly_do, "lý do xoá lần lặp")
        with self._gd() as gd:
            self._kiem_luot(gd.cn, phien, record_id, lan, ghi=True)
            ds = self._lan_lap(gd.cn, record_id, lan, form)
            if k not in ds:
                raise TuChoi(f"không có lần lặp {k} của «{form}» ở lượt này")
            for ten, v in ds[k].items():
                o = NLL.o_lap(ten, k)
                gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?", (record_id, lan, o))
                self._ghi(gd, phien.ma, "NHAP", record_id=record_id, lan=lan, cot=o, cu=v, moi="", ly_do=ly_do)

    # ── lớp HIS: khai biểu mẫu, nạp tệp, ghép qua bảng nối, ghi huỷ bảng nối ──
    @staticmethod
    def _kiem_forms_his(kh: KeHoach, forms: list[str]) -> list[str]:
        ra = []
        for f in forms:
            f = (f or "").strip()
            if f in kh.nhom_lap:
                raise TuChoi(f"«{f}» là biểu mẫu lặp — lớp HIS phải là biểu mẫu gốc")
            if f not in kh.forms:
                raise TuChoi(f"không có biểu mẫu «{f}» trong từ điển")
            if f == kh.cid.form:
                raise TuChoi(f"«{f}» chứa trường mã bản ghi — không khai làm lớp HIS")
            if not kh.cot_cua_form(f):
                raise TuChoi(f"biểu mẫu «{f}» không có cột nhập nào được lưu")
            if f not in ra:
                ra.append(f)
        if not ra:
            raise TuChoi("chưa nêu biểu mẫu lớp HIS")
        return ra

    def _dat_lop_his(self, gd, ma: str, forms: list[str], ly_do: str) -> None:
        forms = self._kiem_forms_his(self.kh, forms)
        cu = self._forms_his(gd.cn)
        cot_moi = {c.ten for f in forms for c in self.kh.cot_cua_form(f)}
        da_nhap = {r["cot"] for r in gd.cn.execute("SELECT DISTINCT cot FROM gia_tri WHERE lan IN ('lan1', 'lan2')")}
        da_nhap |= {r["form"] for r in gd.cn.execute("SELECT DISTINCT form FROM bieu_mau")}
        trung = sorted((cot_moi | set(forms)) & da_nhap)
        if trung:
            raise TuChoi("đã có dữ liệu NHẬP TAY ở biểu mẫu muốn khai lớp HIS (" + ", ".join(trung[:5]) + ") — không "
                         "khai lại được; dữ liệu đã nhập phải xử lý theo SOP trước")  # fmt: skip
        bo = [f for f in cu if f not in forms]
        cot_bo = {c.ten for f in bo for c in self.kh.cot_cua_form(f)}
        if cot_bo & {r["cot"] for r in gd.cn.execute("SELECT DISTINCT cot FROM gia_tri WHERE lan = ?", (HIS,))}:
            raise TuChoi("biểu mẫu muốn bỏ khỏi lớp HIS đã có giá trị nạp từ HIS — không bỏ được")
        gia = json.dumps(forms, ensure_ascii=False)
        gd.cn.execute("INSERT OR REPLACE INTO meta(khoa, gia_tri) VALUES ('forms_his', ?)", (gia,))
        self._ghi(gd, ma, "KHAI_LOP_HIS", cu=json.dumps(cu, ensure_ascii=False) if cu else "", moi=gia, ly_do=ly_do)

    def khai_lop_his(self, phien: Phien, forms: list[str], ly_do: str) -> list[str]:
        """Khai biểu mẫu nào là LỚP HIS (không nhập tay, không nhập kép; chỉ nạp từ tệp HIS) — người quản lý dữ liệu."""
        ly_do = _ly_do_hop_le(ly_do, "lý do khai lớp HIS")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            self._dat_lop_his(gd, phien.ma, forms, ly_do)
            return self._forms_his(gd.cn)

    def nhap_his(self, phien: Phien, tep: Path, *, bang_noi: Path | None = None, khoa: str | None = None,
                 ly_do: str | None = None) -> dict:
        """Nạp lớp HIS từ CSV — TẤT CẢ hoặc KHÔNG (mọi lỗi ⇒ không ghi ô nào).

        Hai đường (SOP-DL-01 §8): (a) tệp đã mang mã nghiên cứu (cột mã bản ghi + đúng các cột lớp HIS) — Phòng
        CNTT/QLCL tự ghép; (b) tệp mang KHOÁ HIS (cột `khoa`) + BẢNG NỐI hai cột (mã nghiên cứu, khoá HIS): máy ghép
        TRONG BỘ NHỚ — khoá HIS không bao giờ vào kho, nhật ký hay bản in; nhật ký chỉ giữ SHA-256 của bảng nối và hạn
        huỷ 30 ngày (§8.4). Giá trị đi qua ĐÚNG bộ chuẩn hoá + quét định danh của biểu mẫu; ghi đè giá trị HIS đã nạp
        phải có lý do. Kết quả kèm phát hiện kiểm giá trị/luật DQ chỉ tham chiếu lớp HIS (vd DQ08/DQ09) để xử lý."""
        tep = Path(tep).expanduser()
        kiem_vi_tri_du_lieu(tep, nhan="tệp HIS")
        if not tep.is_file():
            raise KhongDoDuoc(f"không thấy tệp HIS: {tep}")
        if (bang_noi is None) != (not khoa):
            raise TuChoi("ghép qua bảng nối cần CẢ --bang-noi lẫn --khoa (tên cột khoá HIS)")
        ly_do_ghi = _ly_do_hop_le(ly_do, "lý do nạp lại") if ly_do else ""
        cid = self.kh.cid.ten
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
            forms = self._forms_his(cn)
            cot_his = self._cot_his(cn)
        if not forms:
            raise TuChoi("kho chưa khai lớp HIS — «khai-lop-his --form <biểu mẫu>» trước")
        ten_his = [c.ten for c in cot_his]
        cot_khoa = (khoa or "").strip() or cid
        tieu_de, hang = _doc_csv_nhap(tep)
        thua = [t for t in tieu_de if t not in (cot_khoa, *ten_his)]
        thieu = [t for t in (cot_khoa, *ten_his) if t not in tieu_de]
        if thua or thieu or len(set(tieu_de)) != len(tieu_de):
            raise TuChoi("tệp HIS phải có ĐÚNG cột " + (f"khoá «{cot_khoa}»" if khoa else f"mã bản ghi «{cid}»")
                         + " + các cột lớp HIS, không cột nào khác (chặn định danh lọt vào)"
                         + (f"; thừa: {', '.join(thua)}" if thua else "") + (f"; thiếu: {', '.join(thieu)}"
                                                                              if thieu else ""))  # fmt: skip
        sha_tep = _sha256_tep(tep)
        sha_noi = None
        n_noi = 0
        if bang_noi is not None:
            bang_noi = Path(bang_noi).expanduser()
            kiem_vi_tri_du_lieu(bang_noi, nhan="bảng nối")
            if not bang_noi.is_file():
                raise KhongDoDuoc(f"không thấy bảng nối: {bang_noi}")
            td_noi, hang_noi = _doc_csv_nhap(bang_noi)
            if sorted(td_noi) != sorted({cid, cot_khoa}) or len(td_noi) != 2:
                raise TuChoi(f"bảng nối phải có ĐÚNG hai cột «{cid}» và «{cot_khoa}» (không cột nào khác)")
            noi: dict[str, str] = {}
            rid_noi: set[str] = set()
            for r in hang_noi:
                kk, rr = (r.get(cot_khoa) or "").strip(), (r.get(cid) or "").strip()
                if not kk or not rr:
                    raise TuChoi("bảng nối có dòng thiếu khoá HIS hoặc mã nghiên cứu")
                if kk in noi or rr in rid_noi:
                    raise TuChoi("bảng nối có khoá HIS hoặc mã nghiên cứu TRÙNG — nối phải một-một")
                noi[kk] = rr
                rid_noi.add(rr)
            sha_noi, n_noi = _sha256_tep(bang_noi), len(noi)
        theo_rid: dict[str, dict[str, str]] = {}
        loi: list[str] = []
        khong_noi = 0
        for i, r in enumerate(hang, start=2):
            kk = (r.get(cot_khoa) or "").strip()
            if not kk:
                loi.append(f"dòng {i}: trống cột {'khoá HIS' if khoa else cid}")
                continue
            if bang_noi is not None:
                if kk not in noi:
                    khong_noi += 1  # KHÔNG in khoá HIS
                    continue
                rid = noi[kk]
            else:
                rid = kk
            if rid in theo_rid:
                loi.append(f"dòng {i}: mã nghiên cứu {rid} xuất hiện hai lần trong tệp HIS" if not khoa
                           else f"dòng {i}: hai dòng HIS cùng ghép vào {rid}")  # fmt: skip
                continue
            theo_rid[rid] = {t: r.get(t) or "" for t in ten_his}
        if khong_noi:
            loi.append(f"{khong_noi} dòng HIS có khoá KHÔNG có trong bảng nối (không in khoá — đối chiếu tại "
                       "Phòng CNTT/QLCL)")  # fmt: skip
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            if self._forms_his(gd.cn) != forms:
                raise TuChoi("khai báo lớp HIS vừa đổi — chạy lại lệnh")
            phieu = {r["record_id"]: dict(r) for r in gd.cn.execute("SELECT * FROM phieu")}
            da_rut = self._ma_da_rut(gd.cn)
            moi: dict[str, dict[str, str]] = {}
            for rid, gt in theo_rid.items():
                p = phieu.get(rid)
                if p is None:
                    loi.append(f"{rid}: phiếu đã rút theo yêu cầu — bỏ dòng này khỏi tệp HIS" if rid in da_rut
                               else f"{rid}: không có phiếu trong kho")  # fmt: skip
                    continue
                if p["nham"]:
                    loi.append(f"{rid}: phiếu đã đánh dấu nhầm mã")
                    continue
                if p["khoa"]:
                    loi.append(f"{rid}: phiếu đã KHOÁ — mở khoá (kèm lý do) trước khi nạp lại")
                    continue
                moi[rid] = {}
                for c in cot_his:
                    v, muc, tb = chuan_hoa_nhap(c, gt[c.ten])
                    if muc == NLE.LOI:
                        loi.append(f"{rid}/{c.ten}: {tb}")
                    pii = quet_pii_gia_tri(self.kh, c.ten, v, ma_thieu=c.ma_thieu)
                    if pii:
                        loi.append(f"{rid}/{c.ten}: giá trị giống định danh ({', '.join(pii)})")
                    moi[rid][c.ten] = v
            doi: list[tuple[str, str, str, str]] = []
            for rid, gt in moi.items():
                cu_his = self._gia_tri(gd.cn, rid, HIS)
                for ten, v in gt.items():
                    cu = cu_his.get(ten, "")
                    if cu != v:
                        if cu != "" and not ly_do_ghi:
                            loi.append(f"{rid}/{ten}: đổi giá trị HIS ĐÃ NẠP — chạy lại kèm --ly-do")
                        doi.append((rid, ten, cu, v))
            if loi:
                raise TuChoi(f"KHÔNG nạp ô nào — {len(loi)} lỗi: " + "; ".join(loi[:12]) + (" …" if len(loi) > 12
                                                                                         else ""))  # fmt: skip
            for rid, ten, cu, v in doi:
                if v == "":
                    gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?", (rid, HIS, ten))
                else:
                    gd.cn.execute("INSERT OR REPLACE INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                                  (rid, HIS, ten, v))  # fmt: skip
                self._ghi(gd, phien.ma, "NHAP_HIS", record_id=rid, lan=HIS, cot=ten, cu=cu, moi=v,
                          ly_do=ly_do_ghi if cu != "" else "", tham_chieu=f"tệp HIS {sha_tep[:12]}")  # fmt: skip
            self._ghi(gd, phien.ma, "NAP_HIS_LO", moi=sha_tep, ly_do=f"{len(moi)} phiếu · {len(doi)} ô đổi"
                      + (" · ghép qua bảng nối" if sha_noi else " · tệp mang mã nghiên cứu"),
                      tham_chieu=f"bảng nối {sha_noi[:12]}" if sha_noi else "")  # fmt: skip
            if sha_noi:
                han = date.fromordinal(date.today().toordinal() + HAN_HUY_BANG_NOI_NGAY).isoformat()
                self._ghi(gd, phien.ma, "BANG_NOI_DUNG", moi=sha_noi, ly_do=f"hạn huỷ {han} (SOP-DL-01 §8.4)",
                          tham_chieu=f"{n_noi} dòng")  # fmt: skip
            con_thieu = sorted(rid for rid, p in phieu.items() if not p["nham"]
                               and rid not in moi and not self._gia_tri(gd.cn, rid, HIS))  # fmt: skip
        phat_hien = self._kiem_lop_his(list(moi), cot_his)
        return {"so_phieu": len(moi), "so_o_doi": len(doi), "tep_sha256": sha_tep, "bang_noi_sha256": sha_noi,
                "phieu_chua_co_his": con_thieu, "phat_hien": phat_hien,
                "han_huy_bang_noi": han if sha_noi else None}  # fmt: skip

    def _kiem_lop_his(self, rids: list[str], cot_his: list) -> list[dict]:
        """Kiểm giá trị (khoảng, danh mục) các cột lớp HIS + luật DQ CHỈ tham chiếu lớp HIS, trên hàng chỉ có lớp HIS
        — báo để xử lý theo SOP §8.3; truy vấn chính thức sinh ở «quét truy vấn» trên bản chốt ∪ HIS."""
        ten = {c.ten for c in cot_his}
        truong = {c.truong for c in cot_his}
        luat = [x for x in self.kh.luat_dq if not x.get("khong_ho")
                and {m.group(1) for m in _THAM_CHIEU_RE.finditer(x["bieu_thuc_redcap"])} <= truong]  # fmt: skip
        ra: list[dict] = []
        with self._doc() as cn:
            for rid in rids:
                dong = self.dong_day_du(rid, self._gia_tri(cn, rid, HIS))
                b = NLE.Bang([self.kh.cid, *cot_his], {rid: dong}, {rid: {}}, {}, [], {}, {},
                             [self.kh.cid.ten, *ten])  # fmt: skip
                NLE.kiem_gia_tri(b, luat, self.kh.ds_calc)
                for p in b.phat_hien:
                    if p.muc != NLE.CANH_BAO and (p.cot in ten or p.ma.startswith("luat_")):
                        ra.append({"record_id": rid, "cot": p.cot, "ma": p.ma, "chi_tiet": p.chi_tiet})
        return ra

    def huy_bang_noi(self, phien: Phien, sha256: str, bien_ban: str, *, tep: Path | None = None) -> str:
        """GHI NHẬN huỷ bảng nối (máy không xoá tệp của Phòng CNTT/QLCL): cần số/biên bản huỷ; nêu --tep thì tệp đó
        phải KHÔNG còn tồn tại."""
        bien_ban = _ly_do_hop_le(bien_ban, "số/tham chiếu biên bản huỷ")
        tien_to = (sha256 or "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{8,64}", tien_to):
            raise TuChoi("--sha256: ít nhất 8 ký tự hex đầu của SHA-256 bảng nối (xem «trang-thai»)")
        if tep is not None and Path(tep).expanduser().exists():
            raise TuChoi("tệp bảng nối VẪN CÒN ở đường dẫn đã nêu — huỷ tệp theo SOP rồi mới ghi nhận")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            dung = {r["moi"] for r in gd.cn.execute("SELECT moi FROM nhat_ky WHERE hanh_dong = 'BANG_NOI_DUNG'")}
            huy = {r["moi"] for r in gd.cn.execute("SELECT moi FROM nhat_ky WHERE hanh_dong = 'HUY_BANG_NOI'")}
            khop = sorted(x for x in dung if x.startswith(tien_to))
            if len(khop) != 1:
                raise TuChoi("không có bảng nối nào khớp" if not khop else "nhiều bảng nối khớp — nêu thêm ký tự")
            if khop[0] in huy:
                raise TuChoi("bảng nối này đã ghi nhận huỷ")
            self._ghi(gd, phien.ma, "HUY_BANG_NOI", moi=khop[0], ly_do=bien_ban, tham_chieu="SOP-DL-01 §8.4")
            return khop[0]

    # ── nhập kép: đối chiếu ──
    def doi_chieu(self, phien: Phien, record_id: str) -> dict:
        """So TỪNG Ô hai lượt (ĐÚNG `NLE.so_sanh_bang`). Ô khớp ⇒ ghi bản chốt; ô lệch ⇒ chờ giải quyết theo phiếu
        gốc. Chạy một lần cho mỗi phiếu (lượt bị khoá sửa sau đó)."""
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            p = self._phieu(gd.cn, record_id)
            if p["nham"]:
                raise TuChoi("phiếu đã đánh dấu nhầm mã")
            if gd.cn.execute("SELECT 1 FROM doi_chieu WHERE record_id = ?", (record_id,)).fetchone():
                return self.trang_thai_doi_chieu(record_id, cn=gd.cn)
            luot = {r["lan"]: r for r in gd.cn.execute("SELECT * FROM luot WHERE record_id = ?", (record_id,))}
            chua = [lan for lan in LAN if not (luot.get(lan) and luot[lan]["xong"])]
            if chua:
                raise TuChoi("chưa đối chiếu được — lượt chưa hoàn tất: " + ", ".join(chua))
            if luot["lan1"]["nguoi"] == luot["lan2"]["nguoi"]:
                raise TuChoi("hai lượt do cùng một người nhập — không phải nhập kép độc lập")
            b1 = self._bang({record_id: self.dong_day_du(record_id, self._gia_tri(gd.cn, record_id, "lan1"))})
            b2 = self._bang({record_id: self.dong_day_du(record_id, self._gia_tri(gd.cn, record_id, "lan2"))})
            cot_his = {c.ten for c in self._cot_his(gd.cn)}
            ss = NLE.so_sanh_bang(b1, b2, [c for c in self.kh.cot if c.ten not in cot_his])
            lech_cot = {x["cot"] for x in ss["lech"]}
            for x in ss["lech"]:
                gd.cn.execute("INSERT INTO lech(record_id, cot, gia_tri_lan1, gia_tri_lan2) VALUES (?,?,?,?)",
                              (record_id, x["cot"], x["gia_tri_lan1"], x["gia_tri_lan2"]))  # fmt: skip
                self._ghi(gd, phien.ma, "LECH", record_id=record_id, cot=x["cot"], cu=x["gia_tri_lan1"],
                          moi=x["gia_tri_lan2"])  # fmt: skip
            for c in self.kh.cot[1:]:
                v = b1.hang[record_id].get(c.ten, "")
                if c.ten in lech_cot or c.ten in cot_his or v == "":
                    continue
                gd.cn.execute("INSERT INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                              (record_id, CHOT, c.ten, v))  # fmt: skip
                self._ghi(gd, phien.ma, "CHOT_KHOP", record_id=record_id, lan=CHOT, cot=c.ten, moi=v)
            so_o, so_lech = ss["so_o"], len(ss["lech"])
            for form, nl in self.kh.nhom_lap.items():
                # lần lặp hai lượt ghép theo NGÀY (không theo thứ tự nhập); vắng một bên ⇒ mọi ô của nó lệch
                d1 = [g for _, g in self._xep(form, self._lan_lap(gd.cn, record_id, "lan1", form))]
                d2 = [g for _, g in self._xep(form, self._lan_lap(gd.cn, record_id, "lan2", form))]
                n_o, lech_l, chot_l, ghep = NLL.so_sanh_lap(nl, d1, d2)
                so_o += n_o
                so_lech += len(lech_l)
                for j, ten, v1, v2, _i1, _i2 in lech_l:
                    o = NLL.o_lap(ten, j)
                    gd.cn.execute("INSERT INTO lech(record_id, cot, gia_tri_lan1, gia_tri_lan2) VALUES (?,?,?,?)",
                                  (record_id, o, v1, v2))  # fmt: skip
                    self._ghi(gd, phien.ma, "LECH", record_id=record_id, cot=o, cu=v1, moi=v2)
                for j, inst in enumerate(chot_l, start=1):
                    for c in nl.cot:
                        v = self._gia_tri_luu(c, j, inst.get(c.ten, ""))
                        if v == "":
                            continue
                        o = NLL.o_lap(c.ten, j)
                        gd.cn.execute("INSERT INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                                      (record_id, CHOT, o, v))  # fmt: skip
                        self._ghi(gd, phien.ma, "CHOT_KHOP", record_id=record_id, lan=CHOT, cot=o, moi=v)
                self._ghi(gd, phien.ma, "DOI_CHIEU_LAP", record_id=record_id, cot=form, moi=str(len(ghep)),
                          ly_do=f"{len(d1)} lần lặp lượt 1 · {len(d2)} lần lặp lượt 2 · ghép theo ngày")  # fmt: skip
            gd.cn.execute("INSERT INTO doi_chieu(record_id, so_o, so_lech, luc, nguoi) VALUES (?,?,?,?,?)",
                          (record_id, so_o, so_lech, bay_gio(), phien.ma))  # fmt: skip
            self._ghi(gd, phien.ma, "DOI_CHIEU", record_id=record_id, moi=f"{so_lech}/{so_o} ô lệch")
            return self.trang_thai_doi_chieu(record_id, cn=gd.cn)

    def trang_thai_doi_chieu(self, record_id: str, *, cn=None) -> dict:
        with (contextlib.nullcontext(cn) if cn is not None else self._doc()) as c:
            d = c.execute("SELECT * FROM doi_chieu WHERE record_id = ?", (record_id,)).fetchone()
            lech = [dict(r) for r in c.execute("SELECT * FROM lech WHERE record_id = ? ORDER BY cot", (record_id,))]
        return {"da_doi_chieu": d is not None, "so_o": d["so_o"] if d else 0, "lech": lech,
                "con_lech": sum(1 for x in lech if not x["giai_quyet"])}  # fmt: skip

    def giai_quyet_lech(self, phien: Phien, record_id: str, cot: str, gia_tri: str, ly_do: str,
                        tham_chieu: str) -> None:
        """Ô lệch ⇒ giá trị ĐÚNG theo PHIẾU GỐC (lượt 1, lượt 2 hoặc giá trị khác), bắt buộc lý do + tham chiếu."""
        ly_do = _ly_do_hop_le(ly_do, "lý do giải quyết ô lệch")
        tham_chieu = _ly_do_hop_le(tham_chieu, "tham chiếu phiếu gốc (vd «phiếu giấy BN-012, trang 2»)")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            if self._phieu(gd.cn, record_id)["khoa"]:
                raise TuChoi("phiếu đã khoá")
            r = gd.cn.execute("SELECT * FROM lech WHERE record_id = ? AND cot = ?", (record_id, cot)).fetchone()
            if r is None:
                raise TuChoi(f"không có ô lệch {cot} ở phiếu {record_id}")
            if r["giai_quyet"]:
                raise TuChoi("ô lệch này đã giải quyết — sửa tiếp bằng «sửa bản chốt» (kèm lý do)")
            c, k = self.kh.cot_cua_o(cot)
            if c is None:
                raise TuChoi(f"«{cot}» không phải cột được lưu")
            v = self._gia_tri_luu(c, k, self._chuan_hoa_quan_ly(c, gia_tri))
            if v != "":
                gd.cn.execute("INSERT OR REPLACE INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                              (record_id, CHOT, cot, v))  # fmt: skip
            else:
                gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?", (record_id, CHOT, cot))
            gd.cn.execute("UPDATE lech SET giai_quyet = 1 WHERE record_id = ? AND cot = ?", (record_id, cot))
            self._ghi(gd, phien.ma, "GIAI_QUYET_LECH", record_id=record_id, lan=CHOT, cot=cot, moi=v, ly_do=ly_do,
                      tham_chieu=tham_chieu)  # fmt: skip

    def _chuan_hoa_quan_ly(self, c, gia_tri: str) -> str:
        v, muc, tb = chuan_hoa_nhap(c, gia_tri)
        if muc == NLE.LOI:
            raise TuChoi(f"{c.ten}: {tb}")
        pii = quet_pii_gia_tri(self.kh, c.ten, v, ma_thieu=c.ma_thieu)
        if pii:
            raise TuChoi(f"{c.ten}: giá trị giống định danh ({', '.join(pii)})")
        return v

    def _da_chot(self, cn, record_id: str) -> bool:
        d = cn.execute("SELECT 1 FROM doi_chieu WHERE record_id = ?", (record_id,)).fetchone()
        mo = cn.execute("SELECT 1 FROM lech WHERE record_id = ? AND giai_quyet = 0", (record_id,)).fetchone()
        return bool(d) and not mo

    def gia_tri_chot(self, phien: Phien, record_id: str) -> dict[str, str]:
        """Hàng bản chốt (ĐỦ cột) — chỉ người quản lý dữ liệu xem."""
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
            return self._dong_chot(cn, record_id)

    def gia_tri_chot_lap(self, phien: Phien, record_id: str) -> dict[str, list[tuple[int, dict[str, str]]]]:
        """{form lặp: [(vị trí j, ô đã chốt)]} theo thứ tự chuẩn — chỉ người quản lý dữ liệu xem."""
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
            return {f: self._xep(f, self._lan_lap(cn, record_id, CHOT, f)) for f in self.kh.nhom_lap}

    def sua_chot(self, phien: Phien, record_id: str, cot: str, gia_tri: str, ly_do: str, tham_chieu: str = "") -> None:
        """Sửa giá trị bản chốt (vd trả lời truy vấn theo phiếu gốc) — bắt buộc lý do; phiếu chưa khoá."""
        ly_do = _ly_do_hop_le(ly_do, "lý do sửa")
        if tham_chieu:
            tham_chieu = _ly_do_hop_le(tham_chieu, "tham chiếu")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            if self._phieu(gd.cn, record_id)["khoa"]:
                raise TuChoi("phiếu đã KHOÁ — mở khoá (kèm lý do) trước khi sửa")
            if not self._da_chot(gd.cn, record_id):
                raise TuChoi("phiếu chưa đối chiếu xong nhập kép — chưa có bản chốt")
            c, k = self.kh.cot_cua_o(cot)
            if c is None or cot == self.kh.cid.ten:
                raise TuChoi(f"«{cot}» không phải cột nhập liệu được lưu" +
                             (" (trường định danh)" if cot in self.kh.dinh_danh else ""))  # fmt: skip
            if cot in {x.ten for x in self._cot_his(gd.cn)}:
                raise TuChoi(f"«{cot}» thuộc LỚP HIS — chỉ đổi bằng «nhap-his» (nạp lại tệp HIS, kèm lý do)")
            v = self._gia_tri_luu(c, k, self._chuan_hoa_quan_ly(c, gia_tri))
            cu = self._gia_tri(gd.cn, record_id, CHOT).get(cot, "")
            if v == cu:
                return
            if v == "":
                gd.cn.execute("DELETE FROM gia_tri WHERE record_id = ? AND lan = ? AND cot = ?", (record_id, CHOT, cot))
            else:
                gd.cn.execute("INSERT OR REPLACE INTO gia_tri(record_id, lan, cot, gia_tri) VALUES (?,?,?,?)",
                              (record_id, CHOT, cot, v))  # fmt: skip
            self._ghi(gd, phien.ma, "SUA_CHOT", record_id=record_id, lan=CHOT, cot=cot, cu=cu, moi=v, ly_do=ly_do,
                      tham_chieu=tham_chieu)  # fmt: skip

    # ── truy vấn ──
    def quet_truy_van(self, phien: Phien, record_id: str | None = None) -> dict:
        """Sinh truy vấn TỰ ĐỘNG trên bản chốt bằng ĐÚNG `NLE.kiem_gia_tri` (khoảng, danh mục, bắt buộc, logic nhánh,
        @MAXCHECKED, luật DQ). Phần máy không đánh giá được ⇒ truy vấn «kiểm tay» (không bao giờ coi là đạt). Truy vấn
        tự động đang mở mà điều kiện không còn ⇒ đóng kèm lý do; truy vấn đã đóng với cùng giá trị không mở lại."""
        tao = dong = 0
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            rids = [record_id] if record_id else [r["record_id"] for r in gd.cn.execute(
                "SELECT record_id FROM phieu WHERE nham = 0 AND khoa = 0 ORDER BY record_id")]
            for rid in rids:
                p = self._phieu(gd.cn, rid)
                if p["khoa"] or p["nham"] or not self._da_chot(gd.cn, rid):
                    continue  # phiếu đã khoá/nhầm mã: không sinh truy vấn mới (mở khoá kèm lý do trước)
                dong_h = self._dong_chot(gd.cn, rid)
                chot_o = self._gia_tri(gd.cn, rid, CHOT)
                moi: dict[tuple[str, str], tuple[str, str]] = {}
                for p in [*self._kiem_dong(rid, dong_h), *self._phat_hien_lap(gd.cn, rid, CHOT, dong_h)]:
                    gt = chot_o.get(p.cot, "") if NLL.tach_o_lap(p.cot) else dong_h.get(p.cot, "")
                    if p.muc in (NLE.TRUY_VAN, NLE.LOI):  # LOI chỉ có ở cấu trúc lần lặp (xoay sẽ chặn)
                        moi[(p.ma, p.cot)] = (p.chi_tiet, gt)
                    elif p.muc == NLE.CANH_BAO and p.ma in NLE.CHUA_DU_KIEM:
                        moi[(f"kiem_tay:{p.ma}", p.cot)] = (
                            f"máy không đánh giá được ({p.chi_tiet}) — đối chiếu tay theo phiếu gốc rồi đóng kèm lý do",
                            "")
                cu = [dict(r) for r in gd.cn.execute(
                    "SELECT * FROM truy_van WHERE record_id = ? AND nguon = 'tu_dong'", (rid,))]
                for q in cu:
                    k = (q["ma"], q["cot"])
                    if q["trang_thai"] != "dong" and k not in moi:
                        gd.cn.execute("UPDATE truy_van SET trang_thai = 'dong', dong_ly_do = ? WHERE id = ?",
                                      ("điều kiện không còn sau khi sửa giá trị", q["id"]))  # fmt: skip
                        self._ghi(gd, phien.ma, "DONG_TRUY_VAN", record_id=rid, cot=q["cot"], moi="dong",
                                  ly_do="điều kiện không còn sau khi sửa giá trị", tham_chieu=f"truy_van#{q['id']}")
                        dong += 1
                for k, (nd, gt) in moi.items():
                    da = [q for q in cu if (q["ma"], q["cot"]) == k]
                    if any(q["trang_thai"] != "dong" for q in da):
                        continue
                    if any(q["gia_tri"] == gt for q in da):
                        continue  # đã đóng với cùng giá trị (đã xác nhận đúng theo phiếu gốc) — không mở lại
                    self._tao_tv(gd, phien, rid, k[1], "tu_dong", k[0], nd, gt)
                    tao += 1
        return {"tao": tao, "dong": dong}

    def _tao_tv(self, gd, phien: Phien, rid: str, cot: str, nguon: str, ma: str, noi_dung: str, gt: str) -> int:
        cur = gd.cn.execute(
            "INSERT INTO truy_van(record_id, cot, nguon, ma, noi_dung, gia_tri, trang_thai, tao_luc, tao_boi) "
            "VALUES (?,?,?,?,?,?,'mo',?,?)", (rid, cot, nguon, ma, noi_dung, gt, bay_gio(), phien.ma))
        qid = int(cur.lastrowid)
        self._ghi(gd, phien.ma, "TAO_TRUY_VAN", record_id=rid, cot=cot, moi="mo", ly_do=noi_dung,
                  tham_chieu=f"truy_van#{qid}")  # fmt: skip
        return qid

    def tao_truy_van(self, phien: Phien, record_id: str, cot: str, noi_dung: str) -> int:
        """Truy vấn TAY của người quản lý dữ liệu."""
        noi_dung = _ly_do_hop_le(noi_dung, "nội dung truy vấn")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            self._phieu(gd.cn, record_id)
            if cot and self.kh.cot_cua_o(cot)[0] is None:
                raise TuChoi(f"«{cot}» không phải cột được lưu")
            gt = {**self._gia_tri(gd.cn, record_id, CHOT), **self._gia_tri(gd.cn, record_id, HIS)}.get(cot, "")
            return self._tao_tv(gd, phien, record_id, cot, "tay", "tay", noi_dung, gt)

    def tra_loi_truy_van(self, phien: Phien, qid: int, noi_dung: str) -> None:
        noi_dung = _ly_do_hop_le(noi_dung, "nội dung trả lời")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien)
            q = gd.cn.execute("SELECT * FROM truy_van WHERE id = ?", (int(qid),)).fetchone()
            if q is None or q["trang_thai"] == "dong":
                raise TuChoi("truy vấn không có hoặc đã đóng")
            gd.cn.execute("UPDATE truy_van SET trang_thai = 'da_tra_loi', tra_loi = ? WHERE id = ?", (noi_dung, qid))
            self._ghi(gd, phien.ma, "TRA_LOI_TRUY_VAN", record_id=q["record_id"], cot=q["cot"], moi="da_tra_loi",
                      ly_do=noi_dung, tham_chieu=f"truy_van#{qid}")  # fmt: skip

    def dong_truy_van(self, phien: Phien, qid: int, ly_do: str) -> None:
        ly_do = _ly_do_hop_le(ly_do, "lý do đóng truy vấn")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            q = gd.cn.execute("SELECT * FROM truy_van WHERE id = ?", (int(qid),)).fetchone()
            if q is None or q["trang_thai"] == "dong":
                raise TuChoi("truy vấn không có hoặc đã đóng")
            gd.cn.execute("UPDATE truy_van SET trang_thai = 'dong', dong_ly_do = ? WHERE id = ?", (ly_do, qid))
            self._ghi(gd, phien.ma, "DONG_TRUY_VAN", record_id=q["record_id"], cot=q["cot"], moi="dong", ly_do=ly_do,
                      tham_chieu=f"truy_van#{qid}")  # fmt: skip

    def danh_sach_truy_van(self, record_id: str | None = None, *, chi_mo: bool = False) -> list[dict]:
        sql, ts = "SELECT * FROM truy_van", []
        dk = []
        if record_id:
            dk.append("record_id = ?")
            ts.append(record_id)
        if chi_mo:
            dk.append("trang_thai != 'dong'")
        if dk:
            sql += " WHERE " + " AND ".join(dk)
        with self._doc() as cn:
            return [dict(r) for r in cn.execute(sql + " ORDER BY id", ts)]

    # ── khoá ──
    def khoa_phieu(self, phien: Phien, record_id: str) -> None:
        """KHOÁ: chỉ người quản lý dữ liệu, sau khi đối chiếu nhập kép xong và HẾT truy vấn mở (quét lại ngay trước)."""
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
            p = self._phieu(cn, record_id)
            if p["nham"]:
                raise TuChoi("phiếu đã đánh dấu nhầm mã — không khoá")
            if p["khoa"]:
                raise TuChoi("phiếu đã khoá")
            if not self._da_chot(cn, record_id):
                raise TuChoi("chưa đối chiếu xong nhập kép (còn lượt chưa hoàn tất hoặc ô lệch chưa giải quyết)")
        self.quet_truy_van(phien, record_id)
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            mo = gd.cn.execute("SELECT COUNT(*) n FROM truy_van WHERE record_id = ? AND trang_thai != 'dong'",
                               (record_id,)).fetchone()["n"]  # fmt: skip
            if mo:
                raise TuChoi(f"còn {mo} truy vấn chưa đóng — đối chiếu phiếu gốc, trả lời và đóng trước khi khoá")
            if not self._da_chot(gd.cn, record_id):
                raise TuChoi("chưa đối chiếu xong nhập kép")
            # chốt CỨNG, không đóng truy vấn mà qua được: bản xuất phải đi được bước xoay
            cau_truc = [p for p in self._phat_hien_lap(gd.cn, record_id, CHOT, self._dong_chot(gd.cn, record_id))
                        if p.muc == NLE.LOI]  # fmt: skip
            if cau_truc:
                raise TuChoi("biểu mẫu lặp ở bản chốt chưa hợp lệ (lệnh xoay sẽ chặn): "
                             + "; ".join(f"{p.cot}: {p.chi_tiet}" for p in cau_truc[:5]))  # fmt: skip
            if self._forms_his(gd.cn) and not self._gia_tri(gd.cn, record_id, HIS):
                raise TuChoi("phiếu CHƯA có lớp HIS (kể cả dòng «không ghép được») — nạp bằng «nhap-his» trước "
                             "khi khoá")
            gd.cn.execute("UPDATE phieu SET khoa = 1 WHERE record_id = ?", (record_id,))
            self._ghi(gd, phien.ma, "KHOA", record_id=record_id, moi="1")

    def mo_khoa_phieu(self, phien: Phien, record_id: str, ly_do: str) -> None:
        ly_do = _ly_do_hop_le(ly_do, "lý do mở khoá")
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            if not self._phieu(gd.cn, record_id)["khoa"]:
                raise TuChoi("phiếu chưa khoá")
            gd.cn.execute("UPDATE phieu SET khoa = 0 WHERE record_id = ?", (record_id,))
            self._ghi(gd, phien.ma, "MO_KHOA", record_id=record_id, moi="0", ly_do=ly_do)

    # ── báo cáo (không giá trị) ──
    def bao_cao_lech(self) -> dict:
        """Tỷ lệ lệch nhập kép theo biến — CHỈ số đếm, KHÔNG giá trị (bằng chứng đối chiếu nguồn cho G5)."""
        with self._doc() as cn:
            dc = [dict(r) for r in cn.execute("SELECT d.* FROM doi_chieu d JOIN phieu p USING (record_id) "
                                              "WHERE p.nham = 0")]  # fmt: skip
            lech = [dict(r) for r in cn.execute("SELECT l.* FROM lech l JOIN phieu p USING (record_id) "
                                                "WHERE p.nham = 0")]  # fmt: skip
            so_lan = {}
            for r in cn.execute("SELECT n.cot, n.moi FROM nhat_ky n JOIN phieu p USING (record_id) "
                                "WHERE n.hanh_dong = 'DOI_CHIEU_LAP' AND p.nham = 0"):  # fmt: skip
                so_lan[r["cot"]] = so_lan.get(r["cot"], 0) + int(r["moi"])
        so_o = sum(x["so_o"] for x in dc)
        theo: dict[str, dict] = {}
        n_phieu = len(dc)
        for c in self.kh.cot[1:]:
            k = sum(1 for x in lech if x["cot"] == c.ten)
            theo[c.ten] = {"so_o": n_phieu, "so_lech": k}
        for f, nl in self.kh.nhom_lap.items():  # biến lặp: mẫu số = số lần lặp đã ghép (cả hai lượt)
            for c in nl.cot:
                k = sum(1 for x in lech if (NLL.tach_o_lap(x["cot"]) or ("",))[0] == c.ten)
                theo[c.ten] = {"so_o": so_lan.get(f, 0), "so_lech": k}
        da_gq = sum(1 for x in lech if x["giai_quyet"])
        return {
            "so_phieu_doi_chieu": n_phieu, "so_o_so_sanh": so_o, "so_o_lech": len(lech),
            "ty_le_lech": round(len(lech) / so_o, 6) if so_o else None, "so_o_lech_da_giai_quyet": da_gq,
            "lech_theo_bien": {k: v for k, v in theo.items() if v["so_lech"]},
            "trang_thai": ("KHONG_CO_DU_LIEU" if not so_o else ("CON_LECH_CHUA_GIAI_QUYET" if da_gq < len(lech)
                                                                 else "DA_GIAI_QUYET_HET")),
        }  # fmt: skip

    def trang_thai(self) -> dict:
        ds = self.danh_sach_phieu()
        tv = self.danh_sach_truy_van()
        with self._doc() as cn:
            n_nk = cn.execute("SELECT COUNT(*) n FROM nhat_ky").fetchone()["n"]
            n_rut = len(self._ma_da_rut(cn))
        that = [p for p in ds if not p["nham"]]
        return {
            "so_phieu": len(that), "so_phieu_nham_ma": len(ds) - len(that), "so_phieu_rut": n_rut,
            "lan1_xong": sum(p["lan1_xong"] for p in that), "lan2_xong": sum(p["lan2_xong"] for p in that),
            "da_doi_chieu": sum(p["da_doi_chieu"] for p in that), "lech_mo": sum(p["lech_mo"] for p in that),
            "truy_van_mo": sum(1 for q in tv if q["trang_thai"] != "dong"), "truy_van_tong": len(tv),
            "khoa": sum(p["khoa"] for p in that), "nhat_ky": n_nk,
            "nguoi_theo_vai": {v: sum(1 for n in self.danh_sach_nguoi() if n["vai"] == v) for v in VAI},
            "bieu_mau_lap": list(self.kh.nhom_lap), "lop_his": self.trang_thai_his(),
        }  # fmt: skip

    def trang_thai_his(self) -> dict:
        """Lớp HIS: biểu mẫu đã khai, số phiếu đã có lớp HIS, bảng nối chưa ghi huỷ (hạn 30 ngày) — không giá trị."""
        with self._doc() as cn:
            forms = self._forms_his(cn)
            co = {r["record_id"] for r in cn.execute("SELECT DISTINCT record_id FROM gia_tri WHERE lan = ?", (HIS,))}
            that = [r["record_id"] for r in cn.execute("SELECT record_id FROM phieu WHERE nham = 0")]
            nk = [dict(r) for r in cn.execute("SELECT hanh_dong, moi, ly_do, luc FROM nhat_ky WHERE hanh_dong IN "
                                              "('NAP_HIS_LO', 'BANG_NOI_DUNG', 'HUY_BANG_NOI') ORDER BY stt")]
        dung: dict[str, str] = {}
        huy: set[str] = set()
        for r in nk:
            if r["hanh_dong"] == "BANG_NOI_DUNG":
                dung.setdefault(r["moi"], r["luc"][:10])
            elif r["hanh_dong"] == "HUY_BANG_NOI":
                huy.add(r["moi"])
        hom_nay = date.today()
        chua_huy = []
        for sha, ngay in dung.items():
            if sha in huy:
                continue
            han = date.fromordinal(date.fromisoformat(ngay).toordinal() + HAN_HUY_BANG_NOI_NGAY)
            chua_huy.append({"sha256": sha[:16], "dung_lan_dau": ngay, "han_huy": han.isoformat(),
                             "qua_han": hom_nay > han})  # fmt: skip
        return {"forms": forms, "so_lo_nap": sum(r["hanh_dong"] == "NAP_HIS_LO" for r in nk),
                "so_phieu_co_his": sum(1 for r in that if r in co), "so_phieu_chua_co_his": sum(1 for r in that
                                                                                               if r not in co),
                "bang_noi_chua_huy": chua_huy, "bang_noi_da_huy": len(huy)}  # fmt: skip

    # ── kiểm nhật ký ──
    def kiem_nhat_ky(self, *, thu_muc_bang_chung: Path | None = None) -> dict:
        return kiem_kho_tep(self.duong_dan, self.tep_neo, thu_muc_bang_chung=thu_muc_bang_chung
                            if thu_muc_bang_chung is not None else SP.thu_muc_de_tai(self.kh.study) / "nhap_lieu")

    def dau_chuoi(self) -> dict:
        with self._doc() as cn:
            r = cn.execute("SELECT stt, hash FROM nhat_ky ORDER BY stt DESC LIMIT 1").fetchone()
        return {"stt": r["stt"], "hash": r["hash"]} if r else {"stt": 0, "hash": HASH_GOC}

    # ── xuất ──
    def xuat(self, phien: Phien, ra: Path, *, ban_nhap: bool = False, tiep_nhan: bool = False,
             exports_root: Path | None = None) -> dict:
        """CSV khuôn xuất REDCap từ BẢN CHỐT: thứ tự cột theo từ điển, checkbox `<trường>___<mã>`, mã thiếu, UTF-8.
        Chỉ khi MỌI phiếu (trừ phiếu nhầm mã) đã khoá — hoặc `ban_nhap` (gắn nhãn NHÁP, chỉ phiếu đã chốt, không qua
        cổng tiếp nhận). Tự kiểm bằng đúng đường đọc của bộ làm sạch và pandas; ghi tóm tắt bằng chứng KHÔNG giá trị
        ở exports/<mã>/nhap_lieu/."""
        ra = Path(ra).expanduser()
        kiem_vi_tri_du_lieu(ra, nhan="thư mục xuất")
        if ban_nhap and tiep_nhan:
            raise TuChoi("bản NHÁP không được đưa qua cổng tiếp nhận")
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
            ds = [dict(r) for r in cn.execute("SELECT * FROM phieu WHERE nham = 0 ORDER BY record_id")]
            if not ds:
                raise TuChoi("kho chưa có phiếu nào")
            chua_khoa = [p["record_id"] for p in ds if not p["khoa"]]
            if chua_khoa and not ban_nhap:
                raise TuChoi(f"còn {len(chua_khoa)} phiếu CHƯA KHOÁ ({', '.join(chua_khoa[:10])}"
                             f"{' …' if len(chua_khoa) > 10 else ''}) — khoá hết, hoặc xuất bản nháp --ban-nhap")
            hang = {}
            lap: dict[str, dict[str, list[dict]]] = {f: {} for f in self.kh.nhom_lap}
            for p in ds:
                if self._da_chot(cn, p["record_id"]):
                    hang[p["record_id"]] = self._dong_chot(cn, p["record_id"])
                    for f in self.kh.nhom_lap:
                        lap[f][p["record_id"]] = list(self._lan_lap(cn, p["record_id"], CHOT, f).values())
        if not hang:
            raise TuChoi("chưa có phiếu nào đối chiếu xong để xuất")
        bang = self._bang(hang)
        ra.mkdir(parents=True, exist_ok=True)
        luc = datetime.now().strftime("%Y%m%d-%H%M%S")
        ten = f"{self.kh.study}_nhap_lieu_cuc_bo_{luc}{'_BAN_NHAP' if ban_nhap else ''}.csv"
        csv_p = ra / ten
        dai = None
        if self.kh.nhom_lap:
            dai = self._xuat_dai(csv_p, hang, lap)
            da_kiem = dai["da_kiem"]
            canh_bao = dai["canh_bao"]
        else:
            NLE.ghi_csv(bang, csv_p)
            loi_kiem, da_kiem = NLE.tu_kiem_csv(bang, csv_p)
            if loi_kiem:
                NLE._xoa(csv_p)
                raise TuChoi("tự kiểm CSV thất bại — đã xoá CSV: " + "; ".join(loi_kiem))
            canh_bao = [f"{c}: giá trị pandas mặc định đọc thành THIẾU"
                        for _, c in NLE.o_bi_pandas_coi_la_thieu(bang)]  # fmt: skip
        kt = self.kiem_nhat_ky()
        if not kt["dat"]:
            NLE._xoa(csv_p)
            raise TuChoi("nhật ký kiểm toán KHÔNG đạt — không xuất: " + "; ".join(kt["loi"][:5]))
        sha = _sha256_tep(csv_p)
        with self._gd() as gd:
            self._kiem_phien(gd.cn, phien, QLDL)
            self._ghi(gd, phien.ma, "XUAT", moi=sha, ly_do=f"{len(hang)} phiếu" + (" — BẢN NHÁP" if ban_nhap else ""),
                      tham_chieu=ten)  # fmt: skip
        tom = self._tom_tat_bang_chung(hang, csv_p, sha, da_kiem, ban_nhap, canh_bao, len(chua_khoa), dai=dai)
        bang_chung = self._ghi_bang_chung(tom, luc, ban_nhap)
        kq = {"csv": csv_p, "csv_sha256": sha, "so_phieu": len(hang), "bang_chung": bang_chung,
              "tu_kiem_doc_bang": da_kiem, "canh_bao": canh_bao, "ban_nhap": ban_nhap, "tiep_nhan": None,
              "dang": "dai" if dai else "phang", "csv_rong": None}  # fmt: skip
        if tiep_nhan and dai:
            # cổng tiếp nhận nhận bảng PHẲNG: bảng rộng do CHÍNH bien_phai_sinh xoay sinh ra (đã so từng ô)
            rong_p = csv_p.with_name(csv_p.stem + "_RONG.csv")
            dai["rong"].to_csv(rong_p, index=False, encoding="utf-8")
            kq["csv_rong"] = rong_p
            kq["tiep_nhan"] = NLL.tiep_nhan_rong(self.kh.study, rong_p, self.kh.td_p, self.kh.dm_xoay,
                                                 exports_root=exports_root)  # fmt: skip
        elif tiep_nhan:
            kq["tiep_nhan"] = tiep_nhan_csv(self.kh.study, csv_p, self.kh.td_p, exports_root=exports_root)
        return kq

    def _xuat_dai(self, csv_p: Path, hang: dict, lap: dict) -> dict:
        """CSV REDCap DẠNG DÀI (dòng gốc + mỗi lần lặp một dòng) + tự kiểm: csv, bộ làm sạch, pandas, CHÍNH lệnh xoay
        của bien_phai_sinh (0 vi phạm) và so từng ô bảng rộng với bảng dựng độc lập. Lỗi ⇒ xoá CSV, từ chối."""
        cid = self.kh.cid.ten
        thu_tu = [c.ten for c in self.kh.cot_tat_ca[1:] if c.ten not in self.kh.dinh_danh]
        tieu_de, dong = NLL.bang_dai(cid, thu_tu, self.kh.nhom_lap, hang, lap)
        NLL.ghi_csv_dai(csv_p, tieu_de, dong)
        mong = NLL.rong_mong(cid, [c.ten for c in self.kh.cot[1:]], self.kh.nhom_lap, hang, lap)
        loi, da_kiem, rong = NLL.tu_kiem_dai(csv_p, tieu_de, dong, self.kh.dm_xoay, mong)
        if loi or rong is None:
            NLE._xoa(csv_p)
            raise TuChoi("tự kiểm CSV dạng dài thất bại — đã xoá CSV: " + "; ".join(loi or ["không xoay được"]))
        gia = NLE.Bang([], {f"{r[0]}#{i}": dict(zip(tieu_de, r)) for i, r in enumerate(dong)}, {}, {}, [], {}, {}, [])
        canh_bao = [f"{c}: giá trị pandas mặc định đọc thành THIẾU" for _, c in NLE.o_bi_pandas_coi_la_thieu(gia)]
        return {"tieu_de": tieu_de, "so_dong": len(dong), "da_kiem": da_kiem, "canh_bao": canh_bao, "rong": rong,
                "so_cot_rong": int(rong.shape[1]),
                "so_lan_lap": {f: sum(len(v) for v in lap[f].values()) for f in self.kh.nhom_lap}}  # fmt: skip

    def _tom_tat_bang_chung(self, hang: dict, csv_p: Path, sha: str, da_kiem: list[str], ban_nhap: bool,
                            canh_bao: list[str], so_chua_khoa: int, *, dai: dict | None = None) -> dict:
        tt = self.trang_thai()
        tv = self.danh_sach_truy_van()
        meta = self.meta()
        return {
            "kind": "nhap_lieu_cuc_bo_bang_chung", "phien_ban": 1, "study": self.kh.study,
            "luc": bay_gio(), "cong_cu": "tools/nhap_lieu_cuc_bo.py",
            "phuong_phap": ("nhập lại phiếu giấy bằng hệ nhập liệu cục bộ theo từ điển G5; nhập kép độc lập bởi hai "
                            "người khác nhau; đối chiếu từng ô; ô lệch giải quyết theo phiếu gốc có lý do và tham "
                            "chiếu; truy vấn tự động + tay; khoá phiếu trước khi xuất"),
            "ban_nhap": ban_nhap, "nhan": "BẢN NHÁP — KHÔNG dùng cho phân tích/khoá dữ liệu" if ban_nhap else "",
            "ma_kho": meta.get("ma_kho"), "dau_van_tay_kho": meta.get("dau_van_tay"),
            "dac_ta_sha256": self.kh.dac_ta_sha256, "tu_dien": self.kh.td_p.name,
            "tu_dien_sha256": _sha256_tep(self.kh.td_p),
            "luat_dq_sha256": _sha256_tep(self.kh.luat_p) if self.kh.luat_p else None,
            "so_phieu": tt["so_phieu"], "so_phieu_xuat": len(hang), "so_phieu_khoa": tt["khoa"],
            "so_phieu_chua_khoa": so_chua_khoa, "so_phieu_nham_ma": tt["so_phieu_nham_ma"],
            "so_phieu_rut": tt["so_phieu_rut"],
            "nguoi_nhap_theo_vai": tt["nguoi_theo_vai"],
            "nhap_kep": self.bao_cao_lech(),
            "truy_van": {
                "tong": len(tv), "tu_dong": sum(q["nguon"] == "tu_dong" for q in tv),
                "tay": sum(q["nguon"] == "tay" for q in tv), "mo": sum(q["trang_thai"] == "mo" for q in tv),
                "da_tra_loi": sum(q["trang_thai"] == "da_tra_loi" for q in tv),
                "dong": sum(q["trang_thai"] == "dong" for q in tv),
            },
            "nhat_ky": {"so_ban_ghi": tt["nhat_ky"], "dau_chuoi": self.dau_chuoi(), "kiem_chuoi": "KHOP"},
            "csv": {"ten": csv_p.name, "sha256": sha, "so_cot": len(dai["tieu_de"]) if dai else len(self.kh.cot),
                    "so_hang": dai["so_dong"] if dai else len(hang), "tu_kiem_doc_bang": da_kiem, "tu_kiem": "KHOP",
                    "dang": "dai_redcap_bieu_mau_lap" if dai else "phang"},
            "bieu_mau_lap": None if not dai else {
                "khai_bao": NLL.dac_ta_nhom_lap(self.kh.nhom_lap), "so_lan_lap_xuat": dai["so_lan_lap"],
                "xoay_bien_phai_sinh": "0 vi phạm · bảng rộng khớp từng ô", "so_cot_rong": dai["so_cot_rong"]},
            "lop_his": tt["lop_his"] if tt["lop_his"]["forms"] else None,
            "truong_khong_luu_dinh_danh": sorted(self.kh.dinh_danh),
            "canh_bao": canh_bao,
            "ghi_chu": "Tóm tắt KHÔNG chứa giá trị dữ liệu, mã phiếu hay mã người nhập — bằng chứng nguồn cho G5.",
            "quy_trach": QUY_TRACH, "disclaimer": CAN_KIEM,
        }  # fmt: skip

    def _ghi_bang_chung(self, tom: dict, luc: str, ban_nhap: bool) -> Path:
        d = SP.thu_muc_de_tai(self.kh.study) / "nhap_lieu"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{TIEN_TO_BANG_CHUNG}{luc}{'_BAN_NHAP' if ban_nhap else ''}.json"
        ghi_an_toan(p, json.dumps(tom, ensure_ascii=False, indent=1) + "\n")
        return p

    def ghi_bao_cao_lech(self) -> Path:
        tom = {"kind": "nhap_kep_tom_tat", "study": self.kh.study, "luc": bay_gio(),
               "phuong_phap": "nhập kép độc lập — so từng ô theo mã nghiên cứu (tools/nhap_lieu_cuc_bo.py)",
               "dac_ta_sha256": self.kh.dac_ta_sha256, "tu_dien_sha256": _sha256_tep(self.kh.td_p),
               **self.bao_cao_lech(),
               "ghi_chu": ("Tóm tắt KHÔNG chứa giá trị dữ liệu — bằng chứng đối chiếu nguồn "
                           "(G5 source_data_verification)."),
               "disclaimer": CAN_KIEM}  # fmt: skip
        d = SP.thu_muc_de_tai(self.kh.study) / "nhap_lieu"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"NHAP_KEP_tom_tat_cuc_bo_{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        ghi_an_toan(p, json.dumps(tom, ensure_ascii=False, indent=1) + "\n")
        return p

    # ── sao lưu ──
    def sao_luu(self, phien: Phien, ra: Path) -> dict:
        """Sao lưu bằng API backup của SQLite (nhất quán kể cả khi đang mở) + tệp neo; kiểm chuỗi trên BẢN SAO."""
        ra = Path(ra).expanduser()
        kiem_vi_tri_du_lieu(ra, nhan="thư mục sao lưu")
        with self._doc() as cn:
            self._kiem_phien(cn, phien, QLDL)
        ra.mkdir(parents=True, exist_ok=True)
        luc = datetime.now().strftime("%Y%m%d-%H%M%S")
        dich = ra / f"kho_{self.kh.study}_{luc}.sqlite3"
        neo_dich = ra / f"neo_{self.kh.study}_{luc}.jsonl"
        with self._khoa:
            nguon = sqlite3.connect(self.duong_dan)
            dst = sqlite3.connect(dich)
            try:
                nguon.backup(dst)
            finally:
                dst.close()
                nguon.close()
            neo_dich.write_text(self.tep_neo.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        if os.name != "nt":
            os.chmod(dich, 0o600)
        kt = kiem_kho_tep(dich, neo_dich, thu_muc_bang_chung=None)
        with self._gd() as gd:
            self._ghi(gd, phien.ma, "SAO_LUU", moi=_sha256_tep(dich), tham_chieu=dich.name,
                      ly_do="bản sao kiểm chuỗi " + ("KHỚP" if kt["dat"] else "KHÔNG KHỚP"))  # fmt: skip
        return {"tep": dich, "neo": neo_dich, "kiem": kt}


def _doc_csv_nhap(p: Path) -> tuple[list[str], list[dict[str, str]]]:
    """CSV đầu vào (tệp HIS, bảng nối): UTF-8 (có/không BOM), dấu phân cách «,» «;» hoặc tab. Tên cột bỏ khoảng trắng
    hai đầu; giá trị giữ nguyên để bộ chuẩn hoá của biểu mẫu xử lý."""
    try:
        txt = p.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise TuChoi(f"{p.name}: không đọc được dạng UTF-8 — lưu lại CSV UTF-8") from e
    try:
        dialect = csv.Sniffer().sniff(txt[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    r = csv.reader(txt.splitlines(keepends=True), dialect)
    dong = list(r)
    if not dong:
        raise TuChoi(f"{p.name}: tệp rỗng")
    tieu_de = [t.strip() for t in dong[0]]
    hang = []
    for x in dong[1:]:
        if not any(v.strip() for v in x):
            continue
        if len(x) != len(tieu_de):
            raise TuChoi(f"{p.name}: có dòng số cột khác dòng tiêu đề")
        hang.append(dict(zip(tieu_de, x)))
    return tieu_de, hang


def ghi_an_toan(p: Path, noi_dung: str) -> None:
    """Ghi đè an toàn: tệp .tam rồi os.replace (không bao giờ để lại tệp ghi dở)."""
    tam = p.with_name(p.name + ".tam")
    tam.write_text(noi_dung, encoding="utf-8", newline="\n")
    os.replace(tam, p)


def tiep_nhan_csv(study: str, csv_p: Path, td_p: Path, *, exports_root: Path | None = None) -> dict:
    """Gọi THẲNG cổng tiếp nhận chuẩn (`import_real_dataset.import_dataset`) với ĐÚNG miễn trừ mà lệnh của nó áp khi
    có --dictionary (cột khai kiểu ngày, cột phân loại có mã)."""
    return RDI.import_dataset(
        study, csv_p, exports_root=exports_root if exports_root is not None else SP.EXPORTS,
        exempt_date_columns=RDI.cot_ngay_tu_dien(td_p), exempt_header_columns=RDI.cot_phan_loai_tu_dien(td_p),
    )  # fmt: skip


# ───────────────────────────── kiểm nhật ký (đọc độc lập) ─────────────────────────────


def _moc_bang_chung(thu_muc: Path | None, ma_kho: str | None) -> list[dict]:
    """Đầu chuỗi nhật ký ghi trong tóm tắt bằng chứng đã xuất và mốc sau khi rút của CÙNG kho: [{tep, stt, hash}]."""
    ra = []
    if thu_muc is None or not Path(thu_muc).is_dir():
        return ra
    for p in sorted(x for tt in (TIEN_TO_BANG_CHUNG, TIEN_TO_MOC_RUT) for x in Path(thu_muc).glob(f"{tt}*.json")):
        try:
            tom = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        dc = (tom.get("nhat_ky") or {}).get("dau_chuoi") or {}
        if tom.get("ma_kho") == ma_kho and dc:
            ra.append({"tep": p.name, "stt": int(dc.get("stt", 0)), "hash": dc.get("hash")})
    return ra


def _moc_truoc_khi_rut(ds: list[dict]) -> set[tuple[int, str]]:
    """Mốc chuỗi CŨ mà bản ghi RUT_PHIEU khai lúc rút. Chỉ nhận mốc nằm giữa bản ghi đầu tiên của phiếu và bản ghi rút:
    ngoài khoảng đó chuỗi không đổi vì việc rút, nên một mốc lệch là lệch thật."""
    ra: set[tuple[int, str]] = set()
    dau: dict[str, int] = {}
    for r in ds:
        dau.setdefault(r["record_id"], r["stt"])
        if r["hanh_dong"] == "RUT_PHIEU":
            try:
                ra |= {(int(a), str(b)) for a, b in json.loads(r["cu"] or "[]")
                       if dau[r["record_id"]] <= int(a) < r["stt"]}  # fmt: skip
            except (TypeError, ValueError):
                continue
    return ra


def kiem_kho_tep(duong_dan: Path, tep_neo: Path | None, *, thu_muc_bang_chung: Path | None) -> dict:
    """Tính lại CẢ chuỗi băm; đối chiếu neo (tệp neo + tóm tắt bằng chứng đã xuất); PHÁT LẠI nhật ký để dựng bảng giá
    trị/khoá/nhầm mã/lượt/truy vấn và so với kho. Bất kỳ lệch nào ⇒ ĐỎ (dat=False). Mở kho CHỈ ĐỌC."""
    loi: list[str] = []
    ds: list[dict] = []
    dau = None
    uri = Path(duong_dan).resolve().as_uri() + "?mode=ro"
    try:
        cn = sqlite3.connect(uri, uri=True)
        cn.execute("SELECT 1 FROM nhat_ky LIMIT 1")
    except sqlite3.Error as e:
        return {"dat": False, "loi": [f"không mở/đọc được kho: {e}"], "so_ban_ghi": 0, "dau_chuoi": None,
                "phieu_rut": []}  # fmt: skip
    cn.row_factory = sqlite3.Row
    try:
        trig = {r["name"] for r in cn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
        for t in _TRIGGER_BAT_BUOC:
            if t not in trig:
                loi.append(f"trigger chặn sửa/xoá nhật ký «{t}» đã bị gỡ")
        ds = [dict(r) for r in cn.execute("SELECT * FROM nhat_ky ORDER BY stt")]
        truoc = HASH_GOC
        theo_stt: dict[int, str] = {}
        for i, r in enumerate(ds, start=1):
            if r["stt"] != i:
                loi.append(f"đứt chuỗi: thiếu bản ghi số {i} (gặp số {r['stt']})")
                break
            if r["prev_hash"] != truoc:
                loi.append(f"đứt chuỗi tại bản ghi {r['stt']}: prev_hash không khớp băm bản trước")
                break
            if bam_ban_ghi(r["stt"], r["prev_hash"], r) != r["hash"]:
                loi.append(f"bản ghi {r['stt']} bị sửa: băm tính lại khác băm lưu")
                break
            if not re.search(r"[+-]\d{2}:\d{2}$|Z$", r["luc"]):
                loi.append(f"bản ghi {r['stt']}: thời điểm không có múi giờ")
                break
            truoc = r["hash"]
            theo_stt[r["stt"]] = r["hash"]
        dau = {"stt": ds[-1]["stt"], "hash": ds[-1]["hash"]} if ds else None
        meta = {r["khoa"]: r["gia_tri"] for r in cn.execute("SELECT khoa, gia_tri FROM meta")}
        # neo: tệp neo cạnh kho
        if tep_neo is not None:
            if not Path(tep_neo).exists():
                loi.append("mất tệp neo nhật ký — không chứng minh được nhật ký không bị cắt đuôi/tính lại")
            else:
                neo = []
                for dong in Path(tep_neo).read_text(encoding="utf-8").splitlines():
                    if dong.strip():
                        try:
                            neo.append(json.loads(dong))
                        except ValueError:
                            loi.append("tệp neo có dòng hỏng")
                for n in neo:
                    if theo_stt.get(int(n.get("stt", 0))) != n.get("hash"):
                        loi.append(f"neo stt {n.get('stt')} không khớp nhật ký (bị cắt đuôi hoặc tính lại chuỗi)")
                        break
                if neo and dau and int(neo[-1]["stt"]) != dau["stt"]:
                    loi.append(f"bản ghi cuối (số {dau['stt']}) không có neo — có bản ghi không đi qua công cụ")
                if ds and not neo:
                    loi.append("tệp neo rỗng trong khi nhật ký có bản ghi")
        # neo: tóm tắt bằng chứng đã xuất (exports/<mã>/nhap_lieu/) của CÙNG kho
        moc_rut = _moc_truoc_khi_rut(ds)
        for m in _moc_bang_chung(thu_muc_bang_chung, meta.get("ma_kho")):
            if theo_stt.get(m["stt"]) != m["hash"] and (m["stt"], m["hash"]) not in moc_rut:
                loi.append(f"đầu chuỗi ghi trong {m['tep']} (stt {m['stt']}) không còn khớp nhật ký")
        if not loi:
            loi += _phat_lai(cn, ds)
        if meta.get(CO_DON_TEP):
            loi.append("đã xoá phiếu rút nhưng CHƯA dọn xong tệp kho, giá trị cũ có thể còn trong tệp — giải phóng ổ "
                       "đĩa, đóng nơi khác đang mở kho rồi chạy «don-tep-kho»; chưa ký biên bản rút")
    finally:
        cn.close()
    rut = [{"record_id": r["record_id"], "bien_ban": r["tham_chieu"], "luc": r["luc"], "nguoi": r["nguoi"]}
           for r in ds if r["hanh_dong"] == "RUT_PHIEU"]  # fmt: skip
    return {"dat": not loi, "loi": loi, "so_ban_ghi": len(ds), "dau_chuoi": dau, "phieu_rut": rut}


def _phat_lai(cn: sqlite3.Connection, ds: list[dict]) -> list[str]:
    """Dựng lại trạng thái từ nhật ký và so với bảng — sửa thẳng bảng (không qua công cụ) ⇒ lệch ⇒ ĐỎ."""
    loi = []
    gt: dict[tuple[str, str, str], str] = {}
    khoa: dict[str, str] = {}
    nham: dict[str, str] = {}
    phieu: set[str] = set()
    luot_nguoi: dict[tuple[str, str], str] = {}
    luot_xong: set[tuple[str, str]] = set()
    tv: dict[str, str] = {}
    nguoi: dict[str, str] = {}
    lech: dict[tuple[str, str], int] = {}
    rut = {r["record_id"]: r["stt"] for r in reversed(ds) if r["hanh_dong"] == "RUT_PHIEU"}
    for r in ds:
        hd = r["hanh_dong"]
        if r["record_id"] in rut:  # phiếu đã rút: không dựng lại trạng thái, chỉ kiểm việc xoá đã TRỌN
            if r["stt"] > rut[r["record_id"]]:
                loi.append(f"phiếu {r['record_id']} đã rút nhưng còn bản ghi số {r['stt']} sau khi rút")
            elif r["stt"] < rut[r["record_id"]] and any(r[k] != v for k, v in _XOA_KHI_RUT.items()):
                loi.append(f"phiếu {r['record_id']} đã rút nhưng bản ghi số {r['stt']} còn nội dung")
            continue
        if hd in HANH_DONG_GIA_TRI:
            k = (r["record_id"], r["lan"], r["cot"])
            if r["moi"] == "":
                gt.pop(k, None)
            else:
                gt[k] = r["moi"]
            if hd == "GIAI_QUYET_LECH":
                lech[(r["record_id"], r["cot"])] = 1
        elif hd == "LECH":
            lech[(r["record_id"], r["cot"])] = 0
        elif hd in ("KHOA", "MO_KHOA"):
            khoa[r["record_id"]] = r["moi"]
        elif hd in ("NHAM_MA", "BO_NHAM_MA"):
            nham[r["record_id"]] = r["moi"]
        elif hd == "TAO_PHIEU":
            phieu.add(r["record_id"])
        elif hd == "BAT_DAU_LUOT":
            luot_nguoi[(r["record_id"], r["lan"])] = r["nguoi"]
        elif hd == "HOAN_TAT_LUOT":
            luot_xong.add((r["record_id"], r["lan"]))
        elif hd in ("TAO_TRUY_VAN", "TRA_LOI_TRUY_VAN", "DONG_TRUY_VAN"):
            tv[r["tham_chieu"]] = r["moi"]
        elif hd == "THEM_NGUOI":
            nguoi[r["cot"]] = r["moi"]
    kho_gt = {(r["record_id"], r["lan"], r["cot"]): r["gia_tri"] for r in cn.execute("SELECT * FROM gia_tri")}
    if kho_gt != gt:
        lech_o = sorted(set(kho_gt.items()) ^ set(gt.items()))[:3]
        loi.append("giá trị trong kho KHÔNG khớp nhật ký (sửa thẳng kho không qua công cụ?) — ô: "
                   + ", ".join(f"{k[0]}/{k[1]}/{k[2]}" for k, _ in lech_o))  # fmt: skip
    for r in cn.execute("SELECT * FROM phieu"):
        if r["record_id"] not in phieu:
            loi.append(f"phiếu {r['record_id']} không có bản ghi tạo trong nhật ký")
        if str(r["khoa"]) != khoa.get(r["record_id"], "0"):
            loi.append(f"trạng thái khoá phiếu {r['record_id']} không khớp nhật ký")
        if str(r["nham"]) != nham.get(r["record_id"], "0"):
            loi.append(f"cờ nhầm mã phiếu {r['record_id']} không khớp nhật ký")
    if len(phieu) != cn.execute("SELECT COUNT(*) FROM phieu").fetchone()[0]:
        loi.append("số phiếu trong kho khác số phiếu tạo trong nhật ký")
    for r in cn.execute("SELECT * FROM luot"):
        k = (r["record_id"], r["lan"])
        if luot_nguoi.get(k) != r["nguoi"] or (bool(r["xong"]) != (k in luot_xong)):
            loi.append(f"lượt {k[1]} của phiếu {k[0]} không khớp nhật ký (người nhập/hoàn tất)")
    for r in cn.execute("SELECT id, trang_thai FROM truy_van"):
        if tv.get(f"truy_van#{r['id']}") != r["trang_thai"]:
            loi.append(f"truy vấn #{r['id']} không khớp nhật ký")
    if len(tv) != cn.execute("SELECT COUNT(*) FROM truy_van").fetchone()[0]:
        loi.append("số truy vấn trong kho khác nhật ký")
    for bang in _BANG_CUA_PHIEU if rut else ():
        con = {r[0] for r in cn.execute(f"SELECT DISTINCT record_id FROM {bang}")} & set(rut)  # noqa: S608
        if con:
            loi.append(f"phiếu đã rút còn dữ liệu ở bảng {bang}: {', '.join(sorted(con)[:5])}")
    kho_nguoi = {r["ma"]: r["vai"] for r in cn.execute("SELECT ma, vai FROM nguoi")}
    if kho_nguoi != nguoi:
        loi.append("danh sách người nhập/vai không khớp nhật ký")
    kho_lech = {(r["record_id"], r["cot"]): r["giai_quyet"] for r in cn.execute("SELECT * FROM lech")}
    if kho_lech != lech:
        loi.append("bảng ô lệch nhập kép không khớp nhật ký")
    khai_his = [r["moi"] for r in ds if r["hanh_dong"] == "KHAI_LOP_HIS"]
    m = cn.execute("SELECT gia_tri FROM meta WHERE khoa = 'forms_his'").fetchone()
    if (m[0] if m else None) != (khai_his[-1] if khai_his else None):
        loi.append("khai báo lớp HIS trong kho không khớp nhật ký (sửa thẳng bảng meta?)")
    sai_lan = {r["lan"] for r in ds if r["hanh_dong"] == "NHAP_HIS"} - {HIS}
    if sai_lan or any(r["lan"] == HIS for r in ds if r["hanh_dong"] in ("NHAP", "CHOT_KHOP", "GIAI_QUYET_LECH",
                                                                         "SUA_CHOT")):
        loi.append("giá trị lớp HIS chỉ được ghi bằng nhap-his — nhật ký có ghi lớp HIS bằng đường khác")
    return loi


# ───────────────────────────── hồ sơ thẩm định hệ thống ─────────────────────────────

# Đặc tả yêu cầu người dùng (URS). Mỗi test của hệ ghi mã YC ở DÒNG ĐẦU docstring ⇒ ma trận truy vết sinh tự động.
YEU_CAU: list[tuple[str, str]] = [
    ("YC-01", "Kho SQLite ngoài OneDrive/thư mục đồng bộ đám mây và ngoài mọi repo git; mặc định ~/NhapLieu/<mã>/"),
    ("YC-02", "Kho ràng vào dấu vân tay từ điển G5; từ điển đổi ⇒ từ chối mở, nói rõ cách xử lý, không tự di trú"),
    ("YC-03", "Không lưu trường Identifier? = y hoặc tên cột định danh theo luật cổng tiếp nhận; mã phiếu chỉ là mã "
              "nghiên cứu; giá trị khớp mẫu định danh bị từ chối"),
    ("YC-04", "Giao diện web chỉ nghe 127.0.0.1, cổng tự chọn; chặn Host lạ và yêu cầu chéo trang (CSRF)"),
    ("YC-05", "Biểu mẫu theo instrument: nhãn, mã lựa chọn, kiểu, khoảng hợp lệ, câu bắt buộc, mã thiếu; lỗi tiếng "
              "Việt tại chỗ"),
    ("YC-06", "Logic nhánh ẩn/hiện bằng đúng danh_gia_logic; calc bằng tinh_calc; không đánh giá được ⇒ cảnh báo"),
    ("YC-07", "Người nhập khai theo đề tài với vai; phiên gắn người; PIN băm có muối, không lưu dạng rõ; không tự "
              "nhận là chữ ký điện tử"),
    ("YC-08", "Nhật ký chỉ-ghi-thêm có chuỗi băm: thời điểm có múi giờ, người, mã phiếu, lượt, trường, cũ→mới, lý do "
              "(bắt buộc khi sửa giá trị đã lưu)"),
    ("YC-09", "kiem-nhat-ky tính lại cả chuỗi; đứt/sửa ngầm/cắt đuôi/kho lệch nhật ký ⇒ ĐỎ, mã thoát khác 0; không "
              "có lệnh xoá nhật ký"),
    ("YC-10", "Nhập kép: hai lượt độc lập bởi hai người khác nhau; người lượt 2 không thấy giá trị lượt 1"),
    ("YC-11", "Đối chiếu từng ô; ô lệch giải quyết có lý do + tham chiếu phiếu gốc, ghi nhật ký; báo cáo tỷ lệ lệch "
              "theo biến không chứa giá trị"),
    ("YC-12", "Truy vấn tự động từ luật DQ/khoảng/logic + truy vấn tay; mở → trả lời → đóng, có nhật ký"),
    ("YC-13", "Khoá phiếu chỉ vai quản lý dữ liệu, sau đối chiếu xong và hết truy vấn mở; mở khoá bắt buộc lý do"),
    ("YC-14", "Xuất CSV khuôn REDCap (thứ tự cột từ điển, checkbox <trường>___<mã>, mã thiếu, UTF-8) ra ngoài repo; "
              "chỉ khi mọi phiếu khoá hoặc bản nháp có nhãn"),
    ("YC-15", "Tự kiểm CSV bằng đường đọc của bộ làm sạch và pandas; tuỳ chọn gọi cổng tiếp nhận chuẩn"),
    ("YC-16", "Tóm tắt bằng chứng không chứa giá trị ở exports/<mã>/nhap_lieu/ cho G5"),
    ("YC-17", "Đầu–cuối: dữ liệu mô phỏng đúng từ điển nhập hai lượt, lệch, giải quyết, khoá, xuất, qua cổng tiếp "
              "nhận, khớp từng ô"),
    ("YC-18", "Hồ sơ thẩm định sinh tự động: yêu cầu, ma trận truy vết, kết quả test kèm commit/phiên bản, giới hạn, "
              "đối chiếu ICH E6(R3)/ALCOA+"),
    ("YC-19", "Sao lưu nhất quán ra ngoài repo/đám mây và kiểm chuỗi trên bản sao"),
    ("YC-20", "Biểu mẫu LẶP theo khai `_nhom-lap.csv` (không mã cứng tên trường): nhập nhiều lần lặp cho một "
              "phiếu, kiểm khoảng/logic/luật DQ từng lần, cấu trúc (ngày, số ô, trường đếm), nhập kép ghép theo "
              "ngày từng ô, xuất REDCap dạng dài đi được lệnh xoay — cả kho cục bộ lẫn đường Excel"),
    ("YC-21", "Lớp HIS: nạp tệp HIS theo mã nghiên cứu qua bảng nối (khoá HIS không bao giờ vào kho), "
              "tất cả-hoặc-không, nhật ký chuỗi băm theo lô + băm bảng nối, hạn huỷ bảng nối 30 ngày và biên bản "
              "huỷ; không nhập tay"),
    ("YC-22", "Rút dữ liệu theo yêu cầu của người tham gia: xoá hẳn giá trị của phiếu ở kho và nội dung trong nhật ký, "
              "tính lại chuỗi băm và tệp neo, giữ một bản ghi về việc xoá kèm số biên bản; mã phiếu không dùng lại; "
              "phiếu rút không vào khoá, xuất, đếm; giám sát chất lượng cùng xác nhận; ghi mốc chuỗi mới ngay sau khi "
              "rút; chưa dọn xong tệp kho thì báo đỏ và chạy lại được"),
]

GIOI_HAN: list[str] = [
    "Quy trách phiên cục bộ (mã người + PIN tuỳ chọn) — KHÔNG phải chữ ký điện tử theo chuẩn nào; PIN ngắn đoán được "
    "nếu có tệp kho, nên kho phải nằm trong tài khoản máy có mật khẩu.",
    "Một người khai hai mã khác nhau để nhập cả hai lượt thì máy không phát hiện được — phân công nhập kép do người "
    "quản lý dữ liệu kiểm soát.",
    "Nhật ký chuỗi băm phát hiện sửa/xoá/cắt đuôi/tính lại chuỗi nhờ tệp neo và đầu chuỗi ghi ở tóm tắt bằng chứng; "
    "người có quyền ghi CẢ kho, tệp neo và mọi tóm tắt đã xuất cùng lúc vẫn có thể làm giả — tóm tắt bằng chứng "
    "nằm trong repo git (lịch sử commit là neo ngoài máy).",
    "Thời điểm lấy theo đồng hồ của máy nhập liệu; máy sai giờ thì nhật ký sai giờ.",
    "Logic nhánh/calc/luật DQ dùng tập con biểu thức REDCap của nhap_lieu_excel (if, so sánh, + − × ÷, and/or); hàm "
    "khác (datediff, round, sum…) ⇒ «không đánh giá được», câu được hiện và sinh truy vấn kiểm tay, không coi là đạt.",
    "Trường calc không xuất vào CSV (giống đường Excel); biến phái sinh tính ở bước sau (bien_phai_sinh.py).",
    "Trường ngày-giờ (datetime_*) chứa mẫu ngày bị cổng tiếp nhận coi là định danh — hệ chặn từ lúc nhập cho khớp "
    "cổng.",
    "Không có chế độ người bệnh tự điền, không mở mạng; nhiều người nhập cùng lúc trên MỘT máy (tuần tự).",
    "Hồ sơ thẩm định là bằng chứng kiểm thử tự động trên máy chạy lệnh; chạy «ho-so-tham-dinh» trên chính máy nhập "
    "liệu để hồ sơ ghi đúng môi trường của máy đó.",
    "Biểu mẫu lặp: số thứ tự lần lặp của lượt nhập là mã lưu trữ (không tái dùng); bản chốt đánh lại 1…n theo ngày. "
    "Luật DQ tham chiếu trường của HAI form lặp trở lên không đánh giá được (báo chưa đủ kiểm, không coi là đạt).",
    "Lớp HIS: công cụ KHÔNG tự xoá tệp bảng nối — người giữ bảng nối huỷ tệp theo SOP rồi ghi biên bản bằng "
    "«huy-bang-noi»; hệ chỉ đếm hạn 30 ngày và báo quá hạn. Câu bắt buộc của trường HIS vẫn được hỏi khi ghép HIS "
    "thất bại (trạng thái 2) — luật DQ riêng của đề tài xử lý ngoại lệ đó, không nới luật chung.",
    "Rút phiếu: công cụ xoá trong KHO đang dùng; bản sao lưu và tệp xuất làm trước đó nằm ngoài kho, công cụ chỉ liệt "
    "kê tên để người giữ dữ liệu sao lưu mới rồi huỷ. Chuỗi băm được tính lại nên mốc chuỗi cũ trong tóm tắt bằng "
    "chứng chỉ được nhận qua khai báo của bản ghi rút, và nội dung đã xoá không chứng minh lại được — số phiếu rút "
    "phải đối chiếu với xác nhận của nơi nhận yêu cầu, không chỉ với biên bản do người xoá lập.",
]

# Đối chiếu yêu cầu quy phạm — CHỈ ghi tên tài liệu và PHẦN, KHÔNG ghi số mục khi không chắc (bác sĩ dặn 23/11/2026).
DOI_CHIEU_QUY_PHAM: list[tuple[str, str, str, list[str]]] = [
    ("ICH E6(R3) — Annex 1, phần Data Governance (Investigator and Sponsor): vòng đời dữ liệu",
     "thu thập dữ liệu; metadata gồm audit trail; rà soát dữ liệu; sửa dữ liệu có lý do và lưu vết; hoàn tất bộ "
     "dữ liệu trước phân tích",
     "nhập kép + đối chiếu theo phiếu gốc; nhật ký chuỗi băm cũ→mới có lý do; truy vấn; khoá phiếu; xuất chỉ khi đã "
     "khoá", ["YC-08", "YC-09", "YC-10", "YC-11", "YC-12", "YC-13", "YC-14"]),
    ("ICH E6(R3) — Annex 1, phần Data Governance (Investigator and Sponsor): hệ thống máy tính",
     "thẩm định phù hợp mục đích theo rủi ro; an ninh; quản lý người dùng và vai trò; xử lý khi hệ hỏng",
     "hồ sơ thẩm định sinh tự động + ma trận truy vết; chỉ nghe 127.0.0.1, CSRF, chặn Host lạ; người khai theo vai; "
     "sao lưu + kiểm bản sao", ["YC-04", "YC-07", "YC-18", "YC-19"]),
    ("ICH E6(R3) — nguyên tắc GCP về chất lượng và độ tin cậy dữ liệu, bảo vệ thông tin người tham gia",
     "dữ liệu đáng tin cậy; bảo mật thông tin định danh",
     "không lưu định danh; mã phiếu là mã nghiên cứu; kho ngoài đám mây/ngoài repo; khoá HIS chỉ đi qua bảng nối, "
     "không vào kho", ["YC-01", "YC-03", "YC-21"]),
    ("Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP — quyền yêu cầu xoá dữ liệu",
     "xoá dữ liệu cá nhân khi chủ thể yêu cầu, có ghi nhận việc xoá",
     "lệnh «rut-phieu» xoá giá trị ở kho và nhật ký, giữ bản ghi việc xoá kèm số biên bản, liệt kê bản sao phải huỷ",
     ["YC-22"]),
    ("ALCOA+ — Attributable", "biết ai ghi/sửa", "phiên gắn mã người; mọi bản ghi nhật ký có mã người",
     ["YC-07", "YC-08"]),
    ("ALCOA+ — Legible", "đọc được suốt vòng đời", "giá trị lưu dạng chữ UTF-8, mã giữ nguyên như từ điển",
     ["YC-14"]),
    ("ALCOA+ — Contemporaneous", "ghi lúc làm", "thời điểm có múi giờ ở mỗi bản ghi nhật ký", ["YC-08"]),
    ("ALCOA+ — Original", "giữ bản gốc/bản sao xác thực", "phiếu giấy là nguồn; hai lượt nhập giữ nguyên, bản chốt "
     "tách riêng; sửa không xoá lịch sử; tệp HIS ghi băm theo lô", ["YC-10", "YC-11", "YC-21"]),
    ("ALCOA+ — Accurate", "chính xác", "nhập kép độc lập, đối chiếu từng ô, kiểm giá trị + luật DQ, truy vấn",
     ["YC-05", "YC-10", "YC-11", "YC-12"]),
    ("ALCOA+ — Complete", "đầy đủ", "mọi biểu mẫu phải lưu, câu bắt buộc phải có giá trị/mã thiếu; phát lại nhật ký "
     "so với kho", ["YC-09", "YC-13", "YC-20"]),
    ("ALCOA+ — Consistent", "nhất quán", "một dấu vân tay từ điển; cùng bộ đánh giá với đường Excel và bộ làm sạch",
     ["YC-02", "YC-06"]),
    ("ALCOA+ — Enduring", "bền", "SQLite ngoài thư mục đồng bộ; sao lưu nhất quán + kiểm bản sao", ["YC-01", "YC-19"]),
    ("ALCOA+ — Available", "truy xuất được", "xuất CSV khuôn REDCap + tóm tắt bằng chứng cho G5",
     ["YC-14", "YC-16"]),
]
NGUON_QUY_PHAM = [
    "ICH E6(R3) Guideline for Good Clinical Practice — bản Step 4 (tháng 1/2025): phần Nguyên tắc và Annex 1.",
    "ALCOA+: thuật ngữ dùng trong EMA «Guideline on computerised systems and electronic data in clinical trials» "
    "(2023) và MHRA «GXP Data Integrity Guidance and Definitions» (2018).",
    "Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15; Nghị định 356/2025/NĐ-CP — phần quyền của chủ thể dữ liệu.",
]
TEP_TEST = ("tests/test_nhap_lieu_cuc_bo_20261123.py", "tests/test_nhap_lieu_cuc_bo_web_20261123.py",
            "tests/test_nhap_lieu_lap_his_20261219.py", "tests/test_nhap_lieu_rut_phieu_20261222.py")


def truy_vet_test(tep_test: tuple[str, ...] = TEP_TEST, goc: Path = BASE) -> dict[str, list[str]]:
    """{YC: [tệp::test]} đọc từ DÒNG ĐẦU docstring của từng hàm test (ast — không chạy test)."""
    ra: dict[str, list[str]] = {ma: [] for ma, _ in YEU_CAU}
    for rel in tep_test:
        p = goc / rel
        if not p.exists():
            continue
        cay = ast.parse(p.read_text(encoding="utf-8"))
        for nut in ast.walk(cay):
            if isinstance(nut, (ast.FunctionDef, ast.AsyncFunctionDef)) and nut.name.startswith("test_"):
                doc = (ast.get_docstring(nut) or "").splitlines()
                for ma in re.findall(r"YC-\d{2}", doc[0] if doc else ""):
                    ra.setdefault(ma, []).append(f"{Path(rel).name}::{nut.name}")
    return ra


def doc_junit(p: Path) -> dict[str, str]:
    """{tên test: passed|failed|error|skipped} từ tệp JUnit XML của pytest."""
    kq: dict[str, str] = {}
    goc = ET.parse(p).getroot()
    for tc in goc.iter("testcase"):
        ten = re.sub(r"\[.*\]$", "", tc.get("name", ""))
        lop = (tc.get("classname") or "").rsplit(".", 1)[-1]
        tt = "passed"
        for con in tc:
            if con.tag in ("failure", "error"):
                tt = "failed" if con.tag == "failure" else "error"
            elif con.tag == "skipped":
                tt = "skipped"
        khoa = f"{lop}.py::{ten}" if lop else ten
        if kq.get(khoa) not in ("failed", "error"):
            kq[khoa] = tt
    return kq


def _moi_truong() -> dict:
    from importlib import metadata  # noqa: PLC0415

    thu_vien = {}
    for ten in ("flask", "werkzeug", "jinja2", "openpyxl", "pandas", "pytest"):
        try:
            thu_vien[ten] = metadata.version(ten)
        except metadata.PackageNotFoundError:
            thu_vien[ten] = "không cài"
    thu_vien["sqlite"] = sqlite3.sqlite_version

    def _git(*a: str) -> str:
        try:
            return subprocess.run(["git", "-C", str(BASE), *a], capture_output=True, text=True, timeout=30,
                                  check=False).stdout.strip()  # fmt: skip
        except (OSError, subprocess.SubprocessError):
            return ""

    ban = _git("status", "--porcelain", "--", "tools/nhap_lieu_cuc_bo.py", "tools/nhap_lieu_cuc_bo_web.py",
               "tools/nhap_lieu_excel.py", "tools/nhap_lieu_lap.py", *TEP_TEST)
    return {"commit": _git("rev-parse", "HEAD") or "không đo được", "co_sua_chua_commit": bool(ban),
            "python": platform.python_version(), "he_dieu_hanh": f"{platform.system()} {platform.release()}",
            "thu_vien": thu_vien}  # fmt: skip


def ho_so_tham_dinh(ra: Path, *, junit: Path | None = None) -> dict:
    """Sinh hồ sơ thẩm định hệ thống máy tính (.md + .json). `junit` có sẵn ⇒ dùng; không có ⇒ chạy pytest thật.
    Hồ sơ KHÔNG chứa dữ liệu, đường dẫn tuyệt đối hay tên máy người dùng."""
    thu_muc_ra = Path(ra).expanduser()
    tvet = truy_vet_test()
    tam = None
    if junit is None:
        tam = tempfile.TemporaryDirectory(prefix="nlcb-junit-")
        junit = Path(tam.name) / "ket_qua.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={junit}",
                        *TEP_TEST], cwd=str(BASE), check=False, capture_output=True, timeout=1800)  # fmt: skip
    try:
        kq_test = doc_junit(Path(junit)) if Path(junit).exists() else {}
    finally:
        if tam is not None:
            tam.cleanup()
    mt = _moi_truong()
    hang = []
    for ma, mo_ta in YEU_CAU:
        tests = tvet.get(ma, [])
        tt = [kq_test.get(t, "không có kết quả") for t in tests]
        dat = bool(tests) and all(x == "passed" for x in tt)
        hang.append({"ma": ma, "yeu_cau": mo_ta, "test": tests, "ket_qua": tt, "dat": dat})
    tong = {"so_test": len(kq_test), "dat": sum(v == "passed" for v in kq_test.values()),
            "truot": sum(v in ("failed", "error") for v in kq_test.values()),
            "bo_qua": sum(v == "skipped" for v in kq_test.values())}  # fmt: skip
    dat_het = all(h["dat"] for h in hang) and tong["truot"] == 0 and tong["so_test"] > 0
    goi = {"kind": "ho_so_tham_dinh_he_nhap_lieu_cuc_bo", "luc": bay_gio(), "moi_truong": mt, "tong_ket_test": tong,
           "ma_tran": hang, "gioi_han": GIOI_HAN, "nguon_quy_pham": NGUON_QUY_PHAM,
           "doi_chieu_quy_pham": [{"yeu_cau_quy_pham": a, "noi_dung": b, "he_dap_ung": c, "yc": d}
                                  for a, b, c, d in DOI_CHIEU_QUY_PHAM],
           "trang_thai": "DAT" if dat_het else "CHUA_DAT", "quy_trach": QUY_TRACH, "disclaimer": CAN_KIEM}  # fmt: skip
    dong = [
        "# HỒ SƠ THẨM ĐỊNH HỆ THỐNG MÁY TÍNH — hệ nhập liệu cục bộ theo từ điển G5", "",
        f"- Thời điểm: {goi['luc']}",
        f"- Mã commit: `{mt['commit']}`" + (" (có sửa chưa commit ở tệp hệ)" if mt["co_sua_chua_commit"] else ""),
        f"- Python {mt['python']} · {mt['he_dieu_hanh']} · "
        + " · ".join(f"{k} {v}" for k, v in mt["thu_vien"].items()),
        f"- Kết quả test: {tong['dat']}/{tong['so_test']} đạt · {tong['truot']} trượt · {tong['bo_qua']} bỏ qua",
        f"- Trạng thái: **{goi['trang_thai']}**", "",
        "## 1. Đặc tả yêu cầu người dùng (URS)", "", "| Mã | Yêu cầu |", "|---|---|",
        *[f"| {ma} | {mt_} |" for ma, mt_ in YEU_CAU], "",
        "## 2. Ma trận truy vết yêu cầu ↔ test", "", "| Mã | Test | Kết quả | Đạt |", "|---|---|---|---|",
        *[f"| {h['ma']} | {'<br>'.join(h['test']) or '— CHƯA CÓ TEST —'} | "
          f"{', '.join(sorted(set(h['ket_qua']))) or '—'} | {'✓' if h['dat'] else '✗'} |" for h in hang], "",
        "## 3. Giới hạn đã biết", "", *[f"- {g}" for g in GIOI_HAN], "",
        "## 4. Đối chiếu ICH E6(R3) và ALCOA+", "",
        "Chỉ ghi tên tài liệu và PHẦN; không ghi số mục khi chưa đối chiếu nguyên văn.", "",
        "| Yêu cầu quy phạm | Nội dung | Hệ đáp ứng | YC |", "|---|---|---|---|",
        *[f"| {a} | {b} | {c} | {', '.join(d)} |" for a, b, c, d in DOI_CHIEU_QUY_PHAM], "",
        "Nguồn:", *[f"- {n}" for n in NGUON_QUY_PHAM], "", QUY_TRACH, "", CAN_KIEM, "",
    ]  # fmt: skip
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    luc = datetime.now().strftime("%Y%m%d-%H%M%S")
    md = thu_muc_ra / f"HO_SO_THAM_DINH_nhap_lieu_cuc_bo_{luc}.md"
    js = md.with_suffix(".json")
    ghi_an_toan(md, "\n".join(dong))
    ghi_an_toan(js, json.dumps(goi, ensure_ascii=False, indent=1) + "\n")
    return {**goi, "md": md, "json": js}


# ───────────────────────────── CLI ─────────────────────────────


def _hoi_pin(nhan: str) -> str:
    return getpass.getpass(f"{nhan}: ")


def _dang_nhap_cli(kho: Kho, ma: str) -> Phien:
    return kho.dang_nhap(ma, _hoi_pin(f"PIN của {ma}") if kho.can_pin(ma) else None)


def _mo_kho(args) -> Kho:
    return Kho.mo(args.study, Path(args.kho) if args.kho else None, tu_dien=args.dictionary,
                  ma_thieu=args.ma_thieu, luat_dq=args.luat_dq, nhom_lap=args.nhom_lap)  # fmt: skip


def lenh_khoi_tao(args) -> int:
    pin = None
    if args.co_pin:
        pin = _hoi_pin(f"Đặt PIN cho {args.quan_ly}")
        if pin != _hoi_pin("Nhập lại PIN"):
            raise TuChoi("hai lần PIN không khớp")
    kho = Kho.khoi_tao(args.study, Path(args.kho) if args.kho else None, args.quan_ly, pin=pin,
                       tu_dien=args.dictionary, ma_thieu=args.ma_thieu, luat_dq=args.luat_dq,
                       nhom_lap=args.nhom_lap, lop_his=args.lop_his)  # fmt: skip
    kh = kho.kh
    print(f"✓ Kho nhập liệu: {kho.thu_muc}")
    print(f"   Từ điển {kh.td_p.name} · {len(kh.cot) - 1} cột nhập · {len(kh.forms)} biểu mẫu · dấu vân tay "
          f"{kh.dau_van_tay[:12]}…")
    for f, x in kh.nhom_lap.items():
        print(f"   ↻ biểu mẫu lặp «{f}»: ngày {x.truong_ngay} · tối đa {x.so_o} lần · trường đếm "
              f"{x.truong_dem or '—'} ({len(x.cot)} cột)")
    if args.lop_his:
        print(f"   ⇄ lớp HIS (chỉ nạp bằng nhap-his): {', '.join(kho.forms_his())}")
    for ten, ly in kh.dinh_danh.items():
        print(f"   ⛔ không lưu «{ten}»: {ly}")
    for b in kh.bo_qua:
        print(f"   ⚪ không nhập tay: {b}")
    print(f"   Người quản lý dữ liệu: {args.quan_ly}. Khai người nhập: nguoi-them --vai nhap_lieu_1|nhap_lieu_2")
    nhac = NLE._nhac_nguong(args.study)
    if nhac:
        print(f"   ⚠ {nhac}")
    print(QUY_TRACH)
    return MA_OK


def lenh_nguoi_them(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    pin = None
    if args.co_pin:
        pin = _hoi_pin(f"Đặt PIN cho {args.ma}")
        if pin != _hoi_pin("Nhập lại PIN"):
            raise TuChoi("hai lần PIN không khớp")
    kho.them_nguoi(phien, args.ma, args.vai, pin)
    print(f"✓ Đã khai {args.ma} ({args.vai})")
    return MA_OK


def lenh_mo(args) -> int:
    kho = _mo_kho(args)
    import nhap_lieu_cuc_bo_web as WEB  # noqa: PLC0415 — Flask chỉ cần khi mở giao diện

    return WEB.chay(kho, cong=args.cong, mo_trinh_duyet=not args.khong_mo_trinh_duyet)


def lenh_trang_thai(args) -> int:
    kho = _mo_kho(args)
    tt = kho.trang_thai()
    print(json.dumps(tt, ensure_ascii=False, indent=1))
    return MA_OK


def lenh_kiem_nhat_ky(args) -> int:
    # Chỉ đọc kho — KHÔNG cần từ điển khớp để kiểm nhật ký (kiểm được cả kho của từ điển cũ).
    thu_muc = Path(args.kho).expanduser() if args.kho else thu_muc_kho_mac_dinh(args.study)
    kiem_vi_tri_du_lieu(thu_muc)
    if not (thu_muc / TEN_KHO).exists():
        raise KhongDoDuoc(f"không có kho ở {thu_muc}")
    kt = kiem_kho_tep(thu_muc / TEN_KHO, thu_muc / TEN_NEO,
                      thu_muc_bang_chung=SP.thu_muc_de_tai(args.study) / "nhap_lieu")  # fmt: skip
    if kt["dat"]:
        print(f"✓ Nhật ký KHỚP: {kt['so_ban_ghi']} bản ghi · đầu chuỗi {kt['dau_chuoi']['hash'][:16]}… "
              f"(stt {kt['dau_chuoi']['stt']}) · neo khớp · phát lại khớp kho")
        if kt["phieu_rut"]:
            print(f"   {len(kt['phieu_rut'])} phiếu đã rút theo yêu cầu — đối chiếu với biên bản giấy: "
                  + "; ".join(f"{r['record_id']} ({r['bien_ban']})" for r in kt["phieu_rut"]))
        return MA_OK
    print("🔴 NHẬT KÝ KHÔNG ĐẠT:")
    for x in kt["loi"]:
        print(f"   ✗ {x}")
    return MA_LOI


def lenh_bao_cao_lech(args) -> int:
    kho = _mo_kho(args)
    nhac = NLE._nhac_nguong(args.study)
    if nhac:
        raise TuChoi(f"chưa đo tỷ lệ lệch nhập kép: {nhac}")
    p = kho.ghi_bao_cao_lech()
    bc = kho.bao_cao_lech()
    print(f"Nhập kép: {bc['so_phieu_doi_chieu']} phiếu · {bc['so_o_so_sanh']} ô · {bc['so_o_lech']} ô lệch "
          f"({bc['so_o_lech_da_giai_quyet']} đã giải quyết) · {bc['trang_thai']}")
    print(f"   Bằng chứng (không giá trị): {p}")
    return MA_OK if bc["trang_thai"] == "DA_GIAI_QUYET_HET" else MA_LOI


def lenh_xuat(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    ra = Path(args.ra).expanduser() if args.ra else kho.thu_muc / "xuat"
    kq = kho.xuat(phien, ra, ban_nhap=args.ban_nhap, tiep_nhan=args.tiep_nhan)
    print(f"✓ CSV{' DẠNG DÀI (biểu mẫu lặp)' if kq['dang'] == 'dai' else ''}: {kq['csv']} ({kq['so_phieu']} phiếu; "
          f"tự kiểm khớp từng ô: {' · '.join(kq['tu_kiem_doc_bang'])})")
    if kq["csv_rong"]:
        print(f"   Bảng rộng sau xoay (đưa qua cổng tiếp nhận): {kq['csv_rong']}")
    if kq["ban_nhap"]:
        print("   ⚠ BẢN NHÁP — không dùng cho phân tích/khoá dữ liệu")
    for c in kq["canh_bao"]:
        print(f"   ⚠ {c}")
    print(f"   Bằng chứng (không giá trị): {kq['bang_chung']}")
    if kq["tiep_nhan"] is not None:
        print(f"→ Cổng tiếp nhận: {kq['tiep_nhan']['status']}")
        return MA_OK if kq["tiep_nhan"]["pii_scan"]["passed"] else MA_LOI
    print(CAN_KIEM)
    return MA_OK


def lenh_sao_luu(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    kq = kho.sao_luu(phien, Path(args.ra))
    print(f"✓ Sao lưu: {kq['tep']} · kiểm chuỗi bản sao: {'KHỚP' if kq['kiem']['dat'] else 'KHÔNG KHỚP'}")
    return MA_OK if kq["kiem"]["dat"] else MA_LOI


def lenh_tu_dien_kho(args) -> int:
    thu_muc = Path(args.kho).expanduser() if args.kho else thu_muc_kho_mac_dinh(args.study)
    p = thu_muc / TEN_KHO
    if not p.exists():
        raise KhongDoDuoc(f"không có kho ở {thu_muc}")
    ra = Path(args.ra).expanduser()  # từ điển chỉ là đặc tả biến — không chứa dữ liệu phiếu
    cn = sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        r = cn.execute("SELECT gia_tri FROM meta WHERE khoa = 'tu_dien_csv'").fetchone()
    finally:
        cn.close()
    ra.parent.mkdir(parents=True, exist_ok=True)
    ra.write_text(r[0], encoding="utf-8", newline="")
    print(f"✓ Từ điển mà kho đang ràng: {ra}")
    cn = sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        nl = cn.execute("SELECT gia_tri FROM meta WHERE khoa = 'nhom_lap_csv'").fetchone()
    finally:
        cn.close()
    if nl:
        ra_nl = ra.with_name(ra.stem + "_nhom-lap.csv")
        ra_nl.write_text(nl[0], encoding="utf-8", newline="")
        print(f"✓ Khai nhóm lặp mà kho đang ràng: {ra_nl} (mở kho cũ: --dictionary {ra.name} --nhom-lap {ra_nl.name})")
    return MA_OK


def lenh_khai_lop_his(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    forms = kho.khai_lop_his(phien, args.form, args.ly_do)
    print(f"✓ Lớp HIS: {', '.join(forms)} — không nhập tay, không nhập kép; nạp bằng «nhap-his»")
    return MA_OK


def lenh_nhap_his(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    kq = kho.nhap_his(phien, Path(args.tep), bang_noi=Path(args.bang_noi) if args.bang_noi else None, khoa=args.khoa,
                      ly_do=args.ly_do)  # fmt: skip
    print(f"✓ Nạp lớp HIS: {kq['so_phieu']} phiếu · {kq['so_o_doi']} ô đổi · tệp SHA-256 {kq['tep_sha256'][:16]}…")
    if kq["bang_noi_sha256"]:
        print(f"   Bảng nối SHA-256 {kq['bang_noi_sha256'][:16]}… — HUỶ trước {kq['han_huy_bang_noi']} "
              "(SOP-DL-01 §8.4), rồi ghi nhận: huy-bang-noi --sha256 <8+ ký tự đầu> --bien-ban \"<số biên bản>\"")
    if kq["phieu_chua_co_his"]:
        ds = kq["phieu_chua_co_his"]
        print(f"   ⚠ {len(ds)} phiếu chưa có lớp HIS: {', '.join(ds[:15])}{' …' if len(ds) > 15 else ''}")
    for x in kq["phat_hien"][:30]:
        print(f"   ⚠ {x['record_id']}/{x['cot']}: {x['chi_tiet']}")
    print(CAN_KIEM)
    return MA_LOI if kq["phat_hien"] or kq["phieu_chua_co_his"] else MA_OK


def lenh_huy_bang_noi(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    sha = kho.huy_bang_noi(phien, args.sha256, args.bien_ban, tep=Path(args.tep) if args.tep else None)
    print(f"✓ Ghi nhận huỷ bảng nối {sha[:16]}… (biên bản: {args.bien_ban})")
    return MA_OK


def lenh_rut_phieu(args) -> int:
    kho = _mo_kho(args)
    phien = _dang_nhap_cli(kho, args.boi)
    phien_2 = _dang_nhap_cli(kho, args.giam_sat)
    kq = kho.rut_phieu(phien, args.ma_phieu, args.bien_ban, phien_2=phien_2, xac_nhan_ma=args.xac_nhan_ma,
                       chua_nhap=args.chua_nhap)
    print(f"✓ Đã rút phiếu {kq['record_id']} (biên bản: {args.bien_ban}): xoá giá trị ở kho và nội dung "
          f"{kq['so_ban_ghi_nhat_ky']} bản ghi nhật ký · nhật ký sau khi rút: "
          f"{'KHỚP' if kq['kiem']['dat'] else 'KHÔNG KHỚP'}")
    print(f"   Tổng số phiếu đã rút trong kho: {kq['so_phieu_rut']}")
    print(f"   Ghi vào biên bản — đầu chuỗi nhật ký: số {kq['kiem']['dau_chuoi']['stt']}, "
          f"{kq['kiem']['dau_chuoi']['hash'][:16]} · mốc: {kq['moc'].name}")
    if kq["ban_sao_can_huy"]:
        print("   ⚠ Bản sao lưu/tệp xuất làm TRƯỚC khi rút còn chứa phiếu này — sao lưu mới bằng «sao-luu» rồi huỷ, "
              "ghi vào biên bản: " + ", ".join(kq["ban_sao_can_huy"]))
    if kq["loi_don_tep"]:
        print(f"   ✗ Đã xoá khỏi bảng nhưng CHƯA dọn xong tệp kho ({kq['loi_don_tep']}): giải phóng ổ đĩa, đóng nơi "
              "khác đang mở kho, chạy «don-tep-kho». CHƯA ký biên bản.")
        return MA_LOI
    print("   Huỷ phiếu giấy theo mã và ký biên bản rút dữ liệu.")
    return MA_OK if kq["kiem"]["dat"] else MA_LOI


def lenh_don_tep_kho(args) -> int:
    kho = _mo_kho(args)
    loi = kho.don_tep_kho(_dang_nhap_cli(kho, args.boi))
    if loi:
        print(f"✗ Chưa dọn được tệp kho: {loi} — giá trị cũ của phiếu đã rút có thể còn trong tệp; CHƯA ký biên bản.")
        return MA_LOI
    print("✓ Đã dựng lại tệp kho: không còn byte cũ của phiếu đã rút.")
    return MA_OK if kho.kiem_nhat_ky()["dat"] else MA_LOI


def lenh_ho_so(args) -> int:
    ra = Path(args.ra).expanduser() if args.ra else (SP.thu_muc_de_tai(args.study) / "nhap_lieu" if args.study
                                                     else None)  # fmt: skip
    if ra is None:
        raise TuChoi("cần --ra hoặc --study")
    kq = ho_so_tham_dinh(ra, junit=Path(args.junit) if args.junit else None)
    t = kq["tong_ket_test"]
    print(f"Hồ sơ thẩm định: {kq['md']}")
    print(f"   {t['dat']}/{t['so_test']} test đạt · ma trận {sum(h['dat'] for h in kq['ma_tran'])}/{len(kq['ma_tran'])}"
          f" yêu cầu có test đạt · {kq['trang_thai']}")
    return MA_OK if kq["trang_thai"] == "DAT" else MA_LOI


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Hệ nhập liệu cục bộ theo từ điển REDCap của G5. " + CAN_KIEM)
    sub = ap.add_subparsers(dest="lenh", required=True)

    def chung(p, *, study_bat_buoc: bool = True) -> None:
        p.add_argument("--study", required=study_bat_buoc)
        p.add_argument("--kho", help="thư mục kho (mặc định ~/NhapLieu/<mã>) — ngoài OneDrive, ngoài repo")
        p.add_argument("--dictionary", help="từ điển REDCap (mặc định exports/<mã>/G5_REDCap_dictionary_<mã>.csv)")
        p.add_argument("--ma-thieu", help="mã thiếu (mặc định exports/<mã>/_ma-thieu-theo-bien.csv)")
        p.add_argument("--luat-dq", help="luật DQ (mặc định exports/<mã>/_luat-dq.csv)")
        p.add_argument("--nhom-lap", help="khai biểu mẫu lặp (mặc định exports/<mã>/_nhom-lap.csv nếu có)")

    k = sub.add_parser("khoi-tao", help="tạo kho + người quản lý dữ liệu đầu tiên")
    chung(k)
    k.add_argument("--quan-ly", required=True, help="mã/chữ viết tắt người quản lý dữ liệu")
    k.add_argument("--co-pin", action="store_true", help="đặt PIN (hỏi khi chạy, không hiện)")
    k.add_argument("--lop-his", action="append", metavar="FORM", help="biểu mẫu LỚP HIS (lặp lại cho nhiều biểu mẫu)")
    n = sub.add_parser("nguoi-them", help="khai người nhập")
    chung(n)
    n.add_argument("--ma", required=True)
    n.add_argument("--vai", required=True, choices=VAI)
    n.add_argument("--boi", required=True, help="mã người quản lý dữ liệu thực hiện")
    n.add_argument("--co-pin", action="store_true")
    m = sub.add_parser("mo", help="mở giao diện web cục bộ (127.0.0.1)")
    chung(m)
    m.add_argument("--cong", type=int, default=0, help="cổng (mặc định 0 = tự chọn cổng trống)")
    m.add_argument("--khong-mo-trinh-duyet", action="store_true")
    chung(sub.add_parser("trang-thai", help="số đếm trạng thái — không giá trị"))
    kn = sub.add_parser("kiem-nhat-ky", help="tính lại chuỗi băm + neo + phát lại")
    kn.add_argument("--study", required=True)
    kn.add_argument("--kho")
    chung(sub.add_parser("bao-cao-lech", help="tỷ lệ lệch nhập kép theo biến (không giá trị)"))
    x = sub.add_parser("xuat", help="CSV khuôn REDCap + bằng chứng cho G5")
    chung(x)
    x.add_argument("--boi", required=True)
    x.add_argument("--ra", help="thư mục ra (mặc định <kho>/xuat) — ngoài repo")
    x.add_argument("--ban-nhap", action="store_true", help="xuất khi còn phiếu chưa khoá — gắn nhãn NHÁP")
    x.add_argument("--tiep-nhan", action="store_true", help="gọi luôn cổng tiếp nhận import_real_dataset")
    s = sub.add_parser("sao-luu", help="sao lưu kho + kiểm bản sao")
    chung(s)
    s.add_argument("--boi", required=True)
    s.add_argument("--ra", required=True)
    t = sub.add_parser("tu-dien-kho", help="ghi lại từ điển mà kho đang ràng")
    t.add_argument("--study", required=True)
    t.add_argument("--kho")
    t.add_argument("--ra", required=True)
    h = sub.add_parser("ho-so-tham-dinh", help="hồ sơ thẩm định hệ thống máy tính")
    h.add_argument("--study")
    h.add_argument("--ra")
    h.add_argument("--junit", help="tệp JUnit XML đã có (không thì chạy pytest)")
    kl = sub.add_parser("khai-lop-his", help="khai biểu mẫu lớp HIS")
    chung(kl)
    kl.add_argument("--boi", required=True)
    kl.add_argument("--form", required=True, action="append", help="biểu mẫu lớp HIS (lặp lại cho nhiều biểu mẫu)")
    kl.add_argument("--ly-do", required=True)
    nh = sub.add_parser("nhap-his", help="nạp lớp HIS từ CSV (tất cả hoặc không)")
    chung(nh)
    nh.add_argument("--boi", required=True)
    nh.add_argument("--tep", required=True, help="CSV HIS — ngoài OneDrive, ngoài repo")
    nh.add_argument("--bang-noi", help="CSV hai cột (mã nghiên cứu, khoá HIS) — ngoài OneDrive, ngoài repo")
    nh.add_argument("--khoa", help="tên cột khoá HIS trong tệp HIS và bảng nối")
    nh.add_argument("--ly-do", help="bắt buộc khi nạp lại làm ĐỔI giá trị HIS đã nạp")
    hb = sub.add_parser("huy-bang-noi", help="ghi nhận đã huỷ bảng nối (có biên bản)")
    chung(hb)
    hb.add_argument("--boi", required=True)
    hb.add_argument("--sha256", required=True, help="≥ 8 ký tự hex đầu của SHA-256 bảng nối (xem trang-thai)")
    hb.add_argument("--bien-ban", required=True, help="số/tham chiếu biên bản huỷ")
    hb.add_argument("--tep", help="đường dẫn cũ của bảng nối — phải KHÔNG còn tồn tại")
    rp = sub.add_parser("rut-phieu", help="rút dữ liệu theo yêu cầu của người tham gia — KHÔNG hoàn tác được")
    chung(rp)
    rp.add_argument("--boi", required=True, help="mã người quản lý dữ liệu thực hiện")
    rp.add_argument("--giam-sat", required=True, help="mã giám sát chất lượng cùng đọc mã trên biên bản (tự gõ PIN)")
    rp.add_argument("--ma-phieu", required=True, help="mã nghiên cứu do nơi giữ bảng đối chiếu chuyển")
    rp.add_argument("--xac-nhan-ma", required=True, help="gõ lại mã phiếu")
    rp.add_argument("--bien-ban", required=True, help="số/tham chiếu biên bản rút dữ liệu")
    rp.add_argument("--chua-nhap", action="store_true", help="rút trước khi phiếu được nhập — chỉ ghi nhận mã")
    dt = sub.add_parser("don-tep-kho", help="chạy lại bước dọn tệp kho khi lần rút phiếu trước báo chưa dọn xong")
    chung(dt)
    dt.add_argument("--boi", required=True, help="mã người quản lý dữ liệu thực hiện")
    args = ap.parse_args(argv)
    lenh = {"khoi-tao": lenh_khoi_tao, "nguoi-them": lenh_nguoi_them, "mo": lenh_mo, "trang-thai": lenh_trang_thai,
            "kiem-nhat-ky": lenh_kiem_nhat_ky, "bao-cao-lech": lenh_bao_cao_lech, "xuat": lenh_xuat,
            "sao-luu": lenh_sao_luu, "tu-dien-kho": lenh_tu_dien_kho, "ho-so-tham-dinh": lenh_ho_so,
            "khai-lop-his": lenh_khai_lop_his, "nhap-his": lenh_nhap_his,
            "huy-bang-noi": lenh_huy_bang_noi, "rut-phieu": lenh_rut_phieu,
            "don-tep-kho": lenh_don_tep_kho}  # fmt: skip
    try:
        return lenh[args.lenh](args)
    except TuChoi as e:
        print(f"⛔ {e}")
        return MA_TU_CHOI
    except KhongDoDuoc as e:
        print(f"⚪ {e}")
        return MA_KHONG_DO


if __name__ == "__main__":
    sys.exit(main())
