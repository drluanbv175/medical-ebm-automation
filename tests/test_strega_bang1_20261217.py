"""STREGA 2009 — Bảng 1 đã đối chiếu đủ 18 mục con (17/12/2026), K17 chặn; hai mục G1 mới của biến thể di truyền.

Nguồn: Little J và cs. Eur J Epidemiol 2009;24(1):37-55 (PMID 19189221; DOI 10.1007/s10654-008-9302-y; toàn văn
PubMed Central PMC2764094, đọc 17/12/2026) — Bảng 1 là bảng chữ. Trước đó STREGA nằm trong `CHUAN_CHUA_DOI_CHIEU_GOC`
(chỉ cảnh báo) với 6 mục; mục thiếu không làm K17 đỏ nên đề cương giả lập di truyền thiếu 3, 8b mà vẫn «đạt».

Mỗi test khoá một hành vi:
  · bảng chuẩn rỗng ở `CHUAN_CHUA_DOI_CHIEU_GOC` và mọi mục chặn;
  · mục áp dụng có điều kiện (6a, 9b, 11, 17b, 17c) báo «không áp dụng» khi văn bản không có điều kiện, KHÔNG báo đạt;
  · văn bản đủ ý ⇒ đạt, thiếu từng ý ⇒ `thieu` (chặn);
  · ba mục G1 mới (`bao_cao_dau_hay_nhan_rong`, `nhieu_so_sanh`, `quan_he_ho_hang`) vào đề cương nộp, đủ cho K17;
  · mẫu nhận diện script của hai mục ngoài phạm vi giai thừa (G6-AUTO-09).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(_ROOT), str(_ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g6_quality_gate as G6Q  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

BANG1 = {"3", "6a", "7b", "8b", "9b", "11", "12a", "12f", "12g", "12h", "12i", "12j", "13a", "14a", "15", "16d", "17b",
         "17c"}
CO_DIEU_KIEN = {"6a", "9b", "11", "17b", "17c"}

#: đề cương tối thiểu: chỉ gồm các phần STREGA đo (mục tiêu, đối tượng, biến số, công cụ, phân tích, kết quả dự kiến)
_CO_DU = """# 2. MỤC TIÊU NGHIÊN CỨU

Đây là nỗ lực NHÂN RỘNG của một liên quan đã công bố ở quần thể châu Âu, không phải báo cáo đầu tiên.

# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU

## 4.3. Đối tượng nghiên cứu

Ca và chứng chọn cùng quần thể. Hỏi quan hệ họ hàng khi tuyển; người cùng huyết thống bậc 1 không tuyển.

## 4.6. Biến số và chỉ số nghiên cứu

Biến thể CYP2C9*3 (rs1057910), danh pháp dbSNP; dân tộc tự khai là biến liên quan phân tầng quần thể.

## 4.7. Công cụ và kỹ thuật thu thập số liệu

DNA tách chiết từ máu EDTA, bảo quản -20 °C. Định kiểu gen bằng PCR TaqMan; tỷ lệ gọi được và tỷ lệ lỗi đo bằng mẫu
lặp mù. Phòng xét nghiệm tại khoa sinh học phân tử thực hiện định kiểu gen. Mẫu của ca và chứng gán kiểu gen đồng thời
cùng một lô.

## 4.10. Xử lý và phân tích số liệu

Phân tích bằng R phiên bản 4.4; tuỳ chọn ghi trong nhật ký phân tích. Cân bằng Hardy–Weinberg ở nhóm chứng bằng
kiểm định chính xác Wigginton. Không suy luận kiểu gen hoặc đơn bội. Phân tầng quần thể: không dùng phương pháp nào
ngoài ghép theo dân tộc. Đa so sánh: một mô hình chính nên không hiệu chỉnh nhiều so sánh; mô hình bổ sung là thăm dò.

# 5. DỰ KIẾN KẾT QUẢ

Số người thử định kiểu gen và số người định kiểu gen thành công được báo cáo; kết quả theo kiểu gen ở bảng sau.

| Kiểu gen | Chứng | Ca |
| --- | --- | --- |
| Đồng hợp alen chính | … | … |
| Dị hợp | … | … |

