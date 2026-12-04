"""Mã băm hex không phải số điện thoại — vá 04/12/2026.

Ca thật: dòng «→ Hợp đồng SAP máy đọc: G4_SAP_CONTRACT_….json · sha256 7fd5c1f3…d01245999013f…» trong
G4_A5_SAP_FINAL của C1a bị báo EXP-PII «số điện thoại», vì mẫu số điện thoại chỉ chặn CHỮ SỐ đứng sát hai bên nên
khớp đoạn «01245999013» giữa chuỗi băm. Vá: che chuỗi băm hex ≥ 32 ký tự trước khi dò. Luật vẫn phải bắt số điện
thoại, căn cước, email thật, kể cả khi chúng nằm CÙNG dòng với một chuỗi băm.
Gọi thẳng check_file() thật trên tệp tạm.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import verify_exports_integrity as VEI  # noqa: E402

# Chuỗi băm đúng như trong SAP C1a (chứa «0» + 10 chữ số «1245999013» kẹp giữa hai chữ hex).
BAM_THAT = "7fd5c1f32829bdb72cb62d01245999013f8a95c14a27f4ec366d4d2dee72b2b2"


def _pii(tmp_path, dong: str) -> list:
    f = tmp_path / "PYTEST-tai-lieu.md"
    f.write_text("Cần bác sĩ kiểm chứng.\n" + dong + "\n", encoding="utf-8", newline="\n")
    rep = VEI.Report()
    VEI.check_file(f, rep)
    return [x for x in rep.findings if x.code == "EXP-PII"]


def test_dong_that_sap_c1a_khong_bi_bao_oan(tmp_path):
    dong = ("  → Hợp đồng SAP máy đọc: G4_SAP_CONTRACT_hai-long-benh-nhan-C1a-BVQY175.json · sha256 "
            + BAM_THAT)
    assert not _pii(tmp_path, dong)


def test_bam_md5_sha1_viet_hoa_khong_bi_bao_oan(tmp_path):
    assert not _pii(tmp_path, "md5 a0912345678b0912345678c091234567")  # 32 ký tự hex
    assert not _pii(tmp_path, "sha1 " + "F0912345678A" * 3 + "B0C0")  # 40 ký tự hex viết hoa


def test_so_dien_thoai_that_van_bi_bat(tmp_path):
    assert _pii(tmp_path, "Liên hệ: 0912345678")
    assert _pii(tmp_path, "Điện thoại +84912345678")


def test_so_dien_thoai_cung_dong_voi_ma_bam_van_bi_bat(tmp_path):
    assert _pii(tmp_path, "sha256 " + BAM_THAT + " · liên hệ 0912345678")


def test_can_cuoc_va_email_van_bi_bat(tmp_path):
    assert _pii(tmp_path, "CCCD 001234567890")
    assert _pii(tmp_path, "Gửi về nguoi.mau@vidu.vn")


def test_chuoi_hex_ngan_hon_32_khong_duoc_che(tmp_path):
    """Chỉ che chuỗi đủ dài như mã băm; dãy hex ngắn có số điện thoại vẫn bị bắt."""
    assert _pii(tmp_path, "mã ab 0912345678 cd")
    assert _pii(tmp_path, "ref-0912345678")


def test_dong_so_khop_mau_hex_bam_dung_do_dai():
    """Mẫu che phải ăn trọn chuỗi băm, không ăn vào từ dài hơn có chữ ngoài hex."""
    assert VEI._HEX_BAM.fullmatch(BAM_THAT)
    assert not VEI._HEX_BAM.search("x" + BAM_THAT)  # dính chữ không phải hex ⇒ không phải chuỗi băm độc lập
    assert not VEI._HEX_BAM.search("a" * 31)
