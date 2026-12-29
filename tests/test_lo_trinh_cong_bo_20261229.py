"""Lộ trình công bố quốc tế, đích Q1 hoặc Q2 (29/12/2026): tư vấn, chỉ đọc. Mọi đề tài ở đây là đề tài giả."""
from __future__ import annotations

import copy
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import lo_trinh_cong_bo as Q  # noqa: E402

NAY = dt.date(2027, 1, 15)
MA = "ZZCANARY-CB"


def _tc(vai: str, ten: str, **them) -> dict:
    return {"vai": vai, "ten": ten, "he_xep_hang": "SCImago", "nam": "2025", "hang": "Q1", "nganh": "Tim mạch",
            "ngay_tra": "2027-01-01", "nguon": "trang xếp hạng", **them}


def _meta() -> dict:
    return {"gate_params": {
        "G1": {"design": "cohort"},
        "G2": {"registration_required": False, "recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA",
               "dang_ky_tu_nguyen": {"noi_dang_ky": "OSF", "thoi_diem": "trước khi trích dữ liệu"}},
        "CONG_BO": {"muc_tieu": "Q1", "dong_gop_moi": "Thêm số liệu theo dõi 12 tháng", "nhat_ky_ai": "sổ của đề tài",
                    "tap_chi": [_tc("chinh", "Tạp chí A"), _tc("du_phong", "Tạp chí B"), _tc("du_phong", "Tạp chí C")],
                    "nhieu_chinh": [{"ten": "tuổi", "ti_le_ghi_pct": 100}, {"ten": "hút thuốc", "ti_le_ghi_pct": 62.5}],
                    "cau_chia_se_du_lieu": "mục 7 của phiếu", "nguoi_thong_ke_doc_lap": True,
                    "van_ban_don_vi": {"trich_du_lieu": "số 1", "cong_bo": "số 2", "cong_cu_ai": "số 3"}}}}


def _chay(tmp_path: Path, meta: dict, muc: str = "mo_rong_boi_canh", cong: str = "G4", **kw) -> dict:
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8",
                                              newline="\n")
    if muc:
        (tmp_path / f"G0_KHOANG_TRONG_{MA}.json").write_text(json.dumps({"muc_novelty": {"muc": muc}}),
                                                             encoding="utf-8", newline="\n")
    return Q.kiem(MA, tmp_path, cong, NAY, **kw)


def _tt(kq: dict) -> dict:
    return {m["ma"]: m["trang_thai"] for m in kq["muc"]}


def test_khai_du_thi_dat(tmp_path):
    kq = _chay(tmp_path, _meta())
    assert kq["ket_luan"] == Q.DAT and len(kq["muc"]) == 11
    assert "Không kiểm ở đây" in Q.in_bao_cao(kq)
    assert "không thay cổng nào" in Q.in_bao_cao(kq) and "Cần bác sĩ kiểm chứng" in Q.in_bao_cao(kq)


def test_de_tai_khong_khai_q1_thi_khong_ap_dung(tmp_path):
    kq = _chay(tmp_path, {"gate_params": {"G1": {"design": "cohort"}}})
    assert kq["ket_luan"] == Q.KHONG_AP_DUNG and kq["muc"] == []


def test_khong_doc_duoc_ho_so_thi_chua_do(tmp_path):
    assert Q.kiem(MA, tmp_path, "G4", NAY)["ket_luan"] == Q.CHUA_DO


def test_khuon_trong_khong_muc_nao_dat(tmp_path):
    kq = _chay(tmp_path, {"gate_params": copy.deepcopy(Q.MAU)}, muc="")
    assert kq["ket_luan"] == Q.CHUA_DAT and Q.DAT not in _tt(kq).values()


@pytest.mark.parametrize("muc, mong", [("cap_nhat", Q.CHUA_DAT), ("trung_lap", Q.CHUA_DAT), ("moi_hoan_toan", Q.DAT),
                                       ("chu_la", Q.CHUA_DO), ("", Q.CHUA_DO)])