Báo cáo kết quả của mọi mô hình đã chạy, kể cả khi không hiệu chỉnh nhiều so sánh.
"""


def _chay(md: str) -> dict:
    """Chấm STREGA trên `md`: {mã mục: trạng thái}."""
    cac_phan = K.tach_phan(md)
    return {m.ma: K.cham_muc(m, md, cac_phan).trang_thai for m in TC.danh_sach_muc_them("STREGA 2009")}


def test_strega_het_chi_canh_bao_va_du_18_muc_chan():
    assert TC.CHUAN_CHUA_DOI_CHIEU_GOC == {}
    muc = TC.danh_sach_muc_them("STREGA 2009")
    assert {m.ma for m in muc} == BANG1 and len(muc) == 18
    assert all(m.chan for m in muc)  # mục thiếu ⇒ K17 đỏ, không còn «chỉ cảnh báo»
    # chủ đề của từng mục có tiền tố STREGA hoặc nhãn STROBE tương ứng (KHÔNG nguyên văn bảng gốc)
    assert all(m.chu_de and m.nguyen_van is None for m in muc)


def test_muc_co_dieu_kien_khong_ap_dung_khi_van_ban_khong_co_dieu_kien():
    tt = _chay(_CO_DU)
    for ma in CO_DIEU_KIEN:
        assert tt[ma] == "khong_ap_dung", (ma, tt[ma])  # không áp dụng ≠ đạt: đề cương đủ ý vẫn không «đạt» chúng
    for ma in BANG1 - CO_DIEU_KIEN:
        assert tt[ma] == "dat", (ma, tt[ma])


@pytest.mark.parametrize("ma, thay", [
    ("3", [("Đây là nỗ lực NHÂN RỘNG của một liên quan đã công bố ở quần thể châu Âu, không phải báo cáo đầu tiên.",
            "Đề tài khảo sát liên quan di truyền.")]),
    ("7b", [("Biến thể CYP2C9*3 (rs1057910), danh pháp dbSNP; dân tộc tự khai là biến liên quan phân tầng quần thể.",
             "Gen CYP2C9 chuyển hoá thuốc.")]),
    ("12a", [("Phân tích bằng R phiên bản 4.4; tuỳ chọn ghi trong nhật ký phân tích.", "Phân tích bằng phần mềm.")]),
    ("12i", [("Đa so sánh: một mô hình chính nên không hiệu chỉnh nhiều so sánh; mô hình bổ sung là thăm dò.",
              "Một mô hình chính; mô hình bổ sung là thăm dò."),
             ("kể cả khi không hiệu chỉnh nhiều so sánh", "kể cả khi không có ý nghĩa")]),
    ("12j", [("Hỏi quan hệ họ hàng khi tuyển; người cùng huyết thống bậc 1 không tuyển.", "Tuyển liên tiếp.")]),
    ("14a", [("kết quả theo kiểu gen ở bảng sau.", "kết quả ở bảng sau."),
             ("| Đồng hợp alen chính | … | … |\n| Dị hợp | … | … |", "| Nhóm | … | … |")]),
    ("15", [("| Đồng hợp alen chính | … | … |\n| Dị hợp | … | … |", "| Nhóm | … | … |"),
            ("kết quả theo kiểu gen ở bảng sau.", "kết quả ở bảng sau.")]),
    ("16d", [("Đa so sánh: một mô hình chính nên không hiệu chỉnh nhiều so sánh; mô hình bổ sung là thăm dò.",
              "Một mô hình chính; mô hình bổ sung là thăm dò."),
             ("kể cả khi không hiệu chỉnh nhiều so sánh", "kể cả khi không có ý nghĩa")]),
])
def test_thieu_mot_y_thi_muc_do_va_chan(ma, thay):
    assert _chay(_CO_DU)[ma] == "dat"
    md = _CO_DU
    for cu, moi in thay:
        assert md.count(cu) == 1, cu
        md = md.replace(cu, moi)
    assert _chay(md)[ma] == "thieu", ma


def test_muc_dieu_kien_ap_dung_dung_khi_co_dieu_kien_va_thieu_thi_do():
    # tập con của nghiên cứu lớn hơn ⇒ 6a áp dụng; chưa nêu cách chọn ⇒ thiếu
    md = _CO_DU.replace("Ca và chứng chọn cùng quần thể.",
                        "Người tham gia lấy từ ngân hàng mẫu đã có của một nghiên cứu lớn.")
    assert _chay(md)["6a"] == "thieu"
    assert _chay(md.replace("lớn.", "lớn; tập con được chọn theo tiêu chí tuổi từ 60.", 1))["6a"] == "dat"
    # kết cục là tính trạng định lượng ⇒ 9b và 11 áp dụng
    md = _CO_DU.replace("Biến thể CYP2C9*3", "Tính trạng định lượng là trị số INR; biến thể CYP2C9*3")
    tt = _chay(md)
    assert tt["9b"] == "thieu" and tt["11"] == "thieu"
    # nhiều biến thể (toàn hệ gen) ⇒ 17b và 17c áp dụng
    md = _CO_DU.replace("Biến thể CYP2C9*3", "Nghiên cứu liên quan toàn hệ gen; biến thể CYP2C9*3")
    tt = _chay(md)
    assert tt["17b"] == "dat" and tt["17c"] == "thieu"  # đề cương đã có câu «báo cáo mọi mô hình» nên 17b đạt
    assert _chay(md.replace("Báo cáo kết quả của mọi mô hình đã chạy, kể cả khi không hiệu chỉnh nhiều so sánh.",
                            "Chỉ báo mô hình chính."))["17b"] == "thieu"


def test_ba_muc_g1_moi_vao_so_bien_the_va_de_cuong_nop():
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    bt = BT.BIEN_THE["genetic_association"]
    khoa = [k for k, _ in bt["muc"]]
    assert khoa[-3:] == ["bao_cao_dau_hay_nhan_rong", "nhieu_so_sanh", "quan_he_ho_hang"]
    nhan = dict(bt["muc"])
    assert "STREGA 2009 mục 3" in nhan["bao_cao_dau_hay_nhan_rong"]
    assert "mục 12i, 16d, 17b" in nhan["nhieu_so_sanh"] and "mục 12j" in nhan["quan_he_ho_hang"]
    # thiếu mục nào thì K1 đỏ (khoá chặn của G1)
    import gia_lap_bien_the_kho as BTK  # noqa: PLC0415

    kb = BTK.kich_ban_kho()["benh_chung_di_truyen"]["pi"]["G1"]["bien_the_thiet_ke"]
    assert BT.kiem({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: kb}}}) == []
    for k in ("bao_cao_dau_hay_nhan_rong", "nhieu_so_sanh", "quan_he_ho_hang"):
        k2 = {x: v for x, v in kb.items() if x != k}
        loi = BT.kiem({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{k}»" in x for x in loi), (k, loi)


@pytest.mark.parametrize("ma, co, khong", [
    ("giai_thua_nhieu_yeu_to", ["fit <- lm(y ~ a * b * c, data = d)", "glm(y ~ a * b * c, family = gaussian)"],
     ["giai_thua_lm(d, 'y')", "lm(y ~ a * b + tuoi, data = d)", "lm(y ~ a + b, data = d)"]),
    ("giai_thua_ket_cuc_khac", ["m <- glm(y ~ a * b, family = binomial, data = d)",
                                "glm(n ~ a * b, family = poisson(link = 'log'), data = d)",
                                "coxph(Surv(t, e) ~ a * b, data = d)"],
     ["lm(y ~ a * b, data = d)", "glm(y ~ a + b, family = binomial, data = d)", "giai_thua_lm(d, 'y')"]),
])
def test_mau_nhan_dien_script_hai_muc_ngoai_pham_vi_giai_thua(ma, co, khong):
    mau = G6Q._NGOAI_PHAM_VI_SCRIPT[ma]
    for dong in co:
        assert all(m.search(dong) for m in mau), dong
    for dong in khong:
        assert not all(m.search(dong) for m in mau), dong
    # fail-closed: script rỗng ⇒ mục ngoài phạm vi bị báo THIẾU
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": ma, "ten": ma}], "") == [ma]
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": ma, "ten": ma}], co[0]) == []
