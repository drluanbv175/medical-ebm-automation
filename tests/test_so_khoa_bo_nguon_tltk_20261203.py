# -*- coding: utf-8 -*-
"""Chốt phòng tái diễn của CAPA-20261203-01 (đề tài C1a): bỏ nguồn khỏi TLTK đề cương nộp trong khi khâu đang KHOÁ còn
dẫn nguồn đó phải bị báo TRƯỚC khi vào cây chính.

Sự cố thật 03/12/2026: PR y khoa #490 thay 11 TLTK không lấy được toàn văn của đề cương nộp C1a (khâu SAU) trong khi
G1 (A2 dẫn Thach 2023, PMID 34445940) và G3 (`gate_params.G3.icc_source` dẫn Campbell 2005, PMID 16279131) đang KHOÁ.
`so_khoa.py du-bao` chỉ soi tệp GN_* / gate_params.GN bị CHẠM nên báo 🟢 — thay đổi không chạm tệp nào của G1/G3 —
khâu nguồn bị bỏ lại với trích dẫn ngoài danh mục, phải mở CAPA lần nữa để sửa ngược (trái NGUYÊN TẮC TỔNG: sửa tại
nguồn khâu trước rồi mới sinh lại khâu sau).
Hợp đồng khoá ở đây:
  (a) `dinh_danh_tltk` chỉ lấy định danh của MỤC TLTK (không lấy thân), văn bản không có mục TLTK ⇒ rỗng;
  (b) `van_ban_luan_cu` = gate_params.GN + tệp VAN_BAN_CONG_TRICH của khâu + G0 `tong_hop`; KHÔNG gồm bảng sàng lọc
      G0 (vết tìm kiếm) — bỏ một bài chỉ còn ở vết sàng lọc không bị báo giả;
  (c) `du_bao_repo --staged`: bỏ định danh khỏi TLTK mà khâu KHOÁ (không CAPA) còn dẫn ⇒ 🔴 nêu khâu + mã, kể cả khi
      thay đổi CHỈ chạm đề cương nộp; khâu mở bởi CAPA ⇒ 🟡; thêm nguồn / bỏ nguồn không ai dẫn ⇒ không báo;
  (d) `--so-voi` cả nhánh cùng luật; sổ sai cấu trúc ⇒ 🔴 fail-closed; mã thoát CLI 1 khi 🔴.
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

ST = "de-tai-bo-nguon"
P_A2, P_ICC, P_TONG_HOP, P_SANG_LOC, P_TU_DO = "11111111", "22222222", "33333333", "44444444", "55555555"


def _dc(*pmid: str) -> str:
    """Đề cương nộp tối thiểu: thân + mục TLTK đánh số, mỗi mục một PMID."""
    tl = "\n".join(f"{i}. Tác giả {i}. Bài {i}. Tạp chí. 2020. PMID: {p}." for i, p in enumerate(pmid, 1))
    return f"# ĐỀ CƯƠNG\nThân đề cương dẫn [1].\n# TÀI LIỆU THAM KHẢO\n{tl}\n"


TLTK_DU = (P_A2, P_ICC, P_TONG_HOP, P_SANG_LOC, P_TU_DO)
META = {"gate_params": {"G1": {"study_period": "2026"},
                        "G3": {"icc_source": f"ICC lập kế hoạch (PMID {P_ICC})", "confirmed_n": 1000}}}


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def _ghi(p: Path, noi_dung: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")


def _cay_chinh(tmp_path: Path, mo: dict | None = None, cong_khoa=("G0", "G1", "G3")) -> tuple[Path, Path]:
    """Cây chính (repo git) có đề tài khoá `cong_khoa` + một worktree. `mo` = {cổng: mã CAPA}. Trả (cây, worktree)."""
    cay = tmp_path / "cay"
    out = cay / "exports" / ST
    _ghi(out / f"G1_A2_PROTOCOL_DESIGN_{ST}.md", f"# A2\nCăn cứ thiết kế (PMID {P_A2}).\n")
    _ghi(out / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", json.dumps({
        "tong_hop": f"Thời gian chờ dài đi kèm hài lòng thấp (PMID {P_TONG_HOP}).",
        "sang_loc": [{"pmid": P_SANG_LOC, "lien_quan": "gian_tiep"}]}, ensure_ascii=False))
    _ghi(out / "study_meta.json", json.dumps(META, ensure_ascii=False, indent=2) + "\n")
    _ghi(out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md", _dc(*TLTK_DU))
    _ghi(cay / ".gitignore", "qms/\n")
    _git(tmp_path, "init", "-q", "-b", "chinh", str(cay))
    _git(cay, "config", "user.email", "t@example.invalid")
    _git(cay, "config", "user.name", "t")
    _git(cay, "add", "-A")
    _git(cay, "commit", "-q", "-m", "nền")
    cong = {g: {"bam": SK.noi_dung_khoa(out, g)[0], "tep": [], "khoa_luc": "2026-12-02T00:00:00Z",
                "mo_boi_capa": (mo or {}).get(g)} for g in cong_khoa}
    _ghi(out / "qms" / SK.TEN_TEP, json.dumps({"schema": SK.SCHEMA, "study": ST, "cong": cong}))
    wt = tmp_path / "wt"
    _git(cay, "worktree", "add", "-q", "-b", "nhanh", str(wt))
    _git(cay, "config", "ebm.cayChinh", str(cay))
    return cay, wt


def _doi_de_cuong(wt: Path, *pmid: str, commit: bool = False) -> None:
    p = wt / "exports" / ST / f"DE_CUONG_NOP_HOI_DONG_{ST}.md"
    _ghi(p, _dc(*pmid))
    _git(wt, "add", str(p))
    if commit:
        _git(wt, "commit", "-q", "-m", "đổi TLTK")


def _chay(*args: str) -> int:
    return SK.main(["du-bao", *args])


# ───────────────────────────────────────────────────────────────────────── (a) (b) luật thuần
def test_dinh_danh_tltk_chi_lay_muc_tltk():
    assert SK.dinh_danh_tltk(_dc(P_A2, P_ICC)) == {f"pmid:{P_A2}", f"pmid:{P_ICC}"}
    # thân dẫn trực tiếp một PMID KHÔNG có trong mục TLTK ⇒ không tính là TLTK (bỏ khỏi thân ≠ bỏ khỏi TLTK)
    than_co_pmid = _dc(P_A2).replace("Thân đề cương dẫn [1].", f"Thân dẫn [1] và PMID {P_TU_DO} trong câu.")
    assert SK.dinh_danh_tltk(than_co_pmid) == {f"pmid:{P_A2}"}
    assert SK.dinh_danh_tltk(f"# ĐỀ CƯƠNG\nThân dẫn PMID {P_A2} nhưng không có mục tài liệu tham khảo.\n") == set()
    assert SK.dinh_danh_tltk(None) == set() and SK.dinh_danh_tltk("") == set()


def test_van_ban_luan_cu_gom_gate_params_tep_cong_va_tong_hop_khong_gom_sang_loc(tmp_path):
    cay, _ = _cay_chinh(tmp_path)
    out = cay / "exports" / ST
    assert P_A2 in SK.van_ban_luan_cu(out, ST, "G1")
    assert P_ICC in SK.van_ban_luan_cu(out, ST, "G3")
    g0 = SK.van_ban_luan_cu(out, ST, "G0")
    assert P_TONG_HOP in g0 and P_SANG_LOC not in g0


# ───────────────────────────────────────────────────────────────────────── (c) --staged
def test_bo_nguon_khau_khoa_con_dan_chi_doi_de_cuong_thi_chan(tmp_path):
    """Đúng ca PR #490: thay đổi CHỈ chạm đề cương nộp, bỏ nguồn G1 (A2) và G3 (icc_source) còn dẫn."""
    _, wt = _cay_chinh(tmp_path)
    _doi_de_cuong(wt, P_TONG_HOP, P_SANG_LOC, P_TU_DO)
    kq = SK.du_bao_repo(wt)
    do = " | ".join(kq["do"])
    assert len(kq["do"]) == 2, kq
    assert "G1:" in do and P_A2 in do and "G3:" in do and P_ICC in do, do
    assert "NGUỒN G1" in do and "so_khoa.py mo" in do
    assert _chay("--staged", "--repo", str(wt)) == 1


