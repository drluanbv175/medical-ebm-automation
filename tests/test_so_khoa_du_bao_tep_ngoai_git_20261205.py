# -*- coding: utf-8 -*-
"""Dự báo phá khoá (`so_khoa.py du-bao`) với tệp nội dung cổng NGOÀI git ở cây chính (05/12/2026).

Sự cố thật đo 05/12/2026: G1 của BTM vừa khoá phiên bản v2 ở cây chính; dấu khoá tính trên 13 tệp, trong đó hai tệp
G1_KINH_TE_Y_TE_… và G1_DE_XUAT_MT4_… (19/11) nằm dưới luật `/exports/` của .gitignore, chưa từng vào git. Mọi worktree
vắng hai tệp đó ⇒ commit merge mang về ĐÚNG nội dung cây chính (5 tệp trùng byte) vẫn bị báo «PHÁ KHOÁ» và pre-commit
chặn. Thay đổi đi qua git không thể đổi tệp ngoài git khi vào cây chính ⇒ dự báo dùng chính bản ở cây chính.
Hợp đồng khoá ở đây:
  (a) mang về đúng nội dung cây chính ⇒ không báo (trước bản vá: 🔴 giả);
  (b) sửa thật tệp đang theo dõi ⇒ vẫn 🔴 (phủ chỉ lấp chỗ VẮNG, không che sửa đổi);
  (c) xoá tệp git ĐANG theo dõi ⇒ vẫn 🔴 (tệp theo dõi không bao giờ được phủ từ cây chính);
  (d) git không liệt kê được tệp theo dõi ⇒ không phủ (fail-closed: báo thừa) + ghi chú;
  (e) chạy ngay trên cây chính ⇒ không phủ gì (out_dir là cây chính).
Fixture tổng hợp, không dữ liệu người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import so_khoa as SK  # noqa: E402

ST = "de-tai-ngoai-git"
META = {"gate_params": {"G1": {"study_period": "2026"}}}


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def _ghi(p: Path, noi_dung: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")


def _cay_chinh(tmp_path: Path) -> tuple[Path, Path]:
    """Cây chính: G1_A2 đã đổi sau khi tách worktree + một tệp G1 bị .gitignore; khoá G1 chụp ở cây chính (gồm cả tệp
    ngoài git). Worktree tách từ commit đầu (G1_A2 cũ, không có tệp ngoài git). Trả (cây chính, worktree)."""
    cay = tmp_path / "cay"
    out = cay / "exports" / ST
    _ghi(out / "G1_A2.md", "A2 cũ\n")
    _ghi(out / "G1_A3.md", "A3\n")
    _ghi(out / "study_meta.json", json.dumps(META, ensure_ascii=False, indent=2) + "\n")
    _ghi(cay / ".gitignore", "qms/\nG1_KINH_TE_*.md\n")
    _git(tmp_path, "init", "-q", "-b", "chinh", str(cay))
    _git(cay, "config", "user.email", "t@example.invalid")
    _git(cay, "config", "user.name", "t")
    _git(cay, "add", "-A")
    _git(cay, "commit", "-q", "-m", "nền")
    wt = tmp_path / "wt"
    _git(cay, "worktree", "add", "-q", "-b", "nhanh", str(wt))
    _git(cay, "config", "ebm.cayChinh", str(cay))
    _ghi(out / "G1_A2.md", "A2 bản khoá\n")
    _git(cay, "commit", "-q", "-am", "G1 sửa có kiểm soát")
    _ghi(out / "G1_KINH_TE_Y_TE.md", "kinh tế y tế — tệp ngoài git\n")  # bị .gitignore, nằm trong dấu khoá G1
    bam, tep = SK.noi_dung_khoa(out, "G1")
    assert "G1_KINH_TE_Y_TE.md" in tep, tep
    cong = {"G1": {"bam": bam, "tep": tep, "khoa_luc": "2026-12-05T03:03:11Z", "mo_boi_capa": None,
                   "phien_ban_hien_hanh": 2}}
    _ghi(out / "qms" / SK.TEN_TEP, json.dumps({"schema": SK.SCHEMA, "study": ST, "cong": cong}))
    return cay, wt


def test_a_mang_ve_dung_noi_dung_cay_chinh_thi_khong_bao(tmp_path):
    cay, wt = _cay_chinh(tmp_path)
    assert SK.tep_ngoai_git(cay, ST) >= {"G1_KINH_TE_Y_TE.md"}
    assert "G1_A2.md" not in SK.tep_ngoai_git(cay, ST)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 bản khoá\n")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [] and kq["vang"] == [], kq
    assert SK.main(["du-bao", "--staged", "--repo", str(wt)]) == 0


def test_a_truoc_ban_va_cung_tinh_huong_la_bao_do_gia(tmp_path):
    """Đối chứng: không phủ tệp ngoài git (hành vi cũ) thì cùng thay đổi bị báo PHÁ KHOÁ — đúng sự cố 05/12."""
    cay, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 bản khoá\n")
    so = json.loads((cay / "exports" / ST / "qms" / SK.TEN_TEP).read_text(encoding="utf-8"))
    assert SK.du_bao(so, wt / "exports" / ST, {"G1"})["do"], "không phủ ⇒ vắng tệp ngoài git ⇒ dấu khác"


def test_b_sua_that_tep_theo_doi_van_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 sửa thẳng khi đang khoá\n")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert len(kq["do"]) == 1 and "PHÁ KHOÁ" in kq["do"][0], kq
    assert SK.main(["du-bao", "--staged", "--repo", str(wt)]) == 1


def test_c_xoa_tep_dang_theo_doi_van_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 bản khoá\n")
    _git(wt, "rm", "-q", f"exports/{ST}/G1_A3.md")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert len(kq["do"]) == 1 and "PHÁ KHOÁ" in kq["do"][0], "tệp git theo dõi bị xoá không được phủ từ cây chính"


def test_d_git_khong_liet_ke_duoc_thi_khong_phu_va_ghi_chu(tmp_path, monkeypatch):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 bản khoá\n")
    _git(wt, "add", "-A")
    goc = SK._git

    def git_hong(repo, *args):
        return None if args[:1] == ("ls-files",) else goc(repo, *args)

    monkeypatch.setattr(SK, "_git", git_hong)
    kq = SK.du_bao_repo(wt)
    assert kq["do"] and "PHÁ KHOÁ" in kq["do"][0], "không liệt kê được ⇒ không phủ ⇒ báo thừa (fail-closed)"
    assert any("không phủ tệp ngoài git" in x for x in kq["ghi_chu"]), kq["ghi_chu"]


def test_e_tren_cay_chinh_khong_phu(tmp_path):
    cay, _ = _cay_chinh(tmp_path)
    out = cay / "exports" / ST
    assert SK.phu_ngoai_git(out, out, "G1", SK.tep_ngoai_git(cay, ST)) == []
    assert SK.phu_ngoai_git(out, None, "G1", {"G1_KINH_TE_Y_TE.md"}) == []
    assert SK.phu_ngoai_git(tmp_path / "wt" / "exports" / ST, out, "G1", None) == []


def test_phu_chi_lay_cho_vang_va_dung_luat_tep_noi_dung(tmp_path):
    cay, wt = _cay_chinh(tmp_path)
    out_cc, out_wt = cay / "exports" / ST, wt / "exports" / ST
    _ghi(out_cc / "G1_KINH_TE_Y_TE.md.bak-20261205", "bản sao lưu — không phải nội dung khoá\n")
    phu = SK.phu_ngoai_git(out_wt, out_cc, "G1", SK.tep_ngoai_git(cay, ST))
    assert [p.name for p in phu] == ["G1_KINH_TE_Y_TE.md"] and phu[0].parent == out_cc
    _ghi(out_wt / "G1_KINH_TE_Y_TE.md", "bản của worktree\n")
    assert SK.phu_ngoai_git(out_wt, out_cc, "G1", SK.tep_ngoai_git(cay, ST)) == [], "có mặt ở out_dir ⇒ không phủ"
