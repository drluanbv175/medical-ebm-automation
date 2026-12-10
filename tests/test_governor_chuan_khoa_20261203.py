"""Bước 2 bác sĩ duyệt 03/12/2026 — chuẩn khoá trong Research Governor và chế độ «trước khi ký» của chuan_khoa.

⑧b: gói ký chỉ trình khi chuẩn khoá DAT (NTD-00 — hệ hoàn thiện trước khi trình). Chữ ký trên một khâu còn 🔴/⚪ sẽ bị
`so_khoa.py chup` từ chối khoá ⇒ trình nó là bắt người ký vô ích.
⑭: kiểm toán chuẩn khoá mọi khoá hiện có mỗi lượt — khoá không đạt ⇒ vỡ khoá; còn ⚪ / chưa vào sổ ⇒ việc hệ.
"""
from __future__ import annotations

import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
for _p in (str(_TESTS.parent / "tools"), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chuan_khoa as CK  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _bdm, _j, _mo_ta  # noqa: E402

GOI = (1, _j(_bdm(goi_ky=("G2",))), "")


def _ck(ket, do=(), chua=(), ma=None):
    return ({"DAT": 0, "CHUA_DAT": 1, "CHUA_DO": 2}[ket] if ma is None else ma,
            _j({"ket": ket, "do": list(do), "chua_do": list(chua), "bam": "d" * 64}), "")


def _kt(*khau, loi=(), ma=1):
    return (ma, _j({"khau": [{"gate": g, "loai": lo, "ket": k, "do": list(d), "chua_do": list(c)}
                             for g, lo, k, d, c in khau], "dem": {}, "loi": list(loi), "ket_luan": "x"}), "")


# ───────────────────────────────────────────────────────────────────────────── ⑧b gói ký
def test_goi_ky_dat_chuan_khoa_thi_giu_trinh_va_goi_dung_lenh():
    ch = Chay(buoc_dang_mo_py=GOI)
    kq = G.do_mot_de_tai(ST, ch, [])
    assert kq["goi_ky"][0]["chuan_khoa"]["ket"] == "DAT" and not _mo_ta(kq, "viec_he", "chuan_khoa")
    assert ["chuan_khoa.py", "kiem", "--study", ST, "--cong", "G2", "--truoc-ky", "--json"] in ch.goi
    assert not any("--ghi" in x for x in ch.da_goi("chuan_khoa.py"))


def test_goi_ky_chua_dat_chuan_khoa_thanh_viec_he():
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=GOI, chuan_khoa_py__kiem=_ck(
        "CHUA_DO", chua=["[trich_dan] toàn văn 10.1/x chưa đo được"])), [])
    assert kq["goi_ky"][0]["chuan_khoa"]["ket"] == "CHUA_DO"
    vh = _mo_ta(kq, "viec_he", "chuan_khoa")
    assert len(vh) == 1 and "gói ký G2 CHƯA đạt chuẩn khoá" in vh[0] and "toàn văn 10.1/x" in vh[0]
    assert kq["ket_luan"] != "CHO_NGUOI"  # hệ còn việc ⇒ không phải «chỉ chờ người»


def test_ma_thoat_lech_ket_la_khong_do():
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=GOI, chuan_khoa_py__kiem=_ck("DAT", ma=1)), [])
    assert kq["goi_ky"][0]["chuan_khoa"]["ket"] == "KHONG_DO" and _mo_ta(kq, "khong_do", "chuan_khoa")


# ───────────────────────────────────────────────────────────────────────────── ⑭ kiểm toán
def test_kiem_toan_phan_nhom_theo_nhan():
    kt = _kt(("G0", "KHOA_KHONG_DAT", "CHUA_DAT", ["[trich_dan] nguồn đã LOẠI"], []),
             ("G1", "KHOA_CON_CHUA_DO", "CHUA_DO", [], ["[ma_tran] ô ⚪"]),
             ("G3", "KHOA_SONG_CHUA_VAO_SO", "DAT", [], []),
             ("G4", "DANG_MO_CO_KIEM_SOAT", "CHUA_DO", [], ["x"]),
             ("G5", "TU_CHOI_KHOA", "CHUA_DO", [], ["y"]),
             ("G6", "KHOA_DAT", "DAT", [], []))
    kq = G.do_mot_de_tai(ST, Chay(chuan_khoa_py__kiem_toan=kt), [])
    vo, he = _mo_ta(kq, "vo_khoa", "chuan_khoa"), _mo_ta(kq, "viec_he", "chuan_khoa")
    assert len(vo) == 1 and vo[0].startswith("G0: khoá hiện có KHÔNG đạt") and "nguồn đã LOẠI" in vo[0]
    assert [x.split(":")[0] for x in he] == ["G1", "G3"]  # G4/G5 đã có dòng ở ③/④; G6 đạt
    assert kq["ket_luan"] == "VO_KHOA"


