"""Bảng bộ biến G3 kế thừa: chỗ đã được thay phải nói «nay là» ngay tại chỗ (28/12/2026).

Bảng máy soạn chép nguyên văn các mục người soạn của bản đã khoá, nên chép cả điều đã được quyết khác về sau: PI duyệt
một bảng mà mục trước nói một đằng, mục chép nói một nẻo. Bộ test giữ: (1) mỗi dòng khai ở `_dinh-chinh-ke-thua.csv`
được ghi «[nay là: …]» ngay sau chữ cũ và liệt kê kèm số mục; chữ cũ vẫn còn, và ra Word lời ghi không đổi nghĩa;
(2) khai sai một dòng thì không soạn, gói trình PI nói đúng lý do; (3) có tệp khai thì dấu nguồn đổi, không có thì dấu
của mọi bảng cũ giữ nguyên; (4) kế thừa tiếp từ bản đã ghi chú không ghi lần hai; (5) trường mới lấy bốn cột ở bộ biến,
khai thiếu một cột thì để «—»; (6) câu về trường không gắn mục tiêu tách trường đi vào biến tính khỏi trường PI phải hỏi
thu để làm gì. Dữ liệu giả, không PII.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bang_bien_g3 as BB  # noqa: E402
from test_bang_bien_g3_ke_thua_20261212 import STUDY, _de_tai, _dong_bien, _so_khoa  # noqa: E402

CU_DON_VI = "| Creatinin niệu | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN]"
CU_SO_O = "Số ô kết quả | 6 ô"


def _khai(d: Path, *dong: tuple, cot=BB.COT_DINH_CHINH) -> None:
    with (d / BB.TEP_DINH_CHINH).open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([cot, *dong])


def _soan(d: Path) -> tuple:
    return BB.soan(d, STUDY, ngay="2026-12-28")


def _muc(chu: str, dau: str) -> str:
    """Thân của mục cấp 2 có tiêu đề (bỏ số) bắt đầu bằng `dau`."""
    return "\n".join(next(than for t, than in BB._muc_cap2(chu)[1] if t.startswith(dau)))


def _so_muc(chu: str, dau: str) -> str:
    return next(x.split()[1].rstrip(".") for x in chu.splitlines() if x.startswith("## ") and dau in x)


# ───────────────────────── ghi «nay là» tại chỗ, liệt kê kèm số mục ─────────────────────────
def test_ghi_nay_la_ngay_sau_chu_cu_va_liet_ke(tmp_path):
    d = _de_tai(tmp_path)
    _khai(d, (CU_SO_O, "ghi mọi kết quả, mỗi kết quả một dòng", "CAPA-GIA-01"),
          (CU_DON_VI, "tên giả | đơn vị giả", "chủ nhiệm, 28/12/2026"))
    chu, xem = _soan(d)
    assert "| B1 | Số ô kết quả | 6 ô [nay là: ghi mọi kết quả, mỗi kết quả một dòng (CAPA-GIA-01)] |" in chu
    assert f"{CU_DON_VI} [nay là: tên giả / đơn vị giả (chủ nhiệm, 28/12/2026)] |" in chu, "không phá vách ngăn ô"
    ke = _muc(chu, "Nội dung kế thừa")
    b1, xn = _so_muc(chu, "Điểm cần chủ nhiệm quyết"), _so_muc(chu, "Bảng ánh xạ tên xét nghiệm")
    assert f"| {b1} | Số ô kết quả / 6 ô | ghi mọi kết quả, mỗi kết quả một dòng | CAPA-GIA-01 |" in ke
    assert f"| {xn} | / Creatinin niệu / [CẦN CHỦ NHIỆM ĐIỀN] / [CẦN CHỦ NHIỆM ĐIỀN] | tên giả / đơn vị giả |" in ke
    assert "đã thay 2 chỗ dưới đây" in ke and "PI đối chiếu và sửa trước khi duyệt" not in ke
    assert any("2 chỗ trong đó đã được thay" in x and "chép NGUYÊN VĂN" in x for x in xem)
    assert not any(BB.TEP_DINH_CHINH in x for x in xem), "đã khai thì không nhắc agent khai nữa"


def test_ra_word_loi_nay_la_khong_doi_nghia(tmp_path):
    """Ra Word thì mũi tên thành « đến »: dấu ghi bằng mũi tên thành «… đến nay là: …», đọc sai nghĩa."""
    import chuan_trinh_bay as TB  # noqa: PLC0415

    d = _de_tai(tmp_path)
    _khai(d, (CU_SO_O, "ghi mọi kết quả", "q1"), (CU_DON_VI, "tên giả", "q2"))
    chu, _ = _soan(d)
    word = "\n".join(TB.lam_sach_van_ban(x) for x in chu.splitlines())
    assert "đến nay là" not in word and "[nay là: ghi mọi kết quả (q1)]" in word and "[nay là: tên giả (q2)]" in word
    assert not BB.re.search(r"\[nay là: [^\]]*\]\(", chu), "không thành liên kết Markdown"


def test_khong_co_tep_khai_thi_nhac_agent_doi_chieu(tmp_path):
    chu, xem = _soan(_de_tai(tmp_path))
    assert "[nay là:" not in chu and "PI đối chiếu và sửa trước khi duyệt" in _muc(chu, "Nội dung kế thừa")
    assert any(f"khai từng chỗ ở `{BB.TEP_DINH_CHINH}`" in x for x in xem)


def test_chu_cu_o_hai_muc_thi_ghi_ca_hai_noi(tmp_path):
    d = _de_tai(tmp_path)
    p = d / "qms" / "luu_tru" / "G3" / "v1" / BB.ten_tep(STUDY)
    p.write_text(p.read_text(encoding="utf-8").replace("1. Chỉ chép dữ kiện có trong hồ sơ.",
                                                       "1. Chép theo Hệ mã giả.\n2. Lại theo Hệ mã giả."),
                 encoding="utf-8", newline="\n")
    _so_khoa(d, p)
    _khai(d, ("Hệ mã giả", "Hệ mã mới", "quyết định giả"))
    chu, _ = _soan(d)
    assert chu.count("Hệ mã giả [nay là: Hệ mã mới (quyết định giả)]") == 3
    hai = ", ".join((_so_muc(chu, "Quy tắc trích chung"), _so_muc(chu, "Danh mục mã")))
    assert f"| {hai} | Hệ mã giả | Hệ mã mới | quyết định giả |" in chu, "mỗi mục nêu một lần"


# ───────────────────────── khai sai thì không soạn ─────────────────────────
@pytest.mark.parametrize("dong, ly_do", [
    (("Số ô kết quả | 9 ô", "x", "y"), "không dòng nào của phần kế thừa có chữ «Số ô kết quả | 9 ô»"),
    (("DÒNG-CŨ-PHÁI-SINH", "x", "y"), "không dòng nào của phần kế thừa"),
    ((CU_SO_O, "", "y"), "phải có đủ chu_cu, nay_la, theo"),
    ((CU_SO_O, "x", " "), "phải có đủ chu_cu, nay_la, theo"),
    (("", "x", "y"), "phải có đủ chu_cu, nay_la, theo"),
    ((CU_SO_O, "x", "y", "ô thừa"), "bọc ô có dấu phẩy trong ngoặc kép"),
])
def test_khai_sai_thi_khong_soan_va_noi_ly_do(tmp_path, dong, ly_do):
    d = _de_tai(tmp_path)
    _khai(d, ("Hệ mã giả", "đúng", "đúng"), dong)
    chu, xem = _soan(d)
    assert chu is None and ly_do in "; ".join(xem), xem
    p, tb, ma = BB.ghi(d, STUDY)
    assert (p, ma) == (None, 2) and ly_do in tb and not (d / BB.ten_tep(STUDY)).exists()


def test_chu_cu_nam_trong_loi_thay_cua_dong_khac_thi_khong_soan(tmp_path):
    d = _de_tai(tmp_path)
    _khai(d, (CU_SO_O, "Bệnh giả thì ghi hết", "q1"), ("6 ô", "x", "q2"))
    assert BB.soan(d, STUDY)[0] is not None, "chữ cũ lồng nhau mà số lần không đổi vẫn soạn được"
    _khai(d, (CU_SO_O, "12 ô chứ không phải 6 ô", "q1"), ("6 ô", "x", "q2"))
    chu, xem = BB.soan(d, STUDY)
    assert chu is None and "trùng với chữ của một dòng khai trước đó" in xem[0]


def test_goi_trinh_pi_noi_dung_ly_do_khi_khai_sai(tmp_path):
    d = _de_tai(tmp_path)
    assert BB.ghi(d, STUDY)[2] == 0
    _khai(d, ("chữ không có", "x", "y"))
    goi = BB.goi_duyet(d, STUDY)
    assert goi["khong_do"] and "«chữ không có»" in goi["chan"] and "không soạn lại được bảng" in goi["chan"]


# ───────────────────────── dấu nguồn ─────────────────────────
@pytest.mark.parametrize("ham", ["dau_nguon", "_dau_nguon_v1"])
def test_dau_nguon_chi_doi_khi_co_tep_khai(tmp_path, ham):
    d = _de_tai(tmp_path)
    bon = [d / BB.MT.TEP_BO_BIEN, d / BB.MT.TEP_PHAI_SINH, d / BB.MT.TEP_MA_TRAN, d / BB.TEP_MA_THIEU]
    dau = getattr(BB, ham)
    khong = dau(d)
    if ham == "_dau_nguon_v1":
        assert khong == BB.CS.dau_van_tay_tep(*bon), "đề tài không khai gì: dấu của bảng cũ giữ nguyên"
    _khai(d, (CU_SO_O, "x", "y"))
    co = dau(d)
    _khai(d, (CU_SO_O, "x khác", "y"))
    assert len({khong, co, dau(d)}) == 3


def test_sua_tep_khai_sau_khi_soan_thi_bang_cu_bi_bao(tmp_path):
    d = _de_tai(tmp_path)
    _khai(d, (CU_SO_O, "x", "y"))
    assert BB.ghi(d, STUDY)[2] == 0 and BB.trang_thai(d, STUDY)["nguon_doi"] is False
    _khai(d, (CU_SO_O, "x khác", "y"))
    assert BB.trang_thai(d, STUDY)["nguon_doi"] is True
    assert "[nay là: x khác (y)]" in BB.goi_duyet(d, STUDY)["bang_moi"]


# ───────────────────────── kế thừa tiếp, dựng xlsx ─────────────────────────
def test_ke_thua_tiep_tu_ban_da_ghi_chu_khong_ghi_lan_hai(tmp_path):
    d = _de_tai(tmp_path)
    _khai(d, (CU_SO_O, "ghi mọi kết quả", "q1"))
    chu1, _ = _soan(d)
    luu = d / "qms" / "luu_tru" / "G3" / "v2"
    luu.mkdir(parents=True)
    (luu / BB.ten_tep(STUDY)).write_text(chu1, encoding="utf-8", newline="\n")
    _so_khoa(d, luu / BB.ten_tep(STUDY), so=2)
    chu2, _ = _soan(d)
    assert chu2.count("[nay là: ghi mọi kết quả (q1)]") == chu1.count("[nay là: ghi mọi kết quả (q1)]") == 1
    assert _muc(chu2, "Điểm cần chủ nhiệm quyết") == _muc(chu1, "Điểm cần chủ nhiệm quyết")


def test_xlsx_mang_theo_loi_nay_la(tmp_path):
    import sinh_bo_bien_xlsx as SX  # noqa: PLC0415

    d = _de_tai(tmp_path)
    _khai(d, (CU_DON_VI, "tên giả", "q1"))
    (d / BB.ten_tep(STUDY)).write_text(_soan(d)[0], encoding="utf-8", newline="\n")
    bang, loi = SX.du_lieu(d, STUDY, kiem_duyet=False)
    assert loi == [] and bang[SX.SHEET_ANH_XA][1][0][-1] == "[CẦN CHỦ NHIỆM ĐIỀN] [nay là: tên giả (q1)]"
    assert len(bang[SX.SHEET_ANH_XA][1]) == len(bang[SX.SHEET_DANH_MUC][1]) == 1, "bảng liệt kê không lẫn vào sheet"


# ───────────────────────── trường mới, trường không gắn mục tiêu ─────────────────────────
def _ghi_chu_truong(d: Path, ten: str, chu: str) -> None:
    p = d / BB.MT.TEP_BO_BIEN
    dong = list(csv.DictReader(p.open(encoding="utf-8", newline="")))
    next(r for r in dong if r["Variable / Field Name"] == ten)["Field Annotation"] = chu
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dong[0]))
        w.writeheader()
        w.writerows(dong)


BON_COT = "Nhóm: 0. Quản lý; Vai trò: Kiểm soát chất lượng; Mã chuẩn: —; Lý do: Biết ai kê; đối chiếu khi cần"


def test_truong_moi_lay_bon_cot_o_bo_bien(tmp_path):
    d = _de_tai(tmp_path)
    _ghi_chu_truong(d, "ma_bs", f"@HIDDEN; {BON_COT}")
    chu, xem = _soan(d)
    o = _dong_bien(chu, "ma_bs")
    assert o[-4:] == ["0. Quản lý", "Kiểm soát chất lượng", "—", "Biết ai kê; đối chiếu khi cần"]
    assert o[-5] == "@HIDDEN", "cột «Ghi chú» không lặp lại bốn cột"
    gop = " ".join(xem)
    assert "1 trường mới so với bảng v1" in gop and "PI đọc bốn cột này" in gop and "PI điền" not in gop


@pytest.mark.parametrize("chu", ["Nhóm: 0. Quản lý; Vai trò: Kiểm soát; Mã chuẩn: —", BON_COT.replace("—", ""),
                                 "Tên SPSS: MABS"])
def test_khai_thieu_mot_cot_thi_de_gach(tmp_path, chu):
    d = _de_tai(tmp_path)
    _ghi_chu_truong(d, "ma_bs", chu)
    bang, xem = _soan(d)
    o = _dong_bien(bang, "ma_bs")
    assert o[-4:] == ["—"] * 4 and o[-5] == chu.strip(), "không đoán, và ghi chú vẫn in nguyên"
    assert any("`ma_bs`" in x and "PI điền" in x for x in xem)


def test_truong_da_co_o_bang_truoc_van_giu_bon_cot_da_duyet(tmp_path):
    d = _de_tai(tmp_path)
    _ghi_chu_truong(d, "tuoi", BON_COT + "; Tên SPSS: TUOI")
    o = _dong_bien(_soan(d)[0], "tuoi")
    assert o[-4:] == ["2. Nhân khẩu", "Biến giải thích", "—", "Tính eGFR"] and o[-5] == "Tên SPSS: TUOI"


def test_truong_khong_gan_muc_tieu_tach_theo_bien_tinh(tmp_path):
    d = _de_tai(tmp_path)
    (d / BB.MT.TEP_MA_TRAN).write_text(
        ",".join(BB.MT.COT_BAT_BUOC) + "\n", encoding="utf-8", newline="\n")
    (d / BB.MT.TEP_PHAI_SINH).write_text(
        "ten_bien,nhan,kieu,dinh_nghia,bien_nguon,cong_thuc,lap_k,nguoi_duyet\n"
        "tuoi_65,Tuổi từ 65,nhi_phan,x,tuoi,tuoi >= 65,,\n"
        "creat_x_k,Quy đổi,lien_tuc,x,creat_k_gt,creat_{k}_gt * 2,1-creat,\n"
        'nhieu_lan,Nhiều lần,nhi_phan,x,,"so_lan_creat >= 2 and co_it_nhat(ho(""creat_{k}_ngay"", 1, ""creat""), '
        '"">"", 0) == 1",,\n', encoding="utf-8", newline="\n")
    cau = next(x for x in _soan(d)[1] if "không gắn thẳng mục tiêu" in x)
    assert cau == ("5 trường không gắn thẳng mục tiêu nào trong ma trận: 4 trường đi vào một biến tính (ô tính sẵn "
                   "hoặc biến phái sinh); 1 trường còn lại PI xem thu để làm gì: `ma_bs`")


def test_truong_nguon_nhan_ca_o_danh_so_va_o_calc(tmp_path):
    bo = {"do_1_gt": {}, "do_2_gt": {}, "can": {}, "bmi": {"Field Type": "calc",
          "Choices, Calculations, OR Slider Labels": "[can] / 2"}, "le": {}}
    assert BB._nguon_bien_tinh(tmp_path, bo, {"x": {"bien_nguon": "do_k_gt; bmi"}}) == {"do_1_gt", "do_2_gt", "can",
                                                                                        "bmi"}
