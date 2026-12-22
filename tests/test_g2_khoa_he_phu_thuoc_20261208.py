"""Khoá hệ cổng G2 (08/12/2026, M1b) — các mô-đun QUYẾT ĐỊNH mà cổng G2 phụ thuộc.

Bác sĩ (08/12/2026): «Hoàn thiện khoá cổng về mặt hệ thống, không liên quan tới BTM». M1 (`test_g2_khoa_he_dot_bien_
20261208.py`) đã khoá các dòng quyết định của bộ chấm `g2_quality_gate.py` và bộ sinh `run_g2_auto.py`. Đo sổ đột biến
ngày 08/12/2026 cho thấy bảy mô-đun mà G2 dựa vào để ra quyết định hoặc dựng văn bản nộp Hội đồng Đạo đức có 0 hoặc rất
ít mục trong sổ `config/dot_bien_dinh_ky.json`:

- `annex2_quality_gate.py` — ICH E6(R3) Annex 2, nguồn của G2-AUTO-02b (và G1-AUTO-02b): 0 mục;
- `can_cu_dao_duc.py` — căn cứ pháp lý của đơn miễn đồng thuận và kế hoạch quản lý dữ liệu: 0 mục;
- `xung_dot_loi_ich.py` — khai báo xung đột lợi ích, tài trợ, quản trị dữ liệu: 0 mục;
- `ho_so_g2_da_soan.py` — tái lập nguyên văn hồ sơ người đã soạn khi sinh lại: 0 mục;
- `ho_so_hdd_bvqy175.py` — lệnh `kiem` chặn hồ sơ Hội đồng Đạo đức trước khi nộp: 0 mục;
- `ho_so_sau_chap_thuan.py` — văn bản gửi Hội đồng sau chấp thuận: 6 mục;
- `trial_registry.py` — tra đăng ký thử nghiệm (prior art của hồ sơ G2): 0 mục.

Mỗi test dưới đây nhắm ĐÚNG MỘT dòng quyết định; tên test mang mã đột biến `G2P-*` trong sổ. Không nới chốt nào: chỉ
thêm phép thử. Test chạy ngoại tuyến (HttpClient và cờ dữ liệu giả được vá), không đọc sổ lý lịch thật trên máy, không
dữ liệu thật, không PII.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

docx = pytest.importorskip("docx")

import annex2_quality_gate as A2X  # noqa: E402
import can_cu_dao_duc as CCDD  # noqa: E402
import ho_so_g2_da_soan as HSG  # noqa: E402
import test_ho_so_hdd_bvqy175_20261119 as THDD  # noqa: E402
import trial_registry as TR  # noqa: E402
import xung_dot_loi_ich as XDLI  # noqa: E402

from tests.test_ho_so_nguon_chung_20261122 import STUDY as STUDY_NC  # noqa: E402
from tests.test_ho_so_nguon_chung_20261122 import de_tai  # noqa: E402,F401  (fixture dùng lại)
from tools import ho_so_hdd_bvqy175 as HDD  # noqa: E402
from tools import ho_so_nguon_chung as HSC  # noqa: E402
from tools import ho_so_sau_chap_thuan as SCT  # noqa: E402

# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 1. ICH E6(R3) Annex 2 — `annex2_quality_gate.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
_THAT = "Kế hoạch đã viết đầy đủ cho Hội đồng Đạo đức, có người chịu trách nhiệm và thời hạn."
_G2_CHUNG = {k: _THAT for k in A2X.COMMON_G2_FIELDS}
_G2_RWD = {k: _THAT for k in A2X.METHOD_G2_FIELDS["rwd"]}


def _a2(cfg: dict | None, design: str = "rct", stage: str = "G2") -> dict:
    meta = {"gate_params": {"G1": {"annex2": cfg}}} if cfg is not None else {"gate_params": {"G1": {}}}
    return A2X.evaluate(meta, design, stage)


def test_nen_annex2_rwd_du_truong_g2_la_pass():
    """Lượt nền: RCT khai Annex 2 RWD đủ trường G2 ⇒ PASS (các test dưới không «bắt» giả)."""
    r = _a2({"applicable": True, "methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "PASS" and r["missing"] == [] and r["errors"] == []


def test_g2p_a2x_can_cho_dien_viet_hoa_khong_phai_noi_dung():
    """G2P-A2X-CAN: «[CẦN PI ấn định]» không phải nội dung thật."""
    assert A2X._present("[CẦN PI ấn định]") is False
    assert A2X._present("Bản [DỰ THẢO] của kế hoạch") is False


def test_g2p_a2x_pc_str_cho_dien_ho_khac_qua_vi_tu_chung():
    """G2P-A2X-PC-STR: ô chờ điền họ khác («[TO BE COMPLETED]», «___») bị vị từ hợp đồng chung chặn."""
    assert A2X._present("[TO BE COMPLETED]") is False
    assert A2X._present("___") is False
    assert A2X._present(_THAT) is True


def test_g2p_a2x_pc_list_moi_phan_tu_phai_that():
    """G2P-A2X-PC-LIST: danh sách chỉ chứa ô chờ điền không phải nội dung."""
    assert A2X._present(["[CẦN bổ sung]"]) is False
    assert A2X._present({"x": "[CẦN bổ sung]"}) is False
    assert A2X._present([_THAT]) is True


def test_g2p_a2x_false_khong_phai_noi_dung():
    """G2P-A2X-FALSE: giá trị False không được tính là trường đã điền."""
    assert A2X._present(False) is False
    r = _a2({"applicable": True, "methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD, "data_governance": False})
    assert r["status"] == "BLOCK" and any(m.startswith("data_governance") for m in r["missing"])


def test_g2p_a2x_khong_rct_khai_ap_dung_la_block():
    """G2P-A2X-KHONG-RCT: khai Annex 2 cho thiết kế không phải RCT ⇒ BLOCK có lỗi."""
    r = _a2({"applicable": True, "methodologies": ["rwd"]}, design="cohort")
    assert r["status"] == "BLOCK" and r["errors"]


def test_g2p_a2x_rct_thiet_ke_khac_khong_khai_la_khong_ap_dung():
    """G2P-A2X-RCT: thiết kế không phải RCT, không khai ⇒ NOT_APPLICABLE (không đòi khai)."""
    assert _a2(None, design="cohort")["status"] == "NOT_APPLICABLE"


def test_g2p_a2x_chua_khai_rct_la_can_khai():
    """G2P-A2X-CHUA-KHAI: RCT chưa khai ⇒ NEEDS_DECLARATION, không suy «không áp dụng»."""
    assert _a2(None)["status"] == "NEEDS_DECLARATION"
    assert _a2({"applicable": False})["status"] == "NOT_APPLICABLE"


def test_g2p_a2x_app_methods_co_methodology_la_da_khai():
    """G2P-A2X-APP-METHODS: chỉ khai methodologies (không khoá applicable) ⇒ coi là áp dụng và chấm trường."""
    r = _a2({"methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "PASS" and r["applicable"] is True


def test_g2p_a2x_mau_thuan_applicable_false_co_methodology():
    """G2P-A2X-MAU-THUAN: applicable=false nhưng có methodology ⇒ BLOCK lỗi mâu thuẫn."""
    r = _a2({"applicable": False, "methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "BLOCK" and any("mâu thuẫn" in e for e in r["errors"])


def test_g2p_a2x_chua_chon_methodology():
    """G2P-A2X-CHUA-CHON: applicable=true mà chưa chọn methodology ⇒ BLOCK."""
    r = _a2({"applicable": True, **_G2_CHUNG})
    assert r["status"] == "BLOCK" and any("chưa chọn methodology" in e for e in r["errors"])


def test_g2p_a2x_stage_g2_doi_truong_g2():
    """G2P-A2X-STAGE: giai đoạn G2 đòi trường G2, không đòi trường G1."""
    r = _a2({"applicable": True, "methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD})
    assert not any(m.split(":")[0] in A2X.COMMON_G1_FIELDS for m in r["missing"])
    r1 = _a2({"applicable": True, "methodologies": ["rwd"], **_G2_CHUNG, **_G2_RWD}, stage="G1")
    assert r1["status"] == "BLOCK"


def test_g2p_a2x_method_fields_rwd_doi_truong_rieng():
    """G2P-A2X-METHOD-FIELDS: RWD đòi thêm quyền truy cập và quản trị dữ liệu."""
    r = _a2({"applicable": True, "methodologies": ["rwd"], **_G2_CHUNG})
    keys = {m.split(":")[0] for m in r["missing"]}
    assert r["status"] == "BLOCK" and {"access_and_permissions", "data_governance"} <= keys


def test_g2p_a2x_errors_va_unknown_methodology_la_lo_block():
    """G2P-A2X-ERRORS + G2P-A2X-UNKNOWN + G2P-A2X-GIAO: methodology lạ ⇒ lỗi, BLOCK, không sập."""
    r = _a2({"applicable": True, "methodologies": ["rwd", "abc"], **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "BLOCK"
    assert "methodology không hợp lệ: abc" in r["errors"]
    assert r["methods"] == ["rwd"]


def test_g2p_a2x_chuoi_methodology_la_mot_phan_tu():
    """G2P-A2X-CHUOI: methodologies là một chuỗi «rwd» ⇒ một phần tử, không tách ký tự."""
    r = _a2({"applicable": True, "methodologies": "rwd", **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "PASS" and r["methods"] == ["rwd"]


def test_g2p_a2x_lower_khong_phan_biet_hoa_thuong():
    """G2P-A2X-LOWER: «RWD» viết hoa vẫn là methodology hợp lệ."""
    r = _a2({"applicable": True, "methodologies": ["RWD"], **_G2_CHUNG, **_G2_RWD})
    assert r["status"] == "PASS" and r["methods"] == ["rwd"]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2. Căn cứ đạo đức/pháp lý dùng chung — `can_cu_dao_duc.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def test_g2p_cc_sai_fn_va_dau_hieu_nhan_dien_ca_ba_dau_hieu():
    """G2P-CC-SAI-FN + G2P-CC-SAI-DAU-HIEU: nhận diện căn cứ sai TT43 Điều 15, Helsinki §29 và «§ 29»."""
    assert CCDD.can_cu_sai("Thông tư 43/2024/TT-BYT Điều 15") is True
    assert CCDD.can_cu_sai("Helsinki §29") is True
    assert CCDD.can_cu_sai("Helsinki § 29") is True
    assert CCDD.can_cu_sai(CCDD.CAN_CU_MIEN_DONG_THUAN) is False


def test_g2p_cc_dl_sai_fn_va_luu_tru_sai():
    """G2P-CC-DL-SAI-FN + G2P-CC-LUU-TRU-SAI: nhận diện căn cứ sai về lưu trữ và thông báo vi phạm."""
    assert CCDD.can_cu_du_lieu_sai("72 giờ theo NĐ 356") == ["72 giờ theo NĐ 356"]
    assert CCDD.can_cu_du_lieu_sai("lưu theo 38/2018/TT-BYT") == ["38/2018/TT-BYT"]
    assert CCDD.can_cu_du_lieu_sai(CCDD.HAN_THONG_BAO_VI_PHAM + CCDD.CAN_CU_THOI_HAN_LUU) == []


def test_g2p_cc_can_cu_mien_dong_thuan_dung_dieu_khoan():
    """G2P-CC-HELSINKI-32 + G2P-CC-TT43-D7 + G2P-CC-NGAN: căn cứ miễn đồng thuận đúng điều khoản đã đối chiếu."""
    for van in (CCDD.CAN_CU_MIEN_DONG_THUAN, CCDD.CAN_CU_MIEN_DONG_THUAN_NGAN):
        assert "§32" in van and not CCDD.can_cu_sai(van), van
        assert "Điều 7 khoản 1 điểm b" in van, van


def test_g2p_cc_rut_gon_72h_nd356():
    """G2P-CC-RUT-GON + G2P-CC-72H + G2P-CC-ND356-D28: điều khoản quy trình rút gọn và thông báo vi phạm."""
    assert "Điều 16 khoản 6" in CCDD.CAN_CU_QUY_TRINH_RUT_GON
    assert "72 giờ" in CCDD.HAN_THONG_BAO_VI_PHAM and "Điều 23 khoản 1" in CCDD.HAN_THONG_BAO_VI_PHAM
    assert CCDD.NOI_DUNG_THONG_BAO_VI_PHAM.endswith("Điều 28")


def test_g2p_cc_cioms_du_ba_dieu_kien():
    """G2P-CC-CIOMS-III: đủ ba điều kiện CIOMS 2016 Hướng dẫn 10."""
    assert [k for k, _ in CCDD.BA_DIEU_KIEN_CIOMS] == ["i_khong_kha_thi", "ii_gia_tri_xa_hoi",
                                                      "iii_nguy_co_toi_thieu"]


def test_g2p_cc_dieu_kien_tt43_nam_trong_can_cu():
    """G2P-CC-TT43-DK: căn cứ miễn phải mang đủ vế điều kiện của Điều 7.1.b (đọc bản gốc 22/12/2026)."""
    for chuoi in (CCDD.CAN_CU_MIEN_DONG_THUAN, CCDD.CAN_CU_MIEN_DONG_THUAN_VAN_BAN_NOP):
        assert "khi cần bảo mật thông tin tuyệt đối" in chuoi and "không thể lấy sự chấp thuận)" in chuoi
    assert CCDD.DIEU_KIEN_TT43[0] == "doi_chieu_tt43" and "Điều 7 khoản 1 điểm b" in CCDD.DIEU_KIEN_TT43[1]


def test_g2p_cc_van_ban_nop_khong_co_ky_hieu_doan():
    """G2P-CC-VAN-BAN-NOP: văn bản nộp viết «đoạn 32», không có «§»."""
    assert "§" not in CCDD.CAN_CU_MIEN_DONG_THUAN_VAN_BAN_NOP
    assert "đoạn 32" in CCDD.CAN_CU_MIEN_DONG_THUAN_VAN_BAN_NOP


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3. Xung đột lợi ích, tài trợ, quản trị dữ liệu — `xung_dot_loi_ich.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _xd(g2: dict | None = None, dg: dict | None = None, **them) -> dict:
    meta = {"gate_params": {"G2": g2 or {}}, "data_governance": dg or {}}
    meta.update(them)
    return XDLI.doc(meta)


def test_g2p_xd_chu_can_cho_dien_khong_phai_da_khai():
    """G2P-XD-CHU-CAN: «[CẦN…]» trong khối COI là chưa khai."""
    assert XDLI._chu("[CẦN khai báo]") == ""
    assert _xd({"coi": {"summary": "[CẦN khai báo — xem Tài liệu 8]"}})["tom_tat"] == ""


def test_g2p_xd_chu_tobe_cho_dien_tieng_anh_khong_phai_da_khai():
    """G2P-XD-CHU-TOBE: «[TO BE COMPLETED]» là chưa khai."""
    assert XDLI._chu("[TO BE COMPLETED]") == ""


def test_g2p_xd_tai_tro_vang_giu_o_khai():
    """G2P-XD-TAI-TRO-VANG: chưa khai external_funding ⇒ None và mục C giữ ô khai (không suy «không có tài trợ»)."""
    k = _xd()
    assert k["tai_tro_ngoai"] is None
    assert f"Tài trợ bổ sung: {XDLI.O_TAI_TRO_BO_SUNG}" in XDLI.muc_c(k)


def test_g2p_xd_muc_c_chi_khong_co_khi_da_khai_false():
    """G2P-XD-MUC-C: chỉ khai external_funding=false mới in «Không có»/«Không áp dụng»."""
    chua = XDLI.muc_c({"tai_tro_ngoai": None})
    assert "Tài trợ bổ sung: Không có" not in chua and "Không áp dụng" not in chua
    c = XDLI.muc_c({"tai_tro_ngoai": False})
    assert "Tài trợ bổ sung: Không có" in c and "Số hợp đồng (nếu có): Không áp dụng" in c


def test_g2p_xd_muc_d_chua_khai_giu_khung_o_tich():
    """G2P-XD-MUC-D: chưa khai tài trợ ⇒ mục D là khung ô tích, không câu «Không áp dụng»."""
    d = XDLI.muc_d({"tai_tro_ngoai": None})
    assert "☐ Thiết kế nghiên cứu" in d and XDLI.VAI_TRO_KHONG_TAI_TRO[:20] not in d
    assert XDLI.VAI_TRO_KHONG_TAI_TRO[:20] in XDLI.muc_d({"tai_tro_ngoai": False})


def test_g2p_xd_muc_a_b_b2_khong_tich_san_thay_nguoi_ky():
    """G2P-XD-MUC-A/B-KHONG-TICH + G2P-XD-B2-KHONG-TICH: không bộ sinh nào tích sẵn ô khai của người ký."""
    assert "☑" not in XDLI.MUC_A
    assert "☑" not in XDLI.MUC_B
    assert "☑" not in XDLI.muc_b2({})


def test_g2p_xd_coi_don_chua_khai_la_o_khai():
    """G2P-XD-COI-DON: Đơn chưa khai COI ⇒ ô khai, không bao giờ «Không có»."""
    assert XDLI.dong_coi_don({}) == XDLI.O_COI_DON


def test_g2p_xd_de_cuong_khong_cam_ket_khong_co_xung_dot():
    """G2P-XD-DE-CUONG: đề cương nộp không bao giờ ghi «không có xung đột lợi ích»."""
    cau = " ".join(XDLI.cau_de_cuong({})).lower()
    assert "không có xung đột" not in cau and "tự khai và ký" in cau


def test_g2p_xd_chia_se_la_coi_nhu_chua_quyet():
    """G2P-XD-CHIA-SE-DOC + G2P-XD-CHIA-SE-DONG: lựa chọn lạ ⇒ chưa quyết, khuôn có ô chờ bác sĩ chọn."""
    assert _xd(dg={"sharing_choice": "abc"})["chia_se"] == ""
    assert "[CẦN BÁC SĨ CHỌN VÀ BIỆN MINH]" in XDLI.dong_chia_se({"chia_se": "abc"})


def test_g2p_xd_chia_se_tich_dung_mot_o():
    """G2P-XD-CHIA-SE-TICH: lựa chọn đã quyết ⇒ đúng MỘT ô ☑, đúng ô đó."""
    s = XDLI.dong_chia_se({"chia_se": "mo"})
    assert s.count("☑") == 1 and "☑ Mở hoàn toàn" in s


def test_g2p_xd_nhan_cap_va_phan_quyen_doc_tu_chuoi_gop():
    """G2P-XD-NHAN-CAP + G2P-XD-PHAN-QUYEN: đọc «Phân quyền truy cập»/«Phê duyệt quyền» từ chuỗi gộp DMP."""
    k = _xd(dg={"access": "Phân quyền truy cập: chỉ nhóm nghiên cứu; Phê duyệt quyền: chủ nhiệm đề tài (DMP mục 2)"})
    assert k["phan_quyen"] == "chỉ nhóm nghiên cứu"
    assert k["cap_quyen"] == "chủ nhiệm đề tài" and k["nhan_cap_quyen"] == "Phê duyệt quyền"


def test_g2p_xd_ho_so_kem_chi_nhan_muc_that():
    """G2P-XD-HO-SO-KEM: bỏ mục rỗng và ô chờ điền khỏi danh sách hồ sơ kèm."""
    assert _xd({"checklist_extra": ["", "[CẦN thêm]", "Bản khai xung đột lợi ích"]})["ho_so_kem"] == [
        "Bản khai xung đột lợi ích"]


def test_g2p_xd_thoi_han_chi_in_can_cu_khi_da_chot():
    """G2P-XD-THOI-HAN: chưa chốt thời hạn lưu ⇒ không gắn căn cứ thời hạn."""
    assert "CĂN-CỨ-THỬ" not in XDLI.dong_luu_tru({}, "[CẦN]", False, "CĂN-CỨ-THỬ")
    assert "CĂN-CỨ-THỬ" in XDLI.dong_luu_tru({}, "2 năm", True, "CĂN-CỨ-THỬ")


def test_g2p_xd_the_nguon_cuoi_bi_bo():
    """G2P-XD-THE-NGUON: thẻ «(DMP …)» cuối chuỗi gộp không lọt vào giá trị."""
    assert XDLI.tach_chuoi_gop("Nơi lưu: máy chủ A; Sao lưu: hằng tuần (DMP mục 4)") == {
        "Nơi lưu": "máy chủ A", "Sao lưu": "hằng tuần"}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4. Văn bản G2 đã soạn — `ho_so_g2_da_soan.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _g2meta(**g2) -> dict:
    return {"gate_params": {"G2": g2}}


def test_g2p_hg_chu_can_khoa_ngu_nghia_cho_dien_la_vang():
    """G2P-HG-CHU-CAN: khoá ngữ nghĩa chỉ là «[CẦN…]» ⇒ rỗng."""
    assert HSG.gia_tri(_g2meta(so_ban_nop="[CẦN số bản]"), "gate_params", "G2", "so_ban_nop") == ""
    assert HSG.gia_tri(_g2meta(so_ban_nop="02 bản"), "gate_params", "G2", "so_ban_nop") == "02 bản"


def test_g2p_hg_cho_o_van_ban_da_soan_giu_o_sau_phe_duyet():
    """G2P-HG-CHO-O: văn bản đã soạn giữ nguyên ô sau phê duyệt hợp lệ ở đầu."""
    van = "[CẦN SỐ QUYẾT ĐỊNH HỘI ĐỒNG]\nPhiếu đồng ý đã soạn."
    assert HSG.khoi_da_soan(_g2meta(da_soan={"tl4": van})) == {"tl4": van}


def test_g2p_hg_khoi_hop_le_va_khoi_la():
    """G2P-HG-KHOI-HOP-LE + G2P-HG-KHOI-LA: tên khối gõ sai không được dùng và được báo."""
    m = _g2meta(da_soan={"tl4": "Phiếu đã soạn.", "tl99": "Khối gõ sai."})
    assert HSG.khoi_da_soan(m) == {"tl4": "Phiếu đã soạn."}
    assert HSG.khoi_la(m) == ["tl99"]


def test_g2p_hg_trds_chi_so_truong():
    """G2P-HG-TRDS-SO: khoá WHO TRDS không phải số bị bỏ (không sập)."""
    assert HSG.trds_md(_g2meta(trds_md={"5": "Giá trị 5", "ab": "Lạ"})) == {5: "Giá trị 5"}


def test_g2p_hg_ngay_phien_ban_khai_thang_ngay_chay_va_doi_dung():
    """G2P-HG-NGAY-KHAI + G2P-HG-NGAY-DAO: ngày đã khai thắng ngày chạy; đổi đúng DD/MM/YYYY."""
    assert HSG.ngay_phien_ban(_g2meta(ngay_phien_ban="2026-12-08"), "2026-01-31") == ("2026-12-08", "08/12/2026")


def test_g2p_hg_ten_ngan_hoi_dong():
    """G2P-HG-TEN-HD: bỏ phần tên bệnh viện khỏi tên ngắn Hội đồng."""
    assert HSG.ten_ngan_hoi_dong("Hội đồng Y đức Bệnh viện Quân y 175") == "Hội đồng Y đức"


def test_g2p_hg_nguyen_van_khong_gop_khoang_trang():
    """G2P-HG-NGUYEN-VAN: văn bản người soạn giữ nguyên khoảng trắng và thụt lề."""
    bv = HSG.BaoVe()
    van = "Dòng   một\n    dòng thụt lề"
    assert bv.chen(bv.nguyen_van(van)) == van


def test_g2p_hg_long_ma_thay_het():
    """G2P-HG-LONG-MA: mã giữ chỗ lồng trong khối khác được thay hết."""
    bv = HSG.BaoVe()
    trong = bv.nguyen_van("X")
    assert bv.chen(bv.sinh(f"[{trong}]")) == "[X]"


def test_g2p_hg_trds_chi_thay_truong_da_soan_va_bo_dong_cu():
    """G2P-HG-TRDS-CHI-TRUONG + G2P-HG-TRDS-BO-CU: chỉ thay trường đã soạn, bỏ giá trị cũ của trường đó."""
    bv = HSG.BaoVe()
    van = "Trường 4 — Nhà tài trợ:\n  cũ bốn\n\nTrường 5 — Liên hệ:\n  cũ năm\n\nHết"
    ra = bv.chen(HSG.ap_trds(van, {5: "  mới năm"}, bv), gop_khoang_trang=False)
    assert "cũ bốn" in ra and "mới năm" in ra and "cũ năm" not in ra


def test_g2p_hg_dang_ky_chua_tra_that_khong_dung():
    """G2P-HG-DK-CHUA-TRA: checkpoint chưa từng tra thật ⇒ None (không dựng kết quả «đã tra»)."""
    assert HSG.dang_ky_tu_checkpoint({"clinicaltrials": {"checked": False, "n_trials": 0}}) is None
    assert HSG.dang_ky_tu_checkpoint({"clinicaltrials": {"checked": True, "n_trials": 2}})["checked"] is True


def test_g2p_hg_than_tai_lieu_vang_giu_nguyen():
    """G2P-HG-THAN-VANG: không có «## TÀI LIỆU N» ⇒ trả nguyên văn bản (không sập)."""
    bv = HSG.BaoVe()
    assert HSG.thay_than_tai_lieu("Không có tài liệu nào.", 4, "Thân mới", bv) == "Không có tài liệu nào."


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 5. Lệnh `kiem` hồ sơ Hội đồng Đạo đức BVQY175 — `ho_so_hdd_bvqy175.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
S_HD = "gia-dinh-khoa-he"
_LAP_LUAN = {"i_khong_kha_thi": "Lập luận (i) đã viết.", "ii_gia_tri_xa_hoi": "Lập luận (ii) đã viết.",
             "iii_nguy_co_toi_thieu": "Lập luận (iii) đã viết."}


@pytest.fixture(scope="module")
def _ho_so_sach_goc(tmp_path_factory) -> Path:
    """Dựng MỘT LẦN hồ sơ hồi cứu xin miễn ICF, đã trích + dựng Word, lập luận CIOMS và cờ dữ liệu đã xác nhận."""
    tmp = tmp_path_factory.mktemp("hdd_sach")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("EBM_HO_SO_CA_NHAN_BVQY175", str(tmp / "khong_co_so_ly_lich"))
        THDD._tao_bo_mau_gia(tmp / "mau")
        mp.setenv("EBM_MAU_HDD_BVQY175", str(tmp / "mau"))
        mp.delenv(HDD.ENV_EMAIL_THU_KY, raising=False)
        er = THDD._tao_de_tai_hoi_cuu(tmp, S_HD)
        with contextlib.redirect_stdout(io.StringIO()):
            j = THDD._trich(er, S_HD)
            assert THDD._dung(er, S_HD) == 0

        def sua(d: dict) -> None:
            d["mien_icf"]["ba_dieu_kien_cioms"] = dict(_LAP_LUAN)
            d["mien_icf"]["doi_chieu_tt43"] = "Trường hợp không thể lấy sự chấp thuận, đã lập luận."
            d["mien_icf"].setdefault("co_do", {})["co_du_lieu_ca_nhan_nhan_dang_duoc"] = True
            d["mien_icf"]["co_do"]["co_tiep_xuc_nguoi_tham_gia"] = False

        THDD._sua_json(j, sua)
        t0 = min(p.stat().st_mtime for p in j.parent.glob("*.docx"))
        os.utime(j, (t0 - 100, t0 - 100))
    return er


@pytest.fixture()
def ho_so(_ho_so_sach_goc, tmp_path, monkeypatch) -> Path:
    """Bản sao riêng của hồ sơ sạch; ô JSON và văn bản Word được coi là đã điền (vá `ba_loai_hdd`, `_van_ban_tep`)."""
    er = tmp_path / "exports"
    shutil.copytree(_ho_so_sach_goc, er)
    monkeypatch.setenv("EBM_HO_SO_CA_NHAN_BVQY175", str(tmp_path / "khong_co_so_ly_lich"))
    monkeypatch.setattr(HDD, "ba_loai_hdd", lambda d, so=None: {"a": [], "b": [], "c": []})
    monkeypatch.setattr(HDD, "_van_ban_tep", lambda p: "Văn bản đã hoàn thiện.")
    return er


def _json_hd(er: Path) -> Path:
    return er / S_HD / "ho_so_hdd" / "HO_SO_HDD_BVQY175.json"


def _sua_giu_moc(er: Path, ham) -> None:
    """Sửa JSON nhưng giữ JSON cũ hơn Word (không kích hoạt «CŨ HƠN JSON»)."""
    j = _json_hd(er)
    t = j.stat().st_mtime
    THDD._sua_json(j, ham)
    os.utime(j, (t, t))


def _sua_meta(er: Path, ham) -> None:
    p = er / S_HD / "study_meta.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    ham(m)
    p.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")


def _kiem(er: Path) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = THDD._kiem(er, S_HD)
    return rc, buf.getvalue()


def test_nen_ho_so_sach_kiem_ma_0(ho_so):
    """Lượt nền: hồ sơ sạch ⇒ mã 0 «Sạch» (mỗi test dưới chỉ gây đúng một vấn đề)."""
    rc, out = _kiem(ho_so)
    assert rc == 0 and "Sạch" in out, out[-1500:]


def test_g2p_hd_ma_chua_trich_khong_do_duoc(tmp_path):
    """G2P-HD-MA-CHUA-TRICH: chưa có JSON hồ sơ ⇒ mã 2 «KHÔNG ĐO ĐƯỢC», không xanh."""
    rc, out = _kiem(tmp_path / "exports")
    assert rc == 2 and "KHÔNG ĐO ĐƯỢC" in out


def test_g2p_hd_khoa_bat_buoc(ho_so):
    """G2P-HD-KHOA-BB: JSON thiếu khoá bắt buộc ⇒ vấn đề."""
    _sua_giu_moc(ho_so, lambda d: d.pop("phu_luc_11"))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "THIẾU khoá bắt buộc: phu_luc_11" in out


def test_g2p_hd_xor_icf_va_mien_co_icf(ho_so):
    """G2P-HD-XOR-ICF + G2P-HD-MIEN-CO-ICF: vừa có ICF vừa có đơn miễn, lại đang xin miễn ⇒ hai vấn đề logic."""
    _sua_giu_moc(ho_so, lambda d: d.__setitem__("icf", {"ban": "phiếu đồng ý"}))
    rc, out = _kiem(ho_so)
    assert rc == 1
    assert "ĐÚNG MỘT trong hai" in out
    assert "icf_waiver_requested=true nhưng JSON vẫn có khối icf" in out


def test_g2p_hd_khong_mien_co_don(ho_so):
    """G2P-HD-KHONG-MIEN-CO-DON: không xin miễn nhưng JSON có đơn miễn ⇒ vấn đề."""
    _sua_meta(ho_so, lambda m: m["gate_params"]["G2"].__setitem__("icf_waiver_requested", False))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "icf_waiver_requested=false nhưng JSON lại có mien_icf" in out


def test_g2p_hd_lech_ten_de_tai(ho_so):
    """G2P-HD-LECH-TEN: tên đề tài trong JSON khác study_meta ⇒ vấn đề."""
    _sua_meta(ho_so, lambda m: m.__setitem__("title", "Tên đề tài đã đổi"))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "LỆCH TÊN ĐỀ TÀI" in out


def test_g2p_hd_a9_hoi_cuu(ho_so):
    """G2P-HD-A9: hồi cứu dữ liệu sẵn có mà Phụ lục 10/A9 «Không» ⇒ vấn đề."""
    _sua_giu_moc(ho_so, lambda d: d["phu_luc_10"]["phan_ba"]["A"]["A9"].__setitem__("gia_tri", False))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "Phụ lục 10/A9 lại đánh 'Không'" in out


def test_g2p_hd_rut_gon_a(ho_so):
    """G2P-HD-RUT-GON-A: Phụ lục 10 «Có» ở A1 ⇒ không được quy trình rút gọn."""
    _sua_giu_moc(ho_so, lambda d: d["phu_luc_10"]["phan_ba"]["A"]["A1"].__setitem__("gia_tri", True))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "không được xét theo quy trình rút gọn" in out


def test_g2p_hd_rut_gon_c4(ho_so):
    """G2P-HD-RUT-GON-C4: Phụ lục 10 C4 thử nghiệm can thiệp ⇒ không đủ tiêu chuẩn rút gọn."""
    _sua_giu_moc(ho_so, lambda d: d["phu_luc_10"]["phan_nam"]["C4_thu_nghiem_thuoc_can_thiep"].__setitem__(
        "gia_tri", True))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "C4 «Có» — không đủ tiêu chuẩn quy trình rút gọn" in out


@pytest.mark.parametrize("gia_tri", ["", HDD.CAN_BO_SUNG])
def test_g2p_hd_tt43_chua_noi_truong_hop_mien(ho_so, gia_tri):
    """G2P-HD-TT43-DK: đơn miễn chưa nói thuộc trường hợp nào của Thông tư 43 ⇒ còn việc."""
    _sua_giu_moc(ho_so, lambda d: d["mien_icf"].__setitem__("doi_chieu_tt43", gia_tri))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "chưa nói đề tài thuộc trường hợp miễn nào của Thông tư 43" in out


def test_g2p_hd_don_mien_in_doi_chieu_tt43(tmp_path):
    """G2P-HD-TT43-IN: đơn Word in đủ đoạn đối chiếu Thông tư 43 sau ba điều kiện CIOMS; vắng ⇒ ô [CẦN …]."""
    d = {"mien_icf": {"ten_de_tai": "X", "ba_dieu_kien_cioms": dict(_LAP_LUAN), "doi_chieu_tt43": "Đoạn đối chiếu."}}
    def chu(ho: dict, ten: str) -> str:
        return "\n".join(p.text for p in docx.Document(HDD.dung_mien_icf(tmp_path / ten, ho)).paragraphs)
    van = chu(d, "a.docx")
    assert van.index("Lập luận (iii) đã viết.") < van.index("Điều 7 khoản 1 điểm b Thông tư 43/2024/TT-BYT:")
    assert van.index("Điều 7 khoản 1 điểm b Thông tư 43/2024/TT-BYT:") < van.index("Đoạn đối chiếu.")
    d["mien_icf"].pop("doi_chieu_tt43")
    sau = chu(d, "b.docx").split("Điều 7 khoản 1 điểm b Thông tư 43/2024/TT-BYT:")[1]
    assert sau.strip().startswith(HDD.CAN_BO_SUNG)


def test_g2p_hd_cioms_chua_du_ba_dieu_kien(ho_so):
    """G2P-HD-CIOMS: đơn miễn thiếu một lập luận CIOMS ⇒ còn việc."""
    _sua_giu_moc(ho_so, lambda d: d["mien_icf"]["ba_dieu_kien_cioms"].__setitem__("ii_gia_tri_xa_hoi", ""))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "chưa lập luận đủ ba điều kiện CIOMS" in out


def test_g2p_hd_co_khong_trung_thuc(ho_so):
    """G2P-HD-TRUNG-THUC: quy trình có bảng nối mã mà cờ khai «không xác định được» ⇒ vấn đề trung thực."""
    _sua_giu_moc(ho_so, lambda d: d["mien_icf"]["co_do"].__setitem__("co_du_lieu_ca_nhan_nhan_dang_duoc", False))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "CỜ KHÔNG TRUNG THỰC" in out


def test_g2p_hd_co_chua_xac_nhan(ho_so):
    """G2P-HD-CO-CHUA-XAC-NHAN: cờ «dữ liệu xác định được» chưa xác nhận ⇒ còn việc."""
    _sua_giu_moc(ho_so, lambda d: d["mien_icf"]["co_do"].__setitem__("co_du_lieu_ca_nhan_nhan_dang_duoc", None))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "cờ «dữ liệu xác định được» chưa xác nhận" in out


def test_g2p_hd_tiep_xuc_nguoi_tham_gia(ho_so):
    """G2P-HD-TIEP-XUC: đơn miễn mà có tiếp xúc trực tiếp người tham gia ⇒ còn việc kiểm điều kiện (i)."""
    _sua_giu_moc(ho_so, lambda d: d["mien_icf"]["co_do"].__setitem__("co_tiep_xuc_nguoi_tham_gia", True))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "có tiếp xúc trực tiếp người tham gia" in out


def test_g2p_hd_dau_nguon_doi(ho_so):
    """G2P-HD-DAU-NGUON: nguồn đã chốt đổi sau lượt trích ⇒ còn việc trích lại."""
    _sua_giu_moc(ho_so, lambda d: d["meta"].__setitem__("dau_nguon", "0000000000000000"))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "đổi sau lượt trích" in out


def test_g2p_hd_lech_doi_chieu(ho_so, monkeypatch):
    """G2P-HD-LECH-DOI-CHIEU: có chỗ lệch giữa đề cương, gói G2 và hồ sơ ⇒ vấn đề."""
    monkeypatch.setattr(HDD.HSC, "tom_tat_doi_chieu", lambda dong: (0, 1, 0))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "ĐỐI CHIẾU NHẤT QUÁN: 1 chỗ lệch" in out


def test_g2p_hd_word_cu_hon_json(ho_so):
    """G2P-HD-CU-HON: JSON sửa sau khi dựng Word ⇒ chưa sạch, báo «CŨ HƠN JSON»."""
    j = _json_hd(ho_so)
    t1 = max(p.stat().st_mtime for p in j.parent.glob("*.docx"))
    os.utime(j, (t1 + 100, t1 + 100))
    rc, out = _kiem(ho_so)
    assert rc == 1 and "CŨ HƠN JSON" in out


def test_g2p_hd_thieu_tep_bat_buoc(ho_so):
    """G2P-HD-THIEU-TEP: thiếu Mẫu 4 (đơn) ⇒ còn việc «thiếu tệp»."""
    for p in (ho_so / S_HD / "ho_so_hdd").glob("MAU4_*.docx"):
        p.unlink()
    rc, out = _kiem(ho_so)
    assert rc == 1 and "thiếu tệp" in out and "Mẫu 4 (đơn)" in out


def test_g2p_hd_dau_noi_bo_con_trong_word(ho_so, monkeypatch):
    """G2P-HD-DAU-NOI-BO: Word còn «[GÓI KÝ: …]» ⇒ vấn đề."""
    monkeypatch.setattr(HDD, "_van_ban_tep", lambda p: "Chữ ký [GÓI KÝ: chữ ký chủ nhiệm]")
    rc, out = _kiem(ho_so)
    assert rc == 1 and "còn dấu nội bộ chưa giải" in out


def test_g2p_hd_dau_vet_may_la_van_de_va_ma_1(ho_so, monkeypatch):
    """G2P-HD-DAU-VET + G2P-HD-MA-VAN-DE: dấu vết máy là vấn đề; có vấn đề ⇒ mã 1 dù không còn việc nào khác."""
    monkeypatch.setattr(HDD, "_van_ban_tep", lambda p: "Xem tệp ke_hoach.md để biết thêm.")
    rc, out = _kiem(ho_so)
    assert "DẤU VẾT MÁY" in out
    assert rc == 1


def test_g2p_hd_markdown_tho_trong_phieu_thu_thap(ho_so, monkeypatch):
    """G2P-HD-MARKDOWN: phiếu thu thập còn dòng bảng markdown ⇒ vấn đề."""
    monkeypatch.setattr(HDD, "_van_ban_tep",
                        lambda p: "| STT | Biến |" if p.name.startswith("PHIEU_THU_THAP_") else "Văn bản.")
    rc, out = _kiem(ho_so)
    assert rc == 1 and "cú pháp markdown thô" in out


def test_g2p_hd_o_can_con_trong_word_la_ma_1(ho_so, monkeypatch):
    """G2P-HD-MA-CON-CAN: còn ô «[CẦN…]» trong Word ⇒ mã 1 (không «Sạch»)."""
    monkeypatch.setattr(HDD, "_van_ban_tep", lambda p: "Ngày làm đơn: [CẦN BỔ SUNG]")
    rc, out = _kiem(ho_so)
    assert rc == 1 and "Sạch" not in out


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 6. Hồ sơ gửi Hội đồng sau chấp thuận — `ho_so_sau_chap_thuan.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _nguon(qc=None, c4=None, design: str = "cross_sectional") -> SimpleNamespace:
    hdd = {"phu_luc_11": {"quy_che_dac_biet": {"thu_nghiem_lam_sang": {"gia_tri": qc}}},
           "phu_luc_10": {"phan_nam": {"C4_thu_nghiem_thuoc_can_thiep": {"gia_tri": c4}}}}
    meta: dict = {}
    o = meta
    for k in HSC.KHOI_HDD[:-1]:
        o = o.setdefault(k, {})
    o[HSC.KHOI_HDD[-1]] = hdd
    return SimpleNamespace(meta=meta, thiet_ke_ma=design)


