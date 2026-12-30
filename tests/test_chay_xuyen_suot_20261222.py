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
        self.cong_thuc = ([], 0)
        self.truoc, self.mau = ([], []), {".xlsx": True, ".sav": True}
        self.thieu_y_van, self.rut_bai, self.thieu_so = [], ([], [], []), []
        self.tu_choi_ky, self.lech_a9 = [], False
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

    def cong_chua_ghi_so(self):
        return self.thieu_so

    def pmid_can_kiem(self):
        return self.pmid

    def kiem_truoc_du_lieu(self):
        return self.truoc

    def viec_diem_chung(self):
        return self.thieu_y_van

    def rut_bai_theo_ma(self):
        return self.rut_bai

    def cong_thuc_phai_sinh(self):
        return self.cong_thuc

    def mau_khop(self, p):
        return self.mau[p.suffix]

    def vai_ky(self, gate):
        return {"G2": ["IRB"], "G4": ["STATISTICIAN", "PI"], "G5": ["DATA_MANAGER", "PI"],
                "G8": ["INDEPENDENT_PEER_REVIEWER"], "G9": ["PI"], "G10": ["PI"]}.get(gate, [])

    def lenh_ky(self, gate):
        return [f"ký {gate}"]

    def chan_ky(self, gate):
        return self.tu_choi_ky

    def a9_lech(self):
        return self.lech_a9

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


def _cho_ky_g2(c):
    c.bang = _chuoi("G1", G2=_hang("G2", "READY", vi_tri="CHO_KY", hoan_thien={"ket_luan": "DAT_CHUAN"}),
                    G3=_hang("G3"), G4=_hang("G4", "READY"))
    c.ghi("G2_A1_ETHICS.md", "v1")
    return c


def _dung_goi(c, ma=0, khau=None):
    """Công cụ gói ký giả: ghi gói (mã 0) hoặc báo cáo dừng."""
    def chay(lenh):
        c.da_goi.append(lenh)
        if ma == 0:
            c.ghi(f"goi_ky/GOI_KY_{MA}.md", f"gói {len(c.da_goi)}")
        elif khau:
            c.ghi(f"goi_ky/DUNG_GOI_KY_{MA}.json", {"khau": [{"ten": "khâu trước"}, khau]})
        return ma, "đuôi báo cáo"
    c.chay = chay


def test_dung_goi_ky_truoc_khi_moi_ky_va_dung_lai_khi_tai_lieu_doi(ctx):
    _cho_ky_g2(ctx)
    _dung_goi(ctx)
    b, da = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert ctx.da_goi == [["dung_goi_ky.py", "--study", MA, "--ghi"]] and [x["ma"] for x in da] == ["GIAY.goi_ky"]
    assert (b.ma, b.loai) == ("G2.ky", CXS.NGUOI) and b.chi_tiet[0].endswith(f"GOI_KY_{MA}.md")
    assert CXS.chay_chuoi(ctx, bao=lambda _x: None)[1] == []  # không đổi gì ⇒ không dựng lại
    ctx.ghi("G2_A1_ETHICS.md", "v2")
    assert [x["ma"] for x in CXS.chay_chuoi(ctx, bao=lambda _x: None)[1]] == ["GIAY.goi_ky"]


@pytest.mark.parametrize("ma,khau,loai,chu", [
    (1, {"ten": "Kiểm đề cương nộp", "tom_tat": "1 lỗi", "chi_tiet": ["K9: thiếu"]}, CXS.AGENT, "K9: thiếu"),
    (2, {"ten": "Hồ sơ đơn vị", "tom_tat": "không đo được", "chi_tiet": ["mẫu Word"]}, CXS.LOI, "mẫu Word"),
    (1, None, CXS.LOI, "đuôi báo cáo")])
def test_goi_ky_hong_thi_khong_moi_ky(ctx, ma, khau, loai, chu):
    _cho_ky_g2(ctx)
    _dung_goi(ctx, ma, khau)
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert (b.ma, b.loai) == ("GIAY.goi_ky", loai) and any(chu in x for x in b.chi_tiet)
    assert ctx.so.cu("GIAY.goi_ky", []) is None  # lượt hỏng không để lại biên nhận «đã dựng»


def test_moi_ky_kem_viec_lam_duoc_truoc_khi_co_du_lieu(ctx):
    _cho_ky_g2(ctx)
    _dung_goi(ctx)
    ctx.truoc = (["đặc tả lệch X"], ["duyệt công thức Y"])
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.ma == "G2.ky" and any("đặc tả lệch X" in x for x in b.chi_tiet)
    assert any("duyệt công thức Y" in x for x in b.chi_tiet)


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


def test_dac_ta_lech_sap_duoc_sua_truoc_khi_nhan_du_lieu(ctx):
    """Lỗi đặc tả lộ ra TRƯỚC khi có dữ liệu; đã nhận dữ liệu rồi thì khâu G6 mới xét, không chặn làm sạch."""
    _du_dau_g5(ctx)
    ctx.truoc = (["đặc tả phân tích: MT1 lệch SAP §4"], [])
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G5.dac_ta", CXS.AGENT) and "MT1 lệch SAP" in b.chi_tiet[0]
    _da_nhan(ctx)
    assert ctx.buoc().ma == "G5.khoa"


def test_viec_nguoi_nhac_khi_doi_du_lieu_va_mau_du_dong(ctx):
    _du_dau_g5(ctx)
    ctx.truoc = ([], ["duyệt 2 công thức"])
    ctx.ghi("G3_checkpoint.json", {"n_adjusted": 1100})
    b = ctx.buoc()
    assert b.ma == "G5.mau" and b.lenh[-3:] == ["--so-dong", "1700", "--thay-mau-cu"]
    ctx.ghi(f"nhap_lieu/MAU_NHAP_LIEU_{MA}.xlsx")
    b = ctx.buoc()
    assert b.ma == "G5.du_lieu" and any("duyệt 2 công thức" in x for x in b.chi_tiet)
    ctx.nguong = ({"loi": "chưa khai"}, None)
    b = ctx.buoc()
    assert b.ma == "G5.nguong" and any("duyệt 2 công thức" in x for x in b.chi_tiet)


