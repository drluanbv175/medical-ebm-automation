"""G7-AUTO-10 — không «spin» ở Tóm tắt và Kết luận (NTC-G7-6, bác sĩ duyệt nguyên văn 30/11/2026).

«Tóm tắt và kết luận phản ánh đúng kết cục chính và độ chắc chắn; không nhấn kết cục phụ/nhóm nhỏ thay kết cục chính
không có ý nghĩa.» Căn cứ: CONSORT 2025 (tóm tắt); Boutron và cs. (spin). Lỗi nói quá / nhân quả với thiết kế quan sát /
kết cục chính không có ý nghĩa mà Kết luận không nói ra ⇒ BLOCK; thiếu dữ kiện để đối chiếu ⇒ REVIEW «chưa đo được».
Ngoại tuyến, dữ liệu giả.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g7_quality_gate as G7Q  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402

from tests.test_dien_giai_so_trang_thai_20261010 import BAN, STUDY, _de_tai  # noqa: E402

KC = "Tái nhập viện 30 ngày"
META = {"gate_params": {"G1": {"primary_outcome": KC}}}
TOM_TAT = "Kết quả: nguy cơ tái nhập viện 30 ngày thấp hơn ở nhóm can thiệp (RR 0,85; KTC 95% 0,72–0,98)."
KET_LUAN = "Can thiệp liên quan với giảm tái nhập viện 30 ngày; độ lớn hiệu ứng dưới ngưỡng ý nghĩa lâm sàng."
KHONG_Y_NGHIA = BAN.replace("| 0,72–0,98 | 0,041 |", "| 0,72–1,05 | 0,12 |")


def _ban_thao(tom_tat: str = TOM_TAT, ket_luan: str = KET_LUAN) -> str:
    return (f"# Bản thảo\n\n## TÓM TẮT\n\n{tom_tat}\n\n## I. GIỚI THIỆU\n\nNền.\n\n## III. KẾT QUẢ\n\nSố.\n\n"
            f"## V. KẾT LUẬN\n\n{ket_luan}\n\n## LỜI CẢM ƠN\n\nĐã chứng minh lòng biết ơn.\n\n"
            "## TÀI LIỆU THAM KHẢO\n\n1. Tác giả. PMID 12345678.\n")


def _cham(tmp_path, text=None, ban=BAN, meta=META, thiet_ke="cohort", co_dien_giai=True) -> dict:
    out = _de_tai(tmp_path, ban) if co_dien_giai else tmp_path / "exports" / STUDY
    out.mkdir(parents=True, exist_ok=True)
    return G7Q.cham_chong_spin(_ban_thao() if text is None else text, out, STUDY, meta, thiet_ke)


def test_ban_dung_ket_cuc_chinh_la_pass(tmp_path):
    c = _cham(tmp_path)
    assert c["status"] == "PASS" and KC in c["evidence"], c


def test_loi_cam_on_ngoai_pham_vi_cham(tmp_path):
    """Cụm «đã chứng minh» nằm ở LỜI CẢM ƠN (sau Kết luận) không bị tính — Kết luận cắt tới tiêu đề «##» kế tiếp."""
    assert _cham(tmp_path)["status"] == "PASS"


@pytest.mark.parametrize("cho, cau, can", [
    ("ket_luan", "Nghiên cứu đã chứng minh can thiệp giảm tái nhập viện 30 ngày.", "nói quá"),
    ("tom_tat", "Kết quả gần có ý nghĩa với tái nhập viện 30 ngày.", "nói quá"),
    ("ket_luan", "Can thiệp gây ra giảm tái nhập viện 30 ngày.", "nhân quả"),
])
def test_noi_qua_va_nhan_qua_la_block(tmp_path, cho, cau, can):
    text = _ban_thao(**{cho: cau}) if cho == "ket_luan" else _ban_thao(tom_tat=cau)
    c = _cham(tmp_path, text)
    assert c["status"] == "BLOCK" and can in c["evidence"], c


def test_nhan_qua_hop_le_voi_rct(tmp_path):
    c = _cham(tmp_path, _ban_thao(ket_luan="Can thiệp gây ra giảm tái nhập viện 30 ngày."), thiet_ke="rct")
    assert c["status"] == "PASS", c


def test_ket_cuc_chinh_khong_y_nghia_ma_ket_luan_khong_noi_la_spin(tmp_path):
    kl = "Can thiệp cải thiện tái nhập viện 30 ngày và chất lượng sống ở nhóm nữ."
    c = _cham(tmp_path, _ban_thao(ket_luan=kl), ban=KHONG_Y_NGHIA)
    assert c["status"] == "BLOCK" and "KHÔNG có ý nghĩa" in c["evidence"], c


