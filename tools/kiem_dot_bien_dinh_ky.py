#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KIỂM ĐỘT BIẾN ĐỊNH KỲ — chốt nào bị làm yếu mà test vẫn xanh thì báo đỏ (23/11/2026).

VÌ SAO CÓ
=========
Bác sĩ duyệt (23/11/2026) đề xuất «kiểm đột biến chạy định kỳ để chốt không mục dần». Trước đây mỗi agent tự kiểm đột
biến bằng script tạm lúc viết chốt; sau đó không ai đo lại, nên một lần sửa test (nới điều kiện, đổi tên) có thể làm
chốt mất tác dụng mà CI vẫn xanh. Sổ `config/dot_bien_dinh_ky.json` giữ các đột biến của chốt quan trọng; công cụ này
áp từng đột biến, chạy đúng test khai báo và đòi test ĐỎ.

LÀM GÌ
======
  1. Kiểm sổ: mỗi đoạn `cu` phải xuất hiện ĐÚNG MỘT lần trong `tep` — lệch ⇒ ĐỎ (sửa chốt thì sửa sổ cùng lúc).
  2. Lượt nền: mọi test khai báo phải XANH khi chưa đột biến — nền đỏ ⇒ không đo được đột biến, báo ĐỎ.
  3. Từng đột biến: thay `cu` bằng `moi`, xoá __pycache__, chạy test; test đỏ = «bắt được», test xanh = «SỐNG SÓT» ⇒ ĐỎ.
     Tệp LUÔN được phục hồi nguyên byte (kể cả khi ngắt giữa chừng).
  4. ⚪ CHƯA ĐO ĐƯỢC (07/12/2026): `--chi` nêu mã không có trong sổ của bản được đo, hoặc không còn đột biến nào để
     chạy ⇒ liệt kê mã vắng, mã thoát 2 — «0 đột biến» KHÔNG BAO GIỜ được in thành kết quả đạt. Mã chỉ có
     trong sổ ở thư mục làm việc (chưa commit) thì gợi ý commit rồi chạy lại; mã là tiền tố thì gợi ý mã đầy đủ.
  5. Tiến độ + thời gian (10/12/2026): mỗi đột biến xong in NGAY một dòng «[i/n] ✅|❌ <mã> <giây> s» ra stderr (flush)
     để log CI hiện tiến độ thật; kết quả ghi `giay` từng đột biến, `nen_giay` từng test nền, `tong_giay`; bản in cuối
     nêu tổng thời gian và năm đột biến chậm nhất — số liệu để cân mảnh CI bằng thời gian THẬT của máy CI (Mac nhanh hơn
     máy CI ≈ ≥ 1,8×, nên không lấy số đo Mac thay).
  Mặc định đo trên một worktree TẠM của HEAD (rồi xoá) để không làm tiến trình khác trong cùng worktree nạp nhầm
  mã đột biến; `--tai-cho` đột biến ngay trong repo — chỉ cho bản checkout dùng một lần (CI).
  6. Song song (16/12/2026): `--song-song N` chia các đột biến cần chạy thành ≤ N nhóm theo TỆP TEST (cân theo giờ, cùng
     thuật toán LPT với `chia_manh_dot_bien`), mỗi nhóm chạy trên MỘT cây riêng (luồng 0 dùng cây được đo; luồng khác
     dùng bản chép của nó — `--tai-cho`: chép nguyên thư mục kể cả `.git`; mặc định: thêm worktree tạm của HEAD) với
     TMPDIR/TMP/TEMP riêng, nên đột biến của luồng này không bao giờ lọt vào test của luồng kia. Hợp các nhóm = đúng
     tập đột biến được yêu cầu, rời nhau (kiểm trước khi chạy, lệch ⇒ ValueError); lượt nền, tiêu chí bắt/sống sót và mã
     thoát y hệt chạy tuần tự. Lý do: đo 13–16/12/2026, tài khoản GitHub có trần 20 job đồng thời và chạm trần ~60%
     thời gian hoạt động; job đột biến chiếm 31% phút-runner mà chỉ dùng 1 trong 4 nhân của máy CI.

