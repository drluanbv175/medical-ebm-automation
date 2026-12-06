# -*- coding: utf-8 -*-
"""K18 — CONSORT 2025 mục 27 («mọi tác hại hoặc biến cố ngoài ý muốn ở mỗi nhóm») không được đạt nhờ TIÊU ĐỀ §4b.

Khoảng hở có thật (thấy 04/12/2026 ở kịch bản trọn vòng RCT bắt chéo, tái hiện 05/12/2026): G7
`_khoi_ton_hai_ket_qua` LUÔN in «**§4b Tác hại theo nhóm — biến cố bất lợi (CONSORT 2025 mục 27):**». Yếu tố cũ của
mục 27 chỉ là cụm «tác hại|biến cố bất lợi…» ⇒ khi bên dưới tiêu đề có chữ nhưng KHÔNG có số tác hại nào
(«Biến cố bất lợi được theo dõi trong suốt nghiên cứu.»), luật `chi_o_nhan` thấy «có nội dung dưới tiêu đề» và dòng
tiêu đề thành bằng chứng ⇒ mục 27 «đạt» (xanh giả). Nay yếu tố đòi thuật ngữ tác hại ĐI CÙNG số đếm/tỷ lệ trong cùng
câu (n/N, n (%), %, «n người»), hoặc câu khẳng định không có biến cố ở các nhóm.
"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests.test_k18_ban_thao_theo_muc_20261122 import _bt  # noqa: E402

KQ_RCT = ("## 3. KẾT QUẢ\n\nTrong 450 người được mời, 400 người được ngẫu nhiên hoá và phân tích (n = 200 mỗi nhóm)."
          "\n\nKết cục chính: tỷ lệ kiểm soát 60,0% so với 45,0%; RD 15,0 (KTC 95% 5,2–24,8).\n\n")
TIEU_DE = G7._khoi_ton_hai_ket_qua(None)[0]


def _muc27(dong_4b: list, co_so_lieu=True):
    md = _bt(ket_qua=KQ_RCT + "\n".join(dong_4b) + "\n")
    kq = K.doi_chieu(md, "rct", che_do="ban_thao", co_so_lieu=co_so_lieu)
    ra = [r for r in kq["ket_qua"] if r.chuan == "CONSORT 2025" and r.ma == "27"]
    assert ra, "không thấy CONSORT 2025 mục 27"
    return ra[0]


def test_tieu_de_4b_khong_con_la_bang_chung_khi_duoi_khong_co_so_tac_hai():
    for duoi in ("Biến cố bất lợi được theo dõi trong suốt nghiên cứu.",
                 "Biến cố bất lợi được ghi nhận theo từng nhóm.",
                 "Tác hại sẽ được báo cáo ở bài riêng.",
                 # số ở CÂU KHÁC không phải số tác hại
                 "Biến cố bất lợi được theo dõi hằng tháng. Tỷ lệ tuân thủ thuốc là 92%."):
        r = _muc27([TIEU_DE, duoi + "  ", ""])
        assert r.trang_thai != "dat", (duoi, r.bang_chung)


def test_o_cho_duoi_tieu_de_khong_dat_ca_nhap_lan_nop():
    khoi = G7._khoi_ton_hai_ket_qua(None)
    assert _muc27(khoi, co_so_lieu=None).trang_thai == "chua_do"
    assert _muc27(khoi, co_so_lieu=True).trang_thai == "thieu"


def test_so_tac_hai_theo_nhom_thi_dat_va_bang_chung_la_dong_co_so():
    # khuôn G7 thật: dòng tóm tắt mang «Tác hại: … n = …», dòng sau là số từng nhóm
    khoi = G7._khoi_ton_hai_ket_qua([
        "**`TH_bien_co`** (SAP §15) — Tác hại: người có ít nhất một biến cố bất lợi, theo nhóm — "
        "`G6_TH_bien_co_analysis_summary.json`, n = 400   ",
        "Nhóm chăm sóc thường quy: 9/200 (4,5%); nhóm can thiệp: 12/200 (6,0%)   "])
    r = _muc27(khoi)
    assert r.trang_thai == "dat"
    assert "§4b" not in " ".join(r.bang_chung)


def test_cac_cach_viet_hop_le_deu_dat():
    for khoi in (
            [TIEU_DE, "Biến cố bất lợi: nhóm can thiệp 12/200 (6,0%), nhóm chứng 9/200 (4,5%).  ", ""],
            [TIEU_DE, "Nhóm can thiệp có 12 người (6,0%) gặp biến cố bất lợi, nhóm chứng 9 người (4,5%).  ", ""],
            [TIEU_DE, "Có 12/200 (6,0%) người nhóm can thiệp và 9/200 (4,5%) người nhóm chứng gặp tác dụng phụ.  ",
             ""],
            [TIEU_DE, "Không ghi nhận biến cố bất lợi nào ở cả hai nhóm.  ", ""],
            [TIEU_DE, "", "| Biến cố | Can thiệp | Chứng |", "|---|---|---|",
             "| Biến cố bất lợi, n (%) | 12 (6,0) | 9 (4,5) |", ""],
            [TIEU_DE, "Adverse events occurred in 12/200 (6.0%) and 9/200 (4.5%) participants.  ", ""]):
        r = _muc27(khoi)
        assert r.trang_thai == "dat", (khoi, r.bang_chung)


def test_g7_nhan_tac_hai_khi_mo_ta_sap_khong_neu_thuat_ngu(tmp_path):
    """Mô tả SAP §15 không có thuật ngữ tác hại («Hạ đường huyết nặng») ⇒ G7 gắn «tác hại theo nhóm» vào nhãn để số
    tác hại thật không bị K18 báo thiếu; mô tả đã có thuật ngữ thì nhãn giữ nguyên."""
    import tieu_chi_ban_thao as TB

    from tests.test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _chi_muc, _de_tai
    from tests.test_g7_so_do_luong_bang1_20261122 import TH, _ghi_tom_tat, _sinh, _tom_tat_nhi_phan

    out = _de_tai(tmp_path)
    _ghi_tom_tat(out, _tom_tat_nhi_phan(primary_outcome=TH, multivariate=None, multiple_imputation=None,
                                        table1=None, n_total=218), "G6_TH_hdh_analysis_summary.json")
    _ghi_tom_tat(out, _tom_tat_nhi_phan(primary_outcome=TH, multivariate=None, multiple_imputation=None,
                                        table1=None, n_total=218), "G6_TH_bc_analysis_summary.json")
    _chi_muc(out, [
        {"id": "chinh", "vai": "chinh", "trang_thai": "DA_CHAY", "gate": "G6"},
        {"id": "TH_hdh", "vai": "phu", "sap_muc": "§15", "mo_ta": "Hạ đường huyết nặng",
         "trang_thai": "DA_CHAY", "gate": "G6_TH_hdh"},
        {"id": "TH_bc", "vai": "phu", "sap_muc": "§15", "mo_ta": "Biến cố bất lợi nghiêm trọng",
         "trang_thai": "DA_CHAY", "gate": "G6_TH_bc"}])
    th = G7.gan_ten_nhom(G7.dung_ket_cuc_phu_g6(out, ton_hai=True), {"0": "Chứng", "1": "Can thiệp"})
    text = "\n".join(th)
    assert "(SAP §15) — Hạ đường huyết nặng — tác hại theo nhóm" in text
    assert "(SAP §15) — Biến cố bất lợi nghiêm trọng —" in text and "nghiêm trọng — tác hại theo nhóm" not in text
    # người đối chiếu G6 đã xác nhận số ⇒ nhãn «đối chiếu G6» được gỡ (khuôn bản thảo sau bước đối chiếu)
    da_doi_chieu = [d.replace(" " + G7.NHAN_DOI_CHIEU_G6, "") for d in th]
    md = _sinh(ket_qua_g6={"da_dung": True, "nguon": "G6_analysis_summary.json", "n_total_txt": "218",
                           "n_theo_nhom": None, "bien_bang1": [], "s1": [], "s2": [], "s3": [], "s5": [],
                           "ton_hai": da_doi_chieu})
    r = [x for x in TB.doi_chieu_ban_thao(md, "rct", co_so_lieu=True)["ket_qua"]
         if x.chuan == "CONSORT 2025" and x.ma == "27"][0]
    assert r.trang_thai == "dat" and "§4b" not in " ".join(r.bang_chung), r.bang_chung
