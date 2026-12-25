# -*- coding: utf-8 -*-
"""Bài báo: câu dẫn y văn phải có nguồn, và cổng G7 chấm cả bản gửi đi (26/12/2026).

Đo 59 bài giả lập trước khi sửa: luật K10 đòi trích dẫn cho số liệu của chính bài ở 57 bài, còn phần «GIỚI THIỆU» chưa
từng được xét; 26 bài có câu «một giả thuyết được nêu trong y văn là …», «… theo hướng dẫn hiện hành» không số tham khảo
mà không chốt nào báo; 47 bài gửi đi còn «…»; Tóm tắt bài hỗn hợp mất câu định tính khi rút theo giới hạn chữ.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import kiem_ban_thao_tap_chi as KB  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402

from tests.test_tep_nop_kem_20261225 import BAI, MA, out  # noqa: E402,F401

GT, PP, BL = "## I. GIỚI THIỆU", "## II. PHƯƠNG PHÁP", "## IV. BÀN LUẬN"
KHONG_TEN = "Một giả thuyết được nêu trong y văn là thuốc ức chế bơm proton làm giảm hấp thu canxi."


def _bai(phan: str, cau: str) -> str:
    return f"{phan}\n\n**Đoạn văn:** {cau}\n"


# ═══════════════════════════ 1. Số liệu của bài khác phải có số tham khảo (K10) ═
@pytest.mark.parametrize("phan,cau,so_loi", [
    # số liệu của chính bài ở Bàn luận không cần trích dẫn
    (BL, "Trong 218 người, tỷ lệ kiểm soát huyết áp là 67,0% ở nhóm can thiệp (RR 1,39; KTC 95% 1,10–1,75).", 0),
    (BL, "Các thử nghiệm được đưa vào có tỷ lệ bỏ cuộc 12,5%.", 0),
    # số liệu của người khác thì cần
    (BL, "Zhou 2016 báo nguy cơ tương đối 1,33 (KTC 95% 1,15–1,54).", 1),
    (BL, "Các nghiên cứu quốc tế báo tỷ lệ 30,5%.", 1),
    (PP, "Tỷ lệ dự kiến 30% lấy từ một nghiên cứu trước.", 1),
    (PP, "Cỡ mẫu tính với tỷ lệ 30% và độ chính xác 5%.", 0),
    (PP, "Tỷ lệ dự kiến lấy từ nghiên cứu của Nguyễn và cộng sự, với tỷ lệ 31,5%.", 1),
    # số tham khảo ở câu liền trước hoặc liền sau là đủ, cách hai câu thì không
    (BL, "Zhou 2016 tìm mười một nghiên cứu [1]. Tổng quan trước báo tỷ lệ 30,5% ở nhóm chứng.", 0),
    (BL, "Tổng quan trước báo tỷ lệ 30,5% ở nhóm chứng. Kết quả đó gộp mười một nghiên cứu [1].", 0),
    (BL, "Zhou 2016 tìm mười một nghiên cứu [1]. Bài này làm khác. Tổng quan trước báo tỷ lệ 30,5% ở nhóm chứng.", 1),
    # phần mở đầu: mỗi mệnh đề tự mang trích dẫn, trừ câu nêu mục tiêu và giả thuyết của bài
    (GT, "Tăng huyết áp gặp ở 25,1% người trưởng thành.", 1),
    (GT, "Tăng huyết áp gặp ở 25,1% người trưởng thành [2].", 0),
    (GT, "Tăng huyết áp là bệnh thường gặp [2]. Tỷ lệ kiểm soát là 31,2%.", 1),
    (GT, "Giả thuyết của nghiên cứu này là tỷ lệ kiểm soát tăng 15,0%.", 0),
    ("## 1. ĐẶT VẤN ĐỀ", "Tăng huyết áp gặp ở 25,1% người trưởng thành.", 1),
])
def test_so_lieu_cua_nguoi_khac_phai_co_nguon(phan, cau, so_loi):
    assert len(KDC.loi_k10(_bai(phan, cau), bai_bao=True)) == so_loi


def test_de_cuong_van_xet_nhu_cu():
    """Đề cương chưa có kết quả của mình: mọi số liệu ở phần bàn luận đều là của người khác."""
    md = _bai(BL, "Tỷ lệ kiểm soát huyết áp là 67,0% ở nhóm can thiệp.")
    assert len(KDC.loi_k10(md)) == 1 and KDC.loi_k10(md, bai_bao=True) == []
    assert KDC.loi_k10(_bai("## III. KẾT QUẢ", "Zhou 2016 báo tỷ lệ 30,5%."), bai_bao=True) == []


def test_pmid_trong_cau_la_nguon_o_bai_bao():
    """Bài mà danh mục chưa có tài liệu đó thì bản gửi đi còn «(PMID …)»: có nguồn, chỉ chưa đổi thành số."""
    for phan, cau in (("## 1. ĐẶT VẤN ĐỀ", "Tăng huyết áp gặp ở 25,1% người trưởng thành (PMID 12345678)."),
                      (BL, KHONG_TEN[:-1] + " (PMID 12345678)."),
                      (BL, "Tổng quan trước báo tỷ lệ 30,5%. Tổng quan đó gộp mười thử nghiệm (PMID: 12345678).")):
        md = _bai(phan, cau)
        assert KDC.loi_k10(md, bai_bao=True) + KDC.loi_k15(md, bai_bao=True) == [], cau
        assert KDC.loi_k10(md) + KDC.loi_k15(md), "đề cương nộp dùng số tham khảo"


# ══════════════════ 2. Dẫn y văn, hướng dẫn mà không nói tài liệu nào (K15) ═
@pytest.mark.parametrize("cau,nhan", [
    (KHONG_TEN, "nêu trong y văn"),
    ("Kết quả phù hợp với các hướng dẫn hiện hành.", "phù hợp với các hướng dẫn hiện hành"),
    ("Người bệnh được điều trị theo hướng dẫn quốc tế hiện nay.", "theo hướng dẫn quốc tế hiện nay"),
    ("Y văn gợi ý thuốc này giảm nhập viện.", "Y văn gợi ý"),
    ("Người bệnh được xử trí theo hướng dẫn lâm sàng mới nhất.", "theo hướng dẫn lâm sàng mới nhất"),
])
@pytest.mark.parametrize("bai_bao", [False, True])
def test_dan_y_van_khong_neu_tai_lieu_nao(cau, nhan, bai_bao):
    loi = KDC.loi_k15(_bai(BL, cau), bai_bao=bai_bao)
    assert len(loi) == 1 and f"«{nhan}»" in loi[0]
    assert KDC.loi_k15(_bai(BL, cau[:-1] + " [3]."), bai_bao=bai_bao) == []


@pytest.mark.parametrize("cau,bai_bao,so_loi", [
    ("Phần lớn người tham gia là nữ.", True, 0),  # nói về số liệu của chính bài
    ("Phần lớn người tham gia là nữ.", False, 1),
    ("Phần lớn nghiên cứu đo huyết áp tại nhà.", True, 1),
    ("Cần thêm nghiên cứu nhiều cơ sở để kiểm chứng.", False, 0),
    ("Vấn đề này đã được nghiên cứu nhiều ở nước ngoài.", False, 1),
])
def test_tu_mo_ho_o_bai_bao_va_de_cuong(cau, bai_bao, so_loi):
    assert len(KDC.loi_k15(_bai(BL, cau), bai_bao=bai_bao)) == so_loi


# ═══════════════════════════ 3. Công cụ kiểm bản thảo và cổng G7 dùng cùng luật ═
def _k10_k15(md: str, **kw) -> list:
    gh = KB.GIOI_HAN[next(iter(KB.GIOI_HAN))]
    return [x[:3] for x in KB.do_ban_thao(md, gh, **kw)["vi_pham"] if x.startswith(("K10", "K15"))]


def test_cong_cu_kiem_ban_thao_theo_giai_doan_cua_bai():
    md = _bai(BL, "Tỷ lệ kiểm soát huyết áp là 67,0% ở nhóm can thiệp. " + KHONG_TEN)
    assert _k10_k15(md) == ["K15"], "bài đã có kết quả: số liệu của bài không cần trích dẫn"
    assert _k10_k15(md, giao_thuc=True) == ["K10", "K15"], "bài báo giao thức chưa có kết quả"
    assert _k10_k15(md + "\n[CẦN — hạn chế]\n") == ["K10", "K15"], "bản thảo còn ô chờ"
    cua_bai = _bai(BL, "Phần lớn người tham gia là nữ.")
    assert _k10_k15(cua_bai) == [] and _k10_k15(cua_bai, giao_thuc=True) == ["K15"]


def test_bai_bao_giao_thuc_duoc_nhan_ra_khi_kiem(tmp_path, monkeypatch):
    da_goi = []
    monkeypatch.setattr(KB, "do_ban_thao", lambda md, gh, gt=False: da_goi.append(gt) or {
        "so_do": {"o_can": 0}, "vi_pham": [], "ghi_chu": []})
    for ten in ("Bai-bao-giao-thuc.md", "BAN_THAO.md"):
        (tmp_path / ten).write_text(_bai(BL, "Câu."), encoding="utf-8", newline="\n")
        KB.kiem(tmp_path / ten, "Tạp chí Y Dược Thực hành 175")
    assert da_goi == [True, False]


def test_cau_thieu_nguon_doc_than_bai_cua_ban_gui():
    assert G7Q.cau_thieu_nguon("") == []
    than = BAI.replace("## KHAI BÁO", f"**Giải thích:** {KHONG_TEN} Tổng quan trước báo tỷ lệ 30,5%.\n\n## KHAI BÁO")
    loi = G7Q.cau_thieu_nguon(than)
    assert [x[:3] for x in loi] == ["K10", "K15"]
    phu = BAI + "\n## BÀN LUẬN THÊM\n\n" + KHONG_TEN + "\n"
    assert G7Q.cau_thieu_nguon(phu) == G7Q.cau_thieu_nguon(BAI) == [], "phụ lục bảng kiểm không phải lời của bài"


def _tieu_chi(bao: dict, ma: str) -> dict:
    return next(x for x in bao["automatic_criteria"] if x["id"] == ma)


@pytest.mark.parametrize("a12_dat", [True, False, None])
def test_cau_thieu_nguon_thi_g7_auto_07_khong_dat(a12_dat):
    chung = {"manuscript_text": "x", "checkpoints": {}, "meta": {}, "citation_verification_ok": a12_dat}
    sach = _tieu_chi(G7Q.evaluate_g7_quality(**chung, thieu_nguon=[]), "G7-AUTO-07")
    thieu = _tieu_chi(G7Q.evaluate_g7_quality(**chung, thieu_nguon=["K15 dòng 9: «y văn»"]), "G7-AUTO-07")
    assert sach["status"] == ("PASS" if a12_dat else "REVIEW")
    assert thieu["status"] == "REVIEW"
    assert thieu["evidence"].startswith("1 câu dẫn chứng cứ chưa có số tài liệu tham khảo: K15 dòng 9")


def test_cong_g7_cham_ban_gui_di(out, monkeypatch):  # noqa: F811
    """Lỗi chỉ có ở bản gửi đi (bước dọn bài gây ra) cũng làm cổng không đạt."""
    goc = G7Q.evaluate_study(MA, out, write=False)
    assert _tieu_chi(goc, "G7-AUTO-09")["status"] == "PASS"
    gui = BN.ban_sach(BAI, out, MA)[0].replace("## KHAI BÁO", f"Biến `x_1` là 1.5 điểm. {KHONG_TEN}\n\n## KHAI BÁO")
    monkeypatch.setattr(BN, "ban_sach", lambda *_a, **_k: (gui, []))
    bao = G7Q.evaluate_study(MA, out, write=False)
    assert _tieu_chi(bao, "G7-AUTO-09")["status"] == "BLOCK"
    assert _tieu_chi(bao, "G7-AUTO-09")["evidence"].startswith("(bản gửi đi) ")
    assert "1 câu dẫn chứng cứ chưa có số tài liệu tham khảo" in _tieu_chi(bao, "G7-AUTO-07")["evidence"]


def test_ban_gui_di_chi_dung_khi_bai_het_o_cho(out, monkeypatch):  # noqa: F811
    assert G7Q.dung_ban_gui(out, MA, BAI)[0].startswith("# ")
    assert G7Q.dung_ban_gui(out, MA, BAI + "[CẦN — x]") == G7Q.dung_ban_gui(out, MA, " ") == ("", "")
    monkeypatch.setattr(BN, "ban_sach", lambda *_a: (_ for _ in ()).throw(ValueError("hỏng")))
    assert G7Q.dung_ban_gui(out, MA, BAI) == ("", "không dựng được bản gửi đi: ValueError")


def test_loi_o_ban_gui_khong_bao_lai_loi_cua_ban_lam_viec():
    lam_viec = "## IV. BÀN LUẬN\n\nĐiểm trung bình là 1.5 điểm.\n"
    gui = "# Tên bài\n\n" + lam_viec
    assert G7Q._quet_dien_sai_kieu(lam_viec) and G7Q.loi_chi_o_ban_gui(lam_viec, gui) == []
    assert len(G7Q.loi_chi_o_ban_gui(lam_viec, gui + "\nThời gian là 2.5 năm.\n")) == 1
    anh = gui + "\n## ABSTRACT\n\n**Results:** The mean score was 3.5 points in the trial of this study.\n"
    assert G7Q.loi_chi_o_ban_gui(lam_viec, anh) == [], "tóm tắt tiếng Anh dùng dấu chấm thập phân"


# ═══════════════════════════ 4. Tóm tắt bài hỗn hợp giữ cấu phần định tính ═
TT_HON_HOP = """**Đặt vấn đề:** Chưa có thử nghiệm nào ở phòng khám tuyến tỉnh.

