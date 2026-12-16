"""Chốt MỞ VÌ CHUẨN ĐỔI + phép đo «MỞ THỪA» (`so_khoa.py mo --nhom-mo chuan_doi --dot …`, 16/12/2026).

Gốc (đo 16/12/2026 bằng `so_khoa.py tan-suat` trên vết QMS hai đề tài thật): 29 lần mở cổng; 6 lần thuộc nhóm «chuẩn
đổi» (CAPA-20261209-01) mở KHÔNG có bước đo tác động; 4/29 lần là G1/G3 mở «kéo theo» chuẩn G0 rồi khoá lại không sinh
phiên bản mới (nội dung không đổi) và buộc bác sĩ «cho qua» 3 lần. Chốt tại nguồn:
  · `--nhom-mo` bắt buộc ở CLI — không khai thì chốt chuẩn đổi bị vòng qua;
  · nhóm «chuan_doi» phải nêu đợt chuẩn (`config/dot_chuan_cong.json`); chỉ mở khi đợt đã hiệu lực, cổng thuộc đợt và
    phép đo của đợt trên BẢN LƯU phiên bản đang khoá ra KHONG_DAT — DAT/CHƯA ĐO/khâu hạ nguồn ⇒ GIỮ khoá;
  · `tan-suat` đếm «mở thừa» (khoá lại không sinh phiên bản mới) để phép đo hiệu lực thấy được tái diễn.
P-13 nguyên vẹn: chốt chỉ quyết có MỞ hay không, không sửa phiên bản đã khoá. Fixture tự dựng trong thư mục tạm, ngoại
tuyến; đồng hồ do test điều khiển; sổ đợt chuẩn là tệp tạm (sổ thật không bị đọc/ghi).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import dot_chuan as DC  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

ST = "de-tai-chuan-doi"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
LUC = "2026-12-16T08:00:00Z"
LH = {"loai": "loi_he_thong", "ma_loi": "LH-04", "mo_ta": "chuẩn G0 đổi sau khi khoá"}
MA_DOT = "DC-20261216-G0-THU"


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _dot(**kw) -> dict:
    d = {"ma": MA_DOT, "ten": "chuẩn G0 thử", "cong": ["G0"], "hieu_luc": "2026-12-16", "trang_thai": "hieu_luc",
         "duyet": "bác sĩ duyệt (kiểm thử)", "phep_do": None}
    d.update(kw)
    return d


@pytest.fixture()
def so_dot(tmp_path, monkeypatch):
    """Sổ đợt chuẩn TẠM — `dot_chuan.kiem_mo_chuan_doi` đọc DC.TEP_SO lúc gọi (không phải lúc định nghĩa)."""
    p = tmp_path / "dot_chuan_cong.json"

    def dat(*dot):
        _ghi(p, json.dumps({"schema": DC.SCHEMA, "dot": list(dot) or [_dot()]}, ensure_ascii=False))
        return p

    monkeypatch.setattr(DC, "TEP_SO", p)
    dat()
    return dat


@pytest.fixture()
def goc(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})
    monkeypatch.setattr(Q, "bay_gio", lambda: LUC)
    out = tmp_path / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    q = Q.thu_muc_qms(ST, tmp_path)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    return q


def _capa(q: Path, cong=("G0",)) -> str:
    ma = C.mo(q, {"muc_do": "chinh", "loai_van_de": "VD-07",
                  "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "kiểm thử chuẩn đổi"},
                  "pham_vi": {"loai": "de_tai", "study": ST, "cong": list(cong), "nguyen_tac": [], "rui_ro": []},
                  "van_de": {"mo_ta": "chuẩn cổng đổi", "can_cu": [{"loai": "tieu_chi", "gia_tri": "X"}]}},
             TN, study=ST)["ma"]
    C.tac_dong(q, ma, TN)
    return ma


def _do(ket, ghi=None):
    def do(study, gate, out_dir, ban_luu):
        if ghi is not None:
            ghi.append((study, gate, Path(out_dir).name, ban_luu))
        return {"ket": ket, "chi_tiet": [f"đo {gate} {ban_luu}: {ket}"]}
    return do


def _mo(q, gate="G0", **kw):
    return K.mo(q, gate, _capa(q, kw.pop("cong", (gate,))), TN, "chuẩn đổi", nguyen_nhan=LH, **kw)


def _dang_mo(q, gate="G0"):
    return bool(K.doc_so(q)["cong"][gate].get("mo_boi_capa"))


# ───────────────────────────────────────────────────────────────────── MỞ VÌ CHUẨN ĐỔI
def test_khoa_fixture_co_ban_luu_v1(goc):
    e = K.doc_so(goc)["cong"]["G0"]
    assert e["phien_ban_hien_hanh"] == 1 and e["phien_ban"], "fixture phải có bản lưu bất biến v1"


def test_chuan_doi_khong_neu_dot_bi_tu_choi(goc, so_dot):
    with pytest.raises(ValueError, match="phải nêu đợt chuẩn"):
        _mo(goc, nhom_mo="chuan_doi", do_dot=_do("KHONG_DAT"))
    assert not _dang_mo(goc)


def test_dot_kem_nhom_khac_bi_tu_choi(goc, so_dot):
    with pytest.raises(ValueError, match="--dot chỉ dùng với --nhom-mo chuan_doi"):
        _mo(goc, nhom_mo="loi_noi_dung", dot=MA_DOT)
    assert not _dang_mo(goc)


def test_dot_khong_co_trong_so_bi_tu_choi(goc, so_dot):
    with pytest.raises(ValueError, match="không xác định được đợt chuẩn"):
        _mo(goc, nhom_mo="chuan_doi", dot="DC-20261216-KHONG-CO", do_dot=_do("KHONG_DAT"))
    assert not _dang_mo(goc)


def test_dot_du_thao_bi_tu_choi(goc, so_dot):
    so_dot(_dot(trang_thai="du_thao", hieu_luc=None))
    with pytest.raises(ValueError, match="chưa có hiệu lực"):
        _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT, do_dot=_do("KHONG_DAT"))
    assert not _dang_mo(goc)


def test_khau_ha_nguon_khong_thuoc_dot_bi_tu_choi(goc, so_dot):
    """Gốc 4 lần «mở thừa»: G1/G3 mở «kéo theo» chuẩn G0 — chuẩn của khâu khác không làm khoá G1 hết đạt."""
    goi = []
    with pytest.raises(ValueError, match="Khâu hạ nguồn chỉ mở khi nội dung của CHÍNH nó phải đổi"):
        _mo(goc, "G1", cong=("G0", "G1"), nhom_mo="chuan_doi", dot=MA_DOT, do_dot=_do("KHONG_DAT", goi))
    assert goi == [] and not _dang_mo(goc, "G1")


def test_khoa_dat_chuan_moi_giu_khoa(goc, so_dot):
    with pytest.raises(ValueError, match="giữ khoá"):
        _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT, do_dot=_do("DAT"))
    assert not _dang_mo(goc)


def test_dot_chua_co_phep_do_la_chua_do_giu_khoa(goc, so_dot):
    with pytest.raises(ValueError, match="chưa có phép đo máy"):
        _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT)
    assert not _dang_mo(goc)


@pytest.mark.parametrize("do", [
    _do("CHUA_DO"),
    _do("ket-la"),  # kết lạ ⇒ chưa đo được, không bao giờ là căn cứ mở
    lambda *a: (_ for _ in ()).throw(RuntimeError("tệp bản lưu hỏng")),
])
def test_phep_do_khong_ra_khong_dat_thi_giu_khoa(goc, so_dot, do):
    with pytest.raises(ValueError, match="không mở khoá G0 vì chuẩn đổi"):
        _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT, do_dot=do)
    assert not _dang_mo(goc)


def test_khong_dat_thi_mo_va_ghi_ket_qua_do_vao_vet(goc, so_dot):
    goi = []
    _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT, do_dot=_do("KHONG_DAT", goi))
    assert goi == [(ST, "G0", ST, "v1")], "phải đo trên bản lưu bất biến của phiên bản ĐANG khoá"
    assert _dang_mo(goc)
    sk = [s for s in V.doc(goc) if s.get("loai") == "MO_KHOA"][-1]["chi_tiet"]
    assert sk["nhom_mo"] == "chuan_doi"
    assert sk["dot_chuan"] == {"ma": MA_DOT, "ket": "KHONG_DAT", "ban_luu": "v1", "chi_tiet": ["đo G0 v1: KHONG_DAT"]}


def test_dot_da_xu_ly_van_la_can_cu_hop_le(goc, so_dot):
    so_dot(_dot(trang_thai="da_xu_ly", xu_ly=[{"study": ST, "capa": "CAPA-X", "ket_qua": "đã xử lý"}]))
    _mo(goc, nhom_mo="chuan_doi", dot=MA_DOT, do_dot=_do("KHONG_DAT"))
    assert _dang_mo(goc)


def test_nhom_khac_khong_bi_chot_chuan_doi(goc, so_dot):
    _mo(goc, nhom_mo="loi_noi_dung")
    assert _dang_mo(goc)
    assert "dot_chuan" not in [s for s in V.doc(goc) if s.get("loai") == "MO_KHOA"][-1]["chi_tiet"]


def test_cli_nhom_mo_bat_buoc_va_dot_duoc_truyen(goc, so_dot, monkeypatch, capsys):
    ma = _capa(goc)
    goc_repo = goc.parent.parent.parent
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda study: goc_repo / "exports" / study)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda study, *a: goc_repo / "exports" / study / Q.THU_MUC_QMS)
    lenh = ["mo", "--study", ST, "--cong", "G0", "--capa", ma, "--ly-do", "chuẩn đổi", "--vai", "agent", "--ma", "x",
            "--nguyen-nhan", "loi_he_thong", "--ma-loi", "LH-04", "--mo-ta-loi", "chuẩn G0 đổi"]
    with pytest.raises(SystemExit) as e:
        K.main(lenh)  # thiếu --nhom-mo
    assert e.value.code == 2
    assert K.main(lenh + ["--nhom-mo", "chuan_doi"]) == 2  # thiếu --dot
    assert "phải nêu đợt chuẩn" in capsys.readouterr().err
    assert K.main(lenh + ["--nhom-mo", "chuan_doi", "--dot", MA_DOT]) == 2  # đợt chưa có phép đo ⇒ giữ khoá
    assert "chưa có phép đo máy" in capsys.readouterr().err
    assert not _dang_mo(goc)


def test_so_dot_that_hop_le_va_moi_dot_hieu_luc_g0_co_phep_do():
    """Sổ thật: mọi đợt đang hiệu lực phải có phép đo — không thì «mở vì chuẩn đổi» là bất khả (chỉ còn CHƯA ĐO)."""
    so = DC.doc_so()
    for d in so["dot"]:
        if d["trang_thai"] == "hieu_luc":
            assert d.get("phep_do"), f"{d['ma']} hiệu lực mà chưa có phép đo"


# ───────────────────────────────────────────────────────────────────── MỞ THỪA
@pytest.mark.parametrize("e, ky_vong", [
    (None, None),
    ({"mo_boi_capa": "CAPA-1", "mo_luc": "2026-12-10T00:00:00Z", "phien_ban": []}, None),  # đang mở theo chính lần đó
    ({"khoa_luc": "2026-12-11T00:00:00Z", "phien_ban": [{"so": 2, "capa": "CAPA-1", "khoa_luc": "x"}]}, True),
    ({"khoa_luc": "2026-12-11T00:00:00Z",
      "phien_ban": [{"so": 1, "capa": None, "khoa_luc": "2026-12-01T00:00:00Z"},
                    {"so": 2, "capa": None, "khoa_luc": "2026-12-11T00:00:00Z"}]}, True),  # lưu hồi cứu ⇒ thận trọng
    ({"khoa_luc": "2026-12-11T00:00:00Z",
      "phien_ban": [{"so": 1, "capa": None, "khoa_luc": "2026-12-01T00:00:00Z"},
                    {"so": 2, "capa": "CAPA-2", "khoa_luc": "2026-12-12T00:00:00Z"}]}, False),  # bản sau: CAPA khác
    ({"khoa_luc": "2026-12-11T00:00:00Z",
      "phien_ban": [{"so": 1, "capa": None, "khoa_luc": "2026-12-01T00:00:00Z"}]}, False),  # khoá lại, không bản mới
    ({"khoa_luc": "2026-12-01T00:00:00Z", "phien_ban": []}, None),  # chưa khoá lại sau lần mở
])
def test_doi_noi_dung_sau_mo(e, ky_vong):
    assert K.doi_noi_dung_sau_mo(e, "CAPA-1", "2026-12-10T00:00:00Z") is ky_vong


def test_mo_roi_khoa_lai_khong_doi_noi_dung_la_mo_thua(goc, so_dot, monkeypatch):
    out = goc.parent
    _mo(goc, "G1", cong=("G1",), nhom_mo="loi_noi_dung")
    monkeypatch.setattr(Q, "bay_gio", lambda: "2026-12-16T09:00:00Z")
    K.chup(goc, out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    e = K.doc_so(goc)["cong"]["G1"]
    assert not e.get("mo_boi_capa"), "khoá lại phải thành công"
    assert len(e["phien_ban"]) == 1, "nội dung không đổi ⇒ khoá lại không sinh phiên bản mới"
    lan = K.tan_suat_de_tai(goc, ST, K.doc_nhom_mo())
    g1 = [x for x in lan if x["gate"] == "G1"][-1]
    # lần mở cùng giây với lần khoá v1 (đồng hồ fixture) — v1 là phiên bản BỊ mở, không phải bản sinh ra sau lần mở
    assert g1["doi_noi_dung"] is False


def test_mo_roi_khoa_lai_co_doi_noi_dung_khong_phai_mo_thua(goc, so_dot, monkeypatch):
    out = goc.parent
    _mo(goc, "G1", cong=("G1",), nhom_mo="loi_noi_dung")
    _ghi(out / "G1_A2.md", "thiết kế — bản sửa theo CAPA\n")
    monkeypatch.setattr(Q, "bay_gio", lambda: "2026-12-16T09:00:00Z")
    K.chup(goc, out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    e = K.doc_so(goc)["cong"]["G1"]
    assert not e.get("mo_boi_capa") and len(e["phien_ban"]) == 2
    g1 = [x for x in K.tan_suat_de_tai(goc, ST, K.doc_nhom_mo()) if x["gate"] == "G1"][-1]
    assert g1["doi_noi_dung"] is True


def test_tan_suat_liet_ke_mo_thua(monkeypatch, tmp_path):
    so = {"schema": K.SCHEMA_NHOM_MO, "nhom": {"chuan_doi": "a", "loi_noi_dung": "b", "sua_sau_khoa": "c", "khac": "d"},
          "theo_ma_loi": {}, "hoi_cuu": []}
    p = tmp_path / "so.json"
    _ghi(p, json.dumps(so))

    def x(gate, doi):
        return {"study": "a", "stt": 1, "luc": "2026-12-14T10:00:00Z", "gate": gate, "capa": "CAPA-1",
                "ai_quyet": None, "ma_loi": None, "nhom": "chuan_doi", "nguon": "x", "ghi_chu": "",
                "khoa_truoc_luc": "2026-12-13T10:00:00Z", "gio_khoa_den_mo": 24.0, "khoa_lai_luc": None,
                "gio_sua": None, "doi_noi_dung": doi}

    monkeypatch.setattr(K, "_de_tai_that", lambda e: ["a"])
    monkeypatch.setattr(K, "tan_suat_de_tai", lambda q, st, s: [x("G0", True), x("G1", False), x("G3", None)])
    kq = K.tan_suat(tmp_path, tep_nhom=p)
    assert len(kq["mo_thua"]) == 1 and kq["mo_thua"][0].startswith("a G1 ")
