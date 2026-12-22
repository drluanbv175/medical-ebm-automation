"""Bốn chỗ đứt cuối của G8–G10 lộ ra khi diễn tập trọn chuỗi BTM và C1a (22/12/2026).

  1. Kinh phí chủ nhiệm tự túc ghi «–» ở đơn giá ⇒ cả bảng bị coi là trống, G10 hỏi lại kinh phí đã khai.
  2. Điểm đồng thuận/khác nhau của y văn không có nơi khai ⇒ G10-AUTO-09 chặn sau khi mọi chữ ký đã có. Nay agent soạn ở
     tệp riêng, máy kiểm nguồn, chuỗi đòi TRƯỚC bản thảo.
  3. Nguồn chỉ có DOI không bước nào của chuỗi kiểm rút bài (biên nhận A12 chỉ nhận PMID).
  4. G8 chặn «báo cáo kết quả chọn lọc» chỉ vì hai văn bản đóng ngoặc khác chỗ, và hỏi lại kết cục đã chốt ở G1.
Mọi ca chạy trong thư mục tạm, ngoại tuyến."""
from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)]

import chay_xuyen_suot as CXS  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import research_study_spec as RS  # noqa: E402
import test_chay_xuyen_suot_20261222 as TX  # noqa: E402

ST = "ZZ-Y-VAN"


def _ghi(p: Path, s) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


# ═══════════════════ 1. Kinh phí tự túc ═══════════════════
TU_TUC = {"nhom": "Trích hồ sơ", "so_luong": "Theo cỡ mẫu", "don_gia": "–", "thanh_tien": "Tự túc",
          "trang_thai": "Chủ nhiệm tự túc — ghi chú nội bộ"}


def test_khoan_tu_tuc_khong_don_gia_van_la_kinh_phi_da_khai():
    van = RS._kinh_phi_g1([TU_TUC, {**TU_TUC, "nhom": "In phiếu", "don_gia": "500 đ", "thanh_tien": "50.000 đ",
                                    "trang_thai": "Dự thảo"}])
    assert van.startswith("Trích hồ sơ: số lượng Theo cỡ mẫu, không lập đơn giá, Tự túc; In phiếu: số lượng")
    assert "ghi chú nội bộ" not in van


@pytest.mark.parametrize("doi", [{"don_gia": ""}, {"don_gia": None}, {"thanh_tien": "–"}, {"so_luong": ""},
                                 {"thanh_tien": "[CẦN CHỦ NHIỆM ẤN ĐỊNH]"}, {"don_gia": "[CẦN CHỦ NHIỆM ẤN ĐỊNH]"}])
def test_o_kinh_phi_trong_that_van_la_thieu(doi):
    assert RS._kinh_phi_g1([TU_TUC, {**TU_TUC, **doi}]) is None


# ═══════════════════ 2. Điểm đồng thuận và khác nhau của y văn ═══════════════════
T3 = {"sang_loc": [
          {"pmid": "11111111", "lien_quan": "truc_tiep", "thiet_ke_that": "Cắt ngang"},
          {"pmid": "22222222", "lien_quan": "gian_tiep", "thiet_ke_that": "Thuần tập"},
          {"pmid": "33333333", "lien_quan": "khong", "thiet_ke_that": "Cắt ngang"},
          {"pmid": "44444444", "lien_quan": "gian_tiep", "thiet_ke_that": "Tổng quan hệ thống + phân tích gộp"}],
      "nguon_bo_sung": [{"doi": "10.51298/VMJ.v1i1.1", "lien_quan": "truc_tiep", "thiet_ke_that": "Cắt ngang"}]}
DC = {"schema": GT.SCHEMA_DIEM_CHUNG, "nguoi_soan": "tong-quan-y-van", "ngay_soan": "2026-12-22",
      "dong_thuan": [{"y": "Xét nghiệm thận còn thiếu ở nhiều hệ thống.",
                      "nguon": ["pmid:11111111", "doi:10.51298/vmj.v1i1.1"]}],
      "bat_dong": [{"y": "Tỷ lệ khác nhau nhiều giữa các nước", "ly_giai": "do cách tính mẫu số",
                    "nguon": ["pmid:11111111", "pmid:22222222"]}]}


def _dc(**doi):
    return {**copy.deepcopy(DC), **doi}


