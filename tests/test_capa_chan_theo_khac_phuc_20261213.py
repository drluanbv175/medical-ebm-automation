"""CAPA đang mở chỉ CHẶN một khâu khi còn khắc phục dở ở khâu ≤ khâu đó (13/12/2026 — đề xuất TQ-11, chờ bác sĩ duyệt).

Lỗi thật (C1a, đo 13/12 trên cây chính): CAPA-20261203-01 (chinh, DANG_KHAC_PHUC) có phạm vi [G0, G1, G3, G4, G10];
khắc phục ở G0/G1/G3 đã xong, còn dở ở G4/G10. Luật cũ `nguyen_tac_cong._capa_chan` chặn MỌI khâu ≤ G10 tới khi CAPA
ĐÓNG — mà CAPA chỉ đóng được sau khi sửa xong G10 ⇒ vòng khoá chết (G0→G3 phải chờ G10). Câu chữ nguyên tắc NTC-XN đã
duyệt: «CAPA mở ẢNH HƯỞNG TỚI KHÂU ĐÓ» — khắc phục ở khâu K chỉ đổi K và khâu sau K.

Luật mới (`capa.khau_khac_phuc_con_do`, FAIL-CLOSED): CAPA chưa tới bước khắc phục, danh sách khắc phục rỗng/hỏng, khâu
lạ ⇒ vẫn CHẶN; hành động «xong» mà không có căn cứ kiểm được ⇒ vẫn CHẶN; CAPA không chặn thì GHI vào trung thực (minh
bạch). Chuỗi lý do chặn giữ nguyên khuôn cũ. Fixture tự dựng, ngoại tuyến — không đọc/ghi exports thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import cham_diem_nghien_cuu as S  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
import qms_chung as Q  # noqa: E402

ST = "de-tai-capa-theo-kp"
MA = "CAPA-20261203-01"
BC = [{"loai": "lenh", "gia_tri": "python3 tools/chuan_khoa.py kiem --study x --cong G0"}]


def _kp(khau, xong=True, bang_chung=BC):
    return {"khau": khau, "mo_ta": f"sửa {khau}", "xong": xong, "bang_chung": bang_chung}


def _capa(trang_thai="DANG_KHAC_PHUC", muc_do="chinh", pham_vi=("G0", "G1", "G3", "G4", "G10"), khac_phuc=None,
          ma=MA):
    kp = khac_phuc if khac_phuc is not None else [_kp("G0"), _kp("G1"), _kp("G3"), _kp("G4", xong=False),
                                                  _kp("G10", xong=False)]
    return {"schema": "capa/v1", "ma": ma, "trang_thai": trang_thai, "muc_do": muc_do,
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": list(pham_vi)}, "khac_phuc": kp}


# ───────────────────────────────────────────────────────────────── hàm phân định (nguồn duy nhất)
@pytest.mark.parametrize("gate,mong", [
    ("G0", []), ("G1", []), ("G2", []), ("G3", []), ("G4", ["G4"]), ("G9", ["G4"]), ("G10", ["G4", "G10"]),
])
def test_khau_con_do_ca_that_c1a(gate, mong):
    assert C.khau_khac_phuc_con_do(_capa(), gate) == mong


@pytest.mark.parametrize("kp", [
    [_kp("G0", bang_chung=[])],                                     # «xong» mà không có căn cứ
    [_kp("G0", bang_chung=None)],
    [_kp("G0", bang_chung=[{"loai": "khong-co", "gia_tri": "x"}])],  # căn cứ sai loại
    [_kp("G0", bang_chung=[{"loai": "lenh", "gia_tri": ""}])],       # căn cứ rỗng
    [_kp("G0", xong=False)],
    [_kp("G0", xong="true")],                                       # chỉ True mới là xong
])
def test_khac_phuc_chua_du_thi_khau_con_do(kp):
    assert C.khau_khac_phuc_con_do(_capa(khac_phuc=kp + [_kp("G4", xong=False)]), "G1") == ["G0"]


@pytest.mark.parametrize("capa,gate", [
    (_capa(trang_thai="MO"), "G0"),
    (_capa(trang_thai="DA_PHAN_TICH"), "G0"),
    (_capa(khac_phuc=[]), "G0"),
    (dict(_capa(), khac_phuc="G0"), "G0"),
    (_capa(khac_phuc=[_kp("G0"), "G1"]), "G0"),
    (_capa(khac_phuc=[_kp("G0"), {"mo_ta": "thiếu khâu", "xong": True, "bang_chung": BC}]), "G0"),
    (_capa(khac_phuc=[_kp("G0"), _kp("G11")]), "G0"),
    (_capa(), "G11"),
])
def test_khong_phan_dinh_duoc_la_none(capa, gate):
    assert C.khau_khac_phuc_con_do(capa, gate) is None


def test_khau_khac_phuc_sau():
    assert C.khau_khac_phuc_sau(_capa(), "G3") == ["G4", "G10"]
    assert C.khau_khac_phuc_sau(_capa(), "G4") == ["G10"]
    assert C.khau_khac_phuc_sau(_capa(), "G11") == []
    xong_g4 = _capa(khac_phuc=[_kp("G0"), _kp("G4"), _kp("G10", xong=False)])
    assert C.khau_khac_phuc_sau(xong_g4, "G3") == ["G10"]


# ───────────────────────────────────────────────────────────────── chốt trình ký (NTC-XN) — đọc tệp CAPA thật
@pytest.fixture()
def qd(tmp_path):
    q = Q.thu_muc_qms(ST, tmp_path)
    (q / "CAPA").mkdir(parents=True)
    return q


def _ghi(q, capa):
    Q.ghi_json(q / "CAPA" / f"{capa['ma']}.json", capa)


def test_khac_phuc_khau_truoc_xong_thi_khong_chan_va_ghi_trung_thuc(qd):
    _ghi(qd, _capa())
    for g in ("G0", "G1", "G2", "G3"):
        chan, ghi = N._phan_dinh_capa(qd, g)
        assert chan == [] and N._capa_chan(qd, g) == []
        assert len(ghi) == 1 and MA in ghi[0] and f"không chặn {g}" in ghi[0] and "G4, G10" in ghi[0]


def test_con_khac_phuc_do_thi_chan_dung_khuon_cu(qd):
    _ghi(qd, _capa())
    chan, ghi = N._phan_dinh_capa(qd, "G4")
    assert chan == [f"CAPA {MA} (chinh, DANG_KHAC_PHUC) còn mở ở G0, G1, G3, G4"] and ghi == []
    assert chan[0].startswith(N.TIEN_TO_CAPA)


@pytest.mark.parametrize("capa", [
    _capa(trang_thai="MO"),
    _capa(trang_thai="DA_PHAN_TICH"),
    _capa(khac_phuc=[]),
    _capa(khac_phuc=[_kp("G0", bang_chung=[]), _kp("G4", xong=False)]),
    _capa(muc_do="nghiem_trong", khac_phuc=[_kp("G0", xong=False)]),
])
def test_fail_closed_van_chan(qd, capa):
    _ghi(qd, capa)
    chan, ghi = N._phan_dinh_capa(qd, "G1")
    assert len(chan) == 1 and chan[0].startswith(f"CAPA {MA} (") and ghi == []


@pytest.mark.parametrize("capa", [
    _capa(muc_do="nho", trang_thai="MO"),
    _capa(trang_thai="DONG"),
    _capa(trang_thai="HUY"),
    _capa(pham_vi=("G5",), khac_phuc=[_kp("G5", xong=False)]),
])
def test_khong_lien_quan_thi_khong_chan_khong_ghi(qd, capa):
    _ghi(qd, capa)
    assert N._phan_dinh_capa(qd, "G1") == ([], [])


def test_hai_capa_moi_cai_phan_dinh_rieng(qd):
    _ghi(qd, _capa())
    _ghi(qd, _capa(ma="CAPA-20261213-02", pham_vi=("G1",), khac_phuc=[_kp("G1", xong=False)]))
    chan, ghi = N._phan_dinh_capa(qd, "G2")
    assert chan == ["CAPA CAPA-20261213-02 (chinh, DANG_KHAC_PHUC) còn mở ở G1"]
    assert len(ghi) == 1 and MA in ghi[0]


# ───────────────────────────────────────────────────────────────── trinh_ky trọn đường
@pytest.fixture()
def out(tmp_path):
    o = tmp_path / "exports" / ST
    o.mkdir(parents=True)
    (o / "study_meta.json").write_text(json.dumps({"gate_params": {}}), encoding="utf-8", newline="\n")
    (Q.thu_muc_qms(ST, tmp_path) / "CAPA").mkdir(parents=True)
    return o


XANH = [{"ma": "NTC-G2-1", "ten": "a", "mau": "🟢", "ly_do": "3/3", "tieu_chi": ["G2-AUTO-03"]}]
TRACH_XONG = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "cho_nguoi": [
    {"id": "G2-HUMAN-01", "vai": "IRB", "viec": "Hội đồng ghi quyết định", "chuan_bi": "G2-T1"}],
    "agent_con_viec": [], "cho_cong_truoc": [], "hoi_dong_treo": None, "chat_luong_chua_bao_dam": []}


def test_trinh_ky_khau_truoc_da_khac_phuc_thi_duoc_trinh(out):
    _ghi(Q.thu_muc_qms(ST, out.parent.parent), _capa())
    kq = N.trinh_ky(ST, "G2", out, trach=dict(TRACH_XONG), nguyen_tac=XANH)
    assert kq["trang_thai"] == "DUOC_TRINH" and kq["ly_do_chan"] == []
    assert any(MA in x and "không chặn G2" in x for x in kq["trung_thuc"])


def test_trinh_ky_khau_con_do_thi_van_chan(out):
    _ghi(Q.thu_muc_qms(ST, out.parent.parent), _capa(khac_phuc=[_kp("G0"), _kp("G1", xong=False)]))
    kq = N.trinh_ky(ST, "G2", out, trach=dict(TRACH_XONG), nguyen_tac=XANH)
    assert kq["trang_thai"] == "CHUA_DUOC_TRINH" and kq["ly_do_chan"] == [
        f"CAPA {MA} (chinh, DANG_KHAC_PHUC) còn mở ở G0, G1"]


# ───────────────────────────────────────────────────────────────── bộ chấm điểm dùng CÙNG luật
QMS_TOT = {"vet_ok": True, "so_khoa": {"do": [], "vang": [], "xanh": ["G1"], "chua_chup": False}}


@pytest.mark.parametrize("capa,gate,chua_dat", [
    (_capa(), "G1", 0),
    (_capa(), "G4", 1),
    (_capa(trang_thai="MO"), "G1", 1),
    (_capa(khac_phuc=[_kp("G1", bang_chung=[]), _kp("G4", xong=False)]), "G1", 1),
])
def test_cham_diem_cung_luat(capa, gate, chua_dat):
    t = S.truc_chat_luong(gate, dict(QMS_TOT, capa=[capa]), True)
    assert t["chua_dat"] == chua_dat
    if not chua_dat:
        assert any(x.startswith("ℹ CAPA") and MA in x for x in t["chi_tiet"])
