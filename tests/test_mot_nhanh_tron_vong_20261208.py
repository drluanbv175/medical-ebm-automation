"""Kịch bản trọn vòng THỬ NGHIỆM MỘT NHÁNH hai giai đoạn Simon (08/12/2026 — biến thể single_arm).

Vì sao có tệp này: bác sĩ (07/12/2026) — «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung thực và đừng
để quên sau đó xây đi xây lại hệ thống mất thời gian». Việc 3 của bản đối chiếu yêu cầu hoàn thiện: 7/17 biến thể chưa
có kịch bản trọn vòng G0 → G10; single_arm là biến thể đầu tiên được đưa lên CI (`thuan_tap_mot_nhanh`, id_test
`cohort_mot_nhanh`, ma trận `gia-lap-16.yml`). Mỗi khiếm khuyết lượt trọn vòng bắt được có một chốt ở đây:

* Đề cương nộp (lượt 3): biến thể một nhánh rơi vào khuôn thuần tập — in «Nhóm phơi nhiễm / Nhóm không phơi nhiễm:
  Không có nhóm chứng» và bỏ trống TREND 2004 mục 4 (chi tiết can thiệp) và mục 9 (làm mù) ⇒ dùng khối can thiệp MỘT
  NHÓM như trước–sau (điều kiện so sánh là ngưỡng p0 định trước).
* TREND 2004 mục 8 (biện pháp giảm sai lệch do không ngẫu nhiên hoá): sổ biến thể không có mục nào cho câu này ⇒ thêm
  mục khai `giam_sai_lech` (lời chủ nhiệm ở G1; chưa khai ⇒ G1 chặn, SAP §18 thiếu dòng).
* Dữ liệu mô phỏng: mất dấu tính là không đáp ứng (quy ước ITT của thiết kế Simon); đáp ứng khớp trị số tháng 6; áp
  đúng quy tắc dừng sau giai đoạn 1.
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_mot_nhanh"]
MN = KB["bien_the"]["mot_nhanh"]
G1 = KB["pi"]["G1"]
G1_G6 = KB["ho_so_tron_vong"]["g6"]
P = BTK.MOT_NHANH


def _sinh(n: int = P["n"], hat: int = 20261208, mn: dict = MN) -> list:
    rows = [{"record_id": f"R{i + 1:04d}", mn["ngay_vao"]: f"2027-04-{(i % 28) + 1:02d}"} for i in range(n)]
    TV._sinh_mot_nhanh(rows, mn, random.Random(hat))
    return rows


# ── đăng ký trên CI và bộ kiểm 16
def test_kich_ban_dang_ky_tren_ci_va_bo_kiem():
    assert KB["id_test"] == "cohort_mot_nhanh" and KB["thiet_ke"] == "cohort"
    assert K16.KICH_BAN["cohort_mot_nhanh"] == "thuan_tap_mot_nhanh"
    wf = (ROOT / ".github" / "workflows" / "gia-lap-16.yml").read_text(encoding="utf-8")
    assert 'node: "test_gia_lap_bien_the_kho[cohort_mot_nhanh]"' in wf and "kb: cohort_mot_nhanh" in wf


def test_khoi_bien_the_khai_du_moi_muc_cua_so():
    assert G1["bien_the_thiet_ke"]["ma"] == "single_arm"
    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": G1["bien_the_thiet_ke"]}}}
    assert BTTK.kiem(meta, "cohort") == []


def test_so_bien_the_mot_nhanh_doi_muc_giam_sai_lech():
    """TREND 2004 mục 8 — thiếu lời chủ nhiệm về biện pháp giảm sai lệch thì G1 chặn, không để đề cương trống câu."""
    k = dict(G1["bien_the_thiet_ke"])
    k.pop("giam_sai_lech")
    loi = BTTK.kiem({"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k}}}, "cohort")
    assert any("giam_sai_lech" in x for x in loi)


def test_kich_ban_khai_trend_4_9_va_8_bang_noi_dung_that():
    for k in ("intervention_provider", "intervention_delivery", "intervention_setting",
              "intervention_dose_adherence", "blinding"):
        assert G1.get(k), k
    assert G1["blinding"].startswith("Không làm mù")
    gs = G1["bien_the_thiet_ke"]["giam_sai_lech"]
    assert "liên tiếp" in gs and "chốt trước khi tuyển" in gs and "tương đồng" in gs


# ── dữ liệu mô phỏng
def test_mat_dau_tinh_khong_dap_ung_va_dap_ung_khop_tri_so():
    rows = _sinh()
    assert [r["giai_doan"] for r in rows[:P["n1"]]] == [1] * P["n1"]
    assert all(r["giai_doan"] == 2 for r in rows[P["n1"]:])
    mat = [r for r in rows if r["tai_kham_t6"] == 0]
    assert mat and all(r["dap_ung"] == 0 and r["ha_tt_sau"] is None for r in mat)
    assert all(r["dap_ung"] == int(r["ha_tt_sau"] < P["nguong"]) for r in rows if r["tai_kham_t6"] == 1)
    assert all(r["ha_tt_vao"] >= P["nguong"] for r in rows)  # tiêu chuẩn chọn: chưa kiểm soát


def test_quy_tac_dung_sau_giai_doan_1_bo_giai_doan_2():
    """Chương trình không hiệu quả (huyết áp tăng) ⇒ ≤ r1 đáp ứng ở giai đoạn 1 ⇒ thử nghiệm dừng, chỉ còn n1 dòng."""
    rows = _sinh(mn={**MN, "doi": 15, "sd_doi": 3})
    assert len(rows) == P["n1"] and sum(r["dap_ung"] for r in rows) <= P["r1"]


def test_cung_hat_cung_du_lieu():
    assert _sinh(hat=7) == _sinh(hat=7)


# ── đề cương nộp: mục can thiệp của thiết kế một nhóm
def test_chuong_phuong_phap_mot_nhanh_dung_khoi_can_thiep_mot_nhom(tmp_path):
    g1 = {"design": "cohort", "intervention_or_exposure": "Chương trình X",
          "comparator": "Không có nhóm chứng — tỷ lệ đáp ứng so với ngưỡng p0 định trước",
          "bien_the_thiet_ke": {"ma": "single_arm"}}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    van = "\n".join(SDC.chuong_phuong_phap(SDC.Nguon(tmp_path, "ZZ")))
    assert re.search(r"^## 4\.\d+\. Can thiệp và điều kiện so sánh$", van, re.M)
    assert "Nhóm phơi nhiễm" not in van and "Nhóm không phơi nhiễm" not in van
    assert "- Can thiệp: Chương trình X." in van
    assert "- Điều kiện so sánh: Không có nhóm chứng" in van
    assert re.search(r"^- Đơn vị và cách phân bổ: .*tuyển liên tiếp", van, re.M)  # sự thật cấu trúc của biến thể
    assert f"- Làm mù: {SDC.CHAM}" in van  # TREND 9 chưa khai ⇒ ô chấm, máy không dựng thay


def test_de_cuong_mot_nhanh_in_loi_khai_can_thiep_va_giam_sai_lech(tmp_path):
    g1 = {k: G1[k] for k in ("design", "intervention_or_exposure", "comparator", "intervention_provider",
                             "intervention_delivery", "intervention_setting", "intervention_dose_adherence",
                             "blinding", "bien_the_thiet_ke") if k in G1}
    g1["design"] = "cohort"
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    van = "\n".join(SDC.chuong_phuong_phap(SDC.Nguon(tmp_path, "ZZ")))
    assert "- Làm mù: Không làm mù người tham gia" in van
    assert "- Người thực hiện can thiệp: Điều dưỡng chương trình" in van
    assert "- Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên và không có nhóm chứng: Mời liên tiếp" in van
    assert SDC.CHAM not in van.split("Can thiệp và điều kiện so sánh", 1)[1].split("\n## ", 1)[0]


@pytest.mark.parametrize("ma", ["before_after", "single_arm"])
def test_hai_bien_the_mot_nhom_cung_khoi(ma, tmp_path):
    g1 = {"design": "cohort", "intervention_or_exposure": "Chương trình X", "comparator": "Y",
          "bien_the_thiet_ke": {"ma": ma}}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    assert "Can thiệp và điều kiện so sánh" in "\n".join(SDC.chuong_phuong_phap(SDC.Nguon(tmp_path, "ZZ")))


# ── tên thiết kế (STROBE 4 đề cương; bản thảo), hình G6, sơ đồ luồng, SAP §4
@pytest.mark.parametrize("cau", ["Nghiên cứu được thiết kế theo phương pháp thử nghiệm can thiệp một nhánh "
                                 "(single-arm).",
                                 "Thử nghiệm một nhánh hai giai đoạn Simon.", "A single-arm trial."])
def test_ten_thiet_ke_mot_nhanh_khop_strobe_4_va_ban_thao(cau):
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    y = {x.ten: x.mau for x in K._STROBE_TIEU_CHI[("4", "chung")][3]}["tên thiết kế"]
    assert re.search(y, cau, re.I) and re.search(TB.THIET_KE_QS, cau, re.I)


def test_hinh_g6_mot_nhanh_khong_doi_forest_thuan_tap():
    import ve_bieu_do as VBD  # noqa: PLC0415

    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "single_arm"}}}}
    assert BTTK.thiet_ke_hinh(meta) == "mot_nhanh"
    dm = VBD.DANH_MUC["mot_nhanh"]
    assert dm["bat_buoc"] == ["so_do_luong", "cot_ktc"] and "forest_uoc_luong" not in dm["bat_buoc"]


def test_so_do_luong_mot_nhanh_khong_tru_nguoi_mat_dau():
    """ITT của thiết kế Simon: người mất dấu là hộp ghi nhận (có số, lý do) — không phải hộp loại khỏi phân tích."""
    import ve_bieu_do as VBD  # noqa: PLC0415

    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "single_arm"}}}}
    hop = VBD.MAU_SO_DO_LUONG_BIEN_THE[BTTK.mau_so_do_luong(meta)]
    mat = [h for h in hop if h[0].startswith("Mất dấu")]
    assert len(mat) == 1 and mat[0][1] == "ghi_nhan" and "vẫn phân tích" in mat[0][0]
    assert not any(h[1] == "loai" and "phân tích" in h[0] for h in hop)


def test_sap4_quan_the_mot_nhanh_la_itt_khong_dien_khuyet():
    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "single_arm"}}}}
    qt = BTTK.sap_g4(meta, "quan_the")
    assert "theo ý định điều trị" in qt and "không điền khuyết" in qt and "complete case" not in qt


# ── lượt 4 (đọc tay đề cương nộp): câu SAP sai của thiết kế một nhóm + hai tiêu chí TREND xanh giả
def _sap(ma: str, ghep: bool = True) -> str:
    import run_g4_auto as G4  # noqa: PLC0415

    k = dict(G1["bien_the_thiet_ke"]) if ma == "single_arm" else {"ma": ma}
    if ma == "before_after":
        k["co_mau"] = {"tham_so": {"ghep_cap": ghep}}
    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k}}}
    return G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 46, 0.05, 0.8, 1.67, "RR", "2026-12-08",
                       hon_hop=meta)


def _dong(sap: str, nhan: str) -> str:
    return next(d for d in sap.splitlines() if d.startswith(f"- **{nhan}:**"))


def test_sap_mot_nhanh_khong_in_nhom_phoi_nhiem_va_dung_ktc_cua_thiet_ke():
    sap = _sap("single_arm")
    qt = _dong(sap, "Quần thể chính")
    assert "phơi nhiễm" not in qt and "đơn vị phân tích là từng người" in qt
    tb = _dong(sap, "Trình bày")
    assert "KTC 90%" in tb and "95%CI" not in tb
    tt = _dong(sap, "Kiểm định tương tác")
    assert tt.startswith("- **Kiểm định tương tác:** Không áp dụng") and "interaction term" not in tt


def test_sap_truoc_sau_ghep_cap_khong_in_nhom_phoi_nhiem():
    qt = _dong(_sap("before_after"), "Quần thể chính")
    assert "phơi nhiễm" not in qt and "tự đối chứng" in qt and "đơn vị phân tích" in qt


def test_sap_thuan_tap_khong_bien_the_giu_khuon_ma_chuoi():
    import run_g4_auto as G4  # noqa: PLC0415

    sap = G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-08",
                      hon_hop={"gate_params": {"G1": {"design": "cohort"}}})
    assert "Nhóm phơi nhiễm vs không phơi nhiễm" in _dong(sap, "Quần thể chính")
    assert "95%CI" in _dong(sap, "Trình bày")


def _yeu_to_trend(ma: str, ten: str) -> str:
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    return {y.ten: y.mau for y in TC._TREND[ma][3]}[ten]


def test_trend_10_khong_khop_dong_phan_mem_khuon():
    y = _yeu_to_trend("10", "đơn vị phân tích")
    phan_mem = ("- Phần mềm: Python 3 (statsmodels, pandas, numpy) cho thống kê mô tả; R ≥ 4.3 cho các phân tích cần "
                "gói chuyên dụng khi kế hoạch phân tích thống kê có (biến thể mô hình thứ tự, hiệu chỉnh Firth, mô "
                "hình hỗn hợp, trọng số, trung gian, phân tích nhân tố).")
    assert not re.search(y, phan_mem, re.I)
    assert re.search(y, "Đơn vị phân tích là từng người tham gia.", re.I)
    assert re.search(y, "Mô hình hỗn hợp với hệ số chặn ngẫu nhiên theo cụm.", re.I)


def test_trend_15_khong_khop_cau_phu_dinh_hieu_chinh():
    y = _yeu_to_trend("15", "tương đồng ban đầu")
    assert not re.search(y, "Không có mô hình đa biến; không hiệu chỉnh hiệp biến, không chọn biến.", re.I)
    assert re.search(y, "Hiệu chỉnh huyết áp lúc vào bằng hồi quy Poisson.", re.I)
    assert re.search(y, "Không có nhóm đồng thời nên không đánh giá tương đồng ban đầu giữa các nhóm.", re.I)
    # lượt mn5: bản siết đầu vẫn khớp chữ tình cờ trong câu phủ định/câu khác — không phải kế hoạch
    assert not re.search(y, "Không có nhóm so sánh nên không ước lượng hiệu ứng cần hiệu chỉnh.", re.I)
    assert not re.search(y, "Chỉ dùng nguồn có quần thể tương đồng về tiêu chuẩn chọn.", re.I)
    assert not re.search(y, "Không đánh giá tương đồng ban đầu.", re.I)  # không áp dụng mà KHÔNG nêu lý do
    assert re.search(y, "So sánh đặc điểm nền giữa các nhóm bằng SMD.", re.I)


def test_trend_8_khong_khop_chu_tinh_co():
    """Lượt mn5 (xoá dòng phân bổ thật mà mục vẫn đạt): «phân nhóm» khớp «giữ dạng liên tục — không phân nhóm» của
    định nghĩa biến; «hiệu chỉnh»/«tương đồng» khớp câu phủ định/câu khác."""
    pb, gs = _yeu_to_trend("8", "đơn vị/cách phân bổ"), _yeu_to_trend("8", "giảm sai lệch")
    for cau in ("Đo chuẩn hoá tháng 6 (mmHg), giữ dạng liên tục — không phân nhóm.",
                "Mỗi người là đối chứng của chính mình nên đặc điểm không đổi theo thời gian tự triệt tiêu."):
        assert not re.search(pb, cau, re.I)
    assert re.search(pb, "- Đơn vị và cách phân bổ: Không phân bổ — mọi người đủ tiêu chuẩn đều nhận can thiệp.", re.I)
    assert re.search(pb, "Phân nhóm không ngẫu nhiên theo tuần lịch đến khám.", re.I)
    for cau in ("Không hiệu chỉnh hiệp biến, không chọn biến.", "Nguồn có quần thể tương đồng về tiêu chuẩn chọn."):
        assert not re.search(gs, cau, re.I)
    for cau in ("Mời liên tiếp mọi người đủ tiêu chuẩn và ghi sổ mời.", "RR hiệu chỉnh theo năm biến nhiễu.",
                "Mỗi người là đối chứng của chính mình (ghép cặp)."):
        assert re.search(gs, cau, re.I)


# ── khung chương dự kiến kết quả của thử nghiệm một nhánh (lượt mn5 — đọc tay chương 5 thấy Bảng 5.1/5.2 «nhóm phơi
# nhiễm / không phơi nhiễm», «nguy cơ tích luỹ theo phơi nhiễm» và bảng mô tả trộn tỷ lệ đáp ứng với tuổi/giới)
SIMON = {"p0": 0.3, "p1": 0.5, "hai_giai_doan": True, "n1": 15, "r1": 5, "n": 46, "r": 18}


def _ngu_canh_mn(mn: dict | None = None, luong=None):
    import khung_bieu_bang as KBB
    mt = [{"muc_tieu": "1", "khai_niem": "Đáp ứng huyết áp tâm thu", "vai_tro": "ket_cuc_chinh", "bien": "dap_ung",
           "kieu": "nhi_phan"},
          {"muc_tieu": "1", "khai_niem": "Giai đoạn tuyển", "vai_tro": "giai_doan", "bien": "giai_doan",
           "kieu": "danh_dinh"},
          {"muc_tieu": "1", "khai_niem": "Huyết áp tâm thu", "vai_tro": "ket_cuc_phu", "bien": "ha_sau",
           "kieu": "lien_tuc"},
          {"muc_tieu": "1", "khai_niem": "Huyết áp tâm thu", "vai_tro": "do_truoc", "bien": "ha_vao",
           "kieu": "lien_tuc"},
          {"muc_tieu": "1", "khai_niem": "Tuổi", "vai_tro": "mo_ta", "bien": "tuoi", "kieu": "lien_tuc"},
          {"muc_tieu": "1", "khai_niem": "Đo lại huyết áp ở tháng 6", "vai_tro": "mo_ta", "bien": "tai_kham",
           "kieu": "nhi_phan"}]
    bien = {r["bien"]: KBB.Bien(r["bien"], r["khai_niem"], r["kieu"]) for r in mt}
    bien["ha_sau"].nhanh = "[tai_kham] = '1'"
    bien["ngay_vao"] = KBB.Bien("ngay_vao", "Ngày vào nghiên cứu", "ngay")
    bien["ngay_sau"] = KBB.Bien("ngay_sau", "Ngày đo lần 2", "ngay", nhanh="[tai_kham] = '1'")
    return KBB, KBB.NguCanh("cohort", ["Ước lượng tỷ lệ đáp ứng huyết áp"], bien, mt, [], 46, luong=list(luong or []),
                            bien_the="single_arm", mot_nhanh=dict(SIMON) if mn is None else mn)


def _chu(kh) -> str:
    return " ".join([kh.ten, *(kh.cot or []), *[" ".join(d) for d in (kh.dong or [])], *kh.ghi_chu,
                     str(kh.dac_ta)])


def test_tham_so_mot_nhanh_tinh_lai_bang_bo_tinh_g3():
    import co_mau_bien_the as CMBT
    import khung_bieu_bang as KBB
    bt = G1["bien_the_thiet_ke"]
    ts = bt["co_mau"]["tham_so"]
    kq = CMBT.tinh("single_arm", ts)["ket_qua"]
    mn = KBB._tham_so_mot_nhanh(bt)
    assert (mn["n1"], mn["r1"], mn["n"], mn["r"]) == (kq["n1"], kq["r1"], kq["n"], kq["r"])
    assert (mn["n1"], mn["r1"], mn["n"], mn["r"]) == (15, 5, 46, 18)  # khớp lời khai cỡ mẫu G3 của kịch bản
    assert mn["p0"] == ts["p0"] and mn["hai_giai_doan"]
    assert KBB._tham_so_mot_nhanh({"co_mau": {"tham_so": {}}}) is None  # chưa chốt p0 ⇒ không bịa số


def test_so_do_de_cuong_mot_nhanh_lay_khuon_g6_va_dat_k9():
    KBB, ngu = _ngu_canh_mn()
    kh = KBB._so_do(ngu)
    assert "TREND" in kh.ten and KBB._SO_DO_TEN_RE.search(kh.ten)
    assert re.search(KBB.BAT_BUOC["cohort"][0][1], kh.ten)  # hình bắt buộc K9 của mã chuỗi thuần tập
    chu = str(kh.dac_ta["buoc"])
    assert "tính là không đáp ứng" in chu and "ý định điều trị" in chu and "phơi nhiễm" not in chu
    assert kh.dac_ta["tach"] == []


def test_bang_dac_diem_mot_nhanh_theo_giai_doan_khong_co_bien_cong_lan_sau():
    KBB, ngu = _ngu_canh_mn()
    b = KBB._bang_dac_diem(ngu)
    assert b.cot[1:] == ["Giai đoạn 1 (n = …)", "Giai đoạn 2 (n = …)", "Toàn bộ người tham gia (n = …)",
                         "Số thiếu, n (%)"]
    chu = _chu(b)
    assert "phơi nhiễm" not in chu and "hiệu chỉnh trong mô hình" not in chu
    hang = [d[0] for d in b.dong]
    assert hang[0].startswith("Huyết áp tâm thu") and any(h.startswith("Tuổi") for h in hang)
    assert not any(h.startswith("Đo lại huyết áp") for h in hang)  # tình trạng theo dõi, không phải đặc điểm lúc vào
    assert any(h.startswith("Thời gian từ khi vào đến lần đo sau") for h in hang)  # STROBE 14c
    assert re.search(_yeu_to_trend("15", "tương đồng ban đầu"), chu, re.I)  # không áp dụng có lý do
    assert KBB._bang_bien_co(ngu) is None
    KBB, mot = _ngu_canh_mn({"p0": 0.3, "hai_giai_doan": False})
    assert KBB._bang_dac_diem(mot).cot[1:] == ["Toàn bộ người tham gia (n = …)", "Số thiếu, n (%)"]


def test_bang_dac_diem_truoc_sau_bo_bien_cong_lan_sau():
    """Cùng gốc lỗi ở trước–sau ghép cặp: hàng «Đo lại huyết áp ở tháng 6» dưới cột «đủ hai lần đo / thiếu lần đo
    sau» tự suy ra 100 % / 0 %."""
    import khung_bieu_bang as KBB
    KBB2, ngu = _ngu_canh_mn()
    ngu.bien_the, ngu.mot_nhanh = "before_after", None
    ngu.bien["dap_ung"].nhanh = "[tai_kham] = '1'"
    hang = [d[0] for d in KBB._bang_dac_diem(ngu).dong]
    assert not any(h.startswith("Đo lại huyết áp") for h in hang) and any(h.startswith("Tuổi") for h in hang)
    assert KBB._bien_cong_lan_sau(ngu) == ["tai_kham"]


def test_bang_muc_tieu_mot_nhanh_theo_dung_phan_tich_g6():
    KBB, ngu = _ngu_canh_mn()
    ds = KBB._khung_muc_tieu(ngu, 1, ngu.muc_tieu[0])
    assert [k.loai for k in ds] == ["bang", "bang", "bang", "bieu_do"]
    simon, ty_le, phu, bd = ds
    assert "Simon" in simon.ten and "≤ 5 người đáp ứng trong 15 người" in _chu(simon)
    assert "> 18 người đáp ứng trong 46 người" in _chu(simon) and "π ≤ 30%" in _chu(simon)
    c = _chu(ty_le)
    assert "KTC 90% hai phía theo thứ tự giai đoạn" in c and "Clopper–Pearson" in c and "Koyama" in c
    assert "ý định điều trị" in c and KBB.BIEN_CO_MN in ty_le.ghi_chu  # TREND 16; STROBE 15
    assert "không kiểm định" in _chu(phu) and "p" not in phu.cot  # G6 không kiểm định kết cục phụ của biến thể này
    assert bd.dac_ta["kieu"] == "forest" and bd.dac_ta["ref"] == 30.0 and bd.dac_ta["phan_tram"]
    for k in ds:
        assert "phơi nhiễm" not in _chu(k) and "95%CI" not in _chu(k)
    KBB, ky_hieu = _ngu_canh_mn({"p0": 0.3, "hai_giai_doan": True})  # bộ tính chưa ra số ⇒ quy tắc theo ký hiệu
    assert "≤ r1 trong n1 người" in _chu(KBB._khung_muc_tieu(ky_hieu, 1, "a")[0])
    KBB, mot = _ngu_canh_mn({"p0": 0.3, "hai_giai_doan": False})
    ds1 = KBB._khung_muc_tieu(mot, 1, "a")
    assert not any("Simon" in k.ten for k in ds1) and "nhị thức chính xác một phía" in _chu(ds1[0])


def test_khung_an_toan_mot_nhanh_mot_cot_toan_bo():
    KBB, ngu = _ngu_canh_mn()
    at = KBB._khung_an_toan(ngu)
    assert len(at) == 1 and at[0].cot == ["Biến cố", "Số người có biến cố, n (%)", "Số biến cố"]
    assert any(d[0] == "Biến cố bất lợi nghiêm trọng" for d in at[0].dong)
    assert "Mẫu số là mọi người đã tuyển" in " ".join(at[0].ghi_chu)
    tieu_de = [m.tieu_de for m in KBB.dung_khung(ngu)]
    assert tieu_de[-1] == "An toàn của can thiệp"


def test_bang_do_nhay_mot_nhanh_giu_so_lieu_ktc_90_va_khong_cat_giua_chu():
    """Soát tay đề cương trọn vòng 08/12/2026, Bảng 5.5: «so với p0%» (bộ làm sạch xoá «= 30»), ô cắt cứng 110 ký tự
    «…quy ước mất dấu là kh», cột «KTC 95%» trái SAP (Clopper–Pearson 90%) và «cùng chiều / khác chiều» cho một
    tỷ lệ."""
    KBB, ngu = _ngu_canh_mn()
    dn = next(p for p in G1_G6 if p["vai"] == "do_nhay")
    ngu.phan_tich = [dn]
    bang = KBB._khung_nhom_nho_do_nhay(ngu)[0]
    assert bang.cot[3] == "Ước lượng, % (KTC 90%)"
    dong = bang.dong[0]
    assert "p0 = 30%" in dong[0] and "p0%" not in dong[0]
    assert dong[-1].startswith("chênh") and "cùng chiều" not in dong[-1]
    assert "Clopper–Pearson 90%" in " ".join(bang.ghi_chu)
    # 27/12/2026: tên quá dài dừng ở ranh giới vế câu, không thêm «…» (ở bảng dự kiến «…» là ô chờ số)
    dai = dict(dn, mo_ta=dn["mo_ta"] + " — " + "đối chiếu với quy ước tính người mất dấu là không đáp ứng " * 2)
    ngu.phan_tich = [dai]
    o = KBB._khung_nhom_nho_do_nhay(ngu)[0].dong[0][0]
    assert "…" not in o and dai["mo_ta"].startswith(o) and dai["mo_ta"][len(o):].startswith(" — đối chiếu")
    # Không đổi hành vi bỏ MÃ còn sót và số liệu thập phân
    assert KBB._lam_sach_mo_ta(ngu, "Nhóm (nhom_tuoi = 2)") == "Nhóm"
    assert KBB._lam_sach_mo_ta(ngu, "Giới = 1") == "Giới"
    assert KBB._lam_sach_mo_ta(ngu, "so với p0 = 0,30") == "So với p0 = 0,30"
    # Biến thể khác giữ tiêu đề KTC 95%
    ngu.bien_the, ngu.phan_tich = "before_after", [dn]
    assert KBB._khung_nhom_nho_do_nhay(ngu)[0].cot[3] == "Ước lượng (KTC 95%)"
