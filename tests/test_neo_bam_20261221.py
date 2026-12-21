# -*- coding: utf-8 -*-
"""F2 (đánh giá khoá cổng 21/12/2026) — neo băm bằng chứng khoá (sổ cái · vết · sổ khoá · bản lưu) vào git, đối chiếu
chỉ-nối-thêm. Mọi thứ dựng trong một repo git tạm; không chạm exports/ thật, không cần khoá ký."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import neo_bam as NB  # noqa: E402

ST = "PYTEST-NEO"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=pytest@example.invalid", "-c", "user.name=pytest",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


def _ghi_json(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _dung(tmp_path: Path):
    repo = tmp_path / "repo"
    out = repo / "exports" / ST
    (out / "qms").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _ghi_json(out / "approval_ledger.json", [{"gate_id": "G4", "decision": "APPROVED", "evidence_hash": "a" * 64},
                                             {"gate_id": "G10", "decision": "APPROVED", "evidence_hash": "b" * 64}])
    (out / "qms" / "VET_KIEM_TOAN.jsonl").write_text(
        "".join(json.dumps({"stt": i, "bam": f"vet{i}"}) + "\n" for i in range(1, 4)), encoding="utf-8", newline="\n")
    _ghi_json(out / "qms" / "SO_KHOA.json", {"cong": {"G0": {"phien_ban": [{"so": 1, "bam": "k1"}, {"so": 2,
                                                                                                    "bam": "k2"}]}}})
    _ghi_json(out / "qms" / "luu_tru" / "G0" / "v1" / "MANIFEST.json", {"tep": {"G0_A.md": "x"}})
    return repo, out


def _neo_va_commit(repo: Path, out: Path) -> None:
    kq = NB.ghi_neo(repo, ST, out, ghi=True)
    assert kq["ket"] == "da_ghi", kq
    _git(repo, "add", NB.THU_MUC_NEO)
    _git(repo, "commit", "-q", "-m", "neo")


@pytest.fixture
def da_neo(tmp_path):
    repo, out = _dung(tmp_path)
    _neo_va_commit(repo, out)
    assert NB.kiem(repo, ST, out)["muc"] == NB.XANH
    return repo, out


def test_chua_neo_la_chua_do_va_lan_dau_duoc_neo(tmp_path):
    repo, out = _dung(tmp_path)
    kq = NB.kiem(repo, ST, out)
    assert kq["muc"] == NB.CHUA_DO and "chưa có neo" in kq["chua_do"][0]
    _neo_va_commit(repo, out)
    neo = json.loads((repo / NB.THU_MUC_NEO / f"{ST}.json").read_text(encoding="utf-8"))
    ds = json.loads((out / "approval_ledger.json").read_text(encoding="utf-8"))
    assert neo["so_cai"] == {"n": 2, "bam": NB.bam_so_cai(ds, 2)}
    dong = (out / "qms" / "VET_KIEM_TOAN.jsonl").read_text(encoding="utf-8").splitlines()
    assert neo["vet"] == {"n": 3, "bam": NB.bam_vet(dong, 3)} and neo["so_khoa"] == {"G0": {"1": "k1", "2": "k2"}}
    assert set(neo["luu_tru"]["G0"]) == {"v1"}
    # chỉ băm — không mang nội dung bản ghi
    assert "APPROVED" not in json.dumps(neo) and "G0_A.md" not in json.dumps(neo)


def test_noi_them_la_vang_khong_phai_do(da_neo):
    repo, out = da_neo
    ds = json.loads((out / "approval_ledger.json").read_text(encoding="utf-8"))
    _ghi_json(out / "approval_ledger.json", ds + [{"gate_id": "G4", "decision": "REJECTED"}])
    with (out / "qms" / "VET_KIEM_TOAN.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"stt": 4, "bam": "vet4"}) + "\n")
    so = json.loads((out / "qms" / "SO_KHOA.json").read_text(encoding="utf-8"))
    so["cong"]["G0"]["phien_ban"].append({"so": 3, "bam": "k3"})
    so["cong"]["G1"] = {"phien_ban": [{"so": 1, "bam": "g1k1"}]}
    _ghi_json(out / "qms" / "SO_KHOA.json", so)
    _ghi_json(out / "qms" / "luu_tru" / "G0" / "v2" / "MANIFEST.json", {"tep": {}})
    kq = NB.kiem(repo, ST, out)
    assert kq["muc"] == NB.VANG and not kq["do"], kq
    nd = " | ".join(kq["vang"])
    assert "1 bản ghi mới" in nd and "1 dòng mới" in nd and "2 phiên bản khoá mới" in nd and "1 bản lưu mới" in nd


@pytest.mark.parametrize("pha,loai", [("sua_ban_ghi_cu", "sổ cái: 2 bản ghi đầu không còn khớp neo"),
                                      ("xoa_ban_ghi", "bản ghi đã bị XOÁ"), ("xoa_so_cai", "bản ghi đã bị XOÁ"),
                                      ("sua_vet", "3 dòng đầu không còn khớp neo"), ("cat_vet", "dòng đã bị XOÁ"),
                                      ("doi_phien_ban", "phiên bản khoá G0 1 đã neo nay bị ĐỔI"),
                                      ("mat_phien_ban", "phiên bản khoá G0 1 đã neo nay MẤT"),
                                      ("doi_ban_luu", "bản lưu G0 v1 đã neo nay bị ĐỔI")])
def test_mau_thuan_neo_la_do(da_neo, pha, loai):
    """Mỗi kiểu vi phạm báo ĐÚNG loại (xoá ≠ sửa ≠ mất) — người điều tra CAPA đọc dòng này tìm nguyên nhân gốc."""
    repo, out = da_neo
    so_cai = out / "approval_ledger.json"
    ds = json.loads(so_cai.read_text(encoding="utf-8"))
    vet = out / "qms" / "VET_KIEM_TOAN.jsonl"
    dong = vet.read_text(encoding="utf-8").splitlines()
    so = json.loads((out / "qms" / "SO_KHOA.json").read_text(encoding="utf-8"))
    if pha == "sua_ban_ghi_cu":
        ds[0]["decision"] = "REJECTED"
        _ghi_json(so_cai, ds + [{"gate_id": "G4", "decision": "APPROVED"}])   # sửa rồi nối thêm cho «dài hơn»
    elif pha == "xoa_ban_ghi":
        _ghi_json(so_cai, ds[:1])
    elif pha == "xoa_so_cai":
        so_cai.unlink()
    elif pha == "sua_vet":
        dong[2] = json.dumps({"stt": 3, "bam": "vet3-sua"})
        vet.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    elif pha == "cat_vet":
        vet.write_text("\n".join(dong[:2]) + "\n", encoding="utf-8", newline="\n")
    elif pha == "doi_phien_ban":
        so["cong"]["G0"]["phien_ban"][0]["bam"] = "k1-sua"
        _ghi_json(out / "qms" / "SO_KHOA.json", so)
    elif pha == "mat_phien_ban":
        so["cong"]["G0"]["phien_ban"] = so["cong"]["G0"]["phien_ban"][1:]
        _ghi_json(out / "qms" / "SO_KHOA.json", so)
    elif pha == "doi_ban_luu":
        _ghi_json(out / "qms" / "luu_tru" / "G0" / "v1" / "MANIFEST.json", {"tep": {"G0_A.md": "y"}})
    kq = NB.kiem(repo, ST, out)
    assert kq["muc"] == NB.DO and any(loai in x for x in kq["do"]), (pha, kq)


def test_doc_neo_da_commit_khong_doc_ban_tren_dia(da_neo):
    """Kẻ sửa sổ cái rồi sửa luôn tệp neo trên đĩa (cũng nằm trong OneDrive) vẫn bị bắt: neo đọc từ git HEAD."""
    repo, out = da_neo
    ds = json.loads((out / "approval_ledger.json").read_text(encoding="utf-8"))
    ds[1]["decision"] = "REJECTED"
    _ghi_json(out / "approval_ledger.json", ds)
    _ghi_json(repo / NB.THU_MUC_NEO / f"{ST}.json", NB.chup_neo(out, ST))
    assert NB.kiem(repo, ST, out)["muc"] == NB.DO


def test_chup_tu_choi_khi_do_va_khong_ghi_de_neo(da_neo):
    repo, out = da_neo
    tep = repo / NB.THU_MUC_NEO / f"{ST}.json"
    truoc = tep.read_text(encoding="utf-8")
    _ghi_json(out / "approval_ledger.json", [])
    kq = NB.ghi_neo(repo, ST, out, ghi=True)
    assert kq["ket"] == "tu_choi" and tep.read_text(encoding="utf-8") == truoc
    assert NB.main(["chup", "--study", ST, "--repo", str(repo), "--ghi"]) == NB.MA_THOAT_TU_CHOI


def test_chup_chay_thu_khong_ghi_va_khong_doi_khi_trung(da_neo):
    repo, out = da_neo
    assert NB.ghi_neo(repo, ST, out, ghi=False)["ket"] == "khong_doi"
    with (out / "qms" / "VET_KIEM_TOAN.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"stt": 4, "bam": "vet4"}) + "\n")
    tep = repo / NB.THU_MUC_NEO / f"{ST}.json"
    truoc = tep.read_text(encoding="utf-8")
    assert NB.ghi_neo(repo, ST, out, ghi=False)["ket"] == "se_ghi" and tep.read_text(encoding="utf-8") == truoc
    assert NB.ghi_neo(repo, ST, out, ghi=True)["ket"] == "da_ghi" and tep.read_text(encoding="utf-8") != truoc


def test_khong_phai_repo_git_la_chua_do(tmp_path):
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    assert NB.kiem(tmp_path, ST, out)["muc"] == NB.CHUA_DO


def test_cli_kiem_ma_thoat(da_neo):
    repo, out = da_neo
    assert NB.main(["kiem", "--study", ST, "--repo", str(repo)]) == 0
    _ghi_json(out / "approval_ledger.json", [])
    assert NB.main(["kiem", "--study", ST, "--repo", str(repo)]) == 1


def test_so_khoa_kiem_do_khi_neo_mau_thuan(tmp_path, monkeypatch, capsys):
    import qms_chung as Q
    import so_khoa as SK

    goc = tmp_path / "goc"
    (goc / "exports" / ST / "qms").mkdir(parents=True)
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda st, *a, **k: goc / "exports" / st)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda st, *a, **k: goc / "exports" / st / "qms")
    monkeypatch.setattr(SK, "kiem", lambda qd, out: {"chua_chup": False, "do": [], "vang": [], "xanh": ["G0"],
                                                     "chua_do": []})
    goi = []

    def _neo(repo, st, out):
        goi.append((Path(repo), st, Path(out)))
        return {"muc": NB.DO, "do": ["sổ cái: lịch sử đã bị SỬA"], "vang": [], "chua_do": []}

    monkeypatch.setattr(NB, "kiem", _neo)
    assert SK.main(["kiem", "--study", ST]) == 1
    ra = capsys.readouterr().out
    assert "🔴 neo băm: sổ cái: lịch sử đã bị SỬA" in ra
    assert goi == [(goc, ST, goc / "exports" / ST)]
    monkeypatch.setattr(NB, "kiem", lambda *a: {"muc": NB.VANG, "do": [], "vang": ["vết có 1 dòng mới"],
                                                "chua_do": []})
    assert SK.main(["kiem", "--study", ST]) == 0
    assert "🟡 neo băm: vết có 1 dòng mới" in capsys.readouterr().out
