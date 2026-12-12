"""QC-HDKH-4.1 (bác sĩ «Chọn hướng 1», 12/12/2026) — sửa nguyên nhân gốc của lượt hiệu chuẩn 4.0 không đạt đo báo nhầm
(độ chính xác 0,692 < 0,8 trên đề cương BTM):

(a) gợi ý phải có căn cứ (chuẩn trong danh mục hoặc nguyên tắc); không có ⇒ ý kiến tham khảo, loại khỏi danh sách đòi
    sửa;
(b) nhận xét «chưa/không nêu, thiếu» phải khai từ khoá đã dò trong toàn văn; máy dò lại, đưa dòng tìm thấy cho chủ
    tịch và agent thẩm định;
(c) agent thẩm định dùng CÙNG định nghĩa đúng/sai với trọng tài;
(d) phiếu việc agent gắn SHA quy chế — đổi quy chế không dùng lại trả lời cũ.

Không gọi mạng, không tính phí."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import hoi_dong_khoa_hoc as H  # noqa: E402

# Dòng 2 nói «chưa có» ở mục phân tích; dòng 12 (xa hơn ±3) đã có kế hoạch dữ liệu thiếu.
VAN = "\n".join([
    "# 2.6. Xử lý và phân tích số liệu",          # 1
    "Tỷ lệ được ước lượng kèm khoảng tin cậy 95%.",  # 2
    "Biến định lượng mô tả bằng trung vị.",         # 3
    "So sánh bằng kiểm định khi bình phương.",       # 4
    "Mức ý nghĩa 0,05.",                             # 5
    "# 2.7. Sai số",                                 # 6
    "Sai số chọn được kiểm soát bằng chọn mẫu ngẫu nhiên.",  # 7
    "Sai số đo lường được kiểm soát bằng tập huấn.",  # 8
    "# 2.8. Đạo đức",                                # 9
    "Đề cương trình Hội đồng Đạo đức.",              # 10
    "# Phụ lục",                                     # 11
    "Dữ liệu thiếu được xử lý bằng phân tích ca đầy đủ, báo số ca thiếu.",  # 12
]) + "\n"


def _cham(*ph):
    return {"diem": {k: 4 for k in H.MUC_PHIEU}, "ly_do_diem": {k: "…" for k in H.MUC_PHIEU},
            "phat_hien": list(ph), "diem_manh": [], "ket_luan": "thong_qua_co_sua"}


def _ph(**kw):
    g = {"muc_phieu": "2", "muc_do": "goi_y", "dong": 2, "trich": "kèm khoảng tin cậy 95%",
         "van_de": "nên báo độ rộng khoảng tin cậy ở từng quần thể con", "chuan": "", "de_xuat": "thêm bảng"}
    g.update(kw)
    return g


def _xm(*ph):
    return H.xac_minh_thanh_vien("uv_tk", _cham(*ph), VAN, ["STROBE"])


# ── (a) căn cứ của gợi ý ─────────────────────────────────────────────────────────────────────────────────────────────
def test_khoa_nguyen_tac_khop_tam_nguyen_tac_de_cuong():
    import tam_nguyen_tac_de_cuong as T
    assert set(T.NT) <= set(H.NGUYEN_TAC_CAN_CU) and set(H.NGUYEN_TAC_CAN_CU) - set(T.NT) == {"kha_thi"}


def test_goi_y_khong_can_cu_thanh_y_kien_tham_khao_bi_loai():
    kq = _xm(_ph())
    assert kq["dat"] == [] and len(kq["khong_xac_minh"]) == 1
    assert "ý kiến tham khảo" in kq["khong_xac_minh"][0]["ly_do_loai"]


def test_goi_y_co_nguyen_tac_hop_le_duoc_giu_va_ghi_can_cu():
    kq = _xm(_ph(nguyen_tac="kha_thi"))
    assert [f["chuan"] for f in kq["dat"]] == ["Nguyên tắc: Tính khả thi về triển khai"]


def test_goi_y_co_chuan_trong_danh_muc_duoc_giu():
    assert [f["chuan"] for f in _xm(_ph(chuan="STROBE 12b"))["dat"]] == ["STROBE 12b"]


def test_goi_y_nguyen_tac_ngoai_danh_sach_bi_loai():
    assert _xm(_ph(nguyen_tac="hay_hon"))["dat"] == []


def test_goi_y_chuan_ngoai_danh_muc_khong_nguyen_tac_bi_loai():
    kq = _xm(_ph(chuan="Sách giáo khoa X"))
    assert kq["dat"] == [] and any("ngoài danh mục" in c for c in kq["canh_bao"])


def test_can_sua_khong_can_cu_van_giu_nhu_truoc():
    kq = _xm(_ph(muc_do="can_sua", van_de="kiểm định khi bình phương sai loại biến định lượng", dong=4,
                 trich="kiểm định khi bình phương"))
    assert len(kq["dat"]) == 1 and kq["dat"][0]["chuan"] == ""


# ── (b) nhận xét «thiếu» phải khai từ khoá đã dò ────────────────────────────────────────────────────────────────────
def test_nhan_xet_thieu_khong_da_tim_bi_loai():
    kq = _xm(_ph(muc_do="can_sua", van_de="chưa nêu cách xử lý dữ liệu thiếu"))
    assert kq["dat"] == [] and "da_tim" in kq["khong_xac_minh"][0]["ly_do_loai"]


@pytest.mark.parametrize("van_de", ["chưa nêu độ rộng khoảng tin cậy dự kiến", "không trình bày cách chọn mẫu",
                                    "chưa có phương án khi khung mẫu nhỏ", "không có trích dẫn cho số liệu",
                                    "thiếu kế hoạch đào tạo người trích"])
def test_moi_cach_noi_thieu_deu_phai_khai_da_tim(van_de):
    assert _xm(_ph(muc_do="can_sua", van_de=van_de))["dat"] == []


def test_nhan_xet_thieu_co_da_tim_ghi_dong_tim_thay_ngoai_cua_so():
    kq = _xm(_ph(muc_do="can_sua", van_de="chưa nêu cách xử lý dữ liệu thiếu",
                 da_tim=["dữ liệu thiếu", "khoảng tin cậy"]))
    f = kq["dat"][0]
    # «khoảng tin cậy» ở dòng 2 (chính dòng nêu, trong cửa sổ) không tính; dòng 12 ở phụ lục được đưa ra
    assert f["da_tim"] == ["dữ liệu thiếu", "khoảng tin cậy"] and f["dong_tu_khoa"] == [12]
    assert f["so_dong_tu_khoa"] == 1


def test_da_tim_qua_ngan_khong_tinh_la_da_do():
    assert _xm(_ph(muc_do="can_sua", van_de="thiếu kế hoạch dữ liệu thiếu", da_tim=["dl", " "]))["dat"] == []


def test_da_tim_chuoi_don_cung_nhan():
    assert _xm(_ph(muc_do="can_sua", van_de="không trình bày cách xử lý dữ liệu thiếu",
                   da_tim="dữ liệu thiếu"))["dat"][0]["dong_tu_khoa"] == [12]


def test_nhan_xet_khong_noi_thieu_khong_can_da_tim():
    kq = _xm(_ph(muc_do="can_sua", van_de="kiểm định khi bình phương sai loại biến định lượng", dong=4,
                 trich="kiểm định khi bình phương"))
    assert len(kq["dat"]) == 1 and "dong_tu_khoa" not in kq["dat"][0]


# ── (b)(c) chủ tịch và agent thẩm định nhận dòng tìm thấy + cùng định nghĩa với trọng tài ─────────────────────────────
def _st():
    return {"sha": "a" * 64, "loai": "de_cuong", "quy_che": {"sha": H.sha_ke_hoach()},
            "thanh_phan": H.thanh_phan_hoi_dong("cross_sectional", VAN)}


def test_chu_tich_nhan_dong_tu_khoa():
    f = dict(_xm(_ph(muc_do="can_sua", van_de="chưa nêu cách xử lý dữ liệu thiếu", da_tim=["dữ liệu thiếu"]))
             ["dat"][0], id="F01")
    ln = H.loi_nhan_chu_tich([f], {"uv_tk": {"1": 4}}, 6)
    assert '"dong_tu_khoa": [\n   12\n  ]' in ln or '"dong_tu_khoa": [12]' in ln


def test_agent_tham_dinh_nhan_dong_tu_khoa_va_dinh_nghia_cua_trong_tai():
    f = dict(_xm(_ph(muc_do="can_sua", van_de="chưa nêu cách xử lý dữ liệu thiếu", da_tim=["dữ liệu thiếu"]))
             ["dat"][0], id="F01")
    nhom = H.lap_viec_tham_dinh(_st(), VAN, [f])
    muc = next(m for ds in nhom.values() for m in ds if m["nhom"] == "nhan_xet")
    assert muc["dong_tu_khoa"] == [12]
    ten = next(iter(nhom))
    ln = H.loi_nhan_agent_tham_dinh(ten, nhom[ten], "TAI_LIEU.md", "de_cuong", "ZZ", "tra_loi.json")
    assert '"dong_tu_khoa"' in ln and "«tài liệu có thể hay hơn» không phải là «dung»" in ln
    assert "THEO chuẩn áp dụng hoặc nguyên tắc phương pháp" in ln
    # bản mù giao agent giữ dòng tìm thấy, không lộ nhóm/gốc
    mu = H._mu(nhom[ten])
    assert any(m.get("dong_tu_khoa") == [12] for m in mu) and all("nhom" not in m and "goc" not in m for m in mu)


# ── (d) phiếu việc gắn SHA quy chế ──────────────────────────────────────────────────────────────────────────────────
def test_thu_muc_viec_khac_nhau_khi_doi_quy_che(tmp_path):
    out = tmp_path / "exports" / "ZZ"
    a = dict(_st(), quy_che={"sha": "1" * 64})
    b = dict(_st(), quy_che={"sha": "2" * 64})
    assert H.thu_muc_viec(out, a) != H.thu_muc_viec(out, b)
    assert H.thu_muc_viec(out, a).name == f"{'a' * 12}_q{'1' * 8}_v1"