@pytest.mark.parametrize("khop", [False, None])
def test_mau_nhap_cu_hon_tu_dien_khong_bao_gio_duoc_moi_dung(ctx, khop):
    """C1a 22/12/2026: mẫu 14/11 trong khi từ điển đã đổi — gõ dữ liệu vào đó thì cổng tiếp nhận từ chối."""
    _du_dau_g5(ctx)
    mau = ctx.ghi(f"nhap_lieu/MAU_NHAP_LIEU_{MA}.xlsx")
    ctx.mau[".xlsx"] = khop
    b = ctx.buoc()
    assert b.ma == "G5.mau" and "--thay-mau-cu" in b.lenh
    ctx.so.ghi(b, 0)
    assert ctx.buoc().ma == "G5.mau"  # lượt trước xong nhưng mẫu vẫn cũ/mất ⇒ dựng lại
    ctx.so.ghi(b, 3)  # lượt trước hỏng với đúng từ điển này ⇒ không thử mãi, và không mời dùng mẫu cũ
    b = ctx.buoc()
    assert b.ma == "G5.du_lieu" and str(mau) not in " ".join(b.chi_tiet)


def test_mau_spss_cu_thi_noi_ro(ctx):
    _du_dau_g5(ctx)
    ctx.ghi(f"nhap_lieu/MAU_NHAP_LIEU_{MA}.xlsx")
    ctx.ghi(f"nhap_lieu/MAU_NHAP_LIEU_{MA}.sav")
    assert not any(".sav" in x for x in ctx.buoc().chi_tiet)
    ctx.mau[".sav"] = False
    assert any("(.sav) sinh từ từ điển cũ" in x for x in ctx.buoc().chi_tiet)


@pytest.mark.parametrize("ma_buoc", ["G5.so_sanh", "G5.nhan"])
def test_tep_bi_tu_choi_khong_noi_la_co_o_lech(ctx, ma_buoc):
    b = CXS.sau_khi_chay(ctx, CXS.Buoc(ma_buoc, "G5", CXS.MAY, "x"), 3, "⛔ tệp sinh từ từ điển khác")
    assert b.loai == CXS.NGUOI and "chưa kiểm ô nào" in b.viec and "từ điển khác" in b.chi_tiet[0]


@pytest.mark.parametrize("g3,n", [({}, 1000), ({"n_total": 385}, 1000), ({"confirmed_n": 1001}, 1600),
                                  ({"n_total": 90000}, 20000), ({"n_total": True}, 1000)])
def test_so_dong_mau(ctx, g3, n):
    ctx.ghi("G3_checkpoint.json", g3)
    assert ctx.so_dong_mau() == n


@pytest.mark.parametrize("khai,thieu", [
    (None, True), ({"tu": "2026-01-01", "den": "2026-02-01"}, False), ({"tu": "2026-02-01", "den": "2026-01-01"}, True),
    ({"tu": "01/2026", "den": "02/2026"}, True), ("2026", True)])
def test_thoi_gian_thu_thap_doi_truoc_khi_khoa(ctx, khai, thieu):
    ctx.ghi("study_meta.json", {"gate_params": {"G5": {"thoi_gian_thu_thap": khai}}})
    assert bool(ctx.thieu_thoi_gian_thu_thap()) is thieu


def test_thoi_gian_thu_thap_nam_trong_dieu_kien_khoa(ctx, monkeypatch):
    import g5_quality_gate as G5Q

    monkeypatch.setattr(G5Q, "evaluate_operational_readiness", lambda _p: {"valid": True, "issues": []})
    monkeypatch.setattr(G5Q, "dmp_chua_hoan_tat_khi_khoa", lambda _t: [])
    ctx.ghi(f"G5_A6_DATA_MGMT_{MA}.md")
    assert any("thoi_gian_thu_thap" in x for x in CXS.NguCanh.con_thieu_truoc_khoa(ctx))


# ── kiểm trước khi có dữ liệu: đo bằng chính hàm của G6/G5
def _truoc(ctx, monkeypatch, *, loi=(), duyet="DA_DUYET", neo=(0, ""), bien=None, **tep):
    import chay_sap_g6 as CS6
    import doi_chieu_bien_de_cuong as DCB

    monkeypatch.setattr(CS6, "doc_dac_ta", lambda _o: {})
    monkeypatch.setattr(CS6, "kiem_dac_ta", lambda _o, _d: {"loi": list(loi), "duyet": duyet})
    monkeypatch.setattr(DCB, "doi_chieu", lambda _o, _s: bien or DCB.KetQua(study=MA))
    ctx.chay = lambda lenh: ctx.da_goi.append(lenh[0]) or neo
    for ten, nd in tep.items():
        ctx.ghi(ten.replace("__", "."), nd)
    return CXS.NguCanh.kiem_truoc_du_lieu(ctx)


def test_kiem_truoc_sach_thi_rong(ctx, monkeypatch):
    assert _truoc(ctx, monkeypatch) == ([], [])


def test_kiem_truoc_dac_ta_sai_chua_duyet_va_neo_lech(ctx, monkeypatch):
    loi, nguoi = _truoc(ctx, monkeypatch, loi=["MT1 lệch"], duyet="CHUA_DUYET", neo=(1, "✗ G3 đổi sau SAP"))
    assert loi == ["đặc tả phân tích: MT1 lệch", "đồng bộ G3–G4–G6: ✗ G3 đổi sau SAP"]
    assert len(nguoi) == 1 and "chay_sap_g6.py duyet" in nguoi[0]


def test_kiem_truoc_bo_bien_lech_de_cuong(ctx, monkeypatch):
    import doi_chieu_bien_de_cuong as DCB

    kq = DCB.KetQua(study=MA, phat_hien=[DCB.PhatHien(DCB.LECH, "x", "tuoi", "thiếu ở từ điển", DCB.PV_NHAP),
                                         DCB.PhatHien(DCB.LECH, "x", "ps1", "biến phái sinh", DCB.PV_PHAN_TICH)])
    assert _truoc(ctx, monkeypatch, bien=kq)[0] == ["bộ biến lệch đề cương — tuoi: thiếu ở từ điển"]
    chua = DCB.KetQua(study=MA, khong_do_duoc="không có bảng biến")
    assert "chưa đối chiếu được" in _truoc(ctx, monkeypatch, bien=chua)[0][0]


