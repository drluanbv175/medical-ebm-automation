"""Ma trận 8 nguyên tắc — nhóm L, đợt 2c (01/12/2026): ô mà MỌI phép đo đều «—» (không áp dụng).

Đo sống 01/12/2026 sau đợt 2b: không còn ô nào thiếu phép đo, nhưng C1a còn 3 ô và BTM 3 ô chỉ có phép đo «—» — theo
luật `goi_y_o_trang` các ô này vẫn ⚪ «chưa có phép đo», không bao giờ xanh: Công cụ × Khách quan (TN-KQ-02 chỉ áp cho
trích tay), SAP × Đạo đức (TN-DD-08 chỉ áp cho can thiệp), Biến số × Trung thực (TN-TT-05 chỉ khi viện dẫn chuẩn ngoài),
Sai lệch × Đạo đức (TN-DD-09 chỉ khi thu thông tin người từ chối).

Nhóm L thêm phép đo áp được cho mọi thiết kế có người tham gia:
- TN-KQ-12 thu thập/đo chuẩn hoá (SPIRIT 2025 mục 25a; PRISMA-P 11c; Gilbert 1996);
- TN-DD-10 phân tích và dùng dữ liệu trong phạm vi Hội đồng Đạo đức chấp thuận (Helsinki 2024 §23; CIOMS 2016 HD 12);
- TN-TT-07 mỗi biến khai nguồn dữ liệu (STROBE 2007 mục 8; RECORD 2015 mục 7.1);
- TN-DD-09 mở rộng sang người/hồ sơ BỊ LOẠI (sơ đồ chọn chỉ đếm theo lý do, không định danh).

Bẫy đã gặp khi đo trên đề tài thật:
- BTM viết «trích hồ sơ», «người trích», «trích thử» (không có chữ «xuất/lục») — TN-KQ-02 từng chấm nhầm «không áp dụng»
  cho chính đề tài trích tay;
- «Thay đổi về biến số … được BÁO Hội đồng Đạo đức» là thông báo, không phải chấp thuận — không đạt TN-DD-10;
- «người không tham gia tuyển giữ phong bì» (nhân sự độc lập) không phải người bị loại — TN-DD-09 không được kích hoạt.

Luật chung §6.1: vắng cam kết ⇒ ⚪, không đỏ; đỏ chỉ khi vi phạm tường minh."""
from __future__ import annotations

import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_ma_tran_8nt_dot2b_20261201 as B  # noqa: E402

MD = B.MD


def _ctx(tmp_path: Path, md: str = MD, meta: dict | None = None) -> T.NguCanh:
    return B._ctx(tmp_path, md, meta)


@pytest.fixture(autouse=True)
def _sach():
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _k(f, tmp_path, md=MD, meta=None):
    T._DEM_KQ.clear()
    k = f(_ctx(tmp_path, md, meta))
    assert k is not None
    return k


def _them_vao(md: str, sau: str, dong: str) -> str:
    assert md.count(sau) == 1, sau
    return md.replace(sau, sau + "\n" + dong)


# ───────────────────────────────────────── TN-KQ-12 — thu thập chuẩn hoá
def test_kq_12_vang_bien_phap_chuan_hoa_la_chua_do_khong_do(tmp_path):
    k = _k(T.tn_kq_12, tmp_path / "a")
    assert k.trang_thai == T.CHUA_DO and "chưa nêu biện pháp chuẩn hoá" in k.chi_tiet[0]


@pytest.mark.parametrize("dong", [
    "Điều tra viên được tập huấn theo kịch bản thống nhất trước khi thu thập.",
    "Người bệnh tự điền phiếu tại khu vực chờ.",
    "Chủ nhiệm và người trích lại trích thử 10 hồ sơ trước hồ sơ chính thức.",
    "Máy đo huyết áp được hiệu chuẩn mỗi tháng.",
])
def test_kq_12_moi_cach_chuan_hoa_deu_xanh(tmp_path, dong):
    md = _them_vao(MD, "Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.", dong)
    assert _k(T.tn_kq_12, tmp_path, md).trang_thai == T.XANH


