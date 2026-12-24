"""Kịch bản trọn vòng CHUỖI CA (08/12/2026 — biến thể case_series).

Vì sao có tệp này: bác sĩ (07/12/2026) — «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung thực và đừng
để quên sau đó xây đi xây lại hệ thống mất thời gian». Việc 3 của bản đối chiếu yêu cầu hoàn thiện: biến thể case_series
được đưa lên CI (`cat_ngang_chuoi_ca`, id_test `cross_sectional_chuoi_ca`, ma trận `gia-lap-16.yml`) cùng bộ tính cỡ mẫu
theo độ chính xác (tests/test_co_mau_chuoi_ca_20261208.py). Mỗi khiếm khuyết lượt trọn vòng bắt được có một chốt ở đây:

* Lượt 2: G10 BLOCKED vì kho A12 ghi sẵn thiếu 3 PMID (29912015, 33038125, 9595616) — CI không mạng ⇒ danh mục TLTK
  rỗng. Nạp kho bằng lượt CÓ MẠNG, chỉ ghi kết luận dứt khoát (metadata «resolved», rút bài «ok»).
* Lượt 3: K20 TN-HL-07 — tiêu chí loại «Tăng huyết áp thứ phát đã biết» không nói xác định bằng gì (hồ sơ/ICD…).
* Lượt 3: DC-SAI-LECH + G10-AUTO-11 — biện pháp «mất theo dõi» cần phân tích mà không neo được mục SAP nào.
* Lượt 3: STROBE 19 (bản thảo, báo cáo) — chiều tác động viết «cao hơn thực» không khớp mẫu chuẩn; STROBE 4 (đề cương)
  — K17/K18 không nhận «chuỗi ca (case series)» là tên thiết kế dù đề cương ghi đúng.
* Lượt 3: K11 — bảng «10 biến đầu» của DMP cắt nhãn `[:45]` thành «(< 140/90 mm» (chốt ở
  tests/test_g5_nhan_day_du_20261208.py).
* Lượt 5: tiêu chí loại sửa ở lượt 3 thành «… ghi trong hồ sơ bệnh án» khớp điều kiện dữ liệu thường quy của K17 ⇒
  RECORD 2015 áp (đề cương 6.2/7.1/12.3, bản thảo 7 mục); dòng nguồn «ghi … từ hồ sơ khám» làm đề tài thành hỗn hợp mà
  bộ sinh đề cương viết MỌI nguồn là «không thu thập cho câu hỏi nghiên cứu». Kịch bản chuỗi ca là tiến cứu hoàn toàn
  (phiếu ghi tại lần khám chẩn đoán, tiêu chí loại xác định khi khám tuyển) ⇒ không câu nào khẳng định dùng hồ sơ.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import doi_chieu_sai_lech_sap as DS  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import skill_standards as SS  # noqa: E402
import tam_nguyen_tac_de_cuong as TN  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

KB = BTK.kich_ban_kho()["cat_ngang_chuoi_ca"]
G1 = KB["pi"]["G1"]
G3 = KB["pi"]["G3"]
P = BTK.CHUOI_CA
KHO_A12 = ROOT / "tests" / "fixtures" / "gia_lap_a12" / "a12_theo_pmid.json"


def _mau(ma: str, ten: str) -> str:
    return {x.ten: x.mau for x in KCM._STROBE_TIEU_CHI[(ma, "chung")][3]}[ten]


# ── đăng ký trên CI và bộ kiểm 16
def test_kich_ban_dang_ky_tren_ci_va_bo_kiem():
    assert KB["id_test"] == "cross_sectional_chuoi_ca" and KB["thiet_ke"] == "cross_sectional"
    assert K16.KICH_BAN["cross_sectional_chuoi_ca"] == "cat_ngang_chuoi_ca"
    wf = (ROOT / ".github" / "workflows" / "gia-lap-16.yml").read_text(encoding="utf-8")
    assert 'node: "test_gia_lap_bien_the_kho[cross_sectional_chuoi_ca]"' in wf and "kb: cross_sectional_chuoi_ca" in wf


def test_khoi_bien_the_hop_le_va_co_mau_khop_bo_tinh():
    assert G1["bien_the_thiet_ke"]["ma"] == "case_series"
    meta = {"gate_params": {"G1": {"design": "cross_sectional", "bien_the_thiet_ke": G1["bien_the_thiet_ke"]}}}
    assert BTTK.kiem(meta, "cross_sectional") == []
    kq = CMB.co_mau_chuoi_ca(P["p"], P["d"])
    assert kq["n"] == P["n"] == 93
    assert P["n_tuyen"] == math.ceil(P["n"] / (1 - P["mat_theo_doi"])) == G3["confirmed_n"] == 104
    assert G3["prevalence"] == P["p"] and G3["precision"] == P["d"] and G3["dropout"] == P["mat_theo_doi"]


# ── lượt 2: kho A12 ngoại tuyến đủ PMID của bộ tính + JBI, chỉ kết luận dứt khoát
@pytest.mark.parametrize("pmid", ["29912015", "33038125", "9595616"])
def test_kho_a12_co_pmid_cua_kich_ban_va_ket_luan_dut_khoat(pmid):
    kho = json.loads(KHO_A12.read_text(encoding="utf-8"))
    assert kho["metadata"][pmid]["status"] == "resolved"
    assert kho["retraction"][pmid]["status"] == "ok"


# ── lượt 3: TN-HL-07 — tiêu chí chọn/loại có cách xác định
def test_tieu_chi_chon_loai_deu_van_hanh_hoa():
    for d in G1["inclusion_criteria"] + G1["exclusion_criteria"]:
        if TN._CHAN_DOAN_RE.search(d):
            assert TN._NEO_DO_RE.search(d), d
        if re.search(r"tuổi", d, re.I):
            assert re.search(r"\d", d), d
    assert ("Tăng huyết áp thứ phát đã được chẩn đoán (theo kết luận chuyên khoa người bệnh xuất trình khi khám "
            "tuyển)") in G1["exclusion_criteria"]


# ── lượt 5: chuỗi ca tiến cứu hoàn toàn — không câu nào khẳng định dùng dữ liệu thường quy (RECORD không áp)
def test_kich_ban_tien_cuu_khong_khang_dinh_du_lieu_thuong_quy():
    assert re.findall(KCM.DU_LIEU_THUONG_QUY, json.dumps(KB, ensure_ascii=False)) == []
    assert not re.search(r"từ hồ sơ", G1["data_collection_method"])
    assert "ngay tại lần khám chẩn đoán" in G1["data_collection_method"]
    cb = SS.chuan_bao_cao_de_tai("cross_sectional", G1)
    assert "RECORD" not in cb["mo_rong"] and not cb["can_xem"]


# ── lượt 3: DC-SAI-LECH / G10-AUTO-11 — biện pháp cần phân tích phải neo được vào SAP
def test_bien_phap_can_phan_tich_co_cum_neo_sap():
    can = [b for b in G1["bias_controls"] if DS._TU_PHAN_TICH.search(b["bien_phap"])]
    assert [b["sai_lech"] for b in can] == ["Sai lệch do mất theo dõi trước tuần 12"]
    for b in can:
        cach = [c for cum, c in TV.TronVong._NEO_PHAN_TICH if cum.casefold() in b["bien_phap"].casefold()]
        # 24/12/2026: SAP §6 của chuỗi ca là ca đầy đủ, không gán đa trị (biến thể `case_series` khai `du_lieu_thieu`)
        assert ("ca đầy đủ",) in cach and "ca đầy đủ" in BTTK.BIEN_THE["case_series"]["sap_g4"]["du_lieu_thieu"][0]
        assert "SAP §6" in b["bien_phap"]


# ── lượt 3: STROBE 19 — chiều tác động của sai lệch viết đúng mẫu chuẩn (G1 và đoạn hạn chế G7)
def test_chieu_sai_lech_g1_va_doan_han_che_khop_strobe_19():
    y = _mau("19", "chiều tác động của sai lệch")
    for b in G1["bias_controls"]:
        assert re.search(y, b["chieu"], re.I), b["chieu"]
    han_che = KB["ho_so_tron_vong"]["dien_giai"]["muc_4"].split("Hạn chế:", 1)[1]
    assert re.search(y, han_che, re.I) and "ước lượng cao hơn thực tế" in han_che


# ── lượt 3: STROBE 4 / tiêu đề — «chuỗi ca (case series)» là tên thiết kế
@pytest.mark.parametrize("cau", ["Nghiên cứu được thiết kế theo phương pháp chuỗi ca (case series).",
                                 "Tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị: chuỗi ca", "A case series."])
def test_ten_thiet_ke_chuoi_ca_khop_strobe_4_va_ban_thao(cau):
    assert re.search(_mau("4", "tên thiết kế"), cau, re.I)
    assert re.search(TB.THIET_KE_QS, cau, re.I)


def test_tieu_de_kich_ban_neu_ten_thiet_ke():
    assert re.search(TB.THIET_KE_QS, KB["tieu_de"], re.I)


# ── lượt 3 (đọc tài liệu): G1 chép nhãn mã chuỗi «Cắt ngang Mô tả» ⇒ G2/G3/G4/G8/G9 khai sai thiết kế
def test_nhan_thiet_ke_chuoi_ca_khong_chep_nhan_cat_ngang():
    meta = {"gate_params": {"G1": {"design": "cross_sectional", "bien_the_thiet_ke": {"ma": "case_series"}}}}
    nhan = BTTK.nhan_thiet_ke(meta)
    assert nhan == "Nghiên cứu chuỗi ca (Case series)"
    assert "cắt ngang" not in nhan.casefold() and re.search(_mau("4", "tên thiết kế"), nhan, re.I)