def test_cong_thuc_phai_sinh_dem_chua_duyet_va_bao_loi_doc(ctx, monkeypatch):
    import bien_phai_sinh as BPS

    do = CXS.NguCanh.cong_thuc_phai_sinh
    assert do(ctx) == ([], 0)  # đề tài không có biến phái sinh
    ctx.ghi(BPS.TEP_DAC_TA, "x")
    B = type("B", (), {})
    bien = [B(), B(), B()]
    for b, ten, goc in zip(bien, "abc", ("a", "a", "c")):
        b.ten, b.goc = ten, goc
    kq = type("K", (), {"loi": {"c": "thiếu cột"}, "trang_thai": {"a": "CHUA_DUYET", "b": "HET_HIEU_LUC", "c": "LOI"}})
    monkeypatch.setattr(BPS, "doc_dac_ta", lambda _o: bien)
    monkeypatch.setattr(BPS, "doc_danh_muc_tu_dien", lambda _o, _s: {})
    monkeypatch.setattr(BPS, "kiem_dac_ta", lambda _b, _d: kq)
    assert do(ctx) == (["công thức biến c: thiếu cột"], 1)

    def hong(_o):
        raise ValueError("tệp hỏng")
    monkeypatch.setattr(BPS, "doc_dac_ta", hong)
    assert do(ctx)[0][0].endswith("tệp hỏng")


def test_kiem_truoc_thieu_dac_ta_la_loi_agent(ctx):
    ctx.chay = lambda _l: (0, "")
    loi, _ = CXS.NguCanh.kiem_truoc_du_lieu(ctx)
    assert loi and loi[0].startswith("đặc tả phân tích:")


@pytest.mark.parametrize("tep", [{"G1_checkpoint__json": {"design": {"reporting_extensions": ["RECORD"]}}},
                                 {"G4_checkpoint__json": {"reporting_standard": "STROBE + CROSS + RECORD"}}])
def test_kiem_truoc_record_doi_hai_dieu_nguoi_moi_biet(ctx, monkeypatch, tep):
    _, nguoi = _truoc(ctx, monkeypatch, **tep)
    assert [k for k, _ in CXS.KHAI_RECORD if any(k in x for x in nguoi)] == ["routine_database_access",
                                                                            "routine_code_validation"]
    ctx.ghi("study_meta.json", {"routine_database_access": "a", "routine_code_validation": "b"})
    assert _truoc(ctx, monkeypatch) == ([], [])


def test_kiem_truoc_luat_du_lieu_chi_nhac_sau_khi_khoa_g2(ctx, monkeypatch):
    ctx.ghi("_luat-dq.csv", "ma_luat,muc_do,mo_ta,bieu_thuc_redcap\nDQ01,chan,x,[ngay] < '{{T0}}'\n")
    assert _truoc(ctx, monkeypatch) == ([], [])
    ctx.ghi("study_meta.json", {"irb_approved": True, "irb_approval_date": "2027-01-05"})
    ctx.ghi("G2_checkpoint.json", {"g2_status": "LOCKED", "g2_approval_date": "2027-01-04"})
    _, nguoi = _truoc(ctx, monkeypatch)
    assert len(nguoi) == 1 and "hai giá trị khác nhau" in nguoi[0]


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


def _can_so_khung(c):
    c.ghi("G6_DAC_TA_SAP.json", {"phan_tich": [{"id": "P1", "tham_so": {"cau_hinh": {
        "tep_khung": "so_khung_mau.csv", "khoa_khung": "N"}}}]})


def test_tep_so_lieu_kem_doi_tu_luc_dua_du_lieu(ctx):
    _du_dau_g5(ctx)
    _can_so_khung(ctx)
    ctx.ghi(f"nhap_lieu/MAU_NHAP_LIEU_{MA}.xlsx")
    b = ctx.buoc()  # khuôn tệp đi kèm do máy dựng trước khi hỏi người
    assert (b.ma, b.loai) == ("G5.mau_kem", CXS.MAY) and b.dau_ra == [(ctx.out / "so_khung_mau.csv").resolve()]
    ctx.ghi("so_khung_mau.csv", "chi_so,gia_tri\nN,\n")
    b = ctx.buoc()
    assert b.ma == "G5.du_lieu" and any("--tep-kem" in x and "so_khung_mau.csv" in x for x in b.chi_tiet)


def test_thieu_tep_so_lieu_kem_thi_khong_moi_khoa(ctx):
    _da_nhan(_du_dau_g5(ctx))
    _can_so_khung(ctx)
    ctx.thieu_khoa = ["hồ sơ vận hành: backup"]
    assert ctx.buoc().ma == "G5.mau_kem"
    ctx.ghi("so_khung_mau.csv", "chi_so,gia_tri\nN,\n")  # khuôn chưa điền số vẫn là thiếu
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G5.tep_kem", CXS.NGUOI) and "so_khung_mau.csv" in b.chi_tiet[0]
    ctx.ghi("so_khung_mau.csv", "chi_so,gia_tri\nN,42\n")
    assert ctx.buoc().ma == "G5.van_hanh"


def test_dua_tep_kem_thi_may_tu_nhan(ctx, tmp_path):
    _da_nhan(_du_dau_g5(ctx))
    _can_so_khung(ctx)
    tep = tmp_path / "so_khung_mau.csv"
    ctx.tep_kem = [tep]
    assert (ctx.buoc().ma, ctx.buoc().loai) == ("G5.tep", CXS.NGUOI)
    tep.write_text("chi_so,gia_tri\nN,42\n", encoding="utf-8", newline="\n")

    def chay(lenh):
        ctx.da_goi.append(lenh)
        ctx.ghi("so_khung_mau.csv", tep.read_text(encoding="utf-8"))
        return 0, ""

    ctx.chay = chay
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.ma == "G5.khoa" and ctx.da_goi == [["so_lieu_kem.py", "nhan", "--study", MA, "--tep", str(tep)]]


def test_tep_kem_bi_tu_choi_thi_neu_ly_do(ctx, tmp_path):
    _da_nhan(_du_dau_g5(ctx))
    tep = tmp_path / "la.csv"
    tep.write_text("a\n", encoding="utf-8", newline="\n")
    ctx.tep_kem = [tep]
    ctx.chay = lambda lenh: (3, "⛔ la.csv chưa đạt: thiếu cột: gia_tri")
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.loai == CXS.NGUOI and "thiếu cột: gia_tri" in b.chi_tiet[0]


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
    # công cụ thật để «chưa duyệt» ở cảnh báo, `loi` rỗng và mã 0 (BTM 22/12/2026: chuỗi từng gọi chạy SAP rồi báo lỗi)
    for duyet in ("CHUA_DUYET", "HET_HIEU_LUC", "SAI_DANG"):
        _g6(ctx, {"loi": [], "canh_bao": ["đặc tả chưa duyệt"], "duyet": duyet, "dau": "abc", "phan_tich": [{}, {}]})
        b = ctx.buoc()
        assert (b.ma, b.loai) == ("G6.duyet_dac_ta", CXS.NGUOI) and "2 phân tích, dấu abc" in b.chi_tiet[0]


