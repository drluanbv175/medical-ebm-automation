"""K14 mở rộng (13/12/2026): số mục tiêu, độ dài đặt vấn đề và số trang của đề cương nộp BVQY175.

Bác sĩ gửi lại «Hướng dẫn viết đăng ký và báo cáo đề tài KH&CN cấp bệnh viện» (hd-dang-ky-bao-cao-dtbv…); đối chiếu
thấy ba yêu cầu chưa có phép đo: mục I.5 «tối đa 2 mục tiêu», mục II «Số trang tối thiểu 25 trang, tối đa 30-35 trang»,
mục II.5 đặt vấn đề «tối đa là 2 trang». Đề cương tổng hợp ngay trong test (không đọc exports thật).
"""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import kiem_de_cuong_nop_hoi_dong as K  # noqa: E402

RONG = K.KY_TU_MOI_TRANG_RONG
CHAT = K.KY_TU_MOI_TRANG_CHAT


def _dong(so_muc_tieu: int = 2, dvd: int = 2000, chuong: int = 16000, phu_luc: int = 0) -> list[str]:
    """Đề cương khuôn tối giản: mỗi phần là một dòng chữ «x» dài đúng số ký tự yêu cầu. Mặc định ĐẠT cả trần lẫn sàn
    theo hiệu chuẩn Word thật 13/12/2026 (thân 50.000 ký tự ≈ 31 trang rộng tay; cả quyển ≈ 26 trang chặt) — mặc định
    cũ 3 × 20.000 chỉ «đạt» theo hằng 2.500 ký tự/trang đã đo là sai."""
    d = ["**BỆNH VIỆN QUÂN Y 175**", "", "# ĐẶT VẤN ĐỀ", "x" * dvd, "", "## MỤC TIÊU NGHIÊN CỨU", ""]
    d += [f"{i}. ***Mục tiêu {i}***" for i in range(1, so_muc_tieu + 1)]
    d += ["", "# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", "x" * chuong,
          "", "# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", "x" * chuong,
          "", "# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN", "x" * chuong,
          "", "# TÀI LIỆU THAM KHẢO", "", "1. Tác giả A. Tên bài. Tạp chí. 2024;1(1):1-2.",
          "", "# PHỤ LỤC A. PHIẾU THU THẬP", "x" * max(phu_luc, 1)]
    return d


def _md(dong: list[str]) -> str:
    return "\n".join(dong) + "\n"


def _than(dong: list[str]) -> list[str]:
    i = dong.index("# ĐẶT VẤN ĐỀ")
    j = dong.index("# TÀI LIỆU THAM KHẢO")
    return dong[i:j]


def _dem_tang(dong: list[str], muc_tieu_ky_tu: int, vi_tri: str = "# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU",
              doan=_than) -> list[str]:
    """Chỉnh dòng chữ ngay sau đề mục `vi_tri` để số ký tự của đoạn `doan` đúng bằng `muc_tieu_ky_tu`."""
    k = dong.index(vi_tri) + 1
    hien = K._so_ky_tu(doan(dong))
    dong = list(dong)
    dong[k] = "x" * (len(dong[k]) + muc_tieu_ky_tu - hien)
    assert K._so_ky_tu(doan(dong)) == muc_tieu_ky_tu
    return dong


def _loi(dong: list[str]) -> list[str]:
    return K.loi_k14_do_dai(_md(dong))


def test_so_ky_tu_bo_dau_dinh_dang_va_gop_khoang_trang():
    assert K._so_ky_tu(["# **Tên**", "| a | b |", "|---|---|", "", "x   y"]) == len("Tên a b x y")


def test_de_cuong_cau_truc_cu_bo_qua():
    md = "# 1. ĐẶT VẤN ĐỀ\nngắn\n## MỤC TIÊU\n1. ***a***\n2. ***b***\n3. ***c***\n"
    assert K.loi_k14_do_dai(md) == []


