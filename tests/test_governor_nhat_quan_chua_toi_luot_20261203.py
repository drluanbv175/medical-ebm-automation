# -*- coding: utf-8 -*-
"""Research Governor ⑤: trục nhất quán «chưa đủ để so» mà nguồn còn thiếu nằm ở khâu CHƯA TỚI LƯỢT ⇒ ghi «chưa tới
lượt», không giao như việc hệ làm ngay (03/12/2026).

Sự cố: đề tài BTM đang mở G2; G4 thuộc diện «chưa được làm tiếp» (`buoc_dang_mo`), hợp đồng SAP cũ nên phía SAP của
trục Alpha/Power rỗng ⇒ `nhat_quan_xuyen_cong` báo «chua_du: Alpha (α): chỉ có ≤ 1 nơi ghi». Governor đặt dòng này
lên đầu «🤖 Hệ làm tiếp» như thể hệ phải bổ sung ngay — tức sửa khâu SAU (G4) khi khâu trước còn mở, trái NGUYÊN TẮC
TỔNG NGHIÊN CỨU (a). Cùng loại lỗi đã vá ở mục ⑥ (hợp đồng SAP, PR y khoa #485), nay ở mục ⑤.
Cách vá: NQ kèm `cong_trach_nhiem` (TRUC_THEO_CONG) cho từng trục trong JSON (governor đo qua tiến trình con, không
import); governor lấy các cổng chịu trách nhiệm còn THIẾU nguồn có giá trị — tất cả chưa tới lượt (chưa được làm tiếp,
hoặc chưa có tài liệu và sau khâu đang mở) ⇒ gắn «chưa tới lượt» và vào nhóm ⏳ `cho_toi_luot` (không vào 🤖
`viec_he`). Một cổng thiếu đã tới lượt ⇒ việc hệ thường. Cùng lượt: ② việc «chờ cổng tiền đề» cũng vào ⏳; kết luận đề
tài chỉ tính việc hệ làm được NGAY.
Bộ chạy lệnh giả (ngoại tuyến), không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _bdm, _j, _mo_ta  # noqa: E402

TRACH_ALPHA = ["G3", "G4", "G10"]


def _bdm_btm(chua_lam_tiep=("G4", "G6"), dang_mo="G2", khoa=("G0", "G1", "G3"),
             tai_lieu=("G0", "G1", "G2", "G3", "G4")):
    """Đúng hình BTM 03/12: khoá G0, G1, G3 · đang mở G2 · có tài liệu G4 nhưng G4 chưa được làm tiếp; G10 chưa có
    tài liệu."""
    b = _bdm(dang_mo=dang_mo, can_ht=dang_mo, khoa=khoa, tai_lieu=tai_lieu, ngoai=("G3",))
    b["chua_lam_tiep"] = list(chua_lam_tiep)
    return b


def _truc(muc="chua_du", nguon=None, trach=TRACH_ALPHA, ma="alpha", ten="Alpha (α)"):
    x = {"ma": ma, "ten": ten, "muc": muc, "ghi_chu": "chỉ có ≤ 1 nơi ghi — chưa đủ để so",
         "nguon": nguon if nguon is not None else [{"cong": "G3", "noi": "G3_checkpoint.alpha", "gia_tri": 0.05}]}
    if trach is not None:
        x["cong_trach_nhiem"] = list(trach)
    return x


def _nq(*truc):
    return (1, _j({"thong_so": list(truc), "trang_thai_g10": "REVIEW"}), "")


def _do(bdm, *truc):
    return G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(bdm), ""), nhat_quan_xuyen_cong_py=_nq(*truc)), [])


def test_btm_alpha_thieu_phia_sap_o_g4_chua_lam_tiep_la_chua_toi_luot():
    kq = _do(_bdm_btm(), _truc())
    he = _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and not _mo_ta(kq, "vo_khoa") and not _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong")
    assert he[0].startswith("chua_du: Alpha (α)")  # mô tả gốc của NQ vẫn đứng đầu (truy vết)
    assert "chưa tới lượt" in he[0]
    assert "G4" in he[0] and "G10" in he[0]  # nêu đúng các cổng còn thiếu nguồn
    assert "sau khi G2 khoá" in he[0]  # điều kiện tới lượt nêu đúng khâu đang mở


def test_nguon_rong_khong_tinh_la_co():
    """NQ giữ nguồn G4 với gia_tri None ⇒ G4 vẫn là cổng THIẾU — vẫn «chưa tới lượt», không bị coi là đã có nguồn."""
    nguon = [{"cong": "G3", "noi": "G3_checkpoint.alpha", "gia_tri": 0.05},
             {"cong": "G4", "noi": "SAP §12 Alpha (α)", "gia_tri": None},
             {"cong": "G4", "noi": "SAP §2", "gia_tri": ""}]
    he = _mo_ta(_do(_bdm_btm(), _truc(nguon=nguon)), "cho_toi_luot", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and "chưa tới lượt" in he[0] and "G4" in he[0]


def test_cong_thieu_dang_mo_thi_viec_he_lam_ngay():
    """Khâu đang mở là G4 (không ở diện chưa làm tiếp) mà phía SAP còn thiếu ⇒ đây đúng là việc của khâu hiện tại."""
    b = _bdm_btm(chua_lam_tiep=("G6",), dang_mo="G4", khoa=("G0", "G1", "G2", "G3"))
    he = _mo_ta(_do(b, _truc()), "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and "chưa tới lượt" not in he[0]


def test_mot_cong_thieu_da_khoa_thi_viec_he_lam_ngay():
    """Thiếu cả G3 (ĐÃ KHOÁ — khâu đã qua, nguồn phải có) lẫn G4 (chưa làm tiếp) ⇒ không phải mọi chỗ thiếu đều chưa
    tới lượt ⇒ việc hệ thường (không che việc của khâu đã khoá)."""
    nguon = [{"cong": "G4", "noi": "SAP §12 Alpha (α)", "gia_tri": 0.05}]
    b = _bdm_btm(chua_lam_tiep=("G6",), dang_mo="G2", khoa=("G0", "G1", "G3"))
    he = _mo_ta(_do(b, _truc(nguon=nguon)), "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and "chưa tới lượt" not in he[0]


def test_cong_thieu_co_tai_lieu_ma_khong_o_dien_chua_lam_tiep_thi_viec_he_lam_ngay():
    """G4 sau khâu mở nhưng ĐÃ có tài liệu và KHÔNG ở diện chưa làm tiếp ⇒ không đủ căn cứ gọi «chưa tới lượt»."""
    b = _bdm_btm(chua_lam_tiep=(), tai_lieu=("G0", "G1", "G2", "G3", "G4", "G10"))
    he = _mo_ta(_do(b, _truc()), "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and "chưa tới lượt" not in he[0]


def test_lech_mem_khong_bao_gio_gan_chua_toi_luot():
    """Chỉ «chưa đủ để so» mới có thể chờ khâu sau; LỆCH MỀM là hai nơi đã ghi khác nhau — việc thật, giữ nguyên."""
    nguon = [{"cong": "G3", "noi": "G3_checkpoint.alpha", "gia_tri": 0.05},
             {"cong": "G4", "noi": "SAP §12 Alpha (α)", "gia_tri": 0.01}]
    he = _mo_ta(_do(_bdm_btm(), _truc(muc="lech_mem", nguon=nguon)), "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and he[0].startswith("lech_mem") and "chưa tới lượt" not in he[0]


def test_lech_cung_van_la_vo_khoa():
    kq = _do(_bdm_btm(), _truc(muc="lech_cung"))
    assert _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong") and not _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong")


def test_nq_cu_khong_co_truong_cong_trach_nhiem_thi_viec_he_lam_ngay():
    """NQ bản cũ (không kèm `cong_trach_nhiem`) ⇒ không đủ căn cứ ⇒ giữ hành vi cũ, không tự suy «chưa tới lượt»."""
    he = _mo_ta(_do(_bdm_btm(), _truc(trach=None)), "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and "chưa tới lượt" not in he[0]


def test_ham_phan_loai_truc_tiep():
    kq = {"da_khoa": ["G0", "G1", "G3"], "chua_lam_tiep": ["G4"], "co_tai_lieu": ["G0", "G1", "G2", "G3", "G4"],
          "khau_can_hoan_thien": "G2", "khau_dang_mo": "G2"}
    assert G._nguon_thieu_chua_toi_luot(_truc(), kq) == ["G4", "G10"]
    assert G._nguon_thieu_chua_toi_luot(_truc(trach=["G3"]), kq) == []  # không thiếu gì ⇒ []
    assert G._nguon_thieu_chua_toi_luot(_truc(trach=["G3", "G2"]), kq) == []  # G2 đang mở ⇒ đã tới lượt
    # Khâu đang mở dù CHƯA có tài liệu vẫn là khâu hiện tại — không bao giờ «chưa tới».
    kq_mo_chua_tl = dict(kq, co_tai_lieu=["G0", "G1", "G3", "G4"])
    assert G._nguon_thieu_chua_toi_luot(_truc(trach=["G3", "G2"]), kq_mo_chua_tl) == []
    # Dữ liệu mâu thuẫn có chủ ý: cổng ĐÃ KHOÁ mà vẫn nằm trong «chưa làm tiếp» ⇒ khoá thắng (đã qua thì phải có nguồn).
    kq_khoa = dict(kq, da_khoa=["G0", "G1", "G3", "G4"], chua_lam_tiep=["G4"])
    assert G._nguon_thieu_chua_toi_luot(_truc(trach=["G3", "G4"]), kq_khoa) == []
    kq_khong_mo = dict(kq, khau_can_hoan_thien=None, khau_dang_mo=None, chua_lam_tiep=[])
    assert G._nguon_thieu_chua_toi_luot(_truc(), kq_khong_mo) == []  # không biết khâu mở ⇒ không suy


def test_nq_kem_cong_trach_nhiem_cho_moi_truc(tmp_path):
    """NQ thật: mọi trục trong JSON mang `cong_trach_nhiem` đúng TRUC_THEO_CONG (governor đọc trường này)."""
    out = tmp_path / "zz-rong"
    out.mkdir()
    r = NQ.doi_chieu(out)
    assert r["thong_so"]
    for k in r["thong_so"]:
        assert k["cong_trach_nhiem"] == list(NQ.TRUC_THEO_CONG.get(k["ma"], ())), k["ma"]
    assert any(k["ma"] == "alpha" and k["cong_trach_nhiem"] == TRACH_ALPHA for k in r["thong_so"])


def _khong_cho(kq):
    return not kq["cho_toi_luot"]


def test_viec_he_lam_ngay_khong_lot_vao_nhom_cho():
    """Ba ca «việc hệ làm ngay» ở trên: nhóm ⏳ phải rỗng (không giấu việc hiện tại vào nhóm chờ)."""
    b_mo_g4 = _bdm_btm(chua_lam_tiep=("G6",), dang_mo="G4", khoa=("G0", "G1", "G2", "G3"))
    assert _khong_cho(_do(b_mo_g4, _truc()))
    assert _khong_cho(_do(_bdm_btm(), _truc(trach=None)))
    nguon = [{"cong": "G3", "noi": "a", "gia_tri": 0.05}, {"cong": "G4", "noi": "b", "gia_tri": 0.01}]
    assert _khong_cho(_do(_bdm_btm(), _truc(muc="lech_mem", nguon=nguon)))


def test_chi_con_viec_cho_toi_luot_thi_ket_luan_cho_nguoi_khong_phai_co_viec_he():
    """Đúng hình C1a 03/12: mọi việc hệ của khâu cần hoàn thiện (G5) đều chờ cổng tiền đề G2/G4 (chữ ký người) ⇒ phần
    của hệ HIỆN TẠI đã xong ⇒ CHO_NGUOI (không còn «🤖 hệ còn 6 việc» trên hòm việc)."""
    tn = {"agent_con_viec": [], "chua_phan_cong": [],
          "cho_nguoi": [{"id": "G5-HUMAN-01", "label": "PI phê duyệt G5", "vai": "DATA_MANAGER"}],
          "cho_cong_truoc": [{"id": "G5-AUTO-05", "viec": "Hoàn tất G2 IRB/IEC và G4 SAP trong approval ledger"},
                             {"id": "G5-AUTO-06", "viec": "Nạp dữ liệu — chưa tới lượt: chờ G5-AUTO-05 (G2, G4)"}]}
    b = _bdm(dang_mo="G2", can_ht="G5", khoa=("G0", "G1", "G3", "G4"))
    b["chua_lam_tiep"] = ["G6", "G10"]
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(b), ""),
                                  hoi_dong_cong_py__trach_nhiem=(1, _j(tn), "")), [])
    assert not kq["viec_he"] and len(_mo_ta(kq, "cho_toi_luot", "hoi_dong_cong")) == 2
    assert kq["ket_luan"] == "CHO_NGUOI"
    assert any(ly.startswith("cho_toi_luot: 2 mục") for ly in kq["ly_do_ket_luan"])


def test_cho_toi_luot_khong_bao_gio_thanh_da_khoa_het():
    """Dữ liệu mâu thuẫn (không thấy khâu đang mở mà vẫn có việc ⏳) ⇒ ⚪, không bao giờ 🟢 «mọi khâu đã khoá»."""
    kq = {"vo_khoa": [], "viec_he": [], "cho_toi_luot": [{"nguon": "x", "mo_ta": "y"}], "cho_nguoi": [],
          "goi_ky": [], "cong_chan_bao": [], "khong_do": [], "khau_dang_mo": None, "da_khoa": list(G.CONG)}
    assert G.ket_luan(kq) == "KHONG_DO_DUOC"


def test_luot_dem_va_bao_cao_hien_nhom_cho_toi_luot():
    """Lượt đếm nhóm ⏳ vào tổng + mã thoát 1 (còn việc), báo cáo một trang in nhóm ⏳ — không mất dấu."""
    kq = G.luot([ST], Chay(buoc_dang_mo_py=(1, _j(_bdm_btm()), ""), nhat_quan_xuyen_cong_py=_nq(_truc())))
    assert kq["tong"]["cho_toi_luot"] == 1 and kq["tong"]["viec_he"] == 0 and kq["ma_thoat"] in (1, 2)
    md = G.bao_cao_md(kq)
    assert "⏳ Chờ tới lượt" in md and "chưa tới lượt: nguồn còn thiếu ở G4, G10" in md
    assert "chờ tới lượt 1" in md