SỔ = TỆP GỐC + THƯ MỤC MẢNH (08/12/2026)
=========================================
Đo ngày 08/12/2026: 16 PR mở cùng NỐI mục vào cuối mảng `dot_bien` của MỘT tệp `config/dot_bien_dinh_ky.json` ⇒ hai PR
bất kỳ xung đột văn bản; gộp một PR là mọi PR còn lại phải gộp lại nhánh gốc và chạy lại toàn bộ CI (40–60 phút/lượt).
Bảo vệ nhánh không đòi nhánh cập nhật (`strict=false`) — PR KHÔNG xung đột văn bản gộp được ngay, nên nút thắt là chính
tệp dùng chung. Sổ nay gồm tệp gốc (giữ nguyên, các PR đang mở vẫn gộp như cũ) + mọi tệp `config/dot_bien/*.json`
(cùng khuôn `{"dot_bien": [...]}`), đọc theo thứ tự: tệp gốc trước, rồi các mảnh theo tên tệp.
  • ĐỘT BIẾN MỚI: thêm MỘT tệp mảnh riêng cho PR, ví dụ `config/dot_bien/g0-chuan-2026-2-20261208.json` — KHÔNG nối vào
    tệp gốc nữa (nối vào tệp gốc là tái tạo xung đột dây chuyền).
  • Fail-closed: mã trùng giữa bất kỳ hai nguồn (tệp gốc/mảnh) ⇒ sổ hỏng (bản sao xung đột OneDrive « 2.json» cũng bị
    bắt ở đây); mảnh không đọc được, không có mảng `dot_bien` hoặc mảng rỗng ⇒ sổ hỏng. Tệp không đuôi `.json` trong
    thư mục mảnh (README) không được đọc.
Mã thoát: 0 mọi đột biến bị bắt · 1 có đột biến sống sót / sổ lệch / nền đỏ · 2 không đo được (thiếu sổ, thiếu pytest,
mã `--chi` vắng khỏi sổ, 0 đột biến để chạy). Đỏ (1) thắng ⚪ (2) khi cùng có.

Dùng:  python tools/kiem_dot_bien_dinh_ky.py [--chi MA[,MA…]] [--json] [--goc <thư mục repo>] [--tai-cho]
                                            [--song-song N]
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

GOC = Path(__file__).resolve().parents[1]
SO = "config/dot_bien_dinh_ky.json"
THU_MUC_MANH = "config/dot_bien"   # mảnh sổ: mỗi PR thêm một tệp *.json riêng (08/12/2026)
THOI_HAN = 900   # giây mỗi lượt pytest


def cac_tep_so(goc: Path) -> List[Path]:
    """Các tệp tạo nên sổ, đúng thứ tự đọc: tệp gốc trước, rồi mảnh `config/dot_bien/*.json` theo tên tệp."""
    thu_muc = goc / THU_MUC_MANH
    manh = sorted(p for p in thu_muc.glob("*.json") if p.is_file()) if thu_muc.is_dir() else []
    return [goc / SO, *manh]


def doc_so_tho(goc: Path) -> List[Dict[str, Any]]:
    """Mọi mục của tệp gốc + các mảnh, CHƯA kiểm khoá/mã trùng. Tệp không đọc được hoặc không có mảng «dot_bien»
    ⇒ OSError/ValueError (sổ hỏng không được coi là rỗng); mảnh có mảng rỗng ⇒ ValueError (mảnh không đóng góp gì
    là dấu hiệu ghi nhầm)."""
    ds: List[Dict[str, Any]] = []
    for p in cac_tep_so(goc):
        ten = p.relative_to(goc).as_posix()
        du = json.loads(p.read_text(encoding="utf-8"))
        muc = du.get("dot_bien") if isinstance(du, dict) else None
        if not isinstance(muc, list) or not muc:
            raise ValueError(f"{ten}: không có danh sách «dot_bien» (hoặc danh sách rỗng)")
        ds.extend(muc)
    return ds


