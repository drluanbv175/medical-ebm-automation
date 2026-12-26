"""Đề tài TẠM của bộ test trong `exports/` thật — mỗi test, mỗi lượt một tên CHƯA TỪNG dùng (21/12/2026).

VÌ SAO — bác sĩ dặn «đừng để lỗi đồng bộ Onedrive». Nhiều test (và công cụ chúng gọi qua tiến trình con) chỉ biết
đề tài ở `REPO_ROOT/exports/<mã>`, nên test tạo đề tài tạm NGAY TRONG thư mục đó rồi xoá khi xong. Trên máy bác sĩ repo
nằm trong cây OneDrive. Đo 21/12/2026 bằng bản chép `SyncEngineDatabase.db`: lúc 13:27 có 56 thư mục `PYTEST-*`/`TEST-*`
trong `medical-ebm-automation/exports/`, đều đã có eTag máy chủ (đã tải lên), đến 14:00 bị xoá hết. Tên CỐ ĐỊNH nên lượt
test sau tạo LẠI đúng đường dẫn vừa xoá trong khi bản xoá còn ở thùng rác OneDrive (30 ngày) ⇒ OneDrive đi
`HandleRecycledFile` ⇒ `FoundSameNamesUnderFolder` ⇒ tự ngắt đồng bộ. Cùng cơ chế với canary dây nối (PR #728).

CÁCH DÙNG — tên đề tài tạm luôn lấy qua `ten_tam` NGAY TRONG test hoặc fixture phạm vi test:

    from tests.de_tai_tam import ten_tam
    study = ten_tam("PYTEST-G2-GUARD")        # "PYTEST-G2-GUARD-<dấu lượt>-<n>"

Trong CÙNG một test (kể cả fixture phạm vi test của nó), cùng gốc ⇒ cùng tên, nên gọi `ten_tam("PYTEST-X")` ở nhiều
chỗ vẫn khớp nhau. Test khác hoặc lượt khác ⇒ tên khác. Gọi NGOÀI test (hằng mức module, tham số parametrize, fixture
phạm vi module) ⇒ cùng gốc cùng tên cho cả lượt, tức là DÙNG CHUNG cho mọi test: SAI nếu nhiều test cùng tạo rồi xoá nó.
Chốt `CanhTenTam` (nối ở tests/conftest.py) đánh ĐỎ đúng test tạo thư mục con của `exports/` thật bằng tên không mang
dấu lượt, hoặc bằng tên đã tạo trước đó trong cùng lượt. Thư mục sót (test sập giữa chừng) mang đúng khuôn và cũ hơn
`HAN_DON_SOT_GIAY` thì được dọn lúc bắt đầu lượt sau — chỉ XOÁ, không bao giờ tạo lại tên đó.

Thuần thư viện chuẩn; chạy được trên macOS, Linux, Windows.
"""
from __future__ import annotations

import itertools
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

# Dấu của LƯỢT test (một tiến trình pytest): 5 ký tự base36 của giây (vòng ~1,9 năm — dài hơn hạn thùng rác 30 ngày)
# + 2 ký tự của pid (hai lượt song song cùng giây không trùng). Ngắn để đường dẫn trên Windows không vượt 260 ký tự.
_KY_TU = "0123456789abcdefghijklmnopqrstuvwxyz"
HAN_DON_SOT_GIAY = 3600


def _base36(n: int, do_dai: int) -> str:
    ra = []
    for _ in range(do_dai):
        n, r = divmod(n, 36)
        ra.append(_KY_TU[r])
    return "".join(reversed(ra))


DAU_LUOT = _base36(int(time.time()), 5) + _base36(os.getpid(), 2)
_DEM = itertools.count(1)
_GHI_NHO: dict = {}   # (nodeid của test đang chạy, gốc) → tên đã cấp

