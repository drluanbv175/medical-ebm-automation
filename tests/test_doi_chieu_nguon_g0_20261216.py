"""Chốt NỘI DUNG G0 (16/12/2026) — `doi_chieu_nguon_g0` đối chiếu bảng sàng lọc G0 với bản ghi nguồn có câu neo.

Gốc: `so_khoa.py tan-suat` đo 16/12/2026 — 15/25 lần mở cổng của hai đề tài thật thuộc nhóm «lỗi nội dung lọt khoá»
(CAPA-20261214-01/-02). Fixture `tests/fixtures/doi_chieu_nguon_g0_lich_su.json` dựng lại đúng DẠNG các lỗi ấy bằng
nguồn giả và câu tự đặt (bản có lỗi: C1a v3, BTM v2; bản đã sửa: C1a v6, BTM v4), kèm bản ghi nguồn và câu neo — test
chứng minh chốt bắt ĐÚNG lỗi lịch sử theo đúng luật (N1 nhãn · N2 cách đo · N3a cỡ mẫu · N3b cặp số), không báo lệch
trên bản đã sửa, và «chưa đo được» không bao giờ là «khớp». Bảng thật nằm ở kho hồ sơ riêng;
`test_ban_luu_that_khi_co_du_lieu` đo trên chính nó.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import chuan_khoa as CK  # noqa: E402
import doi_chieu_nguon_g0 as D  # noqa: E402

_DOC_VAN_THAT = D._doc_van  # bộ đọc PDF/XML thật — fixture tự dùng thay bằng chữ thuần

sys.path.insert(0, str(ROOT / "tests"))
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402

FX = json.loads((ROOT / "tests" / "fixtures" / "doi_chieu_nguon_g0_lich_su.json").read_text(encoding="utf-8"))
C1A, BTM = "hai-long-benh-nhan-C1a-BVQY175", "btm-dtd2-ngoai-tru-BVQY175"


@pytest.fixture(autouse=True)
def _van_thuan(monkeypatch):
    """Toàn văn fixture là chữ thuần (XML tối giản / «PDF» là tệp chữ) — bộ đọc PDF thật có test riêng."""
    monkeypatch.setattr(D, "_doc_van", lambda p: re.sub(r"<[^>]+>", " ", Path(p).read_text(encoding="utf-8")))


def _ghi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _dung(tmp: Path, st: str, ban: str, *, ban_ghi=None, tom_tat=None, toan_van=None, hang=None) -> Path:
    e = FX["de_tai"][st]
    out = tmp / st
    bang = {n: [] for n in D.NHOM_BANG}
    for x in (hang if hang is not None else e["ban"][ban]).values():
        bang[x["nhom"]].append(x["hang"])
    _ghi(D.tep_bang(out, st), bang)
    _ghi(D.tep_so(out, st), {"schema": D.SCHEMA_SO, "study": st,
                             "ban_ghi": e["ban_ghi"] if ban_ghi is None else ban_ghi})
    _ghi(D.tep_tom_tat(out, st), {"schema": D.SCHEMA_TOM_TAT, "study": st,
                                  "ban": e["tom_tat"] if tom_tat is None else tom_tat})
    for k, van in (e["toan_van"] if toan_van is None else toan_van).items():
        if k.startswith("PMID "):
            p = out / "toan_van_oa" / f"PMID-{k[5:]}_PMCTEST.xml"
            noi = f"<article><body><p>{van}</p></body></article>"
        else:
            p = out / "toan_van_trong_nuoc" / f"DOI-{k[4:].replace('/', '_')}.pdf"
            noi = van
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(noi, encoding="utf-8", newline="\n")
    return out


def _lech(kq) -> set:
    return {(h["khoa"], x.split()[0]) for h in kq["hang"] for x in h["lech"]}


# ── lỗi lịch sử bị bắt ĐÚNG luật ──────────────────────────────────────────────────────────────────────────────────────
def test_c1a_ban_luu_v3_bat_dung_loi_capa_14_01_va_14_02(tmp_path):
    kq = D.doi_chieu(C1A, _dung(tmp_path, C1A, "v3"))
    assert kq["ket"] == D.KHONG_DAT and D.MA_THOAT[kq["ket"]] == 1
    assert _lech(kq) == {
        ("doi:10.52163/gia.v1i1.1", "N2"),   # «đo thời gian chờ trực tiếp, không từ mốc HIS» — toàn văn trích BAĐT
        ("PMID 90000002", "N1"), ("PMID 90000002", "N3a"),  # gian_tiep → truc_tiep; n = 80 trong khi nguồn 240
        ("PMID 90000001", "N1"),                 # gian_tiep → khong (khác khái niệm: lựa chọn nơi khám)
        ("PMID 90000003", "N1"),                 # khong_loc «khong» → gian_tiep (21/11 (3), CAPA-20261214-02)
    }
    n2 = [x for h in kq["hang"] for x in h["lech"] if x.startswith("N2")]
    assert {"do_truc_tiep", "khong_trich_ho_so"} == {re.search(r"«(\w+)»", x).group(1) for x in n2}


def test_btm_ban_luu_v2_bat_cap_so_ghep_sai_nhan_vien_va_khong_thuc_nghiem(tmp_path):
    kq = D.doi_chieu(BTM, _dung(tmp_path, BTM, "v2"))
    assert kq["ket"] == D.KHONG_DAT
    assert _lech(kq) == {("PMID 90000011", "N3b"),   # «24 nghiên cứu, hơn 12 triệu người»: số người là của 5 đoàn hệ
                         ("PMID 90000012", "N1"),    # khảo sát 950 nhân viên ⇒ khong (21/11 (4))
                         ("PMID 90000013", "N1")}    # tổng quan tường thuật ⇒ gian_tiep (21/11 (3))


@pytest.mark.parametrize("st,ban", [(C1A, "v6"), (BTM, "v4")])
def test_ban_da_sua_khong_lech_khong_bao_do_gia(tmp_path, st, ban):
    kq = D.doi_chieu(st, _dung(tmp_path, st, ban))
    assert kq["ket"] == D.DAT, [h for h in kq["hang"] if h["ket"] != D.KHOP]
    assert kq["so_lech"] == 0 and kq["so_chua_do"] == 0 and D.MA_THOAT[kq["ket"]] == 0


# ── «chưa đo được» không bao giờ là «khớp» ──────────────────────────────────────────────────────────────────────────
def test_nguon_khong_co_ban_ghi_la_chua_do(tmp_path):
    e = FX["de_tai"][C1A]
    bg = {k: v for k, v in e["ban_ghi"].items() if k != "PMID 90000001"}
    kq = D.doi_chieu(C1A, _dung(tmp_path, C1A, "v6", ban_ghi=bg))
    assert kq["ket"] == D.CHUA_DO_KET and D.MA_THOAT[kq["ket"]] == 2
    h = next(h for h in kq["hang"] if h["khoa"] == "PMID 90000001")
    assert h["ket"] == D.CHUA_DO and "chưa có bản ghi nguồn" in h["chua_do"][0]


def test_chua_co_so_ban_ghi_la_chua_do(tmp_path):
    out = _dung(tmp_path, C1A, "v6")
    D.tep_so(out, C1A).unlink()
    kq = D.doi_chieu(C1A, out)
    assert kq["ket"] == D.CHUA_DO_KET and any("chưa có sổ bản ghi nguồn" in x for x in kq["loi"])


def test_cau_neo_bia_khong_tim_thay_thi_khong_suy_nhan(tmp_path):
    e = FX["de_tai"][C1A]
    bg = json.loads(json.dumps(e["ban_ghi"]))
    for n in bg["PMID 90000001"]["neo"]:
        n["trich"] = n["trich"] + " câu bịa không có trong nguồn"
    kq = D.doi_chieu(C1A, _dung(tmp_path, C1A, "v3", ban_ghi=bg))
    h = next(h for h in kq["hang"] if h["khoa"] == "PMID 90000001")
    assert h["ket"] == D.CHUA_DO and not h["lech"]
    assert any("KHÔNG tìm thấy nguyên văn" in x for x in h["chua_do"])
    assert any("trường quyết định nhãn chưa có câu neo" in x for x in h["chua_do"])


def test_co_toan_van_duoc_phep_ma_chi_neo_tom_tat_la_chua_do(tmp_path):
    """CAPA-20261214-01: kho có toàn văn được phép đọc ⇒ phải có ≥ 1 câu neo toàn văn, tóm tắt không đủ."""
    e = FX["de_tai"][C1A]
    tv = dict(e["toan_van"], **{"PMID 90000003": "Full text of the article."})
    kq = D.doi_chieu(C1A, _dung(tmp_path, C1A, "v6", toan_van=tv))
    h = next(h for h in kq["hang"] if h["khoa"] == "PMID 90000003")
    assert h["ket"] == D.CHUA_DO and any("chưa có câu neo toàn văn" in x for x in h["chua_do"])


def test_tom_tat_bi_sua_tay_la_chua_do(tmp_path):
    e = FX["de_tai"][BTM]
    tt = json.loads(json.dumps(e["tom_tat"]))
    tt["PMID 90000013"]["abstract"] += " sửa tay"
    kq = D.doi_chieu(BTM, _dung(tmp_path, BTM, "v4", tom_tat=tt))
    assert kq["ket"] == D.CHUA_DO_KET and any("dấu băm" in x for x in kq["loi"])


def test_ban_ghi_sai_luoc_do_la_chua_do(tmp_path):
    e = FX["de_tai"][BTM]
    bg = json.loads(json.dumps(e["ban_ghi"]))
    bg["PMID 90000012"]["doi_tuong_do"] = "bac_si"
    kq = D.doi_chieu(BTM, _dung(tmp_path, BTM, "v2", ban_ghi=bg))
    h = next(h for h in kq["hang"] if h["khoa"] == "PMID 90000012")
    assert h["ket"] == D.CHUA_DO and not h["lech"]


def test_o_khang_dinh_so_ma_ban_ghi_khong_co_so_la_chua_do(tmp_path):
    e = FX["de_tai"][BTM]
    bg = json.loads(json.dumps(e["ban_ghi"]))
    bg["PMID 90000011"]["cap_so"] = []
    kq = D.doi_chieu(BTM, _dung(tmp_path, BTM, "v2", ban_ghi=bg))
    h = next(h for h in kq["hang"] if h["khoa"] == "PMID 90000011")
    assert h["ket"] == D.CHUA_DO and any("cap_so" in x for x in h["chua_do"])


# ── luật suy nhãn và khẳng định trong ô ─────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("rec,nhan", [
    ({"doi_tuong_do": "nhan_vien", "khai_niem": "chinh", "quan_the": "cung", "thuc_nghiem": True}, "khong"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "khac", "quan_the": "cung", "thuc_nghiem": True}, "khong"),
    ({"doi_tuong_do": "khac", "khai_niem": "khac", "quan_the": "cung", "thuc_nghiem": False}, "khong"),
    ({"doi_tuong_do": "khac", "khai_niem": "khoang_trong", "quan_the": "cung", "thuc_nghiem": False}, "gian_tiep"),
    ({"doi_tuong_do": "khac", "khai_niem": "chinh", "quan_the": "cung", "thuc_nghiem": False}, "gian_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "hep_hon", "quan_the": "cung", "thuc_nghiem": True}, "gian_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "khac_thao_tac", "quan_the": "cung", "thuc_nghiem": True},
     "gian_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "gan", "quan_the": "cung", "thuc_nghiem": True}, "gian_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "chinh", "quan_the": "cung", "thuc_nghiem": True}, "truc_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "phu", "quan_the": "rong_co_so_rieng", "thuc_nghiem": True},
     "truc_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "chinh", "quan_the": "rong_khong_so_rieng", "thuc_nghiem": True},
     "gian_tiep"),
    ({"doi_tuong_do": "nguoi_benh", "khai_niem": "khai_niem_chinh", "quan_the": "con", "thuc_nghiem": True},
     "gian_tiep"),
])
def test_suy_nhan_theo_thang_18_11_va_21_11(rec, nhan):
    assert D.suy_lien_quan(rec)[0] == nhan


def test_phan_trich_trong_o_khong_tinh_la_khang_dinh_cach_do():
    o = "Tóm tắt bài ghi «đo thời gian chờ trực tiếp»; nghiên cứu trích từ hệ thống bệnh án điện tử"
    assert D.khang_dinh_cach_do(o) == ["trich_ho_so"]
    assert "do_truc_tiep" in D.khang_dinh_cach_do("đo thời gian chờ khám trực tiếp bằng bấm giờ")
    assert D.khang_dinh_cach_do("phỏng vấn trực tiếp người bệnh") == []


def test_doc_so_va_cap_so():
    assert D.so_n("n = 1.236 nhân viên; n=300") == [1236, 300]
    assert [(k, n) for k, n, _ in D.cap_so_o("30 nghiên cứu, hơn 29 triệu người")] == [(30, 29_000_000.0)]


def test_khung_lap_ban_ghi_mu_khong_lo_nhan_bang(tmp_path):
    """Bản ghi phải lập MÙ với nhãn/ô bảng — khung chỉ cho nhóm + tiêu đề."""
    e = FX["de_tai"][C1A]
    out = _dung(tmp_path, C1A, "v3", ban_ghi={})
    kh = D.khung(C1A, out)["khung"]
    assert set(kh) == set(e["ban"]["v3"])
    for x in kh.values():
        assert set(x["_hang"]) == {"nhom", "tieu_de"}


# ── nối vào đường khoá ──────────────────────────────────────────────────────────────────────────────────────────────
def test_muc_chan_chi_ap_dung_g0_co_bang(tmp_path):
    out = _dung(tmp_path, C1A, "v3")
    assert D.muc_chan(C1A, "G1", out) == ([], [])
    assert D.muc_chan(C1A, "G0", tmp_path / "khong_co") == ([], [])
    chan, chua = D.muc_chan(C1A, "G0", out)
    # 6 mục: N1 ×3 (90000001 · 90000002 · 90000003), N3a 90000002, N2 ×2 trên bài có DOI (hai khẳng định cách đo).
    assert len(chan) == 6 and all(x.split()[0] in ("N1", "N2", "N3a", "N3b") for x in chan)
    chan, _ = D.muc_chan(C1A, "G0", out, toi_da=2)
    assert len(chan) == 3 and "và 4 mục lệch nữa" in chan[-1]


def _nguon_xanh(doi_chieu_nguon):
    """Mọi trục khác ĐẠT (khuôn của tests/test_chuan_khoa_20261203.py) — chỉ móc nội dung G0 thay đổi."""
    return {"ba_truc": lambda s, g, o: NT5.tk_dat(g), "ma_tran": lambda s, o: {"o": {}},
            "thong_so": lambda s, o: [], "trich_dan": lambda o, s, g, m: CK._truc(),
            "kiem_may": lambda s, g, o: ([], []), "doi_chieu_nguon": doi_chieu_nguon}


def test_chuan_khoa_gop_lech_noi_dung_g0_vao_truc_trich_dan(tmp_path):
    out = _dung(tmp_path, C1A, "v3")
    td = CK.gop_doi_chieu_nguon(CK._truc(), *D.muc_chan(C1A, "G0", out))
    assert td["ket"] == CK.CHUA_DAT and all(x.startswith("nội dung G0: N") for x in td["do"])
    td = CK.gop_doi_chieu_nguon(CK._truc(), [], ["PMID 1 (sang_loc): chưa có bản ghi nguồn"])
    assert td["ket"] == CK.CHUA_DO
    td = CK.gop_doi_chieu_nguon(CK._truc(), loi="ValueError: hỏng")
    assert td["ket"] == CK.CHUA_DO and "không đo được" in td["chua_do"][0]
    td0 = CK._truc(ghi_chu=["x"])
    assert CK.gop_doi_chieu_nguon(td0) is td0


def test_danh_gia_khau_g0_goi_moc_doi_chieu_nguon(tmp_path):
    goi = []

    def moc(study, gate, out_dir):
        goi.append(gate)
        return (["N1 PMID 1 (sang_loc): lệch"], []) if gate == "G0" else ([], [])

    bd = CK.BoDem(_nguon_xanh(moc))
    kq = CK.danh_gia(C1A, "G0", tmp_path, bo_dem=bd)
    assert goi == ["G0"]
    assert kq["truc"]["trich_dan"]["ket"] == CK.CHUA_DAT
    assert any("nội dung G0: N1 PMID 1" in x for x in kq["truc"]["trich_dan"]["do"])
    kq1 = CK.danh_gia(C1A, "G1", tmp_path, bo_dem=bd)
    assert not any("nội dung G0" in x for x in kq1["truc"]["trich_dan"]["do"] + kq1["truc"]["trich_dan"]["chua_do"])


def test_danh_gia_moc_hong_la_chua_do_khong_phai_dat(tmp_path):
    def moc(study, gate, out_dir):
        raise ValueError("sổ hỏng")

    kq = CK.danh_gia(C1A, "G0", tmp_path, bo_dem=CK.BoDem(_nguon_xanh(moc)))
    assert kq["truc"]["trich_dan"]["ket"] == CK.CHUA_DO
    assert any("nội dung G0: không đo được" in x for x in kq["truc"]["trich_dan"]["chua_do"])


def test_moc_that_duoc_dang_ky_trong_nguon_that():
    assert CK.nguon_that()["doi_chieu_nguon"] is CK._doi_chieu_nguon_that


# ── bản lưu thật (chỉ khi cây có dữ liệu đề tài — dữ liệu nằm ngoài git) ─────────────────────────────────────────────
# Số đo 16/12/2026 với sổ bản ghi PHỦ ĐỦ (C1a 57 · BTM 84 nguồn). Bản hiện hành C1a v6 còn 6 lệch nhãn
# (5 nguồn khác nước ghi «gián tiếp» trái thang 18/11 «khác nước VẪN là trực tiếp»; 1 nguồn SERVQUAL ghi «trực tiếp»
# trái ví dụ 18/11); BTM v4 còn 2 lệch + 2 chưa đo — trình bác sĩ trong gói TQ-11
# `GOI-QUYET-DINH-DOT-CHUAN-HIEU-LUC-TIEN-CUU_20261216`; máy KHÔNG sửa bảng đã khoá. Đổi số ở đây chỉ khi bản ghi/bảng
# đổi có chủ đích (CAPA), không nới để test xanh.
# Đổi số 16/12/2026 tối theo CAPA-20261216-01 (bản ghi sửa có chủ đích, theo lời bác sĩ «Duyệt theo đề xuất» và
# «Duyệt cả hai»): C1a mọi bản −1 — bản ghi PMID 40295132 quan_the → rong_khong_so_rieng nên suy «gián tiếp», khớp nhãn
# các bảng cũ; BTM mọi bản +1 — doi:10.59354/ydth175.2023.227 đọc toàn văn nên bản ghi suy «gián tiếp», các bảng cũ ghi
# «không» (trước là chưa đo), còn ADA 41358900 nay đo được và khớp. Bản khoá mới (C1a v7 · BTM v5) 0 lệch.
# Đổi số lần hai 16/12/2026 theo CAPA-20261216-01 mục 28 (bác sĩ «Duyệt mục 28»): bản ghi doi:10.51298/vmj.v540i1.10302
# quan_the cung → con theo tiêu chuẩn chọn/loại trừ toàn văn (chỉ nhận người có ≥ 1 chỉ định cận lâm sàng) nên suy
# «gián tiếp»; các bảng C1a v1–v7 đều ghi «trực tiếp» ⇒ mọi bản +1. Bản khoá mới C1a v8 0 lệch. BTM không đổi.
@pytest.mark.parametrize("st,ban,so_lech", [(C1A, "v1", 15), (C1A, "v2", 15), (C1A, "v3", 15), (C1A, "v4", 10),
                                            (C1A, "v5", 9), (C1A, "v6", 6), (C1A, "v7", 1), (C1A, "v8", 0),
                                            (BTM, "v1", 24), (BTM, "v2", 24), (BTM, "v3", 12), (BTM, "v4", 3),
                                            (BTM, "v5", 0)])
def test_ban_luu_that_khi_co_du_lieu(monkeypatch, st, ban, so_lech):
    out = ROOT / "exports" / st
    if not D.tep_bang(out, st, ban).exists() or not D.tep_so(out, st).exists():
        pytest.skip("cây này không có bản lưu QMS của đề tài thật (dữ liệu ngoài git)")
    monkeypatch.setattr(D, "_doc_van", _doc_van_that)  # bỏ bộ đọc chữ thuần của fixture — đọc PDF/XML thật
    kq = D.doi_chieu(st, out, ban_luu=ban)
    assert kq["so_lech"] == so_lech


def _doc_van_that(p):
    return _DOC_VAN_THAT(p)


def test_loi_doc_so_lam_chua_do_du_moi_hang_khop(tmp_path):
    """Sổ tóm tắt hỏng (mục không ai neo) trong khi mọi dòng còn lại khớp ⇒ vẫn ⚪ ở kết luận, không «đạt»."""
    e = FX["de_tai"][BTM]
    giu = ("PMID 90000011", "PMID 90000012")  # hai nguồn chỉ neo toàn văn
    hang = {k: v for k, v in e["ban"]["v4"].items() if k in giu}
    tt = json.loads(json.dumps(e["tom_tat"]))
    tt["PMID 90000013"]["abstract"] += " sửa tay"
    kq = D.doi_chieu(BTM, _dung(tmp_path, BTM, "v4", hang=hang, tom_tat=tt,
                                ban_ghi={k: e["ban_ghi"][k] for k in giu}))
    assert all(h["ket"] == D.KHOP for h in kq["hang"]) and kq["loi"]
    assert kq["ket"] == D.CHUA_DO_KET


def test_lay_tom_tat_nhan_bai_khong_tom_tat_nhung_tu_choi_ban_ghi_rong(tmp_path):
    """Xã luận (không tóm tắt) vẫn lưu tiêu đề + loại bài; bản ghi không tiêu đề lẫn tóm tắt hay chưa resolved ⇒ lỗi."""
    st = "de-tai-thu"
    so = tmp_path / st / "nguon_g0" / f"BAN_GHI_NGUON_G0_{st}.json"
    so.parent.mkdir(parents=True)
    neo = [{"nguon": "tom_tat", "trich": "Editorial ve thoi gian cho kham", "ung_ho": ["thuc_nghiem"]}]
    ban = {f"PMID {k}": {"thuc_nghiem": False, "doi_tuong_do": "khac", "khai_niem": "khac", "quan_the": "con",
                         "neo": neo} for k in ("1", "2", "3")}
    so.write_text(json.dumps({"schema": "g0/ban_ghi_nguon/v1", "study": st, "ban_ghi": ban}),
                  encoding="utf-8", newline="\n")

    def lay(ds):
        return {"1": {"status": "resolved", "title": "Editorial ve thoi gian cho kham", "abstract": "",
                      "publication_types": ["Editorial"]},
                "2": {"status": "resolved", "title": "", "abstract": ""},
                "3": {"status": "not_found", "reason": "khong co"}}

    kq = D.lay_tom_tat(st, tmp_path / st, ghi=True, lay=lay)
    assert kq["da_ghi"] is True
    assert sorted(x.split(":")[0] for x in kq["loi"]) == ["PMID 2", "PMID 3"]
    luu = json.loads((tmp_path / st / "nguon_g0" / f"TOM_TAT_NGUON_G0_{st}.json").read_text(encoding="utf-8"))["ban"]
    assert set(luu) == {"PMID 1"} and luu["PMID 1"]["abstract"] == ""
    assert luu["PMID 1"]["sha256"] == hashlib.sha256(D.van_tom_tat(luu["PMID 1"]).encode("utf-8")).hexdigest()


def test_tu_khai_cua_bai_bao_khong_phai_tu_bao_cao():
    """Dương tính giả 16/12/2026 (BTM PMID 39487060): «mà bài tự khai» là lời của bài báo, không phải cách đo."""
    assert D.khang_dinh_cach_do("tính lại theo đúng cách tính trên nhóm mẹ mà bài tự khai") == []
    assert D.khang_dinh_cach_do("người bệnh tự khai số lần tái khám") == ["tu_bao_cao"]
    assert D.khang_dinh_cach_do("bộ câu hỏi tự khai báo") == ["tu_bao_cao"]
    assert D.khang_dinh_cach_do("phiếu tự điền") == ["tu_bao_cao"]


def test_tro_giup_toan_van_khop_mo_dun_api(tmp_path):
    """Bản đọc ngoại tuyến (không kéo `anthropic` vào chuỗi cổng) phải khớp quy ước kho của hai mô-đun API."""
    import kiem_tong_quan_g0_api as KG
    import kiem_trich_dan_toan_van as KTV

    oa, tltk, tn = tmp_path / "toan_van_oa", tmp_path / "toan_van_tltk", tmp_path / "toan_van_trong_nuoc"
    for d in (oa, tltk, tn):
        d.mkdir()
    xml = ('<article><front><article-title>Waiting time</article-title></front><body><sec><title>Methods</title>'
           '<p>We  measured\n waiting time.</p><p>We  measured\n waiting time.</p><table><tr><td>n = 120</td></tr>'
           '</table></sec></body></article>')
    (oa / "PMID-111_PMC9.xml").write_text(xml, encoding="utf-8", newline="\n")
    (oa / "PMID-222_PMC8.xml").write_text("<article><p>", encoding="utf-8", newline="\n")  # XML hỏng
    (tltk / "PMID-111.pdf").write_bytes(b"%PDF-1.4 rong")
    (tltk / "DOI-10.1234_abc_UPW.pdf").write_bytes(b"%PDF-1.4 rong")
    (tltk / "DOI-10.1234_abc.pdf").write_bytes(b"%PDF-1.4 rong")  # cùng DOI ⇒ ghim thứ tự Unpaywall trước
    (tn / "DOI-10.51298_vmj.v1.pdf").write_bytes(b"%PDF-1.4 rong")
    ca = (("PMID 111", "111", None), ("PMID 222", "222", None), ("doi:10.1234/ABC", None, "10.1234/ABC"),
          ("doi:10.51298/vmj.v1", None, "10.51298/vmj.v1"), ("PMID 999", "999", None))
    for khoa, pmid, doi in ca:
        assert D._tep_toan_van(tmp_path, khoa) == KG.tep_toan_van(tmp_path, pmid, doi), khoa
    for tep in sorted(tmp_path.rglob("*.*")):
        assert _DOC_VAN_THAT(tep) == KG._doc_toan_van(tep), tep.name
    assert _DOC_VAN_THAT(oa / "PMID-111_PMC9.xml").splitlines() == [
        "Waiting time", "Methods", "We measured waiting time.", "n = 120"]
    for doi in (None, "", "10.51298/vmj.v1", "10.51298_vmj.v1", "11.2/x", "10.123/x", "  10.1016/J.X "):
        assert D._tien_to_doi(doi) == KTV.tien_to_doi(doi), doi
    assert D._tien_to_trong_nuoc() == KTV.tien_to_trong_nuoc()
    assert D.TEP_TAP_CHI_TRONG_NUOC == KTV.TEP_TAP_CHI_TRONG_NUOC
    assert D.THU_MUC_PDF == KG.THU_MUC_PDF


def test_chot_noi_dung_g0_khong_keo_thu_vien_api_vao_chuoi_cong():
    """Chốt chạy trong `chuan_khoa.nguon_that` ⇒ thư viện bắc cầu phải nằm trong THU_VIEN_CHUOI_CONG."""
    import moi_truong_venv as MV

    ngoai = MV.thu_vien_cua_script(Path(D.__file__)) - set(MV.THU_VIEN_CHUOI_CONG)
    assert not ngoai, sorted(ngoai)