def doc_so(goc: Path) -> List[Dict[str, Any]]:
    """Danh sách đột biến của sổ (tệp gốc + mảnh); thiếu khoá bắt buộc hoặc mã trùng ⇒ ValueError."""
    ds = doc_so_tho(goc)
    dem: Dict[str, int] = {}
    for m in ds:
        if not isinstance(m, dict):
            raise ValueError(f"mục không phải đối tượng JSON: {m!r}")
        thieu = [k for k in ("ma", "tep", "cu", "moi", "test") if not isinstance(m.get(k), str) or not m.get(k)]
        if thieu:
            raise ValueError(f"mục {m.get('ma', '?')} thiếu khoá {thieu}")
        if m["cu"] == m["moi"]:
            raise ValueError(f"mục {m['ma']}: «moi» trùng «cu» — không phải đột biến")
        dem[m["ma"]] = dem.get(m["ma"], 0) + 1
    trung = sorted(ma for ma, n in dem.items() if n > 1)
    if trung:
        raise ValueError(f"mã trùng giữa tệp gốc/các mảnh sổ: {', '.join(trung)} — mỗi mã phải duy nhất")
    return ds


def kiem_so(goc: Path, ds: List[Dict[str, Any]]) -> List[str]:
    """Lỗi sổ lệch mã: tệp vắng hoặc đoạn `cu` không xuất hiện đúng một lần."""
    loi = []
    for m in ds:
        p = goc / m["tep"]
        if not p.is_file():
            loi.append(f"{m['ma']}: không có tệp {m['tep']}")
            continue
        n = p.read_text(encoding="utf-8").count(m["cu"])
        if n != 1:
            loi.append(f"{m['ma']}: đoạn «cu» xuất hiện {n} lần trong {m['tep']} (cần đúng 1) — "
                       "sửa sổ cùng lúc sửa chốt")
    return loi


def _xoa_cache(goc: Path) -> None:
    for thu_muc in ("tools", "tests", "app", "runtime", "scripts"):
        for c in (goc / thu_muc).rglob("__pycache__") if (goc / thu_muc).is_dir() else ():
            shutil.rmtree(c, ignore_errors=True)


def chay_test(goc: Path, test: str, env: Optional[Dict[str, str]] = None) -> int:
    """Mã thoát pytest của một đích test (tệp hoặc node). `env` (chạy song song): môi trường riêng của luồng."""
    _xoa_cache(goc)
    try:
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", test],
                           cwd=goc, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=THOI_HAN, env=env)
        return r.returncode
    except subprocess.TimeoutExpired:
        return 124


