"""Bước 3 bác sĩ duyệt 03/12/2026 — quyết định chạm khâu đã khoá phải kèm ĐỦ danh sách khâu bị ảnh hưởng.

Nguyên văn: «Khi bác sĩ ra quyết định mới chạm tới khâu đã khoá: gói trình phải kèm đủ danh sách các khâu bị ảnh hưởng
(lấy từ `phan_tich_tac_dong.py`). Thiếu danh sách đó thì máy chặn.»

Chặn ở ba chỗ: `capa chuyen` (từ DA_PHAN_TICH trở đi) · `capa cap-nhat` (bản ghi phải còn hợp lệ) · `so_khoa mo` (kể cả
CAPA còn ở MO — lỗ cũ: CAPA chưa phân tích đã mở khoá được). Fixture tự dựng trong thư mục tạm, ngoại tuyến; mỗi luật
có ca DƯƠNG và ca ÂM.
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


@pytest.fixture(autouse=True)
def _nguyen_nhan_mo(monkeypatch):
    """Bước 4 (03/12/2026): `so_khoa.mo` bắt buộc nguyên nhân — test cũ (không đo nguyên nhân) được tiêm mặc định
    «quyết định mới của bác sĩ»; test nào truyền `nguyen_nhan` thì giữ nguyên của nó."""
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))

ST = "de-tai-tac-dong"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
PHAN_TICH = {
    "nguyen_nhan_goc": {"phuong_phap": "5_tai_sao", "chuoi": ["PICO đổi", "quyết định mới", "khâu sau đọc PICO"],
                        "ket_luan": "quyết định mới của bác sĩ đổi PICO"},
    "anh_huong": {"nguoi_tham_gia": False, "du_lieu": False, "ket_qua": True, "khau_phai_mo_lai": ["G0"]},
    "hieu_chinh_tuc_thi": "dừng sinh khâu sau tới khi sửa xong G0",
}
KHAC_PHUC = {
    "khac_phuc": [{"mo_ta": "sửa PICO tại G0", "khau": "G0", "xong": False}],
    "phong_ngua": [{"mo_ta": "chốt tác động", "loai": "chot_may", "chot": "tests/test_x.py", "xong": False}],
}
XONG = {
    "khac_phuc": [{"mo_ta": "sửa PICO tại G0", "khau": "G0", "xong": True,
                   "bang_chung": [{"loai": "commit", "gia_tri": "abc1234"}]}],
    "phong_ngua": [{"mo_ta": "chốt tác động", "loai": "chot_may", "chot": "tests/test_x.py", "xong": True}],
}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


@pytest.fixture(autouse=True)
def _ngoai_tuyen(monkeypatch):
    """Chuẩn khoá DAT (bước 2 có tệp riêng) + nguồn đo của phan_tich_tac_dong ngoại tuyến (không thông số, chưa ký)."""
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})


@pytest.fixture()
def repo(tmp_path):
    out = tmp_path / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}, ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    q = Q.thu_muc_qms(ST, tmp_path)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    assert sorted(K.doc_so(q)["cong"]) == ["G0", "G1", "G3"]
    return tmp_path


def _q(goc: Path) -> Path:
    return Q.thu_muc_qms(ST, goc)


def _capa(q: Path, cong=("G0",), **sua) -> str:
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07",
            "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "quyết định bác sĩ 03/12"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": list(cong), "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "bác sĩ đổi PICO sau khi G0 đã khoá",
                       "can_cu": [{"loai": "tieu_chi", "gia_tri": "QUYET_DINH"}]}}
    nhap.update(sua)
    return C.mo(q, nhap, TN, study=ST)["ma"]


def _them_khoa(q: Path, gate: str) -> None:
    """Một khâu được khoá SAU lần phân tích tác động (ghi qua công cụ sổ — băm sổ khớp vết kiểm toán)."""
    so = K.doc_so(q)
    so["cong"][gate] = {"bam": "b" * 16, "tep": [], "khoa_luc": Q.bay_gio(), "mo_boi_capa": None}
    K._luu_so(q, so, "KHOA", gate, TN, f"{gate}: khoá (kiểm thử)", {"bam": "b" * 16})


def _mo_lai_va_khoa(goc: Path, ma: str) -> None:
    """P-13 (05/12/2026, việc M4): khắc phục đi qua PHIÊN BẢN MỚI — mở từng khâu CAPA khai phải mở lại rồi khoá lại
    (chụp sổ; chuẩn khoá DAT ngoại tuyến) trước khi sang đánh giá hiệu lực. Fixture cũ đi thẳng tới
    CHO_DANH_GIA_HIEU_LUC mà không mở khâu nào — đúng lỗ M4 đóng lại (`capa.khau_chua_mo_theo_capa`)."""
    q = _q(goc)
    for g in C.doc_capa(q, ma)["anh_huong"]["khau_phai_mo_lai"]:
        K.mo(q, g, ma, TN, f"sửa {g} theo {ma}")
    K.chup(q, goc / "exports" / ST, ST, TN, ghi=True,
           trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})


def _toi_da_phan_tich(q: Path, **ah) -> str:
    ma = _capa(q)
    pt = dict(PHAN_TICH, anh_huong=dict(PHAN_TICH["anh_huong"], **ah))
    C.cap_nhat(q, ma, pt, TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    return ma


# ───────────────────────────────────────────────────────────────────────────── máy tính danh sách
def test_tinh_tac_dong_lay_khoa_tu_so_khoa(repo):
    q = _q(repo)
    capa = C.doc_capa(q, _capa(q))
    td = C.tinh_tac_dong_that(capa, q)
    assert td["nguon"] == "phan_tich_tac_dong.py" and td["goc"] == ["G0"] and td["do_duoc"] is True
    assert td["khau_da_khoa"] == ["G0", "G1", "G3"]  # đúng các khâu có trong SỔ KHOÁ bị kéo theo
    assert [a["gate"] for a in td["anh_huong"]] == list(Q.CONG)  # G0 gốc, G1–G10 đều đọc G0 (pipeline_freshness)
    assert td["anh_huong"][0]["quan_he"] == "goc" and td["anh_huong"][3]["quan_he"] == "ha_nguon"
    assert td["muc_do"] == "CAO" and td["bam"] == C._bam_tac_dong(td)


def test_goc_gom_pham_vi_va_khau_khac_phuc():
    capa = {"pham_vi": {"cong": ["G4"]}, "khac_phuc": [{"khau": "G1"}, {"khau": "G1"}, {"khau": None}, "rác"]}
    assert C.goc_tac_dong(capa) == ["G1", "G4"]


def test_so_cai_loi_chi_thieu_phan_chu_ky(repo, monkeypatch):
    q = _q(repo)

    def hong(o):
        raise ValueError("sổ cái hỏng")

    monkeypatch.setattr(PTD, "_so_cai_that", hong)
    td = C.tinh_tac_dong_that(C.doc_capa(q, _capa(q)), q)
    assert td["do_duoc"] is True and td["chu_ky_do_duoc"] is False
    assert any(x.startswith("sổ cái phê duyệt") for x in td["khong_do"])


def test_loi_nhat_quan_xuyen_cong_la_khong_do_duoc(repo, monkeypatch):
    q = _q(repo)

    def hong(s, o):
        raise OSError("không đọc được")

    monkeypatch.setattr(PTD, "_thong_so_that", hong)
    td = C.tinh_tac_dong_that(C.doc_capa(q, _capa(q)), q)
    assert td["do_duoc"] is False and any("nhất quán xuyên cổng" in x for x in td["khong_do"])


def test_chu_ky_duoc_ghi_vao_danh_sach(repo, monkeypatch):
    q = _q(repo)
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {"G1": ["PI"]})
    td = C.tinh_tac_dong_that(C.doc_capa(q, _capa(q)), q)
    assert td["khau_co_chu_ky"] == ["G1"] and td["anh_huong"][1]["chu_ky"] == ["PI"]


# ───────────────────────────────────────────────────────────────────────────── thiếu danh sách ⇒ chặn
def test_chuyen_da_phan_tich_chan_khi_chua_co_tac_dong(repo):
    q = _q(repo)
    ma = _capa(q)
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    with pytest.raises(ValueError, match="anh_huong.tac_dong"):
        C.chuyen(q, ma, "DA_PHAN_TICH", TN)


def test_tac_dong_ghi_va_gop_khau_phai_mo_lai(repo):
    q = _q(repo)
    ma = _capa(q)
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    kq = C.tac_dong(q, ma, TN)
    assert kq["da_ghi"] and kq["them"] == ["G1", "G3"] and not kq["lui"]
    c = C.doc_capa(q, ma)
    assert c["anh_huong"]["khau_phai_mo_lai"] == ["G0", "G1", "G3"]
    assert c["anh_huong"]["tac_dong"]["khau_da_khoa"] == ["G0", "G1", "G3"]
    assert C.chuyen(q, ma, "DA_PHAN_TICH", TN)["trang_thai"] == "DA_PHAN_TICH"
    sk = [s for s in V.doc(q) if s["loai"] == "CAPA_TAC_DONG"]
    assert len(sk) == 1 and sk[0]["chi_tiet"]["them"] == ["G1", "G3"]
    assert C.kiem_so(q)["do"] == []  # bản ghi ghi qua công cụ — băm khớp vết kiểm toán


def test_ly_do_khong_mo_thay_cho_mo_lai_va_ly_do_rong_khong_tinh(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q, ly_do_khong_mo={"G3": "G3 sinh lại không đổi nội dung (so_khoa du-bao)", "G1": "  "})
    c = C.doc_capa(q, ma)
    assert c["anh_huong"]["khau_phai_mo_lai"] == ["G0", "G1"]  # G3 có lý do; G1 lý do rỗng ⇒ vẫn phải mở
    assert C.loi_tac_dong(c) == []


def test_bot_khau_da_khoa_khong_ly_do_bi_chan(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    with pytest.raises(ValueError, match=r"khâu ĐÃ KHOÁ bị tác động \['G1', 'G3'\]"):
        C.cap_nhat(q, ma, {"anh_huong": dict(PHAN_TICH["anh_huong"], khau_phai_mo_lai=["G0"])}, TN)
    # bớt KÈM lý do thì được — và danh sách máy tính được GIỮ (cap-nhat không xoá được)
    C.cap_nhat(q, ma, {"anh_huong": dict(PHAN_TICH["anh_huong"], khau_phai_mo_lai=["G0"],
                                         ly_do_khong_mo={"G1": "chỉ đọc lại", "G3": "không đổi"})}, TN)
    assert C.doc_capa(q, ma)["anh_huong"]["tac_dong"]["khau_da_khoa"] == ["G0", "G1", "G3"]


def test_cap_nhat_khong_ghi_tay_tac_dong(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    gia = dict(C.doc_capa(q, ma)["anh_huong"]["tac_dong"], khau_da_khoa=[])
    with pytest.raises(ValueError, match="chỉ ghi bằng `capa.py tac-dong`"):
        C.cap_nhat(q, ma, {"anh_huong": dict(PHAN_TICH["anh_huong"], tac_dong=gia)}, TN)


def test_sua_tay_tac_dong_lo_bam(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    p = C.tep_capa(q, ma)
    c = json.loads(p.read_text(encoding="utf-8"))
    c["anh_huong"]["tac_dong"]["khau_da_khoa"] = ["G0"]
    p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8", newline="\n")
    c = C.doc_capa(q, ma)
    assert any("không khớp băm" in x for x in C.loi_tac_dong(c))
    assert any("không khớp băm" in x for x in C.kiem_so(q)["do"])


def test_khong_do_duoc_khong_ghi(repo):
    q = _q(repo)
    ma = _capa(q)

    def tinh(capa, qd):
        return {"do_duoc": False, "khong_do": ["nhất quán xuyên cổng: lỗi"], "goc": ["G0"], "khau_da_khoa": ["G1"]}

    kq = C.tac_dong(q, ma, TN, tinh=tinh, chay_thu=True)
    # danh sách không đo được thì KHÔNG áp — kể cả bản chạy thử không đề xuất thêm khâu từ số liệu không tin được
    assert kq["da_ghi"] is False and kq["them"] == [] and "tac_dong" not in kq["capa"]["anh_huong"]
    with pytest.raises(ValueError, match="không đo được tác động"):
        C.tac_dong(q, ma, TN, tinh=tinh)
    assert "tac_dong" not in C.doc_capa(q, ma)["anh_huong"]


def test_danh_sach_khong_do_duoc_da_ghi_van_bi_chan():
    td = {"nguon": C.NGUON_TAC_DONG, "goc": ["G0"], "khau_da_khoa": [], "anh_huong": [], "do_duoc": False,
          "khong_do": ["x"]}
    td["bam"] = C._bam_tac_dong(td)
    capa = {"ma": "CAPA-20261203-09", "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"]},
            "trang_thai": "DA_PHAN_TICH", "anh_huong": {"tac_dong": td, "khau_phai_mo_lai": ["G0"]}}
    assert any("KHÔNG đo được" in x for x in C.loi_tac_dong(capa))


def _td(**sua):
    td = {"nguon": C.NGUON_TAC_DONG, "goc": ["G0"], "khau_da_khoa": ["G0", "G1"], "anh_huong": [], "do_duoc": True}
    td.update(sua)
    td["bam"] = C._bam_tac_dong(td)
    return td


def test_ly_do_rong_khong_thay_cho_mo_lai_o_kiem_thuan():
    capa = {"ma": "CAPA-20261203-09", "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"]},
            "anh_huong": {"tac_dong": _td(), "khau_phai_mo_lai": ["G0"], "ly_do_khong_mo": {"G1": "   "}}}
    assert any("['G1']" in x for x in C.loi_tac_dong(capa))
    capa["anh_huong"]["ly_do_khong_mo"] = {"G1": "chỉ đọc lại"}
    assert C.loi_tac_dong(capa) == []


def test_tinh_lai_khong_do_duoc_la_loi(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)

    bam_cu = C.doc_capa(q, ma)["anh_huong"]["tac_dong"]["bam"]

    def khong_do(capa, qd):
        return {"do_duoc": False, "khong_do": ["sổ khoá: hỏng"], "bam": bam_cu}  # băm trùng: không đo ≠ «không đổi»

    assert any("không đo được tác động lúc này" in x for x in C.kiem_tac_dong_moi(C.doc_capa(q, ma), q, khong_do))


# ───────────────────────────────────────────────────────────────────────────── danh sách phải còn MỚI
def test_goc_moi_trong_cap_nhat_tu_tinh_lai(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    kp = {"khac_phuc": [{"mo_ta": "sửa SAP", "khau": "G4", "xong": False}]}
    C.cap_nhat(q, ma, kp, TN)
    c = C.doc_capa(q, ma)
    assert c["anh_huong"]["tac_dong"]["goc"] == ["G0", "G4"] and C.loi_tac_dong(c) == []
    sk = [s for s in V.doc(q) if s["loai"] == "CAPA_CAP_NHAT"][-1]
    assert sk["chi_tiet"]["bam_tac_dong"] == c["anh_huong"]["tac_dong"]["bam"]


def test_goc_moi_chua_phan_tich_la_cu():
    td = {"nguon": C.NGUON_TAC_DONG, "goc": ["G0"], "khau_da_khoa": [], "anh_huong": [], "do_duoc": True}
    td["bam"] = C._bam_tac_dong(td)
    capa = {"ma": "CAPA-20261203-09", "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0", "G2"]},
            "anh_huong": {"tac_dong": td, "khau_phai_mo_lai": ["G0"]}}
    assert any("tác động đã CŨ" in x and "G2" in x for x in C.loi_tac_dong(capa))


def test_khoa_moi_sau_phan_tich_chan_chuyen_va_mo_khoa(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    _them_khoa(q, "G4")
    with pytest.raises(ValueError, match=r"tác động đã ĐỔI .*khâu đã khoá \+\['G4'\]"):
        C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    with pytest.raises(ValueError, match="tác động đã ĐỔI"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    kq = C.tac_dong(q, ma, TN)
    assert kq["them"] == ["G4"]
    assert C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)["trang_thai"] == "DANG_KHAC_PHUC"
    assert K.mo(q, "G0", ma, TN, "sửa PICO")["capa"] == ma


def test_mo_khoa_mot_khau_khong_lam_cu_danh_sach(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    K.mo(q, "G0", ma, TN, "sửa PICO")
    assert C.kiem_tac_dong_moi(C.doc_capa(q, ma), q) == []  # khâu đang mở vẫn ở sổ ⇒ danh sách không đổi
    assert K.mo(q, "G1", ma, TN, "G1 đọc PICO")["capa"] == ma


def test_khong_tinh_lai_duoc_la_loi_khong_phai_khong_doi(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)

    def hong(capa, qd):
        raise RuntimeError("đứt")

    assert any("không tính lại được" in x for x in C.kiem_tac_dong_moi(C.doc_capa(q, ma), q, hong))


# ───────────────────────────────────────────────────────────────────────────── so_khoa mo
def test_so_khoa_mo_chan_capa_chua_co_tac_dong_ke_ca_o_MO(repo):
    q = _q(repo)
    ma = _capa(q)  # CAPA vừa MỞ, chưa phân tích — lỗ cũ: đã mở khoá được
    with pytest.raises(ValueError, match="chưa kèm đủ danh sách khâu bị ảnh hưởng"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    assert K.doc_so(q)["cong"]["G0"]["mo_boi_capa"] is None
    C.tac_dong(q, ma, TN)
    assert K.mo(q, "G0", ma, TN, "sửa PICO")["capa"] == ma


def test_so_khoa_mo_chan_khi_khau_da_khoa_chua_phu(repo):
    q = _q(repo)
    ma = _capa(q)
    C.tac_dong(q, ma, TN)
    p = C.tep_capa(q, ma)
    c = json.loads(p.read_text(encoding="utf-8"))
    c["anh_huong"]["khau_phai_mo_lai"] = ["G0"]  # bớt G1/G3 ngoài công cụ, không lý do
    p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match=r"chưa nằm trong anh_huong.khau_phai_mo_lai"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    assert K.doc_so(q)["cong"]["G0"]["mo_boi_capa"] is None


# ───────────────────────────────────────────────────────────────────────────── trạng thái & miễn
def test_cho_danh_gia_lo_khau_moi_quay_ve_dang_khac_phuc(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    _mo_lai_va_khoa(repo, ma)
    C.cap_nhat(q, ma, XONG, TN)
    C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    _them_khoa(q, "G5")
    kq = C.tac_dong(q, ma, TN)
    c = C.doc_capa(q, ma)
    assert kq["lui"] and c["trang_thai"] == "DANG_KHAC_PHUC" and c["vao_cho_danh_gia_stt"] is None
    assert "G5" in c["anh_huong"]["khau_phai_mo_lai"] and C.kiem_so(q)["do"] == []


def test_cho_danh_gia_khong_lo_khau_moi_thi_giu_trang_thai(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    _mo_lai_va_khoa(repo, ma)
    C.cap_nhat(q, ma, XONG, TN)
    C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    kq = C.tac_dong(q, ma, TN)
    assert not kq["lui"] and C.doc_capa(q, ma)["trang_thai"] == "CHO_DANH_GIA_HIEU_LUC"


def test_ban_ghi_dang_mo_thieu_tac_dong_la_loi_do():
    """Đúng tình trạng hai CAPA thật đang DANG_KHAC_PHUC lúc ban hành luật: ĐỎ ở `capa kiem` tới khi chạy tac-dong."""
    capa = {"ma": "CAPA-20261203-01", "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"]},
            "trang_thai": "DANG_KHAC_PHUC", "anh_huong": {"khau_phai_mo_lai": ["G0"]}}
    assert any("anh_huong.tac_dong" in x for x in C.loi_tac_dong(capa))


def test_mien_capa_he_thong_va_ban_ghi_da_dong(repo):
    he = {"pham_vi": {"loai": "he_thong", "cong_cu": ["x"]}, "trang_thai": "DA_PHAN_TICH", "anh_huong": {}}
    dong = {"pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"]}, "trang_thai": "DONG", "anh_huong": {}}
    assert C.loi_tac_dong(he) == [] and C.loi_tac_dong(dong) == []
    assert C.kiem_tac_dong_moi(he, _q(repo)) == [] and C.kiem_tac_dong_moi(dong, _q(repo)) == []
    q = Q.thu_muc_qms(None, repo)
    ma = C.mo(q, {"muc_do": "nho", "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "X"},
                  "pham_vi": {"loai": "he_thong", "cong_cu": ["tools/x.py"]},
                  "van_de": {"mo_ta": "lỗi công cụ", "can_cu": [{"loai": "tep", "gia_tri": "tools/x.py"}]}},
              TN)["ma"]
    with pytest.raises(ValueError, match="chỉ áp cho CAPA ĐỀ TÀI"):
        C.tac_dong(q, ma, TN)


# ───────────────────────────────────────────────────────────────────────────── gói trình đọc được + CLI
def test_bao_cao_liet_ke_khau_va_danh_dau_khau_chua_xu_ly(repo):
    q = _q(repo)
    ma = _toi_da_phan_tich(q, ly_do_khong_mo={"G3": "không đổi"})
    c = C.doc_capa(q, ma)
    md = C.bao_cao_md(c)
    assert "## Khâu bị ảnh hưởng (máy tính)" in md and "● gốc G0: ĐÃ KHOÁ → mở lại" in md
    assert "↳ hạ nguồn G3: ĐÃ KHOÁ → không mở: không đổi" in md and '"tac_dong"' not in md
    c["anh_huong"]["khau_phai_mo_lai"] = ["G0"]
    assert "↳ hạ nguồn G1: ĐÃ KHOÁ → ⛔ CHƯA xử lý" in "\n".join(C.in_tac_dong(c))
    assert C.in_tac_dong({"anh_huong": {}})[0].startswith("(chưa có")


def test_cli_tac_dong_chay_thu_va_ghi(repo, monkeypatch, capsys):
    q = _q(repo)
    ma = _capa(q)
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    monkeypatch.setattr(C, "_qms", lambda a: (q, ST))
    lenh = ["tac-dong", ma, "--study", ST, "--vai", "agent", "--ma", "dieu-phoi-g0"]
    assert C.main(lenh + ["--chay-thu"]) == 0
    ra = capsys.readouterr().out
    assert "chạy thử (chưa ghi)" in ra and "＋ thêm vào khâu phải mở lại: G1, G3" in ra
    assert "tac_dong" not in C.doc_capa(q, ma)["anh_huong"]
    assert C.main(lenh) == 0
    assert "✅ đã ghi" in capsys.readouterr().out and "tac_dong" in C.doc_capa(q, ma)["anh_huong"]


def test_cli_tac_dong_khong_do_duoc_ma_2(repo, monkeypatch, capsys):
    q = _q(repo)
    ma = _capa(q)

    def hong(s, o):
        raise OSError("x")

    monkeypatch.setattr(PTD, "_thong_so_that", hong)
    monkeypatch.setattr(C, "_qms", lambda a: (q, ST))
    assert C.main(["tac-dong", ma, "--study", ST, "--vai", "agent", "--ma", "x", "--chay-thu"]) == 2
    assert "KHÔNG đo được" in capsys.readouterr().out


def test_cli_ds_danh_dau_capa_thieu_tac_dong_cho_governor(repo, monkeypatch, capsys):
    q = _q(repo)
    ma = _capa(q)
    monkeypatch.setattr(C, "_qms", lambda a: (q, ST))
    assert C.main(["ds", "--study", ST, "--mo"]) == 0
    dong = capsys.readouterr().out.strip()
    assert dong.startswith(ma) and "⛔ thiếu/cũ danh sách khâu bị ảnh hưởng" in dong[:160]
    C.tac_dong(q, ma, TN)
    C.main(["ds", "--study", ST, "--mo"])
    assert "⛔" not in capsys.readouterr().out


# ───────────────────────────────────────────────────────────────────────────── nguồn khoá của phan_tich_tac_dong (CLI)
def test_ptd_khoa_lay_tu_so_khoa_ke_ca_khau_dang_mo_theo_capa(repo, monkeypatch):
    """Đo C1a 03/12: khâu đang mở theo CAPA bị báo «chưa khoá», khâu chấm sống chưa đo ⇒ None ⇒ KHONG_DO_DUOC.
    Nay «đã khoá» = có mục trong SỔ KHOÁ (vN vẫn khoá tới khi v(N+1) thay — P-13); ngoài sổ là False, không None."""
    import buoc_dang_mo as BDM

    monkeypatch.setattr(BDM, "phan_tich", lambda *a, **k: pytest.fail("có sổ khoá thì không được rơi về buoc_dang_mo"))
    q = _q(repo)
    so = K.doc_so(q)
    so["cong"]["G1"]["mo_boi_capa"] = "CAPA-X"  # đang mở phiên bản mới — vẫn là khâu đã khoá
    K._luu_so(q, so, "MO_KHOA", "G1", TN, "G1: mở (kiểm thử)", {})
    kq = PTD.phan_tich(ST, repo / "exports" / ST, cong="G0")
    hang = {a["gate"]: a for a in kq["anh_huong"]}
    assert [g for g, a in hang.items() if a["da_khoa"] is True] == ["G0", "G1", "G3"]
    assert all(a["da_khoa"] is False for g, a in hang.items() if g not in ("G0", "G1", "G3"))
    assert hang["G0"]["co_tai_lieu"] is True and hang["G2"]["co_tai_lieu"] is False
    assert kq["khong_do"] == [] and kq["muc_do"] == "CAO" and kq["nguon_khoa"] == "so_khoa"
    assert PTD.ma_thoat(kq) == 1


def test_ptd_chua_co_so_khoa_thi_dung_buoc_dang_mo(tmp_path, monkeypatch):
    import buoc_dang_mo as BDM

    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    goi = []
    monkeypatch.setattr(BDM, "phan_tich", lambda s, o: goi.append(s) or {"cong": [
        {"gate": g, "da_khoa": g == "G0", "co_tai_lieu": g == "G0"} for g in Q.CONG]})
    kq = PTD.phan_tich(ST, out, cong="G0")
    assert goi == [ST] and kq["nguon_khoa"] == "buoc_dang_mo"
    assert [a["gate"] for a in kq["anh_huong"] if a["da_khoa"]] == ["G0"]


def test_ptd_so_khoa_hong_la_khong_do_duoc(repo):
    q = _q(repo)
    K.tep_so(q).write_text("{hỏng", encoding="utf-8", newline="\n")
    kq = PTD.phan_tich(ST, repo / "exports" / ST, cong="G0")
    assert kq["muc_do"] == "KHONG_DO_DUOC" and PTD.ma_thoat(kq) == 2 and kq["nguon_khoa"] is None
    assert any(x.startswith("trạng thái khoá (sổ khoá") for x in kq["khong_do"])
