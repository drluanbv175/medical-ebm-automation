"""Kiểm toán khoá: khâu sau chỉ hỏng vì khâu trước đang sửa trong CAPA CHƯA ĐÓNG có liệt kê khâu sau (08/12/2026).

Lỗi thật (BTM, đo 08/12 trên cây chính): CAPA-20261203-01 (DANG_KHAC_PHUC) khai `khau_phai_mo_lai` [G0, G1, G3]; G1 đã
mở lại và khoá v2, G0/G3 chưa mở; sổ khoá không còn `mo_boi_capa`. `chuan_khoa kiem-toan` báo cả G0/G1/G3 «🔴 khoá
hiện có KHÔNG đạt chuẩn — mở CAPA, sửa tại nguồn» với lý do DUY NHẤT «CAPA CAPA-20261203-01 … còn mở ở …» ⇒ đề xuất mở
CAPA cho đúng việc CAPA đang mở đã quản; governor xếp vỡ khoá.

Ràng buộc: KHÔNG nới chuẩn — `ket` vẫn CHUA_DAT, lý do giữ nguyên; CAPA đã đóng mà khâu trước vẫn hỏng ⇒ 🔴; CAPA không
liệt kê khâu ⇒ 🔴; còn lý do khác ⇒ 🔴; không đo được CAPA ⇒ 🔴 + ⚪. Fixture tự dựng, ngoại tuyến — không đọc/ghi
exports thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
for _p in (str(_TESTS.parent / "tools"), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chuan_khoa as CK  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST as ST_GOV  # noqa: E402
from test_governor_nghien_cuu_20261201 import Chay, _j, _mo_ta  # noqa: E402

ST = "de-tai-cho-capa"
MA = "CAPA-20261203-01"
TAC = {"vai": "he_thong", "ma": "test"}


def _ly(*cong: str, trang_thai: str = "DANG_KHAC_PHUC", ma: str = MA) -> str:
    return f"CAPA {ma} (chinh, {trang_thai}) còn mở ở {', '.join(cong)}"


def _dung(goc: Path, *, trang_thai="DANG_KHAC_PHUC", pham_vi=("G0", "G1"), mo_lai=("G0", "G1", "G3"),
          khong_mo=None, mo_khoa=("G1",), so=None) -> Path:
    """Đề tài giả hình BTM 08/12: sổ G0 v1 · G1 v2 · G3 v1; CAPA + vết MO_KHOA theo `mo_khoa`."""
    qd = Q.thu_muc_qms(ST, goc)
    (qd / "CAPA").mkdir(parents=True, exist_ok=True)
    Q.ghi_json(qd / "SO_KHOA.json", {"schema": "so_khoa/v2", "cong": so if so is not None else {
        "G0": {"phien_ban_hien_hanh": 1}, "G1": {"phien_ban_hien_hanh": 2}, "G3": {"phien_ban_hien_hanh": 1}}})
    ah = {"khau_phai_mo_lai": list(mo_lai)}
    if khong_mo:
        ah["ly_do_khong_mo"] = khong_mo
    Q.ghi_json(qd / "CAPA" / f"{MA}.json", {"schema": "capa/v1", "ma": MA, "trang_thai": trang_thai,
                                            "muc_do": "chinh", "pham_vi": {"loai": "de_tai", "cong": list(pham_vi)},
                                            "anh_huong": ah})
    for g in mo_khoa:
        V.ghi_su_kien(qd, "MO_KHOA", g, TAC, f"mở {g} theo {MA}", {"capa": MA})
    return qd


def _nguon(tk: dict, chua_do: dict | None = None, do_them: dict | None = None):
    def ba(study, gate, out):
        ly = list(tk.get(gate, []))
        return NT5.tk_dat(gate, trang_thai="CHUA_DUOC_TRINH" if ly else "DA_XAC_NHAN", ly_do_chan=ly)

    def tr(out, study, gate, meta):
        return CK._truc((do_them or {}).get(gate, ()), (chua_do or {}).get(gate, ()))

    # QĐ-5 (21/12/2026): fixture mô phỏng đề tài ĐÃ ĐO ĐỦ ngoài trục ba_truc — kiểm máy trên bản ứng viên đã chạy
    # (luật QĐ-5 kiểm riêng ở tests/test_khoa_hai_pha_qd5_20261221.py).
    return {"ba_truc": ba, "ma_tran": lambda s, o: {"o": {}}, "thong_so": lambda s, o: [], "trich_dan": tr,
            "ung_vien": lambda s, g, o: ([], [])}


TK_BTM = {"G0": [_ly("G0")], "G1": [_ly("G0", "G1")], "G3": [_ly("G0", "G1")]}


def _kiem(goc: Path, tk=None, **kw):
    return CK.kiem_toan_de_tai(ST, goc, nguon=_nguon(tk if tk is not None else TK_BTM, **kw),
                               trang_thai=lambda s, o: {})


def _loai(kt):
    return {x["gate"]: x["loai"] for x in kt["khau"]}


# ───────────────────────────────────────────────────────────────────────────── ca thật BTM
def test_ca_that_btm_khong_con_de_xuat_capa_moi(tmp_path):
    _dung(tmp_path)
    kt = _kiem(tmp_path)
    assert _loai(kt) == {"G0": "PHAI_MO_LAI_THEO_CAPA", "G1": "CHO_KHAU_TRUOC_CAPA", "G3": "CHO_KHAU_TRUOC_CAPA"}
    k = {x["gate"]: x for x in kt["khau"]}
    # không nới chuẩn: kết luận chuẩn và lý do giữ nguyên
    assert all(x["ket"] == CK.CHUA_DAT for x in kt["khau"])
    assert k["G3"]["do"] == [f"[ba_truc] {_ly('G0', 'G1')}"]
    assert k["G3"]["theo_capa"]["khau_truoc"] == ["G0"] and k["G3"]["theo_capa"]["phai_mo_lai"] is True
    assert k["G1"]["theo_capa"]["khau_truoc"] == ["G0"] and k["G1"]["theo_capa"]["phai_mo_lai"] is False
    assert CK.ket_de_tai(kt) == CK.CON_VIEC_MO
    assert kt["dem"]["CHO_KHAU_TRUOC_CAPA"] == 2 and kt["dem"]["KHOA_KHONG_DAT"] == 0
    ra = CK.in_kiem_toan(kt)
    assert f"chờ khâu trước khoá lại ({MA}: G0)" in ra
    assert "mở CAPA, sửa tại nguồn" not in ra and "🔴" not in ra


def test_capa_dong_ma_khau_truoc_van_hong_la_do(tmp_path):
    """CAPA đóng ⇒ không còn CAPA giữ khâu: lý do còn lại (khâu trước hỏng) ⇒ 🔴 như cũ."""
    _dung(tmp_path, trang_thai="DONG")
    tk = {"G3": ["cổng tiền đề chưa đạt: G1-AUTO-01 — mục tiêu chưa khớp"]}
    kt = _kiem(tmp_path, tk)
    assert _loai(kt)["G3"] == "KHOA_KHONG_DAT" and CK.ket_de_tai(kt) == CK.CHUA_DAT
    # lý do CAPA «treo» của một CAPA đã đóng cũng không được tha
    kt = _kiem(tmp_path, {"G3": [_ly("G0", "G1", trang_thai="DONG")]})
    assert _loai(kt)["G3"] == "KHOA_KHONG_DAT" and CK.ket_de_tai(kt) == CK.CHUA_DAT


def test_capa_khong_liet_ke_khau_sau_la_do(tmp_path):
    _dung(tmp_path, mo_lai=("G0", "G1"))
    kt = _kiem(tmp_path)
    assert _loai(kt)["G3"] == "KHOA_KHONG_DAT" and CK.ket_de_tai(kt) == CK.CHUA_DAT


def test_con_ly_do_khac_la_do(tmp_path):
    _dung(tmp_path)
    kt = _kiem(tmp_path, do_them={"G3": ["34445940: đã bị LOẠI khỏi danh mục"]})
    assert _loai(kt)["G3"] == "KHOA_KHONG_DAT" and CK.ket_de_tai(kt) == CK.CHUA_DAT


def test_ly_do_cua_capa_khac_khong_liet_ke_la_do(tmp_path):
    _dung(tmp_path)
    kt = _kiem(tmp_path, {**TK_BTM, "G3": [_ly("G0", "G1"), _ly("G2", ma="CAPA-20261207-09")]})
    assert _loai(kt)["G3"] == "KHOA_KHONG_DAT"


def test_ly_do_khong_mo_tinh_la_da_liet_ke(tmp_path):
    """Người đã xét G3 không phải mở lại (`ly_do_khong_mo`) ⇒ G3 thuộc CAPA, chỉ chờ G0; không phải mở lại."""
    _dung(tmp_path, mo_lai=("G0", "G1"), khong_mo={"G3": "biến số không đổi"})
    k = {x["gate"]: x for x in _kiem(tmp_path)["khau"]}
    assert k["G3"]["loai"] == "CHO_KHAU_TRUOC_CAPA" and k["G3"]["theo_capa"]["phai_mo_lai"] is False


def test_moi_khau_da_khoa_lai_thi_cho_dong_capa(tmp_path):
    _dung(tmp_path, mo_khoa=("G0", "G1", "G3"))
    kt = _kiem(tmp_path)
    assert set(_loai(kt).values()) == {"CHO_DONG_CAPA"}
    assert "chờ đánh giá hiệu lực và đóng CAPA" in kt["khau"][0]["theo_capa"]["ghi_chu"]


def test_khau_truoc_dang_mo_boi_capa_la_cho(tmp_path):
    """G0 đang mở bởi chính CAPA (mo_boi_capa) ⇒ G0 là DANG_MO_CO_KIEM_SOAT, G3 chờ G0 (chưa khoá lại)."""
    so = {"G0": {"mo_boi_capa": MA}, "G1": {"phien_ban_hien_hanh": 2}, "G3": {"phien_ban_hien_hanh": 1}}
    _dung(tmp_path, mo_khoa=("G0", "G1", "G3"), so=so)
    kt = _kiem(tmp_path, {"G1": [_ly("G0", "G1")], "G3": [_ly("G0", "G1")]})
    # mo_boi_capa có sẵn ⇒ đường 03/12 (capa_dang_mo_khau) đổi lý do thành ghi chú «chờ» — giữ nguyên hành vi cũ
    assert _loai(kt)["G0"] == "DANG_MO_CO_KIEM_SOAT" and _loai(kt)["G3"] == "KHOA_DAT"
    pl = CK.phan_loai_theo_capa("G3", [f"[ba_truc] {_ly('G0', 'G1')}"], CK.capa_chua_dong_theo_khau(
        Q.thu_muc_qms(ST, tmp_path)), so)
    assert pl["loai"] == "CHO_KHAU_TRUOC_CAPA" and pl["khau_truoc"] == ["G0"]


def test_o_chua_do_van_tinh_chua_do(tmp_path):
    """Không giấu ⚪: khoá theo CAPA còn ô chưa đo ⇒ đề tài CHUA_DO, không phải CON_VIEC_MO."""
    _dung(tmp_path)
    kt = _kiem(tmp_path, chua_do={"G3": ["toàn văn 10.1/x chưa đo được"]})
    assert _loai(kt)["G3"] == "CHO_KHAU_TRUOC_CAPA" and CK.ket_de_tai(kt) == CK.CHUA_DO


def test_capa_hong_khong_phan_loai_lai_va_bao_chua_do(tmp_path):
    qd = _dung(tmp_path)
    (qd / "CAPA" / "CAPA-20261204-01.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    kt = _kiem(tmp_path)
    assert set(_loai(kt).values()) == {"KHOA_KHONG_DAT"} and CK.ket_de_tai(kt) == CK.CHUA_DAT
    assert any("không đo được CAPA chưa đóng" in x for x in kt["loi"])


def test_phan_loai_ham_thuan_khong_ly_do_la_none():
    assert CK.phan_loai_theo_capa("G3", [], {MA: {"khau": ["G3"], "chua_mo": [], "khong_mo": []}}, {}) is None


def test_bao_cao_ghi_giu_loai_moi(tmp_path):
    _dung(tmp_path)
    kq = CK.ghi_kiem_toan(_kiem(tmp_path), tmp_path)
    bc = json.loads(Path(kq["tep"]).read_text(encoding="utf-8"))
    assert bc["ket_luan"] == CK.CON_VIEC_MO and bc["khau"][2]["theo_capa"]["capa"] == [MA]


# ───────────────────────────────────────────────────────────────────────────── governor ⑭
def test_governor_theo_capa_khong_la_vo_khoa():
    kt = (0, _j({"khau": [
        {"gate": "G0", "loai": "PHAI_MO_LAI_THEO_CAPA", "ket": "CHUA_DAT", "do": [f"[ba_truc] {_ly('G0')}"],
         "chua_do": []},
        {"gate": "G1", "loai": "CHO_KHAU_TRUOC_CAPA", "ket": "CHUA_DAT", "do": ["x"], "chua_do": []},
        {"gate": "G3", "loai": "CHO_DONG_CAPA", "ket": "CHUA_DAT", "do": ["y"], "chua_do": []}],
        "dem": {}, "loi": [], "ket_luan": "CON_VIEC_MO"}), "")
    kq = G.do_mot_de_tai(ST_GOV, Chay(chuan_khoa_py__kiem_toan=kt), [])
    assert not _mo_ta(kq, "vo_khoa", "chuan_khoa")
    he = _mo_ta(kq, "viec_he", "chuan_khoa")
    assert len(he) == 1 and he[0].startswith("G0: CAPA đang mở khai khâu này PHẢI MỞ LẠI") and "so_khoa.py mo" in he[0]
