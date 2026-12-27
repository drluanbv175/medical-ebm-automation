# -*- coding: utf-8 -*-
"""Công cụ nhất quán xuyên cổng TÔN TRỌNG KHÂU ĐANG MỞ (05/12/2026 — kiểm toán hệ nghiên cứu, việc M1).

Sự cố đo được: đề tài BTM đang mở G1 (CAPA-20261203-01) mà `nhat_quan_xuyen_cong` và `kiem_chi_tiet_he_nghien_cuu`
vẫn in 🔴 «chạy lại hop_dong_sap.py ghi» ở G4 — `kiem_chi_tiet` còn xếp nó là «máy sửa được» (mã thoát 2). Theo
NGUYÊN TẮC TỔNG (a) thì sửa G4 lúc này là làm khâu SAU trước khâu trước. Governor đã tự hoãn riêng hợp đồng SAP (⑥)
nhưng mọi LỆCH CỨNG khác của NQ vẫn rơi vào «vỡ khoá» kể cả khi không khâu nào đã khoá bị đụng.

Bất biến phải giữ (kiểm đột biến): (1) chỉ hoãn khi MỌI cổng nguồn có giá trị đều chưa tới lượt — một nguồn ở khâu
đang mở, ở cổng đã khoá, ở khoảng chạm khâu mở, hoặc không gắn cổng ⇒ KHÔNG hoãn; (2) mức đo, `tong`, `tieu_chi_g10`
và mã thoát KHÔNG đổi (G10-AUTO-11 vẫn chặn đúng như cũ); (3) không đọc được khâu ⇒ không hoãn gì và nói rõ;
(4) kiem_chi_tiet: trục hoãn không còn là «máy sửa được»; (5) Governor: lệch cứng hoãn ⇒ «chưa tới lượt», không
«vỡ khoá»; Governor truyền vị trí khâu đã đo cho NQ (không đo lại). Dữ liệu tổng hợp, không PII, không mạng.
"""
from __future__ import annotations

import functools
import json
import sys
from pathlib import Path
from typing import Any, Dict

import pytest

