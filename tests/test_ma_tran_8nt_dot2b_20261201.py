"""Ma trận 8 nguyên tắc — nhóm K, đợt 2b phủ ô còn trống (01/12/2026).

Đo sống 01/12/2026 sau đợt 2: C1a còn 22 ô, BTM còn 24 ô KHÔNG có phép đo; đề cương sinh mẫu còn ô dự kiến kết quả ×
tái lập và sai lệch × trung thực. Mỗi phép đo nhóm K có ca ĐẠT và ca ĐỎ/⚪ trên đề cương mẫu tự dựng, ngoại tuyến.
Luật chung theo tiền lệ TN-DD-07: cam kết VẮNG ⇒ ⚪ «chưa chứng minh được»; ĐỎ chỉ khi có vi phạm tường minh (mâu
thuẫn với dữ kiện đã chốt ở G0/G1/G3, thiếu yếu tố bắt buộc, khẳng định không được nguồn ủng hộ).

Chốt thêm các bẫy đã gặp khi soát trên đề tài thật và đề cương sinh:
- «theo định nghĩa trên» là dẫn chiếu NỘI BỘ, không phải chuẩn ngoài thiếu nguồn (C1a, đỏ giả);
- tên chuẩn trần «theo KDIGO» khi phần có HAI phiên bản (KDIGO 2022 và 2024) là mơ hồ — đỏ thật (BTM);
- câu «không kiểm định giả thuyết» trái với G3 «superiority» + H1 ở G0 ⇒ ⚪ có lý do, không đoán đỏ;
- dòng «Nhãn: ………» không phải lời khai; dòng nhãn mở đầu danh sách («**Tiêu chuẩn lựa chọn:**») thì giữ;
- «lợi ích … khoa» không phải giá trị xã hội."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import cap_trich_dan as KN  # noqa: E402 — TN-KQ-10 đọc sổ qua phần thuần
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: E402

MA = G.MA
CAU_HOI = "Tỷ lệ kiểm soát huyết áp ở người bệnh tăng huyết áp điều trị ngoại trú là bao nhiêu?"

# Đề cương mẫu cắt ngang phân tích: mọi phần nhóm K đo đều ở trạng thái ĐẠT.
MD = f"""# ĐỀ CƯƠNG NGHIÊN CỨU

| Mục | Nội dung |
|---|---|
| Thiết kế | Nghiên cứu cắt ngang mô tả có phân tích |
| Phiên bản đề cương | 1.0 |

# ĐẶT VẤN ĐỀ

Tăng huyết áp kiểm soát kém còn phổ biến [1].

# MỤC TIÊU NGHIÊN CỨU

1. Xác định tỷ lệ kiểm soát huyết áp.

## 2.2. Câu hỏi nghiên cứu

{CAU_HOI}

## 2.3. Giả thuyết nghiên cứu

- Giả thuyết không (H0): tỷ lệ kiểm soát không khác giữa hai nhóm tuổi.
- Giả thuyết đối (H1): tỷ lệ kiểm soát khác giữa hai nhóm tuổi.

# ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU

## 4.1. Thiết kế nghiên cứu

Cắt ngang. Địa điểm: Phòng khám Nội, Bệnh viện X. Thời gian nghiên cứu: 01/2027 – 06/2027.

## 4.3. Đối tượng nghiên cứu

**Tiêu chuẩn lựa chọn:**
- Người bệnh từ đủ 18 tuổi được chẩn đoán tăng huyết áp.

Tiêu chuẩn loại trừ: phụ nữ có thai.

Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.

## 4.6. Biến số và chỉ số nghiên cứu

- Kiểm soát huyết áp theo ESC 2024 [2]: huyết áp phòng khám dưới 140/90 mmHg.
- Nhóm eGFR theo KDIGO 2024 (G1–G5); albumin niệu theo KDIGO (A1–A3).

## 4.9. Sai số và biện pháp khống chế sai số

