#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KIỂM CHỨNG HỆ THỐNG (Validation Framework) — mỗi yêu cầu của Research Governor có test VÀ đột biến bị bắt
(03/12/2026).

VÌ SAO CÓ
=========
Bác sĩ yêu cầu 03/12/2026: «Hãy tiếp tục hoàn thiện cho hệ thống giúp tôi với các vấn đề Validation Framework (kiểm
chứng hệ thống), Meta-Governance (giám sát Agent), và Regulatory Layer (gắn chặt với các chuẩn quốc tế).»
Đo trước khi xây: sổ đột biến định kỳ (`config/dot_bien_dinh_ky.json`) chưa có mục nào cho chốt lõi của Research
Governor; thử làm yếu từng chốt R-01…R-21 thì 8 đột biến SỐNG SÓT (test vẫn xanh) — 6 lỗ được bịt bằng test mới cùng
ngày. Một yêu cầu «có công cụ» chưa phải là yêu cầu ĐÃ KIỂM CHỨNG: phải có test chạy được, và test đó phải ĐỎ khi chốt
bị làm yếu.

LÀM GÌ
======
  `kiem`   (nhanh, chỉ đọc) — với MỌI yêu cầu R của hiến chương `config/research_governor.json`:
           1. cấu hình `config/kiem_chung_he_thong.json` khai test + mã đột biến; mã có trong sổ đột biến; đoạn `cu`
              xuất hiện đúng MỘT lần (sổ lệch mã ⇒ thiếu phép kiểm); test của đột biến nằm trong test khai;
           2. đọc bản ghi lượt chạy gần nhất `state/kiem_chung/ket-qua-gan-nhat.json` và so DẤU VÂN TAY (blob HEAD của
              mọi test, tệp bị đột biến, công cụ đo của yêu cầu): đổi tệp, có thay đổi chưa commit, hay quá `han_ngay`
              ⇒ CẦN KIỂM LẠI.
  `chay`   — chạy test + đột biến trên worktree TẠM của HEAD (không đụng cây đang làm), `--ghi` lưu bản ghi.
  `bao-cao` — bảng một trang theo yêu cầu.

Trạng thái mỗi yêu cầu: DAT · HONG (test đỏ hoặc đột biến sống sót) · THIEU_PHEP_KIEM · CHUA_KIEM · CAN_KIEM_LAI ·
KHONG_DO_DUOC (vd thiếu repo gốc). Chỉ DAT là xanh; mọi trạng thái khác KHÔNG BAO GIỜ được tính là đạt.
Mã thoát (khớp `ma_thoat` trong JSON): 0 mọi yêu cầu ĐẠT · 1 có yêu cầu HỎNG/THIẾU PHÉP KIỂM hoặc cấu hình lệch hiến
chương · 2 còn yêu cầu chưa đo được (chưa kiểm, cần kiểm lại, không đo được) mà không có lỗi loại 1.
Ranh giới: không ký, không ghi sổ cái, không sửa chốt; chỉ ghi bản ghi trạng thái dưới `state/` (bị git bỏ qua).

Dùng:  python3 tools/kiem_chung_he_thong.py kiem [--json]
       python3 tools/kiem_chung_he_thong.py chay [--yeu-cau R-01,R-05] [--ghi] [--json]
       python3 tools/kiem_chung_he_thong.py bao-cao
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))
import governor_nghien_cuu as G  # noqa: E402
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402

TEP_CAU_HINH = REPO / "config" / "kiem_chung_he_thong.json"
TEP_KET_QUA = REPO / "state" / "kiem_chung" / "ket-qua-gan-nhat.json"
SCHEMA = "ebm.kiem_chung_he_thong/1"
SCHEMA_KQ = "ebm.kiem_chung_ket_qua/1"
DAT, HONG, THIEU = "DAT", "HONG", "THIEU_PHEP_KIEM"
CHUA_KIEM, CAN_KIEM_LAI, KHONG_DO = "CHUA_KIEM", "CAN_KIEM_LAI", "KHONG_DO_DUOC"
LENH_CHAY = "python3 tools/kiem_chung_he_thong.py chay --ghi"
NHAN = {DAT: "🟢 đạt", HONG: "🔴 hỏng", THIEU: "🔴 thiếu phép kiểm", CHUA_KIEM: "⚪ chưa kiểm",
        CAN_KIEM_LAI: "⚪ cần kiểm lại", KHONG_DO: "⚪ chưa đo được"}

