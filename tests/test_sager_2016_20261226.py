# -*- coding: utf-8 -*-
"""SAGER 2016 (Heidari 2016, PMID 29451543) vào K17, K18 và bộ viết bài (26/12/2026).

Trước ngày này SAGER chỉ là «chưa đo được», và biểu thức bật chuẩn bỏ sót đúng cách bộ sinh viết phân nhóm nam, nữ. Mỗi
phép thử khoá một hành vi:

  · bảng 24 mục của bài gốc: mục nào cũng có tiêu chí ở đề cương hoặc ở bài báo;
  · chuẩn bật khi đề tài tự nêu phân tích theo giới tính, không bật khi giới chỉ là biến hiệu chỉnh hay đặc điểm nền;
  · đề cương mẫu, bài báo mẫu đủ mục; bỏ từng câu thì đúng mục đó báo thiếu; mục «where relevant» không áp dụng thì
    không tính lỗi;
  · mục chỉ dành cho thử nghiệm theo thiết kế đã khai, không theo chữ «ngẫu nhiên» trong bài;
  · câu có chữ «giới», «nam», «nữ» mà nói chuyện khác (hiệu chỉnh, cơ cấu mẫu, tên vùng) không làm mục nào đạt, còn câu
    bác sĩ thường viết thì được nhận (27/12/2026, các câu do bên phản biện độc lập đặt ra);
  · bộ viết chỉ nói điều kế hoạch đã định trước, chủ nhiệm đã khai và G6 đã làm; kế hoạch không định trước phân nhóm
    nam, nữ thì không câu nào được thêm;
  · loại ước lượng nào của G6 cũng có chỗ ở câu đặt số của nam cạnh số của nữ, hoặc nêu lý do không có;
  · số người rút lui theo giới tính phải cộng khớp với sổ dòng người, và không lộ ô ít người;
  · mức chặn theo đợt chuẩn; bài mẫu giả lập phải đủ cả mục của đợt đang dự thảo.

Văn bản mẫu do hệ viết, số liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import ast
import copy
import csv
import inspect
import json
import re
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CSG  # noqa: E402
import chuan_bien_the_items as CBT  # noqa: E402
import de_xuat_g0_g1 as DX  # noqa: E402
import dot_chuan as DC  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import gia_lap_gioi_tinh as GGT  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import gioi_tinh_sager as GTS  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_gia_lap_16 as KGL  # noqa: E402
import lop_quy_chuan as LQC  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_chuan_bien_the_items as SCB  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402
import ve_bieu_do as VB  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

SG = "SAGER 2016"
DOT = "DC-20261226-SAGER-2016"
MA = "ZZ-SAGER"
SHA = "a" * 64


def _so_dot(tmp_path: Path, monkeypatch, trang_thai: str) -> None:
    """Sổ đợt chuẩn tạm, đợt SAGER ở trạng thái đã nêu: phép thử không phụ thuộc ngày bác sĩ duyệt đợt."""
    so = json.loads(DC.TEP_SO.read_text(encoding="utf-8"))
    for d in so["dot"]:
        if d["ma"] == DOT:
            d.update(trang_thai=trang_thai, hieu_luc=None if trang_thai == "du_thao" else "2027-01-05")
    tep = tmp_path / "dot_chuan_cong.json"
    tep.write_text(json.dumps(so, ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(DC, "TEP_SO", tep)


# ═════════════════════════════════════ 1. Bảng mục và nguồn ═════════════════════════════════════
def test_du_24_muc_muc_nao_cung_do_duoc_o_mot_noi():
    ma = [x[0] for x in CBT.SAGER_2016_ITEMS]
    assert len(ma) == 24 and set(ma) == set(TC._SAGER) == set(CBT.SAGER_2016_VI_TRI)
    dc = {m.ma: m for m in K.danh_sach_muc(SG, "rct")}
    bt = {m.ma: m for m in TB.danh_sach_muc_ban_thao(SG, "rct")}
    for m in ma:
        assert dc[m].yeu_to or (m in bt and bt[m].yeu_to), f"{m}: không có tiêu chí ở nơi nào"
    assert {m for m in ma if m.startswith("B1.")} == set(bt), "bài báo đo bằng Bảng 1"
    so = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]
    assert next(c for c in so if c["ma"] == "SAGER-2016")["dieu_khoan"] == ma


_B1 = [SCB.SAGER_NGUON[3], "", "General principles\t", "• Use the terms carefully.", "• Design to reveal differences.",
       "• Consider social circumstances.", "Recommendations per section of the article\t",
       "Title and abstract\tName the sex.", "Introduction\tSay what is expected.",
       "Methods\tSay how it was considered.",
       "Results\tShow both. Report every analysis. Report withdrawals.",
       "Discussion\tDiscuss meaning. Give the reason. Discuss the consequence.", ""]
_B2 = [SCB.SAGER_NGUON[4], "", "Research approaches ✓\t", *[f"\t✓ Question {i}?" for i in range(1, 12)], "Ethics\t",
       "\t✓ Question 12?", "Source: adapted.", ""]


def test_bo_doc_bang_goc_khong_doan():
    muc, vi_tri = SCB.doc_sager("\n".join(["Lời dẫn", "", *_B1, "Lời giữa", "", *_B2]))
    assert [m[0] for m in muc] == [x[0] for x in CBT.SAGER_2016_ITEMS]
    assert muc[7] == ("B1.7b", "Results", "Results", "Report every analysis.")
    assert vi_tri["B1.7b"] == CBT.SAGER_2016_VI_TRI["B1.7b"] and vi_tri["B2.12"] == CBT.SAGER_2016_VI_TRI["B2.12"]
    thieu_mot = [d for d in _B2 if "Question 5?" not in d]
    la = [d.replace("Ethics", "Ethics\tnội dung lạ") for d in _B2]
    for b1, b2, loi in ((_B1[:-2] + [""], _B2, "Bảng 1 có 9 mục"), (_B1, thieu_mot, "Bảng 2 có"), (_B1, la, "hàng lạ")):
        with pytest.raises(ValueError, match=loi):  # lời báo phải chỉ đúng bảng sai
            SCB.doc_sager("\n".join([*b1, "Lời giữa", "", *b2]))


def test_ma_dieu_khoan_trong_ma_nguon_noi_ve_so():
    tim = [m[1] for rx in LQC.MAU["SAGER-2016"] for m in rx.finditer("SAGER B1.7a, SAGER B2.12 và SAGER 2016")]
    assert tim == ["B1.7a", "B2.12"]


def test_phan_nguoi_doc_chi_neu_muc_may_vua_cham():
    kq = [K.KetQua(SG, ma, "", "", "bat_buoc", tt) for ma, tt in (
        ("B2.5", "dat"), ("B2.7", "canh_bao"), ("B2.12", "khong_ap_dung"), ("B1.5", "bao_cao"), ("B2.1", "dat"))]
    assert [ma for ma, _ in K.phan_nguoi_doc(kq)] == ["B2.5", "B2.7"]
    assert set(TC.SAGER_NGUOI_DOC) <= set(TC._SAGER)


# ═════════════════════════════════════ 2. Khi nào chuẩn bật ═════════════════════════════════════
BAT = ["Phân tích theo giới tính", "So sánh hài lòng theo giới", "Nhóm nhỏ tiền định: Giới (nam/nữ)",
       "Biến điều chỉnh tác động (phân nhóm tiền định, đánh giá tương tác): Giới (nam/nữ)",
       "Ước lượng được trình bày riêng cho nam và nữ", "Tỷ lệ kiểm soát theo từng giới", "sex-disaggregated data",
       "khác biệt giữa nam và nữ về tỷ lệ mắc", "Phân nhóm: tuổi (dưới 60, từ 60), giới tính"]
TAT = ["Biến hiệu chỉnh: tuổi, giới", "mô hình hiệu chỉnh theo tuổi và giới tính", "nam và nữ từ 18 tuổi trở lên",
       "Phân nhóm: không áp dụng; giới là biến hiệu chỉnh", "đặc điểm nền: tuổi, giới tính", "giới hạn của nghiên cứu",
       "phân tích theo giới hạn phát hiện", "Bộ biến: tuổi, giới tính, BMI",
       "phân tầng theo trung tâm; ghép theo tuổi và giới", "Không phân tích theo giới tính", "tỷ lệ mắc trên thế giới",
       "phân nhóm theo tuổi. Giới tính là biến gây nhiễu"]


@pytest.mark.parametrize("cau, bat", [(c, True) for c in BAT] + [(c, False) for c in TAT])
def test_chuan_bat_theo_viec_de_tai_tu_neu(cau, bat):
    assert (SG in dict(K.chuan_ap_dung("cohort", f"# 3. PHƯƠNG PHÁP\n\n{cau}.\n"))) is bat


# ═════════════════════════════════════ 3. Đề cương (K17) ═════════════════════════════════════
CAU_DC = {
    "B2.4": "Kế hoạch định trước một phân tích phụ: hiệu quả của can thiệp được ước lượng riêng ở nam và ở nữ.",
    "B2.5": "Một thử nghiệm trước thấy tỷ lệ đạt đích ở nữ cao hơn ở nam [3].",
    "B2.6": "Nghiên cứu vừa dẫn trình bày kết quả riêng cho nam và nữ.",
    "B2.9": "Nghiên cứu tuyển cả nam và nữ.",
    "B2.9 thai": "Người mang thai không được tuyển vì đích huyết áp trong thai kỳ khác.",
    "B2.7": "Cỡ mẫu tính cho mục tiêu chính và không tính riêng cho so sánh giữa nam và nữ.",
    "B2.8": "- Giới tính: 1 = nam, 2 = nữ.",
    "B2.2": "- Khái niệm: đề tài xét giới tính theo nghĩa sinh học.",
    "B2.10": "- Giới tính được ghi theo giấy tờ tuỳ thân khi đăng ký khám.",
    "B2.11": "- Nhóm nhỏ tiền định: giới (nam/nữ), so sánh ước lượng giữa hai giới bằng phép thử tương tác.",
    "B1.7a": "- Kết quả được trình bày riêng cho nam và cho nữ, kèm khoảng tin cậy 95%.",
    "B1.7b": "- Phân tích này được báo cáo dù có hay không thấy khác biệt giữa nam và nữ.",
    "B1.7c": "- Số người rút lui được báo cáo theo nhóm và theo giới tính.",
    "B2.12": "- Tình trạng mang thai được hỏi riêng tư, chỉ để xét tiêu chuẩn loại.",
}


def _de_cuong(ten: str = "HIỆU QUẢ CỦA TIN NHẮN Ở NGƯỜI TĂNG HUYẾT ÁP",
              thiet_ke: str = "Thử nghiệm ngẫu nhiên hai nhóm.", **thay: str) -> str:
    c = {**CAU_DC, **thay}
    return "\n\n".join([
        f"# ĐỀ CƯƠNG: {ten}", "# TÓM TẮT", "Đánh giá tin nhắn nhắc thuốc.", "# 1. TỔNG QUAN TÀI LIỆU", c["B2.5"],
        c["B2.6"], "# 2. MỤC TIÊU NGHIÊN CỨU", "Đánh giá hiệu quả của tin nhắn nhắc thuốc.", c["B2.4"],
        "# 3. PHƯƠNG PHÁP NGHIÊN CỨU", "## 3.1. Thiết kế nghiên cứu", thiet_ke, "## 3.2. Đối tượng nghiên cứu",
        "Người tăng huyết áp từ 18 tuổi.", c["B2.9"], c.get("loai", "- Loại người đang mang thai."), c["B2.9 thai"],
        "## 3.3. Cỡ mẫu", c["B2.7"], "## 3.4. Biến số nghiên cứu", c["B2.8"], c["B2.2"], c["B2.10"],
        "## 3.5. Phân tích số liệu", c["B2.11"], c["B1.7a"], c["B1.7b"], c["B1.7c"], "## 3.6. Đạo đức nghiên cứu",
        c["B2.12"]]) + "\n"


def _cham(md: str, tk: str = "rct", che_do: str = "de_cuong", bien_the: str | None = None) -> dict:
    kw = {} if che_do == "de_cuong" else {"che_do": che_do, "co_so_lieu": True}
    return {r.ma: r for r in K.doi_chieu(md, tk, bien_the=bien_the, **kw)["ket_qua"] if r.chuan == SG}


def _dem(kq: dict, *tt: str) -> set:
    return {ma for ma, r in kq.items() if r.trang_thai in tt}


THIEU = ("thieu", "canh_bao")


def test_de_cuong_mau_du_moi_muc_ap_dung():
    kq = _cham(_de_cuong())
    assert _dem(kq, *THIEU) == set()
    assert _dem(kq, "khong_ap_dung") == {"B1.4", "B2.3"}
    assert _dem(kq, "bao_cao") == {"B1.1", "B1.2", "B1.3", "B1.5", "B1.6", "B1.8a", "B1.8b", "B1.8c"}


@pytest.mark.parametrize("bo", sorted(CAU_DC))
def test_bo_tung_cau_de_cuong_thi_dung_muc_do_thieu(bo):
    assert _dem(_cham(_de_cuong(**{bo: ""})), *THIEU) == {bo.split()[0]}


@pytest.mark.parametrize("ma, cau, dat", [
    ("B2.5", "Tỷ lệ đạt đích ở nữ cao hơn ở nam.", False),                                    # thiếu trích dẫn
    ("B2.5", "Tỷ lệ mắc trên thế giới cao hơn 20% [3].", False),                               # «thế giới»
    ("B2.5", "Chưa tìm thấy nghiên cứu so sánh nam với nữ.", False),                           # tìm ở đâu?
    ("B2.5", "Chưa tìm thấy nghiên cứu so sánh nam với nữ trên PubMed tính đến 12/2026.", True),
    ("B2.2", "- Khái niệm: đề tài xét giới tính.", False),
    ("B2.2", "- Khái niệm: đề tài xét giới theo nghĩa xã hội.", True),
    ("B2.7", "Cỡ mẫu đủ lực cho mục tiêu chính.", False),
    ("B2.10", "- Giới tính được ghi.", False),
    ("B1.7a", "- Số người rút lui được trình bày riêng cho nam và cho nữ.", False),            # việc của B1.7c
    ("B1.7b", "- Phân tích theo giới tính được báo cáo.", False),
    ("B2.9", "Nghiên cứu tuyển người từ 18 tuổi.", False),
    ("B2.12", "- Người tham gia ký phiếu đồng ý.", False),
    # chữ giới tính giữ vai khác, lời phủ định, việc của nghiên cứu khác
    ("B1.7a", "- Kết quả không được trình bày riêng cho nam và cho nữ.", False),
    ("B1.7a", "- Bảng 1 trình bày tuổi, nghề nghiệp của từng giới tính.", False),
    ("B1.7a", "- Bảng 1 trình bày đặc điểm nền theo nhóm can thiệp và nhóm chứng, trong đó có giới.", False),
    ("B1.7b", "- Nghiên cứu trước báo cáo khác biệt giữa nam và nữ dù cỡ mẫu nhỏ.", False),
    ("B1.7b", "- Phân tích theo giới không được báo cáo dù có hay không khác biệt.", False),
    ("B1.7b", "- Báo cáo kết quả chính, dù giới tính phân bố không đều giữa hai nhóm.", False),
    ("B1.7c", "- Không ghi nhận số người rút lui theo giới tính.", False),
    ("B1.7c", "- Người bỏ cuộc được thay bằng người cùng giới.", False),
    ("B1.7c", "- Người mất theo dõi được gán giá trị theo mô hình gồm tuổi và giới.", False),
    ("B2.4", "Mô tả tuổi và giới của người bệnh.", False),
    ("B2.4", "Đánh giá hiệu quả sau khi hiệu chỉnh tuổi và giới.", False),
    ("B2.5", "Ở Đông Nam Á, tỷ lệ mắc ở phụ nữ cao hơn 20% [3].", False),
    ("B2.5", "Tuổi trung bình là 60, nữ chiếm 57%, tỷ lệ đạt đích cao hơn sau can thiệp [3].", False),
    ("B2.5", "Sau hiệu chỉnh tuổi và giới, nhóm can thiệp có tỷ lệ đạt đích cao hơn nhóm chứng [3].", False),
    ("B2.6", "Nghiên cứu này sẽ phân tích theo giới tính.", False),
    ("B2.7", "Cỡ mẫu đủ lực cho mục tiêu chính, dự kiến 60% là nữ và 40% là nam.", False),
    ("B2.7", "Tỷ lệ nam và nữ lấy theo số người đến khám năm trước.", False),
    ("B2.8", "- Giới tính của người thu thập số liệu được ghi cho mỗi ca trực.", False),
    ("B2.9", "Nghiên cứu trước chỉ tuyển nam giới do thiếu kinh phí.", False),
    ("B2.9", "Người phỏng vấn gồm cả nam và nữ.", False),
    ("B2.9", "Nghiên cứu không tuyển cả nam và nữ.", False),
    ("B2.2", "- Đề tài không định nghĩa giới tính theo nghĩa sinh học hay xã hội.", False),
    ("B2.2", "- Các yếu tố xã hội gồm nghề nghiệp, học vấn, giới, thu nhập.", False),
    ("B2.10", "- Tuổi, giới, chẩn đoán được lấy cùng lúc; xét nghiệm do khoa sinh hoá làm.", False),
    ("B2.10", "- Hồ sơ không ghi giới tính.", False),
    ("B2.10", "- Tỷ lệ đạt đích theo giới tính lấy từ hồ sơ bệnh án.", False),
    ("B2.10", "- Phỏng vấn viên ghi tiền sử hút thuốc và giới thiệu người bệnh tới phòng khám.", False),
    ("B2.11", "- Mô hình gồm các biến định trước: tuổi, giới, và ước lượng của can thiệp kèm KTC 95%.", False),
    ("B2.11", "- Không kiểm định tương tác với giới, không định trước phân tích nào theo giới.", False),
    ("B2.12", "- Mọi người tham gia, cả nam và nữ, ký phiếu đồng ý.", False),
    ("B2.12", "- Chấp thuận của hội đồng được lấy trước khi tuyển, không xét yếu tố giới.", False),
    # cách viết khác của cùng một ý
    ("B2.2", "- Giới tính sinh học của người bệnh (nam hoặc nữ).", True),
    ("B2.2", "- Trong nghiên cứu này, giới tính là đặc điểm sinh học khi sinh ra: nam hoặc nữ.", True),
    ("B2.4", "So sánh hiệu quả của tin nhắn giữa bệnh nhân nam và bệnh nhân nữ.", True),
    ("B2.5", "Phụ nữ đạt đích nhiều hơn nam giới trong một thử nghiệm trước (Nguyễn Văn A, 2020).", True),
    ("B2.5", "Tỷ lệ đạt đích ở nữ là 54%, ở nam là 46% [3].", True),
    ("B2.5", "Nữ giới có tỷ lệ đạt đích cao hơn nam giới 1,2 lần [3,4].", True),
    ("B2.5", "Giới tính nữ là yếu tố liên quan tới đạt đích (OR = 1,4; 95% CI 1,1–1,8) [3].", True),
    ("B2.6", "Phần lớn nghiên cứu đã công bố không tách số liệu theo giới.", True),
    ("B2.6", "Rất ít nghiên cứu trong nước phân tích riêng nam và nữ.", True),
    ("B2.6", "Các nghiên cứu trước chỉ hiệu chỉnh theo giới tính.", True),                # nói rõ đã xét tới mức nào
    ("B2.7", "Cỡ mẫu này không cho phép kết luận riêng cho nam hoặc nữ.", True),
    ("B2.7", "Lực mẫu cho phân nhóm nam và phân nhóm nữ chỉ khoảng 40%.", True),
    ("B2.7", "Mỗi giới cần 120 người để phát hiện chênh lệch 15 điểm phần trăm giữa nam và nữ.", True),
    ("B2.8", "- Giới tính (nam/nữ), ghi trong phiếu thu thập của người bệnh.", True),
    ("B2.8", "- Giới: biến nhị phân, 0 = nữ, 1 = nam.", True),
    ("B2.9", "Nghiên cứu nhận mọi người bệnh, không phân biệt nam nữ.", True),
    ("B2.9", "Người bệnh thuộc cả hai giới đều được mời tham gia.", True),
    ("B2.9", "Không giới hạn giới tính khi tuyển.", True),
    ("B2.10", "- Người bệnh tự khai giới tính trong phiếu.", True),
    ("B2.10", "- Giới tính lấy theo thẻ bảo hiểm y tế.", True),
    ("B2.10", "- Giới tính theo hồ sơ bệnh án.", True),
    ("B2.11", "- Phân tích dưới nhóm định trước: ước lượng RR riêng cho nam và nữ, kiểm định nhóm × giới.", True),
    ("B1.7a", "- Bảng 4 sẽ có hai cột: nam và nữ.", True),
    ("B1.7a", "- Kết quả chính được trình bày cho toàn mẫu, cho nam và cho nữ.", True),
    ("B1.7b", "- Kết quả phân nhóm nam, nữ được công bố đầy đủ, không phụ thuộc giá trị p.", True),
    ("B1.7b", "- Báo cáo mọi phân tích theo giới, có hay không có ý nghĩa thống kê.", True),
    ("B1.7b", "- Kết quả theo giới tính được báo cáo ngay cả khi không khác biệt.", True),
    ("B1.7c", "- Số bệnh nhân bỏ trị, không tái khám được báo cáo riêng cho nam và nữ.", True),
    ("B1.7c", "- Tỷ lệ mất dấu được trình bày theo giới.", True),
    ("B2.12", "- Phụ nữ trong tuổi sinh đẻ được tư vấn dùng biện pháp ngừa thai.", True),
    ("B2.12", "- Khám vú có nhân viên nữ đi kèm.", True),
])
def test_cau_de_cuong_gan_dung_hoac_du_y(ma, cau, dat):
    assert (ma not in _dem(_cham(_de_cuong(**{ma: cau})), *THIEU)) is dat


def test_muc_tieu_theo_gioi_chi_doc_o_phan_muc_tieu():
    """Hàng «Giới | Nam» dưới «5.2. Kết quả theo mục tiêu 1» từng làm B2.4 đạt, nên bộ viết bỏ câu của chính nó."""
    du_kien = "# 5. DỰ KIẾN KẾT QUẢ\n\n## 5.2. Kết quả theo mục tiêu 1\n\nTỷ lệ đạt đích được so sánh giữa nam và nữ.\n"
    assert _dem(_cham(_de_cuong(**{"B2.4": ""}) + "\n" + du_kien), *THIEU) == {"B2.4"}


def test_muc_co_dieu_kien_cua_de_cuong():
    qs = _cham(_de_cuong(thiet_ke="Nghiên cứu thuần tập.", loai="", **{"B1.7c": "", "B2.12": "", "B2.9 thai": ""}),
               "cohort")
    assert {"B1.7c", "B2.12"} <= _dem(qs, "khong_ap_dung") and _dem(qs, *THIEU) == set()
    mot = {"B2.9": "Chỉ tuyển phụ nữ vì bệnh chỉ gặp ở nữ."}
    assert _dem(_cham(_de_cuong(**mot)), *THIEU) == {"B1.4"}
    ten = _de_cuong(ten="HIỆU QUẢ CỦA TIN NHẮN Ở PHỤ NỮ TĂNG HUYẾT ÁP", **mot)
    assert _cham(ten)["B1.4"].thieu == ["tóm tắt nêu giới tính"], "tên và tóm tắt là hai chỗ riêng"
    bia = ten.replace("# TÓM TẮT", "Đối tượng: phụ nữ từ 40 tuổi.\n\n# TÓM TẮT", 1)
    assert _cham(bia)["B1.4"].thieu == ["tóm tắt nêu giới tính"], "lời ở trang bìa không thay cho tóm tắt"
    assert _dem(_cham(ten.replace("tin nhắn nhắc thuốc.", "tin nhắn ở phụ nữ.", 1)), *THIEU) == set()


@pytest.mark.parametrize("cau, mot_gioi", [
    ("Đối tượng là phụ nữ từ 50 tuổi.", True), ("Tiêu chuẩn chọn: nữ, từ 50 tuổi.", True),
    ("Không tuyển nam giới vì bệnh hiếm gặp ở nam.", True), ("Chỉ những người bệnh nam được mời tham gia.", True),
    ("Nghiên cứu chỉ tuyển phụ nữ sau mãn kinh.", True), ("Nghiên cứu tuyển cả nam và nữ.", False),
    ("Nghiên cứu chỉ gồm các bệnh viện phía Nam và tuyển cả hai giới.", False),                 # tên vùng
    ("Nghiên cứu tuyển cả nam và nữ, chỉ chọn người khám tại Bệnh viện Phụ nữ Trung ương.", False),
    ("Nghiên cứu trước chỉ tuyển nam giới.", False), ("Nghiên cứu không chỉ tuyển phụ nữ.", False),
    ("Tiêu chuẩn chọn:\n\n- Từ 50 tuổi\n- Giới tính: nữ\n- Đồng ý tham gia", True),
    ("Nghiên cứu tuyển cả nam và nữ; phần đo mật độ xương chỉ chọn phụ nữ sau mãn kinh.", False),
])
def test_doi_tuong_mot_gioi_doc_o_viec_tuyen_chon(cau, mot_gioi):
    assert ("B1.4" in _dem(_cham(_de_cuong(**{"B2.9": cau})), *THIEU)) is mot_gioi
    assert ("B1.4" in _dem(_cham(_bai(**{"B1.6 tuyển": cau}), che_do="ban_thao"), *THIEU)) is mot_gioi


#: câu có thật trong bài giả lập: thử nghiệm giả định của bài mô phỏng, và thử nghiệm của người khác
GIA_DINH = "Thử nghiệm đích giả định: người đủ tiêu chuẩn được phân bổ ngẫu nhiên vào hai chiến lược."
CUA_NGUOI_KHAC = "Lượt tìm tài liệu ghi nhận 5 thử nghiệm ngẫu nhiên có đối chứng."
THAI = "- Loại người đang mang thai."


@pytest.mark.parametrize("ma, bien_the, cau, loai, ap_dung", [
    ("rct", None, "Thiết kế hai nhóm song song.", "", {"B1.7c", "B2.12"}),              # mã thiết kế đủ để biết
    ("cohort", "quasi_experimental", "Thiết kế có nhóm chứng.", "", {"B1.7c", "B2.12"}),
    ("cohort", "single_arm", "Mọi người nhận cùng chương trình.", "", {"B1.7c", "B2.12"}),
    ("cohort", "target_trial_emulation", GIA_DINH, "", set()),
    ("cohort", "target_trial_emulation", GIA_DINH, THAI, {"B2.12"}),
    ("cohort", "pharmacoepi_rwd", CUA_NGUOI_KHAC, "", set()),
    ("cohort", None, "Nhóm can thiệp mạch vành và nhóm điều trị nội khoa.", "", set()),
    ("cross_sectional", None, CUA_NGUOI_KHAC, "", set()),
    ("cohort", "before_after", "Nghiên cứu can thiệp một nhóm, đo trước và sau.", "", {"B1.7c", "B2.12"}),
    ("cohort", "before_after", "Đánh giá quy định mới bằng hồ sơ có sẵn.", "", set()),  # biến thể chờ khai: đọc chữ
    ("cohort", "before_after", CUA_NGUOI_KHAC, "", set()),
    ("cohort", "before_after", CUA_NGUOI_KHAC, THAI, {"B2.12"}),
    ("chua_ro", None, "Nhánh can thiệp nhận tin nhắn.", "", {"B1.7c", "B2.12"}),        # mã lạ: đọc chữ
])
def test_muc_chi_danh_cho_thu_nghiem_theo_thiet_ke_da_khai(ma, bien_the, cau, loai, ap_dung):
    """CI 26/12/2026: bài thuần tập mô phỏng thử nghiệm đích bị đòi số người rút lui theo giới tính."""
    trong = {"thiet_ke": cau, "loai": loai, "B1.7c": ""}
    dc = _de_cuong(**trong, **{"B2.12": "", "B2.9 thai": ""})
    assert _dem(_cham(dc, ma, bien_the=bien_the), *THIEU) & {"B1.7c", "B2.12"} == ap_dung
    assert set(GTS.muc_con_thieu(dc, ma, bien_the)) & {"B1.7c", "B2.12"} == ap_dung, "bộ viết theo đúng bộ chấm"
    bai = _bai(**trong, **{"B1.6 thai": ""})
    for che_do in ("ban_thao", "giao_thuc"):
        kq = _cham(bai, ma, che_do, bien_the)
        assert ("B1.7c" in _dem(kq, "khong_ap_dung")) is ("B1.7c" not in ap_dung), che_do


# ═════════════════════════════════════ 4. Bài báo (K18) ═════════════════════════════════════
CAU_BT = {
    "B1.5": "Khác biệt giữa nam và nữ có thể tồn tại nhưng chưa rõ.",
    "B1.1": "Nghiên cứu xét giới tính theo nghĩa sinh học.",
    "B1.2": "Phân tích theo giới tính được định trước.",
    "B1.6": "Hiệu quả được ước lượng riêng cho nam và nữ.",
    "B1.6 tuyển": "Nghiên cứu tuyển cả nam và nữ.",
    "B1.6 thai": "Người mang thai không được tuyển vì đích huyết áp trong thai kỳ khác.",
    "B1.7a nam": "Ở nam, tỷ lệ đạt đích là 46,4% (95% CI 40,9–52,0%).",
    "B1.7a nữ": "Ở nữ, tỷ lệ đạt đích là 54,1% (95% CI 45,3–62,7%).",
    "B1.7b": "Tỷ số giữa nam và nữ là 0,94, p tương tác = 0,41.",
    "B1.7c": "Số người mất theo dõi: 3 người nam và 2 người nữ.",
    "B1.8a": "Kết quả cần được diễn giải thận trọng cho từng giới tính.",
}


def _bai(ten: str = "HIỆU QUẢ CỦA TIN NHẮN Ở NGƯỜI TĂNG HUYẾT ÁP", thiet_ke: str = "Thử nghiệm ngẫu nhiên hai nhóm.",
         **thay: str) -> str:
    c = {**CAU_BT, **thay}
    return "\n\n".join([
        f"# {ten}", "## TÓM TẮT", "Mục tiêu: đánh giá tin nhắn.", "## I. GIỚI THIỆU", "Bối cảnh.", c["B1.5"],
        "## II. PHƯƠNG PHÁP", thiet_ke, c["B1.1"], c["B1.6 tuyển"], c.get("loai", "- Loại người đang mang thai."),
        c["B1.6 thai"], c["B1.2"], c["B1.6"], "## III. KẾT QUẢ", c["B1.7c"], c["B1.7a nam"], c["B1.7a nữ"], c["B1.7b"],
        "## IV. BÀN LUẬN", c["B1.8a"]]) + "\n"


def test_bai_bao_mau_du_moi_muc_ap_dung():
    kq = _cham(_bai(), che_do="ban_thao")
    assert _dem(kq, *THIEU) == set() and _dem(kq, "khong_ap_dung") == {"B1.3", "B1.4", "B1.8b", "B1.8c"}
    assert not [ma for ma in kq if ma.startswith("B2.")]


@pytest.mark.parametrize("bo", sorted(CAU_BT))
def test_bo_tung_cau_bai_bao_thi_dung_muc_do_thieu(bo):
    assert _dem(_cham(_bai(**{bo: ""}), che_do="ban_thao"), *THIEU) == {bo.split()[0]}


@pytest.mark.parametrize("nam, nu, thieu", [
    ("Phân tích hiệu quả ở nam và ở nữ, n = 900.", "", ["nam", "nữ"]),                         # tên phân tích
    ("Tỷ lệ đạt đích ở nam được ước lượng trên 109 người, ở nữ trên 91 người.", "", ["nam", "nữ"]),
    ("Thời gian theo dõi ở nam là 3,5 năm, ở nữ là 3,4 năm.", "", ["nam", "nữ"]),              # không có thước đo
    ("Đích huyết áp dưới 140/90 mmHg ở nam và ở nữ.", "", ["nam", "nữ"]),
    ("Chênh lệch giữa nam và nữ là 1,2 (95% CI 0,9–1,5).", "", ["nam", "nữ"]),                 # số của chênh lệch
    ("Mẫu có 120 nam và 80 nữ.", "", ["nam", "nữ"]),                                           # cơ cấu mẫu
    ("Nam chiếm 60,0% và nữ chiếm 40,0% mẫu.", "", ["nam", "nữ"]),
    ("| Giới: nam, n (%) | 120 (60%) |", "| Giới: nữ, n (%) | 80 (40%) |", ["nam", "nữ"]),
    ("| Nam | 0,88 (0,71–1,08) |", "| Nữ | 0,67 (0,46–0,98) |", []),
    ("| Đặc điểm | n (%) |\n|---|---|\n| Nam | 60 (55,0%) |\n| Nữ | 49 (45,0%) |", "", ["nam", "nữ"]),
    ("Tỷ lệ là 46,4% (95% CI 40,9–52,0%) ở nam và 54,1% (95% CI 45,3–62,7%) ở nữ.", "", []),
    ("Tỷ lệ đạt đích là 12/40 ở nam.", "", ["nữ"]),
    ("Tỷ lệ ở nam và nữ lần lượt là 46,4% (95% CI 40,9–52,0%) và 54,1% (95% CI 45,3–62,7%).", "", []),
    ("Chênh lệch giữa nam và nữ lần lượt là 1,2 và 1,5 ở hai lần đo.", "", ["nam", "nữ"]),
    ("Tỷ lệ đạt đích là 12/40 ở nam; không có kết quả của phân nhóm nữ vì dưới 10 người.", "", []),
    ("Không có khác biệt về kết quả giữa nam và nữ.", "", ["nam", "nữ"]),
    ("Tuổi trung bình của nam là 60,2 ± 8,1, của nữ là 59,8 ± 8,4.", "", ["nam", "nữ"]),        # đặc điểm nền
    ("Tỷ lệ nữ ở nhóm can thiệp là 45,0%, ở nhóm chứng là 47,7%.", "", ["nam", "nữ"]),
    ("Tỷ lệ đạt đích: nam 46,4%; nữ 54,1%.", "", []),
    ("Tỷ lệ đạt đích của nam giới là 46,4%, của nữ giới là 54,1%.", "", []),
    ("Bệnh nhân nam đạt đích 46,4%, bệnh nhân nữ đạt đích 54,1%.", "", []),
    ("Trong 109 bệnh nhân nam có 51 người đạt đích (46,8%).", "", ["nữ"]),
    ("Có 51/109 nam (46,8%) và 59/109 nữ (54,1%) đạt đích.", "", []),
    ("Nữ giới đạt đích nhiều hơn nam giới (54,1% so với 46,4%; p = 0,21).", "", []),
    ("OR ở nam: 1,43; ở nữ: 2,13.", "", []),
    ("| Kết cục | Nam | Nữ |\n|---|---|---|\n| Đạt đích | 46,4% | 54,1% |", "", []),           # hai cột của bảng
])
def test_so_lieu_cua_tung_gioi_phai_dung_canh_gioi_do(nam, nu, thieu):
    kq = _cham(_bai(**{"B1.7a nam": nam, "B1.7a nữ": nu}), che_do="ban_thao")
    assert kq["B1.7a"].thieu == [f"số liệu kết quả của {g}" for g in thieu]


@pytest.mark.parametrize("ma, cau, dat", [
    ("B1.7b", "Tỷ số giữa nam và nữ được tính.", False),
    ("B1.7b", "Kế hoạch phân tích không định trước phép so sánh giữa nam và nữ.", True),
    ("B1.7b", "Không so sánh được ước lượng giữa nam và nữ.", True),
    ("B1.7c", "Số người mất theo dõi được ghi theo giới tính.", False),
    ("B1.5", "Bệnh gặp ở cả nam và nữ.", False),
    ("B1.8a", "Mẫu gồm cả nam và nữ.", False),
    ("B1.2", "Mô hình đa biến gồm các biến định trước: nhóm can thiệp, tuổi, giới.", False),
    ("B1.8a", "Sau khi hiệu chỉnh tuổi và giới, hiệu quả của tin nhắn vẫn có ý nghĩa thống kê.", False),
    ("B1.7b", "Hai nhóm không khác nhau về tuổi (p = 0,72) và giới tính (p = 0,68).", False),
    ("B1.1", "Giới tính (nam, nữ) được hiểu theo nghĩa sinh học.", True),
    ("B1.2", "Phân nhóm nam và nữ được nêu trong đề cương trước khi thu thập số liệu.", True),
    ("B1.2", "Phân tích phân nhóm theo giới đã được ấn định từ khi viết đề cương.", True),
    ("B1.2", "Phân tích theo giới là phân tích phụ, có kế hoạch từ trước.", True),
    ("B1.5", "Chúng tôi không kỳ vọng hiệu quả khác nhau giữa nam và nữ.", True),
    ("B1.5", "Chưa có nghiên cứu nào so sánh hiệu quả của tin nhắn giữa nam và nữ.", True),
    ("B1.7b", "Nữ đạt đích nhiều hơn nam (54,1% so với 46,4%; p = 0,21).", True),
    ("B1.7b", "Tỷ lệ đạt đích của hai giới tương đương (p = 0,41).", True),
    ("B1.7b", "Giới tính không làm thay đổi hiệu quả của can thiệp (p = 0,41).", True),
    ("B1.7c", "Có 3 nam và 2 nữ bỏ nghiên cứu.", True),
    ("B1.7c", "Năm người không tái khám (3 nam, 2 nữ).", True),
    ("B1.7c", "Mất liên lạc 5 người: 3 nam, 2 nữ.", True),
    ("B1.7c", "Số ca bỏ trị là 5, trong đó 3 nam và 2 nữ.", True),
    ("B1.8a", "Hiệu quả tương tự ở nam và nữ nên không cần thay đổi nội dung tin nhắn cho từng giới.", True),
    ("B1.8a", "Nữ đạt đích cao hơn nam có thể do nữ tuân thủ thuốc tốt hơn.", True),
])
def test_cau_bai_bao_gan_dung_hoac_du_y(ma, cau, dat):
    assert (ma not in _dem(_cham(_bai(**{ma: cau}), che_do="ban_thao"), *THIEU)) is dat


@pytest.mark.parametrize("chuong, cau, bat", [
    ("IV. BÀN LUẬN", "Nghiên cứu của Trần B phân tích theo giới tính và thấy khác biệt giữa nam và nữ [5].", False),
    ("I. GIỚI THIỆU", "Các nghiên cứu trước phân tích theo giới tính cho kết quả trái ngược [5].", False),
    ("III. KẾT QUẢ", "Không có khác biệt giữa hai nhóm về tuổi và giới tính (p > 0,05).", False),
    ("II. PHƯƠNG PHÁP", "Phân tích hồi quy đa biến hiệu chỉnh theo giới, tuổi.", False),
    ("II. PHƯƠNG PHÁP", "Mục tiêu phụ là so sánh nam với nữ về tỷ lệ kiểm soát.", True),
    # phân tích làm thêm chỉ lộ ra ở Kết quả vẫn phải báo cáo theo chuẩn
    ("III. KẾT QUẢ", "Tỷ lệ kiểm soát ở nam là 46,4%, ở nữ là 54,1% (p = 0,03).", True),
])
def test_bai_bao_bat_chuan_theo_chuong_noi_ve_chinh_no(chuong, cau, bat):
    chuong_cua = {"I. GIỚI THIỆU": "Bối cảnh.", "II. PHƯƠNG PHÁP": "Nghiên cứu thuần tập.",
                  "III. KẾT QUẢ": "Có 200 người.", "IV. BÀN LUẬN": "Kết quả phù hợp với y văn."}
    chuong_cua[chuong] += f"\n\n{cau}"
    md = "# TÊN BÀI\n\n" + "\n\n".join(f"## {ten}\n\n{van}" for ten, van in chuong_cua.items()) + "\n"
    assert bool(_cham(md, "cohort", "ban_thao")) is bat
    assert _cham(md, "sr_ma", "ban_thao") == {}, "tổng quan hệ thống không có người tham gia"


def test_muc_co_dieu_kien_cua_bai_bao():
    # không so sánh được ⇒ phải nêu lý do (B1.8b) và hệ quả (B1.8c)
    khong = {"B1.7b": "Không so sánh được ước lượng giữa nam và nữ."}
    kq = _cham(_bai(**khong), che_do="ban_thao")
    assert {"B1.8b", "B1.8c"} <= _dem(kq, *THIEU)
    du = GTS.cau_ap_dung({"cach": "khong_so", "ly_do": "nhóm nữ chỉ có 4 người"})
    assert not {"B1.8b", "B1.8c"} & _dem(_cham(_bai(**khong, **{"B1.8a": du}), che_do="ban_thao"), *THIEU)
    for cau, con in (("Không so sánh được ước lượng giữa nam và nữ nên cần thận trọng khi áp dụng.", {"B1.8b"}),
                     ("Không so sánh được ước lượng giữa nam và nữ vì nhóm nữ ít người; vẫn áp dụng cho nam và nữ.",
                      {"B1.8c"})):
        assert _dem(_cham(_bai(**khong, **{"B1.8a": cau}), che_do="ban_thao"), *THIEU) == con
    assert "B1.7c" in _dem(_cham(_bai(thiet_ke="Nghiên cứu thuần tập.", **{"B1.7c": ""}), "cohort", "ban_thao"),
                           "khong_ap_dung")
    assert "B1.3" in _dem(_cham(_bai(**{"B1.1": CAU_BT["B1.1"] + " Phiếu có câu hỏi về vai trò giới."}),
                                che_do="ban_thao"), *THIEU)
    for ten in ("HIỆU QUẢ CỦA TIN NHẮN Ở NGƯỜI TĂNG HUYẾT ÁP", "TIN NHẮN TẠI BỆNH VIỆN PHỤ NỮ TRUNG ƯƠNG"):
        mot = _cham(_bai(ten, **{"B1.6 tuyển": "Chỉ tuyển phụ nữ vì bệnh chỉ gặp ở nữ."}), che_do="ban_thao")
        assert mot["B1.4"].thieu == ["tên bài nêu giới tính", "tóm tắt nêu giới tính"], "tên bệnh viện không tính"


def test_yeu_to_co_noi_rieng_chi_tim_o_noi_do():
    """Tên bài và tóm tắt là hai yếu tố của cùng mục B1.4: bằng chứng ở tóm tắt không được ghi là của tên bài."""
    y = K._y("tên", "x", phan=("dau", "muc_tieu"))
    assert TB._thay_mau(y).phan == ("tieu_de", "gioi_thieu", "tom_tat"), "phần của đề cương đổi sang chương của bài"
    b14 = next(m for m in TB.danh_sach_muc_ban_thao(SG, "rct") if m.ma == "B1.4")
    bai = _bai(**{"B1.6 tuyển": "Chỉ tuyển phụ nữ vì bệnh chỉ gặp ở nữ."})
    tom_tat = bai.replace("đánh giá tin nhắn.", "đánh giá tin nhắn ở phụ nữ.", 1)
    assert TB.noi_bao_cao(TB.tach_ban_thao(tom_tat), b14) == "Tóm tắt"
    ca_hai = tom_tat.replace("Ở NGƯỜI TĂNG", "Ở PHỤ NỮ TĂNG", 1)
    assert TB.noi_bao_cao(TB.tach_ban_thao(ca_hai), b14) == "Tiêu đề; Tóm tắt"


# ═════════════════════════════════════ 5. Mức chặn theo đợt chuẩn ═════════════════════════════════════
def test_chi_dem_muc_cua_chuan_dang_theo_dot(tmp_path, monkeypatch):
    _so_dot(tmp_path, monkeypatch, "du_thao")
    kq = {"ket_qua": [K.KetQua(c, "5", "", "", "khuyen_nghi", "canh_bao") for c in ("STROBE 2007", SG)]}
    assert K.thieu_theo_dot(kq) == [f"{SG} 5"], "cảnh báo thường của chuẩn khác không phải mục của đợt"


def test_dot_du_thao_canh_bao_dot_hieu_luc_chan(tmp_path, monkeypatch):
    md = _de_cuong(**{"B2.2": ""})
    _so_dot(tmp_path, monkeypatch, "du_thao")
    kq = K.doi_chieu(md, "rct")
    assert K.thieu_theo_dot(kq) == [f"{SG} B2.2"] and not [d for d in K.loi_k17(md, "rct") if SG in d]
    assert [d for d in K.canh_bao_k17(md, "rct") if SG in d and DOT in d]
    _so_dot(tmp_path, monkeypatch, "hieu_luc")
    assert K.thieu_theo_dot(K.doi_chieu(md, "rct")) == [] and [d for d in K.loi_k17(md, "rct") if SG in d]


def test_cau_canh_bao_noi_dung_dong_quyet_trong_so(tmp_path, monkeypatch):
    """Bác sĩ 27/12/2026: «Giữ cảnh báo». Câu máy in phải theo dòng «duyet» của sổ, không mời bác sĩ duyệt lần nữa."""
    dot = DC.tim_dot(DC.doc_so(), DOT)
    assert dot["trang_thai"] == "du_thao" and dot["hieu_luc"] is None and "«Giữ cảnh báo»" in dot["duyet"]
    cau = K.cho_dot_chuan(SG)
    assert dot["duyet"] in cau and "chờ bác sĩ duyệt" not in cau and cau.endswith("không tính là đạt")
    so = json.loads(DC.TEP_SO.read_text(encoding="utf-8"))
    for d in so["dot"]:
        if d["ma"] == DOT:
            d["duyet"] = "chờ bác sĩ duyệt gói thử"
    (tmp_path / "so.json").write_text(json.dumps(so, ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(DC, "TEP_SO", tmp_path / "so.json")
    assert "chờ bác sĩ duyệt gói thử" in K.cho_dot_chuan(SG)


def test_phep_do_tac_dong_cua_dot(tmp_path):
    d = DC.tim_dot(DC.doc_so(), DOT)
    assert d["cong"] == ["G1", "G7"] and callable(DC._ham_do(d["phep_do"]))
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "rct"}}}), encoding="utf-8",
                                              newline="\n")
    tep = tmp_path / f"DE_CUONG_NOP_HOI_DONG_{MA}.md"
    ket = {}
    for ten, md in (("du", _de_cuong()), ("thieu", _de_cuong(**{"B2.2": ""})),
                    ("khong", "# ĐỀ CƯƠNG\n\n# 3. PHƯƠNG PHÁP\n\nBiến hiệu chỉnh: tuổi, giới.\n")):
        tep.write_text(md, encoding="utf-8", newline="\n")
        ket[ten] = K.do_tac_dong_sager(MA, "G1", tmp_path, "v1")
    assert [ket[t]["ket"] for t in ("du", "thieu", "khong")] == ["DAT", "CHUA_DO", "DAT"]
    assert any("B2.2" in x for x in ket["thieu"]["chi_tiet"]) and "không áp dụng" in ket["khong"]["chi_tiet"][0]


# ═════════════════════════════════════ 6. Bộ viết đề cương ═════════════════════════════════════
KHAI = {"khai_niem": "Đề tài xét giới tính theo nghĩa sinh học, không xét giới theo nghĩa vai trò xã hội",
        "cach_xac_dinh": "Giới tính được ghi theo giấy tờ tuỳ thân khi người bệnh đăng ký khám",
        "khac_biet_da_biet": "Tỷ lệ kiểm soát ở nữ cao hơn ở nam (PMID 34450083)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn trình bày riêng cho nam và nữ",
        "du_kien": "Đề tài dự kiến tỷ lệ kiểm soát có thể khác nhau giữa nam và nữ",
        "ly_do_loai_co_thai": "Người đang mang thai không được tuyển vì đích huyết áp trong thai kỳ khác",
        "dao_duc": "Tình trạng mang thai được hỏi riêng tư, chỉ để xét tiêu chuẩn loại trừ"}
CU_7 = "- **Nhóm nhỏ tiền định:** [CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]"
GIOI_7 = "- **Nhóm nhỏ tiền định:** Giới (nam/nữ) — ghi trước khi xem dữ liệu"


def _mau(tmp_path: Path, muc7: str = GIOI_7, khai: dict | None = None) -> SDC.Nguon:
    """Đề tài mẫu cắt ngang, đặt lại dòng phân nhóm của SAP §7 và lời khai về giới tính."""
    out = DTM.chep_mau(tmp_path / "exports")
    p = out / f"G4_A5_SAP_FINAL_{DTM.MAU}.md"
    s = p.read_text(encoding="utf-8")
    assert s.count(CU_7) == 1
    p.write_text(s.replace(CU_7, muc7), encoding="utf-8", newline="\n")
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    if khai is not None:
        m["gate_params"]["G1"]["gioi_tinh"] = khai
    (out / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    n = SDC.Nguon(out, DTM.MAU)
    n.ve_anh = False
    n.td.md.setdefault("34450083", {"title": "Worldwide trends in hypertension", "year": "2021"})
    n.td.cho_phep.add("34450083")
    n.ung_vien = list(dict.fromkeys([*n.ung_vien, "34450083"]))
    return n


def _thieu_dc(md: str) -> dict:
    return GTS.muc_con_thieu(md, "cross_sectional") or {}


def test_de_cuong_co_phan_nhom_va_loi_khai_thi_du_muc(tmp_path):
    n = _mau(tmp_path, khai=KHAI)
    md = SDC.dung_de_cuong(n)
    assert SG in dict(K.chuan_ap_dung("cross_sectional", md)) and _thieu_dc(md) == {}
    for cau in ("Nghiên cứu tuyển cả nam và nữ.", "Đây không phải mục tiêu chính của nghiên cứu.",
                "Đề tài xét giới tính theo nghĩa sinh học", "vì đích huyết áp trong thai kỳ khác"):
        assert md.count(cau) == 1, cau
    so = re.search(r"ở nữ cao hơn ở nam (\[\d+\])", md)
    assert so and "PMID 34450083" not in md, "trích dẫn phải thành số thứ tự"
    assert md.split("# TÀI LIỆU THAM KHẢO")[0].count(so[1]) == 1, "nguồn đã dẫn trong văn không bị dẫn lại ở câu gom"


def test_loi_khai_van_duoc_in_khi_muc_da_dat_nho_cau_khac(tmp_path):
    """Tiêu chuẩn loại trừ «phụ nữ có thai» đủ làm mục đạo đức đạt, nên lời khai về riêng tư từng bị bỏ im."""
    n = _mau(tmp_path, khai=KHAI)
    dao_duc = "# 6. ĐẠO ĐỨC NGHIÊN CỨU\n\n- Phụ nữ có thai bị loại vì nguy cơ của thuốc.\n"
    van = SDC.dung_de_cuong(n) + "\n" + dao_duc
    van = van.replace(KHAI["dao_duc"], "").replace(KHAI["khai_niem"], "")
    cau = GTS.cau_de_cuong(n, van)
    assert "B2.12" not in _thieu_dc(van) and [c for _nh, c in cau["dao_duc"]] == [KHAI["dao_duc"]]
    assert ("Giới tính", KHAI["khai_niem"]) in cau["bien_so"]
    assert KHAI["cach_xac_dinh"] not in [c for _nh, c in cau["bien_so"]], "câu đã có trong đề cương thì không in lại"


def test_khong_dinh_truoc_phan_nhom_thi_khong_them_cau_nao(tmp_path):
    n = _mau(tmp_path, "- **Nhóm nhỏ tiền định:** Tuổi (dưới 60, từ 60)", khai=KHAI)
    md = SDC.dung_de_cuong(n)
    assert n.gioi == {} and "nam và nữ" not in md and SG not in dict(K.chuan_ap_dung("cross_sectional", md))


def test_thieu_loi_khai_dot_du_thao_khong_in_o_dot_hieu_luc_in_o(tmp_path, monkeypatch):
    _so_dot(tmp_path, monkeypatch, "du_thao")
    n = _mau(tmp_path / "a")
    SDC.dung_de_cuong(n)
    assert "bien_so" not in n.gioi and "tong_quan" not in n.gioi and "co_mau" in n.gioi
    _so_dot(tmp_path, monkeypatch, "hieu_luc")
    n = _mau(tmp_path / "b")
    md = SDC.dung_de_cuong(n)
    assert f"- Cách xác định giới tính: {SDC.CHAM}" in md
    assert {"B2.2", "B2.5", "B2.10"} <= set(_thieu_dc(md)), "ô trống không phải là câu trả lời"


def _n(meta: dict | None = None, g3: dict | None = None, tk: str = "cohort", **g1) -> SimpleNamespace:
    m = meta or {}
    return SimpleNamespace(meta=m, g1=g1, g3=g3 or {}, thiet_ke=tk, sap_text="")


def test_cau_suy_ra_chi_noi_dieu_da_chot():
    chot = {"loai": "tham_do", "cach": "so_sanh"}
    assert GTS._suy_ra(_n(), "B2.9", None) == [], "kế hoạch không định trước phân nhóm ⇒ không suy câu nào"
    cau = GTS._suy_ra(_n(), "B2.4", chot)
    assert cau[0].startswith("Kế hoạch phân tích thống kê định trước một phân tích thăm dò") and len(cau) == 2
    assert "một phân tích phụ: hiệu quả của can thiệp" in GTS._suy_ra(_n(tk="rct"), "B2.4", {**chot, "loai": ""})[0]
    hoi_cuu = {"gate_params": {"G2": {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}}}
    assert GTS._suy_ra(_n(hoi_cuu), "B2.9", chot) == ["Nghiên cứu chọn hồ sơ của cả nam và nữ"]
    assert GTS._suy_ra(_n(population="Nam giới từ 50 tuổi"), "B2.9", chot) == [], "đã nói về nam ⇒ chủ nhiệm tự viết"
    assert GTS._suy_ra(_n(exclusion_criteria=["Phụ nữ có thai"]), "B2.9", chot) != []
    assert GTS._suy_ra(_n(population="Người bệnh khám ở Quảng Nam"), "B2.9", chot) != [], "tên tỉnh"
    assert GTS._suy_ra(_n(), "B2.7", chot)[0].endswith("nên so sánh này mang tính thăm dò")
    assert GTS._suy_ra(_n(), "B2.7", {**chot, "loai": ""})[0].endswith("so sánh giữa nam và nữ")
    mo_ta = GTS._suy_ra(_n(), "B2.7", {**chot, "cach": "khong"})[0]
    assert "so sánh" not in mo_ta and mo_ta.endswith("ở nam và ở nữ chỉ để mô tả"), "không hứa phép so mà SAP không có"
    xac_nhan = {**chot, "loai": "xac_nhan"}
    assert GTS._suy_ra(_n(), "B2.7", xac_nhan) == [], "phân tích xác nhận: chủ nhiệm khai cỡ mẫu"
    cau = GTS._suy_ra(_n(), "B2.4", xac_nhan)
    assert len(cau) == 1 and "một phân tích xác nhận" in cau[0], "không gọi là «không phải mục tiêu chính»"
    da_noi = {"note": "Cỡ mẫu tính riêng cho từng giới: 200 nam, 200 nữ"}
    assert GTS._suy_ra(_n(g3=da_noi), "B2.7", chot) == [], "G3 đã nói cỡ mẫu theo giới tính"
    assert GTS._suy_ra(_n(tk="sr_ma"), "B1.7a", chot) == []


def test_cau_muc_tieu_theo_gioi_khong_doi_loai_muc_tieu_cua_de_tai():
    """Chuỗi ca tự đối chứng ước lượng tỷ số tỷ suất, không có ước lượng thô và hiệu chỉnh: câu về giới tính ở phần Mục
    tiêu không được làm mục 16a của STROBE bật lên."""
    bt = {"gate_params": {"G1": {"design": "cohort",
                                 "bien_the_thiet_ke": {"ma": "self_controlled_case_series"}}}}
    chot = {"loai": "tham_do", "cach": "so_sanh"}
    pls = {"gate_params": {"G1": {"design": "cross_sectional", "pls_sem": {"cau_truc": ["A"]}}}}
    cau = {ma: GTS._suy_ra(_n(m), "B2.4", chot)[0] for ma, m in (("sccs", bt), ("thuan_tap", {}), ("pls", pls))}
    bat = {ma: K.dieu_kien(K.MUC_TIEU_PHAN_TICH, f"# MỤC TIÊU NGHIÊN CỨU\n\n{c}.\n") for ma, c in cau.items()}
    assert "tỷ số tỷ suất của cửa sổ nguy cơ" in cau["sccs"] and not bat["sccs"] and bat["thuan_tap"]
    assert "hệ số đường dẫn của mô hình cấu trúc được ước lượng riêng" in cau["pls"]


NHOM_GIOI = "- **Nhóm nhỏ tiền định:** Giới (nam/nữ)"
THAM_DO = "- **Cảnh báo:** các phân tích này chỉ diễn giải thăm dò"
SO_UOC_LUONG = f"- **Kiểm định tương tác:** {SPN.CAU_SO_SANH}"


@pytest.mark.parametrize("dong, ra", [
    ([NHOM_GIOI], ("", "khong")),
    ([NHOM_GIOI, SO_UOC_LUONG, THAM_DO], ("tham_do", "so_sanh")),
    ([NHOM_GIOI, "- **Kiểm định tương tác:** số hạng tương tác nhóm × giới trong mô hình"], ("", "so_hang")),
    ([NHOM_GIOI, "- **Phép so sánh:** hiệu của hai log RR, phép kiểm Wald"], ("", "la")),
    ([NHOM_GIOI, f"- **Kiểm định tương tác:** {SPN.CAU_KHONG_AP_DUNG}"], ("", "khong")),
    # tương tác của thứ khác không phải phép so nam với nữ
    ([NHOM_GIOI, "- **Kiểm định tương tác:** số hạng tương tác A × B của hai can thiệp"], ("", "khong")),
    ([NHOM_GIOI, "- **Kiểm định tương tác:** số hạng tương tác nhóm × thời gian"], ("", "khong")),
    # loại phân tích đọc ở vế nói về giới tính trước, rồi mới tới lời chung
    (["- **Nhóm nhỏ tiền định:** Giới — phân tích xác nhận, đã tính lực mẫu; tuổi — thăm dò"], ("xac_nhan", "khong")),
    (["- **Nhóm nhỏ tiền định:** Giới (nam/nữ); tuổi — thăm dò"], ("", "khong")),
    (["- **Nhóm nhỏ tiền định:** Giới — phân tích xác nhận; mọi phân nhóm khác là thăm dò"], ("xac_nhan", "khong")),
    ([NHOM_GIOI + ". Mọi phân tích phân nhóm là thăm dò"], ("tham_do", "khong")),
    ([NHOM_GIOI, "- **Cảnh báo:** không phải thăm dò"], ("", "khong")),
    # không định trước, từ chối, còn chờ chốt
    (["- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60); không phân nhóm theo giới tính vì chỉ có khoảng 30 nữ"], None),
    (["- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60); giới tính chỉ dùng để hiệu chỉnh"], None),
    (["- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60)", "- **Phân nhóm không làm:** giới, vì số nữ quá ít"], None),
    (["- **Nhóm nhỏ tiền định:** Giới tính của bác sĩ điều trị (nam/nữ)"], None),
    (["- **Nhóm nhỏ tiền định:** Giới: [CẦN BÁC SĨ chốt]"], None),
    (["- **Nhóm nhỏ tiền định:** Không có", "- **Kiểm định tương tác:** giữa nam và nữ"], None),
    (["- **Nhóm nhỏ tiền định:** Không có; nam và nữ chỉ được mô tả ở Bảng 1"], None),
    (["- **Nhóm nhỏ tiền định:** Tuổi (dưới 60, từ 60)"], None),
    (["- **Kiểm định tương tác:** giữa nam và nữ"], None),
    ([], None),
])
def test_phan_nhom_da_dinh_truoc(dong, ra):
    assert GTS.phan_nhom_trong(dong) == (ra and dict(zip(("loai", "cach"), ra)))


def test_loi_khai_bo_o_rong_o_cho_va_khoa_la():
    meta = {"gate_params": {"G1": {"gioi_tinh": {"khai_niem": " Giới tính\nsinh học ", "du_kien": "[CẦN khai]",
                                                 "co_mau": "", "khoa_la": "x"}}}}
    assert GTS.loi_khai(meta) == {"khai_niem": "Giới tính sinh học"}
    assert GTS.loi_khai({}) == GTS.loi_khai(None) == {} and GTS.dong_g1({}) == ""
    assert GTS.dong_g1(meta).startswith("\n- Giới tính trong nghiên cứu:\n  - Khái niệm đang dùng")


def test_de_cuong_loi_g1_in_loi_khai_va_nhan_de_xuat():
    """Trích dẫn trong lời khai chỉ được kiểm rút bài khi lời khai nằm trong đề cương lõi G1."""
    def loi(khai):
        return G1Q.build_protocol_core(study="S", topic="x", design={}, meta=_meta(khai), generated_at="2026-12-26")
    assert "PMID 34450083" in loi(KHAI) and "Giới tính trong nghiên cứu" not in loi({})
    assert GTS.KHOA in DX.KHOA_THEM["G1"] and GTS.KHOA in DX.NHAN


# ═════════════════════════════════════ 7. Bộ viết bản thảo ═════════════════════════════════════
def _o(s: str) -> str:
    return f"[CẦN: {s}]"


def _meta(khai: dict | None = None, **g1) -> dict:
    return {"gate_params": {"G1": {**g1, **({"gioi_tinh": khai} if khai is not None else {})}}}


def test_doan_van_gioi_thieu_va_doi_tuong(tmp_path, monkeypatch):
    dong = ["Nhóm nhỏ tiền định: Giới (nam/nữ)"]
    loai = {"exclusion_criteria": ["Đang mang thai"]}
    ra = GTS.dong_ban_thao(_meta(KHAI, **loai), dong, _o)
    assert ra["gioi_thieu"].endswith("Nghiên cứu này dự kiến tỷ lệ kiểm soát có thể khác nhau giữa nam và nữ.")
    assert ra["doi_tuong"].count("Nghiên cứu tuyển cả nam và nữ.") == 1 and "Đề tài" not in "".join(ra.values())
    assert GTS.dong_ban_thao(_meta(**loai), ["Nhóm nhỏ tiền định: Không có"], _o) == {}
    khong_nhom = GTS.dong_ban_thao(_meta({"khai_niem": "Xét giới tính sinh học"}), [], _o)
    assert khong_nhom == {"doi_tuong": "Xét giới tính sinh học."}, "không suy «tuyển cả nam và nữ» khi không phân nhóm"
    _so_dot(tmp_path, monkeypatch, "du_thao")
    assert GTS.dong_ban_thao(_meta(**loai), dong, _o) == {"doi_tuong": "Nghiên cứu tuyển cả nam và nữ."}
    _so_dot(tmp_path, monkeypatch, "hieu_luc")
    ra = GTS.dong_ban_thao(_meta(**loai), dong, _o)
    assert "[CẦN: " in ra["gioi_thieu"] and ra["doi_tuong"].count("[CẦN: ") == 2


@pytest.mark.parametrize("ten, gioi", [("nam", "nam"), ("Nữ", "nữ"), ("Phụ nữ", "nữ"), ("nam giới", "nam"),
                                       ("nam và nữ", ""), ("người Việt Nam", ""), ("dưới 60 tuổi", ""), (None, "")])
def test_ten_phan_nhom_thuoc_gioi_nao(ten, gioi):
    assert GTS.gioi_cua(ten) == gioi


GIOI = (("NC_nam", "gioi == 1", "nam"), ("NC_nu", "gioi == 2", "nữ"))


def _dac_ta(**them) -> list:
    ts = {"outcome": "y", "group": "nhom", **them}
    return [{"id": "CHINH", "vai": "chinh", "mo_ta": "Chính", "tham_so": ts},
            *({"id": i, "vai": "nhom_con", "mo_ta": f"Nhóm nhỏ tiền định: {t}", "tham_so": {**ts, "loc": loc}}
              for i, loc, t in GIOI)]


def _pr(ma: str, pr: float, lo: float, hi: float, n: int = 100, vai: str = "nhom_con") -> dict:
    ten = {i: t for i, _l, t in GIOI}.get(ma, "")
    return {"id": ma, "vai": vai, "trang_thai": "DA_CHAY", "mo_ta": f"Nhóm nhỏ tiền định: {ten}",
            "uoc_luong": {"n_total": n, "poisson_pr": {"PR_adj": pr, "CI_95": [lo, hi], "p": 0.04}}}


def _ty_le(ma: str, p: float, lo: float, hi: float, tt: str = "DA_CHAY") -> dict:
    ten = {i: t for i, _l, t in GIOI}[ma]
    return {"id": ma, "vai": "nhom_con", "trang_thai": tt, "mo_ta": f"Nhóm nhỏ tiền định: {ten}",
            "uoc_luong": {"ty_le": [{"cot": "dat", "ty_le": p, "ci_95": [lo, hi]}]}}


MO_TA = [_ty_le("NC_nam", 46.4, 40.9, 52.0), _ty_le("NC_nu", 54.1, 45.3, 62.7)]


def _ket(nu: tuple) -> dict:
    ket = [_pr("CHINH", 0.8, 0.6, 1.0, 200, "chinh"), _pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", *nu)]
    return {"phan_tich": ket, "phan_nhom": SPN.khoi(SPN.CACH_SO_SANH, _dac_ta(), ket)}


def _du_bao(lo: float, hi: float) -> dict:
    return {"phan_tich": [{"id": "HN", "vai": "nhom_con", "trang_thai": "DA_CHAY", "uoc_luong": {"du_bao": {
        "hieu_nang_theo_nhom": [{"bien": "gioi", "nhom": [{"muc": "1"}, {"muc": "2"}],
                                 "hieu_c": {"ci_95": [lo, hi]}}]}}}]}


def _nhan(_bien: str, muc: str) -> str:
    return {"1": "Nam", "2": "Nữ"}.get(muc, muc)


def test_g6_da_lam_gi_voi_nam_va_nu():
    assert GTS.theo_gioi(_ket((0.67, 0.46, 0.98)), _nhan) == {"cach": "so_sanh", "khac": False}
    assert GTS.theo_gioi(_ket((0.30, 0.25, 0.36)), _nhan) == {"cach": "so_sanh", "khac": True}
    assert GTS.theo_gioi(_du_bao(-0.1, 0.1), _nhan) == {"cach": "hieu_nang", "khac": False}
    assert GTS.theo_gioi(_du_bao(0.02, 0.1), _nhan) == {"cach": "hieu_nang", "khac": True}
    mt = GTS.theo_gioi({"phan_tich": MO_TA}, _nhan)
    assert mt["cach"] == "mo_ta" and mt["uoc_luong"] == {"tỷ lệ `dat`": ((46.4, [40.9, 52.0]), (54.1, [45.3, 62.7]))}
    for cm in ({}, None, {"phan_tich": [_pr("CHINH", 0.8, 0.6, 1.0, 200, "chinh")]}):
        assert GTS.theo_gioi(cm, _nhan) == {}


def test_khong_so_duoc_thi_neu_dung_ly_do():
    loi = [MO_TA[0], {**_ty_le("NC_nu", 0, 0, 0, "KHONG_CHAY_THEO_SAP"), "ly_do": "chỉ có 4 người"}]
    assert GTS.theo_gioi({"phan_tich": loi}, _nhan) == {"cach": "khong_so", "ly_do": "chỉ có 4 người", "uoc_luong": {}}
    assert GTS.theo_gioi({"phan_tich": MO_TA[:1]}, _nhan)["ly_do"] == "chỉ có số liệu của một giới tính"
    kh = {"khong_so": [{"id": ["NC_nam", "NC_nu"], "ly_do": "khoảng tin cậy không dùng được"}]}
    assert GTS.theo_gioi({"phan_tich": MO_TA, "phan_nhom": kh}, _nhan)["ly_do"] == "khoảng tin cậy không dùng được"
    khac = {"khong_so": [{"id": ["TUOI"], "ly_do": "của phân nhóm khác"}]}
    assert GTS.theo_gioi({"phan_tich": MO_TA, "phan_nhom": khac}, _nhan)["cach"] == "mo_ta"


def _tuong_tac(p: object) -> dict:
    return {"id": "TT", "vai": "phu", "trang_thai": "DA_CHAY", "mo_ta": "Tương tác nhóm × giới tính",
            "uoc_luong": {"bo_sung": {"dong": [{"nhan": "số hạng tương tác nhóm × giới", "p": p}]}}}


def test_sap_dinh_truoc_so_hang_tuong_tac_thi_theo_so_hang_do():
    """Kế hoạch nói kiểm định bằng số hạng tương tác, bài từng viết «không định trước phép so sánh»."""
    cm = {"phan_tich": [_pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", 0.67, 0.46, 0.98)]}
    tg = GTS.theo_gioi(cm, _nhan, "so_hang")
    assert tg["cach"] == "so_hang" and "khac" not in tg and "PR hiệu chỉnh" in tg["uoc_luong"]
    assert GTS.theo_gioi({**cm, "phan_nhom": {"cach_sap": "so_hang"}}, _nhan) == tg, "không đưa cách thì theo chỉ mục"
    assert "đã định trước; hai ước lượng đặt cạnh nhau không thay" in GTS.cau_mo_ta_rieng([("PR", "1", "2")], "so_hang")
    assert GTS.cau_ap_dung(tg).startswith("[CẦN THỐNG KÊ VIÊN"), "chưa có p của số hạng thì chưa kết luận"
    for p, khac in ((0.003, True), (0.4, False)):
        tg = GTS.theo_gioi({"phan_tich": [*cm["phan_tich"], _tuong_tac(p)]}, _nhan, "so_hang")
        assert tg["khac"] is khac and "[CẦN" not in GTS.cau_ap_dung(tg), p
    assert "phép kiểm định tương tác chưa cho thấy" in GTS.cau_ap_dung(tg)


def test_sap_co_phep_so_ma_may_khong_doc_duoc_thi_nho_thong_ke_vien():
    cm = {"phan_tich": [_pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", 0.67, 0.46, 0.98)]}
    tg = GTS.theo_gioi(cm, _nhan, "la")
    assert tg["cach"] == "la" and "PR hiệu chỉnh" in tg["uoc_luong"]
    assert "máy không đọc được" in GTS.cau_mo_ta_rieng([("PR", "1", "2")], "la")
    assert GTS.cau_ap_dung(tg).startswith("[CẦN THỐNG KÊ VIÊN")


@pytest.mark.parametrize("hong", [
    {"trang_thai": "LOI", "ly_do": "✗ DỪNG: SAP (G4) chưa khoá — không chạy phân tích chính"},
    {"trang_thai": "CHUA_TU_DONG", "ly_do": "hệ chưa có công cụ"}])
def test_loi_cua_may_khong_thanh_ly_do_khoa_hoc_trong_bai(hong):
    """Bài liên quan di truyền từng in «không so sánh được … vì ✗ dừng: SAP (G4) chưa khoá»."""
    tg = GTS.theo_gioi({"phan_tich": [MO_TA[0], {**MO_TA[1], **hong}]}, _nhan)
    assert tg == {"cach": "chua_xong", "uoc_luong": {}} and GTS.cau_mo_ta_rieng([("a", "1", "2")], "chua_xong") == ""
    cau = GTS.cau_ap_dung(tg)
    assert cau.startswith("[CẦN THỐNG KÊ VIÊN") and "chưa chạy xong" in cau and hong["ly_do"] not in cau
    kh = {"khong_so": [{"id": ["NC_nam", "NC_nu"], "do": "he", "ly_do": "không có kết quả của phân nhóm nữ"}]}
    assert GTS.theo_gioi({"phan_tich": MO_TA, "phan_nhom": kh}, _nhan)["cach"] == "chua_xong", "«he»: thiếu sót của hệ"


def test_so_duoc_ket_cuc_nay_khong_so_duoc_ket_cuc_kia():
    cm = _ket((0.67, 0.46, 0.98))
    cm["phan_nhom"]["khong_so"] = [{"id": ["NC_nam"], "do": "du_lieu", "ly_do": "không có ước lượng ở phân nhóm nữ"}]
    tg = GTS.theo_gioi(cm, _nhan)
    assert tg == {"cach": "so_sanh", "khac": False, "ly_do": "không có ước lượng ở phân nhóm nữ"}
    cau = GTS.cau_ap_dung(tg)
    assert "chưa cho thấy ước lượng khác nhau" in cau and "không làm được vì không có ước lượng ở phân nhóm nữ" in cau


def test_hieu_chuan_lech_o_mot_gioi_phai_noi():
    """C-statistic của nam và nữ gần nhau, nhưng mô hình dự báo thấp ở nam và cao ở nữ."""
    def cm(nam: tuple, nu: tuple) -> dict:
        ra = _du_bao(-0.1, 0.1)
        nhom = ra["phan_tich"][0]["uoc_luong"]["du_bao"]["hieu_nang_theo_nhom"][0]["nhom"]
        for g, (oe, *ci) in zip(nhom, (nam, nu)):
            g.update(ty_so_o_e=oe, ci_95_o_e=ci)
        return ra
    tg = GTS.theo_gioi(cm((1.62, 1.30, 2.02), (0.78, 0.66, 0.92)), _nhan)
    assert tg["lech"] == {"nam": "thấp hơn", "nữ": "cao hơn"} and tg["khac"] is False
    cau = GTS.cau_ap_dung(tg)
    assert "dự báo thấp hơn thực tế ở nam và cao hơn thực tế ở nữ, nên cần hiệu chuẩn lại" in cau
    assert "lech" not in GTS.theo_gioi(cm((1.05, 0.9, 1.2), (0.95, 0.8, 1.1)), _nhan)


def test_cau_ban_luan_khong_noi_qua_dieu_g6_da_lam():
    assert GTS.cau_ap_dung({}) == ""
    khac = GTS.cau_ap_dung({"cach": "so_sanh", "khac": True})
    khong = GTS.cau_ap_dung({"cach": "so_sanh", "khac": False})
    assert "ước lượng có thể khác nhau giữa nam và nữ" in khac and "không chứng minh hai nhóm như nhau" in khong
    assert "khả năng phân biệt của mô hình" in GTS.cau_ap_dung({"cach": "hieu_nang", "khac": True})
    mo_ta = GTS.cau_ap_dung({"cach": "mo_ta"})
    assert "không định trước phép so sánh" in mo_ta and "chưa kết luận được" in mo_ta
    for cau in (khac, khong, mo_ta):  # câu nào cũng qua đúng tiêu chí K18 của mục B1.8a
        assert "B1.8a" not in _dem(_cham(_bai(**{"B1.8a": cau}), che_do="ban_thao"), *THIEU)


# ───────────────────── số người rút lui theo giới tính ─────────────────────
def _nhanh(ct: int, ch: int, buoc: str = "Mất theo dõi / ngừng can thiệp") -> dict:
    return {"": [{"buoc": "Rút đồng ý trước phân bổ", "n": 9, "loai": "loai"}],
            "Can thiệp": [{"buoc": "Phân bổ", "n": 100, "loai": "chinh"}, {"buoc": buoc, "n": ct, "loai": "loai"}],
            "Chứng": [{"buoc": buoc, "n": ch, "loai": "loai"}]}


def test_rut_lui_phai_cong_khop_voi_so():
    khai = {"Can thiệp": {"nam": 4, "nu": 5}, "Chứng": {"nam": 6, "nu": 6}}
    assert GTS.rut_lui(_nhanh(9, 12), khai) == {"so": {"Can thiệp": (4, 5), "Chứng": (6, 6)}}, "bỏ hộp trước phân bổ"
    assert GTS.rut_lui(_nhanh(0, 0), None) == {"so": {"Can thiệp": (0, 0), "Chứng": (0, 0)}}
    assert GTS.rut_lui(_nhanh(9, 12), None) == {"thieu": True}
    for sai in ({**khai, "Chứng": {"nam": 6, "nu": 5}}, {"Can thiệp": khai["Can thiệp"]},
                {**khai, "Chứng": {"nam": "6", "nu": 6}}, {**khai, "Chứng": {"nam": 13, "nu": -1}}):
        assert "nhóm «Chứng»" in GTS.rut_lui(_nhanh(9, 12), sai)["lech"], sai
    mot = {"": [{"buoc": "Không có số liệu", "n": 3, "loai": "loai", "ly_do": [{"ly_do": "bỏ cuộc", "n": 3}]}]}
    assert GTS.rut_lui(mot, {"": {"nam": 1, "nu": 2}}) == {"so": {"": (1, 2)}}, "sổ không chia nhóm"
    assert "sổ dòng người có 3" in GTS.rut_lui(mot, {"": {"nam": 1, "nu": 1}})["lech"], "nhận ra hộp qua cả lý do"


def _hop(buoc: str, n: int, *ly_do: tuple) -> dict:
    return {"buoc": buoc, "n": n, "loai": "loai", "ly_do": [{"ly_do": a, "n": b} for a, b in ly_do]}


@pytest.mark.parametrize("hop, tong", [
    # 5 trong 9 người mất theo dõi bị loại khỏi phân tích: vẫn là 9 người, không phải 14
    ([_hop("Mất theo dõi / ngừng can thiệp", 9), _hop("Loại khỏi phân tích", 5, ("Mất theo dõi", 5))], 9),
    ([_hop("Mất theo dõi", 0), _hop("Loại khỏi phân tích", 8, ("Mất theo dõi: thiếu kết cục", 8))], 8),
    # hộp tên khác: chỉ đếm người có lý do rút lui
    ([_hop("Mất theo dõi", 9), _hop("Không nhận can thiệp theo phân bổ", 7, ("Rút đồng ý", 1), ("Khác", 6))], 10),
    ([_hop("Không nhận can thiệp theo phân bổ", 3, ("Rút đồng ý", None))], 3),
    ([_hop("Mất liên lạc", 4), _hop("Không nhận can thiệp theo phân bổ", 6, ("Chống chỉ định", 6))], 4),
    # thiết kế đo lặp: không có lần đo nào sau phân bổ là đã thôi tham gia, dù lý do ghi là lý do khác
    ([_hop("Bỏ cuộc trước lần đo cuối", 30),
      _hop("Không có lần đo kết cục nào", 4, ("Mất liên lạc", 3), ("Khác", 1))], 34),
    ([_hop("Không có lần đo kết cục nào", 2, ("Lý do khác", 2))], 2),
])
def test_moi_nguoi_rut_lui_chi_dem_mot_lan(hop, tong):
    so = {"Can thiệp": [{"buoc": "Phân bổ", "n": 100, "loai": "chinh"}, *hop]}
    assert GTS.tong_rut_lui(so) == {"Can thiệp": tong}


def test_so_khong_co_hop_mat_theo_doi_thi_theo_loi_khai():
    so = _nhanh(9, 12, "Loại khỏi phân tích")
    khai = {"Chương trình": {"nam": 20, "nu": 9}, "Thường quy": {"nam": 0, "nu": 0}}
    assert GTS.rut_lui(so, None) == {"thieu": True}, "không nói gì là bỏ sót im lặng"
    assert GTS.rut_lui(so, khai) == {"so": {"Chương trình": (20, 9), "Thường quy": (0, 0)}}
    for sai in ({"nam": 20}, {"nam": 20, "nu": -1}, {"nam": True, "nu": 9}, 29):
        lech = GTS.rut_lui(so, {**khai, "Chương trình": sai})["lech"]
        assert "nhóm «Chương trình»" in lech and "số nguyên không âm" in lech and "sổ dòng người" not in lech, sai


def test_cau_rut_lui_khong_lo_o_it_nguoi():
    so = {"nhóm can thiệp": (4, 5), "nhóm chứng": (6, 6)}
    assert "nhóm can thiệp có 4 người nam và 5 người nữ, nhóm chứng có 6 người nam" in GTS.cau_rut_lui(so)
    che = GTS.cau_rut_lui(so, 5)
    assert "có ô dưới 5 người" in che and "4 người" not in che and "nhóm chứng" not in che
    assert GTS.cau_rut_lui({"a": (0, 0)}, 5).endswith("0 người nam và 0 người nữ.")
    assert GTS.cau_rut_lui({"a": (0, 7)}, 5).endswith("0 người nam và 7 người nữ."), "0 không phải ô ít người"


# ═════════════════════════════════════ 8. Nối vào khâu G7 ═════════════════════════════════════
def _ghi(p: Path, x) -> None:
    p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8", newline="\n")


def _g7(tmp_path: Path, monkeypatch, cm: dict, *, sha: str = SHA, khai: dict | None = None, g7: dict | None = None,
        g1: dict | None = None, muc7: str = "- **Nhóm nhỏ tiền định:** Giới (nam/nữ)") -> Path:
    d = tmp_path / MA
    d.mkdir(exist_ok=True)
    _ghi(d / "G6_SAP_ket_qua.json", {"du_lieu_khoa": {"sha256": SHA}, **cm})
    _ghi(d / "G6_DAC_TA_SAP.json", {"phan_tich": _dac_ta()})
    _ghi(d / "DATA_LOCK_manifest.json", {"status": "LOCKED_FOR_ANALYSIS", "sha256": sha})
    meta = _meta(khai, **(g1 or {"design": "rct"}))
    meta["gate_params"]["G7"] = g7 or {}
    _ghi(d / "study_meta.json", meta)
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_a: {"noi_dung": {"muc": {"7": {"dong": [muc7]}}}})
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {"dat": {"nhan": "Đạt đích"},
                                                         "gioi": {"ma": {"1": "Nam", "2": "Nữ"}}})
    return d


def test_ket_qua_mo_ta_hai_gioi_dung_canh_nhau(tmp_path, monkeypatch):
    van = "\n".join(G7.khoi_mo_ta_theo_gioi_g7(_g7(tmp_path, monkeypatch, {"phan_tich": MO_TA})))
    assert "là 46,4% (95% CI 40,9–52,0%) ở nam và 54,1% (95% CI 45,3–62,7%) ở nữ" in van
    assert "không định trước phép so sánh" in van and "[CẦN THỐNG KÊ" not in van
    assert G7.khoi_mo_ta_theo_gioi_g7(_g7(tmp_path, monkeypatch, _ket((0.67, 0.46, 0.98)))) == []


def _md(ma: str, tho: float, co_mo_hinh: bool) -> dict:
    x = _pr(ma, 1.0, 1.0, 1.0)
    mh = {"da_bien": {"variable": "nhom", "beta": -4.271, "CI_95": [-7.606, -0.936], "p": 0.013}} if co_mo_hinh else {}
    return {**x, "uoc_luong": {"n_total": 18, "md_tho": {"uoc_luong": tho, "p": 0.09}, **mh}}


def test_g7_theo_phep_so_ma_sap_dinh_truoc(tmp_path, monkeypatch):
    cm = {"phan_tich": [_pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", 0.67, 0.46, 0.98)]}
    for dong, mong in (("số hạng tương tác nhóm × giới trong mô hình", "bằng số hạng tương tác trong mô hình"),
                       ("hiệu của hai log RR, phép kiểm Wald", "máy không đọc được")):
        d = _g7(tmp_path, monkeypatch, cm, muc7=f"{NHOM_GIOI}\n- **Phép so sánh:** {dong}")
        muc = {"7": {"dong": [NHOM_GIOI, f"- **Phép so sánh:** {dong}"]}}
        monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_a, m=muc: {"noi_dung": {"muc": m}})
        van = " ".join(G7.khoi_mo_ta_theo_gioi_g7(d))
        assert "0,880 (95% CI 0,710–1,080) ở nam và 0,670" in van and mong in van and "không định trước" not in van


def test_khong_so_duoc_van_dat_so_cua_nam_canh_so_cua_nu(tmp_path, monkeypatch):
    """Giả lập bắt chéo 26/12/2026: nhóm nữ 18 người không đủ cho mô hình hiệu chỉnh nên bài chỉ nói «không so sánh
    được», số của nam và nữ nằm ở hai khối cách nhau."""
    ly_do = "không có ước lượng β hiệu chỉnh ở phân nhóm nữ"
    cm = {"phan_tich": [_md("NC_nam", -4.268, True), _md("NC_nu", -4.278, False)],
          "phan_nhom": {"khong_so": [{"id": ["NC_nam", "NC_nu"], "bien": "gioi", "ly_do": ly_do}]}}
    van = " ".join(G7.khoi_mo_ta_theo_gioi_g7(_g7(tmp_path, monkeypatch, cm)))
    assert "hiệu số trung bình thô là -4,268 ở nam và -4,278 ở nữ. Các ước lượng này chỉ để mô tả" in van
    assert "không định trước" not in van, "kế hoạch có định trước phép so sánh"
    assert "B1.7a" not in _dem(_cham(_bai(**{"B1.7a nam": van, "B1.7a nữ": ""}), che_do="ban_thao"), *THIEU)


def test_chi_neu_mot_loai_uoc_luong_loai_theo_ke_hoach():
    ds = [_pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", 0.67, 0.46, 0.98)]
    for x in ds:
        x["uoc_luong"]["or_tho"] = {"uoc_luong": 0.5, "ci_95": [0.3, 0.8], "p": 0.01}
    assert GTS.theo_gioi({"phan_tich": ds}, _nhan)["uoc_luong"] == {
        "PR hiệu chỉnh": ((0.88, [0.71, 1.08]), (0.67, [0.46, 0.98]))}
    ds[1]["uoc_luong"].pop("poisson_pr")
    assert list(GTS.theo_gioi({"phan_tich": ds}, _nhan)["uoc_luong"]) == ["OR thô"], "nữ chỉ có số thô thì so số thô"


KTC = [0.9, 1.6]
#: khối ước lượng ở chỉ mục G6 → (một mẫu, các dòng mà câu theo giới tính phải nêu)
KHOI_G6 = {
    "or_tho": ({"uoc_luong": 1.25, "ci_95": KTC, "p": 0.2}, {"OR thô": (1.25, KTC)}),
    "md_tho": ({"uoc_luong": -4.27, "p": 0.09}, {"hiệu số trung bình thô": (-4.27, None)}),
    "da_bien": ({"OR_adj": 1.25, "CI_95": KTC, "p": 0.2}, {"OR hiệu chỉnh": (1.25, KTC)}),
    "thu_tu": ({"OR_adj": 1.25, "CI_95": KTC, "p": 0.2}, {"OR hiệu chỉnh": (1.25, KTC)}),
    "poisson_pr": ({"PR_adj": 1.25, "CI_95": KTC, "p": 0.2}, {"PR hiệu chỉnh": (1.25, KTC)}),
    "nhom_cap": ({"thuoc_do": "OR", "cap": [{"nhom": "B", "chuan": "A", "uoc_luong": 1.25, "CI_95": KTC, "p": 0.2}]},
                 {"OR hiệu chỉnh (B so với A)": (1.25, KTC)}),
    "hr_hieu_chinh": ({"HR": 1.25, "CI_95": KTC, "p": 0.2}, {"HR hiệu chỉnh (Cox)": (1.25, KTC)}),
    "hr_cap": ({"mo_hinh": "hiệu chỉnh", "cap": [{"nhom": "B", "chuan": "A", "HR": 1.25, "CI_95": KTC, "p": 0.2}]},
               {"HR hiệu chỉnh (Cox) (B so với A)": (1.25, KTC)}),
    "ty_le": ([{"cot": "dat", "ty_le": 46.4, "ci_95": [40.9, 52.0]}], {"tỷ lệ `dat`": (46.4, [40.9, 52.0])}),
    "chan_doan": ({"auc": 0.75, "ci_95": [0.5, 1.0]}, {"AUC": (0.75, [0.5, 1.0])}),
    "do_lap": ({"uoc_luong": 1.25, "ci_95": KTC, "p": 0.2}, {"β đo lặp": (1.25, KTC)}),
    "canh_tranh": ({"shr": 1.25, "shr_ci_95": KTC, "p": 0.2, "hiep_bien": ["tuoi"]},
                   {"SHR hiệu chỉnh (Fine–Gray)": (1.25, KTC)}),
    "ca_thuan_tap": ({"hr": 1.25, "hr_ci_95": KTC, "p": 0.2, "hr_phu": 1.5, "hr_phu_ci_95": KTC},
                     {"HR thô (ca–thuần tập, Prentice)": (1.25, KTC)}),
    "sinh_thai": ({"rr": 1.25, "rr_ci_95": KTC, "p": 0.2, "delta": 10, "rr_qp": 1.5, "rr_qp_ci_95": KTC},
                  {"IRR nhị thức âm (mỗi 10 đơn vị phơi nhiễm)": (1.25, KTC)}),
    "giai_thua": ({"hieu_a": 1.25, "ci_a": KTC, "p_a": 0.2, "hieu_b": 1.5, "ci_b": KTC, "p_b": 0.1,
                   "tuong_tac": 0.1, "ci_tuong_tac": KTC, "p_tuong_tac": 0.8},
                  {"MD hiệu ứng chính yếu tố A (hồi quy tuyến tính, hiệu chỉnh nền)": (1.25, KTC),
                   "MD hiệu ứng chính yếu tố B (hồi quy tuyến tính, hiệu chỉnh nền)": (1.5, KTC)}),
    "di_truyen": ({"or_moi_alen": 1.25, "or_ci_95": KTC, "p": 0.2},
                  {"OR logistic cộng tính (mỗi bản sao alen thứ yếu)": (1.25, KTC)}),
    "sccs": ({"irr": 1.25, "irr_ci_95": KTC, "p": 0.2, "cua_so": {"dau": 1, "cuoi": 28}},
             {"IRR chuỗi ca tự đối chứng (cửa sổ ngày 1–28)": (1.25, KTC)}),
    "diem_xu_huong": ({"hieu": 0.12, "ci_95": [0.01, 0.2], "p": 0.02, "kieu_ket_cuc": "nhi_phan", "uoc_luong": "ATE",
                       "rr": 1.25, "rr_ci_95": KTC}, {"RD IPTW (ATE)": (0.12, [0.01, 0.2])}),
    "nhi_thuc_am": ({"irr": 1.25, "ci_95": KTC, "p": 0.2}, {"IRR thô (nhị thức âm)": (1.25, KTC)}),
    "dong_thuan": ({"do_chech": 1.25, "ci_95": KTC}, {"độ chệch giữa hai phép đo": (1.25, KTC)}),
    "mot_nhanh": ({"ty_le": 0.25, "ci_95_cp": [0.125, 0.5]}, {"tỷ lệ đáp ứng": (25.0, [12.5, 50.0])}),
    "truoc_sau": ({"hieu_tb": 1.25, "ci_95": KTC, "hieu_ty_le": 0.12},
                  {"hiệu tỷ lệ ghép cặp (sau − trước)": (0.12, KTC),
                   "hiệu trung bình ghép cặp (sau − trước)": (1.25, KTC)}),
    "chuoi_thoi_gian": ({"muc": {"uoc_luong": 1.25, "ci_95": KTC}, "doc": {"uoc_luong": 0.12, "ci_95": [0.01, 0.2]}},
                        {"thay đổi mức ngay sau can thiệp": (1.25, KTC),
                         "thay đổi độ dốc sau can thiệp (mỗi khoảng đo)": (0.12, [0.01, 0.2])}),
    "n_cua_1": ({"tb": 1.25, "ci_95": KTC}, {"hiệu trung bình quần thể B − A": (1.25, KTC)}),
    "gop": ({"rr": 1.25, "ci_95": KTC}, {"RR gộp": (1.25, KTC)}),
    "mr": ({"ivw": {"beta": 1.25, "ci_95": KTC}}, {"ước lượng nhân quả theo IVW (β)": (1.25, KTC)}),
    "pls_sem": ({"duong_dan": [{"duong_dan": "GT -> NT", "he_so": 0.282, "ktc": [0.143, 0.427]},
                               {"duong_dan": "NT -> TT", "he_so": 0.313, "ktc": [0.107, 0.486]}]},
                {"hệ số đường dẫn GT → NT": (0.282, [0.143, 0.427]),
                 "hệ số đường dẫn NT → TT": (0.313, [0.107, 0.486])}),
    "bo_sung": ({"dong": [
        {"nhan": "OR chung hiệu chỉnh", "kieu": "ty_so", "uoc_luong": 1.25, "ci_95": KTC},
        {"nhan": "gán đa trị m = 20", "kieu": "ty_so", "uoc_luong": 1.5, "ci_95": KTC, "phu": True},
        {"nhan": "đã đo UACR", "kieu": "phan_tram", "uoc_luong": 0.25, "ci_95": [0.125, 0.5]},
        {"nhan": "tỷ lệ có trọng số", "kieu": "phan_tram", "uoc_luong": 0.5, "ci_95": [0.25, 0.75]},
        {"nhan": "đã điều trị", "kieu": "dem", "tu": 2, "mau": 4}]},
        {"OR chung hiệu chỉnh": (1.25, KTC), "tỷ lệ đã đo UACR": (25.0, [12.5, 50.0]),
         "tỷ lệ có trọng số": (50.0, [25.0, 75.0])}),
}
#: khối còn lại của chỉ mục, và lý do câu theo giới tính không nêu
KHONG_NEU = {
    **dict.fromkeys(("loc", "quy_tac_cum", "n_nguoi", "don_vi_phoi_nhiem", "cach_tinh", "mi_khong_chay"),
                    "bối cảnh của phân tích, không phải ước lượng"),
    "ty_so_tho": "số thô đi kèm `poisson_pr` cho hình rừng; câu theo giới nêu số hiệu chỉnh",
    "du_bao": "một mô hình, hiệu năng ở nam và nữ đọc từ `hieu_nang_theo_nhom`",
    "gop_mang_luoi": "nhiều phép so trong một mạng lưới, đọc ở bảng riêng",
    **dict.fromkeys(("kinh_te", "nhan_to"), "chỉ mục không ghi khoảng tin cậy"),
    **dict.fromkeys(("ban_do", "mo_ta_ca", "delphi", "dinh_tinh"), "đếm hoặc mô tả từng ca, không ước lượng quần thể"),
}


def _khoi_chi_muc() -> set:
    """Mọi khối mà G6 ghi vào ước lượng của một phân tích, đọc từ mã nguồn của chính các hàm ghi."""
    ra: set = set()
    for ham in (CSG._tom_tat_uoc_luong, CSG._uu_tien_gan_da_tri, CSG._uu_tien_gan_da_tri_cox,
                CSG._uoc_luong_bien_co_hiem):
        for n in ast.walk(ast.parse(inspect.getsource(ham))):
            if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and getattr(n.value, "id", "") == "ra" \
                    and isinstance(n.slice, ast.Constant):
                ra.add(n.slice.value)
            if isinstance(n, ast.For) and [getattr(x, "id", "") for x in getattr(n.target, "elts", [])] == ["khoa",
                                                                                                               "nhan"]:
                ra |= {nhan for _khoa, nhan in ast.literal_eval(n.iter)}  # `ra[nhan]` của ba mô hình hồi quy
    return ra


def _hai_gioi(ul: dict) -> list:
    return [{**_ty_le(ma, 0, 0, 0), "uoc_luong": ul} for ma in ("NC_nam", "NC_nu")]


def test_moi_khoi_uoc_luong_cua_g6_da_co_cho_o_cau_theo_gioi():
    """CI 27/12/2026: chỉ mục của bài PLS-SEM ghi hệ số đường dẫn mà bộ viết không đọc, nên câu đặt số của nam cạnh số
    của nữ mất im lặng. Khối mới ở G6 phải vào một trong hai bảng trên."""
    assert _khoi_chi_muc() == set(KHOI_G6) | set(KHONG_NEU) and not set(KHOI_G6) & set(KHONG_NEU)


@pytest.mark.parametrize("khoi", KHOI_G6)
def test_tung_khoi_uoc_luong_ra_dung_dong(khoi):
    mau, dong = KHOI_G6[khoi]
    assert GTS.theo_gioi({"phan_tich": _hai_gioi({khoi: mau})}, _nhan)["uoc_luong"] == {
        ten: (so, so) for ten, so in dong.items()}


def test_bai_pls_sem_dat_he_so_duong_dan_canh_nhau(tmp_path, monkeypatch):
    ds = _hai_gioi({"pls_sem": KHOI_G6["pls_sem"][0]})
    van = " ".join(G7.khoi_mo_ta_theo_gioi_g7(_g7(tmp_path, monkeypatch, {"phan_tich": ds})))
    assert "hệ số đường dẫn GT → NT là 0,282 (95% CI 0,143–0,427) ở nam và 0,282" in van
    assert "không định trước phép so sánh" in van and "[CẦN THỐNG KÊ" not in van
    dem = _dem(_cham(_bai(**{"B1.7a nam": van, "B1.7a nữ": "", "B1.7b": ""}), che_do="ban_thao"), *THIEU)
    assert not {"B1.7a", "B1.7b"} & set(dem)


def test_nhieu_ket_cuc_thi_ghep_dung_cap():
    ds = [{**_ty_le("NC_nam", 46.4, 40.9, 52.0), "mo_ta": "Nhóm nhỏ tiền định: nam — đạt đích"},
          {**_ty_le("NC_nam", 10.1, 7.0, 14.0), "mo_ta": "Nhóm nhỏ tiền định: nam — nhập viện"},
          {**_ty_le("NC_nu", 12.5, 8.0, 19.0), "mo_ta": "Nhóm nhỏ tiền định: nữ — nhập viện"}]
    assert GTS.theo_gioi({"phan_tich": ds}, _nhan)["uoc_luong"] == {
        "tỷ lệ `dat` (nhập viện)": ((10.1, [7.0, 14.0]), (12.5, [8.0, 19.0]))}, "không ghép «đạt đích» với «nhập viện»"
    tg = GTS.theo_gioi({"phan_tich": [ds[0], ds[2]]}, _nhan)
    assert tg["cach"] == "khong_so" and tg["uoc_luong"] == {} and "không cùng một kết cục" in tg["ly_do"]
    hep = [{**x, "mo_ta": f"Nhóm nhỏ tiền định: {t}"} for x, t in zip(MO_TA, ("nam từ 65 tuổi", "nữ sau mãn kinh"))]
    assert GTS.theo_gioi({"phan_tich": hep}, _nhan) == {}, "phân nhóm hẹp hơn giới tính không phải nam, nữ"


def test_ket_qua_cua_ban_du_lieu_cu_khong_duoc_dien_giai(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, {"phan_tich": MO_TA}, sha="b" * 64)
    assert G7._theo_gioi_g7(d) == {} and G7.khoi_mo_ta_theo_gioi_g7(d) == [] and G7.ban_luan_theo_gioi_g7(d, "") == []


def test_so_theo_gioi_tu_kiem_nguyen_van(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, {"phan_tich": MO_TA})
    monkeypatch.setattr(G7, "_le_g6", lambda v, le: f"{v + 1:.{le}f}")
    van = "\n".join(G7.khoi_mo_ta_theo_gioi_g7(d))
    assert "[CẦN THỐNG KÊ VIÊN" in van and "ở nam và" not in van


def test_noi_day_vao_muc_phan_nhom_va_muc_tuyen_chon(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, {"phan_tich": MO_TA})
    monkeypatch.setattr(G7, "dung_ket_cuc_phu_g6", lambda *_a, **_k: ["tiêu đề", "", "một phân nhóm"])
    assert "46,4%" in "\n".join(G7.dung_phan_nhom_g6(d)).split("một phân nhóm")[-1], "đoạn so nam, nữ đứng cuối phần"
    goi = [k.value for n in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(G7.main)))) if isinstance(n, ast.Call)
           for k in n.keywords if k.arg == "khoi_tuyen_chon"]
    assert goi and all("khoi_rut_lui_theo_gioi_g7" in {getattr(x, "id", "") for x in ast.walk(v)} for v in goi)


def test_ban_luan_theo_gioi_nhuong_loi_tac_gia(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, _ket((0.67, 0.46, 0.98)))
    ra = G7.ban_luan_theo_gioi_g7(d, "")
    assert ra[0] == "" and "chưa cho thấy ước lượng khác nhau" in ra[1], "đứng sau dòng trích dẫn phải có dòng trống"
    assert G7.ban_luan_theo_gioi_g7(d, "Kết quả áp dụng được cho cả nam và nữ") == []
    assert G7.ban_luan_theo_gioi_g7(d, "Kết quả áp dụng được cho tuyến cơ sở") != []
    for chua_ban in ("Sau khi hiệu chỉnh tuổi và giới, kết quả áp dụng được cho tuyến cơ sở.",
                     "Nhiễu tồn dư do tuổi, giới có thể ảnh hưởng tới ước lượng.",
                     "Kết quả chính không đổi.\nTỷ lệ nữ ở mẫu là 57%, nam 43%, có thể giải thích tỷ lệ tuân thủ cao."):
        assert G7.ban_luan_theo_gioi_g7(d, chua_ban) != [], chua_ban
    d = _g7(tmp_path, monkeypatch, {"phan_tich": MO_TA[:1]})
    assert "không so sánh được" in " ".join(G7.ban_luan_theo_gioi_g7(d, "Kết quả áp dụng được cho cả nam và nữ")), (
        "không so sánh được thì lời bàn chung chưa đủ")
    assert G7.ban_luan_theo_gioi_g7(d, "Không so sánh được giữa nam và nữ vì ít nữ") == []


def test_gioi_thieu_doi_tuong_va_ban_luan_vao_ban_thao(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, _ket((0.67, 0.46, 0.98)), khai=KHAI)
    assert any(x.startswith("*Giới tính của người tham gia:* Nghiên cứu này xét") for x in G7._khoi_doi_tuong_g7(d))
    k = G7.khoi_chuan_bao_cao_g7(d, MA, "rct")
    assert any(x.startswith("Khác biệt theo giới tính: Tỷ lệ kiểm soát ở nữ") for x in k["gioi_thieu"])
    assert any("chưa cho thấy ước lượng khác nhau" in x for x in k["ban_luan_ap_dung"])
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []}, muc7="- **Nhóm nhỏ tiền định:** Không có")
    k = G7.khoi_chuan_bao_cao_g7(d, MA, "rct")
    assert not [x for v in k.values() for x in v if "giới tính" in str(x)], "không phân nhóm nam, nữ ⇒ không thêm gì"


def test_cau_gioi_tinh_o_gioi_thieu_khong_thanh_muc_tieu_cua_de_tai(tmp_path, monkeypatch):
    khai = {**KHAI, "du_kien": "Đề tài dự kiến mối liên quan có thể khác nhau giữa nam và nữ"}
    doan = [x for x in G7.khoi_chuan_bao_cao_g7(_g7(tmp_path, monkeypatch, _ket((0.67, 0.46, 0.98)), khai=khai), MA,
                                                "rct")["gioi_thieu"] if not x or "giới tính" in x]
    bai = "\n".join(["# TÊN BÀI", "", "## I. GIỚI THIỆU", "", "Nghiên cứu nhằm xác định tỷ lệ kiểm soát.  ", *doan, "",
                     *(f"## {c}\n\nCó nội dung.\n" for c in ("II. PHƯƠNG PHÁP", "III. KẾT QUẢ", "IV. BÀN LUẬN"))])
    bt = TB.tach_ban_thao(bai)
    assert "dự kiến mối liên quan có thể khác nhau" in bai and any("trích từ" in p.tieu_de for p in bt.cac_phan)
    assert not K.dieu_kien(K.MUC_TIEU_PHAN_TICH, bt.md_sach, bt.cac_phan)


def test_ten_chuan_khong_bi_coi_la_chu_viet_tat_la():
    """Giả lập 26/12/2026: bài cắt ngang gửi tạp chí bị chặn ở G7 vì câu nêu chuẩn có tên SAGER."""
    cau = "Đây là nghiên cứu cắt ngang mô tả, báo cáo theo chuẩn STROBE 2007 [5] và SAGER 2016 [6]."
    assert VT.chua_giai_nghia(cau, VT.tu_dien("", None)) == []


def _so_luong(d: Path, mat_ct: int, mat_ch: int) -> None:
    so = {"Can thiệp": mat_ct, "Chứng": mat_ch}
    dong = VB.mau_so_do_luong("rct")
    for r in dong:
        r["n"] = str({"Đánh giá đủ tiêu chuẩn": 300, "Loại trừ": 66, "Phân bổ ngẫu nhiên": 234}.get(r["buoc"], {
            "Không nhận can thiệp theo phân bổ": 0, VB.MAT_THEO_DOI_RCT: so.get(r["nhanh"], 0),
            VB.LOAI_PHAN_TICH_RCT: 0}.get(r["buoc"], 117)))
        ly = [x.split(":")[0].strip() for x in r["ly_do"].split(";") if x.strip()]
        r["ly_do"] = "; ".join(f"{a}: {r['n'] if i == 0 else 0}" for i, a in enumerate(ly))
    with (d / f"SO_DO_LUONG_{MA}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["buoc", "n", "loai", "nhanh", "ly_do"], lineterminator="\n")
        w.writeheader()
        w.writerows(dong)


def test_tuyen_chon_neu_so_nguoi_rut_lui_theo_gioi(tmp_path, monkeypatch):
    khai = {GTS.KHOA_RUT_LUI: {"Can thiệp": {"nam": 4, "nu": 5}, "Chứng": {"nam": 6, "nu": 6}}}
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []}, g7=khai)
    _so_luong(d, 9, 12)
    monkeypatch.setattr(G7.CON, "doc_quy_tac_de_tai", lambda *_a: {"trang_thai": "KHONG", "nguong": None})
    assert G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct") == [
        "Số người mất theo dõi hoặc ngừng tham gia theo giới tính: nhóm can thiệp có 4 người nam và 5 người nữ, nhóm "
        "chứng có 6 người nam và 6 người nữ.  "]
    monkeypatch.setattr(G7.CON, "doc_quy_tac_de_tai", lambda *_a: {"trang_thai": G7.CON.CO, "nguong": 5})
    assert "có ô dưới 5 người" in G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct")[0]
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []}, g7=khai, muc7="- **Nhóm nhỏ tiền định:** Không có")
    assert G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct") == [], "không phân nhóm nam, nữ ⇒ không đòi"


SO_MOT_TRUC = """buoc,n,loai,nhanh,ly_do
Đối tượng tiềm năng được tiếp cận,751,chinh,,
Không tham gia,151,loai,,Không đủ tiêu chuẩn: 151
Tham gia nghiên cứu,600,chinh,,
Loại khỏi phân tích,0,loai,,Thiếu dữ liệu kết cục chính: 0
Đưa vào phân tích,600,chinh,,
"""


@pytest.mark.parametrize("bien_the, khai, viet", [
    ("quasi_experimental", None, True), ("before_after", True, True),
    ("before_after", None, False),                                       # chờ chủ nhiệm khai có phân bổ hay không
    ("target_trial_emulation", None, False), ("", None, False)])
def test_thu_nghiem_khong_ngau_nhien_cung_neu_so_rut_lui(tmp_path, monkeypatch, bien_the, khai, viet):
    """Giả lập 26/12/2026: can thiệp không ngẫu nhiên có 60 người mất dấu mà bài không nêu theo giới tính."""
    g1 = {"design": "cohort", "bien_the_thiet_ke": {"ma": bien_the}, "interventional": khai}
    so = {GTS.KHOA_RUT_LUI: {"Chương trình": {"nam": 20, "nu": 9}, "Thường quy": {"nam": 19, "nu": 12}}}
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []}, g7=so, g1=g1)
    (d / f"SO_DO_LUONG_{MA}.csv").write_text(SO_MOT_TRUC, encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7.CON, "doc_quy_tac_de_tai", lambda *_a: {"trang_thai": "KHONG", "nguong": None})
    assert G7.khoi_rut_lui_theo_gioi_g7(d, MA, "cohort") == ([
        "Số người mất theo dõi hoặc ngừng tham gia theo giới tính: nhóm chương trình có 20 người nam và 9 người nữ, "
        "nhóm thường quy có 19 người nam và 12 người nữ.  "] if viet else [])


def test_rut_lui_chua_khai_hoac_khai_lech(tmp_path, monkeypatch):
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []})
    _so_luong(d, 9, 12)
    _so_dot(tmp_path, monkeypatch, "du_thao")
    assert G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct") == []
    _so_dot(tmp_path, monkeypatch, "hieu_luc")
    assert "[CẦN" in G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct")[0]
    _so_dot(tmp_path, monkeypatch, "du_thao")
    d = _g7(tmp_path, monkeypatch, {"phan_tich": []}, g7={GTS.KHOA_RUT_LUI: {"Can thiệp": {"nam": 1, "nu": 1}}})
    lech = G7.khoi_rut_lui_theo_gioi_g7(d, MA, "rct")[0]
    assert "[CẦN" in lech and "khai nam 1, nữ 1 trong khi sổ dòng người có 9" in lech


# ═════════════════════════════════════ 9. Bộ giả lập ═════════════════════════════════════
def test_chu_nhiem_gia_lap_khai_dung_kich_ban_co_phan_nhom():
    kho = {**GL.KICH_BAN, **TV._kich_ban_kho()}
    co = {t for t, kb in kho.items() if GGT.co_phan_nhom(kb)}
    khai = {t for t, kb in kho.items() if (kb["pi"].get("G1") or {}).get("gioi_tinh")}
    assert co and khai == co, khai ^ co
    for t in sorted(co):
        k = kho[t]["pi"]["G1"]["gioi_tinh"]
        assert set(k) <= set(GTS.NOI_DUNG) and "PMID " in k["khac_biet_da_biet"], t
        loai = any("mang thai" in s for s in GGT._chuoi(kho[t]["pi"]["G1"].get("exclusion_criteria")))
        assert ("ly_do_loai_co_thai" in k) is loai, t
    with pytest.raises(KeyError, match="chưa khai chủ đề"):
        GGT.chu_de("kich_ban_moi", {"kich_ban_moi": {}})


@pytest.mark.parametrize("ten", sorted(GGT.CHU_DE))
def test_loi_khai_cua_moi_chu_de_du_hai_muc_tong_quan(ten):
    """28/12/2026: một chủ đề khai câu tổng quan mà không nói nghiên cứu trước đã xét giới tính tới mức nào; phải chạy
    trọn vòng 40 phút mới thấy."""
    k = GGT.CHU_DE[ten]
    thay = {"B2.5": f"{k['khac_biet_da_biet']}.", "B2.6": f"{k['nghien_cuu_truoc']}."}
    assert not {"B2.5", "B2.6"} & _dem(_cham(_de_cuong(**thay)), *THIEU)


def test_loi_khai_theo_tieu_chuan_loai_cua_chinh_kich_ban():
    kb = copy.deepcopy(GL.KICH_BAN["rct_nhi_phan"])
    chu_de = GGT.chu_de("rct_nhi_phan", GL.KICH_BAN)
    co = GGT.khoi(chu_de, kb)
    assert co["ly_do_loai_co_thai"] and co["dao_duc"] == GGT.DAO_DUC_CO_THAI
    kb["pi"]["G1"]["exclusion_criteria"] = ["Suy tim nặng"]
    khong = GGT.khoi(chu_de, kb)
    assert "ly_do_loai_co_thai" not in khong and khong["dao_duc"] == GGT.DAO_DUC_CHUNG


def test_bien_the_khong_giu_loi_khai_cua_kich_ban_goc():
    goc = GL.KICH_BAN["rct_nhi_phan"]
    kho = {"rct_nhi_phan": goc, "bt": {**copy.deepcopy(goc), "goc": "rct_nhi_phan"}}
    kho["bt"]["ho_so_tron_vong"]["tra_loi_G4"] = {}
    GGT.gan(kho)
    assert "gioi_tinh" not in kho["bt"]["pi"]["G1"] and "gioi_tinh" in kho["rct_nhi_phan"]["pi"]["G1"]


def _tron_vong(tmp_path: Path, meta: dict | None = None) -> TV.TronVong:
    tv = TV.TronVong("rct_nhi_phan", tmp_path, chay=lambda *_a, **_k: {"ma": 0, "dong": ['{"ma": 0}']})
    tv.out.mkdir(parents=True)
    tv._ghi_meta(meta or {"gate_params": {"G1": {"design": "rct"}}})
    return tv


def test_gia_lap_do_ca_muc_cua_dot_du_thao(tmp_path, monkeypatch):
    _so_dot(tmp_path, monkeypatch, "du_thao")
    tv = _tron_vong(tmp_path)
    (tv.out / f"DE_CUONG_NOP_HOI_DONG_{tv.study}.md").write_text(_de_cuong(**{"B2.2": ""}), encoding="utf-8",
                                                                newline="\n")
    tv._de_cuong_nop()
    assert tv.du_lieu["de_cuong_nop"]["thieu_theo_dot"] == [f"{SG} B2.2"]
    (tv.out / f"G7_A8_MANUSCRIPT_{tv.study}.md").write_text(_bai(**{"B1.5": ""}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(tv, "_bao_cao_tong_hop_van", lambda: _bai(**{"B1.8a": ""}))
    k = tv._chuan_bao_cao()
    assert [x for x in k["ban_thao_thieu"] if SG in x] == [f"{SG} B1.5"]
    assert [x for x in k["bao_cao_thieu"] if SG in x] == [f"{SG} B1.8a"]


def _du_lieu_khoa(tv: TV.TronVong, thieu: dict) -> None:
    """20 người mỗi nhóm, 12 nam và 8 nữ; `thieu` = {(nhóm, giới): số người thiếu kết cục}."""
    d = tv.out / "05_clean_locked"
    d.mkdir()
    dong = ["nhom,gioi,y"]
    for nhom in ("1", "0"):
        for gioi, n in (("1", 12), ("2", 8)):
            t = thieu.get((nhom, gioi), 0)
            dong += [f"{nhom},{gioi},"] * t + [f"{nhom},{gioi},1"] * (n - t)
    (d / "du_lieu.csv").write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    _ghi(tv.out / "G6_DAC_TA_SAP.json", {"phan_tich": _dac_ta()})


def test_dem_theo_dung_bo_loc_cua_g6(tmp_path):
    """Bốn bài mẫu lọc «du_tieu_chuan == 1 and gioi == 1»: máy từng bỏ qua điều kiện và trả mọi hàng."""
    tep = tmp_path / "a.csv"
    tep.write_text("du,gioi\n1,1\n1,2\n0,1\n1.0,1.0\n,1\n", encoding="utf-8", newline="\n")
    dem = {loc: len(TV.hang_quan_the(tep, loc, tmp_path, MA)) for loc in (
        "", "gioi == 1", "du == 1 and gioi == 1", "du >= 1 and gioi == 2", "gioi != 1", "du == 0 or gioi == 2")}
    assert dem == {"": 5, "gioi == 1": 4, "du == 1 and gioi == 1": 2, "du >= 1 and gioi == 2": 1, "gioi != 1": 1,
                   "du == 0 or gioi == 2": 2}


def test_tac_gia_gia_lap_dem_rut_lui_tu_du_lieu_khoa(tmp_path, monkeypatch):
    tv = _tron_vong(tmp_path)
    _du_lieu_khoa(tv, {("1", "1"): 1, ("1", "2"): 2, ("0", "1"): 4})
    so = {"Can thiệp": 3, "Chứng": 5}  # nhóm chứng: sổ 5 người, dữ liệu thiếu 4 ⇒ số mô phỏng, chia theo tỷ lệ
    monkeypatch.setattr(GTS, "tong_rut_lui", lambda _nhanh: so)
    ra = tv._rut_lui_theo_gioi()
    assert ra == {"Can thiệp": {"nam": 1, "nu": 2}, "Chứng": {"nam": 3, "nu": 2}}
    tv._khai_truoc_ban_thao()
    assert tv._meta()["gate_params"]["G7"][GTS.KHOA_RUT_LUI] == ra
    so.update(dict.fromkeys(so, 0))
    assert tv._rut_lui_theo_gioi() == {}, "sổ ghi 0 thì bản thảo tự viết, không cần khai"
    than = ast.parse(textwrap.dedent(inspect.getsource(TV.TronVong.g7)))
    giu = [n for n in ast.walk(than) if isinstance(n, ast.Tuple)
           and "grade_certainty" in {getattr(e, "value", None) for e in n.elts}]
    assert giu and all(GTS.KHOA_RUT_LUI in {getattr(e, "value", None) for e in n.elts} for n in giu), (
        "khâu G7 ghi lại lời khai phải giữ số người rút lui")
    assert GTS.KHOA_RUT_LUI in G7.KHOA_TAC_GIA_BAN_THAO


def test_tac_gia_gia_lap_dem_theo_nhom_cua_tu_dien_khi_so_khong_co_hop(tmp_path, monkeypatch):
    g1 = {"design": "cohort", "bien_the_thiet_ke": {"ma": "quasi_experimental"}}
    tv = _tron_vong(tmp_path, {"gate_params": {"G1": g1}})
    tv.thiet_ke = "cohort"
    _du_lieu_khoa(tv, {("1", "1"): 1, ("1", "2"): 2, ("0", "1"): 4})
    monkeypatch.setattr(GTS, "tong_rut_lui", lambda _nhanh: {})
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {"nhom": {"ma": {"1": "Chương trình", "0": "Thường quy"}}})
    tv._khai_truoc_ban_thao()
    assert tv._meta()["gate_params"]["G7"][GTS.KHOA_RUT_LUI] == {
        "Chương trình": {"nam": 1, "nu": 2}, "Thường quy": {"nam": 4, "nu": 0}}
    g1["bien_the_thiet_ke"]["ma"] = "target_trial_emulation"
    tv._ghi_meta({"gate_params": {"G1": g1}})
    tv._khai_truoc_ban_thao()
    assert GTS.KHOA_RUT_LUI not in tv._meta()["gate_params"]["G7"], "nghiên cứu quan sát không có số người rút lui"


def test_bai_mau_thieu_muc_cua_dot_du_thao_thi_truot(tmp_path):
    p = tmp_path / "GIA_LAP_x.json"
    kq = {}
    for ten, dot in (("du", []), ("thieu", [f"{SG} B2.2"])):
        _ghi(p, {"du_lieu": {"de_cuong_nop": {"ma": 0, "thieu_theo_dot": dot}}})
        kq[ten] = [x for x in KGL.kiem_mot(p) if "đợt dự thảo" in x]
    assert kq["du"] == [] and f"{SG} B2.2" in kq["thieu"][0]


# ═════════════════════════════════════ 10. Ba agent ═════════════════════════════════════
def _doan_agent(ten: str) -> str:
    ds = (ROOT / ".claude" / "agents" / f"{ten}.md").read_text(encoding="utf-8").splitlines()
    ra = [d for d in ds if "29451543" in d]
    assert len(ra) == 1, f"{ten}: đoạn dạy SAGER 2016 phải có đúng một chỗ"
    return ra[0]


def test_ba_agent_duoc_day_dung_khoa_va_dung_lenh_cam():
    tk, vb, tv = map(_doan_agent, ("thiet-ke-nghien-cuu", "viet-ban-thao", "thong-ke-vien-phan-bien"))
    assert [k for k in GTS.NOI_DUNG if f"`{k}`" not in tk] == [], "agent phải nêu đủ các khoá chủ nhiệm khai"
    assert f"gate_params.G1.{GTS.KHOA}" in tk and f"gate_params.G7.{GTS.KHOA_RUT_LUI}" in vb
    cam = re.compile(r"KHÔNG (?:đề nghị )?thêm [^.;]*đủ SAGER")
    assert all(map(cam.search, (tk, vb, tv))), "không tự đẻ thêm phân tích theo giới tính"
    assert DOT in tk and DOT in vb
    assert "biến thể khai ở G1" in tk and "thử nghiệm, kể cả không ngẫu nhiên" in vb
    so = {10: "mười"}[len(TC.SAGER_NGUOI_DOC)]
    assert f"{so} điều phải người đọc" in tk and f"{so.capitalize()} điều phải đọc" in tv
