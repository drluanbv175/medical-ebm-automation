"""Rút dữ liệu theo yêu cầu của người tham gia ở hệ nhập liệu cục bộ (lệnh `rut-phieu`, 22/12/2026).

Đề cương C1a cho người bệnh rút dữ liệu khi bảng đối chiếu còn; lời hứa xoá phải làm được thật ở kho và nhật ký, mà
nhật ký vẫn kiểm được. DÒNG ĐẦU docstring ghi mã YC. Dữ liệu GIẢ, không PII.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_nhap_lieu_cuc_bo_20261123 as G  # noqa: E402 — dùng lại từ điển, bộ nhập hai lượt và phép giả lập sửa ngầm

M = G.M
de_tai, kho, phien_nhap = G.de_tai, G.kho, G.phien  # fixture dùng chung


@pytest.fixture(autouse=True)
def _sqlite_giu_byte_cu(monkeypatch):
    """SQLite của Ubuntu biên dịch sẵn SQLITE_SECURE_DELETE (tự ghi đè trang trống), bản trên Mac/Windows thì không. Tắt
    ở đây để mọi máy đều thử đúng ca xấu nhất: byte cũ còn trong trang trống nếu công cụ không dựng lại tệp kho."""
    that = M.Kho._ket_noi

    def noi(self):
        cn = that(self)
        assert cn.execute("PRAGMA secure_delete = OFF").fetchone()[0] == 0
        return cn

    monkeypatch.setattr(M.Kho, "_ket_noi", noi)


@pytest.fixture()
def phien(kho, phien_nhap):
    """Các phiên nhập liệu dùng chung, thêm giám sát chất lượng (người xác nhận việc rút phiếu)."""
    kho.them_nguoi(phien_nhap["ql"], "GS01", M.GSCL, pin="8642")
    return {**phien_nhap, "gs": kho.dang_nhap("GS01", "8642")}


DAU_RIENG = "ghi chú chỉ có ở phiếu bị rút"
BIEN_BAN = "BB-RUT-01"


def _hai_phieu(kho, phien) -> None:
    """BN-001 (sẽ rút: có ô lệch, truy vấn, chữ riêng) và BN-002 (ở lại)."""
    G._phieu_doi_chieu_xong(kho, phien, "BN-001", {"ghi_chu": DAU_RIENG, "ha_tam_thu": "191"}, {"tuoi": "46"})
    G._phieu_doi_chieu_xong(kho, phien, "BN-002", {"ghi_chu": "ở lại"})
    kho.tao_truy_van(phien["ql"], "BN-001", "tuoi", "tuổi " + DAU_RIENG)


def _rut(kho, phien, rid="BN-001", **k):
    return kho.rut_phieu(k.pop("boi", phien["ql"]), rid, k.pop("bien_ban", BIEN_BAN),
                         phien_2=k.pop("phien_2", phien["gs"]), xac_nhan_ma=k.pop("xac_nhan_ma", rid), **k)


def _nhat_ky(kho) -> list[dict]:
    with kho._doc() as cn:
        return [dict(r) for r in cn.execute("SELECT * FROM nhat_ky ORDER BY stt")]


def test_rut_xoa_han_o_kho_nhat_ky_va_tep(kho, phien):
    """YC-22: sau khi rút, không bảng nào, bản ghi nhật ký nào hay byte nào của tệp kho còn giá trị của phiếu."""
    _hai_phieu(kho, phien)
    assert DAU_RIENG.encode() in kho.duong_dan.read_bytes()
    kq = _rut(kho, phien)
    assert kq["kiem"]["dat"], kq["kiem"]["loi"]
    assert DAU_RIENG.encode() not in kho.duong_dan.read_bytes(), "trang trống của SQLite còn giữ giá trị cũ"
    with kho._doc() as cn:
        for bang in M._BANG_CUA_PHIEU:
            assert not cn.execute(f"SELECT 1 FROM {bang} WHERE record_id = 'BN-001'").fetchone(), bang
    cua_phieu = [r for r in _nhat_ky(kho) if r["record_id"] == "BN-001"]
    assert cua_phieu[-1]["hanh_dong"] == "RUT_PHIEU" and cua_phieu[-1]["tham_chieu"] == BIEN_BAN
    assert len(cua_phieu) - 1 == kq["so_ban_ghi_nhat_ky"] > 10
    for r in cua_phieu[:-1]:
        assert {k: r[k] for k in M._XOA_KHI_RUT} == M._XOA_KHI_RUT and r["luc"] and r["nguoi"]
    with sqlite3.connect(kho.duong_dan) as cn, pytest.raises(sqlite3.DatabaseError):  # trigger chặn sửa đã dựng lại
        cn.execute("UPDATE nhat_ky SET ly_do = 'x' WHERE stt = 1")


def test_rut_giu_nguyen_phieu_khac_va_chuoi_kiem_duoc(kho, phien):
    """YC-22, YC-09: phiếu khác giữ nguyên giá trị và nhật ký; chuỗi băm, tệp neo, phát lại vẫn khớp sau khi rút."""
    _hai_phieu(kho, phien)
    with kho._doc() as cn:
        truoc = kho._gia_tri(cn, "BN-002", M.CHOT)
    nk = [{k: r[k] for k in M._COT_NHAT_KY} for r in _nhat_ky(kho) if r["record_id"] != "BN-001"]
    _rut(kho, phien)
    with kho._doc() as cn:
        assert kho._gia_tri(cn, "BN-002", M.CHOT) == truoc
    sau = [{k: r[k] for k in M._COT_NHAT_KY} for r in _nhat_ky(kho) if r["record_id"] != "BN-001"]
    assert sau == nk
    assert M.main(["kiem-nhat-ky", "--study", G.STUDY, "--kho", str(kho.thu_muc)]) == M.MA_OK
    kho.quet_truy_van(phien["ql"])
    assert kho.kiem_nhat_ky()["dat"], "ghi tiếp sau khi rút phải nối đúng chuỗi"


def test_rut_khong_giu_bam_cu_cua_tung_ban_ghi(kho, phien):
    """YC-22: băm cũ của bản ghi mang giá trị không còn ở kho hay tệp neo (giá trị ít khả năng ⇒ dò ngược từ băm)."""
    _hai_phieu(kho, phien)
    cu = {r["hash"] for r in _nhat_ky(kho) if r["record_id"] == "BN-001" and r["hanh_dong"] in M.HANH_DONG_GIA_TRI}
    dau_chuoi_cu = kho.dau_chuoi()["hash"]
    _rut(kho, phien)
    con = kho.duong_dan.read_bytes() + kho.tep_neo.read_bytes()
    assert cu and not [h for h in cu - {dau_chuoi_cu} if h.encode() in con]


def test_ma_da_rut_khong_dung_lai_va_khong_dem(kho, phien, tmp_path):
    """YC-22: mã đã rút không tạo lại, không rút lần hai; không vào danh sách phiếu, số đếm, tệp xuất."""
    _hai_phieu(kho, phien)
    _rut(kho, phien)
    with pytest.raises(M.TuChoi, match="đã rút"):
        kho.tao_phieu(phien["n1"], "BN-001")
    with pytest.raises(M.TuChoi, match="đã rút"):
        _rut(kho, phien)
    tt = kho.trang_thai()
    assert (tt["so_phieu"], tt["so_phieu_rut"], tt["truy_van_mo"]) == (1, 1, 0)
    kho.quet_truy_van(phien["ql"])
    kho.khoa_phieu(phien["ql"], "BN-002")
    kq = kho.xuat(phien["ql"], tmp_path / "xuat")
    van = kq["csv"].read_text(encoding="utf-8")
    assert "BN-002" in van and "BN-001" not in van
    assert json.loads(kq["bang_chung"].read_text(encoding="utf-8"))["so_phieu_rut"] == 1


def test_rut_doi_du_dieu_kien(kho, phien):
    """YC-22, YC-13: chỉ vai quản lý dữ liệu, đúng mã gõ lại, có số biên bản, phiếu chưa khoá, phiếu có thật."""
    _hai_phieu(kho, phien)
    with pytest.raises(M.TuChoi, match="chỉ dành cho vai"):
        _rut(kho, phien, boi=phien["n1"])
    with pytest.raises(M.TuChoi, match="mã xác nhận"):
        _rut(kho, phien, xac_nhan_ma="BN-002")
    with pytest.raises(M.TuChoi, match="biên bản"):
        _rut(kho, phien, bien_ban=" ")
    with pytest.raises(M.TuChoi, match="không có phiếu"):
        _rut(kho, phien, "BN-009")
    with pytest.raises(M.TuChoi, match="ĐÃ có trong kho"):
        _rut(kho, phien, chua_nhap=True)
    kho.quet_truy_van(phien["ql"])
    kho.khoa_phieu(phien["ql"], "BN-002")
    with pytest.raises(M.TuChoi, match="đang khoá"):
        _rut(kho, phien, "BN-002")
    assert kho.trang_thai()["so_phieu"] == 2 and kho.kiem_nhat_ky()["dat"]


def test_rut_truoc_khi_nhap_chan_nhap_ve_sau(kho, phien):
    """YC-22: người bệnh rút trước khi phiếu được nhập ⇒ ghi nhận mã, về sau không nhập được, vẫn đếm là phiếu rút."""
    kq = _rut(kho, phien, "BN-007", chua_nhap=True)
    assert kq["kiem"]["dat"] and kq["so_ban_ghi_nhat_ky"] == 0 and kq["so_phieu_rut"] == 1
    with pytest.raises(M.TuChoi, match="đã rút"):
        kho.tao_phieu(phien["n1"], "BN-007")


def test_rut_tu_choi_khi_nhat_ky_da_sai(kho, phien):
    """YC-22, YC-09: nhật ký đã bị sửa ngầm ⇒ từ chối rút, không để việc tính lại chuỗi che dấu vết."""
    _hai_phieu(kho, phien)
    G._sua_nhat_ky(kho, "UPDATE nhat_ky SET ly_do = 'sửa ngầm' WHERE stt = 1")
    with pytest.raises(M.TuChoi, match="KHÔNG đạt từ trước"):
        _rut(kho, phien)
    with kho._doc() as cn:
        assert cn.execute("SELECT 1 FROM phieu WHERE record_id = 'BN-001'").fetchone()


def test_bang_chung_cu_van_kiem_duoc_sau_khi_rut(kho, phien, tmp_path):
    """YC-22, YC-16: tóm tắt bằng chứng xuất TRƯỚC khi rút vẫn nhận được; sửa ngầm sau đó vẫn bị chính nó bắt."""
    _hai_phieu(kho, phien)
    kho.xuat(phien["ql"], tmp_path / "xuat", ban_nhap=True)
    kq = _rut(kho, phien)
    assert kq["kiem"]["dat"], kq["kiem"]["loi"]
    assert [x for x in kq["ban_sao_can_huy"] if x.endswith("_BAN_NHAP.csv")], "phải nêu tệp xuất còn chứa phiếu"
    kho.xuat(phien["ql"], tmp_path / "xuat2", ban_nhap=True)
    G._tinh_lai_chuoi(kho, 3, viet_lai_neo=True)
    kt = kho.kiem_nhat_ky()
    assert not kt["dat"] and any("đầu chuỗi ghi trong" in x for x in kt["loi"]), kt["loi"]


def test_moc_cu_khai_ngoai_khoang_bi_rut_khong_duoc_nhan(kho, phien):
    """YC-22: bản ghi rút chỉ khai được mốc cũ TỪ bản ghi đầu của phiếu tới lúc rút — không che được lệch ở chỗ khác."""
    _hai_phieu(kho, phien)
    _rut(kho, phien)
    ds = _nhat_ky(kho)
    dau = next(r["stt"] for r in ds if r["record_id"] == "BN-001")
    r = next(r for r in ds if r["hanh_dong"] == "RUT_PHIEU")
    r["cu"] = json.dumps([[dau - 1, "f" * 64], [dau, "a" * 64], [r["stt"], "b" * 64]])
    assert M._moc_truoc_khi_rut(ds) == {(dau, "a" * 64)}


@pytest.mark.parametrize(("sql", "mau"), [
    ("INSERT INTO gia_tri(record_id, lan, cot, gia_tri) VALUES ('BN-001', 'chot', 'tuoi', '45')", "bảng gia_tri"),
    ("INSERT INTO bieu_mau(record_id, lan, form) VALUES ('BN-001', 'lan1', 'sang_loc')", "bảng bieu_mau"),
])
def test_phieu_da_rut_bi_chen_lai_la_do(kho, phien, sql, mau):
    """YC-22, YC-09: chèn thẳng dữ liệu của mã đã rút vào kho ⇒ kiểm nhật ký ĐỎ."""
    _hai_phieu(kho, phien)
    _rut(kho, phien)
    with sqlite3.connect(kho.duong_dan) as cn:
        cn.execute(sql)
    kt = kho.kiem_nhat_ky()
    assert not kt["dat"] and any(mau in x for x in kt["loi"]), kt["loi"]


def test_nhat_ky_con_noi_dung_cua_phieu_rut_la_do(kho, phien):
    """YC-22: việc xoá chưa trọn (bản ghi của phiếu còn nội dung) hoặc còn bản ghi sau khi rút ⇒ phát lại ĐỎ."""
    _hai_phieu(kho, phien)
    _rut(kho, phien)
    ds = _nhat_ky(kho)
    i = next(i for i, r in enumerate(ds) if r["record_id"] == "BN-001")
    with kho._doc() as cn:
        assert M._phat_lai(cn, ds) == []
        sot = [dict(r) for r in ds]
        sot[i]["moi"] = "45"
        assert any("còn nội dung" in x for x in M._phat_lai(cn, sot))
        them = [*ds, {**ds[i], "stt": ds[-1]["stt"] + 1}]
        assert any("sau khi rút" in x for x in M._phat_lai(cn, them))


def test_loi_giua_chung_tra_lai_nguyen_trang(kho, phien, monkeypatch):
    """YC-22: lỗi giữa lúc rút ⇒ hoàn lại cả giao dịch: dữ liệu, trigger chặn sửa và tệp neo như trước."""
    _hai_phieu(kho, phien)
    neo = kho.tep_neo.read_bytes()
    that = kho._ghi

    def hong(gd, nguoi, hanh_dong, **k):
        if hanh_dong == "RUT_PHIEU":
            raise RuntimeError("mất điện giả lập")
        return that(gd, nguoi, hanh_dong, **k)

    monkeypatch.setattr(kho, "_ghi", hong)
    with pytest.raises(RuntimeError):
        _rut(kho, phien)
    monkeypatch.undo()
    assert kho.tep_neo.read_bytes() == neo
    kt = M.kiem_kho_tep(kho.duong_dan, kho.tep_neo, thu_muc_bang_chung=None)
    assert kt["dat"] and not kt["phieu_rut"], kt["loi"]
    assert DAU_RIENG.encode() in kho.duong_dan.read_bytes()


def test_lenh_rut_phieu(kho, phien, monkeypatch, capsys, tmp_path):
    """YC-22: lệnh CLI rút phiếu, nêu bản sao lưu phải huỷ và số phiếu rút; kiem-nhat-ky liệt kê biên bản."""
    _hai_phieu(kho, phien)
    ten = kho.sao_luu(phien["ql"], tmp_path / "sao_luu")["tep"].name
    monkeypatch.setattr(M, "_hoi_pin", lambda n: "8642" if "GS01" in n else "2468")
    chung = ["--study", G.STUDY, "--kho", str(kho.thu_muc)]
    lenh = ["rut-phieu", *chung, "--boi", "QL01", "--ma-phieu", "BN-001", "--bien-ban", BIEN_BAN, "--giam-sat"]
    assert M.main([*lenh, "GS01", "--xac-nhan-ma", "BN-01"]) == M.MA_TU_CHOI
    assert M.main([*lenh, "QL01", "--xac-nhan-ma", "BN-001"]) == M.MA_TU_CHOI
    assert M.main([*lenh, "GS01", "--xac-nhan-ma", "BN-001"]) == M.MA_OK
    ra = capsys.readouterr().out
    assert ten in ra and "Tổng số phiếu đã rút trong kho: 1" in ra and DAU_RIENG not in ra
    assert kho.kiem_nhat_ky()["dau_chuoi"]["hash"][:16] in ra
    assert M.main(["kiem-nhat-ky", *chung]) == M.MA_OK
    assert f"BN-001 ({BIEN_BAN})" in capsys.readouterr().out


def test_rut_can_giam_sat_chat_luong_xac_nhan(kho, phien):
    """YC-22, YC-07: một người không tự xoá được; người thứ hai phải là giám sát chất lượng tự đăng nhập, được ghi ở
    nhật ký để đối chiếu với biên bản."""
    _hai_phieu(kho, phien)
    for sai in (phien["ql"], phien["n2"]):
        with pytest.raises(M.TuChoi, match="chỉ dành cho vai giam_sat_chat_luong"):
            _rut(kho, phien, phien_2=sai)
    with pytest.raises(M.TuChoi, match="phiên không còn hợp lệ"):
        _rut(kho, phien, phien_2=M.Phien("LA99", M.GSCL))
    _rut(kho, phien)
    assert _nhat_ky(kho)[-1]["ly_do"].endswith("giám sát chất lượng: GS01")


def test_vai_giam_sat_khong_lam_viec_nao_khac(kho, phien):
    """YC-07: giám sát chất lượng không có quyền nhập, tạo phiếu hay trả lời truy vấn trong hệ (đề cương Bảng F.1)."""
    _hai_phieu(kho, phien)
    gs, qid = phien["gs"], kho.danh_sach_truy_van()[0]["id"]
    for viec in (lambda: kho.tao_phieu(gs, "BN-003"), lambda: kho.tra_loi_truy_van(gs, qid, "đúng như phiếu"),
                 lambda: kho.xuat(gs, kho.thu_muc)):  # fmt: skip
        with pytest.raises(M.TuChoi, match="chỉ xác nhận việc rút phiếu"):
            viec()
    kho.dang_xuat(gs)


def test_sua_phieu_khac_sau_khi_rut_van_bi_bat(kho, phien):
    """YC-22: việc rút làm mốc cũ hết tác dụng từ đoạn tính lại ⇒ mốc mới ghi ngay sau đó phải bắt được việc sửa ngầm
    phiếu KHÁC rồi tính lại chuỗi và tệp neo (phép thử của phản biện độc lập 22/12/2026)."""
    _hai_phieu(kho, phien)
    kq = _rut(kho, phien)
    assert kq["kiem"]["dat"] and "BN-001" not in kq["moc"].read_text(encoding="utf-8")
    G._tinh_lai_chuoi(kho, next(r["stt"] for r in _nhat_ky(kho) if r["record_id"] == "BN-002"), viet_lai_neo=True)
    kt = kho.kiem_nhat_ky()
    assert not kt["dat"] and kq["moc"].name in kt["loi"][0]


def test_rut_lan_hai_van_nhan_moc_cua_lan_truoc(kho, phien):
    """YC-22: rút phiếu thứ hai tính lại đoạn có mốc của lần rút trước — mốc đó được khai lại, không báo đỏ giả."""
    _hai_phieu(kho, phien)
    _rut(kho, phien)
    kq = _rut(kho, phien, "BN-002", bien_ban="BB-RUT-02")
    assert kq["kiem"]["dat"], kq["kiem"]["loi"]
    assert kq["so_phieu_rut"] == 2


def test_don_tep_loi_thi_bao_do_va_chay_lai_duoc(kho, phien, monkeypatch, capsys):
    """YC-22: hết đĩa lúc dựng lại tệp ⇒ giá trị cũ còn trong tệp kho: phải báo đỏ và có lệnh chạy lại, không coi là đã
    xoá xong (phép thử của phản biện độc lập 22/12/2026)."""
    _hai_phieu(kho, phien)
    that = M.Kho._ket_noi

    class HetDia:
        def __init__(self, cn):
            self._cn = cn

        def execute(self, q, *a):
            if q == "VACUUM":
                raise sqlite3.OperationalError("database or disk is full")
            return self._cn.execute(q, *a)

        def __getattr__(self, ten):
            return getattr(self._cn, ten)

    monkeypatch.setattr(M, "_hoi_pin", lambda n: "8642" if "GS01" in n else "2468")
    chung = ["--study", G.STUDY, "--kho", str(kho.thu_muc), "--boi", "QL01"]
    monkeypatch.setattr(M.Kho, "_ket_noi", lambda self: HetDia(that(self)))
    assert M.main(["rut-phieu", *chung, "--giam-sat", "GS01", "--ma-phieu", "BN-001", "--xac-nhan-ma", "BN-001",
                   "--bien-ban", BIEN_BAN]) == M.MA_LOI  # fmt: skip
    assert "CHƯA ký biên bản" in capsys.readouterr().out
    assert DAU_RIENG.encode() in kho.duong_dan.read_bytes(), "phép thử phải để lại byte cũ thì mới có nghĩa"
    assert not kho.kiem_nhat_ky()["dat"] and M.main(["don-tep-kho", *chung]) == M.MA_LOI
    monkeypatch.setattr(M.Kho, "_ket_noi", that)
    with pytest.raises(M.TuChoi, match="chỉ dành cho vai"):
        kho.don_tep_kho(phien["n1"])
    assert M.main(["don-tep-kho", *chung]) == M.MA_OK
    assert DAU_RIENG.encode() not in kho.duong_dan.read_bytes()
    assert kho.kiem_nhat_ky()["dat"]
