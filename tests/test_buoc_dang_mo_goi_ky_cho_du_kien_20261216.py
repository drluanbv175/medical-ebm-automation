# -*- coding: utf-8 -*-
"""Gói ký chờ dữ kiện của `tools/buoc_dang_mo.py` (16/12/2026 — G2 BTM).

Đo ngày 16/12/2026: G2 BTM ở DRAFT_NEEDS_HUMAN_COMPLETION, bảng trách nhiệm AGENT_XONG_CHO_NGUOI, chỉ còn G2-AUTO-05
chờ PI tự tra «đăng ký trong nước» (`gate_params.G2.tra_dang_ky_khac`) rồi tới chữ ký IRB — vậy mà công cụ in «GÓI KÝ:
chưa có», không nêu ô nào phải điền, ở đâu, rồi ký gì. Bộ đo GIẢ tiêm vào (tất định, không mạng, không PII). Mỗi test
khoá MỘT hành vi; `danh_sach_khoa` và mã thoát giữ nguyên nghĩa.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_TESTS = Path(__file__).resolve().parent
_TOOLS = _TESTS.parent / "tools"
for _p in (str(_TOOLS), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import buoc_dang_mo as B  # noqa: E402

STUDY = "de-tai-thu-goi-cho-du-kien"
O_TRUOC = "WHO ICTRP: PI đã tự tra, không thấy trùng; đăng ký trong nước: [CẦN BÁC SĨ TỰ TRA]"
O_SAU = "Số phê duyệt IRB: [CẦN sau khi nhận]"
BAO_G2 = {"pre_submission_placeholders": ["> WHO ICTRP: PI đã tự tra, không thấy trùng; đăng ký trong nước: "],
          "post_approval_placeholders": [O_SAU, "Approval date: [CẦN sau quyết định IRB]"],
          "post_study_placeholders": []}
CHO_G2 = [{"id": "G2-AUTO-05", "vai": "PI", "label": "Không còn placeholder trọng yếu"},
          {"id": "G2-HUMAN-01", "vai": "IRB", "label": "Quyết định IRB"},
          {"id": "G2-HUMAN-02", "vai": "IRB", "label": "Ledger IRB"}]
CAM = ("phần máy", "phần của", "việc người", "chờ người", "việc còn lại cho người")


def _thu_muc(tmp_path: Path, gp: Optional[Dict[str, Any]] = None) -> Path:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    for g in B.CONG:
        (d / f"{g}_checkpoint.json").write_text("{}\n", encoding="utf-8", newline="\n")
    gp = gp if gp is not None else {"G2": {"tra_dang_ky_khac": O_TRUOC, "trds_md": {"3": f" {O_SAU}\n PROSPERO: —"},
                                           "da_xong": "đã điền đủ"}}
    (d / "study_meta.json").write_text(json.dumps({"gate_params": gp}, ensure_ascii=False), encoding="utf-8",
                                       newline="\n")
    return d


class _BoDo:
    def __init__(self, muc: Dict[str, str], tn: Optional[Dict[str, str]] = None,
                 cho: Optional[Dict[str, List[Dict[str, str]]]] = None,
                 bao: Optional[Dict[str, Any]] = None) -> None:
        self.muc, self.tn, self.cho, self.bao = muc, tn or {}, cho or {}, bao or {}

    def cham(self, gate: str, study: str, out_dir: Path) -> Dict[str, Any]:
        m = self.muc.get(gate, "PASS")
        st = {"PASS": f"PASS_{gate}", "READY": "READY_FOR_SIGNATURE", "DRAFT": "DRAFT_NEEDS_HUMAN_COMPLETION",
              "BLOCKED": "BLOCKED"}[m]
        return {"muc": m, "status": st, "nguon": "song", "ly_do": "giả", "bao_cao": self.bao.get(gate)}

    def khoa_g2(self, study: str, out_dir: Path):
        return self.muc.get("G2", "PASS") == "PASS", "giả"

    def trach_nhiem(self, study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
        kl = self.tn.get(gate, "AGENT_XONG_CHO_NGUOI")
        con = [{"id": f"{gate}-AUTO-09", "viec": "sửa nguồn"}] if kl == "AGENT_CON_VIEC" else []
        return {"ket_luan": kl, "cho_nguoi": self.cho.get(gate, [{"id": f"{gate}-HUMAN-01", "vai": "PI"}]),
                "agent_con_viec": con, "cho_cong_truoc": []}

    def chay(self, d: Path) -> Dict[str, Any]:
        return B.phan_tich(STUDY, d, cham=self.cham, khoa_g2=self.khoa_g2, trach_nhiem=self.trach_nhiem,
                           mo_khoa=lambda s, o: {}, tu_choi_khoa=lambda s, o: {}, phai_mo_lai=lambda s, o: {})


def _g2_cho(tmp_path: Path, **kw) -> Dict[str, Any]:
    bo = _BoDo(muc={"G2": "DRAFT", **kw.pop("muc", {})}, cho={"G2": CHO_G2, **kw.pop("cho", {})},
               bao={"G2": BAO_G2, **kw.pop("bao", {})}, tn=kw.pop("tn", None))
    return bo.chay(_thu_muc(tmp_path, kw.pop("gp", None)))


def test_g2_cho_du_kien_co_goi_ky_dung_thu_tu(tmp_path):
    kq = _g2_cho(tmp_path)
    goi = kq["goi_ky_cho_du_kien"]
    assert goi["gate"] == "G2" and goi["loai"] == "ky"
    assert [m["id"] for m in goi["du_kien"]] == ["G2-AUTO-05"] and goi["du_kien"][0]["vai"] == "PI"
    assert goi["muc_ky"] == ["G2-HUMAN-01", "G2-HUMAN-02"] and "IRB" in goi["vai"]
    assert any("run_g2_auto.py" in x for x in goi["lenh_kiem"]) and goi["muc_can_dat"] == "READY"


def test_o_can_dien_bo_o_sau_phe_duyet(tmp_path):
    goi = _g2_cho(tmp_path)["goi_ky_cho_du_kien"]
    assert [x["duong_dan"] for x in goi["o_can_dien"]] == ["gate_params.G2.tra_dang_ky_khac"]
    assert "đăng ký trong nước: [CẦN BÁC SĨ TỰ TRA]" in goi["o_can_dien"][0]["trich"]


def test_danh_sach_khoa_va_ma_thoat_giu_nguyen_nghia(tmp_path):
    kq = _g2_cho(tmp_path)
    assert kq["danh_sach_khoa"] == [] and kq["ma_thoat"] == 1 and kq["khau_can_hoan_thien"] == "G2"
    assert "Gói ký chờ dữ kiện: G2" in kq["ket_luan"]


def test_ban_in_noi_goi_ky_da_chuan_bi_va_o_can_dien(tmp_path):
    vb = B.in_bao_cao(_g2_cho(tmp_path))
    assert "GÓI KÝ ĐÃ CHUẨN BỊ — CHỜ DỮ KIỆN THẬT" in vb and "GÓI KÝ: chưa có" not in vb
    assert "gate_params.G2.tra_dang_ky_khac" in vb and "Số phê duyệt IRB" not in vb
    assert "3. KÝ G2" in vb and "G2-HUMAN-01, G2-HUMAN-02" in vb
    for cum in CAM:
        assert cum not in vb.lower(), cum


def test_chi_con_muc_ky_thi_khong_co_goi_cho_du_kien(tmp_path):
    kq = _g2_cho(tmp_path, cho={"G2": CHO_G2[1:]})
    assert kq["goi_ky_cho_du_kien"] is None and "GÓI KÝ: chưa có" in B.in_bao_cao(kq)


def test_he_con_viec_thi_khong_co_goi_cho_du_kien(tmp_path):
    assert _g2_cho(tmp_path, tn={"G2": "AGENT_CON_VIEC"})["goi_ky_cho_du_kien"] is None


def test_bi_chan_khong_phai_cho_du_kien(tmp_path):
    assert _g2_cho(tmp_path, muc={"G2": "BLOCKED"})["goi_ky_cho_du_kien"] is None


def test_bo_cham_khong_phan_loai_thi_khong_doan_o(tmp_path):
    kq = _g2_cho(tmp_path, bao={"G2": {"automatic_criteria": []}})
    assert kq["goi_ky_cho_du_kien"]["o_can_dien"] is None
    assert "không đoán" in B.in_bao_cao(kq)


def test_o_truoc_nop_ngoai_gate_params_van_duoc_neu(tmp_path):
    goi = _g2_cho(tmp_path, gp={"G2": {"da_xong": "đủ"}})["goi_ky_cho_du_kien"]
    assert goi["o_can_dien"] and goi["o_can_dien"][0]["duong_dan"] == ""
    assert "WHO ICTRP" in goi["o_can_dien"][0]["trich"]


def test_g2_ready_van_vao_danh_sach_khoa_nhu_cu(tmp_path):
    kq = _g2_cho(tmp_path, muc={"G2": "READY"})
    assert [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"] and kq["goi_ky_cho_du_kien"] is None


def test_cong_sau_danh_sach_cho_du_kien_in_tiep_theo(tmp_path):
    cho_g4 = [{"id": "G4-AUTO-03", "vai": "STATISTICIAN", "label": "SAP"},
              {"id": "G4-HUMAN-01", "vai": "STATISTICIAN", "label": "ký SAP"}]
    kq = _g2_cho(tmp_path, muc={"G2": "READY", "G3": "PASS", "G4": "DRAFT"}, cho={"G4": cho_g4})
    assert [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"] and kq["goi_ky_cho_du_kien"]["gate"] == "G4"
    assert "TIẾP THEO DANH SÁCH TRÊN — GÓI KÝ ĐÃ CHUẨN BỊ — CHỜ DỮ KIỆN THẬT (G4" in B.in_bao_cao(kq)
