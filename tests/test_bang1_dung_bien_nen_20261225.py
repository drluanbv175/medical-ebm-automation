# -*- coding: utf-8 -*-
"""25/12/2026 — Bảng 1 chỉ gồm đặc điểm của người tham gia LÚC VÀO nghiên cứu (STROBE 14a, CONSORT 2025 mục 25).

Đọc Bảng 1 của các bài giả lập như người phản biện: đặc tả không khai biến thì bộ tính lấy mọi cột của tệp, nên bản nộp
in «Đồng ý tham gia 100%», kết cục chính và vị trí gãy xương vào bảng đặc điểm nền; thử nghiệm thí điểm chỉ có một cột
«Toàn bộ»; bài trước–sau hứa so người mất dấu với người đủ hai lần đo mà bảng không có cột nào để so. Dữ liệu dựng tay,
không PII, không mạng."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
pd = pytest.importorskip("pandas")

import bien_the_thiet_ke as BTTK  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

MA_TRAN = [("1", "Huyết áp", "ket_cuc_chinh", "ha_t3", "lien_tuc"), ("1", "Huyết áp", "lan_do", "ha_t1", "lien_tuc"),
           ("1", "Huyết áp", "lan_do", "ha_t2", "lien_tuc"), ("1", "Tin nhắn", "phoi_nhiem", "nhom", "nhi_phan"),
           ("1", "Huyết áp", "dinh_nghia_thay_the", "ha_dat", "lien_tuc"),
           ("1", "Biến cố", "ton_hai", "bien_co", "nhi_phan"), ("1", "Tuổi", "hiep_bien", "tuoi", "lien_tuc"),
           ("1", "Nơi khám", "mo_ta", "noi_kham", "nhi_phan"), ("1", "Tỉnh", "phan_tang", "tinh", "nhi_phan")]
TRUONG = {"ha_t1": ("kham_dau", "Huyết áp"), "dong_y": ("Sàng lọc", "Đồng ý tham gia"),
          "vi_tri_gay": ("theo_doi_12_thang", "Vị trí gãy xương"), "tg": ("theo_doi", "Thời gian theo dõi (tháng)"),
          "bmi": ("kham_dau", "Chỉ số khối cơ thể"), "mot_gia_tri": ("kham_dau", "Quốc tịch"),
          "benh": ("kham_dau", "Bệnh kèm")}


def _de_tai(d: Path, ma_tran=MA_TRAN, them=()) -> Path:
    with (d / MT.TEP_MA_TRAN).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, MT.COT)
        w.writeheader()
        w.writerows([{**dict.fromkeys(MT.COT, ""), **dict(zip(MT.COT_BAT_BUOC, r))} for r in ma_tran])
    with (d / MT.TEP_BO_BIEN).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Variable / Field Name", "Form Name", "Field Type", "Field Label",
                    "Choices, Calculations, OR Slider Labels"])
        w.writerows([[b, phieu, "text", nhan, ""] for b, (phieu, nhan) in TRUONG.items()])
        w.writerows(them)
    return d


# ── cột nào vào bảng ─────────────────────────────────────────────────────────
def test_bo_dung_cot_khong_phai_dac_diem_luc_vao_va_noi_ly_do(tmp_path):
    cot = ["ha_t3", "ha_t1", "ha_t2", "ha_dat", "bien_co", "tuoi", "noi_kham", "tinh", "dong_y", "vi_tri_gay", "tg",
           "bmi", "mot_gia_tri", "benh___1"]
    bo = MT.bien_ngoai_bang1(_de_tai(tmp_path), cot, hang_so=["mot_gia_tri", "noi_kham", "tinh"])
    assert list(bo) == ["ha_t3", "ha_t2", "ha_dat", "bien_co", "dong_y", "vi_tri_gay", "mot_gia_tri"]
    assert "ket_cuc_chinh" in bo["ha_t3"] and bo["ha_t2"] == "lần đo lặp sau lần đo đầu"
    assert bo["ha_dat"] == "định nghĩa thay thế của kết cục «ha_t3»" and "ton_hai" in bo["bien_co"]
    assert "phiếu sàng lọc" in bo["dong_y"] and "phiếu theo dõi/kết cục" in bo["vi_tri_gay"]
    assert bo["mot_gia_tri"] == "chỉ có một giá trị trong quần thể phân tích"


def test_o_chon_nhieu_xet_theo_truong_goc_va_khong_co_ma_tran_thi_khong_doan(tmp_path):
    ma = [*MA_TRAN, ("1", "Loại biến cố", "ton_hai", "loai_bc", "danh_dinh")]
    assert list(MT.bien_ngoai_bang1(_de_tai(tmp_path, ma), ["loai_bc___1", "loai_bc___2", "tuoi"])) == [
        "loai_bc___1", "loai_bc___2"]
    trong = tmp_path / "trong"
    trong.mkdir()
    assert MT.bien_ngoai_bang1(trong, ["ha_t3", "ket_cuc_chinh"], ["ha_t3"]) == {}


def test_so_do_o_moc_theo_doi_dung_de_tinh_ket_cuc_khong_vao_bang(tmp_path):
    """Bài chuỗi ca in «Huyết áp tâm thu tuần 12» ở bảng đặc điểm nền: cột không có ở ma trận, phiếu nhập không nói gì,
    nhưng kết cục được tính từ chính nó. Phải có CẢ công thức lẫn nhãn nói mốc theo dõi thì mới bỏ."""
    ma = [*MA_TRAN, ("1", "HbA1c", "hiep_bien", "hba1c", "lien_tuc")]
    them = [["ha_dat", "phieu", "calc", "Đạt đích ở tuần 12", "if([ha_tho] < 130, 1, 0)"],
            ["bien_co", "phieu", "calc", "Tụt huyết áp", "if([ha_vao] - [ha_cuoi] > 40 and [nv] = '1' and "
                                                         "[hba1c] > 7, 1, 0)"],
            ["ha_tho", "phieu", "text", "Huyết áp tâm thu tuần 12 (mmHg)", ""],
            ["ha_cuoi", "phieu", "text", "Huyết áp tháng thứ 6 (mmHg)", ""],
            ["ha_vao", "phieu", "text", "Huyết áp tâm thu lúc chẩn đoán (mmHg)", ""],
            ["nv", "phieu", "radio", "Nhập viện trong 12 tháng trước", "1, Có | 0, Không"],
            ["hba1c", "phieu", "text", "HbA1c tuần 12 (%)", ""],
            ["can_nang", "phieu", "text", "Cân nặng tuần 12 thai kỳ (kg)", ""]]
    d = _de_tai(tmp_path, ma, them)
    bo = MT.bien_ngoai_bang1(d, [x[0] for x in them[2:]])
    assert bo == {"ha_tho": "số đo ở mốc theo dõi dùng để tính kết cục «ha_dat»",
                  "ha_cuoi": "số đo ở mốc theo dõi dùng để tính kết cục «bien_co»"}
    # công thức nằm ở bảng biến phái sinh thay cho ô calc
    d2 = tmp_path / "phai_sinh"
    d2.mkdir()
    _de_tai(d2, MA_TRAN, [x for x in them if x[0] != "ha_dat"])
    (d2 / MT.TEP_PHAI_SINH).write_text("ten_bien,nhan,bien_nguon\nha_dat,Đạt đích,ha_tho\n", encoding="utf-8",
                                       newline="\n")
    assert "ha_dat" in MT.bien_ngoai_bang1(d2, ["ha_tho"])["ha_tho"]


def test_bien_phan_bo_chi_khi_dung_mot_bien_phoi_nhiem(tmp_path):
    assert MT.bien_phan_bo(_de_tai(tmp_path)) == "nhom"
    assert MT.bien_phan_bo(_de_tai(tmp_path, [*MA_TRAN, ("1", "Thuốc", "phoi_nhiem", "thuoc", "nhi_phan")])) is None
    assert MT.bien_phan_bo(_de_tai(tmp_path, [r for r in MA_TRAN if r[2] != "phoi_nhiem"])) is None


def _df(n=40):
    return pd.DataFrame({"nhom": [i % 2 for i in range(n)], "tuoi": [40.0 + i for i in range(n)],
                         "ha_t3": [130.0 + i % 7 for i in range(n)], "mot_gia_tri": ["Việt Nam"] * n,
                         "tinh": [i % 2 for i in range(n)]})


def test_bo_ngoai_va_nhom_phan_bo_doc_tu_du_lieu(tmp_path):
    d, df = _de_tai(tmp_path), _df()
    giu, bo = RSA.bo_ngoai_bang1(df, ["tuoi", "ha_t3", "mot_gia_tri", "tinh"], d)
    assert giu == ["tuoi", "tinh"] and list(bo) == ["ha_t3", "mot_gia_tri"]
    assert RSA.nhom_phan_bo_bang1(df, d) == "nhom"
    assert RSA.nhom_phan_bo_bang1(df[df["nhom"] == 1], d) is None  # chỉ còn một nhánh thì không chia cột
    assert RSA.nhom_phan_bo_bang1(df.drop(columns="nhom"), d) is None


# ── bảng và tóm tắt ──────────────────────────────────────────────────────────
def test_cot_tong_dem_moi_nguoi_ke_ca_nguoi_chua_xep_nhom():
    df = _df()
    nhan = df["nhom"].map({0: "B", 1: "A"}).where(df.index >= 4)
    t1 = RSA.table1_descriptive(df.assign(_n=nhan), "_n", ["tuoi", "tinh"], kiem_dinh_nen=False, cot_tong="Mọi người",
                                thu_tu=["Mọi người", "B", "A"])
    assert t1["groups"] == ["Mọi người", "B", "A"] and t1["n_per_group"] == {"Mọi người": 40, "B": 18, "A": 18}
    assert t1["cot_tong"] == "Mọi người" and t1["rows"][0]["grp_Mọi người"].startswith("59.50")
    khong = RSA.table1_descriptive(df, "nhom", ["tuoi"])
    assert "cot_tong" not in khong and set(khong["n_per_group"]) == {0, 1}


def test_phep_kiem_khong_bao_gio_xet_cot_tong():
    df = _df()
    df["tuoi"] = df["tuoi"] + 30 * df["nhom"]
    hai = RSA.table1_descriptive(df, "nhom", ["tuoi", "tinh"])
    ba = RSA.table1_descriptive(df, "nhom", ["tuoi", "tinh"], cot_tong="Mọi người")
    assert [r.get("p") for r in ba["rows"]] == [r.get("p") for r in hai["rows"]] and hai["rows"][0]["p"] < 0.001


def test_bien_nhieu_lua_chon_ma_mau_chi_gap_hai_van_ke_du_muc():
    df = pd.DataFrame({"g": ["x"] * 20, "noi": [1] * 5 + [3] * 15})
    [mot] = RSA.table1_descriptive(df, "g", ["noi"])["rows"]
    [du] = RSA.table1_descriptive(df, "g", ["noi"], nhieu_muc={"noi": {}})["rows"]
    assert mot["type"] == "binary" and mot["grp_x"] == "15 (75.0%)"
    assert du["type"] == "categorical" and du["grp_x"] == "1: 5(25%); 3: 15(75%)" and "muc_dem" not in du


def test_tom_tat_va_ban_chu_mang_bien_nhom_cot_tong_va_ly_do_bo():
    t1 = RSA.table1_descriptive(_df(), "nhom", ["tuoi"], kiem_dinh_nen=False, cot_tong="Mọi người")
    t1 |= {"bien_nhom": "nhom", "bo_ngoai": {"ha_t3": "vai «ket_cuc_chinh»"}, "tu_khai": True}
    tom = RSA.bang1_cho_tom_tat(t1)
    assert tom["bien_nhom"] == "nhom" and tom["cot_tong"] == "Mọi người" and tom["tu_khai"] is True
    assert tom["bo_ngoai"] == {"ha_t3": "vai «ket_cuc_chinh»"}
    chu = RSA.format_table1_text(t1)
    assert "ha_t3: vai «ket_cuc_chinh»" in chu and "cần thì khai `vars` ở đặc tả" in chu
    assert "Mọi người (n=40)" in chu and "Nhóm Mọi người" not in chu
    thuong = RSA.bang1_cho_tom_tat(RSA.table1_descriptive(_df(), "nhom", ["tuoi"]))
    assert not {"bien_nhom", "cot_tong", "tu_khai", "bo_ngoai"} & set(thuong)


# ── mô hình chuyên biệt ──────────────────────────────────────────────────────
def test_bai_truoc_sau_co_cot_nguoi_thieu_lan_do_sau():
    df = pd.DataFrame({"truoc": [150.0 + i for i in range(20)], "sau": [140.0 + i for i in range(15)] + [None] * 5,
                       "tuoi": [50 + i for i in range(20)], "co_tai_kham": [1] * 15 + [0] * 5,
                       "noi": [1.0, 2.0] * 7 + [1.0] + [None] * 5})
    ts = {"truoc": "truoc", "sau": "sau"}
    phu = P._nhan_cot_phu_bang1(df, "truoc_sau", ts)
    assert phu[1] == [P.COT_TONG_BANG1, "Đủ hai lần đo", "Thiếu lần đo sau"] and phu[2] == P.KHONG_KIEM_DINH_MAT_DAU
    t1, bo = P._bang1_co_cot_tong(df, ["truoc", "tuoi", "co_tai_kham", "noi"], phu, {})
    assert t1["n_per_group"] == {P.COT_TONG_BANG1: 20, "Đủ hai lần đo": 15, "Thiếu lần đo sau": 5}
    assert bo == {"co_tai_kham": "chỉ nói lại cách chia cột của bảng", "noi": "không có số liệu ở một cột của bảng"}
    assert [r["variable"] for r in t1["rows"]] == ["truoc", "tuoi"]
    assert all("p" not in r and r["test"] == P.KHONG_KIEM_DINH_MAT_DAU for r in t1["rows"])
    df.loc[0, "truoc"] = None
    assert P._nhan_cot_phu_bang1(df, "truoc_sau", ts)[1][2] == "Thiếu ít nhất một lần đo"
    assert P._nhan_cot_phu_bang1(df.dropna(subset=["truoc", "sau"]), "truoc_sau", ts) is None


def test_bai_mot_nhanh_chia_theo_giai_doan_kem_cot_tong():
    df = pd.DataFrame({"gd": [1] * 10 + [2] * 12 + [None] * 2, "tuoi": range(24)})
    phu = P._nhan_cot_phu_bang1(df, "mot_nhanh", {"giai_doan": "gd"})
    assert phu[1] == ["Giai đoạn 1", "Giai đoạn 2", P.COT_TONG_BANG1]
    t1, _bo = P._bang1_co_cot_tong(df, ["tuoi"], phu, {})
    # hai người chưa ghi giai đoạn vẫn nằm ở cột tổng
    assert t1["n_per_group"] == {"Giai đoạn 1": 10, "Giai đoạn 2": 12, P.COT_TONG_BANG1: 24}
    assert P._nhan_cot_phu_bang1(df[df["gd"] == 1], "mot_nhanh", {"giai_doan": "gd"}) is None
    assert P._nhan_cot_phu_bang1(df, "canh_tranh", {"giai_doan": "gd"}) is None


def test_bo_bien_hai_noi_khac_bai_dinh_tinh_va_dac_ta_da_khai(tmp_path, monkeypatch):
    d = _de_tai(tmp_path)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda _s: d)
    with (d / "G5_REDCap_dictionary_ZZ.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Variable / Field Name", "Field Type", "Choices, Calculations, OR Slider Labels"])
        w.writerows([["ma", "checkbox", "1, Chi phí | 2, Khoảng cách"], ["noi", "radio", "1, Nhà | 2, Trạm | 3, Khác"],
                     ["gioi", "radio", "0, Nữ | 1, Nam"]])
    df = pd.DataFrame({"tuoi": [50, 61, 47], "ha_t3": [1.0, 2.0, 3.0], "chu_de": ["Chi phí", "Khoảng cách", "Chi phí"],
                       "ma___1": [1, 0, 1], "ma___2": [0, 1, 0]})
    bo = P._ngoai_bang1("ZZ", df, "dinh_tinh", {"chu_de": "chu_de"}, None)
    assert bo["ma___1"] == bo["ma___2"] == "kết quả mã hoá chủ đề" and "ket_cuc_chinh" in bo["ha_t3"]
    assert "tuoi" not in bo and P._ngoai_bang1("ZZ", df, "gop", {}, None) == {}
    khai = next(loai for loai, ds in P.LOAI_TUY_CHON.items() if "vars" in ds)
    assert P._ngoai_bang1("ZZ", df, khai, {"vars": ["ha_t3"]}, None) == {}  # đặc tả tự khai thì máy không lọc
    assert P._nhan_lua_chon("ZZ") == {"noi": {"1": "Nhà", "2": "Trạm", "3": "Khác"}}
    assert set(P._nhan_lua_chon("ZZ", 2)) == {"noi", "gioi"} and set(P._nhan_lua_chon("ZZ", 2, ("checkbox",))) == {"ma"}


# ── bản thảo ─────────────────────────────────────────────────────────────────
TU_DIEN = [{"variable": "nhom", "label": "Nhóm phân bổ", "choices": "0, Chăm sóc thường quy | 1, Tin nhắn"},
           {"variable": "tuoi", "label": "Tuổi"}]


@pytest.mark.parametrize("tom_tat", [
    {"table1": {"n_per_group": {"0": 30, "1": 30}, "bien_nhom": "nhom"}},  # thử nghiệm thí điểm: chỉ Bảng 1 có nhóm
    {"loai_dac_thu": "canh_tranh", "dac_ta_phan_tich": {"nhom": "nhom"}, "table1": {"n_per_group": {"0": 9, "1": 8}}},
    {"dac_ta_phan_tich": {"group": "nhom"}, "table1": {"n_per_group": {"0.0": 9, "1.0": 8}}}])
def test_cot_bang1_mang_ten_nhom_khong_mang_ma(tom_tat):
    assert list(G7.nhan_nhom_bang1(tom_tat, TU_DIEN).values()) == ["Chăm sóc thường quy", "Tin nhắn"]


def test_o_chon_nhieu_in_nhan_khong_in_ten_may():
    nhan = {"benh": {"nhan": "Bệnh kèm", "ma": {"1": "Tăng huyết áp", "2": "Suy thận"}}}
    assert G7._ten_bien_doc_duoc("benh___1", nhan) == "Bệnh kèm: Tăng huyết áp"
    assert G7._ten_bien_doc_duoc("benh___2=1", nhan) == "Bệnh kèm: Suy thận"
    assert G7._ten_bien_doc_duoc("benh___2=0", nhan) == "Bệnh kèm: không chọn Suy thận"
    assert G7._ten_bien_doc_duoc("benh___9", nhan) is None


def test_chu_giai_khong_lap_ten_khi_hang_da_mang_nhan():
    co = G7.chu_giai_bang1_g6(TU_DIEN, ["tuoi", "benh___1"], da_gan_nhan={"tuoi", "benh"})
    assert "Chú giải Bảng 1" not in co and "trung bình ± độ lệch chuẩn" in co
    assert "`tuoi` = Tuổi" in G7.chu_giai_bang1_g6(TU_DIEN, ["tuoi", "la"], da_gan_nhan={"tuoi"})


# ── hàng đo sau khi vào nghiên cứu ───────────────────────────────────────────
@pytest.mark.parametrize("nhan, sau", [
    ("Thời gian theo dõi (tháng)", True), ("Lý do kết thúc theo dõi", True), ("Tình trạng theo dõi", True),
    ("Số tháng được cấp PPI sau mốc 0 (mô tả)", True), ("Số tháng có thuốc PPI tính từ mốc 0", True),
    ("Đo lại huyết áp ở tháng 6", True), ("Follow-up time (months)", True),
    ("Tuổi tại ngày bắt đầu theo dõi (năm)", False), ("Số tháng dùng PPI trước ngày bắt đầu theo dõi", False),
    ("Huyết áp lúc vào — tháng 0, trước ngẫu nhiên hoá (mmHg)", False), ("Số lần khám trong 12 tháng trước", False),
    ("Thời gian theo dõi bệnh trước khi vào nghiên cứu (năm)", False)])
def test_nhan_biet_bien_do_sau_khi_vao(nhan, sau):
    assert MT.nhan_do_sau_khi_vao([nhan]) == ([nhan] if sau else [])


def test_chu_thich_neu_hang_do_sau_khi_vao():
    """Bảng mang tên «Đặc điểm nền» mà 10 trong 59 bài có hàng đo sau khi vào; đề tài khai «mô tả» nên bảng giữ."""
    nhan = {"tuoi": {"nhan": "Tuổi (năm)"}, "tg": {"nhan": "Thời gian theo dõi (tháng)"},
            "ly_do": {"nhan": "Lý do kết thúc theo dõi"}}
    bien = ["tuoi", "tg", "ly_do___1", "ly_do___2"]
    khoi = G7.chu_giai_bang1_de_tai_g7({"bien_bang1": bien}, TU_DIEN, nhan, "cohort").split("\n")
    assert khoi[0].startswith("*Số ở mỗi hàng"), "chú thích đứng liền các chú thích khác của bảng"
    assert khoi[1] == ("*Hàng «Thời gian theo dõi (tháng)», «Lý do kết thúc theo dõi»: đo sau khi vào nghiên cứu, "
                       "không phải đặc điểm nền.*  ")
    assert "đo sau khi vào" not in G7.chu_giai_bang1_de_tai_g7({"bien_bang1": ["tuoi"]}, TU_DIEN, nhan, "cohort")
    # nghiên cứu cắt ngang: «thời gian theo dõi bệnh» là đặc điểm lúc vào
    assert "đo sau khi vào" not in G7.chu_giai_bang1_de_tai_g7({"bien_bang1": bien}, TU_DIEN, nhan, "cross_sectional")


# ── khung bảng của kế hoạch phân tích ────────────────────────────────────────
@pytest.mark.parametrize("ma, cot, noi_thieu", [
    ("before_after", "| Toàn bộ người tham gia | Đủ hai lần đo | Thiếu lần đo sau |", True),
    ("single_arm", "| Giai đoạn 1 | Giai đoạn 2 | Toàn bộ người tham gia |", True),
    ("self_controlled_case_series", "| Toàn bộ ca |", True), ("n_of_1", "| Toàn bộ người tham gia |", True),
    ("interrupted_time_series", "| Trước can thiệp | Sau can thiệp |", False),
    ("crossover", "| Trình tự 1 | Trình tự 2 |", False)])
def test_bien_the_co_khung_bang1_dung_cot_cua_thiet_ke(ma, cot, noi_thieu):
    """SAP §11 của sáu thiết kế này từng in khung hai cột «Nhóm phơi nhiễm | Nhóm chứng» của mã chuỗi."""
    gia = BTTK.BIEN_THE[ma]["sap_g4"]["bang_gia"]
    chu = "\n".join(gia["ghep_cap"] if isinstance(gia, dict) else gia)
    b1 = chu[chu.index("Bảng 1 —"):chu.index("Bảng 2 —")]
    assert cot in b1 and "Không có cột p" in b1 and "Số thiếu" not in b1 and "Nhóm chứng" not in b1
    assert ("ghi ở chú thích bảng" in b1) is noi_thieu


def test_ke_hoach_phan_tich_in_khung_bang1_cua_bien_the():
    """Khung khai trong sổ biến thể phải IN ra kế hoạch phân tích; không nối dây thì §11 lại là khung hai cột của mã
    chuỗi và thống kê viên duyệt nhầm khuôn bảng."""
    def _bang_1(meta):
        sap = G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-25",
                          hon_hop=meta)
        s = sap[sap.index("### §11 DUMMY TABLES"):]
        return s[s.index("Bảng 1"):s.index("Bảng 2")]

    g1 = {"design": "cohort", BTTK.KHOA_G1: {"ma": "self_controlled_case_series"}}
    b1 = _bang_1({"gate_params": {"G1": g1}})
    assert "| Toàn bộ ca |" in b1 and "Nhóm chứng" not in b1
    assert "| Toàn bộ ca |" not in _bang_1({"gate_params": {"G1": {"design": "cohort"}}})


def test_truoc_sau_hai_mau_doc_lap_thi_khung_so_hai_thoi_ky():
    chu = "\n".join(BTTK.BIEN_THE["before_after"]["sap_g4"]["bang_gia"]["khong_ghep_cap"])
    b1 = chu[chu.index("Bảng 1 —"):chu.index("Bảng 2 —")]
    assert "| Thời kỳ trước | Thời kỳ sau |" in b1 and "Thiếu lần đo sau" not in b1  # cột p bỏ từ 26/12/2026


# ── quá ba phần tư số người cùng một giá trị (26/12/2026) ─────────────────────
def test_o_toan_so_0_ke_them_so_nguoi_co_gia_tri_khac():
    """Bài bệnh–chứng in «0 [0–0]» ở cả hai cột cho số ngày dùng thuốc: không biết nhóm nào dùng nhiều hơn."""
    ngay = [0] * 34 + [1, 3, 5, 7, 14, 30] + [0] * 38 + [2, 9]
    tuoi = [60 + i % 23 + (i % 7) ** 2 for i in range(80)]
    df = pd.DataFrame({"nhom": [0] * 40 + [1] * 40, "ngay": ngay, "tuoi": tuoi})
    ngay_, tuoi = RSA.table1_descriptive(df, "nhom", ["ngay", "tuoi"])["rows"]
    assert ngay_["grp_0"] == "0.00 [0.00–0.00]; khác 0: 6 (15.0%)"
    assert ngay_["grp_1"] == "0.00 [0.00–0.00]; khác 0: 2 (5.0%)"
    assert "khác" not in tuoi["grp_0"] + tuoi["grp_1"]
    # một nhóm có khoảng tứ phân vị khác 0 thì hai trung vị đã so được
    df.loc[df["nhom"] == 1, "ngay"] = [i % 20 for i in range(40)]
    assert "khác" not in "".join(str(v) for v in RSA.table1_descriptive(df, "nhom", ["ngay"])["rows"][0].values())
    # mọi người cùng một giá trị thì không có gì để kể thêm
    nho = pd.DataFrame({"nhom": [0, 0, 0, 0, 1, 1, 1, 1], "thang": [12] * 8})
    assert RSA.table1_descriptive(nho, "nhom", ["thang"])["rows"][0]["grp_0"] == "12.00 [12.00–12.00]"
