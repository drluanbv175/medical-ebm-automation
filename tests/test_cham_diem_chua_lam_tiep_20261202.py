# -*- coding: utf-8 -*-
"""Kiểm vá 02/12/2026 của bộ chấm điểm: cổng «chưa được làm tiếp» (đứng sau khâu cần hoàn thiện) KHÔNG được chấm.

Lỗi thật đo sống trên cây chính 02/12/2026 (sau khi #466 gộp):
  • btm-dtd2: G2 là khâu cần hoàn thiện, G4 đứng sau (buoc_dang_mo: «chưa được làm tiếp») — bảng điểm vẫn chấm G4
    «CHO_NGUOI 60,8», tức mời người ký G4 khi G2 còn mở, trái nguyên tắc tổng «chỉ chuyển sang bước tiếp theo khi bước
    hiện tại đã đạt chuẩn»;
  • cả hai đề tài: G6 (và G10 của C1a) đứng sau khâu mở nhưng bị chấm «CHUA_DAT» ⇒ cổng «đã bắt đầu» không bao giờ có
    điểm ⇒ điểm đề tài vĩnh viễn không tính được, đồng thời đẩy việc «hệ còn việc» sang khâu sau.
Hợp đồng khoá ở đây: (a) vị trí CHUA_LAM_TIEP của buoc_dang_mo ⇒ trạng thái CHUA_LAM_TIEP, không chấm, không gọi bộ
chấm cổng, không tính «đã bắt đầu», không làm mã thoát đỏ; (b) cổng khoá ngoài thứ tự và khâu cần hoàn thiện VẪN chấm;
(c) không đo được chuỗi khoá ⇒ không suy vị trí (vẫn chấm như cũ); (d) hằng vị trí trùng buoc_dang_mo.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import buoc_dang_mo as BDM  # noqa: E402
import cham_diem_nghien_cuu as S  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402

QMS_TOT = {"vet_ok": True, "so_khoa": {"do": [], "vang": [], "xanh": ["G0", "G1", "G3"], "chua_chup": False},
           "capa": []}


def _nt(ma, mau, tieu_chi=()):
    return {"ma": ma, "ten": ma, "mau": mau, "ly_do": "", "tieu_chi": list(tieu_chi)}


def _tt(**cong):
    """{cổng: (co_tai_lieu, da_khoa, vi_tri)} — cổng không khai = chưa có tài liệu."""
    def do(study, out):
        ra = {}
        for g in S.CONG:
            co, khoa, vt = cong.get(g, (False, False, BDM.CHUA_TOI_LUOT))
            ra[g] = {"co_tai_lieu": co, "da_khoa": khoa, "vi_tri": vt}
        return ra
    return do


class _BoCham:
    """Bộ chấm cổng giả có ghi lại cổng đã được gọi."""

    def __init__(self, theo_cong):
        self.theo_cong, self.da_goi = theo_cong, []

    def __call__(self, study, g, out):
        self.da_goi.append(g)
        hang, cho = self.theo_cong.get(g, ([{"id": "X", "status": "PASS"}], []))
        return {"status": "READY", "hang": hang, "do_duoc": True, "cho_nguoi": list(cho)}


def _nguyen_tac(g, hang, do):
    xau = [h["id"] for h in hang if h["status"] != "PASS"]
    return [_nt(f"N-{g}", NTC.VANG if xau else NTC.XANH, xau or ["X"])]


def _chay(trang_thai, cham_cong, **kw):
    kw.setdefault("qms", lambda study, out: QMS_TOT)
    kw.setdefault("nguyen_tac", _nguyen_tac)
    return S.cham("ST", Path("/khong/ton/tai"), trang_thai=trang_thai, cham_cong=cham_cong, **kw)


def _cong(kq, g):
    return next(r for r in kq["cong"] if r["gate"] == g)


# Tái hiện đúng bố cục btm-dtd2 đo 02/12/2026: G0/G1 khoá · G2 khâu cần hoàn thiện (chỉ còn việc người) · G3 khoá
# ngoài thứ tự · G4 + G6 chưa được làm tiếp (có tài liệu) · còn lại chưa tới lượt.
BTM = dict(G0=(True, True, BDM.DA_KHOA), G1=(True, True, BDM.DA_KHOA),
           G2=(True, False, BDM.KHAU_CAN_HOAN_THIEN), G3=(True, True, BDM.KHOA_NGOAI_THU_TU),
           G4=(True, False, BDM.CHUA_LAM_TIEP), G6=(True, False, BDM.CHUA_LAM_TIEP))
BO_CHAM_BTM = {"G2": ([{"id": "G2-HUMAN-01", "status": "REVIEW"}], ["G2-HUMAN-01"]),
               "G4": ([{"id": "G4-HUMAN-01", "status": "REVIEW"}], ["G4-HUMAN-01"]),
               "G6": ([{"id": "G6-AUTO-00", "status": "BLOCK"}], [])}


def test_hang_vi_tri_trung_buoc_dang_mo():
    assert S.VI_TRI_CHUA_LAM_TIEP == BDM.CHUA_LAM_TIEP
    assert "CHUA_LAM_TIEP" in S.TRANG_THAI and set(S.KHONG_CHAM) == {"CHUA_TOI", "CHUA_LAM_TIEP"}


def test_btm_g4_khong_con_moi_nguoi_ky_khi_g2_con_mo():
    bo = _BoCham(BO_CHAM_BTM)
    kq = _chay(_tt(**BTM), bo)
    g4, g6 = _cong(kq, "G4"), _cong(kq, "G6")
    assert g4["trang_thai"] == "CHUA_LAM_TIEP" and g4["diem"] is None and g4["truc"] is None
    assert g6["trang_thai"] == "CHUA_LAM_TIEP" and g6["diem"] is None
    assert "sinh lại" in g4["ly_do"]
    assert "G4" not in bo.da_goi and "G6" not in bo.da_goi  # không chấm bản tài liệu sẽ bị thay


def test_btm_khau_can_hoan_thien_va_khoa_ngoai_thu_tu_van_cham():
    kq = _chay(_tt(**BTM), _BoCham(BO_CHAM_BTM))
    assert _cong(kq, "G2")["trang_thai"] == "CHO_NGUOI" and _cong(kq, "G2")["diem"] is not None
    assert _cong(kq, "G3")["trang_thai"] == "DAT" and _cong(kq, "G3")["diem"] == 100.0


def test_btm_diem_de_tai_tinh_duoc_khi_moi_cong_da_bat_dau_do_du():
    kq = _chay(_tt(**BTM), _BoCham(BO_CHAM_BTM))
    assert kq["do_phu_cong"] == "4/4"  # G0 G1 G2 G3 — G4/G6 không tính «đã bắt đầu»
    assert kq["diem_de_tai"] is not None
    assert kq["dem"]["CHUA_LAM_TIEP"] == 2 and kq["dem"]["CHUA_DAT"] == 0
    assert S.ma_thoat(kq) == 0  # CHUA_LAM_TIEP không làm mã thoát đỏ


def test_chuoi_khoa_hong_khong_suy_vi_tri(monkeypatch):
    def hong(study, out):
        raise OSError("không đọc được")
    monkeypatch.setattr(S, "_co_tai_lieu_that", lambda out, g: g in ("G0", "G4"))
    kq = _chay(hong, _BoCham(BO_CHAM_BTM))
    assert _cong(kq, "G4")["trang_thai"] != "CHUA_LAM_TIEP" and _cong(kq, "G4")["truc"] is not None
    assert kq["khong_do"]


def test_trang_thai_that_chuyen_vi_tri(monkeypatch):
    gia = {"cong": [{"gate": "G4", "co_tai_lieu": True, "da_khoa": False, "vi_tri": BDM.CHUA_LAM_TIEP}]}
    monkeypatch.setattr(BDM, "phan_tich", lambda study, out: gia)
    assert S._trang_thai_that("ST", Path("/x"))["G4"]["vi_tri"] == BDM.CHUA_LAM_TIEP


def test_bao_cao_in_ro_chua_lam_tiep():
    van = S.in_bao_cao(_chay(_tt(**BTM), _BoCham(BO_CHAM_BTM)))
    dong_g4 = next(d for d in van.splitlines() if d.strip().startswith("G4"))
    assert "CHUA_LAM_TIEP" in dong_g4 and "sinh lại sau khi khâu mở được khoá" in dong_g4
    assert "CHUA_LAM_TIEP" in van.split("Công thức:")[1]  # công thức nói rõ cổng nào không tính «đã bắt đầu»
