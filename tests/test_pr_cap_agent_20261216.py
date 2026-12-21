# -*- coding: utf-8 -*-
"""PR CẶP AGENT — khoá hệ thống phân biệt lệch TẠM (PR cặp đang mở mang đúng byte) với lệch THẬT (16/12/2026).

Đo 16/12/2026 (yk af4f4a1b, gốc cf9a2493): gốc gộp #787/#788 trước, PR cặp y khoa #669/#670 còn chờ CI ⇒ khoá hệ thống
🔴 ở (1) GS-02, (6) 10 agent lệch byte, (9) phản chiếu — cùng màu với bản sao bị quên thật. Test khoá:
  • phân loại thuần: ba chiều chờ (gốc trước · y khoa trước · hội tụ) so bằng băm blob git; PR chạm tệp mà mang byte
    khác (xếp chồng) · không PR · PR quá 72 giờ · mốc tạo hỏng ⇒ lệch thật;
  • đo sống: không tra được GitHub ⇒ mọi tệp là lệch thật (fail-closed); không lệch ⇒ không gọi mạng;
  • khoá hệ thống: chỉ còn ⏳ ⇒ kết luận CHO_PR_CAP (mã 4), KHÔNG ghi khoá được; ⏳ + 🔴 ⇒ CHUA_DAT; ⏳ + ⚪ ⇒ CHUA_DO;
    phép đo riêng năm trục không tự khai ⏳ được;
  • GS-02 ⇒ CHO_PR_CAP không đổi mã thoát; governor gom vào `viec_cho` (không phải «trạng thái lạ»), `lop-he` giữ mã,
    lượt tuần mã 1 như trước.
Ngoại tuyến — mọi tra cứu GitHub được TIÊM. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import giam_sat_agent as GS  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import khoa_he_thong as KH  # noqa: E402
import pr_cap_agent as PC  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j  # noqa: E402
from test_khoa_he_thong_20261210 import Gia  # noqa: E402

LUC = dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc)
MOI = "2026-12-16T06:00:00Z"  # 6 giờ trước LUC
CU = "2026-12-12T00:00:00Z"  # 108 giờ trước LUC
A = "an-toan-nghien-cuu.md"
D = f"{PC.THU_MUC_AGENT}/{A}"
BG, BY, BM = "g" * 40, "y" * 40, "m" * 40  # blob nguồn gốc · bản sao y khoa · bản mới thứ ba


def _pr(so, blob, tao=MOI, nhap=False, tep=A, cham=True):
    """PR giả; `cham` = PR có THỰC SỰ đổi tệp (True ⇒ danh sách tệp đổi có tệp; False ⇒ có danh sách nhưng không có
    tệp; None ⇒ không đọc được danh sách)."""
    duong = f"{PC.THU_MUC_AGENT}/{tep}"
    ds = None if cham is None else ([duong, "khac.md"] if cham else ["tools/xuat_obsidian.py"])
    return {"so": so, "nhap": nhap, "tao_luc": tao, "url": f"u/{so}", "blob": {duong: blob}, "cham": ds}


def _pl(pr_yk=(), pr_goc=(), **kw):
    return PC.phan_loai([A], {A: BG}, {A: BY}, list(pr_yk), list(pr_goc), bay_gio=LUC, **kw)


# ═════════════════════════════════ hàm thuần ═══════════════════════════════════════════════════
def test_blob_sha_trung_git_hash_object(tmp_path):
    p = tmp_path / "x.md"
    p.write_bytes("Đồng bộ agent\n".encode("utf-8"))
    r = subprocess.run(["git", "hash-object", str(p)], capture_output=True, text=True, check=True)
    assert PC.blob_sha(p.read_bytes()) == r.stdout.strip()


@pytest.mark.parametrize("url,ky_vong", [
    ("https://github.com/drluanbv175/medical-ebm-automation.git", "drluanbv175/medical-ebm-automation"),
    ("git@github.com:drluanbv175/EBM-drluanbv175.git\n", "drluanbv175/EBM-drluanbv175"),
    ("https://gitlab.com/a/b.git", None), ("https://github.com/a", None)])
def test_slug_tu_url(url, ky_vong):
    assert PC.slug_tu_url(url) == ky_vong


def test_goc_truoc_pr_y_khoa_mang_byte_nguon_la_cho():
    kq = _pl(pr_yk=[_pr(670, BG)])
    assert kq["that"] == [] and kq["cho"][0]["chieu"] == "goc_truoc" and kq["cho"][0]["pr"] == ["y khoa #670"]
    assert kq["cho"][0]["tuoi_gio"] == 6.0


def test_y_khoa_truoc_pr_goc_mang_byte_ban_sao_la_cho():
    kq = _pl(pr_goc=[_pr(789, BY, nhap=True)])
    assert kq["that"] == [] and kq["cho"][0]["chieu"] == "y_khoa_truoc" and kq["cho"][0]["pr"] == ["gốc #789 nháp"]


def test_hoi_tu_hai_pr_cung_byte_moi_la_cho():
    kq = _pl(pr_yk=[_pr(670, BM)], pr_goc=[_pr(789, BM)])
    assert kq["that"] == [] and kq["cho"][0]["chieu"] == "hoi_tu"
    assert kq["cho"][0]["pr"] == ["y khoa #670", "gốc #789"]


def test_hoi_tu_hai_pr_khac_byte_la_lech_that():
    kq = _pl(pr_yk=[_pr(670, BM)], pr_goc=[_pr(789, "n" * 40)])
    assert kq["cho"] == [] and "PR xếp chồng" in kq["that"][0]["ly_do"]


def test_pr_xep_chong_cham_tep_mang_byte_khac_la_lech_that():
    kq = _pl(pr_yk=[_pr(669, BM), _pr(670, "n" * 40)])
    assert kq["cho"] == []
    ly = kq["that"][0]["ly_do"]
    assert "y khoa #669" in ly and "y khoa #670" in ly and "chép byte nguồn gốc" in ly


def test_khong_pr_nao_la_lech_that_kem_lenh_dong_bo():
    kq = _pl(pr_yk=[_pr(1, BY)], pr_goc=[_pr(2, None)])  # PR không chạm tệp: byte như nhánh chính / không có tệp
    assert kq["cho"] == [] and "không có PR cặp mở nào" in kq["that"][0]["ly_do"]


def test_pr_cap_qua_72_gio_khong_con_la_tam():
    kq = _pl(pr_yk=[_pr(670, BG, tao=CU)])
    assert kq["cho"] == [] and "quá hạn chờ" in kq["that"][0]["ly_do"] and "108 giờ > 72 giờ" in kq["that"][0]["ly_do"]


def test_hoi_tu_mot_pr_qua_han_la_lech_that():
    kq = _pl(pr_yk=[_pr(670, BM)], pr_goc=[_pr(789, BM, tao=CU)])
    assert kq["cho"] == [] and "quá hạn" in kq["that"][0]["ly_do"]


def test_moc_tao_hong_khong_tinh_la_cap():
    kq = _pl(pr_yk=[_pr(670, BG, tao="hôm qua")])
    assert kq["cho"] == [] and "không đọc được mốc tạo PR" in kq["that"][0]["ly_do"]


def test_nhieu_cap_hop_le_chon_pr_tre_nhat_va_cap_qua_han_khong_che():
    kq = _pl(pr_yk=[_pr(600, BG, tao=CU), _pr(670, BG), _pr(671, BG, tao="2026-12-16T10:00:00Z")])
    assert kq["that"] == [] and kq["cho"][0]["pr"] == ["y khoa #671"] and kq["cho"][0]["tuoi_gio"] == 2.0


def test_doc_ket_qua_graphql():
    du = {"data": {"repository": {"pullRequests": {"totalCount": 2, "nodes": [
        {"number": 670, "isDraft": False, "createdAt": MOI, "url": "u",
         "headRef": {"target": {"f0": {"oid": BG}, "f1": None}}},
        {"number": 5, "isDraft": True, "createdAt": MOI, "url": "v", "headRef": None}]}}}}
    ds = PC.doc_ket_qua(du, [D, "x/y.md"])
    assert ds[0]["blob"] == {D: BG, "x/y.md": None} and ds[1]["blob"] == {D: None, "x/y.md": None}
    assert ds[1]["nhap"] is True


@pytest.mark.parametrize("du", [{}, {"data": {"repository": None}},
                                {"data": {"repository": {"pullRequests": {"totalCount": 3, "nodes": []}}}}])
def test_doc_ket_qua_khuon_la_hoac_thieu_pr_la_loi(du):
    with pytest.raises(RuntimeError):
        PC.doc_ket_qua(du, [D])


class _R:
    def __init__(self, ma, ra="", loi=""):
        self.returncode, self.stdout, self.stderr = ma, ra, loi


def test_tra_pr_that_mot_lenh_graphql_dung_repo():
    goi = []

    def chay(lenh, **_kw):
        goi.append(lenh)
        if lenh[0] == "git":
            return _R(0, "https://github.com/chu/repo.git\n")
        return _R(0, json.dumps({"data": {"repository": {"pullRequests": {"totalCount": 0, "nodes": []}}}}))

    assert PC.tra_pr_that(Path("/x"), [D], chay=chay) == []
    gh = goi[1]
    assert gh[:3] == ["gh", "api", "graphql"] and "owner=chu" in gh and "name=repo" in gh
    q = next(x for x in gh if x.startswith("query="))
    assert f'f0: file(path: "{D}")' in q and "states: OPEN" in q


@pytest.mark.parametrize("git,gh", [(_R(1), None), (_R(0, "https://gitlab.com/a/b"), None),
                                    (_R(0, "https://github.com/a/b"), _R(1, "", "HTTP 401"))])
def test_tra_pr_that_loi_la_nem(git, gh):
    with pytest.raises(RuntimeError):
        PC.tra_pr_that(Path("/x"), [D], chay=lambda lenh, **_k: git if lenh[0] == "git" else gh)


# ═════════════════════════════════ đo sống ═════════════════════════════════════════════════════
def _hai_repo(tmp_path, goc=b"moi\n", yk=b"cu\n"):
    g, y = tmp_path / "goc", tmp_path / "yk"
    for r, b in ((g, goc), (y, yk)):
        (r / PC.THU_MUC_AGENT).mkdir(parents=True)
        (r / PC.THU_MUC_AGENT / A).write_bytes(b)
    return g, y


def test_song_khong_lech_khong_goi_mang(tmp_path):
    g, y = _hai_repo(tmp_path)

    def tra(*_a):
        raise AssertionError("không được gọi")

    assert PC.phan_loai_song([], y, g, tra_pr=tra) == {"cho": [], "that": [], "khong_tra_duoc": None}


def test_song_doc_byte_tu_cay_hai_repo(tmp_path):
    g, y = _hai_repo(tmp_path)
    bg = PC.blob_sha(b"moi\n")
    kq = PC.phan_loai_song([A], y, g, bay_gio=LUC,
                           tra_pr=lambda goc, d: [_pr(670, bg)] if goc == y else [])
    assert kq["that"] == [] and kq["cho"][0]["chieu"] == "goc_truoc" and kq["khong_tra_duoc"] is None


def test_song_khong_tra_duoc_github_la_lech_that(tmp_path):
    g, y = _hai_repo(tmp_path)

    def tra(*_a):
        raise RuntimeError("mạng")

    kq = PC.phan_loai_song([A], y, g, tra_pr=tra)
    assert kq["cho"] == [] and "không tra được PR cặp" in kq["that"][0]["ly_do"] and kq["khong_tra_duoc"]


# ═════════════════════════════════ khoá hệ thống ═══════════════════════════════════════════════
@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


CHO1 = {"tep": A, "chieu": "goc_truoc", "pr": ["y khoa #670"], "tuoi_gio": 6.0}


def test_dieu_kien_agent_chi_cho_la_dong_ho_cat():
    d = KH.dieu_kien_agent({"so": ["67"], "lech": [], "cho_cap": [CHO1], "thieu_nguon": []})
    assert d["tt"] == KH.CHO and d["tt"] != KH.XANH
    assert any("y khoa #670" in c for c in d["chi_tiet"]) and any("66/67" in c for c in d["chi_tiet"])


def test_dieu_kien_agent_cho_kem_lech_that_la_do():
    d = KH.dieu_kien_agent({"so": ["67"], "lech": ["b.md"], "ly_do": ["b.md: không có PR cặp mở nào"],
                            "cho_cap": [CHO1], "thieu_nguon": []})
    assert d["tt"] == KH.DO and "lệch byte: b.md: không có PR cặp mở nào" in d["chi_tiet"]


def test_dieu_kien_agent_muc_cho_khuon_la_la_do():
    d = KH.dieu_kien_agent({"so": ["67"], "lech": [], "cho_cap": [{"tep": A}], "thieu_nguon": []})
    assert d["tt"] == KH.DO


def test_ket_luan_chi_con_cho_la_cho_pr_cap_ma_4_khong_ghi_duoc(goc):
    g = Gia()
    g.ag = {"so": ["64"], "lech": [], "cho_cap": [CHO1], "thieu_nguon": []}
    kq = KH.danh_gia(goc, nguon=g.nguon())
    assert kq["ket"] == KH.CHO_PR_CAP and KH.MA_THOAT[kq["ket"]] == 4
    assert kq["dieu_kien"]["nam_truc"]["tt"] == KH.CHO  # truy vết phản chiếu (6)
    with pytest.raises(ValueError, match="chỉ khoá hệ thống khi DAT"):
        KH.ghi_khoa(kq, goc, "Khoá hệ thống nghiên cứu giúp tôi", {"vai": "he_thong", "ma": "khoa_he_thong"})
    assert "⏳ CHO_PR_CAP" in KH.in_bao_cao(kq)


def test_ket_luan_cho_cung_do_la_chua_dat_cung_chua_do_la_chua_do(goc):
    g = Gia()
    g.ag = {"so": ["64"], "lech": [], "cho_cap": [CHO1], "thieu_nguon": []}
    g.ci = None
    assert KH.danh_gia(goc, nguon=g.nguon())["ket"] == KH.CHUA_DO
    g.db = (120, ["mã trùng X"])
    assert KH.danh_gia(goc, nguon=g.nguon())["ket"] == KH.CHUA_DAT


def test_lop_he_viec_cho_la_dong_ho_cat_viec_he_van_do():
    lh = {"viec_he": [], "viec_nguoi": [], "khong_do": [], "tom_tat": {"giam_sat_agent": {"ten": "GS", "dat": 6,
                                                                                          "cho_pr_cap": 1}},
          "viec_cho": [{"mo_ta": "Giám sát agent: 1 mục chờ PR cặp gộp (GS-02)", "lenh": "x"}]}
    d = KH.dieu_kien_lop_he(lh)
    assert d["tt"] == KH.CHO and "⏳ 1" in d["tom_tat"][0]
    lh["khong_do"] = [{"mo_ta": "chưa đo"}]
    assert KH.dieu_kien_lop_he(lh)["tt"] == KH.CHUA_DO_TT
    lh["viec_he"] = [{"mo_ta": "hỏng", "lenh": "y"}]
    assert KH.dieu_kien_lop_he(lh)["tt"] == KH.DO


def test_phep_do_rieng_nam_truc_khong_tu_khai_cho_duoc():
    rieng = {t: [{"nguon": "x", "tt": KH.XANH, "chi_tiet": []}] for t, _ in KH.NAM_TRUC_HE}
    rieng["tai_lap"] = [{"nguon": "khai gian", "tt": KH.CHO, "chi_tiet": []}]
    d = KH.dieu_kien_nam_truc(rieng, {})
    assert d["nam"]["tai_lap"]["ket"] == KH.CHUA_DO_TT and d["tt"] == KH.CHUA_DO_TT


def test_agent_that_phan_loai_qua_pr_cap(tmp_path, monkeypatch):
    g, y = _hai_repo(tmp_path)
    (y / "tools").mkdir()
    monkeypatch.setattr(KH, "goc_he", lambda _goc: g)
    bg = PC.blob_sha(b"moi\n")
    tra = {"f": lambda goc, d: [_pr(670, bg)] if goc == y else []}
    monkeypatch.setattr(PC, "tra_pr_that", lambda goc, d: tra["f"](goc, d))
    monkeypatch.setattr(PC.dt, "datetime", type("D", (dt.datetime,), {"now": staticmethod(lambda tz=None: LUC)}))
    ag = KH._agent_that(y)
    assert ag["lech"] == [] and ag["cho_cap"][0]["pr"] == ["y khoa #670"]

    def hong(*_a):
        raise RuntimeError("mạng")

    tra["f"] = hong
    ag = KH._agent_that(y)
    assert ag["lech"] == [A] and ag["cho_cap"] == [] and "không tra được" in ag["ly_do"][0]


# ═════════════════════════════════ GS-02 + governor ════════════════════════════════════════════
def _gs02(tmp_path, tra):
    goc, repo = tmp_path / "goc", tmp_path / "yk"
    for r in (goc, repo):
        (r / ".claude" / "agents").mkdir(parents=True)
        for a in GS.AGENT_NGHIEN_CUU:
            (r / ".claude" / "agents" / f"{a}.md").write_bytes(b"same\n")
    (goc / ".claude" / "agents" / "dieu-phoi-g5.md").write_bytes(b"moi\n")
    return GS.gs02(repo, goc, tra_pr=tra)


def test_gs02_lech_co_pr_cap_la_cho_pr_cap(tmp_path):
    bg = PC.blob_sha(b"moi\n")
    moi = dt.datetime.now(dt.timezone.utc).isoformat()
    kq = _gs02(tmp_path, lambda goc, d: [_pr(670, bg, tao=moi, tep="dieu-phoi-g5.md")] if goc.name == "yk" else [])
    assert kq["trang_thai"] == PC.CHO_PR_CAP and "y khoa #670" in kq["chi_tiet"][0]
    assert "dong_bo_agent_y_khoa" not in kq["lenh"]  # không xui mở PR cặp trùng


def test_gs02_mot_lech_that_mot_cho_van_la_loi(tmp_path):
    goc = tmp_path / "goc"
    bg = PC.blob_sha(b"moi\n")
    moi = dt.datetime.now(dt.timezone.utc).isoformat()
    kq = _gs02(tmp_path, lambda g, d: [_pr(670, bg, tao=moi, tep="dieu-phoi-g5.md")] if g.name == "yk" else [])
    assert kq["trang_thai"] == PC.CHO_PR_CAP
    (goc / ".claude" / "agents" / "dieu-phoi-g6.md").write_bytes(b"khac\n")
    kq = GS.gs02(tmp_path / "yk", goc,
                 tra_pr=lambda g, d: [_pr(670, bg, tao=moi, tep="dieu-phoi-g5.md")] if g.name == "yk" else [])
    assert kq["trang_thai"] == GS.LOI and any("dieu-phoi-g6" in c for c in kq["chi_tiet"])


def test_gs02_khong_tra_duoc_la_loi(tmp_path):
    def tra(*_a):
        raise RuntimeError("gh vắng")

    kq = _gs02(tmp_path, tra)
    assert kq["trang_thai"] == GS.LOI
    assert "dieu-phoi-g5: bản sao lệch nguồn — không tra được PR cặp" in kq["chi_tiet"][0]


def test_gs02_cho_khong_doi_ma_thoat_giam_sat(monkeypatch, tmp_path):
    cho = {"ma": "GS-02", "ten": "x", "trang_thai": PC.CHO_PR_CAP, "chi_tiet": ["⏳"], "lenh": "", "ghi_chu": ""}
    dat = {"ma": "GS-01", "ten": "x", "trang_thai": GS.DAT, "chi_tiet": [], "lenh": "", "ghi_chu": ""}
    for ten in ("gs01", "gs03", "gs04", "gs05", "gs06", "gs07"):
        monkeypatch.setattr(GS, ten, lambda *_a, **_k: dict(dat))
    monkeypatch.setattr(GS, "gs02", lambda *_a, **_k: dict(cho))
    kq = GS.kiem(repo=tmp_path, goc=tmp_path)
    assert kq["ma_thoat"] == 0 and kq["tong"][PC.CHO_PR_CAP] == 1
    assert "⏳ chờ PR cặp gộp" in GS.bao_cao_md(kq)


def _gs_json(trang_thai_gs02):
    muc = [{"ma": "GS-01", "trang_thai": "DAT", "chi_tiet": []},
           {"ma": "GS-02", "trang_thai": trang_thai_gs02, "chi_tiet": ["⏳ dieu-phoi-g5.md: … y khoa #670"],
            "lenh": "gh pr list --state open"}]
    return (0, _j({"phep_giam_sat": muc, "ma_thoat": 0}), "")


def test_governor_gom_cho_pr_cap_vao_viec_cho_khong_phai_trang_thai_la():
    kq = G.do_lop_he(Chay(giam_sat_agent_py__kiem=_gs_json(PC.CHO_PR_CAP)))
    assert len(kq["viec_cho"]) == 1 and "1 mục chờ PR cặp gộp (GS-02)" in kq["viec_cho"][0]["mo_ta"]
    assert not [x for x in kq["khong_do"] + kq["viec_he"] if x["nguon"] == "giam_sat_agent"]
    assert kq["tom_tat"]["giam_sat_agent"]["cho_pr_cap"] == 1


def test_lop_he_song_giu_ma_luot_tuan_ma_1():
    song = G.lop_he_song(Chay(giam_sat_agent_py__kiem=_gs_json(PC.CHO_PR_CAP)), bay_gio=LUC)
    # như viec_nguoi: hòm việc kiểm mã thoát theo khong_do/viec_he ⇒ viec_cho không đổi mã
    assert song["ma_thoat"] == 0 and len(song["viec_cho"]) == 1
    luot = G.luot([ST], Chay(giam_sat_agent_py__kiem=_gs_json(PC.CHO_PR_CAP)), bay_gio=LUC)
    assert luot["viec_cho_chung"] and luot["ma_thoat"] in (1, 2)
    assert "⏳ Giám sát agent: 1 mục chờ PR cặp gộp" in G.bao_cao_md(luot)


def test_hop_dong_that_gs02_cho_qua_governor_toi_khoa_he_thong(capsys, monkeypatch, tmp_path):
    """Hợp đồng THẬT: JSON của `giam_sat_agent.main` (GS-02 CHO_PR_CAP) ⇒ governor ⇒ khoá hệ thống ⏳ ở (1)."""
    goc_kiem = GS.kiem
    monkeypatch.setattr(GS, "gs02", lambda *_a, **_k: {"ma": "GS-02", "ten": "x", "trang_thai": PC.CHO_PR_CAP,
                                                        "chi_tiet": ["⏳ a"], "lenh": "", "ghi_chu": ""})
    monkeypatch.setattr(GS, "kiem",
                        lambda: goc_kiem(tep_luot=tmp_path / "khong-co.json", chay=lambda lenh, cwd: (0, "")))
    rc = GS.main(["kiem", "--json"])
    out = capsys.readouterr().out
    lh = G.do_lop_he(Chay(giam_sat_agent_py__kiem=(rc, out, "")))
    assert not [x for x in lh["khong_do"] if "lệch" in x["mo_ta"] or "mâu thuẫn" in x["mo_ta"]]
    assert lh["viec_cho"] and "GS-02" in lh["viec_cho"][0]["mo_ta"]
