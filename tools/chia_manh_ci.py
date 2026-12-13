#!/usr/bin/env python3
"""Chia bộ test offline-ci thành N mảnh chạy song song — mỗi tệp test thuộc ĐÚNG MỘT mảnh (thiếu/trùng ⇒ CI đỏ).

VÌ SAO (13/12/2026, bác sĩ duyệt nguyên văn «Đồng ý chia làn Windows CI thành 3 mảnh chạy song song»): đo 13/12 job
Windows của offline-ci mất 85–105 phút (test 81 phút trên một máy), Ubuntu 37–51 phút; `ci-ok` chờ làn chậm nhất nên
mỗi lần gộp tốn gần 2 giờ. Chia Windows thành 3 máy, mỗi máy chạy một phần ba bộ test — KHÔNG bớt test, KHÔNG nới chốt.

Cách chia: theo TỆP test (không theo từng test — fixture cấp module chạy một lần), tham lam theo thời lượng đo được
(`config/ci_thoi_luong_test_windows.json`, sinh từ JUnit bằng lệnh `cap-nhat`): tệp dài nhất trước, vào mảnh đang nhẹ
nhất; tệp chưa có số đo lấy trung vị. Mọi mảnh tự tính CÙNG một phép chia từ CÙNG danh sách tệp đã thu thập
(cùng commit, cùng nền) ⇒ phép chia là phân hoạch theo cấu tạo; thời lượng chỉ ảnh hưởng độ cân, không ảnh hưởng độ phủ.

Ba lớp chốt «đúng một mảnh»:
  1. `chia()` trả phân hoạch (test đơn vị: mọi tệp thật của repo, N = 2…5).
  2. Mỗi mảnh ghi `chia_manh_ci.json` (toàn bộ tệp thu thập được + tệp mảnh chọn) vào thư mục kết quả.
  3. Job `ci-ok` tải kết quả MỌI mảnh và chạy `kiem`: đủ mảnh 1…N, cùng N, cùng danh sách tệp, hợp các mảnh = toàn bộ,
     các mảnh rời nhau, không mảnh rỗng ⇒ một mảnh bị bỏ khỏi ma trận, chạy sai bộ, hay chia lệch đều làm CI đỏ.

Biến môi trường `EBM_CI_SHARD="k/N"` bật chia (vắng/rỗng ⇒ chạy đủ bộ, như Ubuntu và máy bác sĩ). Giá trị sai ⇒ dừng
ngay (không bao giờ lặng lẽ chạy đủ hay chạy rỗng).

Lệnh:
  python tools/chia_manh_ci.py kiem <thư mục chứa kết quả các mảnh>
  python tools/chia_manh_ci.py cap-nhat --junit <offline_ci_junit.xml> [--ghi]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

GOC = Path(__file__).resolve().parent.parent
BIEN_MOI_TRUONG = "EBM_CI_SHARD"
TEP_THOI_LUONG = GOC / "config" / "ci_thoi_luong_test_windows.json"
TEN_KET_QUA = "chia_manh_ci.json"
THOI_LUONG_MAC_DINH = 1.0  # giây — chỉ dùng khi chưa có số đo nào


def doc_manh(chuoi: Optional[str]) -> Optional[Tuple[int, int]]:
    """«k/N» ⇒ (k, N); rỗng/None ⇒ None (không chia). Sai cú pháp hoặc k ngoài 1…N, N < 2 ⇒ ValueError (dừng ngay)."""
    s = (chuoi or "").strip()
    if not s:
        return None
    phan = s.split("/")
    if len(phan) != 2 or not all(p.strip().isdigit() for p in phan):
        raise ValueError(f"{BIEN_MOI_TRUONG}={s!r} không đúng dạng «k/N»")
    k, n = int(phan[0]), int(phan[1])
    if n < 2 or not 1 <= k <= n:
        raise ValueError(f"{BIEN_MOI_TRUONG}={s!r}: cần N ≥ 2 và 1 ≤ k ≤ N")
    return k, n


def nap_thoi_luong(tep: Path = TEP_THOI_LUONG) -> Dict[str, float]:
    """Thời lượng (giây) theo tệp test; tệp vắng/hỏng ⇒ {} (vẫn chia đúng, chỉ kém cân)."""
    try:
        v = json.loads(Path(tep).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    tl = v.get("thoi_luong") if isinstance(v, dict) else None
    if not isinstance(tl, dict):
        return {}
    return {str(k): float(x) for k, x in tl.items() if isinstance(x, (int, float)) and x >= 0}


def chia(tep: Iterable[str], n: int, thoi_luong: Optional[Dict[str, float]] = None) -> Dict[str, int]:
    """Phân hoạch tham lam: tệp → mảnh 1…n. Tệp dài nhất trước, vào mảnh nhẹ nhất (hoà ⇒ chỉ số nhỏ hơn)."""
    if n < 1:
        raise ValueError("số mảnh phải ≥ 1")
    tl = thoi_luong or {}
    ds = sorted(set(tep))
    da_do = [tl[t] for t in ds if t in tl]
    mac_dinh = statistics.median(da_do) if da_do else THOI_LUONG_MAC_DINH
    tai = [0.0] * n
    ra: Dict[str, int] = {}
    for t in sorted(ds, key=lambda x: (-tl.get(x, mac_dinh), x)):
        i = min(range(n), key=lambda j: (tai[j], j))
        tai[i] += tl.get(t, mac_dinh)
        ra[t] = i + 1
    return ra


def tep_cua_item(item: Any, goc: Path) -> str:
    """Đường dẫn tệp của một test, tương đối gốc repo, dạng posix (ổn định giữa Windows và Ubuntu)."""
    p = Path(str(getattr(item, "path", None) or item.fspath))
    try:
        return p.resolve().relative_to(Path(goc).resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def loc_items(config: Any, items: List[Any], chuoi: Optional[str], thu_muc_ket_qua: Optional[Path] = None) -> None:
    """Gọi từ `pytest_collection_modifyitems`: giữ test của mảnh k, bỏ phần còn lại, ghi kết quả cho `kiem`."""
    manh = doc_manh(chuoi)
    if manh is None:
        return
    k, n = manh
    goc = Path(str(config.rootpath))
    theo_tep: Dict[str, List[Any]] = {}
    for it in items:
        theo_tep.setdefault(tep_cua_item(it, goc), []).append(it)
    phan = chia(theo_tep, n, nap_thoi_luong())
    chon_tep = sorted(t for t, m in phan.items() if m == k)
    if not chon_tep:
        raise ValueError(f"mảnh {k}/{n} rỗng trong {len(theo_tep)} tệp test — giảm số mảnh")
    giu = [it for it in items if phan[tep_cua_item(it, goc)] == k]
    bo = [it for it in items if phan[tep_cua_item(it, goc)] != k]
    if bo:
        config.hook.pytest_deselected(items=bo)
    items[:] = giu
    thu_muc = Path(thu_muc_ket_qua) if thu_muc_ket_qua is not None else Path("results")
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / TEN_KET_QUA).write_text(json.dumps(
        {"manh": k, "so_manh": n, "tat_ca": sorted(theo_tep), "chon": chon_tep, "so_test_chon": len(giu),
         "so_test_tat_ca": len(items) + len(bo)}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
        newline="\n")


def kiem(ket_qua: Sequence[Dict[str, Any]]) -> List[str]:
    """Lỗi của bộ kết quả các mảnh (rỗng ⇒ đạt): đủ mảnh, cùng N, cùng danh sách, hợp = toàn bộ, rời nhau."""
    if not ket_qua:
        return ["không có kết quả mảnh nào — làn chia mảnh không chạy (hoặc mất artifact)"]
    loi: List[str] = []
    cac_n = {r.get("so_manh") for r in ket_qua}
    if len(cac_n) != 1:
        return [f"các mảnh khai số mảnh khác nhau: {sorted(map(str, cac_n))}"]
    n = cac_n.pop()
    if not isinstance(n, int) or n < 2:
        return [f"số mảnh không hợp lệ: {n!r}"]
    dem: Dict[int, int] = {}
    for r in ket_qua:
        dem[r.get("manh")] = dem.get(r.get("manh"), 0) + 1
    thieu = [k for k in range(1, n + 1) if k not in dem]
    trung = sorted(str(k) for k, c in dem.items() if c > 1)
    la = sorted(str(k) for k in dem if k not in range(1, n + 1))
    if thieu:
        loi.append(f"thiếu mảnh {thieu} trong {n} mảnh — có mảnh bị bỏ khỏi ma trận hoặc không chạy")
    if trung:
        loi.append(f"mảnh chạy trùng: {trung}")
    if la:
        loi.append(f"mảnh ngoài 1…{n}: {la}")
    tat_ca = {tuple(r.get("tat_ca") or []) for r in ket_qua}
    if len(tat_ca) != 1:
        loi.append("các mảnh thu thập danh sách tệp test khác nhau — phép chia không còn là phân hoạch")
    toan_bo = set(next(iter(tat_ca))) if len(tat_ca) == 1 else set().union(*map(set, tat_ca))
    hop: set = set()
    thay: Dict[str, int] = {}
    for r in ket_qua:
        chon = list(r.get("chon") or [])
        if not chon or not r.get("so_test_chon"):
            loi.append(f"mảnh {r.get('manh')} không chạy tệp/test nào")
        for t in chon:
            thay[t] = thay.get(t, 0) + 1
        hop.update(chon)
    hai_lan = sorted(t for t, c in thay.items() if c > 1)
    if hai_lan:
        loi.append(f"{len(hai_lan)} tệp chạy ở nhiều mảnh: {hai_lan[:5]}")
    sot = sorted(toan_bo - hop)
    if sot:
        loi.append(f"{len(sot)} tệp test không mảnh nào chạy: {sot[:5]}")
    ngoai = sorted(hop - toan_bo)
    if ngoai:
        loi.append(f"{len(ngoai)} tệp mảnh chạy nằm ngoài danh sách thu thập: {ngoai[:5]}")
    return loi


def doc_thu_muc(thu_muc: Path) -> List[Dict[str, Any]]:
    """Mọi `chia_manh_ci.json` dưới `thu_muc` (mỗi artifact một thư mục con). Tệp hỏng ⇒ ValueError."""
    ra = []
    for p in sorted(Path(thu_muc).rglob(TEN_KET_QUA)):
        v = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(v, dict):
            raise ValueError(f"{p}: không phải đối tượng JSON")
        ra.append(v)
    return ra


def thoi_luong_tu_junit(junit: Path, goc: Path = GOC) -> Dict[str, float]:
    """Cộng thời gian từng testcase theo tệp: classname «tests.a.test_b[.Lop]» ⇒ tệp dài nhất có thật trên đĩa."""
    tong: Dict[str, float] = {}
    nho: Dict[str, Optional[str]] = {}
    for tc in ET.parse(str(junit)).getroot().iter("testcase"):
        cls = tc.get("classname") or ""
        if cls not in nho:
            phan, tim = cls.split("."), None
            for i in range(len(phan), 0, -1):
                ung = "/".join(phan[:i]) + ".py"
                if (goc / ung).is_file():
                    tim = ung
                    break
            nho[cls] = tim
        tep = nho[cls]
        if tep:
            tong[tep] = tong.get(tep, 0.0) + float(tc.get("time") or 0)
    return {k: round(v, 1) for k, v in sorted(tong.items())}


def main(argv: Optional[Sequence[str]] = None) -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem", help="kiểm kết quả mọi mảnh (job ci-ok)")
    k.add_argument("thu_muc", type=Path)
    c = sub.add_parser("cap-nhat", help="sinh bảng thời lượng từ JUnit của một lượt Windows chạy đủ bộ")
    c.add_argument("--junit", type=Path, required=True)
    c.add_argument("--ghi", action="store_true", help="ghi đè config (mặc định chỉ in tóm tắt)")
    a = ap.parse_args(argv)
    if a.lenh == "kiem":
        try:
            ket_qua = doc_thu_muc(a.thu_muc)
        except ValueError as e:
            print(f"❌ chia mảnh: {e}", file=sys.stderr)
            return 1
        loi = kiem(ket_qua)
        if loi:
            print("❌ chia mảnh CI KHÔNG đạt «mỗi tệp test đúng một mảnh»:", file=sys.stderr)
            for d in loi:
                print(f"  - {d}", file=sys.stderr)
            return 1
        tong = sum(int(r.get("so_test_chon") or 0) for r in ket_qua)
        print(f"✅ {len(ket_qua)} mảnh phủ đủ {len(ket_qua[0]['tat_ca'])} tệp test, rời nhau ({tong} test)")
        return 0
    tl = thoi_luong_tu_junit(a.junit)
    print(f"{len(tl)} tệp · tổng {sum(tl.values()) / 60:.1f} phút")
    if a.ghi:
        TEP_THOI_LUONG.write_text(json.dumps(
            {"nguon": a.junit.name, "ghi_chu": "thời lượng (giây) theo tệp test, làn Windows — chỉ để CÂN mảnh; "
             "thiếu/cũ không làm sót test", "thoi_luong": tl}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8", newline="\n")
        print(f"đã ghi {TEP_THOI_LUONG.relative_to(GOC).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
