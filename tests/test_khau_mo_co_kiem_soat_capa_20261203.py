# -*- coding: utf-8 -*-
"""KHÂU MỞ CÓ KIỂM SOÁT qua CAPA không phải «đã khoá», cũng không phải «vỡ khoá» (03/12/2026).

Sự cố thật (CAPA-20261203-01 của btm-dtd2-ngoai-tru-BVQY175): bác sĩ quyết mở lại G1 để bổ sung sổ rủi ro; sổ khoá ghi
G1 «đang MỞ CÓ KIỂM SOÁT». Nhưng `buoc_dang_mo` không đọc sổ khoá ⇒ G1 vẫn «đã khoá» (chấm sống PASS vì nội dung chưa
đổi), khâu đang mở báo G2; `nguyen_tac_cong thong-bao` báo G1 và G3 «ĐÃ KHOÁ nhưng nay bị chặn» ⇒ governor xếp VỠ KHOÁ,
hòm việc xin bác sĩ «cho qua» cho chính việc sửa bác sĩ vừa ra lệnh; governor còn ghi dòng tổng «sổ khoá … nguyên vẹn 2
cổng» thành một việc hệ. Bác sĩ (03/12/2026): «Làm A,B mở CAPA cho P1;Tiếp tục nâng cấp».

Test khoá:
  • buoc_dang_mo: cổng mở bởi CAPA ⇒ da_khoa False (giữ da_khoa_song), là KHÂU CẦN HOÀN THIỆN, chặn danh sách ký phía
    sau, không bao giờ CHO_KY; sổ hỏng ⇒ cổng PASS thành không đo được (mã 2); chốt thứ tự khâu (approve_gate) coi cổng
    mở bởi CAPA là chưa khoá;
  • so_khoa.chup vẫn thấy chấm sống THÔ để khoá lại được;
  • nguyen_tac_cong: chặn CHỈ vì CAPA đang giữ khâu mở có kiểm soát ⇒ không báo; có lý do khác ⇒ vẫn báo;
  • governor: dòng tổng sổ khoá không phải việc hệ.
Bộ đo tiêm vào, dữ liệu tổng hợp, không PII, không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import pytest

_TESTS = Path(__file__).resolve().parent
_TOOLS = _TESTS.parent / "tools"
for _p in (str(_TOOLS), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import buoc_dang_mo as B  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
import so_khoa as K  # noqa: E402

ST = "de-tai-mo-capa"
CAPA = "CAPA-20991231-01"


def _thu_muc(tmp_path: Path) -> Path:
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    for g in B.CONG:
        (d / f"{g}_checkpoint.json").write_text("{}\n", encoding="utf-8", newline="\n")
    return d


def _bo_do(muc: Optional[Dict[str, str]] = None, status: Optional[Dict[str, str]] = None):
    """Mặc định giống BTM 03/12: G0, G1, G3 PASS (đã khoá) · G2 READY chờ ký · phần còn lại DRAFT."""
    muc = {"G0": "PASS", "G1": "PASS", "G2": "READY", "G3": "PASS", **(muc or {})}
    status = status or {}

    def cham(gate: str, study: str, out_dir: Path) -> Dict[str, Any]:
        m = muc.get(gate, "DRAFT")
        return {"muc": m, "status": status.get(gate, f"{m}_GIA"), "nguon": "song", "ly_do": "giả"}

    def khoa_g2(study: str, out_dir: Path):
        return False, "giả — chưa ký"

    def trach(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
        return {"ket_luan": "AGENT_XONG_CHO_NGUOI", "cho_nguoi": [{"id": f"{gate}-HUMAN-01", "vai": "PI"}],
                "agent_con_viec": [], "cho_cong_truoc": []}

    return cham, khoa_g2, trach


def _phan_tich(d: Path, mo=None, **kw):
    cham, g2, tn = _bo_do(**kw)
    return B.phan_tich(ST, d, cham=cham, khoa_g2=g2, trach_nhiem=tn, mo_khoa=mo or (lambda s, o: {}))


def _hang(kq, g):
    return next(r for r in kq["cong"] if r["gate"] == g)


# ───────────────────────────────────────────────────────────────────────────── buoc_dang_mo
def test_khong_mo_khoa_thi_nhu_cu(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path))
    assert kq["khau_dang_mo"] == "G2" and [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"]
    assert _hang(kq, "G1")["da_khoa"] is True and _hang(kq, "G1")["mo_boi_capa"] is None


def test_cong_mo_boi_capa_la_khau_can_hoan_thien_va_chan_ky_phia_sau(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path), mo=lambda s, o: {"G1": CAPA})
    g1 = _hang(kq, "G1")
    assert g1["da_khoa"] is False and g1["da_khoa_song"] is True and g1["mo_boi_capa"] == CAPA
    assert kq["khau_dang_mo"] == "G1" and kq["khau_can_hoan_thien"] == "G1"
    assert g1["vi_tri"] == B.KHAU_CAN_HOAN_THIEN and CAPA in g1["ghi_chu"] and "so_khoa.py chup" in g1["ghi_chu"]
    assert kq["danh_sach_khoa"] == []  # G2 READY không được trình ký khi G1 đang sửa
    assert _hang(kq, "G3")["vi_tri"] == B.KHOA_NGOAI_THU_TU and kq["ma_thoat"] == 1


def test_cong_mo_boi_capa_dat_buoc_chot_van_khong_vao_goi_ky(tmp_path):
    """Sau khi sửa, bộ chấm có thể tới «DRAFT_READY_…» + bảng trách nhiệm mã 0 — vẫn KHÔNG là CHO_KY: cổng sau không
    ký được khi khâu này chưa khoá lại, nên gói ký gộp sẽ hỏng ở bước ký."""
    kq = _phan_tich(_thu_muc(tmp_path), mo=lambda s, o: {"G1": CAPA}, muc={"G1": "DRAFT"},
                    status={"G1": "DRAFT_READY_FOR_PI"})
    assert _hang(kq, "G1")["vi_tri"] == B.KHAU_CAN_HOAN_THIEN and kq["danh_sach_khoa"] == []


def test_so_khoa_hong_thi_cong_pass_khong_do_duoc(tmp_path):
    def hong(s, o):
        raise ValueError("JSON hỏng (giả)")

    kq = _phan_tich(_thu_muc(tmp_path), mo=hong)
    assert _hang(kq, "G0")["da_khoa"] is None and "không đọc được sổ khoá" in _hang(kq, "G0")["ly_do_khoa"]
    assert kq["khau_dang_mo"] == "G0" and kq["ma_thoat"] == 2


def test_chot_thu_tu_khau_coi_cong_mo_boi_capa_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path)
    cham, g2, _tn = _bo_do()
    assert B.khau_truoc_chua_khoa(ST, "G2", d, cham=cham, khoa_g2=g2, mo_khoa=lambda s, o: {}) == []
    chua = B.khau_truoc_chua_khoa(ST, "G2", d, cham=cham, khoa_g2=g2, mo_khoa=lambda s, o: {"G1": CAPA})
    assert [c["gate"] for c in chua] == ["G1"] and "MỞ CÓ KIỂM SOÁT" in chua[0]["ly_do"]


def test_doc_so_khoa_that(tmp_path):
    d = tmp_path / "exports" / ST
    assert B._mo_khoa_that(ST, d) == {}
    (d / "qms").mkdir(parents=True)
    tep = d / "qms" / "SO_KHOA.json"
    tep.write_text(json.dumps({"cong": {"G0": {"bam": "a", "mo_boi_capa": None}, "G1": {"bam": "b",
                                                                                   "mo_boi_capa": CAPA}}}),
                   encoding="utf-8", newline="\n")
    assert B._mo_khoa_that(ST, d) == {"G1": CAPA}
    tep.write_text("{hỏng", encoding="utf-8", newline="\n")
    with pytest.raises(ValueError):
        B._mo_khoa_that(ST, d)
    tep.write_text(json.dumps({"cong": []}), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError):
        B._mo_khoa_that(ST, d)


def test_so_khoa_chup_dung_cham_song_tho(monkeypatch, tmp_path):
    """`chup` phải thấy G1 PASS thô để KHOÁ LẠI — dùng `da_khoa` (đã áp sổ) thì không bao giờ khoá lại được."""
    monkeypatch.setattr(B, "phan_tich", lambda study, out_dir: {"cong": [
        {"gate": "G1", "da_khoa": False, "da_khoa_song": True}, {"gate": "G2", "da_khoa": False,
                                                                  "da_khoa_song": False}]})
    assert K.trang_thai_khoa_that(ST, tmp_path) == {"G1": True, "G2": False}


# ───────────────────────────────────────────────────────────────────────────── nguyen_tac_cong
def _ly_capa(ma=CAPA, g="G1"):
    return f"CAPA {ma} (chinh, DANG_KHAC_PHUC) còn mở ở {g}"


@pytest.mark.parametrize("kq,mo,dung", [
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [_ly_capa()]}, {CAPA}, True),
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [_ly_capa(), _ly_capa(g="G1, G3")]}, {CAPA}, True),
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [_ly_capa(), "G3: KHOÁ BỊ PHÁ"]}, {CAPA}, False),
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [_ly_capa("CAPA-20991231-02")]}, {CAPA}, False),
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [_ly_capa()]}, set(), False),
    ({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": []}, {CAPA}, False),
    ({"trang_thai": "KHONG_DO_DUOC", "ly_do_chan": [_ly_capa()]}, {CAPA}, False),
])
def test_chi_chan_vi_capa_mo_khoa(kq, mo, dung):
    assert N.chi_chan_vi_capa_mo_khoa(kq, mo) is dung


def test_thong_bao_bo_cong_chi_chan_vi_capa_mo_khoa(monkeypatch, tmp_path):
    hang = [{"gate": "G0", "vi_tri": "DA_KHOA", "mo_boi_capa": None},
            {"gate": "G1", "vi_tri": "KHAU_CAN_HOAN_THIEN", "mo_boi_capa": CAPA},
            {"gate": "G2", "vi_tri": "CHUA_LAM_TIEP", "mo_boi_capa": None},
            {"gate": "G3", "vi_tri": "KHOA_NGOAI_THU_TU", "mo_boi_capa": None},
            {"gate": "G4", "vi_tri": "KHOA_NGOAI_THU_TU", "mo_boi_capa": None}]
    ly = {"G0": [], "G1": [_ly_capa()], "G3": [_ly_capa()], "G4": [_ly_capa(), "G4: KHOÁ BỊ PHÁ — nội dung đổi"]}
    monkeypatch.setattr(B, "phan_tich", lambda study, out_dir: {"cong": hang})
    monkeypatch.setattr(N, "trinh_ky", lambda study, g, out_dir: {
        "trang_thai": "CHUA_DUOC_TRINH" if ly[g] else "DUOC_TRINH", "ly_do_chan": ly[g]})
    ra = N.thong_bao(ST, tmp_path)
    assert [(x["gate"], x["da_khoa"]) for x in ra] == [("G4", True)]  # G1/G3 im; G4 khoá bị phá vẫn báo


def test_thong_bao_capa_khong_giu_khau_mo_van_bao(monkeypatch, tmp_path):
    """CAPA mở nhưng KHÔNG giữ khâu nào mở trong sổ khoá (chưa `so_khoa mo`) ⇒ cổng đã khoá bị chặn vẫn báo."""
    hang = [{"gate": "G1", "vi_tri": "DA_KHOA", "mo_boi_capa": None}]
    monkeypatch.setattr(B, "phan_tich", lambda study, out_dir: {"cong": hang})
    monkeypatch.setattr(N, "trinh_ky", lambda study, g, out_dir: {"trang_thai": "CHUA_DUOC_TRINH",
                                                                  "ly_do_chan": [_ly_capa()]})
    assert [x["gate"] for x in N.thong_bao(ST, tmp_path)] == ["G1"]


# ───────────────────────────────────────────────────────────────────────────── governor
def test_governor_dong_tong_so_khoa_khong_phai_viec_he():
    ra = ("🟡 sổ khoá de-tai: nguyên vẹn 2 cổng (G0, G3)\n"
          f"  🟡 G1: đang MỞ CÓ KIỂM SOÁT bởi {CAPA} — sửa tại nguồn, kiểm lại, rồi khoá lại\n")
    bdm = {"khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "ma_thoat": 1, "chua_lam_tiep": [],
           "khoa_ngoai_thu_tu": ["G3"], "danh_sach_khoa": [],
           "cong": [{"gate": g, "da_khoa": g in ("G0", "G3"), "co_tai_lieu": g in ("G0", "G1", "G3")}
                    for g in B.CONG]}
    bang = {
        ("buoc_dang_mo.py", None): (1, json.dumps(bdm), ""),
        ("hoi_dong_cong.py", "trach-nhiem"): (0, json.dumps({"agent_con_viec": [], "cho_nguoi": [],
                                                             "chua_phan_cong": [], "cho_cong_truoc": []}), ""),
        ("so_khoa.py", "kiem"): (0, ra, ""),
        ("capa.py", "ds"): (0, "", ""),
        ("nhat_quan_xuyen_cong.py", None): (0, json.dumps({"thong_so": [], "trang_thai_g10": "PASS"}), ""),
        ("hop_dong_sap.py", "kiem"): (0, json.dumps({"hop_le": True}), ""),
        ("cham_diem_nghien_cuu.py", None): (0, json.dumps({"cong": [], "dem": {}, "diem_de_tai": None}), ""),
        ("quan_tri_du_lieu.py", None): (0, json.dumps({"ket_luan": "DAT", "muc": []}), ""),
        ("phan_tich_tac_dong.py", None): (0, json.dumps({"muc_do": "THAP", "anh_huong": [], "trinh_tu": []}), ""),
        ("tam_nguyen_tac_de_cuong.py", None): (0, json.dumps({"tong": {"xanh": 1, "do": 0, "chua_do": 0},
                                                              "o": {}}), ""),
        # 03/12/2026 — bước 2: ⑧ chuẩn khoá gói ký · ⑬ kiểm toán chuẩn khoá (mặc định «sạch»)
        ("chuan_khoa.py", "kiem"): (0, json.dumps({"ket": "DAT", "do": [], "chua_do": [], "bam": "c" * 64}), ""),
        ("chuan_khoa.py", "kiem-toan"): (0, json.dumps({"khau": [], "dem": {}, "loi": [], "ket_luan": "DAT"}), ""),
        # 03/12/2026 — bước 4: ⑭ hiệu lực biện pháp khoá (mặc định «sạch»)
        ("so_khoa.py", "hieu-luc"): (0, json.dumps({"ket": "DAT", "moc": "2026-12-03T13:00:00Z", "do": [],
                                                    "viec_he": [], "loi": [], "truoc_moc": {}, "sau_moc": {},
                                                    "lap_lai_cung_loai": {}}), ""),
    }

    def chay(lenh, _giay):
        con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
        return bang[(lenh[0], con)]

    kq = G.do_mot_de_tai(ST, chay, [])
    sk = [x["mo_ta"] for x in kq["viec_he"] if x["nguon"] == "so_khoa"]
    assert sk == [f"G1: đang MỞ CÓ KIỂM SOÁT bởi {CAPA} — sửa tại nguồn, kiểm lại, rồi khoá lại"]