def test_kq_12_chi_doc_phan_thu_thap_khong_doc_tien_do(tmp_path):
    """«Tập huấn» ở tiến độ (lịch công việc) không chứng minh cách đo chuẩn hoá."""
    md = _them_vao(MD, "- 01/2027: hoàn thiện công cụ.", "- 01/2027: tập huấn điều tra viên.")
    assert _k(T.tn_kq_12, tmp_path, md).trang_thai == T.CHUA_DO


def test_kq_12_nhan_trong_khong_tinh(tmp_path):
    md = _them_vao(MD, "Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.",
                   "Tập huấn người thu thập: ………")
    assert _k(T.tn_kq_12, tmp_path, md).trang_thai == T.CHUA_DO


# ───────────────────────────────────────── TN-KQ-02 — nhận diện trích hồ sơ thủ công
def test_kq_02_trich_ho_so_khong_co_chu_xuat_van_ap_dung(tmp_path):
    md = _them_vao(MD, "Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.",
                   "Chủ nhiệm trích hồ sơ bệnh án theo phiếu.")
    k = _k(T.tn_kq_02, tmp_path / "a", md)
    assert k.trang_thai == T.DO  # trích tay mà không trích lại độc lập, không hệ số đồng thuận
    md2 = md.replace("Chủ nhiệm trích hồ sơ bệnh án theo phiếu.",
                     "Chủ nhiệm trích hồ sơ; người trích lại trích độc lập 10% hồ sơ, báo hệ số kappa.")
    assert _k(T.tn_kq_02, tmp_path / "b", md2).trang_thai == T.XANH


def test_kq_02_chi_chu_nguoi_trich_hoac_trich_thu_cung_la_trich_tay(tmp_path):
    """Cách BTM viết: «người trích», «trích thử» — không có cụm «trích (xuất) hồ sơ» liền nhau."""
    goc = MD.replace("khống chế bằng trích hồ sơ thay vì hỏi lại", "khống chế bằng đối chiếu sổ khám thay vì hỏi lại")
    assert _k(T.tn_kq_02, tmp_path / "goc", goc).trang_thai == T.KAD  # đối chứng: không có trích tay
    for i, dong in enumerate(["Người trích ghi dữ kiện vào phiếu theo từng lượt khám.",
                              "Trích thử 10 phiếu trước khi trích chính thức."]):
        md = _them_vao(goc, "Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.", dong)
        assert _k(T.tn_kq_02, tmp_path / str(i), md).trang_thai == T.DO, dong


# 02/12/2026 — «độc lập» chỉ tính khi nói về NGƯỜI; một luật đo dùng chung cho chốt và bộ sinh (CI #464: 11 kịch bản
# giả lập trích hồ sơ đỏ TN-KQ-02 vì nguồn không có người trích lại — bộ sinh nay viết phần thiếu)
_MD_TRICH = ("## CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU\n\n### 2.4. Biến số nghiên cứu\n\n{bien}\n\n"
             "### 2.5. Công cụ và kỹ thuật thu thập số liệu\n\n- Công cụ: trích hồ sơ bệnh án theo phiếu.\n{cc}\n")
_KHONG_TRICH = "### 2.5. Công cụ và kỹ thuật thu thập số liệu\n\n- Phỏng vấn trực tiếp theo bộ câu hỏi.\n"


def test_kq_02_bien_doc_lap_khong_phai_nguoi_trich_lai():
    """Bản cũ: «độc lập» trần ⇒ «Biến độc lập»/«liên quan độc lập» làm XANH GIẢ dù không có ai trích lại."""
    md = _MD_TRICH.format(bien="- Biến độc lập: tuổi, giới; yếu tố liên quan độc lập ước lượng bằng hồi quy.", cc="")
    assert T.thieu_trich_lai_ho_so(md) == ["trích lại/đánh giá độc lập", "hệ số đồng thuận"]


@pytest.mark.parametrize("cc", ["- Một người thứ hai trích lại 10% hồ sơ chọn ngẫu nhiên.",
                                "- Người đánh giá độc lập với chủ nhiệm đọc lại hồ sơ.",
                                "- Hai người trích hồ sơ một cách độc lập."])
def test_kq_02_nguoi_trich_lai_duoc_nhan(cc):
    assert T.thieu_trich_lai_ho_so(_MD_TRICH.format(bien="", cc=cc + " Báo hệ số kappa.")) == []


