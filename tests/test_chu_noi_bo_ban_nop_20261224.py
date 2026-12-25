"""Bản nộp tạp chí không mang chữ nội bộ của hệ, và chốt chặn thật sự có người gọi (24/12/2026).

Quét bản sạch của 60 kịch bản: 28 bài còn «G6», «K18», «bộ máy», «hộp «…»» trong thân bài hoặc phụ lục bảng kiểm; hàm
quét có sẵn từ 23/12 mà không cổng, không kịch bản nào dùng kết quả. 21 bài không có phân nhóm vẫn in câu phân nhóm."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_bien_the_kho as GLK  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import kiem_gia_lap_16 as KGL  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_ban_nop_g7_20261223 import MA, VAN, out  # noqa: E402,F401 — đồ gá dùng chung


def _sach(d: str) -> str:
    return BN._lam_sach_dong(d, {}, {}) or ""


# ───────────────────────────── làm sạch ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("*Hình 2. Chuỗi quan sát theo tháng (như G6)*", "*Hình 2. Chuỗi quan sát theo tháng*"),
    ("Loại 12 người (sổ sàng lọc, hộp «Không đủ tiêu chuẩn»).", "Loại 12 người (sổ sàng lọc)."),
    ("Bài này G6 không chạy phân tích phân nhóm.", "Bài này không phân tích phân nhóm."),
    ("Khoảng dự báo (ngoài kế hoạch phân tích và phạm vi bộ máy).", "Khoảng dự báo (ngoài kế hoạch phân tích)."),
    ("Theo bộ tính cỡ mẫu G3 thì đủ.", "Theo phép tính cỡ mẫu thì đủ."),
    ("| Mục | Nội dung | Ghi chú K18 |", "| Mục | Nội dung | Nơi báo cáo, ghi chú |"),
    ("| 12a | chưa báo cáo | K18 thiếu: phép hiệu chỉnh |", "| 12a | chưa báo cáo | còn thiếu: phép hiệu chỉnh |"),
    ("| 5 | chưa đo | K18 chưa có tiêu chí tự động cho mục này — đối chiếu tay |",
     "| 5 | chưa đo | tác giả tự đối chiếu mục này |"),
])
def test_doi_chu_cua_he_sang_chu_bai_bao(vao, ra):
    assert _sach(vao) == ra
    assert BN.chu_cua_he_con_lai(ra) == []


@pytest.mark.parametrize("dong", ["Hình 2 (như G6)", "| 12a | K18 thiếu: |", "sổ sàng lọc, hộp «Mất theo dõi»",
                                  "Theo bộ tính của hệ", "ngoài phạm vi bộ máy", "PI chọn 10 điểm %"])
def test_quet_bat_moi_kieu_chu_cua_he(dong):
    assert BN.chu_cua_he_con_lai(dong) == [dong]


def test_quet_khong_bao_nham():
    van = "\n".join(["Khoảng dự báo 95% 0,8–1,2", "Kiểu gen CYP2C9 và HbA1c",
                     "![Hình 1. Luồng](G6_hinh/luong_G6.png)", BN.TIEU_DE_TLTK,
                     "1. Nguyen A. G6 phosphatase deficiency. 2020."])
    assert BN.chu_cua_he_con_lai(van) == []
    assert BN.chu_cua_he_con_lai(van + "\n## PHỤ LỤC. BẢNG KIỂM\n| Ghi chú K18 |") == ["| Ghi chú K18 |"], \
        "phụ lục sau danh mục tài liệu cũng phải soi"


# ───────────────────────────── chốt có người gọi ─────────────────────────────
def test_cong_g7_bao_chu_noi_bo_trong_ban_nop(out, monkeypatch):  # noqa: F811
    BN.ghi_word(out, MA)
    assert G7Q._word_lac_hau(out, MA, VAN) == ""
    md = out / f"G7_A8_MANUSCRIPT_{MA}.md"
    van = VAN.replace("## V. KẾT LUẬN", "Kết quả do engine tính.\n\n## V. KẾT LUẬN", 1)
    assert van != VAN
    md.write_text(van, encoding="utf-8", newline="\n")
    BN.ghi_word(out, MA)
    loi = G7Q._word_lac_hau(out, MA, van)
    assert "còn chữ nội bộ của hệ ở 1 dòng" in loi and "engine" in loi
    monkeypatch.setattr(BN, "chu_cua_he_ban_nop", lambda *_a: None)
    assert "chưa soát được" in G7Q._word_lac_hau(out, MA, van), "không soát được thì không được coi là sạch"


def test_chu_cua_he_ban_nop_khong_do_duoc_la_none(tmp_path):
    assert BN.chu_cua_he_ban_nop(tmp_path, "X") is None


def _bao_cao_dat(tmp_path, **them) -> Path:
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"chu_noi_bo": None, **them}, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def test_bo_phan_gia_lap_do_khi_ban_nop_con_chu_noi_bo(tmp_path):
    khong = [x for x in KGL.kiem_mot(_bao_cao_dat(tmp_path)) if "chữ nội bộ" in x]
    co = [x for x in KGL.kiem_mot(_bao_cao_dat(tmp_path, chu_noi_bo=["Hình 2 (như G6)"])) if "chữ nội bộ" in x]
    assert khong == [] and len(co) == 1 and "như G6" in co[0]


def test_bao_cao_gia_lap_soat_ban_nop(out, monkeypatch):  # noqa: F811
    kb = object.__new__(GL.TronVong)
    kb.out, kb.study = out, MA
    assert kb._soat_chu_noi_bo() == []
    monkeypatch.setattr(BN, "chu_cua_he_ban_nop", lambda *_a: ["Hình 2 (như G6)"])
    assert kb._soat_chu_noi_bo() == ["Hình 2 (như G6)"]
    monkeypatch.setattr(BN, "chu_cua_he_ban_nop", lambda *_a: None)
    assert kb._soat_chu_noi_bo() == ["không dựng được bản nộp để soát"]
    kb.study = "KHONG-CO"
    assert kb._soat_chu_noi_bo() is None


# ───────────────────────────── câu phân nhóm ─────────────────────────────
@pytest.mark.parametrize("muc, tieu_de, co_cau", [
    (["**§3b Phân nhóm tiền định (SAP):**", "**§5 Phân tích nhạy cảm:**"], "Phân nhóm và phân tích độ nhạy", True),
    (["**§5 Phân tích nhạy cảm:**"], "Phân tích độ nhạy", False),
    (["**§3b Phân nhóm tiền định (SAP):**"], "Phân nhóm", True),
])
def test_tieu_de_va_cau_phan_nhom_theo_phan_tich_co_that(muc, tieu_de, co_cau):
    dong = [x for m in muc for x in (m, "Chi tiết.", "")]
    chinh, phu = BN._rut_ket_qua(["Mở đầu.", "", *dong], ["| A |", "|---|", "| 1 |"])
    van = "\n".join(chinh)
    assert f"**{tieu_de} định trước:**" in van and ("phân nhóm chỉ mang tính thăm dò" in van) is co_cau
    assert "Chi tiết." in "\n".join(phu)


# ───────────────────────────── phân tích định trước nằm ngoài bảng tổng hợp ─────────────────────────────
KHOI_PT = ["Mở đầu.", "", "**§3b Phân nhóm tiền định (SAP):**", "",
           "**`NC_nam`** (SAP §7) — Nhóm nhỏ tiền định: nam — `G6_NC_nam_ket_qua`, n = 40", "OR nam.", "",
           "**`NC_nu`** (SAP §7) — Nhóm nhỏ tiền định: nữ — _Thăm dò: p chưa hiệu chỉnh_ — `G6_NC_nu_ket_qua`",
           "OR nữ.", "",
           "**§5 Phân tích nhạy cảm:**", "",
           "**`DN_dinh_nghia`** — Định nghĩa thay thế: ngưỡng 130 — `G6_DN_dinh_nghia_ket_qua`", "OR đổi ngưỡng.", "",
           "**`DN_trung`** — Chỉ người đủ dữ liệu — `G6_DN_trung_ket_qua`", "Ước lượng bằng đúng phân tích chính.", "",
           "**`DN_theo_de_cuong`** — Phân tích theo đề cương — `G6_DN_theo_de_cuong_ket_qua`", "OR theo đề cương.", ""]
BANG_PT = ["| Kết cục | Ước lượng |", "|---|---|", "| Nhóm nam | 0,2 |"]


def _phan_chinh(co_dong, khung_bien=None) -> str:
    return "\n".join(BN._rut_ket_qua(list(KHOI_PT), list(BANG_PT), khung_bien=khung_bien, co_dong=co_dong)[0])


def test_phan_chinh_ke_phan_tich_dinh_truoc_khong_co_dong_trong_bang():
    van = _phan_chinh({"NC_nam_ket_qua"})
    cau = next(d for d in van.splitlines() if d.startswith("Phân tích định trước không nằm trong bảng trên"))
    assert "nhóm nhỏ nữ; định nghĩa thay thế: ngưỡng 130; phân tích theo đề cương." in cau
    assert "nam" not in cau and "đủ dữ liệu" not in cau and "_" not in cau, "đã có dòng hoặc trùng phân tích chính"
    assert "theo đề cương" not in next(d for d in _phan_chinh({"NC_nam_ket_qua"}, {"loai": "khong_kem"}).splitlines()
                                       if d.startswith("Phân tích định trước")), "số theo đề cương đã ở phần chính"
    for khong_can in (None, {"NC_nam_ket_qua", "NC_nu_table3_survival", "DN_dinh_nghia_analysis_summary",
                             "DN_theo_de_cuong_table4_poisson_pr"}):
        assert "không nằm trong bảng trên" not in _phan_chinh(khong_can)


def test_cung_ket_qua_voi_dong_da_co_trong_bang_thi_khong_ke_la_ngoai_bang():
    """25/12/2026: bài cắt ngang có dòng «Nhóm nhỏ: nam», «Nhóm nhỏ: nữ» trong bảng mà câu ngay dưới vẫn kể «tỷ lệ kiểm
    soát theo từng giới — nam; … — nữ» là không nằm trong bảng, vì kế hoạch khai cùng phép tính ở hai mục."""
    khoi = KHOI_PT[:-2] + ["**`DN_theo_gioi_nam`** — Theo từng giới — nam — `G6_DN_theo_gioi_nam_ket_qua`, n = 40",
                           "", "  OR nam.  ", "",
                           "**`DN_theo_gioi_nu`** — Theo từng giới — nữ — `G6_DN_theo_gioi_nu_ket_qua`",
                           "OR nữ khác.", ""]
    van = "\n".join(BN._rut_ket_qua(khoi, list(BANG_PT), co_dong={"NC_nam_ket_qua"})[0])
    cau = next(d for d in van.splitlines() if d.startswith("Phân tích định trước không nằm trong bảng trên"))
    assert "theo từng giới — nam" not in cau  # cùng kết quả với NC_nam đã có dòng
    assert "theo từng giới — nữ" in cau and "nhóm nhỏ nữ" in cau  # khác kết quả thì vẫn phải kể


def test_ma_phan_tich_trong_bang_doc_tu_cot_nguon(tmp_path):
    p = tmp_path / f"G6_DIEN_GIAI_{MA}.md"
    assert BN._phan_tich_trong_bang(tmp_path, MA) is None
    p.write_text("| Kết cục | Nguồn |\n|---|---|\n| A | chưa ghi |\n", encoding="utf-8", newline="\n")
    assert BN._phan_tich_trong_bang(tmp_path, MA) is None, "bảng không ghi nguồn thì không biết, không kể bừa"
    p.write_text("Xem `G6_NC_nu_table2_main_outcome.txt`.\n| Kết cục | Nguồn |\n|---|---|\n"
                 "| A | `G6_table2_main_outcome.txt` |\n| B | `G6_NC_nam_table4_multivariate.txt` |\n"
                 "| C | `G6_DN_dinh_nghia_ha_tt_analysis_summary.json` |\n\nBảng sau.\n"
                 "| Khác | `G6_DN_ca_day_du_table4_multivariate.txt` |\n", encoding="utf-8", newline="\n")
    assert BN._phan_tich_trong_bang(tmp_path, MA) == {
        "NC_nam_table4_multivariate", "DN_dinh_nghia_ha_tt_analysis_summary"}, "chỉ bảng tổng hợp đầu tiên"


def test_ma_ngan_khong_nhan_nham_tep_cua_ma_dai_hon():
    """Bài IPTW dẫn nguồn `G6_NC_nu_ket_qua.md`; bản đầu của luật chỉ nhận hai kiểu đuôi nên kể nhầm phân nhóm đã có
    dòng trong bảng là «không nằm trong bảng»."""
    co = {"NC_nu_ket_qua", "DN_a_b_table1b_proportions"}
    assert BN._co_dong_bang("NC_nu", co, {"NC_nu", "DN_a", "DN_a_b"})
    assert BN._co_dong_bang("DN_a_b", co, {"NC_nu", "DN_a", "DN_a_b"})
    assert not BN._co_dong_bang("DN_a", co, {"NC_nu", "DN_a", "DN_a_b"})


def test_ban_sach_noi_day_cau_ke_phan_tich_ngoai_bang(out):  # noqa: F811
    (out / f"G6_DIEN_GIAI_{MA}.md").write_text(
        "| Kết cục | Thước đo | Ước lượng điểm | KTC 95% | p | Nguồn kết quả |\n|---|---|---|---|---|---|\n"
        "| Kết cục chính | PR | 1,46 | 1,10–1,90 | 0,020 | `G6_table4_poisson_pr.txt` |\n",
        encoding="utf-8", newline="\n")
    van = VAN.replace("**`DN_ca_day_du`**", "**§5 Phân tích nhạy cảm:**\n\n**`DN_ca_day_du`**")
    sach = BN.ban_sach(van, out, MA)[0]
    assert "Phân tích định trước không nằm trong bảng trên, số ở phần Kết quả bổ sung: phân tích ca đầy đủ." in sach


def test_bo_phan_gia_lap_do_khi_bang_dien_giai_mat_dong(tmp_path):
    khong = [x for x in KGL.kiem_mot(_bao_cao_dat(tmp_path)) if "bảng diễn giải mất" in x]
    co = [x for x in KGL.kiem_mot(_bao_cao_dat(tmp_path, du_lieu={"g6_5_thieu": ["G6_DN_x:its_muc"]}))
          if "bảng diễn giải mất" in x]
    assert khong == [] and len(co) == 1 and "G6_DN_x:its_muc" in co[0]


# ───────────────────────────── chiều của hiệu số trung bình ─────────────────────────────
def test_bang_hai_in_hieu_trung_binh_cung_chieu_voi_tom_tat(tmp_path):
    """Bảng 2 in «MD=4.278» trong khi tóm tắt ghi −4.278, không nói nhóm nào trừ nhóm nào."""
    df = pd.DataFrame({"y": [3.0, 4.1, 5.2, 2.9, 1.0, -0.5, 0.4, -1.2], "nhom": [0] * 4 + [1] * 4})
    kq = RSA.compare_primary_outcome(df, "y", "nhom")
    chu = RSA.format_outcome_text(kq, "y")
    lo, hi = kq["md_crude_ci_95"]
    assert kq["md_crude"] < 0 and f"  MD thô (nhóm 1 − nhóm 0) = {kq['md_crude']} (95%CI {lo} đến {hi})" in chu
    assert f"chiều ngược lại (nhóm 0 − nhóm 1): {kq['effect']}" in chu
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"primary_outcome": kq}, default=str),
                                                       encoding="utf-8", newline="\n")
    kb = object.__new__(GL.TronVong)
    kb.out, kb.study, kb.kb = tmp_path, MA, {}
    u = kb._uoc_luong("md_tho", "G6")
    assert u["uoc"] == kq["md_crude"] and u["nguon"] == "G6_table2_main_outcome.txt"
    assert all(DG._co_trong_nguon(round(x, 2), 2, chu) for x in (u["uoc"], *u["ci"])), "số chép phải có ở tệp nguồn"


def test_bai_nguoi_dung_moi_khong_con_ten_phoi_nhiem_cua_bai_goc():
    """Hai bài phái sinh so người mới khởi trị mà bảng và Bàn luận còn nói «dùng PPI kéo dài» của bài gốc."""
    ds = {k["id_test"]: json.dumps(k["ho_so_tron_vong"], ensure_ascii=False, default=str)
          for k in GLK.kich_ban_kho().values()}
    assert "PPI kéo dài" in ds["cohort_iptw"], "tiền đề: bài gốc nói đúng phơi nhiễm của nó"
    for ma in ("cohort_mo_phong_thu_nghiem_dich", "cohort_duoc_dich_te_rwd"):
        assert "PPI kéo dài" not in ds[ma] and "khởi trị PPI" in ds[ma], ma


# ───────────────────────────── kế hoạch phân tích của biến thể ─────────────────────────────
def _cau_thieu(x) -> list:
    if isinstance(x, dict):
        return [c for v in x.values() for c in _cau_thieu(v)]
    return [" ".join(x)] if isinstance(x, tuple) and x and all(isinstance(c, str) for c in x) else []


def test_moi_bien_the_neu_co_che_thieu_ma_cong_g4_doi():
    """Chuỗi ca đổi câu dữ liệu thiếu mà bỏ chữ MCAR thì G4-AUTO-05 dừng cả kịch bản. Tổng quan gộp nêu dữ liệu thiếu
    cấp nghiên cứu, cổng không đòi cơ chế."""
    ca_the = {k: v for k, v in BT.BIEN_THE.items() if set(v.get("ma_chuoi") or ()) != {"sr_ma"}}
    thieu = [k for k, v in ca_the.items() for c in _cau_thieu((v.get("sap_g4") or {}).get("du_lieu_thieu"))
             if not re.search(r"\b(MCAR|MAR|MNAR)\b", c)]
    assert len(ca_the) > 20 and thieu == []


# ───────────────────────────── lời khai kiểm chéo phải có tệp chứng ─────────────────────────────
def _ghi_kiem_cheo(d, phan_mem, *, cu=False):
    import kiem_cheo_g6 as KC  # noqa: PLC0415

    (d / "G6_analysis_summary.json").write_text(json.dumps({"n": 10}), encoding="utf-8", newline="\n")
    vt = KC.van_tay(d, "G6")
    assert vt, "tiền đề: có dấu vân tay của kết quả G6"
    (d / "G6_kiem_cheo.json").write_text(json.dumps({
        "trang_thai": KC.tong_hop({k: {"trang_thai": v} for k, v in phan_mem.items()}), "van_tay": "cu" if cu else vt,
        "phan_mem": {k: {"trang_thai": v} for k, v in phan_mem.items()}}), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("cau", [
    "Điểm mạnh: phân tích theo SAP đã khoá và kiểm chéo SPSS–R khớp.",
    "Kết quả được kiểm chéo độc lập bằng SPSS và R, khớp với phân tích chính.",
    "Ước lượng của phân tích chính được tính lại độc lập bằng R 4.6 và cho kết quả khớp.",
])
def test_khai_kiem_cheo_ma_khong_do_duoc_thi_bao(tmp_path, cau):
    _ghi_kiem_cheo(tmp_path, {"r": "KHONG_DO_DUOC", "spss": "KHONG_DO_DUOC"})
    assert len(G7Q.khai_kiem_cheo_khong_chung(tmp_path, f"## BÀN LUẬN\n\n{cau}\n")) == 1


def test_khai_kiem_cheo_co_chung_hay_noi_that_thi_khong_bao(tmp_path):
    cau = "Kết quả được kiểm chéo độc lập bằng SPSS và R, khớp với phân tích chính."
    assert G7Q.khai_kiem_cheo_khong_chung(tmp_path, cau) == [], "chưa có kết quả G6 thì tiêu chí khác lo"
    _ghi_kiem_cheo(tmp_path, {"r": "KHOP", "spss": "KHOP"})
    assert G7Q.khai_kiem_cheo_khong_chung(tmp_path, cau) == []
    _ghi_kiem_cheo(tmp_path, {"r": "KHOP", "spss": "KHONG_DO_DUOC"})
    assert "SPSS" in G7Q.khai_kiem_cheo_khong_chung(tmp_path, cau)[0]
    for that in ("Kết quả chưa được kiểm chéo bằng R.", "Phân tích không tính lại độc lập được bằng SPSS.",
                 "Hai điều tra viên kiểm chéo phiếu nhập.", "[CẦN NGƯỜI — kiểm chéo SPSS và R rồi mới viết câu này]"):
        assert G7Q.khai_kiem_cheo_khong_chung(tmp_path, that) == [], that


def test_khai_kiem_cheo_cu_thi_bao(tmp_path):
    """Kết quả đổi sau lượt kiểm chéo thì tệp khớp cũ không còn là chứng cứ."""
    _ghi_kiem_cheo(tmp_path, {"r": "KHOP"}, cu=True)
    assert G7Q.khai_kiem_cheo_khong_chung(tmp_path, "Ước lượng được kiểm chéo R khớp.")


def test_loi_khai_kiem_cheo_chan_o_g7_auto_06():
    chung = dict(manuscript_text="## BÀN LUẬN\n\nBài.\n", checkpoints={}, meta={})
    muc = {k: next(x for x in G7Q.evaluate_g7_quality(**chung, khai_kiem_cheo=v)["automatic_criteria"]
                   if x["id"] == "G7-AUTO-06") for k, v in (("co", ["«kiểm chéo R khớp»"]), ("khong", []))}
    assert muc["co"]["status"] == "BLOCK" and "kiểm chéo" in muc["co"]["evidence"]
    assert muc["khong"]["status"] == "PASS"


def test_ho_so_mau_khong_khai_kiem_cheo_thay_may():
    """Bộ máy tự viết câu phần mềm khi tệp kiểm chéo ghi khớp; hồ sơ mẫu tự khai «khớp» là khai trước chứng cứ."""
    ds = {**GL.GL.KICH_BAN, **GLK.kich_ban_kho()}
    loi = [ma for ma, kb in ds.items()
           if re.search(r"kiểm chéo[^.;]{0,40}\b(?:R|SPSS|metafor)\b[^.;]{0,40}khớp",
                        json.dumps(kb.get("ho_so_tron_vong") or {}, ensure_ascii=False, default=str))]
    assert len(ds) > 20 and loi == []


def test_cham_song_g7_goi_phep_kiem_kiem_cheo(tmp_path):
    d = tmp_path / "exports" / "ZZ_KKC"
    d.mkdir(parents=True)
    _ghi_kiem_cheo(d, {"r": "KHONG_DO_DUOC"})
    (d / "G7_A8_MANUSCRIPT_ZZ_KKC.md").write_text("## BÀN LUẬN\n\nKết quả được kiểm chéo bằng R và khớp.\n",
                                                 encoding="utf-8", newline="\n")
    muc = next(x for x in G7Q.evaluate_study("ZZ_KKC", d, write=False)["automatic_criteria"]
               if x["id"] == "G7-AUTO-06")
    assert muc["status"] == "BLOCK" and "khai kiểm chéo chưa có tệp chứng" in muc["evidence"]


@pytest.mark.parametrize("cau, mong", [
    ("Python 3 cho gộp hiệu ứng; R ≥ 4.3 (metafor) chạy lại độc lập cùng phép tính để kiểm tra chéo trước khi báo cáo; "
     "phiên bản thực chạy ghi trong nhật ký phân tích",
     "Python 3 cho gộp hiệu ứng; phiên bản thực chạy ghi trong nhật ký phân tích"),
    ("R 4.6 (phân tích chính); SPSS 29 kiểm chéo", "R 4.6 (phân tích chính)"),
    ("R 4.6 (phân tích chính)", "R 4.6 (phân tích chính)"), (None, "")])
def test_ban_thao_khong_chep_ke_hoach_kiem_cheo_cua_sap(cau, mong):
    """Chưa có phiên bản phần mềm thực chạy thì bản thảo lùi về câu của SAP, nhưng không viết kế hoạch kiểm chéo như
    việc đã làm."""
    assert G7.bo_kiem_cheo_du_kien(cau) == mong


def test_goi_csem_cua_r_la_mot_phan_mem(tmp_path):
    """24/12/2026 (CI, bài PLS-SEM): tệp kiểm chéo ghi tên cSEM; «của R» là ngôn ngữ của gói, không phải lượt kiểm R."""
    import pls_sem as PLS  # noqa: PLC0415

    cau = "Ước lượng bằng gói seminr của R, kiểm chéo độc lập bằng gói cSEM của R; 300 vòng lặp."
    _ghi_kiem_cheo(tmp_path, {"cSEM": "KHOP"})
    assert G7Q.khai_kiem_cheo_khong_chung(tmp_path, cau) == []
    kieu = PLS.trinh_bay_ket_qua({"do_luong_ket_qua": [], "htmt": [], "do_luong_cau_tao": [], "cau_truc": []}, None,
                                 {"dem": {"KHOP": 9, "LECH": 0, "KHONG_SO": 2}})
    assert kieu[-1].startswith(PLS.DAU_CAU_KIEM_CHEO) and G7Q.khai_kiem_cheo_khong_chung(tmp_path, kieu[-1]) == []
    # gói khác của R vẫn là lượt kiểm chéo R; cSEM chưa khớp thì câu khai cSEM vẫn bị báo
    assert "với R" in G7Q.khai_kiem_cheo_khong_chung(tmp_path, "Kết quả kiểm chéo bằng gói survival của R khớp.")[0]
    _ghi_kiem_cheo(tmp_path, {"cSEM": "KHONG_DO_DUOC", "r": "KHOP"})
    assert "cSEM" in G7Q.khai_kiem_cheo_khong_chung(tmp_path, cau)[0]
