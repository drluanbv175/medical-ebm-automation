"""Sổ phân xử kiểm máy còn mục «máy đúng — chưa sửa» ⇒ khâu đó không được khoá (14/12/2026, CAPA-20261214-02).

Lỗi có thật: G0 C1a v4 và BTM v3 khoá lúc 19:28/19:45 ngày 14/12; lượt kiểm tổng quan G0-T3/T4 (Claude API, đọc toàn
văn) chạy 20:22 trên đúng nội dung đã khoá và phân xử kết luận 5 nhãn mức liên quan SAI (C1a doi:10.55401/y8fmp830;
BTM PMID 39507052, 40335370, 32105769, doi:10.51298/vmj.v545i1.12165). Sổ phân xử ghi «máy đúng · chua_sua» nhưng không
phép đo nào của chuẩn khoá đọc sổ này ⇒ khâu vẫn DAT, khoá được dù đã biết nội dung sai.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import chuan_khoa as CK  # noqa: E402
import duyet_kiem_may_api as DKM  # noqa: E402
from test_chuan_khoa_20261203 import _nguon  # noqa: E402
from test_chuan_khoa_20261203 import _nguon as _nguon_chung  # noqa: E402

ST = "S1"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture
def goc(tmp_path):
    """Một đề tài giả có báo cáo A12 ba mục cần phân xử (cùng khuôn fixture của test_phan_xu_kiem_may_20261121)."""
    d = tmp_path / "exports" / ST
    (d / "kiem_may_api").mkdir(parents=True)
    tep = d / f"DE_CUONG_NOP_HOI_DONG_{ST}.md"
    tep.write_text("đề cương\n", encoding="utf-8", newline="\n")
    bc = {"tep": tep.name, "tep_sha256": _sha(tep), "luc": "2026-11-21T09:00:00",
          "cau": [{"id": f"C00{i}", "cau": f"câu {i} [{i}]"} for i in (1, 2, 3)],
          "ket_qua": [{"id": "C001", "so": 1, "muc": "ho_tro_mot_phan", "co": [], "ly_do": "thiếu chi tiết"},
                      {"id": "C002", "so": 2, "muc": "can_xem", "co": [], "ly_do": "khớp"},
                      {"id": "C003", "so": 3, "muc": "khong_ho_tro", "co": [], "ly_do": "khác"}]}
    (d / "kiem_may_api" / f"A12_KIEM_NOI_DUNG_{ST}.json").write_text(json.dumps(bc, ensure_ascii=False),
                                                                     encoding="utf-8", newline="\n")
    DKM.dung_phieu(ST, tmp_path)
    return tmp_path


def _phan_xu(goc: Path, muc):
    DKM.ghi_phan_xu(ST, {"nguoi_phan_xu": "agent — đối chiếu toàn văn", "muc": muc}, ap_dung=True, goc=goc)


def _m(so, kl, hd):
    return {"so": so, "ket_luan": kl, "hanh_dong": hd, "ly_do": f"lý do {so}", "can_cu": f"«căn cứ {so}»"}


# ── muc_chua_sua ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_chua_co_so_phan_xu_thi_khong_co_gi(goc):
    assert DKM.muc_chua_sua(ST, "G10", goc) == ([], [])


def test_may_dung_chua_sua_chan_dung_khau_cua_loai_bao_cao(goc):
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua"), _m(2, "may_dung", "khong_can_sua"),
                   _m(3, "may_sai", "khong_can_sua")])
    chan, ghi = DKM.muc_chua_sua(ST, "G10", goc)
    assert len(chan) == 1 and "phiếu số 1" in chan[0] and "CHƯA SỬA" in chan[0] and ghi == []
    for g in ("G0", "G1", "G9"):  # báo cáo A12 thuộc G10 — không lan sang khâu khác
        assert DKM.muc_chua_sua(ST, g, goc) == ([], [])


def test_da_sua_thi_het_chan(goc):
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua")])
    assert DKM.muc_chua_sua(ST, "G10", goc)[0]
    _phan_xu(goc, [_m(1, "may_dung", "da_sua")])
    assert DKM.muc_chua_sua(ST, "G10", goc) == ([], [])


def test_may_sai_chua_sua_chi_ghi_chu(goc):
    """Agent ghi «máy bỏ sót lỗi — chua_sua»: mô hình phân xử chưa có trạng thái «đã sửa» cho «máy sai» ⇒ nêu ra."""
    _phan_xu(goc, [_m(2, "may_sai", "chua_sua")])
    chan, ghi = DKM.muc_chua_sua(ST, "G10", goc)
    assert chan == [] and len(ghi) == 1 and "bỏ sót" in ghi[0]


@pytest.mark.parametrize("noi_dung", ["{hỏng", "[]", '{"muc": []}', '{"muc": {"A12|C001|1": 1}}'])
def test_so_phan_xu_hong_la_khong_do_duoc(goc, noi_dung):
    DKM.tep_phan_xu(ST, goc).write_text(noi_dung, encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="hỏng"):
        DKM.muc_chua_sua(ST, "G10", goc)


def _tep_a12(goc: Path) -> Path:
    return goc / "exports" / ST / "kiem_may_api" / f"A12_KIEM_NOI_DUNG_{ST}.json"


def test_muc_cua_luot_kiem_truoc_chi_ghi_chu(goc):
    """Báo cáo chạy lại ⇒ mục «chua_sua» của lượt trước không còn ghi lại được (phiếu mới) ⇒ ghi chú, không chặn
    vĩnh viễn; mục đã phân xử lại trên lượt mới vẫn chặn."""
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua"), _m(2, "may_dung", "chua_sua")])
    p = _tep_a12(goc)
    bc = json.loads(p.read_text(encoding="utf-8"))
    bc["ket_qua"][0]["muc"] = "ho_tro"  # lượt kiểm mới: C001 không còn là mục cần phân xử
    bc["luc"] = "2026-11-22T09:00:00"
    p.write_text(json.dumps(bc, ensure_ascii=False), encoding="utf-8", newline="\n")
    DKM.dung_phieu(ST, goc)
    so = {v: k for k, v in json.loads(DKM.tep_phieu(ST, goc).read_text(encoding="utf-8"))["so_khoa"].items()}
    assert "A12|C001|1" not in so
    _phan_xu(goc, [_m(int(so["A12|C002|2"]), "may_dung", "chua_sua")])
    chan, ghi = DKM.muc_chua_sua(ST, "G10", goc)
    assert len(chan) == 1 and "A12|C002|2" in chan[0]
    assert len(ghi) == 1 and "lượt kiểm TRƯỚC" in ghi[0] and "A12|C001|1" in ghi[0]


def test_bao_cao_vang_thi_muc_van_chan(goc):
    """Không có báo cáo hiện hành nào thay mục cũ ⇒ vẫn chặn (vắng báo cáo không phải «đã giải quyết»)."""
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua")])
    _tep_a12(goc).unlink()
    chan, ghi = DKM.muc_chua_sua(ST, "G10", goc)
    assert len(chan) == 1 and "phiếu số 1" in chan[0] and ghi == []


@pytest.mark.parametrize("noi_dung", ["[]", '"x"'])
def test_bao_cao_hong_la_khong_do_duoc(goc, noi_dung):
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua")])
    _tep_a12(goc).write_text(noi_dung, encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="không xác định được mục hiện hành"):
        DKM.muc_chua_sua(ST, "G10", goc)


def test_khau_cua_tung_loai_bao_cao():
    assert DKM.CONG_CUA_LOAI == {"G0": "G0", "A12": "G10", "PHAN_BIEN": "G10"}


# ── chuan_khoa ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_gop_kiem_may_khong_co_gi_tra_nguyen_truc():
    td = CK._truc(ghi_chu=["x"])
    assert CK.gop_kiem_may(td) is td


def test_gop_kiem_may_chan_la_do_loi_la_chua_do():
    td = CK._truc()
    assert CK.gop_kiem_may(td, ["a"])["ket"] == CK.CHUA_DAT
    kq = CK.gop_kiem_may(td, loi="ValueError: hỏng")
    assert kq["ket"] == CK.CHUA_DO and "không đo được" in kq["chua_do"][0]
    kq = CK.gop_kiem_may(td, ghi=["b"])
    assert kq["ket"] == CK.DAT and kq["ghi_chu"] == ["kiểm máy: b"]


def test_danh_gia_that_doc_so_phan_xu_cua_de_tai(goc):
    """Đường THẬT: `danh_gia` (không tiêm «kiem_may») đọc sổ phân xử của đề tài qua out_dir = exports/<mã>."""
    out = goc / "exports" / ST

    def _nguon():  # QĐ-5 (21/12/2026): lượt kiểm trên bản ứng viên coi như đã chạy — test này đo riêng sổ phân xử
        return {**_nguon_chung(), "ung_vien": lambda s, g, o: ([], [])}

    assert CK.danh_gia(ST, "G10", out, bo_dem=CK.BoDem(_nguon()))["ket"] == CK.DAT
    _phan_xu(goc, [_m(1, "may_dung", "chua_sua")])
    kq = CK.danh_gia(ST, "G10", out, bo_dem=CK.BoDem(_nguon()))
    assert kq["ket"] == CK.CHUA_DAT
    assert any(x.startswith("[trich_dan] kiểm máy: máy ĐÚNG, nội dung CHƯA SỬA") for x in kq["do"])
    assert CK.danh_gia(ST, "G0", out, bo_dem=CK.BoDem(_nguon()))["ket"] == CK.DAT
    _phan_xu(goc, [_m(1, "may_dung", "da_sua")])
    assert CK.danh_gia(ST, "G10", out, bo_dem=CK.BoDem(_nguon()))["ket"] == CK.DAT


def test_danh_gia_so_phan_xu_hong_khong_bao_gio_xanh(goc):
    DKM.tep_phan_xu(ST, goc).write_text("{hỏng", encoding="utf-8", newline="\n")
    kq = CK.danh_gia(ST, "G0", goc / "exports" / ST, bo_dem=CK.BoDem(_nguon()))
    assert kq["ket"] == CK.CHUA_DO and any("kiểm máy: không đo được" in x for x in kq["chua_do"])


def test_danh_gia_nguon_tiem_kiem_may():
    nguon = {**_nguon(), "kiem_may": lambda study, gate, out: (["mục X"], []) if gate == "G0" else ([], [])}
    assert CK.danh_gia(ST, "G0", Path("."), bo_dem=CK.BoDem(nguon))["ket"] == CK.CHUA_DAT
    assert CK.danh_gia(ST, "G1", Path("."), bo_dem=CK.BoDem(nguon))["ket"] == CK.DAT
