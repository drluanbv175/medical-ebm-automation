"""G2-AUTO-12 — bảo vệ bổ sung cho nhóm dễ tổn thương (NTC-G2-6, bác sĩ duyệt nguyên văn 30/11/2026).

Căn cứ: CIOMS 2016 hướng dẫn 15 (nhóm dễ tổn thương nói chung), 16 (không đủ năng lực tự đồng thuận), 17 (trẻ em và
vị thành niên), 19 (phụ nữ mang thai/cho con bú). Chốt đọc quần thể/tiêu chí chọn đã pin ở G1 → nhóm phát hiện được
thì hồ sơ G2 phải có «TÀI LIỆU 3b» với mục riêng và nội dung thật cho từng nhóm.

Chiều an toàn: bắt THỪA hơn bắt thiếu — phủ định chỉ tính khi đứng sát trước từ khoá, «không phân biệt / cư trú» không
nuốt mất nhóm; G1 chưa pin ⇒ REVIEW («chưa đo được»), không bao giờ PASS.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g2_quality_gate as G2Q  # noqa: E402

from tests.test_g2_quality_gate import _evaluate, _meta, _package  # noqa: E402
from tests.test_g2_tai_lap_va_don_vi_chu_tri_20261122 import META_DA_SOAN, _quy_trinh_main  # noqa: E402

BAO_VE_THAI_PHU = {
    "ly_do_dua_vao": ("Phụ nữ mang thai là một phần người bệnh ngoại trú thật; loại họ làm mất tính đại diện "
                      "của tỷ lệ hài lòng."),
    "nguy_co_thai_tre": "Chỉ trả lời phiếu hỏi, không dùng thuốc hay thủ thuật — không có nguy cơ thể chất cho thai.",
    "bien_phap_bao_ve": ("Phỏng vấn nơi riêng tư, cho ngồi nghỉ, được dừng bất cứ lúc nào; không ảnh hưởng "
                         "chăm sóc thai."),
}


def _ma(pop=None, inc=None):
    g1 = {}
    if pop is not None:
        g1["population"] = pop
    if inc is not None:
        g1["inclusion_criteria"] = inc
    r = G2Q.nhom_de_ton_thuong({"gate_params": {"G1": g1}})
    return None if r is None else [n["ma"] for n in r]


def _meta_nhom(pop: str, bao_ve=None) -> dict:
    m = _meta()
    m["gate_params"]["G1"]["population"] = pop
    if bao_ve is not None:
        m["gate_params"]["G2"]["bao_ve_nhom_de_ton_thuong"] = bao_ve
    return m


def _tieu_chi(report: dict) -> dict:
    return next(c for c in report["automatic_criteria"] if c["id"] == "G2-AUTO-12")


# ── phát hiện ────────────────────────────────────────────────────────────────

def test_phat_hien_tu_quan_the_va_tieu_chi_chon():
    assert _ma("Người bệnh ngoại trú ≥ 18 tuổi, kể cả phụ nữ mang thai") == ["thai_phu"]
    assert _ma("Quân nhân tại ngũ điều trị ngoại trú") == ["quan_he_phu_thuoc"]
    assert _ma("Người lớn", ["Bệnh nhân ung thư giai đoạn cuối"]) == ["benh_nang"]
    assert _ma("Học sinh trung học có hen") == ["tre_em"]
    assert _ma("Người bệnh sa sút trí tuệ có người giám hộ") == ["suy_giam_nang_luc"]
    assert _ma("Người dân tộc thiểu số tại vùng cao") == ["yeu_the_xa_hoi"]


def test_khong_co_nhom_tra_danh_sach_rong_g1_chua_pin_tra_none():
    assert _ma("Người trưởng thành mắc tăng huyết áp", ["Tuổi từ 18"]) == []
    assert _ma() is None
    assert _ma("", []) is None
    assert _ma("[CẦN CHỦ NHIỆM ẤN ĐỊNH]") is None


def test_phu_dinh_sat_truoc_va_phan_loai_tru_khong_tinh():
    assert _ma("Người bệnh không mang thai") == []
    assert _ma("Người lớn trừ phụ nữ đang cho con bú") == []
    assert _ma("Người bệnh ≥ 18 tuổi; loại trừ: phụ nữ có thai, rối loạn tâm thần") == []
    assert _ma("Người lớn", ["Không nhận phụ nữ có thai"]) == []


def test_phu_dinh_khong_nuot_cau_bao_gom():
    """«không phân biệt / không giới hạn» là câu BAO GỒM; «cư trú» không phải «trừ»."""
    assert _ma("Không phân biệt giới, mang thai") == ["thai_phu"]
    assert _ma("Không giới hạn tình trạng, có thai") == ["thai_phu"]
    assert _ma("Người cư trú có thai") == ["thai_phu"]


# ── sinh Tài liệu 3b và kiểm ────────────────────────────────────────────────

def test_khoi_3b_thieu_noi_dung_ghi_nhan_can_va_bi_bat():
    meta = _meta_nhom("Kể cả phụ nữ mang thai")
    khoi = G2Q.khoi_bao_ve_nhom(meta)
    assert khoi.startswith(G2Q.TIEU_DE_TL3B)
    assert "### Phụ nữ mang thai hoặc cho con bú (CIOMS 2016 hướng dẫn 19)" in khoi
    assert "[CẦN CHỦ NHIỆM ẤN ĐỊNH — gate_params.G2.bao_ve_nhom_de_ton_thuong.thai_phu.nguy_co_thai_tre]" in khoi
    loi = G2Q.kiem_bao_ve_nhom(khoi, G2Q.nhom_de_ton_thuong(meta))
    assert len(loi) == 3 and all("chưa có nội dung thật" in x for x in loi)


def test_khoi_3b_du_noi_dung_kiem_sach():
    meta = _meta_nhom("Kể cả phụ nữ mang thai", {"thai_phu": BAO_VE_THAI_PHU})
    khoi = G2Q.khoi_bao_ve_nhom(meta)
    assert BAO_VE_THAI_PHU["bien_phap_bao_ve"] in khoi
    assert G2Q.kiem_bao_ve_nhom(khoi, G2Q.nhom_de_ton_thuong(meta)) == []


def test_noi_dung_qua_ngan_khong_tinh():
    ngan = dict(BAO_VE_THAI_PHU, bien_phap_bao_ve="có")
    meta = _meta_nhom("Kể cả phụ nữ mang thai", {"thai_phu": ngan})
    khoi = G2Q.khoi_bao_ve_nhom(meta)
    # bản sinh thay chữ quá ngắn bằng nhãn [CẦN …] để G2-AUTO-05 (nhãn chưa điền) cũng chặn
    assert "- **Biện pháp bảo vệ:** [CẦN CHỦ NHIỆM ẤN ĐỊNH" in khoi
    loi = G2Q.kiem_bao_ve_nhom(khoi, G2Q.nhom_de_ton_thuong(meta))
    assert loi == ["Phụ nữ mang thai hoặc cho con bú: «Biện pháp bảo vệ» chưa có nội dung thật"]
    # bộ kiểm tự đứng được: chữ quá ngắn viết tay thẳng vào hồ sơ vẫn bị bắt
    tay = khoi.replace(khoi[khoi.index("- **Biện pháp bảo vệ:**"):].split("\n")[0], "- **Biện pháp bảo vệ:** có")
    assert G2Q.kiem_bao_ve_nhom(tay, G2Q.nhom_de_ton_thuong(meta)) == loi


def test_muc_nhom_nam_ngoai_tai_lieu_3b_khong_tinh():
    """Mục riêng phải nằm TRONG Tài liệu 3b — đoạn trùng chữ ở tài liệu khác không thay được."""
    meta = _meta_nhom("Kể cả phụ nữ mang thai", {"thai_phu": BAO_VE_THAI_PHU})
    du = G2Q.khoi_bao_ve_nhom(meta)
    than = du[du.index("### "):]
    goi = G2Q.TIEU_DE_TL3B + "\n\n(trống)\n\n## TÀI LIỆU 4 — PHIẾU\n\n" + than
    assert G2Q.kiem_bao_ve_nhom(goi, G2Q.nhom_de_ton_thuong(meta)) == [
        "Phụ nữ mang thai hoặc cho con bú: chưa có mục riêng"]


def test_ho_so_thieu_tieu_de_3b_va_thieu_muc_rieng():
    nhom = G2Q.nhom_de_ton_thuong(_meta_nhom("Quân nhân, kể cả phụ nữ mang thai"))
    assert [n["ma"] for n in nhom] == ["thai_phu", "quan_he_phu_thuoc"]
    assert G2Q.kiem_bao_ve_nhom("# A3\n## TÀI LIỆU 4\n", nhom)[0].startswith("hồ sơ thiếu «TÀI LIỆU 3b")
    chi_thai = G2Q.khoi_bao_ve_nhom(_meta_nhom("Kể cả phụ nữ mang thai", {"thai_phu": BAO_VE_THAI_PHU}))
    assert G2Q.kiem_bao_ve_nhom(chi_thai, nhom) == ["Người trong quan hệ phụ thuộc hoặc thứ bậc: chưa có mục riêng"]


def test_khong_co_nhom_thi_khong_sinh_khoi():
    assert G2Q.khoi_bao_ve_nhom(_meta_nhom("Người trưởng thành mắc bệnh Y")) == ""


# ── tiêu chí trong bộ chấm G2 ───────────────────────────────────────────────

def test_tieu_chi_g1_chua_pin_la_review_khong_bao_gio_pass(tmp_path):
    m = _meta()
    m["gate_params"]["G1"].pop("inclusion_criteria")
    c = _tieu_chi(_evaluate(tmp_path, _package(), meta=m))
    assert c["status"] == "REVIEW" and "không xác định được" in c["evidence"]


def test_tieu_chi_co_nhom_thieu_3b_la_block(tmp_path):
    c = _tieu_chi(_evaluate(tmp_path, _package(), meta=_meta_nhom("Kể cả phụ nữ mang thai")))
    assert c["status"] == "BLOCK" and "thiếu «TÀI LIỆU 3b" in c["evidence"]


def test_tieu_chi_co_nhom_du_3b_la_pass(tmp_path):
    meta = _meta_nhom("Kể cả phụ nữ mang thai", {"thai_phu": BAO_VE_THAI_PHU})
    goi = _package().replace("## TÀI LIỆU 4", G2Q.khoi_bao_ve_nhom(meta) + "## TÀI LIỆU 4", 1)
    c = _tieu_chi(_evaluate(tmp_path, goi, meta=meta))
    assert c["status"] == "PASS" and "Tài liệu 3b đủ cho: Phụ nữ mang thai" in c["evidence"]


def test_tieu_chi_khong_co_nhom_la_pass_co_ghi_han_che(tmp_path):
    c = _tieu_chi(_evaluate(tmp_path, _package()))
    assert c["status"] == "PASS" and "Hội đồng Đạo đức vẫn thẩm định" in c["evidence"]


# ── tích hợp run_g2_auto ────────────────────────────────────────────────────

def test_run_g2_auto_chen_3b_truoc_tai_lieu_4_va_giu_phieu_da_soan():
    """Hồi quy 30/11: khối 3b từng dính liền «## TÀI LIỆU 4» ⇒ phiếu đồng ý đã soạn không thay được."""
    m = copy.deepcopy(META_DA_SOAN)
    m["gate_params"]["G1"]["population"] = "Người bệnh ngoại trú ≥ 18 tuổi, kể cả phụ nữ mang thai"
    m["gate_params"]["G2"]["bao_ve_nhom_de_ton_thuong"] = {"thai_phu": BAO_VE_THAI_PHU}
    m["gate_params"]["G2"]["da_soan"] = {"tl4": "```\nPHIẾU ĐÃ SOẠN — bản Việt\n```"}
    doc = _quy_trinh_main(m)
    i3b, i4 = doc.index(G2Q.TIEU_DE_TL3B), doc.index("\n## TÀI LIỆU 4")
    assert i3b < i4
    assert "PHIẾU ĐÃ SOẠN — bản Việt" in doc[i4:doc.index("## TÀI LIỆU 5")]
    assert G2Q.kiem_bao_ve_nhom(doc, G2Q.nhom_de_ton_thuong(m)) == []


def test_run_g2_auto_khong_nhom_thi_khong_co_3b():
    doc = _quy_trinh_main(copy.deepcopy(META_DA_SOAN))
    assert G2Q.TIEU_DE_TL3B not in doc and "\n## TÀI LIỆU 4" in doc


# ── ma trận đề cương (K17 × 8 nguyên tắc) ───────────────────────────────────

def test_g2_auto_12_vao_o_dao_duc_ton_trong_cua_ma_tran_de_cuong():
    """Tiêu chí phải có ô trong ma trận chấm đề cương — thiếu ánh xạ thì kết quả đo không hiện ở ô nào."""
    import tam_nguyen_tac_de_cuong as TNT

    phan, nt, ly = TNT.ANH_XA_CONG["G2-AUTO-12"]
    assert (phan, nt) == ("daoduc", "ton_trong") and phan in TNT.PHAN and nt in TNT.NT
    assert "CIOMS" in ly
