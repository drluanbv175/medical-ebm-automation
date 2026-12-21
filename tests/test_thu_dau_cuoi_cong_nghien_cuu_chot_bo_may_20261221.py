"""Canary dây nối bắt ĐÚNG lý do khi chốt toàn vẹn bộ máy hoạt động THẬT (không cách ly).

Bối cảnh 21/12/2026: từ #725, `approve_gate.main()` gọi `_chot_bo_may` (→ `toan_ven_bo_may.kiem_truoc_ghi`) TRƯỚC mọi
chốt khác. Chốt đo trạng thái máy (sync_safety ở repo gốc, mã = HEAD = origin ở vùng khoá) nên trên worktree, CI hay
cây đang sửa nó CHẶN đúng luật. Canary dây nối (`tools/thu_dau_cuoi_cong_nghien_cuu.py::run_wiring_canary`) không đặt
tiền đề cho chốt này ⇒ chạy ngoài pytest (CLI, `kiem_chi_tiet_he_nghien_cuu.py` mục S7) thì:
  • G8/G4/G2 «BẮT ĐƯỢC» nhưng SAI lý do — từ chối ở chốt bộ máy, bộ chấm cổng bị patch không hề được gọi (lớp BH72);
  • THU-TU/BA-TRUC báo «DÂY NỐI ĐỨT».
Dưới pytest conftest cách ly chốt (`EBM_CHOT_BO_MAY_CACH_LY=1`) nên mọi test cũ xanh, không lộ lỗi. Tệp này mang marker
`chot_bo_may_that` ⇒ conftest KHÔNG cách ly: chốt chạy thật như ngoài pytest.

Các ca:
1. Máy lệch (chốt thật chặn): chứng minh trước rằng `kiem_truoc_ghi` thật từ chối ghi vào đề tài trong repo, rồi canary
   vẫn 6/6 bắt được — mỗi dây nối gọi đúng hàm của nó và không chốt nào đứng sau bị chạm tới.
2. Máy đo như hiện trạng (không giả lập gì): canary vẫn 6/6 — kết quả không phụ thuộc trạng thái máy.
3. Cắt dây chốt bộ máy (approve_gate không gọi `_chot_bo_may`): dây BO-MAY báo ĐỨT, hàm không được gọi.
4. Bỏ qua kết quả từng chốt chung (gọi hàm đo nhưng vẫn cho ký): dây của chốt đó báo ĐỨT kèm chốt sau bị chạm tới —
   «được gọi» thôi chưa đủ.
5. Từ chối ở chốt KHÁC đứng trước (chốt cửa vào chặn): dây nào chưa tới được hàm của mình thì không được tính «bắt
   được»; dây đứng trước chốt cửa vào vẫn bắt được.
6. Bất biến bộ dây: 6 dây, mã và tên đề tài không trùng, mọi dây `bat_buoc_goi=True`.

Đột biến đã kiểm (sổ `config/dot_bien/canary-wiring-chot-bo-may-20261221.json`): bỏ tiền đề bộ máy ⇒ ca 1 đỏ; dây
BO-MAY giả lập «cho ghi» ⇒ ca 1 đỏ; bỏ điều kiện «được gọi» / để một dây bat_buoc_goi=False ⇒ ca 5 đỏ; bỏ điều kiện
«không chốt sau» / không theo dõi bộ chấm cổng ⇒ ca 4 đỏ; approve_gate bỏ gọi hay bỏ qua kết quả `_chot_bo_may` ⇒ ca 1
đỏ.
"""
from __future__ import annotations

import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import approve_gate as AG  # noqa: E402
import thu_dau_cuoi_cong_nghien_cuu as CANARY  # noqa: E402
import toan_ven_bo_may as TVBM  # noqa: E402

pytestmark = pytest.mark.chot_bo_may_that

MA_DAY = [
    "WIRING-G8-BLOCK-NOT-ENFORCED",
    "WIRING-G4-BLOCK-NOT-ENFORCED",
    "WIRING-G2-BLOCK-NOT-ENFORCED",
    "WIRING-ORDER-LOCK-NOT-ENFORCED",
    "WIRING-THREE-AXIS-NOT-ENFORCED",
    "WIRING-BO-MAY-NOT-ENFORCED",
]


def _chay() -> dict:
    with redirect_stdout(io.StringIO()):
        return CANARY.run_wiring_canary()


def _theo_ma(kq: dict) -> dict:
    return {r["code"]: r for r in kq["wiring_results"]}


def _bat_dung_ly_do(r: dict) -> bool:
    return (r["caught"] is True and r["patch_called"] is True and r["ledger_has_record"] is False
            and r["chot_sau_da_goi"] == [])


def _may_lech(monkeypatch) -> None:
    """Chốt bộ máy THẬT, đo ra «lệch»: thay phép đo trạng thái máy (`danh_gia`), giữ nguyên `kiem_truoc_ghi` và đường
    gọi trong approve_gate — đúng tình huống worktree/CI/cây đang sửa ngoài pytest."""
    monkeypatch.setattr(TVBM, "danh_gia", lambda goc: {
        "cho_ghi": False, "ly_do": ["(b) giả lập: mã đang chạy lệch origin ở vùng khoá"], "canh_bao": [],
        "do": {"commit": None, "theo_doi": None, "sync_safety": "do", "git": "do"}})


