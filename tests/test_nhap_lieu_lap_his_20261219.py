"""Biểu mẫu LẶP (YC-20) + lớp HIS ghép qua bảng nối (YC-21) của hệ nhập liệu cục bộ và đường Excel (19/12/2026).

Vì sao: BTM có hai form lặp (`ket_qua_creat`, `ket_qua_uacr`) — SOP-TR-01 v1.2 ghi «chưa hỗ trợ biểu mẫu lặp thì chưa
trích hồ sơ chính thức»; C1a SOP-DL-01 §8/§8.4 mô tả nạp 10 trường `lop_his` qua bảng nối và huỷ bảng nối trong 30 ngày
nhưng chưa có lệnh. Test dùng đề tài GIẢ (không PII), tên trường lặp đọc từ `_nhom-lap.csv` giả — công cụ không mã cứng
tên trường của BTM/C1a.

DÒNG ĐẦU docstring mỗi test ghi mã yêu cầu (YC-xx) — `ho-so-tham-dinh` đọc dòng đó để dựng ma trận truy vết.
"""

from __future__ import annotations

import csv
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cau_noi_spss as SP  # noqa: E402
import nhap_lieu_cuc_bo as M  # noqa: E402
import nhap_lieu_excel as N  # noqa: E402
import nhap_lieu_lap as NLL  # noqa: E402
import test_nhap_lieu_cuc_bo_20261123 as T  # noqa: E402 — dựng từ điển + sửa nhật ký dùng chung

STUDY = "gia-lap-nhap-lieu-lap-his"
# ten, form, loai, nhan, lua_chon, kiem_tra, min, max, nhanh, bat_buoc, chu_thich, dinh_danh
TRUONG = [
    ("record_id", "sang_loc", "text", "Mã phiếu", "", "", "", "", "", "y", "", ""),
    ("tuoi", "sang_loc", "text", "Tuổi", "", "integer", "18", "90", "", "y", "", ""),
    ("du_tieu_chuan", "sang_loc", "yesno", "Đủ tiêu chuẩn", "", "", "", "", "", "y", "", ""),
    ("so_lan_xn", "sang_loc", "text", "Số lần xét nghiệm", "", "integer", "0", "5", "[du_tieu_chuan] = '1'", "y",
     "", ""),
    ("xn_ngay", "ket_qua_xn", "text", "Ngày xét nghiệm", "", "date_ymd", "2026-01-01", "2026-12-31", "", "y", "", ""),
    ("xn_gt", "ket_qua_xn", "text", "Kết quả", "", "number", "0", "100", "", "y", "", ""),
    ("xn_loai", "ket_qua_xn", "checkbox", "Loại mẫu", "1, Máu | 2, Nước tiểu", "", "", "", "", "n", "", ""),
    ("tg_cho", "lop_his", "text", "Thời gian chờ (phút)", "", "integer", "0", "1440", "", "y", "", ""),
    ("ma_ban", "lop_his", "text", "Mã bàn khám (bí danh)", "", "", "", "", "", "y", "", ""),
    ("tt_ghep", "lop_his", "radio", "Trạng thái ghép HIS", "1, Ghép được | 2, Không ghép được", "", "", "", "", "y",
     "", ""),
]  # fmt: skip
LUAT_DQ = [
    ("DQ01", "truy_van", "Kết quả xét nghiệm rất cao", "[xn_gt] > 90"),
    ("DQ08", "truy_van", "Thời gian chờ rất dài khi ghép được", "[tt_ghep] = '1' and [tg_cho] > 600"),
]
NHOM_LAP = [["xn", "ket_qua_xn", "xn_ngay", "5", "so_lan_xn", "giả lập"]]
KHOA_HIS = {"BN-001": "KH" + "-7781-" + "ZQ", "BN-002": "KH" + "-5530-" + "WM"}  # khoá HIS GIẢ, ghép từ mảnh


@pytest.fixture()
def de_tai(tmp_path, monkeypatch) -> Path:
    monkeypatch.setattr(SP, "EXPORTS", tmp_path / "exports")
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    T._ghi_tu_dien(d / f"G5_REDCap_dictionary_{STUDY}.csv", TRUONG)
    T._ghi_csv(d / "_ma-thieu-theo-bien.csv", ["bien", "ma", "nhan"], [list(x) for x in T.MA_THIEU])
    T._ghi_csv(d / "_luat-dq.csv", ["ma_luat", "muc_do", "mo_ta", "bieu_thuc_redcap"], [list(x) for x in LUAT_DQ])
    T._ghi_csv(d / NLL.TEP_NHOM_LAP, ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"], NHOM_LAP)
    (d / "study_meta.json").write_text(json.dumps({
        "study_kind": "synthetic_test", "gate_params": {"G5": {"nguong_sai_nhap_lieu": {
            "ty_le_toi_da": 0.005, "khai_luc": "2026-01-01T08:00:00", "can_cu": "giả lập"}}}}),
        encoding="utf-8", newline="\n")
    return d


@pytest.fixture()
def kho(tmp_path, de_tai) -> M.Kho:
    return M.Kho.khoi_tao(STUDY, tmp_path / "may_nhap" / "kho", "QL01", pin="2468", lop_his=["lop_his"])


@pytest.fixture()
def phien(kho):
    ql = kho.dang_nhap("QL01", "2468")
    kho.them_nguoi(ql, "NV1", "nhap_lieu_1", pin="1357")
    kho.them_nguoi(ql, "NV2", "nhap_lieu_2")
    return {"ql": ql, "n1": kho.dang_nhap("NV1", "1357"), "n2": kho.dang_nhap("NV2")}


XN = {"BN-001": [("2026-03-01", "50", "1"), ("2026-05-20", "62.5", "0")], "BN-002": [("2026-04-11", "40", "1")]}


def _xn(ngay: str, gt: str, mau: str = "1") -> dict[str, str]:
    return {"xn_ngay": ngay, "xn_gt": gt, "xn_loai___1": mau, "xn_loai___2": "0"}


def _nhap_luot(kho, ph, rid: str, lan: str, xn=None, goc=None, dao=False) -> None:
    ds = list(XN[rid] if xn is None else xn)
    if dao:
        ds.reverse()  # lượt 2 nhập theo thứ tự KHÁC — máy phải ghép theo ngày
    kq = kho.luu_bieu_mau(ph, rid, lan, "sang_loc", {"tuoi": "55", "du_tieu_chuan": "1",
                                                      "so_lan_xn": str(len(ds)), **(goc or {})})  # fmt: skip
    assert kq.luu and not kq.co_loi(), (kq.loi, kq.loi_chung)
    for x in ds:
        kq = kho.luu_lan_lap(ph, rid, lan, "ket_qua_xn", None, _xn(*x))
        assert kq.luu and not kq.co_loi(), (kq.loi, kq.loi_chung)
    kho.hoan_tat_luot(ph, rid, lan)


def _ghi(p: Path, tieu_de: list[str], hang: list[list[str]]) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    T._ghi_csv(p, tieu_de, hang)
    return p


def _his_a(tmp_path: Path, hang: list[list[str]], ten="his_a.csv") -> Path:
    return _ghi(tmp_path / "ngoai" / ten, ["record_id", "tg_cho", "ma_ban", "tt_ghep"], hang)


def _his_b(tmp_path: Path) -> tuple[Path, Path]:
    tep = _ghi(tmp_path / "ngoai" / "his_b.csv", ["ma_his", "tg_cho", "ma_ban", "tt_ghep"],
               [[KHOA_HIS["BN-002"], "35", "BK02", "1"], [KHOA_HIS["BN-001"], "42", "BK01", "1"]])  # fmt: skip
    noi = _ghi(tmp_path / "ngoai" / "bang_noi.csv", ["record_id", "ma_his"],
               [["BN-001", KHOA_HIS["BN-001"]], ["BN-002", KHOA_HIS["BN-002"]]])  # fmt: skip
    return tep, noi


def _nhat_ky(kho) -> list[dict]:
    cn = sqlite3.connect(f"file:{kho.duong_dan}?mode=ro", uri=True)
    cn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in cn.execute("SELECT * FROM nhat_ky ORDER BY stt")]
    finally:
        cn.close()


