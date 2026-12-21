#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VẾT KIỂM TOÁN (Audit Trail) của hệ quản lý chất lượng nghiên cứu — sổ sự kiện append-only, chuỗi băm (30/11/2026).

VÌ SAO CÓ. Trước ngày 30/11/2026 chỉ CHỮ KÝ cổng mới có chuỗi băm (`approval_ledger` + niêm phong). Mọi sự kiện chất
lượng khác — mở/đóng CAPA, khoá/mở khoá một khâu, phát hiện khoá bị phá, đánh giá rủi ro — không để lại vết máy đọc:
không trả lời được «ai đổi gì, lúc nào, vì sao» (21 CFR Part 11 §11.10(e), EU GMP Annex 11 §9, ICH E6(R3) quản trị
dữ liệu, ALCOA+: quy được cho ai · rõ · đồng thời · nguyên gốc · chính xác · đầy đủ · nhất quán · bền · sẵn có).

THIẾT KẾ.
  • Tệp `<qms>/VET_KIEM_TOAN.jsonl`, MỖI DÒNG một sự kiện, chỉ NỐI THÊM. Sự kiện mang `stt` (1, 2, …), `luc` (UTC),
    `loai`, `doi_tuong`, `tac_nhan` {vai, mã tham chiếu}, `ly_do`, `chi_tiet`, `prev` (băm sự kiện trước, sự kiện đầu
    là «GENESIS») và `bam` = SHA-256 của chính sự kiện (trừ trường `bam`).
  • `kiem_chuoi` tính lại từng băm và từng mắt xích ⇒ phát hiện SỬA, XOÁ, CHÈN, ĐỔI THỨ TỰ bất kỳ dòng nào.
  • Thứ tự = `stt`, KHÔNG dùng đồng hồ (Mac và Windows lệch giờ).
  • Văn bản tự do (`ly_do`, `chi_tiet`) quét định danh người bệnh — có PII thì TỪ CHỐI ghi (sổ bền, không xoá được).
  • `tac_nhan.ma` là mã tham chiếu, không email/điện thoại/họ tên.

MỨC BẢO ĐẢM (nói đúng, không nói quá). Chuỗi băm KHÔNG có khoá ký: phát hiện được mọi sửa đổi cục bộ, nhưng người cố
ý viết lại TOÀN BỘ chuỗi từ một điểm thì tính lại được băm. Neo ngoài là git: sổ của đề tài nằm trong `exports/` (có
theo dõi git) nên lịch sử commit cho thấy việc viết lại; `dau_chuoi()` in băm đầu chuỗi để ghi vào báo cáo/commit.
Không thay chữ ký cổng (`approve_gate.py`).

Lệnh:
  python3 tools/vet_kiem_toan.py kiem  [--study <mã> | --he-thong]   # mã 0 nguyên vẹn/chưa có sổ · 1 hỏng
  python3 tools/vet_kiem_toan.py xem   [--study <mã> | --he-thong] [--n 20]
  python3 tools/vet_kiem_toan.py ghi-chu --study <mã> --vai <vai> --ma <mã> --ly-do "…"   # chỉ loại GHI_CHU
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402

