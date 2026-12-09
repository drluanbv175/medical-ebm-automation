"""Manifest agent KHÔNG còn điểm nóng xung đột (09/12/2026).

Bối cảnh: hằng ghim ``MANIFEST_SELF_CHECK_SHA256`` (mã băm cả tệp manifest) nằm ở MỘT dòng của
``runtime/agent_registry.py`` — mọi PR sửa bất kỳ agent nào đều đổi dòng đó, cộng một dòng chú thích nối thêm mỗi lần
gỡ xung đột ⇒ gộp một PR là mọi PR dạy agent còn lại xung đột (đo 09/12: 8/11 PR mở). Thiết kế mới:
  1. registry tự kiểm manifest TRÙNG TỪNG BYTE bản chuẩn tắc ``build_canonical_manifest()``
     (bắt mọi ca hằng ghim cũ bắt);
  2. manifest chuẩn tắc cách mỗi dòng agent bằng một dòng trống ⇒ hai PR sửa hai agent khác nhau gộp sạch.

Các phép thử dưới đây chạy trên mã sống, ngoại tuyến; phần gộp ba chiều gọi ``git merge-file`` thật.
"""
from __future__ import annotations

import ast
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import runtime.agent_registry as ar  # noqa: E402
from research_automation import schedule_runner  # noqa: E402
from runtime.agent_registry import (  # noqa: E402
    AgentManifestSelfCheckError,
    AgentRegistry,
    AgentRegistryIntegrityError,
    RegistryMode,
    build_canonical_manifest,
    manifest_lech_chuan_tac,
)

TEP_REGISTRY = REPO / "runtime" / "agent_registry.py"


def _nap(ten: str, duong: pathlib.Path):
    spec = importlib.util.spec_from_file_location(ten, duong)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[ten] = mod
    spec.loader.exec_module(mod)
    return mod


# ── 1. Điểm nóng không quay lại ─────────────────────────────────────────────────────────────────────────────────────
def test_registry_khong_con_hang_ghim_ma_bam_ca_manifest():
    """Khớp DÒNG THI HÀNH bằng AST (chú thích nhắc tên hằng không làm xanh/đỏ giả)."""
    cay = ast.parse(TEP_REGISTRY.read_text(encoding="utf-8"))
    ten_gan = {t.id for n in ast.walk(cay) if isinstance(n, (ast.Assign, ast.AnnAssign))
               for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)}
    assert "MANIFEST_SELF_CHECK_SHA256" not in ten_gan, "hằng ghim mã băm cả manifest là điểm nóng xung đột"


def test_registry_khong_noi_nhat_ky_go_xung_dot():
    dong = [d for d in TEP_REGISTRY.read_text(encoding="utf-8").splitlines()
            if d.lstrip().startswith("#") and "sinh lại manifest (tools/dong_bo_agent_y_khoa.py" in d]
    assert dong == [], f"registry không nhận nhật ký nối thêm (dùng lịch sử git): {dong[:2]}"


# ── 2. Manifest thật trùng chuẩn tắc ─────────────────────────────────────────────────────────────────────────────────
def test_manifest_that_trung_tung_byte_ban_chuan_tac():
    assert ar.SCOPE_A_MANIFEST_PATH.read_bytes() == build_canonical_manifest().encode("utf-8")
    assert manifest_lech_chuan_tac(ar.SCOPE_A_MANIFEST_PATH.read_bytes()) == []