def _muc(khoa, **doi):
    d = _dc()
    d[khoa][0].update(doi)
    return d


def test_diem_chung_dat():
    assert GT.kiem_diem_chung(DC, T3) == []
    assert GT.kiem_diem_chung(_muc("dong_thuan", nguon=["pmid:44444444"]), T3) == [], "một tổng quan gộp là đủ"
    assert GT.kiem_diem_chung(_dc(bat_dong=[], ly_do_khong_bat_dong="Các nguồn cùng chiều"), T3) == []


@pytest.mark.parametrize("du_lieu,ve", [
    ([], "không phải object"),
    (_dc(schema="khac"), "schema"),
    (_dc(nguoi_soan=""), "nguoi_soan"),
    (_dc(ngay_soan="2999-01-01"), "ngay_soan"),
    (_dc(dong_thuan="chuỗi"), "phải là danh sách"),
    (_dc(dong_thuan=[]), "ít nhất một ý"),
    (_dc(bat_dong=[]), "ly_do_khong_bat_dong"),
    (_dc(dong_thuan=["chuỗi"]), "thiếu «y»"),
    (_muc("dong_thuan", y=""), "thiếu «y»"),
    (_muc("dong_thuan", y="Chưa có nghiên cứu nào ở Việt Nam"), "khẳng định tuyệt đối"),
    (_muc("bat_dong", ly_giai=" "), "ly_giai"),
    (_muc("dong_thuan", nguon=["pmid:99999999", "pmid:11111111", "pmid:22222222"]), "chưa sàng ở tổng hợp G0-T3"),
    (_muc("dong_thuan", nguon=["pmid:33333333", "pmid:11111111", "pmid:22222222"]), "không liên quan"),
    (_muc("dong_thuan", nguon=["pmid:11111111"]), "ít nhất hai nguồn"),
    (_muc("dong_thuan", nguon=["pmid:11111111", "pmid:11111111"]), "ít nhất hai nguồn"),
    (_muc("dong_thuan", nguon="pmid:11111111"), "ít nhất hai nguồn"),
    (_muc("bat_dong", nguon=["pmid:44444444"]), "ít nhất hai nguồn"),
    (_muc("dong_thuan", y="Người bệnh sinh 01/02/1950 có xét nghiệm"), "dd/mm/yyyy"),
])
def test_diem_chung_sai_bi_bat(du_lieu, ve):
    loi = GT.kiem_diem_chung(du_lieu, T3)
    assert len([x for x in loi if ve in x]) == 1, loi


def test_diem_chung_chua_co_tong_hop_hoac_dan_bai_da_loai_hoac_ngoai_tltk():
    assert any("soạn tổng hợp trước" in x for x in GT.kiem_diem_chung(DC, None))
    assert any("đã bị loại" in x and "11111111" in x for x in GT.kiem_diem_chung(DC, T3, ["pmid:11111111"]))
    loi = GT.kiem_diem_chung(DC, T3, (), {"pmid:11111111", "doi:10.51298/vmj.v1i1.1"})
    assert len(loi) == 1 and "chưa có trong tài liệu tham khảo" in loi[0] and "22222222" in loi[0]