# Tên do `ten_tam` sinh: <gốc>-<dấu lượt 7 ký tự>-<số thứ tự base36>
KHUON_TEN_TAM = re.compile(r"^(?P<goc>.+)-(?P<dau>[0-9a-z]{7})-(?P<so>[0-9a-z]+)$")


def _test_dang_chay() -> str:
    """nodeid của test đang chạy (PYTEST_CURRENT_TEST = «<nodeid> (setup|call|teardown)»); rỗng ngoài test."""
    t = os.environ.get("PYTEST_CURRENT_TEST", "")
    return t.rsplit(" (", 1)[0] if t else ""


def ten_tam(goc: str) -> str:
    """Tên đề tài tạm `<goc>-<DAU_LUOT>-<n>`: cùng test (hoặc cùng «ngoài test») + cùng gốc ⇒ cùng tên."""
    goc = str(goc).strip()
    if not goc:
        raise ValueError("ten_tam cần một gốc tên không rỗng")
    khoa = (_test_dang_chay(), goc)
    if khoa not in _GHI_NHO:
        _GHI_NHO[khoa] = "%s-%s-%s" % (goc, DAU_LUOT, _so(next(_DEM)))
    return _GHI_NHO[khoa]


def _so(n: int) -> str:
    ra = ""
    while True:
        n, r = divmod(n, 36)
        ra = _KY_TU[r] + ra
        if n == 0:
            return ra


def cua_luot_nay(ten: str) -> bool:
    """Tên do `ten_tam` của CHÍNH lượt này sinh."""
    m = KHUON_TEN_TAM.match(ten)
    return bool(m) and m.group("dau") == DAU_LUOT


# Tên mà CÔNG CỤ tự bảo đảm riêng mỗi lượt bằng khuôn của chính nó — chốt nhận như tên của lượt (vẫn bắt tên LẶP).
# Canary dây nối (tools/thu_dau_cuoi_cong_nghien_cuu.py, PR #728): `CANARY-WIRING-NC-<gốc>-<pid>-<UTC giây>-<n>`; khuôn
# chép từ `_TIEN_TO_WIRING` + `_MAU_TEN_LUOT` của công cụ — test chốt đối chiếu để hai bên không trôi.
KHUON_TEN_RIENG_CUA_CONG_CU = (
    re.compile(r"^CANARY-WIRING-NC-[A-Z0-9-]+?-\d+-\d{8}T\d{6}Z-\d+$"),
)


def ten_rieng_moi_luot(ten: str) -> bool:
    """Tên đề tài tạm riêng mỗi lượt: do `ten_tam` của lượt này sinh, hoặc theo khuôn riêng-mỗi-lượt của công cụ."""
    return cua_luot_nay(ten) or any(k.match(ten) for k in KHUON_TEN_RIENG_CUA_CONG_CU)


def don_thu_muc_sot(exports: Path, han_giay: float = HAN_DON_SOT_GIAY, bay_gio: Optional[float] = None) -> List[str]:
    """Xoá thư mục con của `exports` đúng khuôn `ten_tam` của lượt KHÁC và cũ hơn `han_giay` (test sập để sót).

    Không đụng đề tài thật (không khớp khuôn), không đụng tên của lượt đang chạy, không đụng thư mục còn mới (có thể
    là của một lượt song song). Chỉ xoá — tên khuôn này không bao giờ được tạo lại. Trả danh sách tên đã xoá."""
    da_xoa: List[str] = []
    bay_gio = time.time() if bay_gio is None else bay_gio
    try:
        con = list(Path(exports).iterdir())
    except OSError:
        return da_xoa
    for p in con:
        m = KHUON_TEN_TAM.match(p.name)
        if not m or m.group("dau") == DAU_LUOT or p.is_symlink() or not p.is_dir():
            continue
        try:
            if bay_gio - p.stat().st_mtime < han_giay:
                continue
        except OSError:
            continue
        shutil.rmtree(p, ignore_errors=True)
        if not p.exists():
            da_xoa.append(p.name)
    return da_xoa


