# -*- coding: utf-8 -*-
"""GOVERNOR ⑫ — ô 🔴/⚪ của MA TRẬN 8 NGUYÊN TẮC đề cương thành việc đúng nhóm, theo đúng thứ tự khâu (03/12/2026).

Sự cố thật (CAPA-20261203-01 của btm-dtd2-ngoai-tru-BVQY175): TN-QC-10 ⚪ (sổ rủi ro G1 thiếu khâu phân tích số liệu và
khâu sai lệch) nằm im từ 01/12 — governor không đọc ma trận nên ô ⚪ không thành việc của ai; bác sĩ phải tự hỏi mới lộ.
Bác sĩ (03/12/2026): «Làm A,B mở CAPA cho P1;Tiếp tục nâng cấp».

Test khoá:
  • ô ⚪ hệ làm được ⇒ MỘT việc hệ gộp/đề tài (không bao giờ im, không bao giờ xanh);
  • ô 🔴 không gắn khâu ⇒ việc hệ «sửa tại nguồn»;
  • ô thuộc khâu chưa tới lượt (mã cổng Gn-… hoặc _MT_KHAU) ⇒ ⏳, không thành việc người/việc hệ trước khâu trước;
  • mã cổng của khâu hiện hành và «NQ:» ⇒ bỏ (② và ⑤ đã đo đúng chỗ) — không ghi trùng;
  • «HDKH:» ⇒ MỘT việc người (vai PI — triệu tập Hội đồng Khoa học máy tính phí là quyền bác sĩ); còn CAPA mở ⇒ ⏳;
  • mã thoát lệch tổng JSON / rác ⇒ ⚪ không đo được.
Bộ chạy lệnh được TIÊM (ngoại tuyến). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402

ST = "de-tai-mt"
CONG = [f"G{i}" for i in range(11)]


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def _bdm(dang_mo="G2", khoa=("G0", "G1")):
    return {"khau_dang_mo": dang_mo, "khau_can_hoan_thien": dang_mo, "ma_thoat": 1 if dang_mo else 0,
            "cong": [{"gate": g, "da_khoa": g in khoa, "co_tai_lieu": g in khoa} for g in CONG],
            "chua_lam_tiep": [], "khoa_ngoai_thu_tu": [], "danh_sach_khoa": []}


def _mt(o, ma=None, xanh=5):
    """`o` = {phần: {nguyên tắc: [(mã, trạng thái), …]}} ⇒ (mã thoát, JSON) đúng hợp đồng tam_nguyen_tac_de_cuong."""
    oo = {ph: {nt: {"trang_thai": "chua_do", "phep_do": [{"ma": m, "trang_thai": t, "chi_tiet": [f"chi tiết {m}"]}
                                                         for m, t in ds]}
               for nt, ds in hang.items()} for ph, hang in o.items()}
    tt = [t for hang in o.values() for ds in hang.values() for _m, t in ds]
    tong = {"xanh": xanh, "do": tt.count("do"), "chua_do": tt.count("chua_do"), "khong_ap_dung": 0}
    rc = 1 if tong["do"] else 2 if tong["chua_do"] else 0
    return (rc if ma is None else ma, _j({"tong": tong, "o": oo}), "")


def _bang(bdm=None, capa="", mt=None):
    return {
        ("buoc_dang_mo.py", None): (1, _j(bdm or _bdm()), ""),
        ("hoi_dong_cong.py", "trach-nhiem"): (0, _j({"agent_con_viec": [], "cho_nguoi": [], "chua_phan_cong": [],
                                                     "cho_cong_truoc": []}), ""),
        ("so_khoa.py", "kiem"): (0, "🟢 sổ khoá nguyên vẹn", ""),
        ("capa.py", "ds"): (0, capa, ""),
        ("nhat_quan_xuyen_cong.py", None): (0, _j({"thong_so": [], "trang_thai_g10": "PASS"}), ""),
        ("hop_dong_sap.py", "kiem"): (0, _j({"hop_le": True}), ""),
        ("cham_diem_nghien_cuu.py", None): (0, _j({"cong": [], "dem": {}, "diem_de_tai": None}), ""),
        ("quan_tri_du_lieu.py", None): (0, _j({"ket_luan": "DAT", "muc": []}), ""),
        ("phan_tich_tac_dong.py", None): (0, _j({"muc_do": "THAP", "anh_huong": [], "trinh_tu": []}), ""),
        ("tam_nguyen_tac_de_cuong.py", None): mt if mt is not None else _mt({}),
        # 03/12/2026 — bước 2: ⑧ chuẩn khoá gói ký · ⑭ kiểm toán chuẩn khoá (mặc định «sạch»)
        ("chuan_khoa.py", "kiem"): (0, _j({"ket": "DAT", "do": [], "chua_do": [], "bam": "c" * 64}), ""),
        ("chuan_khoa.py", "kiem-toan"): (0, _j({"khau": [], "dem": {}, "loi": [], "ket_luan": "DAT"}), ""),
        # 03/12/2026 — bước 4: ⑮ hiệu lực biện pháp khoá (mặc định «sạch»)
        ("so_khoa.py", "hieu-luc"): (0, _j({"ket": "DAT", "moc": "2026-12-03T13:00:00Z", "do": [], "viec_he": [],
                                            "loi": [], "truoc_moc": {}, "sau_moc": {}, "lap_lai_cung_loai": {}}), ""),
    }


def _do(**kw):
    bang = _bang(**kw)
    goi = []

    def chay(lenh, _giay):
        goi.append(list(lenh))
        con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
        return bang[(lenh[0], con)]

    kq = G.do_mot_de_tai(ST, chay, [])
    kq["_goi"] = goi
    return kq


def _cua(kq, nhom):
    return [x for x in kq[nhom] if x["nguon"] == "ma_tran_8nt"]


def _moi_nhom(kq):
    return {n: len(_cua(kq, n)) for n in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "khong_do")}


# ───────────────────────────────────────────────────────────────────────────── đo được / không đo được
def test_ma_tran_sach_khong_sinh_viec_va_goi_dung_lenh():
    kq = _do()
    assert kq["ma_tran"] == {"ket": "DO_DUOC", "tong": {"xanh": 5, "do": 0, "chua_do": 0, "khong_ap_dung": 0}}
    assert sum(_moi_nhom(kq).values()) == 0
    assert ["tam_nguyen_tac_de_cuong.py", "--study", ST, "--json"] in kq["_goi"]
    assert any("tam_nguyen_tac_de_cuong.py" in v["lenh"] for v in kq["vet"])


@pytest.mark.parametrize("ra", [
    _mt({"sap": {"kiem_soat_cl": [("TN-QC-10", "chua_do")]}}, ma=0),  # mã 0 mà JSON có ⚪ ⇒ lệch hợp đồng
    _mt({"sap": {"kiem_soat_cl": [("TN-QC-10", "do")]}}, ma=2),  # mã 2 mà JSON có đỏ
    (3, "", "Traceback"),
    (0, "rác không phải JSON", ""),
    (2, _j({"tong": {"do": 0, "chua_do": 1}}), ""),  # thiếu «o»
])
def test_khong_doc_duoc_la_xam(ra):
    kq = _do(mt=ra)
    assert kq["ma_tran"] == {"ket": "KHONG_DO"}
    assert _moi_nhom(kq) == {"vo_khoa": 0, "viec_he": 0, "cho_toi_luot": 0, "cho_nguoi": 0, "khong_do": 1}
    assert "ma trận 8 nguyên tắc đề cương: ⚪ chưa đọc được" in G._tom_tat_os(kq)


# ───────────────────────────────────────────────────────────────────────────── ô ⚪ / 🔴 hệ làm được
def test_o_xam_he_lam_duoc_gop_mot_viec_he_dem_dung():
    """Ca thật BTM 03/12: TN-QC-10 ⚪ ở hai ô (sap × kiểm soát CL, sailech × kiểm soát CL) + TN-DD-04 ⚪ ⇒ MỘT việc hệ
    nêu đủ hai mã, TN-QC-10 đếm 2 ô — không bao giờ im lặng như xanh."""
    kq = _do(mt=_mt({"sap": {"kiem_soat_cl": [("TN-QC-10", "chua_do")]},
                     "sailech": {"kiem_soat_cl": [("TN-QC-10", "chua_do")], "dao_duc": [("TN-DD-04", "chua_do")]}}))
    vh = _cua(kq, "viec_he")
    assert len(vh) == 1 and "còn 2 phép đo ⚪" in vh[0]["mo_ta"]
    assert "TN-QC-10 (2 ô, ⚪)" in vh[0]["mo_ta"] and "TN-DD-04 (1 ô, ⚪)" in vh[0]["mo_ta"]
    assert kq["ket_luan"] == "CO_VIEC_HE"


def test_o_do_khong_gan_khau_la_viec_he_sua_tai_nguon():
    kq = _do(mt=_mt({"tltk": {"trung_thuc": [("TN-KQ-10", "chua_do"), ("TN-KQ-10", "do")]}}))
    vh = _cua(kq, "viec_he")
    assert len(vh) == 1 and vh[0]["mo_ta"].startswith("ô ĐỎ — sửa tại nguồn: TN-KQ-10 (2 ô, 🔴)")


# ───────────────────────────────────────────────────────────────────────────── thứ tự khâu
@pytest.mark.parametrize("ma,tt", [("G5-AUTO-14", "chua_do"), ("DC-PHAI-SINH", "do"), ("TN-KQ-01", "chua_do"),
                                   ("TN-QC-05", "chua_do")])
def test_khau_chua_toi_luot_la_cho(ma, tt):
    """Khâu đang mở G2: phép đo của G5/G6 (mã cổng hoặc _MT_KHAU) ⇒ ⏳ — kể cả ô ĐỎ DC-PHAI-SINH (ca C1a: công thức
    PhieuHopLe chỉ dùng ở G6) không được thành việc hệ/việc người trước khâu trước."""
    kq = _do(mt=_mt({"bien": {"khoa_hoc": [(ma, tt)]}}))
    assert _moi_nhom(kq) == {"vo_khoa": 0, "viec_he": 0, "cho_toi_luot": 1, "cho_nguoi": 0, "khong_do": 0}
    assert "chưa tới lượt" in _cua(kq, "cho_toi_luot")[0]["mo_ta"]


def test_khau_da_toi_luot_thi_o_do_thanh_viec_he():
    """G0–G5 đã khoá, khâu mở G6 ⇒ DC-PHAI-SINH 🔴 là việc hệ thật."""
    kq = _do(bdm=_bdm(dang_mo="G6", khoa=("G0", "G1", "G2", "G3", "G4", "G5")),
             mt=_mt({"bien": {"khoa_hoc": [("DC-PHAI-SINH", "do")]}}))
    assert _moi_nhom(kq)["viec_he"] == 1 and _moi_nhom(kq)["cho_toi_luot"] == 0


@pytest.mark.parametrize("ma", ["G2-AUTO-03", "G1-HUMAN-08", "NQ:dac_ta_phan_tich"])
def test_ma_cong_khau_hien_hanh_va_nq_khong_ghi_trung(ma):
    """Tiêu chí của khâu hiện hành / khâu đã khoá và trục nhất quán xuyên cổng đã được ② / ⑤ đo — không ghi lần hai."""
    kq = _do(mt=_mt({"sap": {"khoa_hoc": [(ma, "chua_do")]}}))
    assert sum(_moi_nhom(kq).values()) == 0


def test_khau_da_khoa_ngoai_thu_tu_khong_phai_chua_toi_luot():
    """G3 đã khoá ngoài thứ tự (khâu mở G2): tiêu chí G3 không bị gắn «chưa tới lượt» — khâu đã khoá do sổ khoá (③)
    canh, nói «chưa tới lượt» về một khâu đã khoá là báo sai trạng thái."""
    kq = _do(bdm=_bdm(dang_mo="G2", khoa=("G0", "G1", "G3")), mt=_mt({"bien": {"khoa_hoc": [("G3-AUTO-01",
                                                                                                "chua_do")]}}))
    assert sum(_moi_nhom(kq).values()) == 0


def test_khong_thay_khau_dang_mo_thi_khong_hoan():
    """Không đo được thứ tự (khâu mở None) ⇒ không ⏳ — ô đỏ vẫn là việc hệ, không bị giấu sau «chưa tới lượt»."""
    kq = _do(bdm=_bdm(dang_mo=None, khoa=tuple(CONG)), mt=_mt({"bien": {"khoa_hoc": [("DC-PHAI-SINH", "do")]}}))
    assert _moi_nhom(kq)["cho_toi_luot"] == 0 and _moi_nhom(kq)["viec_he"] == 1


# ───────────────────────────────────────────────────────────────────────────── Hội đồng Khoa học máy
def test_hdkh_gop_mot_viec_nguoi_vai_pi_kem_lenh_uoc_tinh():
    kq = _do(mt=_mt({"tong_the": {"khach_quan": [("HDKH:1", "chua_do"), ("HDKH:2", "chua_do")],
                                  "khoa_hoc": [("HDKH:1", "chua_do")]}}))
    cn = _cua(kq, "cho_nguoi")
    assert len(cn) == 1 and cn[0]["vai"] == "PI"
    assert "2 mục phiếu Hội đồng Khoa học ⚪ (HDKH:1, HDKH:2)" in cn[0]["mo_ta"]
    assert cn[0]["lenh"] == f"python3 tools/hoi_dong_khoa_hoc.py uoc-tinh --study {ST}"
    assert "tính phí" in cn[0]["mo_ta"] and not _cua(kq, "viec_he")


def test_hdkh_khi_con_capa_mo_la_cho_toi_luot():
    """CAPA mở = đề cương đang sửa ⇒ họp Hội đồng Khoa học trên bản sắp đổi là phí ⇒ ⏳, không trình bác sĩ."""
    kq = _do(capa="CAPA-20261203-01 DANG_KHAC_PHUC chinh G1", mt=_mt({"tong_the": {"khach_quan": [("HDKH:1",
                                                                                                    "chua_do")]}}))
    assert not _cua(kq, "cho_nguoi")
    ch = _cua(kq, "cho_toi_luot")
    assert len(ch) == 1 and "CAPA mở" in ch[0]["mo_ta"]


def test_tom_tat_os_hien_tong_ma_tran():
    kq = _do(mt=_mt({"sap": {"kiem_soat_cl": [("TN-QC-10", "chua_do")]}}, xanh=122))
    assert "ma trận 8 nguyên tắc đề cương: 122 ✅ · 0 🔴 · 1 ⚪ (⚪ là việc hệ phải đo tiếp, không bao giờ xanh)" \
        in G._tom_tat_os(kq)