- Sai lệch chọn lựa: khống chế bằng chọn mẫu hệ thống; có thể làm ước lượng thấp hơn thực tế nếu người bệnh nặng
  bỏ khám.
- Sai lệch nhớ lại: khống chế bằng trích hồ sơ thay vì hỏi lại.
- Ghi nhận tuổi, giới của người từ chối tham gia ở dạng tổng hợp, không định danh.

## 4.10. Xử lý và phân tích số liệu

Hồi quy logistic; khoảng tin cậy 95%.

## 4.11. Đạo đức trong nghiên cứu

Đề cương trình Hội đồng Đạo đức Bệnh viện X xét duyệt. Người tham gia ký phiếu đồng ý tham gia (Phụ lục B).

- Giá trị khoa học và xã hội: kết quả góp phần cải tiến quy trình theo dõi tăng huyết áp ngoại trú.

# DỰ KIẾN KẾT QUẢ

**Bảng 3.1. Đặc điểm đối tượng nghiên cứu**

| Đặc điểm | n (%) |
|---|---|
| Tuổi | … |

*Ghi chú:* Chữ viết tắt — TB: trung bình.

**Bảng 3.2. Tỷ lệ kiểm soát huyết áp**

| Nhóm | Tỷ lệ (KTC 95%) |
|---|---|
| Chung | … |

*Ghi chú:* Tỷ lệ = số người đạt / tổng số người.

# KẾ HOẠCH THỰC HIỆN

## 6.2. Tiến độ thực hiện

- 01/2027: hoàn thiện công cụ.
- 02–04/2027: thu thập số liệu.
- 05/2027: phân tích và viết báo cáo.

Chỉ bắt đầu thu thập số liệu sau khi Hội đồng Đạo đức phê duyệt.

## 6.4. Kế hoạch quản lý dữ liệu

- Làm sạch số liệu: mọi truy vấn được ghi vào nhật ký truy vấn; chỉ phân tích bộ dữ liệu đã khoá.

## 6.5. Đăng ký nghiên cứu và phổ biến kết quả

- Kết quả báo cáo theo hướng dẫn STROBE; mọi khác biệt so với kế hoạch đã khoá được nêu rõ và giải thích.
- Khả năng tiếp cận đề cương, dữ liệu và mã phân tích: bộ dữ liệu đã khử định danh chia sẻ theo yêu cầu hợp lý.
- Mã phân tích: kịch bản phân tích lưu trong bản kê gói phát hành của đề tài.

# TÀI LIỆU THAM KHẢO

