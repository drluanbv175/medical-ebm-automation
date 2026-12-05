# -*- coding: utf-8 -*-
"""CAPA phải thật sự MỞ PHIÊN BẢN MỚI cho mọi khâu nó khai «phải mở lại».

05/12/2026 — kiểm toán hệ nghiên cứu, việc M4. Đo trên vết kiểm toán thật (chỉ đọc): CAPA-20261203-01 của BTM khai
`anh_huong.khau_phai_mo_lai` = G0, G1, G3 (cả ba có trong sổ khoá) nhưng vết chỉ có MO_KHOA của CAPA đó cho G1.
`_khau_con_mo` chỉ nhìn khâu ĐANG mở (`mo_boi_capa`) nên G0/G3 — chưa bao giờ được mở — không hiện ở đâu: CAPA đi
được tới CHO_DANH_GIA_HIEU_LUC/DONG mà phiên bản cũ nằm nguyên, trái P-13 (bác sĩ 03/12/2026: «Một cổng đã khóa không
bao giờ bị chỉnh sửa trực tiếp; nó chỉ được thay thế bằng một phiên bản mới thông qua quy trình thay đổi có kiểm
soát.»). Ba CAPA đã đóng đo sạch ⇒ luật không báo đỏ giả.

Kiểm HÀNH VI: hàm thuần `khau_chua_mo_theo_capa`, chặn ở `chuyen → CHO_DANH_GIA_HIEU_LUC` và `dong`, mức báo của
`kiem_so` theo trạng thái, dấu ⛔ của `ds` (governor ④ đọc 160 ký tự đầu). Ngoại tuyến, thư mục tạm.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402

ST = "de-tai-mo-lai"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
DA_KHOA = ("G0", "G1", "G3")
PHAN_TICH = {
    "nguyen_nhan_goc": {"phuong_phap": "5_tai_sao", "chuoi": ["PICO đổi", "quyết định mới", "khâu sau đọc PICO"],
                        "ket_luan": "quyết định mới của bác sĩ đổi PICO"},
    "anh_huong": {"nguoi_tham_gia": False, "du_lieu": False, "ket_qua": True, "khau_phai_mo_lai": ["G0"]},
    "hieu_chinh_tuc_thi": "dừng sinh khâu sau tới khi sửa xong G0",
}
KHAC_PHUC = {
    "khac_phuc": [{"mo_ta": "sửa PICO tại G0", "khau": "G0", "xong": False}],
    "phong_ngua": [{"mo_ta": "chốt mở lại", "loai": "chot_may", "chot": "tests/test_x.py", "xong": False}],
}
XONG = {
    "khac_phuc": [{"mo_ta": "sửa PICO tại G0", "khau": "G0", "xong": True,
                   "bang_chung": [{"loai": "commit", "gia_tri": "abc1234"}]}],
    "phong_ngua": [{"mo_ta": "chốt mở lại", "loai": "chot_may", "chot": "tests/test_x.py", "xong": True}],
}


@pytest.fixture(autouse=True)
def _ngoai_tuyen(monkeypatch):
    """Chuẩn khoá DAT + nguồn đo tác động ngoại tuyến; `so_khoa.mo` nhận nguyên nhân mặc định (bước 4 có tệp riêng)."""
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


@pytest.fixture()
def goc(tmp_path):
    out = tmp_path / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}, ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    K.chup(_q(tmp_path), out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in DA_KHOA for g in Q.CONG})
    assert sorted(K.doc_so(_q(tmp_path))["cong"]) == list(DA_KHOA)
    return tmp_path


def _q(g: Path) -> Path:
    return Q.thu_muc_qms(ST, g)


def _capa(q: Path) -> str:
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07",
            "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "quyết định bác sĩ 05/12"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "bác sĩ đổi PICO sau khi G0 đã khoá",
                       "can_cu": [{"loai": "tieu_chi", "gia_tri": "QUYET_DINH"}]}}
    return C.mo(q, nhap, TN, study=ST)["ma"]


def _toi_khac_phuc(q: Path) -> str:
    """CAPA tới DANG_KHAC_PHUC; tác động do máy gộp ⇒ khau_phai_mo_lai = G0, G1, G3 (mọi khâu đã khoá bị kéo theo)."""
    ma = _capa(q)
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    assert C.doc_capa(q, ma)["anh_huong"]["khau_phai_mo_lai"] == list(DA_KHOA)
    return ma


def _mo(q: Path, ma: str, *cong: str) -> None:
    for g in cong:
        K.mo(q, g, ma, TN, f"sửa {g} theo {ma}")


def _khoa_lai(g: Path) -> None:
    K.chup(_q(g), g / "exports" / ST, ST, TN, ghi=True, trang_thai=lambda s, o: {x: x in DA_KHOA for x in Q.CONG})


# ─────────────────────────────────────────────────────────────────────────────────────── hàm thuần
def test_khau_chua_mo_giam_dan_khi_mo_tung_khau(goc):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    assert C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma)) == ["G0", "G1", "G3"]
    _mo(q, ma, "G1")  # đúng hình dạng CAPA-20261203-01 của BTM: chỉ G1 được mở
    assert C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma)) == ["G0", "G3"]
    _khoa_lai(goc)  # khoá lại KHÔNG xoá dấu đã mở: MO_KHOA vẫn nằm trong vết
    _mo(q, ma, "G0", "G3")
    assert C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma)) == []


def test_mo_khoa_cua_capa_khac_khong_tinh(goc):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    so = K.doc_so(q)
    so["cong"]["G1"]["mo_boi_capa"] = "CAPA-20991231-99"
    K._luu_so(q, so, "MO_KHOA", "G1", TN, "G1: mở theo CAPA khác (kiểm thử)", {"capa": "CAPA-20991231-99"})
    assert C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma)) == ["G0", "G1", "G3"]


def test_khau_ngoai_so_khoa_va_ma_la_khong_doi_mo(goc):
    q = _q(goc)
    c = {"ma": "CAPA-X", "anh_huong": {"khau_phai_mo_lai": ["G5", "G99", "G3"]}}
    assert C.khau_chua_mo_theo_capa(q, c) == ["G3"]  # G5 chưa khoá — chưa có phiên bản để thay; G99 không phải cổng
    assert C.khau_chua_mo_theo_capa(q, {"ma": "CAPA-X", "anh_huong": {}}) == []


def test_khau_khoa_trong_luc_capa_mo_van_phai_mo_lai(goc):
    """Không miễn khâu khoá SAU khi CAPA mở: phiên bản đó có thể dựng trên bản cũ của khâu gốc."""
    q = _q(goc)
    ma = _capa(q)
    so = K.doc_so(q)
    so["cong"]["G4"] = {"bam": "b" * 16, "tep": [], "khoa_luc": Q.bay_gio(), "mo_boi_capa": None}
    K._luu_so(q, so, "KHOA", "G4", TN, "G4: khoá (kiểm thử)", {"bam": "b" * 16})
    c = dict(C.doc_capa(q, ma), anh_huong={"khau_phai_mo_lai": ["G4"]})
    assert C.khau_chua_mo_theo_capa(q, c) == ["G4"]


def test_vet_hong_la_khong_do_duoc(goc):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    tep = q / "VET_KIEM_TOAN.jsonl"
    dong = tep.read_text(encoding="utf-8").splitlines()
    sk = json.loads(dong[0])
    sk["ly_do"] = "sửa tay"
    tep.write_text("\n".join([json.dumps(sk, ensure_ascii=False)] + dong[1:]) + "\n", encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="vết kiểm toán hỏng"):
        C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma))


# ─────────────────────────────────────────────────────────────────────────────────────── chặn vòng đời
def test_chuyen_cho_danh_gia_chan_khi_chua_mo_lai(goc):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    C.cap_nhat(q, ma, XONG, TN)
    with pytest.raises(ValueError, match=r"khâu G0, G1, G3 nêu ở anh_huong\.khau_phai_mo_lai.*CHƯA được mở phiên bản"):
        C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    assert C.doc_capa(q, ma)["trang_thai"] == "DANG_KHAC_PHUC"
    _mo(q, ma, "G0", "G1")
    with pytest.raises(ValueError, match=r"khâu G3 nêu"):
        C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    _mo(q, ma, "G3")
    _khoa_lai(goc)
    assert C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)["trang_thai"] == "CHO_DANH_GIA_HIEU_LUC"


def test_ly_do_khong_mo_la_duong_bot_khau_hop_le(goc):
    """Khâu không phải làm lại: người bỏ khỏi danh sách kèm lý do (cơ chế sẵn có) — luật mới tôn trọng danh sách đó."""
    q = _q(goc)
    ma = _capa(q)
    C.cap_nhat(q, ma, dict(PHAN_TICH, anh_huong=dict(PHAN_TICH["anh_huong"], ly_do_khong_mo={
        "G1": "G1 không đọc PICO (so_khoa du-bao)", "G3": "G3 sinh lại không đổi nội dung"})), TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    assert C.doc_capa(q, ma)["anh_huong"]["khau_phai_mo_lai"] == ["G0"]
    _mo(q, ma, "G0")
    _khoa_lai(goc)
    C.cap_nhat(q, ma, XONG, TN)
    assert C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)["trang_thai"] == "CHO_DANH_GIA_HIEU_LUC"


def _cho_danh_gia_kieu_cu(q: Path, ma: str, monkeypatch) -> None:
    """Bản ghi tới CHO_DANH_GIA_HIEU_LUC TRƯỚC khi có luật (như CAPA thật đang chạy lúc ban hành): tắt luật lúc
    chuyển."""
    C.cap_nhat(q, ma, XONG, TN)
    with monkeypatch.context() as m:
        m.setattr(C, "khau_chua_mo_theo_capa", lambda *a, **k: [])
        C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)


def test_dong_chan_khi_chua_mo_lai(goc, monkeypatch):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    C.cap_nhat(q, ma, {"bai_hoc": {"tom_tat": "sửa PICO qua phiên bản mới", "tu_khoa": ["PICO"],
                                   "ap_dung_cho": ["G0"]}}, TN)
    _cho_danh_gia_kieu_cu(q, ma, monkeypatch)
    C.danh_gia(q, ma, "python3 -c pass", TN, chay=lambda ds: (0, "ok"))
    assert C.thieu_de_dat(C.doc_capa(q, ma), "DONG") == []  # mọi điều kiện cũ đã đủ — chỉ còn luật M4 chặn
    with pytest.raises(ValueError, match=r"chưa đủ để ĐÓNG .*khâu G0, G1, G3 nêu"):
        C.dong(q, ma, TN)
    assert C.doc_capa(q, ma)["trang_thai"] == "CHO_DANH_GIA_HIEU_LUC"


# ─────────────────────────────────────────────────────────────────────────────────────── kiem_so · ds
def test_kiem_so_muc_theo_trang_thai(goc, monkeypatch):
    q = _q(goc)
    ma = _capa(q)
    assert not any(ma in x for x in C.kiem_so(q)["vang"] + C.kiem_so(q)["do"])  # MO: chưa tới lúc mở khoá
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    kq = C.kiem_so(q)  # DA_PHAN_TICH: danh sách đã đầy G0, G1, G3 nhưng mở khoá là bước của khắc phục ⇒ chưa báo
    assert C.doc_capa(q, ma)["anh_huong"]["khau_phai_mo_lai"] == list(DA_KHOA)
    assert not any(ma in x for x in kq["vang"] + kq["do"])
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    kq = C.kiem_so(q)
    assert kq["do"] == [] and any(ma in x and "CHƯA được mở phiên bản" in x for x in kq["vang"])
    _cho_danh_gia_kieu_cu(q, ma, monkeypatch)
    kq = C.kiem_so(q)
    assert any(ma in x and "CHO_DANH_GIA_HIEU_LUC" in x and "khâu G0, G1, G3" in x for x in kq["do"])


def test_kiem_so_so_khoa_hong_la_vang_chua_do(goc):
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    (q / "SO_KHOA.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    kq = C.kiem_so(q)
    assert any(ma in x and "chưa đo được khâu đã mở theo CAPA" in x for x in kq["vang"])
    assert not any("CHƯA được mở phiên bản" in x for x in kq["do"] + kq["vang"])


def test_cli_ds_danh_dau_cho_governor(goc, monkeypatch, capsys):
    q = _q(goc)
    monkeypatch.setattr(C, "_qms", lambda a: (q, ST))
    ma = _capa(q)
    assert C.main(["ds", "--study", ST, "--mo"]) == 0
    assert "chưa mở lại" not in capsys.readouterr().out  # MO: chưa tới lúc
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.main(["ds", "--study", ST, "--mo"])
    assert "chưa mở lại" not in capsys.readouterr().out  # DA_PHAN_TICH: danh sách đầy nhưng chưa tới lúc
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    C.main(["ds", "--study", ST, "--mo"])
    dong = capsys.readouterr().out.strip()
    # governor ④ cắt 160 ký tự — dấu phải nằm trong phần đó
    assert dong.startswith(ma) and "⛔ chưa mở lại G0,G1,G3 (so_khoa mo)" in dong[:160]
    _mo(q, ma, "G0", "G1", "G3")
    C.main(["ds", "--study", ST, "--mo"])
    assert "chưa mở lại" not in capsys.readouterr().out