def test_muc_diem_moi(tmp_path, muc, mong):
    assert _tt(_chay(tmp_path, _meta(), muc=muc))["CB-02"] == mong


def test_thieu_du_phong_hoac_trung_ten_thi_chua_dat(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"].pop()
    assert _tt(_chay(tmp_path, m))["CB-04"] == Q.CHUA_DAT
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][2]["ten"] = "tạp chí  b"
    assert _tt(_chay(tmp_path, m))["CB-04"] == Q.CHUA_DAT


@pytest.mark.parametrize("sua", [{"hang": "Q2"}, {"nganh": ""}, {"nguon": "[CẦN]"}])
def test_hang_khong_q1_hoac_thieu_can_cu(tmp_path, sua):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0].update(sua)
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT


def test_tap_chi_danh_muc_ghi_khong_q1_thi_khong_nhan_loi_khai(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][1].update(ten="bmj open quality", nganh="Chính sách y tế")
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT


@pytest.mark.parametrize("ngay, cong, mong", [("2026-10-17", "G4", Q.DAT), ("2026-10-16", "G4", Q.CHUA_DAT),
                                              ("2026-12-16", "G10", Q.DAT), ("2026-12-15", "G9", Q.CHUA_DAT),
                                              ("2026-12-15", "G10", Q.CHUA_DAT),
                                              ("2027-01-16", "G4", Q.CHUA_DAT), ("hôm qua", "G4", Q.CHUA_DAT)])
def test_han_tra_lai_hang(tmp_path, ngay, cong, mong):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0]["ngay_tra"] = ngay
    assert _tt(_chay(tmp_path, m, cong=cong))["CB-06"] == mong


