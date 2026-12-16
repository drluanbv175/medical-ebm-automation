"""DAMOCLES 2005 (Lancet 2005;365:711-22, PMID 15721478) thi hành ở G2 (hiến chương) và G5 (sổ khuyến nghị).

Thêm 15/12/2026.

Trước đó sổ phạm vi đo DAMOCLES «CHUA_CO»: G2-AUTO-07 chỉ đòi mục 4 kế hoạch an toàn có chữ («DSMB gồm 3 người» là đủ),
G5 không hỏi hội đồng đã khuyến nghị gì trước khi khoá dữ liệu.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import g2_quality_gate as G2Q  # noqa: E402
import g5_quality_gate as G5Q  # noqa: E402
import hien_chuong_dmc as DMC  # noqa: E402

ST = "S-DMC"
META = {"gate_params": {"G2": {"safety_plan_confirmed": True}}}


def _ke_hoach(tmp: Path, muc4: str) -> None:
    text = G2Q.khung_ke_hoach_an_toan(ST)
    for so, tieu_de in G2Q.MUC_KE_HOACH_AN_TOAN:
        noi_dung = muc4 if so == "4" else f"Nội dung mục {so} chủ nhiệm đã điền và rà."
        text = text.replace(f"## {tieu_de}\n\n[CẦN — chủ nhiệm điền]", f"## {tieu_de}\n\n{noi_dung}", 1)
    (tmp / G2Q.ten_ke_hoach_an_toan(ST)).write_text(text, encoding="utf-8", newline="\n")


def _dien(khung: str) -> str:
    return khung.replace("[CẦN — chủ nhiệm điền]", "Nội dung hội đồng và chủ nhiệm đã thống nhất, có biên bản.")


def test_ten_tep_ke_hoach_khop_g2():
    assert DMC.ten_ke_hoach_an_toan(ST) == G2Q.ten_ke_hoach_an_toan(ST)


def test_khai_lap_dmc_ba_trang_thai():
    assert DMC.khai_lap_dmc("Không lập DSMB/DMC: can thiệp nguy cơ tối thiểu, không phân tích giữa kỳ.") is False
    assert DMC.khai_lap_dmc("Không có DSMB vì thử nghiệm nhãn mở ngắn hạn.") is False
    assert DMC.khai_lap_dmc("Thành lập DMC độc lập gồm hai bác sĩ và một thống kê viên.") is True
    assert DMC.khai_lap_dmc("DSMB gồm 3 thành viên độc lập với nhà tài trợ.") is True
    assert DMC.khai_lap_dmc("Lập DMC độc lập; không lập ban điều hành riêng.") is True
    assert DMC.khai_lap_dmc("Nội dung chủ nhiệm đã điền và rà.") is None
    assert DMC.khai_lap_dmc("[CẦN — chủ nhiệm điền]") is None
    assert DMC.khai_lap_dmc("") is None


def test_g2_muc4_khong_noi_ro_thi_review(tmp_path):
    _ke_hoach(tmp_path, "Chủ nhiệm theo dõi an toàn hằng tháng.")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "REVIEW" and "chưa nói rõ có hay không lập" in ev


def test_g2_khong_lap_dat_khong_doi_hien_chuong(tmp_path):
    _ke_hoach(tmp_path, "Không lập DSMB/DMC: nguy cơ tối thiểu, theo dõi ngắn, không phân tích giữa kỳ.")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "PASS" and "không lập DSMB/DMC" in ev


def test_g2_co_lap_thieu_hien_chuong_thi_review(tmp_path):
    _ke_hoach(tmp_path, "Thành lập DMC độc lập gồm hai bác sĩ và một thống kê viên.")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "REVIEW" and f"thiếu {DMC.ten_hien_chuong(ST)}" in ev and "DAMOCLES 2005" in ev


def test_g2_hien_chuong_con_o_can_thi_review(tmp_path):
    _ke_hoach(tmp_path, "Thành lập DMC độc lập gồm hai bác sĩ và một thống kê viên.")
    khung = _dien(DMC.khung_hien_chuong(ST))
    khung = khung.replace("## 5. Dữ liệu được xem, người chuẩn bị báo cáo và quyền xem dữ liệu chưa làm mù\n\n"
                          "Nội dung hội đồng và chủ nhiệm đã thống nhất, có biên bản.",
                          "## 5. Dữ liệu được xem, người chuẩn bị báo cáo và quyền xem dữ liệu chưa làm mù\n\n"
                          "[CẦN — chủ nhiệm điền]")
    (tmp_path / DMC.ten_hien_chuong(ST)).write_text(khung, encoding="utf-8", newline="\n")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "REVIEW" and "mục 5 còn trống" in ev


def test_g2_hien_chuong_thieu_muc_thi_review(tmp_path):
    _ke_hoach(tmp_path, "Thành lập DMC độc lập gồm hai bác sĩ và một thống kê viên.")
    khung = _dien(DMC.khung_hien_chuong(ST)).replace("## 6. ", "## Sáu ")
    (tmp_path / DMC.ten_hien_chuong(ST)).write_text(khung, encoding="utf-8", newline="\n")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "REVIEW" and "thiếu mục «6." in ev


def test_g2_hien_chuong_du_bay_muc_dat(tmp_path):
    _ke_hoach(tmp_path, "Thành lập DMC độc lập gồm hai bác sĩ và một thống kê viên.")
    (tmp_path / DMC.ten_hien_chuong(ST)).write_text(_dien(DMC.khung_hien_chuong(ST)), encoding="utf-8", newline="\n")
    st, ev = G2Q.kiem_ke_hoach_an_toan(tmp_path, ST, "rct", META)
    assert st == "PASS" and "đủ 7 mục DAMOCLES 2005" in ev


def test_khung_chua_dien_khong_bao_gio_dat(tmp_path):
    (tmp_path / DMC.ten_hien_chuong(ST)).write_text(DMC.khung_hien_chuong(ST), encoding="utf-8", newline="\n")
    assert len(DMC.kiem_hien_chuong(tmp_path, ST)) == len(DMC.MUC_HIEN_CHUONG)
    (tmp_path / DMC.ten_so_khuyen_nghi(ST)).write_text(DMC.khung_so_khuyen_nghi(ST), encoding="utf-8", newline="\n")
    assert len(DMC.kiem_so_khuyen_nghi(tmp_path, ST)) == len(DMC.MUC_SO_KHUYEN_NGHI)


def test_g5_khong_phai_thu_nghiem_khong_ap_dung(tmp_path):
    kq = G5Q.tieu_chi_dmc(ST, tmp_path, "cohort", {}, has_real_data=True)
    assert kq["id"] == "G5-AUTO-17" and kq["status"] == "PASS" and "không áp dụng" in kq["evidence"]


def test_g5_khong_lap_khong_ap_dung(tmp_path):
    _ke_hoach(tmp_path, "Không lập DSMB/DMC: nguy cơ tối thiểu.")
    assert G5Q.tieu_chi_dmc(ST, tmp_path, "rct", META, has_real_data=True)["status"] == "PASS"


def test_g5_chua_khai_ro_thi_review(tmp_path):
    kq = G5Q.tieu_chi_dmc(ST, tmp_path, "rct", META, has_real_data=True)
    assert kq["status"] == "REVIEW" and "không đo được" in kq["evidence"]


def test_g5_co_lap_thieu_so_khuyen_nghi_chan_khi_co_du_lieu_that(tmp_path):
    _ke_hoach(tmp_path, "DSMB gồm 3 thành viên độc lập với nhà tài trợ.")
    assert G5Q.tieu_chi_dmc(ST, tmp_path, "rct", META, has_real_data=True)["status"] == "BLOCK"
    assert G5Q.tieu_chi_dmc(ST, tmp_path, "rct", META, has_real_data=False)["status"] == "REVIEW"


def test_g5_co_lap_du_so_khuyen_nghi_dat(tmp_path):
    _ke_hoach(tmp_path, "DSMB gồm 3 thành viên độc lập với nhà tài trợ.")
    (tmp_path / DMC.ten_so_khuyen_nghi(ST)).write_text(_dien(DMC.khung_so_khuyen_nghi(ST)),
        encoding="utf-8", newline="\n")
    kq = G5Q.tieu_chi_dmc(ST, tmp_path, "rct", META, has_real_data=True)
    assert kq["status"] == "PASS" and "đủ 3 mục" in kq["evidence"]


def test_co_so_chuan_g2_g5_va_so_quy_chuan_khai_damocles():
    for cong in (G2Q, G5Q):
        co = [x for x in cong.STANDARDS_BASIS if x.get("standard") == "DAMOCLES 2005"]
        assert co and co[0]["pmid"] == "15721478" and co[0]["doi"] == "10.1016/S0140-6736(05)17965-3"
    so = json.loads((GOC / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    muc = [c for c in so["chuan"] if c["ma"] == "DAMOCLES-2005"]
    assert muc and muc[0]["ap_dung_cong"] == ["G2", "G5"] and muc[0]["pmid"] == ["15721478"]


def test_g5_tieu_chi_duoc_goi_trong_evaluate_study():
    src = (GOC / "tools" / "g5_quality_gate.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if not d.strip().startswith("#")]
    assert "automatic.append(tieu_chi_dmc(study, out_dir, _thiet_ke, meta, has_real_data))" in dong
