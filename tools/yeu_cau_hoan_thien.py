#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YÊU CẦU HOÀN THIỆN CỦA BÁC SĨ — sổ đo máy cho từng yêu cầu «hoàn thiện hệ nghiên cứu» (07/12/2026).

VÌ SAO CÓ
=========
Bác sĩ hỏi ngày 07/12/2026 (nguyên văn): «Đó là tất cả vấn đề được báo là giao hoàn thiện và báo là hoàn thiện không
biết đã đúng và trung thực chưa». Đối chiếu từng yêu cầu với mã sống (`audit/DOI-CHIEU-YEU-CAU-HOAN-THIEN-HE-NGHIEN-CUU_
20261207.md` ở repo gốc) cho thấy nhiều mục từng được báo «xong» nhưng mới đạt một phần: 7/17 biến thể thiết kế chưa
có kịch bản trọn vòng, chưa có nguyên tắc tối cao từng cổng, chưa có quy tắc ưu tiên chuẩn, Governor chỉ đo mà không
tự thi công. Nguyên nhân gốc: trạng thái «hoàn thiện» là LỜI TỰ KHAI trong báo cáo cuối phiên, không phải kết quả của
một phép đo chạy lại được — phiên sau không có gì nhắc mục còn dở.

Cùng ngày bác sĩ chỉ thị (nguyên văn): «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung thực và đừng để
quên sau đó xây đi xây lại hệ thống mất thời gian;Tất cả đã có nguyên tắc hãy thực hiện đúng trung thực».

LÀM GÌ
======
Sổ `config/yeu_cau_hoan_thien.json` ghi TỪNG yêu cầu: lời bác sĩ nguyên văn, một hay nhiều PHÉP ĐO máy (tất định,
ngoại tuyến, vài giây), lệnh kiểm đầy đủ, giới hạn đã biết, việc lối ra tương ứng. Công cụ này chạy các phép đo và
TÍNH trạng thái — không ai ghi tay «đạt»:
  • DAT          mọi phép đo đạt (kèm «giới hạn» nếu sổ khai — không nói quá);
  • HONG         còn việc của HỆ (thiếu hàm/kịch bản/mục sổ…, hoặc chưa soạn dự thảo cho việc cần duyệt);
  • CHO_BAC_SI   phần máy đã xong (dự thảo + gói 8 thành phần đã soạn) và chỉ còn lời duyệt nguyên văn của bác sĩ;
                 mục này mang khoá `tham_quyen` = các mã TQ-xx lấy từ `duyet.tham_quyen` của chính nó, hoặc
                 KẾ THỪA từ yêu cầu phụ thuộc đang chờ bác sĩ (12/12/2026 — để hòm việc xếp đúng NTD-01), và
                 khoá `du_thao` = đường dẫn tương đối bản dự thảo mới nhất (cũng kế thừa) cho gói trình NTD-00;
  • KHONG_DO_DUOC phép đo không chạy được (thiếu repo gốc, tệp hỏng…) — ⚪, không bao giờ tính là đạt.
Governor (`governor_nghien_cuu.py lop-he`) đọc `kiem --json` như một lớp hệ thống ⇒ hòm việc ở repo gốc hiện mỗi mục
chưa đạt ở MỌI phiên cho tới khi phép đo đạt. Mục đã đạt mà sau này hỏng (hồi quy) cũng tự hiện lại.

Loại phép đo (khoá `loai`):
  ton_tai          {tep: [..]}                        mọi tệp có mặt
  ham_ast          {tep, ham: [..]}                   tệp định nghĩa đủ các hàm (AST — chú thích trùng tên không tính)
  lenh_con_ast     {tep, lenh: [..]}                  tệp khai đủ lệnh con argparse (`add_parser("<lệnh>")` thật)
  json_co_ma       {tep, duong, khoa, mau: [regex]}   mỗi mẫu khớp mã của ít nhất một mục trong danh sách
  json_truong      {tep, duong, truong: [..], truong_hoac?: [[..]], khoa?, toi_thieu?}
                                                      mọi mục có đủ trường không rỗng (mỗi nhóm «hoặc» có ít nhất
                                                      một trường); không khai trường ⇒ mỗi mục không rỗng
  json_duong       {tep, duong}                       đường dẫn có và không rỗng
  json_so_toi_da   {tep, duong, toi_da}               giá trị số ≤ ngưỡng
  bien_the_tron_vong {}                               mọi biến thể ở `bien_the_thiet_ke.BIEN_THE` có kịch bản giả lập
                                                      trọn vòng (`gia_lap_bien_the_kho.kich_ban_kho()`)
  khung_cong       {}                                 khung «1 tối cao + 3–7 vận hành + hướng hoàn thiện» đủ G0–G10
  engine_khung     {}                                 mỗi engine «hướng hoàn thiện» có ánh xạ tới hàm thật
  ast_chuoi        {tep: [..], chuoi: [..]}           mỗi chuỗi là hằng ở dòng thi hành (không tính docstring) của tệp
  xu_ly_gia_dinh   {}                                 mọi cách xử lý giả định SAP khai được có bộ máy G6 chạy được
  phu_thuoc        {yeu_cau: [..]}                    trạng thái xấu nhất của các yêu cầu khác
Tệp mang tiền tố «goc:» đọc ở repo gốc (biến EBM_WORKSPACE_ROOT, mặc định thư mục cha) — vắng repo gốc ⇒ ⚪.