def test_chot_that_khong_cach_ly_va_chan_de_tai_trong_repo(monkeypatch):
    _may_lech(monkeypatch)
    assert TVBM.cach_ly_kiem_thu() is False, "marker chot_bo_may_that phải tắt cách ly của conftest"
    kq = TVBM.kiem_truoc_ghi(REPO_ROOT / "exports" / "CANARY-WIRING-NC-BO-MAY-thu", "ký G4")
    assert kq["ap_dung"] is True and kq["cho_ghi"] is False


def test_may_lech_canary_van_bat_du_6_dung_ly_do(monkeypatch):
    _may_lech(monkeypatch)
    kq = _chay()
    theo_ma = _theo_ma(kq)
    assert list(theo_ma) == MA_DAY
    sai = {ma: r for ma, r in theo_ma.items() if not _bat_dung_ly_do(r)}
    assert not sai, f"dây nối bắt sai lý do hoặc đứt khi chốt bộ máy chặn thật: {sai}"
    assert kq["wiring_exit_code"] == 0


def test_may_do_nhu_hien_trang_canary_van_6_tren_6():
    kq = _chay()
    theo_ma = _theo_ma(kq)
    assert list(theo_ma) == MA_DAY
    assert all(_bat_dung_ly_do(r) for r in theo_ma.values()), theo_ma
    assert kq["wiring_exit_code"] == 0


def test_cat_day_chot_bo_may_bao_dut(monkeypatch):
    _may_lech(monkeypatch)
    monkeypatch.setattr(AG, "_chot_bo_may", lambda args, study_dir: 0)
    r = _theo_ma(_chay())["WIRING-BO-MAY-NOT-ENFORCED"]
    assert r["patch_called"] is False and r["caught"] is False


def _goi_roi_bo_qua_bo_may(args, study_dir):
    TVBM.kiem_truoc_ghi(study_dir, f"ký {args.gate}")
    return 0


def _goi_roi_bo_qua_thu_tu(args, study_dir):
    AG.BDM.khau_truoc_chua_khoa(args.study, args.gate, study_dir)
    return 0


def _goi_roi_bo_qua_ba_truc(args, study_dir):
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    NTC.kiem_ba_truc(args.study, args.gate, study_dir, ghi_vet=True)
    return 0


@pytest.mark.parametrize(("ham", "thay", "ma", "chot_sau_dau"), [
    ("_chot_bo_may", _goi_roi_bo_qua_bo_may, "WIRING-BO-MAY-NOT-ENFORCED", CANARY._DICH_CHOT_THU_TU),
    ("_chot_thu_tu_khau", _goi_roi_bo_qua_thu_tu, "WIRING-ORDER-LOCK-NOT-ENFORCED", CANARY._DICH_CHOT_BA_TRUC),
    ("_chot_ba_truc", _goi_roi_bo_qua_ba_truc, "WIRING-THREE-AXIS-NOT-ENFORCED", CANARY._CHAM_G4),
])
def test_bo_qua_ket_qua_chot_bao_dut_du_ham_duoc_goi(monkeypatch, ham, thay, ma, chot_sau_dau):
    _may_lech(monkeypatch)
    monkeypatch.setattr(AG, ham, thay)
    r = _theo_ma(_chay())[ma]
    assert r["patch_called"] is True, "phép thử phải gọi hàm đo của chốt"
    assert r["chot_sau_da_goi"] and r["chot_sau_da_goi"][0] == chot_sau_dau, r
    assert r["caught"] is False, "chốt được gọi nhưng kết quả bị bỏ qua mà canary vẫn báo «bắt được»"


def test_tu_choi_o_chot_khac_dung_truoc_khong_tinh_bat_duoc(monkeypatch):
    """Chốt cửa vào (giữa thứ tự khâu và ba trục) chặn: approve_gate vẫn từ chối, không ghi ledger — nhưng dây nào chưa
    tới được hàm của nó là SAI lý do."""
    _may_lech(monkeypatch)
    monkeypatch.setattr(AG, "_chot_cua_vao", lambda args, study_dir: 1)
    theo_ma = _theo_ma(_chay())
    for ma in ("WIRING-G8-BLOCK-NOT-ENFORCED", "WIRING-G4-BLOCK-NOT-ENFORCED", "WIRING-G2-BLOCK-NOT-ENFORCED",
               "WIRING-THREE-AXIS-NOT-ENFORCED"):
        r = theo_ma[ma]
        assert r["returncode"] != 0 and r["ledger_has_record"] is False
        assert r["patch_called"] is False and r["caught"] is False, (ma, r)
    for ma in ("WIRING-ORDER-LOCK-NOT-ENFORCED", "WIRING-BO-MAY-NOT-ENFORCED"):
        assert _bat_dung_ly_do(theo_ma[ma]), (ma, theo_ma[ma])


def test_bat_bien_bo_day():
    checks = CANARY.build_wiring_checks()
    assert [c.code for c in checks] == MA_DAY
    assert len({c.study for c in checks}) == len(checks)
    assert all(c.bat_buoc_goi is True for c in checks)
    assert all(c.cham_cong.startswith("approve_gate.") and c.cham_cong.endswith(".evaluate_study") for c in checks)
    # Dây nối của chốt chung: đích nằm trong chuỗi chốt; dây nối bộ chấm: đích chính là bộ chấm.
    for c in checks:
        assert c.patch_target in CANARY._CHUOI_CHOT or c.patch_target == c.cham_cong, c.code
    assert CANARY._CHUOI_CHOT[0] == CANARY._DICH_CHOT_BO_MAY == "toan_ven_bo_may.kiem_truoc_ghi"
