"""Làm mới bản sao Obsidian NGAY SAU khi ký cổng G (kết nối PHỤ, chạy nền).

Vì sao có tệp này (03/12/2026, bác sĩ duyệt «làm các bước nâng cấp được đề xuất»): lớp «Nghiên cứu» của vault
(`<gốc hệ>/tools/xuat_obsidian.py` + `obsidian_nghien_cuu.py`) đã biết so vân tay thư mục đề tài — sổ cái,
niêm phong, checkpoint — nhưng KHÔNG AI báo cho nó khi một cổng vừa được ký. Vault chỉ được làm mới ở bước ⑩
của dây chuyền chứng cứ, lúc mở phiên (`--kiem`) hoặc khi chạy tay ⇒ ký G2 xong, trang đề tài trong Obsidian
vẫn hiện trạng thái cũ cho tới phiên sau.

Ranh giới (đọc trước khi sửa):
  • Kết nối PHỤ (KN-09): mọi lỗi ở đây bị NUỐT — KHÔNG BAO GIỜ đổi mã thoát của `approve_gate.py`, nội dung
    sổ cái, con dấu niêm phong hay thứ tự ghi. Chỉ ĐĂNG KÝ việc phóng lúc tiến trình thoát (atexit), sau khi
    sổ đã ghi + niêm phong xong.
  • Chỉ PHÓNG `xuat_obsidian.py --phong-nen`: công cụ ấy tự bỏ qua khi vault chưa bật, tự so vân tay (bản
    sao còn tươi thì KHÔNG làm gì), có khoá chống chạy chồng. Vault là bản sao ĐỌC MỘT CHIỀU: không ghi gì
    ngược về repo y khoa, không gọi API.
  • Chỉ khi: sổ cái nằm trong `exports/` THẬT của repo này; repo này nằm LỒNG trong gốc hệ (gốc có
    `tools/xuat_obsidian.py` và `EBM-Dashboards/`) — worktree/bản sao trần không đủ ⇒ không phóng; NGOÀI
    kiểm thử (`pytest` đã nạp ⇒ không); chưa tắt bằng biến môi trường EBM_KHONG_LAM_MOI_OBSIDIAN=1.
"""
from __future__ import annotations

import atexit
import os
import subprocess
import sys
from pathlib import Path

REPO_Y = Path(__file__).resolve().parents[1]
BIEN_TAT = "EBM_KHONG_LAM_MOI_OBSIDIAN"
_DA_DANG_KY = False


def _dang_kiem_thu() -> bool:
    return "pytest" in sys.modules or bool(os.environ.get("PYTEST_CURRENT_TEST"))


def tim_goc_he(repo_y: Path = REPO_Y) -> Path | None:
    """Gốc hệ EBM chứa repo y khoa này (repo LỒNG một tầng) — chỉ khi gốc có công cụ xuất vault và dashboard thật."""
    goc = Path(repo_y).resolve().parent
    try:
        if (goc / "medical-ebm-automation").resolve() != Path(repo_y).resolve():
            return None
        if not (goc / "tools" / "xuat_obsidian.py").is_file() or not (goc / "EBM-Dashboards").is_dir():
            return None
    except OSError:
        return None
    return goc


def co_the_lam_moi(tep_so_cai: Path, repo_y: Path = REPO_Y, moi_truong=None, dang_kiem_thu=None) -> Path | None:
    """Trả gốc hệ nếu được phép phóng làm mới cho lần ghi sổ cái `tep_so_cai`; không thì None. Không bao giờ ném."""
    try:
        env = os.environ if moi_truong is None else moi_truong
        if env.get(BIEN_TAT) == "1":
            return None
        if (dang_kiem_thu or _dang_kiem_thu)():
            return None
        exports = (Path(repo_y) / "exports").resolve()
        so = Path(tep_so_cai).resolve()
        if exports not in so.parents:
            return None
        return tim_goc_he(repo_y)
    except Exception:  # noqa: BLE001 — kết nối phụ: lỗi bất ngờ ⇒ không phóng, không làm hỏng việc ký
        return None


def lenh_lam_moi(goc: Path) -> list[str]:
    cong_cu = str(Path(goc) / "tools" / "xuat_obsidian.py")
    return [sys.executable, cong_cu, "--phong-nen", "--im", "--goc-du-lieu", str(goc)]


def phong(goc: Path, spawner=None) -> bool:
    """Phóng `xuat_obsidian.py --phong-nen` ở NỀN, tách hẳn tiến trình. Nuốt mọi lỗi. `spawner` (test) thay Popen."""
    try:
        lenh = lenh_lam_moi(goc)
        if spawner is not None:
            spawner(lenh)
            return True
        kw: dict = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL,
                    "cwd": str(goc)}
        if os.name == "nt":
            kw["creationflags"] = 0x00000008 | 0x08000000 | 0x00004000   # DETACHED | NO_WINDOW | BELOW_NORMAL_PRIORITY
        else:
            kw["start_new_session"] = True
        subprocess.Popen(lenh, **kw)
        return True
    except Exception:  # noqa: BLE001
        return False


def dang_ky_khi_thoat(tep_so_cai: Path, *, dang_ky=None, **kw) -> bool:
    """Sau một lần ghi sổ cái THÀNH CÔNG: đăng ký MỘT lần việc làm mới vault lúc thoát.

    Trả True nếu đã đăng ký. Không bao giờ ném."""
    global _DA_DANG_KY
    try:
        if _DA_DANG_KY:
            return False
        goc = co_the_lam_moi(tep_so_cai, **kw)
        if goc is None:
            return False
        (dang_ky or atexit.register)(phong, goc)
        _DA_DANG_KY = True
        return True
    except Exception:  # noqa: BLE001
        return False