def _hai_phieu_doi_chieu(kho, phien) -> None:
    for rid in ("BN-001", "BN-002"):
        kho.tao_phieu(phien["n1"], rid)
        _nhap_luot(kho, phien["n1"], rid, "lan1")
        _nhap_luot(kho, phien["n2"], rid, "lan2", dao=True)
        tt = kho.doi_chieu(phien["ql"], rid)
        assert tt["lech"] == [], tt


# ───────────────────────────── kế hoạch + khai báo ─────────────────────────────


def test_ke_hoach_doc_nhom_lap_tu_khai_bao_khong_ma_cung(kho, de_tai):
    """YC-20: nhóm lặp đọc từ `_nhom-lap.csv` của đề tài; form lặp tách khỏi form gốc; luật DQ chia theo form lặp."""
    kh = kho.kh
    assert set(kh.nhom_lap) == {"ket_qua_xn"}
    nl = kh.nhom_lap["ket_qua_xn"]
    assert (nl.nhom, nl.truong_ngay, nl.so_o, nl.truong_dem) == ("xn", "xn_ngay", 5, "so_lan_xn")
    assert nl.ten_cot == ["xn_ngay", "xn_gt", "xn_loai___1", "xn_loai___2"]
    assert "ket_qua_xn" not in kh.forms and not any(c.form == "ket_qua_xn" for c in kh.cot)
    assert [x["ma_luat"] for x in kh.luat_lap["ket_qua_xn"]] == ["DQ01"]
    assert "DQ01" not in [x["ma_luat"] for x in kh.luat_dq]
    assert kho.forms_his() == ["lop_his"]
    # đổi khai nhóm lặp (vd trần số ô) ⇒ đổi dấu vân tay ⇒ kho cũ không mở với khai báo mới
    T._ghi_csv(de_tai / NLL.TEP_NHOM_LAP, ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
               [["xn", "ket_qua_xn", "xn_ngay", "6", "so_lan_xn", ""]])  # fmt: skip
    with pytest.raises(M.TuChoi):
        M.Kho.mo(STUDY, kho.duong_dan.parent)


def test_dau_van_tay_de_tai_khong_co_form_lap_giu_nguyen(tmp_path, de_tai):
    """YC-20: đề tài KHÔNG có `_nhom-lap.csv` ⇒ dấu vân tay kế hoạch không mang khoá «nhom_lap» (kho cũ mở được)."""
    (de_tai / NLL.TEP_NHOM_LAP).unlink()
    T._ghi_tu_dien(de_tai / f"G5_REDCap_dictionary_{STUDY}.csv", [t for t in TRUONG if t[1] != "ket_qua_xn"])
    kh = M.doc_ke_hoach(STUDY)
    assert kh.nhom_lap == {} and kh.luat_lap == {}
    cu = M._sha256_chuoi(json.dumps({"dac_ta": kh.dac_ta_sha256, "calc": kh.ds_calc, "dinh_danh": sorted(kh.dinh_danh)},
                                    ensure_ascii=False, sort_keys=True))  # công thức trước 19/12/2026
    assert kh.dau_van_tay == cu


