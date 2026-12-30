"""Ma trận 8 nguyên tắc — nhóm J, cột HỢP LỆ–TIN CẬY (01/12/2026, đợt 2).

Đo sống 01/12/2026: cột «hợp lệ và tin cậy» còn 14 phần chưa có phép đo trên cả C1a và BTM. Mỗi phép đo TN-HL-01..14
có ca DƯƠNG và ca ÂM trên fixture tự dựng, ngoại tuyến (đề cương/study_meta mẫu của bộ test ma trận gốc + ma trận
mục tiêu–biến, bộ biến REDCap, biến phái sinh, bản đăng ký mục 19 dựng tay). Chốt thêm các bẫy xanh giả đã gặp khi
soát trên đề tài thật: «phiếu đồng ý»/«hồ sơ đạo đức» không phải mô tả cách đo; «Hạn chế của nghiên cứu» không phải
biện pháp kiểm soát; chữ «khống chế» ở DÒNG KHÁC của bảng không che dòng sai lệch thiếu biện pháp; «ghi đầy đủ»/
«thiếu máu» không phải chỉ số dữ liệu thiếu. Phần vắng ⇒ None (không tạo kết quả)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import ma_tran_muc_tieu_bien as MT  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: E402

MA = G.MA
NT = "hop_le_tin_cay"

# Đề cương mẫu mở rộng: có đủ các phần mà nhóm J đo, mỗi phần ở trạng thái ĐẠT.
_MD = (
    G.DE_CUONG
    .replace("# ĐẶT VẤN ĐỀ",
             "# TÓM TẮT\n\nNghiên cứu cắt ngang dùng bộ câu hỏi tự điền và trích xuất thời gian chờ từ HIS.\n\n"
             "# CÂU HỎI NGHIÊN CỨU\n\nTỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?\n\n# ĐẶT VẤN ĐỀ")
    .replace("Thời gian chờ liên quan với hài lòng [1].",
             "Thời gian chờ liên quan với hài lòng [1]. Sự hài lòng của người bệnh được đo bằng bộ câu hỏi đã kiểm "
             "định [1].")
    .replace("Thang đo SERVQUAL được dùng rộng rãi [1].", "Sự hài lòng thường được đo bằng thang đo SERVQUAL [1].")
    .replace("## 2.5. Cỡ mẫu và phương pháp chọn mẫu",
             "## 2.2. Thiết kế nghiên cứu\n\nCắt ngang mô tả; số liệu thu bằng bộ câu hỏi tự điền và trích xuất từ "
             "HIS.\n\n## 2.5. Cỡ mẫu và phương pháp chọn mẫu")
    .replace("Bộ câu hỏi tự điền khuyết danh, đã chạy thử trên 30 người bệnh.",
             "Bộ câu hỏi tự điền khuyết danh, đã chạy thử trên 30 người bệnh. Bộ câu hỏi dựa trên thang đo của Bộ Y "
             "tế [1].")
    .replace("quyền từ chối hoặc rút khỏi nghiên cứu bất cứ lúc nào, không ảnh hưởng đến việc khám chữa bệnh.",
             "quyền từ chối hoặc rút khỏi nghiên cứu bất cứ lúc nào, không ảnh hưởng đến việc khám chữa bệnh. Người "
             "tham gia trả lời bộ câu hỏi tự điền; nhóm nghiên cứu trích xuất thời gian chờ từ HIS.")
    .replace("# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN",
             "## 2.8. Quản lý dữ liệu\n\nNhập liệu REDCap có kiểm định miền giá trị.\n\n"
             "## 2.9. Đăng ký nghiên cứu\n\nĐăng ký trước khi tuyển.\n\n"
             "# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN\n\n## 3.1. Đặc điểm đối tượng nghiên cứu\n\n"
             "| Đặc điểm | n (%) | Số thiếu, n (%) |\n|---|---|---|\n| Tuổi | | |\n\n"
             "Bảng 3.2. Hệ số Cronbach's alpha của từng lĩnh vực.")
    .replace("Thiết kế cắt ngang không xác lập nhân quả.",
             "Thiết kế cắt ngang không xác lập nhân quả.\n\n"
             "| Nguồn sai lệch | Biểu hiện | Biện pháp khống chế |\n|---|---|---|\n"
             "| Sai lệch nhớ lại | Quên chi tiết | Khảo sát ngay sau lượt khám, trong cùng ngày |\n"
             "| Sai lệch mong đợi xã hội | Trả lời thiên dương | Phiếu khuyết danh, người ngoài khoa phát phiếu |")
    .replace("Kinh phí tự túc của chủ nhiệm, không có nhà tài trợ.",
             "Kinh phí tự túc của chủ nhiệm, không có nhà tài trợ.\n\n## Tiến độ\n\n"
             "Tháng 1: khảo sát thử 30 phiếu và tập huấn điều tra viên.")
)

_KHUNG_MT = [
    {"muc_tieu": "MT1", "khai_niem": "Tỷ lệ hài lòng chung", "vai_tro": "ket_cuc_chinh", "bien": "hl_chung",
     "kieu": "nhi_phan", "cau_hoi": "G1", "cong_cu": "Bộ câu hỏi tự điền", "phan_tich_sap": "Tỷ lệ, KTC 95%",
     "ghi_chu": ""},
    {"muc_tieu": "MT2", "khai_niem": "Thời gian chờ khám", "vai_tro": "ket_cuc_phu", "bien": "tg_cho",
     "kieu": "lien_tuc", "cau_hoi": "HIS", "cong_cu": "Trích xuất HIS", "phan_tich_sap": "Trung vị",
     "ghi_chu": ""},
]
_BB_COT = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
           "Text Validation Type OR Show Slider Number", "Field Annotation", "Identifier?"]
_KHUNG_BB = [
    {"Variable / Field Name": "record_id", "Form Name": "f", "Field Type": "text", "Field Label": "Mã"},
    {"Variable / Field Name": "hl_chung", "Form Name": "f", "Field Type": "radio", "Field Label": "G1",
     "Choices, Calculations, OR Slider Labels": "0, Không | 1, Có", "Field Annotation": "Tên SPSS: HLChung"},
    {"Variable / Field Name": "tg_cho", "Form Name": "f", "Field Type": "text", "Field Label": "Thời gian chờ",
     "Text Validation Type OR Show Slider Number": "integer"},
]


@pytest.fixture(autouse=True)
def _sach():
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _ghi_csv(p: Path, cot: list[str], dong: list[dict]) -> None:
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot, lineterminator="\n")
        w.writeheader()
        for r in dong:
            w.writerow({c: r.get(c, "") for c in cot})


def _ctx(tmp_path: Path, md: str = _MD, *, ma_tran: list[dict] | None = None, bo_bien: list[dict] | None = None,
         phai_sinh: list[dict] | None = None, muc19: dict | None | bool = None, co_ma_tran: bool = True) -> T.NguCanh:
    ctx = G._ctx(tmp_path, md, G._meta())
    d = tmp_path / "exports" / MA
    if co_ma_tran:
        _ghi_csv(d / MT.TEP_MA_TRAN, list(MT.COT), ma_tran if ma_tran is not None else _KHUNG_MT)
        _ghi_csv(d / MT.TEP_BO_BIEN, _BB_COT, bo_bien if bo_bien is not None else _KHUNG_BB)
    if phai_sinh is not None:
        _ghi_csv(d / MT.TEP_PHAI_SINH, ["ten_bien", "cong_thuc", "kieu"], phai_sinh)
    if muc19 is not False:
        v = muc19 if muc19 is not None else {"outcome": "Tỷ lệ hài lòng chung (hl_chung)",
                                             "measure": "Câu G1, Likert 5 mức, hài lòng = mức 4–5"}
        (d / f"G2_REGISTRATION_DRAFT_{MA}.json").write_text(
            json.dumps({"items": [{"number": "19", "value": v}]}, ensure_ascii=False), encoding="utf-8",
            newline="\n")
    return ctx


def _tt(k):
    assert k is not None
    return k.trang_thai


def test_dang_ky_vi_tri_dung_mot_o_moi_phep_do():
    ma = {m for m, _ in T.PHEP_DO_MOI}
    for i in range(1, 15):
        m = f"TN-HL-{i:02d}"
        assert m in ma and T.VI_TRI_PHEP_DO_MOI[m][1] == NT and T.VI_TRI_PHEP_DO_MOI[m][0] in T.PHAN
    assert len({T.VI_TRI_PHEP_DO_MOI[f"TN-HL-{i:02d}"][0] for i in range(1, 15)}) == 14  # mỗi phần một ô


def test_fixture_dat_ca_14_phep_do(tmp_path, monkeypatch):
    monkeypatch.setattr(MT, "kiem", lambda *a, **k: {"trang_thai": MT.TRANG_THAI_DAT, "loi": []})
    ctx = _ctx(tmp_path)
    for i in range(1, 15):
        k = getattr(T, f"tn_hl_{i:02d}")(ctx)
        assert k is not None and k.trang_thai == T.XANH, (i, k and k.chi_tiet)
        assert k.nguyen_tac == NT and k.phan == T.VI_TRI_PHEP_DO_MOI[k.ma][0]


# ───────────────────────────────────────── TN-HL-01 — tập con luật hợp lệ của ma trận
@pytest.mark.parametrize("kq, mong", [
    ({"trang_thai": MT.TRANG_THAI_CHUA_DAT, "loi": [{"ma": "MT-06", "noi_dung": "biến không có"}]}, T.DO),
    ({"trang_thai": MT.TRANG_THAI_CHUA_DAT, "loi": [{"ma": "MT-04", "noi_dung": "luật khác"}]}, T.XANH),
    ({"trang_thai": MT.TRANG_THAI_KHONG_CO, "loi": [], "tom_tat": "chưa có ma trận"}, T.CHUA_DO),
])
def test_hl_01_loc_dung_luat(tmp_path, monkeypatch, kq, mong):
    monkeypatch.setattr(MT, "kiem", lambda *a, **k: kq)
    assert _tt(T.tn_hl_01(_ctx(tmp_path))) == mong


# ───────────────────────────────────────── TN-HL-02 — kết cục câu hỏi được vận hành hoá
def test_hl_02_thieu_cot_hoac_bien_khong_co_la_do(tmp_path):
    mt = [dict(_KHUNG_MT[0], cau_hoi=""), _KHUNG_MT[1]]
    assert _tt(T.tn_hl_02(_ctx(tmp_path / "a", ma_tran=mt))) == T.DO
    T._DEM_KQ.clear()
    mt = [dict(_KHUNG_MT[0], bien="hl_ma"), _KHUNG_MT[1]]
    k = T.tn_hl_02(_ctx(tmp_path / "b", ma_tran=mt))
    assert k.trang_thai == T.DO and "hl_ma" in k.chi_tiet[0]


def test_hl_02_cau_hoi_khong_neu_khai_niem_la_do(tmp_path):
    md = _MD.replace("Tỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?",
                     "Thời gian chờ khám trung bình là bao nhiêu?")
    k = T.tn_hl_02(_ctx(tmp_path, md))
    assert k.trang_thai == T.DO and "không nêu khái niệm" in k.chi_tiet[0]


def test_hl_02_khong_ket_cuc_chinh_la_do_va_chua_co_ma_tran_la_chua_do(tmp_path):
    assert _tt(T.tn_hl_02(_ctx(tmp_path / "a", ma_tran=[_KHUNG_MT[1]]))) == T.DO
    T._DEM_KQ.clear()
    assert _tt(T.tn_hl_02(_ctx(tmp_path / "b", co_ma_tran=False))) == T.CHUA_DO


def test_hl_02_vang_phan_cau_hoi_la_none(tmp_path):
    md = _MD.replace("# CÂU HỎI NGHIÊN CỨU\n\nTỷ lệ hài lòng chung của người bệnh ngoại trú là bao nhiêu?\n\n", "")
    assert T.tn_hl_02(_ctx(tmp_path, md)) is None


# ───────────────────────────────────────── TN-HL-03/06/11 — nêu đủ cách đo đã khai ở ma trận
@pytest.mark.parametrize("ham, cu, moi", [
    ("tn_hl_03", "bộ câu hỏi tự điền và trích xuất thời gian chờ từ HIS", "bộ câu hỏi tự điền"),
    ("tn_hl_06", "bộ câu hỏi tự điền và trích xuất từ HIS", "bộ câu hỏi tự điền"),
    ("tn_hl_11", "nhóm nghiên cứu trích xuất thời gian chờ từ HIS", "nhóm nghiên cứu ghi nhận thời gian chờ"),
])
def test_dung_cach_do_thieu_nguon_ho_so_la_do(tmp_path, ham, cu, moi):
    assert cu in _MD
    k = getattr(T, ham)(_ctx(tmp_path, _MD.replace(cu, moi)))
    assert k.trang_thai == T.DO and "trích hồ sơ/HIS" in k.chi_tiet[0]


@pytest.mark.parametrize("moi, mong", [
    # 01/12/2026 (lane giả lập dự báo): dòng «Nguồn số liệu» của bảng thông tin chung nêu hồ sơ là nêu cách đo
    ("bộ câu hỏi tự điền.\n\n| Nguồn số liệu | Hồ sơ và kết quả xét nghiệm |", T.XANH),
    ("bộ câu hỏi tự điền; đối chiếu giấy ra viện", T.XANH),
    # «hồ sơ» đứng một mình (hồ sơ đạo đức, hồ sơ đăng ký) không phải nguồn số liệu
    ("bộ câu hỏi tự điền; hồ sơ đạo đức nộp Hội đồng", T.DO),
])
def test_hl_03_nguon_so_lieu_ho_so(tmp_path, moi, mong):
    cu = "bộ câu hỏi tự điền và trích xuất thời gian chờ từ HIS."
    assert cu in _MD
    assert _tt(T.tn_hl_03(_ctx(tmp_path, _MD.replace(cu, moi)))) == mong


def test_hl_11_phieu_dong_y_va_ho_so_dao_duc_khong_phai_mo_ta_cach_do(tmp_path):
    md = _MD.replace("Người tham gia trả lời bộ câu hỏi tự điền; nhóm nghiên cứu trích xuất thời gian chờ từ HIS.",
                     "Hồ sơ đạo đức nộp Hội đồng; trích dẫn đầy đủ.")
    assert "ký phiếu đồng ý" in md
    k = T.tn_hl_11(_ctx(tmp_path, md))
    assert k.trang_thai == T.DO and "phiếu/bộ câu hỏi/phỏng vấn" in k.chi_tiet[0] and "trích hồ sơ/HIS" in k.chi_tiet[0]


def test_dung_cach_do_cot_cong_cu_khong_ro_la_chua_do(tmp_path):
    mt = [dict(r, cong_cu="Theo quy trình") for r in _KHUNG_MT]
    assert _tt(T.tn_hl_03(_ctx(tmp_path, ma_tran=mt))) == T.CHUA_DO


# ───────────────────────────────────────── TN-HL-04/05 — cách đo kết cục có nguồn
def test_hl_04_dat_van_de_noi_dung_khai_niem_co_nguon(tmp_path):
    # căn khái niệm: không đòi định nghĩa đo ở đặt vấn đề — câu có trích dẫn nói về «hài lòng» là đủ
    md = _MD.replace(" Sự hài lòng của người bệnh được đo bằng bộ câu hỏi đã kiểm định [1].", "")
    assert _tt(T.tn_hl_04(_ctx(tmp_path / "a", md))) == T.XANH
    T._DEM_KQ.clear()
    md = md.replace("Thời gian chờ liên quan với hài lòng [1].",
                    "Thời gian chờ khám còn dài [1]. Hài lòng của người bệnh là ưu tiên của bệnh viện.")
    k = T.tn_hl_04(_ctx(tmp_path / "b", md))
    # §6.1: không tìm thấy mệnh đề ⇒ ⚪ «chưa chứng minh được», KHÔNG xanh và không đỏ (vắng ≠ vi phạm tường minh)
    assert k.trang_thai == T.CHUA_DO and "chưa chứng minh được" in k.chi_tiet[0]
    assert "nói về khái niệm kết cục chính" in k.chi_tiet[0]


def test_hl_05_menh_de_co_nguon_nhung_khong_neu_cach_do_la_chua_do(tmp_path):
    md = _MD.replace("Sự hài lòng thường được đo bằng thang đo SERVQUAL [1].",
                     "Sự hài lòng của người bệnh còn thấp [1].")
    k = T.tn_hl_05(_ctx(tmp_path, md))
    assert k.trang_thai == T.CHUA_DO and "nêu cách đo/định nghĩa" in k.chi_tiet[0]


def test_hl_05_cach_do_khong_trich_dan_hoac_khong_dung_khai_niem_la_chua_do(tmp_path):
    md = _MD.replace("Sự hài lòng thường được đo bằng thang đo SERVQUAL [1].",
                     "Sự hài lòng thường được đo bằng thang đo SERVQUAL.")
    assert _tt(T.tn_hl_05(_ctx(tmp_path / "a", md))) == T.CHUA_DO
    T._DEM_KQ.clear()
    md = _MD.replace("Sự hài lòng thường được đo bằng thang đo SERVQUAL [1].",
                     "Chất lượng dịch vụ được đo bằng thang đo SERVQUAL [1].")
    assert _tt(T.tn_hl_05(_ctx(tmp_path / "b", md))) == T.CHUA_DO


# ───────────────────────────────────────── TN-HL-07 — tiêu chuẩn chọn/loại đo được
@pytest.mark.parametrize("dong, mong", [
    ("- Người mắc đái tháo đường.", T.DO),
    ("- Người bệnh đủ tuổi trưởng thành.", T.DO),
    ("- Người mắc đái tháo đường típ 2 (mã ICD-10 E11).", T.XANH),
])
def test_hl_07_tieu_chi(tmp_path, dong, mong):
    md = _MD.replace("- Suy giảm nhận thức.", dong)
    assert _tt(T.tn_hl_07(_ctx(tmp_path, md))) == mong


# ───────────────────────────────────────── TN-HL-08 — biến kết cục ràng buộc khi nhập
def test_hl_08_o_chu_tu_do_la_do(tmp_path):
    bb = [_KHUNG_BB[0], _KHUNG_BB[1], dict(_KHUNG_BB[2], **{"Text Validation Type OR Show Slider Number": ""})]
    k = T.tn_hl_08(_ctx(tmp_path, bo_bien=bb))
    assert k.trang_thai == T.DO and "tg_cho" in k.chi_tiet[0]


def test_hl_08_phai_sinh_can_cong_thuc(tmp_path):
    mt = [_KHUNG_MT[0], dict(_KHUNG_MT[1], bien="tg_cho_phut")]
    k = T.tn_hl_08(_ctx(tmp_path / "a", ma_tran=mt, phai_sinh=[{"ten_bien": "tg_cho_phut", "cong_thuc": ""}]))
    assert k.trang_thai == T.DO and "công thức" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    k = T.tn_hl_08(_ctx(tmp_path / "b", ma_tran=mt,
                        phai_sinh=[{"ten_bien": "tg_cho_phut", "cong_thuc": "gio_goi - gio_lay_so"}]))
    assert k.trang_thai == T.XANH


# ───────────────────────────────────────── TN-HL-09 — kết quả dự kiến báo chất lượng đo
def test_hl_09_sap_dinh_he_so_tin_cay_ma_khong_co_khung_bang_la_do(tmp_path):
    md = _MD.replace("Bảng 3.2. Hệ số Cronbach's alpha của từng lĩnh vực.", "Bảng 3.2. Tỷ lệ hài lòng (KTC 95%).")
    # bộ câu hỏi không phải thang đo và kế hoạch phân tích không định hệ số tin cậy ⇒ không đòi (không đỏ giả)
    assert _tt(T.tn_hl_09(_ctx(tmp_path / "a", md))) == T.XANH
    T._DEM_KQ.clear()
    md2 = md.replace("Hồi quy logistic thứ tự.", "Hồi quy logistic thứ tự; độ tin cậy thang đo bằng Cronbach's alpha.")
    k = T.tn_hl_09(_ctx(tmp_path / "b", md2))
    assert k.trang_thai == T.DO and "hệ số tin cậy của thang đo" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    mt = [dict(_KHUNG_MT[0], cong_cu="Thang đo Likert 5 mức tự điền"), _KHUNG_MT[1]]
    assert _tt(T.tn_hl_09(_ctx(tmp_path / "c", md, ma_tran=mt))) == T.DO  # cột công cụ nói thang đo


def test_hl_09_chu_thuong_ve_day_du_thieu_khong_phai_chi_so_du_lieu_thieu(tmp_path):
    md = _MD.replace("| Đặc điểm | n (%) | Số thiếu, n (%) |",
                     "| Đặc điểm | n (%) | Ghi chú |").replace("| Tuổi | | |",
                                                                 "| Thiếu máu | | Số lượng ghi đầy đủ khi kết thúc |")
    k = T.tn_hl_09(_ctx(tmp_path, md))
    # khung báo dữ liệu thiếu không do bước khoá nào cam kết ⇒ vắng là ⚪ (§6.1); hệ số tin cậy SAP đã định vẫn đỏ
    assert k.trang_thai == T.CHUA_DO and "dữ liệu thiếu theo biến" in k.chi_tiet[0]


# ───────────────────────────────────────── TN-HL-10 — sai lệch đo lường có biện pháp, đọc theo dòng
def test_hl_10_khop_chu_o_dong_khac_khong_che_dong_thieu_bien_phap(tmp_path):
    md = _MD.replace("| Khảo sát ngay sau lượt khám, trong cùng ngày |", "| — |")
    assert "Biện pháp khống chế" in md  # chữ «khống chế» vẫn ở tiêu đề bảng
    k = T.tn_hl_10(_ctx(tmp_path, md))
    assert k.trang_thai == T.DO and "Sai lệch nhớ lại" in k.chi_tiet[0]


@pytest.mark.parametrize("van, mong", [
    ("Sai lệch nhớ lại có thể xảy ra; khảo sát trong ngày để giảm thiểu.", T.XANH),
    ("Sai lệch nhớ lại là một hạn chế của nghiên cứu.", T.DO),  # «hạn chế» danh từ ≠ biện pháp
    ("Thiết kế cắt ngang không xác lập nhân quả.", T.CHUA_DO),  # chưa nhận diện sai lệch đo lường nào ⇒ ⚪ (§6.1)
])
def test_hl_10_van_xuoi(tmp_path, van, mong):
    md = _MD.replace(_MD[_MD.index("| Nguồn sai lệch"):_MD.index("phát phiếu |") + len("phát phiếu |")], van)
    assert _tt(T.tn_hl_10(_ctx(tmp_path, md))) == mong


def test_hl_10_tieu_de_dinh_lien_doan_van_khong_tinh_la_bien_phap(tmp_path):
    """01/12/2026: tiêu đề «Sai số và biện pháp khống chế» dính liền đoạn văn (không dòng trống) từng làm chữ «khống
    chế» của TIÊU ĐỀ tính là biện pháp của đoạn."""
    van = "Sai lệch nhớ lại có thể xảy ra."
    md = _MD.replace(_MD[_MD.index("| Nguồn sai lệch"):_MD.index("phát phiếu |") + len("phát phiếu |")],
                     "### Sai số và biện pháp khống chế\n" + van)
    k = T.tn_hl_10(_ctx(tmp_path / "a", md))
    assert k.trang_thai == T.DO and k.chi_tiet == [f"«{van}» không có biện pháp kiểm soát"]
    T._DEM_KQ.clear()
    md = md.replace(van, "Sai lệch nhớ lại có thể xảy ra; khảo sát trong ngày để giảm thiểu.")
    assert _tt(T.tn_hl_10(_ctx(tmp_path / "b", md))) == T.XANH


def test_hl_10_bang_khong_co_cot_bien_phap_doc_chinh_dong(tmp_path):
    md = _MD.replace("| Nguồn sai lệch | Biểu hiện | Biện pháp khống chế |", "| Nguồn sai lệch | Biểu hiện | Ghi chú |")
    k = T.tn_hl_10(_ctx(tmp_path, md))
    assert k.trang_thai == T.DO  # hai dòng không tự nêu biện pháp
    assert {"Sai lệch nhớ lại", "Sai lệch mong đợi xã hội"} <= {x.split("»")[0].lstrip("«") for x in k.chi_tiet}


# ───────────────────────────────────────── TN-HL-12 — đăng ký mục 19
# 01/12/2026: bản đăng ký công khai gọi kết cục bằng TÊN KHÁI NIỆM («Tỷ lệ hài lòng chung»), không bằng mã biến — khớp
# khái niệm là đúng; khái niệm KHÁC (thời gian chờ) vẫn đỏ (lane PLS-SEM: «Tuân thủ điều trị thuốc hạ áp» bị đỏ giả).
@pytest.mark.parametrize("muc19, mong, chu", [
    ({"outcome": "Thời gian chờ khám", "measure": "phút"}, T.DO, "không nêu kết cục chính"),
    ({"outcome": "Tỷ lệ hài lòng chung", "measure": "Likert"}, T.XANH, ""),
    ({"outcome": "HLChung (hài lòng chung)", "measure": "Likert"}, T.XANH, ""),  # tên SPSS cũng nhận
    ({"outcome": "hl_chung"}, T.CHUA_DO, "measure"),  # vắng mô tả cách đo ⇒ ⚪ (§6.1)
    ({"outcome": "Thời gian chờ khám"}, T.DO, "measure"),  # kết cục KHÁC đã khoá ⇒ đỏ, kèm cả vắng measure
])
def test_hl_12(tmp_path, muc19, mong, chu):
    k = T.tn_hl_12(_ctx(tmp_path, muc19=muc19))
    assert k.trang_thai == mong and chu in " ".join(k.chi_tiet)


def test_hl_12_chua_co_muc_19_la_chua_do_va_vang_phan_la_none(tmp_path):
    assert _tt(T.tn_hl_12(_ctx(tmp_path / "a", muc19=False))) == T.CHUA_DO
    T._DEM_KQ.clear()
    md = _MD.replace("## 2.9. Đăng ký nghiên cứu\n\nĐăng ký trước khi tuyển.\n\n", "")
    assert T.tn_hl_12(_ctx(tmp_path / "b", md)) is None


# ───────────────────────────────────────── TN-HL-13 — thử công cụ/tập huấn trước thu thập
def test_hl_13_chuan_hoa_du_lieu_khong_phai_thu_cong_cu(tmp_path):
    md = _MD.replace("Tháng 1: khảo sát thử 30 phiếu và tập huấn điều tra viên.", "Tháng 6: chuẩn hoá dữ liệu.")
    assert _tt(T.tn_hl_13(_ctx(tmp_path / "a", md))) == T.CHUA_DO  # vắng bước thử ⇒ ⚪ (§6.1), không xanh
    T._DEM_KQ.clear()
    md = _MD.replace("Tháng 1: khảo sát thử 30 phiếu và tập huấn điều tra viên.",
                     "Tháng 1: chuẩn hoá người trích hồ sơ trên 10 bệnh án.")
    k = T.tn_hl_13(_ctx(tmp_path / "b", md))
    assert k.trang_thai == T.XANH and "chuẩn hoá người trích" in k.chi_tiet[0]


# ───────────────────────────────────────── TN-HL-14 — nguồn đo lường tra được trong danh mục
def test_hl_14_trich_muc_khong_co_hoac_khong_dinh_vi_la_do(tmp_path):
    md = _MD.replace("thang đo của Bộ Y tế [1].", "thang đo của Bộ Y tế [2].")
    k = T.tn_hl_14(_ctx(tmp_path / "a", md))
    assert k.trang_thai == T.DO and "không có mục 2" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    md = md.replace("1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.",
                    "1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.\n2. Tác giả B. Sách hướng dẫn. 2020.")
    k = T.tn_hl_14(_ctx(tmp_path / "b", md))
    assert k.trang_thai == T.DO and "không có định vị" in k.chi_tiet[0]


def test_hl_14_bo_cau_hoi_chua_dan_nguon_la_chua_do(tmp_path):
    md = _MD.replace(" Bộ câu hỏi dựa trên thang đo của Bộ Y tế [1].", "")
    k = T.tn_hl_14(_ctx(tmp_path, md))
    assert k.trang_thai == T.CHUA_DO and "chưa dẫn nguồn" in k.chi_tiet[0]  # vắng ⇒ ⚪ (§6.1)


# ───────────────────────────────────────── chung — ma trận vắng ⇒ không bao giờ xanh
@pytest.mark.parametrize("ham", ["tn_hl_02", "tn_hl_03", "tn_hl_04", "tn_hl_05", "tn_hl_06", "tn_hl_08", "tn_hl_09",
                                 "tn_hl_11", "tn_hl_12"])
def test_chua_co_ma_tran_la_chua_do(tmp_path, ham):
    assert _tt(getattr(T, ham)(_ctx(tmp_path, co_ma_tran=False))) == T.CHUA_DO


# ───────────────────────────────────────── phân loại cách đo, thiết kế
def test_cach_do_chi_tu_dong_duoc_do_va_phieu_tran_khong_phai_bo_cau_hoi():
    dong = [{"vai_tro": "hiep_bien", "cong_cu": "Bộ câu hỏi tự điền"},  # hiệp biến không quyết định cách đo
            {"vai_tro": "ket_cuc_chinh", "cong_cu": "đo huyết áp"},
            {"vai_tro": "phoi_nhiem", "cong_cu": "Phiếu thu thập số liệu"}]  # «phiếu» trần = CRF
    assert T._cach_do_ma_tran(dong) == {"xet_nghiem": "xét nghiệm/đo lâm sàng"}
    assert set(T._cach_do_ma_tran([{"vai_tro": "ket_cuc_phu", "cong_cu": "Phiếu khảo sát người bệnh"}])) == {"khao_sat"}


@pytest.mark.parametrize("ham", ["tn_hl_05", "tn_hl_08", "tn_hl_09", "tn_hl_12", "tn_hl_14"])
@pytest.mark.parametrize("tk", ["qualitative", "sr_ma"])
def test_thiet_ke_khong_dinh_luong_la_chua_do_co_ly_do(tmp_path, monkeypatch, ham, tk):
    meta = G._meta(G1__design=tk)
    ctx = G._ctx(tmp_path, _MD, meta)
    d = tmp_path / "exports" / MA
    _ghi_csv(d / MT.TEP_MA_TRAN, list(MT.COT), _KHUNG_MT)
    _ghi_csv(d / MT.TEP_BO_BIEN, _BB_COT, _KHUNG_BB)
    k = getattr(T, ham)(ctx)
    assert k.trang_thai == T.CHUA_DO and "chưa xây" in k.chi_tiet[0]


def test_hl_11_tong_quan_he_thong_khong_co_nguoi_tham_gia(tmp_path):
    ctx = G._ctx(tmp_path, _MD, G._meta(G1__design="sr_ma"))
    d = tmp_path / "exports" / MA
    _ghi_csv(d / MT.TEP_MA_TRAN, list(MT.COT), _KHUNG_MT)
    _ghi_csv(d / MT.TEP_BO_BIEN, _BB_COT, _KHUNG_BB)
    k = T.tn_hl_11(ctx)
    assert k.trang_thai == T.CHUA_DO and "systematic_review" in k.chi_tiet[0]


def test_hl_14_nguong_so_co_trich_dan_la_dinh_nghia_do(tmp_path):
    md = _MD.replace(" Bộ câu hỏi dựa trên thang đo của Bộ Y tế [1].", "").replace(
        "## 2.5. Cỡ mẫu",
        "## 2.4. Biến số nghiên cứu\n\n- Kết cục chính: hài lòng khi điểm G1 ≥ 4 [1].\n\n## 2.5. Cỡ mẫu")
    assert _tt(T.tn_hl_14(_ctx(tmp_path, md))) == T.XANH


# ───────────────────────────────────────── bộ sinh đề cương: khoảng trống tìm được khi dựng nhóm J
def test_bo_sinh_neu_nguon_so_lieu_thu_cong_cu_va_so_thieu(tmp_path):
    import test_sinh_de_cuong_nop_hoi_dong_20261116 as TS

    for tk in ("rct", "diagnostic"):
        (tmp_path / tk).mkdir()
        d = TS._de_tai(tmp_path / tk, tk)
        assert TS.SDC.sinh(d, TS.MA, ghi=True)["ma"] == 0
        van = (d / f"DE_CUONG_NOP_HOI_DONG_{TS.MA}.md").read_text(encoding="utf-8")
        assert "| Nguồn số liệu | Đo huyết áp; danh sách ngẫu nhiên |" in van  # thông tin chung (tóm tắt)
        assert "Nguồn số liệu của các biến được đo: đo huyết áp" in van  # thiết kế
        assert "- Thông tin thu thập về người tham gia: " in van  # đạo đức
        assert "đúng như mô tả trong bản thông tin" not in van  # chưa so với ICF thì không tự nhận (30/12/2026)
        assert "- Trước thu thập chính thức (thử nghiệm công cụ): Thử quy trình đo huyết áp" in van  # tiến độ
        dong_nen = next(x for x in van.split("\n") if x.startswith("| Đặc điểm |"))
        assert dong_nen.rstrip().endswith("| Số thiếu, n (%) |"), dong_nen  # CONSORT 15 / STARD 20


# ───────── 01/12/2026 (đợt 2c): soát mã đợt 2 trên lane PLS-SEM và C1a — phép đo không đỏ giả, khung bảng đo lường
def test_hl_10_mong_muon_xa_hoi_khi_tu_khai_la_sai_lech_thong_tin(tmp_path):
    md = _MD.replace("| Sai lệch nhớ lại | Quên chi tiết | Khảo sát ngay sau lượt khám, trong cùng ngày |\n", "")
    md = md.replace("Sai lệch mong đợi xã hội", "Sai lệch mong muốn xã hội khi tự khai")
    assert _tt(T.tn_hl_10(_ctx(tmp_path / "a", md))) == T.XANH
    T._DEM_KQ.clear()
    k = T.tn_hl_10(_ctx(tmp_path / "b", md.replace("| Phiếu khuyết danh, người ngoài khoa phát phiếu |", "| — |")))
    assert k.trang_thai == T.DO and "mong muốn xã hội" in k.chi_tiet[0]


@pytest.mark.parametrize("dong, mong", [("- Đang mang thai.", T.DO),
                                        ("- Đang mang thai (người bệnh tự khai).", T.XANH)])
def test_hl_07_tinh_trang_tu_khai_la_co_cach_xac_dinh(tmp_path, dong, mong):
    assert _tt(T.tn_hl_07(_ctx(tmp_path, _MD.replace("- Suy giảm nhận thức.", dong)))) == mong


def test_cach_do_yeu_to_va_thang_nhieu_cau_la_khao_sat():
    assert set(T._cach_do_ma_tran([{"vai_tro": "yeu_to", "cong_cu": "phỏng vấn bộ câu hỏi"}])) == {"khao_sat"}
    assert set(T._cach_do_ma_tran([{"vai_tro": "ket_cuc_chinh", "cong_cu": "thang tuân thủ 3 câu"}])) == {"khao_sat"}
    assert T._cach_do_ma_tran([{"vai_tro": "ket_cuc_chinh", "cong_cu": "thang điểm lâm sàng"}]) == {}


def test_hl_14_chi_ho_so_khong_cong_cu_la_khong_ap_dung_chuan_ngoai_khong_nguon_la_do(tmp_path):
    md = _MD.replace(" Bộ câu hỏi dựa trên thang đo của Bộ Y tế [1].", "")
    mt = [dict(_KHUNG_MT[0], cong_cu="Trích xuất HIS"), _KHUNG_MT[1]]
    k = T.tn_hl_14(_ctx(tmp_path / "a", md, ma_tran=mt))
    assert k.trang_thai == T.KAD and "trích hồ sơ" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    md2 = md.replace("## 2.5. Cỡ mẫu", "## 2.4. Biến số nghiên cứu\n\n- Kết cục chính: suy thận theo tiêu chuẩn "
                                       "KDIGO.\n\n## 2.5. Cỡ mẫu")
    k = T.tn_hl_14(_ctx(tmp_path / "b", md2, ma_tran=mt))
    assert k.trang_thai == T.DO and "KDIGO" in k.chi_tiet[0]  # chuẩn ngoài không phiên bản, không nguồn ⇒ đỏ
    T._DEM_KQ.clear()
    # có tên + năm phiên bản hoặc PMID tại chỗ ⇒ tra được, chỉ chưa thành mục đánh số ⇒ ⚪ (CI #463: đỏ giả «không dẫn
    # nguồn» với «… theo hướng dẫn ACC/AHA 2017 (Whelton 2018, PMID 29133356)»)
    for cau in ("suy thận theo tiêu chuẩn KDIGO 2024.",
                "đích huyết áp < 130 mmHg theo hướng dẫn ACC/AHA 2017 (Whelton 2018, PMID 29133356).",
                "đích huyết áp < 130 mmHg theo hướng dẫn hiện hành (PMID 29133356).",  # chỉ PMID, không tên–năm
                "đích huyết áp < 130 mmHg theo hướng dẫn hiện hành (doi: 10.1161/HYP.0000000000000065)."):
        md3 = md.replace("## 2.5. Cỡ mẫu", f"## 2.4. Biến số nghiên cứu\n\n- Kết cục chính: {cau}\n\n## 2.5. Cỡ mẫu")
        k = T.tn_hl_14(_ctx(tmp_path / f"b{len(cau)}", md3, ma_tran=mt))
        assert k.trang_thai == T.CHUA_DO and "định vị tại chỗ" in k.chi_tiet[0], cau
        T._DEM_KQ.clear()
    T._DEM_KQ.clear()
    mt3 = [dict(r, cong_cu="") for r in _KHUNG_MT]  # cột công cụ trống: chưa biết có công cụ cần nguồn hay không
    k = T.tn_hl_14(_ctx(tmp_path / "c", md, ma_tran=mt3))
    assert k.trang_thai == T.CHUA_DO and "không cho biết cách đo" in k.chi_tiet[0]


import khung_bieu_bang as KBB  # noqa: E402

_TIN_CAY = [{"id": "MO_tin_cay", "vai": "mo_ta", "tham_so": {"loai_bo_sung": "tin_cay", "cau_hinh": {
    "thang": {"A": ["a1", "a2", "a3"], "E": ["e1", "e2"], "G": ["g1", "g2", "g3"]},
    "cap_spearman": {"E": ["e1", "e2"]}, "omega": ["G"]}}}]


def test_khung_do_luong_tu_dac_ta_sap_tin_cay_va_cfa():
    mt = [{"muc_tieu": "1", "khai_niem": "mức độ hài lòng lĩnh vực A — khả năng tiếp cận", "vai_tro": "mo_ta",
           "bien": "A_Mean"}]
    ngu = KBB.NguCanh("cross_sectional", ["Xác định tỷ lệ hài lòng"], {}, mt, _TIN_CAY, 300, tin_cay=_TIN_CAY,
                      nhan_to=True)
    kh = KBB._khung_do_luong(ngu)
    assert [k.ten for k in kh] == ["Độ tin cậy nhất quán nội tại của các thang đo trong mẫu nghiên cứu",
                                   "Chỉ số phù hợp của mô hình phân tích nhân tố khẳng định"]
    b = kh[0]
    assert b.cot[-1].startswith("McDonald") and [d[0] for d in b.dong] == [
        "Lĩnh vực A — khả năng tiếp cận", "Phần E của phiếu", "Phần G của phiếu"]
    assert [d[1] for d in b.dong] == ["3", "2", "3"] and b.dong[0][-1] == "—" and b.dong[2][-1] != "—"
    assert any("Spearman" in g for g in b.ghi_chu) and any(g.startswith("—:") for g in b.ghi_chu)
    assert any("CFI: chỉ số phù hợp so sánh" in g for g in kh[1].ghi_chu)
    # không có đặc tả SAP ⇒ không có bảng (bộ sinh không bịa phân tích SAP không lập)
    assert KBB._khung_do_luong(KBB.NguCanh("cross_sectional", [], {}, [], [], 300)) == []


def test_dung_khung_dat_muc_dac_tinh_do_luong_sau_dac_diem():
    ngu = KBB.NguCanh("cross_sectional", ["Xác định tỷ lệ hài lòng"], {}, [], _TIN_CAY, 300, tin_cay=_TIN_CAY)
    td = [m.tieu_de for m in KBB.dung_khung(ngu)]
    assert td[1] == "Đặc tính đo lường của bộ câu hỏi trong mẫu nghiên cứu"
    assert "Đặc tính đo lường của bộ câu hỏi trong mẫu nghiên cứu" not in [
        m.tieu_de for m in KBB.dung_khung(KBB.NguCanh("cross_sectional", ["Xác định tỷ lệ"], {}, [], [], 300))]


_PLS = {"cau_truc": [{"ma": "GT", "ten": "giao tiếp", "muc": ["gt_1", "gt_2"], "mode": "A"},
                     {"ma": "HB", "ten": "hiểu biết", "muc": ["hb_1", "hb_2"], "mode": "B"},
                     {"ma": "TT", "ten": "tuân thủ", "muc": ["tt_1", "tt_2"], "mode": "A"}],
        "duong_dan": [["GT", "TT"], ["HB", "TT"]]}


def test_khung_pls_theo_hair_2019_co_uoc_luong_tho():
    ngu = KBB.NguCanh("cross_sectional", ["Phân tích ảnh hưởng"], {}, [], [], 300, pls=_PLS)
    kh = KBB._khung_pls(ngu, 1, "Phân tích ảnh hưởng")
    assert len(kh) == 4 and "HTMT" in kh[1].ten and "cấu tạo" in kh[2].ten and kh[3].ten.startswith("Mô hình cấu trúc")
    assert [d[0] for d in kh[0].dong] == ["Giao tiếp", "", "Tuân thủ", ""] and kh[0].cot[3:] == [
        "Cronbach α", "ρA", "ρC", "AVE"]
    assert any("HTMT: tỷ số tương quan" in g for g in kh[1].ghi_chu)
    assert kh[3].cot[1] == "Tương quan thô (r)" and [d[0] for d in kh[3].dong] == [
        "Giao tiếp → Tuân thủ", "Hiểu biết → Tuân thủ", "R² của Tuân thủ"]
    assert KBB._la_muc_tieu_pls(ngu, [], [{"tham_so": {"pls_sem": "pls_pm"}}])
    assert KBB._la_muc_tieu_pls(ngu, [{"phan_tich_sap": "SAP §4 mô hình đo lường PLS-SEM"}], [])
    assert not KBB._la_muc_tieu_pls(ngu, [{"phan_tich_sap": "Tỷ lệ"}], [])
    assert not KBB._la_muc_tieu_pls(KBB.NguCanh("cross_sectional", [], {}, [], [], 300), [],
                                    [{"tham_so": {"pls_sem": "pls_pm"}}])


def test_nap_ngu_canh_doc_dac_ta_sap_va_khoi_pls_g1(tmp_path):
    efa = {"id": "MO_efa_cfa", "vai": "mo_ta", "tham_so": {"phan_tich_nhan_to": "efa_cfa"}}
    (tmp_path / "G6_DAC_TA_SAP.json").write_text(json.dumps({"phan_tich": _TIN_CAY + [efa]}, ensure_ascii=False),
                                                 encoding="utf-8", newline="\n")
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {
        "design": "cross_sectional", "objectives": ["Phân tích ảnh hưởng"], "pls_sem": _PLS}}}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    ngu = KBB.nap_ngu_canh(tmp_path, "zz", tu_dien=[], ma_tran=[])
    assert [p["id"] for p in ngu.tin_cay] == ["MO_tin_cay"] and ngu.nhan_to and ngu.pls == _PLS
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {
        "design": "cohort", "pls_sem": _PLS}}}), encoding="utf-8", newline="\n")
    assert KBB.nap_ngu_canh(tmp_path, "zz", tu_dien=[], ma_tran=[]).pls is None  # PLS-SEM chỉ ở cắt ngang phân tích
