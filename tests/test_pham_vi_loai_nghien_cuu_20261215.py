"""Chốt sổ phạm vi loại nghiên cứu × chuỗi G0–G10 (15/12/2026).

Vì sao có tệp này: bác sĩ 15/12/2026 yêu cầu đối chiếu mọi cổng với các hướng dẫn hoàn thiện một nghiên cứu chuẩn
quốc tế và hoàn chỉnh mọi loại nghiên cứu. `tools/pham_vi_nghien_cuu.py` trả lời «loại nào đã
chạy trọn vòng» bằng phép đo trên
mã sống. Các phép kiểm dưới đây giữ cho phép đo đó KHÔNG báo xanh giả: loại chưa có đường, kịch bản không nằm trong ma
trận CI, chuẩn chưa vào sổ quy chuẩn — mỗi thứ đều phải làm loại đó thành CHUA_PHU. Ngoại tuyến, không gọi mạng.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pham_vi_nghien_cuu as P  # noqa: E402


def _n():
    return P.nguon_do(ROOT)


def test_nguon_do_doc_du_va_so_hop_le():
    n = _n()
    assert n["loi_nguon"] == []
    so = P._doc_json(ROOT / "config" / "pham_vi_loai_nghien_cuu.json")
    assert P.kiem_so(so) == []


def test_tam_ma_chuoi_va_moi_bien_the_deu_co_trong_so():
    """Sổ phải liệt kê đủ 8 mã chuỗi và mọi biến thể đang có — biến thể mới thêm mà quên khai sổ ⇒ đỏ."""
    so = P._doc_json(ROOT / "config" / "pham_vi_loai_nghien_cuu.json")
    n = _n()
    khai_chuoi = {m["duong"]["ma"] for m in so["loai"] if m["duong"]["loai"] == "ma_chuoi"}
    khai_bt = {m["duong"]["ma"] for m in so["loai"] if m["duong"]["loai"] == "bien_the"}
    assert n["ma_chuoi"] <= khai_chuoi
    assert set(n["bien_the"]) <= khai_bt


def test_loai_da_co_duong_va_kich_ban_do_ra_tron_vong():
    kq = P.do(ROOT)
    tt = {x["ma"]: x["trang_thai"] for x in kq["loai"]}
    for ma in ("rct", "cohort", "sr_ma", "n_of_1", "network_meta_analysis", "method_agreement"):
        assert tt[ma] == P.TRON_VONG, ma


def test_loai_chua_co_duong_luon_chua_phu():
    """Mục khai `duong.loai = chua_co` luôn CHUA_PHU — kể cả khi kịch bản khai kèm đạt trọn vòng. 16/12/2026: dùng mục
    giả thay một loại thật (trước là case_report), vì từng loại thật lần lượt được nối đường tới 55/55 — case_report
    nối ở loại 3/23 làm test gắn tên loại thật đỏ dù hành vi đo không đổi."""
    muc = {"ma": "gia", "ten": "giả", "duong": {"loai": "chua_co", "ma_chuoi_du_kien": "rct"}, "kich_ban": ["rct"]}
    x = P.do_loai(muc, _n())
    assert x["trang_thai"] == P.CHUA_PHU
    assert any("chưa có đường" in dl for dl in x["ly_do"])
    # sổ thật: mọi mục còn «chua_co» đều đo ra CHUA_PHU (không loại nào lọt xanh khi chưa có đường)
    so = P._doc_json(ROOT / "config" / "pham_vi_loai_nghien_cuu.json")
    chua_co = {m["ma"] for m in so["loai"] if m["duong"]["loai"] == "chua_co"}
    tt = {r["ma"]: r["trang_thai"] for r in P.do(ROOT)["loai"]}
    assert all(tt[ma] == P.CHUA_PHU for ma in chua_co), {ma: tt[ma] for ma in chua_co}


def test_bien_the_khong_ton_tai_thi_chua_phu():
    muc = {"ma": "gia", "ten": "giả", "duong": {"loai": "bien_the", "ma": "khong_co_bien_the_nay"},
           "kich_ban": ["rct"]}
    assert P.do_loai(muc, _n())["trang_thai"] == P.CHUA_PHU


def test_ma_chuoi_sai_thi_chua_phu():
    muc = {"ma": "gia", "ten": "giả", "duong": {"loai": "ma_chuoi", "ma": "khong_phai_ma_chuoi"},
           "kich_ban": ["rct"]}
    assert P.do_loai(muc, _n())["trang_thai"] == P.CHUA_PHU


def test_kich_ban_thieu_o_ma_tran_ci_thi_chua_phu():
    """Kịch bản có trong bảng chấm nhưng không có trong ma trận CI ⇒ CI không chạy ⇒ không được tính."""
    n = _n()
    n2 = dict(n, kb_ci=set(n["kb_ci"]) - {"rct", "rct_chan_thuc"})
    muc = {"ma": "rct", "ten": "rct", "chuan_so": ["CONSORT-2025"], "duong": {"loai": "ma_chuoi", "ma": "rct"},
           "kich_ban": ["rct", "rct_chan_thuc"]}
    assert P.do_loai(muc, n)["trang_thai"] == P.TRON_VONG
    x = P.do_loai(muc, n2)
    assert x["trang_thai"] == P.CHUA_PHU
    assert any("ma trận CI" in dl for dl in x["ly_do"])


def test_kich_ban_thieu_o_bang_cham_thi_chua_phu():
    n = _n()
    n2 = dict(n, kb_cong_cu=set(n["kb_cong_cu"]) - {"rct_buoc_thang"})
    muc = {"ma": "stepped_wedge", "ten": "sw", "duong": {"loai": "bien_the", "ma": "stepped_wedge"},
           "kich_ban": ["rct_buoc_thang"]}
    assert P.do_loai(muc, n)["trang_thai"] == P.TRON_VONG
    assert P.do_loai(muc, n2)["trang_thai"] == P.CHUA_PHU


def test_chuan_khong_co_trong_so_quy_chuan_thi_chua_phu():
    muc = {"ma": "rct", "ten": "rct", "chuan_so": ["KHONG-CO-CHUAN-NAY"], "duong": {"loai": "ma_chuoi", "ma": "rct"},
           "kich_ban": ["rct"]}
    assert P.do_loai(muc, _n())["trang_thai"] == P.CHUA_PHU


def test_chuan_moi_chua_noi_cong_thi_chua_phu_du_co_duong():
    muc = {"ma": "rct", "ten": "rct", "chuan_moi": [{"ten": "X", "pmid": "12345678"}],
           "duong": {"loai": "ma_chuoi", "ma": "rct"}, "kich_ban": ["rct"]}
    assert P.do_loai(muc, _n())["trang_thai"] == P.CHUA_PHU


def test_chuan_vong_doi_lech_cong_thi_chua_co():
    n = _n()
    assert P.do_chuan_vong_doi({"ma_so": "CIOMS-2016", "cong": ["G2"]}, n)["trang_thai"] == P.CO
    assert P.do_chuan_vong_doi({"ma_so": "CIOMS-2016", "cong": ["G2", "G9"]}, n)["trang_thai"] == P.CHUA_CO
    assert P.do_chuan_vong_doi({"ma": "MOI", "pmid": "1", "cong": ["G1"]}, n)["trang_thai"] == P.CHUA_CO


def test_so_khong_duoc_tu_khai_trang_thai_va_chuan_moi_can_pmid():
    so = P._doc_json(ROOT / "config" / "pham_vi_loai_nghien_cuu.json")
    so2 = copy.deepcopy(so)
    so2["loai"][0]["trang_thai"] = "TRON_VONG"
    assert any("tự khai trạng thái" in dl for dl in P.kiem_so(so2))
    so3 = copy.deepcopy(so)
    so3["loai"].append({"ma": "x", "duong": {"loai": "chua_co"}, "chuan_moi": [{"ten": "X", "pmid": "abc"}]})
    assert any("thiếu PMID" in dl for dl in P.kiem_so(so3))
    so4 = copy.deepcopy(so)
    so4["loai"].append(copy.deepcopy(so["loai"][0]))
    assert any("trùng" in dl for dl in P.kiem_so(so4))


def test_kich_ban_workflow_bo_dong_chu_thich():
    t = "  # - { kb: an, node: x }\n          - { kb: rct, node: \"x\" }\n"
    assert P.kich_ban_workflow(t) == {"rct"}


def test_ma_thoat_khac_0_khi_con_loai_chua_phu():
    kq = P.do(ROOT)
    con_thieu = kq["tong"]["tron_vong"] < kq["tong"]["loai"] or kq["tong"]["co"] < kq["tong"]["chuan_vong_doi"]
    assert (kq["ma_thoat"] != 0) == con_thieu