1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.
2. Tác giả B. Tiêu đề. Tạp chí. 2024. PMID: 22222222.
"""


def _meta(thiet_ke: str = "cross_sectional", **g) -> dict:
    gp = {
        "G0": {"hypothesis_h0": "Không khác", "hypothesis_h1": "Khác giữa hai nhóm tuổi"},
        "G1": {"design": thiet_ke, "research_question": CAU_HOI, "protocol_version": "1.0",
               "bias_controls": [{"sai_lech": "Sai lệch chọn lựa", "bien_phap": "Chọn mẫu hệ thống"},
                                 {"sai_lech": "Sai lệch nhớ lại", "bien_phap": "Trích hồ sơ"}]},
        "G3": {"hypothesis_type": "superiority"},
    }
    for duong, v in g.items():
        cong, khoa = duong.split("__")
        if v is None:
            gp[cong].pop(khoa, None)
        else:
            gp[cong][khoa] = v
    return {"title": "Kiểm soát huyết áp ngoại trú", "gate_params": gp}


def _ctx(tmp_path: Path, md: str = MD, meta: dict | None = None) -> T.NguCanh:
    return G._ctx(tmp_path, md, meta if meta is not None else _meta())


@pytest.fixture(autouse=True)
def _sach():
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _tt(k):
    assert k is not None
    return k.trang_thai


NHOM_K = ("TN-KH-01", "TN-KH-02", "TN-KH-03", "TN-TL-03", "TN-TL-04", "TN-TL-05", "TN-TL-06", "TN-TL-07",
          "TN-TL-08", "TN-TL-09", "TN-TL-10", "TN-TT-03", "TN-TT-04", "TN-TT-05", "TN-TT-06", "TN-KQ-08",
          "TN-KQ-09", "TN-KQ-10", "TN-KQ-11", "TN-DD-08", "TN-DD-09", "TN-TON-12")
_HAM = {m: f for m, f in T.PHEP_DO_MOI}


def test_dang_ky_du_va_moi_phep_do_dung_mot_o(tmp_path, monkeypatch):
    for m in NHOM_K:
        assert m in _HAM and m in T.VI_TRI_PHEP_DO_MOI, m
        p, nt = T.VI_TRI_PHEP_DO_MOI[m]
        assert p in T.PHAN and nt in T.NT, m
    monkeypatch.setattr(KN, "trang_thai_so", lambda *a, **k: {"tong": 2, "da_phan": 2, "chua_doc": 0,
                                                               "khong_ung_ho": [], "ung_ho_mot_phan": [],
                                                               "khong_doc_duoc": []})
    ctx = _ctx(tmp_path)
    for m in NHOM_K:
        k = _HAM[m](ctx)
        assert k is not None and k.ma == m, m
        assert (k.phan, k.nguyen_tac) == T.VI_TRI_PHEP_DO_MOI[m], m


def test_de_cuong_mau_dat_ca_nhom_k(tmp_path, monkeypatch):
    monkeypatch.setattr(KN, "trang_thai_so", lambda *a, **k: {"tong": 2, "da_phan": 2, "chua_doc": 0,
                                                               "khong_ung_ho": [], "ung_ho_mot_phan": [],
                                                               "khong_doc_duoc": []})
    ctx = _ctx(tmp_path)
    for m in NHOM_K:
        k = _HAM[m](ctx)
        mong = T.KAD if m == "TN-DD-08" else T.XANH  # cắt ngang không can thiệp
        assert k.trang_thai == mong, (m, k.chi_tiet)


def test_bo_nhan_trong_chi_bo_dong_co_ky_hieu_cho_trong():
    van = ("- Giá trị khoa học và xã hội: ………\n- Mức nguy cơ: [CẦN CHỦ NHIỆM ẤN ĐỊNH]\n**Tiêu chuẩn lựa chọn:**\n"
           "- Tuổi ≥ 18\n- Mã phân tích: lưu trong gói.\n")
    ra = T._bo_nhan_trong(van)
    assert "Giá trị khoa học" not in ra and "Mức nguy cơ" not in ra
    assert "**Tiêu chuẩn lựa chọn:**" in ra and "Mã phân tích: lưu trong gói." in ra


# ───────────────────────────────────────── TN-KH-01 / KH-02 / KH-03 — tính khoa học
def test_kh_01_thieu_chuan_bao_cao_cua_thiet_ke_la_do(tmp_path):
    k = T.tn_kh_01(_ctx(tmp_path, MD.replace("theo hướng dẫn STROBE", "theo thông lệ")))
    assert k.trang_thai == T.DO and "STROBE" in k.chi_tiet[0]


@pytest.mark.parametrize("dong, mong", [
    ("Nghiên cứu thuần tập tiến cứu", T.DO),  # dòng thiết kế thuộc họ khác thiết kế đã chốt
    ("Nghiên cứu quan sát", T.CHUA_DO),       # không nhận diện được ⇒ chưa chứng minh
])
def test_kh_02_tom_tat_neu_sai_hoac_mo_ho_thiet_ke(tmp_path, dong, mong):
    md = MD.replace("| Thiết kế | Nghiên cứu cắt ngang mô tả có phân tích |", f"| Thiết kế | {dong} |")
    assert _tt(T.tn_kh_02(_ctx(tmp_path, md))) == mong


@pytest.mark.parametrize("cau, mong", [
    ("- Giá trị khoa học và xã hội: ………", T.CHUA_DO),          # nhãn chờ điền không phải lời khai
    ("Kết quả mang lại lợi ích cho khoa.", T.CHUA_DO),          # «lợi ích … khoa» không phải giá trị xã hội
    ("Kết quả mang lại lợi ích cho những người bệnh sau này.", T.XANH),
])
def test_kh_03_gia_tri_khoa_hoc_xa_hoi(tmp_path, cau, mong):
    md = MD.replace("- Giá trị khoa học và xã hội: kết quả góp phần cải tiến quy trình theo dõi tăng huyết áp "
                    "ngoại trú.", cau)
    assert _tt(T.tn_kh_03(_ctx(tmp_path, md))) == mong


def test_kh_03_tong_quan_khong_nguoi_tham_gia_la_kad(tmp_path):
    assert _tt(T.tn_kh_03(_ctx(tmp_path, meta=_meta("sr_ma")))) == T.KAD


# ───────────────────────────────────────── TN-TL-03 — định danh phiên bản
@pytest.mark.parametrize("sua, meta, mong", [
    ("| Phiên bản đề cương | 1.0 |\n", None, T.DO),                                     # không có phiên bản
    ("| Phiên bản đề cương | 1.0 |\n", "| Phiên bản đề cương | 1.0 |\n| Phiên bản | 2.0 |\n", T.DO),  # hai bản
])
def test_tl_03_thieu_hoac_nhieu_phien_ban_la_do(tmp_path, sua, meta, mong):
    assert _tt(T.tn_tl_03(_ctx(tmp_path, MD.replace(sua, meta or "")))) == mong


def test_tl_03_lech_g1_la_do_va_1_0_bang_1(tmp_path):
    k = T.tn_tl_03(_ctx(tmp_path / "a", meta=_meta(G1__protocol_version="2.1")))
    assert k.trang_thai == T.DO and "2.1" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    assert _tt(T.tn_tl_03(_ctx(tmp_path / "b", meta=_meta(G1__protocol_version="v1")))) == T.XANH


# ───────────────────────────────────────── TN-TT-04 — câu hỏi trình Hội đồng là câu đã chốt
def test_tt_04_doi_cau_hoi_la_do_chua_chot_la_chua_do(tmp_path):
    md = MD.replace(CAU_HOI, "Yếu tố nào liên quan đến tuân thủ dùng thuốc?")
    assert _tt(T.tn_tt_04(_ctx(tmp_path / "a", md))) == T.DO
    T._DEM_KQ.clear()
    assert _tt(T.tn_tt_04(_ctx(tmp_path / "b", meta=_meta(G1__research_question=None)))) == T.CHUA_DO


# ───────────────────────────────────────── TN-TL-09 — giả thuyết tường minh khớp G0/G3
_MO_TA = "Đây là nghiên cứu mô tả, không kiểm định giả thuyết thống kê."
_GT = ("- Giả thuyết không (H0): tỷ lệ kiểm soát không khác giữa hai nhóm tuổi.\n"
       "- Giả thuyết đối (H1): tỷ lệ kiểm soát khác giữa hai nhóm tuổi.")


@pytest.mark.parametrize("thay, meta, mong", [
    (_MO_TA, _meta(G3__hypothesis_type="descriptive_precision"), T.XANH),  # mô tả đúng với G3
    (_MO_TA, _meta(G0__hypothesis_h1=None), T.XANH),                        # không có H1 ⇒ mô tả hợp lệ
    (_MO_TA, _meta(), T.CHUA_DO),            # trái G3 «superiority» + H1 ⇒ ⚪ có lý do, không đoán đỏ
    ("- Giả thuyết đối (H1): tỷ lệ kiểm soát khác giữa hai nhóm tuổi.", _meta(), T.DO),  # thiếu H0
    ("Giả thuyết sẽ được xây dựng sau.", _meta(G0__hypothesis_h1=None), T.CHUA_DO),
])
def test_tl_09_gia_thuyet(tmp_path, thay, meta, mong):
    k = T.tn_tl_09(_ctx(tmp_path, MD.replace(_GT, thay), meta))
    assert k.trang_thai == mong, k.chi_tiet


def test_tl_09_doc_loai_gia_thuyet_tu_checkpoint_g3(tmp_path):
    ctx = _ctx(tmp_path, MD.replace(_GT, _MO_TA), _meta(G3__hypothesis_type=None))
    assert ctx.thiet_ke == "cross_sectional" and _tt(T.tn_tl_09(ctx)) == T.CHUA_DO
    (ctx.out_dir / "G3_checkpoint.json").write_text(json.dumps({"hypothesis_type": "descriptive_precision"}),
                                                     encoding="utf-8", newline="\n")
    T._DEM_KQ.clear()
    assert _tt(T.tn_tl_09(T.NguCanh(ctx.out_dir, MA))) == T.XANH


# ───────────────────────────────────────── TN-KQ-11 / TL-04 — chọn đối tượng
def test_kq_11_thuan_tien_chua_do_dinh_tinh_kad(tmp_path):
    md = MD.replace("Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.",
                    "Chọn mẫu thuận tiện những người đến khám.")
    k = T.tn_kq_11(_ctx(tmp_path / "a", md))
    assert k.trang_thai == T.CHUA_DO and "thuận tiện" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    assert _tt(T.tn_kq_11(_ctx(tmp_path / "b", meta=_meta("qualitative")))) == T.KAD


def test_kq_11_tong_quan_doi_sang_loc_doc_lap_hai_nguoi(tmp_path):
    md = MD.replace("Chọn mẫu hệ thống theo khoảng cách mẫu từ danh sách đăng ký khám.",
                    "Lựa chọn nghiên cứu theo tiêu chuẩn đã nêu.")
    assert _tt(T.tn_kq_11(_ctx(tmp_path / "a", md, _meta("sr_ma")))) == T.CHUA_DO
    T._DEM_KQ.clear()
    md2 = md.replace("Lựa chọn nghiên cứu theo tiêu chuẩn đã nêu.",
                     "Hai người sàng lọc độc lập tiêu đề và tóm tắt.")
    assert _tt(T.tn_kq_11(_ctx(tmp_path / "b", md2, _meta("sr_ma")))) == T.XANH


def test_tl_04_thieu_yeu_to_chon_quan_the_la_chua_do(tmp_path):
    # §6.1: phép khớp không thấy yếu tố ⇒ ⚪ «chưa chứng minh được», không đỏ, không xanh
    k = T.tn_tl_04(_ctx(tmp_path, MD.replace("Tiêu chuẩn loại trừ: phụ nữ có thai.\n\n", "")))
    assert k.trang_thai == T.CHUA_DO and "tiêu chuẩn loại" in k.chi_tiet[0]


# ───────────────────────────────────────── TN-TT-05 — định nghĩa biến viện dẫn chuẩn ngoài có nguồn
_BS = "- Nhóm eGFR theo KDIGO 2024 (G1–G5); albumin niệu theo KDIGO (A1–A3)."


@pytest.mark.parametrize("thay, mong", [
    (_BS, T.XANH),  # «KDIGO» trần nhưng phần chỉ nêu MỘT phiên bản (2024) ⇒ truy được
    ("- Nhóm eGFR theo KDIGO 2024; albumin niệu theo KDIGO.\n- Chỉ định theo KDIGO 2022.", T.DO),  # 2 phiên bản
    ("- Đái tháo đường theo tiêu chuẩn chẩn đoán hiện hành.", T.DO),
    ("- Thời gian chờ theo định nghĩa trên là khoảng chờ thực tế.", T.XANH),  # dẫn chiếu nội bộ, câu ESC có nguồn
])
def test_tt_05_nguon_chuan_ngoai(tmp_path, thay, mong):
    k = T.tn_tt_05(_ctx(tmp_path, MD.replace(_BS, thay)))
    assert k.trang_thai == mong, k.chi_tiet


def test_tt_05_chi_dan_chieu_noi_bo_la_kad(tmp_path):
    md = MD.replace("- Kiểm soát huyết áp theo ESC 2024 [2]: huyết áp phòng khám dưới 140/90 mmHg.\n" + _BS,
                    "- Thời gian chờ theo định nghĩa trên là khoảng chờ thực tế.")
    assert _tt(T.tn_tt_05(_ctx(tmp_path, md))) == T.KAD


# ───────────────────────────────────────── cam kết vắng ⇒ ⚪ (tiền lệ TN-DD-07)
@pytest.mark.parametrize("ham, cu, moi", [
    ("tn_tt_03", "mọi truy vấn được ghi vào nhật ký truy vấn; ", ""),
    ("tn_kq_08", "; chỉ phân tích bộ dữ liệu đã khoá", ""),
    ("tn_kq_09", "; mọi khác biệt so với kế hoạch đã khoá được nêu rõ và giải thích", ""),
    ("tn_tl_07", "- Mã phân tích: kịch bản phân tích lưu trong bản kê gói phát hành của đề tài.\n", ""),
    ("tn_tl_07", "bộ dữ liệu đã khử định danh chia sẻ theo yêu cầu hợp lý.", "………"),
    ("tn_ton_12", "Chỉ bắt đầu thu thập số liệu sau khi Hội đồng Đạo đức phê duyệt.", ""),
    ("tn_tl_06", " (Phụ lục B)", ""),  # «ký phiếu đồng ý tham gia» trong văn xuôi không phải mẫu ở phụ lục
    ("tn_tt_06", "; có thể làm ước lượng thấp hơn thực tế nếu người bệnh nặng\n  bỏ khám", ""),
])
def test_cam_ket_vang_la_chua_do(tmp_path, ham, cu, moi):
    assert cu in MD, cu
    k = getattr(T, ham)(_ctx(tmp_path, MD.replace(cu, moi)))
    assert k.trang_thai == T.CHUA_DO, (ham, k.chi_tiet)


def test_ton_12_tong_quan_khong_nguoi_tham_gia_la_kad(tmp_path):
    assert _tt(T.tn_ton_12(_ctx(tmp_path, meta=_meta("sr_ma")))) == T.KAD


# ───────────────────────────────────────── TN-TL-08 — mốc tiến độ, đọc cả mục được dẫn chiếu
def test_tl_08_it_moc_la_chua_do_va_doc_muc_dan_chieu(tmp_path):
    md = MD.replace("- 02–04/2027: thu thập số liệu.\n- 05/2027: phân tích và viết báo cáo.\n",
                    "- Thu thập và phân tích theo mục 4.1.\n")
    assert _tt(T.tn_tl_08(_ctx(tmp_path / "a", md))) == T.CHUA_DO
    T._DEM_KQ.clear()
    md2 = md.replace("Thời gian nghiên cứu: 01/2027 – 06/2027.",
                     "Thời gian nghiên cứu:\n- 02/2027: thu thập.\n- 05/2027: phân tích.")
    assert _tt(T.tn_tl_08(_ctx(tmp_path / "b", md2))) == T.XANH


# ───────────────────────────────────────── TN-TL-05 — sai lệch đã chốt ở G1 có trong đề cương
def test_tl_05_sai_lech_da_chot_vang_la_do_chua_khai_la_chua_do(tmp_path):
    md = MD.replace("- Sai lệch nhớ lại: khống chế bằng trích hồ sơ thay vì hỏi lại.\n", "")
    k = T.tn_tl_05(_ctx(tmp_path / "a", md))
    assert k.trang_thai == T.DO and "nhớ lại" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    assert _tt(T.tn_tl_05(_ctx(tmp_path / "b", meta=_meta(G1__bias_controls=None)))) == T.CHUA_DO


# ───────────────────────────────────────── TN-DD-09 — thông tin người từ chối
def test_dd_09_khong_neu_khong_dinh_danh_la_do_khong_thu_la_kad(tmp_path):
    md = MD.replace("ở dạng tổng hợp, không định danh", "kèm số điện thoại để liên hệ lại")
    assert _tt(T.tn_dd_09(_ctx(tmp_path / "a", md))) == T.DO
    T._DEM_KQ.clear()
    md2 = MD.replace("- Ghi nhận tuổi, giới của người từ chối tham gia ở dạng tổng hợp, không định danh.\n", "")
    assert _tt(T.tn_dd_09(_ctx(tmp_path / "b", md2))) == T.KAD


# ───────────────────────────────────────── TN-DD-08 — phân tích giữa kỳ (can thiệp)
def test_dd_08_thu_nghiem_thieu_giua_ky_la_do_khong_chan_lan_hai(tmp_path):
    k = T.tn_dd_08(_ctx(tmp_path / "a", meta=_meta("rct")))
    assert k.trang_thai == T.DO and k.nguon_k is True  # SPIRIT 28b (K17) đã chặn tại chỗ
    T._DEM_KQ.clear()
    md = MD.replace("Hồi quy logistic; khoảng tin cậy 95%.", "Phân tích giữa kỳ khi đủ 50% cỡ mẫu.")
    assert _tt(T.tn_dd_08(_ctx(tmp_path / "b", md, _meta("rct")))) == T.XANH


# ───────────────────────────────────────── TN-KQ-10 — sổ kiểm nội dung trích dẫn trên bản hiện hành
@pytest.mark.parametrize("so, mong", [
    ({"tong": 2, "da_phan": 2, "chua_doc": 0, "khong_ung_ho": [{"ma": "c1", "ly_do": "nguồn nói khác"}],
      "ung_ho_mot_phan": [], "khong_doc_duoc": []}, T.DO),
    ({"tong": 2, "da_phan": 1, "chua_doc": 1, "khong_ung_ho": [], "ung_ho_mot_phan": [], "khong_doc_duoc": []},
     T.CHUA_DO),
    ({"tong": 0, "da_phan": 0, "chua_doc": 0, "khong_ung_ho": [], "ung_ho_mot_phan": [], "khong_doc_duoc": []},
     T.CHUA_DO),
])
def test_kq_10_doc_so_trich_dan(tmp_path, monkeypatch, so, mong):
    monkeypatch.setattr(KN, "trang_thai_so", lambda *a, **k: so)
    assert _tt(T.tn_kq_10(_ctx(tmp_path))) == mong


# ───────────────────────────────────────── TN-TL-10 — bảng/hình dự kiến có ghi chú
def test_tl_10_bang_thieu_ghi_chu_hoac_khong_co_bang_la_chua_do(tmp_path):
    md = MD.replace("*Ghi chú:* Chữ viết tắt — TB: trung bình.\n", "")
    k = T.tn_tl_10(_ctx(tmp_path / "a", md))
    assert k.trang_thai == T.CHUA_DO and "1/2" in k.chi_tiet[0] and "Bảng 3.1" in k.chi_tiet[0]
    T._DEM_KQ.clear()
    dau, cuoi = MD.index("**Bảng 3.1."), MD.index("# KẾ HOẠCH THỰC HIỆN")
    md2 = MD[:dau] + "Kết quả trình bày theo mục tiêu.\n\n" + MD[cuoi:]
    assert _tt(T.tn_tl_10(_ctx(tmp_path / "b", md2))) == T.CHUA_DO


# ───────────────────────────────────────── TN-TT-06 — chiều tác động của sai lệch
@pytest.mark.parametrize("cau, mong", [
    ("có thể kéo ước lượng về giá trị không", T.XANH),
    ("chiều tác động lên ước lượng không xác định được", T.XANH),
    ("| Chiều tác động |", T.CHUA_DO),  # nhãn cột trần không phải lời nêu chiều
])
def test_tt_06_chieu_tac_dong(tmp_path, cau, mong):
    md = MD.replace("có thể làm ước lượng thấp hơn thực tế nếu người bệnh nặng\n  bỏ khám", cau)
    assert _tt(T.tn_tt_06(_ctx(tmp_path, md))) == mong
