"""Đề tài HỖN HỢP và các câu RECORD 2015 của bộ sinh đề cương (08/12/2026 — biến thể chuỗi ca, lượt trọn vòng 5).

Vì sao có tệp này: bác sĩ (07/12/2026) — «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung thực và đừng
để quên sau đó xây đi xây lại hệ thống mất thời gian». Lượt trọn vòng 5 của biến thể chuỗi ca để lộ ba lỗi HỆ (kịch bản
đã được sửa thành tiến cứu hoàn toàn, nhưng lỗi nằm ở bộ sinh, đề tài thật hỗn hợp như C1a — phiếu khảo sát người bệnh +
lớp dữ liệu HIS/eHospital — sẽ dính):

1. RECORD 19.1 / 13.1: bộ sinh viết MỌI nguồn số liệu đã chốt là «được ghi nhận cho mục đích lâm sàng, không được thu
   thập cho câu hỏi nghiên cứu này» — kể cả phiếu khảo sát chính nhóm nghiên cứu phát. Nay chỉ gọi tên nguồn có sẵn;
   không nhận diện được nguồn có sẵn ⇒ ô trống, không khẳng định.
2. Sơ đồ chọn (K20 TN-DD-09): đề tài có dùng dữ liệu thường quy bị đếm «hồ sơ» và bỏ «người từ chối» dù vẫn tuyển người
   tiến cứu.
3. K17: câu mẫu bảng rủi ro phiếu đồng thuận cắt ngang của G2 «liên kết dữ liệu (nếu có) chỉ qua mã nghiên cứu» làm điều
   kiện «có liên kết cơ sở dữ liệu» đúng ⇒ đòi RECORD 6.3/12.3 cho đề tài không liên kết dữ liệu.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import run_g2_auto as G2A  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
from test_sinh_de_cuong_dat_k17_20261121 import _nguon  # noqa: E402

CHAM = SDC.CHAM
PHIEU = "Phiếu khảo sát người bệnh ngoại trú (Phụ lục C đề cương)"
HIS = "Lớp dữ liệu HIS/eHospital (giả danh)"
THUONG_QUY = "Số liệu trích từ hồ sơ bệnh án điện tử."
TIEN_CUU = "PROSPECTIVE_NEW_PARTICIPANTS"
HOI_CUU = "RETROSPECTIVE_SECONDARY_DATA"


def _gia(tmp_path: Path, nguon, recr=None, tk="cross_sectional", loai_tru=()):
    s = {("data_collection", "source"): list(nguon)}
    meta = {"gate_params": {"G2": {"recruitment_mode": recr}}} if recr else {}
    return SimpleNamespace(thiet_ke=tk, g1={"exclusion_criteria": list(loai_tru)}, out=tmp_path, study="X", meta=meta,
                           s=lambda *k: s.get(k))


# ── phân nguồn
@pytest.mark.parametrize("recr", [TIEN_CUU, None])
def test_hon_hop_chi_nguon_co_san_la_thuong_quy(tmp_path, recr):
    assert SDC.phan_nguon_thuong_quy(_gia(tmp_path, [PHIEU, HIS], recr)) == ([HIS], [PHIEU])


def test_hoi_cuu_thu_cap_moi_nguon_la_thuong_quy(tmp_path):
    assert SDC.phan_nguon_thuong_quy(_gia(tmp_path, [PHIEU, HIS], HOI_CUU)) == ([PHIEU, HIS], [])


def test_khong_co_nguon_thu_moi_giu_nguyen_moi_nguon(tmp_path):
    n = _gia(tmp_path, ["Hồ sơ bệnh án", "Xét nghiệm máu"], TIEN_CUU)
    assert SDC.phan_nguon_thuong_quy(n) == (["Hồ sơ bệnh án", "Xét nghiệm máu"], [])


def test_hon_hop_khong_nhan_dien_nguon_co_san_thi_o_trong(tmp_path):
    n = _gia(tmp_path, [PHIEU, "Sổ tay điều dưỡng"], TIEN_CUU)
    assert SDC.phan_nguon_thuong_quy(n) == (None, [PHIEU])
    assert SDC._ten_nguon_thuong_quy(n) == CHAM


def test_nguon_vua_co_san_vua_ghi_phieu_la_co_san(tmp_path):
    """Trích từ hồ sơ VÀO phiếu vẫn là dữ liệu có sẵn (biểu thức có sẵn thắng biểu thức thu mới)."""
    n = _gia(tmp_path, [PHIEU, "Ghi đơn thuốc khởi trị từ hồ sơ bệnh án vào phiếu khảo sát"], TIEN_CUU)
    assert SDC.phan_nguon_thuong_quy(n) == (["Ghi đơn thuốc khởi trị từ hồ sơ bệnh án vào phiếu khảo sát"], [PHIEU])


# ── RECORD 19.1 (hệ quả của dữ liệu thường quy) trên đối tượng Nguon thật
def _he_qua(tmp_path: Path, nguon: str, recr: str) -> str:
    n = _nguon(tmp_path, "cross_sectional", g2={"recruitment_mode": recr})
    n.spec.setdefault("data_collection", {})["source"] = nguon
    dong = SDC.he_qua_thuong_quy(n, THUONG_QUY)
    assert len(dong) == 1
    return dong[0]


def test_he_qua_hon_hop_chi_goi_nguon_co_san(tmp_path):
    dong = _he_qua(tmp_path, f"{PHIEU}; {HIS}", TIEN_CUU)
    assert "dữ liệu từ lớp dữ liệu HIS/eHospital (giả danh) được ghi nhận cho mục đích lâm sàng" in dong
    assert "phiếu khảo sát" not in dong.lower()


def test_he_qua_hon_hop_khong_nhan_dien_duoc_thi_o_trong(tmp_path):
    dong = _he_qua(tmp_path, f"{PHIEU}; Sổ tay điều dưỡng", TIEN_CUU)
    assert f"dữ liệu từ {CHAM} được ghi nhận cho mục đích lâm sàng" in dong and "sổ tay" not in dong.lower()


def test_he_qua_toan_du_lieu_co_san_giu_nguyen(tmp_path):
    dong = _he_qua(tmp_path, "Hồ sơ bệnh án; Xét nghiệm máu", HOI_CUU)
    assert "dữ liệu từ hồ sơ bệnh án; xét nghiệm máu được ghi nhận cho mục đích lâm sàng" in dong


# ── RECORD 13.1 (chọn quần thể)
def test_chon_quan_the_hon_hop_chi_goi_nguon_co_san(tmp_path):
    n = _gia(tmp_path, [PHIEU, HIS], TIEN_CUU, loai_tru=["Không có số đo huyết áp hợp lệ"])
    ra = SDC.chon_quan_the_thuong_quy(n, THUONG_QUY)
    assert ra[0].startswith("- Chọn quần thể từ dữ liệu thường quy (lớp dữ liệu HIS/eHospital (giả danh)): ")
    assert "phiếu khảo sát" not in ra[0].lower()


# ── sơ đồ chọn: đề tài tuyển người đếm NGƯỜI (có người từ chối), đề tài toàn dữ liệu có sẵn đếm hồ sơ
@pytest.mark.parametrize("nguon, recr, doi", [
    ([PHIEU, HIS], TIEN_CUU, "người"),
    ([PHIEU, HIS], None, "người"),  # chưa qua G2: có nguồn thu mới ⇒ tuyển người
    (["Hồ sơ bệnh án"], TIEN_CUU, "người"),  # G2 chốt tuyển người mới
    (["Hồ sơ bệnh án"], HOI_CUU, "hồ sơ"),
    (["Hồ sơ bệnh án"], None, "hồ sơ"),
])
def test_dem_khong_tham_gia_theo_cach_tuyen(tmp_path, nguon, recr, doi):
    dong = SDC.dem_khong_tham_gia(_gia(tmp_path, nguon, recr), THUONG_QUY)
    assert dong[0].startswith(f"- Sơ đồ chọn ghi số {doi} ở từng bước")
    assert ("từ chối hoặc" in dong[0]) is (doi == "người")


# ── K17: «liên kết dữ liệu (nếu có)» chưa phải liên kết dữ liệu
def test_cau_mau_g2_lien_ket_neu_co_khong_kich_hoat_lien_ket():
    bien_phap = {r[0]: r[3] for r in G2A.RISK_PROFILES["cross_sectional"]["risks"]}["Rò rỉ thông tin từ bộ câu hỏi"]
    assert "liên kết dữ liệu (nếu có)" in bien_phap
    assert not KCM.co_dieu_kien(KCM.LIEN_KET, f"| Rò rỉ thông tin từ bộ câu hỏi | Rất thấp | Nhẹ | {bien_phap} |")
    assert not KCM.co_dieu_kien(KCM.LIEN_KET, "Liên kết dữ liệu ( nếu có ) qua mã nghiên cứu.")


@pytest.mark.parametrize("cau", [
    "Liên kết dữ liệu phiếu khảo sát với HIS theo mã người bệnh.",
    "Ghép nối dữ liệu hai cơ sở theo mã định danh người bệnh, nếu có sai lệch thì đối chiếu.",
])
def test_lien_ket_that_van_kich_hoat(cau):
    assert KCM.co_dieu_kien(KCM.LIEN_KET, cau)
