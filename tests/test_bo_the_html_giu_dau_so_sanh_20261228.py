"""Bỏ thẻ HTML của nhãn REDCap mà KHÔNG nuốt chữ nằm giữa dấu nhỏ hơn và dấu lớn hơn (28/12/2026).

Vì sao: ghi chú của một ô kết quả viết hai luật ghi, «< X» rồi «> X». Mẫu «<[^>]+>» coi cả đoạn từ dấu nhỏ hơn tới dấu
lớn hơn là một thẻ nên trang nhập liệu và tệp Excel chỉ còn luật thứ hai, đọc lên lại thành luật của dạng đầu.
Dữ liệu GIẢ.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cau_noi_spss as SP  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import nhap_lieu_cuc_bo as M  # noqa: E402
import nhap_lieu_excel as N  # noqa: E402
import test_nhap_lieu_cuc_bo_20261123 as T  # noqa: E402

de_tai = T.de_tai  # fixture dùng CHUNG với test lõi của hệ nhập liệu
GHI_CHU = "Máy in dạng «< X»: X không quá 3 thì ghi 0. Dạng «> X» hoặc «≥ X»: ghi X + 1"
KQ_XN = ("kq_xn", "sang_loc", "text", "Kết quả <b>xét nghiệm</b>", "", "number", "0", "999", "", "n", "", "")
TRUONG = [*T.TRUONG[:7], KQ_XN]


@pytest.mark.parametrize("chu", [
    GHI_CHU, "<30 mg/g và >300 mg/g", "eGFR < 60 và UACR > 30", "a<b và c>d", "p < 0,05", "từ «<» tới «>»",
    "3 <x và x> 5",
])
def test_giu_nguyen_dau_so_sanh(chu):
    assert SP.bo_html(chu) == chu


@pytest.mark.parametrize("co_the, chu", [
    ("<b>Tuổi</b>", "Tuổi"), ("Cân nặng<br/>(kg)", "Cân nặng(kg)"), ("<!-- nháp > bỏ -->Giới", "Giới"),
    ('<span style="color:red; width: 3">Bắt buộc</span>', "Bắt buộc"), ("<a href='x?a=1' target=_blank>Mở</a>", "Mở"),
    ("<div class = \"g\">eGFR < 60 và UACR > 30</div>", "eGFR < 60 và UACR > 30"), ("", ""), (None, ""),
])
def test_van_bo_the_that(co_the, chu):
    assert SP.bo_html(co_the) == chu


def test_ghi_chu_hien_du_tren_trang_nhap_va_ke_hoach_excel(tmp_path, de_tai):
    """YC-05: trang biểu mẫu hiện trọn ghi chú của ô; cùng ghi chú đó đi vào mẫu Excel."""
    pytest.importorskip("flask")
    import nhap_lieu_cuc_bo_web as WEB  # noqa: PLC0415

    td = de_tai / f"G5_REDCap_dictionary_{T.STUDY}.csv"
    T._ghi_tu_dien(td, TRUONG)
    with open(td, encoding="utf-8", newline="") as f:
        hang = list(csv.reader(f))
    hang[-1][hang[0].index("Field Note")] = GHI_CHU
    T._ghi_csv(td, hang[0], hang[1:])
    kho = M.Kho.khoi_tao(T.STUDY, tmp_path / "may_nhap" / "kho", "QL01", pin="2468")
    ql = kho.dang_nhap("QL01", "2468")
    kho.them_nguoi(ql, "NV1", "nhap_lieu_1", pin="1357")
    kho.tao_phieu(kho.dang_nhap("NV1", "1357"), "BN-001")
    c = WEB.tao_ung_dung(kho).test_client()
    c.get("/dang-nhap")
    with c.session_transaction() as s:
        ma = s["csrf"]
    assert c.post("/dang-nhap", data={"ma": "NV1", "pin": "1357", "_csrf": ma}).status_code == 302
    trang = c.get("/phieu/BN-001/lan1/sang_loc").get_data(as_text=True)
    assert GHI_CHU.replace("<", "&lt;").replace(">", "&gt;") in trang
    assert "Kết quả xét nghiệm" in trang
    cot = {x.ten: x for x in N.ke_hoach_cot(N.doc_tu_dien_day_du(td), [])[0]}
    assert cot["kq_xn"].ghi_chu == GHI_CHU and cot["kq_xn"].nhan == "Kết quả xét nghiệm"


def test_nhan_khung_bieu_bang_giu_dau_so_sanh():
    """Nhãn biến ở khung biểu bảng của đề cương và kết quả cũng không mất chữ giữa hai dấu so sánh."""
    assert KBB._bo_html("<b>Nhóm</b>  eGFR < 60 và UACR > 30") == "Nhóm eGFR < 60 và UACR > 30"
    muc = KBB._muc_lua_chon("1, eGFR < 60 và UACR > 30 | 0, <i>Không</i>")
    assert muc == [("1", "eGFR < 60 và UACR > 30"), ("0", "Không")]