TEN_TEP = "VET_KIEM_TOAN.jsonl"
# Căn cứ quy chuẩn của vết kiểm toán — in ra cùng kết quả kiểm để người đọc thấy chốt thi hành điều khoản nào
# (lớp quy chuẩn tools/lop_quy_chuan.py đối chiếu chuỗi này với sổ config/lop_quy_chuan.json, 03/12/2026).
CAN_CU = "21 CFR Part 11 §11.10(e) · EU GMP Annex 11 §9"
GENESIS = "GENESIS"
LOAI = (
    "CAPA_MO", "CAPA_CAP_NHAT", "CAPA_CHUYEN_TRANG_THAI", "CAPA_DANH_GIA_HIEU_LUC", "CAPA_XAC_NHAN_PI", "CAPA_DONG",
    "CAPA_HUY", "CAPA_TAC_DONG", "KHOA", "MO_KHOA", "KHOA_BI_PHA", "RUI_RO_DANH_GIA", "GHI_CHU",
    # 30/11/2026 — bác sĩ: «Khi cổng chặn hãy thông báo, việc mở cổng, cho qua cổng là quyền quyết định của tôi».
    # Chỉ ghi NGUYÊN VĂN lời bác sĩ nói trong chat (tools/nguyen_tac_cong.py cho-qua); agent không tự tạo sự kiện này.
    "QUYET_DINH_BAC_SI",
    # 03/12/2026 — P-13: «Một cổng đã khóa không bao giờ bị chỉnh sửa trực tiếp; nó chỉ được thay thế bằng một phiên bản
    # mới thông qua quy trình thay đổi có kiểm soát.» — so_khoa.py ghi khi lưu bản bất biến của một phiên bản đã khoá.
    "LUU_TRU_PHIEN_BAN",
    # 03/12/2026 — bước 2 bác sĩ duyệt («làm theo thứ tự 1 → 2 → 3 → 4 các bước chưa»): so_khoa.py chup TỪ CHỐI
    # ghi khoá khi chuẩn khoá của khâu (tools/chuan_khoa.py — ba trục cổng · ma trận 8 nguyên tắc · nhất quán ·
    # trích dẫn) chưa DAT.
    "TU_CHOI_KHOA",
    # 03/12/2026 — bước 4 bác sĩ duyệt (đo hiệu lực biện pháp): so_khoa.py phan-loai-mo ghi nguyên nhân HỒI CỨU cho lần
    # mở khoá TRƯỚC luật (lần mở sau luật ghi nguyên nhân ngay trong MO_KHOA).
    "PHAN_LOAI_MO_KHOA",
    # 10/12/2026 — bác sĩ 09/12: «một nghiên cứu được khóa khi toàn bộ các cổng đã được khóa và vượt qua kiểm tra cuối
    # cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập» — tools/khoa_de_tai.py ghi khi khoá
    # đề tài.
    "KHOA_DE_TAI",
    # 10/12/2026 — khoá HỆ THỐNG nghiên cứu (Research Lock) và kiểm soát thay đổi sau khoá (tools/khoa_he_thong.py).
    "KHOA_HE_THONG",
    "THAY_DOI_HE_THONG",
    # 14/12/2026 — đóng vòng theo cơ chế (so_khoa.py gan-co-che): gắn lần mở do lỗi hệ thống mã hứng LH-04 sang cơ chế
    # đã có biện pháp dựng SAU lần mở; nối đuôi, sự kiện MO_KHOA gốc giữ nguyên.
    "GAN_CO_CHE",
    # 21/12/2026 — P0 «ghi căn cứ đo vào mỗi phiên bản khoá» (so_khoa.py ghi-can-cu): ghi MỐC căn cứ cho phiên bản đang
    # khoá SAU khi đo lại chuẩn khoá trên căn cứ hiện tại ra DAT — phiên bản khoá trước 21/12 (chưa có căn cứ) hoặc căn
    # cứ đã đổi sau khoá. Không đổi nội dung khoá, không mở khoá.
    "GHI_CAN_CU_KHOA",
)
_TRUONG = ("stt", "luc", "loai", "doi_tuong", "tac_nhan", "ly_do", "chi_tiet", "prev", "bam")
TRAN_LY_DO = 2000


def tep_so(qms_dir: Path) -> Path:
    return Path(qms_dir) / TEN_TEP


def _bam_su_kien(sk: Dict[str, Any]) -> str:
    return Q.bam({k: v for k, v in sk.items() if k != "bam"})


def doc(qms_dir: Path) -> List[Dict[str, Any]]:
    """Mọi sự kiện (dòng hỏng ⇒ ValueError — dùng `kiem_chuoi` để báo lỗi thay vì ném)."""
    p = tep_so(qms_dir)
    if not p.is_file():
        return []
    ra = []
    for i, dong in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not dong.strip():
            continue
        try:
            ra.append(json.loads(dong))
        except ValueError as exc:
            raise ValueError(f"dòng {i} không phải JSON: {exc}") from None
    return ra


def kiem_chuoi(qms_dir: Path) -> Tuple[bool, List[str], int]:
    """(nguyên vẹn?, lỗi, số sự kiện). Sổ chưa có ⇒ (True, [], 0)."""
    p = tep_so(qms_dir)
    if not p.is_file():
        return True, [], 0
    loi: List[str] = []
    prev = GENESIS
    n = 0
    for i, dong in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not dong.strip():
            loi.append(f"dòng {i}: dòng trống giữa sổ")
            continue
        try:
            sk = json.loads(dong)
        except ValueError:
            loi.append(f"dòng {i}: không phải JSON")
            prev = None
            continue
        n += 1
        if not isinstance(sk, dict) or set(sk) != set(_TRUONG):
            loi.append(f"dòng {i}: sai tập trường")
            prev = sk.get("bam") if isinstance(sk, dict) else None
            continue
        if sk["stt"] != n:
            loi.append(f"dòng {i}: stt {sk['stt']} ≠ {n} (thiếu/chèn/đổi thứ tự)")
        if prev is not None and sk["prev"] != prev:
            loi.append(f"dòng {i}: mắt xích gãy — prev không khớp băm sự kiện trước")
        if _bam_su_kien(sk) != sk["bam"]:
            loi.append(f"dòng {i}: băm không khớp nội dung — sự kiện đã bị sửa sau khi ghi")
        if sk["loai"] not in LOAI:
            loi.append(f"dòng {i}: loại sự kiện lạ {sk['loai']!r}")
        prev = sk["bam"]
    return not loi, loi, n