def test_g2p_sc_qc_co_thuoc_dieu_6_khoan_1_diem_a():
    """G2P-SC-QC-CO: Phụ lục 11 «Thử nghiệm lâm sàng» Có ⇒ True (kể cả thiết kế ghi quan sát)."""
    assert SCT.pham_vi_thu_nghiem(_nguon(qc=True))[0] is True


def test_g2p_sc_c4_co_ma_pl11_chua_khai_la_chua_xac_dinh():
    """G2P-SC-C4-CO: C4 Có, Phụ lục 11 chưa khai ⇒ None (không đoán theo thiết kế)."""
    assert SCT.pham_vi_thu_nghiem(_nguon(c4=True))[0] is None


def test_g2p_sc_c4_khong_la_khong_thuoc_pham_vi():
    """G2P-SC-C4-KHONG: C4 Không ⇒ False, kể cả thiết kế RCT."""
    assert SCT.pham_vi_thu_nghiem(_nguon(c4=False, design="rct"))[0] is False


def test_g2p_sc_gia_tri_chi_nhan_bool():
    """G2P-SC-GIA-TRI-BOOL: câu trả lời không phải bool (chuỗi «Không») ⇒ chưa khai."""
    assert SCT._gia_tri_khai({"gia_tri": "Không"}) is None
    assert SCT._gia_tri_khai({"gia_tri": False}) is False


