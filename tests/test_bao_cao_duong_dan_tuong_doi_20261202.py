"""Báo cáo quality gate ghi đường dẫn TƯƠNG ĐỐI theo gốc repo — không ghi `/Users/<tên>/…` của máy sinh (02/12/2026).

Đo được: `exports/<đề tài>/G0|G1_QUALITY_REPORT.md` (bảng «Artifact | Đường dẫn | SHA-256») và `G0|G1|G3_QUALITY_REPORT
.json` (`artifact_manifest[*].path`, `artifact_manifest_luc_sinh[*].path`) mang đường dẫn tuyệt đối của máy sinh — ở
cây chính là `/Users/<tên>/Library/CloudStorage/OneDrive-Personal/…`, sinh lại trong worktree thành
`/Users/<tên>/.ebm-worktrees/<worktree>/…`. Báo cáo đã commit vì thế đổi theo nơi checkout (không tái lập), trỏ tới
worktree sẽ bị xoá và lộ đường dẫn cục bộ — trái CLAUDE.md §0.9 «không đường dẫn cứng một máy». Bộ sinh nay dùng
`cong_song.duong_dan_bao_cao`.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import cong_song as CS  # noqa: E402

DE_TAI = "btm-dtd2-ngoai-tru-BVQY175"  # đề tài thật track trong git (chỉ CHÉP sang thư mục tạm, không ghi vào)
#: đường dẫn tuyệt đối POSIX thường gặp + ổ đĩa Windows (C:\\… hoặc C:/…; không bắt «https://»)
TUYET_DOI = re.compile(r"/Users/|/home/|/private/|/var/folders/|(?<![A-Za-z0-9])[A-Za-z]:(?:\\|/(?!/))")


def _sach(van: str, tmp_path: Path) -> None:
    assert not TUYET_DOI.search(van), TUYET_DOI.search(van)
    assert str(tmp_path) not in van and str(tmp_path.resolve()) not in van


# ───────────────────────── hàm dùng chung ─────────────────────────
def test_trong_goc_repo_la_tuong_doi_dau_gach_xuoi():
    assert CS.duong_dan_bao_cao(CS.GOC_REPO / "exports" / "x" / "G1_A2_x.md") == "exports/x/G1_A2_x.md"


def test_ngoai_goc_repo_cat_tu_exports_cuoi_cung(tmp_path):
    p = tmp_path / "exports" / "cu" / "khac" / "exports" / "s" / "G0_A1_s.md"
    assert CS.duong_dan_bao_cao(p) == "exports/s/G0_A1_s.md"


def test_ngoai_goc_khong_co_exports_chi_ten_tep(tmp_path):
    assert CS.duong_dan_bao_cao(tmp_path / "G0_A1_s.md") == "G0_A1_s.md"


def test_goc_tuy_chon(tmp_path):
    assert CS.duong_dan_bao_cao(tmp_path / "a" / "b.md", goc=tmp_path) == "a/b.md"


def test_da_tuong_doi_giu_nguyen():
    assert CS.duong_dan_bao_cao("exports/s/G3_A4_s.md") == "exports/s/G3_A4_s.md"
    assert CS.duong_dan_bao_cao(Path("exports") / "s" / "G3_A4_s.md") == "exports/s/G3_A4_s.md"



@pytest.mark.parametrize("chuoi,mong", [
    # báo cáo sinh trên Windows, đọc lại trên Mac/Linux: cả chuỗi từng bị coi là MỘT tên tệp tương đối
    ("C:\\Users\\ai\\wt-cu\\exports\\s\\G1_A2_s.md", "exports/s/G1_A2_s.md"),
    ("D:/work/medical/exports/s/G0_A1_s.md", "exports/s/G0_A1_s.md"),
    ("C:\\tam\\G3_A4_s.md", "G3_A4_s.md"),
    # báo cáo sinh trên Mac, đọc lại trên Windows: «/Users/…» thiếu ổ đĩa nên Path(...).is_absolute() là False ở đó
    ("/Users/ai/.ebm-worktrees/wt-cu/exports/s/G1_A2_s.md", "exports/s/G1_A2_s.md"),
    ("/home/runner/tam/G1_A2_s.md", "G1_A2_s.md"),
    # tương đối kiểu Windows ⇒ chỉ đổi dấu
    ("exports\\s\\G3_A4_s.md", "exports/s/G3_A4_s.md"),
])
def test_duong_dan_tuyet_doi_cua_may_khac(chuoi, mong):
    """Chuẩn hoá phải đúng BẤT KỂ máy đang chạy (CI windows 02/12/2026 bắt «/Users/…» lọt qua nguyên văn)."""
    kq = CS.duong_dan_bao_cao(chuoi)
    assert kq == mong
    assert "\\" not in kq and ":" not in kq and not kq.startswith("/")


def test_gia_lap_windows_duong_dan_posix_cua_mac(monkeypatch):
    """Giả lập đúng lỗi CI windows 02/12/2026 trên MỌI máy: dưới Windows `Path("/Users/…").is_absolute()` là False."""
    from pathlib import PureWindowsPath  # noqa: PLC0415

    monkeypatch.setattr(CS, "Path", PureWindowsPath)
    assert CS.duong_dan_bao_cao("/Users/ai/.ebm-worktrees/wt-cu/exports/s/G1_A2_s.md") == "exports/s/G1_A2_s.md"
    assert CS.duong_dan_bao_cao("/home/runner/tam/G1_A2_s.md") == "G1_A2_s.md"

# ───────────────────────── bộ sinh báo cáo thật ─────────────────────────
@pytest.fixture()
def de_tai(tmp_path: Path) -> Path:
    goc = ROOT / "exports" / DE_TAI
    assert goc.is_dir(), "đề tài mẫu phải track trong git — thiếu là lỗi, không bỏ qua"
    d = tmp_path / "exports" / DE_TAI
    shutil.copytree(goc, d)
    return d


@pytest.mark.parametrize("cong,ten", [("g0_quality_gate", "G0"), ("g1_quality_gate", "G1"), ("g3_quality_gate", "G3")])
def test_bao_cao_cong_khong_mang_duong_dan_tuyet_doi(de_tai, tmp_path, cong, ten):
    M = __import__(cong)
    r = M.evaluate_study(DE_TAI, de_tai, write=True)
    man = r.get("artifact_manifest") or {}
    assert man, f"{ten}: đề tài mẫu phải có artifact để thử bảng đường dẫn"
    for k, v in man.items():
        assert v["path"] == f"exports/{DE_TAI}/{Path(v['path']).name}", (k, v["path"])
    for duoi in ("json", "md"):
        _sach((de_tai / f"{ten}_QUALITY_REPORT.{duoi}").read_text(encoding="utf-8"), tmp_path)


def test_g1_moc_luc_sinh_cu_tuyet_doi_duoc_chuan_hoa(de_tai, tmp_path):
    """Báo cáo G1 kiểu cũ mang `artifact_manifest_luc_sinh` tuyệt đối (worktree đã xoá) — chấm lại giữ băm, đường dẫn
    về tương đối."""
    import g1_quality_gate as G1  # noqa: PLC0415

    p = de_tai / "G1_QUALITY_REPORT.json"
    cu = json.loads(p.read_text(encoding="utf-8"))
    ten = f"G1_A2_PROTOCOL_DESIGN_{DE_TAI}.md"
    cu["artifact_manifest_luc_sinh"] = {"A2": {"path": f"/Users/ai/.ebm-worktrees/wt-cu/exports/{DE_TAI}/{ten}",
                                               "sha256": "ab" * 32}}
    p.write_text(json.dumps(cu, ensure_ascii=False), encoding="utf-8", newline="\n")
    G1.evaluate_study(DE_TAI, de_tai, write=True)
    moi = json.loads(p.read_text(encoding="utf-8"))
    assert moi["artifact_manifest_luc_sinh"]["A2"] == {"path": f"exports/{DE_TAI}/{ten}", "sha256": "ab" * 32}
    _sach(p.read_text(encoding="utf-8"), tmp_path)


def test_g7_bang_duong_dan_tuong_doi(tmp_path):
    import g7_quality_gate as G7  # noqa: PLC0415

    d = tmp_path / "exports" / "ZZG7-DD"
    d.mkdir(parents=True)
    a8 = d / "G7_A8_MANUSCRIPT_ZZG7-DD.md"
    a8.write_text("# Bản thảo\n", encoding="utf-8", newline="\n")
    r = G7.evaluate_g7_quality(manuscript_text="# Bản thảo\n", checkpoints={}, meta={}, artifact_paths={"A8": a8})
    assert r["artifact_manifest"]["A8"]["path"] == "exports/ZZG7-DD/G7_A8_MANUSCRIPT_ZZG7-DD.md"
    G7.write_quality_report("ZZG7-DD", d, r)
    for duoi in ("json", "md"):
        _sach((d / f"G7_QUALITY_REPORT.{duoi}").read_text(encoding="utf-8"), tmp_path)
