# -*- coding: utf-8 -*-
"""Hướng dẫn mới của Bộ Y tế đăng ở mục TIN TỨC của kcb.vn (22/12/2026).

Ca thật: Quyết định 3848/QĐ-BYT ngày 08/12/2026 (Sốt xuất huyết Dengue, thay Quyết định 2760/QĐ-BYT năm 2023) chỉ có ở
mục tin tức; trang /phac-do vẫn dừng ở năm 2024 nên làn cũ không bao giờ thấy. Khuôn HTML dưới đây chép từ trang thật.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.sources import guideline_lanes as gl
from app.sources.feeds import GUIDELINE_FEEDS
from app.sources.rss_feed import RSSFeedClient


def _ngay(truoc: int) -> date:
    return date.today() - timedelta(days=truoc)


def _vn(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _bai(slug: str, tieu_de: str, ngay: date | None = None, tom_tat: str = "") -> str:
    dang = f'<span class="article-date"><i class="vi vi-clock"></i> {_vn(ngay)}</span>' if ngay else ""
    return (f'<article class="article-news Article-News"><h2><a href="/tin-tuc/{slug}.html?categoryId=101795265">'
            f'{tieu_de}</a></h2>'
            f'{dang}<a class="article-img" href="/tin-tuc/{slug}.html" title="{tieu_de}"><img src="x.jpg"></a>'
            f'<div class="article-brief common-brief" title="x">{tom_tat}</div>'
            f'<a href="/tin-tuc/{slug}.html">Đọc thêm <i></i></a></article>')


PHAC_DO = '<a href="/phac-do/quyet-dinh-so-2388.html">Quyết định số 2388/QĐ-BYT ngày 12/8/2024 Về việc ban hành</a>'
DENGUE = "Mới: Hướng dẫn chẩn đoán, điều trị Sốt xuất huyết Dengue"
TOM_TAT = ("Quyết định 3848/QĐ-BYT ngày {} “Hướng dẫn chẩn đoán, điều trị Sốt xuất huyết Dengue” thay thế “Hướng dẫn "
           "chẩn đoán và điều trị Sốt xuất huyết Dengue” ban hành kèm theo Quyết định số 2760/QĐ-BYT")


class Http:
    """Trả trang phác đồ, rồi lần lượt từng bản trang tin (hết thì lặp bản cuối); ghi lại lời gọi."""

    def __init__(self, phac_do: str, *tin: str, loi_tin: bool = False) -> None:
        self.phac_do, self.tin, self.loi_tin, self.goi = phac_do, tin, loi_tin, []

    def get_text(self, url, params=None, **kw):
        self.goi.append((url, dict(params or {})))
        if url == gl.KCB_PHAC_DO:
            return self.phac_do
        if self.loi_tin:
            raise RuntimeError("mạng lỗi")
        n = sum(1 for u, _ in self.goi if u == gl.KCB_TIN_TUC)
        return self.tin[min(n, len(self.tin)) - 1]


def test_huong_dan_o_muc_tin_tuc_vao_du_ca_khi_moc_da_qua_ngay_dang():
    """Mốc lượt trước là HÔM QUA mà bài đăng 12 ngày trước vẫn vào: trang đăng chậm hơn ngày ký, không được mất hẳn."""
    http = Http(PHAC_DO, _bai("sxh", DENGUE, _ngay(12), TOM_TAT.format(_vn(_ngay(14))))
                + _bai("cu", "Tin cũ", _ngay(90)))
    ghi: list[str] = []
    (m,) = gl.kcb_vn_lane(http, 20, _ngay(1).isoformat(), ghi_chu=ghi)
    assert m["title"] == DENGUE and m["guideline"] is True
    assert m["url"] == "https://kcb.vn/tin-tuc/sxh.html"                   # bỏ ?categoryId
    assert m["date"] == _ngay(12).isoformat() and "3848/QĐ-BYT" in m["summary"] and "2760/QĐ-BYT" in m["summary"]
    assert ghi == []


def test_khoi_tin_noi_bat_tren_trang_phac_do_lay_ngay_quyet_dinh_khi_khong_co_ngay_dang():
    http = Http(PHAC_DO + _bai("sxh", DENGUE, None, TOM_TAT.format(_vn(_ngay(14)))),
                _bai("khac", "Tin khác", _ngay(70)))
    (m,) = gl.kcb_vn_lane(http, 20, _ngay(3).isoformat())
    assert (m["title"], m["date"]) == (DENGUE, _ngay(14).isoformat())


def test_tom_tat_neu_quyet_dinh_ban_hanh_huong_dan_thi_nhan_du_tieu_de_khong_noi():
    http = Http(PHAC_DO, _bai("x", "Bộ Y tế cập nhật tài liệu về bệnh tay chân miệng", _ngay(5),
                              "Quyết định 1234/QĐ-BYT ngày 1/1/2026 ban hành Hướng dẫn chẩn đoán, điều trị bệnh "
                              "tay chân miệng"))
    assert [m["url"] for m in gl.kcb_vn_lane(http, 20, _ngay(1).isoformat())] == ["https://kcb.vn/tin-tuc/x.html"]


@pytest.mark.parametrize("tieu_de", [
    "7.000 lượt bác sĩ tham gia đào tạo chẩn đoán, điều trị và quản lý bệnh tim mạch, thận và chuyển hóa",
    "Cả nước có gần 200 đơn vị cấp cứu và điều trị đột quỵ",
    "Bộ Y tế thí điểm hướng dẫn khám bệnh, chữa bệnh từ xa",
    "Hướng dẫn Quy trình kỹ thuật về tạo hình và thẩm mỹ Tập 1 và Tập 2",
    "Công văn hướng dẫn giải quyết một số khó khăn, vướng mắc trong công tác KSK định kỳ miễn phí toàn dân",
    "Quyết định số 3919/QĐ-BYT ngày 14/12/2026 về phân công nhiệm vụ chỉ đạo chuyên môn kỹ thuật",
])
def test_tin_thuong_khong_bi_nham_thanh_huong_dan(tieu_de):
    """Tiêu đề thật trên trang ngày 22/12/2026."""
    assert gl.kcb_vn_lane(Http(PHAC_DO, _bai("t", tieu_de, _ngay(5))), 20, _ngay(1).isoformat()) == []


def test_gop_nhieu_ban_dem_loc_trung_va_dung_khi_da_phu_het():
    a, b, c = _bai("a", DENGUE, _ngay(12)), _bai("b", "Tin b", _ngay(30)), _bai("c", "Tin c", _ngay(75))
    http = Http(PHAC_DO, a, a, a + b, c)
    ghi: list[str] = []
    assert len(gl.kcb_vn_lane(http, 20, _ngay(31).isoformat(), ghi_chu=ghi)) == 1 and ghi == []
    trang = [p.get("pageNo") for u, p in http.goi if u == gl.KCB_TIN_TUC]
    assert trang == [None, 2, 3, 4]                     # có tin cũ hơn cửa sổ thì thôi, không tải trang 5


def test_chua_phu_toi_luot_truoc_thi_noi_ra_khong_im_lang():
    ghi: list[str] = []
    gl.kcb_vn_lane(Http(PHAC_DO, _bai("a", DENGUE, _ngay(12))), 20, _ngay(31).isoformat(), ghi_chu=ghi)
    assert len(ghi) == 1 and "chưa phủ tới lượt trước" in ghi[0]


@pytest.mark.parametrize("http", [Http(PHAC_DO, "<html>đổi khuôn</html>"), Http(PHAC_DO, loi_tin=True)])
def test_khong_doc_duoc_muc_tin_tuc_thi_noi_ra(http):
    ghi: list[str] = []
    assert len(gl.kcb_vn_lane(http, 20, "2024-01-01", ghi_chu=ghi)) == 1    # phần phác đồ vẫn dùng được
    assert ghi and "không đọc được bài nào" in ghi[0]


def test_quyet_dinh_dang_cham_hon_ngay_ky_van_vao():
    d = _ngay(200)
    ngay_ky = f"{d.day}/{d.month}/{d.year}"
    http = Http(f'<a href="/phac-do/moi.html">Quyết định số 1/QĐ-BYT ngày {ngay_ky} Về việc ban hành</a>',
                _bai("cu", "Tin cũ", _ngay(90)))
    assert [m["date"] for m in gl.kcb_vn_lane(http, 20, _ngay(1).isoformat())] == [d.isoformat()]


def test_feed_mang_ghi_chu_len_nhat_ky_nguon_va_mo_ket_noi_moi(monkeypatch):
    f = next(x for x in GUIDELINE_FEEDS if x.id == "kcb_vn")
    goi: list[dict] = []
    goc = RSSFeedClient.__init__.__globals__["HttpClient"]

    def gia(*a, **k):
        goi.append(k.get("default_headers") or {})
        return goc(*a, **k)
    monkeypatch.setitem(RSSFeedClient.__init__.__globals__, "HttpClient", gia)
    c = RSSFeedClient(f)
    assert goi[0].get("Connection") == "close"
    c.use_mock, c.http = False, Http(PHAC_DO, "<html>đổi khuôn</html>")
    c.search("", max_results=5, since_date=_ngay(30).isoformat())
    assert "kcb_tin_tuc" in (c.ghi_chu_suy_giam or "")