def test_yeu_to_gay_nhieu(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["nhieu_chinh"][1]["ti_le_ghi_pct"] = None
    kq = _chay(tmp_path, m)
    assert _tt(kq)["CB-07"] == Q.CHUA_DO and kq["ket_luan"] == Q.CHUA_DO
    m["gate_params"]["CONG_BO"]["nhieu_chinh"] = []
    assert _tt(_chay(tmp_path, m))["CB-07"] == Q.CHUA_DAT
    m["gate_params"]["G1"]["design"] = "sr_ma"
    assert _tt(_chay(tmp_path, m))["CB-07"] == Q.KHONG_AP_DUNG
    for la in ("", "[CẦN]", "thiết kế lạ", "before_after"):
        m["gate_params"]["G1"]["design"] = la
        assert _tt(_chay(tmp_path, m))["CB-07"] == Q.CHUA_DO


@pytest.mark.parametrize("cach_viet", ["Cohort", "retrospective_cohort", "cat_ngang", "Cắt ngang", "cross-sectional"])
def test_cach_viet_khac_cua_thiet_ke_khong_thoat_muc_gay_nhieu(tmp_path, cach_viet):
    m = _meta()
    m["gate_params"]["G1"]["design"] = cach_viet
    m["gate_params"]["CONG_BO"]["nhieu_chinh"] = []
    assert _tt(_chay(tmp_path, m))["CB-07"] == Q.CHUA_DAT


@pytest.mark.parametrize("dong, mong", [({"ten": "", "ti_le_ghi_pct": 90}, Q.CHUA_DAT),
                                        ({"ten": "BMI", "ti_le_ghi_pct": 0}, Q.CHUA_DAT),
                                        ({"ten": "BMI", "ti_le_ghi_pct": 101}, Q.CHUA_DO),
                                        ({"ten": "BMI", "ti_le_ghi_pct": True}, Q.CHUA_DO),
                                        ({"ten": "BMI", "ti_le_ghi_pct": float("nan")}, Q.CHUA_DO)])
def test_ti_le_ghi_sai_thi_khong_dat(tmp_path, dong, mong):
    m = _meta()
    m["gate_params"]["CONG_BO"]["nhieu_chinh"].append(dong)
    assert _tt(_chay(tmp_path, m))["CB-07"] == mong


def test_van_ban_don_vi_phai_du_ba_viec_va_khong_nhan_true_tron(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["van_ban_don_vi"]["cong_bo"] = True
    kq = _chay(tmp_path, m)
    assert _tt(kq)["CB-09"] == Q.CHUA_DAT and "công bố" in Q.in_bao_cao(kq)


HOI_CUU = {"registration_required": False, "recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}


def test_dang_ky(tmp_path):
    m = _meta()
    m["gate_params"]["G2"] = dict(HOI_CUU)
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.CHUA_DAT
    m["gate_params"]["CONG_BO"]["ly_do_khong_dang_ky"] = "chỉ mô tả dịch vụ"
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.DAT
    m["gate_params"]["CONG_BO"]["ly_do_khong_dang_ky"] = ""
    m["gate_params"]["G2"]["dang_ky_tu_nguyen"] = {"noi_dang_ky": "OSF"}
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.CHUA_DAT


@pytest.mark.parametrize("g2, thiet_ke", [({**HOI_CUU, "recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS"}, "cohort"),
                                          ({**HOI_CUU, "registration_required": True}, "cohort"),
                                          ({**HOI_CUU, "registration_required": "true"}, "cohort"),
                                          ({"registration_required": False}, "cohort"), (HOI_CUU, "sr_ma"),
                                          (HOI_CUU, "rct")])
def test_phai_dang_ky_thi_ly_do_hay_tu_nguyen_khong_thay_duoc_ma(tmp_path, g2, thiet_ke):
    m = _meta()
    m["gate_params"]["G1"]["design"] = thiet_ke
    m["gate_params"]["CONG_BO"]["ly_do_khong_dang_ky"] = "đề tài nhỏ, một trung tâm"
    m["gate_params"]["G2"] = {**g2, "dang_ky_tu_nguyen": {"noi_dang_ky": "OSF", "thoi_diem": "trước trích"}}
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.CHUA_DAT
    m["gate_params"]["G2"]["registration_id"] = "chưa có"
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.CHUA_DAT
    m["gate_params"]["G2"]["registration_id"] = "NCT00000000"
    assert _tt(_chay(tmp_path, m))["CB-10"] == Q.DAT


@pytest.mark.parametrize("gia_tri", [False, [], {}, 0, float("nan"), True, 5, None, "", " ", "chưa có", "Không", "TODO",
                                     "\u200b", "[C\u1ea6N]", "[CA\u0302\u0300N dien]", "[cần điền]", "sẽ bổ sung sau",
                                     "có", "yes",
                                     "chưa có thông tin gì, sẽ bổ sung khi hỏi được"])
def test_o_chu_khong_nhan_gia_tri_rong_sai_kieu_hay_cau_chua_co(tmp_path, gia_tri):
    m = _meta()
    m["gate_params"]["CONG_BO"].update(dong_gop_moi=gia_tri, nhat_ky_ai=gia_tri, cau_chia_se_du_lieu=gia_tri)
    m["gate_params"]["CONG_BO"]["van_ban_don_vi"]["cong_bo"] = gia_tri
    tt = _tt(_chay(tmp_path, m))
    assert {tt[k] for k in ("CB-01", "CB-03", "CB-08", "CB-09")} == {Q.CHUA_DAT}


@pytest.mark.parametrize("khoi", [[], "Q1", 5, {}, {"muc_tieu": "SCImago Q1"}, {"muc_tieu": ["Q1"]},
                                  {"muc_tieu": "Q3"}])
def test_khai_hong_khoi_cong_bo_thi_chua_do(tmp_path, khoi):
    assert _chay(tmp_path, {"gate_params": {"CONG_BO": khoi}})["ket_luan"] == Q.CHUA_DO


def test_du_lieu_sai_kieu_khong_lam_hong_cong_cu(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"].update(tap_chi=["x", None, {"ten": 5}, {"ten": "Tạp chí A", "vai": ["chinh"]}],
                                       nhieu_chinh="tuổi", van_ban_don_vi=[1])
    m["gate_params"].update(G1=[1], G2="x")
    for dm in ({"tap_chi": ["x", None, 5, {"ten_khac": 3}]}, {"tap_chi": 5, "chua_ben": {"a": 1}}, {}):
        kq = _chay(tmp_path, m, cong="G9", danh_muc=dm, the_le=dm)
        assert kq["ket_luan"] == Q.CHUA_DAT and Q.in_bao_cao(kq) and Q.in_tap_chi(dm)
    assert _chay(tmp_path, {"gate_params": [1]})["ket_luan"] == Q.CHUA_DO
    (tmp_path / "study_meta.json").write_text("[" * 200000, encoding="utf-8", newline="\n")
    assert Q.kiem(MA, tmp_path, "G4", NAY)["ket_luan"] == Q.CHUA_DO


def test_khong_doc_duoc_danh_muc_thi_hang_chua_do(tmp_path):
    kq = _chay(tmp_path, _meta(), danh_muc={})
    assert _tt(kq)["CB-05"] == Q.CHUA_DO and kq["ket_luan"] == Q.CHUA_DO


def test_dich_q2_nhan_ca_q1_va_q2_dich_q1_chi_nhan_q1(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][1].update(ten="BMJ Open Quality", hang="Q2", nganh="Chính sách y tế")
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT
    m["gate_params"]["CONG_BO"]["muc_tieu"] = "Q2"
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.DAT
    m["gate_params"]["CONG_BO"]["tap_chi"][1]["hang"] = "Q3"
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT


@pytest.mark.parametrize("ten", ["bmj open quality", "BMJ Open Qual", "Int J Quality in Health Care"])
def test_ten_viet_tat_khong_thoat_danh_muc(tmp_path, ten):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][2].update(ten=ten, nganh="Chính sách y tế")
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT


@pytest.mark.parametrize("sua", [{"nam": "1990"}, {"nam": "2099"}, {"nam": True}, {"he_xep_hang": ""}])
@pytest.mark.parametrize("thu_tu", [0, 2])
def test_nam_va_he_xep_hang_phai_dung_o_moi_tap_chi(tmp_path, sua, thu_tu):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][thu_tu].update(sua)
    assert _tt(_chay(tmp_path, m))["CB-05"] == Q.CHUA_DAT


def test_ten_viet_and_hay_dau_to_hop_van_la_mot_tap_chi():
    dm = json.loads(Q.DANH_MUC.read_text(encoding="utf-8"))["tap_chi"]
    assert Q.tim_tap_chi(dm, "Antimicrobial resistance and infection control")["hang"] == "Q1"
    assert Q.ten_gon("Tạp chí Thận") == Q.ten_gon("Ta\u0323p chi\u0301 Tha\u0323\u0302n,") and not Q.tim_tap_chi(dm, "")


@pytest.mark.parametrize("ten, sua, mong", [
    ("Diabetic Medicine", {"nganh": "Nội tiết"}, Q.CHUA_DO), ("Diabetic Medicine", {"nganh": "Đái tháo đường"}, Q.DAT),
    ("European Geriatric Medicine", {"nganh": "Lão học"}, Q.CHUA_DO), ("PLOS ONE", {"nganh": "Đa ngành"}, Q.DAT),
    ("PLOS ONE", {"nganh": "Đa ngành", "he_xep_hang": "JCR"}, Q.CHUA_DO)])
def test_khai_nganh_hoac_he_khac_danh_muc_thi_chua_do(tmp_path, ten, sua, mong):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0].update(ten=ten, **sua)
    assert _tt(_chay(tmp_path, m))["CB-05"] == mong


