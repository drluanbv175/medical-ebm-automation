"""Lỗi trình bày tìm được khi đọc bài đồng thuận, đối chứng công khai, thuần tập, trước–sau, dự báo như phản biện
(24/12/2026): số in đủ bốn chữ số lẻ của tệp máy; phân tích có biến nhóm riêng mất tên nhóm hoặc bị dán tên nhóm của
phân tích chính; nhóm Có/Không chỉ ghi «nhóm có»; mức của biến phân loại xếp theo số người; N của đầu Bảng 1 lệch N của
cột."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

KQ = "## III. KẾT QUẢ"


def _tron(*dong: str, muc: str = KQ, he_so: bool = False) -> list:
    return BN._tron_so([muc, "", *dong], he_so)[2:]


# ───────────────────────────── làm tròn: câu văn ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    # ba số của một ước lượng cùng số chữ số lẻ; số 0 cuối được bù lại
    ("PR = 1,3899 (KTC 95% 1,103–1,7514), p = 0,005", "PR = 1,39 (KTC 95% 1,10–1,75), p = 0,005"),
    ("MD = -4,1103 (95% CI -8,2396 đến 0,0189)", "MD = -4,11 (95% CI -8,24 đến 0,02)"),
    ("β của nhóm A = 4,4478; KTC 95% 2,1427–6,7529.", "β của nhóm A = 4,45; KTC 95% 2,14–6,75."),
    # hiệu số tỷ lệ ba chữ số lẻ; khoảng tin cậy hẹp thêm chữ số
    ("Hiệu số nguy cơ thô (A − B): RD = 0,2 (KTC 95% 0,0657–0,3343)",
     "Hiệu số nguy cơ thô (A − B): RD = 0,200 (KTC 95% 0,066–0,334)"),
    ("OR = 1,0391 (KTC 95% 1,0252–1,0533)", "OR = 1,039 (KTC 95% 1,025–1,053)"),
    # cận không được làm tròn cho chạm 1 hoặc 0
    ("OR = 1,3012 (KTC 95% 1,0031–1,6879)", "OR = 1,301 (KTC 95% 1,003–1,688)"),
    ("MD = 2,1114 (KTC 95% -0,0041 đến 4,2269)", "MD = 2,111 (KTC 95% -0,004 đến 4,227)"),
    # trung bình (SD) của hai nhóm cùng số chữ số lẻ, theo độ lệch chuẩn lớn hơn
    ("nhóm A: trung bình 87,838 (SD 10,109); nhóm B: trung bình 81,135 (SD 9,358)",
     "nhóm A: trung bình 87,8 (SD 10,1); nhóm B: trung bình 81,1 (SD 9,4)"),
    ("phương sai giữa người = 208,3361, W = 0,9833, độ dốc 0,00482", "phương sai giữa người = 208,3, W = 0,983, độ dốc "
     "0,0048"),
    ("chi phí 1.250.000,1256 đồng", "chi phí 1.250.000,1 đồng"),
    ("RD = -0,0 (KTC 95% -0,0177 đến 0,0177)", "RD = 0,000 (KTC 95% -0,018 đến 0,018)"),
    # giá trị p, mức ý nghĩa, ngưỡng, biên là mốc định trước; hai chữ số lẻ thì đã gọn
    ("α = 0,0125; ngưỡng Bonferroni = 0,0167; biên 0,0755", None),
    ("RR 1,39 (KTC 95% 1,1–1,75)", None),
    ("p tương tác = 0,3551", None),
])
def test_lam_tron_so_trong_cau(vao, ra):
    assert _tron(vao) == [ra or vao]


def test_phan_khac_chi_rut_so_dai_tu_bon_chu_so_le():
    """Số ba chữ số lẻ ở Bàn luận có thể chép từ bài khác; danh mục tài liệu và phụ lục giữ nguyên."""
    cau = "TEXT4BP báo HR 0,793 (KTC 95% 0,652–0,965); RR giả định 1,4583"
    assert _tron(cau, muc="## IV. BÀN LUẬN") == ["TEXT4BP báo HR 0,793 (KTC 95% 0,652–0,965); RR giả định 1,46"]
    for muc in (BN.TIEU_DE_TLTK, "## PHỤ LỤC A"):
        assert _tron(cau, muc=muc) == [cau]
    assert _tron(cau.replace("HR", "OR"), muc=BN.TIEU_DE_BO_SUNG)[0].startswith("TEXT4BP báo OR 0,79 (")


# ───────────────────────────── làm tròn: bảng ─────────────────────────────
def test_bang_uoc_luong_va_khoang_tin_cay_cung_so_chu_so_le():
    ra = _tron("| Biến | PR hiệu chỉnh | KTC 95% | p |", "|---|---|---|---|",
               "| Nhóm: Tin nhắn | 1,3899 | 1,103–1,7514 | 0,005 |", "| Tuổi (năm) | 0,9956 | 0,9873–1,0039 | 0,298 |")
    assert ra[2:] == ["| Nhóm: Tin nhắn | 1,39 | 1,10–1,75 | 0,005 |", "| Tuổi (năm) | 0,996 | 0,987–1,004 | 0,298 |"]


def test_bang_sai_so_chuan_va_bac_tu_do():
    ra = _tron("| Hệ số | Ước lượng | Sai số chuẩn | Bậc tự do | KTC 95% | p |", "|---|---|---|---|---|---|",
               "| Hệ số chặn | 150,4870 | 1,3800 | 626,5159 | 147,7769–153,1971 | < 0,001 |")
    assert ra[2] == "| Hệ số chặn | 150,5 | 1,4 | 626,5 | 147,8–153,2 | < 0,001 |"


def test_bang_trung_binh_do_lech_chuan_cung_so_chu_so_le_ca_bang():
    ra = _tron("| Thời điểm | n | Trung bình | SD | KTC 95% |", "|---|---|---|---|---|",
               "| 0 | 185 | 150,9459 | 20,8649 | 147,9194–153,9725 |",
               "| 3 | 180 | 141,2111 | 9,7649 | 139,7752–142,6470 |")
    assert ra[2:] == ["| 0 | 185 | 150,9 | 20,9 | 147,9–154,0 |", "| 3 | 180 | 141,2 | 9,8 | 139,8–142,6 |"]


def test_bang_thuoc_do_la_hieu_so_ty_le_giu_ba_chu_so_le():
    dau = ["| Kết cục | Thước đo | Ước lượng điểm | KTC 95% | p |", "|---|---|---|---|---|"]
    ra = _tron(*dau, "| Kiểm soát | Hiệu số nguy cơ thô | 0,1869 | 0,058–0,3159 | 0,008 |",
               "| Kiểm soát | Tỷ số nguy cơ | 0,8369 | 0,7158–0,9759 | 0,020 |")
    assert ra[2] == "| Kiểm soát | Hiệu số nguy cơ thô | 0,187 | 0,058–0,316 | 0,008 |"
    assert ra[3] == "| Kiểm soát | Tỷ số nguy cơ | 0,84 | 0,72–0,98 | 0,020 |"


@pytest.mark.parametrize("o, ra", [
    (("63,00 [52,00–74,00]", "61,00 [51,00–73,00]"), ("63 [52–74]", "61 [51–73]")),
    (("62,00 [50,25–73,00]", "72,00 [57,25–78,75]"), ("62,0 [50,3–73,0]", "72,0 [57,3–78,8]")),
    (("2727,55 [1377,02–4252,82]", "3947,35 [2418,20–5025,30]"), ("2728 [1377–4253]", "3947 [2418–5025]")),
    (("4,20 [3,11–5,02]", "4,40 [3,31–5,12]"), ("4,20 [3,11–5,02]", "4,40 [3,31–5,12]")),
    (("144,73 ± 12,12", "141,02 ± 9,88"), ("144,7 ± 12,1", "141,0 ± 9,9")),
    (("23,45 ± 3,12", "24,01 ± 2,98"), ("23,45 ± 3,12", "24,01 ± 2,98")),
])
def test_bang_mot_hai_nhom_cung_so_chu_so_le(o, ra):
    assert _tron("| Biến | Nhóm A | Nhóm B | p |", "|---|---|---|---|", f"| Tuổi | {o[0]} | {o[1]} | 0,5 |")[2] == (
        f"| Tuổi | {ra[0]} | {ra[1]} | 0,5 |")


def test_bai_mo_hinh_du_bao_giu_du_chu_so_cua_he_so():
    """TRIPOD+AI: người khác phải tính lại được nguy cơ từ hệ số — chỉ bảng hệ số và câu phương trình được giữ."""
    he_so = ["| Yếu tố | OR | KTC 95% | p |", "|---|---|---|---|", "| NT-proBNP | 1,0003 | 1,0002–1,0004 | < 0,001 |"]
    pt = "*Hệ số hồi quy đầy đủ của mô hình (β):* hằng số = -4,286; Tuổi (năm) = 0,03840"
    mo_ta = ["| Biến | Nhóm A | Nhóm B | p |", "|---|---|---|---|",
             "| Tuổi | 62,00 [50,00–73,00] | 72,00 [57,00–78,00] | 0,1 |"]
    assert _tron(*he_so, "", pt, he_so=True) == [*he_so, "", pt]
    assert _tron(*mo_ta, he_so=True)[2] == "| Tuổi | 62 [50–73] | 72 [57–78] | 0,1 |"
    assert _tron("Điểm Brier = 0,14712", he_so=True) == ["Điểm Brier = 0,147"]


def test_gia_tri_p_cua_ban_nop():
    ra = BN._p_cua_ban_nop(["t = -4,32, p < 0,0001", "", "| Biến | OR | p tỷ số hợp lý phạt |", "|---|---|---|",
                            "| Tuổi | 1,2 | 0,0089 |"])
    assert ra[0] == "t = -4,32, p < 0,001" and ra[4] == "| Tuổi | 1,2 | 0,009 |"


# ───────────────────────────── kiểm rơi số vẫn chặt ─────────────────────────────
def test_so_mat_nhan_so_da_lam_tron_nhung_van_bat_so_roi():
    van = ("## III. KẾT QUẢ\n\n| Biến | PR | KTC 95% | p |\n|---|---|---|---|\n"
           "| Tuổi | 1,3899 | 1,103–1,7514 | 0,005 |\n\nHiệu số 104,2519 mmHg.\n")
    sach = "\n".join(BN._tron_so(van.split("\n")))
    assert "1,39 | 1,10–1,75" in sach and "104,3" in sach
    assert BN.so_mat(van, sach) == []
    assert BN.so_mat(van, sach.replace("1,10–1,75", "1,10–1,80")) == ["1,7514"]
    assert BN.so_mat(van, sach.replace("104,3", "104")) == ["104,2519"]


# ───────────────────────────── chữ của hệ, câu thừa ─────────────────────────────
def test_ban_nop_bo_ten_tep_may_va_tham_so_khong_dung_toi():
    d = BN._lam_sach_dong("đặc tả của kế hoạch phân tích đã khoá (G6_DAC_TA_SAP.json): 1 phân tích chính", {}, {})
    assert d == "đặc tả của kế hoạch phân tích đã khoá: 1 phân tích chính"
    d = BN._lam_sach_dong("quy tắc Lu 2016, với tỷ lệ ước tính = 0,5 (công thức ước lượng một tỷ lệ (p) của mã chuỗi "
                          "cắt ngang chỉ để đối chiếu), N = 148.", {}, {})
    assert d == "quy tắc Lu 2016, N = 148."
    assert BN.chu_cua_he_con_lai("theo tệp G6_DAC_TA_SAP đã khoá")


# ───────────────────────────── tên nhóm ─────────────────────────────
def _nhan(ma):
    return {"tx": {"nhan": "Tiếp xúc ban đêm (≥ 1 lần/tuần)", "ma": ma},
            "nhom": {"nhan": "Nhóm", "ma": {"0": "A", "1": "B"}}}


@pytest.mark.parametrize("ma, ten1, ten0", [
    ({"0": "Khác nhà", "1": "Cùng nhà"}, "nhóm cùng nhà", "nhóm khác nhà"),
    ({"0": "Không", "1": "Có"}, "nhóm có tiếp xúc ban đêm (≥ 1 lần/tuần)",
     "nhóm không tiếp xúc ban đêm (≥ 1 lần/tuần)"),
    ({}, "nhóm «Tiếp xúc ban đêm (≥ 1 lần/tuần)» bằng 1", "nhóm «Tiếp xúc ban đêm (≥ 1 lần/tuần)» bằng 0"),
])
def test_phan_tich_co_bien_nhom_rieng_mang_ten_nhom_cua_no(ma, ten1, ten0):
    """Phân tích chính cũng mang mã 0/1 ⇒ tên «A», «B» của nó không được dán cho biến khác."""
    tt = {"dac_ta_phan_tich": {"group": "tx"}, "primary_outcome": {"groups": ["0", "1"]}}
    khoi = G7.gan_ten_nhom_rieng(["(`1` so với `0`): OR = 2"], tt, "nhom", _nhan(ma))
    ra = G7.gan_ten_nhom(khoi, {"0": "A", "1": "B"})
    assert ra == [f"({ten1} so với {ten0}): OR = 2"]


def test_cung_bien_nhom_voi_phan_tich_chinh_thi_de_buoc_sau_gan_ten():
    khoi = ["(`1` so với `0`): OR = 2"]
    assert G7.gan_ten_nhom_rieng(khoi, {"dac_ta_phan_tich": {"group": "nhom"}}, "nhom", _nhan({})) == khoi


def test_nhom_co_khong_mang_ten_bien_o_bang_mot():
    tt = {"dac_ta_phan_tich": {"group": "ppi"}, "table1": {"n_per_group": {"0": 5, "1": 6}}}
    bien = [{"variable": "ppi", "field_type": "radio", "label": "Dùng PPI liên tục", "choices": "0, Không | 1, Có"}]
    assert G7.nhan_nhom_bang1(tt, bien) == {"0": "không dùng PPI liên tục", "1": "có dùng PPI liên tục"}
    bien[0]["choices"] = "0, Chứng | 1, Can thiệp"
    assert G7.nhan_nhom_bang1(tt, bien) == {"0": "Chứng", "1": "Can thiệp"}


def test_ban_nop_goi_ten_nhom_co_khong_nhu_ban_thao(tmp_path):
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"dac_ta_phan_tich": {"group": "ppi"}}),
                                                       encoding="utf-8", newline="\n")
    nhan = {"ppi": {"nhan": "Dùng PPI liên tục", "ma": {"0": "Không", "1": "Có"}}}
    assert BN._nhom_cua(tmp_path, nhan)["1"] == "có dùng PPI liên tục"


# ───────────────────────────── mức của biến phân loại ─────────────────────────────
def test_muc_phan_loai_theo_thu_tu_muc_va_du_o_moi_nhom():
    df = pd.DataFrame({"n": [0] * 6 + [1] * 5, "nyha": ["III", "III", "III", "IV", "I", "II", *["II"] * 4, "I"]})
    hang = RSA.table1_descriptive(df, "n", ["nyha"])["rows"][0]
    assert hang["grp_0"] == "I: 1(17%); II: 1(17%); III: 3(50%); IV: 1(17%)"
    assert hang["grp_1"] == "I: 1(20%); II: 4(80%); III: 0(0%); IV: 0(0%)"


def test_thu_tu_muc_khai_truoc_cua_bien_categorical():
    s = pd.Series(pd.Categorical(["cao", "thấp", "cao"], categories=["thấp", "vừa", "cao"], ordered=True))
    assert RSA._thu_tu_muc(s) == ["thấp", "cao"]
    assert RSA._thu_tu_muc(pd.Series([10, 2, 3, 10, None])) == [2, 3, 10]
