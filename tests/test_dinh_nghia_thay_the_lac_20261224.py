"""Định nghĩa thay thế lạc khái niệm: G3 báo lỗi MT-16, G4 không chép, G6 dừng (24/12/2026).

Vì sao có tệp này: ma trận G3 khai «biến thay thế» và nối với biến được thay bằng KHÁI NIỆM. Trước 24/12/2026, khái niệm
không trùng dòng nào thì máy lấy kết cục chính làm mặc định và không báo gì. Kịch bản ca bắt chéo đã dính thật: số ngày
dùng thuốc (định nghĩa thay thế của PHƠI NHIỄM) bị đem làm KẾT CỤC của mô hình, G6 vẫn ghi «đã chạy». Khái niệm trùng
một KẾT CỤC PHỤ cũng rơi vào kết cục chính. Chỉ dữ liệu tổng hợp, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dinh_nghia_thay_the as DTT  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import run_g4_auto as G4  # noqa: E402

STUDY = "ZZTEST-DN-THAY-THE-20261224"
KC = ("1", "Kiểm soát huyết áp tháng 6", "ket_cuc_chinh", "kiem_soat", "nhi_phan", "C1", "đo tại phòng khám", "§4")
PN = ("1", "Dùng thuốc giảm đau trong 30 ngày", "phoi_nhiem", "giam_dau", "nhi_phan", "C2", "phiếu", "§4")
PHU = ("1", "Biến cố tim mạch", "ket_cuc_phu", "bien_co", "nhi_phan", "C3", "hồ sơ", "§6")


def _dn(khai_niem: str, bien: str = "so_ngay") -> tuple:
    return ("1", khai_niem, DTT.VAI_TRO, bien, "lien_tuc", "C4", "số ngày dùng, thang đo gốc", "§9")


def _dong(*r) -> list:
    return [dict(zip(MT.COT, [*x, ""])) for x in r]


def _de_tai(tmp_path: Path, *ma_tran) -> Path:
    d = tmp_path / STUDY
    d.mkdir()
    meta = {"topic": "tổng hợp", "design_code": "cross_sectional", "gate_params": {"G1": {
        "objectives": ["Mục tiêu 1: Xác định tỷ lệ kiểm soát huyết áp"],
        "primary_outcome": {"name": "Kiểm soát huyết áp", "type": "Nhị phân"}}}}
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    cot = ["Variable / Field Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
           "Text Validation Type OR Show Slider Number"]
    with (d / MT.TEP_BO_BIEN).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cot)
        w.writerow(["record_id", "text", "Mã", "", ""])
        for b in ("kiem_soat", "giam_dau", "bien_co"):
            w.writerow([b, "radio", b, "0, Không | 1, Có", ""])
        w.writerow(["so_ngay", "text", "Số ngày dùng", "", "integer"])
    with (d / MT.TEP_MA_TRAN).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(MT.COT)
        w.writerows([*r, ""] for r in ma_tran)
    return d


def _mt16(d: Path) -> list:
    return [x["noi_dung"] for x in MT.kiem(d, STUDY)["loi"] if x["ma"] == "MT-16"]


# ───────────────────────────── G3 ─────────────────────────────
def test_g3_chan_va_goi_y_khai_niem_gan_nhat(tmp_path):
    d = _de_tai(tmp_path, KC, PN, _dn("Dùng thuốc giảm đau"))
    kq = MT.kiem(d, STUDY)
    assert kq["trang_thai"] == MT.TRANG_THAI_CHUA_DAT and kq["vai_tro"] is None
    (loi,) = _mt16(d)
    assert "«so_ngay»" in loi and "«Dùng thuốc giảm đau»" in loi
    assert "gần nhất: «Dùng thuốc giảm đau trong 30 ngày» (phơi nhiễm «giam_dau»)" in loi
    assert "Kiểm soát huyết áp" not in loi  # gợi ý đúng dòng, không kéo kết cục chính vào


def test_g3_khong_co_dong_gan_thi_liet_ke_dong_dang_co(tmp_path):
    (loi,) = _mt16(_de_tai(tmp_path, KC, PN, _dn("Chỉ số khối cơ thể")))
    assert "đang có: «Kiểm soát huyết áp tháng 6»" in loi and "«Dùng thuốc giảm đau trong 30 ngày»" in loi


def test_g3_khai_niem_cua_ket_cuc_phu_noi_ro_chua_ho_tro(tmp_path):
    (loi,) = _mt16(_de_tai(tmp_path, KC, PN, PHU, _dn("Biến cố tim mạch")))
    assert "vai «ket_cuc_phu»" in loi and "chưa có phân tích thay thế tự động" in loi


@pytest.mark.parametrize("khai_niem", [PN[1], "dung thuoc  GIAM DAU trong 30 ngay"])
def test_g3_trung_khai_niem_thi_khong_bao_mt16(tmp_path, khai_niem):
    d = _de_tai(tmp_path, KC, PN, _dn(khai_niem))
    kq = MT.kiem(d, STUDY)
    assert kq["trang_thai"] == MT.TRANG_THAI_DAT, kq["loi"]


def test_g3_khai_niem_trong_chi_bao_mt02(tmp_path):
    d = _de_tai(tmp_path, KC, PN, _dn("[CẦN]"))
    assert _mt16(d) == [] and any(x["ma"] == "MT-02" for x in MT.kiem(d, STUDY)["loi"])


def test_dong_duoc_thay_chua_ghi_bien_thi_noi_dung_ly_do():
    (loi,) = DTT.loi_lac(_dong(KC, (*PN[:3], "", *PN[4:]), _dn(PN[1])))
    assert "dòng được thay (phơi nhiễm) chưa ghi tên biến" in loi


# ───────────────────────────── G4, G6 ─────────────────────────────
def test_g4_khong_chep_dinh_nghia_lac_vao_sap(tmp_path):
    """Ma trận chưa đạt ⇒ SAP giữ dòng chung nhắc khai ở G3, không gọi số ngày dùng thuốc là kết cục thay thế."""
    d = _de_tai(tmp_path, KC, PN, _dn("Dùng thuốc giảm đau"))
    khung = G4._khung_sap(d, json.loads((d / "study_meta.json").read_text(encoding="utf-8")))
    assert khung["dinh_nghia_thay_the"] == [] and khung["co_ma_tran_g3"] is False
    sap = G4._dien_khung("### §9 PHÂN TÍCH ĐỘ NHẠY\n\n" + DTT.DONG_CHUNG + "\n", khung, "cross_sectional")
    assert "so_ngay" not in sap and DTT.DONG_CHUNG.strip() in sap


def test_g6_dung_thay_vi_lay_lam_ket_cuc_chinh(tmp_path):
    d = _de_tai(tmp_path, KC, PN, _dn("Dùng thuốc giảm đau"))
    with pytest.raises(DTT.KhaiNiemLac, match="MT-16.*so_ngay.*Dùng thuốc giảm đau trong 30 ngày"):
        DTT.doc(d)


def test_mot_dong_lac_thi_dung_ca_bo_khong_bo_am_tham():
    dong = _dong(KC, PN, _dn(PN[1]), _dn("Khái niệm khác", "bien_la"))
    ds, lac = DTT.ghep(dong)
    assert [(x["bien"], x["thay"]) for x in ds] == [("so_ngay", "giam_dau")] and [x["bien"] for x in lac] == ["bien_la"]
    with pytest.raises(DTT.KhaiNiemLac, match="bien_la"):
        DTT.tu_dong_ma_tran(dong)


# ───────────────────────────── kho kịch bản ─────────────────────────────
def test_moi_kich_ban_kho_deu_ghep_dung():
    """Kho kịch bản không có dòng lạc; ca bắt chéo thay đúng PHƠI NHIỄM (lỗi thật đã sửa)."""
    kho = {k: v["bien_so"]["ma_tran"] for k, v in {**GL.KICH_BAN, **BTK.kich_ban_kho()}.items()
           if (v.get("bien_so") or {}).get("ma_tran")}
    assert "benh_chung_ca_bat_cheo" in kho and "benh_chung" in kho  # đủ cả kho biến thể lẫn kịch bản gốc
    assert {k: x for k, m in kho.items() if (x := DTT.loi_lac(_dong(*(r[:8] for r in m))))} == {}
    ds = DTT.tu_dong_ma_tran(_dong(*(r[:8] for r in kho["benh_chung_ca_bat_cheo"])))
    assert [(x["bien"], x["thay"], x["vai_thay"]) for x in ds] == [("so_ngay_nsaid_30", "nsaid_30ngay", "phoi_nhiem")]
