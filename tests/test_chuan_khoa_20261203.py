"""CHUẨN KHOÁ 4 TRỤC + KIỂM TOÁN MỌI KHOÁ HIỆN CÓ (03/12/2026 — bước 1 của bốn bước bác sĩ duyệt).

Nguyên văn bác sĩ: «làm theo thứ tự 1 → 2 → 3 → 4 các bước chưa» — bước 1: kiểm toán lại MỘT lần tất cả khoá hiện có của
hai đề tài theo ĐỦ chuẩn (toàn văn, rút bài, ma trận 8 nguyên tắc, sổ rủi ro, nhất quán xuyên cổng).

Lỗi có thật dẫn tới công cụ: BTM G1 khoá 02/12 khi ô TN-QC-10 (sổ rủi ro thiếu khâu phân tích) đã ⚪ từ 01/12; chuẩn
trích dẫn chỉ đo ở G10-AUTO-12 nên C1a đổi TLTK 03/12 chạm G0/G1/G3 đã khoá. Kiểm toán thật lần đầu còn lộ hai lỗi của
chính công cụ, giữ thành ca dưới đây: (1) lý do «CAPA … còn mở» của CAPA khâu TRƯỚC làm khoá khâu sau báo 🔴 giả;
(2) alpha mới ghi ở G3 («chưa đủ nơi để so») chặn G3 thay vì giao cho khâu kế tiếp G4; (3) đề tài mọi khâu đang mở mà
kết luận «DAT».

Fixture tự dựng, ngoại tuyến; nguồn đo tiêm vào — không đọc/ghi exports thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import chuan_khoa as CK  # noqa: E402
import governor_nghien_cuu as GOV  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402

ST = "de-tai-chuan-khoa"


# ───────────────────────────────────────────────────────────────────────────── ánh xạ phép đo → khâu
def test_khau_cua_phep_do_theo_ma_cong_va_bang_rieng():
    assert CK.khau_cua_phep_do("G3-AUTO-01", "tongquan") == "G3"  # mã cổng thắng phần đề cương
    assert CK.khau_cua_phep_do("G10-AUTO-12", "tltk") == "G10"
    assert CK.khau_cua_phep_do("TN-QC-10", "sap") == "G1"  # sổ rủi ro thuộc G1 dù hiển thị ở phần SAP
    assert CK.khau_cua_phep_do("TN-DD-04", "cauhoi") == "G2"  # điều kiện đạo đức khép ở G2
    assert CK.khau_cua_phep_do("HDKH:K3", "thietke") == "G10"
    assert CK.khau_cua_phep_do("NQ:alpha", "sap") is None  # trục nhất quán đo, không đếm hai lần
    assert CK.khau_cua_phep_do("DC-SO-LIEU", "tongquan") == "G0"  # theo phần đề cương
    assert CK.khau_cua_phep_do("DC-X", "phan-la") is None


def test_bang_phep_do_khong_lech_governor():
    """Ba mã chung với governor phải cùng khâu — lệch ⇒ governor xếp ⏳ một ô mà chuẩn khoá chặn ở khâu khác."""
    for ma, g in GOV._MT_KHAU.items():
        assert CK.KHAU_PHEP_DO.get(ma) == g, ma


def test_moi_phan_de_cuong_co_khau():
    import skill_standards as SS

    thieu = [k for k in SS.DE_CUONG_SECTION_KEYS if k not in CK.KHAU_CUA_PHAN]
    assert thieu == []
    assert set(CK.KHAU_CUA_PHAN.values()) <= set(Q.CONG)


# ───────────────────────────────────────────────────────────────────────────── trục 1: ba trục cổng
def test_ba_truc_bo_dung_ly_do_capa_cua_chinh_khau():
    tk = {"trang_thai": "BI_CHAN", "ly_do_chan": ["CAPA CAPA-1 (G1) còn mở"], "_ket_trach": "DAT_TIEU_CHI"}
    assert CK.truc_ba_truc(tk, "G1", "CAPA-1")["ket"] == CK.DAT
    # không truyền capa_mo (khoá MỚI) ⇒ vẫn chặn
    assert CK.truc_ba_truc(tk, "G1", None)["ket"] == CK.CHUA_DAT


def test_ba_truc_capa_khau_khac_chi_la_ghi_chu_khi_kiem_toan():
    """Lỗi thật 03/12: BTM G3 báo 🔴 vì CAPA của G1 còn mở."""
    tk = {"trang_thai": "BI_CHAN", "ly_do_chan": ["CAPA CAPA-9 (G1) còn mở — khâu trước đang sửa"],
          "_ket_trach": "DAT_TIEU_CHI"}
    kq = CK.truc_ba_truc(tk, "G3", None, ("CAPA-9",))
    assert kq["ket"] == CK.DAT
    assert kq["ghi_chu"] and kq["ghi_chu"][0].startswith("chờ khâu khác khoá lại")
    assert CK.truc_ba_truc(tk, "G3", None)["ket"] == CK.CHUA_DAT  # khoá mới ⇒ P-04 thứ tự vẫn chặn


def test_ba_truc_chua_do_va_nguoi_chua_ky():
    tk = {"trang_thai": "BI_CHAN", "ly_do_chan": ["TN-X: chưa đo được — thiếu tệp"], "_ket_trach": "DAT_TIEU_CHI"}
    assert CK.truc_ba_truc(tk, "G2", None)["ket"] == CK.CHUA_DO
    tk = {"trang_thai": "DUOC_TRINH", "ly_do_chan": [], "_ket_trach": "AGENT_XONG_CHO_NGUOI",
          "viec_cua_nguoi": [{"id": "G0-HUMAN-07", "vai": "PI"}]}
    kq = CK.truc_ba_truc(tk, "G0", None)
    assert kq["ket"] == CK.CHUA_DAT and "G0-HUMAN-07 [PI]" in kq["do"][0]
    assert CK.truc_ba_truc({"trang_thai": "KHONG_DO_DUOC"}, "G0", None)["ket"] == CK.CHUA_DO
    assert CK.truc_ba_truc({"trang_thai": "BAC_SI_CHO_QUA", "quyet_dinh_bac_si": {"luc": "t"}}, "G0", None)["ket"] \
        == CK.DAT
    assert CK.truc_ba_truc({"trang_thai": "LA"}, "G0", None)["ket"] == CK.CHUA_DO  # không xác định ⇒ không bao giờ xanh
    assert CK.truc_ba_truc("hong", "G0", None)["ket"] == CK.CHUA_DO


# ───────────────────────────────────────────────────────────────────────────── trục 2: ma trận
def _mt(*o):
    bang: dict = {}
    for phan, nt, ma, tt in o:
        bang.setdefault(phan, {}).setdefault(nt, {"phep_do": []})["phep_do"].append(
            {"ma": ma, "trang_thai": tt, "chi_tiet": [f"ct {ma}"]})
    return {"o": bang}


def test_ma_tran_chi_lay_o_cua_khau():
    """Lỗi thật: BTM G1 khoá khi TN-QC-10 (hiển thị ở phần sap/sailech) đã ⚪."""
    mt = _mt(("sap", "qc", "TN-QC-10", "chua_do"), ("sap", "kh", "G4-AUTO-02", "do"),
             ("bienso", "kh", "DC-B", "dat"), ("sap", "qc", "NQ:alpha", "do"))
    g1 = CK.truc_ma_tran(mt, "G1")
    assert g1["ket"] == CK.CHUA_DO and g1["chua_do"][0].startswith("TN-QC-10 [sap×qc]")
    assert CK.truc_ma_tran(mt, "G4")["ket"] == CK.CHUA_DAT
    assert CK.truc_ma_tran(mt, "G3")["ket"] == CK.DAT  # ô đạt + NQ không đếm
    assert CK.truc_ma_tran({"o": "x"}, "G1")["ket"] == CK.CHUA_DO


# ───────────────────────────────────────────────────────────────────────────── trục 3: nhất quán
def _ts(ma, muc, cong, tn=()):
    return {"ma": ma, "ten": ma, "muc": muc, "nguon": [{"cong": g, "noi": f"n{g}"} for g in cong],
            "cong_trach_nhiem": list(tn)}


def test_chu_thong_so_lech_la_khau_muon_nhat():
    assert CK.khau_chu_thong_so(_ts("n", "lech_cung", ["G3", "G2", "G4"])) == "G4"


def test_chu_thong_so_chua_du_la_khau_ke_tiep():
    """Lỗi thật: alpha chỉ ghi ở G3 chặn chính G3; đúng là G4 (khâu sau chưa ghi) phải xử lý."""
    ts = _ts("alpha", "chua_du", ["G3"], ["G3", "G4"])
    assert CK.khau_chu_thong_so(ts) == "G4"
    assert CK.truc_nhat_quan([ts], "G3")["ket"] == CK.DAT
    assert CK.truc_nhat_quan([ts], "G4")["ket"] == CK.CHUA_DO
    assert CK.khau_chu_thong_so(_ts("a", "chua_du", ["G4"], ["G3", "G4"])) == "G4"  # không còn khâu sau


def test_nhat_quan_lech_do_va_khop_bo_qua():
    ds = [_ts("n", "lech_cung", ["G2", "G3"]), _ts("k", "khop", ["G3"]), _ts("c", "can_xem", ["G3"])]
    kq = CK.truc_nhat_quan(ds, "G3")
    assert kq["ket"] == CK.CHUA_DAT and len(kq["do"]) == 1 and len(kq["chua_do"]) == 1
    assert CK.truc_nhat_quan(ds, "G2")["ket"] == CK.DAT
    assert CK.truc_nhat_quan("x", "G2")["ket"] == CK.CHUA_DO


# ───────────────────────────────────────────────────────────────────────────── danh_gia với nguồn tiêm
def _nguon(tk=None, mt=None, ts=None, td=None, loi=None):
    def ba(study, gate, out):
        if loi == "ba_truc":
            raise RuntimeError("hỏng")
        # Kết quả trình ký đủ dữ kiện (màu nguyên tắc + trạng thái tiêu chí) — trục nam_truc đọc chúng.
        return (tk or {}).get(gate) or NT5.tk_dat(gate)

    def ma(study, out):
        if loi == "ma_tran":
            raise RuntimeError("hỏng ma trận")
        return mt or {"o": {}}

    def th(study, out):
        return ts or []

    def tr(out, study, gate, meta):
        return (td or {}).get(gate) or CK._truc()

    return {"ba_truc": ba, "ma_tran": ma, "thong_so": th, "trich_dan": tr}


def test_danh_gia_dat_khi_moi_truc_dat(tmp_path):
    kq = CK.danh_gia(ST, "G1", tmp_path, bo_dem=CK.BoDem(_nguon()))
    assert kq["ket"] == CK.DAT and CK.ma_thoat(kq["ket"]) == 0
    assert set(kq["truc"]) == set(CK.TRUC)


def test_danh_gia_mot_o_chua_do_la_khong_khoa(tmp_path):
    kq = CK.danh_gia(ST, "G1", tmp_path, bo_dem=CK.BoDem(_nguon(mt=_mt(("sap", "qc", "TN-QC-10", "chua_do")))))
    assert kq["ket"] == CK.CHUA_DO and CK.ma_thoat(kq["ket"]) == 2
    assert kq["chua_do"][0].startswith("[ma_tran] TN-QC-10")


def test_danh_gia_trich_dan_do_thang_chua_do(tmp_path):
    td = {"G0": CK._truc(["34445940: đã bị LOẠI"], ["x: rút bài — chưa kiểm"])}
    kq = CK.danh_gia(ST, "G0", tmp_path, bo_dem=CK.BoDem(_nguon(td=td)))
    assert kq["ket"] == CK.CHUA_DAT and CK.ma_thoat(kq["ket"]) == 1


def test_phep_do_hong_la_chua_do_khong_bao_gio_xanh(tmp_path):
    for loi in ("ba_truc", "ma_tran"):
        kq = CK.danh_gia(ST, "G2", tmp_path, bo_dem=CK.BoDem(_nguon(loi=loi)))
        assert kq["ket"] == CK.CHUA_DO, loi


def test_danh_gia_cong_la(tmp_path):
    with pytest.raises(ValueError):
        CK.danh_gia(ST, "G11", tmp_path)


def test_bam_doi_khi_ly_do_doi(tmp_path):
    a = CK.danh_gia(ST, "G1", tmp_path, bo_dem=CK.BoDem(_nguon(mt=_mt(("sap", "qc", "TN-QC-10", "chua_do")))))
    b = CK.danh_gia(ST, "G1", tmp_path, bo_dem=CK.BoDem(_nguon(mt=_mt(("sap", "qc", "TN-QC-10", "do")))))
    assert a["bam"] != b["bam"]


# ───────────────────────────────────────────────────────────────────────────── trục 4: trích dẫn (luật thật, fixture)
def _de_tai_trich_dan(goc: Path, van_ban: str) -> Path:
    out = goc / "exports" / ST
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G0": {"pico": van_ban}}}, ensure_ascii=False),
                                         encoding="utf-8", newline="\n")
    return out


def test_trich_dan_khong_dan_gi_la_dat(tmp_path):
    out = _de_tai_trich_dan(tmp_path, "PICO không trích dẫn")
    assert CK.truc_trich_dan(out, ST, "G0")["ket"] == CK.DAT


def test_trich_dan_chua_co_bien_nhan_la_chua_do(tmp_path):
    """Lỗi thật: 8 định danh G0 C1a ngoài TLTK chưa có biên nhận toàn văn/kết luận rút bài ⇒ phải ⚪, không xanh."""
    out = _de_tai_trich_dan(tmp_path, "Theo PMID 12345678 và doi:10.1000/abc.1")
    kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.CHUA_DO
    assert any(x.startswith("12345678") for x in kq["chua_do"])


def test_trich_dan_nguon_da_loai_la_chua_dat(tmp_path, monkeypatch):
    """Lỗi thật C1a 03/12: G0 vẫn dẫn PMID 34445940 sau khi danh mục đã LOẠI."""
    import danh_muc_trich_dan as DMT

    out = _de_tai_trich_dan(tmp_path, "Ghi chú: PMID 34445940 giữ ở bảng sàng lọc")
    monkeypatch.setattr(DMT, "loai_bo", lambda o, s: {"pmid:34445940": {"ly_do": "thay"}})
    kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.CHUA_DAT and "LOẠI" in kq["do"][0]


# ───────────────────────────────────────────────────────────────────────────── kiểm toán đề tài
def _so_khoa(goc: Path, cong: dict) -> None:
    qd = Q.thu_muc_qms(ST, goc)
    qd.mkdir(parents=True, exist_ok=True)
    Q.ghi_json(qd / "SO_KHOA.json", {"schema": "so_khoa/v2", "cong": cong})


def test_kiem_toan_phan_loai_khoa(tmp_path):
    _de_tai_trich_dan(tmp_path, "")
    _so_khoa(tmp_path, {"G0": {"phien_ban_hien_hanh": 1}, "G1": {"mo_boi_capa": "CAPA-7"},
                        "G3": {"phien_ban_hien_hanh": 1}})
    mt = _mt(("tongquan", "kh", "DC-SO-LIEU-TOAN-VAN", "chua_do"), ("sap", "qc", "TN-QC-10", "chua_do"))
    tk = {"G3": NT5.tk_dat("G3", trang_thai="BI_CHAN", ly_do_chan=["CAPA CAPA-7 (G1) còn mở"])}
    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=_nguon(tk=tk, mt=mt),
                             trang_thai=lambda s, o: {"G0": True, "G2": True, "G3": True})
    loai = {x["gate"]: x["loai"] for x in kt["khau"]}
    assert loai == {"G0": "KHOA_CON_CHUA_DO", "G1": "DANG_MO_CO_KIEM_SOAT", "G2": "KHOA_SONG_CHUA_VAO_SO",
                    "G3": "KHOA_DAT"}
    assert CK.ket_de_tai(kt) == CK.CHUA_DO


def test_kiem_toan_moi_khau_dang_mo_khong_phai_dat(tmp_path):
    """Lỗi thật: C1a mọi khâu mở bởi CAPA, còn 🔴, mà kết luận «DAT»."""
    _de_tai_trich_dan(tmp_path, "")
    _so_khoa(tmp_path, {"G0": {"mo_boi_capa": "CAPA-1"}})
    td = {"G0": CK._truc(["34445940: đã bị LOẠI"])}
    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=_nguon(td=td), trang_thai=lambda s, o: {})
    assert CK.ket_de_tai(kt) == CK.CON_VIEC_MO


def test_kiem_toan_khoa_khong_dat_la_chua_dat(tmp_path):
    _de_tai_trich_dan(tmp_path, "")
    _so_khoa(tmp_path, {"G4": {"phien_ban_hien_hanh": 1}})
    mt = _mt(("sap", "kh", "G4-AUTO-02", "do"))
    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=_nguon(mt=mt), trang_thai=lambda s, o: {})
    assert kt["khau"][0]["loai"] == "KHOA_KHONG_DAT" and CK.ket_de_tai(kt) == CK.CHUA_DAT


def test_kiem_toan_khong_do_duoc_trang_thai_song(tmp_path):
    _de_tai_trich_dan(tmp_path, "")

    def hong(s, o):
        raise OSError("mất tệp")

    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=_nguon(), trang_thai=hong)
    assert kt["loi"] and CK.ket_de_tai(kt) == CK.CHUA_DO


def test_ghi_kiem_toan_chi_ghi_bao_cao_va_mot_ghi_chu(tmp_path):
    _de_tai_trich_dan(tmp_path, "")
    _so_khoa(tmp_path, {"G3": {"phien_ban_hien_hanh": 1}})
    qd = Q.thu_muc_qms(ST, tmp_path)
    truoc = (qd / "SO_KHOA.json").read_bytes()
    kt = CK.kiem_toan_de_tai(ST, tmp_path, nguon=_nguon(), trang_thai=lambda s, o: {})
    kq = CK.ghi_kiem_toan(kt, tmp_path)
    bc = json.loads((qd / CK.TEP_BAO_CAO).read_text(encoding="utf-8"))
    assert bc["schema"] == CK.SCHEMA_BAO_CAO and bc["ket_luan"] == CK.DAT and bc["bam"] == kq["bam"]
    assert (qd / "SO_KHOA.json").read_bytes() == truoc  # không đổi sổ khoá
    sk = V.doc(qd)
    assert [s["loai"] for s in sk] == ["GHI_CHU"] and sk[0]["chi_tiet"]["kiem"] == "kiem_toan_khoa"
    assert V.kiem_chuoi(qd)[0]


def test_cli_kiem_toan_ma_thoat(tmp_path, monkeypatch, capsys):
    _de_tai_trich_dan(tmp_path, "")
    _so_khoa(tmp_path, {"G1": {"phien_ban_hien_hanh": 1}})
    monkeypatch.setattr(CK, "nguon_that", lambda: _nguon(mt=_mt(("sap", "qc", "TN-QC-10", "chua_do"))))
    monkeypatch.setattr(CK, "_gate_song_dang_khoa", lambda s, o: {})
    rc = CK.main(["kiem-toan", "--study", ST, "--goc", str(tmp_path), "--json"])
    ra = json.loads(capsys.readouterr().out)
    assert rc == 2 and ra["ket_luan"] == CK.CHUA_DO
    assert not (Q.thu_muc_qms(ST, tmp_path) / CK.TEP_BAO_CAO).exists()  # không --ghi ⇒ không ghi


# ───────────────────────────────────────────────────────────────────────────── kiểm rút bài phủ văn bản luận cứ
def test_kiem_rut_bai_thu_thap_dinh_danh_luan_cu(tmp_path):
    """Lỗi thật: 8 định danh G0 C1a ngoài TLTK chưa từng được kiểm rút bài (công cụ chỉ đọc TLTK/danh mục/gói G10)."""
    import kiem_rut_bai_trich_dan as KRB

    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    meta = {"gate_params": {"G0": {"pico": "Theo PMID 16162387"}, "G3": {"icc_source": "doi:10.1093/ije/dyv113"}}}
    (out / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    (out / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json").write_text(json.dumps({"tong_hop": "PMID 22548036"}),
                                                           encoding="utf-8", newline="\n")
    assert KRB.dinh_danh_luan_cu(out, ST) == [("G0", "pmid:16162387"), ("G0", "pmid:22548036"),
                                              ("G3", "doi:10.1093/ije/dyv113")]
    muc = KRB.thu_thap(out, ST)
    assert {m["nguon"] for m in muc} == {"luận cứ G0", "luận cứ G3"}
    assert {m["pmid"] or m["doi"] for m in muc} == {"16162387", "22548036", "10.1093/ije/dyv113"}


def test_muc_luan_cu_cho_bien_nhan_toan_van(tmp_path, monkeypatch):
    """Định danh luận cứ NGOÀI TLTK thành mục giả-TLTK (so = -1) cho bộ đo toàn văn; trùng TLTK ⇒ bỏ."""
    import kiem_rut_bai_trich_dan as KRB
    import toan_van_trich_dan as TV

    monkeypatch.setattr(KRB, "dinh_danh_luan_cu", lambda o, s: [("G0", "pmid:1"), ("G0", "pmid:2"), ("G3", "pmid:1")])
    tltk = [{"tai_lieu": "DE_CUONG_NOP_HOI_DONG_x.md", "so": 4, "khoa": ["pmid:2"]}]
    ra = TV.muc_luan_cu(tmp_path, ST, tltk)
    assert ra == [{"tai_lieu": "LUAN_CU_G0", "ten": "văn bản luận cứ G0", "so": -1, "van": "", "khoa": ["pmid:1"]}]


def test_trich_dan_khoa_tuong_duong_pmid_doi(tmp_path):
    """Lỗi thật 03/12: C1a G3 dẫn doi:10.1093/ije/dyv113, sổ rút bài ghi pmid:26174515 (cùng bài) ⇒ ⚪ «chưa có kết
    luận rút bài» giả. Khoá tương đương lấy từ TLTK/biên nhận."""
    import toan_van_trich_dan as TV

    out = _de_tai_trich_dan(tmp_path, "")
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": {"icc_source": "doi:10.1093/ije/dyv113"}}}),
                                         encoding="utf-8", newline="\n")
    (out / f"KIEM_RUT_BAI_TRICH_DAN_{ST}.json").write_text(json.dumps({
        "schema": "de_tai/kiem_rut_bai_trich_dan/v1", "checked_at": Q.bay_gio(),
        "ket_qua": {"pmid:26174515": {"status": "ok", "nguon": "TLTK số 43"}}}), encoding="utf-8", newline="\n")
    (out / TV.TEP_BIEN_NHAN.format(study=ST)).write_text(json.dumps({
        "schema": TV.SCHEMA, "muc": [{"so": 43, "khoa": ["doi:10.1093/ije/dyv113", "pmid:26174515"],
                                      "toan_van": True}]}), encoding="utf-8", newline="\n")
    kq = CK.truc_trich_dan(out, ST, "G3")
    assert kq["ket"] == CK.DAT and kq["ghi_chu"] == ["1 định danh trong văn bản luận cứ G3"], kq
