"""Công cụ pha phát triển công cụ cho PHIẾU TRÍCH HỒ SƠ (chip 08/12/2026).

`tools/pha_phat_trien_cong_cu.py` viết cho bộ câu hỏi hài lòng C1a: câu hỏi mở về sự hài lòng, nhóm «đại diện người
bệnh», ngưỡng hội đồng 6–10 / ≥ 2 người bệnh, nhãn «phỏng vấn nhận thức», tiêu chí F5, mốc 20 phút. Đề tài BTM dùng
phiếu trích hồ sơ (đề xuất kiểm định phiếu trích G1-T4 §2.3, §2.4, §3.3–3.5) nên mọi chữ đó sai bối cảnh; A2 của G1 thì
luôn in khung COSMIN của thang đo. Chế độ `phieu_trich` (cờ `--loai-cong-cu` hoặc gate_params.G1.loai_cong_cu) đổi câu
chữ, bỏ ngưỡng mặc định của C1a (ngưỡng phải do người dùng truyền KÈM nguồn) và cho A2 nhãn/chuẩn GRRAS (PMID 21130355).
Chế độ mặc định giữ nguyên hành vi C1a. Mỗi test khoá MỘT hành vi.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nhat_quan_xuyen_cong as NQ  # noqa: E402
import pha_phat_trien_cong_cu as P  # noqa: E402
import run_g1_auto as G1  # noqa: E402

STUDY = "ZZTEST-PHIEU-TRICH-20261208"
COT_HD = ",".join(P.COT_HOI_DONG)


def _de_tai(tmp_path: Path, loai: str | None = "phieu_trich") -> Path:
    """exports/<đề tài>/ giả: study_meta (có/không khai loại công cụ) + thư mục pha_cong_cu/."""
    d = tmp_path / STUDY
    (d / "pha_cong_cu").mkdir(parents=True)
    g1 = {"loai_cong_cu": loai} if loai is not None else {}
    (d / "study_meta.json").write_text(json.dumps({"topic": "Phát hiện bệnh thận mạn", "gate_params": {"G1": g1}},
                                                  ensure_ascii=False), encoding="utf-8", newline="\n")
    return d


def _ghi(p: Path, noi_dung: str) -> Path:
    p.write_text(noi_dung, encoding="utf-8", newline="\n")
    return p


def _hd(tmp_path: Path, *dong: str) -> Path:
    return _ghi(tmp_path / "phieu_cvi_hoi_dong.csv", COT_HD + "\n" + "".join(x + "\n" for x in dong))


def _chay(capsys, argv: list[str]) -> tuple[int, str, str]:
    rc = P.main(argv)
    o = capsys.readouterr()
    return rc, o.out, o.err


# ── ① chọn chế độ ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_chuan_loai_nhan_hai_cach_viet_va_tu_choi_gia_tri_la():
    assert P.chuan_loai("phieu-trich") == P.chuan_loai("phieu_trich") == "phieu_trich"
    assert P.chuan_loai("") == P.chuan_loai(None) == "bo_cau_hoi"
    with pytest.raises(P.LoiDauVao, match="không thuộc"):
        P.chuan_loai("phieu trich")


def test_doc_loai_tu_study_meta_cua_thu_muc_cha(tmp_path):
    d = _de_tai(tmp_path)
    assert P.doc_loai_cong_cu(d / "pha_cong_cu") == "phieu_trich"
    assert P.doc_loai_cong_cu(d / "pha_cong_cu" / "chua_co.csv") == "phieu_trich"
    assert P.doc_loai_cong_cu(_de_tai(tmp_path / "b", loai=None) / "pha_cong_cu") is None


def test_co_cli_lech_study_meta_la_loi_khong_lang_le_de(tmp_path):
    d = _de_tai(tmp_path)
    with pytest.raises(P.LoiDauVao, match="lệch study_meta"):
        P.xac_dinh_loai("bo-cau-hoi", d / "pha_cong_cu")
    assert P.xac_dinh_loai(None, d / "pha_cong_cu") == "phieu_trich"
    assert P.xac_dinh_loai(None, tmp_path / "khong_co_meta") == "bo_cau_hoi"


def test_study_meta_khai_gia_tri_la_la_loi(tmp_path):
    d = _de_tai(tmp_path, loai="phieu trich")
    with pytest.raises(P.LoiDauVao, match="không thuộc"):
        P.doc_loai_cong_cu(d / "pha_cong_cu")


# ── ② hội đồng chuyên gia ───────────────────────────────────────────────────────────────────────────────────────────
def test_hoi_dong_phieu_trich_khong_ap_nguong_c1a():
    cot, dong = P.COT_HOI_DONG, [dict(zip(P.COT_HOI_DONG, (f"CG0{i}", "lam_sang", "co", "", "", "")))
                                 for i in range(1, 4)]
    kq = P.tinh_hoi_dong(cot, dong, loai="phieu_trich")
    # 3 thành viên, 0 người bệnh, 3 thuộc đơn vị: chế độ C1a sẽ báo cả ba lệch — phiếu trích không kết luận
    assert kq["vi_pham_thanh_phan"] == [] and kq["da_khai_nguong"] is False
    assert "dai_dien_nguoi_benh" not in kq["theo_nhom"] and kq["so_dai_dien_nguoi_benh"] is None
    assert len(P.tinh_hoi_dong(cot, dong)["vi_pham_thanh_phan"]) == 3  # C1a giữ nguyên


def test_hoi_dong_phieu_trich_chan_nhom_nguoi_benh():
    dong = [dict(zip(P.COT_HOI_DONG, ("CG01", "dai_dien_nguoi_benh", "khong", "", "", "")))]
    with pytest.raises(P.LoiDauVao, match="không áp dụng cho phiếu trích"):
        P.tinh_hoi_dong(P.COT_HOI_DONG, dong, loai="phieu_trich")


def test_hoi_dong_phieu_trich_nguong_phai_kem_nguon_va_duoc_kiem():
    dong = [dict(zip(P.COT_HOI_DONG, (f"CG0{i}", "lam_sang", "co", "", "", ""))) for i in range(1, 4)]
    with pytest.raises(P.LoiDauVao, match="kèm nguồn"):
        P.tinh_hoi_dong(P.COT_HOI_DONG, dong, dv_max=2, loai="phieu_trich")
    with pytest.raises(P.LoiDauVao, match="người bệnh"):
        P.tinh_hoi_dong(P.COT_HOI_DONG, dong, nb_min=1, loai="phieu_trich", nguon="X")
    kq = P.tinh_hoi_dong(P.COT_HOI_DONG, dong, tv_min=5, dv_max=2, loai="phieu_trich", nguon="biên bản PI mục 2.3")
    assert kq["vi_pham_thanh_phan"] == ["3 thành viên ngoài khoảng ≥ 5", "3 thành viên thuộc đơn vị nghiên cứu > 2"]
    assert kq["nguong"]["nguon"] == "biên bản PI mục 2.3"


def test_cli_hoi_dong_phieu_trich_chua_khai_nguong_la_trang_ma_0(tmp_path, capsys):
    d = _de_tai(tmp_path)
    p = _hd(d / "pha_cong_cu", "CG01,lam_sang,co,,,", "CG02,khac,khong,thiếu X,,")
    rc, out, _ = _chay(capsys, ["hoi-dong", str(p)])
    assert rc == 0 and "⚪ Chưa khai ngưỡng thành phần" in out and "phiếu trích hồ sơ" in out
    assert "🟢" not in out and "🔴" not in out
    rc, out, _ = _chay(capsys, ["hoi-dong", str(p), "--thanh-vien-min", "3", "--nguon-nguong", "biên bản PI"])
    assert rc == 1 and "🔴 Lệch thành phần (biên bản PI)" in out


# ── ③ trích thử (khuôn «phỏng vấn nhận thức» dùng cho NGƯỜI TRÍCH) ─────────────────────────────────────────────────
def _nhat_ky(thu_muc: Path) -> Path:
    dong = [f"NT0{i},{m},{1 if (m == 'A1' and i <= 2) else 0},{'nho_lai' if (m == 'A1' and i <= 2) else ''},"
            for i in range(1, 6) for m in ("A1", "A2")]
    return _ghi(thu_muc / "nhat_ky_phong_van_nhan_thuc.csv", ",".join(P.COT_NHAT_KY) + "\n" + "\n".join(dong) + "\n")


def test_cli_trich_thu_phieu_trich_bat_buoc_nguong_va_nguon(tmp_path, capsys):
    d = _de_tai(tmp_path)
    p = _nhat_ky(d / "pha_cong_cu")
    rc, _, err = _chay(capsys, ["nhan-thuc", str(p)])
    assert rc == 2 and "không có ngưỡng trích thử mặc định" in err
    rc, _, err = _chay(capsys, ["nhan-thuc", str(p), "--nguong-ty-le", "0.2", "--nguong-so-muc", "1"])
    assert rc == 2 and "--nguon-nguong" in err


def test_cli_trich_thu_phieu_trich_dung_nhan_nguoi_trich(tmp_path, capsys):
    d = _de_tai(tmp_path)
    p = _nhat_ky(d / "pha_cong_cu")
    rc, out, _ = _chay(capsys, ["nhan-thuc", str(p), "--nguong-ty-le", "0.2", "--nguong-so-muc", "1",
                                "--nguon-nguong", "đề xuất kiểm định phiếu trích §3.5 (PI ấn định)"])
    assert rc == 1
    assert "# Trích thử phiếu trích hồ sơ — 5 lượt trích, 2 mục" in out and "VƯỢT NGƯỠNG TRÍCH THỬ" in out
    assert "đề xuất kiểm định phiếu trích §3.5 (PI ấn định)" in out and "| Số lượt trích |" in out
    assert "F5" not in out and "C1a" not in out and "Phỏng vấn nhận thức" not in out


def test_cli_trich_thu_mac_dinh_van_la_f5_c1a(tmp_path, capsys):
    p = _nhat_ky(tmp_path)
    rc, out, _ = _chay(capsys, ["nhan-thuc", str(p)])
    assert rc == 0 and "# Phỏng vấn nhận thức — 5 người, 2 mục" in out and P.NGUON_F5 in out


def test_thoi_gian_trich_khong_co_moc_20_phut(tmp_path, capsys):
    cot = P.COT_THEO_NGUOI
    dong = [dict(zip(cot, ("NT01", "35", "", ""))), dict(zip(cot, ("NT02", "45", "thiếu ngày khám", "")))]
    kq = P.tinh_theo_nguoi(cot, dong, loai="phieu_trich")
    assert kq["nguong_phut"] is None and kq["vuot_nguong_so_bo"] is False and kq["nguon_nguong"] is None
    assert P.tinh_theo_nguoi(cot, dong)["vuot_nguong_so_bo"] is True  # C1a: mốc 20 phút giữ nguyên
    with pytest.raises(P.LoiDauVao, match="kèm nguồn"):
        P.tinh_theo_nguoi(cot, dong, 30, loai="phieu_trich")
    d = _de_tai(tmp_path)
    nk = _nhat_ky(d / "pha_cong_cu")
    tn = _ghi(d / "pha_cong_cu" / "theo_nguoi.csv", ",".join(cot) + "\nNT01,35,,\nNT02,45,thiếu ngày khám,\n")
    _, out, _ = _chay(capsys, ["nhan-thuc", str(nk), "--nguong-ty-le", "0.5", "--nguong-so-muc", "3",
                               "--nguon-nguong", "PI", "--theo-nguoi", str(tn)])
    assert "Thời gian trích: trung vị 40.0 phút" in out and "chưa khai mốc thời gian — chỉ mô tả" in out
    assert "20 phút" not in out and "Lượt trích nêu dữ kiện phiếu còn thiếu: 1" in out


# ── ④ câu chữ biểu mẫu ──────────────────────────────────────────────────────────────────────────────────────────────
def test_bo_sung_phieu_trich_in_cau_hoi_mo_cho_nguoi_trich(tmp_path, capsys):
    d = _de_tai(tmp_path)
    rc, out, _ = _chay(capsys, ["bo-sung", "--so-chuyen-gia", "2", "--thu-muc", str(d / "pha_cong_cu")])
    assert rc == 0 and P.CAU_HOI_MO_PHIEU_TRICH["km1_khia_canh_thieu"] in out
    assert "hài lòng" not in out and "người bệnh tại đơn vị" not in out


def test_huong_dan_ma_hoa_phieu_trich(tmp_path):
    d = _de_tai(tmp_path) / "pha_cong_cu"
    _ghi(d / P.TEP_TRUY_XUAT, ",".join(P.COT_TRUY_XUAT + [P.COT_NGUYEN_VAN]) + "\ncreat_1_ngay,Ngày creatinin,A,,,,\n")
    van = P.sinh_huong_dan_ma_hoa(d, ["creat_1_ngay"], ["uacr_1_gt"], loai="phieu_trich").read_text(encoding="utf-8")
    assert "# Hướng dẫn mã hoá — pha phát triển phiếu trích hồ sơ" in van
    assert "- `4` = Phù hợp và rõ ràng" in van and "Rất liên quan" not in van
    assert "`nho_lai` = khó tìm dữ kiện trong hồ sơ" in van and "Nhật ký trích thử theo mục" in van
    assert "`dai_dien_nguoi_benh` =" not in van and "Ông/Bà" not in van and "hài lòng" not in van
    assert "## 5. Câu thăm dò người trích" in van and "Anh/Chị hiểu định nghĩa" in van
    assert "mỗi lượt trích × mục một dòng" in van and "20 phút" not in van


def test_cvi_phieu_trich_ghi_thang_phu_hop(tmp_path, capsys):
    d = _de_tai(tmp_path)
    p = _ghi(d / "pha_cong_cu" / "phieu_cvi.csv", "muc,CG01,CG02,CG03\nA1,4,3,4\n")
    _, out, _ = _chay(capsys, ["cvi", str(p)])
    assert "mức PHÙ HỢP 1–4 của định nghĩa vận hành" in out
    _, out, _ = _chay(capsys, ["cvi", str(p), "--loai-cong-cu", "phieu-trich"])
    assert "mức PHÙ HỢP" in out
    p2 = _ghi(tmp_path / "phieu_cvi.csv", "muc,CG01,CG02,CG03\nA1,4,3,4\n")
    assert "PHÙ HỢP" not in _chay(capsys, ["cvi", str(p2)])[1]


def test_cau_truc_cot_hoi_dong_cong_doc_giu_nguyen():
    """hoi_dong_cong._kiem_pha_cong_cu đọc các hằng này — đổi tên/cột là gãy kiểm máy G1-T4."""
    assert P.COT_HOI_DONG == ["ma_chuyen_gia", "nhom", "thuoc_don_vi_nghien_cuu", "km1_khia_canh_thieu",
                              "km2_linh_vuc_thieu", "phan_hoi_chu_nhiem"]
    assert P.COT_NHAT_KY == ["ma_nguoi", "muc", "van_de", "loai_van_de", "de_xuat_sua"]
    assert P.COT_THEO_NGUOI == ["ma_nguoi", "thoi_gian_dien_phut", "noi_dung_con_thieu", "ghi_chu"]
    assert set(P.CAU_HOI_MO_PHIEU_TRICH) == set(P.CAU_HOI_MO)  # cùng tên cột câu hỏi mở
    assert set(P.NGHIA_LOAI_VAN_DE_PHIEU_TRICH) == set(P.LOAI_VAN_DE)


# ── ⑤ A2 của G1: nhãn + chuẩn báo cáo GRRAS ─────────────────────────────────────────────────────────────────────────
DC = """# ĐỀ CƯƠNG
# CHƯƠNG 2. PHƯƠNG PHÁP
## 2.6. Phương pháp nghiên cứu
### 2.6.1. Công cụ và kỹ thuật thu thập số liệu
Hội đồng chuyên gia chấm CVI cho từng định nghĩa vận hành. Trích thử 10 hồ sơ tập ngoài mẫu chính.
Người thứ hai trích lại 10% hồ sơ chọn ngẫu nhiên.
"""
SAP = """# SAP
### §11. Độ tin cậy giữa người trích
Đồng thuận tuyệt đối và kappa trên mẫu trích lại.
"""


def _a2_de_tai(tmp_path: Path, loai: str | None = "phieu_trich") -> Path:
    d = _de_tai(tmp_path, loai)
    _ghi(d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md", DC)
    _ghi(d / f"G4_A5_SAP_FINAL_{STUDY}.md", SAP)
    return d


def test_a2_phieu_trich_dung_grras_khong_cosmin(tmp_path):
    d = _a2_de_tai(tmp_path)
    khoi = G1._specialist_module_section("prom_tool", d, STUDY)
    assert "Kiểm định phiếu trích hồ sơ" in khoi and "GRRAS (Kottner và cs. 2011, PMID 21130355)" in khoi
    assert "COSMIN Reporting Guideline" not in khoi and "Cronbach's α (nội tại" not in khoi
    assert "- Độ giá trị nội dung (hội đồng chuyên gia chấm CVI): đã có — đề cương nộp mục 2.6.1" in khoi
    assert "- Trích thử (thử nghiệm phiếu trên hồ sơ ngoài mẫu chính): đã có — đề cương nộp mục 2.6.1" in khoi
    assert "- Độ tin cậy giữa người trích: đã có — đề cương nộp mục 2.6.1; SAP §11" in khoi
    assert G1.nhan_mo_dun("prom_tool", d) == G1._NHAN_PHIEU_TRICH


def test_a2_phieu_trich_chua_co_de_cuong_van_doi_can(tmp_path):
    d = _de_tai(tmp_path)
    khoi = G1._specialist_module_section("prom_tool", d, STUDY)
    can = [x for x in khoi.splitlines() if x.startswith("- ") and "[CẦN" in x]
    assert "GRRAS" in khoi and len(can) == 3 and "COSMIN Reporting Guideline" not in khoi


def test_a2_khong_khai_loai_giu_cosmin(tmp_path):
    d = _a2_de_tai(tmp_path, loai=None)
    khoi = G1._specialist_module_section("prom_tool", d, STUDY)
    assert "COSMIN Reporting Guideline" in khoi and "GRRAS" not in khoi
    assert G1.nhan_mo_dun("prom_tool", d) == "Kiểm định công cụ đo lường (COSMIN)"


def test_truc_xuyen_cong_dung_cung_bang_phieu_trich(tmp_path):
    d = _a2_de_tai(tmp_path)
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    a2 = d / f"G1_A2_PROTOCOL_DESIGN_{STUDY}.md"
    _ghi(a2, "- Độ giá trị nội dung (content validity): [CẦN hội đồng chuyên gia + hệ số CVI]\n")  # A2 COSMIN cũ
    k = NQ._truc_cong_cu_do_luong(d, STUDY, meta)
    assert k["muc"] == NQ.MUC_CAN_XEM and "phiếu trích" in k["ghi_chu"]
    _ghi(a2, G1._specialist_module_section("prom_tool", d, STUDY))
    k = NQ._truc_cong_cu_do_luong(d, STUDY, meta)
    assert k["muc"] == NQ.MUC_KHOP, k["ghi_chu"]