# ── Chốt: tạo thư mục con của exports/ thật bằng tên cố định hoặc tên lặp ⇒ đỏ đúng test đó ─────────────────────
@dataclass(frozen=True)
class ViPhamTen:
    test: str
    ten: str
    ly_do: str


LY_DO_CO_DINH = "tên cố định (không lấy qua tests.de_tai_tam.ten_tam)"
LY_DO_LAP = ("tên đã được tạo rồi xoá trước đó trong cùng lượt (gọi ten_tam trong thân test/fixture phạm vi test, "
             "không ở hằng mức module dùng chung cho nhiều test)")


class CanhTenTam:
    """Ghi sổ mọi lần CHÍNH tiến trình này TẠO một thư mục con trực tiếp của `exports` thật (sự kiện audit `os.mkdir`
    trên đường dẫn chưa tồn tại). Không chặn thao tác — chỉ ghi sổ, conftest đánh đỏ đúng test lúc teardown (cùng lý
    do với tests/canh_ghi_du_lieu_that.py: ném lỗi trong móc audit bị mã `except OSError` nuốt).

    Tiến trình CON (công cụ gọi qua subprocess) không có móc này; công cụ chỉ ghi vào đề tài mà test đã đặt tên, nên
    tên do test chọn qua `ten_tam` là đủ."""

    def __init__(self, exports: Path) -> None:
        self.exports = os.path.normcase(os.path.realpath(os.fspath(exports)))
        self.test_dang_chay = "<ngoài test>"
        self.da_tao: set = set()
        self.vi_pham: List[ViPhamTen] = []

    def nhan(self, su_kien: str, tham_so: Sequence[Any]) -> None:
        if su_kien != "os.mkdir" or not tham_so:
            return
        try:
            chuoi = os.fsdecode(tham_so[0])
            tuyet_doi = os.path.abspath(chuoi)
            cha = os.path.normcase(os.path.realpath(os.path.dirname(tuyet_doi)))
        except (TypeError, ValueError, OSError):
            return
        # exports/ chưa có (bản sao mới tinh) thì lần mkdir này hỏng, `parents=True` gọi lại sau khi tạo thư mục cha
        if cha != self.exports or os.path.lexists(tuyet_doi) or not os.path.isdir(self.exports):
            return
        ten = os.path.basename(tuyet_doi)
        if not ten_rieng_moi_luot(ten):
            self.vi_pham.append(ViPhamTen(self.test_dang_chay, ten, LY_DO_CO_DINH))
        elif ten in self.da_tao:
            self.vi_pham.append(ViPhamTen(self.test_dang_chay, ten, LY_DO_LAP))
        self.da_tao.add(ten)

    def rut_cua_test(self, nodeid: str) -> List[ViPhamTen]:
        cua, con = [v for v in self.vi_pham if v.test == nodeid], [v for v in self.vi_pham if v.test != nodeid]
        self.vi_pham[:] = con
        return cua

    def rut_tat_ca(self) -> List[ViPhamTen]:
        ra, self.vi_pham[:] = list(self.vi_pham), []
        return ra


_CAC: List[CanhTenTam] = []
_da_gan = False


def _moc(su_kien: str, tham_so: Tuple[Any, ...]) -> None:
    try:
        if su_kien != "os.mkdir":
            return
        for c in tuple(_CAC):
            c.nhan(su_kien, tham_so)
    except Exception:  # noqa: BLE001 — vd lúc trình thông dịch tắt
        return


def dang_ky(canh: CanhTenTam) -> CanhTenTam:
    global _da_gan
    if not any(c is canh for c in _CAC):
        _CAC.append(canh)
    if not _da_gan:
        sys.addaudithook(_moc)
        _da_gan = True
    return canh


def huy_dang_ky(canh: CanhTenTam) -> None:
    _CAC[:] = [c for c in _CAC if c is not canh]


def cac_canh() -> Tuple[CanhTenTam, ...]:
    return tuple(_CAC)
