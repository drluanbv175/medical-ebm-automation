"""PLS-SEM — hai phép lấy mẫu lặp chạy nhiều tiến trình mà số ra không đổi (26/12/2026).

Lỗi thật: kịch bản giả lập PLS-SEM có bốn mô hình, mỗi mô hình lấy mẫu lặp 5.000 lần ở cả seminr lẫn cSEM, mỗi gói một
nhân. Trên máy GitHub nó chạy 38 rồi 39 phút, lượt thứ ba quá 40 phút nên bị cắt: PR đỏ mà bài không sai gì. Nay chạy
tới bốn tiến trình. Điều phải giữ: mỗi mẫu lặp có hạt giống riêng, nên số ra không phụ thuộc số nhân, và máy không mở
được cụm tiến trình thì vẫn ra đúng số đó.

Phép thử cần R tự bỏ qua khi máy không có R, seminr, cSEM. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from tests.test_pls_sem_csem_tai_lap_20261201 import PLS, _cac_loi_goi, _du_lieu, _r_san_sang


def _than() -> str:
    """Mã R trên DÒNG THI HÀNH (bỏ dòng chú thích)."""
    return "\n".join(x for x in PLS.R.kich_ban_pls_sem().splitlines() if not x.lstrip().startswith("#"))


def test_seminr_lay_mau_lap_nhieu_tien_trinh_co_hat_giong():
    goi = _cac_loi_goi(PLS.R.kich_ban_pls_sem(), "seminr::bootstrap_model")
    assert len(goi) == 1 and re.search(r"cores\s*=\s*nhan\b", goi[0]) and re.search(r"seed\s*=\s*SEED\b", goi[0]), goi
    assert re.search(r"b <- tryCatch\(lap_mau\(SO_NHAN\), error = function\(e\) NULL\)", _than())


def test_khong_mo_duoc_cum_thi_chay_tuan_tu():
    assert re.search(r"if \(is\.null\(b\$boot_paths\)\) b <- lap_mau\(1L\)", _than())


def test_csem_lay_mau_lap_nhieu_tien_trinh_khi_may_cho_phep():
    goi = [g for g in _cac_loi_goi(PLS.R.kich_ban_pls_sem(), "goi") if ".resample_method" in g]
    assert len(goi) == 1, goi
    assert re.search(r'\.eval_plan = if \(SO_NHAN > 1L && parallelly::supportsMulticore\(\)\) "multicore" else '
                     r'"sequential"', goi[0]), goi[0]


def test_kiem_dinh_cheo_van_tuan_tu():
    """`predict_pls` chia phần theo set.seed của tiến trình chính ⇒ chạy song song là mất tái lập."""
    goi = _cac_loi_goi(PLS.R.kich_ban_pls_sem(), "seminr::predict_pls")
    assert goi and all(re.search(r"cores\s*=\s*1\b", g) for g in goi), goi


def test_so_nhan_co_tran_va_doc_bien_moi_truong():
    than = _than()
    assert 'Sys.getenv("EBM_R_SO_NHAN", "")' in than and "parallel::detectCores()" in than
    assert "SO_NHAN <- if (is.na(SO_NHAN)) 1L else max(1L, min(4L, SO_NHAN))" in than
    assert "options(mc.cores = SO_NHAN)" in than


def _chay(tmp_path: Path, ten: str, nhan: str, monkeypatch, ma_r: str) -> dict:
    muc = ["gt_1", "gt_2", "gt_3", "hb_1", "hb_2", "hb_3", "nt_1", "nt_2", "nt_3", "tt_1", "tt_2", "tt_3"]
    dl = tmp_path / "dl.csv"
    if not dl.exists():
        _du_lieu(dl, muc, n=60)
    mh = {"cau_truc": [{"ma": m, "muc": [f"{m.lower()}_{i}" for i in (1, 2, 3)], "mode": "B" if m == "HB" else "A"}
                       for m in ("GT", "HB", "NT", "TT")],
          "duong_dan": [["GT", "NT"], ["HB", "NT"], ["GT", "TT"], ["HB", "TT"], ["NT", "TT"]],
          "bootstrap": 60, "seed": 20261226, "alpha": 0.05, "plspredict": {"k": 5, "lap": 1, "dich": ["TT"]}}
    ch, kq, r = tmp_path / f"ch_{ten}.json", tmp_path / f"kq_{ten}.json", tmp_path / f"{ten}.R"
    ch.write_text(json.dumps(PLS.cau_hinh_r(mh, PLS.S.sha256_tep(dl), luot_mc=1)), encoding="utf-8", newline="\n")
    r.write_text(ma_r, encoding="utf-8", newline="\n")
    monkeypatch.setenv("EBM_R_SO_NHAN", nhan)
    ma, _out, err = PLS.R.chay_r(PLS._r_san_sang()[0], [str(r), str(dl), str(kq), str(ch)], thu_muc=tmp_path,
                                 thoi_han=600)
    ra = json.loads(kq.read_text(encoding="utf-8")) if kq.is_file() else {}
    assert ma == 0 and not ra.get("loi") and ra.get("seminr") and ra.get("csem"), (ma, ra.get("loi"), err[-800:])
    return ra


@pytest.mark.skipif(not _r_san_sang(), reason="máy không có R, seminr, cSEM")
def test_mot_nhan_bon_nhan_va_khong_mo_duoc_cum_ra_cung_so(tmp_path, monkeypatch):
    ma_r = PLS.R.kich_ban_pls_sem()
    mot = _chay(tmp_path, "mot", "1", monkeypatch, ma_r)
    assert mot["seminr"]["bootstrap"]["B_dung"] == 60
    assert _chay(tmp_path, "bon", "4", monkeypatch, ma_r) == mot
    # máy không mở được cụm từ hai tiến trình trở lên ⇒ phép lấy mẫu lặp phải tự chạy tuần tự
    hong = ("CUM_GOC <- parallel::makeCluster\n"
            'utils::assignInNamespace("makeCluster", function(spec, ...) if (spec > 1) stop("may khong mo duoc cum") '
            'else CUM_GOC(spec, ...), "parallel")\n' + ma_r)
    assert _chay(tmp_path, "hong", "4", monkeypatch, hong) == mot
