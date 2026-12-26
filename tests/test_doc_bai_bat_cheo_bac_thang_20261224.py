"""Lỗi tìm được khi đọc bản sạch bài bắt chéo và bài bậc thang như phản biện (24/12/2026):
SAP §4 của bắt chéo ghi phép so sánh hai nhóm độc lập; ô DE của bậc thang nhận nhầm câu trả lời; «không biết điều kiện
nào» không được tính là làm mù; câu mẫu số nói «không lọc theo tuân thủ» trong khi sơ đồ luồng trừ người không nhận can
thiệp; hai con số lực trong một đoạn; điều kiện lọc của máy («= 1») và nhãn bị cắt giữa định nghĩa trong bản nộp."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import gia_lap_bien_the_kho as GLBT  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402


def _meta(effect: str | None) -> dict:
    g3 = {} if effect is None else {"effect_type": effect}
    return {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "crossover"}}, "G3": g3}}


# ───────────────────────────── SAP §4 của thử nghiệm bắt chéo ─────────────────────────────
@pytest.mark.parametrize("effect", [None, "MD", "md"])
def test_sap4_bat_cheo_lien_tuc_so_sanh_trong_nguoi(effect):
    van = BT.phuong_phap_sap4(_meta(effect))
    assert "so sánh trong người" in van and "nửa hiệu số giữa hai giai đoạn" in van and "PMID 552299" in van
    assert "Mann-Whitney" not in van and "[CẦN" not in van
    assert HD.ho_mo_hinh(van) == {"linear"}


@pytest.mark.parametrize("effect", ["OR", "RR", "HR"])
def test_sap4_bat_cheo_khong_lien_tuc_la_o_cho_thong_ke_vien(effect):
    van = BT.phuong_phap_sap4(_meta(effect))
    assert van.startswith("[CẦN THỐNG KÊ VIÊN CHỐT") and "không dùng phép so sánh hai nhóm độc lập" in van


def test_nguon_hills_armitage_dung_pmid():
    assert BT._HILLS_ARMITAGE in BT.BIEN_THE["crossover"]["nguon_phuong_phap"] and BT._HILLS_ARMITAGE[2] == "552299"


# ───────────────────────────── ô DE của bậc thang ─────────────────────────────
@pytest.mark.parametrize("de, co", [(None, False), (1.95, True)])
def test_dong_hieu_chinh_cum_chi_co_de_khi_g3_co(de, co):
    g3 = {"icc": 0.05, "cluster_size": 10, **({"design_effect": de} if de else {})}
    van = G4.generate("S", "Chủ đề", "rct", "rct", "CONSORT", 300, 0.05, 0.8, 1.5, "RR", "2026-12-24", g3=g3)
    dong = next(d for d in van.splitlines() if "**Hiệu chỉnh cụm:**" in d)
    assert ("DE = 1,95" in dong) is co and ("DE = [" not in dong)
    assert dong.count("[CẦN") == 1 and "[CẦN THỐNG KÊ VIÊN chọn phương pháp" in dong


# ───────────────────────────── làm mù người đánh giá ─────────────────────────────
@pytest.mark.parametrize("cau", [
    "Người đo huyết áp và thống kê viên không biết người tham gia đang ở điều kiện nào",
    "Người đánh giá kết cục không biết nhóm can thiệp", "Thử nghiệm mù đôi", "Làm mù người đánh giá kết cục"])
def test_lam_mu_nhan_dien(cau):
    assert re.search(TC.LAM_MU, cau, re.IGNORECASE)


@pytest.mark.parametrize("cau", [
    "Người tuyển không biết trình tự kế tiếp cho tới khi mở phong bì",
    "Người đánh giá không biết nhóm kế tiếp khi tuyển",
    "Không làm mù người tham gia và người thực hiện can thiệp", "Nhãn mở, chưa làm mù người đánh giá"])
def test_khong_phai_lam_mu(cau):
    assert not re.search(TC.LAM_MU, cau, re.IGNORECASE)


# ───────────────────────────── câu mẫu số và sơ đồ luồng ─────────────────────────────
def _luong(*so, buoc="Không nhận điều kiện theo lịch đã phân bổ"):
    return {"nhanh": {f"nhánh {i}": [{"loai": "chinh", "buoc": "Được tuyển", "n": 100},
                                     {"loai": "loai", "buoc": b, "n": n},
                                     {"loai": "loai", "buoc": "Mất theo dõi / ngừng", "n": 7}]
                      for i, (n, b) in enumerate(zip(so, [buoc] * len(so) if isinstance(buoc, str) else buoc))}}


def test_mau_so_neu_nguoi_khong_nhan_can_thiep():
    assert G7.cau_tuan_thu_mau_so_g7(_luong(23, 18)) == (
        "; 41 người không nhận điều kiện theo lịch đã phân bổ không có trong phân tích này")
    hai_ten = _luong(3, 2, buoc=["Không nhận can thiệp A", "Không nhận can thiệp B"])
    assert G7.cau_tuan_thu_mau_so_g7(hai_ten) == (
        "; 5 người không nhận can thiệp theo phân bổ không có trong phân tích này")


@pytest.mark.parametrize("luong", [None, {}, _luong(0, 0)])
def test_mau_so_giu_cau_cu_khi_khong_ai_bi_loai(luong):
    assert G7.cau_tuan_thu_mau_so_g7(luong) == ", không lọc theo tuân thủ"


def test_mau_so_khong_lo_so_da_che():
    import che_o_nho as CON

    cau = G7.cau_tuan_thu_mau_so_g7(_luong(CON.SoChe(5), 18))
    assert cau == "; những người không nhận điều kiện theo lịch đã phân bổ không có trong phân tích này"


# ───────────────────────────── hai con số lực ─────────────────────────────
def test_luc_dat_truoc_khi_cong_thuc_da_neu_luc_dat_duoc():
    co = G7.chi_tiet_co_mau_g7(1200, "20%", "α = 0,05", 0.8, cong_thuc="24 cụm × 4 bước, 960 người; lực 82,5% (Hussey)")
    assert co.endswith("lực mẫu (power) đặt trước 80%")
    khong = G7.chi_tiet_co_mau_g7(1200, "20%", "α = 0,05", 0.8, cong_thuc="Hai tỷ lệ độc lập")
    assert khong.endswith("lực mẫu (power) 80%")


# ───────────────────────────── bản nộp ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("chỉ người có «Tuân thủ đề cương (uống ≥ 80%)» = 1 —", "chỉ người có tuân thủ đề cương (uống ≥ 80%) —"),
    ("chỉ người có Tuân thủ đề cương (nhận ≥ 80%) = 1. Cùng", "chỉ người có tuân thủ đề cương (nhận ≥ 80%). Cùng"),
    ("chỉ người có «Số lần khám» = 1", "chỉ người có «Số lần khám» = 1")])
def test_ban_nop_khong_in_dieu_kien_loc_cua_may(vao, ra):
    assert BN._chuan_thuat_ngu(vao, "rct") == ra


def test_nhan_dai_bo_dinh_nghia_thay_vi_cat_giua_cau():
    dai = "Tuân thủ đề cương (" + "nhận ít nhất tám mươi phần trăm số tin nhắn theo kế hoạch, " * 4 + "không vi phạm)"
    assert G7._nhan_gon(dai) == "Tuân thủ đề cương"
    assert G7._nhan_gon("Tuổi (năm)") == "Tuổi (năm)"
    khong_ngoac = "một hai ba bốn " * 20
    assert G7._nhan_gon(khong_ngoac).endswith("…") and len(G7._nhan_gon(khong_ngoac)) <= 161


def test_loi_dap_gia_lap_bat_cheo_khong_noi_thang_3_thang_6():
    van = Path(GLBT.__file__).read_text(encoding="utf-8")
    khoi = van[van.index("def _bat_cheo("):]
    dap = re.search(r"cai thien va theo doi tuan thu\", (.+?)\),\n", khoi, re.DOTALL)[1]
    assert "tháng 3" not in dap and "giai đoạn" in dap


# ───────────────────────────── hai dòng bắt chéo nói lại đoạn ngay trên (26/12/2026) ─────────────────────────────
_CM_BC = ("Cỡ mẫu tính theo thiết kế bắt chéo (Julious 2004, PMID 15195324): 66 người; độ lệch chuẩn trong người "
          "8 mmHg lấy theo PMID: 3042353.  ")
_PT_BC = "Hồi quy tuyến tính của nửa hiệu số giữa hai giai đoạn: so sánh trong người, đã loại hiệu ứng giai đoạn.  "
_D_CM = ("*Cỡ mẫu của thiết kế bắt chéo:* Julious 2004 — độ lệch chuẩn trong người; nguồn tham số: PMID 15195324, "
         "PMID 3042353.  ")
_D_PT = "*Phân tích của thiết kế bắt chéo:* hồi quy của nửa hiệu số, so sánh trong người, loại hiệu ứng giai đoạn.  "


def _bai_bc(cm=_CM_BC, pt=_PT_BC, d_cm=_D_CM, d_pt=_D_PT) -> str:
    return (f"## II. PHƯƠNG PHÁP\n\n**§5 Cỡ mẫu:**  \n{cm}\n\n**§6 Phân tích thống kê:**  \n{pt}\n\n{d_cm}\n\n"
            f"{d_pt}\n\n**§7 Đạo đức và đăng ký:**  \nX.\n")


def test_bai_bat_cheo_khong_noi_lai_co_mau_va_mo_hinh():
    van = G7._bo_dong_bat_cheo_lap_g7(_bai_bc())
    assert "của thiết kế bắt chéo:*" not in van and _CM_BC in van and _PT_BC in van
    assert "\n\n\n" not in van and van.endswith("**§7 Đạo đức và đăng ký:**  \nX.\n")


@pytest.mark.parametrize("doi, con", [
    ({"cm": "Cỡ mẫu 74 người.  "}, _D_CM),   # mục Cỡ mẫu chưa nói phép tính của thiết kế bắt chéo
    ({"pt": "Hồi quy tuyến tính theo trình tự.  "}, _D_PT),   # mục Phân tích chưa nói trong người, giai đoạn
    ({"cm": _CM_BC.replace("3042353", "đã nêu")}, _D_CM),   # bỏ dòng thì mất nguồn của độ lệch chuẩn
    ({"d_pt": "*Phân tích của thiết kế bắt chéo:* [CẦN NHÀ NGHIÊN CỨU KHAI mô hình]"}, "[CẦN NHÀ NGHIÊN CỨU KHAI")])
def test_dong_bat_cheo_giu_khi_muc_tren_chua_noi_du(doi, con):
    assert con in G7._bo_dong_bat_cheo_lap_g7(_bai_bc(**doi))


def test_ban_thao_sinh_ra_di_qua_buoc_bo_dong_lap():
    import inspect
    dong = [d.strip() for d in inspect.getsource(G7.generate_manuscript).splitlines()]
    assert 'lines = [_bo_dong_bat_cheo_lap_g7("\\n".join(lines))]' in dong