Mã thoát (khớp `ma_thoat` trong JSON, cùng quy ước các lớp của Governor): 1 còn mục HONG hoặc lỗi chung · 2 còn mục ⚪
hoặc sổ rỗng · 0 còn lại. Mục CHO_BAC_SI KHÔNG đổi mã thoát (không phải lỗi của hệ) — Governor chuyển nó thành việc 👤.
Ranh giới: chỉ đọc; không sửa sổ, không ghi lời duyệt, không ký. Lời duyệt chỉ ghi vào sổ khi bác sĩ nói trong chat.

Dùng:  python3 tools/yeu_cau_hoan_thien.py kiem [--json]
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parent.parent
TEP_SO = REPO / "config" / "yeu_cau_hoan_thien.json"
SCHEMA_SO = "ebm.yeu_cau_hoan_thien/1"
SCHEMA_KQ = "ebm.yeu_cau_hoan_thien_kq/1"

DAT, HONG, CHO, CHUA_DO = "DAT", "HONG", "CHO_BAC_SI", "KHONG_DO_DUOC"
# Thứ tự gộp «xấu nhất»: việc hệ > chưa đo được > chờ bác sĩ > đạt.
_HANG = {DAT: 0, CHO: 1, CHUA_DO: 2, HONG: 3}
_NHAN = {DAT: "🟢 đạt", HONG: "🤖 hệ còn việc", CHO: "👤 chờ bác sĩ duyệt", CHUA_DO: "⚪ chưa đo được"}

KetQua = Tuple[str, List[str]]


class _NgCanh:
    """Ngữ cảnh đo: gốc repo y khoa, gốc repo EBM (có thể vắng), bộ đệm trạng thái các yêu cầu đã đo."""

    def __init__(self, repo: Path, goc: Optional[Path], so: Dict[str, Any]) -> None:
        self.repo, self.goc, self.so = repo, goc, so
        self.da_do: Dict[str, str] = {}
        # Mã thẩm quyền (TQ-xx) của các yêu cầu CHO_BAC_SI đã đo — YC phụ thuộc kế thừa từ đây (12/12/2026).
        self.tq_do: Dict[str, List[str]] = {}
        # Dự thảo (đường dẫn tương đối) của các yêu cầu CHO_BAC_SI — để gói trình trên hòm việc trỏ tới đúng tệp.
        self.dt_do: Dict[str, List[str]] = {}


def goc_ebm(repo: Path = REPO) -> Optional[Path]:
    """Gốc repo EBM: EBM_WORKSPACE_ROOT, mặc định thư mục cha của repo y khoa; chỉ nhận khi có sync/ + tools/."""
    bien = os.environ.get("EBM_WORKSPACE_ROOT", "").strip()
    goc = Path(bien) if bien else repo.parent
    return goc if (goc / "sync").is_dir() and (goc / "tools").is_dir() else None


def _duong_tep(ng: _NgCanh, tep: str) -> Tuple[Optional[Path], str]:
    """Đổi chuỗi tệp của sổ thành đường dẫn thật; «goc:» khi vắng repo gốc ⇒ (None, lý do)."""
    if tep.startswith("goc:"):
        if ng.goc is None:
            return None, f"không thấy repo gốc để đọc {tep[4:]} (đặt EBM_WORKSPACE_ROOT)"
        return ng.goc / tep[4:], ""
    return ng.repo / tep, ""


def _doc_json(ng: _NgCanh, tep: str) -> Tuple[Any, Optional[KetQua]]:
    p, ly = _duong_tep(ng, tep)
    if p is None:
        return None, (CHUA_DO, [ly])
    if not p.is_file():
        return None, (HONG, [f"thiếu tệp {tep}"])
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except (OSError, ValueError) as e:
        return None, (CHUA_DO, [f"không đọc được {tep}: {type(e).__name__}"])


def _theo_duong(goc: Any, duong: str) -> Tuple[bool, Any]:
    """Đi theo đường dẫn chấm («nhip.tu_thi_cong», «chuan.0.ma»). Trả (có, giá trị)."""
    cur = goc
    for k in [x for x in str(duong or "").split(".") if x]:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        elif isinstance(cur, list) and k.isdigit() and int(k) < len(cur):
            cur = cur[int(k)]
        else:
            return False, None
    return True, cur


def _rong(v: Any) -> bool:
    return v is None or (isinstance(v, (str, list, dict, tuple)) and not (v.strip() if isinstance(v, str) else v))


def _ast(ng: _NgCanh, tep: str) -> Tuple[Optional[ast.AST], Optional[KetQua]]:
    p, ly = _duong_tep(ng, tep)
    if p is None:
        return None, (CHUA_DO, [ly])
    if not p.is_file():
        return None, (HONG, [f"thiếu tệp {tep}"])
    try:
        return ast.parse(p.read_text(encoding="utf-8")), None
    except (OSError, ValueError, SyntaxError) as e:
        return None, (CHUA_DO, [f"không phân tích được {tep}: {type(e).__name__}"])