def test_bo_nguon_g0_tong_hop_thi_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _doi_de_cuong(wt, P_A2, P_ICC, P_SANG_LOC, P_TU_DO)
    do = SK.du_bao_repo(wt)["do"]
    assert len(do) == 1 and "G0:" in do[0] and P_TONG_HOP in do[0], do


def test_bo_bai_chi_con_o_vet_sang_loc_khong_bao_gia(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _doi_de_cuong(wt, P_A2, P_ICC, P_TONG_HOP, P_TU_DO)
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [] and kq["vang"] == [], kq
    assert _chay("--staged", "--repo", str(wt)) == 0


def test_bo_nguon_khong_khau_nao_dan_va_them_nguon_khong_bao(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _doi_de_cuong(wt, P_A2, P_ICC, P_TONG_HOP, P_SANG_LOC, "66666666")  # bỏ P_TU_DO, thêm một nguồn
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [] and kq["vang"] == [], kq


def test_khau_mo_boi_capa_thi_vang_khong_do(tmp_path):
    _, wt = _cay_chinh(tmp_path, mo={"G1": "CAPA-20261203-01", "G3": "CAPA-20261203-01"})
    _doi_de_cuong(wt, P_TONG_HOP, P_SANG_LOC, P_TU_DO)
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [], kq
    vang = " | ".join(kq["vang"])
    assert "G1: đang MỞ bởi CAPA-20261203-01" in vang and P_A2 in vang and P_ICC in vang, vang
    assert _chay("--staged", "--repo", str(wt)) == 0


def test_khau_chua_khoa_khong_bao(tmp_path):
    _, wt = _cay_chinh(tmp_path, cong_khoa=("G0",))
    _doi_de_cuong(wt, P_TONG_HOP, P_SANG_LOC, P_TU_DO)
    assert SK.du_bao_repo(wt)["do"] == []


# ───────────────────────────────────────────────────────────────────────── (d) --so-voi, fail-closed
def test_so_voi_ca_nhanh_cung_luat(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    assert _chay("--so-voi", "chinh", "--repo", str(wt)) == 0
    _doi_de_cuong(wt, P_ICC, P_TONG_HOP, P_SANG_LOC, P_TU_DO, commit=True)
    do = SK.du_bao_repo(wt, "chinh")["do"]
    assert len(do) == 1 and "G1:" in do[0] and P_A2 in do[0], do
    assert _chay("--so-voi", "chinh", "--repo", str(wt)) == 1


def test_so_sai_cau_truc_fail_closed(tmp_path):
    cay, wt = _cay_chinh(tmp_path)
    _ghi(cay / "exports" / ST / "qms" / SK.TEN_TEP, json.dumps({"schema": SK.SCHEMA, "study": ST}))
    _doi_de_cuong(wt, P_TONG_HOP, P_SANG_LOC, P_TU_DO)
    do = SK.du_bao_repo(wt)["do"]
    assert do and "fail-closed" in do[0], do
    kb = SK.du_bao_nguon_bo({"cong": {"G1": "hỏng"}}, cay / "exports" / ST, ST, {f"pmid:{P_A2}"})
    assert kb["do"] and "fail-closed" in kb["do"][0]
