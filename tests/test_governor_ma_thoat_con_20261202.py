# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR đọc ĐÚNG hợp đồng mã thoát của công cụ con (02/12/2026).

Sự cố (đo 02/12/2026, lượt `governor_nghien_cuu.py luot` trên đề tài BTM): `nhat_quan_xuyen_cong.py` trả mã 2 = BLOCK
(có LỆCH CỨNG — JSON vẫn đầy đủ, là KẾT QUẢ ĐO) nhưng governor chỉ đọc JSON khi mã 0/1 ⇒ lệch cứng thật («hợp đồng SAP»)
bị báo thành ⚪ «không đo được nhất quán (mã 2)», không vào nhóm vỡ khoá. `buoc_dang_mo.py` cũng có mã 2 (có chỗ không
đo được trên đường quyết định, JSON vẫn đủ) và bị bỏ cả thông tin khâu. Nguyên nhân gốc: fixture test cũ cho trường hợp
lệch cứng dùng mã 1 — không khớp công cụ thật nên lỗi không bị bắt.

Test khoá:
  • nhất quán: mã 2 + BLOCK ⇒ LỆCH CỨNG vào «vỡ khoá», không thành ⚪; mã 3 ⇒ ⚪; mã lệch nội dung JSON ⇒ ⚪
    (fail-closed);
  • khâu đang mở: mã 2 ⇒ vẫn đọc khâu + ghi ⚪; mã lệch `ma_thoat` ⇒ ⚪; mã 3 ⇒ ⚪;
  • HỢP ĐỒNG THẬT: chạy `main()` của chính hai công cụ (dữ liệu giả trong thư mục tạm) rồi đưa (mã, đầu ra) thật vào
    governor — đổi hợp đồng mã thoát ở công cụ mà quên governor thì test đỏ.
Ngoại tuyến, không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import buoc_dang_mo as BDM  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402

ST = "de-tai-ma-thoat"
CONG = [f"G{i}" for i in range(11)]


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def _bdm(ma=1, dang_mo="G2"):
    return {"khau_dang_mo": dang_mo, "khau_can_hoan_thien": dang_mo, "ma_thoat": ma,
            "cong": [{"gate": g, "da_khoa": g in ("G0", "G1"), "co_tai_lieu": g in ("G0", "G1")} for g in CONG],
            "chua_lam_tiep": [], "khoa_ngoai_thu_tu": [], "danh_sach_khoa": []}


def _mac_dinh():
    """Mọi lệnh đo trong LENH_DUOC_GOI trả kết quả «sạch» đúng hợp đồng — test chỉ thay đúng lệnh cần soi."""
    return {
        ("buoc_dang_mo.py", None): (1, _j(_bdm()), ""),
        ("hoi_dong_cong.py", "trach-nhiem"): (0, _j({"agent_con_viec": [], "cho_nguoi": [], "chua_phan_cong": [],
                                                     "cho_cong_truoc": []}), ""),
        ("so_khoa.py", "kiem"): (0, "🟢 sổ khoá nguyên vẹn", ""),
        ("capa.py", "ds"): (0, "", ""),
        ("nhat_quan_xuyen_cong.py", None): (0, _j({"thong_so": [], "trang_thai_g10": "PASS"}), ""),
        ("hop_dong_sap.py", "kiem"): (0, _j({"hop_le": True}), ""),
        ("cham_diem_nghien_cuu.py", None): (0, _j({"cong": [], "dem": {}, "diem_de_tai": None}), ""),
        ("quan_tri_du_lieu.py", None): (0, _j({"ket_luan": "DAT", "muc": []}), ""),
        ("phan_tich_tac_dong.py", None): (0, _j({"muc_do": "THAP", "anh_huong": [], "trinh_tu": []}), ""),
        ("tam_nguyen_tac_de_cuong.py", None): (0, _j({"tong": {"xanh": 1, "do": 0, "chua_do": 0,
                                                              "khong_ap_dung": 0}, "o": {}}), ""),
        # 03/12/2026 — bước 2: ⑧ chuẩn khoá gói ký · ⑭ kiểm toán chuẩn khoá (mặc định «sạch»)
        ("chuan_khoa.py", "kiem"): (0, _j({"ket": "DAT", "do": [], "chua_do": [], "bam": "c" * 64}), ""),
        ("chuan_khoa.py", "kiem-toan"): (0, _j({"khau": [], "dem": {}, "loi": [], "ket_luan": "DAT"}), ""),
        # 03/12/2026 — bước 4: ⑮ hiệu lực biện pháp khoá (mặc định «sạch»)
        ("so_khoa.py", "hieu-luc"): (0, _j({"ket": "DAT", "moc": "2026-12-03T13:00:00Z", "do": [], "viec_he": [],
                                            "loi": [], "truoc_moc": {}, "sau_moc": {}, "lap_lai_cung_loai": {}}), ""),
    }