def test_cong_thuc_phai_sinh_chua_duyet_hoac_sai_thi_khong_chay_sap(ctx):
    _g6(ctx, {"loi": [], "duyet": "DA_DUYET", "dau": "D"})
    ctx.cong_thuc = ([], 3)
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G6.duyet_dac_ta", CXS.NGUOI) and "bien_phai_sinh.py duyet" in b.chi_tiet[0]
    assert len(b.chi_tiet) == 1  # đặc tả phân tích đã duyệt thì không mời duyệt lại
    ctx.cong_thuc = (["công thức biến a: thiếu cột"], 0)
    assert (ctx.buoc().ma, ctx.buoc().loai) == ("G6.dac_ta", CXS.AGENT)
    ctx.cong_thuc = ([], 0)
    assert ctx.buoc().ma == "G6.chay"


def test_phan_tich_chay_lai_khi_du_lieu_hoac_dac_ta_doi(ctx):
    _g6(ctx, {"loi": [], "duyet": "DA_DUYET", "dau": "D"}, {})
    assert ctx.buoc().ma == "G6.tai_chay"
    _g6(ctx, {"loi": [], "duyet": "DA_DUYET", "dau": "D-MOI"}, {})
    b = ctx.buoc()
    assert b.ma == "G6.chay" and "--kiem-cheo" in b.lenh


def test_phan_tich_loi_khong_bi_bo_qua(ctx):
    _g6(ctx, {"loi": [], "duyet": "DA_DUYET", "dau": "D"},
        {"dem": {"LOI": 1}, "phan_tich": [{"id": "PT1", "trang_thai": "LOI"}]})
    b = ctx.buoc()
    assert b.loai == CXS.AGENT and any("PT1" in x for x in b.chi_tiet)


def test_chi_so_do_luong_doi_thi_ve_lai_khong_chay_lai_sap(ctx):
    _g6(ctx, {"loi": [], "duyet": "DA_DUYET", "dau": "D"}, {})
    ctx.ghi("G6_bieu_do.json", {"hinh": [{"trang_thai": "CHUA_DU_SO", "ly_do": "thiếu số hộp 2"}]})
    ctx.ghi("G6_MT1_analysis_summary.json", {"bo_sung": {"so_theo_ma_ket_qua": {"hoàn thành": 385}}})
    luong = ctx.ghi(f"SO_DO_LUONG_{MA}.csv", "buoc,n\nA,\n")
    CXS.ghi_kem(ctx, CXS.Buoc("G6.chay", "G6", CXS.MAY, ""))
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G6.so_do", CXS.NGUOI) and any("hoàn thành = 385" in x for x in b.chi_tiet)
    luong.write_text("buoc,n\nA,400\n", encoding="utf-8", newline="\n")
    b = ctx.buoc()
    assert (b.ma, b.lenh) == ("G6.ve_luong", ["hinh_g6.py", "--study", MA])
    CXS.ghi_kem(ctx, b)
    assert ctx.buoc().ma == "G6.so_do"  # hình vẫn báo thiếu số ⇒ hỏi tiếp, không lặp bước máy
    ctx.ghi("G6_bieu_do.json", {"hinh": [{"loai": "so-do-luong", "trang_thai": "LOI", "ly_do": "đã gõ 11, nguồn 10"}]})
    b = ctx.buoc()  # số mâu thuẫn không được trôi qua cổng: người đối chiếu sổ gốc
    assert (b.ma, b.loai) == ("G6.so_do_lech", CXS.NGUOI) and "đã gõ 11" in b.chi_tiet[1]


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


def _g8(ctx, uoc=1.5, duyet=None, ma_goi=0, bao_cao="nhận xét"):
    """Bộ công cụ giả: chạy khô trả ước chi; `--goi-api` ghi bản nhận xét và trả `ma_goi`."""
    ctx.bang, ctx.khoa = _chuoi("G7"), (ctx.ghi("k.csv"), "")
    ctx.ghi(f"G7_A8_MANUSCRIPT_{MA}.md", "bản thảo")
    ctx.duyet_chi, ctx.pb = CXS.DuyetChi.doc(duyet), None
    ctx.phan_bien_api = lambda: ctx.pb

    def chay(lenh, duyet_chi=None):
        ctx.da_goi.append((list(lenh), duyet_chi, len(ctx.so.d.get("chi_api") or [])))
        if "--goi-api" in lenh:
            if bao_cao:
                ctx.ghi(f"G8_PEER_REVIEW_REPORT_{MA}.md", bao_cao)
            return ma_goi, "xong"
        return 0, json.dumps({"uoc_usd_tong": uoc}) if "--json" in lenh else f"CHẠY KHÔ. Ước ≈ {uoc} USD. Gọi thật…"

    ctx.chay = chay
    return ctx


def test_loi_duyet_chi_phai_co_muc_tien():
    for loi, tran in (("Duyệt chi phản biện G8 tối đa 2,5 USD", 2.5), ("ok, $3", 3.0), ("chi 4 USD, trần 3 đô", 3.0)):
        assert CXS.DuyetChi.doc(loi).tran_usd == tran
    assert CXS.DuyetChi.doc(None) is None
    for loi in ("Duyệt", "Duyệt G8 vòng 2", "tối đa 0 USD", ""):
        with pytest.raises(ValueError):
            CXS.DuyetChi.doc(loi)