def test_kq_02_khong_trich_tay_la_khong_ap_dung():
    assert T.thieu_trich_lai_ho_so(_KHONG_TRICH) is None


def test_bo_sinh_trich_lai_doc_lap_viet_dung_phan_thieu():
    from types import SimpleNamespace

    n = SimpleNamespace(thiet_ke="cohort")
    md = _MD_TRICH.format(bien="", cc=SDC.DAU_TRICH_LAI)
    dong = SDC.trich_lai_doc_lap(n, md)
    assert dong == [SDC.TRICH_LAI_DAY_DU]
    assert T.thieu_trich_lai_ho_so(md.replace(SDC.DAU_TRICH_LAI, dong[0])) == []
    # nguồn đã có người trích lại, chỉ thiếu hệ số ⇒ chỉ viết câu hệ số (không chép trùng người trích lại)
    md2 = _MD_TRICH.format(bien="", cc="- Người thứ hai trích lại 10% hồ sơ.\n" + SDC.DAU_TRICH_LAI)
    dong2 = SDC.trich_lai_doc_lap(n, md2)
    assert dong2 == [SDC.TRICH_LAI_HE_SO]
    assert T.thieu_trich_lai_ho_so(md2.replace(SDC.DAU_TRICH_LAI, dong2[0])) == []
    # nguồn đủ · tổng quan hệ thống · không trích tay ⇒ không viết gì
    md3 = _MD_TRICH.format(bien="", cc="- Người thứ hai trích lại, báo hệ số kappa.\n" + SDC.DAU_TRICH_LAI)
    assert SDC.trich_lai_doc_lap(n, md3) == []
    assert SDC.trich_lai_doc_lap(SimpleNamespace(thiet_ke="sr_ma"), md) == []
    assert SDC.trich_lai_doc_lap(n, _KHONG_TRICH + SDC.DAU_TRICH_LAI) == []


def test_cau_trich_lai_khong_gay_dieu_kien_chon_mau_cum_k17():
    """02/12/2026 — giả lập cắt ngang đỏ K17 STROBE 12d sau bản vá TN-KQ-02: câu chèn có «ICC» làm điều kiện CUM tưởng
    đề tài chọn mẫu cụm. Câu độ tin cậy giữa người trích KHÔNG được kích điều kiện cụm, nhưng vẫn phải được K20 nhận
    là có hệ số đồng thuận."""
    import kiem_chuan_de_cuong_theo_muc as KC

    for cau in (SDC.TRICH_LAI_DAY_DU, SDC.TRICH_LAI_HE_SO):
        assert not KC.co_dieu_kien(KC.CUM, cau), cau
        assert T._DONG_THUAN_HS_RE.search(cau), cau


# ───────────────────────────────────────── TN-DD-10 — phạm vi Hội đồng Đạo đức chấp thuận
def test_dd_10_vang_cam_ket_la_chua_do(tmp_path):
    k = _k(T.tn_dd_10, tmp_path)
    assert k.trang_thai == T.CHUA_DO and "chưa cam kết" in k.chi_tiet[0]


def test_dd_10_cam_ket_cua_bo_sinh_la_xanh(tmp_path):
    md = _them_vao(MD, "Hồi quy logistic; khoảng tin cậy 95%.", SDC.CAM_KET_PHAM_VI_DUYET)
    assert _k(T.tn_dd_10, tmp_path, md).trang_thai == T.XANH


@pytest.mark.parametrize("dong", [
    # thông báo, không phải chấp thuận
    "Mọi thay đổi kế hoạch phân tích được báo Hội đồng Đạo đức trước khi áp dụng.",
    # sửa đổi riêng một chi tiết, không nêu phạm vi chung
    "Nếu không lập được khung mẫu thì nộp sửa đổi đề cương về cách chọn mẫu để Hội đồng Đạo đức chấp thuận.",
    # phạm vi chung nhưng không nói Hội đồng Đạo đức
    "Mọi sửa đổi đề cương được chủ nhiệm đề tài phê duyệt.",
])
def test_dd_10_cau_gan_dung_khong_du(tmp_path, dong):
    md = _them_vao(MD, "Hồi quy logistic; khoảng tin cậy 95%.", dong)
    assert _k(T.tn_dd_10, tmp_path, md).trang_thai == T.CHUA_DO