@pytest.mark.parametrize("chua_xong", ["chưa đăng ký", "đang xin", "Chờ duyệt", "0", "sẽ làm sau"])
def test_viec_con_do_khong_phai_loi_khai(tmp_path, chua_xong):
    m = _meta()
    m["gate_params"]["G2"] = {"registration_required": True, "registration_id": chua_xong}
    m["gate_params"]["CONG_BO"].update(dong_gop_moi=chua_xong, nhat_ky_ai=chua_xong)
    m["gate_params"]["CONG_BO"]["van_ban_don_vi"]["cong_bo"] = chua_xong
    tt = _tt(_chay(tmp_path, m))
    assert {tt[k] for k in ("CB-01", "CB-03", "CB-09", "CB-10")} == {Q.CHUA_DAT}


def test_cau_mo_dau_bang_chua_ma_co_noi_dung_van_nhan_va_so_van_ban_phai_co_so():
    assert Q.co("Chưa nghiên cứu nào ở Việt Nam theo dõi quá 12 tháng") and not Q.co("12345")
    assert Q.co_ma("số 12/QĐ-BV") and Q.co_ma("osf.io/abcde") and not Q.co_ma("đã có văn bản")


def test_dong_sai_khuon_khong_bi_bo_qua_im_lang(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["nhieu_chinh"].append("BMI chưa đo")
    m["gate_params"]["CONG_BO"]["tap_chi"].append("Tạp chí E")
    tt = _tt(_chay(tmp_path, m))
    assert tt["CB-07"] == Q.CHUA_DAT and tt["CB-04"] == Q.CHUA_DAT


def test_hang_chua_ben_va_ngoai_danh_muc_thi_nhac(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0]["ten"] = "BMC Nephrology"
    chu = Q.in_bao_cao(_chay(tmp_path, m))
    assert "BMC Nephrology: hạng chưa bền" in chu and "Tạp chí B: ngoài danh mục đã tra" in chu


def test_hai_dich_chinh_hoac_ten_trung_theo_ten_viet_tat(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"].append(_tc("chinh", "Tạp chí D"))
    assert _tt(_chay(tmp_path, m))["CB-04"] == Q.CHUA_DAT
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0]["ten"] = "Clin Kidney J"
    m["gate_params"]["CONG_BO"]["tap_chi"][1]["ten"] = "Clinical Kidney Journal"
    assert _tt(_chay(tmp_path, m))["CB-04"] == Q.CHUA_DAT


def test_tu_g7_tap_chi_cua_bai_phai_khop_va_the_le_phai_doc_tai_nguon(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][0]["ten"] = "PLOS ONE"
    m["gate_params"]["CONG_BO"]["tap_chi"][1]["ten"] = "BMJ Open"
    assert "CB-12" not in _tt(_chay(tmp_path, m, cong="G6"))
    assert _tt(_chay(tmp_path, m, cong="G7"))["CB-12"] == Q.CHUA_DAT
    m["gate_params"]["G7"] = {"target_journal": "PLOS ONE"}
    tt = _tt(_chay(tmp_path, m, cong="G7"))
    assert tt["CB-12"] == Q.DAT and tt["CB-13"] == Q.DAT
    m["gate_params"]["G7"] = {"target_journal": "BMJ Open"}
    the_le = {"tap_chi": [{"ten": "BMJ Open", "trang_thai": "CHUA_DOC_DUOC", "ngay_doc": "2027-01-01"}]}
    assert _tt(_chay(tmp_path, m, cong="G7", the_le=the_le))["CB-13"] == Q.CHUA_DO
    the_le["tap_chi"][0].update(trang_thai="DA_DOC", ngay_doc="2026-10-16")
    assert _tt(_chay(tmp_path, m, cong="G7", the_le=the_le))["CB-13"] == Q.CHUA_DAT
    m["gate_params"]["G9"] = {"target_journal": "BMJ Open Quality"}
    assert _tt(_chay(tmp_path, m, cong="G8"))["CB-12"] == Q.DAT
    assert _tt(_chay(tmp_path, m, cong="G9"))["CB-12"] == Q.CHUA_DAT


def test_chi_nhan_nguoi_thong_ke_khi_khai_ro(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["nguoi_thong_ke_doc_lap"] = "có"
    assert _tt(_chay(tmp_path, m))["CB-11"] == Q.CHUA_DAT


def test_chi_hoi_toi_cong_dang_lam(tmp_path):
    kq = _chay(tmp_path, _meta(), cong="G1")
    assert {m["cong"] for m in kq["muc"]} == {"G0", "G1"}
    with pytest.raises(ValueError):
        _chay(tmp_path, _meta(), cong="G11")


def test_chi_doc_khong_ghi_tep(tmp_path):
    _chay(tmp_path, _meta())
    truoc = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    Q.kiem(MA, tmp_path, "G10", NAY)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == truoc


def test_han_ngay_ap_cho_moi_tap_chi(tmp_path):
    m = _meta()
    m["gate_params"]["CONG_BO"]["tap_chi"][2]["ngay_tra"] = "2026-01-01"
    assert _tt(_chay(tmp_path, m))["CB-06"] == Q.CHUA_DAT


def test_danh_muc_that_doc_duoc_va_canh_bao_khi_cu():
    dm = json.loads(Q.DANH_MUC.read_text(encoding="utf-8"))
    ten = [Q.ten_gon(t) for x in dm["tap_chi"] for t in (x["ten"], *x["ten_khac"])]
    assert len(ten) == len(set(ten)) and {x["hang"] for x in dm["tap_chi"]} == {"Q1", "Q2"}
    assert all(x["nganh"] and x["phi_niem_yet"] and x["nguon_phi"] for x in dm["tap_chi"])
    assert all(x["hang_3_nam"].endswith(x["hang"]) for x in dm["tap_chi"] if x["hang_3_nam"])
    assert "DỰ THẢO" in dm["trang_thai"] and dm["han_kiem_lai_ngay"] == Q.HAN_NGAY
    assert "⚠" not in Q.in_tap_chi(dm, "Thận", NAY) and "⚠" in Q.in_tap_chi(dm, "", dt.date(2027, 6, 1))
    assert "Kidney Medicine" in Q.in_tap_chi(dm, "thận", NAY) and "Global Heart" not in Q.in_tap_chi(dm, "thận", NAY)
    assert "Journal of Nephrology" not in Q.in_tap_chi(dm, "thận", NAY, "Q1")


def _ghi(thu_muc: Path, meta: dict) -> None:
    thu_muc.mkdir(exist_ok=True)
    (thu_muc / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")


def test_ma_thoat(tmp_path, capsys, monkeypatch):
    assert Q.main(["--mau"]) == 0 and json.loads(capsys.readouterr().out)["CONG_BO"]["muc_tieu"] == "Q1"
    assert Q.main(["--tap-chi", "--hang", "Q2"]) == 0 and "Global Heart" not in capsys.readouterr().out
    for sai in ("khong-co", "../x", ".", "..", str(tmp_path)):
        assert Q.main(["--study", sai, "--exports", str(tmp_path)]) == 3
    assert Q.main(["--gate", "G99"]) == 3 and Q.main([]) == 3
    chung = ["--study", MA, "--exports", str(tmp_path)]
    _ghi(tmp_path / MA, {"gate_params": Q.MAU})
    assert Q.main(chung) == 1
    _ghi(tmp_path / MA, {"gate_params": {}})
    capsys.readouterr()
    assert Q.main([*chung, "--json"]) == 0 and json.loads(capsys.readouterr().out)["ket_luan"] == Q.KHONG_AP_DUNG
    m = _meta()
    for x in m["gate_params"]["CONG_BO"]["tap_chi"]:
        x.update(ngay_tra=dt.date.today().isoformat(), nam=str(dt.date.today().year - 1))
    _ghi(tmp_path / MA, m)
    assert Q.main(chung) == 2  # G0 chưa có mức điểm mới
    (tmp_path / MA / f"G0_KHOANG_TRONG_{MA}.json").write_text('{"muc_novelty": {"muc": "moi_hoan_toan"}}',
                                                              encoding="utf-8", newline="\n")
    assert Q.main(chung) == 0


def test_thi_nang_luc_khong_gay_vi_khoi_cong_bo():
    """Khoá CONG_BO không phải tên cổng: chỗ duyệt gate_params theo cổng phải bỏ qua, không được lỗi."""
    chu = (ROOT / "tools" / "thi_nang_luc_agent.py").read_text(encoding="utf-8")
    assert "if k in CONG and CONG.index(k) > toi" in chu