def test_kiem_toan_hong_la_khong_do_khong_im_lang():
    kq = G.do_mot_de_tai(ST, Chay(chuan_khoa_py__kiem_toan=(3, "", "lỗi")), [])
    assert _mo_ta(kq, "khong_do", "chuan_khoa")
    kq = G.do_mot_de_tai(ST, Chay(chuan_khoa_py__kiem_toan=_kt(loi=["không đo được khâu chấm sống"], ma=2)), [])
    assert any("không đo được khâu chấm sống" in x for x in _mo_ta(kq, "khong_do", "chuan_khoa"))


def test_kiem_toan_goi_khong_co_co_ghi():
    ch = Chay()
    G.do_mot_de_tai(ST, ch, [])
    assert ["chuan_khoa.py", "kiem-toan", "--study", ST, "--json"] in ch.goi


# ───────────────────────────────────────────────────────────────────────────── chuan_khoa --truoc-ky
def _tk_cho_nguoi():
    # Đủ dữ kiện cho trục nam_truc: nguyên tắc chứa G2-HUMAN-01 🟡 «chờ người xác nhận», tiêu chí đó REVIEW.
    return NT5.tk_dat("G2", cho_nguoi=("G2-HUMAN-01",), trang_thai="DUOC_TRINH", _ket_trach="AGENT_XONG_CHO_NGUOI",
                      viec_cua_nguoi=[{"id": "G2-HUMAN-01", "vai": "PI"}])


def test_truoc_ky_tieu_chi_nguoi_cho_ky_la_ghi_chu():
    tk = _tk_cho_nguoi()
    sau = CK.truc_ba_truc(tk, "G2", None)
    assert sau["do"] and "G2-HUMAN-01" in sau["do"][0]  # khoá thật: chưa ký thì chưa đạt
    truoc = CK.truc_ba_truc(tk, "G2", None, truoc_ky=True)
    assert truoc["do"] == [] and truoc["chua_do"] == [] and any("trước khi ký" in x for x in truoc["ghi_chu"])


def test_truoc_ky_khong_che_ly_do_he():
    tk = {"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": ["hệ còn việc: G2-AUTO-03"], "_ket_trach": "AGENT_CON_VIEC"}
    assert CK.truc_ba_truc(tk, "G2", None, truoc_ky=True)["do"] == ["hệ còn việc: G2-AUTO-03"]


def test_danh_gia_truoc_ky_va_cli(monkeypatch, tmp_path, capsys):
    nguon = {"ba_truc": lambda s, g, o: _tk_cho_nguoi(), "ma_tran": lambda s, o: {"o": {}},
             "thong_so": lambda s, o: [], "trich_dan": lambda o, s, g, m: CK._truc()}
    kq = CK.danh_gia(ST, "G2", tmp_path, bo_dem=CK.BoDem(nguon), truoc_ky=True)
    assert kq["ket"] == "DAT" and kq["truoc_ky"] is True
    assert CK.danh_gia(ST, "G2", tmp_path, bo_dem=CK.BoDem(nguon))["ket"] == "CHUA_DAT"
    goi = {}

    def gia(study, gate, out_dir, **kw):
        goi.update(kw)
        return {"ket": "DAT", "do": [], "chua_do": [], "truc": {t: CK._truc() for t in CK.TRUC}}

    monkeypatch.setattr(CK, "danh_gia", gia)
    assert CK.main(["kiem", "--study", ST, "--cong", "G2", "--truoc-ky", "--goc", str(tmp_path), "--json"]) == 0
    assert goi.get("truoc_ky") is True
    capsys.readouterr()


def test_kiem_toan_nhan_tu_choi_khoa_khong_tinh_la_khoa(tmp_path):
    import json

    import qms_chung as Q
    out = tmp_path / "exports" / ST
    q = Q.thu_muc_qms(ST, tmp_path)
    q.mkdir(parents=True)
    out.mkdir(parents=True, exist_ok=True)
    (q / "SO_KHOA.json").write_text(json.dumps({"cong": {}, "tu_choi": {"G1": {"ket": "CHUA_DO"}}}),
                                    encoding="utf-8", newline="\n")
    nguon = {"ba_truc": lambda s, g, o: {"trang_thai": "DA_XAC_NHAN", "ly_do_chan": []},
             "ma_tran": lambda s, o: {"o": {}}, "thong_so": lambda s, o: [],
             "trich_dan": lambda o, s, g, m: CK._truc(chua_do=["toàn văn chưa đo được"])}
    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=nguon, trang_thai=lambda s, o: {"G1": True})
    assert [x["loai"] for x in kt["khau"]] == ["TU_CHOI_KHOA"] and kt["dem"]["TU_CHOI_KHOA"] == 1
    assert CK.ket_de_tai(kt) == CK.CON_VIEC_MO  # không phải khoá hiện có ⇒ không phải CHUA_DO/CHUA_DAT của khoá
    assert "TỪ CHỐI" in CK.in_kiem_toan(kt)