def test_ban_chuan_tac_cach_moi_dong_agent_bang_mot_dong_trong():
    dong = build_canonical_manifest().split("\n")
    assert dong[0] == "path,sha256,size_bytes" and dong[-1] == ""
    than = dong[1:-1]
    assert len(than) % 2 == 0 and than[0::2] == [""] * (len(than) // 2)
    assert all(d.startswith(".claude/agents/") for d in than[1::2])


# ── 3. Giả mạo manifest ⇒ fail-closed (mọi ca hằng ghim cũ bắt) ──────────────────────────────────────────────────────
def _gia_mao(van_ban: str, ca: str) -> str:
    dong = van_ban.split("\n")
    agent = [i for i, d in enumerate(dong) if d.startswith(".claude/agents/")]
    if ca == "rong":
        return ""
    if ca == "mat_dong":
        del dong[agent[3] - 1:agent[3] + 1]
    elif ca == "dong_thua":
        dong[-1:-1] = ["", f".claude/agents/zz-khong-co.md,{'a' * 64},1"]
    elif ca == "sai_size":
        p, s, n = dong[agent[0]].split(",")
        dong[agent[0]] = f"{p},{s},{int(n) + 1}"
    elif ca == "sai_sha":
        p, s, n = dong[agent[-1]].split(",")
        dong[agent[-1]] = f"{p},{'f' if s[0] != 'f' else 'e'}{s[1:]},{n}"
    elif ca == "crlf":
        return "\r\n".join(dong)
    elif ca == "dao_thu_tu":
        dong[agent[0]], dong[agent[1]] = dong[agent[1]], dong[agent[0]]
    elif ca == "bo_dong_trong":
        dong = [d for d in dong if d]
        dong.append("")
    elif ca == "khoang_trang_cuoi":
        dong[agent[2]] += " "
    elif ca == "doi_tieu_de":
        dong[0] = "path,sha256,size"
    return "\n".join(dong)


@pytest.mark.parametrize("ca", ["rong", "mat_dong", "dong_thua", "sai_size", "sai_sha", "crlf", "dao_thu_tu",
                                "bo_dong_trong", "khoang_trang_cuoi", "doi_tieu_de"])
def test_manifest_bi_sua_thi_registry_fail_closed(ca, tmp_path, monkeypatch):
    gia = tmp_path / "agent_source_manifest.csv"
    gia.write_bytes(_gia_mao(build_canonical_manifest(), ca).encode("utf-8"))
    monkeypatch.setattr(ar, "SCOPE_A_MANIFEST_PATH", gia)
    with pytest.raises(AgentManifestSelfCheckError, match="manifest self-check FAILED"):
        AgentRegistry(mode=RegistryMode.FULL_SCOPE_A)


def test_thong_diep_chi_dung_agent_lech(tmp_path, monkeypatch):
    van_ban = build_canonical_manifest()
    dau = next(d for d in van_ban.split("\n") if d.startswith(".claude/agents/"))
    gia = tmp_path / "m.csv"
    gia.write_bytes(_gia_mao(van_ban, "sai_size").encode("utf-8"))
    monkeypatch.setattr(ar, "SCOPE_A_MANIFEST_PATH", gia)
    with pytest.raises(AgentManifestSelfCheckError) as e:
        AgentRegistry(mode=RegistryMode.FULL_SCOPE_A)
    assert f"lệch sha/size: {dau.split(',')[0]}" in str(e.value)


def test_thieu_thu_muc_agent_van_la_loi_toan_ven(tmp_path, monkeypatch):
    monkeypatch.setattr(ar, "AGENTS_DIR", tmp_path / "khong-co")
    with pytest.raises(AgentRegistryIntegrityError, match="agents dir required but missing"):
        AgentRegistry(mode=RegistryMode.FULL_SCOPE_A)


# ── 4. Các cửa kiểm khác cùng bắt ────────────────────────────────────────────────────────────────────────────────────
def test_regenerate_check_bat_manifest_crlf(tmp_path, monkeypatch, capsys):
    """read_text() dịch CRLF→LF — --check phải so BYTE (trước đây hằng ghim che lỗ này)."""
    mod = _nap("regenerate_agent_manifest_diem_nong_20261209", REPO / "scripts" / "regenerate_agent_manifest.py")
    gia = tmp_path / "m.csv"
    gia.write_bytes(_gia_mao(build_canonical_manifest(), "crlf").encode("utf-8"))
    monkeypatch.setattr(mod, "SCOPE_A_MANIFEST_PATH", gia)
    monkeypatch.setattr(sys, "argv", ["regenerate_agent_manifest.py", "--check"])
    assert mod.main() == 1
    assert "CHECK FAIL" in capsys.readouterr().out


def test_schedule_runner_bat_manifest_bi_sua(tmp_path, monkeypatch):
    assert schedule_runner.check_manifest_integrity().ok
    gia = tmp_path / "m.csv"
    gia.write_bytes(_gia_mao(build_canonical_manifest(), "sai_sha").encode("utf-8"))
    monkeypatch.setattr(schedule_runner, "SCOPE_A_MANIFEST_PATH", gia)
    rep = schedule_runner.check_manifest_integrity()
    assert not rep.ok
    assert any(f.startswith("MANIFEST_LECH:lệch sha/size") for f in rep.findings)


def test_verify_manifest_registry_bat_manifest_bi_sua(tmp_path, monkeypatch, capsys):
    mod = _nap("verify_manifest_registry_diem_nong_20261209", REPO / "scripts" / "verify_manifest_registry.py")
    assert mod.main() == 0
    gia = tmp_path / "runtime" / "manifests" / "agent_source_manifest.csv"
    gia.parent.mkdir(parents=True)
    gia.write_bytes(_gia_mao(build_canonical_manifest(), "dong_thua").encode("utf-8"))
    monkeypatch.setattr(mod, "SCOPE_A_MANIFEST_PATH", gia)
    assert mod.main() == 1
    assert "manifest_self_check=DRIFT" in capsys.readouterr().out


# ── 5. Tính gộp sạch: thực nghiệm git merge-file ─────────────────────────────────────────────────────────────────────
def _git_merge_file(tmp: pathlib.Path, goc: str, ta: str, ho: str) -> tuple[int, str]:
    for ten, nd in (("goc", goc), ("ta", ta), ("ho", ho)):
        (tmp / ten).write_bytes(nd.encode("utf-8"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    r = subprocess.run(["git", "merge-file", "-q", str(tmp / "ta"), str(tmp / "goc"), str(tmp / "ho")],
                       capture_output=True, env=env, timeout=60)
    return r.returncode, (tmp / "ta").read_bytes().decode("utf-8")


@pytest.mark.skipif(shutil.which("git") is None, reason="cần git")
@pytest.mark.parametrize("hai_agent", [("b", "c"), ("a", "b"), ("a", "d")])
def test_hai_pr_sua_hai_agent_khac_nhau_gop_sach(hai_agent, tmp_path):
    """Hai agent LIỀN KỀ theo bảng chữ cái (b, c) là ca từng xung đột với CSV không cách dòng."""
    thu_muc = tmp_path / "agents"
    thu_muc.mkdir()
    for ten in "abcd":
        (thu_muc / f"{ten}.md").write_text(f"agent {ten}\n", encoding="utf-8", newline="\n")
    goc = build_canonical_manifest(thu_muc)
    x, y = hai_agent
    (thu_muc / f"{x}.md").write_text(f"agent {x} — PR một sửa\n", encoding="utf-8", newline="\n")
    ta = build_canonical_manifest(thu_muc)
    (thu_muc / f"{x}.md").write_text(f"agent {x}\n", encoding="utf-8", newline="\n")
    (thu_muc / f"{y}.md").write_text(f"agent {y} — PR hai sửa thêm dòng\nmới\n", encoding="utf-8", newline="\n")
    ho = build_canonical_manifest(thu_muc)
    (thu_muc / f"{x}.md").write_text(f"agent {x} — PR một sửa\n", encoding="utf-8", newline="\n")
    gop_dung = build_canonical_manifest(thu_muc)
    ma, ket_qua = _git_merge_file(tmp_path, goc, ta, ho)
    assert ma == 0, "hai PR sửa hai agent khác nhau phải gộp sạch"
    assert ket_qua == gop_dung, "bản gộp tự động phải chính là manifest chuẩn tắc của cây đã gộp"