@pytest.mark.parametrize("ten_hoi_dong", ["Hội đồng Y đức Bệnh viện Quân y 175", "Hội đồng y đức", "Hội đồng Đạo đức"])
def test_dd_10_nhan_ten_chinh_thuc_hoi_dong_y_duc(tmp_path, ten_hoi_dong):
    # K21 01/12/2026: BVQY175 gọi hội đồng thẩm định đạo đức là «Hội đồng Y đức» (irb_name của C1a và BTM); đề cương
    # ghi đúng tên đơn vị không được bị đo ⚪ «chưa cam kết».
    dong = ("Dữ liệu chỉ được dùng cho các mục tiêu đã nêu trong đề cương; mọi sửa đổi đề cương hoặc kế hoạch "
            f"phân tích chỉ thực hiện sau khi {ten_hoi_dong} chấp thuận.")
    md = _them_vao(MD, "Hồi quy logistic; khoảng tin cậy 95%.", dong)
    assert _k(T.tn_dd_10, tmp_path, md).trang_thai == T.XANH, ten_hoi_dong


def test_dd_10_hoi_dong_khac_khong_thay_hoi_dong_dao_duc(tmp_path):
    # «Hội đồng khoa học» chấp thuận không phải hội đồng đạo đức — vẫn ⚪.
    dong = "Mọi sửa đổi đề cương chỉ thực hiện sau khi Hội đồng khoa học Bệnh viện chấp thuận."
    md = _them_vao(MD, "Hồi quy logistic; khoảng tin cậy 95%.", dong)
    assert _k(T.tn_dd_10, tmp_path, md).trang_thai == T.CHUA_DO


def test_dd_10_tong_quan_khong_co_nguoi_tham_gia_la_khong_ap_dung(tmp_path):
    assert _k(T.tn_dd_10, tmp_path, meta=B._meta("systematic_review")).trang_thai == T.KAD


# ───────────────────────────────────────── TN-TT-07 — mỗi biến khai nguồn dữ liệu
_BANG = """
| Biến | Loại biến | Nguồn |
|---|---|---|
| Tuổi | Định lượng | Phiếu |
| Huyết áp | Định lượng | {nguon} |
"""


def test_tt_07_khong_co_bang_bien_la_chua_do(tmp_path):
    k = _k(T.tn_tt_07, tmp_path)
    assert k.trang_thai == T.CHUA_DO and "không nhận diện được bảng biến số" in k.chi_tiet[0]


def test_tt_07_moi_bien_co_nguon_la_xanh_thieu_mot_la_chua_do(tmp_path):
    neo = "- Kiểm soát huyết áp theo ESC 2024 [2]: huyết áp phòng khám dưới 140/90 mmHg."
    k = _k(T.tn_tt_07, tmp_path / "a", _them_vao(MD, neo, _BANG.format(nguon="Hồ sơ")))
    assert k.trang_thai == T.XANH and "2 biến" in k.chi_tiet[0]
    k = _k(T.tn_tt_07, tmp_path / "b", _them_vao(MD, neo, _BANG.format(nguon="…")))
    assert k.trang_thai == T.CHUA_DO and "1/2" in k.chi_tiet[0]


def test_tt_07_bang_bien_khong_co_cot_nguon_la_chua_do(tmp_path):
    neo = "- Kiểm soát huyết áp theo ESC 2024 [2]: huyết áp phòng khám dưới 140/90 mmHg."
    bang = _BANG.format(nguon="Hồ sơ").replace("| Nguồn |", "| Ghi chú |")
    k = _k(T.tn_tt_07, tmp_path, _them_vao(MD, neo, bang))
    assert k.trang_thai == T.CHUA_DO and "không có cột nguồn" in k.chi_tiet[0]


# ───────────────────────────────────────── TN-DD-09 — người/hồ sơ bị loại
_TU_CHOI = "- Ghi nhận tuổi, giới của người từ chối tham gia ở dạng tổng hợp, không định danh.\n"


