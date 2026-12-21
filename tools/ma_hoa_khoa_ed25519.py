#!/usr/bin/env python3
"""Mã hoá khoá riêng Ed25519 của vai ký cổng bằng MẬT KHẨU người giữ vai (QĐ-2, 21/12/2026).

Bác sĩ duyệt nguyên văn nhãn đã chọn: «Duyệt B — mã hoá bằng mật khẩu (Khuyến nghị)» (gói
audit/GOI-QUYET-DINH-KHOA-CONG-CON-LAI_20261221.md của repo gốc). Từ bản này `gate_contract` từ chối ký bằng khoá
riêng CHƯA mã hoá ngoài kiểm thử, và `approve_gate.py` hỏi mật khẩu ở Terminal có TTY ⇒ agent không ký được.

★ CHỈ NGƯỜI GIỮ VAI TỰ CHẠY ở Terminal — agent không chạy hộ, không đọc, không chép khoá. Công cụ chỉ đọc tiêu đề PEM
để báo trạng thái (`--kiem`); mã hoá đọc khoá trong chính tiến trình người chạy, kiểm khoá công khớp
`config/gate_ed25519_pubkeys/<NHÓM>.pub`, giải mã thử bằng mật khẩu vừa gõ rồi mới thay tệp (ghi tệp tạm cùng thư mục,
quyền 600, `os.replace`). Quên mật khẩu ⇒ phát khoá mới (`Phat Khoa Ed25519.command`); chữ ký cũ vẫn kiểm được bằng
khoá công cũ.

Lệnh:
  python3 tools/ma_hoa_khoa_ed25519.py --kiem                 # trạng thái năm vai: đã mã hoá · CHƯA mã hoá · không có
  python3 tools/ma_hoa_khoa_ed25519.py --role IRB             # mã hoá khoá một vai (gõ mật khẩu hai lần)
  python3 tools/ma_hoa_khoa_ed25519.py --tat-ca               # mã hoá mọi khoá CHƯA mã hoá, cùng một mật khẩu
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_contract as GC  # noqa: E402

VAI = ("IRB", "STATISTICIAN", "DATA_MANAGER", "INDEPENDENT_PEER_REVIEWER", "PI")
DO_DAI_TOI_THIEU = 10
MA_HOA, TRAN, VANG = "đã mã hoá", "CHƯA mã hoá", "không có trên máy này"


def trang_thai(nhom: str) -> str:
    """Trạng thái khoá riêng của nhóm — chỉ đọc tiêu đề PEM (64 byte đầu), không nạp khoá."""
    p = GC._ed_private_path(nhom)
    if not p.exists():
        return VANG
    with p.open("rb") as f:
        dau = f.read(64)
    return MA_HOA if GC.la_pem_ma_hoa(dau) else TRAN


def hoi_mat_khau_moi(nhan: str) -> Optional[bytes]:
    """Hỏi mật khẩu MỚI hai lần ở Terminal có TTY. Không TTY/khác nhau/quá ngắn ⇒ None (in lý do)."""
    import getpass  # noqa: PLC0415

    if not (sys.stdin and sys.stdin.isatty()):
        print("✗ Cần chạy ở Terminal (có TTY) để tự gõ mật khẩu — agent/lịch nền không chạy được lệnh này.")
        return None
    try:
        mk1 = getpass.getpass(f"Mật khẩu mới cho khoá {nhan} (≥ {DO_DAI_TOI_THIEU} ký tự, gõ không hiện chữ): ")
        mk2 = getpass.getpass("Gõ lại mật khẩu: ")
    except (EOFError, KeyboardInterrupt):
        print("✗ Đã huỷ — không đổi gì.")
        return None
    if mk1 != mk2:
        print("✗ Hai lần gõ không khớp — không đổi gì.")
        return None
    if len(mk1) < DO_DAI_TOI_THIEU:
        print(f"✗ Mật khẩu ngắn hơn {DO_DAI_TOI_THIEU} ký tự — không đổi gì.")
        return None
    return mk1.encode("utf-8")


def ma_hoa(nhom: str, mat_khau: bytes) -> Tuple[bool, str]:
    """Mã hoá khoá riêng CHƯA mã hoá của nhóm bằng `mat_khau`. Trả (thành công, thông điệp)."""
    from cryptography.hazmat.primitives.serialization import (  # noqa: PLC0415
        BestAvailableEncryption,
        Encoding,
        PrivateFormat,
        PublicFormat,
        load_pem_private_key,
        load_pem_public_key,
    )

    tt = trang_thai(nhom)
    if tt != TRAN:
        return tt == MA_HOA, f"{nhom}: {tt} — không đổi gì"
    p = GC._ed_private_path(nhom)
    priv = load_pem_private_key(p.read_bytes(), password=None)
    cong = priv.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    p_cong = GC._ed_public_path(nhom)
    if not p_cong.exists():
        return False, f"{nhom}: thiếu khoá công {p_cong.name} trong repo — không mã hoá khoá không đối chiếu được"
    cong_repo = load_pem_public_key(p_cong.read_bytes()).public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    if cong != cong_repo:
        return False, f"{nhom}: khoá riêng KHÔNG khớp khoá công trong repo — không đổi gì, kiểm lại cặp khoá"
    ma = priv.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, BestAvailableEncryption(mat_khau))
    thu = load_pem_private_key(ma, password=mat_khau)
    if thu.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo) != cong:
        return False, f"{nhom}: giải mã thử không ra đúng khoá — không đổi gì"
    tam = p.with_name(p.name + ".dang-ma-hoa")
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(ma)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tam, p)
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return True, f"{nhom}: đã mã hoá — từ giờ ký vai này phải gõ mật khẩu ở Terminal"


def kiem() -> Dict[str, str]:
    return {n: trang_thai(n) for n in VAI}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Mã hoá khoá riêng Ed25519 bằng mật khẩu (QĐ-2) — người giữ vai tự chạy")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kiem", action="store_true", help="báo trạng thái năm vai (chỉ đọc tiêu đề PEM)")
    g.add_argument("--role", choices=VAI)
    g.add_argument("--tat-ca", action="store_true", help="mã hoá mọi khoá CHƯA mã hoá bằng một mật khẩu")
    a = ap.parse_args(argv)
    if a.kiem:
        kq = kiem()
        for n, tt in kq.items():
            dau = "🟢" if tt == MA_HOA else ("🔴" if tt == TRAN else "⚪")
            print(f"{dau} {n}: {tt}")
        print("Chỉ đọc tiêu đề PEM — không nạp, không in khoá. Cần bác sĩ kiểm chứng.")
        return 1 if TRAN in kq.values() else 0
    nhom_can = [a.role] if a.role else [n for n in VAI if trang_thai(n) == TRAN]
    if not nhom_can:
        print("Không có khoá nào CHƯA mã hoá — không đổi gì.")
        return 0
    mk = hoi_mat_khau_moi(", ".join(nhom_can))
    if mk is None:
        return 2
    loi = 0
    for n in nhom_can:
        ok, tb = ma_hoa(n, mk)
        print(("✅ " if ok else "✗ ") + tb)
        loi += 0 if ok else 1
    print("Cần bác sĩ kiểm chứng.")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
