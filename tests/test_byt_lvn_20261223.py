# -*- coding: utf-8 -*-
"""Quyết định của Bộ Y tế ban hành hướng dẫn, tìm qua sơ đồ trang của luatvietnam.vn (23/12/2026).

Ca thật: Quyết định 3592/QĐ-BYT ngày 20/11/2026 (dị ứng, miễn dịch) và 3347/QĐ-BYT ngày 29/10/2026 (Lão khoa) không có ở
kcb.vn nên hệ không thấy. Địa chỉ và khuôn trang dưới đây chép từ trang thật."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.sources import guideline_lanes as gl
from app.sources.authority import FEED_TO_AUTHORITY
from app.sources.feeds import GUIDELINE_FEEDS
from app.sources.rss_feed import RSSFeedClient

GOC = "https://luatvietnam.vn/y-te/"
DI_UNG = (GOC + "quyet-dinh-3592-qd-byt-2026-huong-dan-chan-doan-va-dieu-tri-benh-di-ung-mien-dich-lam-sang-"
          "457402-d1.html")
LAO_KHOA = (GOC + "quyet-dinh-3347-qd-byt-2026-ban-hanh-tai-lieu-huong-dan-chuyen-mon-lao-khoa-tai-co-so-kham-"
            "chua-benh-453662-d1.html")
KHAC = "https://luatvietnam.vn/dat-dai/quyet-dinh-12-2026-qd-ubnd-bang-gia-dat-tinh-x-460001-d2.html"
CHI_TIET = (
    "<html><title>x</title><h1 class='t'>Quyết định 3592/QĐ-BYT 2026 về việc ban hành tài liệu chuyên môn hướng dẫn "
    "chẩn đoán và điều trị các bệnh về dị ứng - miễn dịch lâm sàng</h1><td>Ngày ban hành: <span>Ngày ban hành là ngày, "
    "tháng, năm văn bản được thông qua hoặc ký ban hành.</span></td><td>20/11/2026</td>"
    "<td>Ngày hết hiệu lực: 01/01/2030</td></html>")


def _ngay(truoc: int) -> str:
    return (date.today() - timedelta(days=truoc)).isoformat()


def _so_do(*muc: tuple[str, int]) -> str:
    return "<urlset>" + "".join(f"<url><loc>{u}</loc><lastmod>{_ngay(n)}T10:00:00+07:00</lastmod></url>"
                                for u, n in muc) + "</urlset>"


class Http:
    """Trả sơ đồ trang theo số trang; trang văn bản lấy ở `chi_tiet`, thiếu thì ném lỗi mạng."""

    def __init__(self, *trang: str, chi_tiet: dict[str, str] | None = None) -> None:
        self.trang, self.chi_tiet, self.goi = trang, chi_tiet or {}, []

    def get_text(self, url, params=None, **kw):
        self.goi.append(url)
        for n in range(1, gl.LVN_SO_TRANG + 1):
            if url == gl.LVN_SO_DO.format(n):
                if n > len(self.trang):
                    raise RuntimeError("mạng lỗi")
                return self.trang[n - 1]
        if url in self.chi_tiet:
            return self.chi_tiet[url]
        raise RuntimeError("mạng lỗi")


def test_huong_dan_moi_vao_voi_ten_chinh_thuc_va_ngay_ban_hanh():
    http = Http(_so_do((DI_UNG, 5), (KHAC, 5)), _so_do((KHAC, 90)), chi_tiet={DI_UNG: CHI_TIET})
    ghi: list[str] = []
    (m,) = gl.byt_lvn_lane(http, 20, _ngay(1), ghi_chu=ghi)
    assert m["title"].startswith("Quyết định 3592/QĐ-BYT 2026 về việc ban hành") and m["date"] == "2026-11-20"
    assert m["url"] == DI_UNG and m["guideline"] is True and "đọc bản của Bộ Y tế" in m["summary"]
    assert ghi == [] and KHAC not in http.goi


@pytest.mark.parametrize("ten,mong", [
    ("quyet-dinh-3592-qd-byt-2026-huong-dan-chan-doan-va-dieu-tri-benh-di-ung-mien-dich-lam-sang-457402-d1",
     "3592/QĐ-BYT"),
    ("quyet-dinh-3347-qd-byt-2026-ban-hanh-tai-lieu-huong-dan-chuyen-mon-lao-khoa-tai-co-so-453662-d1", "3347/QĐ-BYT"),
    ("quyet-dinh-2956-qd-byt-2026-ban-hanh-tieu-chuan-chat-luong-lam-sang-cham-soc-va-dieu-tri-hiv-aids-448894-d1",
     "2956/QĐ-BYT"),
    ("quyet-dinh-2507-qd-byt-2026-huong-dan-quy-trinh-ky-thuat-sang-loc-ung-thu-vu-445486-d1", "2507/QĐ-BYT"),
    ("quyet-dinh-2767-qd-byt-huong-dan-chan-doan-va-dieu-tri-benh-phoi-tac-nghen-1-d1", "2767/QĐ-BYT"),
    # quy trình kỹ thuật, văn bản hành chính, văn bản của cơ quan khác
    ("quyet-dinh-2981-qd-byt-2026-ban-hanh-tai-lieu-huong-dan-quy-trinh-ky-thuat-co-xuong-khop-454429-d1", None),
    ("quyet-dinh-3618-qd-byt-2026-huong-dan-tham-dinh-ho-so-phap-ly-dang-ky-luu-hanh-thiet-bi-y-te-458118-d1", None),
    ("quyet-dinh-2610-qd-byt-2026-huong-dan-boi-duong-tap-huan-chuyen-mon-du-phong-cho-cong-tac-vien-444803-d1", None),
    ("quyet-dinh-3336-qd-byt-2021-danh-sach-don-vi-danh-gia-chat-luong-sinh-pham-chan-doan-458122-d1", None),
    ("quyet-dinh-3925-qd-byt-2026-huong-dan-giam-sat-nhiem-khuan-tiet-nieu-benh-vien-460800-d1", None),
    ("quyet-dinh-12-qd-ubnd-2026-huong-dan-dieu-tri-460001-d2", None),
    ("cong-van-5153-qld-mp-2026-huong-dan-dieu-tri-461436-d6", None)])
def test_chi_nhan_quyet_dinh_huong_dan_chuyen_mon(ten, mong):
    assert gl._la_huong_dan_byt(GOC + ten + ".html") == mong


def test_nhin_lui_qua_moc_luot_truoc_vi_trang_dang_cham():
    """Lượt trước là hôm qua, văn bản lên trang 20 ngày trước: vẫn vào; quá cửa sổ lùi thì thôi."""
    assert len(gl.byt_lvn_lane(Http(_so_do((DI_UNG, 20), (KHAC, 90), (KHAC, 91))), 20, _ngay(1))) == 1
    assert gl.byt_lvn_lane(Http(_so_do((DI_UNG, 45), (KHAC, 90), (KHAC, 91))), 20, _ngay(1)) == []
    assert len(gl.byt_lvn_lane(Http(_so_do((DI_UNG, 45), (KHAC, 90), (KHAC, 91))), 20, _ngay(60))) == 1
    assert len(gl.byt_lvn_lane(Http(_so_do((DI_UNG, 100), (KHAC, 200), (KHAC, 201))), 20)) == 1     # lượt đầu: 120 ngày


def test_mot_muc_cu_lan_vao_trang_dau_khong_lam_dung_som():
    """Sơ đồ xếp theo mã văn bản: Quyết định 2730 (04/09) nằm SAU trang đã có mục 26/08."""
    http = Http(_so_do((KHAC, 2), (KHAC, 3), (KHAC, 80)), _so_do((LAO_KHOA, 10), (KHAC, 85), (KHAC, 86)))
    ghi: list[str] = []
    assert [m["url"] for m in gl.byt_lvn_lane(http, 20, _ngay(1), ghi_chu=ghi)] == [LAO_KHOA]
    assert ghi == [] and gl.LVN_SO_DO.format(3) not in http.goi


def test_chua_doc_lui_toi_moc_thi_noi_ra():
    ghi: list[str] = []
    assert len(gl.byt_lvn_lane(Http(_so_do((DI_UNG, 2))), 20, _ngay(1), ghi_chu=ghi)) == 1
    assert len(ghi) == 1 and "chưa phủ tới" in ghi[0]
    ghi = []
    assert gl.byt_lvn_lane(Http(), 20, _ngay(1), ghi_chu=ghi) == []
    assert ghi == ["byt_lvn: không đọc được sơ đồ trang luatvietnam.vn"]


def test_so_do_doi_khuon_thi_nem_loi_khong_tra_khong_co_gi_moi():
    with pytest.raises(ValueError, match="đổi khuôn"):
        gl.byt_lvn_lane(Http("<html>chặn</html>"), 20, _ngay(1))


def test_trang_van_ban_khong_mo_duoc_thi_giu_ten_theo_dia_chi_va_khong_bia_ngay():
    (m,) = gl.byt_lvn_lane(Http(_so_do((DI_UNG, 5), (KHAC, 90), (KHAC, 90))), 20, _ngay(1))
    assert m["title"] == "Quyết định 3592/QĐ-BYT: huong dan chan doan va dieu tri benh di ung mien dich lam sang"
    assert m["date"] is None
    # trang mở được nhưng là văn bản khác: không lấy tên của nó
    http = Http(_so_do((LAO_KHOA, 5), (KHAC, 90), (KHAC, 90)), chi_tiet={LAO_KHOA: "<h1>Trang không tồn tại</h1>"})
    assert gl.byt_lvn_lane(http, 20, _ngay(1))[0]["title"].startswith("Quyết định 3347/QĐ-BYT: ")


def test_qua_nhieu_van_ban_thi_gioi_han_so_trang_chi_tiet_va_noi_ra(monkeypatch):
    monkeypatch.setattr(gl, "LVN_SO_CHI_TIET", 1)
    ghi: list[str] = []
    http = Http(_so_do((DI_UNG, 5), (LAO_KHOA, 6), (KHAC, 90), (KHAC, 90), (KHAC, 90)), chi_tiet={DI_UNG: CHI_TIET})
    assert len(gl.byt_lvn_lane(http, 20, _ngay(1), ghi_chu=ghi)) == 2
    assert LAO_KHOA not in http.goi and ghi == ["byt_lvn: 2 văn bản, chỉ đọc tên chính thức của 1"]


def test_nguon_noi_vao_day_chuyen_huong_dan():
    f = next(x for x in GUIDELINE_FEEDS if x.id == "byt_lvn")
    c = RSSFeedClient(f)
    c.use_mock, c.http = False, Http(_so_do((DI_UNG, 5)), chi_tiet={DI_UNG: CHI_TIET})
    (rec,) = c.search(max_results=8, since_date=_ngay(1))
    assert rec.source == "feed_byt_lvn" and rec.study_type == rec.source_type == "guideline"
    assert "chưa phủ tới" in (c.ghi_chu_suy_giam or "")
    assert FEED_TO_AUTHORITY["feed_byt_lvn"] == "moh_vietnam"
