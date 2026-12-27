"""Bài sống còn có giả định nguy cơ tỷ lệ bị bác bỏ (27/12/2026, đọc bài diễn tập thử nghiệm «thời gian đến biến cố»).

Đây là đề tài đầu tiên chạy trọn vòng mà phép kiểm Schoenfeld bác bỏ giả định, nên khối «HR theo thời điểm, RMST» lần
đầu được đọc trong một bài. Bài in «RMST tới τ = 12,0 (mặc định: min theo nhóm …): hiệu 1 − 0 = 0,94», mốc «2.65
(0,25)», cận «−15,9–< 0,1», «hiệu chỉnh theo … giới: Nữ», HR không nói nhóm nào so với nhóm nào, và Tóm tắt không có số
người có biến cố. Mọi số dưới đây tự đặt."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import cong_song as CS  # noqa: E402
import quet_dien_sai_kieu as QDS  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402

XU_LY = {
    "mo_hinh": "hiệu chỉnh", "schoenfeld_p_nhom": 0.0312,
    "tt": {"bien_nhom": "nhom", "tuong_tac_log_t": {"he_so": 0.214, "p": 0.1875},
           "HR_theo_thoi_diem": [{"phan_vi": 0.25, "t": 2.65, "HR": 0.612, "CI_95": [0.41, 0.913]},
                                 {"phan_vi": 0.5, "t": 4.7, "HR": 0.701, "CI_95": [0.52, 0.946]}]},
    "rmst": {"tau": 12.0, "nguon_tau": "mặc định: min theo nhóm của thời gian theo dõi lớn nhất (quy tắc survRM2)",
             "nhom": {"0": {"rmst": 8.505814}, "1": {"rmst": 9.446883}}, "so_sanh": "1 − 0",
             "hieu": {"uoc_luong": 0.9411, "CI_95": [-0.316, 1.5662], "p": 0.0032},
             "ty_so": {"uoc_luong": 1.111, "CI_95": [1.035, 1.191]}}}
TOM_TAT = {
    "dac_ta_phan_tich": {"group": "nhom", "so_muc_nhom": 2, "covariates": ["tuoi", "gioi"],
                         "hiep_bien_phan_loai": {"gioi": {"tham_chieu": "1", "muc": ["2"], "ten": ["gioi_2"]}}},
    "survival": {"n": 200, "n_events": 90, "time_col": "thang", "crude": {"HR": 0.7, "CI_95": [0.5, 0.98], "p": 0.038},
                 "adjusted": {"HR": 0.71, "CI_95": [0.51, 0.99], "p": 0.043},
                 "adjusted_covariates": ["tuoi", "gioi_2"], "xu_ly_ph": XU_LY},
    "kaplan_meier": {"groups": {"0": {"n": 101, "n_events": 52, "median_survival": 10.5},
                                "1": {"n": 99, "n_events": 38, "median_survival": None}},
                     "nguy_co_tich_luy": {"moc": 12, "cot_thoi_gian": "thang", "quy_tac": "mốc cuối",
                                          "groups": {"0": {"nguy_co": 0.515, "CI_95": [0.42, 0.61]},
                                                     "1": {"nguy_co": 0.384, "CI_95": [0.29, 0.49]}},
                                          "hieu": {"uoc_luong": -0.0795, "CI_95": [-0.15925, 0.00027]}}}}
NHAN = {"thang": {"nhan": "Thời gian đến ngừng thuốc (tháng)"}, "nhom": {"nhan": "Nhóm phân bổ"},
        "tuoi": {"nhan": "Tuổi (năm)"}, "gioi": {"nhan": "Giới"}, "gioi_2": {"nhan": "Giới: Nữ"}}
NHOM = {"0": "chứng", "1": "tin nhắn"}
CHINH = G7.NHAN_UOC_LUONG_CHINH


def _sach(dong) -> str:
    """Các dòng của bản làm việc ⇒ chữ của bản gửi tạp chí."""
    sach = (BN._lam_sach_dong(d, NHAN, NHOM) for d in G7.hien_so_g6(list(dong)))
    return "\n".join(x for x in sach if x is not None)


def test_khoi_nguy_co_khong_ty_le_doc_duoc():
    khoi = G7._khoi_xu_ly_ph_g7(XU_LY, "", "thang")
    assert G7.kiem_so_trich_g6("\n".join(khoi), json.dumps(XU_LY)) == [], "chỉ chép số của G6"
    van = _sach(khoi)
    assert "bị bác bỏ (phần dư Schoenfeld, mô hình hiệu chỉnh, p = 0,0312), nên theo SAP" in van
    assert "| Thời điểm (tháng) | Phần biến cố đã xảy ra | HR | 95% CI |" in van
    assert "| 2,65 | 25% | 0,612 |" in van and "| 4,70 | 50% | 0,701 |" in van
    assert "*HR theo từng thời điểm*" in van, "bảng có tên thì bản nộp mới đánh số và bỏ được bảng trùng"
    assert ("RMST tới mốc 12 tháng (mốc dài nhất mà cả hai nhóm còn người được theo dõi; chưa hiệu chỉnh hiệp biến)"
            in van)
    assert "nhóm chứng: 8,51 tháng; nhóm tin nhắn: 9,45 tháng" in van
    assert "hiệu số nhóm tin nhắn trừ nhóm chứng = 0,94 tháng (95% CI -0,32 đến 1,57; p = 0,0032)" in van
    assert not any(x in van for x in ("τ", "survRM2", "1 − 0", "2.65", "⟦"))


def test_moc_dinh_truoc_va_moc_nguyen():
    xl = copy.deepcopy(XU_LY)
    xl["rmst"].update(tau=9.5, nguon_tau="đặc tả (SAP định trước)")
    for h, t in zip(xl["tt"]["HR_theo_thoi_diem"], (30.0, 90)):
        h["t"] = t
    van = _sach(G7._khoi_xu_ly_ph_g7(xl, "", "thang"))
    assert "RMST tới mốc 9,50 tháng (mốc định trước trong SAP; chưa hiệu chỉnh hiệp biến)" in van
    assert "| 30 | 25% |" in van and "| 90 | 50% |" in van, "thời gian đo bằng số nguyên thì không thêm chữ số lẻ"


def test_khoi_xu_ly_thieu_so_khong_vo():
    xl = {"mo_hinh": "thô", "tt": {"error": "suy biến"}, "rmst": {"tau": None, "hieu": {"uoc_luong": 0.5}}}
    van = "\n".join(G7._khoi_xu_ly_ph_g7(xl, ""))
    assert "mô hình thô), nên theo SAP" in van and "[CẦN THỐNG KÊ VIÊN — G6 báo lỗi: suy biến]" in van
    assert "hiệu số  = 0.5⟦2⟧" in van and "[CẦN KẾT QUẢ THẬT" in van, "thiếu số thì để ô chờ, không bịa và không dừng"


@pytest.mark.parametrize("so, in_ra", [
    ("0.00027", "0,03"), ("-0.0004", "-0,04"), ("0.0000149", "0,001"), ("0.0", "0,0"), ("-0.07949", "-7,9"),
    ("0.0795", "8,0"), ("0.0735", "7,4"), ("-0.0525", "-5,3"), ("-0.15925", "-15,9")])
def test_chenh_lech_khong_in_thanh_khong(so, in_ra):
    """Cận 0,027 điểm phần trăm từng in «< 0,1»; làm tròn nửa lên trên số nguyên văn, không trên số nhị phân."""
    assert G7.hien_so_g6(f"{so}⟦h⟧") == in_ra


def test_hieu_so_nguy_co_co_can_gan_khong():
    van = _sach(G7._khoi_kaplan_meier_g6(TOM_TAT["kaplan_meier"]))
    assert "(tin nhắn so với chứng) là -8,0 điểm phần trăm (95% CI -15,9 đến 0,03)" in van and "<" not in van
    assert "| Trung vị thời gian tới biến cố (tháng) |" in van and "sống còn" not in van
    assert G7.kiem_so_trich_g6("là -0.0795⟦h⟧ điểm", json.dumps(TOM_TAT)) == []


def test_cox_neu_ten_hai_nhom():
    van = _sach(G7._khoi_cox_g6(TOM_TAT["survival"], CHINH[0], xu_ly_ph=False, tt=TOM_TAT))
    assert "Cox thô (nhóm tin nhắn so với nhóm chứng): HR = 0,7" in van
    assert "Cox hiệu chỉnh theo các hiệp biến tuổi, giới (nhóm tin nhắn so với nhóm chứng) — " + CHINH[0] in van
    assert "Nữ" not in van


def test_moi_cho_in_cox_deu_neu_hai_nhom_va_don_vi():
    """Cox là ước lượng chính, và Cox ca đầy đủ đứng làm độ nhạy khi gán đa trị là phân tích chính."""
    chinh = _sach(G7._khoi_uoc_luong_g6(TOM_TAT, "G6_analysis_summary.json", "G6", chinh="cox", nhan=CHINH))
    mi = {"model": "cox_mi", "n_imputations": 20, "n_missing_rows": 12, "n_total": 200, "n_events": 90, "n": 200,
          "results": [{"variable": "nhom", "HR_adj": 0.72, "CI_95": [0.52, 0.99], "p": 0.044}]}
    khoi, ca_du = G7._khoi_theo_vai_g6({**TOM_TAT, "multiple_imputation": mi}, "G6_analysis_summary.json", "G6", "mi",
                                       {"time": "thang", "event": "bien_co"}, CHINH)
    khoi, ca_du = _sach(khoi), _sach(ca_du)
    assert all("các hiệp biến tuổi, giới (nhóm tin nhắn so với nhóm chứng)" in x for x in (chinh, ca_du))
    assert all("| Thời điểm (tháng) |" in x and "trừ nhóm chứng = 0,94 tháng" in x for x in (chinh, khoi))


@pytest.mark.parametrize("doi", [{"so_muc_nhom": 40}, {"don_vi_phoi_nhiem": 10}, {"so_muc_nhom": None}])
def test_khong_phai_hai_nhom_thi_khong_doan(doi):
    tt = copy.deepcopy(TOM_TAT)
    tt["dac_ta_phan_tich"].update(doi)
    assert G7._cap_hai_nhom_g7(tt) is None and "so với" not in "\n".join(G7._khoi_cox_g6(tt["survival"], tt=tt))
    assert G7._hai_nhom_song_con_g7(tt) == ""


def test_ba_nhom_va_dau_vao_hong():
    tt = copy.deepcopy(TOM_TAT)
    tt["kaplan_meier"]["groups"]["2"] = {"n": 5, "n_events": 1}
    assert G7._cap_hai_nhom_g7(tt) is None
    for hong in (None, {}, {"kaplan_meier": {"groups": []}}, {"kaplan_meier": None}):
        assert G7._cap_hai_nhom_g7(hong) is None and G7._hai_nhom_song_con_g7(hong) == ""
    assert G7._hiep_bien_goc_g7(["tuoi", "gioi_2"], None) == ["tuoi", "gioi_2"]
    assert G7._hiep_bien_goc_g7(None, TOM_TAT) == []


def test_hiep_bien_nhieu_cot_chi_bao_ke_mot_lan():
    tt = {"dac_ta_phan_tich": {"hiep_bien_phan_loai": {"hoc_van": {"ten": ["hoc_van_2", "hoc_van_3"]}}}}
    assert G7._hiep_bien_goc_g7(["hoc_van_2", "tuoi", "hoc_van_3"], tt) == ["hoc_van", "tuoi"]


# ───────────────────────────── Tóm tắt ─────────────────────────────
def _ket_qua(tt: dict) -> dict:
    """Kết quả dựng đúng đường của máy: tóm tắt G6, tự kiểm số, rồi đổi dấu in. Phép thử không đổi dấu in hộ: bản đầu tự
    gọi `hien_so_g6` nên vẫn xanh trong khi bài diễn tập in «0.49479⟦%⟧» ở Tóm tắt."""
    tt = {"n_total": 200, "missing_data": {"n_total": 200, "n_complete_cases": 200, "pct_complete": 100.0}, **tt}
    return G7.dung_ket_qua_tu_g6({"hop_le": True, "tom_tat": tt, "nguon": "G6_analysis_summary.json",
                                  "van_ban": json.dumps(tt)}, None, {"time": "thang", "event": "bien_co"})


def _tom_tat(tt: dict) -> str:
    kq = _ket_qua(tt)
    assert kq["da_dung"], kq.get("ly_do")
    cau = G7.ket_qua_tom_tat_g7(kq)
    assert QDS.quet(cau) == [], "câu Tóm tắt không còn dấu máy, số chưa làm tròn, dấu chấm thập phân"
    return BN._lam_sach_dong(cau, NHAN, NHOM)


def test_cau_hai_nhom_cung_qua_tu_kiem_so(monkeypatch):
    monkeypatch.setattr(G7, "_hai_nhom_song_con_g7", lambda tt: "Số người có biến cố — nhóm `0`: 77/101")
    kq = _ket_qua(TOM_TAT)
    assert not kq["da_dung"] and "77" in kq["ly_do"], "số không có trong G6 thì bỏ bản nháp"


def test_tom_tat_co_so_nguoi_co_bien_co_cua_tung_nhom():
    van = _tom_tat(TOM_TAT)
    assert van.startswith("Số người có biến cố — nhóm chứng: 52/101 (nguy cơ tích luỹ tới mốc 12 tháng: 51,5%); nhóm "
                          "tin nhắn: 38/99 (38,4%). Cox hiệu chỉnh")
    assert "RMST" not in van, "câu RMST cũng mang hai nhóm nhưng không phải kết quả của kết cục chính"


@pytest.mark.parametrize("sua", [
    lambda tt: tt["kaplan_meier"]["groups"]["1"].pop("n_events"),
    lambda tt: tt.update(loai_dac_thu="canh_tranh"),
    lambda tt: tt.pop("survival")])
def test_thieu_so_hoac_thiet_ke_khac_thi_khong_ghep(sua):
    tt = copy.deepcopy(TOM_TAT)
    sua(tt)
    assert G7._hai_nhom_song_con_g7(tt) == ""


def test_khong_co_nguy_co_tich_luy_thi_chi_dem_nguoi():
    tt = copy.deepcopy(TOM_TAT)
    tt["kaplan_meier"].pop("nguy_co_tich_luy")
    assert G7._hai_nhom_song_con_g7(tt) == "Số người có biến cố — nhóm `0`: 52/101; nhóm `1`: 38/99"


# ───────────────────────────── kết cục phụ nhị phân, tên phân tích, tên hình ─────────────────────────────
OR_THO = "Ước lượng thô (nhóm tin nhắn so với nhóm chứng): OR = 1,75 (KTC 95% 1,25–2,45)"
RD_THO = "Hiệu số nguy cơ thô (nhóm tin nhắn − nhóm chứng): RD = 0,135 (KTC 95% 0,055–0,214)"


@pytest.mark.parametrize("dau_bang, con_or", [
    ("| Biến | RR hiệu chỉnh | KTC 95% | p |", False), ("| Biến | PR hiệu chỉnh | 95% CI | p |", False),
    ("| Biến | OR hiệu chỉnh | KTC 95% | p |", True), ("| Biến | β | KTC 95% | p |", True)])
def test_or_tho_xet_theo_tung_phan_tich(dau_bang, con_or):
    """SAP hứa RR cho kết cục phụ thì OR 1,75 không đứng cạnh RR 1,36; khối khác của bài không bị ảnh hưởng."""
    khoi = ["**Tỷ lệ đạt đích** (n = 630)", "Nhóm chứng: 94/276; nhóm tin nhắn: 143/301.", OR_THO, RD_THO, dau_bang]
    ra = BN._gon_so_sanh_tho([*khoi, "**Kết cục khác** (n = 630)", OR_THO], False)
    assert (OR_THO in ra[:5]) is con_or and RD_THO in ra and ra[-1] == OR_THO


@pytest.mark.parametrize("dong, sach", [
    ("tỷ lệ kiểm soát tại tháng 12, biến `kiem_soat`", "tỷ lệ kiểm soát tại tháng 12"),
    ("tỷ lệ kiểm soát tại tháng 12, biến `kiem_soat` (RR = 1,20)", "tỷ lệ kiểm soát tại tháng 12 (RR = 1,20)"),
    ("Hai chỉ số — biến `a_1`, `b_2`; thăm dò", "Hai chỉ số; thăm dò"),
    ("theo trình tự (biến `nhom`), cùng mô hình", "theo trình tự (biến nhóm phân bổ), cùng mô hình"),
    ("hai nhóm, biến `nhom` có hai mức", "hai nhóm, biến nhóm phân bổ có hai mức")])
def test_ten_ket_cuc_khong_mang_ten_cot(dong, sach):
    """Đặc tả viết «…, biến `ten_cot`» để trỏ tới dữ liệu; đổi mã sang nhãn thì tên kết cục đứng hai lần."""
    assert BN._lam_sach_dong(dong, NHAN, NHOM) == sach


def test_tieu_de_phan_tich_khong_mang_ten_cot():
    de = "**`KP_1`** (SAP §2) — Tỷ lệ kiểm soát tại tháng 12, biến `kiem_soat` — _Phân tích thăm dò: p chưa hiệu chỉnh_"
    ra = BN._lam_sach_dong(f"{de} — `G6_KP_1_analysis_summary.json` (N = 90)", NHAN, NHOM)
    assert "Tỷ lệ kiểm soát tại tháng 12" in ra and "biến" not in ra and "thăm dò" in ra
    assert BN.ten_phan_tich_gon("Tỷ lệ kiểm soát tại tháng 12, biến `kiem_soat`") == "Tỷ lệ kiểm soát tại tháng 12"


@pytest.mark.parametrize("ten, ra", [
    ("Tỷ lệ người đạt huyết áp dưới 140 mmHg tại tháng 6 — Tỷ lệ đạt huyết áp tháng 6 dưới 140 mmHg theo nhóm",
     "Tỷ lệ đạt huyết áp tháng 6 dưới 140 mmHg theo nhóm"),
    ("Tỷ lệ đạt huyết áp dưới 130 mmHg tháng 6 — Tỷ lệ đạt huyết áp tháng 6 dưới 140 mmHg theo nhóm", None),
    ("So sánh thô hai nhóm — Phân bố huyết áp tháng 6 theo nhóm", None),
    ("Phân tích theo đề cương của huyết áp tháng 6 — Phân bố huyết áp tháng 6 theo nhóm", None)])
def test_ten_hinh_khong_noi_hai_lan(ten, ra):
    """Vế sau nói lại đủ vế trước thì giữ vế sau; khác một con số hoặc vế trước có ý riêng thì giữ nguyên."""
    assert BH.ten_hinh(ten) == (ra or ten)


# ───────────────────────────── cỡ mẫu, can thiệp, chữ viết tắt ─────────────────────────────
@pytest.mark.parametrize("nguon, gia_tri, cau", [
    ("PMID: 18480115 (Vrijens 2008) — Khoảng một nửa ngừng thuốc; tính chung hai nhóm là 44%.", 0.44,
     " Tỷ lệ biến cố trong thời gian theo dõi lấy theo PMID: 18480115: khoảng một nửa ngừng thuốc; tính chung hai nhóm "
     "là 44%."),
    ("PMID: 18480115", 0.445, " Tỷ lệ biến cố trong thời gian theo dõi (44,5%) lấy theo PMID: 18480115."),
    ("Giả định 10% có biến cố", 0.1, " Tỷ lệ biến cố trong thời gian theo dõi là giả định: 10% có biến cố."),
    ("Giả định theo ý kiến khoa", 0.1, " Tỷ lệ biến cố trong thời gian theo dõi (10%) là giả định: theo ý kiến khoa."),
    ("Giả định 8.5% có biến cố", 0.085, " Tỷ lệ biến cố trong thời gian theo dõi là giả định: 8.5% có biến cố."),
    ("Giả định theo ý kiến khoa", None, " Tỷ lệ biến cố trong thời gian theo dõi là giả định: theo ý kiến khoa."),
])
def test_co_mau_neu_ty_le_bien_co(tmp_path, nguon, gia_tri, cau):
    """Công thức Schoenfeld in số biến cố và số người; tỷ lệ nối hai số ấy phải có trong bài kèm cơ sở."""
    g3 = {"p_event_source": nguon, **({"p_event": gia_tri} if gia_tri else {})}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": g3}}), encoding="utf-8", newline="\n")
    CS.xoa_dem()
    assert G7.co_so_gia_dinh_co_mau_g7(tmp_path, {"effect_type": "HR", "chia_nhom": {"kieu": "deu"}}, "rct") == cau


def test_can_thiep_cua_thu_nghiem_noi_cach_xep_nhom():
    hang = {"bien": "nhom", "khai_niem": "nhóm nhận tin nhắn", "cong_cu": "danh sách ngẫu nhiên"}
    assert G7._dong_phoi_nhiem_g7([hang, dict(hang)], "rct") == (
        "- `nhom` — nhóm nhận tin nhắn, xếp theo danh sách ngẫu nhiên"), "hai hàng của một biến chỉ in một lần"
    assert G7._dong_phoi_nhiem_g7([hang], "cohort") == "- `nhom` — nhóm nhận tin nhắn (nguồn: danh sách ngẫu nhiên)"


@pytest.mark.parametrize("dong, sach", [
    ("- `nhom` — nhóm nhận tin nhắn, xếp theo danh sách", "- Nhóm nhận tin nhắn, xếp theo danh sách"),
    ("- `tuoi` — (năm) tính từ ngày sinh", "- (năm) tính từ ngày sinh"),
    ("- p tương tác = 0,17.", "- p tương tác = 0,17."),   # không có tên biến đứng trước: ký hiệu thống kê giữ nguyên
])
def test_bo_ten_bien_dau_gach_dong_thi_viet_hoa_chu_dau(dong, sach):
    """28/12/2026: 17 trong 61 bài có gạch đầu dòng mở bằng chữ thường, vì bản gửi bỏ tên biến đứng trước."""
    assert BN._lam_sach_dong(dong, NHAN, NHOM) == sach


@pytest.mark.parametrize("dong, sach", [
    ("Theo giới: p tương tác = 0,171.  Chưa thấy khác.  ", "Theo giới: p tương tác = 0,171. Chưa thấy khác.  "),
    ("| Nam |  12 |", "| Nam |  12 |"),   # hàng của bảng giữ nguyên; hai dấu cách cuối dòng là dấu xuống dòng
])
def test_hai_dau_cach_giua_cau_con_mot(dong, sach):
    assert BN._lam_sach_dong(dong, NHAN, NHOM) == sach


def test_rmst_duoc_giai_nghia():
    assert "thời gian trung bình chưa có biến cố" in VT.tu_dien("Bài báo RMST tới 12 tháng.")["RMST"]
