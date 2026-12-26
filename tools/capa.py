#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAPA — HÀNH ĐỘNG KHẮC PHỤC VÀ PHÒNG NGỪA cho hệ nghiên cứu (30/11/2026).

VÌ SAO CÓ. Mười nguyên tắc giải quyết vấn đề của bác sĩ (30/11/2026) có năm nguyên tắc mới là LUẬT VĂN BẢN, chưa có
phép đo máy: (3) minh bạch · (4) nguyên nhân gốc · (5) hiệu chỉnh + phòng tái diễn · (6) đánh giá lại sau sửa ·
(10) cải tiến liên tục. CAPA biến năm nguyên tắc đó thành ĐIỀU KIỆN CHUYỂN TRẠNG THÁI máy kiểm — một vấn đề không
thể «đóng» khi chưa đi đủ các bước (ICH E6(R3) 2025: sai lệch quan trọng ⇒ phân tích nguyên nhân gốc + CAPA; ICH
Q10 2008 §3.2.2; ISO 9001:2015 §10.2).

VÒNG ĐỜI (mỗi bước chỉ mở khi bước trước đạt — đúng «nguyên tắc tổng»):
  MO                     vấn đề + căn cứ kiểm được + phạm vi + mức độ                  (nguyên tắc 1 bằng chứng, 3)
                           + CAPA đề tài: `loai_van_de` thuộc danh mục VD-xx (01/12/2026,
                           `nguyen_tac_van_de.py`); loại an toàn ⇒ hiệu chỉnh tức thì NGAY  (2)
  DA_PHAN_TICH           + nguyên nhân gốc (5 tại sao ≥ 3 tầng / xương cá) + đánh giá ảnh hưởng
                           (người tham gia · dữ liệu · kết quả · khâu phải mở lại)       (2 quyền lợi trước, 4)
                           khâu mở lại không gồm khâu gốc của loại ⇒ phải có ly_do_khac_khau_goc
                           + CAPA đề tài: danh sách khâu bị ảnh hưởng do MÁY tính (`tac-dong`, phan_tich_tac_dong.py),
                           còn mới, phủ mọi khâu đã khoá bị kéo theo (mở lại hoặc ly_do_khong_mo) — 03/12/2026
  DANG_KHAC_PHUC         + khắc phục tại NGUỒN (khâu cổng) + phòng tái diễn             (5)
  CHO_DANH_GIA_HIEU_LUC  mọi khắc phục xong có bằng chứng; ≥ 1 phòng tái diễn là CHỐT MÁY (hoặc lý do vì sao
                           không thể) — xong cả                                          (5, 7 kiểm soát thay đổi)
  DONG                   lượt CHẠY LẠI chốt (lệnh thật, mã thoát 0) SAU khi vào chờ đánh giá; bài học cho kho tri
                           thức; khâu đã mở khoá vì CAPA này đã khoá lại; CAPA nghiêm trọng của đề tài cần PI xác
                           nhận (gói ký — agent KHÔNG chạy `xac-nhan-pi`)                (6, 10)
  HUY                    kèm lý do (vd trùng CAPA khác)
Mọi thay đổi ghi vào vết kiểm toán (`vet_kiem_toan.py`) kèm băm bản ghi ⇒ sửa tay tệp CAPA ngoài công cụ bị phát hiện.

Lưu: `<qms>/CAPA/<mã>.json` — đề tài: `exports/<mã>/qms/`; hệ thống (lỗi công cụ/agent/doctrine): `<repo>/qms/`.
Hạn xử lý mặc định do MÁY đặt (nghiêm trọng 7 ngày · chính 30 · nhỏ 90) — bác sĩ chỉnh qua `cap-nhat`.

Lệnh (mọi lệnh ghi cần --vai/--ma của tác nhân; nội dung có cấu trúc đưa qua --tu-tep <json>):
  python3 tools/capa.py mo        (--study <mã> | --he-thong) --tu-tep moi.json --vai agent --ma dieu-phoi-g4
  python3 tools/capa.py cap-nhat  <MÃ> (--study|--he-thong) --tu-tep sua.json --vai … --ma …
  python3 tools/capa.py tac-dong  <MÃ> --study <mã> --vai … --ma … [--chay-thu]  # danh sách khâu bị ảnh hưởng
  python3 tools/capa.py chuyen    <MÃ> (--study|--he-thong) --sang DA_PHAN_TICH --vai … --ma … [--ly-do "…"]
  python3 tools/capa.py danh-gia  <MÃ> (--study|--he-thong) --vai … --ma … \
      --lenh "python3 tools/g4_quality_gate.py --study X --no-write"
  python3 tools/capa.py dong      <MÃ> (--study|--he-thong) --vai … --ma …
  python3 tools/capa.py xac-nhan-pi <MÃ> --study <mã> --ma-pi <mã-PI>     # CHỈ PI tự gõ, có câu xác nhận
  python3 tools/capa.py huy       <MÃ> (--study|--he-thong) --ly-do "…" --vai … --ma …
  python3 tools/capa.py ds        (--study|--he-thong) [--mo]
  python3 tools/capa.py xem       <MÃ> (--study|--he-thong)
  python3 tools/capa.py kiem      (--study|--he-thong) [--hom-nay YYYY-MM-DD]   # mã 1 khi có lỗi đỏ
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import re
import shlex
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nguyen_tac_van_de as NVD  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

SCHEMA = "capa/v1"
THU_MUC = "CAPA"
TRANG_THAI = ("MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC", "CHO_DANH_GIA_HIEU_LUC", "DONG", "HUY")
THU_TU = {t: i for i, t in enumerate(TRANG_THAI[:5])}
MUC_DO = ("nghiem_trong", "chinh", "nho")
HAN_MAC_DINH = {"nghiem_trong": 7, "chinh": 30, "nho": 90}
NGUON = ("chot_may", "hoi_dong", "nguoi", "kiem_toan", "su_co", "rui_ro")
LOAI_PHAM_VI = ("de_tai", "he_thong")
LOAI_CAN_CU = ("tep", "tieu_chi", "lenh", "pmid", "doi", "commit", "pr", "su_kien")
PHUONG_PHAP = ("5_tai_sao", "xuong_ca", "khac")
LOAI_PHONG_NGUA = ("chot_may", "quy_trinh", "day_agent")
TOI_THIEU_TAI_SAO = 3
TRUONG_SUA_DUOC = ("van_de", "anh_huong", "hieu_chinh_tuc_thi", "nguyen_nhan_goc", "khac_phuc", "phong_ngua",
                   "bai_hoc", "han_xu_ly", "muc_do", "pham_vi", "loai_van_de", "ly_do_khac_khau_goc")
_MA_RE = re.compile(r"^CAPA-\d{8}-\d{2}$")
CAU_XAC_NHAN_PI = "TOI LA PI VA XAC NHAN {ma}"


# ─────────────────────────────────────────────────────────────────────────────────────────── đường dẫn & đọc/ghi
def thu_muc_capa(qms_dir: Path) -> Path:
    return Path(qms_dir) / THU_MUC


def tep_capa(qms_dir: Path, ma: str) -> Path:
    if not _MA_RE.match(ma):
        raise ValueError(f"mã CAPA không hợp lệ: {ma!r} (dạng CAPA-YYYYMMDD-NN)")
    return thu_muc_capa(qms_dir) / f"{ma}.json"


def doc_capa(qms_dir: Path, ma: str) -> Dict[str, Any]:
    p = tep_capa(qms_dir, ma)
    if not p.is_file():
        raise ValueError(f"không có {ma} ở {thu_muc_capa(qms_dir).as_posix()}")
    return Q.doc_json(p)


def ds_capa(qms_dir: Path) -> List[Dict[str, Any]]:
    d = thu_muc_capa(qms_dir)
    if not d.is_dir():
        return []
    ra = []
    for p in sorted(d.glob("CAPA-*.json")):
        try:
            ra.append(Q.doc_json(p))
        except ValueError:
            ra.append({"ma": p.stem, "_hong": True})
    return ra


def _ma_moi(qms_dir: Path, ngay: str) -> str:
    goc = f"CAPA-{ngay.replace('-', '')}-"
    da = [p.stem for p in thu_muc_capa(qms_dir).glob(f"{goc}*.json")] if thu_muc_capa(qms_dir).is_dir() else []
    n = max([int(x[-2:]) for x in da] or [0]) + 1
    if n > 99:
        raise ValueError("quá 99 CAPA trong một ngày ở cùng phạm vi")
    return f"{goc}{n:02d}"


