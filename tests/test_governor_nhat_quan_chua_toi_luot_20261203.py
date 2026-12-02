# -*- coding: utf-8 -*-
"""Research Governor ⑤: trục nhất quán «chưa đủ để so» mà nguồn còn thiếu nằm ở khâu CHƯA TỚI LƯỢT ⇒ ghi «chưa tới
lượt», không giao như việc hệ làm ngay (03/12/2026).

Sự cố: đề tài BTM đang mở G2; G4 thuộc diện «chưa được làm tiếp» (`buoc_dang_mo`), hợp đồng SAP cũ nên phía SAP của
trục Alpha/Power rỗng ⇒ `nhat_quan_xuyen_cong` báo «chua_du: Alpha (α): chỉ có ≤ 1 nơi ghi». Governor đặt dòng này
lên đầu «🤖 Hệ làm tiếp» như thể hệ phải bổ sung ngay — tức sửa khâu SAU (G4) khi khâu trước còn mở, trái NGUYÊN TẮC
TỔNG NGHIÊN CỨU (a). Cùng loại lỗi đã vá ở mục ⑥ (hợp đồng SAP, PR y khoa #485), nay ở mục ⑤.
Cách vá: NQ kèm `cong_trach_nhiem` (TRUC_THEO_CONG) cho từng trục trong JSON (governor đo qua tiến trình con, không
import); governor lấy các cổng chịu trách nhiệm còn THIẾU nguồn có giá trị — tất cả chưa tới lượt (chưa được làm tiếp,
hoặc chưa có tài liệu và sau khâu đang mở) ⇒ gắn «chưa tới lượt». Một cổng thiếu đã tới lượt ⇒ việc hệ thường.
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
    he = _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong")
    assert len(he) == 1 and not _mo_ta(kq, "vo_khoa")
    assert he[0].startswith("chua_du: Alpha (α)")  # mô tả gốc của NQ vẫn đứng đầu (truy vết)
    assert "chưa tới lượt" in he[0]
    assert "G4" in he[0] and "G10" in he[0]  # nêu đúng các cổng còn thiếu nguồn
    assert "sau khi G2 khoá" in he[0]  # điều kiện tới lượt nêu đúng khâu đang mở


def test_nguon_rong_khong_tinh_la_co():
    """NQ giữ nguồn G4 với gia_tri None ⇒ G4 vẫn là cổng THIẾU — vẫn «chưa tới lượt», không bị coi là đã có nguồn."""
    nguon = [{"cong": "G3", "noi": "G3_checkpoint.alpha", "gia_tri": 0.05},
             {"cong": "G4", "noi": "SAP §12 Alpha (α)", "gia_tri": None},
             {"cong": "G4", "noi": "SAP §2", "gia_tri": ""}]
    he = _mo_ta(_do(_bdm_btm(), _truc(nguon=nguon)), "viec_he", "nhat_quan_xuyen_cong")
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
