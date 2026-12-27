# -*- coding: utf-8 -*-
"""Governor nói đúng AI ĐANG GIỮ VIỆC, và chỉ tiêu mở khoá không báo xanh giả (27/12/2026).

Sự cố thật, đọc báo cáo lượt sáng 27/12 như người nhận báo cáo:
  • một đề tài mở G1, G3 theo phiếu CAPA; phần máy của G1 đã xong, chỉ chờ chủ nhiệm xác nhận, G3 đứng sau G1 — báo cáo
    và hòm việc vẫn ghi «🤖 hệ còn 3 việc: … sửa tại nguồn, kiểm lại, rồi khoá». Người đọc chờ máy, máy chờ người;
  • ô ⚪ chỉ khép bằng chính chữ ký Hội đồng Y đức (TN-DD-04) bị ghi «phép đo hệ phải đo tiếp», trong khi chuẩn khoá coi
    đúng ô đó là chờ chữ ký;
  • cảnh báo thuộc G3, G6 của ma trận mục tiêu bị mời xem khi đề tài còn mở G1;
  • dòng hiệu lực khoá in «(chỉ tiêu: 0 lần mở khoá do lỗi hệ thống…): 🟢 đạt — sau mốc 10 lỗi hệ thống».
Chiều an toàn: thiếu trường, không đo được, còn việc máy ⇒ vẫn là việc hệ. Bộ chạy lệnh giả, không chạm đề tài thật.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import capa as C  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import so_khoa as K  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j, _mo_ta  # noqa: E402

CAPA = "CAPA-20991231-01"
HT_CHO_PI = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "vai": ["PI"], "muc_ky": ["G1-HUMAN-08"], "so_viec_he_lam_tiep": 0}


def _bdm(ht=None, capa_g3=CAPA, vi_tri_g3="CHUA_LAM_TIEP"):
    """Khoá G0 · mở G1 (khâu cần hoàn thiện) và G3 (đứng sau) theo cùng một phiếu CAPA."""
    vt = {"G0": "DA_KHOA", "G1": "KHAU_CAN_HOAN_THIEN", "G2": "CHUA_LAM_TIEP", "G3": vi_tri_g3, "G4": "CHUA_LAM_TIEP"}
    cong = [{"gate": g, "da_khoa": g == "G0", "co_tai_lieu": g in vt, "vi_tri": vt.get(g, "CHUA_TOI_LUOT"),
             "mo_boi_capa": {"G1": CAPA, "G3": capa_g3}.get(g)} for g in [f"G{i}" for i in range(11)]]
    cong[1]["hoan_thien"] = HT_CHO_PI if ht is None else ht
    return {"khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "ma_thoat": 1, "cong": cong,
            "chua_lam_tiep": ["G2", "G3", "G4"], "khoa_ngoai_thu_tu": [], "danh_sach_khoa": []}


def _dong(g, capa=CAPA, v=9):
    return (f"  🟡 {g}: đang MỞ CÓ KIỂM SOÁT bởi {capa} — bản nháp phiên bản v{v} — sửa tại nguồn, kiểm lại, rồi khoá "
            "phiên bản mới\n")


def _chay(bdm=None, tt="DANG_KHAC_PHUC", so=None, **thay):
    return Chay(**{
        "buoc_dang_mo_py": (1, _j(bdm or _bdm()), ""),
        "hoi_dong_cong_py__trach_nhiem": (0, _j({
            "agent_con_viec": [], "chua_phan_cong": [], "cho_cong_truoc": [],
            "cho_nguoi": [{"id": "G1-HUMAN-08", "label": "xác nhận gắn đúng nội dung", "vai": "PI"}]}), ""),
        "so_khoa_py__kiem": (0, so if so is not None else "🟡 sổ khoá de-tai: nguyên vẹn 1 cổng (G0)\n" + _dong("G1")
                             + _dong("G3", v=4), ""),
        "capa_py__ds": (0, f"{CAPA}  {tt:<22} chinh         hạn 2100-01-30 — sai ở kế hoạch phân tích\n", ""),
        **thay})


def _do(**kw):
    return G.do_mot_de_tai(ST, _chay(**kw), [])


# ───────────────────────────────────────────────────────────── khâu mở theo CAPA · phiếu CAPA
def test_phan_may_da_xong_thi_khong_con_dong_he_lam_tiep():
    kq = _do()
    assert kq["viec_he"] == [] and kq["ket_luan"] == "CHO_NGUOI"
    g1, g3 = _mo_ta(kq, "cho_toi_luot", "so_khoa")
    assert g1 == (f"G1: đang MỞ CÓ KIỂM SOÁT bởi {CAPA} — bản nháp phiên bản v9 — phần máy đã xong; chờ PI xác nhận "
                  "G1-HUMAN-08 rồi khoá phiên bản mới")
    assert g3.endswith("bản nháp phiên bản v4 — chưa tới lượt: khoá lại sau khi G1 khoá")
    (ph,) = _mo_ta(kq, "cho_toi_luot", "capa")
    assert ph.startswith(f"CAPA đang mở: {CAPA}") and ph.endswith("chưa tới lượt đóng: chờ G1, G3 khoá lại")
    assert any("G1-HUMAN-08" in x for x in _mo_ta(kq, "cho_nguoi", "hoi_dong_cong"))  # việc của người vẫn trình ngay


@pytest.mark.parametrize("ht", [
    {**HT_CHO_PI, "so_viec_he_lam_tiep": 2},                       # máy còn việc
    {**HT_CHO_PI, "ket_luan": "CON_VIEC_AGENT"},                   # bảng trách nhiệm chưa kết luận xong
    {**HT_CHO_PI, "ket_luan": "DAT_TIEU_CHI", "muc_ky": []},       # người đã xác nhận ⇒ khoá lại là việc hệ
    {**HT_CHO_PI, "muc_ky": []},                                   # không nêu được đang chờ mục nào
    {k: v for k, v in HT_CHO_PI.items() if k != "so_viec_he_lam_tiep"},  # bản cũ thiếu số đếm
    {**HT_CHO_PI, "so_viec_he_lam_tiep": False},                   # sai kiểu, không phải số 0
    "không đo được",
])
def test_con_viec_may_hoac_khong_do_duoc_thi_van_la_viec_he(ht):
    kq = _do(bdm=_bdm(ht=ht))
    assert any(x.startswith("G1: đang MỞ") and "sửa tại nguồn" in x for x in _mo_ta(kq, "viec_he", "so_khoa"))
    assert _mo_ta(kq, "viec_he", "capa") and not _mo_ta(kq, "cho_toi_luot", "capa")
    assert kq["ket_luan"] == "CO_VIEC_HE"


@pytest.mark.parametrize("tt", ["MO", "DA_PHAN_TICH", "CHO_DANH_GIA_HIEU_LUC"])
def test_phieu_con_buoc_may_phai_lam_thi_van_la_viec_he(tt):
    """Chưa phân tích xong, chưa chuyển bước, hay tới lượt đánh giá hiệu lực: đều là việc máy làm được ngay."""
    kq = _do(tt=tt)
    assert _mo_ta(kq, "viec_he", "capa") and not _mo_ta(kq, "cho_toi_luot", "capa")


def test_phieu_khong_giu_khau_nao_mo_hoac_khau_khac_phieu_thi_van_la_viec_he():
    khong_giu = _bdm()
    for c in khong_giu["cong"]:
        c["mo_boi_capa"] = None
    assert _mo_ta(_do(bdm=khong_giu), "viec_he", "capa")
    khac = _bdm(capa_g3="CAPA-20991231-02")
    for c in khac["cong"]:
        c["mo_boi_capa"] = "CAPA-20991231-02" if c["mo_boi_capa"] else None
    assert _mo_ta(_do(bdm=khac), "viec_he", "capa")  # khâu mở bởi phiếu KHÁC không che phiếu này


def test_mot_khau_cua_phieu_con_viec_may_thi_phieu_van_la_viec_he():
    """G3 không ở diện chưa tới lượt (vd. đang khoá ngoài thứ tự) ⇒ không đủ căn cứ nói phiếu chỉ còn chờ."""
    kq = _do(bdm=_bdm(vi_tri_g3="KHOA_NGOAI_THU_TU"))
    assert _mo_ta(kq, "viec_he", "capa") and any(x.startswith("G3:") for x in _mo_ta(kq, "viec_he", "so_khoa"))


def test_dong_so_khoa_khac_khong_bi_hoan():
    so = "🟡 sổ khoá de-tai: nguyên vẹn 1 cổng (G0)\n  🟡 neo băm: vết kiểm toán có 4 dòng mới chưa neo\n"
    assert _mo_ta(_do(so=so), "viec_he", "so_khoa") == ["neo băm: vết kiểm toán có 4 dòng mới chưa neo"]


def test_hoi_dong_khoa_hoc_van_hoan_khi_phieu_chuyen_nhom():
    """Phiếu CAPA nay nằm ở ⏳ chứ không ở 🤖 — luật «còn CAPA mở thì chưa mời họp tính phí» phải vẫn thấy nó."""
    mt = {"tong": {"xanh": 1, "do": 0, "chua_do": 1}, "o": {"tong_the": {"khoa_hoc": {"phep_do": [
        {"ma": "HDKH:1", "trang_thai": "chua_do", "chi_tiet": ["chưa có biên bản"]}]}}}}
    kq = _do(tam_nguyen_tac_de_cuong_py=(2, _j(mt), ""))
    assert _mo_ta(kq, "cho_toi_luot", "capa") and _mo_ta(kq, "cho_toi_luot", "ma_tran_8nt")
    assert not _mo_ta(kq, "cho_nguoi", "ma_tran_8nt")


def test_khuon_dong_khop_cau_so_khoa_that_sinh_ra(tmp_path, monkeypatch):
    """Hợp đồng chữ với `so_khoa.kiem`: đổi câu ở đó mà không đổi khuôn ở đây ⇒ Governor lại xếp nhầm, phép thử đỏ."""
    monkeypatch.setattr(K, "doc_so", lambda q: {"cong": {"G1": {"bam": "b", "mo_boi_capa": CAPA,
                                                                "ban_nhap": {"so": 9}}}})
    monkeypatch.setattr(C, "doc_capa", lambda q, ma: {"trang_thai": "DANG_KHAC_PHUC"})
    (dong,) = [x for x in K.kiem(tmp_path, tmp_path)["vang"] if "MỞ CÓ KIỂM SOÁT" in x]
    assert f"  🟡 {dong}\n" == _dong("G1") and G._DONG_KHAU_MO.match(dong).groups() == ("G1", CAPA)


def test_khuon_dong_capa_khop_lenh_ds_that(tmp_path, monkeypatch, capsys):
    """`capa.py ds` in mã rồi tới trạng thái — Governor đọc đúng hai cột đầu."""
    monkeypatch.setattr(C, "ds_capa", lambda q: [{"ma": CAPA, "trang_thai": "DANG_KHAC_PHUC", "muc_do": "chinh",
                                                  "han": "2100-01-30", "van_de": {"mo_ta": "sai ở kế hoạch"}}])
    monkeypatch.setattr(C, "_qms", lambda a: (tmp_path, ST))
    assert C.main(["ds", "--study", ST, "--mo"]) == 0
    assert capsys.readouterr().out.split()[:2] == [CAPA, "DANG_KHAC_PHUC"]


# ───────────────────────────────────────────────────────────── ô ma trận chờ chính chữ ký
def _ma_tran(chi_tiet, trang_thai="chua_do", ma="TN-DD-04"):
    tong = {"xanh": 1, "do": int(trang_thai == "do"), "chua_do": int(trang_thai == "chua_do")}
    o = {"cauhoi": {"dao_duc": {"phep_do": [{"ma": ma, "trang_thai": trang_thai, "chi_tiet": [chi_tiet]}]}}}
    return Chay(tam_nguyen_tac_de_cuong_py=(1 if tong["do"] else 2, _j({"tong": tong, "o": o}), ""))


def test_o_cho_chinh_chu_ky_khong_phai_phep_do_he_con_no():
    kq = G.do_mot_de_tai(ST, _ma_tran(f"{T.CHO_CHU_KY_KHAU} G2 — điều kiện khép khi Hội đồng duyệt"), [])
    (x,) = _mo_ta(kq, "cho_toi_luot", "ma_tran_8nt")
    assert x.startswith("TN-DD-04") and x.endswith("tự khép khi G2 được ký")
    assert not _mo_ta(kq, "viec_he", "ma_tran_8nt")


@pytest.mark.parametrize("chi_tiet,trang_thai,ma", [
    ("không kiểm được chữ ký G2 (OSError)", "chua_do", "TN-DD-04"),      # lỗi đo, không phải chờ ký
    (f"{T.CHO_CHU_KY_KHAU} G4 — …", "chua_do", "TN-DD-04"),              # nêu nhầm khâu
    (f"{T.CHO_CHU_KY_KHAU} G2 — …", "chua_do", "TN-XX-99"),              # phép đo không khai khâu chủ
    (f"{T.CHO_CHU_KY_KHAU} G2 — …", "do", "TN-DD-04"),                   # ô ĐỎ không bao giờ là chờ ký
])
def test_o_khac_van_la_viec_he(chi_tiet, trang_thai, ma):
    kq = G.do_mot_de_tai(ST, _ma_tran(chi_tiet, trang_thai, ma), [])
    assert _mo_ta(kq, "viec_he", "ma_tran_8nt") and not _mo_ta(kq, "cho_toi_luot", "ma_tran_8nt")


# ───────────────────────────────────────────────────────────── cảnh báo của khâu chưa tới lượt
def _truc_mt(monkeypatch, tmp_path, *ma):
    import ma_tran_muc_tieu_bien as MTB

    monkeypatch.setattr(MTB, "muc_tieu_g1", lambda meta: ["mô tả tỷ lệ"])
    monkeypatch.setattr(MTB, "kiem", lambda out, study, meta=None: {
        "trang_thai": "DAT", "loi": [], "canh_bao": [{"ma": m, "noi_dung": "x"} for m in ma], "tom_tat": "ĐẠT"})
    k = NQ._truc_ma_tran_muc_tieu(tmp_path, "de-tai", {})
    return {**k, "cong_trach_nhiem": list(NQ.TRUC_THEO_CONG["ma_tran_muc_tieu"])}


def _nq(truc):
    return {"nhat_quan_xuyen_cong_py": (1, _j({"thong_so": [truc], "trang_thai_g10": "REVIEW"}), "")}


def test_canh_bao_cua_khau_sau_khong_moi_nguoi_xem_som(monkeypatch, tmp_path):
    k = _truc_mt(monkeypatch, tmp_path, "MT-08", "MT-08", "MT-12", "MT-15")
    assert k["cong_canh_bao"] == ["G3", "G6"]
    kq = _do(**_nq(k))
    (x,) = _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")
    assert "chưa tới lượt: thuộc G3, G6" in x and not _mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")


def test_canh_bao_cua_khau_dang_mo_hoac_da_khoa_thi_xem_ngay(monkeypatch, tmp_path):
    k = _truc_mt(monkeypatch, tmp_path, "MT-05", "MT-08")          # MT-05 thuộc G1 = khâu đang mở
    assert k["cong_canh_bao"] == ["G1", "G6"] and _mo_ta(_do(**_nq(k)), "cho_nguoi", "nhat_quan_xuyen_cong")
    khoa_g3 = _bdm(vi_tri_g3="KHOA_NGOAI_THU_TU", capa_g3=None)
    khoa_g3["cong"][3]["da_khoa"] = True
    k = _truc_mt(monkeypatch, tmp_path, "MT-12")                   # G3 đã khoá mà bảng chưa duyệt ⇒ phải thấy ngay
    assert _mo_ta(_do(bdm=khoa_g3, **_nq(k)), "cho_nguoi", "nhat_quan_xuyen_cong")


def test_ma_canh_bao_la_thi_khong_khai_khau(monkeypatch, tmp_path):
    k = _truc_mt(monkeypatch, tmp_path, "MT-08", "MT-99")
    assert "cong_canh_bao" not in k and _mo_ta(_do(**_nq(k)), "cho_nguoi", "nhat_quan_xuyen_cong")


def test_moi_ma_canh_bao_that_deu_co_khau():
    """Mọi mã phát mức «canh_bao» trong bộ kiểm ma trận phải có khâu ở bảng — thêm mã mới thì khai luôn khâu."""
    import re

    ma = (ROOT / "tools" / "ma_tran_muc_tieu_bien.py").read_text(encoding="utf-8")
    phat = set(re.findall(r'_van_de\("(MT-\d+)", "canh_bao"', ma))
    assert phat and phat == set(NQ.CONG_CANH_BAO_MA_TRAN)


# ───────────────────────────────────────────────────────────── chỉ tiêu mở khoá: hai câu, hai kết quả
def _dong_khoa(ket="DAT", goc="mac_dinh", n=10):
    hl = {"ket": ket, "moc": "2026-12-03T13:00:00Z", "do": ["x"] if ket == "KHONG_DAT" else [], "viec_he": [],
          "loi": [], "truoc_moc": {}, "sau_moc": {"loi_he_thong": n}, "lap_lai_cung_loai": {}}
    if goc is not None:
        hl["chi_tieu_goc"] = {"mo_ta": K.CHI_TIEU_GOC, "thuc_te": n, "dat": n == 0} if goc == "mac_dinh" else goc
    kq = G.do_mot_de_tai(ST, Chay(so_khoa_py__hieu_luc=({"DAT": 0, "KHONG_DAT": 1}[ket], _j(hl), "")), [])
    (d,) = [x for x in G._tom_tat_os(kq) if x.startswith("hiệu lực biện pháp khoá")]
    return d


def test_muoi_lan_mo_khoa_do_loi_he_thong_khong_duoc_in_la_dat_chi_tieu_goc():
    d = _dong_khoa()
    assert "🟢 đạt đóng vòng" in d and "«0 lần mở khoá do lỗi hệ thống»: KHÔNG đạt, thực tế 10 lần" in d
    assert "🟢" not in d.split("chỉ tiêu gốc", 1)[1]  # dấu xanh của đóng vòng không dính sang câu chỉ tiêu gốc
    assert "«0 lần mở khoá do lỗi hệ thống»: đạt, thực tế 0 lần" in _dong_khoa(n=0)
    assert "🔴 KHÔNG đạt đóng vòng" in _dong_khoa(ket="KHONG_DAT")


@pytest.mark.parametrize("goc", [None, "chữ", {}, {"thuc_te": None, "dat": True}, {"thuc_te": True, "dat": True},
                                 {"thuc_te": 0}])
def test_thieu_so_chi_tieu_goc_la_chua_do_duoc(goc):
    assert "«0 lần mở khoá do lỗi hệ thống»: ⚪ chưa đo được" in _dong_khoa(goc=goc)


def test_cau_chi_tieu_goc_theo_dung_loi_bac_si_o_so_khoa():
    assert K.CHI_TIEU_GOC.startswith("0 lần mở khoá do lỗi hệ thống")


# ───────────────────────────────────────────────────── lệnh kiểm trước khi ký: chỉ chờ cổng trước thì nói là chờ
def _in_trinh_ky(*ly_do):
    return N.in_trinh_ky(ST, {"gate": "G3", "trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": list(ly_do),
                              "viec_cua_nguoi": [], "trung_thuc": [], "nguyen_tac": []})


def test_cong_chi_cho_cong_truoc_khong_bi_ghi_la_he_con_viec():
    cho = f"{N.TIEN_TO_CONG_TIEN_DE} G3-AUTO-01 — chờ G1"
    chu = _in_trinh_ky(cho)
    assert "⏳ CHƯA TỚI LƯỢT" in chu and cho in chu and "hệ còn việc" not in chu and "để hệ làm tiếp" not in chu
    assert "QUYỀN CỦA BÁC SĨ" in chu and "cho-qua" in chu
    for khac in ("hệ còn việc: G3-AUTO-09 — tính lại", "CAPA CAPA-1 (chinh, MO) còn mở ở G3", "sổ khoá: G3 bị sửa"):
        chu = _in_trinh_ky(cho, khac)
        assert "🔔 THÔNG BÁO: CỔNG ĐANG CHẶN — hệ còn việc" in chu and "CHƯA TỚI LƯỢT" not in chu and khac in chu
    assert N.ma_thoat_trinh_ky({"trang_thai": "CHUA_DUOC_TRINH"}) == 3
