"""G6-AUTO-17 — tái chạy tất định trên bản sao tạm (NTC-G6-4 «Kết quả tái lập được») — Đ5a của phương án (b).

Bác sĩ duyệt nguyên văn 05/12/2026: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì
phương án đó được đưa ra dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)» — gồm ánh xạ G6-AUTO-17
→ NTC-G6-4; kiểm chéo SPSS/R (Đ5b) giữ vai tư vấn.

Khoảng hở được vá (đo 05/12/2026, audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md ở repo gốc): trụ tái lập không
có phép CHẠY LẠI nào — tóm tắt sửa tay sau lượt chạy hay nhánh phân tích không tất định vẫn qua cổng G6.
Dữ liệu giả, không PII; cổng G2/G4/G5 giả lập như test chay_sap_g6 sẵn có.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import math
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
pytest.importorskip("numpy")
pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import tai_chay_g6 as TC  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai, _vao_tien_trinh  # noqa: E402

READY = "READY_FOR_STATISTICIAN_REVIEW"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _chay(goc: Path, monkeypatch) -> Path:
    """Đề tài thử đã khoá dữ liệu + đặc tả đã duyệt (bỏ mục chờ làm tay), chạy SAP bằng ĐÚNG chay_sap_g6."""
    d = _de_tai(goc)
    dt = _dac_ta(d)
    _dac_ta(d, phan_tich=[pt for pt in dt["phan_tich"] if not pt.get("chua_tu_dong")])
    _vao_tien_trinh(monkeypatch, goc, d)
    with contextlib.redirect_stdout(io.StringIO()):
        assert CS.main(["chay", "--study", "SAP", "--khong-ve"]) == 0
    return d


def _bo_chay_trong_tien_trinh(monkeypatch, da_thay: list):
    """`chay_ban_sao` chạy ĐÚNG chay_sap_g6 trên BẢN SAO (gốc bản sao làm BASE/EXPORTS) trong tiến trình."""

    def chay_ban_sao(repo: Path, study: str):
        da_thay.append(repo)
        _vao_tien_trinh(monkeypatch, repo, repo / "exports" / study)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ma = CS.main(["chay", "--study", study, "--khong-ve"])
        return ma, out.getvalue()

    return chay_ban_sao


def _anh_chup(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): _sha(p) for p in sorted(d.rglob("*")) if p.is_file()}


def _thu(fn, *a, **k) -> tuple[list[dict], object]:
    ket: list[dict] = []

    def add(ma, dat, chi_tiet, chan=False):
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    return ket, fn(*a, add, **k)


def _sua_json(p: Path, fn) -> None:
    x = json.loads(p.read_text(encoding="utf-8"))
    fn(x)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


# ═════════════════════════════════════════════════════════════════ bộ đối chiếu số (dung sai làm tròn)

@pytest.mark.parametrize("a,b,khop", [
    (0.1234, 0.1235, True),            # đã làm tròn 4 lẻ ⇒ nới 1 đơn vị chữ số cuối
    (0.1234, 0.1236, False),
    (0.123, 0.124, True), (0.123, 0.125, False),
    (1.96, 1.97, False), (0.5, 0.6, False),   # ≤ 2 chữ số lẻ: khác thật, không nới
    (1.1, 1.19, False),                       # repr bỏ số 0 cuối ⇒ lấy số chữ số lẻ NHIỀU hơn (2) — không nới
    (1.23, 1.231, True),                      # lưu 1,230 (repr 1.23) ↔ 1,231: d theo bên NHIỀU chữ số (3) ⇒ nới
    (0.123456789123, 0.123456789124, True),   # đủ độ chính xác ⇒ tương đối 1e-6
    (0.1234567891, 0.1234577891, False),      # lệch tương đối ~8e-6
    (2.5e-08, 2.5000001e-08, True), (2.5e-08, 2.6e-08, False),  # dạng mũ ⇒ chỉ tương đối
    (0.0, 0.0, True), (0.0, 1e-13, True), (0.0, 1e-11, False),
])
def test_dung_sai_lam_tron(a, b, khop):
    dc = TC.doi_chieu({"x": a}, {"x": b})
    assert dc["so_doi_chieu"] == 1 and (dc["so_lech"] == 0) is khop, dc


def test_so_nguyen_phai_bang_han_va_logic_phai_trung():
    dc = TC.doi_chieu({"n": 120, "hoi_tu": True}, {"n": 121, "hoi_tu": False})
    assert dc["so_doi_chieu"] == 2 and dc["so_lech"] == 2
    assert {z["ly_do"] for z in dc["lech"]} == {"số nguyên khác", "giá trị logic khác"}


def test_khoa_khong_phai_uoc_luong_bi_bo_qua_ca_nhanh():
    goc = {"luc": 1, "chay_luc": 5, "kiem_cheo": {"z": 1.0}, "kiem_cheo_lech": [1], "bieu_do": {"dem": 3},
           "nhat_ky": 2, "uoc": 1.5, "kiem_cheo_spss": {"b": 1.0}}  # tiền tố kiem_cheo* (tư vấn) cũng bỏ qua
    moi = {"luc": 2, "chay_luc": 9, "kiem_cheo": {"z": 9.0}, "kiem_cheo_lech": [7, 8], "bieu_do": {"dem": 4},
           "nhat_ky": 3, "uoc": 1.5, "kiem_cheo_spss": {"b": 2.0}}
    assert TC.doi_chieu(goc, moi) == {"so_doi_chieu": 1, "so_lech": 0, "lech": [], "lech_lon_nhat": 0.0}


def test_chuoi_khong_so_tru_khi_bang_chung_thu_tuc():
    assert TC.doi_chieu({"tep": "/a/x.json"}, {"tep": "/b/x.json"})["so_lech"] == 0
    dc = TC.doi_chieu({"nhan": "đủ"}, {"nhan": "thiếu"}, so_chuoi=True)
    assert dc["so_doi_chieu"] == 1 and dc["so_lech"] == 1


def test_cau_truc_lech_thieu_thua_do_dai_kieu():
    dc = TC.doi_chieu({"a": {"or": 1.2}, "b": [1, 2], "c": 3.0, "s": "x"},
                      {"b": [1, 2, 3], "c": None, "d": {"hr": 0.9}})
    ly_do = sorted(z["ly_do"] for z in dc["lech"])
    assert ly_do == sorted(["thiếu ở bản tái chạy", "độ dài danh sách khác", "kiểu khác (số ↔ không phải số)",
                            "thừa ở bản tái chạy"]), dc
    assert {z["duong_dan"] for z in dc["lech"]} == {"a", "b", "c", "d"}
    # nhánh chỉ có chuỗi vắng một bên ⇒ không phải ước lượng, không lệch
    assert TC.doi_chieu({"m": {"ten": "logistic"}}, {})["so_lech"] == 0


def test_nan_va_vo_cuc_cung_nhau_la_khop():
    dc = TC.doi_chieu({"a": math.nan, "b": math.inf}, {"a": math.nan, "b": math.inf})
    assert dc["so_doi_chieu"] == 2 and dc["so_lech"] == 0
    assert TC.doi_chieu({"b": math.inf}, {"b": 1e308})["so_lech"] == 1


# ═════════════════════════════════════════════════════════════════ hai lượt THẬT của bộ máy

def test_bo_may_ghi_dau_ma_nguon_vao_chi_muc(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    cm = json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))
    assert cm["dau_ma_nguon"] == CS.dau_ma_nguon() and len(cm["dau_ma_nguon"]) == 64


def test_dau_ma_nguon_chi_doi_khi_ma_doi(tmp_path):
    g = tmp_path / "t"
    (g / "con").mkdir(parents=True)
    (g / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    (g / "con" / "b.R").write_text("y <- 2\n", encoding="utf-8", newline="\n")
    (g / "ghi_chu.md").write_text("không phải mã\n", encoding="utf-8", newline="\n")
    d0 = CS.dau_ma_nguon(g)
    (g / "ghi_chu.md").write_text("đổi\n", encoding="utf-8", newline="\n")
    (g / "__pycache__").mkdir()
    (g / "__pycache__" / "a.py").write_text("rác", encoding="utf-8", newline="\n")
    assert CS.dau_ma_nguon(g) == d0
    (g / "con" / "b.R").write_text("y <- 3\n", encoding="utf-8", newline="\n")
    d1 = CS.dau_ma_nguon(g)
    assert d1 != d0
    (g / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")  # mã Python cũng là mã nguồn bộ máy
    assert CS.dau_ma_nguon(g) not in (d0, d1)


def test_hai_luot_that_cung_dac_ta_cung_du_lieu_thi_khop_tung_so(tmp_path, monkeypatch):
    d1 = _chay(tmp_path / "a", monkeypatch)
    d2 = _chay(tmp_path / "b", monkeypatch)
    c1, c2 = (json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8")) for d in (d1, d2))
    dc = TC.doi_chieu_luot(d1, d2, c1, c2)
    assert dc["ket"] == "KHOP", dc
    assert {m["id"] for m in dc["phan_tich"]} == {"chinh", "dn_tu", "ty_le"}
    assert all(m["trang_thai"] == "KHOP" and m["so_doi_chieu"] > 10 and m["tom_tat"]["sha256"] for m in dc["phan_tich"])


def test_so_trong_tom_tat_bi_sua_thi_lech_dung_duong_dan(tmp_path, monkeypatch):
    d1 = _chay(tmp_path / "a", monkeypatch)
    d2 = _chay(tmp_path / "b", monkeypatch)
    _sua_json(d2 / "G6_dn_tu_analysis_summary.json", lambda t: t.update(n_total=t["n_total"] + 1))
    c1, c2 = (json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8")) for d in (d1, d2))
    dc = TC.doi_chieu_luot(d1, d2, c1, c2)
    m = {x["id"]: x for x in dc["phan_tich"]}
    assert dc["ket"] == "LECH" and m["dn_tu"]["trang_thai"] == "LECH" and m["chinh"]["trang_thai"] == "KHOP"
    assert any(z["duong_dan"] == "n_total" for z in m["dn_tu"]["lech"])


def test_ban_sao_chay_loi_thi_khong_do_duoc(tmp_path, monkeypatch):
    d1 = _chay(tmp_path / "a", monkeypatch)
    c1 = json.loads((d1 / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))
    c2 = json.loads(json.dumps(c1))
    c2["phan_tich"][1].update(trang_thai="LOI", ly_do="thiếu thư viện")
    dc = TC.doi_chieu_luot(d1, d1, c1, c2)
    m = {x["id"]: x for x in dc["phan_tich"]}
    assert dc["ket"] == "KHONG_DO_DUOC" and m["dn_tu"]["trang_thai"] == "KHONG_DO_DUOC"
    assert "LOI" in m["dn_tu"]["ly_do"] and "thiếu thư viện" in m["dn_tu"]["ly_do"]


# ═════════════════════════════════════════════════════════════════ chay(): bản sao tạm + biên nhận

def test_tai_chay_tren_ban_sao_tam_khop_ghi_bien_nhan_va_khong_dung_thu_muc_that(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    truoc = _anh_chup(d)
    da_thay: list[Path] = []
    bn = TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=_bo_chay_trong_tien_trinh(monkeypatch, da_thay))
    assert bn["ket"] == "KHOP", json.dumps(bn, ensure_ascii=False)[:1500]
    # bản sao tách hẳn khỏi thư mục thật và đã bị xoá
    assert len(da_thay) == 1 and not da_thay[0].exists()
    assert not da_thay[0].resolve().is_relative_to(tmp_path.resolve())
    # thư mục đề tài thật: chỉ THÊM đúng một tệp biên nhận
    sau = _anh_chup(d)
    assert {k: v for k, v in sau.items() if k != TC.TEP_BIEN_NHAN} == truoc
    assert TC.TEP_BIEN_NHAN in sau
    assert bn["chi_muc"]["sha256"] == _sha(d / CS.TEP_KQ_JSON)
    assert bn["dau_ma_nguon"]["luot_goc"] == bn["dau_ma_nguon"]["tai_chay"] == CS.dau_ma_nguon()
    dat, chan, chi_tiet = TC.cham_bien_nhan(d)
    assert dat is True and chan is False and "3 phân tích" in chi_tiet, chi_tiet
    ket, tt = _thu(G6Q._cham_tai_chay, d, trang_thai=READY)
    assert tt == READY and ket == [{"id": "G6-AUTO-17", "pass": True, "detail": chi_tiet, "blocking": False}]


def test_tom_tat_sua_tay_sau_luot_chay_thi_tai_chay_lech_va_cong_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / "G6_analysis_summary.json", lambda t: t.update(n_total=t["n_total"] - 3))  # «làm đẹp» số
    bn = TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=_bo_chay_trong_tien_trinh(monkeypatch, []))
    assert bn["ket"] == "LECH"
    dat, chan, chi_tiet = TC.cham_bien_nhan(d)
    assert dat is False and chan is True and "CÙNG mã nguồn" in chi_tiet and "chinh" in chi_tiet, chi_tiet
    ket, tt = _thu(G6Q._cham_tai_chay, d, trang_thai=READY)
    assert tt == G6Q._DRAFT and ket[0]["pass"] is False and ket[0]["blocking"] is True


def test_ban_sao_khong_ghi_chi_muc_moi_thi_khong_do_duoc(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    bn = TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=lambda repo, study: (3, "✗ Từ chối: …"))
    assert bn["ket"] == "KHONG_DO_DUOC" and bn["ban_sao"]["ma_thoat"] == 3
    dat, chan, _ = TC.cham_bien_nhan(d)
    assert dat is None and chan is False


def test_tep_ket_qua_doi_trong_luc_tai_chay_thi_khong_ghi_bien_nhan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    trong = _bo_chay_trong_tien_trinh(monkeypatch, [])

    def chay_va_sua(repo, study):
        ra = trong(repo, study)
        _sua_json(d / "G6_ty_le_analysis_summary.json", lambda t: t.update(them=1))  # lượt khác ghi vào thư mục thật
        return ra

    with pytest.raises(TC.KhongDoDuoc, match="TRONG LÚC"):
        TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=chay_va_sua)
    assert not (d / TC.TEP_BIEN_NHAN).exists()


def test_chua_co_chi_muc_thi_tu_choi_tai_chay(tmp_path):
    d = _de_tai(tmp_path)
    with pytest.raises(TC.KhongDoDuoc, match="chưa có chỉ mục"):
        TC.chay("SAP", exports_goc=tmp_path / "exports")
    assert TC.cham_bien_nhan(d)[0] is None and "chưa có chỉ mục" in TC.cham_bien_nhan(d)[2]
    with pytest.raises(TC.TuChoi):
        TC.chay("../thoat", exports_goc=tmp_path / "exports")


def test_dung_ban_sao_tach_khoi_repo_that(tmp_path):
    repo = TC.dung_ban_sao(TOOLS.parent, tmp_path / "tam")
    assert (repo / "tools" / "tai_chay_g6.py").is_file() and (repo / "exports").is_dir()
    assert not list((repo / "exports").iterdir())
    assert not list(repo.rglob("__pycache__"))
    assert (repo / "tools" / "chay_sap_g6.py").resolve().parents[1] == repo.resolve()


# ═════════════════════════════════════════════════════════════════ phán biên nhận (cổng dùng)

@pytest.fixture
def da_tai_chay(tmp_path, monkeypatch) -> Path:
    d = _chay(tmp_path, monkeypatch)
    TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=_bo_chay_trong_tien_trinh(monkeypatch, []))
    ket = TC.cham_bien_nhan(d)
    assert ket[0] is True, (ket, (d / TC.TEP_BIEN_NHAN).read_text(encoding="utf-8")[:3000])
    return d


def test_chua_tai_chay_thi_chua_do_duoc_ban_nhap(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    dat, chan, chi_tiet = TC.cham_bien_nhan(d)
    assert dat is None and chan is False and "chưa tái chạy tất định" in chi_tiet
    ket, tt = _thu(G6Q._cham_tai_chay, d, trang_thai=READY)
    assert tt == G6Q._DRAFT and ket[0]["pass"] is None


def test_chi_muc_doi_sau_khi_tai_chay_thi_bien_nhan_cu(da_tai_chay):
    _sua_json(da_tai_chay / CS.TEP_KQ_JSON, lambda c: c.update(luc="2026-12-06T00:00:00+07:00"))
    dat, _, chi_tiet = TC.cham_bien_nhan(da_tai_chay)
    assert dat is None and "lượt chạy KHÁC" in chi_tiet


def test_tom_tat_doi_sau_khi_tai_chay_thi_bien_nhan_cu(da_tai_chay):
    _sua_json(da_tai_chay / "G6_dn_tu_analysis_summary.json", lambda t: t.update(n_total=1))
    dat, _, chi_tiet = TC.cham_bien_nhan(da_tai_chay)
    assert dat is None and "CŨ" in chi_tiet and "dn_tu" in chi_tiet


def test_bien_nhan_thieu_phan_tich_hoac_thieu_bam_tom_tat_thi_cu(da_tai_chay):
    p = da_tai_chay / TC.TEP_BIEN_NHAN
    _sua_json(p, lambda b: b.update(phan_tich=[m for m in b["phan_tich"] if m["id"] != "ty_le"]))
    assert TC.cham_bien_nhan(da_tai_chay)[0] is None and "ty_le" in TC.cham_bien_nhan(da_tai_chay)[2]
    _sua_json(p, lambda b: [m.update(tom_tat=None) for m in b["phan_tich"]])
    assert TC.cham_bien_nhan(da_tai_chay)[0] is None
    assert "không gắn băm tóm tắt" in TC.cham_bien_nhan(da_tai_chay)[2]


def _lech_gia(b: dict, luot_goc, tai_chay) -> None:
    b["phan_tich"][0].update(trang_thai="LECH", so_lech=1,
                             lech=[{"duong_dan": "n_total", "goc": 300, "tai_chay": 297, "ly_do": "số nguyên khác"}])
    b["dau_ma_nguon"] = {"luot_goc": luot_goc, "tai_chay": tai_chay}


@pytest.mark.parametrize("luot_goc,tai_chay,chan", [
    ("a" * 64, "a" * 64, True),     # cùng mã nguồn ⇒ không tái lập được ⇒ CHẶN
    ("a" * 64, "b" * 64, False),    # mã đổi sau lượt chạy ⇒ chạy lại SAP (bản nháp)
    (None, "b" * 64, False),        # lượt cũ chưa ghi dấu ⇒ không quy được cho tóm tắt sửa tay
    (None, None, False),            # cả hai lượt không có dấu ⇒ «trùng» None không phải cùng mã nguồn
])
def test_lech_chan_khi_cung_ma_nguon_ban_nhap_khi_ma_doi(da_tai_chay, luot_goc, tai_chay, chan):
    _sua_json(da_tai_chay / TC.TEP_BIEN_NHAN, lambda b: _lech_gia(b, luot_goc, tai_chay))
    dat, c, chi_tiet = TC.cham_bien_nhan(da_tai_chay)
    assert dat is False and c is chan and "n_total: 300 → 297" in chi_tiet
    if not chan:
        assert "mã nguồn bộ máy đã đổi" in chi_tiet


def test_khoi_chi_muc_lech_cung_la_lech(da_tai_chay):
    _sua_json(da_tai_chay / TC.TEP_BIEN_NHAN, lambda b: b["khoi_chi_muc"]["gia_dinh"].update(so_lech=2))
    dat, chan, chi_tiet = TC.cham_bien_nhan(da_tai_chay)
    assert dat is False and chan is True and "khối chỉ mục «gia_dinh»" in chi_tiet


@pytest.mark.parametrize("sua", [
    lambda m: m.update(trang_thai="KHONG_DO_DUOC", ly_do="bản sao: LOI"),
    lambda m: m.update(so_doi_chieu=0),          # «khớp» mà không đối chiếu số nào ⇒ không phải bằng chứng
    lambda m: m.update(trang_thai="?"),
])
def test_khong_do_duoc_hoac_khop_rong_thi_khong_bao_gio_xanh(da_tai_chay, sua):
    _sua_json(da_tai_chay / TC.TEP_BIEN_NHAN, lambda b: sua(b["phan_tich"][0]))
    dat, chan, _ = TC.cham_bien_nhan(da_tai_chay)
    assert dat is None and chan is False


def test_bien_nhan_hong_thi_chua_do_duoc(da_tai_chay):
    (da_tai_chay / TC.TEP_BIEN_NHAN).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert TC.cham_bien_nhan(da_tai_chay)[0] is None
    (da_tai_chay / TC.TEP_BIEN_NHAN).write_text("[]", encoding="utf-8", newline="\n")
    assert TC.cham_bien_nhan(da_tai_chay)[0] is None


def test_lenh_kiem_dung_cung_ham_cong(da_tai_chay, monkeypatch, capsys):
    monkeypatch.setattr(TC, "BASE", da_tai_chay.parents[1])
    assert TC.main(["kiem", "--study", "SAP", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["dat"] is True
    _sua_json(da_tai_chay / TC.TEP_BIEN_NHAN, lambda b: _lech_gia(b, "a" * 64, "a" * 64))
    assert TC.main(["kiem", "--study", "SAP"]) == 1
    assert "(CHẶN)" in capsys.readouterr().out


# ═════════════════════════════════════════════════════════════════ nối vào cổng (dòng thi hành)

def test_cong_g6_goi_cham_tai_chay_o_dong_thi_hanh():
    import ast

    cay = ast.parse((TOOLS / "g6_quality_gate.py").read_text(encoding="utf-8"))
    ham = next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "evaluate_study")
    goi = [n for n in ast.walk(ham) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_cham_tai_chay"]
    assert len(goi) == 1, "evaluate_study phải gọi _cham_tai_chay đúng một lần"



def test_cong_g6_phien_ban_va_mo_ta_g6_auto_17():
    """Cổng mang luật G6-AUTO-17 từ 1.9.0; docstring cổng mô tả mục tái chạy tất định."""
    assert tuple(int(x) for x in G6Q.VERSION.split(".")) >= (1, 9, 0), G6Q.VERSION
    assert "G6-AUTO-17" in (G6Q.__doc__ or "")

def test_nguyen_tac_ntc_g6_4_anh_xa_g6_auto_17_co_loi_duyet():
    sys.path.insert(0, str(TOOLS))
    import nguyen_tac_cong as N  # noqa: PLC0415

    d = N.doc()
    nt = N.tra("NTC-G6-4", d)
    assert "G6-AUTO-17" in nt["tieu_chi"] and nt["ten"] == "Kết quả tái lập được"
    dy = [x for x in d["duyet_anh_xa"] if "G6-AUTO-17" in x["pham_vi"]]
    assert len(dy) == 1 and dy[0]["loi_bac_si"].startswith("Nâng cấp hệ thống với các đè xuất")
    assert N.bam_noi_dung(d) == N.BAM_DA_DUYET


# ═════════════════════════════════════════════════════════════════ giả lập trọn vòng + bộ phán CI

def test_gia_lap_tai_chay_sau_luot_chay_sap_cuoi():
    """Giả lập đi đúng đường đề tài thật: tái chạy SAU lượt chay_sap_g6 cuối (kể cả lượt chạy lại sau sơ đồ luồng),
    và ghi khối `tai_chay` để bộ phán CI đọc."""
    import ast

    cay = ast.parse((TOOLS / "gia_lap_tron_vong.py").read_text(encoding="utf-8"))
    ham = next(n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == "g6")
    goi = [(n.lineno, n.args[1].value) for n in ast.walk(ham)
           if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "chay" and len(n.args) >= 2
           and isinstance(n.args[1], ast.Constant)]
    tc = [d for d, t in goi if t == "tai_chay_g6.py"]
    sap = [d for d, t in goi if t == "chay_sap_g6.py"]
    assert len(tc) == 1 and sap and tc[0] > max(sap), goi
    khoa = {k.value for n in ast.walk(ham) if isinstance(n, ast.Dict) for k in n.keys if isinstance(k, ast.Constant)}
    assert "tai_chay" in khoa


def _phan_xu_ci(tmp_path, tai_chay):
    import kiem_gia_lap_16 as KG  # noqa: PLC0415

    g6 = {"phan_tich": [], "bieu_do": {"co_tep": True, "dem": {}, "thieu_bat_buoc": []}}
    if tai_chay is not None:
        g6["tai_chay"] = tai_chay
    j = {"cong": {"G10": {"trang_thai": "PASS_G10_RELEASE_PACKAGE_LOCKED"}}, "so_o_loi_may": 0,
         "du_lieu": {"de_cuong_nop": {"ma": 0}, "g6": g6}}
    p = tmp_path / "bc.json"
    p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8", newline="\n")
    return [x for x in KG.kiem_mot(p) if x.startswith(("tái chạy tất định", "↳"))]


def test_phan_xu_ci_do_khi_tai_chay_khong_khop(tmp_path):
    assert _phan_xu_ci(tmp_path, {"ket": "KHOP", "co_tep": True, "khong_khop": [], "khoi_lech": []}) == []
    loi = _phan_xu_ci(tmp_path, {"ket": "LECH", "co_tep": True, "khoi_lech": ["da_so_sanh"], "khong_khop": [
        {"id": "MT1_chinh", "trang_thai": "LECH", "so_lech": 1,
         "lech": [{"duong_dan": "multivariate.or", "goc": 1.5, "tai_chay": 1.6}]}]})
    assert loi[0] == "tái chạy tất định = LECH"
    assert "↳ MT1_chinh: LECH multivariate.or: 1.5 → 1.6" in loi
    assert "↳ khối chỉ mục lệch: da_so_sanh" in loi
    loi = _phan_xu_ci(tmp_path, {"ket": None, "co_tep": False, "khong_khop": [], "khoi_lech": []})
    assert loi == ["tái chạy tất định = không có biên nhận"]
    loi = _phan_xu_ci(tmp_path, {"ket": "KHONG_DO_DUOC", "co_tep": True, "khoi_lech": [], "khong_khop": [
        {"id": "DN_tho", "trang_thai": "KHONG_DO_DUOC", "ly_do": "bản sao: LOI"}]})
    assert loi == ["tái chạy tất định = KHONG_DO_DUOC", "↳ DN_tho: KHONG_DO_DUOC bản sao: LOI"]


# ═════════════════════════════════════════════════════════════════ ca biên (bổ sung sau kiểm đột biến khối 5)

def _cm(pid: str, trang_thai: str, gate: str = "", uoc_luong=None) -> dict:
    return {"phan_tich": [{"id": pid, "vai": "chinh", "gate": gate, "trang_thai": trang_thai,
                           "uoc_luong": uoc_luong}]}


def test_bang_chung_thu_tuc_da_kiem_so_ca_chuoi(tmp_path):
    """Phân tích định tính (DA_KIEM) không có ước lượng số — bằng chứng thủ tục là thứ đối chiếu: trùng ⇒ KHỚP với số
    đối chiếu > 0; khác chữ ⇒ LỆCH (không bao giờ «không có số nên coi như khớp»)."""
    bc = {"trang_thai": "DA_KIEM", "nhan": "đủ bằng chứng thủ tục", "thieu": []}
    dc = TC.doi_chieu_luot(tmp_path, tmp_path, _cm("DT_chu_de", "DA_KIEM", uoc_luong=bc),
                           _cm("DT_chu_de", "DA_KIEM", uoc_luong=dict(bc)))
    assert dc["ket"] == "KHOP" and dc["phan_tich"][0]["so_doi_chieu"] > 0, dc
    dc = TC.doi_chieu_luot(tmp_path, tmp_path, _cm("DT_chu_de", "DA_KIEM", uoc_luong=bc),
                           _cm("DT_chu_de", "DA_KIEM", uoc_luong=dict(bc, thieu=["bao_hoa"])))
    assert dc["ket"] == "LECH", dc


def test_phan_tich_khong_co_so_nao_thi_khong_do_duoc(tmp_path):
    """Tóm tắt chỉ có chữ (không ước lượng số) ⇒ phân tích KHONG_DO_DUOC, tổng KHONG_DO_DUOC — khớp rỗng không phải
    khớp."""
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        d.mkdir()
        (d / "G6_X_analysis_summary.json").write_text(json.dumps({"ghi": "mô tả"}), encoding="utf-8", newline="\n")
    dc = TC.doi_chieu_luot(a, b, _cm("X", "DA_CHAY", gate="G6_X"), _cm("X", "DA_CHAY", gate="G6_X"))
    assert dc["phan_tich"][0]["trang_thai"] == "KHONG_DO_DUOC" and dc["ket"] == "KHONG_DO_DUOC", dc
    assert "không có số" in dc["phan_tich"][0]["ly_do"]


def test_ban_sao_khong_mang_bien_nhan_cu(tmp_path, monkeypatch):
    """Tái chạy lần hai: bản sao KHÔNG chép biên nhận của lần trước — lượt tái chạy không được thấy kết quả đối chiếu
    cũ."""
    d = _chay(tmp_path, monkeypatch)
    TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=_bo_chay_trong_tien_trinh(monkeypatch, []))
    assert (d / TC.TEP_BIEN_NHAN).is_file()
    trong = _bo_chay_trong_tien_trinh(monkeypatch, [])
    thay_bien_nhan: list[bool] = []

    def cb(repo: Path, study: str):
        thay_bien_nhan.append((repo / "exports" / study / TC.TEP_BIEN_NHAN).exists())
        return trong(repo, study)

    assert TC.chay("SAP", exports_goc=tmp_path / "exports", chay_ban_sao=cb)["ket"] == "KHOP"
    assert thay_bien_nhan == [False]
