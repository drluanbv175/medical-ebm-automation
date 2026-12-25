# -*- coding: utf-8 -*-
"""Bản sạch gửi tạp chí và các chốt thêm sau khi đọc bản thảo giả lập như một phản biện (23/12/2026).

1. Bản sạch: không còn dấu vết máy (tên tệp, mã phân tích, mã cổng, tên biến), không mất số nào của Tóm tắt, Kết quả,
   Kết luận; bảng, hình, tài liệu tham khảo đánh số theo thứ tự xuất hiện.
2. Tệp Word: biết mình dựng từ bản .md nào; chỗ người viết sửa thẳng trong Word không bao giờ bị dựng đè mất.
3. Số người ngẫu nhiên hoá viết trong bài phải khớp sổ sàng lọc.
4. SAP chốt gán đa trị thì ước lượng của ca đầy đủ không được đứng ở vị trí kết quả chính.
5. Kaplan–Meier không vẽ «nhóm» cho từng giá trị của biến định lượng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import chay_xuyen_suot as CXS  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests import test_chay_xuyen_suot_20261222 as TX  # noqa: E402

MA = "ZZ-BAN-NOP"
NHAN = {"nhom_dieu_tri": {"nhan": "Nhóm điều trị", "ma": {"1": "Can thiệp", "0": "Chăm sóc thường quy"}},
        "tuoi": {"nhan": "Tuổi"}, "ha_nen": {"nhan": "Huyết áp ban đầu (mmHg)"}}
VAN = """# Khung bản thảo

## TIÊU ĐỀ

Can thiệp nhắc thuốc và kiểm soát huyết áp: thử nghiệm ngẫu nhiên

## TÓM TẮT

**Background:** Tăng huyết áp thường gặp (PMID 11111111).

**Results:** Trong 220 người được phân bổ ngẫu nhiên, 208 người được phân tích; 95% CI -0,31–-0,01, p = 0,020.

**Conclusions:** Can thiệp làm tăng tỷ lệ đạt đích (PR 1,46).

## I. GIỚI THIỆU

Tài liệu nền thứ hai [3]; tài liệu đầu nhắc lại [1]. Bài thứ ba báo tỷ lệ tương tự, PMID 33333333.

## III. KẾT QUẢ

Phân bổ ngẫu nhiên 220 người, phân tích 208 người; hiệu số nguy cơ có 95% CI -0,31–-0,01, p = 0,020.

**§2 Kết cục chính — Bảng 2:**

*Chép từ tóm tắt G6 của phân tích chính*

*Ước lượng của kết cục chính*

| Nhóm | n | PR |
|---|---|---|
| Nhóm 1 | 104 | 1,46 |

**`DN_ca_day_du`** (SAP §6) — Phân tích ca đầy đủ — `G6_table4_poisson_pr.txt`, n = 190

Hiệp biến định trước: tuoi, ha_nen.

## V. KẾT LUẬN

Tỷ lệ đạt đích cao hơn ở nhóm can thiệp (PR 1,46).

## TÀI LIỆU THAM KHẢO

[1] Nguyen A. Bài một. PMID 11111111.
[2] Tran B. Bài hai không ai dẫn. PMID 22222222.
[3] Le C. Bài ba. PMID 33333333.

## PHỤ LỤC