def test_dd_09_so_do_chon_dem_ho_so_bi_loai_la_xanh(tmp_path):
    md = MD.replace(_TU_CHOI, "- Sơ đồ chọn báo số hồ sơ bị loại theo từng lý do.\n")
    assert _k(T.tn_dd_09, tmp_path, md).trang_thai == T.XANH


def test_dd_09_ghi_ho_so_bi_loai_khong_tong_hop_la_chua_do(tmp_path):
    md = MD.replace(_TU_CHOI, "- Hồ sơ không đủ tiêu chuẩn được ghi lại kèm mã người bệnh.\n")
    assert _k(T.tn_dd_09, tmp_path, md).trang_thai == T.CHUA_DO


def test_dd_09_nhan_su_khong_tham_gia_tuyen_khong_kich_hoat(tmp_path):
    md = MD.replace(_TU_CHOI, "- Giấu phân bổ: phong bì do người không tham gia tuyển giữ.\n")
    assert _k(T.tn_dd_09, tmp_path, md).trang_thai == T.KAD


# ───────────────────────────────────────── Bộ sinh đề cương — cùng luật đo với K20
def _sinh(tmp_path: Path, tk: str) -> T.NguCanh:
    import test_sinh_de_cuong_nop_hoi_dong_20261116 as S

    d = S._de_tai(tmp_path, tk)
    with redirect_stdout(io.StringIO()):
        kq = SDC.sinh(d, S.MA, ghi=True)
    assert kq["ma"] == 0, kq.get("loi")
    T._DEM_KQ.clear()
    return T.NguCanh(d, S.MA)


@pytest.mark.parametrize("tk", ["cross_sectional", "cohort"])
def test_bo_sinh_mang_cam_ket_pham_vi_va_dem_khong_tham_gia(tmp_path, tk):
    ctx = _sinh(tmp_path, tk)
    assert ctx.md.count(SDC.CAM_KET_PHAM_VI_DUYET) == 1
    for f in (T.tn_dd_10, T.tn_dd_09, T.tn_kq_12, T.tn_tt_07):
        k = f(ctx)
        assert k.trang_thai == T.XANH, (f.__name__, k.chi_tiet)
    assert T.tn_kq_02(ctx).trang_thai != T.DO and SDC.DAU_TRICH_LAI not in ctx.md


def test_bo_sinh_khong_chep_trung_khi_nguon_da_cam_ket(tmp_path):
    """Thử nghiệm ngẫu nhiên đã khai «Mọi sửa đổi quan trọng … Hội đồng Đạo đức chấp thuận» ⇒ không thêm câu thứ hai."""
    ctx = _sinh(tmp_path, "rct")
    assert SDC.CAM_KET_PHAM_VI_DUYET not in ctx.md
    assert T.tn_dd_10(ctx).trang_thai == T.XANH


def test_bo_sinh_tong_quan_khong_them_cam_ket_nguoi_tham_gia(tmp_path):
    ctx = _sinh(tmp_path, "sr_ma")
    assert SDC.CAM_KET_PHAM_VI_DUYET not in ctx.md and "Sơ đồ chọn ghi số người" not in ctx.md


def test_dem_khong_tham_gia_tong_quan_rong_thiet_ke_khac_co_dong():
    from types import SimpleNamespace

    assert SDC.dem_khong_tham_gia(SimpleNamespace(thiet_ke="sr_ma"), "") == []
    dong = SDC.dem_khong_tham_gia(SimpleNamespace(thiet_ke="cross_sectional"), "")
    assert dong and "số người từ chối hoặc không đủ tiêu chuẩn" in dong[0] and "không định danh" in dong[0]


def test_dang_ky_phep_do_nhom_l():
    ma = {m for m, _ in T.PHEP_DO_MOI}
    assert {"TN-KQ-12", "TN-DD-10", "TN-TT-07"} <= ma
    assert T.VI_TRI_PHEP_DO_MOI["TN-KQ-12"] == ("congcu", "khach_quan")
    assert T.VI_TRI_PHEP_DO_MOI["TN-DD-10"] == ("sap", "dao_duc")
    assert T.VI_TRI_PHEP_DO_MOI["TN-TT-07"] == ("bienso", "trung_thuc")