def test_g2p_sc_qd_va_khoa_du_lieu_chua_co_khong_tu_ghi(de_tai):  # noqa: F811
    """G2P-SC-QD-CHUA-CO + G2P-SC-KHOA-DL: chưa có quyết định/ngày khoá ⇒ dữ kiện cần nhập, không tự ghi."""
    d = SCT.trich(de_tai(), STUDY_NC, {})
    assert d["chung"]["quyet_dinh_chap_thuan"].startswith(HSC.TIEN_TO_CAN_NHAP)
    assert d["ket_qua"]["b_du_lieu"][0].startswith(HSC.TIEN_TO_CAN_NHAP)
    assert "đã khoá" not in d["ket_qua"]["b_du_lieu"][0]


def test_g2p_sc_dau_vet_trang_thai_va_o_can(tmp_path):
    """G2P-SC-VET-TRANG-THAI + G2P-SC-VET-CAN: nhãn trạng thái máy và «[CẦN …]» trong văn bản nộp là dấu vết."""
    p = tmp_path / "van_ban.docx"
    tl = docx.Document()
    tl.add_paragraph("Trạng thái dữ liệu: PENDING_G5.")
    tl.add_paragraph("Ngày ký: [CẦN BỔ SUNG].")
    tl.save(str(p))
    vet = SCT.dau_vet_may(p)
    assert any(v.startswith("nhãn trạng thái máy") for v in vet)
    assert "dấu nội bộ «[CẦN …]»" in vet


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 7. Tra đăng ký thử nghiệm — `trial_registry.py`
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
class _HttpGia:
    """HttpClient giả: trả lần lượt các phản hồi cho sẵn; phản hồi là Exception thì ném."""

    phan_hoi: list = []
    so_lan = 0

    def __init__(self):
        type(self).so_lan += 1

    def get_json(self, url, params=None):
        r = type(self).phan_hoi.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture()