def _do(thay=None):
    """Một lượt đo một đề tài; `thay` = {(công cụ, lệnh con): (mã, stdout, stderr)}."""
    bang = _mac_dinh()
    bang.update(thay or {})

    def chay(lenh, _giay):
        con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
        return bang[(lenh[0], con)]

    return G.do_mot_de_tai(ST, chay, [])


def _mo_ta(kq, nhom, nguon=None):
    return [x["mo_ta"] for x in kq[nhom] if nguon is None or x["nguon"] == nguon]


_NQ_BLOCK = {"thong_so": [{"ma": "co_mau", "muc": "lech_cung", "ten": "Cỡ mẫu", "ghi_chu": "G3 ≠ đề cương"},
                          {"ma": "ket_cuc_chinh", "muc": "lech_mem", "ten": "Kết cục chính", "ghi_chu": "lệch mềm"}],
             "trang_thai_g10": "BLOCK"}


# ───────────────────────────────────────────────────────────────────────────── nhất quán xuyên cổng
def test_nhat_quan_ma_2_block_la_vo_khoa_khong_phai_khong_do():
    kq = _do({("nhat_quan_xuyen_cong.py", None): (2, _j(_NQ_BLOCK), "")})
    assert any("LỆCH CỨNG Cỡ mẫu" in x for x in _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong"))
    assert any("lech_mem: Kết cục chính" in x for x in _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong"))
    assert not _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")
    assert G.ket_luan(kq) == "VO_KHOA"


def test_nhat_quan_ma_3_la_khong_do():
    kq = _do({("nhat_quan_xuyen_cong.py", None): (3, "", "KHÔNG ĐO ĐƯỢC: bộ đối chiếu hỏng")})
    assert any("mã 3" in x and "bộ đối chiếu hỏng" in x for x in _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong"))
    assert not _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong")


def test_nhat_quan_ma_lech_noi_dung_la_khong_do():
    # Mã 0 (PASS) mà JSON nói BLOCK — đầu ra mâu thuẫn ⇒ không tin, ⚪ (không bao giờ xanh, không đoán chiều).
    kq = _do({("nhat_quan_xuyen_cong.py", None): (0, _j(_NQ_BLOCK), "")})
    assert _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")
    assert not _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong")
    # Thiếu trạng thái G10 ⇒ cũng ⚪.
    kq = _do({("nhat_quan_xuyen_cong.py", None): (0, _j({"thong_so": []}), "")})
    assert _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")


def test_nhat_quan_ma_1_review_la_viec_he():
    nq = {"thong_so": [{"ma": "alpha", "muc": "chua_du", "ten": "alpha", "ghi_chu": "chưa đủ nơi để so"}],
          "trang_thai_g10": "REVIEW"}
    kq = _do({("nhat_quan_xuyen_cong.py", None): (1, _j(nq), "")})
    assert any("chua_du: alpha" in x for x in _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong"))
    assert not _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")


_NQ_SAP = {"thong_so": [{"ma": "hop_dong_sap", "muc": "lech_cung", "ten": "Hợp đồng SAP", "ghi_chu": "SAP đã đổi"}],
           "trang_thai_g10": "BLOCK"}
_SAP_SAI = (1, _j({"hop_le": False, "loi": ["SAP đã ĐỔI sau khi lập hợp đồng"]}), "")


def test_r14_hop_dong_sap_lech_la_viec_he_khong_trung_khi_g4_chua_khoa():
    # Đúng ca BTM 02/12/2026: G4 có tài liệu nhưng chưa khoá ⇒ R-14 «hợp đồng SAP lệch SAP ⇒ việc hệ»; ⑥ đo trực tiếp ⇒
    # nhất quán KHÔNG ghi trùng, KHÔNG thành vỡ khoá.
    bdm = _bdm()
    bdm["cong"] = [dict(c, co_tai_lieu=c["co_tai_lieu"] or c["gate"] == "G4") for c in bdm["cong"]]
    kq = _do({("buoc_dang_mo.py", None): (1, _j(bdm), ""), ("nhat_quan_xuyen_cong.py", None): (2, _j(_NQ_SAP), ""),
              ("hop_dong_sap.py", "kiem"): _SAP_SAI})
    assert not _mo_ta(kq, "vo_khoa")
    assert not _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong") and not _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")
    assert [x for x in _mo_ta(kq, "viec_he", "hop_dong_sap") if "SAP đã ĐỔI" in x]


def test_r14_hop_dong_sap_vo_khoa_khi_g4_da_khoa():
    bdm = _bdm(dang_mo="G5")
    bdm["cong"] = [dict(c, da_khoa=c["gate"] in ("G0", "G1", "G2", "G3", "G4"),
                        co_tai_lieu=c["gate"] in ("G0", "G1", "G2", "G3", "G4")) for c in bdm["cong"]]
    bdm["khau_can_hoan_thien"] = "G5"
    kq = _do({("buoc_dang_mo.py", None): (1, _j(bdm), ""), ("nhat_quan_xuyen_cong.py", None): (2, _j(_NQ_SAP), ""),
              ("hop_dong_sap.py", "kiem"): _SAP_SAI})
    assert [x for x in _mo_ta(kq, "vo_khoa", "hop_dong_sap") if "SAP đã ĐỔI" in x]
    assert not _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong")


def test_r14_hop_dong_sap_khi_chua_co_tai_lieu_g4_la_viec_he_tu_nhat_quan():
    kq = _do({("nhat_quan_xuyen_cong.py", None): (2, _j(_NQ_SAP), "")})
    assert any("lech_cung: Hợp đồng SAP" in x for x in _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong"))
    assert not _mo_ta(kq, "vo_khoa")


# ───────────────────────────────────────────────────────────────────────────── khâu đang mở
def test_buoc_dang_mo_ma_2_van_doc_khau_va_ghi_khong_do():
    kq = _do({("buoc_dang_mo.py", None): (2, _j(_bdm(ma=2)), "")})
    assert kq["khau_dang_mo"] == "G2" and kq["da_khoa"] == ["G0", "G1"]
    assert any("không đo được trên đường quyết định" in x for x in _mo_ta(kq, "khong_do", "buoc_dang_mo"))
    assert G.ket_luan(kq) != "DA_KHOA_HET"


def test_buoc_dang_mo_ma_lech_noi_dung_hoac_3_la_khong_do():
    # Mã 3 = công cụ hỏng ⇒ KHÔNG tin đầu ra kể cả khi JSON tự khai «ma_thoat: 3» (fail-closed).
    for rc, bdm in ((1, _bdm(ma=0)), (2, _bdm(ma=1)), (3, _bdm(ma=1)), (3, _bdm(ma=3))):
        kq = _do({("buoc_dang_mo.py", None): (rc, _j(bdm), "")})
        assert any(f"mã {rc}" in x for x in _mo_ta(kq, "khong_do", "buoc_dang_mo")), rc
        assert kq["khau_dang_mo"] is None, rc


# ───────────────────────────────────────────────────────────────────────────── hợp đồng với công cụ THẬT
def _de_tai_tam(tmp_path):
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    return out


def test_hop_dong_that_nhat_quan_block(monkeypatch, tmp_path, capsys):
    _de_tai_tam(tmp_path)
    monkeypatch.setattr(NQ, "BASE", tmp_path)
    ket = {"study": ST, "thiet_ke": None, "thong_so": [
        {"ma": "co_mau", "muc": NQ.MUC_LECH_CUNG, "ten": "Cỡ mẫu", "ghi_chu": "G3 ≠ đề cương", "nguon": []}]}
    monkeypatch.setattr(NQ, "doi_chieu", lambda _out, _st: ket)
    rc = NQ.main(["--study", ST, "--json"])
    out = capsys.readouterr().out
    assert rc == 2  # hợp đồng thật: có lệch cứng ⇒ BLOCK ⇒ mã 2
    kq = _do({("nhat_quan_xuyen_cong.py", None): (rc, out, "")})
    assert any("LỆCH CỨNG Cỡ mẫu" in x for x in _mo_ta(kq, "vo_khoa", "nhat_quan_xuyen_cong"))
    assert not _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")


def test_hop_dong_that_nhat_quan_pass_va_hong(monkeypatch, tmp_path, capsys):
    _de_tai_tam(tmp_path)
    monkeypatch.setattr(NQ, "BASE", tmp_path)
    ket = {"study": ST, "thiet_ke": None, "thong_so": [
        {"ma": m, "muc": NQ.MUC_KHOP, "ten": m, "ghi_chu": "", "nguon": []} for m in ("thiet_ke", "co_mau", "alpha")]}
    monkeypatch.setattr(NQ, "doi_chieu", lambda _out, _st: ket)
    rc = NQ.main(["--study", ST, "--json"])
    kq = _do({("nhat_quan_xuyen_cong.py", None): (rc, capsys.readouterr().out, "")})
    assert rc == 0 and not _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")

    def hong(_out, _st):
        raise RuntimeError("giả lập hỏng")

    monkeypatch.setattr(NQ, "doi_chieu", hong)
    rc = NQ.main(["--study", ST, "--json"])
    cap = capsys.readouterr()
    kq = _do({("nhat_quan_xuyen_cong.py", None): (rc, cap.out, cap.err)})
    assert rc == 3 and _mo_ta(kq, "khong_do", "nhat_quan_xuyen_cong")


def test_hop_dong_that_buoc_dang_mo_ma_2(monkeypatch, tmp_path, capsys):
    _de_tai_tam(tmp_path)
    monkeypatch.setattr(BDM, "phan_tich", lambda _st, _out: _bdm(ma=2))
    rc = BDM.main(["--study", ST, "--json", "--goc", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 2  # hợp đồng thật: main trả đúng `ma_thoat` của phân tích
    kq = _do({("buoc_dang_mo.py", None): (rc, out, "")})
    assert kq["khau_dang_mo"] == "G2"
    assert any("không đo được trên đường quyết định" in x for x in _mo_ta(kq, "khong_do", "buoc_dang_mo"))
