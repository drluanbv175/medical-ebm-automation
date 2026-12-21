"""QĐ-5 KHOÁ HAI PHA (bác sĩ duyệt 21/12/2026 «Duyệt B — hai pha, không chờ (Khuyến nghị)»).

Gốc (F4 đánh giá khoá cổng 21/12/2026): 22/33 lần mở cổng là «lỗi nội dung lọt khoá» — phép đo bắt được lỗi (kiểm máy
API toàn văn G0-T3/T4, A12, phản biện máy) chạy SAU khoá. Luật mới: chuẩn khoá của khâu chỉ DAT khi MỌI loại kiểm máy
API của khâu đã chạy trên ĐÚNG dấu vân tay bản ứng viên (`so_khoa.noi_dung_khoa`) và phân xử xong;
thiếu ⇒ ⚪, không khoá.
"""

from __future__ import annotations

import ast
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
import so_khoa as SK  # noqa: E402
from test_chuan_khoa_20261203 import _nguon  # noqa: E402

ST = "S-QD5"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _ghi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


@pytest.fixture
def goc(tmp_path):
    """Đề tài giả có nội dung khoá G0 (bảng tổng hợp + khoảng trống) — chưa có lượt kiểm máy nào."""
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    _ghi(d / "study_meta.json", {"study": ST, "gate_params": {}})
    _ghi(d / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", {"bang": [1, 2]})
    _ghi(d / f"G0_KHOANG_TRONG_{ST}.json", {"khoang_trong": ["x"]})
    return tmp_path


def _vt(goc: Path, gate: str = "G0") -> str:
    return SK.noi_dung_khoa(goc / "exports" / ST, gate)[0]


def _bao_cao_g0(goc: Path, *, van_tay=True, a=None) -> Path:
    d = goc / "exports" / ST
    th, kt = d / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", d / f"G0_KHOANG_TRONG_{ST}.json"
    bc = {"schema": "kiem_tong_quan_g0/v1", "study": ST, "tep": th.name, "tep_sha256": DKM._sha_tep(th),
          "tep_phu": {kt.name: DKM._sha_tep(kt)}, "luc": "2026-12-21T10:00:00", "a": a or [], "b": [], "c": []}
    if van_tay is True:
        bc[DKM.TRUONG_VAN_TAY] = DKM.van_tay_ung_vien(ST, "G0", goc)
    elif van_tay:
        bc[DKM.TRUONG_VAN_TAY] = van_tay
    p = d / "kiem_may_api" / f"G0_KIEM_TONG_QUAN_{ST}.json"
    _ghi(p, bc)
    return p


# ── duyet_kiem_may_api.kiem_tren_ung_vien ───────────────────────────────────────────────────────────────────────────
def test_khau_khong_co_kiem_may_thi_khong_doi(goc):
    for g in ("G1", "G2", "G4", "G9"):
        assert DKM.loai_cua_cong(g) == []
        assert DKM.kiem_tren_ung_vien(ST, g, "bat-ky", goc) == ([], [])
    assert DKM.loai_cua_cong("G0") == ["G0"] and sorted(DKM.loai_cua_cong("G10")) == ["A12", "PHAN_BIEN"]


def test_chua_co_luot_kiem_thi_chua_do(goc):
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "CHƯA có lượt kiểm máy API" in chua[0] and "TQ-08" in chua[0] and ghi == []


def test_luot_kiem_khong_ghi_van_tay_thi_chua_do(goc):
    _bao_cao_g0(goc, van_tay=False)
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "không ghi dấu vân tay bản ứng viên" in chua[0]


def test_van_tay_ghi_loi_ma_dau_hien_tai_cung_khong_do_duoc_thi_van_chua_do(goc):
    """Lượt kiểm đo dấu hỏng (chỉ ghi «loi») và dấu hiện tại cũng không đo được (None): None == None KHÔNG được tính là
    «đúng bản ứng viên» — phải ra «không ghi dấu vân tay»."""
    _bao_cao_g0(goc, van_tay={"cong": "G0", "loi": "OSError: không đọc được tệp khoá"})
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G0", None, goc)
    assert len(chua) == 1 and "không ghi dấu vân tay bản ứng viên" in chua[0] and ghi == []


def test_luot_kiem_tren_ban_khac_thi_chua_do(goc):
    _bao_cao_g0(goc, van_tay={"cong": "G0", "dau_van_tay": "khac-ban-ung-vien"})
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "bản KHÁC bản ứng viên" in chua[0]


def test_van_tay_sai_khau_thi_chua_do(goc):
    _bao_cao_g0(goc, van_tay={"cong": "G1", "dau_van_tay": _vt(goc)})
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "bản KHÁC bản ứng viên" in chua[0]


def test_noi_dung_doi_sau_luot_kiem_thi_chua_do(goc):
    """Sửa nội dung SAU lượt kiểm (đúng kịch bản lọt khoá LH-01) ⇒ dấu bản ứng viên mới khác dấu lượt kiểm."""
    _bao_cao_g0(goc)
    _ghi(goc / "exports" / ST / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", {"bang": [1, 2, 3]})
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "bản KHÁC bản ứng viên" in chua[0]


def test_tep_da_kiem_doi_ma_dau_trung_thi_chua_do(goc):
    """Dấu khớp nhưng tệp đã kiểm mang mã băm khác (vd dấu ghi nhầm) ⇒ vẫn không khoá."""
    p = _bao_cao_g0(goc)
    bc = json.loads(p.read_text(encoding="utf-8"))
    bc["tep_sha256"] = "0" * 64
    _ghi(p, bc)
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "không còn khớp lượt kiểm" in chua[0]


def test_bao_cao_hong_thi_chua_do(goc):
    p = goc / "exports" / ST / "kiem_may_api" / f"G0_KIEM_TONG_QUAN_{ST}.json"
    p.parent.mkdir(parents=True)
    p.write_text("{hỏng", encoding="utf-8", newline="\n")
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "hỏng" in chua[0]


def test_con_muc_chua_phan_xu_thi_chua_do_phan_xu_xong_thi_dat(goc):
    _bao_cao_g0(goc, a=[{"dinh_danh": "PMID 1", "truong": "quan_the", "muc": "sai", "ly_do": "lệch"}])
    chua, _ = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert len(chua) == 1 and "còn 1 mục chưa phân xử" in chua[0]
    DKM.dung_phieu(ST, goc)
    DKM.ghi_phan_xu(ST, {"nguoi_phan_xu": "agent — đối chiếu toàn văn",
                         "muc": [{"so": 1, "ket_luan": "may_sai", "hanh_dong": "khong_can_sua", "ly_do": "x",
                                  "can_cu": "«y»"}]}, ap_dung=True, goc=goc)
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert chua == [] and len(ghi) == 1 and "đúng bản ứng viên" in ghi[0] and "1 mục đã phân xử" in ghi[0]


def test_luot_kiem_dung_ban_ung_vien_thi_dat(goc):
    _bao_cao_g0(goc)
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G0", _vt(goc), goc)
    assert chua == [] and len(ghi) == 1


def test_g10_doi_du_hai_loai_kiem_may(goc):
    """G10 có hai loại (A12 + phản biện máy) — thiếu một loại vẫn là chưa đo."""
    d = goc / "exports" / ST
    tep = d / f"DE_CUONG_NOP_HOI_DONG_{ST}.md"
    tep.write_text("đề cương\n", encoding="utf-8", newline="\n")
    vt = DKM.van_tay_ung_vien(ST, "G10", goc)
    _ghi(d / "kiem_may_api" / f"A12_KIEM_NOI_DUNG_{ST}.json",
         {"tep": tep.name, "tep_sha256": DKM._sha_tep(tep), "luc": "2026-12-21T10:00:00", "cau": [], "ket_qua": [],
          DKM.TRUONG_VAN_TAY: vt})
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G10", _vt(goc, "G10"), goc)
    assert len(chua) == 1 and "phản biện máy" in chua[0] and len(ghi) == 1
    _ghi(d / "kiem_may_api" / f"PHAN_BIEN_MAY_{ST}.json",
         {"tep": tep.name, "tep_sha256": DKM._sha_tep(tep), "luc": "2026-12-21T10:01:00", "phat_hien": [],
          DKM.TRUONG_VAN_TAY: vt})
    chua, ghi = DKM.kiem_tren_ung_vien(ST, "G10", _vt(goc, "G10"), goc)
    assert chua == [] and len(ghi) == 2


def test_van_tay_ung_vien_dung_ham_cua_chup(goc, monkeypatch):
    vt = DKM.van_tay_ung_vien(ST, "G0", goc)
    assert vt == {"cong": "G0", "dau_van_tay": SK.noi_dung_khoa(goc / "exports" / ST, "G0")[0]}

    def hong(*a, **k):
        raise OSError("đĩa hỏng")

    monkeypatch.setattr(SK, "noi_dung_khoa", hong)
    loi = DKM.van_tay_ung_vien(ST, "G0", goc)  # lượt kiểm đã chi tiền vẫn ghi được báo cáo, nhưng không mang dấu
    assert loi.get("cong") == "G0" and "dau_van_tay" not in loi and "OSError" in loi.get("loi", "")


# ── chuan_khoa: gộp vào trục trích dẫn, mặc định dùng nguồn thật ────────────────────────────────────────────────────
def test_chuan_khoa_dung_nguon_that_ung_vien():
    assert CK.nguon_that()["ung_vien"] is CK._ung_vien_that


def test_danh_gia_g0_chua_kiem_tren_ban_ung_vien_thi_khong_khoa(goc):
    out = goc / "exports" / ST
    nguon = {**_nguon(), "kiem_may": lambda s, g, o: ([], []), "doi_chieu_nguon": lambda s, g, o: ([], []),
             "quyet_dinh": lambda s, g, o: ([], [])}
    kq = CK.danh_gia(ST, "G0", out, bo_dem=CK.BoDem(nguon))
    assert kq["ket"] == CK.CHUA_DO
    assert any("kiểm trên bản ứng viên (QĐ-5)" in x and "CHƯA có lượt" in x for x in kq["chua_do"])
    _bao_cao_g0(goc)
    kq = CK.danh_gia(ST, "G0", out, bo_dem=CK.BoDem(nguon))
    assert kq["ket"] == CK.DAT, kq["chua_do"]
    assert any("QĐ-5" in x for x in kq["truc"]["trich_dan"]["ghi_chu"])


def test_danh_gia_khau_khong_co_kiem_may_khong_doi(goc):
    nguon = {**_nguon(), "kiem_may": lambda s, g, o: ([], []), "doi_chieu_nguon": lambda s, g, o: ([], []),
             "quyet_dinh": lambda s, g, o: ([], [])}
    kq = CK.danh_gia(ST, "G1", goc / "exports" / ST, bo_dem=CK.BoDem(nguon))
    assert kq["ket"] == CK.DAT


def test_do_hong_thi_chua_do_khong_bao_gio_dat(goc):
    def hong(s, g, o):
        raise RuntimeError("đo hỏng")

    nguon = {**_nguon(), "ung_vien": hong}
    kq = CK.danh_gia(ST, "G0", goc / "exports" / ST, bo_dem=CK.BoDem(nguon))
    assert kq["ket"] == CK.CHUA_DO and any("QĐ-5" in x and "không đo được" in x for x in kq["chua_do"])


def test_de_tai_gia_lap_ngoai_luat(goc):
    _ghi(goc / "exports" / ST / "study_meta.json", {"study": ST, "study_kind": "synthetic_test", "gate_params": {}})
    chua, ghi = CK._ung_vien_that(ST, "G0", goc / "exports" / ST)
    assert chua == [] and len(ghi) == 1 and "giả lập" in ghi[0]


def test_de_tai_that_khong_gia_lap_thi_doi(goc):
    chua, _ = CK._ung_vien_that(ST, "G0", goc / "exports" / ST)
    assert len(chua) == 1 and "CHƯA có lượt" in chua[0]


# ── ba công cụ kiểm máy ghi dấu vân tay ĐÚNG khâu (dòng THI HÀNH, AST — không khớp chuỗi bình luận) ──────────────────
@pytest.mark.parametrize("tep,loai", [("kiem_tong_quan_g0_api.py", "G0"), ("kiem_noi_dung_trich_dan.py", "A12"),
                                      ("phan_bien_may_de_cuong.py", "PHAN_BIEN")])
def test_cong_cu_kiem_may_ghi_van_tay_dung_khau(tep, loai):
    cay = ast.parse((ROOT / "tools" / tep).read_text(encoding="utf-8"))
    gia_tri = [v for n in ast.walk(cay) if isinstance(n, ast.Dict)
               for k, v in zip(n.keys, n.values)
               if isinstance(k, ast.Constant) and k.value == DKM.TRUONG_VAN_TAY]
    assert len(gia_tri) == 1, f"{tep}: báo cáo phải ghi đúng một trường {DKM.TRUONG_VAN_TAY}"
    goi = gia_tri[0]
    assert isinstance(goi, ast.Call) and ast.unparse(goi.func) == "_van_tay_ung_vien"
    assert isinstance(goi.args[1], ast.Constant) and goi.args[1].value == DKM.CONG_CUA_LOAI[loai]
