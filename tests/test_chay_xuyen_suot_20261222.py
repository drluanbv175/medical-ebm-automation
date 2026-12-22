"""Công cụ nối trọn chuỗi G0→G10 cho đề tài thật (22/12/2026): thứ tự khâu, chỗ dừng cho người, các điều máy không làm.

Mọi test dùng bối cảnh tiêm sẵn trong thư mục tạm: không chạy công cụ thật, không mạng, không khoá ký."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import chay_xuyen_suot as CXS  # noqa: E402

MA = "ZZCANARY-XUYEN-SUOT"
CONG = [f"G{i}" for i in range(11)]


def _hang(gate, muc="PASS", **them):
    return {"gate": gate, "muc": muc, "da_khoa": muc == "PASS", "co_tai_lieu": muc != "CHUA_CHAY", **them}


def _chuoi(den="G10", **ghi_de):
    """Khoá mọi cổng tới `den`; các cổng sau chưa chạy; `ghi_de` thay từng cổng."""
    n = CONG.index(den) if den else -1
    ra = [ghi_de.get(g) or _hang(g, "PASS" if i <= n else "CHUA_CHAY") for i, g in enumerate(CONG)]
    return {"cong": ra}


class Ctx(CXS.NguCanh):
    """Bối cảnh giả: mọi phép đo là thuộc tính đặt sẵn."""

    def __init__(self, tmp, **kw):
        (tmp / "exports" / MA).mkdir(parents=True, exist_ok=True)
        super().__init__(MA, exports=tmp / "exports", so=CXS.SoBienNhan(tmp / "so.json"), **kw)
        self.khoa, self.thieu_khoa, self.nguong = (None, "chưa khoá"), [], ({"ty_le": 0.01, "loi": ""}, None)
        self.pmid, self.bang = [], _chuoi()
        self.da_goi = []

    def ghi(self, ten, noi_dung="x"):
        p = self.out / ten
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung), encoding="utf-8", newline="\n")
        return p

    def chuoi(self):
        return self.bang

    def lenh_cong(self, gate):
        return [f"run_{gate.lower()}_auto.py", "--study", MA]

    def bi_chan(self, gate):
        return None

    def du_lieu_khoa(self):
        return self.khoa

    def con_thieu_truoc_khoa(self):
        return self.thieu_khoa

    def sai_nhap_lieu(self):
        return self.nguong

    def pmid_can_kiem(self):
        return self.pmid

    def vai_ky(self, gate):
        return {"G2": ["IRB"], "G4": ["STATISTICIAN", "PI"], "G5": ["DATA_MANAGER", "PI"],
                "G8": ["INDEPENDENT_PEER_REVIEWER"], "G9": ["PI"], "G10": ["PI"]}.get(gate, [])

    def lenh_ky(self, gate):
        return [f"ký {gate}"]

    def buoc(self):
        return CXS.ke_tiep(self, self.bang)


@pytest.fixture()
def ctx(tmp_path):
    return Ctx(tmp_path)


def _du_dau_g5(c):
    """Đề tài đã khoá G0–G4, đã có bộ công cụ G5."""
    c.bang = _chuoi("G4", G5=_hang("G5", "DRAFT"))
    c.ghi("G5_REDCap_dictionary_%s.csv" % MA)
    return c


# ── rào: việc của người không bao giờ được máy gọi
@pytest.mark.parametrize("lenh", [
    ["approve_gate.py", "--study", MA], ["lock_analysis_dataset.py"], ["trinh_ky_cong.py"], [],
    ["chay_sap_g6.py", "duyet", "--study", MA], ["phan_bien_doc_lap_api.py", "--goi-api"],
    ["run_g10_assemble.py", "--i-know-this-is-test"], ["x.py", "--confirm-deidentified"], ["x.py", "--no-validate"]])
def test_lenh_cua_nguoi_bi_tu_choi(lenh):
    with pytest.raises(PermissionError):
        CXS.kiem_lenh_duoc_phep(lenh)


def test_buoc_may_bi_cam_khong_duoc_thi_hanh(ctx, monkeypatch):
    monkeypatch.setattr(CXS, "ke_tiep", lambda *_: CXS.Buoc("x", "G2", CXS.MAY, "ký", ["approve_gate.py"]))
    ctx.chay = lambda lenh: ctx.da_goi.append(lenh) or (0, "")
    with pytest.raises(PermissionError):
        CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert ctx.da_goi == []


# ── G0–G4
def test_de_tai_moi_can_chu_de_roi_moi_dung(ctx):
    ctx.bang = _chuoi(None)
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G0.chu_de", CXS.NGUOI)
    ctx.topic = "chủ đề thử"
    b = ctx.buoc()
    assert b.loai == CXS.MAY and b.lenh == ["run_pipeline.py", "--study", MA, "--topic", "chủ đề thử"]


def test_giay_da_du_khong_dung_lai_va_dung_o_g2(ctx):
    ctx.bang = _chuoi("G1", G2=_hang("G2", "READY", vi_tri="CHO_KY", hoan_thien={"ket_luan": "DAT_CHUAN"}),
                      G3=_hang("G3"), G4=_hang("G4", "DRAFT"))
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G2.ky", CXS.NGUOI) and "Hội đồng Đạo đức" in b.viec
    assert any("G4 (DRAFT)" in x for x in b.chi_tiet)


def test_giay_thu_lai_mot_lan_moi_luot_goi(ctx):
    ctx.bang = _chuoi(None, G0=_hang("G0", "BLOCKED", hoan_thien={"ket_luan": "AGENT_CON_VIEC"}))
    ctx.topic = "x"
    ctx.chay = lambda lenh: ctx.da_goi.append(lenh[0]) or (1, "")
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert ctx.da_goi == ["run_pipeline.py"] and b.loai == CXS.AGENT and "dieu-phoi-g0" in b.viec


def test_du_lieu_bi_tu_choi_khi_g0_g4_chua_khoa(ctx):
    ctx.bang = _chuoi("G1", G2=_hang("G2", "READY"))
    ctx.du_lieu = ctx.ghi("a.csv")
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G5.chua_duoc_nhan", CXS.NGUOI) and "G2" in b.viec


# ── G5
def test_nguong_sai_nhap_hoi_truoc_khi_nhan_du_lieu(ctx):
    _du_dau_g5(ctx)
    ctx.nguong = ({"loi": "chưa khai"}, None)
    ctx.du_lieu = ctx.ghi("a.csv")
    assert ctx.buoc().ma == "G5.nguong"


def test_nhap_kep_so_truoc_khi_nhan(ctx):
    _du_dau_g5(ctx)
    ctx.du_lieu, ctx.du_lieu_2 = ctx.ghi("a.xlsx"), ctx.ghi("b.xlsx", "y")
    b = ctx.buoc()
    assert b.ma == "G5.so_sanh" and b.loai == CXS.MAY
    ctx.so.ghi(b, 0)
    assert ctx.buoc().ma == "G5.nhan"


def test_khong_so_lai_ban_da_sua_khi_da_co_so_do_dat(ctx):
    _du_dau_g5(ctx)
    ctx.nguong = ({"ty_le": 0.01, "loi": ""}, {"ty_le": 0.001, "so_sai": 4, "so_o": 4000})
    ctx.du_lieu, ctx.du_lieu_2 = ctx.ghi("a.xlsx"), ctx.ghi("b.xlsx")
    assert ctx.buoc().ma == "G5.da_do"


@pytest.mark.parametrize("do,cum", [(0.001, "trong ngưỡng"), (0.2, "VƯỢT ngưỡng")])
def test_lech_nhap_kep_noi_dung_viec(ctx, do, cum):
    ctx.nguong = ({"ty_le": 0.01, "loi": ""}, {"ty_le": do})
    b = CXS.sau_khi_chay(ctx, CXS.Buoc("G5.so_sanh", "G5", CXS.MAY, "so"), 1, "")
    assert b.loai == CXS.NGUOI and cum in b.viec


def test_dau_ra_du_lieu_khong_lo_gia_tri_ca_the():
    van = "Nhập kép: 10 mã chung · 4 ô lệch\nR0004 · tuoi: 65 ≠ 56\n🟠 2 mã chỉ có ở lần 1: R0007, R0008\n"
    ra = "\n".join(CXS.tom_dau_ra_du_lieu(van))
    assert "4 ô lệch" in ra
    assert not any(x in ra for x in ("R0004", "R0007", "65"))


def _da_nhan(c, **bc):
    tho = c.ghi("raw/d.csv", "id\n1\n")
    c.ghi("study_meta.json", {"real_data_intake": {"raw_readonly_path": "raw/d.csv"}})
    td = c.out / f"G5_REDCap_dictionary_{MA}.csv"
    c.ghi("DATA_CLEANING_report.json", {"source_sha256": CXS.bam(tho), "dictionary_sha256": CXS.bam(td),
                                        "ready_for_lock": True, "clean_dataset_path": "sach.csv", **bc})


def test_khoa_du_lieu_la_viec_cua_nguoi_va_co_xac_nhan_khong_dien_san(ctx):
    _da_nhan(_du_dau_g5(ctx))
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G5.khoa", CXS.NGUOI)
    assert "--confirm" not in b.chi_tiet[0] and len(b.chi_tiet) == 1 + len(CXS.XAC_NHAN_KHOA)


def test_thieu_van_hanh_bao_truoc_lenh_khoa(ctx):
    _da_nhan(_du_dau_g5(ctx))
    ctx.thieu_khoa = ["hồ sơ vận hành: backup"]
    assert ctx.buoc().ma == "G5.van_hanh"


def test_con_truy_van_thi_nguoi_giai_quyet(ctx):
    _da_nhan(_du_dau_g5(ctx), ready_for_lock=False, open_query_count=3)
    b = ctx.buoc()
    assert b.ma == "G5.truy_van" and "3 truy vấn" in b.viec


def test_du_lieu_doi_sau_khoa_thi_dung(ctx):
    _du_dau_g5(ctx)
    ctx.khoa = (None, "SHA-256 KHÔNG khớp")
    assert (ctx.buoc().ma, ctx.buoc().loai) == ("G5.lech_bam", CXS.LOI)


# ── G6
def _g6(c, kiem, kq=None):
    c.bang = _chuoi("G5", G6=_hang("G6", "DRAFT", hoan_thien={"ket_luan": "AGENT_CON_VIEC"}))
    khoa = c.ghi("khoa.csv", "id\n")
    c.khoa = (khoa, "")
    man = c.ghi("DATA_LOCK_manifest.json", {})
    c.so.ghi(CXS.Buoc("G6.sinh", "G6", CXS.MAY, "", dau_vao=[man], khai=c.dau_khai("G6")), 0)
    if kq is not None:
        c.ghi("G6_SAP_ket_qua.json", {"du_lieu_khoa": {"sha256": CXS.bam(khoa)}, "dac_ta": {"dau": "D"}, **kq})
    c.chay = lambda lenh: (0, json.dumps(kiem)) if lenh[1] == "kiem" and lenh[0] == "chay_sap_g6.py" else (1, "")


def test_dac_ta_lech_sap_thi_agent_sua_con_chua_duyet_thi_nguoi_duyet(ctx):
    _g6(ctx, {"loi": ["biến X không có trong SAP"], "duyet": "CHUA_DUYET"})
    assert (ctx.buoc().ma, ctx.buoc().loai) == ("G6.dac_ta", CXS.AGENT)
    _g6(ctx, {"loi": ["đặc tả chưa duyệt"], "duyet": "CHUA_DUYET"})
    assert (ctx.buoc().ma, ctx.buoc().loai) == ("G6.duyet_dac_ta", CXS.NGUOI)


def test_phan_tich_chay_lai_khi_du_lieu_hoac_dac_ta_doi(ctx):
    _g6(ctx, {"loi": [], "dau": "D"}, {})
    assert ctx.buoc().ma == "G6.tai_chay"
    _g6(ctx, {"loi": [], "dau": "D-MOI"}, {})
    b = ctx.buoc()
    assert b.ma == "G6.chay" and "--kiem-cheo" in b.lenh


def test_phan_tich_loi_khong_bi_bo_qua(ctx):
    _g6(ctx, {"loi": [], "dau": "D"}, {"dem": {"LOI": 1}, "phan_tich": [{"id": "PT1", "trang_thai": "LOI"}]})
    b = ctx.buoc()
    assert b.loai == CXS.AGENT and any("PT1" in x for x in b.chi_tiet)


# ── G7
def _g7(c):
    c.bang = _chuoi("G6", G7=_hang("G7", "DRAFT", hoan_thien={"ket_luan": "AGENT_CON_VIEC"}))
    c.khoa = (c.ghi("khoa.csv"), "")
    kq, dg = c.ghi("G6_SAP_ket_qua.json", "{}"), c.ghi(f"G6_DIEN_GIAI_{MA}.md")
    a8 = c.ghi(f"G7_A8_MANUSCRIPT_{MA}.md", "khung")
    b = CXS.Buoc("G7.sinh", "G7", CXS.MAY, "", dau_vao=[kq, dg], dau_ra=[a8])
    c.so.ghi(b, 0)
    CXS.ghi_kem(c, b)
    c.chay = lambda lenh: (1, "còn ô trống")
    return a8


def test_so_lieu_doi_khong_de_ban_thao_da_viet(ctx):
    a8 = _g7(ctx)
    ctx.ghi("G6_SAP_ket_qua.json", '{"moi": 1}')
    assert ctx.buoc().ma == "G7.sinh"  # khung chưa ai viết ⇒ dựng lại được
    a8.write_text("tác giả đã viết", encoding="utf-8", newline="\n")
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G7.cap_nhat", CXS.AGENT)


def test_khai_them_g7_chi_dung_lai_khi_khung_con_nguyen(ctx):
    a8 = _g7(ctx)
    assert ctx.buoc().ma == "G7.viet"
    ctx.ghi("study_meta.json", {"gate_params": {"G7": {"target_journal": "T"}}})
    assert ctx.buoc().ma == "G7.sinh"
    a8.write_text("tác giả đã viết", encoding="utf-8", newline="\n")
    assert ctx.buoc().ma == "G7.viet"


# ── trích dẫn
def _bien_nhan(ctx, **tt):
    ctx.ghi(CXS.BIEN_NHAN_A12[0], {"pmids_checked": list(tt), "results": {k: {"status": v[0]} for k, v in tt.items()}})
    ctx.ghi(CXS.BIEN_NHAN_A12[1], {"metadata": {k: {"status": v[1]} for k, v in tt.items()}})


def test_trich_dan_ba_trang_thai(ctx):
    _bien_nhan(ctx, a=("ok", "resolved"), b=("retracted", "resolved"), c=("unknown_fetch_error", "resolved"),
               d=("ok", "unresolved"), e=("la", "resolved"))
    assert ctx.ket_qua_trich_dan() == {"a": "sach", "b": "xau", "c": "khong_biet", "d": "xau", "e": "khong_biet"}
    ctx.pmid = ["a"]
    assert CXS._trich_dan(ctx, "G7") is None
    ctx.pmid = ["a", "c"]
    assert CXS._trich_dan(ctx, "G7").loai == CXS.MAY
    ctx.pmid = ["a", "b"]
    assert CXS._trich_dan(ctx, "G7").loai == CXS.AGENT


def test_mat_mang_khong_xoa_ket_qua_kiem_cu_va_khong_doi_loi_cho_trich_dan(ctx):
    _bien_nhan(ctx, a=("ok", "resolved"))
    ctx.pmid = ["a", "m"]
    b = CXS._trich_dan(ctx, "G7")
    khong = ("unknown_fetch_error", "unknown_fetch_error")
    _bien_nhan(ctx, a=khong, m=khong)
    dung = CXS.sau_khi_chay(ctx, b, 1, "")
    assert dung.loai == CXS.LOI and ctx.ket_qua_trich_dan() == {"a": "sach"}
    _bien_nhan(ctx, a=("ok", "resolved"), m=("retracted", "resolved"))
    assert CXS.sau_khi_chay(ctx, b, 1, "") is None and ctx.ket_qua_trich_dan()["m"] == "xau"


# ── G8–G10
def test_g8_chi_uoc_chi_phi_khong_goi_api(ctx):
    ctx.bang = _chuoi("G7")
    ctx.khoa = (ctx.ghi("k.csv"), "")
    ctx.chay = lambda lenh: ctx.da_goi.append(lenh) or (0, '{"uoc_usd_tong": 1.5}')
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert (b.ma, b.loai) == ("G8.phan_bien", CXS.CHI_PHI) and "1.50 USD" in b.viec
    assert ctx.da_goi and not any("--goi-api" in x for x in ctx.da_goi)


def test_g9_hoi_so_tac_gia_va_mang_tap_chi_tu_g7(ctx):
    ctx.bang = _chuoi("G8")
    ctx.khoa = (ctx.ghi("k.csv"), "")
    ctx.ghi("study_meta.json", {"gate_params": {"G7": {"target_journal": "Tạp chí T"}}})
    b = ctx.buoc()
    assert (b.ma, b.loai, len(b.chi_tiet)) == ("G9.khai_dau", CXS.NGUOI, 1)
    ctx.ghi("study_meta.json", {"gate_params": {"G7": {"target_journal": "Tạp chí T"}, "G9": {"n_authors": 2}}})
    b = ctx.buoc()
    assert b.ma == "G9.sinh" and b.lenh[-2:] == ["--target-journal", "Tạp chí T"]


def test_con_muc_nguoi_khai_thi_chua_trinh_lenh_ky(ctx):
    ht = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "muc_ky_nguoi": ["G9-HUMAN-07"],
          "muc_du_kien": [{"id": "G9-AUTO-08", "label": "đọc ngược tờ giấy (chỉ dấu)"}]}
    b = CXS.viec_cua_cong(ctx, _chuoi("G8", G9=_hang("G9", "DRAFT", vi_tri="KHAU_CAN_HOAN_THIEN", hoan_thien=ht)), "G9")
    assert b.ma == "G9.xac_nhan" and not any(x.startswith("ký") for x in b.chi_tiet)
    b = CXS.viec_cua_cong(ctx, _chuoi("G8", G9=_hang("G9", "READY", vi_tri="CHO_KY", hoan_thien=ht)), "G9")
    assert b.ma == "G9.ky" and "ký G9" in b.chi_tiet


def test_khong_do_duoc_khong_phai_dat(ctx):
    b = CXS.viec_cua_cong(ctx, _chuoi("G2", G3=_hang("G3", "?", khong_do=True)), "G3")
    assert b.loai == CXS.LOI


def test_tron_chuoi_da_khoa(ctx):
    ctx.khoa = (ctx.ghi("k.csv"), "")
    b = ctx.buoc()
    assert b.loai == CXS.XONG and CXS.MA_THOAT[b.loai] == 0


# ── vòng chạy
def test_khong_lap_vo_han_khi_buoc_khong_doi_gi(ctx):
    _du_dau_g5(ctx)
    ctx.du_lieu = ctx.ghi("a.csv")
    ctx.so.ghi = lambda *_: None  # phép đo không bao giờ ghi nhận
    ctx.ghi("DATA_INTAKE_manifest.json", "{}")
    ctx.chay = lambda lenh: ctx.da_goi.append(lenh) or (0, "")
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.loai == CXS.LOI and len(ctx.da_goi) == 1


def test_bao_xong_ma_khong_co_tep_la_loi(ctx):
    b = CXS.Buoc("G5.sinh", "G5", CXS.MAY, "sinh", dau_ra=[ctx.out / "khong_co.md"])
    assert CXS.sau_khi_chay(ctx, b, 0, "").loai == CXS.LOI


def test_so_bien_nhan_chi_co_bam_khong_co_noi_dung(ctx):
    p = ctx.ghi("d.csv", "R0001,BI-MAT")
    ctx.so.ghi(CXS.Buoc("x", "G5", CXS.MAY, "", dau_vao=[p]), 0)
    van = ctx.so.p.read_text(encoding="utf-8")
    assert "BI-MAT" not in van and hashlib.sha256(p.read_bytes()).hexdigest() in van
    assert ctx.so.cu("x", [p]) is False
    p.write_text("khác", encoding="utf-8", newline="\n")
    assert ctx.so.cu("x", [p]) is True and ctx.so.cu("chua-co", [p]) is None


def test_xem_chi_doc(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CXS, "BASE", tmp_path)
    c = Ctx(tmp_path)
    monkeypatch.setattr(CXS, "NguCanh", lambda *_a, **_k: c)
    c.bang = _du_dau_g5(c).bang
    truoc = sorted(str(p) for p in tmp_path.rglob("*"))
    assert CXS.main(["xem", "--study", MA]) in (0, 10)
    assert sorted(str(p) for p in tmp_path.rglob("*")) == truoc and CXS.CAN_KIEM in capsys.readouterr().out


@pytest.mark.parametrize("ma", ["../x", "a b", ".."])
def test_ma_de_tai_la_bi_tu_choi(ma, tmp_path):
    with pytest.raises(ValueError):
        CXS.NguCanh(ma, exports=tmp_path)
