"""QT-08/QT-09 — mã giả danh của chủ thể khác người bệnh đi trọn đề cương → bảng quy trình → G2 → hồ sơ (16/12/2026).

Đo ngày 16/12/2026 trên BTM: chủ nhiệm chốt ghi bác sĩ phụ trách chính bằng mã giả danh BS-01, BS-02… và «bảng mã bác
sĩ» lưu, giữ, huỷ như bảng nối (SOP trích hồ sơ v1.1 mục 6.3 và 8; đề cương nộp Phụ lục F, duyệt 14/12) nhưng bảng
`_quy-trinh-du-lieu.csv` không mang quyết định ⇒ gói G2 (DMP, miễn ICF, mã hoá) thiếu bảng mã bác sĩ; hồ sơ HĐĐĐ Phụ lục
10 câu B10 còn ghi «phiếu không ghi mã bác sĩ điều trị»; trục quy trình của nhat_quan_xuyen_cong vẫn 🟢 «0 mâu thuẫn».
Mỗi test khoá MỘT hành vi.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nhat_quan_xuyen_cong as NQ  # noqa: E402
import quy_trinh_du_lieu as QTD  # noqa: E402

STUDY = "ZZTEST-GIA-DANH-20261216"
DC = """# ĐỀ CƯƠNG
Phiếu chỉ mang mã nghiên cứu. Câu 22: Mã giả danh bác sĩ phụ trách chính (BS-01, BS-02…).
Bảng nối lưu riêng, huỷ sau khi khoá dữ liệu.
"""
G2_SACH = """# GÓI ĐẠO ĐỨC
- Phiếu chỉ mang mã nghiên cứu. Bảng nối lưu riêng.
- Bác sĩ phụ trách chính chỉ ghi bằng mã giả danh, không ghi họ tên hay mã nhân viên.
"""
AN_DANH_BN = ("an_danh", "Phiếu chỉ mang mã nghiên cứu", "SOP", "", "Phiếu chỉ mang mã nghiên cứu")
AN_DANH_BS = ("an_danh", "Bác sĩ phụ trách chính chỉ ghi bằng mã giả danh (BS-01…)", "SOP v1.1 6.3", "",
              "không ghi họ tên hay mã nhân viên")
HUY_BN = ("huy_bang_noi", "Bảng nối lưu riêng, huỷ sau khi khoá dữ liệu", "SOP", "", "Bảng nối lưu riêng")
HUY_BS = ("huy_bang_noi", "Bảng mã bác sĩ lưu, giữ và huỷ như bảng nối", "SOP v1.1 8", "",
          "Bác sĩ phụ trách chính")
NEN = [("thu_thap", "Trích hồ sơ eHospital", "SOP", "", ""), ("nhap_lieu", "Nhập REDCap", "SOP", "", ""),
       ("luu_tru", "Lưu 2 năm sau khi kết thúc nghiên cứu", "PI", "", "Phiếu chỉ mang mã nghiên cứu"),
       ("huy_du_lieu", "Xoá an toàn, có biên bản", "PI", "", "")]
DU = NEN + [AN_DANH_BN, AN_DANH_BS, HUY_BN, HUY_BS]
HO_SO_SACH = {"hdd": {"phu_luc_10": {"B": {"B10": {"giai_thich": "Không — phiếu chỉ ghi mã giả danh bác sĩ phụ "
                                                                 "trách chính (không ghi họ tên hay mã nhân viên)."}}}}}
HO_SO_SAI = {"hdd": {"phu_luc_10": {"B": [{"B10": {"giai_thich": "Không — phiếu không ghi mã bác sĩ điều trị và kết "
                                                                  "quả không báo cáo theo cá nhân bác sĩ."}}]}}}


def _de_tai(tmp_path: Path, *, bang=DU, dc: str = DC, g2: str = G2_SACH, ho_so=HO_SO_SACH, meta_hong=False) -> Path:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    meta = {"topic": "t", "design_code": "cross_sectional", "ho_so_don_vi": ho_so,
            "gate_params": {"G1": {"data_collection_method": "Hồi cứu hồ sơ eHospital"}}}
    (d / "study_meta.json").write_text("{hỏng" if meta_hong else json.dumps(meta, ensure_ascii=False),
                                       encoding="utf-8", newline="\n")
    (d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").write_text(dc, encoding="utf-8", newline="\n")
    (d / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md").write_text(g2, encoding="utf-8", newline="\n")
    with (d / QTD.TEP).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(QTD.COT)
        for r in bang:
            w.writerow(list(r) + [""])
    return d


def _ma(kq: dict) -> list:
    return sorted(x["ma"] for x in kq["loi"] + kq["mau_thuan"] + kq["canh_bao"])


def test_dat_khi_bang_mang_quyet_dinh_gia_danh_bac_si(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path), STUDY)
    assert kq["trang_thai"] == QTD.TRANG_THAI_DAT and _ma(kq) == []


def test_qt08_thieu_quyet_dinh_an_danh_cho_bac_si(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, bang=[r for r in DU if r is not AN_DANH_BS]), STUDY)
    assert _ma(kq) == ["QT-08"] and "«an_danh»" in kq["loi"][0]["noi_dung"]
    assert "bác sĩ" in kq["loi"][0]["noi_dung"] and kq["trang_thai"] == QTD.TRANG_THAI_CHUA_DAT


def test_qt08_thieu_bang_noi_cho_bac_si(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, bang=[r for r in DU if r is not HUY_BS]), STUDY)
    assert _ma(kq) == ["QT-08"] and "«huy_bang_noi»" in kq["loi"][0]["noi_dung"]


def test_qt08_bang_btm_cu_bao_ca_hai_muc(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, bang=NEN + [AN_DANH_BN, HUY_BN]), STUDY)
    assert _ma(kq) == ["QT-08", "QT-08"]


def test_qt08_dong_con_cho_pi_khong_tinh_la_quyet_dinh(tmp_path):
    cho = ("an_danh", "[CẦN PI QUYẾT — cách ghi bác sĩ phụ trách]", "—", "", "")
    kq = QTD.kiem(_de_tai(tmp_path, bang=[r for r in DU if r is not AN_DANH_BS] + [cho]), STUDY)
    assert "QT-08" in _ma(kq) and "QT-03" in _ma(kq)


def test_qt09_ho_so_don_vi_phu_nhan_ma_bac_si_la_mau_thuan(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, ho_so=HO_SO_SAI), STUDY)
    assert _ma(kq) == ["QT-09"] and kq["mau_thuan"][0]["muc"] == "mau_thuan"
    assert "ho_so_don_vi" in kq["mau_thuan"][0]["noi_dung"] and "không ghi mã bác sĩ" in kq["mau_thuan"][0]["noi_dung"]


def test_qt09_dung_meta_duoc_truyen_vao(tmp_path):
    d = _de_tai(tmp_path)
    kq = QTD.kiem(d, STUDY, meta={"ho_so_don_vi": HO_SO_SAI})
    assert _ma(kq) == ["QT-09"]


def test_qt09_goi_g2_phu_nhan_ma_bac_si(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, g2=G2_SACH + "- Phiếu không thu thập mã bác sĩ.\n"), STUDY)
    assert _ma(kq) == ["QT-09"] and "gói đạo đức G2" in kq["mau_thuan"][0]["noi_dung"]


def test_khong_ghi_ho_ten_hay_ma_nhan_vien_khong_phai_phu_nhan(tmp_path):
    g2 = G2_SACH + "- Không ghi họ tên hay mã nhân viên của bác sĩ.\n"
    assert _ma(QTD.kiem(_de_tai(tmp_path, g2=g2), STUDY)) == []


def test_de_cuong_khong_gia_danh_chu_the_thi_khong_doi(tmp_path):
    dc = "# ĐỀ CƯƠNG\nREDCap chỉ chứa mã giả danh và điều tra viên không thấy mã người bệnh.\n"
    kq = QTD.kiem(_de_tai(tmp_path, dc=dc, bang=NEN + [AN_DANH_BN, HUY_BN], ho_so=HO_SO_SAI), STUDY)
    assert _ma(kq) == []


def test_study_meta_hong_bo_phan_ho_so_khong_vo(tmp_path):
    kq = QTD.kiem(_de_tai(tmp_path, meta_hong=True), STUDY)
    assert _ma(kq) == []


def test_truc_nhat_quan_lech_cung_khi_qt09_lech_mem_khi_qt08(tmp_path):
    d = _de_tai(tmp_path / "a", ho_so=HO_SO_SAI)
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    assert NQ._truc_quy_trinh_du_lieu(d, STUDY, meta)["muc"] == NQ.MUC_LECH_CUNG
    d2 = _de_tai(tmp_path / "b", bang=NEN + [AN_DANH_BN, HUY_BN])
    meta2 = json.loads((d2 / "study_meta.json").read_text(encoding="utf-8"))
    assert NQ._truc_quy_trinh_du_lieu(d2, STUDY, meta2)["muc"] == NQ.MUC_LECH_MEM