@pytest.fixture()
def out(tmp_path):
    o = tmp_path / "exports" / ST
    _ghi(o / "study_meta.json", {"gate_params": {}})
    _ghi(o / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", T3)
    _ghi(o / f"DIEM_CHUNG_Y_VAN_{ST}.json", DC)
    return o


CAU_DT = "Xét nghiệm thận còn thiếu ở nhiều hệ thống (PMID 11111111; doi:10.51298/vmj.v1i1.1)."
CAU_BD = "Tỷ lệ khác nhau nhiều giữa các nước — do cách tính mẫu số (PMID 11111111; PMID 22222222)."


def test_de_cuong_g10_lay_diem_chung_tu_tep_da_dat(out):
    moi, ng = QD.lop_phu({"gate_params": {}}, out, ST)
    assert (moi["literature_consensus"], moi["literature_disagreements"]) == (CAU_DT, CAU_BD)
    assert {"literature_consensus", "literature_disagreements"} <= set(ng)
    lit = RS.build_study_spec(ST, {}, moi)["literature"]
    assert (lit["consensus"], lit["disagreements"]) == (CAU_DT, CAU_BD)


@pytest.mark.parametrize("khai", [{"literature_consensus": "PI", "literature_disagreements": "PI"},
                                  {"literature": {"consensus": "PI", "disagreements": "PI"}},
                                  {"literature": {"consensus": "PI"}, "conflicting_evidence": "PI"}])
def test_loi_chu_nhiem_da_khai_khong_bi_de(out, khai):
    moi, ng = QD.lop_phu({"gate_params": {}, **khai}, out, ST)
    assert not {"literature_consensus", "literature_disagreements"} & set(ng)
    lit = RS.build_study_spec(ST, {}, moi)["literature"]
    assert (lit["consensus"], lit["disagreements"]) == ("PI", "PI")


def test_tep_chua_dat_thi_de_trong_va_noi_ro_viec(out):
    c = CXS.NguCanh(ST, exports=out.parent, so=CXS.SoBienNhan(out.parent / "so.json"))
    assert c.viec_diem_chung() == []
    assert {"11111111", "22222222"} <= set(c.pmid_can_kiem()), "nguồn của điểm chung phải qua kiểm trích dẫn"
    _ghi(out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md",
         "# A\n\nCâu [1].\n\n# TÀI LIỆU THAM KHẢO\n\n1. Tác giả A. Bài. PMID: 11111111\n")
    viec = c.viec_diem_chung()
    assert len(viec) == 2 and all("chưa có trong tài liệu tham khảo" in x for x in viec)
    assert "literature_consensus" not in QD.lop_phu({"gate_params": {}}, out, ST)[0]
    (out / f"DIEM_CHUNG_Y_VAN_{ST}.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    assert "không đọc được" in c.viec_diem_chung()[0]
    (out / f"DIEM_CHUNG_Y_VAN_{ST}.json").unlink()
    assert c.viec_diem_chung() == [f"chưa có DIEM_CHUNG_Y_VAN_{ST}.json"]
    _ghi(out / "study_meta.json", {"literature_consensus": "PI", "literature": {"disagreements": "PI"}})
    assert c.viec_diem_chung() == []


def test_danh_muc_la_moc_khi_chua_co_ban_nop(out):
    _ghi(out / f"DANH_MUC_TRICH_DAN_{ST}.json", {
        "schema": "de_tai/danh_muc_trich_dan/v1", "study": ST,
        "trich_dan": [{"id": "T1", "pmid": "11111111"}, {"id": "T2", "doi": "10.51298/vmj.v1i1.1"}],
        "loai_bo": [{"id": "T3", "pmid": "22222222", "ly_do": "lệch", "ngay": "2026-12-01"}]})
    loi = GT.diem_chung(out, ST)[1]
    assert len(loi) == 1 and "đã bị loại" in loi[0], "bài đã loại chỉ báo một lỗi, không báo thêm «ngoài TLTK»"


# ═══════════════════ 3. Chuỗi: đòi điểm chung trước bản thảo, kiểm rút bài nguồn chỉ có DOI ═══════════════════
@pytest.fixture()
def ctx(tmp_path):
    return TX.Ctx(tmp_path)


@pytest.mark.parametrize("gate,buoc", [("G7", CXS.buoc_g7), ("G10", CXS.buoc_g10)])
def test_chua_co_diem_chung_thi_giao_agent_truoc_khi_dung(ctx, gate, buoc):
    ctx.bang = TX._chuoi("G6" if gate == "G7" else "G9")
    ctx.thieu_y_van = ["chưa có tệp"]
    b = buoc(ctx, ctx.bang)
    assert (b.ma, b.loai) == (f"{gate}.diem_chung", CXS.AGENT) and "tong-quan-y-van" in b.viec
    assert b.chi_tiet[0].endswith(f"DIEM_CHUNG_Y_VAN_{TX.MA}.json") and "ly_giai" in b.chi_tiet[1]
    assert b.chi_tiet[2:] == ["chưa có tệp"]
    ctx.thieu_y_van = []
    assert buoc(ctx, ctx.bang).ma == f"{gate}.sinh"


def test_giay_nhac_som_diem_chung_ma_khong_chan_ky(ctx):
    TX._cho_ky_g2(ctx)
    ctx.ghi(f"goi_ky/GOI_KY_{TX.MA}.md", "gói")
    ctx.so.ghi(CXS.goi_ky(ctx), 0)
    ctx.thieu_y_van = ["chưa có tệp"]
    b = ctx.buoc()
    assert b.ma == "G2.ky" and any("điểm đồng thuận và khác nhau" in x for x in b.chi_tiet)
    ctx.thieu_y_van = []
    assert not any("điểm đồng thuận" in x for x in ctx.buoc().chi_tiet)


def _g10(ctx):
    ctx.bang = TX._chuoi("G9")
    ctx.ghi("G9_checkpoint.json", {})
    return ctx


@pytest.fixture()
def chi_g10(monkeypatch):
    """Vòng chạy chỉ xét khâu G10: bối cảnh giả không dựng dữ liệu, kết quả và bản thảo của các khâu trước."""
    monkeypatch.setattr(CXS, "KHAU", (CXS.buoc_g10,))


def test_g10_kiem_rut_bai_nguon_chi_co_doi_roi_moi_lap_goi(ctx, chi_g10):
    _g10(ctx)
    ctx.rut_bai = (["doi:10.1/a"], [], [])
    tep = f"KIEM_RUT_BAI_TRICH_DAN_{TX.MA}.json"

    def chay(lenh):
        ctx.da_goi.append(lenh)
        if lenh[0] == "kiem_rut_bai_trich_dan.py":
            ctx.ghi(tep, {"ket_qua": {}})
            ctx.rut_bai = ([], [], ["doi:10.1/a"])
            return 2, "1 mã chưa kết luận"
        ctx.ghi("G10_checkpoint.json", {})
        ctx.bang = TX._chuoi("G9", G10=TX._hang("G10", "READY", vi_tri="CHO_KY", hoan_thien={"ket_luan": "DAT_CHUAN"}))
        return 0, ""
    ctx.chay = chay
    b, da = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert [x["ma"] for x in da] == ["G10.rut_bai_theo_ma", "G10.sinh"]
    assert ctx.da_goi[0] == ["kiem_rut_bai_trich_dan.py", "--study", TX.MA, "--ghi"]
    assert b.cong == "G10" and b.loai == CXS.NGUOI
    assert any("chưa kết luận được" in x and "doi:10.1/a" in x for x in b.chi_tiet), "không biết ≠ chưa bị rút"
    # kết quả kiểm mới hơn gói ⇒ lắp lại gói
    ctx.ghi(tep, {"ket_qua": {"doi:10.1/a": {"status": "ok"}}})
    assert CXS.buoc_g10(ctx, ctx.bang).ma == "G10.sinh"


def test_sua_o_nguon_nao_thi_goi_g10_cung_duoc_lap_lai(ctx, monkeypatch, tmp_path):
    """Diễn tập BTM: agent bổ sung ở nguồn rồi chạy lại mà chuỗi vẫn báo «G10 chưa đạt chuẩn» trên gói cũ."""
    _g10(ctx)
    bo_lap = tmp_path / "bo_lap"
    for k in CXS.BO_LAP_G10:
        _ghi(bo_lap / k, "bản 1")
    monkeypatch.setattr(CXS, "TOOLS", bo_lap)
    meta = {"title": "T", "gate_params": {"G10": {}, "G9": {}}}
    monkeypatch.setattr(ctx, "meta", lambda: meta)

    def lap():
        b = CXS.buoc_g10(ctx, ctx.bang)
        assert b.ma == "G10.sinh"
        ctx.ghi("G10_checkpoint.json", {})
        ctx.bang = TX._chuoi("G9", G10=TX._hang("G10", "DRAFT", vi_tri="CHUA_DAT"))
        ctx.so.ghi(b, 0)
    lap()
    assert CXS.buoc_g10(ctx, ctx.bang).ma != "G10.sinh"
    assert {"KIEM_RUT_BAI_TRICH_DAN_{study}.json", "DIEM_CHUNG_Y_VAN_{study}.json",
            "DE_CUONG_NOP_HOI_DONG_{study}.md"} <= set(CXS.NGUON_G10)
    for k in CXS.NGUON_G10:
        ctx.ghi(k.format(study=TX.MA), "bản mới")
        lap()
    for k in CXS.BO_LAP_G10:
        _ghi(bo_lap / k, "bản 2")
        lap()
    meta["dissemination_plan"] = "Báo cáo tại hội nghị khoa học"
    lap()
    meta["gate_params"]["G9"] = {"n_authors": 3}  # khai của cổng khác đi qua G9_checkpoint, không tự làm lắp lại
    assert CXS.buoc_g10(ctx, ctx.bang).ma != "G10.sinh"


def test_kiem_rut_bai_hong_thi_dung_bao_loi_khong_di_tiep(ctx, chi_g10):
    _g10(ctx)
    ctx.rut_bai = (["doi:10.1/a"], [], [])
    ctx.chay = lambda lenh: (2, "mạng hỏng")
    b, _ = CXS.chay_chuoi(ctx, bao=lambda _x: None)
    assert (b.ma, b.loai) == ("G10.rut_bai_theo_ma", CXS.LOI)
    # lỗi được báo ngay ở lượt hỏng, không đợi lặp lại cùng một bước mới dừng
    buoc = CXS.buoc_g10(ctx, ctx.bang)
    assert CXS.sau_khi_chay(ctx, buoc, 2, "mạng hỏng").loai == CXS.LOI
    ctx.rut_bai = ([], [], [])
    assert CXS.sau_khi_chay(ctx, buoc, 3, "không đọc được đề tài").loai == CXS.LOI, "mã 3 không phải kết quả kiểm"
    assert CXS.sau_khi_chay(ctx, buoc, 2, "còn nguồn chưa kết luận") is None


def test_trich_dan_da_rut_giao_agent_truoc_khi_moi_ky_va_truoc_khi_lap_goi(ctx):
    ctx.rut_bai = ([], ["doi:10.1/rut"], [])
    b = CXS.buoc_g10(_g10(ctx), ctx.bang)
    assert (b.ma, b.loai, b.chi_tiet) == ("G10.trich_dan_xau", CXS.AGENT, ["doi:10.1/rut"])
    TX._cho_ky_g2(ctx)
    b = ctx.buoc()
    assert (b.ma, b.loai) == ("G2.trich_dan_xau", CXS.AGENT)


def test_so_trang_thai_ghi_du_moc_da_ky_truoc_khi_lap_goi_va_sau_chu_ky_cuoi(ctx, chi_g10):
    _g10(ctx)
    ctx.thieu_so = ["G2", "G4"]
    b = CXS.ke_tiep(ctx, ctx.bang)
    assert (b.ma, b.loai) == ("G10.so_trang_thai", CXS.MAY)
    assert b.lenh == ["clinical_checkpoint.py", "--noi-cong-da-ky", "--study", TX.MA]
    CXS.kiem_lenh_duoc_phep(b.lenh)
    ctx.thieu_so = []
    assert CXS.ke_tiep(ctx, ctx.bang).ma == "G10.sinh"
    ctx.bang = TX._chuoi("G10")
    ctx.thieu_so = ["G10"]
    assert CXS.ke_tiep(ctx, ctx.bang).ma == "G10.so_trang_thai"
    ctx.thieu_so = []
    assert CXS.ke_tiep(ctx, ctx.bang).loai == CXS.XONG


def test_so_phe_duyet_hong_thi_chay_buoc_may_de_neu_loi(tmp_path):
    o = tmp_path / "exports" / ST
    _ghi(o / "study_meta.json", {})
    c = CXS.NguCanh(ST, exports=o.parent, so=CXS.SoBienNhan(o.parent / "so.json"))
    assert c.cong_chua_ghi_so() == []
    (o / "approval_ledger.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    assert c.cong_chua_ghi_so() == ["?"]
    _ghi(o / "approval_ledger.json", [{"gate_id": "G2", "decision": "APPROVED", "reviewer_role": "PI"}])
    assert c.cong_chua_ghi_so() == ["G2"]


def test_phan_loai_tung_dinh_danh(tmp_path, monkeypatch):
    import kiem_rut_bai_trich_dan as KRB

    o = tmp_path / "exports" / ST
    _ghi(o / "study_meta.json", {})
    c = CXS.NguCanh(ST, exports=o.parent, so=CXS.SoBienNhan(o.parent / "so.json"))
    nguon = [("TLTK số 1", None, "10.1/sach"), ("TLTK số 2", None, "10.1/rut"), ("luận cứ G0", None, "10.1/rut-g0"),
             ("TLTK số 3", None, "10.1/moi"), ("TLTK số 4", "11111111", None), ("TLTK số 5", "22222222", None),
             ("TLTK số 6", None, "10.1/khong-thay"), ("TLTK số 7", None, "10.1/mat-mang")]
    monkeypatch.setattr(KRB, "thu_thap", lambda *_: [{"nguon": n, "pmid": p, "doi": d} for n, p, d in nguon])
    monkeypatch.setattr(c, "ket_qua_trich_dan", lambda: {"11111111": "sach", "22222222": "khong_biet"})
    so = {"doi:10.1/sach": "ok", "doi:10.1/rut": "retracted", "doi:10.1/rut-g0": "retracted",
          "doi:10.1/khong-thay": "unresolved", "doi:10.1/mat-mang": "unknown_fetch_error"}
    nay = datetime.now(timezone.utc)

    def dat(luc):
        _ghi(o / f"KIEM_RUT_BAI_TRICH_DAN_{ST}.json", {"schema": KRB.SCHEMA, "study": ST, "checked_at": luc,
                                                       "ket_qua": {k: {"status": v} for k, v in so.items()}})
    dat(nay.isoformat())
    assert c.rut_bai_theo_ma() == (["doi:10.1/moi", "pmid:22222222"], ["doi:10.1/rut"],
                                   ["doi:10.1/khong-thay", "doi:10.1/mat-mang"])
    for luc in ((nay - timedelta(hours=CXS.THU_LAI_RUT_BAI_GIO + 1)).isoformat(), "hỏng", (nay + timedelta(days=2)
                                                                                          ).isoformat()):
        dat(luc)
        chua, _, khong_ro = c.rut_bai_theo_ma()
        assert "doi:10.1/mat-mang" in chua and khong_ro == ["doi:10.1/khong-thay"], luc


# ═══════════════════ 4. G8: kết cục chính ═══════════════════
SAP = ("# SAP\n- **Kết cục chính:** Mức hài lòng chung, hỏi trực tiếp (biến SHL_TT), Phần 3 phiếu "
       "— trường dữ liệu `g1`\n")
BT = "## Phương pháp\nKết cục chính: Mức hài lòng chung, hỏi trực tiếp, Phần 3 phiếu, thang 1–5.\n"
KHAI = "Mức hài lòng chung, hỏi trực tiếp (biến SHL_TT, Phần 3 phiếu)"


def test_g8_khac_cho_dong_ngoac_khong_phai_doi_ket_cuc():
    st, bc = G8Q.primary_outcome_consistency(SAP, BT, KHAI)
    assert st == "PASS", bc
    for sai in (KHAI.replace("trực tiếp", "gián tiếp"), KHAI.replace("Phần 3", "Phần 2")):
        assert G8Q.primary_outcome_consistency(SAP, BT, sai)[0] == "BLOCK", sai


def _auto05(tmp_path, meta):
    o = tmp_path / "exports" / ST
    _ghi(o / f"G4_A5_SAP_FINAL_{ST}.md", SAP)
    _ghi(o / f"G7_A8_MANUSCRIPT_{ST}.md", BT)
    _ghi(o / "study_meta.json", meta)
    rep = G8Q.evaluate_study(ST, o, repo_root=tmp_path, write=False)
    return next(c for c in rep["automatic_criteria"] if c["id"] == "G8-AUTO-05")


def test_g8_lay_ket_cuc_da_chot_o_g1_khi_chua_khai_rieng(tmp_path):
    c = _auto05(tmp_path, {"gate_params": {"G1": {"primary_outcome": {"name": KHAI}}}})
    assert c["status"] == "PASS" and "lấy từ gate_params.G1" in c["evidence"]
    c = _auto05(tmp_path, {"gate_params": {"G1": {"primary_outcome": {"name": "Tử vong trong 30 ngày"}}}})
    assert c["status"] == "BLOCK", "G1 lệch SAP vẫn chặn"
    c = _auto05(tmp_path, {"gate_params": {"G1": {"primary_outcome": {"name": KHAI}},
                                           "G8": {"primary_outcome": "Tử vong trong 30 ngày"}}})
    assert c["status"] == "BLOCK" and "gate_params.G1" not in c["evidence"], "lời khai ở G8 thắng"
    assert _auto05(tmp_path, {"gate_params": {}})["status"] == "REVIEW"