def test_co_loi_duyet_thi_g8_tu_goi_api_trong_muc(ctx):
    _g8(ctx, duyet="Duyệt tối đa 3 USD")
    ctx.pb = {"vong": 1, "san_sang": False, "so_nghiem_trong": 1, "so_nho": 4, "can_goi_lai": False,
              "tham_tra_loi": False, "nghiem_trong": ["dòng 7: cỡ mẫu"]}
    b, da_lam = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    goi = [x for x in ctx.da_goi if "--goi-api" in x[0]]
    assert len(goi) == 1 and goi[0][0] == ["phan_bien_doc_lap_api.py", "--study", MA, "--goi-api"]
    assert goi[0][1] is ctx.duyet_chi and goi[0][2] == 1, "phải ghi sổ chi TRƯỚC khi gọi"
    assert ctx.so.d["chi_api"][0]["loi_duyet"] == "Duyệt tối đa 3 USD" and ctx.so.da_chi(ctx.duyet_chi) == 1.5
    # bản nhận xét đòi sửa ⇒ việc của agent viết bản thảo, không gọi API thêm
    assert (b.ma, b.loai) == ("G8.sua_ban_thao", CXS.AGENT) and "dòng 7: cỡ mẫu" in b.chi_tiet
    assert [x["ma"] for x in da_lam] == ["G8.goi_api"]


def test_ban_thao_sua_xong_thi_phan_bien_vong_sau_trong_muc_con_lai(ctx):
    _g8(ctx, duyet="tối đa 3 USD")
    ctx.ghi(f"G8_PEER_REVIEW_REPORT_{MA}.md")
    ctx.pb = {"vong": 1, "can_goi_lai": True, "tham_tra_loi": False, "san_sang": False}
    ctx.so.ghi_chi("G8.goi_api", ctx.duyet_chi, 1.5)
    b = CXS.buoc_g8(ctx, ctx.bang)
    assert (b.ma, b.loai) == ("G8.goi_api", CXS.MAY) and "vòng 2" in b.viec
    ctx.so.ghi_chi("G8.goi_api", ctx.duyet_chi, 0.2)  # còn 1,30 < 1,50
    b = CXS.buoc_g8(ctx, ctx.bang)
    assert b.loai == CXS.CHI_PHI and "đã dùng 1.70 USD" in b.chi_tiet[0]
    ctx.duyet_chi = CXS.DuyetChi.doc("duyệt thêm vòng 2, tối đa 2 USD")  # lời duyệt mới có mức riêng
    assert CXS.buoc_g8(ctx, ctx.bang).loai == CXS.MAY


def test_uoc_vuot_muc_duyet_thi_khong_goi(ctx):
    _g8(ctx, uoc=3.2, duyet="tối đa 3 USD")
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.loai == CXS.CHI_PHI and not any("--goi-api" in x[0] for x in ctx.da_goi) and not ctx.so.d.get("chi_api")


def test_tham_tra_loi_thi_chi_goi_lai_lop_tham_tra(ctx):
    _g8(ctx, uoc=0.31, duyet="tối đa 1 USD")
    ctx.ghi(f"G8_PEER_REVIEW_REPORT_{MA}.md")
    ctx.pb = {"vong": 1, "can_goi_lai": False, "tham_tra_loi": True, "san_sang": False}
    b = CXS.buoc_g8(ctx, ctx.bang)
    assert b.lenh == ["phan_bien_doc_lap_api.py", "--study", MA, "--tham-tra-lai", "--goi-api"] and b.uoc_usd == 0.31
    CXS.kiem_lenh_duoc_phep(b.lenh, ctx.duyet_chi)


def test_luot_goi_hong_thi_dung_khong_goi_lap(ctx):
    _g8(ctx, duyet="tối đa 9 USD", ma_goi=2, bao_cao=None)
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert b.loai == CXS.LOI and "không xong" in b.viec and sum("--goi-api" in x[0] for x in ctx.da_goi) == 1
    assert ctx.so.da_chi(ctx.duyet_chi) == 1.5


def test_khong_co_loi_duyet_thi_co_tinh_phi_luon_bi_chan():
    duyet = CXS.DuyetChi.doc("tối đa 3 USD")
    goi = ["phan_bien_doc_lap_api.py", "--study", MA, "--goi-api"]
    CXS.kiem_lenh_duoc_phep(goi, duyet)
    for lenh, d in ((goi, None), ([*goi, "--effort", "xhigh"], duyet), (["phan_bien_may_de_cuong.py", *goi[1:]], duyet),
                    (["approve_gate.py", "--study", MA, "--goi-api"], duyet), ([*goi[:3], "--i-know-x"], duyet)):
        with pytest.raises(PermissionError):
            CXS.kiem_lenh_duoc_phep(lenh, d)


def test_doc_trang_thai_phan_bien_tu_nguon_goc_that(tmp_path):
    import nguon_goc_phan_bien as NG

    c = CXS.NguCanh(MA, exports=tmp_path, so=CXS.SoBienNhan(tmp_path / "so.json"))
    c.out.mkdir()
    bt, bc = c.tep("G7_A8_MANUSCRIPT_{study}.md"), c.tep("G8_PEER_REVIEW_REPORT_{study}.md")

    def ghi(tham_tra_loi=None, san_sang=False):
        ma_luot = "20261222T101010-abcdef12"
        van = f"{NG.DAU_HIEU}\nmã lượt {ma_luot}\n"
        pb = [{"vai": v, "model": "m", "loi_dan_sha256": "a" * 64, "token": {"ra": 9}} for v in "AB"]
        bt.write_text("bản thảo", encoding="utf-8", newline="\n")
        bc.write_text(van, encoding="utf-8", newline="\n")
        (c.out / NG.ten_nguon_goc(MA)).write_text(json.dumps({
            "schema": NG.SCHEMA, "ma_luot": ma_luot, "reviewer_ref": NG.TIEN_TO_REF + ma_luot, "vong": 2,
            "ban_nhan_xet": {"sha256": NG.bam(van)}, "ban_thao": {"sha256": NG.bam("bản thảo")}, "phan_bien": pb,
            "tham_tra": {"loi": tham_tra_loi}, "ma_cong_cu_sha256": "b" * 64,
            "tong_hop": {"san_sang_nop": san_sang, "so_nghiem_trong": 1, "so_nho": 2},
            "phat_hien": {"nghiem_trong": [{"dong": 3, "van_de": "thiếu cỡ mẫu"}]}}), encoding="utf-8", newline="\n")

    bc.write_text("nhận xét của người phản biện", encoding="utf-8", newline="\n")
    assert c.phan_bien_api() is None, "bản người viết không thuộc đường API"
    ghi(san_sang=True)
    x = c.phan_bien_api()
    assert (x["vong"], x["san_sang"], x["can_goi_lai"], x["tham_tra_loi"]) == (2, True, False, False)
    assert x["nghiem_trong"] == ["dòng 3: thiếu cỡ mẫu"]
    ghi(tham_tra_loi="lô 1 hỏng")
    x = c.phan_bien_api()
    assert x["tham_tra_loi"] and not x["can_goi_lai"]
    bt.write_text("bản thảo đã sửa", encoding="utf-8", newline="\n")
    x = c.phan_bien_api()
    assert x["can_goi_lai"] and not x["tham_tra_loi"], "bản thảo đổi ⇒ phản biện lại cả lượt"
    ghi()
    (c.out / NG.ten_nguon_goc(MA)).unlink()
    assert c.phan_bien_api()["can_goi_lai"], "mất nguồn gốc ⇒ không dùng nhận xét cũ"