def http_gia(monkeypatch):
    import app.utils.http as http_mod
    from app.config import settings

    _HttpGia.phan_hoi = []
    _HttpGia.so_lan = 0
    monkeypatch.setattr(http_mod, "HttpClient", _HttpGia)
    monkeypatch.setattr(settings, "use_mock_sources", False)
    return settings


def test_g2p_tr_truy_van_rong_khong_goi_mang(http_gia):
    """G2P-TR-RONG: truy vấn rỗng ⇒ «chưa tra», lý do «truy vấn rỗng», không gọi mạng."""
    r = TR.check_trial_registry("   ")
    assert r["checked"] is False and r["error"] == "truy vấn rỗng" and _HttpGia.so_lan == 0


def test_g2p_tr_che_do_du_lieu_gia_khong_tra(http_gia, monkeypatch):
    """G2P-TR-MOCK: chế độ dữ liệu giả ⇒ không tra, không bịa «đã tra»."""
    monkeypatch.setattr(http_gia, "use_mock_sources", True)
    _HttpGia.phan_hoi = [{"totalCount": 3, "studies": []}, {"totalCount": 1}]
    r = TR.check_trial_registry("heart failure")
    assert r["checked"] is False and "USE_MOCK_SOURCES" in r["error"] and _HttpGia.so_lan == 0