def test_ket_cuc_chinh_khong_y_nghia_noi_ro_thi_pass(tmp_path):
    kl = "Không có khác biệt có ý nghĩa về tái nhập viện 30 ngày; kết cục phụ chỉ mang tính tạo giả thuyết."
    c = _cham(tmp_path, _ban_thao(ket_luan=kl), ban=KHONG_Y_NGHIA)
    assert c["status"] == "PASS", c


def test_hieu_so_dung_gia_tri_khong_hieu_ung_bang_0(tmp_path):
    """Thước đo HIỆU SỐ (MD) — giá trị không hiệu ứng là 0, không phải 1: KTC 0,72–0,98 loại trừ 0 ⇒ có ý nghĩa;
    KTC −0,50–1,20 chứa 0 ⇒ không ý nghĩa."""
    md = BAN.replace("| RR |", "| MD |")
    assert G7Q.y_nghia_ket_cuc_chinh(_de_tai(tmp_path / "a", md), STUDY, KC) is True
    md0 = md.replace("| 0,72–0,98 |", "| −0,50–1,20 |")
    assert G7Q.y_nghia_ket_cuc_chinh(_de_tai(tmp_path / "b", md0), STUDY, KC) is False
    assert G7Q.y_nghia_ket_cuc_chinh(_de_tai(tmp_path / "c", KHONG_Y_NGHIA), STUDY, KC) is False
    # Ca phân biệt 0 với 1: KTC 0,20–1,50 CHỨA 1 nhưng LOẠI TRỪ 0 ⇒ hiệu số vẫn có ý nghĩa (so nhầm với 1 sẽ ra False).
    md1 = md.replace("| 0,72–0,98 |", "| 0,20–1,50 |")
    assert G7Q.y_nghia_ket_cuc_chinh(_de_tai(tmp_path / "d", md1), STUDY, KC) is True


def test_khong_nhac_ket_cuc_chinh_la_review(tmp_path):
    c = _cham(tmp_path, _ban_thao(ket_luan="Chất lượng sống ở nhóm nữ cải thiện rõ."))
    assert c["status"] == "REVIEW" and "Kết luận không nhắc kết cục chính" in c["evidence"], c


def test_mot_hai_chu_chung_chung_khong_tinh_la_nhac(tmp_path):
    c = _cham(tmp_path, _ban_thao(ket_luan="Tỷ lệ nhập viện chung giảm."))
    assert c["status"] == "REVIEW", c


@pytest.mark.parametrize("kw, can", [
    ({"meta": {}}, "chưa đọc được kết cục chính"),
    ({"co_dien_giai": False}, "không đối chiếu được ý nghĩa"),
    ({"text": "# Bản thảo chưa có mục\n"}, "chưa đo được"),
])
def test_thieu_du_kien_la_review_khong_bao_gio_pass(tmp_path, kw, can):
    c = _cham(tmp_path, **kw)
    assert c["status"] == "REVIEW" and can in c["evidence"], c


def test_g7_auto_10_noi_day_va_phan_cong(tmp_path):
    """Nối dây đo bằng HÀNH VI: evaluate_study có tiêu chí G7-AUTO-10 chấm từ chính bản thảo của đề tài."""
    assert HD.PHAN_CONG["G7"].get("G7-AUTO-10") == "G7-T1"
    out = _de_tai(tmp_path)
    import json

    (out / "study_meta.json").write_text(json.dumps(META), encoding="utf-8", newline="\n")
    (out / f"G7_A8_MANUSCRIPT_{STUDY}.md").write_text(
        _ban_thao(ket_luan="Nghiên cứu đã chứng minh giảm tái nhập viện 30 ngày."), encoding="utf-8", newline="\n")
    bao = G7Q.evaluate_study(STUDY, out, write=False, repo_root=tmp_path)
    c = [k for k in bao["automatic_criteria"] if k["id"] == "G7-AUTO-10"]
    assert len(c) == 1 and c[0]["status"] == "BLOCK" and "nói quá" in c[0]["evidence"], c


@pytest.mark.parametrize("thuoc_do, ktc", [("Tỷ lệ", "62,1–68,3"), ("AUC", "0,71–0,80"), ("Độ nhạy", "0,81–0,90")])
def test_thuoc_do_uoc_luong_khong_ap_dung_so_y_nghia(tmp_path, thuoc_do, ktc):
    """Đề tài ước lượng (tỷ lệ, trung bình, AUC, Se/Sp) không có giả thuyết vô hiệu — không kẹt REVIEW, chỉ đòi nêu
    đúng kết cục chính và không nói quá."""
    ban = BAN.replace("| RR |", f"| {thuoc_do} |").replace("| 0,72–0,98 |", f"| {ktc} |")
    assert G7Q.y_nghia_ket_cuc_chinh(_de_tai(tmp_path / "a", ban), STUDY, KC) == G7Q.KHONG_AP_DUNG
    assert _cham(tmp_path / "b", ban=ban)["status"] == "PASS"