def test_g9_hoi_so_tac_gia_va_mang_tap_chi_tu_g7(ctx):
    ctx.bang = _chuoi("G8")
    ctx.khoa = (ctx.ghi("k.csv"), "")
    ctx.ghi("study_meta.json", {"gate_params": {"G7": {"target_journal": "Tạp chí T"}}})
    b = ctx.buoc()
    assert (b.ma, b.loai, len(b.chi_tiet)) == ("G9.khai_dau", CXS.NGUOI, 1)
    ctx.ghi("study_meta.json", {"gate_params": {"G7": {"target_journal": "Tạp chí T"}, "G9": {"n_authors": 2}}})
    b = ctx.buoc()
    assert b.ma == "G9.sinh" and b.lenh[-2:] == ["--target-journal", "Tạp chí T"]


def test_g8_ky_lai_thi_bo_khai_bao_g9_duoc_dung_lai_du_khong_co_bien_nhan(ctx):
    ht = {"ket_luan": "AGENT_CON_VIEC", "viec_he_lam_tiep": ["G9-AUTO-07: cập nhật manifest"]}
    ctx.bang = _chuoi("G8", G9=_hang("G9", "BLOCKED", hoan_thien=ht))
    ctx.khoa = (ctx.ghi("k.csv"), "")
    ctx.ghi("G9_PUBLICATION_READINESS.json", {})
    ctx.sinh_truoc_khoa, ctx.cong_cu_ky = (lambda _g: False), (lambda: {})
    assert ctx.buoc().ma == "G9.noi_dung"
    ctx.cong_cu_ky = lambda: {"G9": "G9 cũ hơn G8"}
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G9.sinh", CXS.MAY)


def test_con_muc_nguoi_khai_thi_chua_trinh_lenh_ky(ctx):
    ht = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "muc_ky_nguoi": ["G9-HUMAN-07"],
          "muc_du_kien": [{"id": "G9-AUTO-08", "label": "đọc ngược tờ giấy (chỉ dấu)"}]}
    b = CXS.viec_cua_cong(ctx, _chuoi("G8", G9=_hang("G9", "DRAFT", vi_tri="KHAU_CAN_HOAN_THIEN", hoan_thien=ht)), "G9")
    assert b.ma == "G9.xac_nhan" and not any(x.startswith("ký") for x in b.chi_tiet)
    b = CXS.viec_cua_cong(ctx, _chuoi("G8", G9=_hang("G9", "READY", vi_tri="CHO_KY", hoan_thien=ht)), "G9")
    assert b.ma == "G9.ky" and "ký G9" in b.chi_tiet


def test_lenh_ky_se_bi_tu_choi_thi_giao_agent_khong_moi_ky(ctx):
    """22/12/2026 (diễn tập C1a): khắc phục ở G10 của một CAPA còn dở ⇒ lệnh ký bị từ chối mà chuỗi vẫn mời ký."""
    ht = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "muc_ky_nguoi": ["G10-HUMAN-01"], "muc_du_kien": []}
    bang = _chuoi("G9", G10=_hang("G10", "READY", vi_tri="CHO_KY", hoan_thien=ht))
    ctx.tu_choi_ky = ["CAPA CAPA-20261203-01 (chinh, DANG_KHAC_PHUC) còn mở ở G10"]
    b = CXS.viec_cua_cong(ctx, bang, "G10")
    assert (b.ma, b.loai) == ("G10.ba_truc", CXS.AGENT) and "dieu-phoi-g10" in b.viec
    assert ctx.tu_choi_ky[0] in b.chi_tiet and "ký G10" not in b.chi_tiet
    ctx.tu_choi_ky = []
    assert CXS.viec_cua_cong(ctx, bang, "G10").ma == "G10.ky"


def test_ly_do_tu_choi_ky_doc_dung_phep_do_cua_lenh_ky(tmp_path, monkeypatch):
    import nguyen_tac_cong as NTC

    c, goi = CXS.NguCanh(MA, exports=tmp_path, so=CXS.SoBienNhan(tmp_path / "so.json")), []

    def do(tt, cho, **truc):
        return lambda s, g, o, **k: goi.append((s, g, o, k)) or {
            "cho_ky": cho, "trang_thai": tt, "theo_truc": {t: truc.get(t, []) for t in NTC.TRUC}}

    monkeypatch.setattr(NTC, "kiem_ba_truc", do("DUOC_TRINH", True))
    assert c.chan_ky("G10") == [] and goi == [(MA, "G10", c.out, {})], "chỉ đo, không ghi vết kiểm toán"
    monkeypatch.setattr(NTC, "kiem_ba_truc", do("CHUA_DUOC_TRINH", False, chat_luong=["CAPA X còn mở"],
                                                khoa_hoc=["hệ còn việc: Y"]))
    assert c.chan_ky("G10") == ["hệ còn việc: Y", "CAPA X còn mở"]
    monkeypatch.setattr(NTC, "kiem_ba_truc", do("KHONG_DO_DUOC", False))
    assert c.chan_ky("G10") == ["trạng thái KHONG_DO_DUOC"]

    def hong(*_a, **_k):
        raise ValueError("sổ hỏng")

    monkeypatch.setattr(NTC, "kiem_ba_truc", hong)
    assert c.chan_ky("G10") == ["không kiểm được ba trục: ValueError: sổ hỏng"]


