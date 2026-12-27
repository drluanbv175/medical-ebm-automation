"""DOI không bao giờ là PII (08/12/2026 — gói ký G0 C1a, G0-HUMAN-09).

Vì sao có tệp này: chuẩn G0-2026.2 buộc PI ghi nguồn bộ kết cục cốt lõi (COMET) là PMID/DOI/URL trong
`gate_params.G0.bo_ket_cuc_cot_loi.nguon`. Chạy thử gói ký C1a trên bản sao tạm: nguồn
«doi:10.1186/s41687-026-01159-1» (Poitras 2026, bộ cốt lõi PREMs chăm sóc ban đầu) làm G0-AUTO-07 BLOCK với lý do
«số điện thoại» — hậu tố DOI «026-01159-1» khớp mẫu SĐT, và tiền tố «doi:» không cứu được vì số nằm GIỮA hậu tố.
Bộ dò dùng chung (`tools/pii_van_ban.py`) nay che cả chuỗi DOI trước khi quét; số điện thoại/email đứng cạnh DOI
vẫn bị bắt.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pii_van_ban as P  # noqa: E402

DOI_THAT = "10.1186/s41687-026-01159-1"


@pytest.mark.parametrize("vb", [f"doi:{DOI_THAT}", f"https://doi.org/{DOI_THAT}", DOI_THAT,
                                "doi:10.5281/zenodo.123456789012", "doi: 10.1016/j.jclinepi.2011.06.009"])
@pytest.mark.parametrize("che_do", [P.CHAT, P.HO_SO])
def test_doi_khong_bi_bao_pii(vb, che_do):
    assert P.quet_pii_van_ban(vb, che_do=che_do) == []


def test_ca_goc_g0_human_09_nguon_doi_khong_chan_auto_07():
    """Đúng khối gate_params.G0 của gói ký C1a (rút gọn): G0-AUTO-07 quét từng khoá ở chế độ «chat»."""
    cos = {"ngay_tra": "2026-12-08", "ket_qua": "co_khong_dung", "nguon": f"doi:{DOI_THAT}",
           "ten_bo": "A core outcome set of patient-reported experience measures for primary care"}
    thay = [x.loai for x in P.quet_pii_van_ban(cos, che_do=P.CHAT) if x.loai != "ngày tháng cụ thể"]
    assert thay == []


@pytest.mark.parametrize("vb, loai", [
    (f"doi:{DOI_THAT}; SĐT 0912 345 678", "số điện thoại"),
    (f"{DOI_THAT} 0901-234-567", "số điện thoại"),
    (f"doi:{DOI_THAT} liên hệ a.b@benhvien.vn", "email"),
    (f"https://doi.org/{DOI_THAT} CCCD 079123456789", "số căn cước"),
])
def test_pii_canh_doi_van_bi_bat(vb, loai):
    assert loai in {x.loai for x in P.quet_pii_van_ban(vb, che_do=P.CHAT)}


def test_khong_che_so_khong_phai_doi():
    """Chỉ chuỗi đúng cú pháp DOI mới được che — số thập phân/phiên bản «210.1234/5» không phải DOI."""
    assert P._DOI.search("210.1234/5678") is None
    assert P._DOI.search("1.10.1234/5678") is None
    assert P.quet_pii_van_ban("0912345678", che_do=P.CHAT)


# 27/12/2026: lượt giao việc thử trên hồ sơ giả lập vấp «10.1080/08989621.2011.557296» (Wager 2011, bị đọc thành số điện
# thoại) khi soạn tổng hợp bằng chứng G0. Hai nơi tự dò bằng mẫu của clinical_checkpoint chưa dùng luật DOI ở trên.
DOI_BI_OAN = ("10.1080/08989621.2011.557296", "10.3390/ijerph181910305")


@pytest.mark.parametrize("noi", ["g0_tong_hop", "hoi_dong_cong"])
@pytest.mark.parametrize("doi", DOI_BI_OAN)
def test_noi_tu_do_mau_cung_khong_bat_oan_doi_nhung_van_bat_sdt(noi, doi):
    import importlib

    import clinical_checkpoint as CC

    quet = importlib.import_module(noi)._quet_pii
    assert any(mau.search(doi) for _, mau in CC._PII_PATTERNS), "ví dụ phải là DOI từng bị bắt oan"
    sach, ban = [], []
    quet("bản tổng hợp", f"nguồn doi:{doi}", sach)
    quet("bản tổng hợp", f"nguồn doi:{doi}; liên hệ 09" + "12345678", ban)
    assert sach == [] and len(ban) == 1 and "mẫu định danh (SĐT_VN)" in ban[0]
