#!/usr/bin/env python3
"""Chia sổ đột biến định kỳ (`config/dot_bien_dinh_ky.json`) thành N mảnh để CI chạy song song — 07/12/2026.

Vì sao: job `dot-bien` chạy CẢ sổ trên một máy. Ở nền ngày 07/12/2026 sổ có 729 mã, mỗi lượt mất 35–61 phút; trần
`timeout-minutes: 60` làm lượt của PR #542 (head 38f4eff7) bị HUỶ ở phút thứ 60 dù không có đột biến nào sống sót.
Mỗi họ phân tích mới thêm vài chục mã (chuỗi M2–M5 của đánh giá cổng G6 thêm 130), nên một máy không bao giờ còn đủ.

Cách chia:
- theo TỆP TEST: mọi đột biến khai cùng một tệp test nằm chung một mảnh, nên lượt nền xanh của tệp đó
  (`kiem_dot_bien_dinh_ky.chay`) chỉ chạy một lần;
- chi phí một nhóm = số đột biến + 1 lượt nền; nhóm nặng trước được gán vào mảnh đang nhẹ nhất (LPT), hoà thì mảnh
  chỉ số nhỏ hơn; tất định theo thứ tự sổ;
- hợp các mảnh = cả sổ, các mảnh rời nhau.

Fail-closed: mảnh rỗng, chỉ số mảnh ngoài khoảng hoặc mã trùng trong sổ ⇒ mã thoát 2 và không in gì. Lý do: `--chi ""`
của `kiem_dot_bien_dinh_ky.py` rơi về chạy CẢ sổ (lại chạm trần), còn mã trùng sẽ bị hai mảnh cùng chạy.

Dùng (CI: `--so-manh ${{ strategy.job-total }} --manh ${{ strategy.job-index }}`):
    python tools/chia_manh_dot_bien.py --so-manh 4 --manh 0      → mã của mảnh 0, ngăn bằng dấu phẩy
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402


class ChiaLoi(ValueError):
    """Không chia được sổ một cách an toàn (mã trùng, số mảnh sai)."""


def chia(ds: Sequence[Dict[str, Any]], so_manh: int) -> List[List[str]]:
    """Danh sách mã của từng mảnh (giữ thứ tự sổ trong mỗi mảnh). Mảnh có thể rỗng nếu số nhóm < số mảnh — người gọi
    phải từ chối mảnh rỗng."""
    if so_manh < 1:
        raise ChiaLoi("số mảnh phải ≥ 1")
    trung = sorted(ma for ma, n in Counter(m["ma"] for m in ds).items() if n > 1)
    if trung:
        raise ChiaLoi(f"sổ có mã trùng: {', '.join(trung)} — mỗi mã phải duy nhất")
    nhom: Dict[str, List[int]] = {}
    for i, m in enumerate(ds):
        nhom.setdefault(m["test"], []).append(i)
    # nặng trước; hoà thì nhóm xuất hiện trước trong sổ trước
    thu_tu = sorted(nhom.values(), key=lambda chi_so: (-(len(chi_so) + 1), chi_so[0]))
    tai = [0] * so_manh
    vao: List[List[int]] = [[] for _ in range(so_manh)]
    for chi_so in thu_tu:
        k = min(range(so_manh), key=lambda j: (tai[j], j))
        tai[k] += len(chi_so) + 1
        vao[k].extend(chi_so)
    return [[ds[i]["ma"] for i in sorted(v)] for v in vao]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chia sổ đột biến định kỳ thành N mảnh (in mã của một mảnh)")
    ap.add_argument("--so-manh", type=int, required=True, help="tổng số mảnh (CI: strategy.job-total)")
    ap.add_argument("--manh", type=int, required=True, help="chỉ số mảnh, đếm từ 0 (CI: strategy.job-index)")
    ap.add_argument("--goc", default=None, help="thư mục repo (mặc định: repo chứa công cụ)")
    a = ap.parse_args(argv)
    goc = Path(a.goc).resolve() if a.goc else Path(__file__).resolve().parent.parent
    if not 0 <= a.manh < a.so_manh:
        print(f"⛔ --manh {a.manh} ngoài khoảng 0…{a.so_manh - 1}", file=sys.stderr)
        return 2
    try:
        manh = chia(KDB.doc_so(goc), a.so_manh)[a.manh]
    except (OSError, ValueError) as exc:  # ChiaLoi là ValueError; sổ hỏng/vắng cũng vào đây
        print(f"⛔ không chia được sổ đột biến: {exc}", file=sys.stderr)
        return 2
    if not manh:
        print(f"⛔ mảnh {a.manh}/{a.so_manh} rỗng — giảm số mảnh (để trống thì --chi rơi về chạy cả sổ)",
              file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(",".join(manh))
    return 0


if __name__ == "__main__":
    sys.exit(main())