def dau_chuoi(qms_dir: Path) -> Optional[str]:
    ds = doc(qms_dir)
    return ds[-1]["bam"] if ds else None


def ghi_su_kien(qms_dir: Path, loai: str, doi_tuong: str, tac_nhan: Dict[str, str], ly_do: str,
                chi_tiet: Optional[Dict[str, Any]] = None, luc: Optional[str] = None) -> Dict[str, Any]:
    """Nối MỘT sự kiện vào sổ. Từ chối khi: loại lạ · tác nhân sai · lý do rỗng/quá dài · có PII · sổ đang hỏng (không
    nối tiếp lên một chuỗi đã gãy — sửa nguyên nhân trước)."""
    if loai not in LOAI:
        raise ValueError(f"loại sự kiện phải thuộc {LOAI}")
    loi = Q.kiem_tac_nhan(tac_nhan)
    if loi:
        raise ValueError("; ".join(loi))
    if not Q.co_noi_dung(ly_do) or len(ly_do) > TRAN_LY_DO:
        raise ValueError(f"lý do phải có nội dung và ≤ {TRAN_LY_DO} ký tự")
    if not Q.co_noi_dung(doi_tuong):
        raise ValueError("thiếu đối tượng của sự kiện")
    pii = Q.quet_pii(ly_do, chi_tiet or {})
    if pii:
        raise ValueError(f"từ chối ghi — nghi định danh người bệnh: {'; '.join(pii[:3])}")
    ok, loi_chuoi, n = kiem_chuoi(qms_dir)
    if not ok:
        raise ValueError(f"sổ vết kiểm toán đang HỎNG ({loi_chuoi[0]}) — không nối tiếp; xử lý bằng CAPA trước")
    truoc = doc(qms_dir)
    sk: Dict[str, Any] = {
        "stt": n + 1, "luc": luc or Q.bay_gio(), "loai": loai, "doi_tuong": str(doi_tuong),
        "tac_nhan": {"vai": tac_nhan["vai"], "ma": tac_nhan["ma"]}, "ly_do": ly_do, "chi_tiet": chi_tiet or {},
        "prev": truoc[-1]["bam"] if truoc else GENESIS,
    }
    sk["bam"] = _bam_su_kien(sk)
    p = tep_so(qms_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(Q.json_chuan(sk) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return sk


def su_kien_cua(qms_dir: Path, doi_tuong: str) -> List[Dict[str, Any]]:
    return [s for s in doc(qms_dir) if s.get("doi_tuong") == doi_tuong]


def _qms_tu_tham_so(a: argparse.Namespace) -> Path:
    if a.he_thong:
        return Q.thu_muc_qms(None)
    if not a.study:
        raise SystemExit("cần --study <mã> hoặc --he-thong")
    return Q.thu_muc_qms(a.study)


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Vết kiểm toán chuỗi băm của hệ quản lý chất lượng nghiên cứu.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    for ten in ("kiem", "xem", "ghi-chu"):
        p = sub.add_parser(ten)
        p.add_argument("--study")
        p.add_argument("--he-thong", action="store_true")
        if ten == "xem":
            p.add_argument("--n", type=int, default=20)
        if ten == "ghi-chu":
            p.add_argument("--vai", required=True, choices=Q.VAI)
            p.add_argument("--ma", required=True)
            p.add_argument("--doi-tuong", default="DE_TAI")
            p.add_argument("--ly-do", required=True)
    a = ap.parse_args(argv)
    qd = _qms_tu_tham_so(a)
    if a.lenh == "kiem":
        ok, loi, n = kiem_chuoi(qd)
        if n == 0 and ok:
            print(f"⚪ chưa có sổ vết kiểm toán ở {qd.as_posix()} — chưa có sự kiện chất lượng nào")
            return 0
        if ok:
            print(f"🟢 vết kiểm toán nguyên vẹn — {n} sự kiện · đầu chuỗi {dau_chuoi(qd)[:16]} · căn cứ {CAN_CU}")
            return 0
        print(f"🔴 vết kiểm toán HỎNG — {len(loi)} lỗi / {n} sự kiện · căn cứ {CAN_CU}")
        for x in loi[:20]:
            print(f"  • {x}")
        return 1
    if a.lenh == "xem":
        for s in doc(qd)[-a.n:]:
            print(f"#{s['stt']:>4} {s['luc']} {s['loai']:<24} {s['doi_tuong']:<22} {s['tac_nhan']['vai']}:"
                  f"{s['tac_nhan']['ma']} — {s['ly_do'][:100]}")
        return 0
    try:
        sk = ghi_su_kien(qd, "GHI_CHU", a.doi_tuong, {"vai": a.vai, "ma": a.ma}, a.ly_do)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    print(f"✅ đã ghi sự kiện #{sk['stt']} ({sk['bam'][:16]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
