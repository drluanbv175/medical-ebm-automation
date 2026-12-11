"""PHIÊN BẢN KHOÁ BẤT BIẾN (03/12/2026 — P-13 của config/research_governor.json).

Nguyên văn bác sĩ: «Một cổng đã khóa không bao giờ bị chỉnh sửa trực tiếp; nó chỉ được thay thế bằng một phiên bản mới
thông qua quy trình thay đổi có kiểm soát.»

Lỗi có thật dẫn tới luật: bốn CAPA 02–03/12/2026 (C1a, BTM) đều sửa thẳng nội dung khâu đã khoá rồi «khoá lại» đè dấu
cũ — phiên bản đã khoá chỉ còn trong lịch sử git, sổ khoá không giữ bản đối chiếu bất biến nào. Các ca dưới đây kiểm:
khoá ⇒ phiên bản v1 + bản lưu dựng lại đúng dấu; thay đổi ⇒ v2 THAY THẾ v1, v1 nguyên vẹn; bản lưu bị sửa/mất ⇒ 🔴;
bản lưu không bao giờ ghi lại; sổ cũ chuyển sang phiên bản (tệp làm việc hoặc lịch sử git); không mở phiên bản mới khi
chưa giữ được phiên bản cũ.

Fixture tự dựng trong thư mục tạm, ngoại tuyến; không đọc/ghi exports thật."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402


@pytest.fixture(autouse=True)
def _nguyen_nhan_mo(monkeypatch):
    """Bước 4 (03/12/2026): `so_khoa.mo` bắt buộc nguyên nhân — test cũ (không đo nguyên nhân) được tiêm mặc định
    «quyết định mới của bác sĩ»; test nào truyền `nguyen_nhan` thì giữ nguyên của nó."""
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))


@pytest.fixture(autouse=True)
def _tac_dong_dat(monkeypatch):
    """03/12/2026 (bước 3): CAPA đề tài phải kèm danh sách khâu bị ảnh hưởng do máy tính (`capa.py tac-dong`). Tệp này
    không kiểm luật đó (có tệp riêng `test_capa_tac_dong_khau_20261203.py`) ⇒ coi danh sách là đạt."""
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])


ST = "de-tai-phien-ban"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
PICO_GOC = "PICO đã chốt\n"
PICO_MOI = "PICO đã SỬA có kiểm soát\n"


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _de_tai(goc: Path) -> Path:
    out = goc / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}, "G1": {"thiet_ke": "cắt ngang"}}},
                                             ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", PICO_GOC)
    _ghi(out / "G0_checkpoint.json", '{"luc": 1}')
    _ghi(out / "G1_A2.md", "thiết kế\n")
    return out



@pytest.fixture(autouse=True)
def _chuan_khoa_dat(monkeypatch):
    """03/12/2026 (bước 2): `chup` chỉ khoá khi chuẩn khoá DAT. Tệp này kiểm sổ khoá/phiên bản, không kiểm chuẩn khoá
    (có tệp riêng `test_so_khoa_chuan_khoa_20261203.py`) ⇒ tiêm chuẩn DAT thay bộ chấm thật."""
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})


@pytest.fixture()
def repo(tmp_path):
    _de_tai(tmp_path)
    return tmp_path


def _q(goc: Path) -> Path:
    return Q.thu_muc_qms(ST, goc)


def _khoa(*cong):
    return lambda study, out: {g: g in cong for g in Q.CONG}


def _capa(q: Path) -> str:
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07",
            "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "TEST"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "thay đổi PICO có căn cứ", "can_cu": [{"loai": "tieu_chi", "gia_tri": "TEST"}]}}
    return C.mo(q, nhap, TN, study=ST)["ma"]


def _so_cu(q: Path, out: Path, mo_boi: str = None) -> str:
    """Sổ khoá kiểu CŨ (v1, chưa có phien_ban) ghi qua công cụ — băm sổ khớp vết kiểm toán."""
    bam, tep = K.noi_dung_khoa(out, "G0")
    so = {"schema": "so_khoa/v1", "study": ST,
          "cong": {"G0": {"bam": bam, "tep": tep, "khoa_luc": "2026-12-02T00:07:16Z", "mo_boi_capa": mo_boi}}}
    K._luu_so(q, so, "KHOA", "G0", TN, "G0: ghi khoá (sổ cũ)", {"bam": bam})
    return bam


def _chi_doc(p: Path) -> bool:
    return stat.S_IMODE(os.stat(p).st_mode) & 0o222 == 0


def _cho_ghi(thu_muc: Path) -> None:
    for f in thu_muc.iterdir():
        os.chmod(f, 0o644)


def test_khoa_lan_dau_ghi_v1_va_ban_luu_dung_lai_dung_dau(repo):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    e = K.doc_so(q)["cong"]["G0"]
    assert e["phien_ban_hien_hanh"] == 1 and e["ban_nhap"] is None
    (v1,) = e["phien_ban"]
    assert v1["trang_thai"] == K.HIEN_HANH and v1["bam"] == e["bam"] and v1["luu_tru"] == "luu_tru/G0/v1"
    tm = K.thu_muc_ban_luu(q, "G0", 1)
    assert (tm / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_GOC
    assert not (tm / "G0_checkpoint.json").exists()  # tệp tự ghi của bộ chấm không thuộc nội dung khoá
    assert K.bam_ban_luu(tm, "G0") == (e["bam"], [])
    assert _chi_doc(tm / "G0_A1_PICO.md")
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == [] and kq["xanh"] == ["G0"]


def test_thay_doi_tao_phien_ban_moi_thay_the_va_phien_ban_cu_nguyen_ven(repo):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    ma = _capa(q)
    kq = K.mo(q, "G0", ma, TN, "sửa PICO theo quyết định bác sĩ")
    assert kq["ban_nhap"] == 2 and kq["phien_ban_khoa"] == 1
    assert K.doc_so(q)["cong"]["G0"]["ban_nhap"]["so"] == 2
    _ghi(out / "G0_A1_PICO.md", PICO_MOI)
    assert any("bản nháp phiên bản v2" in x for x in K.kiem(q, out)["vang"])
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    e = K.doc_so(q)["cong"]["G0"]
    v1, v2 = e["phien_ban"]
    assert v1["trang_thai"] == K.DA_BI_THAY_THE and v1["bi_thay_the_boi"] == 2 and v1["bi_thay_the_luc"]
    assert v2["trang_thai"] == K.HIEN_HANH and v2["thay_the"] == 1 and v2["capa"] == ma
    assert e["phien_ban_hien_hanh"] == 2 and e["ban_nhap"] is None and e["mo_boi_capa"] is None
    assert e["bam"] == v2["bam"] != v1["bam"]
    assert (K.thu_muc_ban_luu(q, "G0", 1) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_GOC
    assert (K.thu_muc_ban_luu(q, "G0", 2) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_MOI
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == []


def test_mo_roi_khoa_lai_khong_doi_noi_dung_khong_sinh_phien_ban(repo):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    K.mo(q, "G0", _capa(q), TN, "rà lại, không đổi")
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    e = K.doc_so(q)["cong"]["G0"]
    assert len(e["phien_ban"]) == 1 and e["phien_ban_hien_hanh"] == 1 and e["ban_nhap"] is None
    assert not K.thu_muc_ban_luu(q, "G0", 2).exists()


def test_sua_truc_tiep_khong_qua_phien_ban_moi_la_pha_khoa(repo):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    ly_do = K.chan_ghi_cong_khoa(out, "G0")
    assert "không bao giờ bị sửa trực tiếp" in ly_do and "PHIÊN BẢN MỚI" in ly_do
    _ghi(out / "G0_A1_PICO.md", PICO_MOI)
    assert any("KHOÁ BỊ PHÁ" in x for x in K.kiem(q, out)["do"])
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    e = K.doc_so(q)["cong"]["G0"]
    assert len(e["phien_ban"]) == 1 and not K.thu_muc_ban_luu(q, "G0", 2).exists()


@pytest.mark.parametrize("cach", ["sua_tep", "them_tep", "xoa_tep", "sua_gate_params", "xoa_ban_luu"])
def test_ban_luu_bi_sua_hoac_mat_thi_do(repo, cach):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    tm = K.thu_muc_ban_luu(q, "G0", 1)
    _cho_ghi(tm)
    if cach == "sua_tep":
        _ghi(tm / "G0_A1_PICO.md", "PICO bị sửa tay\n")
    elif cach == "them_tep":
        _ghi(tm / "G0_GHI_THEM.md", "chèn thêm\n")
    elif cach == "xoa_tep":
        (tm / "G0_A1_PICO.md").unlink()
    elif cach == "sua_gate_params":
        _ghi(tm / K.TEP_GATE_PARAMS, '{"pico": "P2"}\n')
    else:
        for f in tm.iterdir():
            f.unlink()
        tm.rmdir()
    do = K.kiem(q, out)["do"]
    # mỗi cách hỏng phải ra ĐÚNG loại lỗi: mất cả bản lưu ≠ bản lưu bị sửa (đột biến KC-R25-MAT, KC-R25-SUA)
    can = "MẤT bản lưu" if cach == "xoa_ban_luu" else "bị SỬA"
    assert any("G0 v1" in x and can in x for x in do), do


def test_ban_luu_sua_ca_manifest_cho_khop_van_do_vi_dau_dung_lai_lech(repo):
    """Sửa tệp rồi tính lại MANIFEST cho khớp (che dấu vết) — bản lưu tự nhất quán nhưng dấu dựng lại ≠ dấu khoá đã
    ghi ⇒ vẫn 🔴 (đột biến KC-R25-DAU-LECH)."""
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    tm = K.thu_muc_ban_luu(q, "G0", 1)
    _cho_ghi(tm)
    _ghi(tm / "G0_A1_PICO.md", "PICO bị sửa tay\n")
    man = Q.doc_json(tm / K.TEP_MANIFEST)
    man["tep"]["G0_A1_PICO.md"] = K._sha256((tm / "G0_A1_PICO.md").read_bytes())
    Q.ghi_json(tm / K.TEP_MANIFEST, man)
    assert K.bam_ban_luu(tm, "G0")[1] == []
    do = K.kiem(q, out)["do"]
    assert any("G0 v1" in x and "dựng lại ra dấu" in x for x in do), do


def test_ban_luu_khong_bao_gio_ghi_lai(repo):
    q, out = _q(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    bam = K.doc_so(q)["cong"]["G0"]["bam"]
    with pytest.raises(ValueError, match="không bao giờ được ghi lại"):
        K.luu_ban_bat_bien(q, out, "G0", 1, bam)


def test_khong_luu_noi_dung_chua_tung_duoc_khoa(repo):
    q, out = _q(repo), repo / "exports" / ST
    with pytest.raises(ValueError, match="chưa từng được khoá"):
        K.luu_ban_bat_bien(q, out, "G0", 1, "0" * 16)
    assert not K.thu_muc_ban_luu(q, "G0", 1).exists()


def test_so_cu_chua_co_phien_ban_thi_vang_roi_luu_tru_chuyen_so(repo):
    q, out = _q(repo), repo / "exports" / ST
    _so_cu(q, out)
    kq = K.kiem(q, out)
    assert kq["do"] == [] and any("chưa có bản lưu bất biến" in x for x in kq["vang"])
    thu = K.luu_tru(q, out, TN, ghi=False)
    assert thu["viec"] and not K.thu_muc_ban_luu(q, "G0", 1).exists()
    K.luu_tru(q, out, TN, ghi=True)
    e = K.doc_so(q)["cong"]["G0"]
    assert e["phien_ban_hien_hanh"] == 1 and e["phien_ban"][0]["nguon"] == "tep_lam_viec"
    assert any(s["loai"] == "LUU_TRU_PHIEN_BAN" for s in V.doc(q))
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == []


def test_so_cu_mo_phien_ban_moi_tu_luu_v1_truoc(repo):
    q, out = _q(repo), repo / "exports" / ST
    _so_cu(q, out)
    kq = K.mo(q, "G0", _capa(q), TN, "sửa PICO")
    assert kq["ban_nhap"] == 2
    assert (K.thu_muc_ban_luu(q, "G0", 1) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_GOC
    loai = [s["loai"] for s in V.doc(q)]
    assert loai.index("LUU_TRU_PHIEN_BAN") < len(loai) - 1 and loai[-1] == "MO_KHOA"


def test_so_cu_khong_giu_duoc_phien_ban_cu_thi_khong_mo_phien_ban_moi(repo):
    q, out = _q(repo), repo / "exports" / ST
    _so_cu(q, out)
    _ghi(out / "G0_A1_PICO.md", PICO_MOI)  # nội dung lệch dấu khoá, không có git để tìm bản cũ
    assert K.luu_tru(q, out, TN, ghi=True)["khong_duoc"]
    ma = _capa(q)
    with pytest.raises(ValueError, match="không mở phiên bản mới khi chưa giữ được phiên bản cũ"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    assert not K.thu_muc_ban_luu(q, "G0", 1).exists()


# ── sổ cũ + nội dung đã đổi: phiên bản đang khoá lấy lại từ LỊCH SỬ GIT (đúng ca C1a sau khi gộp #496) ────────────
def _git(cwd: Path, *a: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false", *a], cwd=cwd,
                   check=True, capture_output=True)


@pytest.fixture()
def repo_git(tmp_path):
    goc = tmp_path / "r"
    out = _de_tai(goc)
    _git(goc, "init", "-q")
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "-m", "v1 đã khoá")
    return goc, out


def test_luu_tru_tim_phien_ban_khoa_trong_git_khi_noi_dung_da_doi(repo_git):
    goc, out = repo_git
    q = _q(goc)
    bam = _so_cu(q, out)
    _ghi(out / "G0_A1_PICO.md", PICO_MOI)
    _git(goc, "add", "exports/" + ST + "/G0_A1_PICO.md")
    _git(goc, "commit", "-q", "-m", "nội dung mới")
    K.luu_tru(q, out, TN, ghi=True)
    v1 = K.doc_so(q)["cong"]["G0"]["phien_ban"][0]
    assert v1["nguon"].startswith("git:") and v1["bam"] == bam
    assert (K.thu_muc_ban_luu(q, "G0", 1) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_GOC
    assert K.kiem_phien_ban(q, "G0", K.doc_so(q)["cong"]["G0"]) == ([], [])


def test_so_cu_dang_mo_boi_capa_khoa_lai_van_giu_v1_tu_git(repo_git):
    goc, out = repo_git
    q = _q(goc)
    ma = _capa(q)
    _so_cu(q, out, mo_boi=ma)
    _ghi(out / "G0_A1_PICO.md", PICO_MOI)
    _git(goc, "add", "-A", "exports/" + ST + "/G0_A1_PICO.md")
    _git(goc, "commit", "-q", "-m", "sửa trong CAPA")
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    e = K.doc_so(q)["cong"]["G0"]
    v1, v2 = e["phien_ban"]
    assert v1["nguon"].startswith("git:") and v1["trang_thai"] == K.DA_BI_THAY_THE
    assert v2["trang_thai"] == K.HIEN_HANH and v2["capa"] == ma and e["phien_ban_hien_hanh"] == 2
    assert (K.thu_muc_ban_luu(q, "G0", 1) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_GOC
    assert (K.thu_muc_ban_luu(q, "G0", 2) / "G0_A1_PICO.md").read_text(encoding="utf-8") == PICO_MOI
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == []


@pytest.mark.parametrize("ct", ["5812345678901234567890123456789012345623",   # toàn chữ số — ca từng làm CI đỏ
                                "5812345678231a2b3c4d5e6f708192a3b4c5d6e7f8"])  # 12 ký tự đầu toàn số, có a–f sau
def test_nguon_git_khong_bi_chot_pii_nham_la_so_can_cuoc(ct):
    """CI PR #613 (11/12/2026): nguồn «git:» + 12 ký tự đầu của commit tình cờ toàn chữ số ⇒ chốt PII của sổ đọc thành
    số căn cước 12 số, từ chối ghi sự kiện lưu trữ. Chuỗi nguồn phải là TRỌN mã băm và qua được đúng chốt của sổ."""
    ng = K.nguon_git(ct)
    assert ng == "git:" + ct
    ly_do = f"G0: chuyển sổ sang phiên bản — lưu bản bất biến v1 của phiên bản đang khoá (nguồn {ng})"
    assert Q.quet_pii(ly_do, {"phien_ban": 1, "nguon": ng}) == []
    # đối chứng: dạng cũ (12 ký tự đầu) đúng là bị chốt bắt — phép thử chạm đúng nhánh lỗi
    assert Q.quet_pii(f"(nguồn git:{ct[:12]})") != []
