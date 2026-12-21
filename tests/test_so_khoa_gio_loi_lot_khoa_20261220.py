"""Giờ LỖI của lần mở «lọt khoá» khi đo hiệu lực biện pháp khoá (20/12/2026).

Lời bác sĩ 03/12/2026: «Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ tiêu: không còn lần mở
khoá nào do lỗi hệ thống.» Lỗi hệ thống là «điều hệ lẽ ra phải bắt TRƯỚC khi khoá». Với LH-01 (khoá khi chuẩn chưa
đạt/chưa đo), lỗi xảy ra lúc hệ GHI KHOÁ nội dung bị mở, không phải lúc mở để sửa. Sự cố đo: luật N5 (mốc
2026-12-20T00:28:56Z) phát hiện 3 nhãn sai trong bảng G0 C1a v8 (khoá 16/12 13:21:22Z, vết #137) và BTM v5 (khoá 16/12
10:16:29Z, vết #135); lần mở CAPA G0 sau mốc N5 bị công cụ cũ báo 🔴 «biện pháp đã hiệu lực mà vẫn xảy ra» dù N5 chưa
tồn tại lúc khoá — chính N5 là cái phát hiện ra lỗi. Luật kiểm ở đây:
- LH-01: giờ lỗi = lần ghi KHOÁ cuối của khâu trước lần mở (khoá lại không đổi nội dung / chấm sống lại cũng tính);
- LH-02/LH-03 (lỗi có thể xảy ra SAU lần khoá) giữ giờ mở; không đọc được lần khoá, KHOA_BI_PHA xen giữa, hay giờ khoá
  không trước giờ mở ⇒ lùi về giờ mở (luôn chặt hơn);
- khoá SAU mốc biện pháp mới nhất mà vẫn lọt ⇒ vẫn 🔴 (tái diễn thật); mốc trùng giây lần khoá = đã hiệu lực;
- chỉ tiêu gốc (đếm thô theo giờ mở) không đổi. Fixture tự dựng trong thư mục tạm, ngoại tuyến, đồng hồ do test giữ.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

ST = "de-tai-lot-khoa"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
KHOA_DAU = "2026-12-05T08:00:00Z"   # khoá v1 — sau mốc chung 03/12
MOC_GIUA = "2026-12-10T00:00:00Z"   # mốc tăng cường LH-01 của kịch bản (giữa lần khoá và lần mở)
MO_SAU = "2026-12-12T08:00:00Z"     # lần mở do lỗi hệ thống — sau mốc tăng cường
# lần khoá + mốc THẬT của sự cố 20/12 (vết QMS hai đề tài, BIEN_PHAP_TU)
KHOA_C1A_G0_V8 = "2026-12-16T13:21:22Z"
KHOA_BTM_G0_V5 = "2026-12-16T10:16:29Z"
MOC_677 = "2026-12-16T08:56:12Z"
MOC_N5 = "2026-12-20T00:28:56Z"
MO_CAPA_N5 = "2026-12-20T10:00:00Z"  # lần mở CAPA G0 theo N5 (giả định — sau mốc N5)


def _lh(ma: str = "LH-01") -> dict:
    return {"loai": "loi_he_thong", "ma_loi": ma, "mo_ta": "3 nhãn G0 sai lọt khoá"}


def _lan(ma: str, luc: str, khoa: object = None) -> dict:
    return {"luc": luc, "sau_moc": True, "gan_co_che": None, "nguyen_nhan": _lh(ma),
            "khoa_truoc": None if khoa is None else {"stt": 9, "luc": khoa, "phien_ban": 1}}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


# ───────────────────────────────────────────────────────────── giờ lỗi: chọn đúng lần khoá trong vết (đơn vị)
def _sk(*ds: tuple) -> list:
    return [{"stt": i, "loai": lo, "doi_tuong": g, "luc": luc, "chi_tiet": ct}
            for i, (lo, g, luc, ct) in enumerate(ds, 1)]


def test_khoa_truoc_lay_lan_khoa_CUOI_cua_dung_khau():
    sk = _sk(("KHOA", "G0", "2026-12-05T08:00:00Z", {"phien_ban": 1}),
             ("KHOA", "G1", "2026-12-11T00:00:00Z", {}),                      # khâu khác, khoá sau ⇒ không lấy
             ("KHOA", "G0", "2026-12-11T09:00:00Z", {"capa": "CAPA-X"}),       # khoá lại không đổi nội dung ⇒ lấy
             ("MO_KHOA", "G0", MO_SAU, {}),
             ("KHOA", "G0", "2026-12-13T00:00:00Z", {"phien_ban": 2}))         # sau lần mở ⇒ không lấy
    kt = K._khoa_truoc(sk, sk[3])  # noqa: SLF001
    assert kt == {"stt": 3, "luc": "2026-12-11T09:00:00Z", "phien_ban": None}


def test_khoa_truoc_bo_qua_khau_khac():
    sk = _sk(("KHOA", "G0", KHOA_DAU, {"phien_ban": 1}), ("KHOA", "G3", "2026-12-11T00:00:00Z", {}),
             ("MO_KHOA", "G0", MO_SAU, {}))
    assert K._khoa_truoc(sk, sk[2])["luc"] == KHOA_DAU  # noqa: SLF001


def test_tu_choi_khoa_khong_phai_lan_khoa():
    # chấm sống lại khâu đang khoá bị TỪ CHỐI ⇒ không có lần ghi khoá mới; lần khoá trước vẫn là lúc lọt lỗi
    sk = _sk(("KHOA", "G0", KHOA_DAU, {"phien_ban": 1}), ("TU_CHOI_KHOA", "G0", "2026-12-11T00:00:00Z", {}),
             ("MO_KHOA", "G0", MO_SAU, {}))
    assert K._khoa_truoc(sk, sk[2])["luc"] == KHOA_DAU  # noqa: SLF001


def test_khoa_bi_pha_xen_giua_thi_khong_biet_gio_loi():
    sk = _sk(("KHOA", "G0", KHOA_DAU, {"phien_ban": 1}), ("KHOA_BI_PHA", "G0", "2026-12-11T00:00:00Z", {}),
             ("MO_KHOA", "G0", MO_SAU, {}))
    assert K._khoa_truoc(sk, sk[2]) is None  # noqa: SLF001


def test_khong_co_lan_khoa_nao_truoc_lan_mo():
    sk = _sk(("MO_KHOA", "G0", MO_SAU, {}), ("KHOA", "G0", "2026-12-13T00:00:00Z", {"phien_ban": 2}))
    assert K._khoa_truoc(sk, sk[0]) is None  # noqa: SLF001


# ───────────────────────────────────────────────────────────── gio_loi: chỉ LH-01, đường lùi về giờ mở
def test_lh01_dung_gio_khoa():
    assert K.gio_loi(_lan("LH-01", MO_SAU, KHOA_DAU)) == (KHOA_DAU, "khoa_truoc")


@pytest.mark.parametrize("ma", ["LH-02", "LH-03", "LH-05", "LH-04"])
def test_ma_loi_co_the_sau_khoa_giu_gio_mo(ma):
    assert ma not in K.LOI_LOT_KHOA
    assert K.gio_loi(_lan(ma, MO_SAU, KHOA_DAU)) == (MO_SAU, "luc_mo")


@pytest.mark.parametrize("khoa", [None, "không-phải-giờ", "2026-12-12T08:00:01Z"])
def test_lui_ve_gio_mo_khi_gio_khoa_khong_dung_duoc(khoa):
    # thiếu · không đọc được · SAU giờ mở ⇒ giờ mở
    assert K.gio_loi(_lan("LH-01", MO_SAU, khoa)) == (MO_SAU, "luc_mo")


def test_gio_khoa_trung_gio_mo_khong_som_hon_gio_mo():
    assert K.gio_loi(_lan("LH-01", MO_SAU, MO_SAU))[0] == MO_SAU


def test_lan_mo_khong_co_khoa_truoc_giu_hanh_vi_cu():
    lan = {"luc": MO_SAU, "nguyen_nhan": _lh(), "gan_co_che": None}  # bản ghi cũ không có khoa_truoc
    assert K.gio_loi(lan) == (MO_SAU, "luc_mo")


# ───────────────────────────────────────────────────────────── phát lại sự cố THẬT 20/12 (mốc thật BIEN_PHAP_TU)
@pytest.mark.parametrize("khoa", [KHOA_C1A_G0_V8, KHOA_BTM_G0_V5])
def test_lan_mo_capa_g0_n5_dong_vong_nho_n5_khong_do_gia(khoa):
    assert MOC_677 in K.BIEN_PHAP_TU["LH-01"] and MOC_N5 in K.BIEN_PHAP_TU["LH-01"]
    dv = K.danh_gia_dong_vong(_lan("LH-01", MO_CAPA_N5, khoa))
    assert dv["dong_vong"] is True and dv["nguon_gio_loi"] == "khoa_truoc" and dv["gio_loi"] == khoa
    assert dv["bien_phap_truoc"][-1] == MOC_677, "lọt khoá khi biện pháp lần 3 (#677) đang hiệu lực ⇒ TĂNG CƯỜNG"
    assert dv["bien_phap_sau"] == [MOC_N5], "biện pháp lần 4 (N5) có hiệu lực SAU lần khoá ⇒ đóng vòng"


def test_cung_lan_mo_neu_lay_gio_mo_thi_do_gia():
    # Hành vi cũ (giờ mở) — giữ làm đường lùi: N5 nằm TRƯỚC lần mở ⇒ «đã hiệu lực mà vẫn xảy ra».
    dv = K.danh_gia_dong_vong(_lan("LH-01", MO_CAPA_N5))
    assert dv["dong_vong"] is False and dv["bien_phap_truoc"][-1] == MOC_N5 and dv["nguon_gio_loi"] == "luc_mo"


def test_khoa_sau_moc_moi_nhat_van_lot_thi_van_do():
    khoa = "2026-12-21T00:00:00Z"  # khoá SAU N5 mà vẫn lọt ⇒ N5 chưa đủ ⇒ tái diễn thật
    dv = K.danh_gia_dong_vong(_lan("LH-01", "2026-12-22T00:00:00Z", khoa))
    assert dv["dong_vong"] is False and dv["bien_phap_truoc"][-1] == K.BIEN_PHAP_TU["LH-01"][-1]


def test_moc_trung_giay_lan_khoa_tinh_la_da_hieu_luc():
    dv = K.danh_gia_dong_vong(_lan("LH-01", "2026-12-22T00:00:00Z", MOC_N5))
    assert MOC_N5 in dv["bien_phap_truoc"] and dv["dong_vong"] is False


# ───────────────────────────────────────────────────────────── tích hợp: vết thật của công cụ → hieu_luc
@pytest.fixture(autouse=True)
def _ngoai_tuyen(monkeypatch):
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})


@pytest.fixture()
def dong_ho(monkeypatch):
    gio = [KHOA_DAU]
    monkeypatch.setattr(Q, "bay_gio", lambda: gio[0])
    return gio


@pytest.fixture()
def kich_ban(monkeypatch):
    monkeypatch.setattr(K, "BIEN_PHAP_TU", {"LH-01": [K.MOC_BIEN_PHAP, MOC_GIUA], "LH-02": [K.MOC_BIEN_PHAP],
                                            "LH-03": [K.MOC_BIEN_PHAP, MOC_GIUA]})


def _trang_thai(s, o):
    return {g: g in ("G0", "G1", "G3") for g in Q.CONG}


def _dung(goc: Path) -> tuple:
    out = goc / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}, ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    q = Q.thu_muc_qms(ST, goc)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_trang_thai)
    return q, out


def _capa(q: Path) -> str:
    ma = C.mo(q, {"muc_do": "chinh", "loai_van_de": "VD-09",
                  "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "kiểm thử giờ lỗi"},
                  "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
                  "van_de": {"mo_ta": "cần sửa G0 đã khoá", "can_cu": [{"loai": "tieu_chi", "gia_tri": "X"}]}},
             TN, study=ST)["ma"]
    C.tac_dong(q, ma, TN)
    return ma


def test_tich_hop_lot_khoa_dong_vong_va_chi_tieu_goc_van_dem(tmp_path, dong_ho, kich_ban):
    q, _ = _dung(tmp_path)                       # G0 khoá lúc KHOA_DAU (trước mốc giữa)
    ma = _capa(q)
    dong_ho[0] = MO_SAU
    K.mo(q, "G0", ma, TN, "sửa nhãn", nguyen_nhan=_lh())
    lan = K.lan_mo_khoa(q)[-1]
    assert lan["khoa_truoc"]["luc"] == KHOA_DAU and lan["khoa_truoc"]["phien_ban"] == 1
    kq = K.hieu_luc(tmp_path / "exports")
    assert kq["ket"] == "DAT" and kq["do"] == [] and len(kq["da_dong_vong"]) == 1
    x = kq["da_dong_vong"][0]
    assert f"LỌT KHOÁ lúc {KHOA_DAU}" in x and "sau lần khoá lọt lỗi" in x and MOC_GIUA in x
    assert kq["chi_tieu_goc"]["thuc_te"] == 1 and kq["chi_tieu_goc"]["dat"] is False  # đếm thô theo giờ mở


def test_tich_hop_lh03_cung_dong_thoi_gian_van_do(tmp_path, dong_ho, kich_ban):
    q, _ = _dung(tmp_path)
    ma = _capa(q)
    dong_ho[0] = MO_SAU
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=_lh("LH-03"))
    kq = K.hieu_luc(tmp_path / "exports")
    assert kq["ket"] == "KHONG_DAT" and len(kq["do"]) == 1 and "LỌT KHOÁ" not in kq["do"][0]
    assert f"mà vẫn xảy ra (lần mở {MO_SAU})" in kq["do"][0]


def test_tich_hop_khoa_lai_sau_moc_thi_gio_loi_la_lan_khoa_lai(tmp_path, dong_ho, kich_ban):
    q, out = _dung(tmp_path)
    ma1 = _capa(q)
    dong_ho[0] = "2026-12-08T00:00:00Z"
    K.mo(q, "G0", ma1, TN, "xem lại", nguyen_nhan={"loai": "quyet_dinh_bac_si", "loi_bac_si": "Xem lại G0"})
    dong_ho[0] = "2026-12-11T00:00:00Z"          # khoá lại KHÔNG đổi nội dung — SAU mốc giữa
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_trang_thai)
    ma2 = _capa(q)
    dong_ho[0] = MO_SAU
    K.mo(q, "G0", ma2, TN, "sửa nhãn", nguyen_nhan=_lh())
    lan = K.lan_mo_khoa(q)[-1]
    assert lan["khoa_truoc"]["luc"] == "2026-12-11T00:00:00Z", "lần khoá lại qua chuẩn khoá là lúc lọt lỗi"
    kq = K.hieu_luc(tmp_path / "exports")
    assert kq["ket"] == "KHONG_DAT" and len(kq["do"]) == 1
    assert "lần khoá lọt lỗi 2026-12-11T00:00:00Z" in kq["do"][0] and f"đã hiệu lực từ {MOC_GIUA}" in kq["do"][0]
    assert [s["loai"] for s in V.doc(q) if s.get("doi_tuong") == "G0" and s.get("loai") in ("KHOA", "MO_KHOA")] == [
        "KHOA", "MO_KHOA", "KHOA", "MO_KHOA"]
