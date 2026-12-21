"""TOÀN VẸN BỘ MÁY trước lệnh GHI khoá · CĂN CỨ ĐO của phiên bản khoá (21/12/2026 — P0).

Lỗi có thật dẫn tới hai chốt (đánh giá khoá cổng · khoá hệ thống 21/12/2026, `audit/DANH-GIA-KHOA-CONG-KHOA-HE-THONG_
20261221.md` của repo gốc):
  F3 — lúc ≈ 07:10 21/12, 22 tệp đã theo dõi của repo này (chuan_khoa.py, so_khoa.py, doi_chieu_nguon_g0.py…) nằm trên
       đĩa với ĐÚNG nội dung commit 05–17/12 trong khi HEAD là 20/12 (OneDrive tải dở), cây chính chậm origin ≈ 21 giờ;
       năm công cụ ghi khoá không kiểm gì ⇒ khoá ghi được bằng mã cũ.
  F5 — dấu khoá chỉ gồm tệp GN_* + gate_params.GN; commit 4824ab9b (20/12) sửa bản ghi nguồn G0 của cả hai đề tài sau
       khi G0 khoá mà `so_khoa kiem` vẫn 🟢 — không tái lập được «khoá đạt chuẩn nào, bằng mã nào, trên căn cứ nào».
Các ca: chốt (a) sync_safety 🔴/không đo được ⇒ chặn, 🟡 ⇒ cho ghi kèm cảnh báo; chốt (b) đo trên REPO GIT THẬT dựng
tạm (sạch = HEAD = origin ⇒ xanh; tệp bị thay bằng nội dung commit cũ cùng cỡ, mtime lùi ⇒ đỏ; chậm/trước origin ⇒
đỏ); năm công cụ gọi chốt TRƯỚC khi ghi; mỗi phiên bản khoá ghi căn cứ; căn cứ đổi sau khoá ⇒ 🟡; `ghi-can-cu` chỉ ghi
mốc khi chuẩn khoá DAT.

Fixture tự dựng trong thư mục tạm, ngoại tuyến; không đọc/ghi exports thật, không chạy sync_safety thật."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import approve_gate as AG  # noqa: E402
import capa as C  # noqa: E402
import khoa_de_tai as KD  # noqa: E402
import khoa_he_thong as KHT  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import toan_ven_bo_may as T  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

# conftest cách ly chốt (trả «xanh») cho mọi test khác; tệp này đo chính chốt ⇒ tự tiêm số đo, không cách ly.
pytestmark = pytest.mark.chot_bo_may_that

ST = "de-tai-can-cu"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
DAT = {"ket": "DAT", "do": [], "chua_do": [], "bam": "chuan-dat-1"}


# ═══════════════════════════════ (a) + (b): kết luận chốt ═══════════════════════════════
def _do(muc, **them):
    return lambda goc: {"muc": muc, "chi_tiet": [f"chi tiết {muc}"], "head": "abc123", "theo_doi": "origin/chinh",
                        **them}


@pytest.mark.parametrize("sync,git,cho", [
    ("xanh", "xanh", True), ("vang", "xanh", True),
    ("do", "xanh", False), ("chua_do", "xanh", False),
    ("xanh", "do", False), ("xanh", "chua_do", False), ("vang", "do", False),
])
def test_danh_gia_ket_luan_theo_hai_ve(sync, git, cho):
    kq = T.danh_gia(Path("."), sync=_do(sync), git=_do(git))
    assert kq["cho_ghi"] is cho, kq
    assert kq["do"] == {"commit": "abc123", "theo_doi": "origin/chinh", "sync_safety": sync, "git": git}
    if sync == "vang" and cho:
        assert kq["canh_bao"] and "🟡" in kq["canh_bao"][0] and not kq["ly_do"]
    if sync == "do":
        assert any(x.startswith("(a)") and "🔴" in x for x in kq["ly_do"])
    if sync == "chua_do":
        assert any(x.startswith("(a)") and "KHÔNG ĐO ĐƯỢC" in x for x in kq["ly_do"])
    if git != "xanh":
        assert any(x.startswith("(b)") for x in kq["ly_do"])


def test_ap_dung_chi_cho_dich_trong_repo(tmp_path):
    goc = tmp_path / "repo"
    (goc / "exports" / ST / "qms").mkdir(parents=True)
    assert T.ap_dung(goc / "exports" / ST / "qms", goc) is True
    assert T.ap_dung(tmp_path / "noi-khac" / "qms", goc) is False


def test_dung_neu_bo_may_lech_chan_ma_2_cho_ghi_tra_so_do_ngoai_repo_khong_do(tmp_path, capsys):
    goc = tmp_path / "repo"
    dich = goc / "exports" / ST / "qms"
    dich.mkdir(parents=True)
    chan = lambda g: T.danh_gia(g, sync=_do("xanh"), git=_do("do"))  # noqa: E731
    with pytest.raises(SystemExit) as ei:
        T.dung_neu_bo_may_lech(dich, "so_khoa chup", goc=goc, danh_gia_fn=chan)
    assert ei.value.code == T.MA_THOAT_CHAN == 2
    assert "TỪ CHỐI so_khoa chup" in capsys.readouterr().err
    cho = lambda g: T.danh_gia(g, sync=_do("vang"), git=_do("xanh"))  # noqa: E731
    assert T.dung_neu_bo_may_lech(dich, "x", goc=goc, danh_gia_fn=cho)["sync_safety"] == "vang"
    assert "🟡" in capsys.readouterr().err

    def _khong_duoc_goi(g):
        raise AssertionError("đích ngoài repo không được đo")
    assert T.dung_neu_bo_may_lech(tmp_path / "ngoai", "x", goc=goc, danh_gia_fn=_khong_duoc_goi) is None


# ═══════════════════════════════ (a) sync_safety: đọc mã thoát, fail-closed ═══════════════════════════════
class _KQ:
    def __init__(self, ma, ra=""):
        self.returncode, self.stdout, self.stderr = ma, ra, ""


@pytest.fixture()
def goc_co_sync(tmp_path, monkeypatch):
    root = tmp_path / "goc-he"
    (root / "tools").mkdir(parents=True)
    (root / T.TEP_SYNC_SAFETY).write_text("# giả\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(KHT, "goc_he", lambda goc: root)
    return root


@pytest.mark.parametrize("ma,muc", [(0, "xanh"), (1, "vang"), (2, "do"), (7, "chua_do")])
def test_sync_safety_doc_ma_thoat(goc_co_sync, ma, muc):
    ra = "🟢 1. Conflict-copy\n     — sạch\n🔴 3. File lõi đã tải thật\n     • CLAUDE.md\n     • tools/x.py\n"
    kq = T.do_sync_safety(Path("."), chay=lambda *a, **k: _KQ(ma, ra))
    assert kq["muc"] == muc and kq["ma"] == ma
    assert any("File lõi" in x and "CLAUDE.md" in x for x in kq["chi_tiet"])


def test_sync_safety_khong_thay_goc_qua_han_loi_chay_deu_chua_do(goc_co_sync, monkeypatch):
    def _qua_han(*a, **k):
        raise subprocess.TimeoutExpired("sync", 1)

    def _loi(*a, **k):
        raise OSError("không chạy được")
    assert T.do_sync_safety(Path("."), chay=_qua_han)["muc"] == "chua_do"
    assert T.do_sync_safety(Path("."), chay=_loi)["muc"] == "chua_do"
    monkeypatch.setattr(KHT, "goc_he", lambda goc: None)
    assert T.do_sync_safety(Path("."), chay=lambda *a, **k: _KQ(0))["muc"] == "chua_do"


def test_tom_tat_sync_lay_muc_do_vang_kem_chi_tiet():
    ra = ("🟢 1. A\n     — sạch\n🟡 2. Git\n     • [.] 12 thay đổi\n     • [y] 1 thay đổi\n"
          "🟢 3. B\n     • không lấy\n")
    assert T.tom_tat_sync(ra) == ["🟡 2. Git: [.] 12 thay đổi · [y] 1 thay đổi"]


# ═══════════════════════════════ (b) git: đo trên repo git thật dựng tạm ═══════════════════════════════
def _git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture()
def repo_git(tmp_path):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    cay = tmp_path / "cay"
    subprocess.run(["git", "init", "-q", str(cay)], check=True)
    _git(cay, "checkout", "-q", "-b", "chinh")
    _git(cay, "config", "user.email", "kiem@example.invalid")
    _git(cay, "config", "user.name", "kiem")
    (cay / "tools").mkdir()
    (cay / "tools" / "chuan.py").write_text("LUAT = 'c1'\n", encoding="utf-8", newline="\n")
    (cay / "ghi-chu.md").write_text("ngoài vùng khoá\n", encoding="utf-8", newline="\n")
    _git(cay, "add", ".")
    _git(cay, "commit", "-qm", "luật cũ")
    (cay / "tools" / "chuan.py").write_text("LUAT = 'c2'\n", encoding="utf-8", newline="\n")
    _git(cay, "commit", "-qam", "luật mới")
    _git(cay, "remote", "add", "origin", str(origin))
    _git(cay, "push", "-q", "-u", "origin", "chinh")
    return cay


def test_git_sach_trung_origin_la_xanh_va_ghi_commit(repo_git):
    kq = T.do_git(repo_git)
    assert kq["muc"] == "xanh", kq
    assert kq["head"] == _git(repo_git, "rev-parse", "HEAD").strip() and kq["theo_doi"] == "origin/chinh"


def test_git_tep_bi_thay_bang_noi_dung_commit_cu_la_do(repo_git):
    """Đúng kiểu F3: OneDrive đặt lại nội dung bản cũ (cùng cỡ tệp, mtime lùi) — HEAD vẫn là bản mới."""
    p = repo_git / "tools" / "chuan.py"
    st = p.stat()
    p.write_text("LUAT = 'c1'\n", encoding="utf-8", newline="\n")
    os.utime(p, (st.st_atime - 86400 * 4, st.st_mtime - 86400 * 4))
    kq = T.do_git(repo_git)
    assert kq["muc"] == "do" and any("tools/chuan.py" in x for x in kq["chi_tiet"]), kq


def test_git_tep_la_chua_theo_doi_trong_vung_khoa_la_do_ngoai_vung_thi_khong(repo_git):
    (repo_git / "ghi-chu-2.md").write_text("ngoài vùng\n", encoding="utf-8", newline="\n")
    assert T.do_git(repo_git)["muc"] == "xanh"
    (repo_git / "tools" / "moi.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    assert T.do_git(repo_git)["muc"] == "do"


def test_git_chay_truoc_hoac_cham_origin_la_do(repo_git, tmp_path):
    (repo_git / "ghi-chu.md").write_text("đổi\n", encoding="utf-8", newline="\n")
    _git(repo_git, "commit", "-qam", "chưa đẩy")
    kq = T.do_git(repo_git)
    assert kq["muc"] == "do" and any("trước 1" in x for x in kq["chi_tiet"]), kq
    _git(repo_git, "reset", "-q", "--hard", "HEAD~1")
    khac = tmp_path / "may-khac"
    subprocess.run(["git", "clone", "-q", "-b", "chinh", str(tmp_path / "origin.git"), str(khac)], check=True)
    _git(khac, "config", "user.email", "k@example.invalid")
    _git(khac, "config", "user.name", "k")
    (khac / "tools" / "chuan.py").write_text("LUAT = 'c3'\n", encoding="utf-8", newline="\n")
    _git(khac, "commit", "-qam", "máy khác đẩy luật mới hơn")
    _git(khac, "push", "-q")
    _git(repo_git, "fetch", "-q")
    kq = T.do_git(repo_git)
    assert kq["muc"] == "do" and any("sau 1" in x for x in kq["chi_tiet"]), kq


def test_git_khong_phai_repo_la_chua_do(tmp_path):
    (tmp_path / "tools").mkdir()
    assert T.do_git(tmp_path)["muc"] == "chua_do"


# ═══════════════════════════════ năm công cụ gọi chốt TRƯỚC khi ghi ═══════════════════════════════
class _ChotGia:
    """Thay `dung_neu_bo_may_lech`: ghi lại lần gọi; `chan` ⇒ SystemExit(2) như chốt thật."""

    def __init__(self, chan=True):
        self.goi, self.chan = [], chan

    def __call__(self, dich, viec, **k):
        self.goi.append((Path(dich), viec))
        if self.chan:
            raise SystemExit(T.MA_THOAT_CHAN)
        return {"commit": "c0ffee", "theo_doi": "origin/chinh", "sync_safety": "xanh", "git": "xanh"}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _de_tai(goc: Path) -> Path:
    out = goc / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}, "G1": {"thiet_ke": "cắt ngang"}}},
                                             ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "nguon_g0" / f"BAN_GHI_NGUON_G0_{ST}.json", '{"nguon": [{"pmid": "1", "cau_neo": "n = 120"}]}\n')
    _ghi(out / "nguon_g0" / f"TOM_TAT_NGUON_G0_{ST}.json", '{"tom_tat": 1}\n')
    _ghi(out / f"DANH_MUC_TRICH_DAN_{ST}.json", '{"trich_dan": ["PMID:1"]}\n')
    return out


@pytest.fixture()
def de_tai(tmp_path, monkeypatch):
    out = _de_tai(tmp_path)
    q = Q.thu_muc_qms(ST, tmp_path)
    monkeypatch.setattr(K.Q, "thu_muc_de_tai", lambda s, repo=None: out)
    monkeypatch.setattr(K.Q, "thu_muc_qms", lambda s, repo=None: q)
    monkeypatch.setattr(K, "trang_thai_khoa_that", lambda study, o: {g: g in ("G0", "G1") for g in Q.CONG})
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: dict(DAT))
    return q, out


def test_so_khoa_lenh_ghi_goi_chot_truoc_khi_ghi_lenh_doc_thi_khong(de_tai, monkeypatch):
    q, out = de_tai
    chot = _ChotGia(chan=True)
    monkeypatch.setattr(T, "dung_neu_bo_may_lech", chot)
    monkeypatch.setattr(K, "chup", lambda *a, **k: (_ for _ in ()).throw(AssertionError("chup chạy khi bị chặn")))
    with pytest.raises(SystemExit) as ei:
        K.main(["chup", "--study", ST, "--ghi"])
    assert ei.value.code == 2 and chot.goi == [(q, f"so_khoa chup --study {ST}")]
    assert not K.tep_so(q).exists()
    for lenh in (["kiem", "--study", ST], ["phien-ban", "--study", ST], ["ghi-can-cu", "--study", ST]):
        K.main(lenh)
    assert len(chot.goi) == 1, "lệnh chỉ đọc / chạy thử không được gọi chốt ghi"
    with pytest.raises(SystemExit):
        K.main(["ghi-can-cu", "--study", ST, "--ghi"])
    assert len(chot.goi) == 2


def test_approve_gate_chot_bo_may_dung_truoc_moi_buoc_khac(tmp_path, monkeypatch, capsys):
    tools = tmp_path / "tools"
    tools.mkdir()
    monkeypatch.setattr(AG, "__file__", str(tools / "approve_gate.py"))
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    art = d / f"G4_SAP_{ST}.md"
    art.write_text("# SAP\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(AG.GC, "reviewer_role_satisfies_gate", lambda g, r: True)
    monkeypatch.setattr(AG, "_chot_thu_tu_khau",
                        lambda *a: (_ for _ in ()).throw(AssertionError("ký đi tiếp khi bộ máy lệch")))
    args = argparse.Namespace(artifact=str(art), gate="G4", reviewer_role="x", study=ST, decision="APPROVED")
    monkeypatch.setattr(T, "kiem_truoc_ghi", lambda dich, viec, **k: {
        "ap_dung": True, "cho_ghi": False, "ly_do": ["(b) mã bộ máy lệch — chưa commit: M tools/chuan_khoa.py"],
        "canh_bao": [], "do": None})
    assert AG._ky(args) == 1
    ra = capsys.readouterr().out
    assert "TỪ CHỐI ký G4 — bộ máy khoá chưa toàn vẹn" in ra and "chuan_khoa.py" in ra
    assert not (d / "approval_ledger.json").exists()
    monkeypatch.setattr(T, "kiem_truoc_ghi", lambda dich, viec, **k: {
        "ap_dung": True, "cho_ghi": True, "ly_do": [], "canh_bao": ["(a) sync_safety_check 🟡"], "do": {}})
    assert AG._chot_bo_may(args, d) == 0 and "⚠️  (a) sync_safety_check 🟡" in capsys.readouterr().out


def test_khoa_de_tai_ghi_qua_chot_truoc_khi_do(tmp_path, monkeypatch):
    (tmp_path / "exports" / ST).mkdir(parents=True)
    chot = _ChotGia(chan=True)
    monkeypatch.setattr(T, "dung_neu_bo_may_lech", chot)
    monkeypatch.setattr(KD, "danh_gia", lambda *a, **k: (_ for _ in ()).throw(AssertionError("đo khi bị chặn")))
    with pytest.raises(SystemExit) as ei:
        KD.main(["--study", ST, "--goc", str(tmp_path), "--ghi"])
    assert ei.value.code == 2 and chot.goi == [(tmp_path / "exports" / ST, f"khoa_de_tai --ghi --study {ST}")]


@pytest.mark.parametrize("lenh", ["chuyen", "danh-gia", "dong"])
def test_capa_lenh_mo_duong_khoa_lai_qua_chot(tmp_path, monkeypatch, lenh):
    q = tmp_path / "qms"
    q.mkdir()
    monkeypatch.setattr(C, "_qms", lambda a: (q, ST))
    chot = _ChotGia(chan=True)
    monkeypatch.setattr(T, "dung_neu_bo_may_lech", chot)
    for ham in ("chuyen", "danh_gia", "dong"):
        monkeypatch.setattr(C, ham, lambda *a, **k: (_ for _ in ()).throw(AssertionError("ghi CAPA khi bị chặn")))
    them = {"chuyen": ["--sang", "DA_PHAN_TICH"], "danh-gia": ["--lenh", "true"], "dong": []}[lenh]
    with pytest.raises(SystemExit) as ei:
        C.main([lenh, "CAPA-20261221-01", "--study", ST, "--vai", "agent", "--ma", "x", *them])
    assert ei.value.code == 2 and chot.goi == [(q, f"capa {lenh} CAPA-20261221-01")]


def test_khoa_he_thong_ghi_qua_chot_truoc_khi_danh_gia(tmp_path, monkeypatch):
    (tmp_path / "tools").mkdir()
    chot = _ChotGia(chan=True)
    monkeypatch.setattr(T, "dung_neu_bo_may_lech", chot)
    monkeypatch.setattr(KHT, "danh_gia", lambda *a, **k: (_ for _ in ()).throw(AssertionError("đo khi bị chặn")))
    with pytest.raises(SystemExit) as ei:
        KHT.main(["ghi", "--goc", str(tmp_path), "--loi-bac-si", "khoá"])
    assert ei.value.code == 2 and chot.goi == [(tmp_path / KHT.TEP_KHOA, "khoa_he_thong ghi")]


# ═══════════════════════════════ căn cứ đo của phiên bản khoá ═══════════════════════════════
BO_MAY = {"commit": "c0ffee", "theo_doi": "origin/chinh", "sync_safety": "vang", "git": "xanh"}


def _khoa(*cong):
    return lambda study, out: {g: g in cong for g in Q.CONG}


def _chuan(ket="DAT", bam="chuan-dat-1"):
    return lambda *a, **k: {"ket": ket, "do": [] if ket == "DAT" else ["[ma_tran] ô đỏ"], "chua_do": [], "bam": bam}


@pytest.fixture()
def khoa_g0(tmp_path):
    out = _de_tai(tmp_path)
    q = Q.thu_muc_qms(ST, tmp_path)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"), chuan=_chuan(), bo_may=BO_MAY)
    return q, out


def test_khoa_ghi_can_cu_bo_may_cau_hinh_tep_chuan(khoa_g0):
    q, out = khoa_g0
    so = K.doc_so(q)
    cc0 = K._phien_ban_hien_hanh(so["cong"]["G0"])["can_cu"]
    assert cc0["schema"] == K.SCHEMA_CAN_CU and cc0["bo_sung"] is False and cc0["bo_may"] == BO_MAY
    assert set(cc0["tep"]) == {f"nguon_g0/BAN_GHI_NGUON_G0_{ST}.json", f"DANH_MUC_TRICH_DAN_{ST}.json"}
    assert cc0["chuan"] == {"ket": "DAT", "bam": "chuan-dat-1"}
    assert set(cc0["cau_hinh"]) == set(K.CAU_HINH_CHUAN) and all(cc0["cau_hinh"].values())
    cc1 = K._phien_ban_hien_hanh(so["cong"]["G1"])["can_cu"]
    assert set(cc1["tep"]) == {f"DANH_MUC_TRICH_DAN_{ST}.json"}, "bản ghi nguồn G0 chỉ là căn cứ của G0"
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == [] and kq["chua_do"] == [] and kq["xanh"] == ["G0", "G1"]


@pytest.mark.parametrize("cach,nhan", [("doi", "đổi"), ("them", "thêm"), ("mat", "mất")])
def test_ban_ghi_nguon_g0_doi_sau_khoa_la_vang_khong_pha_khoa(khoa_g0, cach, nhan):
    """Đúng kiểu commit 4824ab9b: sửa bản ghi nguồn G0 sau khi G0 khoá — nội dung khoá không đổi."""
    q, out = khoa_g0
    ng = out / "nguon_g0"
    if cach == "doi":
        _ghi(ng / f"BAN_GHI_NGUON_G0_{ST}.json", '{"nguon": [{"pmid": "1", "cau_neo": "n = 210"}]}\n')
    elif cach == "them":
        _ghi(ng / "BAN_GHI_NGUON_G0_phu.json", "{}\n")
    else:
        (ng / f"BAN_GHI_NGUON_G0_{ST}.json").unlink()
    kq = K.kiem(q, out)
    assert kq["do"] == [] and "G0" in kq["xanh"]
    assert len(kq["vang"]) == 1 and "G0 v1: CĂN CỨ ĐỔI SAU KHOÁ" in kq["vang"][0] and f"({nhan})" in kq["vang"][0]
    _ghi(ng / f"TOM_TAT_NGUON_G0_{ST}.json", '{"tom_tat": 2}\n')  # tệp ngoài TEP_CAN_CU không phải căn cứ
    assert len(K.kiem(q, out)["vang"]) == 1


def test_danh_muc_trich_dan_doi_la_vang_moi_khau(khoa_g0):
    q, out = khoa_g0
    _ghi(out / f"DANH_MUC_TRICH_DAN_{ST}.json", '{"trich_dan": ["PMID:1", "PMID:2"]}\n')
    vang = K.kiem(q, out)["vang"]
    assert [x.split(":")[0] for x in vang] == ["G0 v1", "G1 v1"], vang


def test_ghi_can_cu_chi_ghi_moc_khi_chuan_khoa_dat(khoa_g0):
    q, out = khoa_g0
    _ghi(out / "nguon_g0" / f"BAN_GHI_NGUON_G0_{ST}.json", '{"nguon": [{"pmid": "1", "cau_neo": "n = 210"}]}\n')
    n_vet = len(V.doc(q))
    kq = K.ghi_can_cu(q, out, ST, TN, ghi=True, chuan=_chuan("CHUA_DAT"), bo_may=BO_MAY)
    assert kq["viec"] == [] and any("G0 v1" in x and "KHÔNG ghi mốc" in x for x in kq["bo_qua"])
    assert len(V.doc(q)) == n_vet and K.kiem(q, out)["vang"], "không DAT ⇒ không ghi gì, 🟡 còn nguyên"
    kq = K.ghi_can_cu(q, out, ST, TN, ghi=False, chuan=_chuan("DAT", "chuan-dat-2"), bo_may=BO_MAY)
    assert [g for g, _, _ in kq["viec"]] == ["G0"] and len(V.doc(q)) == n_vet, "chạy thử không ghi"
    kq = K.ghi_can_cu(q, out, ST, TN, ghi=True, chuan=_chuan("DAT", "chuan-dat-2"), bo_may=BO_MAY)
    assert [(g, n) for g, n, _ in kq["viec"]] == [("G0", 1)] and "đo lại" in kq["viec"][0][2]
    rec = K._phien_ban_hien_hanh(K.doc_so(q)["cong"]["G0"])
    assert rec["can_cu"]["bo_sung"] is True and rec["can_cu"]["chuan"]["bam"] == "chuan-dat-2"
    assert rec["can_cu_truoc"][0]["chuan"]["bam"] == "chuan-dat-1", "căn cứ cũ giữ trong lịch sử"
    sk = V.doc(q)[-1]
    assert sk["loai"] == "GHI_CAN_CU_KHOA" and sk["doi_tuong"] == "G0" and "GHI_CAN_CU_KHOA" in V.LOAI
    kq2 = K.kiem(q, out)
    assert kq2["do"] == [] and kq2["vang"] == [] and kq2["chua_do"] == []
    assert K.ghi_can_cu(q, out, ST, TN, ghi=True, chuan=_chuan())["viec"] == [], "căn cứ trùng ⇒ không ghi lặp"


def test_phien_ban_khoa_truoc_can_cu_la_chua_do_roi_bo_sung(tmp_path):
    out = _de_tai(tmp_path)
    q = Q.thu_muc_qms(ST, tmp_path)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"), chuan=_chuan())
    so = K.doc_so(q)
    K._phien_ban_hien_hanh(so["cong"]["G0"]).pop("can_cu")  # sổ trước 21/12: phiên bản không có căn cứ
    K._luu_so(q, so, "GHI_CHU", "G0", TN, "dựng sổ trước 21/12 (kiểm thử)", {})
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == [] and kq["xanh"] == ["G0"]
    assert len(kq["chua_do"]) == 1 and "khoá trước khi có căn cứ đo" in kq["chua_do"][0]
    kq = K.ghi_can_cu(q, out, ST, TN, ghi=True, chuan=_chuan(), bo_may=BO_MAY)
    assert kq["viec"][0][:2] == ("G0", 1) and "bổ sung" in kq["viec"][0][2]
    assert K._phien_ban_hien_hanh(K.doc_so(q)["cong"]["G0"])["can_cu"]["bo_sung"] is True
    assert K.kiem(q, out)["chua_do"] == []


def test_ghi_can_cu_bo_qua_khau_mo_boi_capa_va_khoa_bi_pha(khoa_g0):
    q, out = khoa_g0
    _ghi(out / "G0_A1_PICO.md", "PICO bị sửa thẳng\n")
    kq = K.ghi_can_cu(q, out, ST, TN, ghi=True, chuan=_chuan())
    assert any("G0" in x and "khoá bị phá" in x for x in kq["bo_qua"]) and kq["viec"] == []
    so = K.doc_so(q)
    so["cong"]["G1"]["mo_boi_capa"] = "CAPA-20261221-09"
    K._luu_so(q, so, "GHI_CHU", "G1", TN, "kiểm thử", {})
    kq = K.ghi_can_cu(q, out, ST, TN, cong=["G1"], chuan=_chuan())
    assert kq["bo_qua"] == ["G1: đang mở bởi CAPA-20261221-09 — căn cứ ghi khi khoá phiên bản mới"]


def test_phien_ban_moi_qua_capa_ghi_can_cu_moi(khoa_g0, monkeypatch):
    q, out = khoa_g0
    # CAPA đề tài kèm danh sách khâu bị ảnh hưởng — luật đó có tệp test riêng ⇒ coi là đạt (như test phiên bản 03/12)
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07", "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "TEST"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "thay đổi PICO có căn cứ", "can_cu": [{"loai": "tieu_chi", "gia_tri": "TEST"}]}}
    ma = C.mo(q, nhap, TN, study=ST)["ma"]
    K.mo(q, "G0", ma, TN, "sửa PICO", out, nguyen_nhan={"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"})
    _ghi(out / "G0_A1_PICO.md", "PICO sửa có kiểm soát\n")
    _ghi(out / "nguon_g0" / f"BAN_GHI_NGUON_G0_{ST}.json", '{"nguon": [{"pmid": "1", "cau_neo": "n = 210"}]}\n')
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"), chuan=_chuan("DAT", "chuan-v2"), bo_may=BO_MAY)
    e = K.doc_so(q)["cong"]["G0"]
    v1, v2 = e["phien_ban"]
    assert v2["can_cu"]["chuan"]["bam"] == "chuan-v2" and v1["can_cu"]["chuan"]["bam"] == "chuan-dat-1"
    assert v2["can_cu"]["tep"] != v1["can_cu"]["tep"]
    assert not [x for x in K.kiem(q, out)["vang"] if x.startswith("G0")]


def test_mo_roi_khoa_lai_khong_doi_noi_dung_cap_nhat_can_cu(khoa_g0, monkeypatch):
    """Khoá lại không đổi nội dung (không sinh phiên bản) vẫn là một lần chuẩn khoá DAT ⇒ căn cứ của phiên bản hiện hành
    được làm mới; căn cứ cũ giữ ở `can_cu_truoc`."""
    q, out = khoa_g0
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07", "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "TEST"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "rà lại bản ghi nguồn", "can_cu": [{"loai": "tieu_chi", "gia_tri": "TEST"}]}}
    ma = C.mo(q, nhap, TN, study=ST)["ma"]
    K.mo(q, "G0", ma, TN, "rà lại, không đổi PICO", out,
         nguyen_nhan={"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt rà lại"})
    _ghi(out / "nguon_g0" / f"BAN_GHI_NGUON_G0_{ST}.json", '{"nguon": [{"pmid": "1", "cau_neo": "n = 210"}]}\n')
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"), chuan=_chuan("DAT", "chuan-khoa-lai"),
           bo_may=BO_MAY)
    e = K.doc_so(q)["cong"]["G0"]
    (v1,) = e["phien_ban"]
    assert v1["can_cu"]["chuan"]["bam"] == "chuan-khoa-lai" and v1["can_cu_truoc"][0]["chuan"]["bam"] == "chuan-dat-1"
    assert not [x for x in K.kiem(q, out)["vang"] if x.startswith("G0")]


# ═══════════════════════════════ cách ly kiểm thử: chỉ dưới pytest ═══════════════════════════════
def _cach_ly_trong_tien_trinh_con(env_them: dict, bo: tuple = ()) -> str:
    env = {k: v for k, v in os.environ.items() if k not in bo}
    env.update(env_them)
    r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                        "import toan_ven_bo_may as T; print(T.cach_ly_kiem_thu())", str(ROOT / "tools")],
                       capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_cach_ly_can_ca_bien_lan_ngu_canh_pytest():
    """Biến cách ly sót trong shell profile một mình KHÔNG tắt chốt ở lần chạy thật."""
    assert _cach_ly_trong_tien_trinh_con({T.ENV_CACH_LY: "1"}, bo=("PYTEST_CURRENT_TEST",)) == "False"
    assert _cach_ly_trong_tien_trinh_con({T.ENV_CACH_LY: "1", "PYTEST_CURRENT_TEST": "x"}) == "True"
    assert _cach_ly_trong_tien_trinh_con({T.ENV_CACH_LY: "0", "PYTEST_CURRENT_TEST": "x"}) == "False"


def test_test_cua_chot_khong_bi_cach_ly_va_cach_ly_ghi_ro_trong_so_do(tmp_path, monkeypatch):
    assert os.environ.get(T.ENV_CACH_LY) is None and not T.cach_ly_kiem_thu()
    goc = tmp_path / "repo"
    dich = goc / "exports" / ST / "qms"
    dich.mkdir(parents=True)
    monkeypatch.setenv(T.ENV_CACH_LY, "1")
    kq = T.kiem_truoc_ghi(dich, "so_khoa chup", goc=goc)
    assert kq["cho_ghi"] and kq["do"]["sync_safety"] == kq["do"]["git"] == T.CACH_LY
    tiem = T.kiem_truoc_ghi(dich, "x", goc=goc, danh_gia_fn=lambda g: T.danh_gia(g, sync=_do("do"), git=_do("xanh")))
    assert tiem["cho_ghi"] is False, "số đo tiêm tường minh không bị cách ly nuốt"