@pytest.mark.parametrize(
    "dong, khop",
    [
        (["xn", "ket_qua_xn", "xn_gt", "5", "so_lan_xn", ""], "NGÀY"),  # trường ngày không phải kiểu ngày
        (["xn", "ket_qua_xn", "xn_ngay", "5", "tuoi_sai", ""], ""),  # trường đếm không có
    ],
)
def test_khai_nhom_lap_sai_bi_tu_choi(tmp_path, de_tai, dong, khop):
    """YC-20: khai nhóm lặp sai (ngày không phải kiểu ngày, trường đếm không có) ⇒ TỪ CHỐI ngay khi dựng kho."""
    T._ghi_csv(de_tai / NLL.TEP_NHOM_LAP, ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"], [dong])
    with pytest.raises(M.TuChoi, match=khop):
        M.Kho.khoi_tao(STUDY, tmp_path / "may_nhap" / "kho2", "QL01")


# ───────────────────────────── nhập từng lần lặp ─────────────────────────────


def test_lan_lap_luu_kiem_sua_xoa_tran_so_o(kho, phien):
    """YC-20: lần lặp thiếu ngày bị chặn; giá trị ngoài khoảng ⇒ cảnh báo; sửa cần lý do; xoá cần lý do, mã k không
    dùng lại; đủ `so_o` lần thì không thêm được; luật DQ của form lặp chạy trên từng lần."""
    n1 = phien["n1"]
    kho.tao_phieu(n1, "BN-001")
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, {"xn_gt": "50"})
    assert not kq.luu and "xn_ngay" in kq.loi
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-05-20", "95"))
    assert kq.luu and kq.k == 1
    assert any("DQ01" in x for x in kq.canh_bao["xn_gt"])  # luật DQ của form lặp trên lần lặp
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-03-01", "150"))
    assert kq.luu and kq.k == 2 and any("lớn hơn 100" in x for x in kq.canh_bao["xn_gt"])
    assert [g["xn_ngay"] for _, g in kho.ds_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn")] == ["2026-03-01",
                                                                                             "2026-05-20"]
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", 2, {"xn_gt": "15"})
    assert not kq.luu and "xn_gt" in kq.loi  # đổi ô đã lưu phải có lý do
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", 2, {"xn_gt": "15"}, {"xn_gt": "gõ nhầm, đối chiếu phiếu"})
    assert kq.luu
    with pytest.raises(M.TuChoi):
        kho.xoa_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", 1, "")
    kho.xoa_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", 1, "nhập trùng lần xét nghiệm")
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-06-01", "20"))
    assert kq.k == 3  # mã đã xoá không bao giờ dùng lại
    for i in range(3):
        assert kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn(f"2026-07-0{i + 1}", "20")).luu
    kq = kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-08-01", "20"))
    assert not kq.luu and any("đủ 5 lần" in x for x in kq.loi_chung)
    nk = [r for r in _nhat_ky(kho) if (r["cot"] or "").startswith("xn_gt#")]
    assert {r["cot"] for r in nk} >= {"xn_gt#1", "xn_gt#2", "xn_gt#3"}
    assert kho.kiem_nhat_ky()["dat"]


def test_hoan_tat_luot_doi_chieu_truong_dem_voi_so_lan(kho, phien):
    """YC-20: trường đếm ≠ số lần lặp ⇒ không hoàn tất lượt; khớp ⇒ hoàn tất; biểu mẫu HIS không đòi nhập tay."""
    n1 = phien["n1"]
    kho.tao_phieu(n1, "BN-001")
    kho.luu_bieu_mau(n1, "BN-001", "lan1", "sang_loc", {"tuoi": "55", "du_tieu_chuan": "1", "so_lan_xn": "2"})
    kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-03-01", "50"))
    with pytest.raises(M.TuChoi, match="so_lan_xn"):
        kho.hoan_tat_luot(n1, "BN-001", "lan1")
    kho.luu_lan_lap(n1, "BN-001", "lan1", "ket_qua_xn", None, _xn("2026-04-01", "51"))
    kho.hoan_tat_luot(n1, "BN-001", "lan1")


# ───────────────────────────── nhập kép ─────────────────────────────


def test_nhap_kep_ghep_theo_ngay_khong_theo_thu_tu_va_giai_quyet(kho, phien):
    """YC-20: hai lượt nhập lần lặp theo thứ tự KHÁC nhau ⇒ ghép theo ngày, chỉ ô thật sự khác báo lệch «cột#j»;
    lần vắng ở một lượt ⇒ mọi ô của lần đó lệch; giải quyết theo phiếu gốc ⇒ bản chốt xếp theo ngày."""
    ql, n1, n2 = phien["ql"], phien["n1"], phien["n2"]
    kho.tao_phieu(n1, "BN-001")
    _nhap_luot(kho, n1, "BN-001", "lan1")
    _nhap_luot(kho, n2, "BN-001", "lan2", xn=[("2026-03-01", "50", "1"), ("2026-05-20", "26.5", "0")], dao=True)
    tt = kho.doi_chieu(ql, "BN-001")
    assert [(x["cot"], x["gia_tri_lan1"], x["gia_tri_lan2"]) for x in tt["lech"]] == [("xn_gt#2", "62.5", "26.5")]
    kho.giai_quyet_lech(ql, "BN-001", "xn_gt#2", "62.5", "lượt 2 gõ đảo số", "phiếu giấy BN-001")
    chot = kho.gia_tri_chot_lap(ql, "BN-001")["ket_qua_xn"]
    assert [(g["xn_ngay"], g["xn_gt"]) for _, g in chot] == [("2026-03-01", "50"), ("2026-05-20", "62.5")]
    # một lần lặp chỉ có ở lượt 1 ⇒ cả 4 ô của lần đó lệch (không ghép đoán theo vị trí)
    kho.tao_phieu(n1, "BN-002")
    _nhap_luot(kho, n1, "BN-002", "lan1", xn=[("2026-04-11", "40", "1"), ("2026-06-02", "41", "1")])
    _nhap_luot(kho, n2, "BN-002", "lan2", xn=[("2026-04-11", "40", "1")])
    tt = kho.doi_chieu(ql, "BN-002")
    assert {x["cot"] for x in tt["lech"]} == {"so_lan_xn", "xn_ngay#2", "xn_gt#2", "xn_loai___1#2",
                                             "xn_loai___2#2"}  # cả «0» của checkbox: lần vắng là ô trống
    # lần vắng là lần SỚM hơn ⇒ ghép theo ngày giữ lần 02/06 khớp nhau; ghép theo vị trí sẽ đẩy lệch sang cả lần 2
    kho.tao_phieu(n1, "BN-003")
    _nhap_luot(kho, n1, "BN-003", "lan1", xn=[("2026-04-11", "40", "1"), ("2026-06-02", "41", "1")])
    _nhap_luot(kho, n2, "BN-003", "lan2", xn=[("2026-06-02", "41", "1")])
    tt = kho.doi_chieu(ql, "BN-003")
    assert {x["cot"] for x in tt["lech"]} == {"so_lan_xn", "xn_ngay#1", "xn_gt#1", "xn_loai___1#1", "xn_loai___2#1"}
    bc = kho.bao_cao_lech()
    assert bc["so_o_lech"] >= 4