def test_de_cuong_dung_huong_dan_khong_loi():
    assert _loi(_dong()) == []


def test_qua_hai_muc_tieu_bi_bat():
    loi = _loi(_dong(so_muc_tieu=3))
    assert len(loi) == 1 and "3 mục tiêu" in loi[0] and "G0" in loi[0]


def test_hai_muc_tieu_khong_bi_bat():
    assert not any("mục tiêu" in x for x in _loi(_dong(so_muc_tieu=2)))


def test_than_de_cuong_dung_tran_35_trang_khong_loi_vuot_mot_ky_tu_thi_loi():
    dung_tran = _dem_tang(_dong(), 35 * RONG)
    assert _loi(dung_tran) == []
    vuot = _dem_tang(_dong(), 35 * RONG + 1)
    loi = _loi(vuot)
    assert len(loi) == 1 and "thân bản Word nộp" in loi[0] and "tối đa 30–35 trang" in loi[0]


def test_than_khong_tinh_tai_lieu_tham_khao_va_phu_luc():
    dong = _dem_tang(_dong(phu_luc=60000), 35 * RONG)
    assert _loi(dong) == []


def test_dat_van_de_dung_hai_trang_khong_loi_vuot_thi_loi():
    def dvd(d):
        i = d.index("# ĐẶT VẤN ĐỀ")
        j = d.index("# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU")
        return d[i + 1:j]
    dung = _dem_tang(_dong(), 2 * RONG, vi_tri="# ĐẶT VẤN ĐỀ", doan=dvd)
    assert _loi(dung) == []
    vuot = _dem_tang(_dong(), 2 * RONG + 1, vi_tri="# ĐẶT VẤN ĐỀ", doan=dvd)
    loi = _loi(vuot)
    assert len(loi) == 1 and "đặt vấn đề" in loi[0] and "tối đa 2 trang" in loi[0]


def test_ca_quyen_duoi_25_trang_bi_bat_dung_san_thi_khong():
    def ca(d):
        return d
    dung_san = _dem_tang(_dong(chuong=12000), 25 * CHAT, doan=ca)
    assert _loi(dung_san) == []
    thieu = _dem_tang(_dong(chuong=12000), 25 * CHAT - 1, doan=ca)
    loi = _loi(thieu)
    assert len(loi) == 1 and "tối thiểu 25 trang" in loi[0]


def test_hang_so_theo_huong_dan():
    hang_so = (K.SO_MUC_TIEU_TOI_DA, K.SO_TRANG_TOI_THIEU, K.SO_TRANG_TOI_DA, K.SO_TRANG_DAT_VAN_DE_TOI_DA)
    assert hang_so == (2, 25, 35, 2)
    # Times New Roman 14, giãn 1,5, lề 3,5/2/3/3 cm ≈ 1.900–2.000 ký tự văn xuôi/trang: sàn đo bằng hằng số chặt,
    # trần bằng hằng số rộng tay — chỉ báo khi chắc chắn; đổi hằng số là đổi phép đo, phải sửa test có chủ đích.
    assert (CHAT, RONG) == (1900, 1600)  # 13/12/2026 hiệu chuẩn trên Word thật (test_dan_trang_ban_nop_20261213)


def test_kiem_goi_luat_do_dai_tren_dong_thi_hanh():
    dong_thi_hanh = [d.strip() for d in inspect.getsource(K.kiem).splitlines() if not d.strip().startswith("#")]
    assert "qd_k14 = cho_qua_muc_tieu(out_dir, study)" in dong_thi_hanh
    assert "qd_dvd = cho_qua_dat_van_de(out_dir, study)" in dong_thi_hanh
    goi = 'loi.extend(loi_k14_do_dai(md, _bam(qd_k14, "bam_muc_tieu"), _bam(qd_dvd, "bam_dat_van_de")))'
    assert goi in dong_thi_hanh


