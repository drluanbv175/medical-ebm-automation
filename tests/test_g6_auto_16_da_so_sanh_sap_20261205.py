"""G6-AUTO-16 — đa so sánh khớp SAP §8 (khối 2 phương án (b) của gói quyết định cổng G6 — M6 + Đ4).

Bác sĩ duyệt nguyên văn 05/12/2026: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì
phương án đó được đưa ra dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)» — gồm ánh xạ
G6-AUTO-16 vào NTC-G6-3 «Tham số phân tích khớp SAP».

Khoảng hở được vá (đo 05/12/2026, audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md): SAP §8 cam kết hiệu chỉnh
đa so sánh (Bonferroni/Holm/FDR) nhưng không mã nào đọc §8, bộ máy G6 không tính p hiệu chỉnh, cổng không đối chiếu ⇒
kết quả có thể báo p thô cho họ đã cam kết hiệu chỉnh, và kết cục phụ/nhóm nhỏ có p mà không ghi «thăm dò».
Hợp đồng khoá ở đây:
  (a) bộ đọc DUY NHẤT của §8 (`hop_dong_sap.da_so_sanh_sap`) — khuôn chưa điền / mơ hồ ⇒ None, không đoán;
  (b) `hieu_chinh_p` trùng statsmodels (bonferroni · holm · fdr_bh);
  (c) đặc tả: họ hiệu chỉnh khớp SAP (chính trong họ, ≥ 2, đúng số so sánh; không hiệu chỉnh ngoài SAP);
  (d) lượt chạy ghi khối `da_so_sanh`; cổng TÍNH LẠI và so — sửa p, bỏ nhãn thăm dò, thiếu khối ⇒ CHẶN;
  (e) §8 chưa đọc được mà có kiểm định ⇒ ◌ «chưa đo được» + bản nháp, KHÔNG BAO GIỜ đạt.
Dữ liệu giả, không PII. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
np = pytest.importorskip("numpy")
pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai, _vao_tien_trinh, so_cai_g4  # noqa: E402

READY = "READY_FOR_STATISTICIAN_REVIEW"
LOI_BAC_SI = ("Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì phương án đó được đưa ra "
              "dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)")


def _than8(dieu_chinh: str, kc: str = "chỉ 1") -> str:
    """Thân §8 đúng khuôn G4 (run_g4_auto.py): ô «Điều chỉnh» + ô «Kết cục được coi là kết cục chính»."""
    return f"- **Điều chỉnh:** {dieu_chinh}  \n- **Kết cục được coi là kết cục chính:** {kc}  \n"


# ───────────────────────── (a) bộ đọc §8 ─────────────────────────


@pytest.mark.parametrize(
    "o, pp, n",
    [
        ("Holm cho 3 kết cục chính", "holm", 3),
        ("Holm–Bonferroni cho 2 so sánh", "holm", 2),
        ("Holm-Bonferroni", "holm", None),
        ("FDR Benjamini–Hochberg cho 5 kiểm định", "bh", 5),
        ("Benjamini-Hochberg (false discovery rate)", "bh", None),
        ("Bonferroni cho 4 kiểm định", "bonferroni", 4),
        ("Không hiệu chỉnh (1 kết cục chính)", "khong", None),
        ("Không áp dụng hiệu chỉnh vì chỉ một kết cục chính", "khong", None),
        ("KHÔNG áp Bonferroni vì chỉ 1 kết cục chính", "khong", None),
        ("Holm cho 3 kết cục chính; kết cục phụ không hiệu chỉnh (thăm dò)", "holm", 3),
    ],
)
def test_doc_o_dieu_chinh(o, pp, n):
    r = HD.da_so_sanh_sap(_than8(o))
    assert r["phuong_phap"] == pp and r["so_so_sanh"] == n and r["nguon"] == "o_dieu_chinh", r
    assert r["so_ket_cuc_chinh"] == 1 and r["mo_ho"] == []


@pytest.mark.parametrize(
    "than, mau",
    [
        (_than8("[CẦN — Bonferroni / FDR nếu > 3 kết cục chính]"), "chưa điền"),  # khuôn G4 nguyên trạng
        (_than8("Bonferroni hoặc Holm tuỳ số kết cục"), "nhiều phương pháp"),
        # chiến lược nhiều tầng: phương pháp chỉ cho họ phụ ⇒ chưa đo được (không đọc thành «Holm cho họ chính»)
        (_than8("Không hiệu chỉnh cho kết cục chính; Holm cho các kết cục phụ"), "nhiều tầng"),
        (_than8("Holm cho 3 kết cục phụ (thăm dò)"), "nhiều tầng"),
        (_than8("theo thống kê viên"), "không nêu phương pháp"),
        ("", "trống"),
    ],
)
def test_doc_o_chua_dien_hoac_mo_ho_la_none(than, mau):
    r = HD.da_so_sanh_sap(than)
    assert r["phuong_phap"] is None and any(mau in x for x in r["mo_ho"]), r


def test_co_o_thi_chi_doc_o_khong_doan_tu_phan_khac():
    """Ô «Điều chỉnh» có mặt mà trống ⇒ None, dù chỗ khác của §8 nhắc Holm (không đoán lời khai từ văn cảnh)."""
    than = _than8("[CẦN — Bonferroni / FDR nếu > 3 kết cục chính]") + "- Ghi chú: Holm thường dùng cho kết cục phụ\n"
    assert HD.da_so_sanh_sap(than)["phuong_phap"] is None
    tu_do = "Hiệu chỉnh Holm cho 2 kết cục chính.\n"  # SAP không theo khuôn ô ⇒ đọc cả thân §8
    r = HD.da_so_sanh_sap(tu_do)
    assert r["phuong_phap"] == "holm" and r["nguon"] == "than_muc_8" and r["so_so_sanh"] == 2


def test_hop_dong_v4_mang_da_so_sanh_v3_van_hop_le():
    sap = "# SAP\n\n### §8 ĐA SO SÁNH\n\n" + _than8("Holm cho 2 kết cục chính", "2")
    nd = HD.rut_noi_dung(sap)
    assert nd["da_so_sanh"]["phuong_phap"] == "holm" and nd["da_so_sanh"]["so_ket_cuc_chinh"] == 2
    # khối 3 (05/12/2026) nâng hiện hành lên v5 (`gia_dinh`); v4 — phiên bản đưa `da_so_sanh` vào — vẫn hợp lệ
    assert HD.SCHEMA_V4 == "ebm.g4_sap_contract/4" and {HD.SCHEMA_V4, HD.SCHEMA_V3} <= set(HD.SCHEMA_HO_TRO)
    assert "da_so_sanh" in HD.KHOA_V4 and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V4] == HD.KHOA_V4
    assert "da_so_sanh" not in HD.KHOA_V3 and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V3] == HD.KHOA_V3


# ───────────────────────── (b) p hiệu chỉnh ─────────────────────────


@pytest.mark.parametrize("pp, sm", [("bonferroni", "bonferroni"), ("holm", "holm"), ("bh", "fdr_bh")])
@pytest.mark.parametrize("m", [1, 2, 3, 5, 9])
def test_hieu_chinh_p_trung_statsmodels(pp, sm, m):
    rng = np.random.default_rng(1000 + m)
    for _ in range(25):
        ps = list(rng.choice([0.001, 0.01, 0.02, 0.04, 0.05, 0.3, 0.9, 1.0], m)) if m > 3 else list(rng.random(m))
        ps = [float(x) for x in ps]
        mong = multipletests(ps, method=sm)[1]
        assert np.allclose(CS.hieu_chinh_p(pp, ps), mong, rtol=0, atol=1e-12), (pp, ps)


def test_hieu_chinh_p_tu_choi_phuong_phap_la():
    with pytest.raises(ValueError, match="không hỗ trợ"):
        CS.hieu_chinh_p("sidak", [0.01, 0.02])


def test_p_chinh_theo_thuoc_do_in():
    assert CS.p_chinh({"thu_tu": {"OR_adj": 1.3, "CI_95": [1.1, 1.6], "p": 0.004}}) == 0.004
    assert CS.p_chinh({"da_bien": {"beta": 0.2, "p": 0.03}}) == 0.03
    assert CS.p_chinh({"md_tho": {"uoc_luong": 2.1, "p": 0.2}}) == 0.2
    assert CS.p_chinh({"chuoi_thoi_gian": {"muc": {"uoc_luong": -1.0, "p": 0.04}}}) == 0.04
    # thước đo được chọn mà p không phải số hợp lệ ⇒ None (không lấy p của thước đo khác)
    assert CS.p_chinh({"thu_tu": {"OR_adj": 1.3, "p": True}, "md_tho": {"uoc_luong": 1, "p": 0.01}}) is None
    assert CS.p_chinh({"thu_tu": {"OR_adj": 1.3, "p": 1.5}}) is None
    assert CS.p_chinh({"ty_le": {"g1": 0.4}}) is None and CS.p_chinh({}) is None


# ───────────────────────── (c) họ hiệu chỉnh trong đặc tả ─────────────────────────


def _hd(pp, **them) -> dict:
    return {"noi_dung": {"da_so_sanh": {"phuong_phap": pp, "so_so_sanh": None, "mo_ho": [], **them}}}


def _pt(i, vai="phu", ho=None, **k):
    return {"id": i, "vai": vai, **({"ho_hieu_chinh": ho} if ho is not None else {}), **k}


def test_kiem_ho_khi_sap_khai_hieu_chinh():
    dung = [_pt("c", "chinh", True), _pt("p1", ho=True), _pt("p2")]
    assert CS.kiem_da_so_sanh_sap(dung, _hd("holm")) == ([], [])
    loi, _ = CS.kiem_da_so_sanh_sap([_pt("c", "chinh"), _pt("p1", ho=True), _pt("p2", ho=True)], _hd("holm"))
    assert any("phân tích chính phải nằm trong họ" in x for x in loi)
    loi, _ = CS.kiem_da_so_sanh_sap([_pt("c", "chinh", True)], _hd("bonferroni"))
    assert any("≥ 2" in x for x in loi)
    loi, _ = CS.kiem_da_so_sanh_sap(dung, _hd("bh", so_so_sanh=3))
    assert any("khai 3 so sánh" in x for x in loi)
    loi, _ = CS.kiem_da_so_sanh_sap([_pt("c", "chinh", True), _pt("p1", ho=False)], _hd("holm"))
    assert any("chỉ nhận true" in x for x in loi)
    loi, _ = CS.kiem_da_so_sanh_sap([_pt("c", "chinh", True), _pt("s", ho=True, chua_tu_dong="RCS")], _hd("holm"))
    assert any("chưa tự động" in x for x in loi)


def test_khong_hieu_chinh_ngoai_sap():
    ho = [_pt("c", "chinh", True), _pt("p1", ho=True)]
    loi, _ = CS.kiem_da_so_sanh_sap(ho, _hd("khong"))
    assert any("KHÔNG hiệu chỉnh" in x and "ngoài SAP" in x for x in loi)
    loi, canh = CS.kiem_da_so_sanh_sap(ho, _hd(None, mo_ho=["ô «Điều chỉnh» của §8 chưa điền"]))
    assert any("chưa đọc được" in x for x in loi) and any("chưa điền" in x for x in canh)
    assert CS.kiem_da_so_sanh_sap([_pt("c", "chinh")], _hd("khong")) == ([], [])
    assert CS.kiem_da_so_sanh_sap([_pt("c", "chinh")], None) == ([], []), "không có hợp đồng ⇒ G6-AUTO-09 lo"


# ───────────────────────── (d)(e) khối chỉ mục + chấm, đơn vị ─────────────────────────


def _kq(i, vai, p, trang_thai="DA_CHAY"):
    u = {"thu_tu": {"OR_adj": 1.2, "CI_95": [1.0, 1.5], "p": p}} if p is not None else {"ty_le": {"g1": 0.3}}
    return {"id": i, "vai": vai, "trang_thai": trang_thai, "uoc_luong": u}


DS = [_pt("c", "chinh", True), _pt("p1", ho=True), _pt("p2"), _pt("nc", "nhom_con"), _pt("dn", "do_nhay"),
      _pt("mt", "mo_ta")]  # fmt: skip
KET = [_kq("c", "chinh", 0.012), _kq("p1", "phu", 0.06), _kq("p2", "phu", 0.2), _kq("nc", "nhom_con", 0.04),
       _kq("dn", "do_nhay", 0.02), _kq("mt", "mo_ta", None)]  # fmt: skip


def test_khoi_holm_va_nhan_tham_do():
    k = CS.khoi_da_so_sanh({"phuong_phap": "holm"}, DS, KET, 0.05)
    assert k["trang_thai"] == "DA_HIEU_CHINH" and [x["id"] for x in k["ho"]] == ["c", "p1"]
    assert [x["p_hieu_chinh"] for x in k["ho"]] == pytest.approx(list(multipletests([0.012, 0.06], method="holm")[1]))
    assert [x["dat_alpha"] for x in k["ho"]] == [True, False]  # Holm: 0,012·2 = 0,024 < α; 0,06 ≥ α
    # phụ/nhóm nhỏ có p ngoài họ ⇒ thăm dò; độ nhạy và mô tả không phải thăm dò
    assert k["tham_do"] == ["nc", "p2"]


def test_khoi_khong_hieu_chinh_va_chua_doc_duoc():
    k = CS.khoi_da_so_sanh({"phuong_phap": "khong"}, DS, KET)
    assert k["trang_thai"] == "KHONG_HIEU_CHINH" and k["tham_do"] == ["nc", "p1", "p2"] and "ho" not in k
    assert CS.khoi_da_so_sanh({}, DS, KET)["trang_thai"] == "CHUA_DOC_DUOC_SAP"
    loi = CS.khoi_da_so_sanh({"phuong_phap": "bh"}, DS, [_kq("c", "chinh", 0.01), _kq("p1", "phu", None)])
    assert loi["trang_thai"] == "KHONG_TINH_DUOC" and "p1" in loi["ly_do"]


def test_cham_dung_sai_thieu():
    dss = {"phuong_phap": "holm"}
    cm = {"phan_tich": KET, "da_so_sanh": CS.khoi_da_so_sanh(dss, DS, KET, 0.05)}
    assert CS.cham_da_so_sanh(dss, DS, cm, 0.05)[0] is True
    sai = json.loads(json.dumps(cm))
    sai["da_so_sanh"]["ho"][0]["p_hieu_chinh"] = sai["da_so_sanh"]["ho"][0]["p_tho"]  # báo p thô thay p hiệu chỉnh
    dat, ct = CS.cham_da_so_sanh(dss, DS, sai, 0.05)
    assert dat is False and "p_hieu_chinh" in ct
    sai = json.loads(json.dumps(cm))
    sai["da_so_sanh"]["tham_do"] = ["nc"]  # bỏ nhãn thăm dò của một kết cục phụ
    assert CS.cham_da_so_sanh(dss, DS, sai, 0.05)[0] is False
    assert CS.cham_da_so_sanh(dss, DS, {"phan_tich": KET}, 0.05)[0] is False, "lượt cũ chưa có khối ⇒ chặn"
    sai = json.loads(json.dumps(cm))  # chỉ mục ghi THỪA một thành viên họ, p của thành viên chung giữ nguyên
    sai["da_so_sanh"]["ho"].append({"id": "p2", "p_tho": 0.2, "p_hieu_chinh": 0.2})
    dat, ct = CS.cham_da_so_sanh(dss, DS, sai, 0.05)
    assert dat is False and "họ hiệu chỉnh trong chỉ mục" in ct, ct
    them = [*DS[:2], _pt("p2", ho=True), *DS[3:]]  # đặc tả hiện hành có họ khác họ đã chạy
    assert CS.cham_da_so_sanh(dss, them, cm, 0.05)[0] is False


def test_cham_chua_do_duoc_va_khong_ap_dung():
    dat, ct = CS.cham_da_so_sanh({"mo_ho": ["§8 trống hoặc chưa điền"]}, DS, {"phan_tich": KET})
    assert dat is None and "chưa đo được" in ct and "chưa điền" in ct
    chi_mo_ta = [_kq("mt", "mo_ta", None)]
    assert CS.cham_da_so_sanh({}, [_pt("mt", "mo_ta")], {"phan_tich": chi_mo_ta})[0] is True


# ───────────────────────── đầu cuối: chạy thật (run_stats trong tiến trình) → chỉ mục → cổng ─────────────────────


def _de_tai_8(tmp_path, monkeypatch, o_dieu_chinh: str, ho: bool) -> Path:
    """Đề tài thử có SAP §8 đã điền; đặc tả: chính + độ nhạy (họ khi `ho`) + một phân tích phụ ngoài họ."""
    d = _de_tai(tmp_path)
    sap = d / "G4_A5_SAP_FINAL_SAP.md"
    sap.write_text("# SAP\n§4\n\n### §8 ĐA SO SÁNH\n\n" + _than8(o_dieu_chinh, "1"), encoding="utf-8", newline="\n")
    so_cai_g4(d)
    dt = _dac_ta(d)
    ds = [pt for pt in dt["phan_tich"] if not pt.get("chua_tu_dong")]
    phu = json.loads(json.dumps(ds[1]))
    phu.update(id="phu_mode2", vai="phu", sap_muc="§5", mo_ta="phụ")
    phu["tham_so"]["loc"] = "hop_le == 1 and mode == 2"
    if ho:
        ds[0]["ho_hieu_chinh"] = True
        ds[1]["ho_hieu_chinh"] = True
    _dac_ta(d, phan_tich=[*ds, phu])
    _vao_tien_trinh(monkeypatch, tmp_path, d)
    with contextlib.redirect_stdout(io.StringIO()):
        CS.main(["chay", "--study", "SAP", "--khong-ve"])
    return d


def _16(d: Path, hop_dong="doc") -> tuple[dict, str]:
    if hop_dong == "doc":
        hop_dong, loi = HD.doc(d, "SAP")
        assert loi == [], loi
    ket: list[dict] = []

    def add(ma, dat, chi_tiet, chan=False):
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    tt = G6Q._cham_da_so_sanh(d, add, READY, hop_dong)
    (m,) = [k for k in ket if k["id"] == "G6-AUTO-16"]
    return m, tt


def _cm(d: Path) -> dict:
    return json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))


def test_dau_cuoi_holm_ghi_chi_muc_va_cong_dat(tmp_path, monkeypatch):
    d = _de_tai_8(tmp_path, monkeypatch, "Holm cho 2 so sánh", ho=True)
    k = _cm(d)["da_so_sanh"]
    assert k["phuong_phap_sap"] == "holm" and k["trang_thai"] == "DA_HIEU_CHINH", k
    assert [x["id"] for x in k["ho"]] == ["chinh", "dn_tu"] and k["tham_do"] == ["phu_mode2"]
    assert [x["p_hieu_chinh"] for x in k["ho"]] == pytest.approx(
        list(multipletests([x["p_tho"] for x in k["ho"]], method="holm")[1]))
    md = (d / CS.TEP_KQ_MD).read_text(encoding="utf-8")
    assert "## Đa so sánh (SAP §8)" in md and "phu_mode2" in md and "*thăm dò*" in md
    m, tt = _16(d)
    assert m["pass"] is True and tt == READY, m


def test_dau_cuoi_sua_chi_muc_bi_chan(tmp_path, monkeypatch):
    d = _de_tai_8(tmp_path, monkeypatch, "Holm cho 2 so sánh", ho=True)
    p = d / CS.TEP_KQ_JSON
    cm = _cm(d)
    cm["da_so_sanh"]["ho"][1]["p_hieu_chinh"] = cm["da_so_sanh"]["ho"][1]["p_tho"]
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m, tt = _16(d)
    assert m["pass"] is False and m["blocking"] is True and tt == G6Q._DRAFT, m
    del cm["da_so_sanh"]
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m, _ = _16(d)
    assert m["pass"] is False and "chưa có khối" in m["detail"]


def test_dau_cuoi_khong_hieu_chinh_van_dan_nhan_tham_do(tmp_path, monkeypatch):
    d = _de_tai_8(tmp_path, monkeypatch, "Không hiệu chỉnh (1 kết cục chính)", ho=False)
    k = _cm(d)["da_so_sanh"]
    assert k["trang_thai"] == "KHONG_HIEU_CHINH" and k["tham_do"] == ["phu_mode2"]
    m, tt = _16(d)
    assert m["pass"] is True and tt == READY and "thăm dò" in m["detail"]


def test_dau_cuoi_sap_8_chua_dien_la_chua_do_duoc(tmp_path, monkeypatch):
    d = _de_tai_8(tmp_path, monkeypatch, "[CẦN — Bonferroni / FDR nếu > 3 kết cục chính]", ho=False)
    assert _cm(d)["da_so_sanh"]["trang_thai"] == "CHUA_DOC_DUOC_SAP"
    m, tt = _16(d)
    assert m["pass"] is None and m["blocking"] is False and tt == G6Q._DRAFT, m


def test_dau_cuoi_ho_ngoai_sap_chan_luot_chay(tmp_path, monkeypatch):
    """SAP khai không hiệu chỉnh mà đặc tả đánh dấu họ ⇒ kiem_dac_ta LỖI ⇒ lượt chạy không được ghi chỉ mục."""
    d = _de_tai(tmp_path)
    sap = d / "G4_A5_SAP_FINAL_SAP.md"
    sap.write_text("# SAP\n§4\n\n### §8 ĐA SO SÁNH\n\n" + _than8("Không hiệu chỉnh"), encoding="utf-8", newline="\n")
    so_cai_g4(d)
    dt = _dac_ta(d)
    ds = [pt for pt in dt["phan_tich"] if not pt.get("chua_tu_dong")]
    ds[0]["ho_hieu_chinh"] = ds[1]["ho_hieu_chinh"] = True
    dt = _dac_ta(d, phan_tich=ds)
    assert any("hiệu chỉnh ngoài SAP" in x for x in CS.kiem_dac_ta(d, dt)["loi"])


def test_cong_chua_co_chi_muc_hoac_hop_dong_hong_la_chua_do_duoc(tmp_path):
    d = _de_tai(tmp_path)
    m, tt = _16(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and "chưa có chỉ mục" in m["detail"]
    (d / CS.TEP_KQ_JSON).write_text("{}", encoding="utf-8", newline="\n")
    m, tt = _16(d, hop_dong=None)
    assert m["pass"] is None and tt == G6Q._DRAFT and "hợp đồng SAP" in m["detail"]


# ───────────────────────── nối dây: dòng THI HÀNH (không khớp chuỗi trong bình luận) ─────────────────────────


def _goi_trong(tep: Path, ham: str) -> set[str]:
    """Tên mọi lời gọi (a.b hoặc b) trong thân hàm `ham` của tệp — đọc bằng AST nên bình luận không làm xanh giả."""
    cay = ast.parse(tep.read_text(encoding="utf-8"))
    (fn,) = [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == ham]
    ra = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            ra.add(f"{f.value.id}.{f.attr}" if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                   else getattr(f, "id", getattr(f, "attr", "")))
    return ra


def test_noi_day_cong_va_luot_chay():
    assert "_cham_da_so_sanh" in _goi_trong(TOOLS / "g6_quality_gate.py", "evaluate_study")
    assert {"CS6.cham_da_so_sanh", "CS6.dss_hop_dong"} <= _goi_trong(TOOLS / "g6_quality_gate.py", "_cham_da_so_sanh")
    assert "khoi_da_so_sanh" in _goi_trong(TOOLS / "chay_sap_g6.py", "lenh_chay")
    assert "kiem_da_so_sanh_sap" in _goi_trong(TOOLS / "chay_sap_g6.py", "kiem_dac_ta")
    assert "da_so_sanh_sap" in _goi_trong(TOOLS / "hop_dong_sap.py", "rut_noi_dung")


def test_anh_xa_ntc_g6_3_co_loi_duyet_nguyen_van():
    nt = NTC.tra("NTC-G6-3")
    assert "G6-AUTO-16" in nt["tieu_chi"] and nt["ten"] == "Tham số phân tích khớp SAP"
    d = NTC.doc()
    ban = [x for x in d["duyet_anh_xa"] if "G6-AUTO-16" in x["pham_vi"]]
    assert len(ban) == 1 and ban[0]["loi_bac_si"] == LOI_BAC_SI and ban[0]["nguoi"] == "bac_si"
    assert NTC.bam_noi_dung(d) == NTC.BAM_DA_DUYET
