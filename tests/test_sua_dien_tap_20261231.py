# -*- coding: utf-8 -*-
"""Các lỗi làm 19/63 kịch bản diễn tập G0–G10 trượt ngày 30/12/2026, và hai lỗi đo tìm ra cùng đợt.

Mỗi phép thử giữ một nguyên nhân; hồ sơ dựng trong tmp_path hoặc gọi hàm trực tiếp, không cần hồ sơ đề tài nào."""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import do_tong_quan_de_cuong as DTQ  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_chan_thuc as GCT  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
from test_sinh_de_cuong_dat_k17_20261121 import _nguon  # noqa: E402

KHO_A12 = json.loads((GOC / "tests" / "fixtures" / "gia_lap_a12" / "a12_theo_pmid.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def moi_kich_ban():
    return {**GL.KICH_BAN, **KHO.kich_ban_kho(), **GCT.kich_ban_chan_thuc()}


# ── A: SAP §1 trả lời «không làm phân tích nguy cơ cạnh tranh» không phải là một phân tích phải chạy ──────────────
_CANH_TRANH = "Cách đưa biến cố cạnh tranh vào phân tích"


@pytest.mark.parametrize("nhan,tra_loi,bat_buoc", [
    (_CANH_TRANH, "bộ dữ liệu không ghi ngày xảy ra biến cố nên không làm phân tích nguy cơ cạnh tranh; nêu ở hạn chế "
                  "và diễn giải ước lượng có tính tới điều này", False),
    (_CANH_TRANH, "không chạy Fine–Gray", False),
    (_CANH_TRANH, "không làm phân tích Fine–Gray, nêu ở hạn chế", False),
    (_CANH_TRANH, "thêm phân tích nguy cơ cạnh tranh, ghi ngày xảy ra biến cố", True),
    (_CANH_TRANH, "không làm phân tích nguy cơ cạnh tranh; báo số người gặp biến cố theo từng nhóm", True),
    (_CANH_TRANH, "không làm phân tích chính bằng Fine–Gray mà thêm phân tích độ nhạy Fine–Gray", True),
    (_CANH_TRANH, "nêu ở hạn chế", True),
    (_CANH_TRANH, "[CẦN THỐNG KÊ VIÊN — chọn: thêm phân tích nguy cơ cạnh tranh, hoặc báo số người gặp biến cố]", True),
    ("Quần thể phân tích", "mọi người đủ tiêu chuẩn; không làm phân tích riêng cho người bỏ dở", True)])
def test_a_khong_lam_phan_tich_thi_khong_bat_buoc(nhan, tra_loi, bat_buoc):
    sap = f"## §1 — Estimand\n\n- **{nhan}:** {tra_loi}  \n\n## §9 — Độ nhạy\n\n- Complete case vs MI\n"
    muc = HD.muc_sap_bat_buoc(sap)
    assert ("§9", "- Complete case vs MI") in muc
    assert any(nhan in d for _m, d in muc) is bat_buoc


# ── B: tổng quan không ghi nguồn ở lời khai bằng chứng thì phần Giới thiệu không dẫn bài nào ──────────────────────
def test_b_moi_kich_ban_neu_nguon_kiem_duoc(moi_kich_ban):
    assert len(moi_kich_ban) >= 63
    for ma, kb in moi_kich_ban.items():
        ma_bai = re.findall(r"PMID:?\s*(\d{7,8})", str(kb["pi"]["G1"].get("evidence_summary") or ""))
        assert ma_bai, f"{ma}: lời khai bằng chứng không ghi nguồn"
        for p in ma_bai:
            tt = KHO_A12["metadata"][p]["status"], KHO_A12["retraction"][p]["status"]
            assert tt == ("resolved", "ok"), (ma, p)


# ── C: một nghĩa một chữ viết tắt, kể cả trong ngoặc của công thức ────────────────────────────────────────────────
def test_c_cong_thuc_khong_lan_hai_chu_tat():
    ra = SDC.lam_sach("Cỡ mẫu n = 2 × (SD/MD)² với MD = 5,00, SD = 20,00; độ lệch chuẩn (SD) lấy từ y văn")
    assert "(ĐLC/MD)²" in ra and "ĐLC = 20,00" in ra and "(SD/" not in ra
    assert "độ lệch chuẩn (SD)" in ra  # chỗ giải nghĩa chữ tắt giữ nguyên


# ── D: RECORD 6.2 và 7.1 ───────────────────────────────────────────────────────────────────────────────────────
_VAN_MA = "Kết cục xác định bằng mã chẩn đoán ICD-10 trong hồ sơ bệnh án điện tử."
_DAU_MA = "- Đối chiếu cách xác định bằng mã với hồ sơ gốc: "


@pytest.mark.parametrize("meta,g1,mong", [
    ({"routine_code_validation": "Đối chiếu mã ICD-10 với phim X-quang của 100 hồ sơ."}, {},
     "đối chiếu mã ICD-10 với phim X-quang của 100 hồ sơ."),
    ({"design_specific": {"routine_code_validation": "Đọc lại 100 bệnh án"}}, {}, "đọc lại 100 bệnh án."),
    ({"routine_code_validation": "Đọc lại 100 bệnh án"}, {"monitoring_plan": "Kiểm trích dữ liệu sau mỗi 500 hồ sơ"},
     "đọc lại 100 bệnh án."),
    ({}, {"critical_to_quality": "Cùng định nghĩa ca; đối chiếu mã với phim X-quang trong hồ sơ"},
     "đối chiếu mã với phim X-quang trong hồ sơ."),
    ({}, {"critical_to_quality": "Cùng định nghĩa ca", "monitoring_plan": "Họp nhóm hằng tháng", "bias_controls": []},
     SDC.CHAM)])
def test_d_kiem_dinh_ma_doc_loi_khai(tmp_path, meta, g1, mong):
    n = _nguon(tmp_path, "cohort", g1={"critical_to_quality": "", "monitoring_plan": "", "bias_controls": [], **g1},
               g2={"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}, **meta)
    assert SDC.kiem_dinh_ma(n, _VAN_MA) == [_DAU_MA + mong]


def test_d_kich_ban_sinh_thai_ghi_danh_muc_ma(moi_kich_ban):
    kb = moi_kich_ban["cat_ngang_sinh_thai"]
    dong = next(x for x in kb["bien_so"]["ma_tran"] if x[2] == "ket_cuc_chinh")
    g1 = kb["pi"]["G1"]
    assert "ICD-10 S22" in dong[6] and "ICD-10 S22" in g1["primary_outcome"]["measure"]
    assert "đối chiếu mã ICD-10" in str(g1["critical_to_quality"])


# ── E: cột nhóm có ô trống thì G6 ghi mã «0.0», «1.0» ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("khoa", [("0", "1"), ("0.0", "1.0")])
def test_e_cau_tuan_thu_goi_ten_nhom(tmp_path, monkeypatch, khoa):
    def _tt(a, b):
        return {"primary_outcome": {"groups": list(khoa), "group_0": {"n": a}, "group_1": {"n": b}}}

    for ten, nd in (("G6_analysis_summary.json", _tt(95, 89)), ("G6_DN_pp_analysis_summary.json", _tt(85, 67)),
                    (G7.TEP_SAP_KET_QUA_G6, {"phan_tich": [
                        {"id": "DN_pp", "vai": "do_nhay", "trang_thai": "DA_CHAY", "gate": "G6_DN_pp",
                         "mo_ta": "Phân tích theo đề cương"}]})):
        (tmp_path / ten).write_text(json.dumps(nd, ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le",
                        lambda _d: {"hop_le": True, "tom_tat": {"dac_ta_phan_tich": {"group": "nhom"}}})
    monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {}})
    monkeypatch.setattr(G7, "nhan_bien_g7",
                        lambda *_a: {"nhom": {"ma": {"0": "Chăm sóc thường quy", "1": "Tin nhắn SMS"}}})
    (dong,) = G7._tuan_thu_theo_nhom_g7(tmp_path, "X")
    assert "85/95 người ở nhóm chăm sóc thường quy và 67/89 người ở nhóm tin nhắn SMS" in dong


# ── F: phần lớn người chưa theo dõi đủ 3 năm thì không quy hiệu số thô ra số người cần dùng ───────────────────────
@pytest.mark.parametrize("ma", ["thuan_tap_phoi_nhiem", "thuan_tap_mi"])
def test_f_thuan_tap_khong_quy_ra_nnh(moi_kich_ban, ma):
    hs = json.dumps(moi_kich_ban[ma]["ho_so_tron_vong"], ensure_ascii=False, default=str)
    assert "{nnh}" not in hs and "NNH" not in hs
    assert "không phải nguy cơ 3 năm" in moi_kich_ban[ma]["ho_so_tron_vong"]["dien_giai"]["muc_2"]


# ── Trục «điều đã trình Hội đồng»: đề tài đã lập hợp đồng SAP thì `sap_text` là nội dung hợp đồng, không phải chữ ───
@pytest.mark.parametrize("sap_trong_tep,muc", [
    ("Mọi biến cố bất lợi trong 30 ngày sau liều cuối. Phân độ theo CTCAE 5.0", NQ.MUC_KHOP),
    ("Mọi biến cố bất lợi trong 14 ngày sau liều cuối, CTCAE 5.0", NQ.MUC_CAN_XEM)])
def test_truc_hoi_dong_do_duoc_khi_da_lap_hop_dong(tmp_path, sap_trong_tep, muc):
    (tmp_path / "G2_SAFETY_PLAN_X.md").write_text(
        "# KẾ HOẠCH AN TOÀN\n\n## 1. Định nghĩa biến cố bất lợi (AE/SAE/SUSAR) và cách phân độ\n\n- Mọi biến cố bất "
        "lợi trong 30 ngày sau liều cuối.\n- Phân độ theo CTCAE 5.0\n\n## 2. Mốc báo cáo\n\nBáo trong 24 giờ.\n",
        encoding="utf-8", newline="\n")
    (tmp_path / "G4_A5_SAP_FINAL_X.md").write_text(
        f"# SAP\n\n## §15 — An toàn\n\n- **Định nghĩa tổn hại (harms):** {sap_trong_tep}  \n",
        encoding="utf-8", newline="\n")
    kq = NQ._truc_dieu_da_trinh(tmp_path, "X", {"design_code": "rct", "gate_params": {"G1": {}, "G2": {}}},
                                {"nhac": {}, "dong_khai": {}}, date(2026, 12, 31))
    assert kq is not None and kq["muc"] == muc, kq


# ── K23, ô TQ-4: nguồn của câu định nghĩa không có cỡ mẫu để nêu ──────────────────────────────────────────────────
def _tq(*doan: str):
    return DTQ._nghien_cuu_neu_thieu("\n\n".join(doan))


@pytest.mark.parametrize("cau_sau", [
    "Ở bốn tỉnh miền Trung, 12,5% người bệnh có thiếu máu [15].",
    # câu bắt đầu bằng chữ Đ cũng phải tách khỏi câu định nghĩa đứng trước
    "Đo tại ba bệnh viện, 12,5% người bệnh có thiếu máu [15]."])
def test_k23_cau_dinh_nghia_khong_bi_doi_co_mau(cau_sau):
    dn = "Bệnh von Willebrand típ 2 là thể bệnh do yếu tố đông máu bất thường về chất, được phân biệt với típ 1 [14]."
    # cùng một đoạn: nguồn của câu định nghĩa được bỏ qua, nguồn của câu kể số liệu vẫn bị nhắc
    assert _tq(f"{dn} {cau_sau}") == (2, [("15", ["thiết kế", "cỡ mẫu"])])


@pytest.mark.parametrize("cau,thieu", [
    ("Một nghiên cứu tại Hà Nội phân loại người bệnh theo mức nguy cơ [3]. Tỷ lệ kiểm soát là 40%.",
     ["thiết kế", "cỡ mẫu"]),
    ("Theo phân loại hiện hành, 12,5% người bệnh có thiếu máu [3].", ["thiết kế", "cỡ mẫu"]),
    ("Nghiên cứu cắt ngang có phân tầng theo tuổi [3]. Tỷ lệ kiểm soát là 40%.", ["cỡ mẫu"])])
def test_k23_cau_ke_nghien_cuu_van_bi_nhac(cau, thieu):
    assert _tq(cau) == (1, [("3", thieu)])


def test_k23_tong_quan_dem_bang_bai_cong_cu_mo_hinh():
    assert _tq("Một tổng quan hệ thống 45 bộ công cụ nêu 3 trong 8 đặc tính chưa được thử lại [18].") == (1, [])
    assert _tq("Tổng quan hệ thống 117 mô hình báo AUC 0,71 [19].") == (1, [])