# ───────────────────────────── xuất dạng dài + HIS + khoá ─────────────────────────────


def test_dau_cuoi_lap_his_khoa_xuat_dang_dai_qua_xoay_va_cong_tiep_nhan(kho, phien, tmp_path):
    """YC-20, YC-21: hai phiếu nhập kép có lần lặp, nạp HIS qua bảng nối, quét/đóng truy vấn, khoá, xuất CSV dạng
    dài REDCap (đi được `bien_phai_sinh xoay`), bảng rộng qua cổng tiếp nhận; số lần lặp đánh theo ngày."""
    ql, n1 = phien["ql"], phien["n1"]
    _hai_phieu_doi_chieu(kho, phien)
    tep, noi = _his_b(tmp_path)

    def dong_het_truy_van() -> None:
        kho.quet_truy_van(ql)
        for q in kho.danh_sach_truy_van(chi_mo=True):
            kho.tra_loi_truy_van(n1, q["id"], "đã đối chiếu phiếu gốc: đúng như phiếu")
            kho.dong_truy_van(ql, q["id"], "xác nhận đúng theo phiếu gốc")

    dong_het_truy_van()
    with pytest.raises(M.TuChoi, match="HIS"):
        kho.khoa_phieu(ql, "BN-001")  # đã khai lớp HIS mà phiếu chưa có HIS ⇒ chưa khoá được
    kq = kho.nhap_his(ql, tep, bang_noi=noi, khoa="ma_his")
    assert kq["so_phieu"] == 2 and kq["phieu_chua_co_his"] == [] and kq["phat_hien"] == []
    dong_het_truy_van()
    for rid in ("BN-001", "BN-002"):
        kho.khoa_phieu(ql, rid)
    kq = kho.xuat(ql, tmp_path / "xuat", tiep_nhan=True, exports_root=SP.EXPORTS)
    assert kq["dang"] == "dai" and kq["csv_rong"] is not None
    assert kq["tiep_nhan"]["status"] == "READY_FOR_CLEANING_NOT_LOCKED", kq["tiep_nhan"]["pii_scan"]
    with open(kq["csv"], encoding="utf-8", newline="") as f:
        dong = list(csv.DictReader(f))
    goc = [r for r in dong if r[NLL.COT_INSTRUMENT] == ""]
    lap = [r for r in dong if r[NLL.COT_INSTRUMENT] == "ket_qua_xn"]
    assert len(goc) == 2 and len(lap) == 3
    assert [(r["record_id"], r[NLL.COT_INSTANCE], r["xn_ngay"]) for r in lap] == [
        ("BN-001", "1", "2026-03-01"), ("BN-001", "2", "2026-05-20"), ("BN-002", "1", "2026-04-11")]  # fmt: skip
    assert all(r["xn_gt"] == "" and r["xn_loai___1"] == "" for r in goc)  # dòng gốc trống trường lặp
    assert {r["record_id"]: r["tg_cho"] for r in goc} == {"BN-001": "42", "BN-002": "35"}
    assert all(r["tuoi"] == "" for r in lap)  # dòng lặp trống trường gốc
    rong = list(csv.DictReader(open(kq["csv_rong"], encoding="utf-8", newline="")))  # noqa: SIM115
    assert len(rong) == 2 and NLL.COT_INSTANCE not in rong[0]
    bc = json.loads(kq["bang_chung"].read_text(encoding="utf-8"))
    assert bc["bieu_mau_lap"] and bc["lop_his"]
    assert kho.kiem_nhat_ky()["dat"]


def test_tu_kiem_dang_dai_bat_ban_xuat_lech_du_lieu(kho, phien, tmp_path, monkeypatch):
    """YC-20: bản dạng dài ghi lệch dữ liệu (hoán giá trị hai lần lặp) ⇒ tự kiểm bằng lệnh xoay + so từng ô bảng rộng
    dựng độc lập BẮT được ⇒ xoá CSV, từ chối xuất."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "42", "BK01", "1"], ["BN-002", "35", "BK02", "1"]]))
    kho.quet_truy_van(ql)
    for q in kho.danh_sach_truy_van(chi_mo=True):
        kho.tra_loi_truy_van(phien["n1"], q["id"], "đã đối chiếu phiếu gốc")
        kho.dong_truy_van(ql, q["id"], "xác nhận theo phiếu gốc")
    for rid in ("BN-001", "BN-002"):
        kho.khoa_phieu(ql, rid)
    goc_bang_dai = NLL.bang_dai

    def bang_dai_lech(*a, **k):
        tieu_de, dong = goc_bang_dai(*a, **k)
        j = tieu_de.index("xn_gt")
        lap = [r for r in dong if r[0] == "BN-001" and r[1] == "ket_qua_xn"]
        lap[0][j], lap[1][j] = lap[1][j], lap[0][j]
        return tieu_de, dong

    monkeypatch.setattr(NLL, "bang_dai", bang_dai_lech)
    with pytest.raises(M.TuChoi, match="tự kiểm"):
        kho.xuat(ql, tmp_path / "xuat")
    assert not list((tmp_path / "xuat").glob("*.csv"))


def test_khoa_tu_choi_khi_cau_truc_lap_ban_chot_sai(kho, phien, tmp_path):
    """YC-20: bản chốt có trường đếm ≠ số lần lặp (sửa chốt sau đối chiếu) ⇒ KHÔNG khoá được phiếu."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "42", "BK01", "1"], ["BN-002", "35", "BK02", "1"]]))
    kho.sua_chot(ql, "BN-001", "so_lan_xn", "3", "đối chiếu sổ xét nghiệm", "phiếu giấy BN-001")
    kho.quet_truy_van(ql)
    for q in kho.danh_sach_truy_van(chi_mo=True):
        kho.tra_loi_truy_van(phien["n1"], q["id"], "đã đối chiếu phiếu gốc")
        kho.dong_truy_van(ql, q["id"], "xác nhận theo phiếu gốc")
    with pytest.raises(M.TuChoi, match="lặp"):
        kho.khoa_phieu(ql, "BN-001")
    kho.khoa_phieu(ql, "BN-002")


