# -*- coding: utf-8 -*-
"""KIỂM CHỨNG HỆ THỐNG (Validation Framework) — `tools/kiem_chung_he_thong.py` (03/12/2026).

Bác sĩ 03/12/2026: «Hãy tiếp tục hoàn thiện cho hệ thống giúp tôi với các vấn đề Validation Framework (kiểm chứng hệ
thống), Meta-Governance (giám sát Agent), và Regulatory Layer (gắn chặt với các chuẩn quốc tế).»

Test khoá:
  • CẤU HÌNH THẬT: mọi yêu cầu R của hiến chương có test + đột biến; mã đột biến có trong sổ; đoạn «cu» còn đúng MỘT
    lần trong mã (sổ lệch mã ⇒ đỏ ngay ở đây, không đợi lượt đột biến định kỳ);
  • cấu trúc: thiếu mục · mã đột biến lạ · «cu» không còn trong mã · test của đột biến không nằm trong test khai ⇒
    THIẾU PHÉP KIỂM, mã 1;
  • ⚪ không bao giờ xanh: chưa có bản ghi · đổi tệp (dấu vân tay blob HEAD) · thay đổi chưa commit · quá hạn ·
    thiếu repo gốc ⇒ mã 2, không bao giờ 0;
  • chạy: đột biến sống sót / test đỏ ⇒ HỎNG; nền đỏ / không tạo được worktree tạm ⇒ chưa đo được; test chạy trên
    worktree TẠM, không trên cây đang làm; bản ghi lượt chạy đọc lại ⇒ ĐẠT;
  • hợp đồng mã thoát CLI ↔ `ma_thoat` trong JSON.
Ngoại tuyến (git giả, bộ chạy giả). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import governor_nghien_cuu as G  # noqa: E402
import kiem_chung_he_thong as KC  # noqa: E402

LUC = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone.utc)


# ───────────────────────────────────────────────────────────────────────────── CẤU HÌNH THẬT
def test_cau_hinh_that_phu_moi_yeu_cau_va_khop_so_dot_bien():
    ch, yc, so = KC.doc_nguon(KC.REPO)
    assert isinstance(ch, dict) and isinstance(yc, list) and isinstance(so, dict)
    ma_r = {r["ma"] for r in yc}
    assert set(ch["yeu_cau"]) == ma_r, "mỗi yêu cầu của hiến chương phải có đúng một mục kiểm chứng"
    loi, thieu, khong_do = KC.kiem_cau_truc(ch, yc, so, KC.REPO, G.goc_ebm())
    assert loi == []
    assert {r: v for r, v in thieu.items() if v} == {}
    for r, e in ch["yeu_cau"].items():
        assert e.get("dot_bien") or e.get("dot_bien_goc"), r
        # Phần «chưa đo được» chỉ được phép do VẮNG repo gốc — và chỉ ở yêu cầu có phần repo gốc.
        if khong_do.get(r):
            assert e.get("test_goc") or e.get("dot_bien_goc"), r


def test_ba_lop_he_thong_co_yeu_cau_rieng_trong_cau_hinh():
    ch, _, so = KC.doc_nguon(KC.REPO)
    for r, tep in (("R-22", "tools/kiem_chung_he_thong.py"), ("R-23", "tools/giam_sat_agent.py"),
                   ("R-24", "tools/lop_quy_chuan.py")):
        e = ch["yeu_cau"][r]
        dich = [so[m]["tep"] for m in e["dot_bien"]]
        # ≥ 5 đột biến nhắm chính công cụ của lớp; phần còn lại chỉ được nhắm chỗ governor gom kết quả ba lớp.
        assert dich.count(tep) >= 5, r
        assert set(dich) <= {tep, "tools/governor_nghien_cuu.py"}, r
        assert "tests/test_governor_lop_he_20261203.py" in e["test"], r


# ───────────────────────────────────────────────────────────────────────────── đồ gá repo giả
class GitGia:
    """git giả: `ls-tree` trả blob theo bảng; `status --porcelain` trả tệp «bẩn»."""

    def __init__(self, blob=None, ban=()):
        self.blob = dict(blob or {})
        self.ban = set(ban)
        self.goi = []

    def __call__(self, thu_muc, args):
        self.goi.append((str(thu_muc), list(args)))
        ds = args[args.index("--") + 1:] if "--" in args else []
        if args[0] == "ls-tree":
            return 0, "".join(f"100644 blob {self.blob.get(p, 'a' * 40)}\t{p}\n" for p in ds)
        if args[0] == "status":
            return 0, "".join(f" M {p}\n" for p in ds if p in self.ban)
        return 1, ""


def _repo(tmp_path, *, them_r2=False, cau_hinh=None):
    repo = tmp_path / "yk"
    (repo / "config").mkdir(parents=True)
    (repo / "tools").mkdir()
    (repo / "tests").mkdir()
    (repo / "tools" / "cong_cu.py").write_text("def f():\n    return 1\n", encoding="utf-8", newline="\n")
    (repo / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8", newline="\n")
    yc = [{"ma": "R-01", "do_bang": ["tools/cong_cu.py"]}]
    e = {"R-01": {"test": ["tests/test_a.py"], "dot_bien": ["KC-1"]}}
    if them_r2:
        yc.append({"ma": "R-02", "do_bang": ["../tools/goc.py"]})
        e["R-02"] = {"test_goc": ["tools/test_goc.py"],
                     "dot_bien_goc": [{"ma": "KG-1", "tep": "tools/goc.py", "cu": "x = 1", "moi": "x = 0",
                                       "test": "tools/test_goc.py"}]}
    (repo / "config" / "research_governor.json").write_text(json.dumps({"yeu_cau": yc}), encoding="utf-8", newline="\n")
    (repo / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": [
        {"ma": "KC-1", "chot": "R-01", "tep": "tools/cong_cu.py", "cu": "return 1", "moi": "return 0",
         "test": "tests/test_a.py"}]}), encoding="utf-8", newline="\n")
    ch = cau_hinh if cau_hinh is not None else {"schema": KC.SCHEMA, "han_ngay": 30, "yeu_cau": e}
    (repo / "config" / "kiem_chung_he_thong.json").write_text(json.dumps(ch), encoding="utf-8", newline="\n")
    return repo


def _goc(tmp_path):
    goc = tmp_path / "goc"
    (goc / "tools").mkdir(parents=True)
    (goc / "tools" / "goc.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    (goc / "tools" / "test_goc.py").write_text("def test_g():\n    pass\n", encoding="utf-8", newline="\n")
    return goc


def _ban_ghi(repo, goc, git, r="R-01", ket=KC.DAT, luc=LUC):
    ch, yc, so = KC.doc_nguon(repo)
    rr = next(x for x in yc if x["ma"] == r)
    yk, gp = KC.tep_lien_quan(rr, ch["yeu_cau"][r], so)
    return {"luc": luc.isoformat(), "yeu_cau": {r: {"ket": ket, "chi_tiet": ["đột biến SỐNG SÓT: KC-1"] if ket ==
                                                    KC.HONG else [], "luc": luc.isoformat(),
                                                    "van_tay": KC.van_tay(repo, goc, yk, gp, git),
                                                    "so_test": 1, "so_dot_bien": 1}}}


def _tt(kq, r="R-01"):
    return next(x for x in kq["yeu_cau"] if x["ma"] == r)


KHONG_GOC = Path("/khong-co-repo-goc-nay")


# ───────────────────────────────────────────────────────────────────────────── cấu trúc ⇒ THIẾU PHÉP KIỂM
def test_yeu_cau_chua_khai_phep_kiem_la_thieu_ma_1(tmp_path):
    repo = _repo(tmp_path, cau_hinh={"schema": KC.SCHEMA, "yeu_cau": {}})
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.THIEU and kq["ma_thoat"] == 1


def test_cau_hinh_sai_schema_la_loi_chung_ma_1(tmp_path):
    repo = _repo(tmp_path, cau_hinh={"schema": "khac", "yeu_cau": {}})
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert kq["loi_chung"] and kq["ma_thoat"] == 1
    assert _tt(kq)["trang_thai"] == KC.THIEU  # không sập, không bao giờ xanh
    lanh = _repo(tmp_path / "b")
    assert KC.danh_gia(lanh, KHONG_GOC, git=GitGia(), bay_gio=LUC)["ma_thoat"] == 2  # đối chứng: chưa kiểm
    (lanh / "config" / "dot_bien_dinh_ky.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    kq = KC.danh_gia(lanh, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert any("sổ đột biến" in x for x in kq["loi_chung"]) and kq["ma_thoat"] == 1
    assert _tt(kq)["trang_thai"] == KC.THIEU


def test_ma_dot_bien_khong_co_trong_so_la_thieu(tmp_path):
    repo = _repo(tmp_path, cau_hinh={"schema": KC.SCHEMA, "yeu_cau": {
        "R-01": {"test": ["tests/test_a.py"], "dot_bien": ["KC-KHONG-CO"]}}})
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert any("không có trong sổ" in x for x in _tt(kq)["ly_do"]) and kq["ma_thoat"] == 1


def test_doan_cu_khong_con_trong_ma_la_so_lech_ma(tmp_path):
    repo = _repo(tmp_path)
    (repo / "tools" / "cong_cu.py").write_text("def f():\n    return 2\n", encoding="utf-8", newline="\n")
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.THIEU
    assert any("sổ lệch mã" in x for x in _tt(kq)["ly_do"])
    assert kq["ma_thoat"] == 1


def test_test_cua_dot_bien_phai_nam_trong_test_khai(tmp_path):
    repo = _repo(tmp_path, cau_hinh={"schema": KC.SCHEMA, "yeu_cau": {
        "R-01": {"test": ["tests/test_khac.py"], "dot_bien": ["KC-1"]}}})
    (repo / "tests" / "test_khac.py").write_text("", encoding="utf-8", newline="\n")
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert any("không nằm trong test khai" in x for x in _tt(kq)["ly_do"])


def _doi_dich(repo, dich, dich_goc=None):
    """Đổi đích của mã đột biến trong repo tạm: `dich` cho sổ của repo này, `dich_goc` cho mã khai kèm của repo gốc."""
    tep = repo / "config" / "dot_bien_dinh_ky.json"
    so = json.loads(tep.read_text(encoding="utf-8"))
    so["dot_bien"][0]["test"] = dich
    tep.write_text(json.dumps(so), encoding="utf-8", newline="\n")
    if dich_goc is not None:
        ch_tep = repo / "config" / "kiem_chung_he_thong.json"
        ch = json.loads(ch_tep.read_text(encoding="utf-8"))
        ch["yeu_cau"]["R-02"]["dot_bien_goc"][0]["test"] = dich_goc
        ch_tep.write_text(json.dumps(ch), encoding="utf-8", newline="\n")


def test_dich_la_mot_phep_thu_cua_tep_da_khai_thi_hop_le(tmp_path):
    """26/12/2026: 238 mã của chín tệp chậm trỏ thẳng vào phép thử bắt nó («tệp::phép thử»). Phép thử nằm trong tệp đã
    khai thì vẫn là phép kiểm của yêu cầu đó, ở cả hai repo; vân tay vẫn tính theo TỆP (git không có blob phép thử)."""
    repo, goc = _repo(tmp_path, them_r2=True), _goc(tmp_path)
    _doi_dich(repo, "tests/test_a.py::test_a", "tools/test_goc.py::test_g")
    ch, yc, so = KC.doc_nguon(repo)
    loi, thieu, khong_do = KC.kiem_cau_truc(ch, yc, so, repo, goc)
    assert loi == [] and thieu == {"R-01": [], "R-02": []} and not any(khong_do.values())
    assert KC.tep_lien_quan(yc[0], ch["yeu_cau"]["R-01"], so)[0] == {"tests/test_a.py", "tools/cong_cu.py"}
    assert KC.tep_lien_quan(yc[1], ch["yeu_cau"]["R-02"], so)[1] == {"tools/test_goc.py", "tools/goc.py"}


def test_dich_la_phep_thu_cua_tep_khac_van_bao(tmp_path):
    """Trỏ vào phép thử của tệp KHÔNG khai thì vẫn là đo lệch chỗ, ở cả hai repo."""
    repo, goc = _repo(tmp_path, them_r2=True), _goc(tmp_path)
    _doi_dich(repo, "tests/test_khac.py::test_a", "tools/test_khac.py::test_g")
    ch, yc, so = KC.doc_nguon(repo)
    _, thieu, _ = KC.kiem_cau_truc(ch, yc, so, repo, goc)
    assert any("KC-1: test của đột biến (tests/test_khac.py::test_a) không nằm trong test khai" in x
               for x in thieu["R-01"])
    assert any("KG-1: test của đột biến không nằm trong test_goc" in x for x in thieu["R-02"])


def test_khong_co_dot_bien_la_thieu(tmp_path):
    repo = _repo(tmp_path, cau_hinh={"schema": KC.SCHEMA, "yeu_cau": {"R-01": {"test": ["tests/test_a.py"]}}})
    kq = KC.danh_gia(repo, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert any("không có đột biến" in x for x in _tt(kq)["ly_do"]) and kq["ma_thoat"] == 1


# ───────────────────────────────────────────────────────────────────────────── ⚪ KHÔNG BAO GIỜ XANH
def test_chua_co_ban_ghi_la_chua_kiem_ma_2(tmp_path):
    kq = KC.danh_gia(_repo(tmp_path), KHONG_GOC, git=GitGia(), bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.CHUA_KIEM
    assert _tt(kq)["lenh"] == KC.LENH_CHAY
    assert kq["ma_thoat"] == 2


def test_ban_ghi_dung_van_tay_trong_han_la_dat_ma_0(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=_ban_ghi(repo, KHONG_GOC, git), git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.DAT and kq["ma_thoat"] == 0


def test_doi_tep_lam_doi_van_tay_can_kiem_lai(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    bg = _ban_ghi(repo, KHONG_GOC, git)
    git.blob["tools/cong_cu.py"] = "b" * 40  # chốt đã commit lại khác ⇒ kết quả cũ không còn nói về mã hiện hành
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.CAN_KIEM_LAI and kq["ma_thoat"] == 2


def test_van_tay_gom_ca_cong_cu_do_cua_yeu_cau(tmp_path):
    repo = _repo(tmp_path)
    ch, yc, so = KC.doc_nguon(repo)
    yk, gp = KC.tep_lien_quan(yc[0], ch["yeu_cau"]["R-01"], so)
    assert yk == {"tests/test_a.py", "tools/cong_cu.py"} and gp == set()
    yk2, gp2 = KC.tep_lien_quan({"ma": "R-09", "do_bang": ["tools/x.py", "../tools/y.py"]}, {"test": ["t.py"]}, so)
    assert yk2 == {"t.py", "tools/x.py"} and gp2 == {"tools/y.py"}


def test_thay_doi_chua_commit_can_kiem_lai(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    bg = _ban_ghi(repo, KHONG_GOC, git)
    git.ban.add("tests/test_a.py")
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.CAN_KIEM_LAI
    assert any("chưa commit" in x for x in _tt(kq)["ly_do"]) and kq["ma_thoat"] == 2


def test_ban_ghi_qua_han_can_kiem_lai(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    bg = _ban_ghi(repo, KHONG_GOC, git, luc=LUC - dt.timedelta(days=31))
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.CAN_KIEM_LAI and kq["ma_thoat"] == 2
    bg = _ban_ghi(repo, KHONG_GOC, git, luc=LUC - dt.timedelta(days=29))
    assert KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC)["ma_thoat"] == 0


def test_ban_ghi_hong_la_hong_ma_1(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=_ban_ghi(repo, KHONG_GOC, git, ket=KC.HONG), git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.HONG and kq["ma_thoat"] == 1


def test_thieu_repo_goc_la_chua_do_duoc_khong_phai_dat(tmp_path):
    repo, git = _repo(tmp_path, them_r2=True), GitGia()
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=_ban_ghi(repo, KHONG_GOC, git), git=git, bay_gio=LUC)
    assert _tt(kq, "R-02")["trang_thai"] == KC.KHONG_DO and kq["ma_thoat"] == 2
    goc = _goc(tmp_path)
    kq = KC.danh_gia(repo, goc, git=git, bay_gio=LUC)
    assert _tt(kq, "R-02")["trang_thai"] == KC.CHUA_KIEM


def test_khong_doc_duoc_head_la_khong_do(tmp_path):
    repo = _repo(tmp_path)
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=None, git=lambda t, a: (128, ""), bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.KHONG_DO and kq["ma_thoat"] == 2


# ───────────────────────────────────────────────────────────────────────────── CHẠY test + đột biến
class Ban:
    """Bộ đồ chạy giả: ghi nơi chạy test; mã test và kết quả đột biến theo bảng."""

    def __init__(self, tmp_path, rc=None, dot_bien="bat_duoc", tao_duoc=True):
        self.cho = tmp_path / "ban-tam"
        self.rc = rc or {}
        self.kq = dot_bien
        self.tao_duoc = tao_duoc
        self.chay_o, self.xoa_o, self.thu_o = [], [], []

    def tao(self, repo):
        return self.cho if self.tao_duoc else None

    def chay_test(self, ban, test):
        self.chay_o.append(ban)
        return self.rc.get(test, 0)

    def thu(self, ban, m):
        self.thu_o.append((ban, m["ma"]))
        return {"ma": m["ma"], "ket_qua": self.kq}

    def xoa(self, repo, ban):
        self.xoa_o.append(ban)


def _chay(repo, b, git=None, goc=KHONG_GOC):
    return KC.chay(None, repo, goc, tao=b.tao, chay_test=b.chay_test, thu=b.thu, xoa=b.xoa, git=git or GitGia(),
                   bay_gio=LUC)


def test_chay_dat_chi_tren_worktree_tam_va_doc_lai_la_dat(tmp_path):
    repo, b, git = _repo(tmp_path), Ban(tmp_path), GitGia()
    moi = _chay(repo, b, git)
    assert moi["yeu_cau"]["R-01"]["ket"] == KC.DAT
    assert b.chay_o and all(x == b.cho for x in b.chay_o), "test phải chạy trên worktree tạm, không trên cây làm"
    assert b.thu_o == [(b.cho, "KC-1")] and b.xoa_o == [b.cho]
    tep = tmp_path / "state" / "kq.json"
    KC.gop_ghi(moi, tep)
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=G._doc_json(tep), git=git, bay_gio=LUC)
    assert _tt(kq)["trang_thai"] == KC.DAT and kq["ma_thoat"] == 0


def test_chay_dot_bien_song_sot_la_hong(tmp_path):
    moi = _chay(_repo(tmp_path), Ban(tmp_path, dot_bien="song_sot"))
    x = moi["yeu_cau"]["R-01"]
    assert x["ket"] == KC.HONG and any("SỐNG SÓT" in c for c in x["chi_tiet"])


def test_chay_test_do_la_hong(tmp_path):
    moi = _chay(_repo(tmp_path), Ban(tmp_path, rc={"tests/test_a.py": 1}))
    x = moi["yeu_cau"]["R-01"]
    assert x["ket"] == KC.HONG and any("test đỏ" in c for c in x["chi_tiet"])


def test_chay_nen_do_thi_dot_bien_khong_do_duoc_khong_phai_bat_duoc(tmp_path):
    b = Ban(tmp_path, rc={"tests/test_a.py": 1})
    moi = _chay(_repo(tmp_path), b)
    assert b.thu_o == [], "nền đỏ thì không thử đột biến (đỏ sẵn ≠ bắt được)"
    assert any("không đo được" in c for c in moi["yeu_cau"]["R-01"]["chi_tiet"])


def test_chay_khong_tao_duoc_worktree_la_khong_do(tmp_path):
    moi = _chay(_repo(tmp_path), Ban(tmp_path, tao_duoc=False))
    assert moi["yeu_cau"]["R-01"]["ket"] == KC.KHONG_DO


def test_chay_thieu_goc_ghi_khong_do_khong_chay(tmp_path):
    b = Ban(tmp_path)
    moi = _chay(_repo(tmp_path, them_r2=True), b)
    assert moi["yeu_cau"]["R-02"]["ket"] == KC.KHONG_DO and moi["yeu_cau"]["R-01"]["ket"] == KC.DAT


def test_gop_ghi_giu_ban_ghi_cu_cua_yeu_cau_khong_chay_lai(tmp_path):
    tep = tmp_path / "kq.json"
    KC.gop_ghi({"luc": "a", "yeu_cau": {"R-01": {"ket": KC.DAT}}}, tep)
    KC.gop_ghi({"luc": "b", "yeu_cau": {"R-02": {"ket": KC.HONG}}}, tep)
    d = G._doc_json(tep)
    assert set(d["yeu_cau"]) == {"R-01", "R-02"} and d["luc"] == "b"


# ───────────────────────────────────────────────────────────────────────────── HỢP ĐỒNG MÃ THOÁT
@pytest.mark.parametrize("ma", [0, 1, 2])
def test_main_ma_thoat_khop_json(monkeypatch, capsys, ma):
    kq = {"schema": KC.SCHEMA_KQ, "luc": "x", "loi_chung": [], "yeu_cau": [], "tong": {}, "ma_thoat": ma}
    monkeypatch.setattr(KC, "danh_gia", lambda **kw: kq)
    assert KC.main(["kiem", "--json"]) == ma
    assert json.loads(capsys.readouterr().out)["ma_thoat"] == ma


def test_bao_cao_khong_in_xanh_cho_muc_chua_kiem(tmp_path):
    kq = KC.danh_gia(_repo(tmp_path), KHONG_GOC, git=GitGia(), bay_gio=LUC)
    md = KC.bao_cao_md(kq)
    assert "⚪ chưa kiểm" in md and "| R-01 | 🟢" not in md
