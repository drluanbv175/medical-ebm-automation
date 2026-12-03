# -*- coding: utf-8 -*-
"""Việc của NGƯỜI ở khâu chưa tới lượt không được trình trước khâu trước (03/12/2026).

Sự cố (đo trên cây chính sau khi gộp #488): C1a đang mở G2 (gói ký G2 IRB → G4 SAP), khâu cần hoàn thiện G5 ở trạng
thái CHO_CONG_TRUOC (chờ G2, G4 khoá — `buoc_dang_mo`). Ba tín hiệu cùng sai thứ tự khâu:
  1. governor ghi 👤 «chờ người [DATA_MANAGER]» 4 mục G5 (xác nhận vận hành, SDV, sai số nhập liệu, phê duyệt G5) —
     trình người quản trị dữ liệu khi CHƯA có phê duyệt đạo đức; nguyên tắc duyệt (NTD-01) lại đổi dòng đó thành
     🤖 «hệ làm» dù máy không có việc gì;
  2. trục «SAP ↔ đặc tả phân tích G6» (G4, G6, G10) ở mức «cần xem» bị trình 👤 — đặc tả dựng từ SAP G4 CHƯA KÝ;
  3. `nguyen_tac_cong thong-bao` báo «G5 ĐANG CHẶN» chỉ vì cổng tiền đề (hòm việc in «🤖 phần của hệ chưa xong; hệ làm
     tiếp») — trái chính luật đã ghi trong công cụ «cổng chưa tới lượt (chặn vì cổng trước) KHÔNG báo»; và quét cả đề
     tài giả lập `gia-lap-C1a` (synthetic_test) ⇒ «🤖 G0 · gia-lap-C1a ĐANG CHẶN — hệ làm tiếp».
NGUYÊN TẮC TỔNG NGHIÊN CỨU (a): chỉ chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn và được khoá.
Bộ chạy lệnh giả + thư mục tạm (ngoại tuyến), không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _bdm, _j, _mo_ta  # noqa: E402

VIEC_G5 = [{"id": "G5-AUTO-04", "label": "Hồ sơ vận hành", "vai": "DATA_MANAGER"},
           {"id": "G5-AUTO-04b", "label": "Kế hoạch SDV", "vai": "DATA_MANAGER"},
           {"id": "G5-AUTO-14", "label": "Sai số nhập liệu", "vai": "DATA_MANAGER"},
           {"id": "G5-HUMAN-01", "label": "Phê duyệt G5", "vai": "DATA_MANAGER"}]
TIEN_DE = [{"id": "G5-AUTO-05", "viec": "Hoàn tất G2 IRB/IEC và G4 SAP", "cong": ["G2", "G4"]},
           {"id": "G5-AUTO-06", "viec": "Nạp dữ liệu", "cong": ["G4", "G2"]}]
DAC_TA = {"ma": "dac_ta_phan_tich", "ten": "SAP ↔ đặc tả phân tích G6", "muc": "can_xem",
          "ghi_chu": "đặc tả CHUA_DUYET", "cong_trach_nhiem": ["G4", "G6", "G10"], "nguon": []}


def _bdm_c1a(can_ht="G5"):
    """Đúng hình C1a 03/12: khoá G0, G1, G3 (G3 ngoài thứ tự) · đang mở G2 · gói ký G2 → G4 · khâu cần hoàn thiện G5."""
    b = _bdm(dang_mo="G2", can_ht=can_ht, khoa=("G0", "G1", "G3"), tai_lieu=("G0", "G1", "G2", "G3", "G4", "G5"),
             ngoai=("G3",), goi_ky=("G2", "G4"))
    b["chua_lam_tiep"] = ["G6", "G10"]
    return b


def _tn(cho_nguoi=VIEC_G5, cho_cong_truoc=TIEN_DE, ket="CHO_CONG_TRUOC"):
    return (1, _j({"ket_luan": ket, "agent_con_viec": [], "cho_nguoi": list(cho_nguoi), "chua_phan_cong": [],
                   "cho_cong_truoc": list(cho_cong_truoc)}), "")


def _nq(*truc):
    return (1, _j({"thong_so": list(truc), "trang_thai_g10": "REVIEW"}), "")


def _do(bdm=None, tn=None, nq=None):
    thay = {"buoc_dang_mo_py": (1, _j(bdm or _bdm_c1a()), "")}
    if tn is not None:
        thay["hoi_dong_cong_py__trach_nhiem"] = tn
    if nq is not None:
        thay["nhat_quan_xuyen_cong_py"] = nq
    return G.do_mot_de_tai(ST, Chay(**thay), [])


# ───────────────────────────────────────────────────────────── ② việc người ở khâu chờ cổng tiền đề
def test_viec_nguoi_g5_cho_g2_g4_la_cho_toi_luot_kem_vai():
    kq = _do(tn=_tn())
    assert _mo_ta(kq, "cho_nguoi", "hoi_dong_cong") == []
    cho = [x for x in kq["cho_toi_luot"] if x["nguon"] == "hoi_dong_cong" and "[DATA_MANAGER]" in x["mo_ta"]]
    assert len(cho) == 4 and {x.get("vai") for x in cho} == {"DATA_MANAGER"}
    assert all("chưa tới lượt: G5 chờ G2, G4 khoá trước" in x["mo_ta"] for x in cho)
    assert cho[0]["mo_ta"].startswith("G5 G5-AUTO-04: Hồ sơ vận hành")  # mã + nhãn gốc đứng đầu (truy vết)
    assert kq["khau_ht_cho_cong_truoc"] == ["G2", "G4"]
    # Việc chờ cổng tiền đề của hệ vẫn ⏳ như trước; gói ký G2/G4 vẫn là việc người ⇒ kết luận CHO_NGUOI.
    assert sum(1 for x in kq["cho_toi_luot"] if "chờ cổng tiền đề" in x["mo_ta"]) == 2
    assert G.ket_luan(kq) == "CHO_NGUOI" and not kq["viec_he"]


def test_khau_khong_cho_cong_truoc_thi_viec_nguoi_van_trinh_ngay():
    """BTM: khâu cần hoàn thiện chính là khâu đang mở G2 — việc IRB/PI là việc HIỆN HÀNH ⇒ 👤."""
    b = _bdm(dang_mo="G2", can_ht="G2", khoa=("G0", "G1", "G3"))
    kq = _do(bdm=b, tn=_tn(cho_nguoi=[{"id": "G2-HUMAN-01", "label": "Quyết định IRB", "vai": "IRB"}],
                           cho_cong_truoc=[], ket="AGENT_XONG_CHO_NGUOI"))
    nguoi = [x for x in kq["cho_nguoi"] if x["nguon"] == "hoi_dong_cong"]
    assert [x["vai"] for x in nguoi] == ["IRB"] and "chưa tới lượt" not in nguoi[0]["mo_ta"]
    assert not [x for x in kq["cho_toi_luot"] if x["nguon"] == "hoi_dong_cong"]


def test_cong_tien_de_da_khoa_het_thi_khong_hoan_viec_nguoi():
    """Dữ liệu mâu thuẫn (cổng tiền đề đều đã khoá) ⇒ không có lý do hoãn — việc người trình ngay (không giấu)."""
    kq = _do(tn=_tn(cho_cong_truoc=[{"id": "X", "viec": "y", "cong": ["G0", "G1"]}]))
    assert len([x for x in kq["cho_nguoi"] if x["nguon"] == "hoi_dong_cong"]) == 4
    assert kq["khau_ht_cho_cong_truoc"] == []


def test_cong_tien_de_chua_khoa_loc_trung_sap_xep_bo_rac():
    kq = {"da_khoa": ["G0", "G1"]}
    tn = {"cho_cong_truoc": [{"cong": ["G4", "G2", "G1"]}, {"cong": ["G2", "G10", "khong-phai-cong", 7]},
                             "rac", {"cong": None}]}
    assert G.cong_tien_de_chua_khoa(tn, kq) == ["G2", "G4", "G10"]
    assert G.cong_tien_de_chua_khoa({}, kq) == []


# ───────────────────────────────────────────────────────────── ⑤ trục «cần xem» ở khâu sau
def test_dac_ta_g6_can_xem_khi_g2_dang_mo_la_cho_toi_luot():
    kq = _do(tn=_tn(), nq=_nq(DAC_TA))
    assert not [x for x in kq["cho_nguoi"] if x["nguon"] == "nhat_quan_xuyen_cong"]
    cho = _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")
    assert len(cho) == 1 and cho[0].startswith("cần xem: SAP ↔ đặc tả phân tích G6")
    assert "chưa tới lượt: thuộc G4, G6, G10" in cho[0] and "sau khi G2 khoá" in cho[0]


def test_can_xem_co_cong_da_khoa_thi_trinh_ngay():
    truc = dict(DAC_TA, ma="truc_khac", ten="Trục có khâu đã khoá", cong_trach_nhiem=["G1", "G4"])
    kq = _do(tn=_tn(), nq=_nq(truc))
    assert _mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong") == ["cần xem: Trục có khâu đã khoá: đặc tả CHUA_DUYET"]


def test_can_xem_thuoc_khau_dang_mo_thi_trinh_ngay():
    truc = dict(DAC_TA, ma="truc_g2", ten="Trục G2", cong_trach_nhiem=["G2", "G4"])
    kq = _do(tn=_tn(), nq=_nq(truc))
    assert len(_mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")) == 1


def test_can_xem_thuoc_khau_can_hoan_thien_khong_cho_ai_thi_trinh_ngay():
    """Khâu cần hoàn thiện G4 (không chờ cổng tiền đề) là khâu HIỆN HÀNH ⇒ trục của G4 người xem ngay."""
    kq = _do(bdm=_bdm_c1a(can_ht="G4"), tn=_tn(cho_nguoi=[], cho_cong_truoc=[], ket="AGENT_XONG_CHO_NGUOI"),
             nq=_nq(DAC_TA))
    assert len(_mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")) == 1
    assert not _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")


def test_can_xem_thieu_cong_trach_nhiem_thi_trinh_ngay():
    truc = {k: v for k, v in DAC_TA.items() if k != "cong_trach_nhiem"}
    kq = _do(tn=_tn(), nq=_nq(truc))
    assert len(_mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")) == 1


def test_lech_ket_cuc_chinh_khong_bao_gio_hoan():
    """Liêm chính (outcome switching) luôn trình ngay, kể cả khi mọi cổng chịu trách nhiệm đều ở khâu sau."""
    truc = {"ma": "ket_cuc_chinh", "ten": "Kết cục chính", "muc": "lech_mem", "ghi_chu": "khác nhau",
            "vai_giai_quyet": "PI", "cong_trach_nhiem": ["G4", "G6", "G10"], "nguon": []}
    kq = _do(tn=_tn(), nq=_nq(truc))
    nguoi = [x for x in kq["cho_nguoi"] if x["nguon"] == "nhat_quan_xuyen_cong"]
    assert [x["vai"] for x in nguoi] == ["PI"]
    assert not _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")


def test_can_xem_co_cong_khoa_ngoai_thu_tu_thi_trinh_ngay():
    """C1a có G3 khoá ngoài thứ tự (sau khâu đang mở G2): trục chạm khâu ĐÃ khoá ⇒ người xem ngay, không hoãn."""
    truc = dict(DAC_TA, ma="truc_g3", ten="Trục G3", cong_trach_nhiem=["G3", "G6"])
    kq = _do(tn=_tn(), nq=_nq(truc))
    assert len(_mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")) == 1
    assert not _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")


def test_can_xem_thuoc_khau_can_hoan_thien_dang_cho_cong_truoc_thi_hoan():
    """G5 là khâu cần hoàn thiện nhưng CHỜ G2, G4 ⇒ không phải khâu hiện hành ⇒ trục của G5 cũng chưa tới lượt."""
    truc = dict(DAC_TA, ma="truc_g5", ten="Trục G5", cong_trach_nhiem=["G5", "G6"])
    kq = _do(tn=_tn(), nq=_nq(truc))
    assert not _mo_ta(kq, "cho_nguoi", "nhat_quan_xuyen_cong")
    assert "chưa tới lượt: thuộc G5, G6" in _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")[0]


def test_can_xem_co_cong_truoc_khau_dang_mo_chua_khoa_thi_khong_hoan():
    """Dữ liệu mâu thuẫn (cổng trước khâu đang mở mà chưa khoá) ⇒ không đủ căn cứ hoãn — trình ngay."""
    kq = {"khau_dang_mo": "G2", "khau_can_hoan_thien": "G2", "da_khoa": ["G0"], "khau_ht_cho_cong_truoc": []}
    assert G.cong_xem_chua_toi_luot(dict(DAC_TA, cong_trach_nhiem=["G1", "G6"]), kq) == []
    assert G.cong_xem_chua_toi_luot(DAC_TA, kq) == ["G4", "G6", "G10"]


def test_khong_thay_khau_dang_mo_thi_khong_hoan():
    kq = {"khau_dang_mo": None, "da_khoa": ["G0"], "khau_can_hoan_thien": None}
    assert G.cong_xem_chua_toi_luot(DAC_TA, kq) == []


# ───────────────────────────────────────────────────────────── nguyen_tac_cong thong-bao
def test_chi_chan_vi_cong_truoc():
    td = N.TIEN_TO_CONG_TIEN_DE
    assert N.chi_chan_vi_cong_truoc({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": [f"{td} G5-AUTO-05 — x"] * 2})
    assert not N.chi_chan_vi_cong_truoc({"trang_thai": "CHUA_DUOC_TRINH",
                                         "ly_do_chan": [f"{td} G5-AUTO-05 — x", "hệ còn việc: G5-T1 — y"]})
    assert not N.chi_chan_vi_cong_truoc({"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": []})
    assert not N.chi_chan_vi_cong_truoc({"trang_thai": "KHONG_DO_DUOC", "ly_do_chan": [f"{td} a"]})


def test_thong_bao_bo_khau_chi_chan_vi_cong_truoc_nhung_giu_cong_da_khoa(tmp_path, monkeypatch):
    import buoc_dang_mo as B

    td = N.TIEN_TO_CONG_TIEN_DE
    monkeypatch.setattr(B, "phan_tich", lambda st, o: {"cong": [
        {"gate": "G1", "vi_tri": "DA_KHOA"}, {"gate": "G2", "vi_tri": "CHO_KY"},
        {"gate": "G5", "vi_tri": "KHAU_CAN_HOAN_THIEN"}, {"gate": "G6", "vi_tri": "KHAU_CAN_HOAN_THIEN"}]})
    ly = {"G1": [f"{td} G1-X — a"], "G2": [f"{td} G2-X — b"], "G5": [f"{td} G5-AUTO-05 — c"],
          "G6": [f"{td} G6-X — d", "nguyên tắc NTC-G6-1 đang ĐỎ: e"]}
    monkeypatch.setattr(N, "trinh_ky", lambda st, g, o: {"trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": ly[g]})
    tb = N.thong_bao(ST, tmp_path)
    # G1 ĐÃ khoá ⇒ luôn báo; G2/G5 chỉ chờ cổng trước ⇒ chưa tới lượt, không báo; G6 còn lý do khác ⇒ báo.
    assert [(x["gate"], x["da_khoa"]) for x in tb] == [("G1", True), ("G6", False)]


def test_la_de_tai_gia_lap(tmp_path):
    for ten, chu in (("gia", json.dumps({"study_kind": " Synthetic_Test "})),
                     ("that", json.dumps({"study_kind": None})), ("hong", "{không phải json")):
        (tmp_path / ten).mkdir()
        (tmp_path / ten / "study_meta.json").write_text(chu, encoding="utf-8", newline="\n")
    assert N.la_de_tai_gia_lap(tmp_path / "gia")
    assert not N.la_de_tai_gia_lap(tmp_path / "that")
    assert not N.la_de_tai_gia_lap(tmp_path / "hong")  # fail-closed: không đọc được ⇒ vẫn báo
    assert not N.la_de_tai_gia_lap(tmp_path / "khong-co")


def test_cli_thong_bao_quet_mac_dinh_bo_de_tai_gia_lap(tmp_path, monkeypatch, capsys):
    import qms_chung as Q

    for ten, kind in (("de-tai-that", None), ("gia-lap-x", "synthetic_test")):
        (tmp_path / "exports" / ten).mkdir(parents=True)
        (tmp_path / "exports" / ten / "study_meta.json").write_text(json.dumps({"study_kind": kind}),
                                                                    encoding="utf-8", newline="\n")
    monkeypatch.setattr(Q, "BASE", tmp_path)
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda st, repo=None: tmp_path / "exports" / st)
    goi = []
    monkeypatch.setattr(N, "thong_bao", lambda st, o: goi.append(st) or [])
    assert N.main(["thong-bao", "--json"]) == 0
    assert goi == ["de-tai-that"]
    capsys.readouterr()
    goi.clear()
    assert N.main(["thong-bao", "--study", "gia-lap-x", "--json"]) == 0  # gọi đích danh vẫn báo được
    assert goi == ["gia-lap-x"]
