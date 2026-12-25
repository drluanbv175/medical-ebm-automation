"""Bài dược dịch tễ đọc như phản biện (24/12/2026): ba lỗi mà mọi cổng đều xanh.

  · «hình 2 là sơ đồ thiết kế» trong khi Hình 2 là sơ đồ luồng và bài không có sơ đồ thiết kế nào (RECORD-PE 2018 mục
    4.b đòi hình): mốc thời gian khai ở G1, G6 vẽ, G7 nhúng và dẫn đúng số hình, cổng G7 bắt câu trỏ tới hình không có;
  · nhóm so sánh hoạt chất mang tên «Nhóm không khởi trị PPI so với khởi trị thuốc kháng H2 tại mốc 0»;
  · định nghĩa phơi nhiễm viết hai cách trái nhau (thuốc của lần cấp đầu tiên, và 80% số ngày có thuốc trong 12 tháng).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import bieu_do_bao_cao as BB  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import run_g7_auto as G7  # noqa: E402

KB = BTK.kich_ban_kho()
KB_RW = KB["thuan_tap_duoc_dich_te_rwd"]


def _meta(**ghi_de) -> dict:
    khoi = copy.deepcopy(KB_RW["pi"]["G1"]["bien_the_thiet_ke"])
    khoi.update(ghi_de)
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: khoi}}}


# ═══════════════════════════════════ mốc khai ở G1
def test_bien_the_doi_so_do_ma_khong_khai_moc_thi_g1_bao_thieu():
    assert BT.loi_moc_so_do(_meta()) == [] and len(BT.moc_so_do(_meta())["cua_so"]) == 4
    loi = BT.loi_moc_so_do(_meta(moc_so_do_thiet_ke=None))
    assert len(loi) == 1 and "RECORD-PE 4.b" in loi[0]
    assert loi[0] in BT.kiem(_meta(moc_so_do_thiet_ke=None), "cohort"), "G1 phải nhận lỗi này"
    iptw = {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: {"ma": "propensity_weighting"}}}}
    assert BT.loi_moc_so_do(iptw) == [], "biến thể không đòi sơ đồ thì không khai cũng được"


@pytest.mark.parametrize("cua, chu", [
    ([{"nhan": "Rửa thuốc", "tu": -12, "den": 0}], "ít nhất hai cửa sổ"),
    ([{"nhan": "Rửa thuốc", "tu": -12, "den": 0}, {"nhan": "Theo dõi", "tu": 36, "den": 0}], "tu nhỏ hơn den"),
    ([{"nhan": "Rửa thuốc", "tu": "-12", "den": 0}, {"nhan": "Theo dõi", "tu": 0, "den": 36}], "là số"),
    ([{"nhan": "A", "tu": 1, "den": 2}, {"nhan": "B", "tu": 3, "den": 4}], "mốc 0 nằm ngoài"),
])
def test_moc_khai_sai_thi_khong_ve(cua, chu):
    m = _meta(moc_so_do_thiet_ke={"don_vi": "tháng", "moc_0": "ngày cấp thuốc", "cua_so": cua})
    assert any(chu in x for x in BT.loi_moc_so_do(m)) and BT.moc_so_do(m) == {}


# ═══════════════════════════════════ G6 vẽ
def test_g6_ve_so_do_thiet_ke_dung_moc_da_khai(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8", newline="\n")
    ket: list = []
    HG._so_do_thiet_ke(tmp_path, tmp_path / HG.THU_MUC, ket, "vi")
    assert [x["trang_thai"] for x in ket] == ["DA_VE"]
    assert ket[0]["mo_ta"].startswith("Sơ đồ thiết kế: khoảng rửa thuốc")
    assert (tmp_path / ket[0]["tep"]).stat().st_size > 5000
    so = json.loads((tmp_path / ket[0]["tep"]).with_suffix(".json").read_text(encoding="utf-8"))
    assert so["loai"] == "so_do_thiet_ke" and [(c["tu"], c["den"]) for c in so["cua_so"]] == [
        (-12, 0), (-12, 0), (0, 36), (0, 36)]


def test_thieu_moc_thi_g6_ghi_chua_du_chu_khong_im_lang(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(moc_so_do_thiet_ke=None), ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    ket: list = []
    HG._so_do_thiet_ke(tmp_path, tmp_path / HG.THU_MUC, ket, "vi")
    assert [x["trang_thai"] for x in ket] == ["CHUA_DU_SO"]


def test_lenh_ve_so_do_thiet_ke_tu_csv(tmp_path):
    csv = tmp_path / "moc.csv"
    csv.write_text("nhan,tu,den\nKhoảng rửa thuốc,-12,0\nTheo dõi,0,36\n", encoding="utf-8", newline="\n")
    lenh = ["so-do-thiet-ke", "--du-lieu", str(csv), "--ra", str(tmp_path / "h")]
    assert BB.main(lenh) == 3, "thiếu --moc-0"
    assert BB.main([*lenh, "--moc-0", "ngày cấp thuốc đầu tiên"]) == 0 and (tmp_path / "h.png").exists()


# ═══════════════════════════════════ G7 dẫn đúng hình, cổng bắt câu trỏ sai
def test_dong_so_do_thiet_ke_dan_dung_so_hinh_hoac_o_cho():
    hinh = ["![Hình 1. Cân bằng](a.png)", "**Hình 1. Cân bằng**", "**Hình 3. Sơ đồ thiết kế: khoảng rửa thuốc**"]
    assert G7.so_hinh_g7(hinh, "sơ đồ thiết kế") == 3 and G7.so_hinh_g7(hinh, "sơ đồ luồng") is None
    dong = "*Sơ đồ thiết kế minh hoạ:* mốc 0 là ngày cấp thuốc đầu tiên; theo dõi 3 năm.  "
    assert G7._dong_so_do_thiet_ke_g7(dong, 3).rstrip().endswith("theo dõi 3 năm (Hình 3).")
    cho = G7._dong_so_do_thiet_ke_g7(dong, None)
    assert "[CẦN" in cho and "moc_so_do_thiet_ke" in cho


def test_muc_phuong_phap_cua_bai_co_o_cho_khi_chua_co_hinh():
    pp = "\n".join(G7._khoi_bien_the_ke_thua_g7(_meta(), "cohort")["phuong_phap_3"])
    dong = next(d for d in pp.split("\n") if d.startswith("*Sơ đồ thiết kế"))
    assert "[CẦN" in dong and "ình 2" not in dong


def test_cong_g7_bat_cau_tro_toi_hinh_khong_co(tmp_path):
    bai = ("## II. PHƯƠNG PHÁP\n\n{cau}\n\n## III. KẾT QUẢ\n\n![Hình 1. Cân bằng](a.png)\n**Hình 1. Cân bằng**\n\n"
           "![Hình 2. Sơ đồ luồng người tham gia](b.png)\n**Hình 2. Sơ đồ luồng người tham gia**\n")
    sai = bai.format(cau="Hình 2 là sơ đồ thiết kế, minh hoạ khoảng rửa thuốc.")
    assert G7Q.nhac_hinh_khong_co(tmp_path, sai) == [], "chưa có kết quả G6 thì chưa xét"
    (tmp_path / "G6_analysis_summary.json").write_text("{}", encoding="utf-8", newline="\n")
    assert "sơ đồ luồng" in G7Q.nhac_hinh_khong_co(tmp_path, sai)[0]
    assert "không có hình này" in G7Q.nhac_hinh_khong_co(tmp_path, bai.format(cau="Kết quả ở phần dưới (Hình 7)."))[0]
    for cau in ("Người tham gia theo sơ đồ (Hình 2).", "Hình 2 là sơ đồ luồng chọn người.", "Mô hình 3 thêm biến giới.",
                "Khác với Hình 5 của phân tích gộp đó, ở đây chỉ có một cơ sở.", "[CẦN hình 9]"):
        assert G7Q.nhac_hinh_khong_co(tmp_path, bai.format(cau=cau)) == [], cau


def test_ban_nop_giu_so_do_thiet_ke_o_phan_chinh():
    dong = ["**§6 Hình kết quả:**  ", ""]
    for i, ten in enumerate(("Cân bằng hiệp biến", "Phân bố điểm xu hướng", "Sơ đồ luồng người tham gia",
                             "Sơ đồ thiết kế: khoảng rửa thuốc"), 1):
        dong += [f"![Hình {i}. {ten}](h{i}.png)", f"**Hình {i}. {ten}**", ""]
    chinh, phu = BN._rut_ket_qua(dong, [])
    assert "Sơ đồ thiết kế" in "\n".join(chinh) and "Sơ đồ luồng" in "\n".join(chinh)
    # 25/12/2026: sơ đồ thiết kế sang phần Phương pháp nên không chiếm chỗ của hình đầu tiên trong phân tích chính
    assert "Cân bằng hiệp biến" in "\n".join(chinh) and "Phân bố điểm xu hướng" in "\n".join(phu)
    assert "Cân bằng hiệp biến" not in "\n".join(phu) and "Phân bố điểm xu hướng" not in "\n".join(chinh)


# ═══════════════════════════════════ tên hai nhóm
@pytest.mark.parametrize("nhan, khong, co", [
    ("Khởi trị PPI so với khởi trị thuốc kháng H2 tại mốc 0", "khởi trị thuốc kháng H2", "khởi trị PPI"),
    ("Khởi trị thuốc ức chế bơm proton (so với khởi trị thuốc kháng H2) tại mốc 0", "khởi trị thuốc kháng H2",
     "khởi trị thuốc ức chế bơm proton"),
    ("Dùng aspirin so với không dùng", "không dùng aspirin", "dùng aspirin"),
    ("Giảm cân ≥ 5% so với ban đầu", "không giảm cân ≥ 5% so với ban đầu", "có giảm cân ≥ 5% so với ban đầu"),
    ("Dùng PPI liên tục", "không dùng PPI liên tục", "có dùng PPI liên tục"),
])
def test_ten_nhom_cua_bien_so_hai_phoi_nhiem(nhan, khong, co):
    assert G7.ten_muc_co_khong(nhan, {"0": "Không", "1": "Có"}) == {"0": khong, "1": co}


# ═══════════════════════════════════ một định nghĩa phơi nhiễm trong cả bài
@pytest.mark.parametrize("ten", ["thuan_tap_duoc_dich_te_rwd", "thuan_tap_mo_phong_tn_dich"])
def test_bai_nguoi_dung_moi_khong_con_dinh_nghia_phoi_nhiem_cu(ten):
    bang = json.dumps(KB[ten]["pi"]["G1"]["bias_controls"], ensure_ascii=False)
    assert "80%" not in bang and "kéo dài" not in bang and "lần cấp đầu tiên tại mốc 0" in bang
    goc = json.dumps(KB["thuan_tap_diem_xu_huong"]["pi"]["G1"]["bias_controls"], ensure_ascii=False)
    assert "80% số ngày có thuốc" in goc, "thuần tập gốc vẫn định nghĩa phơi nhiễm theo số ngày có thuốc"


def test_kich_ban_khong_viet_san_so_hinh():
    assert "ình 2" not in KB_RW["pi"]["G1"]["bien_the_thiet_ke"]["so_do_thiet_ke"]


def test_doan_van_cua_ban_nop_het_bang_dau_cham():
    """Giá trị khai một dòng vào bài không có dấu câu, đọc như câu bỏ dở; danh sách, bảng, tên bảng giữ nguyên."""
    import ban_nop_g7 as BN

    van = "\n".join([
        "## II. PHƯƠNG PHÁP", "*Tiêu chí nhận:* Tuổi ≥ 60 tại ngày bắt đầu theo dõi; có hai lần khám  ",
        "Câu đã có dấu chấm ở cuối thì không thêm dấu chấm nào nữa.",
        "| ô bảng dài hơn bốn mươi ký tự không có dấu chấm |",
        "**Định nghĩa thay thế của phơi nhiễm theo ngưỡng 12 tháng** (n = 4396)",
        "**Bảng 3.** Tên bảng dài hơn bốn mươi ký tự thì không chấm câu",
        "- mục danh sách dài hơn bốn mươi ký tự không chấm",
        "## KHAI BÁO", "BS. A: Conceptualization, Investigation, Writing - review & editing",
        "## TÀI LIỆU THAM KHẢO", "Dòng của danh mục tài liệu giữ nguyên như nguồn trích dẫn đã ghi"])
    ra = BN._cham_cuoi_doan(van).split("\n")
    goc = van.split("\n")
    assert ra[1] == "*Tiêu chí nhận:* Tuổi ≥ 60 tại ngày bắt đầu theo dõi; có hai lần khám.  "
    assert ra[:1] + ra[2:] == goc[:1] + goc[2:]
