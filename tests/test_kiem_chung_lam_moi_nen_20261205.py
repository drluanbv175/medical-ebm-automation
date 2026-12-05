# -*- coding: utf-8 -*-
"""KIỂM CHỨNG HỆ THỐNG TỰ LÀM MỚI Ở NỀN — `kiem_chung_he_thong.py lam-moi-nen` (05/12/2026, kiểm toán hệ nghiên cứu M5).

Đo 04/12/2026: lượt Governor có 16/28 yêu cầu R ⚪ «cần kiểm lại»; chạy lại `chay` 05/12 thì 28/28 ĐẠT — ⚪ chỉ vì bản
ghi CŨ, không có lượt nào tự chạy lại, nên bác sĩ không phân biệt được «cũ» với «hỏng».

Test khoá:
  • `danh_gia` gắn `lam_moi` đúng nhánh: chưa kiểm · đổi tệp · quá hạn · lượt trước không đo được ⇒ có lý do; thay đổi
    CHƯA COMMIT, hỏng, đạt, thiếu phép kiểm, vắng repo gốc ⇒ None (chạy lại vẫn ra đúng trạng thái đó);
  • `chon_lam_moi` (thuần): «thử lại» có nghỉ; lỗi chung ⇒ rỗng;
  • `lam_moi_nen`: chỉ chạy yêu cầu được chọn; khoá máy chống chạy chồng (lượt khác giữ ⇒ BAN, KHÔNG gỡ khoá của
    người khác; khoá mồ côi ⇒ gỡ rồi lấy; lỗi giữa chừng ⇒ vẫn trả khoá); cấu hình hỏng ⇒ LOI, không ghi gì;
  • trọn vòng với `danh_gia` + `chay` thật (git/bộ chạy giả): sau một lượt nền, `danh_gia` ra ĐẠT;
  • CLI: mã thoát theo kết; `kiem --json` có `dang_lam_moi_nen` khi khoá còn hiệu lực;
  • nơi ĐỌC: Governor ⑬ nói «đang đo lại ở nền» khi có khoá, giữ nguyên dòng ⚪ khi không.
Ngoại tuyến (git giả, bộ chạy giả, khoá trong thư mục tạm). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import kiem_chung_he_thong as KC  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j  # noqa: E402

LUC = dt.datetime(2026, 12, 5, 8, 30, tzinfo=dt.timezone.utc)
KHONG_GOC = Path("/khong-co-repo-goc-nay")


# ───────────────────────────────────────────────────────────────────────────── đồ gá (giống test 03/12)
class GitGia:
    def __init__(self, blob=None, ban=()):
        self.blob = dict(blob or {})
        self.ban = set(ban)

    def __call__(self, thu_muc, args):
        ds = args[args.index("--") + 1:] if "--" in args else []
        if args[0] == "ls-tree":
            return 0, "".join(f"100644 blob {self.blob.get(p, 'a' * 40)}\t{p}\n" for p in ds)
        if args[0] == "status":
            return 0, "".join(f" M {p}\n" for p in ds if p in self.ban)
        return 1, ""


def _repo(tmp_path, *, them_r2=False):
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
    (repo / "config" / "research_governor.json").write_text(json.dumps({"yeu_cau": yc}), encoding="utf-8",
                                                            newline="\n")
    (repo / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": [
        {"ma": "KC-1", "chot": "R-01", "tep": "tools/cong_cu.py", "cu": "return 1", "moi": "return 0",
         "test": "tests/test_a.py"}]}), encoding="utf-8", newline="\n")
    (repo / "config" / "kiem_chung_he_thong.json").write_text(json.dumps(
        {"schema": KC.SCHEMA, "han_ngay": 30, "yeu_cau": e}), encoding="utf-8", newline="\n")
    return repo


def _ban_ghi(repo, git, ket=KC.DAT, luc=LUC):
    ch, yc, so = KC.doc_nguon(repo)
    yk, gp = KC.tep_lien_quan(yc[0], ch["yeu_cau"]["R-01"], so)
    return {"luc": luc.isoformat(), "yeu_cau": {"R-01": {
        "ket": ket, "chi_tiet": [], "luc": luc.isoformat(), "van_tay": KC.van_tay(repo, KHONG_GOC, yk, gp, git),
        "so_test": 1, "so_dot_bien": 1}}}


def _r01(kq):
    return next(x for x in kq["yeu_cau"] if x["ma"] == "R-01")


# ───────────────────────────────────────────────────────────────────────────── danh_gia: lý do làm mới
def test_chua_kiem_doi_tep_qua_han_thu_lai_co_ly_do_lam_moi(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    assert _r01(KC.danh_gia(repo, KHONG_GOC, git=git, bay_gio=LUC))["lam_moi"] == KC.LAM_MOI_CHUA_KIEM
    bg = _ban_ghi(repo, git)
    git.blob["tools/cong_cu.py"] = "b" * 40
    assert _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC))["lam_moi"] == KC.LAM_MOI_DOI_TEP
    git = GitGia()
    cu = _ban_ghi(repo, git, luc=LUC - dt.timedelta(days=40))
    x = _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=cu, git=git, bay_gio=LUC))
    assert (x["trang_thai"], x["lam_moi"]) == (KC.CAN_KIEM_LAI, KC.LAM_MOI_QUA_HAN)
    x = _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=_ban_ghi(repo, git, ket=KC.KHONG_DO), git=git, bay_gio=LUC))
    assert (x["trang_thai"], x["lam_moi"]) == (KC.KHONG_DO, KC.LAM_MOI_THU_LAI)


def test_chua_commit_hong_dat_thieu_vang_goc_khong_lam_moi(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    bg = _ban_ghi(repo, git)
    x = _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=GitGia(ban={"tools/cong_cu.py"}), bay_gio=LUC))
    assert x["trang_thai"] == KC.CAN_KIEM_LAI and x["lam_moi"] is None  # chạy lại trên HEAD vẫn «chưa commit»
    x = _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=_ban_ghi(repo, git, ket=KC.HONG), git=git, bay_gio=LUC))
    assert x["trang_thai"] == KC.HONG and x["lam_moi"] is None  # sửa test tại nguồn ⇒ đổi tệp ⇒ tự đo lại
    x = _r01(KC.danh_gia(repo, KHONG_GOC, ket_qua=bg, git=git, bay_gio=LUC))
    assert x["trang_thai"] == KC.DAT and x["lam_moi"] is None
    r2 = _repo(tmp_path / "b", them_r2=True)
    kq = KC.danh_gia(r2, KHONG_GOC, git=GitGia(), bay_gio=LUC)
    x2 = next(x for x in kq["yeu_cau"] if x["ma"] == "R-02")
    assert x2["trang_thai"] == KC.KHONG_DO and x2["lam_moi"] is None  # vắng repo gốc: chạy lại không giúp
    (repo / "tools" / "cong_cu.py").write_text("def f():\n    return 2\n", encoding="utf-8", newline="\n")
    x = _r01(KC.danh_gia(repo, KHONG_GOC, git=git, bay_gio=LUC))
    assert x["trang_thai"] == KC.THIEU and x["lam_moi"] is None


# ───────────────────────────────────────────────────────────────────────────── chon_lam_moi (thuần)
def _kq(*muc, loi=()):
    return {"loi_chung": list(loi), "yeu_cau": [{"ma": m, "lam_moi": ly} for m, ly in muc]}


def test_chon_lam_moi_lay_moi_ly_do_tru_thu_lai_con_nghi():
    kq = _kq(("R-01", KC.LAM_MOI_CHUA_KIEM), ("R-02", KC.LAM_MOI_DOI_TEP), ("R-03", KC.LAM_MOI_QUA_HAN),
             ("R-04", None), ("R-05", KC.LAM_MOI_THU_LAI), ("R-06", KC.LAM_MOI_THU_LAI))
    cu = {"yeu_cau": {"R-05": {"luc": (LUC - dt.timedelta(minutes=20)).isoformat()},
                      "R-06": {"luc": (LUC - dt.timedelta(minutes=90)).isoformat()}}}
    assert KC.chon_lam_moi(kq, cu, LUC) == ["R-01", "R-02", "R-03", "R-06"]
    assert KC.chon_lam_moi(kq, cu, LUC, nghi_phut=10) == ["R-01", "R-02", "R-03", "R-05", "R-06"]
    assert KC.chon_lam_moi(kq, None, LUC) == ["R-01", "R-02", "R-03", "R-05", "R-06"]  # không có bản ghi ⇒ thử


def test_chon_lam_moi_loi_chung_hoac_dau_vao_hong_la_rong():
    assert KC.chon_lam_moi(_kq(("R-01", KC.LAM_MOI_CHUA_KIEM), loi=["cấu hình hỏng"]), None, LUC) == []
    assert KC.chon_lam_moi(None, None, LUC) == []  # type: ignore[arg-type]
    assert KC.chon_lam_moi({"yeu_cau": ["rác", {"ma": "R-01"}]}, None, LUC) == []


# ───────────────────────────────────────────────────────────────────────────── lam_moi_nen: khoá + chạy
class Ghi:
    def __init__(self):
        self.goi = []

    def __call__(self, moi, tep):
        self.goi.append((moi, tep))
        return tep


def _lm(tmp_path, kq, moi=None, **kw):
    da_chay = []

    def chay_fn(chon, repo, goc):
        da_chay.append(list(chon))
        if isinstance(moi, Exception):
            raise moi
        return moi if moi is not None else {"loi_chung": [], "yeu_cau": {r: {"ket": KC.DAT} for r in chon}}

    ghi = Ghi()
    r = KC.lam_moi_nen(tmp_path / "yk", KHONG_GOC, tep_kq=tmp_path / "kq.json", khoa=tmp_path / "k" / KC.TEN_KHOA,
                       danh_gia_fn=lambda repo, goc, ket_qua, bay_gio: kq, chay_fn=chay_fn, ghi_fn=ghi,
                       bay_gio=kw.get("bay_gio", LUC))
    return r, da_chay, ghi


def test_lam_moi_nen_chi_chay_yeu_cau_duoc_chon_roi_ghi_va_tra_khoa(tmp_path):
    r, da_chay, ghi = _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_DOI_TEP), ("R-02", None), ("R-03", KC.LAM_MOI_QUA_HAN)))
    assert r["ket"] == "DA_DO" and r["chon"] == ["R-01", "R-03"] and da_chay == [["R-01", "R-03"]]
    assert len(ghi.goi) == 1 and ghi.goi[0][1] == tmp_path / "kq.json"
    assert r["ket_qua"] == {"R-01": KC.DAT, "R-03": KC.DAT}
    assert not (tmp_path / "k" / KC.TEN_KHOA).exists()


def test_khong_co_gi_cu_thi_khong_chay(tmp_path):
    r, da_chay, ghi = _lm(tmp_path, _kq(("R-01", None)))
    assert r["ket"] == "KHONG_CAN" and da_chay == [] and ghi.goi == []


def test_luot_khac_giu_khoa_thi_ban_va_khong_go_khoa_cua_nguoi_khac(tmp_path):
    k = tmp_path / "k" / KC.TEN_KHOA
    k.parent.mkdir(parents=True)
    k.write_text("999 lượt khác\n", encoding="utf-8", newline="\n")
    os.utime(k, (LUC.timestamp() - 60, LUC.timestamp() - 60))
    r, da_chay, ghi = _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_CHUA_KIEM)))
    assert r["ket"] == "BAN" and da_chay == [] and ghi.goi == []
    assert k.read_text(encoding="utf-8") == "999 lượt khác\n"  # khoá của lượt kia còn nguyên


def test_khoa_mo_coi_bi_go_roi_lay(tmp_path):
    k = tmp_path / "k" / KC.TEN_KHOA
    k.parent.mkdir(parents=True)
    k.write_text("1 chết giữa chừng\n", encoding="utf-8", newline="\n")
    cu = LUC.timestamp() - (KC.KHOA_HET_HAN_PHUT + 5) * 60
    os.utime(k, (cu, cu))
    r, da_chay, _ = _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_CHUA_KIEM)))
    assert r["ket"] == "DA_DO" and da_chay == [["R-01"]] and not k.exists()


def test_cau_hinh_hong_hoac_chay_loi_chung_thi_khong_ghi(tmp_path):
    r, da_chay, ghi = _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_CHUA_KIEM), loi=["sổ đột biến hỏng"]))
    assert r["ket"] == "LOI" and da_chay == [] and ghi.goi == [] and r["loi_chung"] == ["sổ đột biến hỏng"]
    r, da_chay, ghi = _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_CHUA_KIEM)), moi={"loi_chung": ["x"], "yeu_cau": {}})
    assert r["ket"] == "LOI" and da_chay == [["R-01"]] and ghi.goi == []
    assert not (tmp_path / "k" / KC.TEN_KHOA).exists()


def test_loi_giua_chung_van_tra_khoa(tmp_path):
    with pytest.raises(RuntimeError):
        _lm(tmp_path, _kq(("R-01", KC.LAM_MOI_CHUA_KIEM)), moi=RuntimeError("worktree tạm sập"))
    assert not (tmp_path / "k" / KC.TEN_KHOA).exists()


def test_tron_vong_sau_luot_nen_danh_gia_ra_dat(tmp_path):
    repo, git = _repo(tmp_path), GitGia()
    tep_kq = tmp_path / "state" / "ket-qua.json"
    ban = tmp_path / "ban-tam"

    def chay_fn(chon, r, g):
        return KC.chay(chon, r, g, tao=lambda _r: ban, chay_test=lambda _b, _t: 0,
                       thu=lambda _b, m: {"ket_qua": "bat_duoc"}, xoa=lambda _r, _b: None, git=git, bay_gio=LUC)

    r = KC.lam_moi_nen(repo, KHONG_GOC, tep_kq=tep_kq, khoa=tmp_path / "k" / KC.TEN_KHOA,
                       danh_gia_fn=lambda rp, gc, ket_qua, bay_gio: KC.danh_gia(rp, gc, ket_qua=ket_qua, git=git,
                                                                              bay_gio=bay_gio),
                       chay_fn=chay_fn, bay_gio=LUC)
    assert r["ket"] == "DA_DO" and r["chon"] == ["R-01"]
    kq = KC.danh_gia(repo, KHONG_GOC, ket_qua=G._doc_json(tep_kq), git=git, bay_gio=LUC)
    assert _r01(kq)["trang_thai"] == KC.DAT and kq["ma_thoat"] == 0
    # lượt nền thứ hai ngay sau đó: không còn gì để đo
    r2 = KC.lam_moi_nen(repo, KHONG_GOC, tep_kq=tep_kq, khoa=tmp_path / "k" / KC.TEN_KHOA,
                        danh_gia_fn=lambda rp, gc, ket_qua, bay_gio: KC.danh_gia(rp, gc, ket_qua=ket_qua, git=git,
                                                                               bay_gio=bay_gio),
                        chay_fn=chay_fn, bay_gio=LUC)
    assert r2["ket"] == "KHONG_CAN"


# ───────────────────────────────────────────────────────────────────────────── CLI + khoá đọc từ kiem
@pytest.mark.parametrize("ket,ma", [("DA_DO", 0), ("KHONG_CAN", 0), ("BAN", 3), ("LOI", 1)])
def test_cli_lam_moi_nen_ma_thoat(monkeypatch, capsys, ket, ma):
    monkeypatch.setattr(KC, "lam_moi_nen", lambda: {"ket": ket, "chon": ["R-01"] if ket == "DA_DO" else []})
    assert KC.main(["lam-moi-nen", "--json"]) == ma
    assert json.loads(capsys.readouterr().out)["ket"] == ket


def test_kiem_json_bao_dang_lam_moi_nen_khi_khoa_con_hieu_luc(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("EBM_KHOA_DIR", str(tmp_path))
    monkeypatch.setattr(KC, "danh_gia", lambda **kw: {"yeu_cau": [], "loi_chung": [], "ma_thoat": 2})
    assert KC.main(["kiem", "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["dang_lam_moi_nen"] is None
    (tmp_path / KC.TEN_KHOA).write_text("1\n", encoding="utf-8", newline="\n")
    KC.main(["kiem", "--json"])
    assert isinstance(json.loads(capsys.readouterr().out)["dang_lam_moi_nen"], str)
    cu = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=KC.KHOA_HET_HAN_PHUT + 5)).timestamp()
    os.utime(tmp_path / KC.TEN_KHOA, (cu, cu))
    KC.main(["kiem", "--json"])
    assert json.loads(capsys.readouterr().out)["dang_lam_moi_nen"] is None  # khoá mồ côi không phải «đang đo»


def test_tep_khoa_ngoai_cay_onedrive_va_doc_bien_luc_goi(tmp_path, monkeypatch):
    monkeypatch.delenv("EBM_KHOA_DIR", raising=False)
    assert KC.tep_khoa() == Path.home() / ".claude" / "ebm-khoa" / KC.TEN_KHOA
    monkeypatch.setenv("EBM_KHOA_DIR", str(tmp_path))
    assert KC.tep_khoa() == tmp_path / KC.TEN_KHOA


# ───────────────────────────────────────────────────────────────────────────── nơi ĐỌC: Governor ⑬
def _muc_kc(nen):
    muc = [{"ma": "R-07", "trang_thai": "CAN_KIEM_LAI", "ly_do": ["tệp liên quan đã đổi từ lần kiểm trước"],
            "lenh": KC.LENH_CHAY, "lam_moi": KC.LAM_MOI_DOI_TEP}]
    return (2, _j({"yeu_cau": muc, "ma_thoat": 2, "dang_lam_moi_nen": nen}), "")


def test_governor_noi_dang_do_lai_o_nen_khi_co_khoa():
    kq = G.luot([ST], Chay(kiem_chung_he_thong_py__kiem=_muc_kc("2026-12-05T08:31:07+00:00")), bay_gio=LUC)
    kd = [x for x in kq["khong_do_chung"] if x.get("nguon") == "kiem_chung_he_thong"]
    assert len(kd) == 1 and "đang đo lại ở nền từ 08:31 UTC" in kd[0]["mo_ta"]
    assert kd[0]["lenh"] == KC.LENH_CHAY


def test_governor_khong_khoa_thi_giu_dong_khong_do_tron():
    kq = G.luot([ST], Chay(kiem_chung_he_thong_py__kiem=_muc_kc(None)), bay_gio=LUC)
    kd = [x for x in kq["khong_do_chung"] if x.get("nguon") == "kiem_chung_he_thong"]
    assert len(kd) == 1 and "đang đo lại" not in kd[0]["mo_ta"] and "R-07" in kd[0]["mo_ta"]


def test_governor_van_khong_duoc_goi_lam_moi_nen():
    with pytest.raises(PermissionError):
        G._goi(Chay(), ["kiem_chung_he_thong.py", "lam-moi-nen"], 10, [])