def test_dinh_tinh_chi_kiem_noi_qua_khong_doi_ket_cuc_chinh(tmp_path):
    text = _ban_thao(tom_tat="Ba chủ đề nổi lên về trải nghiệm khám.", ket_luan="Người bệnh mong được lắng nghe.")
    c = _cham(tmp_path, text, meta={}, thiet_ke="qualitative", co_dien_giai=False)
    assert c["status"] == "PASS" and "định tính" in c["evidence"], c
    text2 = _ban_thao(ket_luan="Thời gian chờ là nguyên nhân của sự không hài lòng.")
    c2 = _cham(tmp_path / "b", text2, meta={}, thiet_ke="qualitative", co_dien_giai=False)
    assert c2["status"] == "BLOCK" and "nhân quả" in c2["evidence"], c2


def test_ket_cuc_chinh_dang_dict_cua_g1(tmp_path):
    """G1 có thể chốt kết cục chính dạng {name, measure, timepoint, type} — đọc bằng bộ đọc chuẩn khung_de_tai."""
    meta = {"gate_params": {"G1": {"primary_outcome": {"name": KC, "measure": "tỷ lệ", "timepoint": "30 ngày"}}}}
    assert G7Q.ket_cuc_chinh_da_chot(meta) == KC
    assert _cham(tmp_path, meta=meta)["status"] == "PASS"
    # G0 chỉ được dùng khi PICO đã chốt (khung_de_tai.g0_da_chot) — G0 nháp không phải «kết cục chính đã chốt».
    assert G7Q.ket_cuc_chinh_da_chot({"gate_params": {"G0": {"primary_outcome": KC}}}) == ""
    assert G7Q.ket_cuc_chinh_da_chot({"gate_params": {"G0": {"primary_outcome": KC, "pico_confirmed": True}}}) == KC


# 01/12/2026 — CI #452: 10 kịch bản giả lập kẹt REVIEW dù Kết luận nêu đúng kết cục chính (báo đỏ giả). Ca thật lấy
# nguyên văn từ hồ sơ giả lập; khung đo/cửa sổ/phạm vi của tên không bắt Kết luận lặp lại.
@pytest.mark.parametrize("ten, ket_luan", [
    ("Gãy xương mọi vị trí trong thời gian theo dõi",
     "Ở người từ 60 tuổi khám ngoại trú, dùng PPI kéo dài liên quan với nguy cơ gãy xương cao hơn khoảng một phần ba."),
    ("Thời gian đến gãy xương đầu tiên",
     "Ở người từ 60 tuổi khám ngoại trú, dùng PPI kéo dài liên quan với nguy cơ tức thời gãy xương cao hơn."),
    ("Độ chính xác chẩn đoán của FIB-4 đối với xơ hoá gan tiến triển",
     "Ở người gan nhiễm mỡ liên quan chuyển hoá, FIB-4 tại ngưỡng 2,67 có độ nhạy thấp, không đủ để loại trừ xơ hoá "
     "tiến triển."),
    ("Nhập viện vì mọi nguyên nhân trong 12 tháng",
     "Mô hình bốn yếu tố dự báo nhập viện 12 tháng ở người suy tim ngoại trú có khả năng phân biệt mức vừa."),
    ("Tử vong vì mọi nguyên nhân", "Can thiệp không làm giảm tử vong có ý nghĩa."),
    ("Thời gian đến tái nhập viện", "Can thiệp liên quan với nguy cơ tái nhập viện thấp hơn."),
    # định nghĩa trong ngoặc của tên không bắt Kết luận chép lại
    ("Biến cố tim mạch nặng (MACE: tử vong tim mạch, nhồi máu cơ tim, đột quỵ)",
     "Can thiệp liên quan với biến cố tim mạch nặng thấp hơn."),
    # 22/12/2026: tên kết cục chính thật của hai đề tài — cửa sổ dữ liệu và cách hỏi là khung đo
    ("Được xét nghiệm đủ UACR và creatinin huyết thanh trong cửa sổ 12 tháng (biến XN_DU)",
     "Chưa tới một nửa người bệnh được xét nghiệm đủ UACR và creatinin trong năm."),
    ("G1 — mức hài lòng chung, hỏi trực tiếp (biến SHLNBChung_TrucTiep, Phần 3 phiếu)",
     "Thời gian chờ dài hơn đi kèm mức hài lòng thấp hơn."),
])
def test_khung_do_cua_so_pham_vi_khong_bat_lap_lai(ten, ket_luan):
    assert G7Q._co_nhac(ket_luan, ten) is True


