#!/usr/bin/env python3
"""Chia sổ đột biến định kỳ (`config/dot_bien_dinh_ky.json`) thành N mảnh để CI chạy song song — 07/12/2026.

Vì sao: job `dot-bien` chạy CẢ sổ trên một máy. Ở nền ngày 07/12/2026 sổ có 729 mã, mỗi lượt mất 35–61 phút; trần
`timeout-minutes: 60` làm lượt của PR #542 (head 38f4eff7) bị HUỶ ở phút thứ 60 dù không có đột biến nào sống sót.
Mỗi họ phân tích mới thêm vài chục mã (chuỗi M2–M5 của đánh giá cổng G6 thêm 130), nên một máy không bao giờ còn đủ.

Cách chia:
- theo TỆP TEST: mọi đột biến khai cùng một tệp test nằm chung một mảnh, nên lượt nền xanh của tệp đó
  (`kiem_dot_bien_dinh_ky.chay`) chỉ chạy một lần;
- chi phí một nhóm = (số đột biến + 1 lượt nền) × thời gian MỘT lượt của tệp test đó; nhóm nặng trước được gán vào
  mảnh đang nhẹ nhất (LPT), hoà thì mảnh chỉ số nhỏ hơn; tất định theo thứ tự sổ;
- hợp các mảnh = cả sổ, các mảnh rời nhau.

Cân theo THỜI GIAN (10/12/2026): cân theo SỐ đột biến thì bốn mảnh bằng nhau về số mã (848) mà lệch gấp đôi về thời
gian — tệp test chậm (vd `tests/test_its_gia_lap_20261204.py` 14 giây một lượt × 78 đột biến) dồn vào một mảnh; lượt
`dot-bien` của PR #578 (head 83ca205e) có mảnh 3 bị HUỶ ở phút 60 trong khi mảnh 4 xong ở phút 27. Thời gian một
lượt của từng tệp test lấy từ `config/dot_bien_thoi_gian.json` (đo lại: `--do-thoi-gian`; chỉ đo tệp chưa có giờ:
thêm `--chi-thieu`); tệp test chưa có trong bảng dùng TRUNG VỊ của bảng — sai xa với tệp chậm (22/12/2026, #754: tệp
~190 giây/đột biến bị coi như ~3 giây, mảnh 4 bị huỷ ở phút 60), nên test đòi bảng phủ ĐỦ sổ;
bảng vắng/hỏng ⇒ cảnh báo ra stderr và cân theo số đột biến như cũ (vẫn đúng: hợp = cả sổ, rời nhau — chỉ kém cân).
Bảng chỉ ảnh hưởng cách CHIA, không ảnh hưởng đột biến nào được chạy.

Fail-closed: mảnh rỗng, chỉ số mảnh ngoài khoảng hoặc mã trùng trong sổ ⇒ mã thoát 2 và không in gì. Lý do: `--chi ""`
của `kiem_dot_bien_dinh_ky.py` rơi về chạy CẢ sổ (lại chạm trần), còn mã trùng sẽ bị hai mảnh cùng chạy.

Dùng (CI: `--so-manh ${{ strategy.job-total }} --manh ${{ strategy.job-index }}`):
    python tools/chia_manh_dot_bien.py --so-manh 6 --manh 0      → mã của mảnh 0, ngăn bằng dấu phẩy
    python tools/chia_manh_dot_bien.py --do-thoi-gian            → đo lại bảng thời gian (chạy mỗi tệp test một lượt)
    python tools/chia_manh_dot_bien.py --do-thoi-gian --chi-thieu → chỉ đo tệp chưa có giờ, giữ nguyên số cũ
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402

BANG_THOI_GIAN = "config/dot_bien_thoi_gian.json"
TI_LE_CI_MAC = 0.75   # giây CI / giây Mac, trung vị trên 305 tệp (11/12/2026)


class ChiaLoi(ValueError):
    """Không chia được sổ một cách an toàn (mã trùng, số mảnh sai)."""


def doc_thoi_gian(goc: Path) -> Dict[str, float]:
    """Bảng {tệp test: giây một lượt} từ `config/dot_bien_thoi_gian.json`. Vắng/hỏng ⇒ {} kèm cảnh báo (cân theo số
    đột biến); giá trị không phải số dương bị bỏ (không để một ô hỏng kéo lệch cả phép chia)."""
    p = goc / BANG_THOI_GIAN
    try:
        du = json.loads(p.read_text(encoding="utf-8"))
        giay = du["giay"]
        if not isinstance(giay, dict):
            raise ValueError("«giay» không phải object")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"⚠ không đọc được {BANG_THOI_GIAN} ({exc}) — cân mảnh theo SỐ đột biến (kém cân, vẫn đủ sổ)",
              file=sys.stderr)
        return {}
    return {str(t): float(v) for t, v in giay.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0}


def _don_gia(cac_test: Sequence[str], thoi_gian: Dict[str, float]) -> Dict[str, float]:
    """Giây một lượt của từng tệp test; tệp chưa có trong bảng dùng trung vị của bảng; bảng rỗng ⇒ 1 (cân theo số)."""
    da_biet = list(thoi_gian.values())
    mac_dinh = statistics.median(da_biet) if da_biet else 1.0
    return {t: thoi_gian.get(t, mac_dinh) for t in cac_test}


def tai_du_bao(ds: Sequence[Dict[str, Any]], so_manh: int,
               thoi_gian: Optional[Dict[str, float]] = None) -> List[float]:
    """Chi phí dự báo của từng mảnh (đơn vị: giây theo bảng; bảng rỗng ⇒ số đột biến + số lượt nền)."""
    return _phan(ds, so_manh, thoi_gian)[1]


def chia(ds: Sequence[Dict[str, Any]], so_manh: int,
         thoi_gian: Optional[Dict[str, float]] = None) -> List[List[str]]:
    """Danh sách mã của từng mảnh (giữ thứ tự sổ trong mỗi mảnh). Mảnh có thể rỗng nếu số nhóm < số mảnh — người gọi
    phải từ chối mảnh rỗng. `thoi_gian` vắng ⇒ cân theo số đột biến."""
    return _phan(ds, so_manh, thoi_gian)[0]


def _phan(ds: Sequence[Dict[str, Any]], so_manh: int,
          thoi_gian: Optional[Dict[str, float]]) -> Tuple[List[List[str]], List[float]]:
    if so_manh < 1:
        raise ChiaLoi("số mảnh phải ≥ 1")
    trung = sorted(ma for ma, n in Counter(m["ma"] for m in ds).items() if n > 1)
    if trung:
        raise ChiaLoi(f"sổ có mã trùng: {', '.join(trung)} — mỗi mã phải duy nhất")
    nhom: Dict[str, List[int]] = {}
    for i, m in enumerate(ds):
        nhom.setdefault(m["test"], []).append(i)
    don_gia = _don_gia(list(nhom), thoi_gian or {})
    chi_phi = {t: (len(cs) + 1) * don_gia[t] for t, cs in nhom.items()}
    # nặng trước; hoà thì nhóm xuất hiện trước trong sổ trước
    thu_tu = sorted(nhom.items(), key=lambda kv: (-chi_phi[kv[0]], kv[1][0]))
    tai = [0.0] * so_manh
    vao: List[List[int]] = [[] for _ in range(so_manh)]
    for test, chi_so in thu_tu:
        k = min(range(so_manh), key=lambda j: (tai[j], j))
        tai[k] += chi_phi[test]
        vao[k].extend(chi_so)
    return [[ds[i]["ma"] for i in sorted(v)] for v in vao], tai


def con_thieu_gio(goc: Path) -> List[str]:
    """Đích test sổ đang khai mà bảng chưa có giờ (sắp theo tên)."""
    return sorted({m["test"] for m in KDB.doc_so(goc)} - set(doc_thoi_gian(goc)))


def do_thoi_gian(goc: Path, so_luong: int = 4, cac_test: Optional[Sequence[str]] = None) -> Dict[str, float]:
    """Chạy MỘT lượt mỗi tệp test mà sổ khai (pytest -q, song song `so_luong`) và trả {tệp: giây}. Tệp đỏ vẫn ghi giờ
    nhưng in cảnh báo (lượt nền của `kiem_dot_bien_dinh_ky` sẽ chặn nó riêng). `cac_test`: chỉ đo các đích này."""
    cac_test = sorted({m["test"] for m in KDB.doc_so(goc)}) if cac_test is None else list(cac_test)

    def _mot(test: str) -> Tuple[str, float, int]:
        bd = time.monotonic()
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", test],
                           cwd=str(goc), capture_output=True, text=True, encoding="utf-8", errors="replace")
        return test, round(time.monotonic() - bd, 1), r.returncode

    kq: Dict[str, float] = {}
    with ThreadPoolExecutor(max(1, so_luong)) as ex:
        for test, giay, ma in ex.map(_mot, cac_test):
            kq[test] = max(giay, 0.1)
            if ma != 0:
                print(f"⚠ {test} không xanh (mã {ma}) — vẫn ghi thời gian", file=sys.stderr)
    return kq


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chia sổ đột biến định kỳ thành N mảnh (in mã của một mảnh)")
    ap.add_argument("--so-manh", type=int, help="tổng số mảnh (CI: strategy.job-total)")
    ap.add_argument("--manh", type=int, help="chỉ số mảnh, đếm từ 0 (CI: strategy.job-index)")
    ap.add_argument("--goc", default=None, help="thư mục repo (mặc định: repo chứa công cụ)")
    ap.add_argument("--do-thoi-gian", action="store_true",
                    help=f"đo lại giây một lượt của mọi tệp test trong sổ và ghi {BANG_THOI_GIAN}")
    ap.add_argument("--chi-thieu", action="store_true",
                    help="với --do-thoi-gian: chỉ đo tệp chưa có giờ (ghi × 0,75: Mac → CI), giữ số cũ")
    a = ap.parse_args(argv)
    goc = Path(a.goc).resolve() if a.goc else Path(__file__).resolve().parent.parent
    sys.stdout.reconfigure(encoding="utf-8")
    if a.do_thoi_gian and a.chi_thieu:
        p = goc / BANG_THOI_GIAN
        bang = json.loads(p.read_text(encoding="utf-8"))
        moi = {t: max(round(g * TI_LE_CI_MAC, 1), 0.1)
               for t, g in do_thoi_gian(goc, cac_test=con_thieu_gio(goc)).items()}
        bang["giay"] = dict(sorted({**bang["giay"], **moi}.items()))
        p.write_text(json.dumps(bang, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"đã thêm giờ của {len(moi)} đích test vào {BANG_THOI_GIAN}")
        return 0
    if a.do_thoi_gian:
        giay = do_thoi_gian(goc)
        bang = {"_ghi_chu": "Giây MỘT lượt pytest của mỗi tệp test mà sổ đột biến khai — chỉ dùng để CÂN mảnh CI "
                            "(tools/chia_manh_dot_bien.py). Đo lại: python tools/chia_manh_dot_bien.py --do-thoi-gian",
                "do_ngay": time.strftime("%Y-%m-%d"), "giay": dict(sorted(giay.items()))}
        (goc / BANG_THOI_GIAN).write_text(json.dumps(bang, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                          newline="\n")
        print(f"đã ghi {BANG_THOI_GIAN}: {len(giay)} tệp test, tổng {round(sum(giay.values()))} giây một lượt")
        return 0
    if a.so_manh is None or a.manh is None:
        print("⛔ cần --so-manh và --manh (hoặc --do-thoi-gian)", file=sys.stderr)
        return 2
    if not 0 <= a.manh < a.so_manh:
        print(f"⛔ --manh {a.manh} ngoài khoảng 0…{a.so_manh - 1}", file=sys.stderr)
        return 2
    try:
        manh = chia(KDB.doc_so(goc), a.so_manh, doc_thoi_gian(goc))[a.manh]
    except (OSError, ValueError) as exc:  # ChiaLoi là ValueError; sổ hỏng/vắng cũng vào đây
        print(f"⛔ không chia được sổ đột biến: {exc}", file=sys.stderr)
        return 2
    if not manh:
        print(f"⛔ mảnh {a.manh}/{a.so_manh} rỗng — giảm số mảnh (để trống thì --chi rơi về chạy cả sổ)",
              file=sys.stderr)
        return 2
    print(",".join(manh))
    return 0


if __name__ == "__main__":
    sys.exit(main())
