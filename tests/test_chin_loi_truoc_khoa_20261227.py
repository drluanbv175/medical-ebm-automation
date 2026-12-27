# -*- coding: utf-8 -*-
"""Các lỗi đã ghi sẵn khi đọc bài diễn tập, sửa hết trước khi khoá hệ thống (27/12/2026).

1. Bài thử nghiệm và thuần tập in «PR hiệu chỉnh» trong khi phần Phương pháp nói RR.
2. (khung đề cương theo họ phân tích: `test_khung_ho_phan_tich_20261227.py`)
3. Tên chuẩn báo cáo CHART, GRIPP2, ISPOR, SANRA, SPENT bị báo là chữ viết tắt chưa giải nghĩa.
5. Hook sau commit không có quyền chạy nên git bỏ qua nó.
6. Câu so sánh phân nhóm có nhãn đối chiếu chen trước dấu chấm.
7. Sơ đồ của can thiệp không ngẫu nhiên (cũng ở tệp trên).
8. Bảng kiểm trỏ hình sau vào tên của hình trước, và bỏ trống khi nhãn đoạn dài.
9. «Kết quả theo mục tiêu 1» bị tính là chương Mục tiêu của đề cương.
10. SAP không nói cách so sánh phân nhóm mà bài viết «không kiểm định tương tác» như điều đã định trước.
Kèm tên thước đo cân bằng: «hiệu chuẩn hoá» (đọc như «hiệu chuẩn») ⇒ hiệu số trung bình chuẩn hoá (SMD).

Mọi con số và câu văn ở đây do phép thử tự đặt.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO), str(REPO / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cau_noi_r as CNR  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K17  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import tieu_chi_ban_thao as K18  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402
from dien_giai_ket_qua import ten_ty_so  # noqa: E402
from test_so_sanh_phan_nhom_20261223 import _chi_muc, _hd, _thu_muc  # noqa: E402


# ───────────────────────── 1. tên tỷ số của Poisson vững ─────────────────────────
@pytest.mark.parametrize("tk, ten", [("rct", "RR"), ("cohort", "RR"), ("cross_sectional", "PR"), ("", "PR"),
                                     (None, "PR")])
def test_ten_ty_so_theo_thiet_ke(tk, ten):
    assert RSA.ten_ty_so_poisson(tk) == ten
    loi = RSA.format_poisson_text({"error": "không hội tụ"}, tk)
    assert loi.startswith(f"POISSON VỮNG ({ten}) — LỖI")


def test_tep_ket_qua_cu_khong_co_khoa_thi_giu_ten_pr():
    assert ten_ty_so({}) == ten_ty_so(None) == ten_ty_so({"ten_ty_so": ""}) == "PR"
    assert ten_ty_so({"ten_ty_so": "RR"}) == "RR"


def _pr(ten: str = "RR", **them) -> dict:
    hang = {"variable": "nhom", "PR_adj": 1.25, "CI_95": [1.05, 1.49], "p": 0.012}
    return {"ten_ty_so": ten, "n": 240, "n_bien_co": 90, "results": [hang, {**hang, "variable": "tuoi"}],
            "tho": [{"variable": "nhom", "PR": 1.31, "CI_95": [1.1, 1.56], "p": 0.003}], **them}


TOM = {"dac_ta_phan_tich": {"outcome": "y", "group": "nhom", "covariates": ["tuoi"]}, "poisson_pr": _pr()}


def test_ban_thao_goi_rr_o_moi_bang_cua_thu_nghiem():
    chinh = "\n".join(G7._khoi_poisson_g6(TOM))
    assert "RR hiệu chỉnh" in chinh and not re.search(r"\bPR\b", chinh), chinh
    tho = "\n".join(G7._bang_pr_tho_mi_g7({**_pr(), "model": "poisson_mi"}))
    assert "| Biến | RR thô |" in tho and not re.search(r"\bPR\b", tho)
    assert G7._uoc_luong_hang_g6(_pr()["results"][0], _pr()).startswith("RR 1")
    assert G7._uoc_luong_hang_g6(_pr()["results"][0], _pr("PR")).startswith("PR 1")
    mot = {"dac_ta_phan_tich": {"outcome": "y", "group": "nhom"}, "poisson_pr": _pr(results=_pr()["results"][:1])}
    assert "RR" in str(G7._hang_don_bien_g7(mot)) and "'PR'" not in str(G7._hang_don_bien_g7(mot))


def test_chi_muc_g6_mang_ten_toi_noi_in():
    ts = {"outcome": "y", "group": "nhom", "covariates": ["tuoi"]}
    u = CS6._tom_tat_uoc_luong(TOM, ts)
    assert u["poisson_pr"]["ten_ty_so"] == "RR" and CS6.ty_so_g6(u)[0] == "RR hiệu chỉnh"
    mi = CS6._tom_tat_uoc_luong({**TOM, "multiple_imputation": _pr(n_imputations=20)}, {**ts, "n_imputations": 20})
    assert mi["poisson_pr"]["gan_da_tri"] == 20 and mi["poisson_pr"]["ten_ty_so"] == "RR"
    cu = CS6._tom_tat_uoc_luong({**TOM, "poisson_pr": {k: v for k, v in _pr().items() if k != "ten_ty_so"}}, ts)
    assert CS6.ty_so_g6(cu)[0] == "PR hiệu chỉnh"  # kết quả chạy trước ngày sửa


def test_bang_doi_chieu_r_dung_ten_rr():
    dong = CNR.doi_chieu(TOM, {"ket_qua": {}})
    ten = [str(d.get("dai_luong") or d) for d in dong if "Poisson" in str(d)]
    assert ten and all("RR" in t and not re.search(r"\bPR\b", t) for t in ten), ten


# ───────────────────────── 3. tên chuẩn báo cáo ─────────────────────────
@pytest.mark.parametrize("ten", ["CHART", "GRIPP2", "ISPOR", "SANRA", "SPENT"])
def test_ten_chuan_bao_cao_khong_phai_chu_viet_tat_la(ten):
    assert VT.chua_giai_nghia(f"Bài được viết theo {ten} và nộp kèm bảng kiểm.", {}) == []
    assert VT.chua_giai_nghia("Bài dùng QZX làm thước đo.", {}) == ["QZX"]


# ───────────────────────── 5. hook có quyền chạy ─────────────────────────
@pytest.mark.parametrize("ten", ["pre-commit", "pre-push", "post-commit"])
def test_hook_co_quyen_chay_trong_git(ten):
    """git bỏ qua hook không có bit thực thi và chỉ in một dòng nhắc."""
    kq = subprocess.run(["git", "ls-files", "-s", f".githooks/{ten}"], cwd=REPO, capture_output=True, text=True,
                        encoding="utf-8", timeout=30)
    if kq.returncode or not kq.stdout.strip():
        pytest.skip("không phải bản sao git")
    assert kq.stdout.startswith("100755 "), kq.stdout


# ───────────────────────── 6. nhãn đối chiếu đứng sau dấu chấm ─────────────────────────
def test_nhan_doi_chieu_dung_sau_dau_cham(tmp_path):
    van = "\n".join(G7.khoi_so_sanh_phan_nhom_g7(_thu_muc(tmp_path, _chi_muc())))
    assert f"p tương tác = 0,217. {G7.NHAN_DOI_CHIEU_G6} " in van
    sach = van.replace(f" {G7.NHAN_DOI_CHIEU_G6}", "")  # bản nộp gỡ nhãn: không còn khoảng trắng trước dấu chấm
    assert "= 0,217. " in sach and not re.search(r"\s\.(\s|$)", sach)


# ───────────────────────── 8. chỗ trỏ trong bảng kiểm ─────────────────────────
BAI = """**Kết cục phụ:**