Git = Callable[[Path, List[str]], Tuple[int, str]]


def _git_that(thu_muc: Path, args: List[str]) -> Tuple[int, str]:
    try:
        r = subprocess.run(["git", "-C", str(thu_muc), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return r.returncode, r.stdout


def co_goc(goc: Optional[Path]) -> bool:
    """Repo gốc EBM có mặt (có thư mục tools/)? Vắng ⇒ phần của repo gốc là ⚪, không bao giờ tính đạt."""
    return bool(goc) and (Path(goc) / "tools").is_dir()


# ───────────────────────────────────────────────────────────────────────────── cấu hình + cấu trúc
def doc_nguon(repo: Path = REPO) -> Tuple[Any, Any, Any]:
    """(cấu hình, danh sách yêu cầu của hiến chương, sổ đột biến theo mã) — tệp hỏng ⇒ None tương ứng."""
    ch = G._doc_json(repo / "config" / "kiem_chung_he_thong.json")
    hc = G._doc_json(repo / "config" / "research_governor.json")
    so_tho = G._doc_json(repo / "config" / "dot_bien_dinh_ky.json")
    r = hc.get("yeu_cau") if isinstance(hc, dict) else None
    so = None
    if isinstance(so_tho, dict) and isinstance(so_tho.get("dot_bien"), list):
        so = {m["ma"]: m for m in so_tho["dot_bien"] if isinstance(m, dict) and m.get("ma")}
    return ch, (r if isinstance(r, list) else None), so


def _dem(p: Path, cu: str) -> int:
    try:
        return p.read_text(encoding="utf-8").count(cu)
    except OSError:
        return -1


def kiem_cau_truc(ch: Any, yeu_cau: Any, so: Any, repo: Path, goc: Optional[Path]
                  ) -> Tuple[List[str], Dict[str, List[str]], Dict[str, List[str]]]:
    """(lỗi chung, thiếu phép kiểm theo R, chưa đo được theo R). Chỉ đọc tệp, không chạy gì."""
    loi: List[str] = []
    thieu: Dict[str, List[str]] = {}
    khong_do: Dict[str, List[str]] = {}
    if not isinstance(ch, dict) or ch.get("schema") != SCHEMA or not isinstance(ch.get("yeu_cau"), dict):
        return [f"cấu hình kiểm chứng hỏng hoặc sai schema (cần {SCHEMA})"], thieu, khong_do
    if not isinstance(yeu_cau, list) or not yeu_cau:
        return ["không đọc được tầng yêu cầu của hiến chương"], thieu, khong_do
    if not isinstance(so, dict):
        return ["không đọc được sổ đột biến config/dot_bien_dinh_ky.json"], thieu, khong_do
    ma_r = [str(x.get("ma")) for x in yeu_cau if isinstance(x, dict)]
    for r in sorted(set(ch["yeu_cau"]) - set(ma_r)):
        loi.append(f"cấu hình khai {r} nhưng hiến chương không có yêu cầu này")
    goc_ok = co_goc(goc)
    for r in ma_r:
        t, kd = thieu.setdefault(r, []), khong_do.setdefault(r, [])
        e = ch["yeu_cau"].get(r)
        if not isinstance(e, dict):
            t.append("chưa khai phép kiểm (test + đột biến)")
            continue
        test, test_goc = list(e.get("test") or []), list(e.get("test_goc") or [])
        db, db_goc = list(e.get("dot_bien") or []), list(e.get("dot_bien_goc") or [])
        if not test and not test_goc:
            t.append("không có test")
        if not db and not db_goc:
            t.append("không có đột biến chứng minh test bắt được chốt")
        for x in test:
            if not (repo / x).is_file():
                t.append(f"test không tồn tại: {x}")
        for ma in db:
            m = so.get(ma)
            if not m:
                t.append(f"mã đột biến {ma} không có trong sổ đột biến")
                continue
            if m.get("test") not in test:
                t.append(f"{ma}: test của đột biến ({m.get('test')}) không nằm trong test khai")
            n = _dem(repo / str(m.get("tep")), str(m.get("cu")))
            if n != 1:
                t.append(f"{ma}: đoạn «cu» xuất hiện {n} lần trong {m.get('tep')} — sổ lệch mã")
        if (test_goc or db_goc) and not goc_ok:
            kd.append("thiếu repo gốc EBM (đặt EBM_WORKSPACE_ROOT) — phần repo gốc chưa đo được")
            continue
        for x in test_goc:
            if not (Path(goc) / x).is_file():
                t.append(f"test repo gốc không tồn tại: {x}")
        for m in db_goc:
            if not isinstance(m, dict) or not all(m.get(k) for k in ("ma", "tep", "cu", "moi", "test")):
                t.append("dot_bien_goc thiếu khoá ma/tep/cu/moi/test")
                continue
            if m["test"] not in test_goc:
                t.append(f"{m['ma']}: test của đột biến không nằm trong test_goc")
            n = _dem(Path(goc) / m["tep"], m["cu"])
            if n != 1:
                t.append(f"{m['ma']}: đoạn «cu» xuất hiện {n} lần trong ../{m['tep']} — sổ lệch mã")
    return loi, thieu, khong_do


def tep_lien_quan(r: Dict[str, Any], e: Dict[str, Any], so: Dict[str, Any]) -> Tuple[Set[str], Set[str]]:
    """(tệp repo này, tệp repo gốc) quyết định kết quả kiểm chứng của một yêu cầu."""
    yk: Set[str] = set(e.get("test") or [])
    gp: Set[str] = set(e.get("test_goc") or [])
    for ma in e.get("dot_bien") or []:
        m = so.get(ma) or {}
        yk.update(x for x in (m.get("tep"), m.get("test")) if x)
    for m in e.get("dot_bien_goc") or []:
        gp.update(x for x in (m.get("tep"), m.get("test")) if x)
    for d in r.get("do_bang") or []:
        (gp.add(d[3:]) if str(d).startswith("../") else yk.add(str(d)))
    return yk, gp


def _blob(thu_muc: Path, ds: Set[str], git: Git) -> Optional[Dict[str, str]]:
    if not ds:
        return {}
    rc, out = git(thu_muc, ["ls-tree", "HEAD", "--", *sorted(ds)])
    if rc != 0:
        return None
    ra = {p: "THIEU" for p in ds}
    for dong in out.splitlines():
        dau, _, duong = dong.partition("\t")
        phan = dau.split()
        if len(phan) == 3 and duong in ra:
            ra[duong] = phan[2]
    return ra


def van_tay(repo: Path, goc: Optional[Path], yk: Set[str], gp: Set[str], git: Git = _git_that) -> Optional[str]:
    """Dấu vân tay = sha256 của (đường dẫn, blob HEAD) mọi tệp liên quan. Không đọc được HEAD ⇒ None."""
    a = _blob(repo, yk, git)
    b = _blob(Path(goc), gp, git) if gp else {}
    if a is None or b is None:
        return None
    dong = [f"yk:{k}:{v}" for k, v in sorted(a.items())] + [f"goc:{k}:{v}" for k, v in sorted(b.items())]
    return hashlib.sha256("\n".join(dong).encode("utf-8")).hexdigest()


def ban_nhap(repo: Path, goc: Optional[Path], yk: Set[str], gp: Set[str], git: Git = _git_that) -> List[str]:
    """Tệp liên quan đang có thay đổi chưa commit — kết quả đã ghi (đo trên HEAD) không nói gì về chúng."""
    ra: List[str] = []
    for thu_muc, ds, tien_to in ((repo, yk, ""), (goc, gp, "../")):
        if not ds or thu_muc is None:
            continue
        rc, out = git(Path(thu_muc), ["status", "--porcelain", "--", *sorted(ds)])
        if rc == 0:
            ra += [tien_to + dong[3:].strip() for dong in out.splitlines() if dong.strip()]
    return ra


# ───────────────────────────────────────────────────────────────────────────── đánh giá
def _tuoi_ngay(luc: Any, bay_gio: dt.datetime) -> Optional[float]:
    try:
        t = dt.datetime.fromisoformat(str(luc))
    except (TypeError, ValueError):
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return (bay_gio - t).total_seconds() / 86400


def danh_gia(repo: Path = REPO, goc: Optional[Path] = None, *, ket_qua: Any = None, git: Git = _git_that,
             bay_gio: Optional[dt.datetime] = None) -> Dict[str, Any]:
    """Trạng thái kiểm chứng của MỌI yêu cầu, không chạy test (đọc bản ghi lượt chạy gần nhất)."""
    luc = (bay_gio or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    goc = G.goc_ebm() if goc is None else goc
    ch, yeu_cau, so = doc_nguon(repo)
    loi, thieu, khong_do = kiem_cau_truc(ch, yeu_cau, so, repo, goc)
    han = int((ch or {}).get("han_ngay") or 30) if isinstance(ch, dict) else 30
    ban_ghi = (ket_qua or {}).get("yeu_cau") if isinstance(ket_qua, dict) else None
    ban_ghi = ban_ghi if isinstance(ban_ghi, dict) else {}
    # Cấu hình/sổ đột biến hỏng ⇒ không yêu cầu nào có phép kiểm hợp lệ (trước đây: KeyError, công cụ sập).
    nguon_ok = (isinstance(ch, dict) and ch.get("schema") == SCHEMA and isinstance(ch.get("yeu_cau"), dict)
                and isinstance(so, dict))
    ds: List[Dict[str, Any]] = []
    for r in yeu_cau or []:
        if not isinstance(r, dict):
            continue
        ma = str(r.get("ma"))
        x: Dict[str, Any] = {"ma": ma, "ly_do": [], "lenh": ""}
        if not nguon_ok:
            x.update(trang_thai=THIEU, ly_do=list(loi) or ["cấu hình kiểm chứng hỏng"],
                     lenh="config/kiem_chung_he_thong.json")
        elif thieu.get(ma):
            x.update(trang_thai=THIEU, ly_do=thieu[ma], lenh="config/kiem_chung_he_thong.json")
        elif khong_do.get(ma):
            x.update(trang_thai=KHONG_DO, ly_do=khong_do[ma])
        else:
            yk, gp = tep_lien_quan(r, ch["yeu_cau"][ma], so)
            vt = van_tay(repo, goc, yk, gp, git)
            rec = ban_ghi.get(ma) if isinstance(ban_ghi.get(ma), dict) else None
            nhap = ban_nhap(repo, goc, yk, gp, git)
            tuoi = _tuoi_ngay((rec or {}).get("luc"), luc)
            if vt is None:
                x.update(trang_thai=KHONG_DO, ly_do=["không đọc được HEAD của repo"])
            elif rec is None:
                x.update(trang_thai=CHUA_KIEM, ly_do=["chưa có lượt kiểm chứng nào được ghi"], lenh=LENH_CHAY)
            elif rec.get("van_tay") != vt:
                x.update(trang_thai=CAN_KIEM_LAI, ly_do=["tệp liên quan đã đổi từ lần kiểm trước"], lenh=LENH_CHAY)
            elif nhap:
                x.update(trang_thai=CAN_KIEM_LAI, lenh=LENH_CHAY,
                         ly_do=["có thay đổi chưa commit: " + ", ".join(nhap[:5])])
            elif rec.get("ket") == HONG:
                x.update(trang_thai=HONG, ly_do=list(rec.get("chi_tiet") or ["lượt trước HỎNG"]), lenh=LENH_CHAY)
            elif rec.get("ket") != DAT:
                x.update(trang_thai=KHONG_DO, ly_do=list(rec.get("chi_tiet") or ["lượt trước không đo được"]),
                         lenh=LENH_CHAY)
            elif tuoi is None or tuoi > han:
                x.update(trang_thai=CAN_KIEM_LAI, lenh=LENH_CHAY,
                         ly_do=[f"lần kiểm cũ {'?' if tuoi is None else f'{tuoi:.0f}'} ngày (hạn {han})"])
            else:
                x.update(trang_thai=DAT, so_test=rec.get("so_test"), so_dot_bien=rec.get("so_dot_bien"))
        ds.append(x)
    dem = {k: sum(1 for x in ds if x["trang_thai"] == k) for k in NHAN}
    if loi or dem[HONG] or dem[THIEU]:
        ma_thoat = 1
    elif not ds or any(x["trang_thai"] != DAT for x in ds):
        ma_thoat = 2
    else:
        ma_thoat = 0
    return {"schema": SCHEMA_KQ, "luc": luc.isoformat(timespec="seconds"), "loi_chung": loi, "yeu_cau": ds,
            "tong": dem, "ket_qua_luc": (ket_qua or {}).get("luc") if isinstance(ket_qua, dict) else None,
            "ma_thoat": ma_thoat}


# ───────────────────────────────────────────────────────────────────────────── chạy
def _xoa_ban_sao(repo: Path, ban: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(ban)], capture_output=True,
                   text=True, encoding="utf-8", errors="replace")


def _chay_mot_ben(repo: Path, tests: Set[str], muts: List[Dict[str, Any]], *, tao: Callable, chay_test: Callable,
                  thu: Callable, xoa: Callable) -> Optional[Tuple[Dict[str, int], Dict[str, Dict[str, Any]]]]:
    """Chạy test + đột biến trên worktree TẠM của HEAD. Không tạo được worktree ⇒ None (chưa đo được)."""
    if not tests and not muts:
        return {}, {}
    ban = tao(repo)
    if ban is None:
        return None
    try:
        rc = {t: chay_test(ban, t) for t in sorted(tests | {m["test"] for m in muts})}
        kq: Dict[str, Dict[str, Any]] = {}
        for m in muts:
            if rc.get(m["test"]) != 0:
                kq[m["ma"]] = {"ket_qua": "khong_do", "ly_do": f"nền đỏ: {m['test']} (mã {rc.get(m['test'])})"}
            else:
                kq[m["ma"]] = thu(ban, m)
        return rc, kq
    finally:
        xoa(repo, ban)


def chay(chon: Optional[List[str]] = None, repo: Path = REPO, goc: Optional[Path] = None, *,
         tao: Callable = KDB.tao_ban_sao, chay_test: Callable = KDB.chay_test, thu: Callable = KDB.thu_dot_bien,
         xoa: Callable = _xoa_ban_sao, git: Git = _git_that, bay_gio: Optional[dt.datetime] = None
         ) -> Dict[str, Any]:
    """Chạy test + đột biến cho các yêu cầu được chọn; trả bản ghi lượt chạy (chưa lưu)."""
    luc = (bay_gio or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    goc = G.goc_ebm() if goc is None else goc
    ch, yeu_cau, so = doc_nguon(repo)
    loi, thieu, khong_do = kiem_cau_truc(ch, yeu_cau, so, repo, goc)
    ban_ghi: Dict[str, Dict[str, Any]] = {}
    if loi:
        return {"schema": SCHEMA_KQ, "luc": luc.isoformat(timespec="seconds"), "loi_chung": loi, "yeu_cau": {}}
    R = {str(r.get("ma")): r for r in yeu_cau if isinstance(r, dict)}
    chon_r = [r for r in R if not chon or r in chon]
    chay_duoc = [r for r in chon_r if not thieu.get(r) and not khong_do.get(r)]
    for r in chon_r:
        if thieu.get(r) or khong_do.get(r):
            ban_ghi[r] = {"ket": THIEU if thieu.get(r) else KHONG_DO, "chi_tiet": thieu.get(r) or khong_do.get(r),
                          "luc": luc.isoformat(timespec="seconds"), "van_tay": None}
    e = ch["yeu_cau"]
    t_yk = {t for r in chay_duoc for t in e[r].get("test") or []}
    m_yk = [so[ma] for ma in sorted({ma for r in chay_duoc for ma in e[r].get("dot_bien") or []})]
    t_g = {t for r in chay_duoc for t in e[r].get("test_goc") or []}
    m_g = [m for r in chay_duoc for m in e[r].get("dot_bien_goc") or []]
    ben_yk = _chay_mot_ben(repo, t_yk, m_yk, tao=tao, chay_test=chay_test, thu=thu, xoa=xoa)
    ben_g = _chay_mot_ben(Path(goc), t_g, m_g, tao=tao, chay_test=chay_test, thu=thu, xoa=xoa) if (t_g or m_g) \
        else ({}, {})
    for r in chay_duoc:
        er = e[r]
        chi: List[str] = []
        khong: List[str] = []
        for ben, tests, muts, tt in ((ben_yk, er.get("test") or [], er.get("dot_bien") or [], ""),
                                     (ben_g, er.get("test_goc") or [], [m["ma"] for m in er.get("dot_bien_goc") or []],
                                      "../")):
            if not tests and not muts:
                continue
            if ben is None:
                khong.append(f"không tạo được worktree tạm cho {'repo gốc' if tt else 'repo này'}")
                continue
            rc, kq = ben
            chi += [f"test đỏ: {tt}{t} (mã {rc.get(t)})" for t in tests if rc.get(t) != 0]
            for ma in muts:
                k = kq.get(ma) or {}
                if k.get("ket_qua") == "song_sot":
                    chi.append(f"đột biến SỐNG SÓT: {ma}")
                elif k.get("ket_qua") != "bat_duoc":
                    khong.append(f"đột biến {ma} không đo được: {k.get('ly_do') or k.get('ket_qua')}")
        yk, gp = tep_lien_quan(R[r], er, so)
        ket = HONG if chi else (KHONG_DO if khong else DAT)
        ban_ghi[r] = {"ket": ket, "chi_tiet": chi + khong, "luc": luc.isoformat(timespec="seconds"),
                      "van_tay": van_tay(repo, goc, yk, gp, git),
                      "so_test": len(er.get("test") or []) + len(er.get("test_goc") or []),
                      "so_dot_bien": len(er.get("dot_bien") or []) + len(er.get("dot_bien_goc") or [])}
    return {"schema": SCHEMA_KQ, "luc": luc.isoformat(timespec="seconds"), "loi_chung": [], "yeu_cau": ban_ghi}


def gop_ghi(moi: Dict[str, Any], tep: Path = TEP_KET_QUA) -> Path:
    """Gộp bản ghi lượt mới vào bản ghi cũ (giữ yêu cầu không chạy lại) rồi ghi nguyên tử."""
    cu = G._doc_json(tep)
    yc = dict((cu or {}).get("yeu_cau") or {}) if isinstance(cu, dict) else {}
    yc.update(moi.get("yeu_cau") or {})
    G._ghi_json_nguyen_tu(tep, {"schema": SCHEMA_KQ, "luc": moi.get("luc"), "yeu_cau": yc})
    return tep


# ───────────────────────────────────────────────────────────────────────────── báo cáo
def bao_cao_md(kq: Dict[str, Any]) -> str:
    d = ["# Kiểm chứng hệ thống — Research Governor", "",
         f"Đánh giá lúc {kq.get('luc')} · bản ghi lượt chạy: {kq.get('ket_qua_luc') or 'chưa có'}", ""]
    for x in kq.get("loi_chung") or []:
        d.append(f"- 🔴 {x}")
    d += ["| Yêu cầu | Trạng thái | Ghi chú |", "|---|---|---|"]
    for x in kq.get("yeu_cau") or []:
        ghi = "; ".join(x.get("ly_do") or []) or (f"{x.get('so_test')} test · {x.get('so_dot_bien')} đột biến bị bắt"
                                                    if x["trang_thai"] == DAT else "")
        d.append(f"| {x['ma']} | {NHAN.get(x['trang_thai'], x['trang_thai'])} | {ghi.replace('|', '/')} |")
    tg = kq.get("tong") or {}
    d += ["", "Tổng: " + " · ".join(f"{NHAN[k]} {tg.get(k, 0)}" for k in NHAN),
          "Chỉ «đạt» là xanh; ⚪ không bao giờ được tính là đạt. Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Kiểm chứng hệ thống — test + đột biến cho mọi yêu cầu của governor")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    c = sub.add_parser("chay")
    c.add_argument("--yeu-cau", default="", help="chỉ các yêu cầu, ngăn bằng dấu phẩy (vd R-01,R-05)")
    c.add_argument("--ghi", action="store_true", help="lưu bản ghi vào state/kiem_chung/")
    c.add_argument("--json", action="store_true")
    sub.add_parser("bao-cao")
    a = ap.parse_args(argv)
    if a.lenh == "chay":
        chon = [x.strip() for x in a.yeu_cau.split(",") if x.strip()] or None
        moi = chay(chon)
        if a.ghi and not moi.get("loi_chung"):
            gop_ghi(moi)
        if a.json:
            print(json.dumps(moi, ensure_ascii=False, indent=1))
        else:
            for r, x in sorted((moi.get("yeu_cau") or {}).items()):
                print(f"{r}: {NHAN.get(x['ket'], x['ket'])}" + (f" — {'; '.join(x['chi_tiet'])}" if x["chi_tiet"]
                                                               else ""))
            for x in moi.get("loi_chung") or []:
                print(f"🔴 {x}")
        kq = danh_gia(ket_qua=G._doc_json(TEP_KET_QUA)) if a.ghi else None
        if moi.get("loi_chung") or any(x["ket"] in (HONG, THIEU) for x in (moi.get("yeu_cau") or {}).values()):
            return 1
        if any(x["ket"] != DAT for x in (moi.get("yeu_cau") or {}).values()):
            return 2
        return kq["ma_thoat"] if kq is not None and not chon else 0
    kq = danh_gia(ket_qua=G._doc_json(TEP_KET_QUA))
    if a.lenh == "bao-cao":
        print(bao_cao_md(kq))
        return kq["ma_thoat"]
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(bao_cao_md(kq))
    return kq["ma_thoat"]


if __name__ == "__main__":
    sys.exit(main())
