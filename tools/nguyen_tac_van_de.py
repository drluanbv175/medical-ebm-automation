#!/usr/bin/env python3
"""Nguyên tắc theo TỪNG LOẠI VẤN ĐỀ nghiên cứu + nguyên tắc kết nối PHẦN MỀM THỐNG KÊ (01/12/2026).

VÌ SAO CÓ — bác sĩ 01/12/2026: «phải xây dựng nguyên tắc chuẩn mực cho từng cổng, từng Agent và từng vấn đề của hệ thống
nghiên cứu»; «Khi giải quyết bất kỳ vấn đề nào (sai thiết kế, sai cỡ mẫu, thiên lệch, xung đột lợi ích, dữ liệu bất
thường, kết quả không phù hợp...) nên tuân thủ 10 nguyên tắc»; «Xây dựng kết nối Rstudio, Spss và Smartpls đã xây dựng
nguyên tắc chuẩn và hoàn thiện chưa». Trước đó nguyên tắc có theo CỔNG (`nguyen_tac_cong.py`) và CAPA có vòng đời 10
nguyên tắc (`capa.py`), nhưng KHÔNG có danh mục loại vấn đề — CAPA mở cho «sai cỡ mẫu» không biết phải quay về khâu nào,
agent nào chủ, công cụ nào phát hiện, lệnh nào đánh giá lại.

Hai bộ — bác sĩ ĐÃ DUYỆT NGUYÊN VĂN 02/12/2026 (TQ-11; AskUserQuestion, lời «Duyệt nguyên văn cả hai nhóm
(Recommended)»), nội dung KHOÁ bằng băm `BAM_DA_DUYET` (cùng cơ chế KNT-03 của `nguyen_tac_cong.py`): sửa một chữ mà
chưa có bác sĩ duyệt lại ⇒ `kiem_khoa` ĐỎ (`tat-ca`, test repo thật):
  config/loai_van_de_nghien_cuu.json      VD-01…VD-12 — khâu gốc, agent chủ/kiểm, công cụ phát hiện, lệnh đánh giá lại,
                                          nguyên tắc xử lý riêng, chuẩn quốc tế, 10 nguyên tắc áp dụng (`gq`).
  config/nguyen_tac_phan_mem_thong_ke.json PM-01…PM-12 — mỗi nguyên tắc gắn chốt test «tests/<tệp>.py::<hàm>».

Lệnh:
  python3 tools/nguyen_tac_van_de.py van-de kiem               kiểm cấu trúc danh mục (đủ 6 vấn đề bác sĩ nêu; agent,
                                                                công cụ, khâu có thật)
  python3 tools/nguyen_tac_van_de.py van-de tra "<mô tả>"      GỢI Ý loại theo từ khoá — người mở CAPA chọn, máy không
                                                                tự phân loại thay
  python3 tools/nguyen_tac_van_de.py van-de mau-capa VD-02 --study <mã>   khung nhập CAPA (JSON) theo loại
  python3 tools/nguyen_tac_van_de.py phan-mem kiem             mỗi nguyên tắc có chốt; chốt phải tồn tại
  python3 tools/nguyen_tac_van_de.py tat-ca                    cả hai bộ + khoá băm đã duyệt
Mã thoát: 0 không đỏ · 1 có ĐỎ · 2 không đọc được tệp. ⚪ (chưa có chốt) KHÔNG phải đạt.

Ranh giới: công cụ CHỈ ĐỌC — không mở/đóng CAPA, không sửa cổng, không đổi nội dung nguyên tắc (nội dung chỉ đổi khi bác
sĩ duyệt)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parent.parent
TEP_VAN_DE = Path("config") / "loai_van_de_nghien_cuu.json"
TEP_PHAN_MEM = Path("config") / "nguyen_tac_phan_mem_thong_ke.json"
CONG = tuple(f"G{i}" for i in range(11))
MUC_DO = ("nghiem_trong", "chinh", "nho")  # khớp capa.MUC_DO (chốt test đối chiếu)
# Sáu vấn đề bác sĩ nêu NGUYÊN VĂN ngày 01/12/2026 — danh mục phải phủ đủ, mỗi vấn đề đúng một loại
VAN_DE_BAC_SI = ("sai thiết kế", "sai cỡ mẫu", "thiên lệch", "xung đột lợi ích", "dữ liệu bất thường",
                 "kết quả không phù hợp")
PHAN_MEM = ("python", "r", "spss", "rstudio", "pls_sem")
_MA_VD = re.compile(r"^VD-\d{2}$")
_MA_PM = re.compile(r"^PM-\d{2}$")
_CHOT = re.compile(r"^(tests/[A-Za-z0-9_]+\.py)::([A-Za-z_][A-Za-z0-9_]*)$")
_TOOL = re.compile(r"tools/[A-Za-z0-9_]+\.py")

DO, CHUA_DO = "DO", "CHUA_DO"
# Băm nội dung ĐÃ ĐƯỢC BÁC SĨ DUYỆT (02/12/2026). Chỉ đổi khi bác sĩ duyệt lại văn bản mới — ghi lời duyệt vào khối
# `duyet` của tệp dữ liệu trong cùng commit. Băm phủ mọi khoá trừ `mo_ta`, `trang_thai`, `duyet` (bam_noi_dung).
BAM_DA_DUYET = {
    "van_de": "ae8a72d01d2a727f85aad2e4b38ece41ad2a4dd05b0775723ff8cd9063fd4345",
    "phan_mem": "d1372264a02d1d92a98ca8b68b91290199ab37dcaffc2f4c7a61e1e18ccd3849",
}
LOI_DUYET = "Duyệt nguyên văn cả hai nhóm (Recommended)"


class KhongDocDuoc(Exception):
    """Tệp danh mục không đọc được — mã thoát 2, không phải «đạt»."""


def _nap(goc: Path, tep: Path) -> Dict[str, Any]:
    p = goc / tep
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise KhongDocDuoc(f"không đọc được {tep.as_posix()}: {e}") from e
    if not isinstance(d, dict):
        raise KhongDocDuoc(f"{tep.as_posix()} không phải đối tượng JSON")
    return d


def nap_van_de(goc: Path = REPO) -> Dict[str, Any]:
    return _nap(goc, TEP_VAN_DE)


def nap_phan_mem(goc: Path = REPO) -> Dict[str, Any]:
    return _nap(goc, TEP_PHAN_MEM)


def tra_loai(ma: Any, goc: Path = REPO) -> Optional[Dict[str, Any]]:
    """Loại vấn đề theo mã (VD-xx); không có ⇒ None. Tệp hỏng ⇒ KhongDocDuoc (nơi gọi quyết định fail-closed)."""
    if not isinstance(ma, str):
        return None
    return next((x for x in nap_van_de(goc).get("loai") or [] if isinstance(x, dict) and x.get("ma") == ma), None)


def _co(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def bam_noi_dung(d: Dict[str, Any]) -> str:
    """Băm phần NỘI DUNG nguyên tắc (bỏ lời mô tả tệp, trạng thái và khối duyệt) — đổi một chữ ⇒ băm đổi."""
    than = {k: v for k, v in d.items() if k not in ("mo_ta", "trang_thai", "duyet")}
    return hashlib.sha256(json.dumps(than, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                          .encode("utf-8")).hexdigest()


def kiem_khoa(goc: Path = REPO) -> List[Tuple[str, str, str]]:
    """Khoá chốt (bác sĩ 01/12: «chỉ tôi mới có quyền thay đổi»): mỗi bộ phải ở trạng thái `da_duyet`, khối `duyet`
    mang đúng lời bác sĩ và băm, và băm nội dung hiện tại trùng `BAM_DA_DUYET` — lệch ⇒ ĐỎ, cần bác sĩ duyệt lại."""
    ra: List[Tuple[str, str, str]] = []
    for loai, d, tep in (("van_de", nap_van_de(goc), TEP_VAN_DE), ("phan_mem", nap_phan_mem(goc), TEP_PHAN_MEM)):
        ten = tep.as_posix()
        if d.get("trang_thai") != "da_duyet":
            ra.append((DO, ten, f"trạng thái phải «da_duyet» (bác sĩ duyệt 02/12/2026), đang {d.get('trang_thai')!r}"))
        dy = d.get("duyet") if isinstance(d.get("duyet"), dict) else {}
        if dy.get("loi_bac_si") != LOI_DUYET or dy.get("bam_noi_dung") != BAM_DA_DUYET[loai]:
            ra.append((DO, ten, "khối «duyet» thiếu/lệch lời bác sĩ hoặc băm đã duyệt"))
        bam = bam_noi_dung(d)
        if bam != BAM_DA_DUYET[loai]:
            ra.append((DO, ten, f"nội dung ĐÃ ĐỔI sau lần bác sĩ duyệt (băm {bam[:16]} ≠ {BAM_DA_DUYET[loai][:16]}) — "
                                "cần bác sĩ duyệt lại (TQ-11)"))
    return ra


# ───────────────────────────── danh mục loại vấn đề
def kiem_van_de(goc: Path = REPO) -> List[Tuple[str, str, str]]:
    """Trả [(mức, mã, nội dung)] — mức DO (sai cấu trúc/tham chiếu gãy) hoặc CHUA_DO."""
    d = nap_van_de(goc)
    ra: List[Tuple[str, str, str]] = []
    gq = d.get("nguyen_tac_giai_quyet")
    if not (isinstance(gq, list) and len(gq) == 10 and all(_co(x) for x in gq)):
        ra.append((DO, "*", "nguyen_tac_giai_quyet phải là đúng 10 nguyên tắc giải quyết vấn đề của bác sĩ"))
    ds = d.get("loai")
    if not isinstance(ds, list) or not ds:
        return ra + [(DO, "*", "danh mục không có loại nào")]
    thay: Dict[str, int] = {}
    ten_bs: Dict[str, List[str]] = {}
    for x in ds:
        ma = str((x or {}).get("ma") or "?")
        if not isinstance(x, dict) or not _MA_VD.match(ma):
            ra.append((DO, ma, "mã phải dạng VD-NN"))
            continue
        thay[ma] = thay.get(ma, 0) + 1
        for k in ("ten", "agent_chu"):
            if not _co(x.get(k)):
                ra.append((DO, ma, f"thiếu {k}"))
        kg = x.get("khau_goc")
        if not isinstance(kg, list) or not kg or any(g not in CONG and g != "*" for g in kg):
            ra.append((DO, ma, f"khau_goc phải là danh sách cổng G0–G10 hoặc «*»: {kg!r}"))
        for ag in [x.get("agent_chu")] + list(x.get("agent_kiem") or []):
            if _co(ag) and not (goc / ".claude" / "agents" / f"{ag}.md").is_file():
                ra.append((DO, ma, f"agent {ag} không có ở .claude/agents/"))
        ph = x.get("phat_hien")
        if not isinstance(ph, list) or not ph:
            ra.append((DO, ma, "phat_hien phải có ≥ 1 công cụ"))
        for t in ph or []:
            if not (goc / str(t)).is_file():
                ra.append((DO, ma, f"công cụ phát hiện {t} không tồn tại"))
        dg = x.get("danh_gia_lai")
        if not isinstance(dg, list) or not dg:
            ra.append((DO, ma, "danh_gia_lai phải có ≥ 1 lệnh (nguyên tắc 6 — đánh giá lại sau khi sửa)"))
        for lenh in dg or []:
            for t in _TOOL.findall(str(lenh)):
                if not (goc / t).is_file():
                    ra.append((DO, ma, f"lệnh đánh giá lại gọi {t} không tồn tại"))
        nr = x.get("nguyen_tac_rieng")
        if not isinstance(nr, list) or len([y for y in nr if _co(y)]) < 2:
            ra.append((DO, ma, "nguyen_tac_rieng cần ≥ 2 nguyên tắc xử lý riêng"))
        so = x.get("gq")
        if not isinstance(so, list) or not so or any(not isinstance(i, int) or not 1 <= i <= 10 for i in so):
            ra.append((DO, ma, "gq phải là số thứ tự 1–10 của 10 nguyên tắc giải quyết vấn đề"))
        elif x.get("uu_tien_an_toan") and 2 not in so:
            ra.append((DO, ma, "loại ưu tiên an toàn phải áp nguyên tắc 2 (quyền lợi người tham gia lên hàng đầu)"))
        if not isinstance(x.get("chuan"), list) or not any(_co(c) for c in x.get("chuan") or []):
            ra.append((DO, ma, "chuan phải nêu ≥ 1 chuẩn quốc tế (nguyên tắc 9)"))
        if x.get("muc_do_goi_y") not in MUC_DO:
            ra.append((DO, ma, f"muc_do_goi_y ∈ {MUC_DO}"))
        if not isinstance(x.get("uu_tien_an_toan"), bool):
            ra.append((DO, ma, "uu_tien_an_toan phải là true/false"))
        if _co(x.get("ten_bac_si")):
            ten_bs.setdefault(x["ten_bac_si"], []).append(ma)
    for ma, n in thay.items():
        if n > 1:
            ra.append((DO, ma, f"mã trùng {n} lần"))
    for vd in VAN_DE_BAC_SI:
        if len(ten_bs.get(vd, [])) != 1:
            ra.append((DO, "*", f"vấn đề bác sĩ nêu «{vd}» phải có ĐÚNG một loại (đang {ten_bs.get(vd, [])})"))
    for la in sorted(set(ten_bs) - set(VAN_DE_BAC_SI)):
        ra.append((DO, ",".join(ten_bs[la]), f"ten_bac_si «{la}» không phải lời bác sĩ đã nêu"))
    return ra


def goi_y(mo_ta: str, goc: Path = REPO, toi_da: int = 3) -> List[Dict[str, Any]]:
    """Xếp hạng loại theo số từ khoá xuất hiện trong mô tả — GỢI Ý, người mở CAPA chọn."""
    van = _bo_dau(mo_ta or "")
    ra = []
    for x in nap_van_de(goc).get("loai") or []:
        trung = [k for k in x.get("tu_khoa") or [] if _bo_dau(k) in van]
        if trung:
            ra.append({"ma": x["ma"], "ten": x["ten"], "diem": len(trung), "tu_khoa_trung": trung})
    ra.sort(key=lambda r: (-r["diem"], r["ma"]))
    return ra[:toi_da]


def mau_capa(ma: str, study: str, goc: Path = REPO) -> Dict[str, Any]:
    """Khung nhập CAPA theo loại — các ô [CẦN ĐIỀN] cố ý làm `capa.py mo` từ chối cho tới khi điền thật."""
    x = tra_loai(ma, goc)
    if x is None:
        raise ValueError(f"không có loại {ma!r} trong {TEP_VAN_DE.as_posix()}")
    gq = nap_van_de(goc).get("nguyen_tac_giai_quyet") or []
    cong = [g for g in x.get("khau_goc") or [] if g in CONG]
    return {
        "loai_van_de": ma, "muc_do": x.get("muc_do_goi_y"),
        "nguon_phat_hien": {"loai": "[CẦN ĐIỀN]", "tham_chieu": "[CẦN ĐIỀN]"},
        "pham_vi": {"loai": "de_tai", "study": study, "cong": cong},
        "van_de": {"mo_ta": "[CẦN ĐIỀN — vấn đề là gì, ở đâu, khi nào]", "can_cu": []},
        "hieu_chinh_tuc_thi": ("[CẦN ĐIỀN NGAY — khoanh vùng/bảo vệ người tham gia trước khi phân tích]"
                               if x.get("uu_tien_an_toan") else None),
        "_huong_dan": {
            "ten": x.get("ten"), "khau_goc": x.get("khau_goc"), "agent_chu": x.get("agent_chu"),
            "agent_kiem": x.get("agent_kiem"), "cong_cu_phat_hien": x.get("phat_hien"),
            "danh_gia_lai": [str(lenh).replace("{study}", study) for lenh in x.get("danh_gia_lai") or []],
            "nguyen_tac_rieng": x.get("nguyen_tac_rieng"),
            "nguyen_tac_giai_quyet": [gq[i - 1] for i in x.get("gq") or [] if 1 <= i <= len(gq)],
            "chuan": x.get("chuan"),
        },
    }


# ───────────────────────────── nguyên tắc phần mềm thống kê
def _co_ham(goc: Path, tep: str, ham: str) -> bool:
    p = goc / tep
    if not p.is_file():
        return False
    van = p.read_text(encoding="utf-8", errors="replace")
    return re.search(rf"^def {re.escape(ham)}\(", van, re.MULTILINE) is not None


def kiem_phan_mem(goc: Path = REPO) -> List[Tuple[str, str, str]]:
    d = nap_phan_mem(goc)
    ra: List[Tuple[str, str, str]] = []
    ds = d.get("nguyen_tac")
    if not isinstance(ds, list) or not ds:
        return [(DO, "*", "bộ không có nguyên tắc nào")]
    thay: Dict[str, int] = {}
    phu: set = set()
    for x in ds:
        ma = str((x or {}).get("ma") or "?")
        if not isinstance(x, dict) or not _MA_PM.match(ma):
            ra.append((DO, ma, "mã phải dạng PM-NN"))
            continue
        thay[ma] = thay.get(ma, 0) + 1
        for k in ("ten", "nguyen_tac", "can_cu"):
            if not _co(x.get(k)):
                ra.append((DO, ma, f"thiếu {k}"))
        pm = x.get("phan_mem")
        if not isinstance(pm, list) or not pm or any(p not in PHAN_MEM for p in pm):
            ra.append((DO, ma, f"phan_mem phải là danh sách thuộc {PHAN_MEM}"))
        else:
            phu |= set(pm)
        chot = x.get("chot")
        if not isinstance(chot, list) or not chot:
            ra.append((CHUA_DO, ma, "chưa có chốt test — nguyên tắc chưa được kiểm, KHÔNG phải đạt"))
            continue
        for c in chot:
            m = _CHOT.match(str(c))
            if not m:
                ra.append((DO, ma, f"chốt sai dạng «tests/<tệp>.py::<hàm>»: {c!r}"))
            elif not _co_ham(goc, m.group(1), m.group(2)):
                ra.append((DO, ma, f"chốt {c} không tồn tại (tệp hoặc hàm test cấp mô-đun)"))
    for ma, n in thay.items():
        if n > 1:
            ra.append((DO, ma, f"mã trùng {n} lần"))
    for p in sorted(set(PHAN_MEM) - phu):
        ra.append((DO, "*", f"phần mềm {p} không có nguyên tắc nào"))
    return ra


# ───────────────────────────── CLI
def _in(ten: str, kq: List[Tuple[str, str, str]], tong: int) -> int:
    do = [k for k in kq if k[0] == DO]
    chua = [k for k in kq if k[0] == CHUA_DO]
    print(f"{ten}: {tong} mục · 🔴 {len(do)} đỏ · ⚪ {len(chua)} chưa đo")
    for m, ma, nd in do + chua:
        print(f"  {'🔴' if m == DO else '⚪'} {ma}: {nd}")
    return len(do)


def main(argv: Optional[List[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Nguyên tắc theo loại vấn đề + phần mềm thống kê (chỉ đọc)")
    ap.add_argument("--goc", default=str(REPO), help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="bo", required=True)
    vd = sub.add_parser("van-de")
    vsub = vd.add_subparsers(dest="lenh", required=True)
    vsub.add_parser("kiem")
    t = vsub.add_parser("tra")
    t.add_argument("mo_ta")
    mc = vsub.add_parser("mau-capa")
    mc.add_argument("ma")
    mc.add_argument("--study", required=True)
    pm = sub.add_parser("phan-mem")
    pm.add_argument("lenh", choices=["kiem"])
    sub.add_parser("tat-ca")
    a = ap.parse_args(argv)
    goc = Path(a.goc)
    try:
        if a.bo == "van-de" and a.lenh == "tra":
            ds = goi_y(a.mo_ta, goc)
            if not ds:
                print("⚪ không gợi ý được loại nào từ mô tả — chọn tay trong danh mục "
                      f"({TEP_VAN_DE.as_posix()})")
            for r in ds:
                print(f"  {r['ma']} {r['ten']} — {r['diem']} từ khoá: {', '.join(r['tu_khoa_trung'])}")
            print("GỢI Ý — người mở CAPA chọn loại; máy không phân loại thay.")
            return 0
        if a.bo == "van-de" and a.lenh == "mau-capa":
            print(json.dumps(mau_capa(a.ma, a.study, goc), ensure_ascii=False, indent=1))
            return 0
        so_do = 0
        if a.bo in ("van-de", "tat-ca"):
            so_do += _in("Danh mục loại vấn đề", kiem_van_de(goc), len(nap_van_de(goc).get("loai") or []))
        if a.bo in ("phan-mem", "tat-ca"):
            so_do += _in("Nguyên tắc phần mềm thống kê", kiem_phan_mem(goc),
                         len(nap_phan_mem(goc).get("nguyen_tac") or []))
        if a.bo == "tat-ca":
            so_do += _in("Khoá băm nội dung đã duyệt", kiem_khoa(goc), 2)
        print("Hai bộ ĐÃ DUYỆT nguyên văn 02/12/2026, khoá băm — sửa phải qua bác sĩ (TQ-11). Cần bác sĩ kiểm chứng.")
        return 1 if so_do else 0
    except KhongDocDuoc as e:
        print(f"⚪ KHÔNG ĐO ĐƯỢC: {e}")
        return 2
    except ValueError as e:
        print(f"⛔ {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
