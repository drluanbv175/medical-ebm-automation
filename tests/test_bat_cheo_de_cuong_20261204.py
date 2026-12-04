"""Đề cương nộp hội đồng nhận biết thử nghiệm ngẫu nhiên BẮT CHÉO (04/12/2026).

Vì sao có tệp này: biến thể «crossover» mới vào sổ `bien_the_thiet_ke` (bộ tính Julious 2004, PMID 15195324; chuẩn
CONSORT mở rộng cho thử nghiệm bắt chéo 2019, PMID 31366597). Bộ sinh đề cương trước đó chỉ rẽ nhánh cho bậc thang —
với bắt chéo nó sẽ ghi «người tham gia được phân bổ ngẫu nhiên vào hai nhóm», «nhóm can thiệp/nhóm chứng» (sai: mỗi
người nhận CẢ HAI điều kiện, CONSORT bắt chéo mục 5), không có sơ đồ trình tự × giai đoạn (mục 3a) và đoạn cỡ mẫu không
nêu biến thiên trong người (mục 7a). Mỗi ca dưới đây khoá một câu chữ, kèm đối chiếu với đúng tiêu chí K17 nó phải đạt.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from types import SimpleNamespace

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import bien_the_thiet_ke as BTTK  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

TS_BC = {"sd_trong": 8, "hieu_ung": 4}


def _meta(ts=None, **them) -> dict:
    khoi = {"ma": "crossover", "co_mau": {"tham_so": dict(ts or TS_BC),
                                          "nguon": "Bulpitt 1988, PMID 3042353 (độ lệch chuẩn trong người 8 mmHg)"}}
    khoi.update(them)
    return {"gate_params": {"G1": {BTTK.KHOA_G1: khoi}}}


def _n(meta=None, thiet_ke="rct", g3cp=None, td=None):
    return SimpleNamespace(meta=meta if meta is not None else {}, thiet_ke=thiet_ke, g1={}, g3={},
                           g3cp=dict(g3cp or {}), td=td or SDC.TrichDan({}, []), s=lambda *a: "")


def _yeu_to(muc: str) -> dict:
    return {y.ten: y.mau for y in TC._CONSORT_CROSSOVER[muc][3]}


def _bt_g3(meta=None) -> dict:
    return G3.ap_co_mau_bien_the(meta or _meta(), "rct", 0.05, 0.80, 0.10, 100)["ket_qua"]


def test_ten_va_cau_phan_bo_theo_trinh_tu():
    n = _n(_meta())
    assert SDC.ten_thiet_ke(n) == BTTK.BIEN_THE["crossover"]["ten"]
    cau = SDC.cau_phan_bo(n)
    assert "một trong hai trình tự can thiệp" in cau and "nhận cả hai điều kiện" in cau
    assert "hai nhóm" not in cau
    # biến thể không chạy trên mã chuỗi khác ⇒ câu mặc định
    assert "hai nhóm" in SDC.cau_phan_bo(_n(_meta(), thiet_ke="cohort"))


def test_muc_45_bat_cheo_dieu_kien_va_trinh_tu_dat_consort_muc_5():
    n = _n(_meta())
    n.g1 = {"intervention_or_exposure": "Uống toàn bộ thuốc hạ áp buổi tối trước khi ngủ",
            "comparator": "Uống toàn bộ thuốc hạ áp buổi sáng sau khi thức dậy"}
    ten, dong = SDC.khoi_can_thiep_rct(n)
    van = "\n".join(dong)
    assert ten == "Can thiệp và điều kiện chứng" and "nhóm" not in van.lower()
    assert "- Trình tự nhận can thiệp: mỗi người tham gia nhận lần lượt cả hai can thiệp" in van
    yt = _yeu_to("5")
    assert re.search(yt["mỗi người nhận lần lượt các can thiệp"], van, re.I)
    assert re.search(yt["cách và thời điểm dùng"], van, re.I)
    # RCT song song: không có dòng trình tự
    n.meta = {}
    assert "Trình tự nhận can thiệp" not in "\n".join(SDC.khoi_can_thiep_rct(n)[1])
    # K17 không xanh giả từ câu cố định của bộ sinh khi đề cương là RCT song song mô tả «nhóm»
    assert not re.search(yt["mỗi người nhận lần lượt các can thiệp"],
                         "- Nhóm can thiệp: thuốc buổi tối\n- Nhóm chứng: thuốc buổi sáng", re.I)


def test_so_do_bat_cheo_hai_trinh_tu_va_chia_deu():
    bang = SDC.so_do_bat_cheo(66)
    hang = [x for x in bang if x.startswith("| 1") or x.startswith("| 2")]
    assert len(hang) == 2
    o1 = [x.strip() for x in hang[0].strip("|").split("|")]
    o2 = [x.strip() for x in hang[1].strip("|").split("|")]
    assert o1[1:] == ["Điều kiện can thiệp", "Rửa thải", "Điều kiện chứng"]
    assert o2[1:] == ["Điều kiện chứng", "Rửa thải", "Điều kiện can thiệp"]
    assert "(33 người phân tích được)" in o1[0] and "(33 người phân tích được)" in o2[0]
    # vắng / lẻ / sai ⇒ không ghi số người (không chia bịa) nhưng vẫn có sơ đồ
    for x in (None, 65, "abc", 0):
        b = SDC.so_do_bat_cheo(x)
        assert any("Sơ đồ thiết kế bắt chéo" in d for d in b) and not any("người phân tích được" in d for d in b)


def test_khoi_bien_the_bat_cheo_co_so_do_va_muc_cua_so():
    td = SDC.TrichDan({"31366597": {"status": "resolved"}}, ["31366597"])
    meta = _meta(ly_do="Tăng huyết áp ổn định, tác dụng của thời điểm uống thuốc hồi phục sau khi dừng",
                 trinh_tu="Hai trình tự (tối rồi sáng, sáng rồi tối), phân bổ 1:1",
                 rua_thai="2 tuần rửa thải bằng uống thuốc buổi trưa")
    van = "\n".join(SDC.khoi_bien_the_thiet_ke(_n(meta, td=td, g3cp={"bien_the_co_mau": _bt_g3(meta)})))
    assert "- Lý do chọn thử nghiệm ngẫu nhiên bắt chéo (crossover):" in van
    assert "- Các trình tự can thiệp (vd AB/BA) và tỷ lệ phân bổ người tham gia vào trình tự: Hai trình tự" in van
    assert "CONSORT" in van and "[1]" in van and "PMID" not in van
    assert "Sơ đồ thiết kế bắt chéo" in van and "người phân tích được" in van
    # bậc thang không nhận sơ đồ bắt chéo
    sw = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "stepped_wedge", "ly_do": "x"}}}}
    assert "Sơ đồ thiết kế bắt chéo" not in "\n".join(SDC.khoi_bien_the_thiet_ke(_n(sw)))


def test_doan_co_mau_bat_cheo_neu_bien_thien_trong_nguoi_dat_consort_muc_7a():
    td = SDC.TrichDan({"3042353": {"status": "resolved"}, "15195324": {"status": "resolved"}},
                      ["3042353", "15195324"])
    cp = {"effect_type": "MD", "n_adjusted": 74, "dropout": 0.1, "confirmed_n": 74, "bien_the_co_mau": _bt_g3()}
    van = " ".join(SDC.doan_co_mau(_n(_meta(), g3cp=cp, td=td)))
    assert "66 người" in van and "Julious" in van
    assert ("Giả định độ lệch chuẩn trong người của kết cục chính bằng 8 và hiệu cần phát hiện giữa hai điều kiện "
            "bằng 4") in van
    assert "căn cứ: Bulpitt 1988" in van and "PMID" not in van
    yt = _yeu_to("7a")
    assert re.search(yt["phương pháp tính cho bắt chéo"], van, re.I)
    assert re.search(yt["biến thiên trong người"], van, re.I)
    # thiếu tham số ⇒ không in câu giả định (không bịa số)
    assert SDC._gia_dinh_bat_cheo(_n(_meta({"sd_trong": 8})), {"ma": "crossover"}) == []
    # biến thể khác ⇒ không in
    assert SDC._gia_dinh_bat_cheo(_n(_meta()), {"ma": "stepped_wedge", "tham_so": TS_BC}) == []


# ── 04/12/2026 (kịch bản trọn vòng rct_bat_cheo): chương «Dự kiến kết quả» và đoạn cỡ mẫu ─────────────────────────
import json  # noqa: E402

import khung_bieu_bang as KBB  # noqa: E402


def _yeu_to_spirit(muc: str) -> dict:
    return {y.ten: y.mau for y in TC._SPIRIT[muc][3]}


def _nc_bat_cheo(bien_the: str = "crossover") -> "KBB.NguCanh":
    bien = {"trinh_tu": KBB.Bien("trinh_tu", "Trình tự được phân bổ", "nhi_phan",
                                 [("1", "Tối trước (tối → sáng)"), ("0", "Sáng trước (sáng → tối)")]),
            "nua_hieu_gd": KBB.Bien("nua_hieu_gd", "Nửa hiệu số huyết áp tâm trương", "lien_tuc", [], "mmHg"),
            "nua_hieu_tt": KBB.Bien("nua_hieu_tt", "Nửa hiệu số huyết áp tâm thu", "lien_tuc", [], "mmHg"),
            "bien_co_dk_toi": KBB.Bien("bien_co_dk_toi", "Biến cố bất lợi khi uống thuốc buổi tối", "nhi_phan",
                                       [("1", "Có"), ("0", "Không")])}
    ma_tran = [{"muc_tieu": "1", "khai_niem": "huyết áp tâm trương cuối giai đoạn", "vai_tro": "ket_cuc_chinh",
                "bien": "nua_hieu_gd", "kieu": "lien_tuc"},
               {"muc_tieu": "1", "khai_niem": "trình tự", "vai_tro": "phoi_nhiem", "bien": "trinh_tu",
                "kieu": "nhi_phan"},
               {"muc_tieu": "1", "khai_niem": "huyết áp tâm thu cuối giai đoạn", "vai_tro": "ket_cuc_phu",
                "bien": "nua_hieu_tt", "kieu": "lien_tuc"},
               {"muc_tieu": "1", "khai_niem": "biến cố bất lợi khi uống buổi tối", "vai_tro": "mo_ta",
                "bien": "bien_co_dk_toi", "kieu": "nhi_phan"}]
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Phân tích chính",
           "tham_so": {"outcome": "nua_hieu_gd", "group": "trinh_tu", "outcome_type": "linear"}}]
    return KBB.NguCanh("rct", ["So sánh huyết áp tâm trương giữa uống thuốc buổi tối và buổi sáng"], bien, ma_tran,
                       pt, 74, bien_the=bien_the)


def _khung(nc) -> list:
    return [kh for m in KBB.dung_khung(nc) for kh in m.khung]


def test_ket_cuc_bat_cheo_theo_trinh_tu_giai_doan_va_hieu_ung_trong_nguoi_dat_consort_17a():
    kh = _khung(_nc_bat_cheo())
    ten = [k.ten for k in kh]
    assert any("kết cục theo trình tự và giai đoạn" in t for t in ten)
    hu = next(k for k in kh if k.ten.startswith("Hiệu ứng điều trị trong người và hiệu ứng giai đoạn"))
    assert hu.cot[1].startswith("Hiệu ứng điều trị trong người (can thiệp − chứng)")
    assert [d[0] for d in hu.dong] == ["Huyết áp tâm trương cuối giai đoạn (mmHg) (kết cục chính)",
                                       "Huyết áp tâm thu cuối giai đoạn (mmHg) (kết cục phụ)"]
    fp = next(k for k in kh if k.loai == "bieu_do" and "Hiệu ứng điều trị trong người" in k.ten)
    assert fp.dac_ta["kieu"] == "forest" and fp.dac_ta["ref"] == 0.0 and fp.dac_ta["log"] is False
    # không còn khuôn song song: «n/N (%)» theo nhóm, biểu đồ tỷ lệ theo nhóm phân bổ
    assert not any("n/N (%)" in c for k in kh for c in k.cot)
    assert not any("theo nhóm phân bổ kèm KTC" in t for t in ten)
    yt = _yeu_to("17a")
    # mỗi khung tự đạt phần của nó — đề cương có thể bỏ biểu đồ, nên ghi chú bảng hiệu ứng phải tự nêu KTC của so
    # sánh trong người (không dựa vào ghi chú forest plot đi kèm)
    tt = next(k for k in kh if "kết cục theo trình tự và giai đoạn" in k.ten)
    assert re.search(yt["ước lượng từ so sánh trong người kèm độ chính xác"], " ".join(hu.ghi_chu), re.I)
    assert re.search(yt["ước lượng từ so sánh trong người kèm độ chính xác"], " ".join(fp.ghi_chu), re.I)
    assert re.search(yt["kết quả từng can thiệp ở từng giai đoạn"], " ".join(tt.ghi_chu), re.I)
    # RCT song song (không khai biến thể) giữ khuôn cũ
    kh_ss = _khung(_nc_bat_cheo(""))
    assert any("theo nhóm phân bổ kèm KTC" in k.ten for k in kh_ss)
    assert not any("trình tự và giai đoạn" in k.ten for k in kh_ss)


def test_an_toan_bat_cheo_theo_dieu_kien_va_giai_doan_dat_consort_19():
    at = KBB._khung_an_toan(_nc_bat_cheo())[0]
    assert at.ten == "Biến cố bất lợi theo điều kiện can thiệp và giai đoạn"
    assert at.cot[1:] == ["Điều kiện can thiệp: n (%)", "Điều kiện chứng: n (%)", "Thời gian rửa thải: n (%)"]
    yt = _yeu_to("19")
    assert re.search(yt["biến cố quy theo giai đoạn/can thiệp"], " ".join(at.ghi_chu), re.I)
    # khuôn song song: theo nhóm phân bổ, câu ghi chú không đạt mục 19 bắt chéo (không xanh giả từ khuôn cũ)
    ss = KBB._khung_an_toan(_nc_bat_cheo(""))[0]
    assert ss.ten == "Biến cố bất lợi theo nhóm phân bổ"
    assert not re.search(yt["biến cố quy theo giai đoạn/can thiệp"], " ".join(ss.ghi_chu), re.I)


def test_nap_ngu_canh_doc_bien_the_chi_khi_dung_ma_chuoi(tmp_path):
    for design, mong in (("rct", "crossover"), ("cohort", "")):
        (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {
            "design": design, BTTK.KHOA_G1: {"ma": "crossover"}}}}), encoding="utf-8", newline="\n")
        assert KBB.nap_ngu_canh(tmp_path, "X").bien_the == mong
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "rct"}}}),
                                              encoding="utf-8", newline="\n")
    assert KBB.nap_ngu_canh(tmp_path, "X").bien_the == ""


def test_mo_ta_bo_tinh_bat_cheo_neu_cong_thuc_dat_spirit_19():
    """Đoạn cỡ mẫu in nguyên `mo_ta` của bộ tính: phải nêu CÔNG THỨC (lực chính xác theo t không trung tâm) — trước
    đó chỉ ghi «t không trung tâm bậc tự do n − 2», K17 SPIRIT 2025 mục 19 báo thiếu «công thức/phương pháp»."""
    mo_ta = _bt_g3()["mo_ta"]
    assert "công thức lực chính xác theo phân phối t không trung tâm" in mo_ta
    assert re.search(_yeu_to_spirit("19")["công thức/phương pháp"], mo_ta, re.I)


# ── RECORD chỉ cho nghiên cứu QUAN SÁT (lượt trọn vòng bắt chéo 04/12/2026: tiêu chí loại «… đã được chẩn đoán, ghi
#    trong hồ sơ bệnh án» khớp điều kiện dữ liệu thường quy ⇒ RECORD áp cho THỬ NGHIỆM ngẫu nhiên, bản thảo trượt RECORD
#    1.1/12.1/12.2/19.1). Thử nghiệm dùng dữ liệu thường quy có chuẩn riêng: CONSORT-ROUTINE (Kwakkenbos 2021, PMID
#    33926904) — hệ chưa có tiêu chí ⇒ ⚪ «chưa đo được», chuẩn có điều kiện (không chặn, không bao giờ tính là đạt).
VAN_THUONG_QUY = ("Tiêu chuẩn loại: người bệnh có bệnh thận mạn giai đoạn 4–5 đã được chẩn đoán, ghi trong hồ sơ bệnh "
                  "án điện tử của bệnh viện.")


def test_rct_du_lieu_thuong_quy_dung_consort_routine_khong_dung_record():
    import kiem_chuan_de_cuong_theo_muc as K17  # noqa: PLC0415

    ap = dict(K17.chuan_ap_dung("rct", VAN_THUONG_QUY, bien_the="crossover"))
    assert "RECORD 2015" not in ap
    assert "CONSORT-ROUTINE 2021" in ap and not ap["CONSORT-ROUTINE 2021"].startswith("thiết kế")
    assert "33926904" in K17.NGUON_CHUAN["CONSORT-ROUTINE 2021"]


def test_quan_sat_du_lieu_thuong_quy_van_dung_record():
    """Chỉ đổi cho họ thiết kế «rct» — nghiên cứu quan sát vẫn nhận RECORD (phần mở rộng STROBE, PMID 26440803)."""
    import kiem_chuan_de_cuong_theo_muc as K17  # noqa: PLC0415

    for tk in ("cohort", "cross_sectional"):
        ap = dict(K17.chuan_ap_dung(tk, VAN_THUONG_QUY))
        assert "RECORD 2015" in ap and "CONSORT-ROUTINE 2021" not in ap, tk


def test_consort_routine_la_chua_do_khong_phai_dat_trong_ban_thao():
    """Bản thảo RCT dùng dữ liệu thường quy: CONSORT-ROUTINE vào danh sách «chưa đo được», không vào chuẩn đạt."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    md = "# Phương pháp\n\n" + VAN_THUONG_QUY + "\n\n# Kết quả\n\n[CẦN KẾT QUẢ THẬT]\n"
    kq = TCB.doi_chieu_ban_thao(md, "rct")
    assert "CONSORT-ROUTINE 2021" in {c for c, _ in kq["chua_do"]}
    assert not any(k.chuan.startswith("RECORD") for k in kq["ket_qua"])