Bảng kiểm.
"""


@pytest.fixture()
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: NHAN)
    monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {"trang_thai": "KHONG"}})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {"1": "can thiệp", "0": "chăm sóc thường quy"})
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    (d / f"G7_A8_MANUSCRIPT_{MA}.md").write_text(VAN, encoding="utf-8", newline="\n")
    return d


# ═════════════════════════════════════════ 1. Bản sạch ═════════════════════════════════════════
def test_ban_sach_het_dau_vet_may_va_giu_moi_con_so(out):
    sach, thua = BN.ban_sach(VAN, out, MA)
    for vet in ("G6", "SAP §", "§2", "DN_ca_day_du", "ha_nen", "`", "PMID 11111111).", "Background", "95% CI"):
        assert vet not in sach, vet
    assert "tuổi, huyết áp ban đầu" in sach and "Nhóm can thiệp" in sach
    assert "−0,31 đến −0,01" in sach, "khoảng có số âm viết bằng chữ «đến»"
    assert BN.so_mat(VAN, sach) == []
    assert sach.startswith("# Can thiệp nhắc thuốc") and "Khung bản thảo" not in sach
    assert thua == ["[2] Tran B. Bài hai không ai dẫn. PMID 22222222."]


def test_trich_dan_danh_so_theo_thu_tu_xuat_hien(out):
    sach, _ = BN.ban_sach(VAN, out, MA)
    than, muc = sach.split(BN.TIEU_DE_TLTK)
    assert "tỷ lệ tương tự [1]." in than and "PMID" not in than, "PMID viết trần trong câu cũng thành số tham khảo"
    assert "thứ hai [1]; tài liệu đầu nhắc lại [2]" in than
    assert "[1] Le C." in muc and "[2] Nguyen A." in muc and "Tran B." not in muc


@pytest.mark.parametrize("thiet_ke, thuoc_do, ten", [
    ("rct", "RR", "nguy cơ tương đối"), ("cohort", "RR", "nguy cơ tương đối"),
    ("cross_sectional", "PR", "tỷ số tỷ lệ hiện mắc"), ("case_control", "PR", "tỷ số tỷ lệ hiện mắc")])
def test_thuoc_do_goi_dung_theo_thiet_ke(out, thiet_ke, thuoc_do, ten):
    """Poisson vững ở thử nghiệm và thuần tập cho tỷ số nguy cơ (RR); chỉ cắt ngang mới là tỷ số tỷ lệ hiện mắc."""
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": thiet_ke}}}),
                                         encoding="utf-8", newline="\n")
    sach, _ = BN.ban_sach(VAN.replace("Bài một.", "Bài một PR."), out, MA)
    than, muc = sach.split(BN.TIEU_DE_TLTK)
    assert than.count(f"({ten} [{thuoc_do}] 1,46)") == 2, "Tóm tắt và thân bài đều giải nghĩa ở lần nhắc đầu"
    assert f"| {thuoc_do} |" in than
    assert "Bài một PR." in muc, "tên bài trong danh mục giữ nguyên chữ của nguồn"


def test_chu_noi_bo_va_tieng_anh_thanh_chu_bai_bao():
    van = ("Khai ở bộ biến G3, trước khi xem dữ liệu; complete case vs MI; tỷ lệ theo phân nhóm tiền định ở §7. "
           "Multiple Imputation (MI, m=20, method=pmm); sai số chuẩn robust; sai số robust; 95%CI; ký ngày 2026-12-23.")
    assert BN._chuan_thuat_ngu(van, "") == (
        "Khai ở bộ biến số, trước khi xem dữ liệu; phân tích ca đầy đủ so với gán đa trị; tỷ lệ theo phân nhóm tiền "
        "định trong kế hoạch phân tích. gán đa trị (multiple imputation, m = 20, ghép trung bình dự báo); sai số chuẩn "
        "vững; sai số chuẩn vững; KTC 95%; ký ngày 23/12/2026.")


def test_hinh_uoc_luong_goi_dung_thuoc_do(tmp_path, monkeypatch):
    import bieu_do_hoi_quy as HQ
    import hinh_g6 as H

    monkeypatch.setattr(H, "_bang_tho_hieu_chinh", lambda _c: {
        "OR": [], "PR": [{"bien": "x", "muc": "Phân tích chính", "mo_hinh": "Hiệu chỉnh (SAP)"}]})
    monkeypatch.setattr(HQ, "ve_forest_uoc_luong", lambda _b, do, *_a, **_k: goi.append(do))
    for thiet_ke, thuoc_do in (("rct", "RR"), ("cross_sectional", "PR")):
        goi = []
        kq = H.sinh(MA, tmp_path, [], {}, thiet_ke)
        assert goi == [thuoc_do] and f"({thuoc_do}) hiệu chỉnh, khoảng tin cậy 95%: phân tích chính" in str(kq)


def test_bang_va_hinh_co_so_theo_thu_tu():
    assert BN._danh_so_bang(["## III. KẾT QUẢ", "*ước lượng chính*", "", "|a|", "|-|", "", "**Kết cục phụ:**", "|b|"])[
        1:] == ["*Bảng 1. Ước lượng chính*  ", "", "|a|", "|-|", "", "**Kết cục phụ:**",
                "*Bảng 2. Kết cục phụ*  ", "", "|b|"]
    assert BN._danh_so_hinh("![Hình 5. Luồng](a)\n![Hình 2. KM](b)\nxem Hình 2, Hình 5.") == \
        "![Hình 1. Luồng](a)\n![Hình 2. KM](b)\nxem Hình 2, Hình 1."


def test_so_bi_roi_khoi_ban_sach_thi_bao_va_ma_thoat_1(out, capsys):
    sach, _ = BN.ban_sach(VAN, out, MA)
    mat = BN.so_mat(VAN, sach.replace("104", "xx"))
    assert mat == ["104"]
    kq = {"tep": BN.tep_word(out, MA), "tltk_khong_dan": [], "so_mat": mat, "ban_luu": None}
    assert BN.bao_ket_qua(kq) == 1 and "104" in capsys.readouterr().out
    assert BN.bao_ket_qua({**kq, "so_mat": []}) == 0


# ═════════════════════════════════════════ 2. Tệp Word ═════════════════════════════════════════
def _sua_word(p: Path, cu: str, moi: str) -> None:
    import docx

    d = docx.Document(str(p))
    dich = next(x for x in d.paragraphs if cu in x.text)
    chu = dich.text.replace(cu, moi)
    for r in dich.runs[1:]:
        r.text = ""
    dich.runs[0].text = chu
    d.save(str(p))


def test_word_biet_minh_dung_tu_ban_md_nao(out):
    assert BN.word_khop(out, MA) is None, "chưa có tệp Word"
    kq = BN.ghi_word(out, MA)
    assert BN.word_khop(out, MA) is True and kq["so_mat"] == [] and kq["ban_luu"] is None
    md = out / f"G7_A8_MANUSCRIPT_{MA}.md"
    md.write_text(VAN.replace("1,46", "1,42"), encoding="utf-8", newline="\n")
    assert BN.word_khop(out, MA) is False
    assert "dựng từ bản thảo cũ" in G7Q._word_lac_hau(out, MA, VAN)
    assert BN.ghi_word(out, MA)["ban_luu"] is None, "Word chưa ai sửa thì không sinh bản sao"
    assert BN.word_khop(out, MA) is True and G7Q._word_lac_hau(out, MA, VAN) == ""


def test_word_luu_lai_khong_sua_chu_thi_van_khop(out):
    import docx

    BN.ghi_word(out, MA)
    p = BN.tep_word(out, MA)
    docx.Document(str(p)).save(str(p))
    assert BN.da_sua_tay(p) is False and BN.word_khop(out, MA) is True


def test_cho_sua_thang_trong_word_khong_mat(out, capsys, monkeypatch):
    BN.ghi_word(out, MA)
    p = BN.tep_word(out, MA)
    _sua_word(p, "cao hơn ở nhóm can thiệp", "cao hơn rõ ở nhóm can thiệp")
    assert BN.da_sua_tay(p) is True and BN.word_khop(out, MA) is False
    assert "sửa thẳng trong Word" in G7Q._word_lac_hau(out, MA, VAN)
    khac = BN.khac_voi_ban_md(out, MA)
    assert len(khac) == 1 and "cao hơn ở nhóm" in khac[0][0] and "cao hơn rõ ở nhóm" in khac[0][1]
    monkeypatch.setattr(BN, "BASE", out.parent.parent)
    assert BN.main(["--study", MA, "--so-word"]) == 1 and "+ tệp Word: Tỷ lệ đạt đích cao hơn rõ" in \
        capsys.readouterr().out
    assert BN.main(["--study", MA, "--ghi"]) == 0
    luu = list(out.glob("*.bak-*.docx"))
    assert len(luu) == 1 and any("cao hơn rõ ở nhóm" in x for x in BN._dong_word(luu[0]))
    assert luu[0].name in capsys.readouterr().out and BN.word_khop(out, MA) is True


def test_word_khong_mang_dau_thi_giu_ban_cu(out):
    import docx

    d = docx.Document()
    d.add_paragraph("Bản bác sĩ tự gõ")
    d.save(str(BN.tep_word(out, MA)))
    luu = BN.ghi_word(out, MA)["ban_luu"]
    assert luu is not None and BN._dong_word(luu) == ["Bản bác sĩ tự gõ"], "không biết nguồn thì giữ, không đoán"


def test_bo_sinh_khung_cung_dong_dau_va_giu_word_sua_tay(out):
    p = G7.export_docx_g7("## TÓM TẮT\n\nNội dung khung.\n", MA, out)
    assert BN.da_sua_tay(p) is False and BN.dau_trong_word(p) == ""
    _sua_word(p, "Nội dung khung.", "Nội dung bác sĩ viết.")
    G7.export_docx_g7("## TÓM TẮT\n\nKhung mới.\n", MA, out)
    luu = list(out.glob("*.bak-*.docx"))
    assert len(luu) == 1 and "Nội dung bác sĩ viết." in BN._dong_word(luu[0])


def _ctx_g7(tmp_path, monkeypatch):
    ctx = TX.Ctx(tmp_path)
    ctx.bang = TX._chuoi("G6")
    a8 = ctx.ghi(f"G7_A8_MANUSCRIPT_{TX.MA}.md", VAN)
    ctx.ghi(f"G6_DIEN_GIAI_{TX.MA}.md")
    ctx.ghi("G6_SAP_ket_qua.json", {})
    monkeypatch.setattr(ctx, "chay", lambda _l: (0, ""), raising=False)
    monkeypatch.setattr(ctx, "sinh_truoc_khoa", lambda _g: False, raising=False)
    monkeypatch.setattr(ctx.so, "cu", lambda *_a: False)
    monkeypatch.setattr(ctx.so, "dau_ra_nguyen", lambda *_a: False)
    return ctx, a8


def test_chuoi_tu_dung_word_va_giao_agent_khi_word_bi_sua_tay(tmp_path, monkeypatch, out):
    ctx, a8 = _ctx_g7(tmp_path, monkeypatch)
    b = CXS.buoc_g7(ctx, ctx.bang)
    assert (b.ma, b.loai) == ("G7.word", CXS.MAY) and b.lenh == ["ban_nop_g7.py", "--study", TX.MA, "--ghi"]
    BN.ghi_word(ctx.out, TX.MA)
    b = CXS.buoc_g7(ctx, ctx.bang)
    assert b is None or not b.ma.startswith("G7.word"), "Word đã khớp thì đi tiếp"
    _sua_word(BN.tep_word(ctx.out, TX.MA), "Bảng kiểm.", "Bảng kiểm đã đọc.")
    b = CXS.buoc_g7(ctx, ctx.bang)
    assert (b.ma, b.loai) == ("G7.word_sua_tay", CXS.AGENT), "không dựng đè chỗ người viết sửa"
    assert any("--so-word" in x for x in b.chi_tiet) and any("--ghi" in x for x in b.chi_tiet)


# ═════════════════════════════════ 3. Số người ngẫu nhiên hoá ═════════════════════════════════
@pytest.mark.parametrize("cau, dat", [
    ("Trong 220 người được phân bổ ngẫu nhiên, 208 người được phân tích.", True),
    ("Có 110 người được phân bổ ngẫu nhiên vào nhóm can thiệp.", True),
    ("Trong 208 người được ngẫu nhiên hoá, tuổi trung bình là 60.", False),
    ("Chúng tôi ngẫu nhiên hoá 208 người bệnh.", False),
])
def test_so_ngau_nhien_hoa_phai_khop_so_sang_loc(tmp_path, monkeypatch, cau, dat):
    monkeypatch.setattr(G7, "so_phan_bo_ngau_nhien_g7", lambda *_a: {"tong": 220, "nhanh": [110, 110]})
    kq = G7Q.doi_chieu_so_ngau_nhien(tmp_path, MA, cau)
    assert kq["status"] == ("PASS" if dat else "BLOCK"), kq
    if not dat:
        assert "208" in kq["evidence"] and "220" in kq["evidence"]


def test_khong_co_so_sang_loc_thi_khong_ket_luan(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "so_phan_bo_ngau_nhien_g7", lambda *_a: {})
    assert G7Q.doi_chieu_so_ngau_nhien(tmp_path, MA, "Trong 208 người được ngẫu nhiên hoá.") is None


# ═════════════════════════════════ 4. Gán đa trị là phân tích chính ═════════════════════════════════
CA, MI = (1.42, 1.09, 1.85), (1.456, 1.105, 1.918)


@pytest.fixture()
def out_mi(tmp_path, monkeypatch):
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({
        "dac_ta_phan_tich": {"group": "nhom"},
        "poisson_pr": {"results": [{"variable": "nhom", "PR_adj": CA[0], "CI_95": CA[1:], "p": 0.01},
                                   {"variable": "tuoi", "PR_adj": 1.0, "CI_95": [0.9, 1.1], "p": 0.9}]},
        "multiple_imputation": {"results": [{"variable": "nhom", "PR_adj": MI[0], "CI_95": MI[1:], "p": 0.008}]},
    }), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "_dac_ta_chinh_g6", lambda *_a: {})
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: {})
    monkeypatch.setattr(G7, "_phan_tich_chinh_g6", lambda *_a: "mi")
    return tmp_path


def test_doc_dung_hai_uoc_luong_cua_bien_nhom(out_mi, monkeypatch):
    assert DG.uoc_luong_gan_da_tri(MA, out_mi) == {"chinh": [MI], "ca_day_du": [CA]}
    monkeypatch.setattr(G7, "_phan_tich_chinh_g6", lambda *_a: "ca_day_du")
    assert DG.uoc_luong_gan_da_tri(MA, out_mi) is None, "SAP không chốt gán đa trị thì không áp luật này"


@pytest.mark.parametrize("cau, nham", [
    ("PR hiệu chỉnh 1,42 (KTC 95% 1,09–1,85).", True),
    ("PR hiệu chỉnh 1,42 (KTC 95% 1,09 đến 1,85).", True),
    ("PR hiệu chỉnh sau gán đa trị 1,46 (KTC 95% 1,11–1,92).", False),
    ("Phân tích ca đầy đủ cho kết quả tương tự: 1,42 (KTC 95% 1,09–1,85).", False),
    ("Tuổi trung bình 60,2 (KTC 95% 58,1–62,3).", False),
])
def test_cau_trinh_ca_day_du_nhu_ket_qua_chinh(cau, nham):
    assert bool(DG.cau_dung_nham_ca_day_du(cau, {"chinh": [MI], "ca_day_du": [CA]})) is nham


def test_hai_khoang_trung_nhau_khi_lam_tron_thi_khong_bao():
    ul = {"chinh": [(1.421, 1.091, 1.849)], "ca_day_du": [CA]}
    assert DG.cau_dung_nham_ca_day_du("PR 1,42 (KTC 95% 1,09–1,85).", ul) == []


def test_cong_g7_chan_tom_tat_trinh_ca_day_du(out_mi):
    def van(uoc):
        return (f"## TÓM TẮT\n\n**Results:** Kiểm soát huyết áp: {uoc}.\n\n## I. GIỚI THIỆU\n\nx\n\n"
                "## V. KẾT LUẬN\n\nKiểm soát huyết áp cao hơn ở nhóm can thiệp.\n\n## KHAI BÁO\n")

    meta = {"gate_params": {"G1": {"primary_outcome": "Kiểm soát huyết áp"}}}
    kq = G7Q.cham_chong_spin(van("PR 1,42 (KTC 95% 1,09–1,85)"), out_mi, MA, meta, "rct")
    assert kq["status"] == "BLOCK" and "gán đa trị" in kq["evidence"] and "1,46" in kq["evidence"]
    kq = G7Q.cham_chong_spin(van("PR 1,46 (KTC 95% 1,11–1,92)"), out_mi, MA, meta, "rct")
    assert "gán đa trị" not in kq["evidence"], kq


# ═════════════════════════════════ 5. Kaplan–Meier và biến định lượng ═════════════════════════════════
def test_km_khong_chia_nhom_theo_tung_gia_tri_dinh_luong():
    df = pd.DataFrame({"t": [float(i % 9 + 1) for i in range(60)], "e": [i % 2 for i in range(60)],
                       "lieu": [i * 0.5 for i in range(60)], "nhom": [i % 2 for i in range(60)]})
    kq = RSA.kaplan_meier_summary(df, "t", "e", "lieu")
    assert kq["groups"] == {} and "biến định lượng" in kq["bo_qua"] and "60" in kq["bo_qua"]
    assert set(RSA.kaplan_meier_summary(df, "t", "e", "nhom")["groups"]) == {"0", "1"}
