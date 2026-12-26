"""Mọi lệnh «python3 tools/X.py …» mà hệ in ra phải chạy được: đúng lệnh con, đúng cờ của công cụ X (26/12/2026).

Vì sao có: hệ in lệnh xem CAPA ở danh sách việc của cả hai đề tài thật bằng một cờ công cụ không có; ba nơi in lệnh
khoá dữ liệu (cổng G5) còn cờ duyệt đã bỏ từ lâu; chép ra chạy chỉ thấy lỗi cú pháp. Phép kiểm cũ (10/10/2026,
`tieu_chuan_hoan_thien.lenh_sai`) chỉ đọc tài liệu agent và không phân biệt lệnh con. Phép kiểm này đọc mọi câu lệnh
trong mã nguồn (kể cả câu ghép từ nhiều chuỗi), agent, luật và lệnh tắt, lấy bộ đọc tham số THẬT của từng công cụ rồi
đối chiếu.

Cách lấy bộ đọc tham số: chạy tệp công cụ tới đúng lúc nó gọi `parse_args` thì dừng, trong khung chỉ đọc (không ghi
tệp, không gọi mạng, không chạy chương trình khác), nên không việc gì của công cụ được làm. Công cụ không dùng argparse
thì không chạy; không tới được chỗ đọc tham số ⇒ ghi «chưa đo được», không tính là đạt.

  python3 tools/kiem_lenh_in_ra.py [--json]      mã 0 mọi lệnh đúng cú pháp · 1 có lệnh sai · 2 không đo được gì
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import io
import json
import os
import re
import runpy
import socket
import subprocess
import sys
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
# Chỉ xét câu có tên trình chạy đứng trước (python3, python, {_py()}, {sys.executable}); «../tools» là công cụ repo gốc.
_LENH_RE = re.compile(r"(?:\bpython3?|\{[^{}\n]*\}\"?)[ \t]+(?:-[A-Za-z][ \t]+)*(?:medical-ebm-automation/)?"
                      r"tools/(\w+\.py)([^\n`»|;&]*)")
_HET_LENH_RE = re.compile(r"^(?:#|→|⇒|—|·|…|\(|\)|\.|,|:|rồi|để|trước|và|hoặc|khi)")
_THU_MUC_TAI_LIEU = (".claude/agents", ".claude/rules", ".claude/commands")


class _DaToiThamSo(BaseException):
    def __init__(self, bo_doc: argparse.ArgumentParser) -> None:
        self.bo_doc = bo_doc


def _chu_trong_ma(tep: Path) -> Iterator[Tuple[int, str]]:
    """(dòng, chữ) của mọi chuỗi trong một tệp mã; chuỗi ghép nhiều mảnh được nối lại, chỗ điền biến thành {…}."""
    cay = ast.parse(tep.read_text(encoding="utf-8"))
    trong_f = {id(c) for n in ast.walk(cay) if isinstance(n, ast.JoinedStr) for c in ast.walk(n) if c is not n}
    for n in ast.walk(cay):
        if id(n) in trong_f:
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            yield n.lineno, n.value
        elif isinstance(n, ast.JoinedStr):
            yield n.lineno, "".join(str(c.value) if isinstance(c, ast.Constant) else "{x}" for c in n.values)


def lenh_trong_kho(goc: Path = BASE) -> List[Dict[str, Any]]:
    """Mọi câu lệnh gọi công cụ của repo này: {noi, cong_cu, duoi}."""
    ra: List[Dict[str, Any]] = []
    nguon = [p for d in ("tools", "app", "scripts") for p in sorted((goc / d).rglob("*.py"))]
    for tep in nguon + [p for d in _THU_MUC_TAI_LIEU for p in sorted((goc / d).rglob("*.md"))]:
        ten = tep.relative_to(goc).as_posix()
        try:
            doan = list(_chu_trong_ma(tep)) if tep.suffix == ".py" else \
                list(enumerate(tep.read_text(encoding="utf-8").split("\n"), 1))
        except (OSError, SyntaxError, ValueError):
            continue
        for dong, chu in doan:
            chu = re.sub(r"\\\n[ \t]*", " ", chu)  # câu lệnh xuống dòng bằng dấu «\»
            for m in _LENH_RE.finditer(chu):
                so = dong + (chu[:m.start()].count("\n") if tep.suffix == ".py" else 0)
                ra.append({"noi": f"{ten}:{so}", "cong_cu": m.group(1), "duoi": m.group(2)})
    return ra


def _cam(*_a: Any, **_k: Any) -> None:
    raise PermissionError("đang đọc tham số: không gọi mạng, không chạy chương trình khác, không hỏi")


def _mo_chi_doc(mo_that: Any) -> Any:
    """`open` chỉ đọc: mở để ghi thì chữ vào bộ nhớ rồi bỏ, không tệp nào bị đụng (nhật ký của app mở tệp lúc nạp)."""
    def mo(tep: Any, mode: str = "r", *a: Any, **k: Any) -> Any:
        if set(str(mode)) & set("wax+"):
            return io.BytesIO() if "b" in str(mode) else io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        return mo_that(tep, mode, *a, **k)
    return mo


def bo_doc_tham_so(tep: Path) -> Optional[argparse.ArgumentParser]:
    """Bộ đọc tham số thật của một công cụ: chạy tệp tới lúc gọi parse_args rồi dừng. Không tới được ⇒ None.

    Tệp không có parse_args thì KHÔNG chạy: chạy nó là làm việc thật (26/12/2026: bản nháp của phép kiểm này đã lỡ sinh
    lại ba trang của repo gốc vì công cụ sinh trang không có tham số). Tệp có parse_args thì chạy trong khung chỉ đọc;
    khung không chặn xoá tệp, vì thư viện tempfile thử thư mục tạm bằng cách tạo rồi xoá một tệp nhỏ."""
    def dung(tu: argparse.ArgumentParser, *_a: Any, **_k: Any) -> None:
        raise _DaToiThamSo(tu)

    if not re.search(r"\.parse_(?:known_)?args\(", tep.read_text(encoding="utf-8")):
        return None
    khung = [mock.patch.object(*x) for x in (
        (argparse.ArgumentParser, "parse_args", dung), (argparse.ArgumentParser, "parse_known_args", dung),
        (subprocess.Popen, "__init__", _cam), (os, "system", _cam), (os, "execv", _cam), (os, "execve", _cam),
        (socket.socket, "connect", _cam), (builtins, "input", _cam),
        (builtins, "open", _mo_chi_doc(builtins.open)), (io, "open", _mo_chi_doc(io.open)),
        (sys, "argv", [str(tep), "--help"]), (sys, "path", [str(tep.parent), *sys.path]))]
    try:
        with ExitStack() as ngan:
            for k in khung:
                ngan.enter_context(k)
            # TextIOWrapper chứ không StringIO: nhiều công cụ gọi `sys.stdout.reconfigure` trước khi đọc tham số
            ngan.enter_context(redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")))
            ngan.enter_context(redirect_stderr(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")))
            runpy.run_path(str(tep), run_name="__main__")
    except _DaToiThamSo as gap:
        return gap.bo_doc
    except KeyboardInterrupt:
        raise
    except BaseException:  # noqa: BLE001 — công cụ tự thoát hay hỏng trước khi đọc tham số ⇒ chưa đo được
        return None
    return None


def _lenh_con(bo: argparse.ArgumentParser) -> Dict[str, argparse.ArgumentParser]:
    return next((dict(a.choices) for a in bo._actions if isinstance(a, argparse._SubParsersAction)), {})


def soi(bo: argparse.ArgumentParser, duoi: str) -> List[str]:
    """Lỗi cú pháp của phần sau tên công cụ. Dừng ở chữ không thuộc câu lệnh (văn xuôi, chú thích)."""
    loi: List[str] = []
    con = _lenh_con(bo)
    for tu in re.findall(r"\"[^\"\n]*\"|'[^'\n]*'|\{[^{}\n]*\}|<[^<>\n]*>|\S+", duoi):
        if _HET_LENH_RE.match(tu):
            break
        co = re.match(r"\[?(--[a-z][\w-]*)", tu)
        if co:
            ten = co.group(1)
            if ten != "--help" and not [k for k in bo._option_string_actions if k == ten or k.startswith(ten)]:
                loi.append(f"không có cờ {ten}")
        elif con and re.fullmatch(r"[a-z][a-z0-9-]*", tu):
            if tu not in con:
                loi.append(f"không có lệnh con «{tu}»")
                break
            bo = con[tu]
            con = _lenh_con(bo)
    return loi


def kiem(goc: Path = BASE) -> Dict[str, Any]:
    lenh = lenh_trong_kho(goc)
    bo = {t: bo_doc_tham_so(goc / "tools" / t) for t in sorted({x["cong_cu"] for x in lenh})
          if (goc / "tools" / t).is_file()}
    loi = [{**x, "loi": e} for x in lenh if bo.get(x["cong_cu"]) for e in soi(bo[x["cong_cu"]], x["duoi"])]
    return {"so_lenh": len(lenh), "so_cong_cu": sum(1 for v in bo.values() if v), "loi": loi,
            "chua_do_duoc": sorted(t for t, v in bo.items() if v is None)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm mọi lệnh hệ in ra có đúng cú pháp của công cụ được gọi.")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kq = kiem()
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(f"{'🔴' if kq['loi'] else '🟢'} {kq['so_lenh']} câu lệnh, {kq['so_cong_cu']} công cụ: "
              f"{len(kq['loi'])} lỗi cú pháp; ⚪ chưa đo được {len(kq['chua_do_duoc'])} công cụ")
        for x in kq["loi"]:
            print(f"  🔴 {x['noi']} — tools/{x['cong_cu']}{x['duoi'][:90]}: {x['loi']}")
        if kq["chua_do_duoc"]:
            print("  ⚪ " + ", ".join(kq["chua_do_duoc"]))
        print("Cần bác sĩ kiểm chứng.")
    return 2 if not kq["so_cong_cu"] else 1 if kq["loi"] else 0


if __name__ == "__main__":
    sys.exit(main())