@pytest.mark.parametrize("ten, ket_luan", [
    ("Gãy xương mọi vị trí trong thời gian theo dõi", "Dùng PPI kéo dài liên quan với nguy cơ té ngã cao hơn."),
    ("Độ chính xác chẩn đoán của FIB-4 đối với xơ hoá gan tiến triển", "FIB-4 dễ tính tại phòng khám ngoại trú."),
    ("Nhập viện vì mọi nguyên nhân trong 12 tháng", "Mô hình phân biệt tử vong 12 tháng mức vừa."),
    ("Được xét nghiệm đủ UACR và creatinin huyết thanh trong cửa sổ 12 tháng (biến XN_DU)",
     "Phần lớn người bệnh có creatinin bình thường trong cửa sổ 12 tháng."),
    ("G1 — mức hài lòng chung, hỏi trực tiếp (biến SHLNBChung_TrucTiep, Phần 3 phiếu)",
     "Người bệnh chờ lâu trước khi vào khám."),
])
def test_go_khung_khong_lam_long_ca_doi_ket_cuc(ten, ket_luan):
    """Gỡ khung đo không biến kết cục khác (té ngã, tử vong) hay chỉ nhắc chỉ số xét nghiệm thành «đã nhắc»."""
    assert G7Q._co_nhac(ket_luan, ten) is False


@pytest.mark.parametrize("ten, phai_giu", [
    ("Thay đổi trọng lượng cơ thể sau 6 tháng", "trong"),   # «trọng» ≠ hư từ «trong»
    ("Điểm vôi hoá mạch vành", "voi"),                       # «vôi» ≠ hư từ «với»
    ("Tái nhập viện 30 ngày", "tai"),                        # «tái» ≠ hư từ «tại»
])
def test_hu_tu_loc_tren_chu_co_dau(ten, phai_giu):
    assert phai_giu in G7Q._tu_cot_loi_ket_cuc(ten)


def test_ten_chi_co_khung_thi_giu_ca_ten():
    """Tên chỉ gồm khung đo (gỡ xong không còn từ nào) ⇒ giữ cả tên, không bao giờ «0 từ ⇒ không đòi gì»."""
    assert G7Q._tu_cot_loi_ket_cuc("Độ chính xác chẩn đoán") == ["chinh", "xac", "chan", "doan"]
    assert G7Q._co_nhac("Kết quả khả quan.", "Độ chính xác chẩn đoán") is False


# 01/12/2026 — CI #452 kịch bản rct_ni: thử nghiệm không kém hơn/tương đương suy luận bằng cận KTC so với BIÊN; KTC
# chứa 0 là kết quả mong đợi, không phải «kết cục chính không có ý nghĩa».
NI_BAN = BAN.replace("| RR |", "| Hiệu số tỷ lệ |").replace("| 0,72–0,98 |", "| −0,05–0,03 |")


def _ni(tmp_path, ket_luan, gia_thuyet="non_inferiority"):
    import json

    out = _de_tai(tmp_path, NI_BAN)
    if gia_thuyet:
        (out / "G3_checkpoint.json").write_text(json.dumps({"hypothesis_type": gia_thuyet, "margin": 0.10}),
                                                encoding="utf-8", newline="\n")
    return G7Q.cham_chong_spin(_ban_thao(ket_luan=ket_luan), out, STUDY, META, "rct")


@pytest.mark.parametrize("gia_thuyet, cau", [
    ("non_inferiority", "cận dưới KTC 95% nằm trên biên — đạt tiêu chí không kém hơn"),
    ("non_inferiority", "cận dưới KTC 95% chạm biên — CHƯA chứng minh được không kém hơn"),
    ("equivalence", "KTC 95% nằm trọn trong biên — hai cách tái khám tương đương"),
])
def test_khong_kem_hon_ktc_chua_0_khong_phai_spin(tmp_path, gia_thuyet, cau):
    c = _ni(tmp_path, f"Về tái nhập viện 30 ngày, so theo biên 10 điểm %: {cau}.", gia_thuyet)
    assert c["status"] == "PASS", c


def test_khong_kem_hon_thieu_phan_quyet_bien_la_review(tmp_path):
    c = _ni(tmp_path, "Về tái nhập viện 30 ngày, hai cách tái khám cho kết quả gần nhau.")
    assert c["status"] == "REVIEW" and "phán quyết so với biên" in c["evidence"], c


def test_vuot_troi_ktc_chua_0_van_la_spin(tmp_path):
    """Không có G3 hypothesis_type biên (mặc định vượt trội) ⇒ KTC chứa 0 mà Kết luận không nói ⇒ vẫn BLOCK."""
    c = _ni(tmp_path, "Về tái nhập viện 30 ngày, can thiệp cho kết quả tốt.", gia_thuyet="")
    assert c["status"] == "BLOCK" and "KHÔNG có ý nghĩa" in c["evidence"], c