# ───────────────────────────── lớp HIS ─────────────────────────────


def test_his_khong_nhap_tay_khong_sua_chot_khong_khai_lai(kho, phien):
    """YC-21: biểu mẫu lớp HIS không nhập tay ở lượt nào, không sửa bản chốt bằng tay; khai biểu mẫu lặp làm HIS bị
    từ chối."""
    n1, ql = phien["n1"], phien["ql"]
    kho.tao_phieu(n1, "BN-001")
    with pytest.raises(M.TuChoi, match="HIS"):
        kho.luu_bieu_mau(n1, "BN-001", "lan1", "lop_his", {"tg_cho": "30"})
    with pytest.raises(M.TuChoi):
        kho.sua_chot(ql, "BN-001", "tg_cho", "30", "sửa tay", "phiếu")
    with pytest.raises(M.TuChoi, match="lặp"):
        kho.khai_lop_his(ql, ["ket_qua_xn"], "thử khai sai")
    with pytest.raises(M.TuChoi):
        kho.khai_lop_his(n1, ["lop_his"], "người nhập không có quyền")


def test_his_qua_bang_noi_khoa_his_khong_vao_kho(kho, phien, tmp_path):
    """YC-21: nạp tệp HIS mang khoá HIS + bảng nối ⇒ ghép theo mã nghiên cứu TRONG BỘ NHỚ; khoá HIS không có trong
    bất kỳ byte nào của kho; nhật ký giữ băm tệp + băm bảng nối + hạn huỷ 30 ngày."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    tep, noi = _his_b(tmp_path)
    kq = kho.nhap_his(ql, tep, bang_noi=noi, khoa="ma_his")
    han = date.fromordinal(date.today().toordinal() + 30).isoformat()
    assert kq["so_phieu"] == 2 and kq["so_o_doi"] == 6 and kq["han_huy_bang_noi"] == han
    assert kq["bang_noi_sha256"] == M._sha256_tep(noi)
    assert kho.gia_tri_chot(ql, "BN-001")["tg_cho"] == "42"
    for p in kho.duong_dan.parent.rglob("*"):
        if p.is_file():
            b = p.read_bytes()
            assert not any(k.encode() in b for k in KHOA_HIS.values()), p.name
    nk = _nhat_ky(kho)
    assert not any(k in json.dumps(r, ensure_ascii=False) for r in nk for k in KHOA_HIS.values())
    hd = [r["hanh_dong"] for r in nk]
    assert hd.count("NHAP_HIS") == 6 and "NAP_HIS_LO" in hd and "BANG_NOI_DUNG" in hd
    tt = kho.trang_thai_his()
    assert tt["so_phieu_co_his"] == 2 and len(tt["bang_noi_chua_huy"]) == 1
    assert tt["bang_noi_chua_huy"][0]["han_huy"] == han and not tt["bang_noi_chua_huy"][0]["qua_han"]
    assert kho.kiem_nhat_ky()["dat"]


def test_his_tat_ca_hoac_khong_va_nap_lai_can_ly_do(kho, phien, tmp_path):
    """YC-21: một dòng lỗi (mã không có phiếu, khoá không có trong bảng nối, cột thừa) ⇒ KHÔNG nạp ô nào, khoá HIS
    không in ra; nạp lại đổi giá trị đã nạp phải có lý do."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    with pytest.raises(M.TuChoi, match="KHÔNG nạp ô nào"):
        kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "42", "BK01", "1"], ["BN-009", "30", "BK03", "1"]]))
    assert kho.trang_thai_his()["so_phieu_co_his"] == 0
    tep, noi = _his_b(tmp_path)
    _ghi(noi, ["record_id", "ma_his"], [["BN-001", KHOA_HIS["BN-001"]]])  # thiếu khoá của BN-002
    with pytest.raises(M.TuChoi) as e:
        kho.nhap_his(ql, tep, bang_noi=noi, khoa="ma_his")
    assert "KHÔNG có trong bảng nối" in str(e.value) and KHOA_HIS["BN-002"] not in str(e.value)
    assert kho.trang_thai_his()["so_phieu_co_his"] == 0
    thua = _ghi(tmp_path / "ngoai" / "his_thua.csv", ["record_id", "tg_cho", "ma_ban", "tt_ghep", "ghi_chu_his"],
                [["BN-001", "42", "BK01", "1", "x"]])  # fmt: skip
    with pytest.raises(M.TuChoi, match="thừa"):
        kho.nhap_his(ql, thua)
    with pytest.raises(M.TuChoi, match="bảng nối"):
        kho.nhap_his(ql, tep, bang_noi=noi)  # thiếu --khoa
    kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "42", "BK01", "1"], ["BN-002", "35", "BK02", "1"]]))
    lai = _his_a(tmp_path, [["BN-001", "45", "BK01", "1"]], ten="his_lai.csv")
    with pytest.raises(M.TuChoi, match="--ly-do"):
        kho.nhap_his(ql, lai)
    kq = kho.nhap_his(ql, lai, ly_do="HIS xuất lại sau đối soát giờ quầy")
    assert kq["so_o_doi"] == 1 and kho.gia_tri_chot(ql, "BN-001")["tg_cho"] == "45"


