"""Khâu đề xuất G0–G1 (bác sĩ 22/12/2026: «G0 … và G1 … phải đạt sự tự động»): agent soạn đủ ở tệp riêng, máy chấm thử,
bác sĩ đọc một phiếu rồi chốt. Chạy bộ sinh và bộ chấm G0/G1 THẬT trên bản sao đề tài mẫu đã xoá trắng phần chốt.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import chay_xuyen_suot as CXS  # noqa: E402
import de_xuat_g0_g1 as DX  # noqa: E402
import g0_quality_gate as G0Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import md2docx_vn  # noqa: E402
import run_g0_auto as RG0  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

MA = "PYTEST-de-xuat"
CAN_CU = ["chuẩn: STROBE"]


def _bo_dinh_danh(v):
    """Bỏ PMID/DOI trong lời văn: đề xuất giả lập chỉ dùng nguồn thuộc nền."""
    if isinstance(v, str):
        return re.sub(r"\s*\((?:PMID|DOI)[^)]*\)|PMID\s*\d+|10\.\d{4,9}/[^\s;,)]+", "", v)
    if isinstance(v, list):
        return [_bo_dinh_danh(x) for x in v]
    return {k: _bo_dinh_danh(x) for k, x in v.items()} if isinstance(v, dict) else v


#: Kết quả một lượt bộ sinh theo (lệnh, nội dung đầu vào) — xem `_sinh_nho`.
_NHO: dict = {}
_GIO_RE = re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:[+-]\d\d:?\d\d|Z)?")
_SINH_THAT = DX._chay_bo_sinh
_WORD_THAT = md2docx_vn.markdown_to_docx


def _sinh_nho(lenh, noi):
    """Bộ sinh THẬT, mỗi (lệnh, đầu vào) chạy một lần trong tiến trình; lần sau đặt lại đúng các tệp nó đã ghi.

    Bộ sinh là tiến trình con ~10 giây, các bài dưới đây gọi nó hàng chục lần trên cùng đầu vào: tệp test thành vài phút
    một lượt, 31 đột biến ⇒ mảnh CI bị huỷ ở phút 60 (22/12/2026). Đầu vào so theo byte của mọi tệp, bỏ mốc giờ và
    phiếu (bộ sinh không đọc phiếu; phiếu chứa đường dẫn thư mục tạm của từng bài)."""
    goc_ex = Path(noi) / "exports"
    truoc = {q.relative_to(goc_ex): q.read_bytes() for q in sorted(goc_ex.rglob("*")) if q.is_file()}
    h = hashlib.sha256(repr(tuple(lenh)).encode())
    for q, d in truoc.items():
        if q.stem == Path(DX.PHIEU.format(study=MA)).stem:
            continue
        h.update(q.as_posix().encode() + b"\0" + _GIO_RE.sub(b"", d) + b"\0")
    khoa = h.hexdigest()
    if khoa not in _NHO:
        kq = _SINH_THAT(lenh, noi)
        sau = {q.relative_to(goc_ex): q.read_bytes() for q in goc_ex.rglob("*") if q.is_file()}
        _NHO[khoa] = (kq, {q: d for q, d in sau.items() if truoc.get(q) != d}, [q for q in truoc if q not in sau])
        return kq
    kq, ghi, bo = _NHO[khoa]
    for q, d in ghi.items():
        (goc_ex / q).parent.mkdir(parents=True, exist_ok=True)
        (goc_ex / q).write_bytes(d)
    for q in bo:
        (goc_ex / q).unlink()
    return kq


def _word_nho(van, dich, *a, **k):
    """Bản Word của phiếu: cùng lời văn (không kể thư mục tạm của từng bài) ⇒ dựng một lần (~2,6 giây) rồi chép."""
    khoa = ("docx", van.replace(str(Path(dich).parents[2]), ""))
    if khoa not in _NHO:
        _WORD_THAT(van, dich, *a, **k)
        _NHO[khoa] = Path(dich).read_bytes()
    Path(dich).write_bytes(_NHO[khoa])


@pytest.fixture(autouse=True)
def _dung_lai_ket_qua_bo_sinh(monkeypatch):
    for ham in (DX.kiem, DX.chot, DX.ap_va_cham):
        monkeypatch.setitem(ham.__kwdefaults__, "sinh", _sinh_nho)
    monkeypatch.setattr(md2docx_vn, "markdown_to_docx", _word_nho)


@pytest.fixture(scope="module")
def nen(tmp_path_factory):
    """Đề tài mới: có nền bằng chứng G0, chưa có câu hỏi, chưa có đề cương; agent đã soạn tệp đề xuất."""
    goc = tmp_path_factory.mktemp("nen")
    out = goc / "exports" / MA
    out.mkdir(parents=True)
    DTM.chep_mau(goc / "exports", MA, "G0_*")
    meta = json.loads((DTM.THU_MUC_MAU / "study_meta.json").read_text(encoding="utf-8"))
    dx = {"schema": DX.SCHEMA, "ngay_soan": "2026-12-22", "nguoi_soan": "cau-hoi-nghien-cuu, thiet-ke-nghien-cuu",
          "cau_hoi": "Bao nhiêu phần trăm người bệnh được xét nghiệm đủ hai chỉ số trong 12 tháng?",
          "diem_quyet_dinh": [{"cau_hoi": "Lấy mẫu hay lấy hết?", "khuyen_nghi": "Lấy mẫu", "ly_do": "đủ độ chính xác",
                               "lua_chon": [{"ten": "Lấy mẫu", "he_qua": "ít hồ sơ hơn"},
                                            {"ten": "Lấy hết", "he_qua": "tốn công hơn"}]}]}
    for cong in ("G0", "G1"):
        dx[cong] = {}
        for k, v in meta["gate_params"][cong].items():
            if (k in DX.khoa_hop_le(cong) or k == "budget") and G0Q._present(v):
                dx[cong][k] = {"gia_tri": _bo_dinh_danh(v), "can_cu": list(CAN_CU)}
                if k in DX.PHAI_HOI_BAC_SI[cong]:
                    dx[cong][k]["bac_si_kiem"] = f"{k} đúng thực tế đơn vị?"
        meta["gate_params"][cong] = json.loads(json.dumps(GC._GATE_PARAMS_SKELETON[cong]))
    dx["G0"]["bo_ket_cuc_cot_loi"]["gia_tri"].update(nguon="https://www.comet-initiative.org/Studies")
    meta["gate_params"] = {g: meta["gate_params"][g] for g in ("G0", "G1")}
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                                         newline="\n")
    _ghi(out, dx)
    return goc


def _ghi(out, dx):
    (out / DX.TEP.format(study=MA)).write_text(json.dumps(dx, ensure_ascii=False), encoding="utf-8", newline="\n")


@pytest.fixture()
def goc(nen, tmp_path):
    shutil.copytree(nen / "exports", tmp_path / "exports")
    return tmp_path


def _dx(goc):
    return json.loads((goc / "exports" / MA / DX.TEP.format(study=MA)).read_text(encoding="utf-8"))


def _meta(goc):
    return json.loads((goc / "exports" / MA / "study_meta.json").read_text(encoding="utf-8"))


def _anh(goc):
    """Dấu băm từng tệp: so thẳng nội dung thì khi lệch, pytest mất 15 phút dựng phần khác nhau của hai khối byte."""
    return {p.relative_to(goc).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in goc.rglob("*") if p.is_file()}


def _loi(goc, sua):
    dx = _dx(goc)
    sua(dx)
    return DX.kiem_tinh(dx, _meta(goc), goc / "exports" / MA, MA, ["G0", "G1"])


def _phieu(goc):
    kq = DX.kiem(MA, goc)
    assert kq["dat"], (kq["loi"], kq["cham_thu"])
    return DX.ghi_phieu(MA, goc, kq)[0]


def _nhap(**doi):
    """Người gõ: «dung» cho mọi dữ kiện, ngày tra hôm nay, DONG-Y; `doi` thay câu trả lời theo cụm trong câu hỏi."""
    hoi = []

    def nhap(cau):
        hoi.append(cau)
        for k, v in doi.items():
            if k.replace("_", " ") in cau:
                return v
        return "dung" if "«dung»" in cau else "hom nay" if "tự tra" in cau else DX.CAU_DONG_Y
    nhap.hoi = hoi
    return nhap


# ── kiểm ────────────────────────────────────────────────────────────────────
def test_de_xuat_du_thi_cham_thu_dat_ca_hai_cong_va_khong_ghi_gi(goc):
    truoc = _anh(goc)
    kq = DX.kiem(MA, goc)
    assert kq["loi"] == []
    assert {c: v["trang_thai"] for c, v in kq["cham_thu"].items()} == DX.DAT, kq["cham_thu"]
    assert kq["dat"] and _anh(goc) == truoc


def test_thieu_mot_o_cua_cong_thi_cham_thu_khong_dat(goc):
    dx = _dx(goc)
    dx["G1"].pop("inclusion_criteria")
    _ghi(goc / "exports" / MA, dx)
    kq = DX.kiem(MA, goc)
    assert not kq["dat"] and kq["cham_thu"]["G0"]["trang_thai"] == DX.DAT["G0"]
    assert kq["cham_thu"]["G1"]["con_thieu"]


@pytest.mark.parametrize("cong,khoa,o,mau", [
    ("G0", "pico_confirmed", {"gia_tri": True, "can_cu": CAN_CU}, "chỉ bác sĩ ghi"),
    ("G0", "registry_manual_checked", {"gia_tri": {"ictrp": "2026-12-22"}, "can_cu": CAN_CU}, "chỉ bác sĩ ghi"),
    ("G0", "dau_van_tay_chot", {"gia_tri": "ab" * 8, "can_cu": CAN_CU}, "chỉ bác sĩ ghi"),
    ("G1", "reviewed_by_role", {"gia_tri": "PI", "can_cu": CAN_CU}, "chỉ bác sĩ ghi"),
    ("G1", "design_confirmed", {"gia_tri": True, "can_cu": CAN_CU}, "chỉ bác sĩ ghi"),
    ("G0", "query_en", {"gia_tri": "a AND b", "can_cu": CAN_CU}, "tra lại G0 trước"),
    ("G0", "populatoin", {"gia_tri": "x", "can_cu": CAN_CU}, "không có trong hợp đồng"),
    ("G0", "population", "chỉ là chuỗi", "phải là {gia_tri"),
    ("G0", "population", {"gia_tri": "[CẦN ĐIỀN quần thể]", "can_cu": CAN_CU}, "còn trống"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": []}, "thiếu căn cứ"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["theo kinh nghiệm"]}, "không đúng khuôn"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["PMID 99999991"]}, "99999991"),
    ("G0", "population", {"gia_tri": "người bệnh (PMID 99999991)", "can_cu": CAN_CU}, "99999991"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["DOI 10.9999/khong.co"]}, "10.9999/khong.co"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["tệp: khong_co.md"]}, "không có thật"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["tệp: ../../../../../../etc/hosts"]}, "không có thật"),
    ("G0", "population", {"gia_tri": "người bệnh", "can_cu": ["giả định: đủ người"]}, "bac_si_kiem"),
    ("G0", "finer_feasible", {"gia_tri": "ĐẠT — đủ người bệnh", "can_cu": CAN_CU}, "chỉ bác sĩ biết"),
    ("G1", "budget", {"gia_tri": [{"nhom": "in phiếu"}], "can_cu": CAN_CU}, "chỉ bác sĩ biết"),
])
def test_o_de_xuat_sai_bi_bat(goc, cong, khoa, o, mau):
    loi = _loi(goc, lambda dx: dx[cong].update({khoa: o}))
    assert any(x.startswith(f"{cong}.{khoa}:") and mau in x for x in loi), loi


@pytest.mark.parametrize("sua,mau", [
    (lambda d: d.pop("G1"), "chưa có đề xuất cho G1"), (lambda d: d.update(schema="x"), "schema"),
    (lambda d: d.update(cau_hoi=""), "cau_hoi"),
    (lambda d: d["diem_quyet_dinh"][0]["lua_chon"].pop(), "điểm quyết định 1"),
    (lambda d: d.update(cau_hoi="Hỏi bệnh nhân qua số " + "09" + "1234" * 2 + " được không?"), "định danh"),
])
def test_tep_de_xuat_sai_bi_bat(goc, sua, mau):
    loi = _loi(goc, sua)
    assert any(mau in x for x in loi), loi


def test_khong_neu_lua_chon_nao_thi_phai_noi_ly_do_va_bac_si_doc_duoc(goc):
    """23/12/2026: một câu hỏi duy nhất, không nêu lựa chọn, là máy chọn thay chủ nhiệm ⇒ phải nói lý do ở phiếu."""
    cho_ho = "chưa nêu điểm quyết định nào"
    for trong in ([], None):
        assert any(cho_ho in x for x in _loi(goc, lambda dx, t=trong: dx.update(diem_quyet_dinh=t)))
    assert any(cho_ho in x for x in _loi(goc, lambda dx: dx.pop("diem_quyet_dinh")))
    rong = {"diem_quyet_dinh": [], "ly_do_khong_co_diem_quyet_dinh": " "}
    assert any(cho_ho in x for x in _loi(goc, lambda dx: dx.update(rong)))
    dx = _dx(goc)
    dx.update(diem_quyet_dinh=[], ly_do_khong_co_diem_quyet_dinh="Chủ nhiệm đã nêu đủ quần thể, kết cục, thiết kế")
    # câu hỏi đã chốt, chỉ còn đề cương lõi ⇒ không đòi lại lựa chọn của câu hỏi
    dx_g1 = {k: v for k, v in dx.items() if k != "ly_do_khong_co_diem_quyet_dinh"}
    assert not any(cho_ho in x for x in DX.kiem_tinh(dx_g1, _meta(goc), goc / "exports" / MA, MA, ["G1"]))
    _ghi(goc / "exports" / MA, dx)
    van = _phieu(goc).read_text(encoding="utf-8")
    assert "Điểm cần bác sĩ quyết" in van and "Không có. Lý do: Chủ nhiệm đã nêu đủ quần thể" in van


def test_khong_de_len_gia_tri_bac_si_da_ghi(goc):
    m = _meta(goc)
    m["gate_params"]["G0"]["population"] = "người bệnh bác sĩ đã chọn"
    out = goc / "exports" / MA
    assert any("G0.population" in x and "không được đè" in x for x in DX.kiem_tinh(_dx(goc), m, out, MA, ["G0", "G1"]))
    m["gate_params"]["G0"]["population"] = _dx(goc)["G0"]["population"]["gia_tri"]
    assert DX.kiem_tinh(_dx(goc), m, out, MA, ["G0", "G1"]) == []


@pytest.mark.parametrize("rut,goc_tt,nhan", [("ok", "resolved", True), ("retracted", "resolved", False),
                                             ("unknown_fetch_error", "resolved", False), ("ok", "unresolved", False)])
def test_nguon_ngoai_nen_chi_nhan_khi_da_kiem_sach(goc, rut, goc_tt, nhan):
    out = goc / "exports" / MA
    (out / "A12_RETRACTION_RECEIPT.json").write_text(json.dumps({"results": {"99999991": {"status": rut}}}),
                                                     encoding="utf-8", newline="\n")
    (out / "A12_METADATA_RECEIPT.json").write_text(json.dumps(
        {"metadata": {"99999991": {"status": goc_tt, "doi": "10.9999/Co.That"}}}), encoding="utf-8", newline="\n")
    loi = _loi(goc, lambda dx: dx["G0"]["population"].update(can_cu=["PMID 99999991", "DOI 10.9999/co.that"]))
    assert (loi == []) is nhan, loi


@pytest.mark.parametrize("cau,chan", [
    ("người bệnh khám từ 01/02/2026", "2026-02-01"), ("người bệnh khám từ 01-02-2026", "2026-02-01"),
    ("khám 01/01/2026–31/12/2026, tái khám 05/03/2026", "2026-03-05"), ("khám 01/01/2026–31/12/2026", None),
    ("khám 01/01/2026 đến 31/12/2026", None), ("người bệnh khám từ 2026-02-01", None)])
def test_ngay_le_bi_bao_truoc_khi_cham_thu_dung_luat_bo_sinh(goc, cau, chan):
    """27/12/2026: agent ghi ngày lẻ dd/mm/yyyy, tới lúc dựng tài liệu cổng mới bị chặn vì nghi ngày sinh."""
    loi = _loi(goc, lambda dx: dx["G0"]["population"].update(gia_tri=cau))
    assert (loi == []) if chan is None else any(chan in x for x in loi), loi
    r2 = [x for x in RG0.guardrail_check_g0(cau, {})["errors"] if x.startswith("R2")]
    assert bool(r2) is (chan is not None), r2  # hai nơi cùng một luật


# ── phiếu ───────────────────────────────────────────────────────────────────
def test_phieu_dem_du_bai_da_sang_o_ca_ba_nhanh(goc):
    """27/12/2026: phiếu ghi «4 không liên quan» trong khi nhánh tìm không lọc đã sàng 107 bài."""
    t3 = json.loads((goc / "exports" / MA / f"G0_TONG_HOP_BANG_CHUNG_{MA}.json").read_text(encoding="utf-8"))
    dem = Counter(x["lien_quan"] for k in ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc") for x in t3[k])
    assert t3["sang_loc_khong_loc"] and min(dem.values()) > 0  # mẫu phải có đủ thứ để đếm
    assert (f"Bài đã sàng: {dem['truc_tiep']} trực tiếp, {dem['gian_tiep']} gián tiếp, {dem['khong']} không liên quan."
            in _phieu(goc).read_text(encoding="utf-8"))


def test_phieu_du_noi_dung_de_doc_va_chot(goc):
    van = _phieu(goc).read_text(encoding="utf-8")
    dx = _dx(goc)
    assert dx["cau_hoi"] in van and f"`{DX.dau_de_xuat(goc / 'exports' / MA, MA)}`" in van
    assert "Lấy hết: tốn công hơn" in van and "finer_feasible đúng thực tế đơn vị?" in van
    assert "WHO ICTRP" in van and "PROSPERO" not in van and "| None |" not in van
    t4 = json.loads((goc / "exports" / MA / f"G0_KHOANG_TRONG_{MA}.json").read_text(encoding="utf-8"))
    assert f"chot --study {MA}" in van and f"Khoảng trống: {t4['phat_bieu_khoang_trong']}" in van
    for cong in ("G0", "G1"):
        for k in dx[cong]:
            assert f"| {DX.NHAN.get(k, k)} |" in van, k
    so = [int(x) for x in re.findall(r"^## (\d+)\.", van, re.M)]
    assert so == list(range(1, len(so) + 1))


def test_phieu_hien_ca_phan_da_ghi_san_trong_ho_so(goc):
    """Lần chốt xác nhận mọi ô của cổng ⇒ ô ghi sẵn từ trước cũng phải nằm trên phiếu để bác sĩ đọc."""
    out, dx, m = goc / "exports" / MA, _dx(goc), _meta(goc)
    m["gate_params"]["G0"]["hypothesis_h0"] = dx["G0"].pop("hypothesis_h0", {}).get("gia_tri") or "không có — mô tả"
    (out / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    _ghi(out, dx)
    van = _phieu(goc).read_text(encoding="utf-8")
    assert "| Giả thuyết H0 |" in van and "đã ghi trong hồ sơ đề tài" in van


# ── chốt ────────────────────────────────────────────────────────────────────
def test_chot_ghi_du_hai_cong_bang_bo_cham_that(goc):
    _phieu(goc)
    nhap = _nhap()
    assert DX.chot(MA, goc, nhap=nhap) == 0
    out, m = goc / "exports" / MA, _meta(goc)
    assert DX.cong_can_chot(MA, goc) == []
    g0, g1 = m["gate_params"]["G0"], m["gate_params"]["G1"]
    assert g0["pico_confirmed"] is True and g0["registry_manual_checked"]["ictrp"] and g0["reviewed_by_role"]
    assert g1["protocol_core_confirmed"] is True and g1["dau_van_tay_chot"]
    assert g1["design"] == _dx(goc)["G1"]["design"]["gia_tri"]
    bien = json.loads((out / DX.BIEN_NHAN).read_text(encoding="utf-8").splitlines()[-1])
    assert bien["cong"] == ["G0", "G1"]
    assert len(bien["tra_loi"]) == len(nhap.hoi) - 3  # trừ hai ngày tra (WHO ICTRP, COMET) và DONG-Y
    assert DX.kiem(MA, goc)["dat"]  # đã chốt ⇒ không đòi đề xuất nữa


@pytest.mark.parametrize("doi", [{"finer_feasible_đúng": "sai"}, {"WHO_ICTRP": ""}, {"WHO_ICTRP": "2999-01-01"},
                                 {"COMET": ""}, {"để_ghi": "dong y"}])
def test_chot_khong_du_loi_xac_nhan_thi_khong_ghi_gi(goc, doi):
    _phieu(goc)
    truoc = _anh(goc)
    doi = {("finer_feasible đúng" if k.startswith("finer") else k): v for k, v in doi.items()}
    nhap = _nhap()

    def go(cau):
        for k, v in doi.items():
            if (k if " " in k else k.replace("_", " ")) in cau:
                return v
        return nhap(cau)
    assert DX.chot(MA, goc, nhap=go) == 1
    assert _anh(goc) == truoc


@pytest.mark.parametrize("ngay_may", ["2020-01-02", None])
def test_ngay_tra_comet_la_ngay_bac_si_tu_tra(goc, ngay_may):
    """27/12/2026: COMET không cho máy tra nên agent tra thay trên PubMed, và ngày đó vào hồ sơ như ngày tra COMET."""
    dx = _dx(goc)
    cos = dx["G0"]["bo_ket_cuc_cot_loi"]["gia_tri"]
    cos.pop("ngay_tra", None)
    if ngay_may:
        cos["ngay_tra"] = ngay_may
    _ghi(goc / "exports" / MA, dx)
    van = _phieu(goc).read_text(encoding="utf-8")  # agent không có ngày thì chấm thử vẫn đạt, không phải bịa ngày
    assert "- COMET (" in van and f"«{G0Q.KET_QUA_COT_LOI['chua_co']}»" in van and "2020-01-02" not in van
    assert DX.chot(MA, goc, nhap=_nhap(COMET="2021-03-04")) == 0
    g0 = _meta(goc)["gate_params"]["G0"]
    assert g0["bo_ket_cuc_cot_loi"]["ngay_tra"] == "2021-03-04"
    assert g0["registry_manual_checked"]["ictrp"] != "2021-03-04"
    bien = json.loads((goc / "exports" / MA / DX.BIEN_NHAN).read_text(encoding="utf-8").splitlines()[-1])
    assert bien["ngay_tra"]["comet"] == "2021-03-04"


def test_khong_hoi_lai_comet_khi_ho_so_da_co_hoac_khong_ap_dung(goc):
    dx, m = _dx(goc), _meta(goc)
    assert DX.can_comet(dx, m)
    m["gate_params"]["G0"]["bo_ket_cuc_cot_loi"] = {"ngay_tra": "2026-12-01", "ket_qua": "chua_co"}
    assert not DX.can_comet(dx, m)
    dx["G0"]["bo_ket_cuc_cot_loi"]["gia_tri"]["ket_qua"] = "khong_ap_dung"
    assert not DX.can_comet(dx, _meta(goc))
    assert not DX.can_comet({"G1": {}}, _meta(goc))


@pytest.mark.parametrize("go,nhan", [("2999-01-01", False), ("", False), ("31/12/2020", False), ("2020-12-31", True)])
def test_ngay_tra_phai_la_ngay_that_khong_o_tuong_lai(go, nhan):
    assert DX._hoi_ngay(lambda _c: go, "WHO ICTRP") == (go if nhan else None)


def test_phieu_cu_thi_khong_chot_duoc(goc):
    _phieu(goc)
    dx = _dx(goc)
    dx["G0"]["population"]["gia_tri"] += " và người nhà"
    _ghi(goc / "exports" / MA, dx)
    truoc = _anh(goc)
    assert DX.chot(MA, goc, nhap=lambda c: pytest.fail("không được hỏi khi phiếu cũ")) == 1
    assert _anh(goc) == truoc


@pytest.mark.parametrize("tep", ["study_meta.json", "G0_pubmed_raw.json", f"G0_TONG_HOP_BANG_CHUNG_{MA}.json",
                                 f"G0_KHOANG_TRONG_{MA}.json"])
def test_doi_nen_bang_chung_sau_khi_in_phieu_thi_phieu_cu(goc, tep):
    """Bác sĩ đọc phiếu dựng từ nền nào thì chốt đúng nền đó: nền đổi (kể cả đổi chỗ trống) ⇒ phải in lại."""
    _phieu(goc)
    p = goc / "exports" / MA / tep
    p.write_text((p.read_text(encoding="utf-8") if p.is_file() else "{}") + "\n", encoding="utf-8", newline="\n")
    truoc = _anh(goc)
    assert DX.chot(MA, goc, nhap=lambda c: pytest.fail("không được hỏi khi nền đã đổi")) == 1
    assert _anh(goc) == truoc


def test_cham_that_khong_dat_thi_hoan_nguyen_tron(goc):
    _phieu(goc)
    truoc = _anh(goc)

    def sinh(lenh, noi):
        kq = _sinh_nho(lenh, noi)
        if noi == goc and lenh[0] == "run_g1_auto.py":  # trên tệp thật: đề cương sinh ra bị hỏng
            (goc / "exports" / MA / "G1_checkpoint.json").write_text("{}", encoding="utf-8", newline="\n")
        return kq
    assert DX.chot(MA, goc, nhap=_nhap(), sinh=sinh) == 1
    assert _anh(goc) == truoc


def test_agent_khong_chot_duoc_qua_pipe(goc, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", type("P", (), {"isatty": lambda self: False})())
    monkeypatch.setattr(DX, "chot", lambda *a, **k: pytest.fail("không được vào chốt khi không có terminal"))
    assert DX.main(["chot", "--study", MA, "--goc", str(goc)]) == 3
    assert "chỉ chạy ở terminal" in capsys.readouterr().err


# ── nối vào chuỗi xuyên suốt ────────────────────────────────────────────────
def _ctx(goc):
    return CXS.NguCanh(MA, exports=goc / "exports", so=CXS.SoBienNhan(goc / "so.json"))


CHUOI = {"cong": [{"gate": "G0", "muc": "CHUA_DAT"}, *({"gate": f"G{i}", "muc": "CHUA_CHAY"} for i in range(1, 5))]}


def _buoc(goc):
    ctx = _ctx(goc)
    ctx.da_dung_giay = True
    return ctx, CXS.buoc_giay(ctx, CHUOI)


def test_chuoi_giao_agent_soan_roi_may_in_phieu_roi_bac_si_chot(goc):
    out = goc / "exports" / MA
    cp = json.loads((out / "G0_checkpoint.json").read_text(encoding="utf-8"))
    cp["needs_input"] = GC.needs_input(GC.REASON_MISSING_PICO, "chưa chốt", "", [])
    (out / "G0_checkpoint.json").write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    tep = out / DX.TEP.format(study=MA)
    van = tep.read_bytes()
    tep.unlink()
    _, b = _buoc(goc)
    assert (b.ma, b.loai) == ("G0.de_xuat", CXS.AGENT) and str(tep) in " ".join(b.chi_tiet)
    tep.write_bytes(van)
    ctx, b = _buoc(goc)
    assert (b.ma, b.loai, b.lenh) == ("G0.phieu", CXS.MAY, ["de_xuat_g0_g1.py", "phieu", "--study", MA])
    CXS.kiem_lenh_duoc_phep(b.lenh)
    hong = CXS.sau_khi_chay(ctx, b, 1, "🔴 G0.population: thiếu căn cứ")
    assert (hong.ma, hong.loai) == ("G0.de_xuat", CXS.AGENT) and "thiếu căn cứ" in " ".join(hong.chi_tiet)
    _phieu(goc)
    _, b = _buoc(goc)
    assert (b.ma, b.loai) == ("G0.chot", CXS.NGUOI) and f"chot --study {MA}" in " ".join(b.chi_tiet)
    assert ".docx" in " ".join(b.chi_tiet)
    tep.write_bytes(tep.read_bytes() + b"\n")  # đề xuất đổi sau khi in phiếu ⇒ in lại, không mời chốt trên phiếu cũ
    _, b = _buoc(goc)
    assert (b.ma, b.loai) == ("G0.phieu", CXS.MAY)


def test_chua_co_nen_bang_chung_thi_khong_doi_agent_doan(goc):
    out = goc / "exports" / MA
    cp = json.loads((out / "G0_checkpoint.json").read_text(encoding="utf-8"))
    cp["needs_input"] = GC.needs_input("MISSING_EVIDENCE_BASE", "PubMed không tra được", "", [])
    (out / "G0_checkpoint.json").write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    _, b = _buoc(goc)
    assert b.ma == "G0.dau_vao"


def test_may_khong_bao_gio_goi_duoc_lenh_chot():
    with pytest.raises(PermissionError, match="chot"):
        CXS.kiem_lenh_duoc_phep(["de_xuat_g0_g1.py", "chot", "--study", MA])


# ── thiết kế ghi rõ trong tên đề tài ────────────────────────────────────────
@pytest.mark.parametrize("ten,ma", [
    ("Tuân thủ dùng thuốc ở người bệnh ngoại trú: nghiên cứu cắt ngang", "cross_sectional"),
    ("Hiệu quả tư vấn: thử nghiệm ngẫu nhiên có đối chứng", "rct"), ("Nghiên cứu bệnh–chứng về ngã", "case_control"),
    ("Tuổi lúc chẩn đoán và tiên lượng người bệnh", None), ("Thuần tập và cắt ngang lặp lại", None), (None, None),
])
def test_ten_de_tai_neu_ro_thiet_ke_thang_goi_y_sinh_tu_pubmed(ten, ma):
    assert G0Q.thiet_ke_trong_ten(ten) == ma
    goi_y = "Nghiên cứu phân tích dưới nhóm / quần thể đặc thù / pragmatic trial"
    assert G0Q.expected_reporting_standard(goi_y, {"title": ten})["design_code"] == (ma or "rct")