def thu_dot_bien(goc: Path, m: Dict[str, Any], env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Áp một đột biến, chạy test, PHỤC HỒI tệp nguyên byte. Trả {ma, ket_qua: bat_duoc|song_sot, ma_pytest}."""
    p = goc / m["tep"]
    goc_bytes = p.read_bytes()
    bat_dau = time.perf_counter()
    try:
        p.write_bytes(goc_bytes.decode("utf-8").replace(m["cu"], m["moi"], 1).encode("utf-8"))
        rc = chay_test(goc, m["test"], env)
    finally:
        p.write_bytes(goc_bytes)
        _xoa_cache(goc)
    # mã 5 = pytest không thu được test nào: đích khai sai — không phải «bắt được»
    return {"ma": m["ma"], "chot": m.get("chot", ""), "ket_qua": "bat_duoc" if rc not in (0, 5) else "song_sot",
            "ma_pytest": rc, "giay": round(time.perf_counter() - bat_dau, 2)}


def in_tien_do(i: int, tong: int, x: Dict[str, Any]) -> None:
    """Một dòng tiến độ ra stderr NGAY khi một đột biến xong (stdout giữ sạch cho --json)."""
    dau = "✅" if x["ket_qua"] == "bat_duoc" else "❌"
    print(f"[{i}/{tong}] {dau} {x['ma']} {x['giay']:.1f} s", file=sys.stderr, flush=True)


def tom_tat_thoi_gian(ket: Dict[str, Any], so_cham: int = 5) -> str:
    """«Thời gian: tổng … · nền … · chậm nhất: …» — dữ liệu cân mảnh CI."""
    kq = ket.get("ket_qua") or []
    cham = sorted(kq, key=lambda x: -float(x.get("giay") or 0))[:so_cham]
    nen = sum(float(v) for v in (ket.get("nen_giay") or {}).values())
    return (f"Thời gian: tổng {float(ket.get('tong_giay') or 0):.1f} s · nền {nen:.1f} s · {len(kq)} đột biến"
            + (" · chậm nhất: " + ", ".join(f"{x['ma']} {float(x.get('giay') or 0):.1f} s" for x in cham)
               if cham else ""))


def chia_luong(goc: Path, ds: Sequence[Dict[str, Any]], so_luong: int) -> List[List[Dict[str, Any]]]:
    """Nhóm đột biến cho từng luồng: theo TỆP TEST (lượt nền mỗi tệp chạy đúng một lần, trên đúng cây của nó), cân theo
    giờ đo trên CI (`config/dot_bien_thoi_gian.json`) bằng CÙNG phép chia LPT của `chia_manh_dot_bien`; bỏ nhóm rỗng
    (ít tệp test hơn số luồng). Hợp các nhóm phải đúng bằng `ds` và rời nhau — lệch ⇒ ValueError (không chạy thiếu)."""
    if so_luong < 1:
        raise ValueError("số luồng phải ≥ 1")
    thu_muc_cong_cu = str(Path(__file__).resolve().parent)
    if thu_muc_cong_cu not in sys.path:
        sys.path.insert(0, thu_muc_cong_cu)
    import chia_manh_dot_bien as CM  # noqa: PLC0415 — nhập muộn: CM nhập module này

    theo_ma = {m["ma"]: m for m in ds}
    nhom = [[theo_ma[ma] for ma in cac_ma] for cac_ma in CM.chia(ds, so_luong, CM.doc_thoi_gian(goc)) if cac_ma]
    da_chia = [m["ma"] for n in nhom for m in n]
    if len(da_chia) != len(set(da_chia)) or set(da_chia) != set(theo_ma):
        raise ValueError(f"chia luồng lệch: {len(da_chia)} lượt chia cho {len(theo_ma)} đột biến — "
                         "không chạy thiếu/trùng")
    return nhom


def moi_truong_luong(thu_muc_tam: Path) -> Dict[str, str]:
    """Môi trường của một luồng: như tiến trình cha, riêng thư mục tạm (pytest tmp_path, tempfile) — hai luồng không bao
    giờ cùng ghi một thư mục tạm."""
    env = dict(os.environ)
    for k in ("TMPDIR", "TMP", "TEMP"):
        env[k] = str(thu_muc_tam)
    return env


def _chay_ds(goc: Path, ds: Sequence[Dict[str, Any]], env: Optional[Dict[str, str]] = None,
             xong: Optional[Callable[[Dict[str, Any]], None]] = None) -> Dict[str, Any]:
    """Lượt nền rồi từng đột biến của `ds` trên MỘT cây `goc`. Nền đỏ ⇒ không chạy đột biến nào của cây này."""
    ket: Dict[str, Any] = {"nen_do": [], "nen_giay": {}, "ket_qua": []}
    for test in dict.fromkeys(m["test"] for m in ds):
        t0 = time.perf_counter()
        rc = chay_test(goc, test, env)
        ket["nen_giay"][test] = round(time.perf_counter() - t0, 2)
        if rc != 0:
            ket["nen_do"].append(f"{test} (mã {rc})")
    if ket["nen_do"]:
        return ket
    for m in ds:
        x = thu_dot_bien(goc, m, env)
        ket["ket_qua"].append(x)
        if xong is not None:
            xong(x)
    return ket


def _chay_song_song(cay: Sequence[Path], ds: Sequence[Dict[str, Any]],
                    xong: Optional[Callable[[Dict[str, Any]], None]] = None) -> Dict[str, Any]:
    """Mỗi nhóm của `chia_luong` chạy trên MỘT cây riêng của `cay` với thư mục tạm riêng; gộp kết quả theo thứ tự sổ."""
    nhom = chia_luong(cay[0], ds, len(cay))
    tam = [Path(tempfile.mkdtemp(prefix=f"dot-bien-tmp-{i}-")) for i in range(len(nhom))]
    try:
        with ThreadPoolExecutor(max_workers=len(nhom)) as ex:
            phan = list(ex.map(lambda i: _chay_ds(cay[i], nhom[i], moi_truong_luong(tam[i]), xong), range(len(nhom))))
    finally:
        for t in tam:
            shutil.rmtree(t, ignore_errors=True)
    thu_tu = {m["ma"]: i for i, m in enumerate(ds)}
    return {"nen_do": [d for p in phan for d in p["nen_do"]],
            "nen_giay": {k: v for p in phan for k, v in p["nen_giay"].items()},
            "ket_qua": sorted((x for p in phan for x in p["ket_qua"]), key=lambda x: thu_tu[x["ma"]]),
            "so_luong": len(nhom)}


def chay(goc: Path, chi: Optional[List[str]] = None, cay_luong: Optional[Sequence[Path]] = None) -> Dict[str, Any]:
    """`cay_luong` (≥ 2 cây giống hệt `goc`, phần tử đầu là `goc`) ⇒ chạy song song mỗi nhóm một cây."""
    ds = doc_so(goc)
    ma_vang: List[str] = []
    if chi:
        co = {m["ma"] for m in ds}
        # 07/12/2026: mã vắng khỏi sổ của bản được đo (gõ sai, tiền tố, mục mới chưa commit) trước đây bị lọc im lặng ⇒
        # «0 đột biến … mọi đột biến bị bắt», mã 0 (xanh giả). Giữ lại để báo ⚪.
        ma_vang = [ma for ma in dict.fromkeys(chi) if ma not in co]
        # gợi ý tính NGAY trên sổ của bản được đo — worktree tạm bị xoá trước khi main() in kết quả
        goi_y = {ma: goi_y_tien_to(co, ma) for ma in ma_vang}
        ds = [m for m in ds if m["ma"] in chi]
    loi_so = kiem_so(goc, ds)
    ket: Dict[str, Any] = {"so_dot_bien": len(ds), "ma_vang": ma_vang, "loi_so": loi_so, "nen_do": [], "ket_qua": []}
    if ma_vang:
        ket["goi_y_tien_to"] = {ma: g for ma, g in goi_y.items() if g}
    if loi_so or not ds:
        return ket
    bat_dau = time.perf_counter()
    khoa_in = threading.Lock()   # một dòng tiến độ mỗi đột biến, không chen nhau khi chạy song song
    dem = [0]

    def xong(x: Dict[str, Any]) -> None:
        with khoa_in:
            dem[0] += 1
            in_tien_do(dem[0], len(ds), x)

    if cay_luong is not None and len(cay_luong) >= 2:
        ket.update(_chay_song_song(cay_luong, ds, xong))
    else:
        ket.update(_chay_ds(goc, ds, None, xong))
    ket["tong_giay"] = round(time.perf_counter() - bat_dau, 2)
    return ket


def _git_ra(goc: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(goc), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def tao_ban_sao(goc: Path, thu_muc: Optional[Path] = None, hau_to: str = "") -> Optional[Path]:
    """Worktree tách rời của HEAD ở `~/.ebm-worktrees/dot-bien-<giờ><hậu tố>` (ngoài OneDrive).

    None khi `goc` không phải repo git. `hau_to` phân biệt các worktree tạo cùng giây (chạy song song)."""
    if not _git_ra(goc, "rev-parse", "--git-dir"):
        return None
    dich = (thu_muc or Path.home() / ".ebm-worktrees") / f"dot-bien-{dt.datetime.now():%Y%m%d-%H%M%S}{hau_to}"
    r = subprocess.run(["git", "-C", str(goc), "worktree", "add", "--detach", "-q", str(dich), "HEAD"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return dich if r.returncode == 0 else None


def chep_cay_luong(goc: Path, i: int) -> Path:
    """Bản chép NGUYÊN thư mục `goc` (kể cả `.git`, trừ bộ đệm bytecode) cho luồng `i` của `--tai-cho --song-song` —
    cây đột biến tại chỗ giống hệt nhau từng byte. Trả đường dẫn bản chép (nằm trong một thư mục tạm riêng)."""
    cha = Path(tempfile.mkdtemp(prefix=f"dot-bien-luong-{i}-"))
    dich = cha / goc.name
    shutil.copytree(goc, dich, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return dich


def ma_thoat(ket: Dict[str, Any]) -> int:
    """0 chỉ khi CÓ đột biến đã chạy và mọi cái bị bắt; đỏ (1) thắng ⚪ (2)."""
    if ket["loi_so"] or ket["nen_do"] or any(x["ket_qua"] != "bat_duoc" for x in ket["ket_qua"]):
        return 1
    if ket.get("ma_vang") or not ket["ket_qua"]:
        return 2   # «không đo được» ≠ «ổn»: 0 đột biến đã chạy, hoặc có mã yêu cầu mà không đo
    return 0


def ma_chi_o_thu_muc_lam_viec(goc: Path, ma_vang: List[str]) -> List[str]:
    """Mã vắng ở bản HEAD được đo nhưng CÓ trong sổ của thư mục làm việc (mục mới chưa commit)."""
    if not ma_vang:
        return []
    try:
        co = {m.get("ma") for m in doc_so_tho(goc) if isinstance(m, dict)}   # gồm cả mảnh chưa commit
    except (OSError, ValueError, AttributeError):
        return []
    return [ma for ma in ma_vang if ma in co]


def goi_y_tien_to(cac_ma: Any, ma: str, toi_da: int = 5) -> List[str]:
    """Mã đầy đủ trong sổ bắt đầu bằng `ma` (khi người gọi gõ tiền tố — `--chi` chỉ nhận mã đầy đủ)."""
    return sorted(x for x in cac_ma if x != ma and x.startswith(ma))[:toi_da]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm đột biến định kỳ theo sổ config/dot_bien_dinh_ky.json")
    ap.add_argument("--chi", default="", help="chỉ các mã, ngăn bằng dấu phẩy")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--goc", type=Path, default=GOC, help="thư mục repo (mặc định: repo chứa công cụ)")
    ap.add_argument("--tai-cho", action="store_true",
                    help="đột biến NGAY trong thư mục repo (chỉ dùng cho bản checkout dùng một lần như CI)")
    ap.add_argument("--song-song", type=int, default=1,
                    help="số luồng, mỗi luồng một cây riêng (mặc định 1 = tuần tự; CI: số nhân của máy)")
    a = ap.parse_args(argv)
    if a.song_song < 1:
        print("⛔ --song-song phải ≥ 1")
        return 2
    goc = a.goc.resolve()
    if not (goc / SO).is_file():
        print(f"⚪ không có sổ {SO} — không đo được")
        return 2
    if shutil.which(sys.executable) is None:
        return 2
    chi = [x.strip() for x in a.chi.split(",") if x.strip()] or None
    noi_chay, ban_sao = goc, None
    if not a.tai_cho:
        # 23/11/2026: đột biến sửa mã TẠM THỜI — chạy tại chỗ trong worktree đang có tiến trình khác (giả lập, agent)
        # làm các tiến trình đó nạp nhầm mã đã đột biến. Mặc định đo trên worktree tạm của HEAD rồi xoá.
        ban_sao = tao_ban_sao(goc)
        if ban_sao is None:
            print("⚪ không tạo được worktree tạm (thư mục không phải repo git) — dùng --tai-cho nếu là bản checkout "
                  "dùng một lần")
            return 2
        noi_chay = ban_sao
        if _git_ra(goc, "status", "--porcelain", "--", "tools", "tests", "config"):
            print("⚠ có thay đổi chưa commit ở tools/tests/config — lượt này đo bản HEAD, không gồm thay đổi đó")
    cay_phu: List[Path] = []   # cây của luồng 1…N-1 (luồng 0 dùng noi_chay)
    try:
        for i in range(1, a.song_song):
            cay = chep_cay_luong(noi_chay, i) if a.tai_cho else tao_ban_sao(goc, hau_to=f"-luong{i}")
            if cay is None:
                print(f"⚪ không tạo được cây cho luồng {i} — không đo được (chạy lại không có --song-song)")
                return 2
            cay_phu.append(cay)
        ket = chay(noi_chay, chi, [noi_chay, *cay_phu] if cay_phu else None)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"✗ sổ đột biến hỏng: {e}")
        return 1
    finally:
        for cay in cay_phu:
            if a.tai_cho:
                shutil.rmtree(cay.parent, ignore_errors=True)
            else:
                subprocess.run(["git", "-C", str(goc), "worktree", "remove", "--force", str(cay)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ban_sao is not None:
            subprocess.run(["git", "-C", str(goc), "worktree", "remove", "--force", str(ban_sao)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ban_sao is not None:
        ket["chua_commit"] = ma_chi_o_thu_muc_lam_viec(goc, ket["ma_vang"])
    if a.json:
        print(json.dumps(ket, ensure_ascii=False, indent=1))
        return ma_thoat(ket)
    print(f"KIỂM ĐỘT BIẾN ĐỊNH KỲ — {ket['so_dot_bien']} đột biến"
          + (f" · {ket['so_luong']} luồng song song" if ket.get("so_luong") else ""))
    for x in ket["ma_vang"]:
        print(f"  ⚪ CHƯA ĐO ĐƯỢC: mã «{x}» không có trong sổ của bản được đo")
        if x in ket.get("chua_commit", []):
            print("     ↳ mã có trong sổ ở thư mục làm việc nhưng CHƯA COMMIT — lượt mặc định đo HEAD: "
                  "commit rồi chạy lại")
        tien_to = ket.get("goi_y_tien_to", {}).get(x)
        if tien_to:
            print(f"     ↳ --chi nhận MÃ ĐẦY ĐỦ, không nhận tiền tố; mã bắt đầu bằng «{x}»: {', '.join(tien_to)}")
    for x in ket["loi_so"]:
        print(f"  ✗ SỔ LỆCH: {x}")
    for x in ket["nen_do"]:
        print(f"  ✗ NỀN ĐỎ (chưa đột biến mà test đã đỏ): {x}")
    for x in ket["ket_qua"]:
        dau = "✅ bắt được" if x["ket_qua"] == "bat_duoc" else "❌ SỐNG SÓT"
        print(f"  {dau} {x['ma']} — {x['chot']} (pytest mã {x['ma_pytest']}, {x['giay']:.1f} s)")
    if ket["ket_qua"] or ket.get("nen_giay"):
        print(tom_tat_thoi_gian(ket))
    ma = ma_thoat(ket)
    if ma == 0:
        print("KẾT: mọi đột biến bị bắt")
    elif ma == 2:
        print("KẾT: ⚪ CHƯA ĐO ĐƯỢC — " + ("không có đột biến nào để chạy" if not ket["ket_qua"]
                                          else f"{len(ket['ma_vang'])} mã yêu cầu không được đo")
              + "; đây KHÔNG phải kết quả đạt")
    else:
        print("KẾT: CHỐT MỤC — sửa test/chốt tại nguồn, không xoá đột biến khỏi sổ")
    print("Cần bác sĩ kiểm chứng.")
    return ma


if __name__ == "__main__":
    raise SystemExit(main())