def test_a9_lech_ban_thao_thi_dung_lai_du_khong_co_bien_nhan(ctx):
    """22/12/2026 (diễn tập C1a): bản thảo đổi sau khi G8 đã ký, A9 không do chuỗi dựng ⇒ từng báo «thiếu dữ kiện»."""
    ctx.bang = _chuoi("G7", G8=_hang("G8", "DRAFT", hoan_thien={"ket_luan": "AGENT_XONG_CHO_NGUOI"},
                                     vi_tri="CHO_KY"))
    ctx.khoa = (ctx.ghi("k.csv"), "")
    ctx.sinh_truoc_khoa = lambda _g: False
    ctx.ghi(f"G7_A8_MANUSCRIPT_{MA}.md", "bản thảo")
    ctx.ghi(f"G8_PEER_REVIEW_REPORT_{MA}.md", "nhận xét của người phản biện")
    assert CXS.buoc_g8(ctx, ctx.bang).ma == "G8.ky"
    ctx.lech_a9 = True
    b = CXS.buoc_g8(ctx, ctx.bang)
    assert (b.ma, b.loai) == ("G8.sinh", CXS.MAY)


def test_do_a9_lech_theo_bam_nhung(tmp_path):
    import cong_song as CS

    c = CXS.NguCanh(MA, exports=tmp_path, so=CXS.SoBienNhan(tmp_path / "so.json"))
    c.out.mkdir()
    bt, bc, a9 = (c.tep(k) for k in ("G7_A8_MANUSCRIPT_{study}.md", "G8_PEER_REVIEW_REPORT_{study}.md",
                                     "G8_A9_PRESUBMISSION_{study}.md"))
    bt.write_text("bản thảo", encoding="utf-8", newline="\n")
    assert c.a9_lech(), "chưa có A9"

    def dung(co_nhan_xet):
        a9.write_text("\n".join(CS.dong_bam_a9(k, p.name, CS.bam_van_ban_tep(p)) for k, p in (
            (CS.NHAN_BAM_BAN_THAO, bt), *([(CS.NHAN_BAM_BAO_CAO_PHAN_BIEN, bc)] if co_nhan_xet else []))),
                      encoding="utf-8", newline="\n")

    dung(False)
    assert not c.a9_lech()
    bc.write_text("nhận xét", encoding="utf-8", newline="\n")
    assert c.a9_lech(), "có bản nhận xét mà A9 chưa ràng buộc"
    dung(True)
    assert not c.a9_lech()
    bt.write_text("bản thảo đã sửa", encoding="utf-8", newline="\n")
    assert c.a9_lech(), "bản thảo đổi sau khi dựng A9"


def test_cong_ket_thi_neu_dung_tieu_chi_hong_va_cho_phai_sua(ctx):
    """22/12/2026 (diễn tập BTM): G8 kẹt vì G8-AUTO-05 mà chỉ báo «phụ thuộc G7» ⇒ người sửa không biết sửa gì."""
    import buoc_dang_mo as BDM  # noqa: PLC0415

    ht = BDM._tom_hoan_thien({"ket_luan": "CHO_CONG_TRUOC", "cho_cong_truoc": [
        {"id": "G8-AUTO-05", "cong": ["G7"], "viec": "nêu đúng kết cục chính trong bản thảo"}]})
    b = CXS.viec_cua_cong(ctx, _chuoi("G7", G8=_hang("G8", "BLOCKED", ghi_chu="phụ thuộc cổng trước (G7)",
                                                    hoan_thien=ht)), "G8")
    assert (b.ma, b.loai) == ("G8.noi_dung", CXS.AGENT)
    assert "G8-AUTO-05 (nguồn ở G7): nêu đúng kết cục chính trong bản thảo" in b.chi_tiet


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


def test_pmid_can_kiem_gom_ca_de_cuong_nop_hoi_dong(tmp_path):
    """Diễn tập BTM 22/12/2026: bản nộp dẫn 17 bài ngoài bản lắp ⇒ chuỗi tưởng đã kiểm đủ, tới G10 mới đỏ (K6)."""
    c = CXS.NguCanh(MA, exports=tmp_path, so=CXS.SoBienNhan(tmp_path / "so.json"))
    c.out.mkdir()
    for ten, pmid in (("DE_CUONG_THONG_NHAT_{study}.md", "11111111"), ("DE_CUONG_NOP_HOI_DONG_{study}.md", "22222222")):
        c.tep(ten).write_text(f"Bài đã dẫn (PMID {pmid}).\n", encoding="utf-8", newline="\n")
    assert c.pmid_can_kiem() == ["11111111", "22222222"]


# ── phần nhắc lộ trình công bố (30/12/2026, bác sĩ: «Nối vào các cổng»)
def _main_xem(ctx, monkeypatch, capsys, *co):
    monkeypatch.setattr(CXS, "NguCanh", lambda *_a, **_k: ctx)
    ma = CXS.main(["xem", "--study", MA, *co])
    return ma, capsys.readouterr().out


def _giay_mo(cong):
    """Cổng giấy đầu tiên còn mở là `cong`; tài liệu G0–G4 đều đã dựng."""
    i = CONG.index(cong)
    return _chuoi(CONG[i - 1] if i else None, **{g: _hang(g, "DRAFT") for g in CONG[i:5]})


@pytest.mark.parametrize("cong", ["G0", "G1", "G2", "G3", "G4"])
def test_moi_cong_giay_deu_nhac_chon_tap_chi_ma_khong_doi_viec(ctx, monkeypatch, capsys, cong):
    ctx.ghi("study_meta.json", {"title": "x", "gate_params": {}})
    ctx.bang = _giay_mo(cong)
    goc = ctx.buoc()
    ma, ra = _main_xem(ctx, monkeypatch, capsys)
    assert goc.cong == cong and ma == CXS.MA_THOAT[goc.loai] and goc.viec in ra
    assert "📌 NHẮC KÈM — nói với bác sĩ" in ra and "Đích công bố chưa chọn" in ra
    kq = json.loads(_main_xem(ctx, monkeypatch, capsys, "--json")[1])["ke_tiep"]
    assert "chưa chọn" in kq.pop("nhac")[0] and kq == {k: v for k, v in goc.xuat().items() if k != "nhac"}


def test_da_khai_dich_thi_nhac_viec_con_thieu_cua_cong_dang_mo(ctx, monkeypatch, capsys):
    ctx.ghi("study_meta.json", {"title": "x", "gate_params": {"CONG_BO": {"muc_tieu": "Q1"}}})
    ctx.bang = _giay_mo("G2")
    ra = _main_xem(ctx, monkeypatch, capsys)[1]
    assert "tính tới G2" in ra and "CB-08" in ra and "CB-11" not in ra


