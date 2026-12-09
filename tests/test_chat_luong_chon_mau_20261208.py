# -*- coding: utf-8 -*-
"""Engine «Điểm chất lượng chọn mẫu» (`tools/chat_luong_chon_mau.py`) — 08/12/2026. Ngoại tuyến, hồ sơ giả.

Chốt: bốn mục JBI 2014 (Munn, PMID 25197676) phán đúng từ hồ sơ; mục 1 không bao giờ tự «Có»; kết luận theo mục yếu
nhất, không cộng điểm có trọng số (Jüni 1999, PMID 10493204); thiết kế ngoài phạm vi ⇒ KHONG_AP_DUNG. Cần bác sĩ
kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import chat_luong_chon_mau as CL  # noqa: E402

G3_DAT = {"status": "PASS_G3_CONFIRMED", "contract_version": "G3-2026.1"}


def _meta(**g1) -> dict:
    co_so = {"design": "cross_sectional",
             "population": "Người bệnh ngoại trú ≥ 18 tuổi tại phòng khám A",
             "setting": "Phòng khám A, bệnh viện B",
             "sampling_design": ["ngau_nhien_don"],
             "recruitment_strategy": "Lập khung mẫu là danh sách người bệnh rồi chọn ngẫu nhiên đơn bằng máy tính.",
             "non_response_plan": "Ghi lý do từ chối; so sánh người từ chối với người tham gia theo tuổi, giới."}
    co_so.update(g1)
    return {"gate_params": {"G1": co_so}}


def _kq(meta: dict, g3=G3_DAT) -> dict:
    return {m["ma"]: m["ket_qua"] for m in CL.danh_gia(meta, g3)["muc"]}


# ── hồ sơ tốt
def test_ho_so_tot_dat_phan_may_va_muc_1_van_cho_nguoi():
    kq = CL.danh_gia(_meta(), G3_DAT, "gia")
    assert kq["ket_luan"] == CL.DAT_PHAN_MAY
    assert _kq(_meta()) == {"JBI-1": CL.CAN_NGUOI, "JBI-2": CL.CO, "JBI-3": CL.CO, "JBI-5": CL.CO}
    assert kq["diem"] == {"co": 3, "tong": 4, "chu_thich": kq["diem"]["chu_thich"]}
    assert "PMID 25197676" in " ".join(kq["can_cu"]) and "PMID 10493204" in " ".join(kq["can_cu"])
    assert kq["disclaimer"] == "Cần bác sĩ kiểm chứng."


def test_muc_1_khong_bao_gio_tu_cho_co_ke_ca_khi_moi_thu_day_du():
    for sd in (["toan_bo"], ["ngau_nhien_don"], ["phan_tang", "he_thong"]):
        assert _kq(_meta(sampling_design=sd))["JBI-1"] == CL.CAN_NGUOI


def test_muc_1_khong_khi_thieu_quan_the():
    assert _kq(_meta(population=""))["JBI-1"] == CL.KHONG


# ── JBI 2: cách chọn và khung mẫu
@pytest.mark.parametrize("sd", [["thuan_tien"], ["chu_dich"], ["khac:chọn mẫu thuận tiện"], ["lien_tiep"]])
def test_phi_xac_suat_la_khong(sd):
    assert _kq(_meta(sampling_design=sd))["JBI-2"] == CL.KHONG


def test_tron_xac_suat_va_phi_xac_suat_la_khong_ro():
    assert _kq(_meta(sampling_design=["cum", "khac:chọn mẫu liên tiếp trong từng phòng khám"]))["JBI-2"] == CL.KHONG_RO


def test_xac_suat_khong_khai_khung_mau_la_khong_ro():
    assert _kq(_meta(recruitment_strategy="Chọn ngẫu nhiên đơn bằng máy tính."))["JBI-2"] == CL.KHONG_RO


def test_chon_he_thong_theo_dong_nguoi_benh_danh_so_thu_tu_la_co_khung():
    rs = "Chọn mẫu hệ thống theo dòng người bệnh, bước nhảy k; một người đếm số thứ tự."
    assert _kq(_meta(sampling_design=["he_thong"], recruitment_strategy=rs))["JBI-2"] == CL.CO


def test_chua_khai_sampling_design_la_khong_ro():
    assert _kq(_meta(sampling_design=[]))["JBI-2"] == CL.KHONG_RO


# ── JBI 3: cỡ mẫu theo trạng thái G3
@pytest.mark.parametrize("g3,ky_vong", [
    (G3_DAT, CL.CO),
    ({"status": "BLOCKED"}, CL.KHONG),
    ({"status": "DRAFT_NEEDS_HUMAN_PARAMETERS"}, CL.KHONG_RO),
    ({"status": "DRAFT_READY_NEEDS_STATISTICIAN_REVIEW"}, CL.KHONG_RO),
    (None, CL.KHONG_RO),
])
def test_co_mau_theo_trang_thai_g3(g3, ky_vong):
    assert _kq(_meta(), g3)["JBI-3"] == ky_vong


# ── JBI 5: độ phủ
def test_khong_co_ke_hoach_khong_dap_ung_la_khong():
    assert _kq(_meta(non_response_plan=""))["JBI-5"] == CL.KHONG


@pytest.mark.parametrize("kh", ["Ghi lý do từ chối.", "So sánh người từ chối với người tham gia."])
def test_ke_hoach_thieu_mot_ve_la_khong_ro(kh):
    assert _kq(_meta(non_response_plan=kh))["JBI-5"] == CL.KHONG_RO


# ── kết luận theo mục yếu nhất (không cộng điểm)
def test_mot_muc_khong_keo_ca_ket_luan_xuong_can_sua_du_ba_muc_co():
    kq = CL.danh_gia(_meta(non_response_plan=""), G3_DAT)
    assert kq["ket_luan"] == CL.CAN_SUA and kq["diem"]["co"] == 2


def test_khong_ro_ma_khong_co_khong_la_chua_du_thong_tin():
    assert CL.danh_gia(_meta(), None)["ket_luan"] == CL.CHUA_DU_THONG_TIN


# ── phạm vi
@pytest.mark.parametrize("tk", ["rct", "cohort", "case_control", "diagnostic_accuracy", ""])
def test_thiet_ke_ngoai_pham_vi_khong_ap_dung(tk):
    kq = CL.danh_gia(_meta(design=tk), G3_DAT)
    assert kq["ket_luan"] == CL.KHONG_AP_DUNG and kq["muc"] == [] and kq["ap_dung"] is False


def test_tong_quan_he_thong_khai_khong_ap_dung_chon_mau():
    kq = CL.danh_gia(_meta(sampling_design=["khac:không áp dụng — dữ liệu đã công bố"]), G3_DAT)
    assert kq["ket_luan"] == CL.KHONG_AP_DUNG


# ── CLI + đọc hồ sơ đề tài
def test_cli_doc_ho_so_de_tai(tmp_path, capsys):
    d = tmp_path / "exports" / "de-tai-gia"
    d.mkdir(parents=True)
    (d / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "G3_QUALITY_REPORT.json").write_text(json.dumps(G3_DAT), encoding="utf-8", newline="\n")
    assert CL.main(["--study", "de-tai-gia", "--goc", str(tmp_path), "--json"]) == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["ket_luan"] == CL.DAT_PHAN_MAY and kq["study"] == "de-tai-gia"
    assert CL.main(["--study", "de-tai-gia", "--goc", str(tmp_path)]) == 0
    assert "Cần bác sĩ kiểm chứng." in capsys.readouterr().out


def test_cli_thieu_ho_so_tra_ma_2(tmp_path):
    assert CL.main(["--study", "khong-co", "--goc", str(tmp_path)]) == 2


def test_so_yeu_cau_tro_engine_toi_ham_that():
    so = json.loads((REPO_ROOT / "config" / "yeu_cau_hoan_thien.json").read_text(encoding="utf-8"))
    e = next(x for x in so["engine"] if x["ten"] == "Sampling Quality Score")
    assert e["trang_thai"] == "CO"
    assert {"tep": "tools/chat_luong_chon_mau.py", "ham": "danh_gia"} in e["anh_xa"]
    assert "tests/test_chat_luong_chon_mau_20261208.py" in e["test"]