_TESTS = Path(__file__).resolve().parent
_TOOLS = _TESTS.parent / "tools"
for _p in (str(_TOOLS), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import buoc_dang_mo as BDM  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chi_tiet_he_nghien_cuu as KCT  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402

ST = "de-tai-khau-mo-nq"
CONG = [f"G{i}" for i in range(11)]
CLA, KHT, DK = BDM.CHUA_LAM_TIEP, BDM.KHAU_CAN_HOAN_THIEN, BDM.DA_KHOA
KNT, CTL = BDM.KHOA_NGOAI_THU_TU, BDM.CHUA_TOI_LUOT


def _vt(mo: str = "G1", khoa_ngoai: tuple = ()) -> Dict[str, str]:
    """Vị trí kiểu buoc_dang_mo: trước `mo` đã khoá, `mo` cần hoàn thiện, sau đó chưa làm tiếp (trừ khoá ngoài
    thứ tự)."""
    i = CONG.index(mo)
    return {g: (DK if j < i else KHT if j == i else KNT if g in khoa_ngoai else CLA) for j, g in enumerate(CONG)}


def _k(muc: str, *nguon, ma: str = "truc_thu") -> Dict[str, Any]:
    return {"ma": ma, "ten": f"Trục {ma}", "muc": muc, "ghi_chu": "giả",
            "nguon": [{"cong": c, "noi": f"tệp {c}", "gia_tri": v} for c, v in nguon]}


def _ket(*truc) -> Dict[str, Any]:
    ts = list(truc)
    tong = {m: sum(1 for k in ts if k["muc"] == m) for m in NQ.BIEU_TUONG}
    return {"study": ST, "thiet_ke": None, "thong_so": ts, "tong": tong, "muc_cao_nhat": "lech_cung"}


# ───────────────────────────────────────────────────────────────────────────── nhãn cổng
@pytest.mark.parametrize("nhan, mong", [
    ("G4", ["G4"]), (" G10 ", ["G10"]), ("G1–G4", ["G1", "G2", "G3", "G4"]), ("G4-G6", ["G4", "G5", "G6"]),
    ("—", None), ("", None), (None, None), ("G11", None), ("G5–G3", None), ("SAP", None), ("G4/G6", None),
])
def test_nhan_cong(nhan, mong):
    assert NQ.cong_cua_nhan(nhan) == mong


def test_hang_vi_tri_khop_buoc_dang_mo():
    """Hai chuỗi vị trí NQ coi là «chưa tới lượt» phải đúng là hằng của buoc_dang_mo (đổi tên bên đó ⇒ đỏ ở đây)."""
    assert NQ.VI_TRI_CHUA_TOI_LUOT == {BDM.CHUA_LAM_TIEP, BDM.CHUA_TOI_LUOT}


# ───────────────────────────────────────────────────────────────────────────── luật hoãn
def test_hoan_khi_moi_nguon_sau_khau_mo():
    assert NQ.cong_cho_khau_mo(_k("lech_cung", ("G4", "hợp đồng cũ")), _vt("G1")) == ["G4"]
    assert NQ.cong_cho_khau_mo(_k("lech_mem", ("G6", 1), ("G4", 2)), _vt("G1")) == ["G4", "G6"]
    assert NQ.cong_cho_khau_mo(_k("can_xem", ("G4–G6", "x")), _vt("G2")) == ["G4", "G5", "G6"]
    vt = _vt("G1")
    vt["G9"] = CTL
    assert NQ.cong_cho_khau_mo(_k("lech_cung", ("G9", "a"), ("G4", "b")), vt) == ["G4", "G9"]


@pytest.mark.parametrize("truc, vt, ly_do", [
    (_k("lech_cung", ("G1", 120), ("G4", 100)), _vt("G1"), "một nguồn ở chính khâu đang mở"),
    (_k("lech_cung", ("G0", 120), ("G4", 100)), _vt("G1"), "một nguồn ở cổng đã khoá"),
    (_k("lech_cung", ("G4", 1), ("G6", 2)), _vt("G1", khoa_ngoai=("G6",)), "cổng khoá ngoài thứ tự"),
    (_k("lech_cung", ("G1–G4", "x")), _vt("G1"), "khoảng chạm khâu mở"),
    (_k("lech_cung", ("—", "rct"), ("G4", "cohort")), _vt("G1"), "nguồn không gắn cổng"),
    (_k("lech_cung", ("G4", 1)), {"G1": KHT}, "cổng không có vị trí"),
    (_k("lech_cung", ("G4", 1)), {}, "không đọc được khâu"),
    (_k("lech_cung", ("G4", None), ("G6", "")), _vt("G1"), "không nguồn nào có giá trị"),
    (_k("chua_du", ("G4", 1)), _vt("G1"), "chưa đủ để so không có hành động"),
    (_k("khop", ("G4", 1), ("G6", 1)), _vt("G1"), "khớp"),
])
def test_khong_hoan(truc, vt, ly_do):
    assert NQ.cong_cho_khau_mo(truc, vt) == [], ly_do


def test_nguon_rong_khong_keo_truc_ve_khau_mo():
    """Nguồn RỖNG ở khâu đang mở không tham gia lệch ⇒ không giữ trục ở lại khâu mở."""
    truc = _k("lech_cung", ("G1", None), ("G1", "[CẦN CHỦ NHIỆM ĐIỀN]"), ("G4", 100), ("G6", 120))
    assert NQ.cong_cho_khau_mo(truc, _vt("G1")) == ["G4", "G6"]


def test_gan_khong_doi_muc_tong_g10():
    ket = _ket(_k("lech_cung", ("G4", "cũ"), ma="hop_dong_sap"), _k("lech_cung", ("G1", 1), ("G3", 2), ma="co_mau"),
               _k("khop", ("G0", 1), ma="quan_the"))
    truoc = (json.dumps(ket["tong"]), [k["muc"] for k in ket["thong_so"]], NQ.tieu_chi_g10(ket))
    NQ.gan_cho_khau_mo(ket, {"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1"})
    assert (json.dumps(ket["tong"]), [k["muc"] for k in ket["thong_so"]], NQ.tieu_chi_g10(ket)) == truoc
    assert NQ.tieu_chi_g10(ket)[0] == "BLOCK"
    assert ket["thong_so"][0]["cho_khau_mo"] == {"khau": "G1", "cong": ["G4"]}
    assert "cho_khau_mo" not in ket["thong_so"][1] and "cho_khau_mo" not in ket["thong_so"][2]
    assert ket["khau_mo"]["so_truc_cho"] == 1


def test_gan_lai_go_dau_cu_va_dung_khau_can_hoan_thien():
    ket = _ket(_k("lech_cung", ("G4", "cũ")))
    NQ.gan_cho_khau_mo(ket, {"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1"})
    assert ket["thong_so"][0].get("cho_khau_mo")
    # Lượt sau: khâu cần hoàn thiện đã tới G4 (G1–G3 chờ ký) ⇒ trục thành việc hiện hành, bỏ dấu cũ.
    vt = _vt("G4")
    vt.update({"G1": BDM.CHO_KY, "G2": BDM.CHO_KY, "G3": BDM.CHO_KY})
    NQ.gan_cho_khau_mo(ket, {"vi_tri": vt, "khau_dang_mo": "G1", "khau_can_hoan_thien": "G4"})
    assert "cho_khau_mo" not in ket["thong_so"][0]
    assert ket["khau_mo"]["so_truc_cho"] == 0


def test_doc_khau_mo_hong_thi_khong_hoan():
    def hong(study, out_dir):
        raise RuntimeError("sổ khoá sai dạng (giả)")

    km = NQ.doc_khau_mo(ST, Path("."), phan_tich=hong)
    assert km["vi_tri"] == {} and "RuntimeError" in km["loi"]
    ket = NQ.gan_cho_khau_mo(_ket(_k("lech_cung", ("G4", "cũ"))), km)
    assert "cho_khau_mo" not in ket["thong_so"][0] and ket["khau_mo"]["loi"]


# ───────────────────────────────────────────────────────────────────────────── tích hợp với buoc_dang_mo THẬT
def _thu_muc_btm(tmp_path: Path) -> Path:
    """Đề tài tổng hợp kiểu BTM: G0–G6 có tài liệu, có SAP mà KHÔNG có hợp đồng máy đọc ⇒ NQ báo LỆCH CỨNG ở G4."""
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    (d / "study_meta.json").write_text("{}\n", encoding="utf-8", newline="\n")
    for g in CONG[:7]:
        (d / f"{g}_checkpoint.json").write_text("{}\n", encoding="utf-8", newline="\n")
    (d / HD.ten_sap(ST)).write_text("# SAP tổng hợp\n\n## 1. Mục tiêu\nGiả.\n", encoding="utf-8", newline="\n")
    return d


def _phan_tich_gia(muc: Dict[str, str]):
    def cham(gate, study, out_dir):
        m = muc.get(gate, "DRAFT")
        return {"muc": m, "status": "PASS_GIA" if m == "PASS" else "DRAFT_GIA", "nguon": "song", "ly_do": "giả"}

    def trach_nhiem(study, gate, out_dir):
        return {"ket_luan": "AGENT_CON_VIEC", "cho_nguoi": [], "agent_con_viec": [{"id": f"{gate}-AUTO-01"}],
                "cho_cong_truoc": []}

    return functools.partial(BDM.phan_tich, cham=cham, khoa_g2=lambda s, d: (muc.get("G2") == "PASS", "giả"),
                             trach_nhiem=trach_nhiem,
                             mo_khoa=lambda s, d: {}, tu_choi_khoa=lambda s, d: {})


def test_tich_hop_btm_mo_g1_hoan_hop_dong_sap(tmp_path):
    d = _thu_muc_btm(tmp_path)
    ket = NQ.doi_chieu(d, ST)
    sap = next(k for k in ket["thong_so"] if k["ma"] == "hop_dong_sap")
    assert sap["muc"] == NQ.MUC_LECH_CUNG
    km = NQ.doc_khau_mo(ST, d, phan_tich=_phan_tich_gia({"G0": "PASS"}))
    assert km["khau_can_hoan_thien"] == "G1" and km["vi_tri"]["G4"] == CLA and km["loi"] is None
    NQ.gan_cho_khau_mo(ket, km)
    assert sap["cho_khau_mo"] == {"khau": "G1", "cong": ["G4"]}
    assert NQ.tieu_chi_g10(ket)[0] == "BLOCK"  # G10-AUTO-11 không đổi


def test_tich_hop_khau_mo_la_g4_thi_lam_ngay(tmp_path):
    d = _thu_muc_btm(tmp_path)
    ket = NQ.doi_chieu(d, ST)
    km = NQ.doc_khau_mo(ST, d, phan_tich=_phan_tich_gia({g: "PASS" for g in CONG[:4]}))
    assert km["khau_can_hoan_thien"] == "G4"
    NQ.gan_cho_khau_mo(ket, km)
    assert "cho_khau_mo" not in next(k for k in ket["thong_so"] if k["ma"] == "hop_dong_sap")


# ───────────────────────────────────────────────────────────────────────────── CLI
def _cli(monkeypatch, tmp_path, capsys, argv, km=None):
    _thu_muc_btm(tmp_path)
    monkeypatch.setattr(NQ, "BASE", tmp_path)
    if km is not None:
        monkeypatch.setattr(NQ, "doc_khau_mo", lambda study, out_dir: km)
    rc = NQ.main(["--study", ST, *argv])
    return rc, capsys.readouterr().out


def test_cli_in_bang_hoan_va_giu_ma_thoat(monkeypatch, tmp_path, capsys):
    km = {"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "loi": None}
    rc, out = _cli(monkeypatch, tmp_path, capsys, [], km)
    assert rc == 2  # BLOCK — hợp đồng mã thoát giữ nguyên
    dong = next(x for x in out.splitlines() if "Hợp đồng SAP" in x)
    assert dong.lstrip().startswith("⏸🔴")
    assert "chưa tới lượt — chờ G1 khoá: G4 chưa được làm tiếp" in out
    assert "⏸ 1 trục (đã tính trong các mức trên) chưa tới lượt" in out
    assert "Áp ở G10-AUTO-11: BLOCK" in out


def test_cli_json_mang_cho_khau_mo(monkeypatch, tmp_path, capsys):
    km = {"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "loi": None}
    rc, out = _cli(monkeypatch, tmp_path, capsys, ["--json"], km)
    d = json.loads(out)
    assert rc == 2 and d["trang_thai_g10"] == "BLOCK"
    sap = next(k for k in d["thong_so"] if k["ma"] == "hop_dong_sap")
    assert sap["cho_khau_mo"]["cong"] == ["G4"] and d["khau_mo"]["so_truc_cho"] == 1


def test_cli_khau_mo_json_khong_do_lai(monkeypatch, tmp_path, capsys):
    def cam(*a, **k):
        raise AssertionError("có --khau-mo-json thì không được đo lại buoc_dang_mo")

    monkeypatch.setattr(NQ, "doc_khau_mo", cam)
    _thu_muc_btm(tmp_path)
    monkeypatch.setattr(NQ, "BASE", tmp_path)
    km = json.dumps({"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1"})
    rc = NQ.main(["--study", ST, "--json", "--khau-mo-json", km])
    d = json.loads(capsys.readouterr().out)
    assert rc == 2 and next(k for k in d["thong_so"] if k["ma"] == "hop_dong_sap").get("cho_khau_mo")


def test_cli_khau_mo_json_hong_khong_hoan(monkeypatch, tmp_path, capsys):
    _thu_muc_btm(tmp_path)
    monkeypatch.setattr(NQ, "BASE", tmp_path)
    rc = NQ.main(["--study", ST, "--khau-mo-json", "{không phải json"])
    out = capsys.readouterr().out
    assert rc == 2 and "⏸" not in out and "không đọc được khâu đang mở — không hoãn trục nào" in out


# ───────────────────────────────────────────────────────────────────────────── kiem_chi_tiet
def _kct(monkeypatch, km):
    ket = _ket(_k("lech_cung", ("G4", "hợp đồng cũ"), ma="hop_dong_sap"), _k("lech_cung", ("G1", 1), ("G3", 2),
                                                                             ma="co_mau"))
    monkeypatch.setattr(NQ, "doi_chieu", lambda out_dir, study=None: ket)
    monkeypatch.setattr(NQ, "doc_khau_mo", lambda study, out_dir: km)
    return KCT.kiem_xuyen_cong(ST, Path("."))


def test_kiem_chi_tiet_truc_hoan_khong_may_sua(monkeypatch):
    ra = _kct(monkeypatch, {"vi_tri": _vt("G1"), "khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "loi": None})
    sap = next(x for x in ra if x.nhan == "Trục hop_dong_sap")
    co_mau = next(x for x in ra if x.nhan == "Trục co_mau")
    assert sap.muc == KCT.TRANG and sap.may_sua is False
    assert "CHƯA TỚI LƯỢT — mức đo 🔴 lech_cung" in sap.bang_chung and "chờ G1 khoá" in sap.hanh_dong
    assert "nhat_quan_xuyen_cong" not in sap.hanh_dong  # không còn lời xui «sửa về MỘT giá trị»
    assert co_mau.muc == KCT.DO and co_mau.may_sua is True  # lệch chạm khâu mở vẫn là việc máy sửa ngay
    assert len(ra) == 2


def test_kiem_chi_tiet_truc_khai_cong_phai_sua_la_viec_may_sua(monkeypatch):
    """27/12/2026: lỗi đặc tả phân tích là lệch mềm nhưng agent cổng G4 sửa được, không chờ chủ nhiệm giải trình."""
    ds = [{**_k("lech_mem", ("G4–G6", "đặc tả"), ma="dac_ta_phan_tich"), "khau_xu_ly": "G4"},
          _k("lech_mem", ("G1", "đề cương"), ma="de_cuong_nop")]
    monkeypatch.setattr(NQ, "doi_chieu", lambda out_dir, study=None: _ket(*ds))
    monkeypatch.setattr(NQ, "doc_khau_mo", lambda study, out_dir: {"vi_tri": _vt("G4"), "khau_dang_mo": "G4",
                                                                   "khau_can_hoan_thien": "G4", "loi": None})
    ra = {x.nhan: x for x in KCT.kiem_xuyen_cong(ST, Path("."))}
    dac_ta, de_cuong = ra["Trục dac_ta_phan_tich"], ra["Trục de_cuong_nop"]
    assert dac_ta.may_sua is True and "agent cổng G4 sửa hết lỗi" in dac_ta.hanh_dong
    assert de_cuong.may_sua is False and "chủ nhiệm giải trình" in de_cuong.hanh_dong


def test_kiem_chi_tiet_khong_doc_duoc_khau_thi_bao(monkeypatch):
    ra = _kct(monkeypatch, {"vi_tri": {}, "khau_dang_mo": None, "khau_can_hoan_thien": None, "loi": "hỏng (giả)"})
    assert next(x for x in ra if x.nhan == "Trục hop_dong_sap").muc == KCT.DO  # không hoãn
    assert any(x.muc == KCT.TRANG and "không hoãn trục nào" in x.nhan for x in ra)


# ───────────────────────────────────────────────────────────────────────────── Governor
def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def _gov(nq: Dict[str, Any], rc_nq: int = 2):
    bdm = {"khau_dang_mo": "G1", "khau_can_hoan_thien": "G1", "ma_thoat": 1,
           "cong": [{"gate": g, "da_khoa": g == "G0", "co_tai_lieu": g in CONG[:7], "vi_tri": v}
                    for g, v in _vt("G1").items()],
           "chua_lam_tiep": [g for g, v in _vt("G1").items() if v == CLA], "khoa_ngoai_thu_tu": [],
           "danh_sach_khoa": []}
    bang = {
        ("buoc_dang_mo.py", None): (1, _j(bdm), ""),
        ("hoi_dong_cong.py", "trach-nhiem"): (0, _j({"agent_con_viec": [], "cho_nguoi": [], "chua_phan_cong": [],
                                                     "cho_cong_truoc": []}), ""),
        ("so_khoa.py", "kiem"): (0, "🟢 sổ khoá nguyên vẹn", ""),
        ("capa.py", "ds"): (0, "", ""),
        ("nhat_quan_xuyen_cong.py", None): (rc_nq, _j(nq), ""),
        ("hop_dong_sap.py", "kiem"): (0, _j({"hop_le": True}), ""),
        ("cham_diem_nghien_cuu.py", None): (0, _j({"cong": [], "dem": {}, "diem_de_tai": None}), ""),
        ("quan_tri_du_lieu.py", None): (0, _j({"ket_luan": "DAT", "muc": []}), ""),
        ("phan_tich_tac_dong.py", None): (0, _j({"muc_do": "THAP", "anh_huong": [], "trinh_tu": []}), ""),
        ("tam_nguyen_tac_de_cuong.py", None): (0, _j({"tong": {"xanh": 1, "do": 0, "chua_do": 0, "khong_ap_dung": 0},
                                                      "o": {}}), ""),
        ("chuan_khoa.py", "kiem"): (0, _j({"ket": "DAT", "do": [], "chua_do": [], "bam": "c" * 64}), ""),
        ("chuan_khoa.py", "kiem-toan"): (0, _j({"khau": [], "dem": {}, "loi": [], "ket_luan": "DAT"}), ""),
        ("so_khoa.py", "hieu-luc"): (0, _j({"ket": "DAT", "moc": "2026-12-05T00:00:00Z", "do": [], "viec_he": [],
                                            "loi": [], "truoc_moc": {}, "sau_moc": {}, "lap_lai_cung_loai": {}}), ""),
    }
    goi = []

    def chay(lenh, _giay):
        goi.append(list(lenh))
        con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
        return bang[(lenh[0], con)]

    return G.do_mot_de_tai(ST, chay, []), goi


def _nq_lech(cho: bool) -> Dict[str, Any]:
    x = {"ma": "dac_ta_phan_tich", "muc": "lech_cung", "ten": "SAP ↔ đặc tả G6", "ghi_chu": "lệch",
         "nguon": [{"cong": "G4–G6", "noi": "đặc tả", "gia_tri": "lệch"}]}
    if cho:
        x["cho_khau_mo"] = {"khau": "G1", "cong": ["G4", "G5", "G6"]}
    return {"thong_so": [x], "trang_thai_g10": "BLOCK"}


def test_governor_lech_cung_hoan_vao_cho_toi_luot():
    kq, _goi = _gov(_nq_lech(cho=True))
    nq_vo = [x for x in kq["vo_khoa"] if x["nguon"] == "nhat_quan_xuyen_cong"]
    nq_cho = [x["mo_ta"] for x in kq["cho_toi_luot"] if x["nguon"] == "nhat_quan_xuyen_cong"]
    assert nq_vo == []
    assert len(nq_cho) == 1 and "chưa tới lượt: nguồn ở G4, G5, G6" in nq_cho[0] and "sau khâu mở G1" in nq_cho[0]


def test_governor_lech_cung_khong_hoan_van_vo_khoa():
    kq, _goi = _gov(_nq_lech(cho=False))
    assert any(x["nguon"] == "nhat_quan_xuyen_cong" and x["mo_ta"].startswith("LỆCH CỨNG") for x in kq["vo_khoa"])


def test_governor_truyen_vi_tri_khau_cho_nq():
    kq, goi = _gov(_nq_lech(cho=False))
    lenh = next(x for x in goi if x[0] == "nhat_quan_xuyen_cong.py")
    km = json.loads(lenh[lenh.index("--khau-mo-json") + 1])
    assert km["khau_can_hoan_thien"] == "G1" and km["vi_tri"]["G4"] == CLA and km["vi_tri"]["G0"] == DK
    assert kq["vi_tri"]["G1"] == KHT