**Mục tiêu:** So sánh tỷ lệ đạt đích giữa hai nhóm; tìm hiểu lý do không đạt đích.

**Đối tượng:** 208 người được phân tích; tiêu chí nhận: Tăng huyết áp đang điều trị; Có điện thoại.

**Kết quả:** Tỷ lệ đạt đích là 61,5% và 47,1% (RR 1,31; KTC 95% 1,02–1,67). Kết quả giữ nguyên khi phân tích ca đầy đủ.

**Cấu phần định tính:** Thiết kế hỗn hợp giải thích tuần tự, báo cáo theo GRAMMS và COREQ; 17 người được phỏng vấn; \
người đạt đích nêu «Tin nhắn đến đúng giờ»; người không đạt đích nêu «Quên thuốc khi đi làm xa» và «Lo tác dụng phụ».

**Kết luận:** Tin nhắn làm tăng tỷ lệ đạt đích. Nên triển khai ở phòng khám. Người không đạt đích nêu hai lý do: quên \
thuốc khi đi làm xa và lo tác dụng phụ.
"""


def _rut(tom_tat: str, tran: int, kieu: str = "nhan_cu") -> str:
    return TL.rut_gon(tom_tat, tran, kieu, lambda _t: frozenset())[0]


@pytest.mark.parametrize("kieu", ["nhan_cu", "bon_phan", "mot_doan"])
def test_tom_tat_hon_hop_giu_phan_dinh_tinh_du_rut_toi_da(kieu):
    ngan = _rut(TT_HON_HOP, 1, kieu)
    assert "17 người được phỏng vấn" in ngan and "hiết kế hỗn hợp giải thích tuần tự;" in ngan
    assert "Quên thuốc khi đi làm xa" in ngan, "kết quả mà câu kết luận dựa vào"
    assert "Tin nhắn đến đúng giờ" not in ngan, "kết quả khác bỏ được khi bài còn dài"
    assert "Người không đạt đích nêu hai lý do" in ngan and "Nên triển khai" not in ngan
    assert "GRAMMS" not in ngan
    dai = _rut(TT_HON_HOP, 999, kieu)
    assert "Tin nhắn đến đúng giờ" in dai and "Nên triển khai" in dai and "GRAMMS" not in dai


def test_bai_khong_hon_hop_van_bo_cau_sau_cua_ket_luan():
    khong = "\n\n".join(d for d in TT_HON_HOP.split("\n\n") if not d.startswith("**Cấu phần"))
    assert "Người không đạt đích nêu" not in _rut(khong, 1)


def test_ket_qua_dinh_tinh_khong_chia_nhom_giu_ket_qua_dau():
    tt = TT_HON_HOP.replace("người đạt đích nêu «Tin nhắn đến đúng giờ»; người không đạt đích nêu «Quên thuốc khi đi "
                            "làm xa» và «Lo tác dụng phụ»", "chủ đề chính: «Khoảng cách» và «Chi phí»")
    assert "chủ đề chính: «Khoảng cách» và «Chi phí»" in _rut(tt, 1)


# ═══════════════════════════ 5. Ngoặc kép và «so với» ở bản gửi đi ═
def test_ngoac_kep_va_so_voi_nhu_de_cuong_nop():
    van = ("## TÓM TẮT\n\nNgười bệnh nêu «quên thuốc»; metformin vs giả dược.\n\n"
           "## ABSTRACT\n\nMetformin vs placebo.\n\n"
           "## IV. BÀN LUẬN\n\nSulfonylurea vs. metformin.\n\n## TÀI LIỆU THAM KHẢO\n\n"
           "[1] Le A. Thuốc «A» vs thuốc B. Tap chi. 2020.\n")
    ra = BN._ngoac_kep_viet(van)
    assert "nêu “quên thuốc”; metformin so với giả dược." in ra and "Sulfonylurea so với metformin." in ra
    assert "Metformin vs placebo." in ra, "tóm tắt tiếng Anh giữ «vs»"
    assert "[1] Le A. Thuốc «A» vs thuốc B." in ra, "danh mục giữ chữ của nguồn"


def test_ban_sach_khong_con_ngoac_nhon(out):  # noqa: F811
    bai = BAI.replace("**Hạn chế:** Một phòng khám", "**Hạn chế:** Người bệnh nêu «quên thuốc». Một phòng khám")
    sach = BN.ban_sach(bai, out, MA)[0]
    assert "nêu “quên thuốc”" in sach and "«" not in sach
