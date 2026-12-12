"""Mã thoát của bước giám sát phản ánh CÔNG VIỆC, không phản ánh lỗi ghi nhật ký — CAPA-20261212-01 (12/12/2026).

Sáng 12/12 mọi lượt tuần sau 06:58 kết thúc «bước (1)=120 (2)=120» dù pipeline đã chạy xong và đã gửi email. 120 là mã
CPython trả khi không flush được stdout/stderr lúc thoát: đầu ra bước chuyển hướng thẳng vào `launchd_weekly.log` trong
OneDrive, OneDrive trả `[Errno 60] Operation timed out` ⇒ trạng thái tuần LỖI ⇒ lưới tự khởi động phóng lại
⇒ email trùng.
Bản vá: `scripts/_ghi_nhat_ky_buoc.sh::ghi_buoc` ghi đầu ra vào tệp tạm ngoài OneDrive rồi mới nối vào $LOG; mã trả về
luôn là mã của bước; không nối được thì giữ bản đầu ra ở `$EBM_NHAT_KY_CHO`.

Kiểm đột biến: mảnh `config/dot_bien/capa-ban-tin-da-gui-20261212.json` (mã GNB-*).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "scripts" / "_ghi_nhat_ky_buoc.sh"
BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None, reason="không có bash")


def _chay(tmp_path: Path, log: Path, lenh: str) -> tuple[int, str]:
    """Nạp helper, chạy `ghi_buoc <lenh>`, trả (mã của ghi_buoc, stderr)."""
    kich_ban = f"""
set -u
export EBM_NHAT_KY_CHO='{(tmp_path / "cho").as_posix()}'
export GHI_BUOC_CHO_GIAY=0
export TMPDIR='{(tmp_path / "tam").as_posix()}'
mkdir -p "$TMPDIR"
LOG='{log.as_posix()}'
. '{HELPER.as_posix()}'
ghi_buoc {lenh}
echo "ma=$?"
"""
    r = subprocess.run([BASH, "-c", kich_ban], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60)
    ma = int(re.search(r"ma=(\d+)", r.stdout).group(1))
    return ma, r.stderr


def _py(code: str) -> str:
    return f"'{Path(sys.executable).as_posix()}' -c \"{code}\""


def test_giu_ma_cua_buoc_va_noi_dau_ra_vao_log(tmp_path):
    log = tmp_path / "log"
    ma, _err = _chay(tmp_path, log, _py("import sys; print('xin chao buoc'); sys.exit(3)"))
    assert ma == 3, "ghi_buoc phải trả đúng mã của bước"
    assert "xin chao buoc" in log.read_text(encoding="utf-8")
    assert list((tmp_path / "tam").iterdir()) == [], "tệp tạm phải được dọn khi đã nối xong"


def test_log_khong_ghi_duoc_buoc_van_chay_va_ma_dung(tmp_path):
    """★ Tách mã bước khỏi lỗi ghi nhật ký: $LOG không mở được để ghi (ở đây là một THƯ MỤC) mà bước vẫn chạy trọn,
    mã trả về là mã thật của bước, đầu ra được giữ ở thư mục chờ — không mất, không im lặng."""
    log = tmp_path / "log-la-thu-muc"
    log.mkdir()
    dau = tmp_path / "da-chay"
    ma, err = _chay(tmp_path, log, _py(f"open(r'{dau.as_posix()}','w').write('1'); print('noi dung giu lai')"))
    assert dau.exists(), "bước phải được chạy dù không ghi được nhật ký"
    assert ma == 0, f"mã bước bị lỗi ghi nhật ký làm sai ({ma}) — đúng kiểu 120 sáng 12/12"
    giu = list((tmp_path / "cho").iterdir())
    assert len(giu) == 1 and "noi dung giu lai" in giu[0].read_text(encoding="utf-8")
    assert "không nối được" in err


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="/dev/full chỉ có trên Linux")
def test_tai_lap_ma_120_khi_ghi_thang_va_ghi_buoc_tranh_duoc(tmp_path):
    """Tái lập cơ chế 120: Python ghi stdout vào tệp ghi lỗi ⇒ thoát 120. Qua ghi_buoc ⇒ mã 0 (mã thật của bước)."""
    cu = subprocess.run([BASH, "-c", f"{_py('print(1)')} >> /dev/full 2>&1; echo ma=$?"],
                        capture_output=True, text=True, timeout=60)
    assert "ma=120" in cu.stdout, f"không tái lập được 120: {cu.stdout!r}"
    ma, _err = _chay(tmp_path, Path("/dev/full"), _py("print(1)"))
    assert ma == 0


@pytest.mark.parametrize("ten", ["weekly_safety.sh", "monthly_update.sh", "evidence_integrity_monthly.sh"])
def test_script_chu_so_huu_khong_ghi_thang_buoc_python_vao_log(ten):
    noi = (REPO / "scripts" / ten).read_text(encoding="utf-8")
    assert "_ghi_nhat_ky_buoc.sh" in noi, f"{ten} chưa nạp helper ghi_buoc"
    thang = [d for d in noi.splitlines() if not d.lstrip().startswith("#") and '>> "$LOG" 2>&1' in d]
    assert thang == [], f"{ten} còn bước ghi thẳng đầu ra vào $LOG (OneDrive): {thang}"
