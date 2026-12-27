# -*- coding: utf-8 -*-
"""Mã băm không phải số căn cước hay số điện thoại (28/12/2026).

Lượt thử nút «Xác thực thông qua» bằng công cụ thật dừng ở G4: phiếu thẩm định bảy bước bị từ chối vì «có mẫu định danh
(CCCD)», mà con số bị bắt nằm giữa dấu băm của chính gói đang trình. Đo 200.000 mã SHA-256: 15,2% có dãy số như vậy,
tức cứ bảy gói thì một gói không bao giờ trình được. Mỗi nơi dò phải bỏ qua mã băm và vẫn bắt đúng số định danh đứng
ngay cạnh mã băm.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import clinical_checkpoint as CC  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import pii_van_ban as P  # noqa: E402
import qms_chung as QC  # noqa: E402
import run_g0_auto as G0  # noqa: E402

CAN_CUOC, SO_MAY = "0123" + "45678901", "0912" + "345678"
MA_BAM = [("a" + so + "bc1" * 20)[:dai] for so in (CAN_CUOC, "123456789", SO_MAY) for dai in (64, 40, 16)]


def _gom(ham, van):
    loi: list = []
    ham("biên bản", van, loi)
    return loi


NOI_DO = {
    "bộ dò chung, trường người gõ": lambda v: P.quet_pii_van_ban(v, che_do=P.CHAT),
    "bộ dò chung, hồ sơ dài": lambda v: P.quet_pii_van_ban(v, che_do=P.HO_SO),
    "phiếu thẩm định và biên bản hội đồng": lambda v: _gom(HD._quet_pii, v),
    "bản tổng hợp chứng cứ G0": lambda v: _gom(GT._quet_pii, v),
    "sổ trạng thái của agent": CC._scan_pii,
    "hệ chất lượng": QC.quet_pii,
    "hồ sơ G0": lambda v: [x for x in G0.guardrail_check_g0(v, {})["errors"] if x.startswith("R2")],
}


@pytest.mark.parametrize("noi", NOI_DO)
def test_ma_bam_khong_bi_doc_thanh_so_dinh_danh(noi):
    for bam in MA_BAM:
        for van in (f"dấu {bam}", f"sha256:{bam}, đo xong", f"tệp «phieu_{bam}.json»"):
            assert not NOI_DO[noi](van), (noi, van)


@pytest.mark.parametrize("noi", NOI_DO)
def test_so_dinh_danh_canh_ma_bam_van_bi_bat(noi):
    for bam in MA_BAM:
        assert NOI_DO[noi](f"dấu {bam} của người số {CAN_CUOC}"), (noi, bam)


@pytest.mark.parametrize("van", [CAN_CUOC, "cccd" + CAN_CUOC, "CCCD" + CAN_CUOC, "ab" + CAN_CUOC, "bác" + SO_MAY,
                                 "số" + CAN_CUOC + "abcd"])
def test_so_viet_lien_chu_van_bi_bat(van):
    """Chỉ mã băm mới được che: số thuần, số viết liền nhãn hay liền chữ có dấu thì không."""
    assert _gom(HD._quet_pii, van), van
