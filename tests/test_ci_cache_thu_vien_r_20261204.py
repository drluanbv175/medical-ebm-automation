# -*- coding: utf-8 -*-
"""Cache thư viện R cho job giả lập PLS-SEM (`.github/workflows/gia-lap-16.yml`) — 04/12/2026.

Sự cố đo được 04/12/2026: CI #502 đỏ GIẢ. Job `gia-lap (cross_sectional_pls_sem)` bị huỷ ở mốc 40 phút vì pak tải
146,91 MB gói R mất 26m49s, trong khi hai lượt xanh trước đó chỉ mất 36 giây và 1m10s. Mạng phía GitHub chậm, mã không
lỗi. Cách vá: cache thư viện R (R_LIBS_USER) mà không nới thời hạn của job.

Luật được canh (đọc trên DÒNG THI HÀNH của từng bước — bỏ dòng chú thích shell/R, YAML tự bỏ chú thích của nó):
  * job giữ `timeout-minutes: 40`. Bước cài có mốc riêng nhỏ hơn, để mạng chậm làm đỏ đúng bước đó;
  * thứ tự: cài R + định khoá → khôi phục cache → cài gói → KIỂM (cai-goi + pls_sem kiem) → LƯU cache → chạy kịch bản;
  * khôi phục chỉ khớp ĐÚNG khoá (không restore-keys). Lưu chỉ khi chưa khớp và mọi bước trước ĐẠT (không always()).
    Hai bước dùng cùng path và cùng key;
  * khoá đổi theo phiên bản R, danh sách GOI_CAN, kho CRAN, hệ điều hành, kiến trúc và THÁNG. Phần này chạy thật bước
    định khoá bằng bash, với shim thay sudo, Rscript và python;
  * cache khớp ⇒ bỏ pak::pkg_install. pak::sysreqs_fix_installed luôn chạy, vì thư viện hệ thống không nằm trong cache;
  * mọi action ghim bằng SHA 40 ký tự.
Ngoại tuyến, không mạng, không R thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
TEP_WF = ROOT / ".github" / "workflows" / "gia-lap-16.yml"
KHO_PPM = "https://packagemanager.posit.co/cran/__linux__/noble/latest"


def _buoc() -> list[dict]:
    return yaml.safe_load(TEP_WF.read_text(encoding="utf-8"))["jobs"]["kich-ban"]["steps"]


def _job() -> dict:
    return yaml.safe_load(TEP_WF.read_text(encoding="utf-8"))["jobs"]["kich-ban"]


def _dong_thi_hanh(van_ban: str) -> list[str]:
    """Các dòng KHÔNG phải chú thích (shell lẫn R dùng «#»)."""
    return [d for d in van_ban.splitlines() if d.strip() and not d.strip().startswith("#")]


def _chua(van_ban: str, chuoi: str) -> bool:
    return any(chuoi in d for d in _dong_thi_hanh(van_ban))


def _vi_tri(pred) -> int:
    ds = [i for i, b in enumerate(_buoc()) if pred(b)]
    assert len(ds) == 1, f"cần đúng một bước khớp, thấy {len(ds)}"
    return ds[0]


def _i_khoa() -> int:
    return _vi_tri(lambda b: b.get("id") == "r-khoa")


def _i_khoi_phuc() -> int:
    return _vi_tri(lambda b: str(b.get("uses", "")).startswith("actions/cache/restore@"))


def _i_cai() -> int:
    return _vi_tri(lambda b: _chua(b.get("run", ""), "Rscript \"$RUNNER_TEMP/cai_goi_r.R\""))


def _i_kiem() -> int:
    return _vi_tri(lambda b: _chua(b.get("run", ""), "python tools/pls_sem.py kiem"))


def _i_luu() -> int:
    return _vi_tri(lambda b: str(b.get("uses", "")).startswith("actions/cache/save@"))


def _i_kich_ban() -> int:
    return _vi_tri(lambda b: _chua(b.get("run", ""), "tests/test_gia_lap_tron_vong_20261115.py::$NODE"))


def _script_r() -> list[str]:
    """Thân heredoc R của bước cài (YAML đã bỏ thụt lề khối)."""
    dong = _buoc()[_i_cai()]["run"].splitlines()
    dau = next(i for i, d in enumerate(dong) if "<<'R_EOF'" in d)
    cuoi = next(i for i in range(dau + 1, len(dong)) if dong[i] == "R_EOF")
    return dong[dau + 1:cuoi]


def test_job_giu_40_phut_buoc_cai_co_moc_rieng_nho_hon():
    job = _job()
    assert job["timeout-minutes"] == 40, "không nới thời hạn job để che mạng chậm"
    moc = _buoc()[_i_cai()].get("timeout-minutes")
    assert isinstance(moc, int) and 0 < moc < job["timeout-minutes"]


def test_thu_tu_khoa_khoi_phuc_cai_kiem_luu_roi_moi_chay_kich_ban():
    assert _i_khoa() < _i_khoi_phuc() < _i_cai() < _i_kiem() < _i_luu() < _i_kich_ban()
    for i in (_i_khoa(), _i_khoi_phuc(), _i_cai(), _i_kiem()):
        assert _buoc()[i].get("if") == "${{ matrix.r }}", i
    kiem = _buoc()[_i_kiem()]["run"]
    assert _chua(kiem, "python tools/cau_noi_r.py cai-goi --ap-dung") and _chua(kiem, "python tools/pls_sem.py kiem")
    assert _buoc()[_i_kiem()]["env"]["EBM_KHO_CRAN"] == "${{ steps.r-khoa.outputs.kho }}"


def test_khoi_phuc_chi_khop_dung_khoa_va_luu_chi_khi_kiem_dat():
    b = _buoc()
    kp, luu = b[_i_khoi_phuc()], b[_i_luu()]
    assert kp.get("id") == "r-cache"
    assert set(kp["with"]) == {"path", "key"}, "restore-keys giữ gói cũ của khoá gần đúng rồi lưu dưới khoá mới"
    assert luu["with"] == kp["with"] == {"path": "${{ steps.r-khoa.outputs.thu_vien }}",
                                         "key": "${{ steps.r-khoa.outputs.khoa }}"}
    dk = luu.get("if", "")
    assert "matrix.r" in dk and "steps.r-cache.outputs.cache-hit != 'true'" in dk
    for ham in ("always()", "failure()", "cancelled()", "success() ||"):
        assert ham not in dk, f"{ham}: lưu cả khi bước kiểm hỏng ⇒ cache một thư viện thiếu"


def test_cai_bo_qua_pak_khi_khop_va_luon_va_thu_vien_he_thong():
    b = _buoc()[_i_cai()]
    assert b["env"]["R_CACHE_KHOP"] == "${{ steps.r-cache.outputs.cache-hit }}"
    assert b["env"]["GOI_R"] == "${{ steps.r-khoa.outputs.goi }}"
    assert b["env"]["EBM_KHO_CRAN"] == "${{ steps.r-khoa.outputs.kho }}" and b["env"]["PKG_SYSREQS"] == "true"
    r = _script_r()
    th = _dong_thi_hanh("\n".join(r))
    i_if = th.index('if (Sys.getenv("R_CACHE_KHOP") == "true") {')
    i_else = th.index("} else {", i_if)
    i_pak = next(i for i, d in enumerate(th) if "pak::pkg_install(" in d)
    assert i_else < i_pak and "upgrade = FALSE" in th[i_pak], "chỉ cài khi cache KHÔNG khớp; giữ upgrade = FALSE"
    i_dong = next(i for i in range(i_pak + 1, len(th)) if th[i] == "}")
    assert th[i_dong + 1:].count("pak::sysreqs_fix_installed(library = lib)") == 1, \
        "sysreqs_fix_installed phải chạy ở cấp ngoài cùng, SAU khối if/else (cả khi cache khớp)"


def test_moi_action_ghim_sha_40_ky_tu():
    for b in _buoc():
        if "uses" in b:
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", b["uses"]), b["uses"]


def _shim(thu_muc: Path, ten: str, noi_dung: str) -> None:
    p = thu_muc / ten
    p.write_text("#!/usr/bin/env bash\n" + noi_dung, encoding="utf-8", newline="\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _chay_buoc_khoa(tmp_path: Path, *, phien_ban_r: str = "4.5.2", goi: str | None = None,
                    kho: str = KHO_PPM, he_ban: str = "26.04", kien_truc: str = "X64") -> dict:
    """Chạy THẬT script bước r-khoa bằng bash; sudo/Rscript là shim, python là chính trình thông dịch đang chạy test."""
    shim = tmp_path / "shim"
    shim.mkdir(exist_ok=True)
    _shim(shim, "sudo", "exit 0\n")
    _shim(shim, "Rscript", 'case "$*" in *getRversion*) printf "%s" "$PB_R_GIA";; '
                           '*R_LIBS_USER*) printf "%s" "/home/runner/R/x86_64-pc-linux-gnu-library/4.5";; '
                           '*) exit 9;; esac\n')
    _shim(shim, "python", 'if [ -n "$GOI_GIA" ]; then printf "%s\\n" "$GOI_GIA"; else exec "$PY_THAT" "$@"; fi\n')
    os_release = tmp_path / "os-release"
    os_release.write_text(f'ID=ubuntu\nVERSION_ID="{he_ban}"\n', encoding="utf-8", newline="\n")
    script = _buoc()[_i_khoa()]["run"]
    assert script.count(". /etc/os-release") == 1
    (tmp_path / "buoc.sh").write_text(script.replace(". /etc/os-release", f'. "{os_release.as_posix()}"'),
                                      encoding="utf-8", newline="\n")
    ra = tmp_path / "github_output"
    ra.write_text("", encoding="utf-8", newline="\n")
    env = {**os.environ, "PATH": f"{shim}{os.pathsep}{os.environ.get('PATH', '')}", "PB_R_GIA": phien_ban_r,
           "PY_THAT": sys.executable, "GITHUB_OUTPUT": str(ra), "RUNNER_ARCH": kien_truc, "EBM_KHO_CRAN": kho}
    env.pop("GOI_GIA", None)
    if goi is not None:
        env["GOI_GIA"] = goi
    r = subprocess.run(["bash", "-e", str(tmp_path / "buoc.sh")], cwd=ROOT, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0, r.stderr
    return dict(d.split("=", 1) for d in ra.read_text(encoding="utf-8").splitlines() if "=" in d)


@pytest.mark.skipif(os.name == "nt", reason="bước chạy trên runner Ubuntu; cần bash POSIX")
def test_khoa_doi_theo_r_goi_kho_he_kien_truc_va_co_thang(tmp_path):
    import datetime as dt

    sys.path.insert(0, str(ROOT / "tools"))
    import cau_noi_r as C

    goc = _chay_buoc_khoa(tmp_path)
    assert goc["goi"] == ",".join(C.GOI_CAN), "danh sách gói lấy từ cau_noi_r.GOI_CAN (một nguồn)"
    assert goc["thu_vien"] == "/home/runner/R/x86_64-pc-linux-gnu-library/4.5" and goc["kho"] == KHO_PPM
    khoa = goc["khoa"]
    assert khoa.endswith("-" + dt.datetime.now(dt.timezone.utc).strftime("%Y-%m")), khoa
    assert "R4.5.2" in khoa and "ubuntu26.04" in khoa and "X64" in khoa, khoa
    bien_the = {
        "phiên bản R": _chay_buoc_khoa(tmp_path, phien_ban_r="4.6.0"),
        "GOI_CAN": _chay_buoc_khoa(tmp_path, goi=",".join(C.GOI_CAN) + ",goi_moi"),
        "kho CRAN": _chay_buoc_khoa(tmp_path, kho=KHO_PPM.replace("/latest", "/2026-11-30")),
        "hệ điều hành": _chay_buoc_khoa(tmp_path, he_ban="28.04"),
        "kiến trúc": _chay_buoc_khoa(tmp_path, kien_truc="ARM64"),
    }
    for ten, kq in bien_the.items():
        assert kq["khoa"] != khoa, f"đổi {ten} mà khoá cache không đổi ⇒ khôi phục thư viện sai"
    assert _chay_buoc_khoa(tmp_path)["khoa"] == khoa, "khoá phải tất định"
