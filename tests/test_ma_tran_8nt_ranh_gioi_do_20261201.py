"""Ma trận 8 nguyên tắc — RANH GIỚI ĐỎ/⚪ của luật §6.1 (01/12/2026, CI #463).

Ca thật: PR #463 (đợt 2b) đỏ 23 làn giả lập vì nhiều phép đo mới trả ĐỎ khi chỉ «không tìm thấy» nội dung
(TN-HL-04/05/10/13…) hoặc khớp nhầm câu không vi phạm (TN-HL-02/07/14, TN-TT-05, TN-DD-09) — trái luật đã ghi ở
docs/TAM-NGUYEN-TAC-DE-CUONG.md §6.1: «Chỉ ĐỎ khi văn bản hoặc hồ sơ vi phạm tường minh … Vắng một cam kết ⇒ ⚪».

Ranh giới chốt ở đây (một định nghĩa cho mọi phép đo):
  ĐỎ (a) phép đo CHỈ RA ĐƯỢC một vị trí có thật (câu/dòng/ô/trường) mà nội dung của nó sai; hoặc
     (b) bản nộp BỎ điều mà một bước ĐÃ KHOÁ (G0/G1/G2, thiết kế, ma trận mục tiêu–biến, SAP) đã cam kết.
  ⚪  mọi trường hợp còn lại chỉ là «phép đo không tìm thấy» — chưa chứng minh được, không đỏ, không bao giờ xanh.

Chốt canh gác: chạy MỌI phép đo đã đăng ký trên đề cương TRUNG TÍNH (giữ tiêu đề, mỗi phần chỉ một câu «đang soạn»)
— phép đo nào ĐỎ phải nằm trong danh mục ghi rõ căn cứ (a)/(b). Phép đo mới đỏ-khi-vắng sẽ làm chốt này đỏ."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import g7_quality_gate as G7Q  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_ma_tran_8nt_dot2b_20261201 as K  # noqa: E402
import test_ma_tran_8nt_hop_le_tin_cay_20261201 as H  # noqa: E402
import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: E402

# Phép đo được phép ĐỎ trên đề cương trung tính — mỗi mã một căn cứ thuộc (a) hoặc (b).
DO_CO_CAN_CU = {
    "TN-TON-01": "(b) G2 khai lấy đồng thuận ⇒ bản nộp phải có bản thông tin/phiếu đồng ý",
    "TN-TON-02": "(b) G2 khai lấy đồng thuận ⇒ phiếu phải nêu quyền từ chối/rút lui (Helsinki §25–26)",
    "TN-KQ-04": "(b) G2 khai xung đột cơ cấu ⇒ đề cương phải nêu vai trò độc lập",
    "TN-TT-02": "(b) G2 khai nguồn tài trợ ⇒ đề cương phải nêu nguồn kinh phí",
    "TN-HL-01": "(a) lỗi cấu trúc của ma trận mục tiêu–biến chỉ ra được từng dòng (MT-03/06/07/08/10)",
    "TN-HL-02": "(b) câu hỏi phải nêu kết cục chính đã khoá ở ma trận",
    "TN-HL-03": "(b) phần phải nêu cách đo đã khoá ở cột công cụ của ma trận",
    "TN-HL-06": "(b) phần phải nêu cách đo đã khoá ở cột công cụ của ma trận",
    "TN-HL-11": "(b) phần phải nêu cách đo đã khoá ở cột công cụ của ma trận",
    "TN-KH-01": "(b) thiết kế đã chốt ⇒ chuẩn báo cáo bắt buộc phải được gọi tên",
    "TN-TL-03": "(b) G1.protocol_version đã chốt ⇒ trang bìa/tóm tắt phải mang đúng phiên bản",
    "TN-TL-05": "(b) G1.bias_controls đã chốt ⇒ phần sai lệch phải có đủ",
    "TN-TL-09": "(b) G0 đã chốt H1 ⇒ phần câu hỏi phải có H0/H1 hoặc tuyên bố không kiểm định",
    "TN-TT-04": "(b) G1.research_question đã chốt ⇒ phần câu hỏi phải nêu đúng câu đã chốt",
}
# Phép đo được sửa ở CI #463 — trên đề cương trung tính KHÔNG BAO GIỜ được đỏ.
DA_SUA_463 = ("TN-HL-04", "TN-HL-05", "TN-HL-07", "TN-HL-09", "TN-HL-10", "TN-HL-12", "TN-HL-13", "TN-HL-14",
              "TN-TL-04", "TN-DD-09", "TN-TT-05")


@pytest.fixture(autouse=True)
def _sach():
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _trung_tinh(md: str) -> str:
    """Giữ mọi tiêu đề, mỗi phần chỉ còn một câu trung tính — vắng mọi cam kết, không câu nào sai."""
    ra: list[str] = []
    for d in md.split("\n"):
        if d.startswith("#"):
            ra += [d, "", "Nội dung phần này đang soạn.", ""]
    return "\n".join(ra)


def _do_tren(ctx: T.NguCanh) -> dict:
    ra = {}
    for _, ham in T.PHEP_DO_MOI:
        k = ham(ctx)
        for x in (k if isinstance(k, list) else [k]):
            if x is not None and x.trang_thai == T.DO:
                ra[x.ma] = x.chi_tiet
    return ra


@pytest.mark.parametrize("nguon", ["hop_le", "nhom_k"])
def test_de_cuong_trung_tinh_chi_do_khi_co_can_cu(tmp_path, nguon):
    ctx = H._ctx(tmp_path, _trung_tinh(H._MD)) if nguon == "hop_le" else K._ctx(tmp_path, _trung_tinh(K.MD))
    do = _do_tren(ctx)
    la = {m: v for m, v in do.items() if m not in DO_CO_CAN_CU}
    assert not la, f"phép đo ĐỎ khi chỉ vắng nội dung, chưa có căn cứ (a)/(b) — §6.1: {la}"
    assert not (set(do) & set(DA_SUA_463)), sorted(set(do) & set(DA_SUA_463))


def test_danh_muc_can_cu_khong_thua_ma_ao():
    ma = {m for m, _ in T.PHEP_DO_MOI} | {"TN-KQ-04"}  # KQ-04 do tn_tt_01 trả kèm
    assert set(DO_CO_CAN_CU) <= ma, sorted(set(DO_CO_CAN_CU) - ma)
    assert all(v.startswith(("(a)", "(b)")) for v in DO_CO_CAN_CU.values())


# ───────────────────────────── ca thật CI #463 — đỏ giả, nay đúng
def test_hl_02_khung_do_cua_ten_ket_cuc_khong_lam_do_gia(tmp_path):
    """«Thời gian đến gãy xương đầu tiên» ↔ câu hỏi «nguy cơ tức thời gãy xương» (kịch bản sống còn)."""
    mt = [dict(H._KHUNG_MT[0], khai_niem="Thời gian đến gãy xương đầu tiên (kiểm duyệt khi tử vong/mất dấu)"),
          H._KHUNG_MT[1]]
    md = H._MD.replace("Tỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?",
                       "Ở người từ 60 tuổi, dùng PPI ≥ 12 tháng có làm tăng nguy cơ tức thời gãy xương không?")
    assert T.tn_hl_02(H._ctx(tmp_path / "a", md, ma_tran=mt)).trang_thai == T.XANH
    T._DEM_KQ.clear()
    md2 = H._MD.replace("Tỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?",
                        "Ở người từ 60 tuổi, dùng PPI có làm tăng nguy cơ nhập viện không?")
    k = T.tn_hl_02(H._ctx(tmp_path / "b", md2, ma_tran=mt))
    assert k.trang_thai == T.DO and "không nêu khái niệm" in k.chi_tiet[0]  # kết cục khác đã khoá vẫn đỏ


def test_hl_02_go_khung_dung_chung_g7_mot_nguon(tmp_path, monkeypatch):
    # bộ gỡ khung là CỦA cổng G7 — vô hiệu nó thì ca khung đo phải trượt (chứng minh không chép lại)
    monkeypatch.setattr(G7Q, "_co_nhac", lambda *a, **k: False)
    assert not T._neu_khai_niem("nguy cơ tức thời gãy xương", "Thời gian đến gãy xương đầu tiên")
    monkeypatch.undo()
    assert T._neu_khai_niem("nguy cơ tức thời gãy xương", "Thời gian đến gãy xương đầu tiên")


def test_hl_07_tong_quan_la_tieu_chuan_chon_nghien_cuu(tmp_path):
    md = H._MD.replace("- Suy giảm nhận thức.", "- Báo cáo nhập viện vì suy tim.")
    ctx = G._ctx(tmp_path, md, G._meta(G1__design="systematic_review"))
    assert ctx.thiet_ke == "systematic_review"
    k = T.tn_hl_07(ctx)
    assert k.trang_thai == T.CHUA_DO and "PRISMA 2020 mục 5" in k.chi_tiet[0]


def test_hl_07_dong_tieu_chi_cua_co_so_khong_phai_chan_doan(tmp_path):
    md = H._MD.replace("- Suy giảm nhận thức.", "- Phòng khám ngoại trú thuộc chương trình của bệnh viện chủ trì, có "
                                                 "bác sĩ quản lý tăng huyết áp.")
    assert T.tn_hl_07(H._ctx(tmp_path / "a", md)).trang_thai == T.XANH
    T._DEM_KQ.clear()
    md2 = H._MD.replace("- Suy giảm nhận thức.", "- Người mắc tăng huyết áp.")  # tiêu chí của NGƯỜI: vẫn đỏ
    assert T.tn_hl_07(H._ctx(tmp_path / "b", md2)).trang_thai == T.DO


@pytest.mark.parametrize("cau, mong", [
    # tổng quan: nguồn là chính các thử nghiệm được gộp — không phải chuẩn ngoài
    ("- Kết cục chính: nhập viện vì suy tim theo định nghĩa của từng thử nghiệm.", T.KAD),
    # thực hành tại chỗ — không phải chuẩn ngoài
    ("- Điều trị: người tham gia điều trị suy tim theo hướng dẫn tại phòng khám.", T.KAD),
    # chuẩn ngoài thật không nêu nguồn/phiên bản — vẫn đỏ
    ("- Đái tháo đường theo hướng dẫn của Bộ Y tế.", T.DO),
])
def test_tt_05_dan_chieu_khong_phai_chuan_ngoai(tmp_path, cau, mong):
    md = K.MD.replace("- Kiểm soát huyết áp theo ESC 2024 [2]: huyết áp phòng khám dưới 140/90 mmHg.\n" + K._BS, cau)
    k = T.tn_tt_05(K._ctx(tmp_path, md))
    assert k.trang_thai == mong, k.chi_tiet


@pytest.mark.parametrize("cau, mong", [
    ("- Ghi số người từ chối và lý do.", T.XANH),  # đếm tổng hợp — không định danh (cắt ngang, CI #463)
    ("- Ghi nhận họ tên và số điện thoại của người từ chối tham gia.", T.DO),  # thu định danh tường minh
    ("- Ghi nhận tuổi, giới của người từ chối tham gia.", T.CHUA_DO),  # chưa nêu dạng không định danh ⇒ ⚪
    ("- Ghi nhận tuổi, giới của người từ chối tham gia, không ghi họ tên.", T.XANH),
])
def test_dd_09_chi_do_khi_thu_dinh_danh_tuong_minh(tmp_path, cau, mong):
    md = K.MD.replace("- Ghi nhận tuổi, giới của người từ chối tham gia ở dạng tổng hợp, không định danh.", cau)
    assert md != K.MD
    k = T.tn_dd_09(K._ctx(tmp_path, md))
    assert k.trang_thai == mong, k.chi_tiet


# ───────────────────────────── ca thật CI #463 lượt 2 — kịch bản lao tiềm ẩn (cross_sectional_doi_chung)
_KN_LAO = "Nhiễm lao tiềm ẩn (QuantiFERON-TB Gold Plus dương tính)"
_CH_GOC = "Tỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?"


@pytest.mark.parametrize("cau_hoi, mong", [
    # câu hỏi gọi kết cục bằng chính định nghĩa vận hành trong ngoặc của ma trận ⇒ ĐÃ nêu kết cục
    ("Tỷ lệ người tiếp xúc gần có QuantiFERON-TB Gold Plus dương tính là bao nhiêu?", T.XANH),
    # kết cục KHÁC kết cục đã khoá ⇒ vẫn đỏ (căn cứ (b))
    ("Tỷ lệ người tiếp xúc gần có ho kéo dài trên hai tuần là bao nhiêu?", T.DO),
    # chỉ trùng MỘT PHẦN bí danh ⇒ không được coi là đã nêu (bí danh đòi đủ mọi từ)
    ("Tỷ lệ người tiếp xúc gần có xét nghiệm Gold dương tính là bao nhiêu?", T.DO),
])
def test_hl_02_bi_danh_trong_ngoac_la_ten_ket_cuc(tmp_path, cau_hoi, mong):
    mt = [dict(H._KHUNG_MT[0], khai_niem=_KN_LAO), H._KHUNG_MT[1]]
    k = T.tn_hl_02(H._ctx(tmp_path, H._MD.replace(_CH_GOC, cau_hoi), ma_tran=mt))
    assert k.trang_thai == mong, k.chi_tiet


def test_hl_02_ghi_chu_trong_ngoac_khong_thanh_xanh_gia(tmp_path):
    mt = [dict(H._KHUNG_MT[0], khai_niem="Thời gian đến gãy xương đầu tiên (kiểm duyệt khi tử vong/mất dấu)"),
          H._KHUNG_MT[1]]
    md = H._MD.replace(_CH_GOC, "Ở người từ 60 tuổi, dùng PPI có làm tăng tử vong khi mất dấu theo dõi không?")
    assert T.tn_hl_02(H._ctx(tmp_path, md, ma_tran=mt)).trang_thai == T.DO


@pytest.mark.parametrize("outcome, mong", [
    ("Tỷ lệ người tiếp xúc có kết quả QuantiFERON-TB Gold Plus dương tính", T.XANH),
    ("Tỷ lệ người tiếp xúc có ho kéo dài", T.DO),
])
def test_hl_12_bi_danh_trong_ngoac_la_ten_ket_cuc(tmp_path, outcome, mong):
    mt = [dict(H._KHUNG_MT[0], khai_niem=_KN_LAO), H._KHUNG_MT[1]]
    k = T.tn_hl_12(H._ctx(tmp_path, ma_tran=mt, muc19={"outcome": outcome, "measure": "theo quy trình nhà sản xuất"}))
    assert k.trang_thai == mong, k.chi_tiet


def test_bi_danh_chi_nhan_ngoac_tu_hai_tu_dac_trung():
    assert T._bi_danh_kc("Tỷ lệ hài lòng chung (hl_chung)") == []  # mã biến một từ ⇒ không phải bí danh
    assert T._bi_danh_kc(_KN_LAO) and all(len(t) >= 2 for t in T._bi_danh_kc(_KN_LAO))
