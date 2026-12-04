"""Bước 4 bác sĩ duyệt 03/12/2026 — ⑮ hiệu lực biện pháp khoá trong Research Governor.

Nguyên văn: «Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ tiêu: không còn lần mở khoá nào
do lỗi hệ thống.» Governor CHỈ ĐỌC `so_khoa.py hieu-luc`: mục đỏ ⇒ vo_khoa (nguồn so_khoa_hieu_luc) · lần mở trước mốc
chưa phân loại ⇒ việc hệ · lỗi đo / mã thoát lệch kết luận ⇒ ⚪, không bao giờ im lặng như đạt.
"""
from __future__ import annotations

import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
for _p in (str(_TESTS.parent / "tools"), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j, _mo_ta  # noqa: E402

MOC = "2026-12-03T13:00:00Z"


def _hl(ket="DAT", do=(), viec=(), loi=(), ma=None, sau=None, truoc=None, lap=None):
    dem0 = {"quyet_dinh_bac_si": 0, "loi_he_thong": 0, "chua_phan_loai": 0}
    return ({"DAT": 0, "KHONG_DAT": 1, "KHONG_DO": 2}[ket] if ma is None else ma,
            _j({"ket": ket, "moc": MOC, "do": list(do), "viec_he": list(viec), "loi": list(loi),
                "truoc_moc": truoc or dem0, "sau_moc": sau or dem0, "lap_lai_cung_loai": lap or {}}), "")


def test_goi_dung_lenh_chi_doc():
    ch = Chay()
    kq = G.do_mot_de_tai(ST, ch, [])
    assert ["so_khoa.py", "hieu-luc", "--study", ST, "--json"] in ch.goi
    assert not any("--ghi" in x or "phan-loai-mo" in x for x in ch.da_goi("so_khoa.py"))
    assert kq["hieu_luc_khoa"]["ket"] == "DAT" and not _mo_ta(kq, "vo_khoa", "so_khoa_hieu_luc")


def test_loi_he_thong_tai_dien_la_vo_khoa_do():
    do = (f"{ST} G1 (CAPA-20261210-01, 2026-12-10T08:00:00Z): mở khoá do LỖI HỆ THỐNG LH-01 «khoá khi chuẩn của "
          "khâu chưa đạt hoặc chưa đo» — x · TÁI DIỄN cùng loại (đã gặp: de-khac CAPA-20261203-01) ⇒ biện pháp "
          "«chuẩn khoá» CHƯA hiệu lực",)
    kq = G.do_mot_de_tai(ST, Chay(so_khoa_py__hieu_luc=_hl(
        "KHONG_DAT", do=do, sau={"quyet_dinh_bac_si": 0, "loi_he_thong": 1, "chua_phan_loai": 0},
        lap={"LH-01": ["de-khac CAPA-20261203-01", f"{ST} CAPA-20261210-01"]})), [])
    (vo,) = _mo_ta(kq, "vo_khoa", "so_khoa_hieu_luc")
    assert vo.startswith("BIỆN PHÁP KHOÁ CHƯA HIỆU LỰC") and "TÁI DIỄN" in vo
    assert kq["ket_luan"] == "VO_KHOA"
    tt = [x for x in G._tom_tat_os(kq) if x.startswith("hiệu lực biện pháp khoá")]
    assert len(tt) == 1 and "🔴 KHÔNG đạt" in tt[0] and "sau mốc 1 lỗi hệ thống" in tt[0] and "LH-01" in tt[0]


def test_truoc_moc_chua_phan_loai_la_viec_he_khong_phai_do():
    viec = (f"{ST} G0 (CAPA-20261202-01, 2026-12-02T05:22:42Z): lần mở khoá trước mốc chưa phân loại nguyên nhân — "
            f"`so_khoa.py phan-loai-mo --study {ST} --stt 8 …`",)
    kq = G.do_mot_de_tai(ST, Chay(so_khoa_py__hieu_luc=_hl(
        "DAT", viec=viec, truoc={"quyet_dinh_bac_si": 0, "loi_he_thong": 0, "chua_phan_loai": 1})), [])
    assert _mo_ta(kq, "viec_he", "so_khoa_hieu_luc") == [viec[0]]
    assert not _mo_ta(kq, "vo_khoa", "so_khoa_hieu_luc") and kq["ket_luan"] != "VO_KHOA"
    tt = [x for x in G._tom_tat_os(kq) if x.startswith("hiệu lực biện pháp khoá")]
    assert "🟢 đạt" in tt[0] and "1 chưa phân loại" in tt[0]


def test_loi_do_va_ma_thoat_lech_la_khong_do():
    for chay in (Chay(so_khoa_py__hieu_luc=(3, "", "hỏng")),
                 Chay(so_khoa_py__hieu_luc=_hl("DAT", ma=1)),        # mã thoát lệch kết luận
                 Chay(so_khoa_py__hieu_luc=(0, _j({"ket": "DAT"}), ""))):  # thiếu danh sách ⇒ không tin
        kq = G.do_mot_de_tai(ST, chay, [])
        assert kq["hieu_luc_khoa"] == {"ket": "KHONG_DO"} and _mo_ta(kq, "khong_do", "so_khoa_hieu_luc")
        assert "hiệu lực biện pháp khoá: ⚪ chưa đo được" in G._tom_tat_os(kq)
    kq = G.do_mot_de_tai(ST, Chay(so_khoa_py__hieu_luc=_hl("KHONG_DO", loi=[f"{ST}: vết kiểm toán hỏng: x"])), [])
    assert any("vết kiểm toán hỏng" in x for x in _mo_ta(kq, "khong_do", "so_khoa_hieu_luc"))
    assert "hiệu lực biện pháp khoá: ⚪ chưa đo được" in G._tom_tat_os(kq)
