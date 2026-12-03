# -*- coding: utf-8 -*-
"""Kết cục chính: hợp đồng SAP CŨ không được làm hết hiệu lực lời xác nhận «cùng một kết cục» của chủ nhiệm khi
không mô tả nào đổi · lệch kết cục chính là việc của NGƯỜI (👤 PI), không phải việc hệ (03/12/2026).

Sự cố (Research Governor nhận việc «kết cục chính BTM» bác sĩ giao 03/12): SAP BTM sửa 02/12 ở chỗ KHÁC §2, hợp đồng
SAP chưa lập lại ⇒ `nhat_quan_xuyen_cong` coi như «chưa có SAP» cho mọi trục ⇒ tập kết cục chính còn 3 nơi (G0, G1,
TRDS 19) thay vì 4 ⇒ dấu vân tay đổi (be7a10ba… → 8b6abf40…) ⇒ lời xác nhận chủ nhiệm ký 15/11 bị báo «mô tả đã đổi
sau khi xác nhận» và đề tài bị gắn cờ đổi kết cục (outcome switching) — dù SAP §2 HIỆN TẠI trùng từng chữ, tính dấu đủ
4 nơi ra ĐÚNG be7a10ba…. Governor còn xếp dòng đó vào «🤖 hệ làm tiếp» trong khi máy không có đường nào giải quyết.
Cách vá: (1) NQ kiểm lời xác nhận với tập ĐỦ, phía SAP đọc từ SAP hiện tại qua bộ đọc SAP duy nhất — chỉ khi dấu trùng
đúng; (2) lệch thật ⇒ NQ khai `vai_giai_quyet: "PI"`, governor xếp 👤.
Đồ gá tổng hợp (tmp_path), không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _bdm, _j, _mo_ta  # noqa: E402

from tests.test_dieu_phoi_thong_nhat_g0g10_20261004 import STUDY, _de_tai, _ghi, _muc, _sua_meta  # noqa: E402

KC_G0 = "Tỷ lệ người bệnh được xét nghiệm đủ UACR và creatinin trong 12 tháng"
KC_SAU = "Được xét nghiệm đủ UACR và creatinin huyết thanh trong cửa sổ 12 tháng (biến XN_DU)"


def _de_tai_btm(tmp_path: Path) -> Path:
    """Hình BTM: G0 diễn đạt theo tỷ lệ; G1, TRDS 19 và SAP §2 diễn đạt theo biến — cùng MỘT kết cục. Hợp đồng SAP
    hợp lệ lúc lập."""
    out = _de_tai(tmp_path, kc_g0=KC_G0, kc_sap=KC_SAU)
    _sua_meta(out, lambda m: m["gate_params"]["G1"].__setitem__("primary_outcome", {"name": KC_SAU}))
    reg = out / f"G2_REGISTRATION_DRAFT_{STUDY}.json"
    d = json.loads(reg.read_text(encoding="utf-8"))
    for it in d["items"]:
        if it["number"] == "19":
            it["value"] = str({"name": KC_SAU})
    _ghi(reg, d)
    sap = out / HD.ten_sap(STUDY)
    _ghi(out / HD.ten_tep(STUDY), HD.lap(sap.read_text(encoding="utf-8"), STUDY, out, HD.NGUON_SUY))
    assert HD.doc(out, STUDY)[1] == [], "đồ gá: hợp đồng SAP phải hợp lệ lúc lập"
    return out


def _xac_nhan(out: Path, dau: str) -> None:
    hom_qua = (datetime.now() - timedelta(days=1)).isoformat(timespec="seconds")

    def sua(m):
        m["gate_params"].setdefault("G10", {})["xac_nhan_ket_cuc_chinh"] = {
            "giai_trinh": "Chủ nhiệm xác nhận: tỷ lệ được xét nghiệm đủ và biến XN_DU là cùng một kết cục",
            "reviewed_at": hom_qua, "reviewed_by_role": "PI", "dau_van_tay": dau}
    _sua_meta(out, sua)


def _sua_sap(out: Path, thay=None, them: str = "") -> None:
    """Sửa SAP SAU khi lập hợp đồng (hợp đồng thành cũ). `thay`: (cũ, mới) trong văn bản SAP; `them`: nối thêm."""
    sap = out / HD.ten_sap(STUDY)
    chu = sap.read_text(encoding="utf-8")
    if thay:
        assert thay[0] in chu
        chu = chu.replace(*thay)
    _ghi(sap, chu + them)


def _kc(out: Path) -> dict:
    return _muc(NQ.doi_chieu(out, STUDY), "ket_cuc_chinh")


def _btm_da_xac_nhan(tmp_path: Path) -> Path:
    """BTM với lời xác nhận của chủ nhiệm gắn ĐÚNG dấu tập 4 nơi (lúc hợp đồng còn hợp lệ)."""
    out = _de_tai_btm(tmp_path)
    k = _kc(out)
    assert [n["cong"] for n in k["nguon"]] == ["G0", "G1", "G2", "G4"] and k["muc"] == NQ.MUC_LECH_MEM
    _xac_nhan(out, NQ.dau_van_tay_ket_cuc(k["nguon"]))
    assert _kc(out)["muc"] == NQ.MUC_KHOP, "đồ gá: xác nhận đúng dấu tập 4 nơi ⇒ khớp"
    return out


# ───────────────────────────────────────────────────────────────────────────── NQ: hợp đồng SAP cũ
def test_hop_dong_cu_sap_khong_doi_xac_nhan_van_hieu_luc(tmp_path):
    """Đúng sự cố BTM: SAP sửa ở chỗ KHÁC §2 ⇒ hợp đồng cũ ⇒ trước đây lệch mềm giả; nay xác nhận vẫn hiệu lực."""
    out = _btm_da_xac_nhan(tmp_path)
    _sua_sap(out, them="\n### §10 PHẦN MỀM\n\n- Python 3.12\n")
    assert HD.doc(out, STUDY)[1], "đồ gá: hợp đồng phải thành CŨ"
    r = NQ.doi_chieu(out, STUDY)
    k = _muc(r, "ket_cuc_chinh")
    assert k["muc"] == NQ.MUC_KHOP, k
    assert [n["cong"] for n in k["nguon"]] == ["G0", "G1", "G2", "G4"]  # nêu đủ tập đã so
    assert "SAP HIỆN TẠI" in k["ghi_chu"] and "vai_giai_quyet" not in k
    # Hợp đồng cũ vẫn được báo ở trục riêng — không bị che.
    assert _muc(r, "hop_dong_sap")["muc"] == NQ.MUC_LECH_CUNG


def test_hop_dong_cu_sap_doi_kc_thi_van_lech(tmp_path):
    """SAP §2 HIỆN TẠI đổi (hợp đồng cũ vẫn mang câu đã xác nhận) ⇒ phải lệch: đọc SAP hiện tại, không đọc hợp đồng
    cũ."""
    out = _btm_da_xac_nhan(tmp_path)
    _sua_sap(out, thay=(f"**Kết cục chính:** {KC_SAU}", f"**Kết cục chính:** {KC_SAU} sau 30 ngày"))
    assert HD.doc(out, STUDY)[1]
    k = _kc(out)
    assert k["muc"] == NQ.MUC_LECH_MEM and k["vai_giai_quyet"] == "PI", k


def test_hop_dong_cu_g1_doi_thi_van_lech(tmp_path):
    out = _btm_da_xac_nhan(tmp_path)
    _sua_sap(out, them="\n### §10 PHẦN MỀM\n\n- Python 3.12\n")
    _sua_meta(out, lambda m: m["gate_params"]["G1"].__setitem__("primary_outcome", {"name": KC_SAU + " và eGFR"}))
    k = _kc(out)
    assert k["muc"] == NQ.MUC_LECH_MEM and "mô tả đã đổi" in k["ghi_chu"], k


def test_hop_dong_cu_xac_nhan_sai_dau_thi_van_lech(tmp_path):
    out = _de_tai_btm(tmp_path)
    _xac_nhan(out, "0" * 16)
    _sua_sap(out, them="\n### §10 PHẦN MỀM\n\n- Python 3.12\n")
    assert _kc(out)["muc"] == NQ.MUC_LECH_MEM


def test_chua_co_xac_nhan_thi_lech_va_khai_vai_pi(tmp_path):
    out = _de_tai_btm(tmp_path)
    k = _kc(out)
    assert k["muc"] == NQ.MUC_LECH_MEM and k["vai_giai_quyet"] == "PI"
    assert "chưa có xác nhận" in k["ghi_chu"]


def test_ham_tap_du_chi_ap_khi_hop_dong_khong_dung_duoc(tmp_path):
    out = _de_tai_btm(tmp_path)
    ba = [n for n in _kc(out)["nguon"] if n["cong"] != "G4"]
    # Hợp đồng dùng được ⇒ không đọc SAP trực tiếp.
    assert NQ.nguon_kc_kem_sap_khi_hop_dong_cu(out, STUDY, ba, []) is None
    # Đã có nguồn G4 ⇒ không thêm lần nữa.
    co_g4 = ba + [{"cong": "G4", "noi": NQ.NOI_KET_CUC_SAP, "gia_tri": KC_SAU}]
    assert NQ.nguon_kc_kem_sap_khi_hop_dong_cu(out, STUDY, co_g4, ["cũ"]) is None
    # Không có SAP ⇒ None.
    assert NQ.nguon_kc_kem_sap_khi_hop_dong_cu(tmp_path / "khong-co", STUDY, ba, ["cũ"]) is None
    du = NQ.nguon_kc_kem_sap_khi_hop_dong_cu(out, STUDY, ba, ["cũ"])
    assert du[-1] == {"cong": "G4", "noi": NQ.NOI_KET_CUC_SAP, "gia_tri": KC_SAU} and du[:-1] == ba


def test_noi_sap_dung_chung_mot_hang_so(tmp_path):
    """Nguồn G4 qua hợp đồng và qua SAP hiện tại phải cùng `noi` — dấu vân tay gồm cả `noi`."""
    out = _de_tai_btm(tmp_path)
    g4 = [n for n in _kc(out)["nguon"] if n["cong"] == "G4"]
    assert g4 and g4[0]["noi"] == NQ.NOI_KET_CUC_SAP


# ───────────────────────────────────────────────────────────────────────────── Governor: lệch của người ⇒ 👤
def _do(*truc):
    bdm = _bdm(dang_mo="G2", can_ht="G2", khoa=("G0", "G1", "G3"), tai_lieu=("G0", "G1", "G2", "G3", "G4"),
               ngoai=("G3",))
    nq = (1, _j({"thong_so": list(truc), "trang_thai_g10": "REVIEW"}), "")
    return G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(bdm), ""), nhat_quan_xuyen_cong_py=nq), [])


def _truc_kc(vai="PI"):
    x = {"ma": "ket_cuc_chinh", "ten": "Kết cục chính", "muc": "lech_mem", "ghi_chu": "G1 khác «G0»",
         "nguon": [{"cong": "G0", "noi": "a", "gia_tri": "x"}, {"cong": "G1", "noi": "b", "gia_tri": "y"}],
         "cong_trach_nhiem": ["G0", "G1", "G2", "G4", "G8", "G10"]}
    if vai is not None:
        x["vai_giai_quyet"] = vai
    return x


def test_governor_lech_co_vai_giai_quyet_la_viec_cua_nguoi():
    kq = _do(_truc_kc())
    nguoi = [x for x in kq["cho_nguoi"] if x["nguon"] == "nhat_quan_xuyen_cong"]
    assert len(nguoi) == 1 and nguoi[0]["vai"] == "PI" and nguoi[0]["mo_ta"].startswith("lech_mem: Kết cục chính")
    assert not _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong") and not _mo_ta(kq, "cho_toi_luot", "nhat_quan_xuyen_cong")


def test_governor_lech_khong_khai_vai_giu_viec_he():
    """Lệch mềm máy sửa được (NQ không khai vai) ⇒ vẫn là việc hệ như cũ."""
    kq = _do(_truc_kc(vai=None))
    assert len(_mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong")) == 1
    assert not [x for x in kq["cho_nguoi"] if x["nguon"] == "nhat_quan_xuyen_cong"]


def test_governor_chi_con_lech_cua_nguoi_thi_ket_luan_cho_nguoi():
    kq = _do(_truc_kc())
    assert G.ket_luan(kq) == "CHO_NGUOI", G.ket_luan(kq)


def test_nq_that_den_governor_qua_json(tmp_path):
    """Nối hai đầu: JSON NQ thật của hình BTM chưa xác nhận ⇒ governor xếp 👤 [PI]."""
    out = _de_tai_btm(tmp_path)
    k = _kc(out)
    kq = _do(k)
    assert [x["vai"] for x in kq["cho_nguoi"] if x["nguon"] == "nhat_quan_xuyen_cong"] == ["PI"]