def test_his_phat_hien_khoang_va_luat_chi_lop_his(kho, phien, tmp_path):
    """YC-21: giá trị HIS ngoài khoảng và luật DQ chỉ tham chiếu lớp HIS (kiểu DQ08) được báo sau khi nạp."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    kq = kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "700", "BK01", "1"], ["BN-002", "2000", "BK02", "2"]]))
    ma = {(x["record_id"], x["ma"]) for x in kq["phat_hien"]}
    assert ("BN-001", "luat_DQ08") in ma and ("BN-002", "tren_khoang") in ma


def test_huy_bang_noi_can_bien_ban_va_tep_da_huy(kho, phien, tmp_path):
    """YC-21: ghi nhận huỷ bảng nối cần biên bản; tệp còn ở đường dẫn ⇒ từ chối; huỷ xong ⇒ trạng thái «đã huỷ»,
    không ghi nhận hai lần."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    tep, noi = _his_b(tmp_path)
    sha = kho.nhap_his(ql, tep, bang_noi=noi, khoa="ma_his")["bang_noi_sha256"]
    with pytest.raises(M.TuChoi, match="VẪN CÒN"):
        kho.huy_bang_noi(ql, sha[:12], "BB-01/2026", tep=noi)
    with pytest.raises(M.TuChoi):
        kho.huy_bang_noi(ql, "xyz", "BB-01/2026")
    with pytest.raises(M.TuChoi):
        kho.huy_bang_noi(ql, sha[:12], "")
    noi.unlink()
    assert kho.huy_bang_noi(ql, sha[:12], "BB-01/2026", tep=noi) == sha
    tt = kho.trang_thai_his()
    assert tt["bang_noi_chua_huy"] == [] and tt["bang_noi_da_huy"] == 1
    with pytest.raises(M.TuChoi, match="đã ghi nhận"):
        kho.huy_bang_noi(ql, sha[:12], "BB-02/2026")
    assert kho.kiem_nhat_ky()["dat"]


def test_his_phat_lai_nhat_ky_bat_sua_ngam(kho, phien, tmp_path):
    """YC-21: sửa ngầm khai báo lớp HIS hay chèn giá trị HIS không qua «nhap-his» ⇒ kiểm nhật ký báo ĐỎ."""
    ql = phien["ql"]
    _hai_phieu_doi_chieu(kho, phien)
    kho.nhap_his(ql, _his_a(tmp_path, [["BN-001", "42", "BK01", "1"], ["BN-002", "35", "BK02", "1"]]))
    assert kho.kiem_nhat_ky()["dat"]
    T._sua_nhat_ky(kho, "UPDATE gia_tri SET gia_tri = '99' WHERE lan = 'his' AND cot = 'tg_cho' "
                        "AND record_id = 'BN-001'")  # fmt: skip
    assert not kho.kiem_nhat_ky()["dat"]
    T._sua_nhat_ky(kho, "UPDATE gia_tri SET gia_tri = '42' WHERE lan = 'his' AND cot = 'tg_cho' "
                        "AND record_id = 'BN-001'")  # fmt: skip
    assert kho.kiem_nhat_ky()["dat"]
    T._sua_nhat_ky(kho, "UPDATE meta SET gia_tri = '[]' WHERE khoa = 'forms_his'")
    assert not kho.kiem_nhat_ky()["dat"]


def test_cli_khoi_tao_lop_his_nhap_his_huy_bang_noi(de_tai, tmp_path, monkeypatch, capsys):
    """YC-21: dòng lệnh khoi-tao --lop-his · nhap-his (bảng nối) · huy-bang-noi; khoá HIS không in ra màn hình."""
    monkeypatch.setattr(M, "_hoi_pin", lambda nhan: "")
    k = str(tmp_path / "may_nhap" / "kho_cli")
    assert M.main(["khoi-tao", "--study", STUDY, "--kho", k, "--quan-ly", "QL01", "--lop-his", "lop_his"]) == M.MA_OK
    kho = M.Kho.mo(STUDY, Path(k))
    ql = kho.dang_nhap("QL01")
    kho.them_nguoi(ql, "NV1", "nhap_lieu_1")
    kho.them_nguoi(ql, "NV2", "nhap_lieu_2")
    _hai_phieu_doi_chieu(kho, {"ql": ql, "n1": kho.dang_nhap("NV1"), "n2": kho.dang_nhap("NV2")})
    tep, noi = _his_b(tmp_path)
    ma = M.main(["nhap-his", "--study", STUDY, "--kho", k, "--boi", "QL01", "--tep", str(tep), "--bang-noi",
                 str(noi), "--khoa", "ma_his"])  # fmt: skip
    ra = capsys.readouterr().out
    assert ma == M.MA_OK and "HUỶ trước" in ra and not any(x in ra for x in KHOA_HIS.values())
    sha = kho.trang_thai_his()["bang_noi_chua_huy"][0]["sha256"]
    noi.unlink()
    assert M.main(["huy-bang-noi", "--study", STUDY, "--kho", k, "--boi", "QL01", "--sha256", sha[:10],
                   "--bien-ban", "BB-01/2026", "--tep", str(noi)]) == M.MA_OK  # fmt: skip
    assert M.main(["khai-lop-his", "--study", STUDY, "--kho", k, "--boi", "QL01", "--form", "ket_qua_xn",
                   "--ly-do", "thử"]) == M.MA_TU_CHOI  # fmt: skip


# ───────────────────────────── giao diện web ─────────────────────────────


def test_web_them_sua_lan_lap_va_an_bieu_mau_his(kho, phien):
    """YC-20, YC-21: trang phiếu liệt kê lần lặp + nút thêm; trang lần lặp mới lưu được; biểu mẫu HIS không có ô
    nhập tay trên web."""
    pytest.importorskip("flask")
    import nhap_lieu_cuc_bo_web as WEB  # noqa: PLC0415
    import test_nhap_lieu_cuc_bo_web_20261123 as TW  # noqa: PLC0415

    app = WEB.tao_ung_dung(kho)
    app.config["TESTING"] = True
    kho.tao_phieu(phien["n1"], "BN-001")
    c = app.test_client()
    csrf = TW._vao(c, "NV1", "1357")
    html = c.get("/phieu/BN-001").get_data(as_text=True)
    assert "Thêm lần lặp" in html and "/phieu/BN-001/lan1/lop_his" not in html
    r = c.get("/phieu/BN-001/lan1/ket_qua_xn/lap/moi")
    assert r.status_code == 200 and 'name="f__xn_ngay"' in r.get_data(as_text=True)
    du = {"_csrf": csrf, "hanh_dong": "luu", "hien": ["xn_ngay", "xn_gt", "xn_loai___1", "xn_loai___2"],
          "f__xn_ngay": "2026-03-01", "f__xn_gt": "50", "f__xn_loai___1": "1"}  # fmt: skip
    r = c.post("/phieu/BN-001/lan1/ket_qua_xn/lap/moi", data=du)
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    (k, g), = kho.ds_lan_lap(phien["n1"], "BN-001", "lan1", "ket_qua_xn")
    assert (k, g["xn_gt"], g["xn_loai___1"]) == (1, "50", "1")
    assert "2026-03-01" in c.get("/phieu/BN-001").get_data(as_text=True)
    r = c.post("/phieu/BN-001/lan1/ket_qua_xn/lap/moi", data={**du, "f__xn_ngay": ""})
    assert r.status_code == 422  # lần lặp thiếu ngày không lưu
    r = c.post("/phieu/BN-001/lan1/ket_qua_xn/lap/1/xoa", data={"_csrf": csrf, "ly_do": "nhập trùng"})
    assert r.status_code == 302 and kho.ds_lan_lap(phien["n1"], "BN-001", "lan1", "ket_qua_xn") == []


