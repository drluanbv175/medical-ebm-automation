"""Hồi quy: rào chống đè mất SAP đã biên tập — run_g4_auto, 01/09/2026.

Lỗi thật (kiểm toàn diện tầng thiết kế): trước bản vá, run_g4_auto đè
G4_A5_SAP_FINAL_<study>.md VÔ ĐIỀU KIỆN — không sao lưu, không rào. Ca suýt
xảy ra trên đề tài thật C1a: SAP v1.1 (12 mục đồng bộ từ đề cương đã duyệt,
12/13 tiêu chí G4 PASS, chỉ còn 3 nhãn [CẦN) sẽ bị thay bằng template 23 nhãn
[CẦN nếu ai chạy lại G4 — kể cả chỉ để xoá cảnh báo freshness của
run_pipeline. Đo sống 01/09: rào từ chối đúng, hash SAP không đổi.

Bốn hành vi phải khoá:
1. Chưa có SAP → sinh bình thường (exit 0) — hành vi cũ nguyên vẹn.
2. SAP đang có ĐẦY ĐỦ HƠN template (ít [CẦN hơn) → TỪ CHỐI (exit 2), nội
   dung không đổi từng byte, và VẪN sao lưu .bak-*.
3. --regenerate-sap → được đè có chủ đích, bản cũ vẫn .bak-*.
4. SAP cũ KÉM đầy đủ hơn template → đè như cũ nhưng có .bak-*.
"""

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from tests.de_tai_tam import ten_tam  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
PYTHON = sys.executable


def _seed(study_dir: Path) -> None:
    """04/10/2026 (soát từng cổng G4-04): G4 CHẤM SỐNG G3 — G3_checkpoint trơn nay là G3 BỊ CHẶN và run_g4_auto từ
    chối sinh SAP (đúng luật). Dựng chuỗi G0→G1 RCT đã chốt → G3 chạy THẬT (tests/_chuoi_da_chot.py); test này chỉ
    khoá rào chống đè nên không cần G3 đã xác nhận."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from _chuoi_da_chot import dung_g0_g3_da_chot

    dung_g0_g3_da_chot(study_dir, study_dir.name, chot_g3=False)


def _run_g4(study: str, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PYTHON, str(TOOLS_DIR / "run_g4_auto.py"), "--study", study, *extra],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=120)


def _sap_path(study: str) -> Path:
    return REPO_ROOT / "exports" / study / f"G4_A5_SAP_FINAL_{study}.md"


def _rmtree_retry(d: Path) -> None:
    for _ in range(3):
        try:
            if d.exists():
                shutil.rmtree(d)
            return
        except OSError:
            time.sleep(0.3)


class TestRaoChongDeSap:
    def test_toan_chu_trinh_rao_de(self):
        study = ten_tam("PYTEST-G4-SAP-GUARD")
        d = REPO_ROOT / "exports" / study
        _rmtree_retry(d)
        try:
            _seed(d)
            # (1) Chưa có SAP → sinh bình thường
            r1 = _run_g4(study)
            assert r1.returncode == 0, r1.stdout + r1.stderr
            sap = _sap_path(study)
            assert sap.exists()
            template = sap.read_text(encoding="utf-8")
            assert template.count("[CẦN") > 3, "template phải còn nhiều nhãn [CẦN"

            # (2) Giả lập SAP đã được biên tập gần xong (ít [CẦN hơn hẳn)
            ban_bien_tap = template.replace("[CẦN", "ĐÃ-ĐIỀN", template.count("[CẦN") - 1)
            sap.write_text(ban_bien_tap, encoding="utf-8", newline="\n")
            # 11/10/2026: từ chối đè vẫn phải LÀM TƯƠI checkpoint (bản cũ thoát trước khi ghi ⇒ G4 «cũ hơn thượng
            # nguồn» vĩnh viễn ⇒ G10-AUTO-03 chặn mọi gói G10) và KHÔNG đè .docx chuẩn của bản đã biên tập.
            cp = d / "G4_checkpoint.json"
            docx = sap.with_suffix(".docx")
            cu = time.time() - 3600
            os.utime(cp, (cu, cu))
            docx_truoc = docx.read_bytes() if docx.exists() else None
            r2 = _run_g4(study)
            assert r2.returncode == 2, (
                f"phải TỪ CHỐI đè SAP đầy đủ hơn (rc={r2.returncode})\n" + r2.stdout)
            assert "TỪ CHỐI đè SAP" in r2.stdout
            assert sap.read_text(encoding="utf-8") == ban_bien_tap, (
                "nội dung SAP đã biên tập phải nguyên vẹn từng byte")
            assert cp.stat().st_mtime > cu + 1800, "từ chối đè vẫn phải làm tươi G4_checkpoint.json"
            assert json.loads(cp.read_text(encoding="utf-8")).get("sap_giu_ban_bien_tap") is True
            if docx_truoc is not None:
                assert docx.read_bytes() == docx_truoc, ".docx của SAP đã biên tập không được đè bằng khuôn máy"
            baks = sorted(d.glob(f"{sap.name}.bak-*"))
            assert baks, "từ chối vẫn phải sao lưu .bak-*"

            # (3) --regenerate-sap → đè có chủ đích, vẫn .bak
            time.sleep(1.1)  # để tên .bak (độ phân giải giây) không trùng
            r3 = _run_g4(study, "--regenerate-sap")
            assert r3.returncode == 0, r3.stdout + r3.stderr
            assert sap.read_text(encoding="utf-8") != ban_bien_tap
            assert len(sorted(d.glob(f"{sap.name}.bak-*"))) > len(baks)

            # (4) SAP cũ KÉM đầy đủ hơn (nhiều [CẦN hơn template) → đè như cũ. 14/11/2026 (K6): luật đếm nhãn nay CHỈ
            # áp cho SAP CHƯA có dấu bản máy sinh (sinh trước bản vá, như C1a) — fixture xoá dấu để dựng đúng «SAP cũ».
            dau = d / "_dau_may_sinh" / f"{sap.name}.json"
            assert dau.exists(), "lượt sinh lại (3) phải ghi dấu bản máy sinh"
            dau.unlink()
            sap.write_text(template + "\n[CẦN X] [CẦN Y] [CẦN Z]\n",
                           encoding="utf-8", newline="\n")
            time.sleep(1.1)
            r4 = _run_g4(study)
            assert r4.returncode == 0, r4.stdout + r4.stderr
            assert "[CẦN X]" not in sap.read_text(encoding="utf-8")

            # (5) 14/11/2026 (K6): SAP CÓ dấu mà nội dung đã khác dấu ⇒ GIỮ (chặt hơn luật đếm cũ).
            assert dau.exists(), "lượt đè (4) phải ghi lại dấu"
            ban_sua = sap.read_text(encoding="utf-8") + "\n[CẦN X — thống kê viên sửa tay]\n"
            sap.write_text(ban_sua, encoding="utf-8", newline="\n")
            time.sleep(1.1)
            r5 = _run_g4(study)
            assert r5.returncode == 2, r5.stdout + r5.stderr
            assert sap.read_text(encoding="utf-8") == ban_sua
            assert "lệch dấu SHA-256" in r5.stdout
        finally:
            _rmtree_retry(d)