def _luu(qms_dir: Path, capa: Dict[str, Any], loai: str, tac_nhan: Dict[str, str], ly_do: str,
         them: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Ghi bản ghi + sự kiện vết kiểm toán mang băm bản ghi (thứ tự: kiểm sổ → ghi tệp → ghi sự kiện)."""
    ok, loi, _ = V.kiem_chuoi(qms_dir)
    if not ok:
        raise ValueError(f"vết kiểm toán đang hỏng ({loi[0]}) — dừng, không ghi CAPA")
    Q.ghi_json(tep_capa(qms_dir, capa["ma"]), capa)
    ct = {"bam_ban_ghi": Q.bam(capa), "trang_thai": capa["trang_thai"]}
    ct.update(them or {})
    return V.ghi_su_kien(qms_dir, loai, capa["ma"], tac_nhan, ly_do, ct)


# ─────────────────────────────────────────────────────────────────────────────────────────── kiểm nội dung
def _kiem_can_cu(ds: Any, nhan: str) -> List[str]:
    if not isinstance(ds, list) or not ds:
        return [f"{nhan}: cần ≥ 1 căn cứ kiểm được"]
    loi = []
    for i, c in enumerate(ds, 1):
        if not isinstance(c, dict) or c.get("loai") not in LOAI_CAN_CU or not Q.co_noi_dung(c.get("gia_tri")):
            loi.append(f"{nhan} #{i}: căn cứ phải là {{loai ∈ {LOAI_CAN_CU}, gia_tri}}")
    return loi


def _kiem_pham_vi(pv: Any) -> List[str]:
    if not isinstance(pv, dict) or pv.get("loai") not in LOAI_PHAM_VI:
        return [f"pham_vi.loai phải thuộc {LOAI_PHAM_VI}"]
    loi = []
    if pv["loai"] == "de_tai" and not Q.ma_de_tai_hop_le(pv.get("study")):
        loi.append("CAPA đề tài cần pham_vi.study hợp lệ")
    for g in pv.get("cong") or []:
        if g not in Q.CONG:
            loi.append(f"pham_vi.cong có mã lạ {g!r}")
    for k in ("cong", "agent", "cong_cu", "nguyen_tac", "rui_ro"):
        if k in pv and not isinstance(pv[k], list):
            loi.append(f"pham_vi.{k} phải là danh sách")
    if isinstance(pv.get("nguyen_tac"), list) and pv["nguyen_tac"]:
        import nguyen_tac_cong as NTC  # noqa: PLC0415 — mã nguyên tắc: nguồn duy nhất config/nguyen_tac_cong.json

        d = NTC.doc()
        hop_le = set(NTC.tat_ca_ma(d)) | set(d["nguyen_tac_chung"])
        la = [m for m in pv["nguyen_tac"] if m not in hop_le]
        if la:
            loi.append(f"pham_vi.nguyen_tac có mã lạ {la} — dùng NTC-GN-k / NTC-XN / mã nguyên tắc chung")
    if not any(pv.get(k) for k in ("cong", "agent", "cong_cu", "nguyen_tac")):
        loi.append("pham_vi cần chỉ rõ ≥ 1 cổng/agent/công cụ/nguyên tắc bị ảnh hưởng")
    return loi


def _loai_van_de(capa: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """CAPA ĐỀ TÀI phải mang `loai_van_de` thuộc danh mục `config/loai_van_de_nghien_cuu.json` (01/12/2026 — bác sĩ:
    «nguyên tắc chuẩn mực cho ... từng vấn đề»). Danh mục hỏng ⇒ không mở được (fail-closed), không đoán loại."""
    if (capa.get("pham_vi") or {}).get("loai") != "de_tai":
        return None, []
    ma = capa.get("loai_van_de")
    try:
        loai = NVD.tra_loai(ma)
    except NVD.KhongDocDuoc as e:
        return None, [f"không đọc được danh mục loại vấn đề — không phân loại được CAPA: {e}"]
    if loai is None:
        return None, [f"loai_van_de ∈ danh mục VD-xx (đang {ma!r}) — gợi ý: python3 tools/nguyen_tac_van_de.py "
                      "van-de tra \"<mô tả>\"; khung nhập: van-de mau-capa <VD-xx> --study <mã>"]
    return loai, []


# ─────────────────────────────────────────────────────────────────────────────────────────── tác động khâu (bước 3)
# Bác sĩ duyệt 03/12/2026 (bước 3/4): «Khi bác sĩ ra quyết định mới chạm tới khâu đã khoá: gói trình phải kèm đủ danh
# sách các khâu bị ảnh hưởng (lấy từ `phan_tich_tac_dong.py`). Thiếu danh sách đó thì máy chặn.»
# Lỗ hổng đo được trước khi vá: `anh_huong.khau_phai_mo_lai` là danh sách NGƯỜI/AGENT tự gõ — không gì đối chiếu nó với
# khâu đã khoá thật bị kéo theo; CAPA ở MO (chưa phân tích) đã mở khoá được từng khâu (`so_khoa.CAPA_MO_DUOC`).
# Vá: danh sách tác động do MÁY tính (`anh_huong.tac_dong`, chỉ ghi bằng lệnh `tac-dong`, không qua `cap-nhat`) và phải
# (1) có mặt, đo được, đúng khuôn, băm tự khớp; (2) còn MỚI — gốc hiện tại đã được phân tích, và tính lại lúc
# chuyển trạng thái/mở khoá ra cùng băm; (3) PHỦ — mọi khâu đã khoá bị kéo theo nằm trong `khau_phai_mo_lai` hoặc có
# lý do không mở (`anh_huong.ly_do_khong_mo[GN]`). Áp cho CAPA ĐỀ TÀI chưa đóng: bản ghi đã DONG là lịch sử bất biến
# (P-13) — sau luật này không bản ghi nào tới được DONG mà không qua kiểm (`dong` gọi `thieu_de_dat(…, "DONG")`).
NGUON_TAC_DONG = "phan_tich_tac_dong.py"
_THU_TU_QH = {"goc": 0, "ha_nguon": 1, "chua_thong_so": 2}
TinhTacDong = Callable[[Dict[str, Any], Path], Dict[str, Any]]


def _mien_tac_dong(capa: Dict[str, Any]) -> bool:
    """CAPA hệ thống (không có khâu của đề tài) hoặc bản ghi đã ĐÓNG (lịch sử bất biến) ⇒ không áp luật tác động."""
    return (capa.get("pham_vi") or {}).get("loai") != "de_tai" or capa.get("trang_thai") == "DONG"


def goc_tac_dong(capa: Dict[str, Any]) -> List[str]:
    """Các khâu GỐC của quyết định = cổng trong phạm vi ∪ khâu nguồn của mọi hành động khắc phục (theo thứ tự cổng)."""
    tap = set((capa.get("pham_vi") or {}).get("cong") or [])
    tap |= {(h or {}).get("khau") for h in capa.get("khac_phuc") or [] if isinstance(h, dict)}
    return [g for g in Q.CONG if g in tap]


# ── CAPA ĐANG MỞ CÓ CÒN CHẶN MỘT KHÂU KHÔNG (13/12/2026, đề xuất TQ-11 — CHỜ BÁC SĨ DUYỆT) ──────────────────────────
# Câu chữ nguyên tắc NTC-XN đã duyệt: «không còn … CAPA mở ẢNH HƯỞNG TỚI KHÂU ĐÓ». Khắc phục ở khâu K chỉ có thể đổi
# nội dung của K và các khâu SAU K; nên một CAPA chỉ còn ảnh hưởng tới khâu G khi còn hành động khắc phục dở ở một khâu
# ≤ G. Luật cũ chặn G bất kỳ khi CAPA chưa ĐÓNG — mà CAPA chỉ đóng được sau khâu cuối cùng của nó (vd G10) ⇒ vòng khoá
# chết: mọi khâu trước phải chờ khâu sau (C1a 13/12/2026, CAPA-20261203-01). Hàm này phân định, FAIL-CLOSED.
TRANG_THAI_PHAN_DINH_KHAU = ("DANG_KHAC_PHUC", "CHO_DANH_GIA_HIEU_LUC")


def khau_khac_phuc_con_do(capa: Dict[str, Any], gate: str) -> Optional[List[str]]:
    """Các khâu ≤ `gate` của CAPA còn hành động khắc phục DỞ (theo thứ tự cổng).

    [] = mọi hành động khắc phục ở khâu ≤ `gate` đã `xong` và có ≥ 1 căn cứ kiểm được ⇒ CAPA không còn ảnh hưởng tới
    `gate` (dù còn mở ở khâu sau). None = KHÔNG phân định được — CAPA chưa tới bước khắc phục (MO/DA_PHAN_TICH: chưa
    biết sửa khâu nào), danh sách khắc phục rỗng/hỏng, hành động thiếu khâu hoặc khâu lạ, `gate` lạ ⇒ người gọi PHẢI
    coi là CHẶN. Chỉ đọc bản ghi, không ghi gì."""
    if capa.get("trang_thai") not in TRANG_THAI_PHAN_DINH_KHAU or gate not in Q.CONG:
        return None
    kp = capa.get("khac_phuc")
    if not isinstance(kp, list) or not kp:
        return None
    vt = Q.CONG.index(gate)
    do = set()
    for h in kp:
        if not isinstance(h, dict) or h.get("khau") not in Q.CONG:
            return None
        if Q.CONG.index(h["khau"]) > vt:
            continue
        if h.get("xong") is not True or _kiem_can_cu(h.get("bang_chung"), "khac_phuc"):
            do.add(h["khau"])
    return [g for g in Q.CONG if g in do]


def khau_khac_phuc_sau(capa: Dict[str, Any], gate: str) -> List[str]:
    """Các khâu SAU `gate` còn hành động khắc phục chưa xong — để báo minh bạch khi CAPA không chặn `gate`."""
    if gate not in Q.CONG:
        return []
    vt = Q.CONG.index(gate)
    con = {h.get("khau") for h in capa.get("khac_phuc") or [] if isinstance(h, dict) and h.get("khau") in Q.CONG
           and Q.CONG.index(h["khau"]) > vt and h.get("xong") is not True}
    return [g for g in Q.CONG if g in con]


def _bam_tac_dong(td: Dict[str, Any]) -> str:
    """Băm phần QUYẾT ĐỊNH của danh sách tác động (gốc · khâu bị ảnh hưởng · khâu đã khoá · đo được) — không gồm giờ đo,
    chữ ký (ký lại trong lúc khắc phục là chuyện thường) hay văn bản lỗi."""
    return Q.bam({"goc": td.get("goc"), "khau_da_khoa": td.get("khau_da_khoa"), "do_duoc": td.get("do_duoc"),
                  "anh_huong": [[a.get("gate"), a.get("quan_he")] for a in td.get("anh_huong") or []
                                if isinstance(a, dict)]})


def tinh_tac_dong_that(capa: Dict[str, Any], qms_dir: Path, **kw: Any) -> Dict[str, Any]:
    """Danh sách tác động do MÁY tính: `phan_tich_tac_dong.phan_tich` cho từng khâu gốc, trạng thái khoá lấy từ SỔ KHOÁ
    của đề tài (nguồn sự thật của khoá — đúng thứ `so_khoa.py mo` đòi). `kw` (ds_thong_so/so_cai/deps) để kiểm thử."""
    import phan_tich_tac_dong as PTD  # noqa: PLC0415 — nhập muộn tránh vòng
    import so_khoa as K  # noqa: PLC0415

    study = (capa.get("pham_vi") or {}).get("study")
    out_dir = Path(qms_dir).parent
    goc = goc_tac_dong(capa)
    khong_do: List[str] = []
    try:
        so_cong = dict(K.doc_so(qms_dir).get("cong") or {})
    except Exception as exc:  # noqa: BLE001 — sổ khoá hỏng ⇒ không đo được, không đoán «chưa khoá»
        so_cong = {}
        khong_do.append(f"sổ khoá: {type(exc).__name__}: {str(exc)[:120]}")

    def trang_thai(_s: str, o: Path) -> Dict[str, Any]:
        return PTD.trang_thai_tu_so_khoa(so_cong, o)

    anh: Dict[str, Dict[str, Any]] = {}
    muc: List[str] = []
    for g in goc:
        kq = PTD.phan_tich(str(study), out_dir, cong=g, trang_thai=trang_thai, **kw)
        muc.append(str(kq.get("muc_do")))
        khong_do += [x for x in kq.get("khong_do") or [] if x not in khong_do]
        for a in kq.get("anh_huong") or []:
            gate = a.get("gate")
            qh = "goc" if gate in goc else str(a.get("quan_he"))
            cu = anh.get(gate)
            ky = sorted(set((cu or {}).get("chu_ky") or []) | set(a.get("chu_ky") or []))
            if cu is None or _THU_TU_QH.get(qh, 9) < _THU_TU_QH.get(cu["quan_he"], 9):
                anh[gate] = {"gate": gate, "quan_he": qh, "da_khoa": a.get("da_khoa"),
                             "co_tai_lieu": a.get("co_tai_lieu"), "chu_ky": ky}
            else:
                cu["chu_ky"] = ky
    ds = [anh[g] for g in Q.CONG if g in anh]
    # Chỉ lỗi sổ cái là KHÔNG làm sai danh sách khâu (chỉ thiếu phần chữ ký) — mọi lỗi khác ⇒ danh sách không tin được.
    lech_ds = [x for x in khong_do if not x.startswith("sổ cái phê duyệt")]
    td: Dict[str, Any] = {
        "nguon": NGUON_TAC_DONG, "luc": Q.bay_gio(), "goc": goc, "anh_huong": ds,
        "khau_da_khoa": [a["gate"] for a in ds if a["gate"] in so_cong],
        "khau_co_chu_ky": [a["gate"] for a in ds if a["chu_ky"]],
        "muc_do": next((m for m in ("CAO", "KHONG_DO_DUOC", "TRUNG_BINH", "THAP") if m in muc), "THAP"),
        "khong_do": khong_do, "do_duoc": not lech_ds, "chu_ky_do_duoc": len(lech_ds) == len(khong_do),
    }
    td["bam"] = _bam_tac_dong(td)
    return td


def loi_tac_dong(capa: Dict[str, Any]) -> List[str]:
    """Kiểm THUẦN (không đọc đĩa) danh sách tác động đã ghi: có mặt · đúng khuôn · băm tự khớp · đo được · gốc còn mới ·
    phủ mọi khâu đã khoá bị kéo theo. Rỗng = đạt (hoặc không áp — `_mien_tac_dong`)."""
    if _mien_tac_dong(capa):
        return []
    ah = capa.get("anh_huong") or {}
    td = ah.get("tac_dong")
    ma = capa.get("ma", "<MÃ>")
    lenh = f"`python3 tools/capa.py tac-dong {ma} --study {(capa.get('pham_vi') or {}).get('study')} --vai … --ma …`"
    if not isinstance(td, dict):
        return [f"anh_huong.tac_dong — danh sách khâu bị ảnh hưởng do máy tính ({NGUON_TAC_DONG}); chạy {lenh}"]
    if (td.get("nguon") != NGUON_TAC_DONG or not isinstance(td.get("goc"), list)
            or not isinstance(td.get("khau_da_khoa"), list) or not isinstance(td.get("anh_huong"), list)):
        return [f"anh_huong.tac_dong sai khuôn (phải do {NGUON_TAC_DONG} sinh) — chạy lại {lenh}"]
    if td.get("bam") != _bam_tac_dong(td):
        return [f"anh_huong.tac_dong không khớp băm của chính nó — bị sửa tay; chạy lại {lenh}"]
    if td.get("do_duoc") is not True:
        return ["anh_huong.tac_dong KHÔNG đo được (" + "; ".join(map(str, (td.get("khong_do") or [])[:2]))
                + f") — danh sách không đủ tin để trình; sửa nguồn đo rồi chạy lại {lenh}"]
    loi: List[str] = []
    chua = [g for g in goc_tac_dong(capa) if g not in td["goc"]]
    if chua:
        loi.append(f"tác động đã CŨ: khâu gốc {chua} (phạm vi/khắc phục mới) chưa được phân tích — chạy lại {lenh}")
    mo_lai = set(ah.get("khau_phai_mo_lai") or [])
    ly = {g for g, r in (ah.get("ly_do_khong_mo") or {}).items() if Q.co_noi_dung(r)} if isinstance(
        ah.get("ly_do_khong_mo"), dict) else set()
    thieu = [g for g in td["khau_da_khoa"] if g not in mo_lai and g not in ly]
    if thieu:
        loi.append(f"khâu ĐÃ KHOÁ bị tác động {thieu} chưa nằm trong anh_huong.khau_phai_mo_lai — thêm vào, hoặc ghi "
                   "anh_huong.ly_do_khong_mo[GN] (vì sao khâu đó không phải làm lại)")
    return loi


def kiem_tac_dong_moi(capa: Dict[str, Any], qms_dir: Path, tinh: Optional[TinhTacDong] = None) -> List[str]:
    """Tính LẠI tác động lúc này và so băm với bản đã ghi — khâu mới khoá/gốc mới kể từ lần phân tích ⇒ CŨ, phải chạy
    lại. Không tính được / không đo được ⇒ lỗi (fail-closed, không coi là «không đổi»)."""
    if _mien_tac_dong(capa):
        return []
    cu = (capa.get("anh_huong") or {}).get("tac_dong")
    if not isinstance(cu, dict):
        return ["chưa có anh_huong.tac_dong — chạy `capa.py tac-dong`"]
    try:
        moi = (tinh or tinh_tac_dong_that)(capa, qms_dir)
    except Exception as exc:  # noqa: BLE001
        return [f"không tính lại được tác động lúc này ({type(exc).__name__}: {str(exc)[:120]}) — không coi là "
                "«không đổi»"]
    if not moi.get("do_duoc"):
        return ["không đo được tác động lúc này: " + "; ".join(map(str, (moi.get("khong_do") or [])[:2]))]
    if moi.get("bam") == cu.get("bam"):
        return []
    khac = []
    for k, nhan in (("goc", "gốc"), ("khau_da_khoa", "khâu đã khoá")):
        them = [g for g in moi.get(k) or [] if g not in (cu.get(k) or [])]
        bot = [g for g in cu.get(k) or [] if g not in (moi.get(k) or [])]
        if them or bot:
            khac.append(f"{nhan} +{them} −{bot}")
    return [f"tác động đã ĐỔI kể từ lần phân tích {cu.get('luc')} ({'; '.join(khac) or 'khâu bị ảnh hưởng đổi'}) — "
            f"chạy lại `capa.py tac-dong {capa.get('ma')}` rồi trình lại"]


def thieu_de_dat(capa: Dict[str, Any], dich: str) -> List[str]:
    """Những gì CÒN THIẾU để bản ghi được ở trạng thái `dich` (điều kiện CỘNG DỒN theo vòng đời)."""
    if dich == "HUY":
        return [] if Q.co_noi_dung(capa.get("ly_do_huy")) else ["thiếu ly_do_huy"]
    if dich not in THU_TU:
        return [f"trạng thái đích lạ {dich!r}"]
    muc = THU_TU[dich]
    thieu: List[str] = []
    # MO — vấn đề có căn cứ (nguyên tắc 1, 3)
    vd = capa.get("van_de") or {}
    if not Q.co_noi_dung(vd.get("mo_ta")):
        thieu.append("van_de.mo_ta (vấn đề là gì, ở đâu, khi nào)")
    thieu += _kiem_can_cu(vd.get("can_cu"), "van_de.can_cu")
    thieu += _kiem_pham_vi(capa.get("pham_vi"))
    if capa.get("muc_do") not in MUC_DO:
        thieu.append(f"muc_do ∈ {MUC_DO}")
    ng = capa.get("nguon_phat_hien") or {}
    if ng.get("loai") not in NGUON or not Q.co_noi_dung(ng.get("tham_chieu")):
        thieu.append(f"nguon_phat_hien {{loai ∈ {NGUON}, tham_chieu}}")
    loai, loi_loai = _loai_van_de(capa)
    thieu += loi_loai
    if loai is not None and loai.get("uu_tien_an_toan") and not Q.co_noi_dung(capa.get("hieu_chinh_tuc_thi")):
        # nguyên tắc 2 — quyền lợi người tham gia lên hàng đầu: khoanh vùng NGAY khi mở, phân tích sau
        thieu.append(f"{loai['ma']} ({loai.get('ten')}) là vấn đề an toàn người tham gia — hieu_chinh_tuc_thi phải "
                     "có NGAY khi mở CAPA (khoanh vùng trước, phân tích nguyên nhân sau)")
    if muc >= THU_TU["DA_PHAN_TICH"]:
        # nguyên nhân gốc (4) + ảnh hưởng, quyền lợi người tham gia trước (2)
        nn = capa.get("nguyen_nhan_goc") or {}
        if nn.get("phuong_phap") not in PHUONG_PHAP:
            thieu.append(f"nguyen_nhan_goc.phuong_phap ∈ {PHUONG_PHAP}")
        chuoi = [c for c in (nn.get("chuoi") or []) if Q.co_noi_dung(c)]
        if nn.get("phuong_phap") == "5_tai_sao" and len(chuoi) < TOI_THIEU_TAI_SAO:
            thieu.append(f"nguyen_nhan_goc.chuoi cần ≥ {TOI_THIEU_TAI_SAO} tầng «tại sao» (có {len(chuoi)})")
        elif nn.get("phuong_phap") in ("xuong_ca", "khac") and not chuoi:
            thieu.append("nguyen_nhan_goc.chuoi cần các nhánh/bước phân tích")
        if not Q.co_noi_dung(nn.get("ket_luan")):
            thieu.append("nguyen_nhan_goc.ket_luan (nguyên nhân gốc là gì)")
        ah = capa.get("anh_huong") or {}
        if (capa.get("pham_vi") or {}).get("loai") == "de_tai":
            for k in ("nguoi_tham_gia", "du_lieu", "ket_qua"):
                if not isinstance(ah.get(k), bool):
                    thieu.append(f"anh_huong.{k} phải là true/false (đã đánh giá)")
        if not isinstance(ah.get("khau_phai_mo_lai"), list):
            thieu.append("anh_huong.khau_phai_mo_lai (danh sách cổng, có thể rỗng)")
        elif any(g not in Q.CONG for g in ah["khau_phai_mo_lai"]):
            thieu.append("anh_huong.khau_phai_mo_lai có mã cổng lạ")
        elif loai is not None:
            goc_loai = [g for g in loai.get("khau_goc") or [] if g in Q.CONG]
            if goc_loai and not set(goc_loai) & set(ah["khau_phai_mo_lai"]) and not Q.co_noi_dung(
                    capa.get("ly_do_khac_khau_goc")):
                thieu.append(f"khâu phải mở lại {ah['khau_phai_mo_lai']} không gồm khâu gốc {goc_loai} của "
                             f"{loai['ma']} — sửa đúng khâu gốc, hoặc ghi ly_do_khac_khau_goc (căn cứ nguyên nhân gốc)")
        if not Q.co_noi_dung(capa.get("hieu_chinh_tuc_thi")):
            thieu.append("hieu_chinh_tuc_thi (đã khoanh vùng/ngăn lan thế nào — «chưa cần» kèm lý do cũng được)")
        # bước 3 (03/12/2026): danh sách khâu bị ảnh hưởng do MÁY tính, còn mới, phủ mọi khâu đã khoá bị kéo theo
        thieu += loi_tac_dong(capa)
    if muc >= THU_TU["DANG_KHAC_PHUC"]:
        kp = capa.get("khac_phuc") or []
        if not kp:
            thieu.append("khac_phuc cần ≥ 1 hành động")
        for i, h in enumerate(kp, 1):
            if not Q.co_noi_dung((h or {}).get("mo_ta")):
                thieu.append(f"khac_phuc #{i}: thiếu mo_ta")
            if (capa.get("pham_vi") or {}).get("loai") == "de_tai" and (h or {}).get("khau") not in Q.CONG:
                thieu.append(f"khac_phuc #{i}: «khau» = cổng NGUỒN được sửa (sửa đúng khâu, không vá khâu sau)")
        pn = capa.get("phong_ngua") or []
        if not pn:
            thieu.append("phong_ngua cần ≥ 1 hành động (phòng tái diễn)")
        for i, h in enumerate(pn, 1):
            if (h or {}).get("loai") not in LOAI_PHONG_NGUA or not Q.co_noi_dung((h or {}).get("mo_ta")):
                thieu.append(f"phong_ngua #{i}: cần {{loai ∈ {LOAI_PHONG_NGUA}, mo_ta}}")
    if muc >= THU_TU["CHO_DANH_GIA_HIEU_LUC"]:
        for i, h in enumerate(capa.get("khac_phuc") or [], 1):
            if not (h or {}).get("xong"):
                thieu.append(f"khac_phuc #{i}: chưa xong")
            thieu += _kiem_can_cu((h or {}).get("bang_chung"), f"khac_phuc #{i}.bang_chung")
        pn = capa.get("phong_ngua") or []
        for i, h in enumerate(pn, 1):
            if not (h or {}).get("xong"):
                thieu.append(f"phong_ngua #{i}: chưa xong")
            if (h or {}).get("loai") == "chot_may" and not Q.co_noi_dung((h or {}).get("chot")):
                thieu.append(f"phong_ngua #{i}: chốt máy phải nêu «chot» (mã BH/đường dẫn test/mã tiêu chí)")
        if not any((h or {}).get("loai") == "chot_may" for h in pn) and not Q.co_noi_dung(
                capa.get("ly_do_khong_chot_may")):
            thieu.append("phòng tái diễn cần ≥ 1 CHỐT MÁY — hoặc ly_do_khong_chot_may (vì sao không thể đo bằng máy)")
    if muc >= THU_TU["DONG"]:
        dg = capa.get("danh_gia_hieu_luc") or []
        moc = capa.get("vao_cho_danh_gia_stt")
        hop_le = [d for d in dg if isinstance(d, dict) and isinstance(moc, int) and d.get("stt", 0) > moc]
        if not hop_le:
            thieu.append("chưa có lượt đánh giá hiệu lực (chạy lại chốt) SAU khi vào CHO_DANH_GIA_HIEU_LUC")
        elif not hop_le[-1].get("dat"):
            thieu.append("lượt đánh giá hiệu lực mới nhất KHÔNG đạt — quay lại khắc phục")
        bh = capa.get("bai_hoc") or {}
        if not Q.co_noi_dung(bh.get("tom_tat")) or not bh.get("tu_khoa"):
            thieu.append("bai_hoc {tom_tat, tu_khoa[], ap_dung_cho[]} cho kho tri thức (cải tiến liên tục)")
        if (capa.get("muc_do") == "nghiem_trong" and (capa.get("pham_vi") or {}).get("loai") == "de_tai"
                and not (capa.get("xac_nhan_pi") or {}).get("ma")):
            thieu.append("CAPA nghiêm trọng của đề tài cần PI xác nhận (gói ký: `capa.py xac-nhan-pi`)")
    return thieu


def kiem_ban_ghi(capa: Dict[str, Any]) -> List[str]:
    """Lỗi ĐỎ của một bản ghi: sai lược đồ, trạng thái hiện tại chưa đủ điều kiện, có PII."""
    if capa.get("_hong"):
        return ["tệp CAPA không đọc được (JSON hỏng)"]
    loi = []
    if capa.get("schema") != SCHEMA:
        loi.append(f"schema phải là {SCHEMA}")
    if not _MA_RE.match(str(capa.get("ma") or "")):
        loi.append("mã CAPA sai dạng")
    tt = capa.get("trang_thai")
    if tt not in TRANG_THAI:
        loi.append(f"trạng thái lạ {tt!r}")
    else:
        loi += [f"trạng thái {tt} nhưng thiếu: {x}" for x in thieu_de_dat(capa, tt)]
    pii = Q.quet_pii({k: v for k, v in capa.items() if k not in ("dong", "xac_nhan_pi")})
    if pii:
        loi.append(f"nghi định danh người bệnh: {'; '.join(pii[:3])}")
    return loi


# ─────────────────────────────────────────────────────────────────────────────────────────── thao tác vòng đời
def mo(qms_dir: Path, nhap: Dict[str, Any], tac_nhan: Dict[str, str], *, luc: Optional[str] = None,
       study: Optional[str] = None) -> Dict[str, Any]:
    luc = luc or Q.bay_gio()
    ngay = luc[:10]
    muc_do = nhap.get("muc_do")
    capa: Dict[str, Any] = {
        "schema": SCHEMA, "ma": _ma_moi(qms_dir, ngay), "trang_thai": "MO", "mo_luc": luc,
        "han_xu_ly": nhap.get("han_xu_ly") or (
            (date.fromisoformat(ngay) + timedelta(days=HAN_MAC_DINH[muc_do])).isoformat()
            if muc_do in HAN_MAC_DINH else None),
        "nguon_phat_hien": nhap.get("nguon_phat_hien"), "pham_vi": copy.deepcopy(nhap.get("pham_vi")),
        "loai_van_de": nhap.get("loai_van_de"), "ly_do_khac_khau_goc": nhap.get("ly_do_khac_khau_goc"),
        "muc_do": muc_do, "van_de": nhap.get("van_de"), "anh_huong": nhap.get("anh_huong") or {},
        "hieu_chinh_tuc_thi": nhap.get("hieu_chinh_tuc_thi"), "nguyen_nhan_goc": nhap.get("nguyen_nhan_goc") or {},
        "khac_phuc": nhap.get("khac_phuc") or [], "phong_ngua": nhap.get("phong_ngua") or [],
        "ly_do_khong_chot_may": nhap.get("ly_do_khong_chot_may"), "danh_gia_hieu_luc": [],
        "vao_cho_danh_gia_stt": None, "bai_hoc": nhap.get("bai_hoc"), "xac_nhan_pi": None, "dong": None,
        "ly_do_huy": None,
    }
    pv = capa["pham_vi"] or {}
    if study is not None and pv.get("loai") == "de_tai" and pv.get("study") != study:
        raise ValueError(f"pham_vi.study ({pv.get('study')!r}) khác đề tài đang ghi ({study!r})")
    if study is None and pv.get("loai") == "de_tai":
        raise ValueError("CAPA đề tài phải ghi vào sổ của đề tài (--study), không vào sổ hệ thống")
    thieu = thieu_de_dat(capa, "MO")
    if thieu:
        raise ValueError("chưa đủ để MỞ CAPA: " + "; ".join(thieu))
    pii = Q.quet_pii(capa)
    if pii:
        raise ValueError(f"nghi định danh người bệnh — không ghi: {'; '.join(pii[:3])}")
    _luu(qms_dir, capa, "CAPA_MO", tac_nhan, f"mở {capa['ma']}: {capa['van_de']['mo_ta'][:300]}")
    return capa


def _ap_tac_dong(moi: Dict[str, Any], td: Dict[str, Any]) -> List[str]:
    """Ghi danh sách tác động vào bản ghi + GỘP khâu đã khoá bị kéo theo vào `khau_phai_mo_lai` (trừ khâu đã có lý do
    không mở). Trả các khâu vừa thêm. Chiều an toàn: máy thêm, chỉ NGƯỜI bớt — và bớt thì phải ghi lý do."""
    ah = dict(moi.get("anh_huong") or {})
    ly = ah.get("ly_do_khong_mo") if isinstance(ah.get("ly_do_khong_mo"), dict) else {}
    cu = [g for g in ah.get("khau_phai_mo_lai") or [] if g in Q.CONG]
    them = [g for g in td.get("khau_da_khoa") or [] if g not in cu and not Q.co_noi_dung(ly.get(g))]
    ah["khau_phai_mo_lai"] = [g for g in Q.CONG if g in set(cu) | set(them)]
    ah["tac_dong"] = td
    moi["anh_huong"] = ah
    return them


def cap_nhat(qms_dir: Path, ma: str, sua: Dict[str, Any], tac_nhan: Dict[str, str], *,
             tinh_tac_dong: Optional[TinhTacDong] = None) -> Dict[str, Any]:
    capa = doc_capa(qms_dir, ma)
    if capa["trang_thai"] in ("CHO_DANH_GIA_HIEU_LUC", "DONG", "HUY"):
        raise ValueError(f"{ma} đang {capa['trang_thai']} — muốn sửa thì `chuyen --sang DANG_KHAC_PHUC` kèm lý do")
    la = sorted(set(sua) - set(TRUONG_SUA_DUOC))
    if la:
        raise ValueError(f"không được sửa trường {la} (chỉ {TRUONG_SUA_DUOC})")
    moi = copy.deepcopy(capa)
    td_cu = (capa.get("anh_huong") or {}).get("tac_dong")
    for k, v in sua.items():
        if k == "pham_vi":
            pv = dict(moi.get("pham_vi") or {})
            for kk in ("loai", "study"):
                if kk in v and v[kk] != pv.get(kk):
                    raise ValueError(f"không đổi pham_vi.{kk} — mở CAPA mới ở đúng phạm vi")
            pv.update(v)
            moi["pham_vi"] = pv
        elif k == "anh_huong":
            # danh sách tác động do MÁY tính — không ghi/sửa/xoá bằng tay qua cap-nhat (bước 3, 03/12/2026)
            if not isinstance(v, dict):
                raise ValueError("anh_huong phải là object")
            if "tac_dong" in v and v["tac_dong"] != td_cu:
                raise ValueError("anh_huong.tac_dong chỉ ghi bằng `capa.py tac-dong` (máy tính từ "
                                 f"{NGUON_TAC_DONG}) — không ghi tay")
            moi[k] = dict(v, **({"tac_dong": td_cu} if td_cu is not None else {}))
        else:
            moi[k] = v
    tinh_lai = None
    if isinstance(td_cu, dict) and not _mien_tac_dong(moi) and goc_tac_dong(moi) != goc_tac_dong(capa):
        # gốc đổi (thêm cổng phạm vi / khâu khắc phục) ⇒ tính lại NGAY trong cùng lần ghi — danh sách luôn khớp gốc
        tinh_lai = (tinh_tac_dong or tinh_tac_dong_that)(moi, qms_dir)
        if not tinh_lai.get("do_duoc"):
            raise ValueError("gốc tác động đổi nhưng không đo lại được: "
                             + "; ".join(map(str, (tinh_lai.get("khong_do") or [])[:2])) + " — không ghi")
        _ap_tac_dong(moi, tinh_lai)
    loi = [x for x in thieu_de_dat(moi, moi["trang_thai"])]
    if loi:
        raise ValueError(f"bản sửa làm {ma} không còn đủ điều kiện trạng thái {moi['trang_thai']}: {loi[0]}")
    pii = Q.quet_pii(moi)
    if pii:
        raise ValueError(f"nghi định danh người bệnh — không ghi: {'; '.join(pii[:3])}")
    them = {"bam_truoc": Q.bam(capa), "truong": sorted(sua)}
    if tinh_lai is not None:
        them["bam_tac_dong"] = tinh_lai["bam"]
    _luu(qms_dir, moi, "CAPA_CAP_NHAT", tac_nhan, f"cập nhật {ma}: {', '.join(sorted(sua))}"
         + (" (gốc đổi ⇒ máy tính lại tác động)" if tinh_lai is not None else ""), them)
    return moi


def tac_dong(qms_dir: Path, ma: str, tac_nhan: Dict[str, str], *, tinh: Optional[TinhTacDong] = None,
             chay_thu: bool = False) -> Dict[str, Any]:
    """Máy tính danh sách khâu bị ảnh hưởng của CAPA đề tài (`phan_tich_tac_dong.py`) rồi ghi vào `anh_huong.tac_dong`,
    gộp khâu đã khoá bị kéo theo vào `khau_phai_mo_lai`. Đang CHO_DANH_GIA_HIEU_LUC mà lộ khâu MỚI phải mở ⇒ quay về
    DANG_KHAC_PHUC (tác động mới = việc khắc phục mới). Không đo được ⇒ KHÔNG ghi danh sách thiếu."""
    capa = doc_capa(qms_dir, ma)
    if capa["trang_thai"] in ("DONG", "HUY"):
        raise ValueError(f"{ma} đã {capa['trang_thai']} — mở CAPA mới nếu có quyết định mới")
    if (capa.get("pham_vi") or {}).get("loai") != "de_tai":
        raise ValueError("phân tích tác động khâu chỉ áp cho CAPA ĐỀ TÀI (CAPA hệ thống không có khâu khoá)")
    td = (tinh or tinh_tac_dong_that)(capa, qms_dir)
    moi = copy.deepcopy(capa)
    them: List[str] = []
    lui = False
    if td.get("do_duoc"):
        them = _ap_tac_dong(moi, td)
        if them and moi["trang_thai"] == "CHO_DANH_GIA_HIEU_LUC":
            moi["trang_thai"] = "DANG_KHAC_PHUC"
            moi["vao_cho_danh_gia_stt"] = None
            lui = True
    kq = {"capa": moi, "tac_dong": td, "them": them, "lui": lui, "da_ghi": False,
          "con_thieu": thieu_de_dat(moi, moi["trang_thai"]) if td.get("do_duoc") else []}
    if chay_thu:
        return kq
    if not td.get("do_duoc"):
        raise ValueError("không đo được tác động — KHÔNG ghi danh sách thiếu: "
                         + "; ".join(map(str, (td.get("khong_do") or [])[:3])))
    _luu(qms_dir, moi, "CAPA_TAC_DONG", tac_nhan,
         f"{ma}: phân tích tác động gốc {td['goc']} ⇒ khâu đã khoá bị kéo theo {td['khau_da_khoa']}"
         + (f"; thêm vào khâu phải mở lại {them}" if them else "")
         + (" ⇒ quay về DANG_KHAC_PHUC" if lui else ""),
         {"bam_truoc": Q.bam(capa), "bam_tac_dong": td["bam"], "them": them, "lui": lui})
    kq["da_ghi"] = True
    return kq


def chuyen(qms_dir: Path, ma: str, dich: str, tac_nhan: Dict[str, str], ly_do: str = "", *,
           tinh_tac_dong: Optional[TinhTacDong] = None) -> Dict[str, Any]:
    capa = doc_capa(qms_dir, ma)
    hien = capa["trang_thai"]
    if hien in ("DONG", "HUY"):
        raise ValueError(f"{ma} đã {hien} — mở CAPA mới nếu vấn đề tái diễn")
    if dich not in ("MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC", "CHO_DANH_GIA_HIEU_LUC"):
        raise ValueError("chuyen chỉ tới MO/DA_PHAN_TICH/DANG_KHAC_PHUC/CHO_DANH_GIA_HIEU_LUC (đóng: `dong`; huỷ: "
                         "`huy`)")
    lui = THU_TU[dich] < THU_TU[hien]
    if THU_TU[dich] > THU_TU[hien] + 1:
        raise ValueError(f"không nhảy cóc {hien} → {dich}: đi từng bước")
    if lui and not Q.co_noi_dung(ly_do):
        raise ValueError("lùi trạng thái cần --ly-do")
    thieu = thieu_de_dat(capa, dich)
    if not thieu and THU_TU[dich] >= THU_TU["DA_PHAN_TICH"]:
        # danh sách đã ghi đạt ⇒ tính LẠI lúc này: khâu mới khoá/gốc mới kể từ lần phân tích ⇒ cũ (bước 3)
        thieu = kiem_tac_dong_moi(capa, qms_dir, tinh_tac_dong)
    if dich == "CHO_DANH_GIA_HIEU_LUC" and not lui:
        # 05/12/2026 (M4): khắc phục «xong» mà khâu khai phải mở lại chưa từng được mở phiên bản mới ⇒ chưa sửa tại
        # nguồn theo P-13 — không cho vào đánh giá hiệu lực.
        chua = khau_chua_mo_theo_capa(qms_dir, capa)
        if chua:
            thieu.append(loi_khau_chua_mo(ma, chua))
    if thieu:
        raise ValueError(f"chưa đủ để sang {dich}: " + "; ".join(thieu))
    moi = copy.deepcopy(capa)
    moi["trang_thai"] = dich
    # mốc «vào chờ đánh giá» = stt của chính sự kiện chuyển — lượt đánh giá hợp lệ phải có stt lớn hơn
    if dich == "CHO_DANH_GIA_HIEU_LUC":
        _, _, n = V.kiem_chuoi(qms_dir)
        moi["vao_cho_danh_gia_stt"] = n + 1
    _luu(qms_dir, moi, "CAPA_CHUYEN_TRANG_THAI", tac_nhan,
         f"{ma}: {hien} → {dich}" + (f" — {ly_do}" if ly_do else ""), {"tu": hien, "sang": dich})
    return moi


ChayLenh = Callable[[List[str]], Tuple[int, str]]


def _chay_that(lenh: List[str]) -> Tuple[int, str]:
    r = subprocess.run(Q.lenh_python(lenh), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=900, cwd=str(Q.BASE))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def danh_gia(qms_dir: Path, ma: str, lenh: str, tac_nhan: Dict[str, str], *, chay: ChayLenh = _chay_that,
             ghi_chu: str = "") -> Dict[str, Any]:
    """Đánh giá HIỆU LỰC bằng cách CHẠY LẠI chốt (nguyên tắc 6) — ghi mã thoát + băm đầu ra, không lưu nội dung đầu ra
    (tránh kéo PII/dữ liệu vào sổ)."""
    capa = doc_capa(qms_dir, ma)
    if capa["trang_thai"] != "CHO_DANH_GIA_HIEU_LUC":
        raise ValueError(f"{ma} đang {capa['trang_thai']} — chỉ đánh giá hiệu lực khi CHO_DANH_GIA_HIEU_LUC")
    ds = shlex.split(lenh)
    if not ds:
        raise ValueError("lệnh đánh giá rỗng")
    ma_thoat, dau_ra = chay(ds)
    _, _, n = V.kiem_chuoi(qms_dir)
    moi = copy.deepcopy(capa)
    moi["danh_gia_hieu_luc"] = list(moi.get("danh_gia_hieu_luc") or []) + [{
        "stt": n + 1, "luc": Q.bay_gio(), "lenh": lenh, "ma_thoat": ma_thoat, "dat": ma_thoat == 0,
        "bam_dau_ra": hashlib.sha256(dau_ra.encode("utf-8", "replace")).hexdigest(), "ghi_chu": ghi_chu,
    }]
    _luu(qms_dir, moi, "CAPA_DANH_GIA_HIEU_LUC", tac_nhan, f"{ma}: chạy lại «{lenh[:200]}» ⇒ mã {ma_thoat}",
         {"ma_thoat": ma_thoat})
    return moi


def _khau_con_mo(qms_dir: Path, ma: str) -> List[str]:
    """Các cổng đã được mở khoá BỞI CAPA này mà chưa khoá lại (sổ khoá của cùng phạm vi)."""
    import so_khoa as K  # noqa: PLC0415 — nhập muộn tránh vòng

    so = K.doc_so(qms_dir)
    return sorted(g for g, e in (so.get("cong") or {}).items() if (e or {}).get("mo_boi_capa") == ma)


# 05/12/2026 (kiểm toán hệ nghiên cứu, việc M4). Đo trên vết kiểm toán thật: CAPA-20261203-01 của BTM khai
# `anh_huong.khau_phai_mo_lai` gồm G0 và G3 (cả hai đã khoá trước khi CAPA mở) nhưng vết KHÔNG có sự kiện MO_KHOA nào
# của CAPA đó cho hai khâu này. `_khau_con_mo` chỉ nhìn khâu ĐANG mở bởi CAPA (`mo_boi_capa`) — khâu CHƯA BAO GIỜ được
# mở thì không hiện ở đâu, nên CAPA đi tới CHO_DANH_GIA_HIEU_LUC/DONG được mà phiên bản cũ vẫn nằm nguyên: sửa không qua
# phiên bản mới (trái P-13, bác sĩ 03/12/2026: «Một cổng đã khóa không bao giờ bị chỉnh sửa trực tiếp; nó chỉ được thay
# thế bằng một phiên bản mới thông qua quy trình thay đổi có kiểm soát.»), và NGUYÊN TẮC TỔNG (a) «sửa đúng khâu rồi
# khoá» không có bằng chứng.
def khau_chua_mo_theo_capa(qms_dir: Path, capa: Dict[str, Any],
                           su_kien: Optional[List[Dict[str, Any]]] = None) -> List[str]:
    """Khâu trong `anh_huong.khau_phai_mo_lai` (mã cổng hợp lệ) đã có trong sổ khoá mà vết kiểm toán KHÔNG có sự kiện
    MO_KHOA nào của chính CAPA này (`chi_tiet.capa == ma`). KHÔNG miễn khâu khoá trong lúc CAPA đang mở: phiên bản đó có
    thể dựng trên bản cũ của khâu gốc — khâu không phải làm lại thì NGƯỜI bỏ khỏi danh sách kèm
    `anh_huong.ly_do_khong_mo[GN]` (máy thêm, chỉ người bớt — `_ap_tac_dong`). Vết hỏng ⇒ ValueError (không đo được —
    người gọi xử lý: chặn khi chuyển trạng thái, vàng khi kiểm sổ)."""
    import so_khoa as K  # noqa: PLC0415 — nhập muộn tránh vòng

    ma = capa.get("ma")
    mo_lai = [g for g in ((capa.get("anh_huong") or {}).get("khau_phai_mo_lai") or []) if g in Q.CONG]
    if not mo_lai:
        return []
    da_khoa = set((K.doc_so(qms_dir).get("cong") or {}))
    can = [g for g in mo_lai if g in da_khoa]
    if not can:
        return []
    if su_kien is None:
        ok, loi, _ = V.kiem_chuoi(qms_dir)
        if not ok:
            raise ValueError(f"vết kiểm toán hỏng ({loi[0]}) — không đo được khâu đã mở theo {ma}")
        su_kien = V.doc(qms_dir)
    da_mo = {str(x.get("doi_tuong")) for x in su_kien
             if x.get("loai") == "MO_KHOA" and (x.get("chi_tiet") or {}).get("capa") == ma}
    return [g for g in can if g not in da_mo]


# Trạng thái mà khâu khai phải mở lại PHẢI đã được mở (DANG_KHAC_PHUC: lần cuối `so_khoa mo` còn cho phép —
# `so_khoa.CAPA_MO_DUOC`; sau đó là đánh giá hiệu lực/đóng).
KHAU_PHAI_DA_MO = ("DANG_KHAC_PHUC", "CHO_DANH_GIA_HIEU_LUC", "DONG")


def loi_khau_chua_mo(ma: str, chua: List[str]) -> str:
    return (f"khâu {', '.join(chua)} nêu ở anh_huong.khau_phai_mo_lai, có trong sổ khoá, nhưng CHƯA được mở phiên "
            f"bản mới theo {ma} (P-13: so_khoa.py mo → sửa tại nguồn → khoá vN+1) — hoặc bỏ khỏi khau_phai_mo_lai "
            "kèm anh_huong.ly_do_khong_mo[GN] (vì sao khâu đó không phải làm lại)")


def xac_nhan_pi(qms_dir: Path, ma: str, ma_pi: str, cau_go: str) -> Dict[str, Any]:
    """PI xác nhận CAPA nghiêm trọng của đề tài — GÓI KÝ: lệnh CLI đòi PI gõ đúng câu xác nhận ở terminal thật."""
    capa = doc_capa(qms_dir, ma)
    if cau_go.strip() != CAU_XAC_NHAN_PI.format(ma=ma):
        raise ValueError("câu xác nhận không khớp — không ghi")
    if capa["trang_thai"] != "CHO_DANH_GIA_HIEU_LUC":
        raise ValueError(f"{ma} đang {capa['trang_thai']} — PI xác nhận khi CAPA ở CHO_DANH_GIA_HIEU_LUC")
    moi = copy.deepcopy(capa)
    moi["xac_nhan_pi"] = {"luc": Q.bay_gio(), "ma": ma_pi}
    _luu(qms_dir, moi, "CAPA_XAC_NHAN_PI", {"vai": "PI", "ma": ma_pi}, f"PI xác nhận {ma}")
    return moi


def dong(qms_dir: Path, ma: str, tac_nhan: Dict[str, str]) -> Dict[str, Any]:
    capa = doc_capa(qms_dir, ma)
    if capa["trang_thai"] != "CHO_DANH_GIA_HIEU_LUC":
        raise ValueError(f"{ma} đang {capa['trang_thai']} — chỉ đóng từ CHO_DANH_GIA_HIEU_LUC")
    thieu = thieu_de_dat(capa, "DONG")
    con_mo = _khau_con_mo(qms_dir, ma)
    if con_mo:
        thieu.append(f"khâu {', '.join(con_mo)} đã mở khoá vì {ma} nhưng CHƯA khoá lại (sửa → kiểm → khoá)")
    chua = khau_chua_mo_theo_capa(qms_dir, capa)  # 05/12/2026 (M4) — vết hỏng ⇒ ValueError ⇒ không đóng
    if chua:
        thieu.append(loi_khau_chua_mo(ma, chua))
    if thieu:
        raise ValueError(f"chưa đủ để ĐÓNG {ma}: " + "; ".join(thieu))
    moi = copy.deepcopy(capa)
    moi["trang_thai"] = "DONG"
    moi["dong"] = {"luc": Q.bay_gio(), "tac_nhan": dict(tac_nhan)}
    _luu(qms_dir, moi, "CAPA_DONG", tac_nhan, f"đóng {ma} — bài học: {moi['bai_hoc']['tom_tat'][:300]}")
    return moi


def huy(qms_dir: Path, ma: str, ly_do: str, tac_nhan: Dict[str, str]) -> Dict[str, Any]:
    capa = doc_capa(qms_dir, ma)
    if capa["trang_thai"] in ("DONG", "HUY"):
        raise ValueError(f"{ma} đã {capa['trang_thai']}")
    if not Q.co_noi_dung(ly_do):
        raise ValueError("huỷ CAPA cần lý do")
    if _khau_con_mo(qms_dir, ma):
        raise ValueError(f"{ma} đang giữ khâu mở khoá — khoá lại hoặc chuyển sang CAPA khác trước khi huỷ")
    moi = copy.deepcopy(capa)
    moi["trang_thai"] = "HUY"
    moi["ly_do_huy"] = ly_do
    _luu(qms_dir, moi, "CAPA_HUY", tac_nhan, f"huỷ {ma}: {ly_do[:300]}")
    return moi


# ─────────────────────────────────────────────────────────────────────────────────────────── kiểm cả sổ
def kiem_so(qms_dir: Path, hom_nay: Optional[str] = None) -> Dict[str, Any]:
    """Kiểm mọi CAPA của một phạm vi: lỗi đỏ (lược đồ/điều kiện/PII/sửa tay ngoài công cụ) + quá hạn."""
    hom_nay = hom_nay or Q.hom_nay()
    do: List[str] = []
    vang: List[str] = []
    ok_chuoi, loi_chuoi, _ = V.kiem_chuoi(qms_dir)
    if not ok_chuoi:
        do.append(f"vết kiểm toán hỏng: {loi_chuoi[0]}")
    su_kien = V.doc(qms_dir) if ok_chuoi else []
    bam_cuoi: Dict[str, str] = {}
    for s in su_kien:
        if str(s.get("loai", "")).startswith("CAPA_") and "bam_ban_ghi" in (s.get("chi_tiet") or {}):
            bam_cuoi[s["doi_tuong"]] = s["chi_tiet"]["bam_ban_ghi"]
    ds = ds_capa(qms_dir)
    dem = {t: 0 for t in TRANG_THAI}
    for c in ds:
        ma = c.get("ma", "?")
        for x in kiem_ban_ghi(c):
            do.append(f"{ma}: {x}")
        if c.get("trang_thai") in dem:
            dem[c["trang_thai"]] += 1
        if ok_chuoi and not c.get("_hong"):
            if ma not in bam_cuoi:
                do.append(f"{ma}: không có sự kiện nào trong vết kiểm toán — tệp tạo ngoài công cụ")
            elif bam_cuoi[ma] != Q.bam(c):
                do.append(f"{ma}: nội dung khác băm ghi ở vết kiểm toán — tệp bị SỬA TAY ngoài công cụ")
        if ok_chuoi and not c.get("_hong") and c.get("trang_thai") in KHAU_PHAI_DA_MO:
            # 05/12/2026 (M4): khâu khai phải mở lại mà chưa từng mở theo CAPA. MO/DA_PHAN_TICH: chưa tới lúc (mở
            # khoá là bước của khắc phục) ⇒ không báo. DANG_KHAC_PHUC ⇒ vàng (việc hệ: mở trước khi sang đánh giá hiệu
            # lực). Đã tới CHO_DANH_GIA_HIEU_LUC/DONG ⇒ đỏ (vòng đời đi qua mà không sửa qua phiên bản mới; DONG là lịch
            # sử bất biến ⇒ mở CAPA mới). Sổ khoá/vết đọc hỏng ⇒ vàng «chưa đo được», không xanh.
            try:
                chua = khau_chua_mo_theo_capa(qms_dir, c, su_kien)
            except (ValueError, OSError) as ex:
                vang.append(f"{ma}: chưa đo được khâu đã mở theo CAPA — {ex}")
            else:
                if chua:
                    muon = THU_TU[c["trang_thai"]] >= THU_TU["CHO_DANH_GIA_HIEU_LUC"]
                    (do if muon else vang).append(f"{ma} ({c['trang_thai']}): {loi_khau_chua_mo(ma, chua)}"
                                                  + (" — CAPA đã đóng: mở CAPA mới" if c["trang_thai"] == "DONG"
                                                     else ""))
        han = c.get("han_xu_ly")
        if c.get("trang_thai") not in ("DONG", "HUY") and isinstance(han, str) and han < hom_nay:
            dich = (do if c.get("muc_do") == "nghiem_trong" else vang)
            dich.append(f"{ma}: QUÁ HẠN xử lý ({han}, {c.get('muc_do')})")
    return {"do": do, "vang": vang, "dem": dem, "tong": len(ds)}


_NHAN_QH = {"goc": "● gốc", "ha_nguon": "↳ hạ nguồn", "chua_thong_so": "≡ cùng thông số"}


def in_tac_dong(capa: Dict[str, Any]) -> List[str]:
    """Danh sách khâu bị ảnh hưởng dạng đọc được — phần bắt buộc của gói trình khi quyết định chạm khâu đã khoá."""
    ah = capa.get("anh_huong") or {}
    td = ah.get("tac_dong")
    if not isinstance(td, dict):
        return ["(chưa có — CAPA đề tài phải chạy `capa.py tac-dong` trước khi phân tích xong/mở khoá)"]
    mo_lai = set(ah.get("khau_phai_mo_lai") or [])
    ly = ah.get("ly_do_khong_mo") if isinstance(ah.get("ly_do_khong_mo"), dict) else {}
    ra = [f"Nguồn {td.get('nguon')} · đo lúc {td.get('luc')} · gốc {td.get('goc')} · mức {td.get('muc_do')}"
          + ("" if td.get("do_duoc") else " · ⚪ KHÔNG đo được")]
    for a in td.get("anh_huong") or []:
        g = a.get("gate")
        tt = ("ĐÃ KHOÁ" if g in (td.get("khau_da_khoa") or []) else "chưa khoá")
        xu = ("→ mở lại" if g in mo_lai else (f"→ không mở: {ly[g]}" if Q.co_noi_dung(ly.get(g)) else
                                              ("→ ⛔ CHƯA xử lý" if tt == "ĐÃ KHOÁ" else "")))
        ra.append(f"- {_NHAN_QH.get(a.get('quan_he'), a.get('quan_he'))} {g}: {tt}"
                  + (f" · chữ ký {', '.join(a.get('chu_ky') or [])}" if a.get("chu_ky") else "") + f" {xu}".rstrip())
    for x in td.get("khong_do") or []:
        ra.append(f"- ⚪ {x}")
    return ra


def bao_cao_md(capa: Dict[str, Any]) -> str:
    """Bản đọc của một CAPA (minh bạch — nguyên tắc 3)."""
    vd = capa.get("van_de") or {}
    nn = capa.get("nguyen_nhan_goc") or {}
    dong_ = [f"# {capa['ma']} — {capa['trang_thai']} ({capa.get('muc_do')})", "",
             f"- Mở: {capa.get('mo_luc')} · hạn: {capa.get('han_xu_ly')} · nguồn: {capa.get('nguon_phat_hien')}",
             f"- Phạm vi: {Q.json_chuan(capa.get('pham_vi'))}", "", "## Vấn đề", vd.get("mo_ta") or "",
             "Căn cứ: " + "; ".join(f"{c.get('loai')}: {c.get('gia_tri')}" for c in vd.get("can_cu") or []), "",
             "## Ảnh hưởng", Q.json_chuan({k: v for k, v in (capa.get("anh_huong") or {}).items() if k != "tac_dong"}),
             "", "## Khâu bị ảnh hưởng (máy tính)", *in_tac_dong(capa), "",
             "## Hiệu chỉnh tức thì", capa.get("hieu_chinh_tuc_thi") or "", "",
             f"## Nguyên nhân gốc ({nn.get('phuong_phap')})"]
    dong_ += [f"{i}. {x}" for i, x in enumerate(nn.get("chuoi") or [], 1)]
    dong_ += [f"⇒ {nn.get('ket_luan') or ''}", "", "## Khắc phục"]
    dong_ += [f"- [{'x' if h.get('xong') else ' '}] ({h.get('khau')}) {h.get('mo_ta')}"
              for h in capa.get("khac_phuc") or []]
    dong_ += ["", "## Phòng tái diễn"]
    dong_ += [f"- [{'x' if h.get('xong') else ' '}] {h.get('loai')}: {h.get('mo_ta')} — {h.get('chot') or ''}"
              for h in capa.get("phong_ngua") or []]
    dong_ += ["", "## Đánh giá hiệu lực"]
    dong_ += [f"- #{d.get('stt')} {d.get('luc')} `{d.get('lenh')}` ⇒ mã {d.get('ma_thoat')}"
              for d in capa.get("danh_gia_hieu_luc") or []]
    bh = capa.get("bai_hoc") or {}
    dong_ += ["", "## Bài học", bh.get("tom_tat") or "", "Từ khoá: " + ", ".join(bh.get("tu_khoa") or []), "",
              "Cần bác sĩ kiểm chứng."]
    return "\n".join(dong_)


# ─────────────────────────────────────────────────────────────────────────────────────────── CLI
# Lệnh GHI mà kết quả do mã tính và mở đường khoá lại khâu ⇒ qua chốt toàn vẹn bộ máy (21/12/2026). mo / cap-nhat / huy
# ghi nội dung do người/agent khai, tac-dong có --chay-thu và chỉ bổ sung khâu phải mở lại (chặt hơn, không nới).
LENH_CAN_BO_MAY = ("chuyen", "danh-gia", "dong")


def _qms(a: argparse.Namespace) -> Tuple[Path, Optional[str]]:
    if getattr(a, "he_thong", False):
        return Q.thu_muc_qms(None), None
    if not getattr(a, "study", None):
        raise SystemExit("cần --study <mã> hoặc --he-thong")
    if not Q.thu_muc_de_tai(a.study).is_dir():
        raise SystemExit(f"không có thư mục đề tài exports/{a.study}")
    return Q.thu_muc_qms(a.study), a.study


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="CAPA — khắc phục và phòng ngừa (hệ quản lý chất lượng nghiên cứu).")
    sub = ap.add_subparsers(dest="lenh", required=True)

    def _pham_vi(p: argparse.ArgumentParser) -> None:
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("--study")
        g.add_argument("--he-thong", action="store_true")

    def _tac_nhan(p: argparse.ArgumentParser) -> None:
        p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
        p.add_argument("--ma", dest="ma_tac_nhan", required=True,
                       help="mã tham chiếu của tác nhân (không email/họ tên)")

    p = sub.add_parser("mo"); _pham_vi(p); _tac_nhan(p); p.add_argument("--tu-tep", required=True)  # noqa: E702
    p = sub.add_parser("cap-nhat"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p.add_argument("--tu-tep", required=True)
    p = sub.add_parser("chuyen"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p.add_argument("--sang", required=True, choices=TRANG_THAI[:4]); p.add_argument("--ly-do", default="")  # noqa: E702
    p = sub.add_parser("tac-dong"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p.add_argument("--chay-thu", action="store_true", help="chỉ tính và in, không ghi")
    p = sub.add_parser("danh-gia"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p.add_argument("--lenh", dest="lenh_chay", required=True); p.add_argument("--ghi-chu", default="")  # noqa: E702
    p = sub.add_parser("dong"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p = sub.add_parser("huy"); p.add_argument("ma"); _pham_vi(p); _tac_nhan(p)  # noqa: E702
    p.add_argument("--ly-do", required=True)
    p = sub.add_parser("xac-nhan-pi"); p.add_argument("ma"); p.add_argument("--study", required=True)  # noqa: E702
    p.add_argument("--ma-pi", required=True)
    p = sub.add_parser("ds"); _pham_vi(p); p.add_argument("--mo", action="store_true")  # noqa: E702
    p = sub.add_parser("xem"); p.add_argument("ma"); _pham_vi(p)  # noqa: E702
    p = sub.add_parser("kiem"); _pham_vi(p); p.add_argument("--hom-nay")  # noqa: E702
    tho = list(sys.argv[1:] if argv is None else argv)
    if tho[:1] == ["xem"] and "--ma" in tho:
        tho.remove("--ma")  # hòm việc của repo gốc in «xem --study <mã> --ma <MÃ>»: bỏ chữ cờ, mã thành tham số thường
    a = ap.parse_args(tho)

    if a.lenh == "xac-nhan-pi":
        qd = Q.thu_muc_qms(a.study)
        if not sys.stdin.isatty():
            print("❌ xác nhận PI chỉ nhận từ terminal thật do PI tự gõ (không nhận từ ống dẫn/agent)", file=sys.stderr)
            return 2
        print(bao_cao_md(doc_capa(qd, a.ma)))
        cau = CAU_XAC_NHAN_PI.format(ma=a.ma)
        print(f"\nPI gõ đúng câu sau để xác nhận (Enter trống = KHÔNG xác nhận):\n  {cau}")
        try:
            xac_nhan_pi(qd, a.ma, a.ma_pi, input("> "))
        except ValueError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            return 2
        print(f"✅ PI đã xác nhận {a.ma}")
        return 0

    qd, study = _qms(a)
    tn = {"vai": getattr(a, "vai", "he_thong"), "ma": getattr(a, "ma_tac_nhan", "")}
    if a.lenh in LENH_CAN_BO_MAY:
        # CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — P0, F3): chuyển trạng thái / đánh giá hiệu lực / đóng CAPA quyết định khâu
        # được khoá lại — điều kiện do MÃ tính, mã cũ trên đĩa thì điều kiện cũ.
        import toan_ven_bo_may as TVBM  # noqa: PLC0415

        TVBM.dung_neu_bo_may_lech(qd, f"capa {a.lenh} {a.ma}")
    try:
        if a.lenh == "mo":
            c = mo(qd, Q.doc_json(Path(a.tu_tep)), tn, study=study)
            print(f"✅ đã mở {c['ma']} (hạn {c['han_xu_ly']})")
        elif a.lenh == "cap-nhat":
            c = cap_nhat(qd, a.ma, Q.doc_json(Path(a.tu_tep)), tn)
            print(f"✅ đã cập nhật {c['ma']}")
        elif a.lenh == "chuyen":
            c = chuyen(qd, a.ma, a.sang, tn, a.ly_do)
            print(f"✅ {c['ma']} → {c['trang_thai']}")
        elif a.lenh == "tac-dong":
            kq = tac_dong(qd, a.ma, tn, chay_thu=a.chay_thu)
            c = kq["capa"]
            print(("✅ đã ghi" if kq["da_ghi"] else "🔎 chạy thử (chưa ghi)") + f" tác động của {c['ma']}:")
            for x in in_tac_dong(c if kq["tac_dong"].get("do_duoc") else
                                 dict(c, anh_huong=dict(c.get("anh_huong") or {}, tac_dong=kq["tac_dong"]))):
                print(f"  {x}")
            if kq["them"]:
                print(f"  ＋ thêm vào khâu phải mở lại: {', '.join(kq['them'])}")
            if kq["lui"]:
                print("  ↩ lộ khâu mới phải mở ⇒ CAPA quay về DANG_KHAC_PHUC")
            for x in kq["con_thieu"]:
                print(f"  ⛔ còn thiếu ở {c['trang_thai']}: {x}")
            if not kq["tac_dong"].get("do_duoc"):
                return 2
            return 1 if kq["con_thieu"] else 0
        elif a.lenh == "danh-gia":
            c = danh_gia(qd, a.ma, a.lenh_chay, tn, ghi_chu=a.ghi_chu)
            d = c["danh_gia_hieu_luc"][-1]
            print(f"{'✅' if d['dat'] else '🔴'} đánh giá hiệu lực {c['ma']}: mã thoát {d['ma_thoat']}")
            return 0 if d["dat"] else 1
        elif a.lenh == "dong":
            c = dong(qd, a.ma, tn)
            print(f"✅ đã ĐÓNG {c['ma']}")
        elif a.lenh == "huy":
            c = huy(qd, a.ma, a.ly_do, tn)
            print(f"✅ đã huỷ {c['ma']}")
        elif a.lenh == "ds":
            for c in ds_capa(qd):
                if a.mo and c.get("trang_thai") in ("DONG", "HUY"):
                    continue
                # ⛔ đứng TRƯỚC mô tả để governor (④ cắt 160 ký tự) luôn thấy — bước 3, 03/12/2026
                td = " ⛔ thiếu/cũ danh sách khâu bị ảnh hưởng (capa.py tac-dong)" if (
                    c.get("trang_thai") not in ("DONG", "HUY") and not c.get("_hong") and loi_tac_dong(c)) else ""
                # 05/12/2026 (M4): khâu khai phải mở lại mà chưa mở phiên bản mới — governor ④ thấy qua dòng này
                if c.get("trang_thai") in KHAU_PHAI_DA_MO and not c.get("_hong"):
                    try:
                        chua = khau_chua_mo_theo_capa(qd, c)
                    except (ValueError, OSError):
                        td = " ⛔ chưa đo được khâu đã mở (so_khoa/vết)" + td
                    else:
                        if chua:
                            td = f" ⛔ chưa mở lại {','.join(chua)} (so_khoa mo)" + td
                print(f"{c.get('ma')}  {c.get('trang_thai', '?'):<22} {c.get('muc_do', '?'):<13} "
                      f"hạn {c.get('han_xu_ly')}{td}"
                      f" — {((c.get('van_de') or {}).get('mo_ta') or '')[:90]}")
        elif a.lenh == "xem":
            print(bao_cao_md(doc_capa(qd, a.ma)))
        elif a.lenh == "kiem":
            kq = kiem_so(qd, a.hom_nay)
            dem = ", ".join(f"{k} {v}" for k, v in kq["dem"].items() if v)
            print(f"{'🔴' if kq['do'] else ('🟡' if kq['vang'] else '🟢')} CAPA {qd.as_posix()}: {kq['tong']} bản ghi"
                  + (f" ({dem})" if dem else ""))
            for x in kq["do"]:
                print(f"  🔴 {x}")
            for x in kq["vang"]:
                print(f"  🟡 {x}")
            return 1 if kq["do"] else 0
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