Đoạn văn về kết cục phụ.

![Hình 9. Phân bố tuổi](a.png)
**Hình 9. Phân bố tuổi**

![Hình 10. Ước lượng theo từng phân nhóm định trước — nam, nữ, dưới 60 tuổi và từ 60 tuổi trở lên](b.png)
Chú thích liền dưới hình 10.

Đoạn văn sau hình 10.

**Sự tham gia của người bệnh và cộng đồng — khác biệt giữa đề cương và thực tế triển khai:** có hai người bệnh góp ý.
""".split("\n")


@pytest.mark.parametrize("dau_dong, ten", [
    ("![Hình 9.", "Hình 9. Phân bố tuổi"),
    ("![Hình 10.", "Hình 10. Ước lượng theo từng phân nhóm định trước"),  # từng trỏ «Hình 9»
    ("Chú thích liền", "Hình 10. Ước lượng theo từng phân nhóm định trước"),
    ("Đoạn văn sau", "Kết cục phụ"),  # cách một dòng trống: không thuộc hình
    ("**Sự tham gia", "Sự tham gia của người bệnh và cộng đồng"),
])
def test_bang_kiem_tro_dung_hinh_va_nhan_dai(dau_dong, ten):
    i = next(k for k, d in enumerate(BAI) if d.startswith(dau_dong))
    assert K18._doan_noi(BAI, i, 0) == ten


# ───────────────────────── 9. chương Mục tiêu của đề cương ─────────────────────────
def test_ket_qua_theo_muc_tieu_khong_phai_chuong_muc_tieu():
    mau = re.compile(K17.PHAN["muc_tieu"], re.IGNORECASE)
    assert mau.search("2. MỤC TIÊU NGHIÊN CỨU") and mau.search("Mục tiêu cụ thể")
    assert not mau.search("5.2. Kết quả theo mục tiêu 1: so sánh hai nhóm")
    md = "# 2. MỤC TIÊU\n\nXác định tỷ lệ.\n\n# 5. DỰ KIẾN KẾT QUẢ\n\n## 5.2. Kết quả theo mục tiêu 1\n\nBảng trống.\n"
    chu = "\n".join(str(p) for p in K17.khoi_cua(K17.tach_phan(md), ["muc_tieu"]))
    assert "Xác định tỷ lệ" in chu and "Bảng trống" not in chu


# ───────────────────────── 10. SAP không nói cách so sánh phân nhóm ─────────────────────────
def test_sap_im_lang_thi_bai_noi_khong_dinh_truoc():
    im = {"noi_dung": {"muc": {"7": {"tieu_de": "PHÂN TÍCH NHÓM NHỎ", "dong": [
        "- **Nhóm nhỏ tiền định:** Giới (nam/nữ)"]}}}}
    cau = SPN.cau_phuong_phap(im)
    assert "kế hoạch phân tích không định trước phép so sánh giữa các phân nhóm nên không kiểm định tương tác" in cau
    assert "[CẦN" not in cau


def test_sap_ghi_cach_la_thi_de_o_cho_thong_ke_vien():
    cau = SPN.cau_phuong_phap(_hd("so sánh bằng phương pháp do thống kê viên chọn sau"))
    assert "[CẦN THỐNG KÊ VIÊN" in cau and "phương pháp do thống kê viên chọn sau" in cau
    assert "không định trước" not in cau


def test_sap_da_dinh_thi_cau_giu_nguyen():
    assert "chỉ mô tả ước lượng của từng phân nhóm, không kiểm định tương tác. " in \
        SPN.cau_phuong_phap(_hd("Không kiểm định tương tác"))
    # không có phân tích hiệu quả nào để so sánh ⇒ câu mô tả, không đòi thống kê viên
    assert "[CẦN" not in SPN.cau_phuong_phap(_hd("cách lạ"), co_hieu_qua=False)


# ───────────────────────── tên thước đo cân bằng ─────────────────────────
def test_khong_noi_nao_in_hieu_chuan_hoa():
    """«Hiệu chuẩn hoá» đọc thành «hiệu chuẩn» (calibration). Hai mẫu nhận chữ của tệp kết quả cũ được giữ."""
    giu = {("ban_nop_g7.py", "_COT_HIEU_CHUAN"), ("bang_hinh_ban_nop.py", "re.compile")}
    con = []
    for p in sorted((REPO / "tools").glob("*.py")):
        for so, d in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            if re.search(r"(?<!số )(?<!bình )\bhiệu chuẩn ho[áa]\b", d, re.IGNORECASE) and \
                    not any(p.name == t and moc in d for t, moc in giu):
                con.append(f"{p.name}:{so}: {d.strip()[:90]}")
    assert con == []


def test_bang_can_bang_cua_ban_thao_dung_smd():
    kq = {"n": 200, "uoc_luong": "ATE", "smd_nguong": 0.1, "smd_max_sau": 0.04,
          "can_bang": [{"bien": "tuoi", "smd_truoc": 0.31, "smd_sau": 0.04}]}
    van = "\n".join(G7._khoi_diem_xu_huong_g6(kq, "", ""))
    assert "hiệu số trung bình chuẩn hoá (SMD)" in van and "| Biến | SMD trước trọng số | SMD sau trọng số |" in van
