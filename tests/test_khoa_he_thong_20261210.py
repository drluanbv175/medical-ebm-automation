"""Khoá hệ thống nghiên cứu (Research Lock) — `tools/khoa_he_thong.py` (10/12/2026).

Bác sĩ 10/12/2026: «Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng và sau đó Khóa hệ thống
nghiên cứu (Study Lock / Research Lock).» Mọi nguồn đo được TIÊM — ngoại tuyến, repo giả trong tmp_path, không gọi git
hay GitHub thật, không đọc khoá ký.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import khoa_he_thong as KH  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

LOI = "Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng và sau đó Khóa hệ thống nghiên cứu"
TN = {"vai": "he_thong", "ma": "khoa_he_thong"}


class Gia:
    """Bộ nguồn đo giả — mặc định mọi thứ ĐẠT; từng test đổi đúng một chỗ."""

    def __init__(self):
        self.lh = {"viec_he": [], "viec_nguoi": [], "khong_do": [],
                   "tom_tat": {"kiem_chung_he_thong": {"ten": "Kiểm chứng hệ thống", "dat": 29}}}
        self.tc = {"dat": True, "tong": {"agent": 64, "agent_dat": 64, "dieu_phoi": 13, "dieu_phoi_dat": 13,
                                         "cong_cu": 6, "cong_cu_dat": 6}, "bao_cao": ""}
        self.nt = {"kq": {"bo": [{"ma": f"KNT-0{i}", "trang_thai": "KHOA"} for i in range(1, 9)], "loi_so": [],
                          "co_do": False}, "KHOA": "KHOA", "KDD": "KHONG_DO_DUOC"}
        self.capa = ([{"ma": "CAPA-1", "trang_thai": "DONG"}], {"do": [], "vang": [], "dem": {}, "tong": 1})
        self.db = (120, [])
        self.ag = {"so": ["64"], "lech": [], "thieu_nguon": []}
        self.g = {"head": "a" * 40, "ban": [], "theo_doi": "origin/feat", "truoc": "0", "sau": "0"}
        self.ci = "success"
        self.bk = {"tools/a.py": "1" * 40, "config/b.json": "2" * 40, "tests/test_c.py": "3" * 40}
        # (9) kiểm cuối năm trục (10/12/2026): mỗi trục một phép đo riêng ĐẠT
        self.nt5 = {t: [{"nguon": f"phép đo riêng {t}", "tt": KH.XANH, "chi_tiet": ["đạt"]}] for t, _ in KH.NAM_TRUC_HE}
        self.loi = {}

    def _f(self, ten, gia_tri):
        def f(*_a):
            if ten in self.loi:
                raise self.loi[ten]
            return gia_tri() if callable(gia_tri) else gia_tri
        return f

    def nguon(self):
        return {"lop_he": self._f("lop_he", lambda: self.lh), "tieu_chuan": self._f("tieu_chuan", lambda: self.tc),
                "nguyen_tac": self._f("nguyen_tac", lambda: self.nt), "capa_he": self._f("capa_he", lambda: self.capa),
                "dot_bien": self._f("dot_bien", lambda: self.db), "agent": self._f("agent", lambda: self.ag),
                "git": self._f("git", lambda: self.g), "ci": self._f("ci", lambda: self.ci),
                "bang_ke": self._f("bang_ke", lambda: dict(self.bk)), "nam_truc": self._f("nam_truc", lambda: self.nt5)}


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


def _dg(goc, gia):
    return KH.danh_gia(goc, nguon=gia.nguon())


# ═════════════════════════════════ kết luận ════════════════════════════════════════════════════
def test_tat_ca_dat_thi_dat(goc):
    kq = _dg(goc, Gia())
    assert kq["ket"] == KH.DAT
    assert all(x["tt"] == KH.XANH for x in kq["dieu_kien"].values())
    assert kq["thay_doi"]["trang_thai"] == "CHUA_KHOA"


def test_con_chua_do_thi_khong_dat(goc):
    g = Gia()
    g.ci = None
    kq = _dg(goc, g)
    assert kq["ket"] == KH.CHUA_DO
    assert kq["dieu_kien"]["ci"]["tt"] == KH.CHUA_DO_TT


def test_do_thang_chua_do(goc):
    g = Gia()
    g.ci = None
    g.db = (120, ["X: lệch"])
    assert _dg(goc, g)["ket"] == KH.CHUA_DAT


# ═════════════════════════════════ (1) bốn lớp hệ ═══════════════════════════════════════════════
def test_lop_he_viec_he_la_do(goc):
    g = Gia()
    g.lh["viec_he"] = [{"mo_ta": "YC-06 thiếu biến thể", "lenh": "x"}]
    assert _dg(goc, g)["dieu_kien"]["lop_he"]["tt"] == KH.DO


def test_lop_he_cho_bac_si_khong_phai_hoan_thien(goc):
    g = Gia()
    g.lh["viec_nguoi"] = [{"mo_ta": "YC-12 chờ bác sĩ duyệt", "lenh": "x"}]
    dk = _dg(goc, g)["dieu_kien"]["lop_he"]
    assert dk["tt"] == KH.DO
    assert any(c.startswith("👤") for c in dk["chi_tiet"])


def test_lop_he_chua_do_duoc_la_trang(goc):
    g = Gia()
    g.lh["khong_do"] = [{"mo_ta": "R-01 chưa đo", "lenh": "x"}]
    assert _dg(goc, g)["dieu_kien"]["lop_he"]["tt"] == KH.CHUA_DO_TT


def test_lop_he_khong_lop_nao_la_trang(goc):
    g = Gia()
    g.lh["tom_tat"] = {}
    assert _dg(goc, g)["dieu_kien"]["lop_he"]["tt"] == KH.CHUA_DO_TT


# ═════════════════════════════════ (2)–(8) ═════════════════════════════════════════════════════
def test_tieu_chuan_khong_dat(goc):
    g = Gia()
    g.tc = dict(g.tc, dat=False, bao_cao="  ❌ C1 sổ phủ đủ công cụ: 1 lỗi\n  ✅ C2")
    dk = _dg(goc, g)["dieu_kien"]["tieu_chuan"]
    assert dk["tt"] == KH.DO and any("C1" in c for c in dk["chi_tiet"])


@pytest.mark.parametrize("tt,ky_vong", [("CHUA_DUYET", KH.DO), ("DOI_SAU_DUYET", KH.DO), ("LECH_NGUYEN_VAN", KH.DO),
                                        ("KHONG_DO_DUOC", KH.CHUA_DO_TT)])
def test_nguyen_tac_chua_khoa(goc, tt, ky_vong):
    g = Gia()
    g.nt["kq"]["bo"][0]["trang_thai"] = tt
    assert _dg(goc, g)["dieu_kien"]["nguyen_tac"]["tt"] == ky_vong


def test_nguyen_tac_so_duyet_hong_la_do(goc):
    g = Gia()
    g.nt["kq"]["loi_so"] = ["chuỗi băm gãy"]
    assert _dg(goc, g)["dieu_kien"]["nguyen_tac"]["tt"] == KH.DO


def test_nguyen_tac_khong_thay_repo_goc_la_trang(goc):
    g = Gia()
    g.nt = None
    assert _dg(goc, g)["dieu_kien"]["nguyen_tac"]["tt"] == KH.CHUA_DO_TT


def test_capa_mo_la_do(goc):
    g = Gia()
    g.capa = ([{"ma": "CAPA-2", "trang_thai": "CHO_DANH_GIA_HIEU_LUC"}], {"do": [], "vang": []})
    assert _dg(goc, g)["dieu_kien"]["capa_he"]["tt"] == KH.DO


def test_capa_vang_la_trang(goc):
    g = Gia()
    g.capa = ([], {"do": [], "vang": ["chưa đo được khâu"]})
    assert _dg(goc, g)["dieu_kien"]["capa_he"]["tt"] == KH.CHUA_DO_TT


def test_dot_bien_loi_la_do_rong_la_trang(goc):
    g = Gia()
    g.db = (5, ["KDT-X: đoạn «cu» xuất hiện 0 lần"])
    assert _dg(goc, g)["dieu_kien"]["dot_bien"]["tt"] == KH.DO
    g.db = (0, [])
    assert _dg(goc, g)["dieu_kien"]["dot_bien"]["tt"] == KH.CHUA_DO_TT


def test_agent_lech_byte_la_do(goc):
    g = Gia()
    g.ag = {"so": ["64"], "lech": ["dieu-phoi-nghien-cuu.md"], "thieu_nguon": []}
    assert _dg(goc, g)["dieu_kien"]["agent"]["tt"] == KH.DO
    g.ag = None
    assert _dg(goc, g)["dieu_kien"]["agent"]["tt"] == KH.CHUA_DO_TT


def test_git_ban_hoac_lech_nhanh_la_do(goc):
    g = Gia()
    g.g = dict(g.g, ban=[" M tools/a.py"])
    assert _dg(goc, g)["dieu_kien"]["git"]["tt"] == KH.DO
    g.g = dict(Gia().g, truoc="2")
    assert _dg(goc, g)["dieu_kien"]["git"]["tt"] == KH.DO
    g.g = dict(Gia().g, theo_doi="")
    assert _dg(goc, g)["dieu_kien"]["git"]["tt"] == KH.CHUA_DO_TT


@pytest.mark.parametrize("ket,ky_vong", [("success", KH.XANH), ("failure", KH.DO), ("success,failure", KH.DO),
                                         ("in_progress", KH.CHUA_DO_TT), ("", KH.CHUA_DO_TT), (None, KH.CHUA_DO_TT)])
def test_ci(goc, ket, ky_vong):
    g = Gia()
    g.ci = ket
    assert _dg(goc, g)["dieu_kien"]["ci"]["tt"] == ky_vong


def test_nguon_hong_la_trang_khong_bao_gio_xanh(goc):
    g = Gia()
    g.loi["tieu_chuan"] = RuntimeError("hỏng")
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["tieu_chuan"]["tt"] == KH.CHUA_DO_TT
    assert kq["ket"] == KH.CHUA_DO


def test_ngat_van_nem_lai(goc):
    g = Gia()
    g.loi["dot_bien"] = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        _dg(goc, g)


def test_tep_cua_ban_khoa_khong_nam_trong_bang_ke():
    assert KH.la_tep_khoa(KH.TEP_KHOA)
    assert KH.la_tep_khoa(KH.THU_MUC_BANG_KE + "/v1.tsv")
    assert not KH.la_tep_khoa("config/khoa_he_thong_khac.json")
    assert not KH.la_tep_khoa("tools/khoa_he_thong.py")


# ═════════════════════════════════ ghi khoá + kiểm soát thay đổi ════════════════════════════════
def _khoa(goc, g):
    return KH.ghi_khoa(_dg(goc, g), goc, LOI, TN, nguon=g.nguon())


def test_ghi_tu_choi_khi_khong_dat(goc):
    g = Gia()
    g.ci = "failure"
    with pytest.raises(ValueError, match="chỉ khoá hệ thống khi DAT"):
        _khoa(goc, g)
    assert not (goc / KH.TEP_KHOA).exists()


def test_ghi_doi_loi_bac_si(goc):
    g = Gia()
    with pytest.raises(ValueError, match="lời bác sĩ"):
        KH.ghi_khoa(_dg(goc, g), goc, "  ", TN, nguon=g.nguon())


def test_ghi_v1_bang_ke_va_vet(goc):
    g = Gia()
    kq = _khoa(goc, g)
    assert kq["ghi"] and kq["phien_ban"] == 1
    bk = KH.doc_ban_khoa(goc)
    pb = bk["phien_ban"][0]
    assert pb["loi_bac_si"] == LOI and pb["so_tep"] == 3 and pb["commit"] == "a" * 40
    assert KH.doc_bang_ke(goc, 1) == g.bk
    assert pb["bam_bang_ke"] == KH.bam_bang_ke(g.bk)
    sk = [e for e in V.su_kien_cua(goc / "qms", KH.TEP_KHOA) if e.get("loai") == KH.LOAI_SU_KIEN]
    assert sk and sk[-1]["chi_tiet"]["bam_phien_ban"] == KH.bam_phien_ban(pb)
    ok, loi, _ = V.kiem_chuoi(goc / "qms")
    assert ok, loi
    # Lần ghi thứ hai khi vùng khoá không đổi ⇒ không nối phiên bản thừa.
    assert _khoa(goc, g)["ghi"] is False
    assert len(KH.doc_ban_khoa(goc)["phien_ban"]) == 1


def test_sau_khoa_khong_doi_la_sach(goc):
    g = Gia()
    _khoa(goc, g)
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["trang_thai"] == "SACH" and td["tt"] == KH.XANH


def test_doi_tep_khong_ghi_muc_la_ngoai_kiem_soat(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    g.bk["tools/moi.py"] = "8" * 40
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["trang_thai"] == "NGOAI_KIEM_SOAT" and td["tt"] == KH.DO
    assert td["ngoai"] == ["tools/a.py", "tools/moi.py"]
    kq = _dg(goc, g)
    assert kq["ket"] == KH.CHUA_DAT


def test_muc_thay_doi_phu_thi_co_kiem_soat(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    KH.them_thay_doi(goc, "sửa lỗi phân loại của công cụ a", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["trang_thai"] == "CO_KIEM_SOAT" and td["tt"] == KH.XANH


def test_xoa_tep_cung_phai_kiem_soat(goc):
    g = Gia()
    _khoa(goc, g)
    del g.bk["tests/test_c.py"]
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["ngoai"] == ["tests/test_c.py"]


def test_muc_cua_phien_ban_cu_khong_phu_phien_ban_moi(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    KH.them_thay_doi(goc, "đổi công cụ a trước khoá v2", ["tools/*"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    KH.ghi_khoa(_dg(goc, g), goc, LOI, TN, nguon=g.nguon())
    assert len(KH.doc_ban_khoa(goc)["phien_ban"]) == 2
    g.bk["tools/a.py"] = "7" * 40
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["trang_thai"] == "NGOAI_KIEM_SOAT" and td["so"] == 2


def test_bang_ke_sua_tay_la_hong(goc):
    g = Gia()
    _khoa(goc, g)
    p = goc / KH.THU_MUC_BANG_KE / "v1.tsv"
    p.write_text(p.read_text(encoding="utf-8").replace("1" * 40, "0" * 40), encoding="utf-8", newline="\n")
    td = KH.kiem_thay_doi(goc, nguon=g.nguon())
    assert td["trang_thai"] == "HONG" and td["tt"] == KH.DO


@pytest.mark.parametrize("mau", [["*"], ["**"], ["*/*"], ["*/x.py"], []])
def test_mau_qua_rong_bi_tu_choi(goc, mau):
    g = Gia()
    _khoa(goc, g)
    with pytest.raises(ValueError):
        KH.them_thay_doi(goc, "lý do đủ dài để ghi", mau, [{"loai": "pr", "gia_tri": "x#1"}], TN)


@pytest.mark.parametrize("cc", [[], [{"loai": "loi_hua", "gia_tri": "x"}], [{"loai": "pr", "gia_tri": " "}]])
def test_can_cu_bat_buoc(goc, cc):
    g = Gia()
    _khoa(goc, g)
    with pytest.raises(ValueError, match="căn cứ"):
        KH.them_thay_doi(goc, "lý do đủ dài để ghi", ["tools/a.py"], cc, TN)


def test_them_thay_doi_khi_chua_khoa_bi_tu_choi(goc):
    with pytest.raises(ValueError, match="chưa khoá"):
        KH.them_thay_doi(goc, "lý do đủ dài để ghi", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)


def test_loai_su_kien_da_dang_ky():
    assert KH.LOAI_SU_KIEN in V.LOAI and KH.LOAI_THAY_DOI in V.LOAI


def test_cli_goc_sai_ma_3(tmp_path):
    assert KH.main(["kiem-thay-doi", "--goc", str(tmp_path / "khong-co")]) == 3


def test_cli_kiem_thay_doi_chua_khoa_ma_0(goc, capsys):
    assert KH.main(["kiem-thay-doi", "--goc", str(goc)]) == 0
    assert "CHUA_KHOA" in capsys.readouterr().out