@pytest.mark.parametrize("cb", [{}, {"CONG_BO": {"muc_tieu": "KHONG"}}])
def test_khong_co_gi_de_nhac_thi_khong_in(ctx, monkeypatch, capsys, cb):
    ctx.ghi("study_meta.json", {"title": "x", "gate_params": cb})
    ctx.bang = _chuoi("G7", G8=_hang("G8", "DRAFT"))
    assert "📌" not in _main_xem(ctx, monkeypatch, capsys)[1]


def test_phan_nhac_hong_khong_lam_mat_viec_ke_tiep(ctx, monkeypatch, capsys):
    import lo_trinh_cong_bo as LT

    def hong(*_a, **_k):
        raise RuntimeError("bí mật")

    monkeypatch.setattr(LT, "loi_nhac", hong)
    ctx.bang = _giay_mo("G2")
    goc = ctx.buoc()
    ma, ra = _main_xem(ctx, monkeypatch, capsys)
    assert ma == CXS.MA_THOAT[goc.loai] and goc.viec in ra
    assert "chưa đo được (RuntimeError)" in ra and "bí mật" not in ra


@pytest.mark.parametrize("loai,ma", [(CXS.NGUOI, "G2.ky"), (CXS.CHI_PHI, "G2.x"), (CXS.AGENT, "G2.noi_dung")])
def test_cho_dung_cho_nguoi_chi_phi_agent_deu_kem_nhac(ctx, loai, ma):
    ctx.ghi("study_meta.json", {"gate_params": {}})
    b = CXS.nhac_cong_bo(ctx, CXS.Buoc(ma, "G2", loai, "x", chi_tiet=["y"]))
    assert "chưa chọn" in b.nhac[0] and (b.ma, b.loai, b.viec, b.chi_tiet) == (ma, loai, "x", ["y"])
    assert any(x.endswith(CXS.dong_lenh(["lo_trinh_cong_bo.py", "--mau"])) for x in b.nhac)


@pytest.mark.parametrize("ma,co_g1", [("G0.de_xuat", True), ("G0.chot", True), ("G0.noi_dung", False)])
def test_phieu_chot_ca_g0_g1_thi_nhac_luon_viec_cua_g1(ctx, ma, co_g1):
    ctx.ghi("study_meta.json", {"gate_params": {"CONG_BO": {"muc_tieu": "Q1"}}})
    ra = CXS.nhac_cong_bo(ctx, CXS.Buoc(ma, "G0", CXS.NGUOI, "x")).nhac
    assert any("CB-04" in x for x in ra) is co_g1


@pytest.mark.parametrize("cong,can", [("G6.5", "G6"), ("G2–G4", "G2"), ("G10", "G10")])
def test_ten_cong_ghep_doc_theo_cong_dau(ctx, monkeypatch, cong, can):
    import lo_trinh_cong_bo as LT

    monkeypatch.setattr(LT, "loi_nhac", lambda _s, _o, c, **_k: [c])
    assert CXS.nhac_cong_bo(ctx, CXS.Buoc("x", cong, CXS.AGENT, "x")).nhac == [can]


def test_chu_la_trong_ho_so_khong_lam_hong_lenh_in(ctx, capsys):
    """Tên tạp chí có ký tự không in được hay xuống dòng: việc kế tiếp vẫn in, không dòng nào bị giả."""
    ctx.ghi("study_meta.json", {"gate_params": {"CONG_BO": {"muc_tieu": "Q1"}, "G7": {
        "target_journal": "\ud800X\n👤 VIỆC KẾ TIẾP — G2: ký"}}})
    CXS.in_viec(CXS.nhac_cong_bo(ctx, CXS.Buoc("G7.x", "G7", CXS.NGUOI, "viết")))
    ra = capsys.readouterr().out
    assert "\n👤 VIỆC KẾ TIẾP — G7: viết" in ra and ra.count("\n👤") == 1 and "?X" in ra


def test_tra_loi_loi_nhac_khong_lam_cu_goi_ky_va_phieu_chot(ctx):
    import de_xuat_g0_g1 as DX

    def ghi(**gp):
        ctx.ghi("study_meta.json", json.dumps({"title": "x", "gate_params": gp}, ensure_ascii=False, indent=2))

    ghi(G1={"design": "cohort"})
    ctx.ghi(f"goi_ky/GOI_KY_{MA}.md")
    ctx.so.ghi(CXS.goi_ky(ctx), 0)
    dau = DX.dau_de_xuat(ctx.out, MA)
    assert CXS.goi_ky(ctx).loai == CXS.XONG
    ghi(G1={"design": "cohort"}, CONG_BO={"muc_tieu": "Q1"})
    assert CXS.goi_ky(ctx).loai == CXS.XONG and DX.dau_de_xuat(ctx.out, MA) == dau
    ghi(G1={"design": "rct"}, CONG_BO={"muc_tieu": "Q1"})
    assert CXS.goi_ky(ctx).loai == CXS.MAY and DX.dau_de_xuat(ctx.out, MA) != dau


@pytest.mark.parametrize("loai", [CXS.MAY, CXS.LOI])
def test_buoc_may_va_loi_khong_kem_nhac(ctx, loai):
    ctx.ghi("study_meta.json", {"gate_params": {}})
    assert CXS.nhac_cong_bo(ctx, CXS.Buoc("x", "G1", loai, "x")).nhac == []
    assert CXS.nhac_cong_bo(ctx, CXS.Buoc("x", "?", CXS.NGUOI, "x")).nhac == []


def test_khoa_het_cong_thi_chi_con_nhac_vong_tap_chi(ctx):
    """Từ 30/12/2026: khoá hết cổng chưa phải là xong bài. Còn nhắc đúng khâu của vòng tạp chí, không hỏi lại lộ trình;
    đề tài khai KHONG thì thôi nhắc."""
    ctx.ghi("study_meta.json", {"gate_params": {}})
    nhac = CXS.nhac_cong_bo(ctx, CXS.Buoc("x", "G10", CXS.XONG, "x")).nhac
    assert nhac and nhac[0].startswith("Vòng tạp chí, khâu 1/8") and not any("Lộ trình công bố" in x for x in nhac)
    ctx.ghi("study_meta.json", {"gate_params": {"CONG_BO": {"muc_tieu": "KHONG"}}})
    assert CXS.nhac_cong_bo(ctx, CXS.Buoc("x", "G10", CXS.XONG, "x")).nhac == []