# ── Cho qua luật số mục tiêu (TQ-03, bác sĩ 13/12/2026 «TQ-01 Giữ 3 mục tiêu. K14 sẽ đỏ, nên cần quyết định cho qua
#    (TQ-03)») — quyết định gắn băm bộ mục tiêu, đọc từ vết kiểm toán QMS của đề tài, fail-closed. ──

MA_DT = "de-tai-thu-k14"


def _de_cuong(tmp_path: Path, so_muc_tieu: int = 3, sua_muc_tieu: str = "", dvd: int = 2000) -> tuple:
    out_dir = tmp_path / "exports" / MA_DT
    out_dir.mkdir(parents=True, exist_ok=True)
    dong = _dong(so_muc_tieu, dvd=dvd, chuong=40000)
    if sua_muc_tieu:
        k = dong.index("1. ***Mục tiêu 1***")
        dong[k] = f"1. ***{sua_muc_tieu}***"
    md = _md(dong)
    (out_dir / K.TEN.format(study=MA_DT)).with_suffix(".md").write_text(md, encoding="utf-8", newline="\n")
    return out_dir, md


def test_cho_qua_dung_bam_chi_mien_luat_muc_tieu():
    md = _md(_dong(3, chuong=40000))
    loi = K.loi_k14_do_dai(md, K.bam_muc_tieu(md))
    assert not any(d.startswith("K14 có ") for d in loi)
    assert any("thân bản Word nộp" in d for d in loi)  # trần số trang KHÔNG được miễn theo
    assert any(d.startswith("K14 có 3 mục tiêu") for d in K.loi_k14_do_dai(md, None))


def test_cho_qua_het_hieu_luc_khi_bo_muc_tieu_doi():
    bam_cu = K.bam_muc_tieu(_md(_dong(3, chuong=40000)))
    dong = _dong(3, chuong=40000)
    dong[dong.index("2. ***Mục tiêu 2***")] = "2. ***Mục tiêu 2 đã viết lại***"
    assert any(d.startswith("K14 có 3 mục tiêu") for d in K.loi_k14_do_dai(_md(dong), bam_cu))


def test_ghi_va_doc_cho_qua_qua_vet_kiem_toan(tmp_path):
    out_dir, md = _de_cuong(tmp_path)
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is None
    sk = K.ghi_cho_qua_muc_tieu(out_dir, MA_DT, "bac-si-thu", "Giữ 3 mục tiêu; cho qua K14 (TQ-03)")
    assert sk["loai"] == "QUYET_DINH_BAC_SI" and sk["doi_tuong"] == "G10"
    assert sk["chi_tiet"]["tieu_chi"] == "K14-SO-MUC-TIEU" and sk["chi_tiet"]["so_muc_tieu"] == 3
    doc = K.cho_qua_muc_tieu(out_dir, MA_DT)
    assert doc is not None and doc["ly_do"] == "Giữ 3 mục tiêu; cho qua K14 (TQ-03)"
    bam = doc["chi_tiet"]["bam_muc_tieu"]
    assert bam == K.bam_muc_tieu(md)
    assert not any(d.startswith("K14 có ") for d in K.loi_k14_do_dai(md, bam))


def test_ghi_cho_qua_tu_choi_khi_luat_khong_do_hoac_thieu_loi(tmp_path):
    out_dir, _md2 = _de_cuong(tmp_path, so_muc_tieu=2)
    with pytest.raises(ValueError, match="không đỏ"):
        K.ghi_cho_qua_muc_tieu(out_dir, MA_DT, "bac-si-thu", "cho qua")
    out_dir3, _md3 = _de_cuong(tmp_path / "ba", so_muc_tieu=3)
    with pytest.raises(ValueError, match="NGUYÊN VĂN"):
        K.ghi_cho_qua_muc_tieu(out_dir3, MA_DT, "bac-si-thu", "   ")
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is None