def _ham_co(cay: ast.AST) -> set:
    return {n.name for n in ast.walk(cay) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


# ───────────────────────────────────────────────────────────────────────────── các loại phép đo
def do_ton_tai(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    thieu, chua = [], []
    for tep in pd.get("tep") or []:
        p, ly = _duong_tep(ng, str(tep))
        if p is None:
            chua.append(ly)
        elif not p.exists():
            thieu.append(str(tep))
    if not pd.get("tep"):
        return CHUA_DO, ["phép đo ton_tai không khai tệp nào"]
    if thieu:
        return HONG, [f"thiếu: {', '.join(thieu)}"]
    return (CHUA_DO, chua) if chua else (DAT, [])


def do_ham_ast(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    cay, loi = _ast(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    ham = [str(h) for h in pd.get("ham") or []]
    if not ham:
        return CHUA_DO, ["phép đo ham_ast không khai hàm nào"]
    thieu = [h for h in ham if h not in _ham_co(cay)]
    return (HONG, [f"{pd.get('tep')} chưa có hàm: {', '.join(thieu)}"]) if thieu else (DAT, [])


def do_lenh_con_ast(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    cay, loi = _ast(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    co = set()
    for n in ast.walk(cay):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "add_parser" and n.args
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            co.add(n.args[0].value)
    lenh = [str(x) for x in pd.get("lenh") or []]
    if not lenh:
        return CHUA_DO, ["phép đo lenh_con_ast không khai lệnh nào"]
    thieu = [x for x in lenh if x not in co]
    return (HONG, [f"{pd.get('tep')} chưa có lệnh con: {', '.join(thieu)}"]) if thieu else (DAT, [])


def do_json_co_ma(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    so, loi = _doc_json(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    co, ds = _theo_duong(so, str(pd.get("duong") or ""))
    if not co or not isinstance(ds, list):
        return HONG, [f"{pd.get('tep')} thiếu danh sách «{pd.get('duong')}»"]
    ma = [str(x.get(pd.get("khoa") or "ma")) for x in ds if isinstance(x, dict)]
    mau = [str(m) for m in pd.get("mau") or []]
    if not mau:
        return CHUA_DO, ["phép đo json_co_ma không khai mẫu nào"]
    thieu = [m for m in mau if not any(re.search(m, x) for x in ma)]
    return (HONG, [f"{pd.get('tep')} «{pd.get('duong')}» chưa có mục khớp: {', '.join(thieu)}"]) if thieu \
        else (DAT, [])


def do_json_truong(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    so, loi = _doc_json(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    co, chua_dung = _theo_duong(so, str(pd.get("duong") or ""))
    if not co or not isinstance(chua_dung, (dict, list)) or not chua_dung:
        return HONG, [f"{pd.get('tep')} thiếu hoặc rỗng «{pd.get('duong')}»"]
    loi_ds: List[str] = []
    if isinstance(chua_dung, dict):
        thieu_khoa = [str(k) for k in pd.get("khoa") or [] if k not in chua_dung]
        if thieu_khoa:
            loi_ds.append(f"thiếu khoá: {', '.join(thieu_khoa)}")
        thanh_vien = list(chua_dung.items())
    else:
        thanh_vien = [(str(i), x) for i, x in enumerate(chua_dung)]
    muc: List[Tuple[str, Any]] = []
    for ten, v in thanh_vien:
        if isinstance(v, list):
            muc += [(f"{ten}[{i}]", x) for i, x in enumerate(v)]
            if not v:
                loi_ds.append(f"{ten}: danh sách rỗng")
        else:
            muc.append((ten, v))
    truong = [str(t) for t in pd.get("truong") or []]
    hoac = [[str(t) for t in nhom] for nhom in pd.get("truong_hoac") or [] if isinstance(nhom, list) and nhom]
    for ten, x in muc:
        if not truong and not hoac:
            # Không khai trường ⇒ chỉ đòi mỗi mục (chuỗi hay mục có trường) không rỗng.
            if _rong(x):
                loi_ds.append(f"{ten}: rỗng")
            continue
        if not isinstance(x, dict):
            loi_ds.append(f"{ten}: không phải mục có trường")
            continue
        thieu = [t for t in truong if _rong(x.get(t))]
        thieu += ["/".join(nhom) for nhom in hoac if all(_rong(x.get(t)) for t in nhom)]
        if thieu:
            loi_ds.append(f"{x.get('ma') or ten}: thiếu {', '.join(thieu)}")
    toi_thieu = pd.get("toi_thieu")
    if isinstance(toi_thieu, int) and len(muc) < toi_thieu:
        loi_ds.append(f"có {len(muc)} mục, cần ≥ {toi_thieu}")
    return (HONG, loi_ds[:6] + ([f"… và {len(loi_ds) - 6} mục khác"] if len(loi_ds) > 6 else [])) if loi_ds \
        else (DAT, [])


def do_json_duong(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    so, loi = _doc_json(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    co, v = _theo_duong(so, str(pd.get("duong") or ""))
    return (DAT, []) if co and not _rong(v) else (HONG, [f"{pd.get('tep')} chưa có «{pd.get('duong')}»"])


def do_json_chua(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Giá trị CHUỖI tại «duong» phải chứa MỌI cụm trong «chua» (so sau chuẩn hoá NFC, phân biệt hoa thường).

    13/12/2026 (YC-25): đo CHỮ nguyên tắc đã sửa theo quyết định bác sĩ — `json_duong` chỉ hỏi «có giá trị không», không
    phân biệt chữ cũ với chữ mới. Giá trị không phải chuỗi hoặc thiếu ⇒ HONG; không khai cụm nào ⇒ ⚪."""
    so, loi = _doc_json(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    cum = [unicodedata.normalize("NFC", str(c)) for c in pd.get("chua") or [] if str(c)]
    if not cum:
        return CHUA_DO, ["phép đo json_chua không khai cụm nào"]
    co, v = _theo_duong(so, str(pd.get("duong") or ""))
    if not co or not isinstance(v, str):
        return HONG, [f"{pd.get('tep')} chưa có chuỗi «{pd.get('duong')}»"]
    v = unicodedata.normalize("NFC", v)
    thieu = [c for c in cum if c not in v]
    return (HONG, [f"«{pd.get('duong')}» chưa chứa «{'», «'.join(thieu)}»"]) if thieu else (DAT, [])


def do_json_so_toi_da(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    so, loi = _doc_json(ng, str(pd.get("tep") or ""))
    if loi:
        return loi
    co, v = _theo_duong(so, str(pd.get("duong") or ""))
    nguong = pd.get("toi_da")
    if not isinstance(nguong, (int, float)) or isinstance(nguong, bool):
        return CHUA_DO, ["phép đo json_so_toi_da không khai ngưỡng số"]
    if not co or not isinstance(v, (int, float)) or isinstance(v, bool):
        return HONG, [f"{pd.get('tep')} chưa ghi số «{pd.get('duong')}» — chưa đo được tốc độ, hệ phải ghi số đo"]
    return (DAT, [f"{v:g} ≤ {nguong:g}"]) if v <= nguong else (HONG, [f"{v:g} > ngưỡng {nguong:g}"])


def _chuoi_thi_hanh(cay: ast.AST) -> set:
    """Hằng chuỗi ở DÒNG THI HÀNH — bỏ docstring của mô-đun/lớp/hàm (chú thích trùng chuỗi không làm xanh giả)."""
    doc = set()
    for n in ast.walk(cay):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            dau = n.body[0]
            if isinstance(dau, ast.Expr) and isinstance(dau.value, ast.Constant) and isinstance(dau.value.value, str):
                doc.add(id(dau.value))
    return {n.value for n in ast.walk(cay)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc}


def do_ast_chuoi(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Mỗi chuỗi phải là hằng ở dòng thi hành của ÍT NHẤT một tệp trong danh sách (vd G7 đọc khoá «da_so_sanh»)."""
    tep_ds = [str(t) for t in pd.get("tep") or []]
    chuoi = [str(c) for c in pd.get("chuoi") or []]
    if not tep_ds or not chuoi:
        return CHUA_DO, ["phép đo ast_chuoi không khai tệp/chuỗi"]
    co: set = set()
    for tep in tep_ds:
        cay, loi = _ast(ng, tep)
        if loi:
            return loi
        co |= _chuoi_thi_hanh(cay)
    thieu = [c for c in chuoi if c not in co]
    return (HONG, [f"{' / '.join(tep_ds)} chưa dùng «{'», «'.join(thieu)}» ở dòng thi hành"]) if thieu else (DAT, [])


def do_xu_ly_gia_dinh(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Mọi cách xử lý vi phạm giả định mà SAP được khai (`gia_dinh_mo_hinh.XU_LY`) đều có bộ máy G6 chạy được."""
    try:
        xu_ly = _nap_cong_cu(ng, "gia_dinh_mo_hinh").XU_LY
    except Exception as e:  # noqa: BLE001
        return CHUA_DO, [f"không nạp được gia_dinh_mo_hinh: {type(e).__name__}"]
    chua = [f"{ma} ({v[0]})" for ma, v in xu_ly.items() if not (isinstance(v, tuple) and len(v) > 1 and v[1] is True)]
    if not xu_ly:
        return CHUA_DO, ["XU_LY rỗng"]
    return (HONG, [f"bộ máy G6 chưa chạy được cách xử lý SAP khai: {', '.join(chua)} — vi phạm giả định trên dữ "
                   "liệu thật sẽ bị chặn dù SAP đã khai cách xử lý"]) if chua else (DAT, [])


def _nap_cong_cu(ng: _NgCanh, ten: str) -> Any:
    """Nạp mô-đun trong tools/ của repo đang đo (không dựa vào sys.path của tiến trình gọi)."""
    import importlib.util  # noqa: PLC0415

    thu_muc = str(ng.repo / "tools")
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    spec = importlib.util.spec_from_file_location(f"_yc_{ten}", ng.repo / "tools" / f"{ten}.py")
    if spec is None or spec.loader is None:
        raise ImportError(ten)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: 22/12/2026 — ô số trong `gioi_han` đọc THẲNG từ mã. Sự cố: hai câu giới hạn (YC-06, YC-14) gõ tay «18 phương pháp …
#: (hop_dong_sap.NGOAI_PHAM_VI)» trong khi danh sách đã lên 34 từ 17/12/2026 (thêm loại 8–13/23) ⇒ hệ tự khai THIẾU
#: giới hạn của chính nó mà mục vẫn «đạt».
O_SO_NGOAI_PHAM_VI = "{so_ngoai_pham_vi}"
_SO_GO_TAY = re.compile(r"\d+\s+phương pháp")


def dien_gioi_han(ng: _NgCanh, chu: str) -> Tuple[str, str]:
    """(trạng thái, câu giới hạn đã điền số đo sống). Câu dẫn `NGOAI_PHAM_VI` mà gõ tay số ⇒ HỎNG (số sẽ cũ khi danh
    sách đổi); có ô số mà không đọc được danh sách ⇒ ⚪, không in số đoán; câu không dẫn danh sách ⇒ giữ nguyên."""
    if O_SO_NGOAI_PHAM_VI not in chu:
        if "NGOAI_PHAM_VI" in chu and _SO_GO_TAY.search(chu):
            return HONG, f"{chu} — số gõ tay, phải dùng ô {O_SO_NGOAI_PHAM_VI} để đọc từ mã"
        return DAT, chu
    try:
        so = len(_nap_cong_cu(ng, "hop_dong_sap").NGOAI_PHAM_VI)
    except Exception as e:  # noqa: BLE001 — không đọc được danh sách ⇒ chưa đo được, không đoán số
        return CHUA_DO, chu.replace(O_SO_NGOAI_PHAM_VI, "?") + f" — không đọc được danh sách: {type(e).__name__}"
    return DAT, chu.replace(O_SO_NGOAI_PHAM_VI, str(so))


def do_bien_the_tron_vong(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Biến thể có kịch bản trọn vòng ⇔ có kịch bản trong sổ giả lập khai `pi.G1.bien_the_thiet_ke.ma` = mã biến thể VÀ
    kịch bản đó nằm trong ma trận CI giả lập (`pd["ci"]`, mặc định `.github/workflows/gia-lap-16.yml` — nơi
    `kiem_gia_lap_16` chấm khoá gói G10 · 0 ô lỗi máy · chuẩn báo cáo đủ). 10/12/2026 (YC-06): chỉ «có kịch bản» thì
    chưa chứng minh kịch bản chạy đạt — đo ở chỗ giám khảo chấm, không ở chỗ khai."""
    try:
        bt = _nap_cong_cu(ng, "bien_the_thiet_ke").BIEN_THE
        kb = _nap_cong_cu(ng, "gia_lap_bien_the_kho").kich_ban_kho()
    except Exception as e:  # noqa: BLE001 — mọi lỗi nạp ⇒ chưa đo được, không bao giờ xanh
        return CHUA_DO, [f"không nạp được sổ biến thể/kịch bản: {type(e).__name__}"]
    if not bt:
        return CHUA_DO, ["sổ biến thể rỗng"]
    tep_ci = str(pd.get("ci") or ".github/workflows/gia-lap-16.yml")
    p, ly = _duong_tep(ng, tep_ci)
    if p is None:
        return CHUA_DO, [ly]
    if not p.is_file():
        return HONG, [f"thiếu ma trận CI giả lập {tep_ci} — không kịch bản nào được giám khảo chấm"]
    try:
        trong_ci = set(re.findall(r"\bkb:\s*([A-Za-z0-9_\-]+)", p.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError) as e:
        return CHUA_DO, [f"không đọc được {tep_ci}: {type(e).__name__}"]
    co, ngoai_ci = set(), set()
    for v in (kb or {}).values():
        ok, ma = _theo_duong(v, "pi.G1.bien_the_thiet_ke.ma")
        if ok and isinstance(ma, str):
            (co if str((v or {}).get("id_test") or "") in trong_ci else ngoai_ci).add(ma)
    thieu = sorted(set(bt) - co)
    if thieu:
        ngoai = sorted((ngoai_ci - co) & set(thieu))
        return HONG, [f"{len(bt) - len(thieu)}/{len(bt)} biến thể có kịch bản trọn vòng chạy trong CI; thiếu: "
                      f"{', '.join(thieu)}" + (f" (có kịch bản nhưng chưa vào CI: {', '.join(ngoai)})" if ngoai
                                                else "")]
    return DAT, [f"{len(bt)}/{len(bt)} biến thể có kịch bản trọn vòng chạy trong CI"]


def do_khung_cong(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Khung cổng của bác sĩ: mỗi cổng G0–G10 có `toi_cao` (một câu), `van_hanh` 3–7 mã nguyên tắc CÓ THẬT của cổng
    đó, `huong_hoan_thien` không rỗng; kèm `anh_xa_khung_bac_si` phủ G1–G10 của khung bác sĩ."""
    so, loi = _doc_json(ng, str(pd.get("tep") or "config/nguyen_tac_cong.json"))
    if loi:
        return loi
    cong = so.get("cong") if isinstance(so, dict) else None
    khung = so.get("khung_cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict) or not cong:
        return CHUA_DO, ["nguyen_tac_cong.json thiếu «cong»"]
    if not isinstance(khung, dict) or not khung:
        return HONG, ["chưa có «khung_cong» (nguyên tắc tối cao · vận hành · hướng hoàn thiện) cho cổng nào"]
    loi_ds: List[str] = []
    for g in sorted(cong, key=lambda x: int(x[1:]) if x[1:].isdigit() else 99):
        k = khung.get(g)
        if not isinstance(k, dict):
            loi_ds.append(f"{g}: chưa có khung")
            continue
        ma_cong = {str(x.get("ma")) for x in cong.get(g) or [] if isinstance(x, dict)}
        vh = k.get("van_hanh")
        if _rong(k.get("toi_cao")) or not isinstance(k.get("toi_cao"), str):
            loi_ds.append(f"{g}: thiếu nguyên tắc tối cao")
        if not isinstance(vh, list) or not 3 <= len(vh) <= 7:
            loi_ds.append(f"{g}: nguyên tắc vận hành phải 3–7 mục")
        elif any(str(x) not in ma_cong for x in vh):
            loi_ds.append(f"{g}: mã vận hành không có trong cổng: "
                          + ", ".join(str(x) for x in vh if str(x) not in ma_cong))
        if not isinstance(k.get("huong_hoan_thien"), list) or not k.get("huong_hoan_thien"):
            loi_ds.append(f"{g}: thiếu hướng hoàn thiện")
    ax = so.get("anh_xa_khung_bac_si")
    thieu_ax = [f"G{i}" for i in range(1, 11) if not isinstance(ax, dict) or _rong(ax.get(f"G{i}"))]
    if thieu_ax:
        loi_ds.append(f"chưa ánh xạ cổng khung bác sĩ → cổng hệ: {', '.join(thieu_ax)}")
    return (HONG, loi_ds[:6] + ([f"… và {len(loi_ds) - 6} mục khác"] if len(loi_ds) > 6 else [])) if loi_ds \
        else (DAT, [f"{len(cong)} cổng đủ khung"])


def do_engine_khung(ng: _NgCanh, pd: Dict[str, Any]) -> KetQua:
    """Mỗi engine «hướng hoàn thiện» trong sổ (`engine`) phải có trạng thái CO, ánh xạ tới hàm thật (AST) và ít nhất một
    tệp test có thật. MOT_PHAN/CHUA ⇒ việc hệ (in kèm `thieu`). Ánh xạ của MỌI engine — kể cả mục một phần — đều được
    kiểm: hàm đã ghi mà không còn ⇒ việc hệ (sổ không được mục ruỗng theo mã)."""
    ds = ng.so.get("engine")
    if not isinstance(ds, list) or not ds:
        return CHUA_DO, ["sổ chưa khai danh sách engine"]
    loi_ds: List[str] = []
    chua_do: List[str] = []
    cache: Dict[str, Any] = {}
    dem = {"CO": 0, "MOT_PHAN": 0, "CHUA": 0}
    for e in ds:
        if not isinstance(e, dict):
            loi_ds.append("mục engine không phải object")
            continue
        ten = f"{e.get('cong_khung', '?')} {e.get('ten', '?')}"
        tt = e.get("trang_thai")
        if tt not in dem:
            loi_ds.append(f"{ten}: trạng thái lạ {tt!r} (chỉ CO/MOT_PHAN/CHUA)")
            continue
        dem[tt] += 1
        anh_xa = e.get("anh_xa") or []
        if tt == "CO" and not anh_xa:
            loi_ds.append(f"{ten}: khai CO mà không có ánh xạ tệp::hàm")
        for ax in anh_xa:
            tep, ham = str((ax or {}).get("tep") or ""), str((ax or {}).get("ham") or "")
            if not tep or not ham:
                loi_ds.append(f"{ten}: ánh xạ thiếu tệp hoặc hàm")
                continue
            if tep not in cache:
                cache[tep] = _ast(ng, tep)
            cay, loi = cache[tep]
            if loi:
                (chua_do if loi[0] == CHUA_DO else loi_ds).append(f"{ten}: {loi[1][0]}")
            elif ham not in _ham_co(cay):
                loi_ds.append(f"{ten}: ánh xạ gãy — {tep} không còn hàm {ham}")
        if tt == "CO":
            test = [t for t in (e.get("test") or []) if isinstance(t, str) and t]
            if not test:
                loi_ds.append(f"{ten}: khai CO mà không có tệp test")
            for t in test:
                if not (ng.repo / t).is_file():
                    loi_ds.append(f"{ten}: tệp test không tồn tại — {t}")
        else:
            thieu = str(e.get("thieu") or "").strip()
            loi_ds.append(f"{ten}: {'một phần' if tt == 'MOT_PHAN' else 'chưa có'}" + (f" — {thieu}" if thieu else ""))
    tom = f"{dem['CO']} có · {dem['MOT_PHAN']} một phần · {dem['CHUA']} chưa có / {len(ds)} engine"
    if loi_ds:
        # Dòng đầu gọn cho hòm việc; các điểm sau điểm thứ 6 vẫn in ở dòng riêng — không điểm nào bị giấu.
        return HONG, [f"{tom}; {len(loi_ds)} điểm chưa đạt: " + "; ".join(loi_ds[:6])
                      + (f"; … và {len(loi_ds) - 6} điểm khác (dòng dưới)" if len(loi_ds) > 6 else "")] + loi_ds[6:]
    if chua_do:
        return CHUA_DO, chua_do[:4]
    return DAT, [f"{tom} — mọi engine có hàm thực thi và test"]


_PHEP_DO: Dict[str, Callable[[_NgCanh, Dict[str, Any]], KetQua]] = {
    "ton_tai": do_ton_tai,
    "ham_ast": do_ham_ast,
    "lenh_con_ast": do_lenh_con_ast,
    "json_co_ma": do_json_co_ma,
    "json_truong": do_json_truong,
    "json_duong": do_json_duong,
    "json_so_toi_da": do_json_so_toi_da,
    "json_chua": do_json_chua,
    "bien_the_tron_vong": do_bien_the_tron_vong,
    "khung_cong": do_khung_cong,
    "engine_khung": do_engine_khung,
    "ast_chuoi": do_ast_chuoi,
    "xu_ly_gia_dinh": do_xu_ly_gia_dinh,
}


# ───────────────────────────────────────────────────────────────────────────── gộp trạng thái một yêu cầu
# Mã thẩm quyền trong danh mục đóng của nguyên tắc duyệt (repo gốc `sync/nguyen-tac-duyet.json`); khoá
# `duyet.tham_quyen` của sổ có thể kèm chú thích («TQ-11 (KNT-03 đang khoá)») nên chỉ lấy đúng mã.
_MA_TQ = re.compile(r"\bTQ-\d{2}\b")


def ma_tham_quyen(chu: Any) -> List[str]:
    """Các mã TQ-xx (không trùng, giữ thứ tự) trong một chuỗi khai thẩm quyền; không phải chuỗi ⇒ []."""
    if not isinstance(chu, str):
        return []
    ra: List[str] = []
    for m in _MA_TQ.findall(chu):
        if m not in ra:
            ra.append(m)
    return ra


def _du_thao_tuong_doi(ng: _NgCanh, mau: str, tep: str) -> str:
    """Đường dẫn dự thảo tương đối (posix): «goc:» ⇒ so với repo gốc, còn lại ⇒ so với repo y khoa."""
    goc = ng.goc if mau.startswith("goc:") and ng.goc is not None else ng.repo
    try:
        return Path(tep).relative_to(goc).as_posix()
    except ValueError:
        return Path(tep).as_posix()


def _xau_nhat(ds: List[str]) -> str:
    return max(ds, key=lambda t: _HANG.get(t, _HANG[CHUA_DO])) if ds else CHUA_DO


def _co_du_thao(ng: _NgCanh, mau: str) -> List[str]:
    if mau.startswith("goc:"):
        if ng.goc is None:
            return []
        return sorted(glob.glob(str(ng.goc / mau[4:])))
    return sorted(glob.glob(str(ng.repo / mau)))


def do_mot_yeu_cau(ng: _NgCanh, yc: Dict[str, Any], dang_do: Optional[set] = None,
                   hom_nay: Optional[dt.date] = None) -> Dict[str, Any]:
    """Đo MỘT yêu cầu: chạy mọi phép đo, gộp xấu nhất, rồi xét khoá `duyet` (việc cần lời bác sĩ)."""
    ma = str(yc.get("ma") or "?")
    dang_do = set(dang_do or ()) | {ma}
    tt_ds: List[str] = []
    chi_tiet: List[str] = []
    tq: List[str] = []  # thẩm quyền kế thừa từ yêu cầu phụ thuộc đang chờ bác sĩ
    du: List[str] = []  # dự thảo kế thừa từ yêu cầu phụ thuộc đang chờ bác sĩ
    phep = yc.get("phep_do")
    if not isinstance(phep, list) or not phep:
        tt_ds.append(CHUA_DO)
        chi_tiet.append("yêu cầu chưa khai phép đo nào")
    for pd in phep or []:
        loai = str((pd or {}).get("loai") or "") if isinstance(pd, dict) else ""
        if loai == "phu_thuoc":
            for dep in pd.get("yeu_cau") or []:
                dep = str(dep)
                if dep in dang_do:
                    tt_ds.append(CHUA_DO)
                    chi_tiet.append(f"phụ thuộc vòng tới {dep}")
                    continue
                if dep not in ng.da_do:
                    goc_dep = next((x for x in ng.so.get("yeu_cau") or [] if isinstance(x, dict)
                                    and str(x.get("ma")) == dep), None)
                    ng.da_do[dep] = (do_mot_yeu_cau(ng, goc_dep, dang_do, hom_nay)["trang_thai"] if goc_dep
                                     else CHUA_DO)
                tt_ds.append(ng.da_do[dep])
                if ng.da_do[dep] == CHO:
                    tq += [m for m in ng.tq_do.get(dep, []) if m not in tq]
                    du += [t for t in ng.dt_do.get(dep, []) if t not in du]
                if ng.da_do[dep] != DAT:
                    chi_tiet.append(f"phụ thuộc {dep}: {_NHAN.get(ng.da_do[dep], ng.da_do[dep])}")
            continue
        ham = _PHEP_DO.get(loai)
        if ham is None:
            tt_ds.append(CHUA_DO)
            chi_tiet.append(f"loại phép đo lạ «{loai}»")
            continue
        try:
            tt, ct = ham(ng, pd)
        except Exception as e:  # noqa: BLE001 — phép đo hỏng ⇒ ⚪, không bao giờ xanh
            tt, ct = CHUA_DO, [f"phép đo {loai} lỗi: {type(e).__name__}"]
        tt_ds.append(tt)
        chi_tiet += [c for c in ct if c]
    tt = _xau_nhat(tt_ds)
    duyet = yc.get("duyet") if isinstance(yc.get("duyet"), dict) else None
    qd = duyet.get("quyet_dinh") if duyet and isinstance(duyet.get("quyet_dinh"), dict) else None
    if tt == HONG and qd and qd.get("ket") in ("khong_lam", "hoan") and not _rong(qd.get("loi_bac_si")):
        # Bác sĩ đã quyết KHÔNG làm (hoặc hoãn tới một ngày) — đóng theo quyết định, ghi rõ, không giả là «đã xây».
        den = str(qd.get("den_ngay") or "")
        if qd["ket"] == "khong_lam" or (den and (hom_nay or dt.date.today()).isoformat() < den):
            tt = DAT
            chi_tiet.insert(0, f"đóng theo quyết định bác sĩ {qd.get('ngay', '?')} "
                               f"({'không làm' if qd['ket'] == 'khong_lam' else 'hoãn tới ' + den}) — chưa xây")
    if tt == HONG and duyet:
        da_duyet = duyet.get("da_duyet") if isinstance(duyet.get("da_duyet"), dict) else None
        tep = _co_du_thao(ng, str(duyet.get("du_thao") or "")) if duyet.get("du_thao") else []
        if da_duyet:
            chi_tiet.insert(0, f"bác sĩ đã duyệt {da_duyet.get('ngay', '?')} — hệ áp ngay")
        elif tep:
            tt = CHO
            tq += [m for m in ma_tham_quyen(duyet.get("tham_quyen")) if m not in tq]
            moi_nhat = _du_thao_tuong_doi(ng, str(duyet.get("du_thao")), tep[-1])
            du += [moi_nhat] if moi_nhat not in du else []
            chi_tiet.insert(0, f"dự thảo + gói 8 thành phần đã soạn ({Path(tep[-1]).name}); chờ lời duyệt nguyên văn"
                               + (f" — thẩm quyền {duyet['tham_quyen']}" if duyet.get("tham_quyen") else ""))
        else:
            chi_tiet.insert(0, "chưa có dự thảo + gói 8 thành phần (NTD-00) — hệ soạn trước khi trình bác sĩ")
    if tt == DAT and yc.get("gioi_han"):
        tt, cau = dien_gioi_han(ng, str(yc["gioi_han"]))
        chi_tiet.append(f"giới hạn: {cau}")
    ng.da_do[ma] = tt
    ng.tq_do[ma] = tq if tt == CHO else []
    ng.dt_do[ma] = du if tt == CHO else []
    kq = {"ma": ma, "ten": str(yc.get("ten") or ""), "trang_thai": tt, "chi_tiet": chi_tiet,
          "lenh": str(yc.get("lenh") or "python3 tools/yeu_cau_hoan_thien.py kiem")}
    if tt == CHO:
        # 12/12/2026: mục chờ bác sĩ mang mã thẩm quyền của nó (hoặc kế thừa từ mục phụ thuộc) để hòm việc ở repo gốc
        # xếp đúng loại NTD-01 — trước đó bộ phân loại chỉ dò chữ của dòng governor (không có mã) nên gắn nhầm
        # «ngoài danh mục thẩm quyền» cho YC-05/10/12/15/16/19C (TQ-11). Rỗng ⇒ sổ chưa khai thẩm quyền.
        kq["tham_quyen"] = list(tq)
        kq["du_thao"] = list(du)  # bản dự thảo mới nhất của mục (và của mục phụ thuộc đang chờ)
    if yc.get("viec") is not None:
        kq["viec"] = yc["viec"]
    return kq


def kiem(repo: Path = REPO, *, so: Any = None, goc: Any = "tu_dong",
         hom_nay: Optional[dt.date] = None) -> Dict[str, Any]:
    """Đo mọi yêu cầu trong sổ. Trả JSON đúng khuôn lớp Governor (`yeu_cau` + `ma_thoat`)."""
    hom_nay = hom_nay or dt.date.today()
    loi_chung: List[str] = []
    if so is None:
        try:
            so = json.loads((repo / "config" / "yeu_cau_hoan_thien.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            ly = f"không đọc được sổ yêu cầu: {type(e).__name__}"
            return {"schema": SCHEMA_KQ, "ngay": hom_nay.isoformat(), "yeu_cau": [], "tong": {}, "loi_chung": [],
                    "chua_doc_duoc": ly, "ma_thoat": 2}
    if not isinstance(so, dict) or so.get("schema") != SCHEMA_SO or not isinstance(so.get("yeu_cau"), list):
        loi_chung.append(f"sổ yêu cầu sai khuôn (cần schema {SCHEMA_SO} + danh sách yeu_cau)")
        so = {"yeu_cau": []}
    ng = _NgCanh(repo, goc_ebm(repo) if goc == "tu_dong" else goc, so)
    ma_thay: Dict[str, int] = {}
    ds: List[Dict[str, Any]] = []
    for yc in so["yeu_cau"]:
        if not isinstance(yc, dict) or not yc.get("ma"):
            loi_chung.append("mục yêu cầu không có mã")
            continue
        ma_thay[str(yc["ma"])] = ma_thay.get(str(yc["ma"]), 0) + 1
        if ma_thay[str(yc["ma"])] > 1:
            loi_chung.append(f"mã yêu cầu trùng: {yc['ma']}")
            continue
        if _rong(yc.get("loi_bac_si")):
            loi_chung.append(f"{yc['ma']}: thiếu lời bác sĩ nguyên văn")
        ds.append(do_mot_yeu_cau(ng, yc, hom_nay=hom_nay))
    tong = {t: sum(1 for x in ds if x["trang_thai"] == t) for t in (DAT, HONG, CHO, CHUA_DO)}
    ma = 1 if (tong[HONG] or loi_chung) else (2 if (tong[CHUA_DO] or not ds) else 0)
    return {"schema": SCHEMA_KQ, "ngay": hom_nay.isoformat(), "yeu_cau": ds, "tong": tong, "loi_chung": loi_chung,
            "ma_thoat": ma}


def bao_cao_md(kq: Dict[str, Any]) -> str:
    t = kq.get("tong") or {}
    d = ["# Yêu cầu hoàn thiện của bác sĩ — đo máy", "",
         f"🟢 {t.get(DAT, 0)} đạt · 🤖 {t.get(HONG, 0)} hệ còn việc · 👤 {t.get(CHO, 0)} chờ bác sĩ duyệt · "
         f"⚪ {t.get(CHUA_DO, 0)} chưa đo được", ""]
    if kq.get("chua_doc_duoc"):
        d.append(f"⚪ {kq['chua_doc_duoc']}")
    for x in kq.get("loi_chung") or []:
        d.append(f"🤖 {x}")
    for x in kq.get("yeu_cau") or []:
        viec = f" (việc {x['viec']})" if x.get("viec") is not None else ""
        d.append(f"- **{x['ma']}** {x['ten']}{viec} — {_NHAN.get(x['trang_thai'], x['trang_thai'])}")
        for c in x.get("chi_tiet") or []:
            d.append(f"  - {c}")
    d += ["", f"Mã thoát {kq.get('ma_thoat')}. Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Yêu cầu hoàn thiện của bác sĩ — đo máy từng yêu cầu (chỉ đọc)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    kq = kiem()
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else bao_cao_md(kq))
    return kq["ma_thoat"]


if __name__ == "__main__":
    sys.exit(main())