# ───────────────────────────── đường Excel ─────────────────────────────


def _mau(tmp_path: Path, ten="mau.xlsx") -> Path:
    ra = tmp_path / "ngoai" / ten
    assert N.main(["mau", "--study", STUDY, "--ra", str(ra), "--so-dong", "30"]) == N.MA_OK
    return ra


HIS_X = [{"record_id": "BN-001", "tg_cho": 42, "ma_ban": "BK01", "tt_ghep": 1},
         {"record_id": "BN-002", "tg_cho": 35, "ma_ban": "BK02", "tt_ghep": 1}]  # fmt: skip


def _dien(mau: Path, ra: Path, goc: list[dict], lap: list[dict], his: list[dict] | None = None) -> Path:
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.load_workbook(mau)
    for trang, ds in (("sang_loc", goc), ("ket_qua_xn", lap), ("lop_his", HIS_X if his is None else his)):
        ws = wb[trang]
        ten_cot = {ws.cell(1, j).value: j for j in range(1, ws.max_column + 1)}
        for i, hang in enumerate(ds):
            for k, v in hang.items():
                ws.cell(N.DONG_DAU + i, ten_cot[k], v)
    ra.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ra)
    return ra


GOC_X = [{"record_id": "BN-001", "tuoi": 55, "du_tieu_chuan": 1, "so_lan_xn": 2},
         {"record_id": "BN-002", "tuoi": 61, "du_tieu_chuan": 1, "so_lan_xn": 1}]  # fmt: skip
LAP_X = [{"record_id": "BN-001", "xn_ngay": date(2026, 5, 20), "xn_gt": 62.5},
         {"record_id": "BN-002", "xn_ngay": date(2026, 4, 11), "xn_gt": 40, "xn_loai___1": 1},
         {"record_id": "BN-001", "xn_ngay": date(2026, 3, 1), "xn_gt": 50, "xn_loai___1": 1}]  # fmt: skip


def test_excel_mau_co_trang_lap_khong_kiem_trung_ma(de_tai, tmp_path):
    """YC-20: mẫu Excel có trang riêng cho form lặp, cột mã KHÔNG có kiểm «không trùng» (một mã nhiều hàng); .sav bị
    từ chối khi đề tài có form lặp."""
    openpyxl = pytest.importorskip("openpyxl")
    p = _mau(tmp_path)
    wb = openpyxl.load_workbook(p)
    assert "ket_qua_xn" in wb.sheetnames
    ws = wb["ket_qua_xn"]
    assert not any("COUNTIF" in (dv.formula1 or "") for dv in ws.data_validations.dataValidation)
    assert any("COUNTIF" in (dv.formula1 or "") for dv in wb["sang_loc"].data_validations.dataValidation)
    assert "TRANG LẶP" in str(ws.cell(N.DONG_NHAN, 1).value)
    meta = N._doc_meta(wb)
    assert meta["trang_lap"] == {"ket_qua_xn": "ket_qua_xn"}
    assert N.main(["mau", "--study", STUDY, "--dang", "sav", "--ra", str(tmp_path / "ngoai" / "m.sav")]) == \
        N.MA_TU_CHOI


def test_excel_nhap_lap_xuat_dang_dai_qua_xoay(de_tai, tmp_path):
    """YC-20: Excel có trang lặp (thứ tự hàng tuỳ ý) ⇒ kiểm từng lần + cấu trúc, CSV dạng dài xếp theo ngày, tự kiểm
    bằng chính lệnh xoay; trường đếm ≠ số hàng lặp ⇒ LỖI, không ghi CSV; hàng lặp của mã không có hàng gốc ⇒ LỖI."""
    mau = _mau(tmp_path)
    p = _dien(mau, tmp_path / "ngoai" / "lan1.xlsx", GOC_X, LAP_X)
    ra = tmp_path / "ngoai" / "ra1"
    assert N.main(["nhap", "--study", STUDY, "--excel", str(p), "--ra", str(ra)]) == N.MA_OK
    bc = json.loads((ra / "lan1_bao_cao_nhap.json").read_text(encoding="utf-8"))
    assert bc["dang"] == "dai" and bc["so_lan_lap"] == {"ket_qua_xn": 3} and "bien_phai_sinh xoay" in \
        bc["tu_kiem_doc_bang"]
    with open(ra / "lan1.csv", encoding="utf-8", newline="") as f:
        lap = [r for r in csv.DictReader(f) if r[NLL.COT_INSTRUMENT]]
    assert [(r["record_id"], r[NLL.COT_INSTANCE], r["xn_ngay"], r["xn_loai___1"]) for r in lap] == [
        ("BN-001", "1", "2026-03-01", "1"), ("BN-001", "2", "2026-05-20", "0"), ("BN-002", "1", "2026-04-11", "1")]
    sai = _dien(mau, tmp_path / "ngoai" / "sai.xlsx", [{**GOC_X[0], "so_lan_xn": 3}, GOC_X[1]], LAP_X)
    ra2 = tmp_path / "ngoai" / "ra2"
    assert N.main(["nhap", "--study", STUDY, "--excel", str(sai), "--ra", str(ra2)]) == N.MA_LOI
    bc = json.loads((ra2 / "sai_bao_cao_nhap.json").read_text(encoding="utf-8"))
    assert "dem_lap_khac_so_lan" in {x["ma"] for x in bc["phat_hien"]} and not (ra2 / "sai.csv").exists()
    mo_coi = _dien(mau, tmp_path / "ngoai" / "mo_coi.xlsx", GOC_X,
                   [*LAP_X, {"record_id": "BN-00l", "xn_ngay": date(2026, 2, 2), "xn_gt": 10}])  # fmt: skip
    ra3 = tmp_path / "ngoai" / "ra3"
    assert N.main(["nhap", "--study", STUDY, "--excel", str(mo_coi), "--ra", str(ra3)]) == N.MA_LOI
    bc = json.loads((ra3 / "mo_coi_bao_cao_nhap.json").read_text(encoding="utf-8"))
    assert "lan_lap_khong_co_hang_goc" in {x["ma"] for x in bc["phat_hien"]}