def test_doc_bo_qua_quyet_dinh_khac_tieu_chi_hoac_khac_loai(tmp_path):
    import qms_chung as Q
    import vet_kiem_toan as V

    out_dir, md = _de_cuong(tmp_path)
    qd = Q.thu_muc_qms(MA_DT, out_dir.parent.parent)
    bam = K.bam_muc_tieu(md)
    V.ghi_su_kien(qd, "QUYET_DINH_BAC_SI", "G10", {"vai": "bac_si", "ma": "bac-si-thu"}, "cho qua tiêu chí khác",
                  {"quyet_dinh": "cho_qua_tieu_chi", "tieu_chi": "K99-KHAC", "bam_muc_tieu": bam})
    V.ghi_su_kien(qd, "QUYET_DINH_BAC_SI", "G10", {"vai": "bac_si", "ma": "bac-si-thu"}, "cho qua cả cổng",
                  {"quyet_dinh": "cho_qua", "tieu_chi": "K14-SO-MUC-TIEU", "bam_muc_tieu": bam})
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is None


def test_doc_fail_closed_khi_chuoi_vet_kiem_toan_gay(tmp_path):
    import qms_chung as Q
    import vet_kiem_toan as V

    out_dir, _md1 = _de_cuong(tmp_path)
    K.ghi_cho_qua_muc_tieu(out_dir, MA_DT, "bac-si-thu", "Giữ 3 mục tiêu")
    tep = V.tep_so(Q.thu_muc_qms(MA_DT, out_dir.parent.parent))
    tep.write_text(tep.read_text(encoding="utf-8").replace("Giữ 3 mục tiêu", "Giữ 4 mục tiêu"), encoding="utf-8",
                   newline="\n")
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is None


def test_lenh_ghi_cho_qua(tmp_path, monkeypatch, capsys):
    _de_cuong(tmp_path)
    monkeypatch.setattr(K, "BASE", tmp_path)
    assert K.main(["--study", MA_DT, "--cho-qua-muc-tieu", "--ma", "bac-si-thu", "--loi", "Giữ 3 mục tiêu"]) == 0
    assert "TQ-03" in capsys.readouterr().out
    assert K.cho_qua_muc_tieu(tmp_path / "exports" / MA_DT, MA_DT) is not None
    assert K.main(["--study", MA_DT, "--cho-qua-muc-tieu", "--ma", "bac-si-thu", "--loi", ""]) == 2


# ── Cho qua luật độ dài đặt vấn đề (TQ-03, 14/12/2026): nguồn chữ là ô G1/G0 đã khoá của bác sĩ — máy không rút gọn
#    thay; quyết định gắn băm ĐÚNG đoạn đặt vấn đề, chữ đổi ⇒ hết hiệu lực; đọc từ vết kiểm toán QMS, fail-closed. ──

def _dvd_dai(so_muc_tieu: int = 2) -> str:
    return _md(_dong(so_muc_tieu, dvd=5000))


def test_cho_qua_dvd_dung_bam_chi_mien_luat_dat_van_de():
    md = _dvd_dai(3)
    assert any(d.startswith("K14 đặt vấn đề") for d in K.loi_k14_do_dai(md))
    loi = K.loi_k14_do_dai(md, None, K.bam_dat_van_de(md))
    assert not any(d.startswith("K14 đặt vấn đề") for d in loi)
    assert any(d.startswith("K14 có 3 mục tiêu") for d in loi)  # luật số mục tiêu KHÔNG được miễn theo
    assert "--cho-qua-dat-van-de" in next(d for d in K.loi_k14_do_dai(md) if d.startswith("K14 đặt vấn đề"))