def test_g2p_tr_tong_so_khong_phai_so_nguyen_la_chua_tra(http_gia):
    """G2P-TR-CHECKED-INT: phản hồi không có totalCount ⇒ «chưa tra»."""
    _HttpGia.phan_hoi = [{"studies": []}, {"totalCount": 0}]
    assert TR.check_trial_registry("heart failure")["checked"] is False


def test_g2p_tr_loi_lenh_goi_thu_hai_dat_lai_n_trials(http_gia):
    """G2P-TR-RESET: lệnh gọi thứ hai lỗi ⇒ n_trials về None (không giữ số của lệnh gọi đầu)."""
    _HttpGia.phan_hoi = [{"totalCount": 12, "studies": []}, RuntimeError("mạng đứt")]
    r = TR.check_trial_registry("heart failure")
    assert r["checked"] is False and r["n_trials"] is None


def test_g2p_tr_hien_thi_chua_tra_khong_doc_thanh_trong():
    """G2P-TR-BANG/REFS/CONSOLE-CHUA-TRA: ba lối hiển thị nói «chưa tra», không bao giờ «đã tra, 0 hồ sơ»."""
    chua = {"checked": False, "query": "heart failure", "n_trials": None, "error": "mạng đứt"}
    bang = TR.format_prior_art_table(chua)
    assert "ĐÃ TRA THẬT" not in bang and TR.NOT_CHECKED_LABEL in bang
    assert TR.format_prior_art_refs(chua).startswith(f"[{TR.NOT_CHECKED_LABEL}")
    con = TR.console_summary(chua)
    assert TR.NOT_CHECKED_LABEL in con[0] and not any("Đã tra thật" in x for x in con)


def test_g2p_tr_checkpoint_chua_tra_giu_ba_trang_thai():
    """G2P-TR-CP-N + G2P-TR-CP-LOI + G2P-TR-CP-VIEC: checkpoint chưa tra ⇒ n_trials None, có lý do và việc tự tra."""
    cp = TR.checkpoint_block({"checked": False, "query": "heart failure", "n_trials": 5, "error": "mạng đứt"})
    assert cp["n_trials"] is None and cp["error"] == "mạng đứt"
    assert cp["pending_action"] and TR.NOT_CHECKED_LABEL in cp["pending_action"]
