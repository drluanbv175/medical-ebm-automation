# -*- coding: utf-8 -*-
"""25/12/2026 — lời khai, trích dẫn và phép so sánh phân nhóm của bản thảo phải khớp với điều đã làm.

Đọc sáu bài giả lập rút ngẫu nhiên như người phản biện, rồi quét lại cả 59 bài: 30 bài vừa khai «không có thay đổi
nào so với đề cương» vừa bỏ kết cục phụ đã hứa; hai bài tổng quan được chấm «đã báo cáo» trích dẫn nghiên cứu trong khi
ghi «chưa có thông tin»; bài giai thừa bỏ im phép so sánh của yếu tố B, in tên biến trong máy và bảy câu đứt giữa chữ.
Dữ liệu dựng tay, không PII. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)]

import ban_nop_g7 as BN  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_bien_the_kho as GLK  # noqa: E402
import gia_lap_chan_thuc as GLC  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hoi_dong_cong as HDC  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KC  # noqa: E402
import rob_me as ROBME  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
from test_ban_nop_g7_20261223 import MA, VAN, out  # noqa: E402,F401 — đồ gá dùng chung
from test_k18_prisma_2020_20261122 import _G1_TQ, _de_tai  # noqa: E402 — đồ gá dùng chung

PHU = "Tuân thủ dùng thuốc tại tháng 6"
SAP2 = [f"- **Kết cục phụ 1:** {PHU}. KHÔNG phân tích trong đề tài này: Phiếu không hỏi tuân thủ"]
KHONG_DOI = "Không có thay đổi nào so với đề cương đã duyệt"


# ───────────────────────── lời khai «không thay đổi» và kết cục phụ bị bỏ ─────────────────────────
@pytest.fixture()
def bo_phu(tmp_path, monkeypatch):
    monkeypatch.setattr(HD, "doc", lambda *_a: ({"noi_dung": {"muc": {"2": {"dong": SAP2}}}}, []))
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: {"phu_khong_phan_tich": [(PHU, "Phiếu không hỏi tuân thủ")]})
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G7": {"protocol_changes_statement": KHONG_DOI}}}), encoding="utf-8", newline="\n")
    return tmp_path


@pytest.mark.parametrize("thiet_ke", ["rct", "cohort", "sr_ma"])
def test_cau_khai_thay_doi_neu_ket_cuc_phu_da_bo_va_qua_cong(bo_phu, thiet_ke):
    pp = "\n".join(G7.khoi_consort_bo_sung_g7(bo_phu, "X", thiet_ke)["phuong_phap"])
    assert f"Không phân tích 1 kết cục phụ đã nêu trong đề cương ({PHU})" in pp
    assert "Ngoài điểm này, không có thay đổi nào so với đề cương đã duyệt." in pp
    assert G7Q.doi_chieu_ket_cuc_phu_bo(bo_phu, pp)["status"] == "PASS"


def test_khong_bo_ket_cuc_nao_thi_loi_khai_giu_nguyen(bo_phu, monkeypatch):
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: {})
    pp = "\n".join(G7.khoi_consort_bo_sung_g7(bo_phu, "X", "rct")["phuong_phap"])
    assert f"{KHONG_DOI}." in pp and "Ngoài điểm này" not in pp
    assert G7.cau_bo_ket_cuc_phu_g7({"phu_khong_phan_tich": [(PHU, "x")]}, "qualitative") == ""


@pytest.mark.parametrize("cau, trang_thai", [
    (f"{KHONG_DOI}.", "BLOCK"),
    ("Không có bất kỳ thay đổi nào so với đề cương.", "BLOCK"),
    (f"Không phân tích 1 kết cục phụ ({PHU}). Ngoài điểm này, không có thay đổi nào so với đề cương đã duyệt.", "PASS"),
])
def test_cong_g7_chan_loi_khai_sai(bo_phu, cau, trang_thai):
    van = f"Kết cục phụ không được phân tích: {PHU} (phiếu không hỏi).\n\n{cau}\n"
    kq = G7Q.doi_chieu_ket_cuc_phu_bo(bo_phu, van)
    assert kq["status"] == trang_thai, kq
    assert trang_thai != "BLOCK" or PHU in kq["evidence"]


# ───────────────────────── trích dẫn từng nghiên cứu, từng nguồn ─────────────────────────
VAO = "*Trích dẫn từng nghiên cứu được đưa vào:* "


def _khop(van: str) -> bool:
    return KC._tim(TB.TRICH_DAN_NC_VAO, list(enumerate(van.splitlines(), 1))) is not None


@pytest.mark.parametrize("van, dat", [
    (VAO + "TN01 (PMID 11111111); TN02 (PMID 22222222).", True),
    (VAO + "TV001 (NCT99990001, 2019).", True),
    ("Đặc điểm của 12 nghiên cứu được đưa vào [4–15] ở Bảng 1.", True),
    ("| Nghiên cứu | Năm |\n|---|---|\n| Nguyen et al. 2019 | 2019 |", True),
    (VAO + "chưa có thông tin.", False),
    ("Khoảng tin cậy Hartung–Knapp (PMID 28748567) dùng cho mọi phép gộp.", False),
    ("*Trích dẫn các báo cáo bị loại ở bước đánh giá toàn văn:* BC01 (PMID 33333333) bị loại vì sai quần thể.", False),
    ("Trong các báo cáo đưa vào đánh giá toàn văn, 4 báo cáo bị loại (PMID 33333333).", False),
    ("| Báo cáo bị loại | Lý do |\n|---|---|\n| Báo cáo bị loại [7] | sai quần thể |", False),
])
def test_trich_dan_phai_la_cua_nghien_cuu_duoc_dua_vao(van, dat):
    assert _khop(van) is dat


def test_hai_chuan_tong_quan_doi_chinh_trich_dan():
    for chuan, thiet_ke, bien_the, ma, ten in (
            ("PRISMA 2020", "sr_ma", None, "17", "trích dẫn từng nghiên cứu được đưa vào"),
            ("PRISMA-ScR 2018", "sr_ma", "tong_quan_pham_vi", "18", "trích dẫn từng nguồn được đưa vào")):
        muc = next(m for m in TB.danh_sach_muc_ban_thao(chuan, thiet_ke, bien_the) if m.ma == ma)
        yt = [y for y in muc.yeu_to if y.ten == ten]
        assert len(yt) == 1 and yt[0].mau == TB.TRICH_DAN_NC_VAO, (chuan, [y.ten for y in muc.yeu_to])


def _khoa(d: Path, hang: list) -> None:
    p = d / "khoa.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hang[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(hang)
    (d / "DATA_LOCK_manifest.json").write_text(json.dumps(
        {"locked_dataset_path": "khoa.csv", "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}),
        encoding="utf-8", newline="\n")


def test_tong_quan_pham_vi_chep_trich_dan_tu_bo_du_lieu_da_khoa(tmp_path):
    _khoa(tmp_path, [{"study_id": "NG01", "pmid": "11111111"}, {"study_id": "NG02", "pmid": "PMID 22222222"}])
    van = G7._trich_dan_nc_tong_quan_g7(tmp_path, True)
    assert van.startswith("*Trích dẫn từng nguồn được đưa vào:* NG01 (PMID 11111111); NG02 (PMID 22222222).")
    assert _khop(van)
    # tổng quan có gộp đọc bảng trích xuất cấp nghiên cứu, không lấy bộ dữ liệu còn lẫn bản ghi bị loại
    assert "[CẦN" in G7._trich_dan_nc_tong_quan_g7(tmp_path)


def test_thieu_trich_dan_cua_mot_nguon_thi_de_o_cho(tmp_path):
    _khoa(tmp_path, [{"study_id": "NG01", "trich_dan": "A và cộng sự, 2020"}, {"study_id": "NG02", "trich_dan": ""}])
    van = G7._trich_dan_nc_tong_quan_g7(tmp_path, True)
    assert "[CẦN" in van and "bảng lập bản đồ đã khoá" in van


def test_danh_sach_nguon_bi_loai_khop_hop_cua_tong_quan_pham_vi(tmp_path):
    (tmp_path / G7.TEP_LOAI_TOAN_VAN_TQ).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / G7.TEP_LOAI_TOAN_VAN_TQ).write_text(
        "bao_cao,trich_dan,nhom_ly_do,ly_do\nBC01,PMID 33333333,Sai khái niệm,Không nói về kết cục\n",
        encoding="utf-8", newline="\n")
    (tmp_path / "SO_DO_LUONG_X.csv").write_text("buoc,so_luong,ly_do\nNguồn bị loại,4,Sai khái niệm: 4\n",
                                                encoding="utf-8", newline="\n")
    van = G7._bao_cao_loai_tong_quan_g7(tmp_path)
    assert "BC01 (PMID 33333333) bị loại vì sai khái niệm" in van and "[CẦN" not in van


@pytest.mark.parametrize("cot, gia_tri, can", [
    (None, (), "thiếu cột trích dẫn"), ("pmid", ("11111111", ""), "có dòng trống trích dẫn (cột pmid)"),
    ("doi", ("10.1/a", "10.1/b"), ""), ("trich_dan", ("A 2019", "B 2020"), "")])
def test_bang_trich_xuat_phai_co_cot_trich_dan(tmp_path, cot, gia_tri, can):
    p = tmp_path / HDC.TEP_TRICH_XUAT_SR
    p.parent.mkdir(parents=True)
    dau = ["study", "year", "TE", "seTE", *([cot] if cot else [])]
    dong = [["A", 2019, -0.2, 0.1], ["B", 2020, -0.1, 0.1]]
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(dau)
        w.writerows([*d, *([gia_tri[i]] if cot else [])] for i, d in enumerate(dong))
    loi = HDC._kiem_bang_trich_xuat(tmp_path, "X")
    assert (any(can in x for x in loi) if can else loi == []), loi


def test_hai_kich_ban_tong_quan_co_trich_dan_va_khong_dem_no_o_bang_1():
    assert "ma_dang_ky" in GLC.HINH_MAU_TONG_QUAN
    assert "trich_dan" in RSA._COT_DINH_DANH_BANG1 and "ma_dang_ky" in RSA._COT_DINH_DANH_BANG1
    assert '("trich_dan", "text"' in Path(GLK.__file__).read_text(encoding="utf-8")
    nguon = GL._sinh_pham_vi(GLK.kich_ban_kho()["tong_quan_pham_vi"]["bien_the"]["pham_vi"])
    assert len({r["trich_dan"] for r in nguon}) == len(nguon)
    assert all(str(r["nam_cong_bo"]) in r["trich_dan"] for r in nguon)


# ───────────────────────── câu chữ của bài tổng quan ─────────────────────────
def test_phuong_phap_neu_cong_cu_rob_me(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, _G1_TQ)
    cum = "đánh giá bằng công cụ ROB-ME 2023 cho từng phép gộp"
    assert cum not in "\n".join(G7._khoi_tong_quan_g7(d, "X", []))
    monkeypatch.setattr(ROBME, "ap_dung", lambda *_a: True)
    monkeypatch.setattr(ROBME, "dong_ban_thao", lambda *_a: ["Phép gộp chính: nguy cơ thấp."])
    assert cum in "\n".join(G7._khoi_tong_quan_g7(d, "X", []))


@pytest.mark.parametrize("hk, thuong, cum", [
    ([0.67247, 0.81623], [0.67227, 0.81647], "không rộng hơn khoảng"),
    ([0.68, 0.81], [0.66, 0.83], "hẹp hơn khoảng")])
def test_cau_hartung_knapp_theo_dung_so_in_ra(hk, thuong, cum):
    van = G7._cau_hk_hep_hon({"ci_95": hk, "ci_95_thuong": thuong})
    assert cum in van and ("hẹp hơn" in van) is (cum == "hẹp hơn khoảng")


# ───────────────────────── số người thiếu dữ liệu ngoài Bảng 1 ─────────────────────────
def _tt(**doi) -> dict:
    return {"dac_ta_phan_tich": {"outcome": "kiem_soat", "group": "nhom", "covariates": ["tuoi"]},
            "missing_data": {"variables_with_missing": {"kiem_soat": {"n_missing": 60}, "tuoi": {"n_missing": 3},
                                                        "ghi_chu": {"n_missing": 9}}},
            "table1": {"rows": [{"variable": "tuoi", "n_thieu": 3}]}, **doi}


def test_ke_so_nguoi_thieu_cua_bien_ngoai_bang_1():
    van = "".join(G7._dong_thieu_ngoai_bang_1(_tt()))
    assert "`kiem_soat` (60 người)" in van and "tuoi" not in van and "ghi_chu" not in van
    assert G7._dong_thieu_ngoai_bang_1(_tt(do_lap={"a": 1})) == []
    assert G7._dong_thieu_ngoai_bang_1(_tt(loai_dac_thu="sccs")) == []


def test_ke_ca_bien_cua_ty_le_chinh_khi_chi_co_mot_mau_so():
    tt = _tt(dac_ta_phan_tich={}, ty_le=[{"cot": "kiem_soat", "n": 540}])
    assert "`kiem_soat` (60 người)" in "".join(G7._dong_thieu_ngoai_bang_1(tt))
    tt["ty_le"].append({"cot": "tuoi", "n": 597})  # mỗi tỷ lệ một mẫu số: bảng tỷ lệ đã in số người có dữ liệu
    assert G7._dong_thieu_ngoai_bang_1(tt) == []


# ───────────────────────── so sánh phân nhóm của thử nghiệm giai thừa ─────────────────────────
def _gt(ma: str, a: float, b: float) -> dict:
    kq = {"hieu_a": a, "ci_a": [a - 3, a + 3], "p_a": 0.05, "hieu_b": b, "ci_b": [b - 3, b + 3], "p_b": 0.1}
    return {"id": ma, "vai": "chinh" if ma == "CHINH" else "nhom_con", "trang_thai": "DA_CHAY",
            "uoc_luong": {"n_total": 400 if ma == "CHINH" else 200, "giai_thua": kq}}


def test_ca_hai_yeu_to_deu_duoc_so_giua_cac_phan_nhom():
    ts = {"outcome": "y", "loai_dac_thu": "giai_thua"}
    ds = [{"id": "CHINH", "vai": "chinh", "tham_so": ts},
          *({"id": f"NC_{g}", "vai": "nhom_con", "mo_ta": f"Nhóm nhỏ tiền định: {g}",
             "tham_so": {**ts, "loc": f"gioi == {g}"}} for g in (1, 2))]
    k = SPN.khoi(SPN.CACH_SO_SANH, ds, [_gt("CHINH", -3, -2), _gt("NC_1", -4, -2), _gt("NC_2", -1, -2.5)])
    assert k["khong_so"] == [] and len(k["so_sanh"]) == 2, k
    assert ["yếu tố A" in s["mo_hinh"] for s in k["so_sanh"]] == [True, False]
    assert [round(s["uoc_luong"], 2) for s in k["so_sanh"]] == [3.0, -0.5]
    assert "yếu tố B" in k["so_sanh"][1]["mo_hinh"]


# ───────────────────────── câu chữ của bản nộp ─────────────────────────
def test_cau_dai_khong_bi_cat_va_ten_cot_duoc_boc_de_doi_nhan():
    dai = "Lưu ý: " + "phân tích này giả định hai yếu tố không tương tác, " * 12 + "đọc kèm hiệu ứng trong từng tầng"
    assert len(dai) > 600 and G7._loi_van(dai) == dai
    assert G7._ds_bien(["tuoi", "gioi"]).count("`") == 4
    # G6 đã ghi tên cột trong nháy ngược; G7 không đoán lại, nên cột `can` không làm hỏng chữ «can thiệp»
    kq = {"phuong_phap": "Hồi quy ở nhóm can thiệp, hiệu chỉnh `can`, `gioi`", "cot": {"hiep_bien": ["can", "gioi"]}}
    assert G7._phuong_phap_g6(kq) == "hồi quy ở nhóm can thiệp, hiệu chỉnh `can`, `gioi`"


def test_chu_hoa_nhan_manh_ha_ca_cum():
    goc = "Phân tích GIAI THỪA định trước cho CẢ HAI loại; hiệu ứng TRUNG BÌNH, phân tích BỔ SUNG; MI và HA giữ nguyên"
    can = "Phân tích giai thừa định trước cho cả hai loại; hiệu ứng trung bình, phân tích bổ sung; MI và HA giữ nguyên"
    assert G7.ha_chu_nhan_manh_g7(goc) == can
    assert SDC._ha_hoa_nhan_manh(goc) == can


def test_luoi_chan_bat_ten_bien_may_va_cau_cut(tmp_path, monkeypatch):
    nhan = {"gioi": "Giới tính", "tuoi": "Tuổi", "ha_nen": "Huyết áp", "corticoid": "Dùng corticoid",
            "than": "Bệnh thận mạn", "khoa": "Khoa điều trị"}
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda *_a: {k: {"nhan": v} for k, v in nhan.items()})
    ma = BN._ten_bien_may(tmp_path, "X")
    assert sorted(ma) == ["gioi", "ha_nen", "tuoi"]
    van = ("Mô hình hiệu chỉnh gioi, tuoi.\nNgười dùng corticoid ở khoa khám bệnh.\n"
           "Lưu ý: ước lượng chính là hiệu ứng của A theo tỷ lệ người nh…\n| 3 | sốt, ho, đau đầu… |\n")
    assert BN.chu_cua_he_con_lai(van, ma) == [van.splitlines()[0], van.splitlines()[2]]


def test_cong_soi_ten_bien_may_cua_chinh_de_tai(out, monkeypatch):  # noqa: F811
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda *_a: {"chieu_cao": {"nhan": "Chiều cao"}})
    p = out / f"G7_A8_MANUSCRIPT_{MA}.md"
    assert BN.chu_cua_he_ban_nop(out, MA) == []
    p.write_text(VAN.replace("## III.", "Hiệu chỉnh thêm chieu_cao.\n\n## III.", 1), encoding="utf-8", newline="\n")
    assert any("chieu_cao" in d for d in BN.chu_cua_he_ban_nop(out, MA))