def test_cho_qua_dvd_het_hieu_luc_khi_chu_doi():
    md = _dvd_dai()
    bam_cu = K.bam_dat_van_de(md)
    md2 = md.replace("x" * 5000, "x" * 4999 + "y", 1)
    assert md2 != md and K.bam_dat_van_de(md2) != bam_cu
    assert any(d.startswith("K14 đặt vấn đề") for d in K.loi_k14_do_dai(md2, None, bam_cu))
    # sửa dòng CUỐI đoạn (mục tiêu) cũng làm hết hiệu lực — băm phủ cả đoạn, không chỉ dòng đầu
    md3 = md.replace("2. ***Mục tiêu 2***", "2. ***Mục tiêu 2 sửa***", 1)
    assert any(d.startswith("K14 đặt vấn đề") for d in K.loi_k14_do_dai(md3, None, bam_cu))


def test_ghi_va_doc_cho_qua_dvd_qua_vet_kiem_toan(tmp_path):
    out_dir, md = _de_cuong(tmp_path, so_muc_tieu=2, dvd=5000)
    assert K.cho_qua_dat_van_de(out_dir, MA_DT) is None
    sk = K.ghi_cho_qua_dat_van_de(out_dir, MA_DT, "bac-si-thu", "TQ-03 đặt vấn đề duyệt A")
    assert sk["loai"] == "QUYET_DINH_BAC_SI" and sk["doi_tuong"] == "G10"
    assert sk["chi_tiet"]["tieu_chi"] == "K14-DO-DAI-DAT-VAN-DE" and sk["chi_tiet"]["trang_uoc"] > 2
    doc = K.cho_qua_dat_van_de(out_dir, MA_DT)
    assert doc is not None and doc["ly_do"] == "TQ-03 đặt vấn đề duyệt A"
    assert doc["chi_tiet"]["bam_dat_van_de"] == K.bam_dat_van_de(md)
    assert not any(d.startswith("K14 đặt vấn đề") for d in K.loi_k14_do_dai(md, None, K._bam(doc, "bam_dat_van_de")))
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is None  # hai tiêu chí không lẫn nhau


def test_doc_cho_qua_dvd_khong_nhan_quyet_dinh_so_muc_tieu(tmp_path):
    out_dir, _md = _de_cuong(tmp_path, so_muc_tieu=3, dvd=5000)
    K.ghi_cho_qua_muc_tieu(out_dir, MA_DT, "bac-si-thu", "Giữ 3 mục tiêu")
    assert K.cho_qua_muc_tieu(out_dir, MA_DT) is not None
    assert K.cho_qua_dat_van_de(out_dir, MA_DT) is None


def test_ghi_cho_qua_dvd_tu_choi_khi_luat_khong_do_hoac_thieu_loi(tmp_path):
    out_dir, _md = _de_cuong(tmp_path, so_muc_tieu=2, dvd=2000)
    with pytest.raises(ValueError, match="không đỏ"):
        K.ghi_cho_qua_dat_van_de(out_dir, MA_DT, "bac-si-thu", "cho qua")
    out_dir2, _md2 = _de_cuong(tmp_path / "dai", so_muc_tieu=2, dvd=5000)
    with pytest.raises(ValueError, match="NGUYÊN VĂN"):
        K.ghi_cho_qua_dat_van_de(out_dir2, MA_DT, "bac-si-thu", "   ")
    assert K.cho_qua_dat_van_de(out_dir, MA_DT) is None and K.cho_qua_dat_van_de(out_dir2, MA_DT) is None


def test_lenh_ghi_cho_qua_dvd(tmp_path, monkeypatch, capsys):
    _de_cuong(tmp_path, so_muc_tieu=2, dvd=5000)
    monkeypatch.setattr(K, "BASE", tmp_path)
    assert K.main(["--study", MA_DT, "--cho-qua-dat-van-de", "--ma", "bac-si-thu", "--loi", "duyệt A"]) == 0
    assert "độ dài đặt vấn đề (TQ-03)" in capsys.readouterr().out
    assert K.cho_qua_dat_van_de(tmp_path / "exports" / MA_DT, MA_DT) is not None
    assert K.main(["--study", MA_DT, "--cho-qua-dat-van-de", "--ma", "bac-si-thu", "--loi", ""]) == 2
