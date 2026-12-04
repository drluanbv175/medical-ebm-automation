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
