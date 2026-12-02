# -*- coding: utf-8 -*-
"""Chốt phòng tái diễn của CAPA-20261202-01 (đề tài BTM): thay đổi PHÁ khoá cổng phải bị báo TRƯỚC khi vào cây chính.

Sự cố thật đo 02/12/2026: commit 1de2e4ca (PR #471) sửa chữ trong gate_params G0/G1 và tệp G3_BO_BIEN_SO của đề tài
BTM — ba cổng đang KHOÁ trong sổ khoá. Sổ khoá nằm ở CÂY CHÍNH (`qms/` bị gitignore), phiên sửa trên worktree không
thấy nó, và chốt chặn ghi chỉ gắn ở run_gN_auto ⇒ không chốt nào báo; chỉ phát hiện khi mô phỏng gộp.
Hợp đồng khoá ở đây:
  (a) `cong_cua_tep` cùng luật với `tep_noi_dung` (bỏ QUALITY_REPORT, checkpoint, .bak, .docx; G10_ ≠ G1_);
  (b) `cong_bi_cham`: tệp GN_* đổi hoặc gate_params.GN khác ⇒ chạm; khoá ngoài gate_params không chạm;
  (c) `du_bao`: chạm + khoá không CAPA + dấu khác ⇒ 🔴; mở bởi CAPA ⇒ 🟡; dấu trùng khoá (commit merge mang về đúng
      nội dung cây chính) ⇒ không báo; sổ sai cấu trúc ⇒ 🔴 fail-closed;
  (d) `du-bao --staged` / `--so-voi` chạy trên repo git thật (worktree + cây chính tạm), mã 1 khi sẽ phá, 0 khi không,
      2 khi không đo được;
  (e) pre-commit gọi `so_khoa.py du-bao --staged` ở DÒNG THI HÀNH và chặn khi mã 1.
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

ST = "de-tai-du-bao"
META = {"gate_params": {"G0": {"finer_ethical": "Hội đồng Đạo đức"}, "G1": {"study_period": "2026"}},
        "ho_so_don_vi": {"x": 1}}


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def _ghi(p: Path, noi_dung: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")


def _ghi_meta(out: Path, meta: dict) -> None:
    _ghi(out / "study_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


def _cay_chinh(tmp_path: Path, mo_g1: str | None = None) -> tuple[Path, Path]:
    """Cây chính (repo git) có đề tài khoá G0, G1 + một worktree. Trả (cây chính, worktree)."""
    cay = tmp_path / "cay"
    out = cay / "exports" / ST
    _ghi(out / "G0_A1.md", "A1\n")
    _ghi(out / "G1_A2.md", "A2 bản khoá\n")
    _ghi(out / "G10_GOI.md", "gói\n")
    _ghi_meta(out, META)
    _ghi(cay / ".gitignore", "qms/\n")
    _git(tmp_path, "init", "-q", "-b", "chinh", str(cay))
    _git(cay, "config", "user.email", "t@example.invalid")
    _git(cay, "config", "user.name", "t")
    _git(cay, "add", "-A")
    _git(cay, "commit", "-q", "-m", "nền")
    cong = {g: {"bam": SK.noi_dung_khoa(out, g)[0], "tep": [], "khoa_luc": "2026-12-02T00:00:00Z",
                "mo_boi_capa": None} for g in ("G0", "G1")}
    cong["G1"]["mo_boi_capa"] = mo_g1
    _ghi(out / "qms" / SK.TEN_TEP, json.dumps({"schema": SK.SCHEMA, "study": ST, "cong": cong}))
    wt = tmp_path / "wt"
    _git(cay, "worktree", "add", "-q", "-b", "nhanh", str(wt))
    _git(cay, "config", "ebm.cayChinh", str(cay))  # cấu hình repo dùng chung cho mọi worktree
    return cay, wt


def _chay(*args: str) -> int:
    return SK.main(["du-bao", *args])


# ───────────────────────────────────────────────────────────────────────── (a) (b) luật thuần
def test_cong_cua_tep_cung_luat_noi_dung_khoa():
    assert SK.cong_cua_tep("G1_A2_PROTOCOL.md") == "G1"
    assert SK.cong_cua_tep("G10_GOI.md") == "G10"
    assert SK.cong_cua_tep("G0_pubmed_raw.json") == "G0"
    for ten in ("G1_QUALITY_REPORT.md", "G1_checkpoint.json", "G1_A2.docx", "G1_A2.bak-20261202.md",
                "G3_BO_BIEN_SO.xlsx", "study_meta.json", "DE_CUONG.md", "G1A2.md"):
        assert SK.cong_cua_tep(ten) is None, ten


def test_cong_bi_cham_theo_tep_va_gate_params():
    assert SK.cong_bi_cham(["G1_A2.md", "G10_GOI.md"], None, None) == {"G1", "G10"}
    sau = json.loads(json.dumps(META))
    sau["gate_params"]["G0"]["finer_ethical"] = "Hội đồng Y đức"
    assert SK.cong_bi_cham(["study_meta.json"], META, sau) == {"G0"}
    khac = json.loads(json.dumps(META))
    khac["ho_so_don_vi"]["x"] = 2
    assert SK.cong_bi_cham(["study_meta.json"], META, khac) == set(), "khoá ngoài gate_params không chạm cổng"


# ───────────────────────────────────────────────────────────────────────── (c) quyết định
def test_du_bao_so_sai_cau_truc_fail_closed(tmp_path):
    assert SK.du_bao({"schema": SK.SCHEMA}, tmp_path, {"G1"})["do"]
    assert SK.du_bao({"cong": {"G1": "hỏng"}}, tmp_path, {"G1"})["do"]


def test_du_bao_cong_chua_khoa_khong_bao(tmp_path):
    assert SK.du_bao({"cong": {}}, tmp_path, {"G1"}) == {"do": [], "vang": []}


# ───────────────────────────────────────────────────────────────────────── (d) chạy trên git thật
def test_staged_sua_tep_cong_khoa_thi_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 sửa\n")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert len(kq["do"]) == 1 and "G1" in kq["do"][0] and "PHÁ KHOÁ" in kq["do"][0], kq
    assert _chay("--staged", "--repo", str(wt)) == 1


def test_staged_sua_gate_params_cong_khoa_thi_chan_khoa_ngoai_thi_khong(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    out = wt / "exports" / ST
    meta = json.loads(json.dumps(META))
    meta["ho_so_don_vi"]["x"] = 2
    _ghi_meta(out, meta)
    _git(wt, "add", "-A")
    assert SK.du_bao_repo(wt)["do"] == [] and _chay("--staged", "--repo", str(wt)) == 0
    meta["gate_params"]["G0"]["finer_ethical"] = "Hội đồng Y đức"  # đúng ca 1de2e4ca
    _ghi_meta(out, meta)
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert [x.split(" · ")[1][:3] for x in kq["do"]] == ["G0:"], kq
    assert _chay("--staged", "--repo", str(wt)) == 1


def test_staged_cong_mo_boi_capa_thi_cho_qua(tmp_path):
    _, wt = _cay_chinh(tmp_path, mo_g1="CAPA-20261202-01")
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 sửa có kiểm soát\n")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [] and len(kq["vang"]) == 1 and "CAPA-20261202-01" in kq["vang"][0]
    assert _chay("--staged", "--repo", str(wt)) == 0


def test_staged_tep_khong_thuoc_noi_dung_khoa_khong_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    out = wt / "exports" / ST
    for ten in ("G1_QUALITY_REPORT.md", "G1_checkpoint.json", "G1_A2.docx", "DE_CUONG.md"):
        _ghi(out / ten, "x\n")
    _ghi(out / "G10_GOI.md", "gói sửa\n")  # G10 chưa khoá — không bị coi là G1
    _git(wt, "add", "-A")
    assert SK.du_bao_repo(wt)["do"] == []
    assert _chay("--staged", "--repo", str(wt)) == 0


def test_commit_mang_ve_dung_noi_dung_da_khoa_khong_bao_gia(tmp_path):
    """Cây chính sửa G1 có kiểm soát rồi khoá lại dấu mới; nhánh đi sau merge về đúng nội dung đó ⇒ không báo."""
    cay, wt = _cay_chinh(tmp_path)
    out_cc = cay / "exports" / ST
    _ghi(out_cc / "G1_A2.md", "A2 bản khoá lại\n")
    _git(cay, "commit", "-q", "-am", "sửa có kiểm soát")
    so = json.loads((out_cc / "qms" / SK.TEN_TEP).read_text(encoding="utf-8"))
    so["cong"]["G1"]["bam"] = SK.noi_dung_khoa(out_cc, "G1")[0]
    _ghi(out_cc / "qms" / SK.TEN_TEP, json.dumps(so))
    _git(wt, "checkout", "chinh", "--", f"exports/{ST}/G1_A2.md")  # như kết quả merge, đã stage
    assert SK.du_bao_repo(wt)["do"] == []
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 nhánh tự sửa thêm\n")
    _git(wt, "add", "-A")
    assert SK.du_bao_repo(wt)["do"], "nhánh tự sửa nội dung đã khoá phải bị báo"


def test_so_voi_ca_nhanh(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / ST / "ghi-chu.md", "không phải tệp cổng\n")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", "sửa ngoài cổng")
    assert _chay("--so-voi", "chinh", "--repo", str(wt)) == 0
    _ghi(wt / "exports" / ST / "G0_A1.md", "A1 sửa\n")
    _git(wt, "commit", "-q", "-am", "sửa G0")
    kq = SK.du_bao_repo(wt, "chinh")
    assert len(kq["do"]) == 1 and "G0" in kq["do"][0]
    assert _chay("--so-voi", "chinh", "--repo", str(wt)) == 1


def test_so_voi_nhanh_di_sau_cay_chinh_khong_bao_gia(tmp_path):
    """Cây chính đã sửa + khoá lại G1 sau khi nhánh tách; nhánh không đụng G1 ⇒ không báo (so từ merge-base)."""
    cay, wt = _cay_chinh(tmp_path)
    out_cc = cay / "exports" / ST
    _ghi(out_cc / "G1_A2.md", "A2 bản khoá lại\n")
    _git(cay, "commit", "-q", "-am", "sửa có kiểm soát")
    so = json.loads((out_cc / "qms" / SK.TEN_TEP).read_text(encoding="utf-8"))
    so["cong"]["G1"]["bam"] = SK.noi_dung_khoa(out_cc, "G1")[0]
    _ghi(out_cc / "qms" / SK.TEN_TEP, json.dumps(so))
    _ghi(wt / "exports" / ST / "ghi-chu.md", "x\n")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", "sửa ngoài cổng")
    assert SK.du_bao_repo(wt, "chinh")["do"] == []


def test_so_khoa_cay_chinh_hong_thi_chan(tmp_path):
    cay, wt = _cay_chinh(tmp_path)
    _ghi(cay / "exports" / ST / "qms" / SK.TEN_TEP, "{hỏng")
    _ghi(wt / "exports" / ST / "G1_A2.md", "A2 sửa\n")
    _git(wt, "add", "-A")
    assert _chay("--staged", "--repo", str(wt)) == 1


def test_cay_chinh_chua_co_de_tai_thi_khong_chan(tmp_path):
    _, wt = _cay_chinh(tmp_path)
    _ghi(wt / "exports" / "de-tai-moi" / "G1_A2.md", "mới\n")
    _git(wt, "add", "-A")
    kq = SK.du_bao_repo(wt)
    assert kq["do"] == [] and any("chưa có đề tài" in x for x in kq["ghi_chu"])


def test_khong_phai_repo_git_thi_khong_do_duoc(tmp_path):
    assert _chay("--staged", "--repo", str(tmp_path), "--cay-chinh", str(tmp_path)) == 2


# ───────────────────────────────────────────────────────────────────────── (e) pre-commit gọi đúng dòng thi hành
def test_pre_commit_goi_du_bao_va_chan_khi_ma_1():
    dong = [x.strip() for x in (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8").splitlines()]
    thi_hanh = [x for x in dong if x and not x.startswith("#")]
    i = thi_hanh.index("python3 tools/so_khoa.py du-bao --staged")
    sau = thi_hanh[i + 1:i + 8]
    assert sau[0] == "MA_KHOA=$?"
    j = sau.index('if [ "$MA_KHOA" -eq 1 ]; then')
    assert "exit 1" in sau[j + 1:j + 5]
