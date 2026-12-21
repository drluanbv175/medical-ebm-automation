"""Canary dây nối dùng TÊN ĐỀ TÀI RIÊNG mỗi lượt — không ghi rồi xoá lặp lại cùng một thư mục trong cây OneDrive.

Sự cố thật 21/12/2026: OneDrive trên Mac tự ngắt 4 lần sáng đó vì bộ sinh vault Obsidian tạo lại đúng đường dẫn 176 tệp
vừa bị xoá (OneDrive coi là tệp «tái chế» — HandleRecycledFile — rồi sinh mục trùng tên và tự ngắt). Canary dây nối
`run_wiring_canary()` cùng cơ chế ở quy mô nhỏ: mỗi lượt (do `kiem_chi_tiet_he_nghien_cuu.py` gọi) tạo
`exports/CANARY-WIRING-NC-{G8,G4,G2,THU-TU,BA-TRUC}` rồi xoá trong `finally`; lượt sau tạo lại ĐÚNG năm tên vừa xoá —
nhật ký OneDrive 21/12 ghi HandleRecycledFile cho chúng lúc 11:36 và 12:15.

Các ca:
1. Hai lượt liền nhau (cùng tiến trình, có thể cùng giây) ⇒ hai bộ tên khác nhau hoàn toàn, mỗi tên giữ tiền tố gốc;
   cả hai lượt vẫn bắt đủ mọi dây nối (6/6 từ khi thêm dây chốt bộ máy 21/12); sau hai lượt không sót thư mục canary
   nào trong `exports/`.
2. Dọn thư mục SÓT (lượt bị giết trước khi `finally` chạy): chỉ dọn thư mục đúng khuôn canary và đủ cũ; không đụng
   thư mục của lượt đang chạy song song, thư mục khác khuôn hay đề tài thật.

Đột biến đã kiểm (sổ `config/dot_bien/canary-wiring-ten-rieng-20261221.json`): trả lại tên cố định ⇒ ca 1 đỏ; bỏ dọn
trong `finally` ⇒ ca 1 đỏ; bỏ ngưỡng tuổi / bỏ khớp khuôn khi dọn sót ⇒ ca 2 đỏ.
"""
from __future__ import annotations

import io
import os
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import thu_dau_cuoi_cong_nghien_cuu as CANARY  # noqa: E402

TEN_GOC = [c.study for c in CANARY.build_wiring_checks()]


def _thu_muc_canary(exports_dir: Path) -> set[str]:
    if not exports_dir.is_dir():
        return set()
    return {p.name for p in exports_dir.iterdir() if p.name.startswith("CANARY-WIRING")}


def test_hai_luot_dung_ten_rieng_va_khong_sot_thu_muc():
    exports_dir = REPO_ROOT / "exports"
    truoc = _thu_muc_canary(exports_dir)
    # Một thư mục SÓT giả của lượt cũ bị giết (đủ cũ, đúng khuôn) — lượt thật phải dọn nó. Tên mang pid + ns của lần
    # chạy test này nên chính test cũng không tạo lại một đường dẫn cố định trong cây OneDrive.
    sot = exports_dir / f"{TEN_GOC[0]}-{os.getpid()}-20000101T000000Z-{time.time_ns()}"
    sot.mkdir(parents=True)
    rat_cu = time.time() - CANARY._TUOI_SOT_GIAY - 600
    os.utime(sot, (rat_cu, rat_cu))

    with redirect_stdout(io.StringIO()):
        luot_1 = CANARY.run_wiring_canary()
        luot_2 = CANARY.run_wiring_canary()
    assert not sot.exists(), "lượt canary không dọn thư mục sót của lượt bị giết"

    ten_1 = [r["study"] for r in luot_1["wiring_results"]]
    ten_2 = [r["study"] for r in luot_2["wiring_results"]]

    # Ngữ nghĩa canary giữ nguyên: approve_gate vẫn từ chối ghi ledger ở mọi dây nối, cả hai lượt.
    assert luot_1["wiring_exit_code"] == 0 and luot_2["wiring_exit_code"] == 0
    assert len(ten_1) == len(ten_2) == len(TEN_GOC) == 6

    # Mỗi lượt một bộ tên riêng: không tên nào của lượt 2 trùng tên của lượt 1 (đường dẫn vừa xoá không tái sinh).
    assert len(set(ten_1)) == len(TEN_GOC) and len(set(ten_2)) == len(TEN_GOC)
    assert set(ten_1).isdisjoint(ten_2), f"lượt 2 tạo lại đúng tên lượt 1 vừa xoá: {sorted(set(ten_1) & set(ten_2))}"
    for goc, t1, t2 in zip(TEN_GOC, ten_1, ten_2):
        assert t1.startswith(goc + "-") and t2.startswith(goc + "-"), (goc, t1, t2)
        assert t1 != goc and t2 != goc

    # Không sót: mọi thư mục của hai lượt đã dọn, exports/ không thêm thư mục canary nào.
    for t in ten_1 + ten_2:
        assert not (exports_dir / t).exists(), f"sót thư mục canary {t}"
    assert _thu_muc_canary(exports_dir) == truoc


def test_don_thu_muc_sot_chi_dung_khuon_va_du_cu(tmp_path):
    exports_dir = tmp_path / "exports"
    exports_dir.mkdir()
    bay_gio = time.time()
    cu = bay_gio - CANARY._TUOI_SOT_GIAY - 60

    def tao(ten: str, mtime: float) -> Path:
        p = exports_dir / ten
        p.mkdir()
        (p / "approval_ledger.json").write_text("[]", encoding="utf-8", newline="\n")
        os.utime(p, (mtime, mtime))
        return p

    sot_moi_khuon = tao(f"{TEN_GOC[0]}-4242-20261221T043600Z-1", cu)
    sot_ten_co_dinh_cu = tao(TEN_GOC[1], cu)
    dang_chay = tao(f"{TEN_GOC[2]}-4243-20261221T051500Z-1", bay_gio)
    khac_khuon = tao(f"{TEN_GOC[0]}-ban-sao-cua-nguoi-dung", cu)
    tien_to_la = tao("CANARY-WIRING-NC-KHAC-4242-20261221T043600Z-1", cu)
    de_tai_that = tao("hai-long-benh-nhan-C1a-BVQY175", cu)

    da_don = CANARY._don_canary_sot(exports_dir, TEN_GOC, bay_gio=bay_gio)

    assert sorted(da_don) == sorted([sot_moi_khuon.name, sot_ten_co_dinh_cu.name])
    assert not sot_moi_khuon.exists() and not sot_ten_co_dinh_cu.exists()
    for p in (dang_chay, khac_khuon, tien_to_la, de_tai_that):
        assert p.exists(), f"dọn nhầm {p.name}"


def test_don_thu_muc_sot_khi_chua_co_exports(tmp_path):
    assert CANARY._don_canary_sot(tmp_path / "khong-co", TEN_GOC) == []