def test_excel_lap_kiem_gia_tri_tung_lan(de_tai, tmp_path):
    """YC-20: giá trị lần lặp ngoài khoảng và luật DQ của form lặp ⇒ TRUY VẤN mang cột «trường#k»; thiếu ngày ⇒ LỖI."""
    mau = _mau(tmp_path)
    lap = [{"record_id": "BN-001", "xn_ngay": date(2026, 3, 1), "xn_gt": 95},
           {"record_id": "BN-001", "xn_gt": 50},
           {"record_id": "BN-002", "xn_ngay": date(2026, 4, 11), "xn_gt": 140}]  # fmt: skip
    p = _dien(mau, tmp_path / "ngoai" / "gt.xlsx", GOC_X, lap)
    ra = tmp_path / "ngoai" / "ra"
    assert N.main(["nhap", "--study", STUDY, "--excel", str(p), "--ra", str(ra)]) == N.MA_LOI
    ph = json.loads((ra / "gt_bao_cao_nhap.json").read_text(encoding="utf-8"))["phat_hien"]
    co = {(x["ma"], x["cot"], x["ma_nc"]) for x in ph}
    assert ("luat_DQ01", "xn_gt#1", "BN-001") in co
    assert ("tren_khoang", "xn_gt#1", "BN-002") in co
    assert ("lan_lap_thieu_ngay", "xn_ngay#2", "BN-001") in co


def test_excel_lap_vuot_so_o_la_loi_khong_cat_bot(de_tai, tmp_path):
    """YC-20: số hàng lặp của một mã vượt trần `so_o` khai ở `_nhom-lap.csv` ⇒ LỖI (xoay sẽ chặn), không ghi CSV, máy
    không cắt bớt."""
    mau = _mau(tmp_path)
    lap = [{"record_id": "BN-001", "xn_ngay": date(2026, 3, i + 1), "xn_gt": 20 + i} for i in range(6)]
    p = _dien(mau, tmp_path / "ngoai" / "vuot.xlsx", [{**GOC_X[0], "so_lan_xn": 6}],
              lap, his=[HIS_X[0]])  # fmt: skip
    ra = tmp_path / "ngoai" / "ra"
    assert N.main(["nhap", "--study", STUDY, "--excel", str(p), "--ra", str(ra)]) == N.MA_LOI
    ph = json.loads((ra / "vuot_bao_cao_nhap.json").read_text(encoding="utf-8"))["phat_hien"]
    assert ("lan_lap_vuot_so_o", "BN-001") in {(x["ma"], x["ma_nc"]) for x in ph}
    assert not (ra / "vuot.csv").exists()


def test_excel_so_sanh_nhap_kep_lap_ghep_theo_ngay(de_tai, tmp_path):
    """YC-20: nhập kép Excel — hàng lặp hai bản theo thứ tự khác nhau ghép theo NGÀY; chỉ ô thật sự khác báo lệch."""
    mau = _mau(tmp_path)
    l1 = _dien(mau, tmp_path / "ngoai" / "lan1.xlsx", GOC_X, LAP_X)
    lap2 = [{**LAP_X[2]}, {**LAP_X[1]}, {**LAP_X[0], "xn_gt": 26.5}]
    l2 = _dien(mau, tmp_path / "ngoai" / "lan2.xlsx", GOC_X, lap2)
    ra = tmp_path / "ngoai" / "kep"
    assert N.main(["so-sanh", "--study", STUDY, "--excel1", str(l1), "--excel2", str(l2), "--ra", str(ra)]) == \
        N.MA_LOI
    with open(ra / "NHAP_KEP_chi_tiet.csv", encoding="utf-8", newline="") as f:
        lech = list(csv.DictReader(f))
    assert [(x["ma_nc"], x["cot"], x["gia_tri_lan1"], x["gia_tri_lan2"]) for x in lech] == [
        ("BN-001", "xn_gt#2", "62.5", "26.5")]
    tom = json.loads((ra / "NHAP_KEP_tom_tat.json").read_text(encoding="utf-8"))
    assert tom["lech_theo_bien"] == {"xn_gt": {"so_o": 3, "so_lech": 1}}
    l3 = _dien(mau, tmp_path / "ngoai" / "lan3.xlsx", GOC_X, list(reversed(LAP_X)))
    assert N.main(["so-sanh", "--study", STUDY, "--excel1", str(l1), "--excel2", str(l3), "--ra",
                   str(tmp_path / "ngoai" / "kep2")]) == N.MA_OK  # fmt: skip


def test_bang_khong_co_lap_giu_hanh_vi_cu():
    """YC-20: `Bang` dựng theo cách cũ (8 tham số) vẫn chạy — trường lặp mặc định rỗng, không nạp lõi lặp."""
    b = N.Bang([], {}, {}, {}, [], {}, {}, [])
    assert b.lap == {} and b.cot_lap_co == [] and b.nhom_lap == {} and b.dm_xoay is None
    assert sqlite3.sqlite_version  # môi trường có sqlite (kho cục bộ)
