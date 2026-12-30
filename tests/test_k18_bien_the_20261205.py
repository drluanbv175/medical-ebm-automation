"""K18 (bản thảo) áp chuẩn báo cáo RIÊNG của biến thể thiết kế — 05/12/2026.

Bác sĩ giao (chip «Cho K18 bản thảo áp chuẩn của biến thể thiết kế»): `tieu_chi_ban_thao.chuan_ap_dung_ban_thao` gọi
`K.chuan_ap_dung(thiet_ke, md)` KHÔNG truyền `bien_the` ⇒ bản thảo RCT bắt chéo chỉ bị đo theo CONSORT 2025, không theo
CONSORT crossover 2019 (Dwan K và cs. BMJ 2019;366:l4378, PMID 31366597); bậc thang không theo CONSORT-SW 2018 (Hemming
K và cs. BMJ 2018;363:k1614, PMID 30413417) — dù K17 (đề cương) đã đo hai chuẩn này từ 02–04/12/2026. Lỗi lan tới mọi
nơi gọi K18: G7 (phụ lục bảng kiểm), gỡ khung bản nộp, kiểm bản thảo tạp chí, hội đồng khoa học, bộ giả lập trọn vòng và
kiem_gia_lap_16.

Bộ test này kiểm ĐƯỜNG NỐI mã biến thể qua từng nơi gọi và cách xử lý chuẩn không có tiêu chí («chưa đo», không bao giờ
đạt). Nội dung bản thảo G7 của kịch bản bắt chéo/bậc thang đạt từng mục của chuẩn biến thể được đo bằng trọn vòng CI
(`kiem_gia_lap_16`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_tron_vong as GL  # noqa: E402
import go_khung_ban_thao_g7 as GK  # noqa: E402
import hoi_dong_khoa_hoc as HD  # noqa: E402
import kiem_ban_thao_tap_chi as KBT  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_gia_lap_16 as KGL  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

#: chuẩn GIẢ gắn tạm vào biến thể n_of_1 để kiểm cơ chế «chưa đo» (11/12/2026, TQ-10 «A»: CENT 2015 đã có tiêu chí
#: nên không còn chuẩn thật nào của biến thể thiếu tiêu chí)
CHUAN_GIA = "CHUẨN THỬ CHƯA ĐO 2099"
LY_DO_GIA = "chưa đọc được bảng mục gốc qua kênh được phép (chuẩn giả kiểm cơ chế) — KHÔNG ĐO ĐƯỢC, không tính là đạt"


def _gan_chuan_gia(monkeypatch, bt: str = "n_of_1") -> None:
    import bien_the_thiet_ke as BT

    monkeypatch.setitem(BT.BIEN_THE[bt], "chuan_bao_cao",
                        tuple(BT.BIEN_THE[bt].get("chuan_bao_cao") or ()) + ((CHUAN_GIA, "nguồn giả", "0"),))
    monkeypatch.setitem(TC.CHUAN_CHUA_CO_NGUON, CHUAN_GIA, LY_DO_GIA)


#: bản thảo RCT tối thiểu — đủ để K18 tách chương; nội dung không cần đạt từng mục
MD = ("# Hiệu quả thuốc A so với giả dược: thử nghiệm ngẫu nhiên bắt chéo\n\n## TIÊU ĐỀ\n\nHiệu quả thuốc A so với giả "
      "dược: thử nghiệm ngẫu nhiên bắt chéo\n\n## TÓM TẮT CÓ CẤU TRÚC\n\n**Objective:** So sánh huyết áp.\n\n"
      "## PHƯƠNG PHÁP\n\nNgười tham gia được phân ngẫu nhiên vào trình tự AB hoặc BA, rửa thải 2 tuần.\n\n"
      "## KẾT QUẢ\n\n[CẦN — số liệu]\n")


def _meta(ma: str) -> dict:
    return {"gate_params": {"G1": {"design": "rct", "bien_the_thiet_ke": {"ma": ma}}}}


def _ten(ap: list) -> list:
    return [c for c, _ in ap]


# ── (1) tieu_chi_ban_thao: chuẩn áp dụng và đối chiếu
def test_chuan_ap_dung_ban_thao_cong_chuan_cua_bien_the():
    """Bắt chéo ⇒ CONSORT crossover 2019 là chuẩn cơ sở (lý do «thiết kế rct · biến thể crossover»); không khai biến thể
    ⇒ không có (tương thích ngược)."""
    co = TBT.chuan_ap_dung_ban_thao("rct", MD, bien_the="crossover")
    assert "CONSORT crossover 2019" in _ten(co) and _ten(co)[0] == "CONSORT 2025"
    assert dict(co)["CONSORT crossover 2019"] == "thiết kế rct · biến thể crossover"
    assert "CONSORT crossover 2019" not in _ten(TBT.chuan_ap_dung_ban_thao("rct", MD))
    sw = _ten(TBT.chuan_ap_dung_ban_thao("rct", MD, bien_the="stepped_wedge"))
    assert "CONSORT-SW 2018" in sw and "CONSORT Cluster 2012" not in sw


def test_doi_chieu_ban_thao_cham_muc_cua_chuan_bien_the():
    """Mục của CONSORT crossover 2019 có mặt trong kết quả K18 bản thảo (sau `sang_ban_thao`); không khai biến thể thì
    không có mục nào của chuẩn đó."""
    kq = TBT.doi_chieu_ban_thao(MD, "rct", bien_the="crossover")
    muc = {r.ma for r in kq["ket_qua"] if r.chuan == "CONSORT crossover 2019"}
    assert muc and "CONSORT crossover 2019" in _ten(kq["chuan"])
    assert not [r for r in TBT.doi_chieu_ban_thao(MD, "rct")["ket_qua"] if r.chuan == "CONSORT crossover 2019"]


def test_bien_the_ngoai_so_va_chuan_chua_co_nguon_la_chua_do(monkeypatch):
    """Biến thể lạ ⇒ chuẩn «(biến thể không xác định)» chưa đo, lý do nêu biến thể; chuẩn của biến thể chưa có bảng mục
    gốc ⇒ chưa đo với đúng lý do của K17 (`TC.CHUAN_CHUA_CO_NGUON`). Không chuẩn nào trong hai ca được tính là đạt.
    11/12/2026 (TQ-10 «A»): CENT 2015 có tiêu chí ⇒ được CHẤM theo mục (một lần dù N-of-1 khai cả SPENT 2019 →
    CENT 2015), cơ chế «chưa đo» kiểm bằng chuẩn giả."""
    la = dict(TBT.doi_chieu_ban_thao(MD, "rct", bien_the="khong_co_trong_so")["chua_do"])
    assert "khong_co_trong_so" in la[K.CHUAN_BIEN_THE_LA] and "KHÔNG ĐO ĐƯỢC" in la[K.CHUAN_BIEN_THE_LA]
    bt = TBT.doi_chieu_ban_thao(MD, "rct", bien_the="n_of_1")
    assert not dict(bt["chua_do"]) and [c for c, _l in bt["chuan"]].count("CENT 2015") == 1
    assert sum(r.chuan == "CENT 2015" for r in bt["ket_qua"]) == len(TC.danh_sach_muc_them("CENT 2015"))
    _gan_chuan_gia(monkeypatch)
    n1 = dict(TBT.doi_chieu_ban_thao(MD, "rct", bien_the="n_of_1")["chua_do"])
    assert n1 == {CHUAN_GIA: LY_DO_GIA}
    gt = dict(TBT.doi_chieu_giao_thuc(MD, "rct", bien_the="n_of_1")["chua_do"])
    assert gt == {CHUAN_GIA: LY_DO_GIA}


def test_k_doi_chieu_che_do_ban_thao_va_giao_thuc_chuyen_bien_the():
    """Lối vào chung `K.doi_chieu(che_do=…)` (kiểm tạp chí, hội đồng) chuyển mã biến thể cho K18 cả hai chế độ."""
    bt = K.doi_chieu(MD, "rct", che_do="ban_thao", bien_the="crossover")
    gt = K.doi_chieu(MD, "rct", che_do="giao_thuc", bien_the="crossover")
    assert "CONSORT crossover 2019" in _ten(bt["chuan"]) and "CONSORT crossover 2019" in _ten(gt["chuan"])
    assert "CONSORT crossover 2019" not in _ten(K.doi_chieu(MD, "rct", che_do="ban_thao")["chuan"])


# ── (2) G7: phụ lục bảng kiểm của biến thể + chấm lại khi gỡ khung
def test_g7_bang_kiem_bien_the_co_khoi_rieng_va_nguon():
    """Phụ lục G7 có khối «Bảng kiểm mở rộng bắt buộc: CONSORT crossover 2019» (nguồn Dwan 2019), mỗi mục K18 một dòng;
    không khai biến thể ⇒ không có khối; chuẩn đã khai ở `reporting_extensions` ⇒ không lặp."""
    k18 = G7.ket_qua_k18_g7(MD, "rct", "crossover")
    khoi = G7.khoi_bang_kiem_bien_the("rct", "crossover", k18)
    assert "### 📋 Bảng kiểm mở rộng bắt buộc: CONSORT crossover 2019" in khoi
    assert "PMID 31366597" in khoi and "thử nghiệm ngẫu nhiên bắt chéo" in khoi
    assert khoi.count("\n| ") - 1 == len(k18["CONSORT crossover 2019"])  # dòng tiêu đề bảng + một dòng mỗi mục
    assert G7.khoi_bang_kiem_bien_the("rct", "", k18) == ""
    assert G7.khoi_bang_kiem_bien_the("rct", "crossover", k18, ["CONSORT crossover 2019"]) == ""
    ds = G7.generate_checklist("rct", "CONSORT 2025", 30, "", "", 100, 0.05, 0.8, md=MD, bien_the="crossover")
    assert "Bảng kiểm mở rộng bắt buộc: CONSORT crossover 2019" in ds
    assert "CONSORT crossover 2019" not in G7.generate_checklist("rct", "CONSORT 2025", 30, "", "", 100, 0.05, 0.8,
                                                                  md=MD)


def test_g7_cham_lai_bang_kiem_bien_the_khi_go_khung(tmp_path):
    """Gỡ khung bản nộp chấm lại cả khối chuẩn của biến thể (đọc biến thể từ study_meta.json của đề tài): dòng cũ bị
    xoá trắng được viết lại theo K18."""
    k18 = G7.ket_qua_k18_g7(MD, "rct", "crossover")
    khoi = G7.khoi_bang_kiem_bien_the("rct", "crossover", k18)
    dau = khoi.split("|---|---|---|\n", 1)
    van = MD + dau[0] + "|---|---|---|\n| dòng cũ | ghi | ☑ |\n"
    moi, doi = G7.cap_nhat_bang_kiem_k18(van, "rct", "crossover")
    assert doi and "dòng cũ" not in moi and moi.count("\n| ") > 2
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta("crossover")), encoding="utf-8", newline="\n")
    assert G7.bien_the_g7(tmp_path) == "crossover"
    bat = {}

    def _gia(md, tk, bt=None):
        bat.update(tk=tk, bt=bt)
        return md, 0

    goc = G7.cap_nhat_bang_kiem_k18
    G7.cap_nhat_bang_kiem_k18 = _gia
    try:
        import gate_contract as GC  # noqa: PLC0415

        goc_tk = GC.resolve_design_code
        GC.resolve_design_code = lambda _d: ("rct", [])
        try:
            GK.cham_lai_bang_kiem(van, tmp_path)
        finally:
            GC.resolve_design_code = goc_tk
    finally:
        G7.cap_nhat_bang_kiem_k18 = goc
    assert bat == {"tk": "rct", "bt": "crossover"}


# ── (3) kiểm bản thảo tạp chí + hội đồng khoa học
def test_kiem_ban_thao_tap_chi_doc_bien_the_tu_de_tai(tmp_path):
    """`bien_the_cua` tìm study_meta.json như `thiet_ke_cua`; `k18(…, bien_the=…)` đếm mục của chuẩn biến thể."""
    d = tmp_path / "tap_chi" / "jama"
    d.mkdir(parents=True)
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta("crossover")), encoding="utf-8", newline="\n")
    assert KBT.bien_the_cua(d / "BAN_THAO.md") == "crossover"
    assert KBT.bien_the_cua(tmp_path / "khac" / "x" / "y" / "z" / "BAN_THAO.md") == ""
    assert "CONSORT crossover 2019" in KBT.k18(MD, "rct", bien_the="crossover")["tom_tat"]
    assert "CONSORT crossover 2019" not in KBT.k18(MD, "rct")["tom_tat"]


def test_hoi_dong_khoa_hoc_ban_thao_ap_chuan_bien_the(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta("crossover")), encoding="utf-8", newline="\n")
    ra = HD._ho_so_ngoai_de_cuong("thu", tmp_path, MD, True, "ban_thao", "rct")
    assert "CONSORT crossover 2019" in ra["chuan_ap_dung"]
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "rct"}}}),
                                              encoding="utf-8", newline="\n")
    assert "CONSORT crossover 2019" not in HD._ho_so_ngoai_de_cuong("thu", tmp_path, MD, True, "ban_thao",
                                                                    "rct")["chuan_ap_dung"]


# ── (4) bộ giả lập trọn vòng + kiem_gia_lap_16
def _tron_vong(tmp_path: Path, ma: str) -> SimpleNamespace:
    (tmp_path / "G7_A8_MANUSCRIPT_THU.md").write_text(MD, encoding="utf-8", newline="\n")
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(ma)), encoding="utf-8", newline="\n")
    o = SimpleNamespace(out=tmp_path, study="THU", thiet_ke="rct", _bao_cao_tong_hop_van=lambda: MD)
    o._meta = lambda: json.loads((tmp_path / "study_meta.json").read_text(encoding="utf-8"))
    return o


def test_gia_lap_chuan_bao_cao_do_chuan_bien_the_va_ghi_chua_do(tmp_path, monkeypatch):
    """`_chuan_bao_cao` đo bản thảo và báo cáo tổng hợp theo chuẩn của biến thể (mục thiếu mang tên chuẩn đó) và ghi
    riêng chuẩn chưa đo được — chuẩn giả gắn vào N-of-1 (CENT 2015 có tiêu chí từ 11/12/2026)."""
    o = _tron_vong(tmp_path, "crossover")
    cb = GL.TronVong._chuan_bao_cao(o)
    assert cb["bien_the"] == "crossover" and not cb.get("loi")
    assert any(x.startswith("CONSORT crossover 2019 ") for x in cb["ban_thao_thieu"])
    assert cb["chua_do_chuan"] == {"ban_thao": [], "bao_cao": []}
    n1 = GL.TronVong._chuan_bao_cao(_tron_vong(tmp_path, "n_of_1"))
    assert n1["chua_do_chuan"] == {"ban_thao": [], "bao_cao": []}
    assert any(x.startswith("CENT 2015 ") for x in n1["ban_thao_thieu"])
    _gan_chuan_gia(monkeypatch)
    n1 = GL.TronVong._chuan_bao_cao(_tron_vong(tmp_path, "n_of_1"))
    assert n1["chua_do_chuan"] == {"ban_thao": [CHUAN_GIA], "bao_cao": [CHUAN_GIA]}


def test_gia_lap_tach_chuan_dieu_kien_chua_do_khoi_chuan_co_so(tmp_path):
    """Chuẩn CÓ ĐIỀU KIỆN chưa có tiêu chí (CONSORT-ROUTINE 2021 khi RCT dùng hồ sơ bệnh án điện tử — PMID 33926904)
    ghi ở `chua_do_dieu_kien`, không ở `chua_do_chuan` — cùng luật với K17 (`K.chuan_co_so_chua_do`)."""
    md = MD.replace("rửa thải 2 tuần.", "rửa thải 2 tuần. Số liệu trích từ hồ sơ bệnh án điện tử.")
    o = _tron_vong(tmp_path, "crossover")
    (tmp_path / "G7_A8_MANUSCRIPT_THU.md").write_text(md, encoding="utf-8", newline="\n")
    o._bao_cao_tong_hop_van = lambda: md
    cb = GL.TronVong._chuan_bao_cao(o)
    assert cb["chua_do_chuan"] == {"ban_thao": [], "bao_cao": []}
    assert cb["chua_do_dieu_kien"] == {"ban_thao": ["CONSORT-ROUTINE 2021"], "bao_cao": ["CONSORT-ROUTINE 2021"]}


def test_kiem_gia_lap_16_chuan_chua_do_la_truot():
    """Chuẩn áp dụng không có tiêu chí K18 ⇒ trượt (không bao giờ «chưa đo» = đạt); báo cáo cũ không có khoá ⇒ không
    suy diễn."""
    cb = {"ban_thao_thieu": [], "bao_cao_thieu": [], "bao_cao_cau_truc": []}
    assert KGL.kiem_chuan_bao_cao({"chuan_bao_cao": cb}) == []
    loi = KGL.kiem_chuan_bao_cao({"chuan_bao_cao": dict(cb, chua_do_chuan={"ban_thao": [CHUAN_GIA], "bao_cao": []})})
    assert loi == [f"bản thảo: chuẩn báo cáo CHƯA ĐO ĐƯỢC (không có tiêu chí K18): {CHUAN_GIA}"]
    assert KGL.kiem_chuan_bao_cao({"chuan_bao_cao": dict(cb, chua_do_chuan={"ban_thao": [], "bao_cao": []})}) == []


def test_kiem_gia_lap_16_chuan_dieu_kien_chua_do_la_canh_bao_khong_chan():
    """Chuẩn có điều kiện chưa đo ⇒ dòng ⚪ (không tính là đạt) nhưng không chặn kịch bản; chuẩn cơ sở chưa đo vẫn
    chặn."""
    cb = {"ban_thao_thieu": [], "bao_cao_thieu": [], "bao_cao_cau_truc": [],
          "chua_do_chuan": {"ban_thao": [], "bao_cao": []},
          "chua_do_dieu_kien": {"ban_thao": ["CONSORT-ROUTINE 2021"], "bao_cao": []}}
    assert KGL.kiem_chuan_bao_cao({"chuan_bao_cao": cb}) == []
    assert KGL.canh_bao_chuan_bao_cao({"chuan_bao_cao": cb}) == [
        "⚪ bản thảo: chuẩn có điều kiện CHƯA ĐO ĐƯỢC (không có tiêu chí K18, không tính là đạt): CONSORT-ROUTINE 2021"]
    assert KGL.canh_bao_chuan_bao_cao({"chuan_bao_cao": dict(cb, chua_do_dieu_kien={})}) == []
    assert KGL.canh_bao_chuan_bao_cao({}) == []


# ═══════════ (6) NỘI DUNG bản thảo của biến thể — tiêu chí riêng của bài báo và khối G7 (05/12/2026, phần 2) ═════════
# Đo trên kịch bản trọn vòng: bản thảo G7 bắt chéo thiếu 1b, 3a, 5, 7a, 12a, 13a, 13b, 15, 16, 17a; bậc thang thiếu 1b,
# 3a, 4a, 13a, 14a, 16, 17a. Hai lỗi của chính K18: mục 1b là «bao_cao» không tiêu chí ⇒ luôn «chưa đo»; mục kết quả chỉ
# có biểu thức KẾ HOẠCH của K17 ⇒ câu kế hoạch chép sang Kết quả đã «đạt», còn số thật lại «thiếu» (`_GHI_DE`).
import csv  # noqa: E402

import bien_the_thiet_ke as BTTK  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

#: bản thảo bắt chéo đủ mọi yếu tố của 1b, 13a, 13b, 16, 17a (mô phỏng, không ô [CẦN] — yếu tố «có số» được chấm)
MD_BC = (
    "# Uống thuốc hạ áp buổi tối so với buổi sáng: thử nghiệm ngẫu nhiên bắt chéo\n\n## TIÊU ĐỀ\n\nUống thuốc hạ áp "
    "buổi tối so với buổi sáng: thử nghiệm ngẫu nhiên bắt chéo\n\n## TÓM TẮT CÓ CẤU TRÚC\n\n"
    "**Methods:** Thử nghiệm ngẫu nhiên bắt chéo hai giai đoạn; mỗi người tham gia nhận lần lượt cả hai can thiệp theo "
    "trình tự được phân bổ ngẫu nhiên; làm mù người đo huyết áp.\n\n"
    "**Results:** 60 người được phân bổ vào trình tự sáng trước và 60 người vào trình tự tối trước; 109 người được "
    "phân tích. Hiệu trong người của huyết áp tâm trương là -3,1 mmHg (KTC 95% -4,6 đến -1,6).\n\n"
    "## PHƯƠNG PHÁP\n\nNgười tham gia được phân ngẫu nhiên vào trình tự sáng trước hoặc tối trước, rửa thải 2 tuần.\n\n"
    "## KẾT QUẢ\n\n"
    "Số người được phân bổ, nhận can thiệp và được phân tích theo từng trình tự và giai đoạn: trình tự sáng trước — 60 "
    "người được phân bổ, 58 người nhận can thiệp ở giai đoạn 1, 55 người ở giai đoạn 2, 54 người được phân tích.\n\n"
    "Số người mất theo dõi hoặc ngừng theo từng trình tự và giai đoạn kèm lý do: trình tự sáng trước — 3 người mất "
    "theo dõi ở giai đoạn 1 (lý do: mất liên lạc).\n\n"
    "Mẫu số của từng phân tích: phân tích chính gồm 109 người, theo trình tự đã phân bổ ban đầu, không lọc theo tuân "
    "thủ.\n\n"
    "Ước lượng hiệu can thiệp từ so sánh trong người kèm KTC 95%: β = -3,1 (KTC 95% -4,6 đến -1,6), n = 109. Kết cục "
    "chính của từng can thiệp ở từng giai đoạn ở Bảng 2b.\n")

#: bản thảo bậc thang đủ mọi yếu tố của 1b, 13a, 14a, 16, 17a (mô phỏng)
MD_SW = (
    "# Tin nhắn nhắc thuốc theo phòng khám: thử nghiệm ngẫu nhiên theo cụm bậc thang\n\n## TIÊU ĐỀ\n\nTin nhắn nhắc "
    "thuốc theo phòng khám: thử nghiệm ngẫu nhiên theo cụm bậc thang\n\n## TÓM TẮT CÓ CẤU TRÚC\n\n"
    "**Methods:** Thử nghiệm ngẫu nhiên theo cụm bậc thang — 24 phòng khám, 4 trình tự chuyển, 5 giai đoạn; cắt ngang "
    "lặp lại; tiêu chuẩn chọn cụm: phòng khám ngoại trú có từ 200 người tăng huyết áp; điều kiện chứng: chăm sóc "
    "thường quy; các cụm được phân bổ ngẫu nhiên vào trình tự chuyển bằng phần mềm; làm mù người đo huyết áp.\n\n"
    "**Results:** 6 phòng khám ở mỗi trình tự; 1200 người bệnh được phân tích ở 24 phòng khám qua 5 giai đoạn; RR hiệu "
    "chỉnh giai đoạn, tuổi và giới 1,36 (KTC 95% 1,17–1,59).\n\n"
    "## PHƯƠNG PHÁP\n\nMỗi cụm là một phòng khám; các phòng khám chuyển sang can thiệp theo lịch ngẫu nhiên.\n\n"
    "## KẾT QUẢ\n\n"
    "Số cụm theo trình tự: 6 phòng khám ở mỗi trình tự; 649 người được tuyển khi cụm ở điều kiện can thiệp, 600 người "
    "được phân tích.\n\n"
    "*Tiến độ triển khai thực tế:* bốn bước bắt đầu đúng lịch vào 01/09/2027, 01/03/2028, 01/09/2028 và 01/03/2029; "
    "ngày mỗi phòng khám thực sự bắt đầu can thiệp lệch tối đa 2 tuần so với lịch dự kiến.\n\n"
    "*Mẫu số của từng phân tích:* số quan sát và số cụm đưa vào phân tích chính: 1200 quan sát ở 24 cụm, theo lịch đã "
    "phân bổ.\n\n"
    "Tương quan nội cụm ước tính 0,05 (KTC 95% 0,02–0,09). Hiệu ứng thời gian ước lượng — giai đoạn 4 so với giai đoạn "
    "0: RR 1,10 (KTC 95% 0,95–1,27).\n")


def _k18(md: str, bien_the: str, chuan: str) -> dict:
    """{mã mục: kết quả} của một chuẩn biến thể trong K18 bản thảo."""
    return {r.ma: r for r in TBT.doi_chieu_ban_thao(md, "rct", bien_the=bien_the)["ket_qua"] if r.chuan == chuan}


@pytest.mark.parametrize("md,bt,chuan,muc", [
    (MD_BC, "crossover", "CONSORT crossover 2019", ("1b", "13a", "13b", "16", "17a")),
    (MD_SW, "stepped_wedge", "CONSORT-SW 2018", ("1b", "13a", "14a", "16", "17a"))])
def test_ghi_de_ban_thao_bien_the_du_yeu_to_la_dat(md, bt, chuan, muc):
    """Bản thảo có đủ yếu tố (cả SỐ thật) ⇒ các mục ghi đè đạt — 1b không còn «chưa đo» như khi theo mục «bao_cao» của
    đề cương."""
    kq = _k18(md, bt, chuan)
    assert {m: kq[m].trang_thai for m in muc} == {m: "dat" for m in muc}


@pytest.mark.parametrize("bt,chuan,ma,yeu_to,cu,moi", [
    ("crossover", "CONSORT crossover 2019", "1b", "thiết kế bắt chéo", "Thử nghiệm ngẫu nhiên bắt chéo hai giai đoạn",
     "Thử nghiệm ngẫu nhiên hai giai đoạn"),
    ("crossover", "CONSORT crossover 2019", "1b", "số người phân bổ vào từng trình tự",
     "60 người được phân bổ vào trình tự sáng trước và 60 người vào trình tự tối trước; ", ""),
    ("crossover", "CONSORT crossover 2019", "1b", "làm mù", "; làm mù người đo huyết áp", ""),
    ("crossover", "CONSORT crossover 2019", "17a", "ước lượng có số kèm KTC",
     "kèm KTC 95%: β = -3,1 (KTC 95% -4,6 đến -1,6), n = 109", "kèm KTC 95% được báo cáo"),
    ("stepped_wedge", "CONSORT-SW 2018", "1b", "cắt ngang hay đoàn hệ", " cắt ngang lặp lại;", ""),
    ("stepped_wedge", "CONSORT-SW 2018", "1b", "ước lượng kèm KTC có hiệu chỉnh thời gian",
     "RR hiệu chỉnh giai đoạn, tuổi và giới 1,36", "RR 1,36"),
    ("stepped_wedge", "CONSORT-SW 2018", "14a", "ngày cụ thể của các bước",
     "vào 01/09/2027, 01/03/2028, 01/09/2028 và 01/03/2029", "theo lịch"),
    ("stepped_wedge", "CONSORT-SW 2018", "17a", "hiệu ứng thời gian ước lượng có số kèm KTC",
     "0: RR 1,10 (KTC 95% 0,95–1,27)", "0 được báo cáo kèm KTC 95%"),
])
def test_ghi_de_ban_thao_bien_the_bo_mot_yeu_to_la_thieu(bt, chuan, ma, yeu_to, cu, moi):
    """Bỏ đúng một yếu tố ⇒ mục «thiếu» và tên yếu tố đó nằm trong danh sách thiếu — mỗi yếu tố có tác dụng thật. Câu
    «… kèm KTC 95% được báo cáo» không có ước lượng nào: chữ số «95» của nhãn không là số liệu."""
    md = MD_BC if bt == "crossover" else MD_SW
    assert md.count(cu) == 1
    r = _k18(md.replace(cu, moi), bt, chuan)[ma]
    assert r.trang_thai == "thieu" and yeu_to in r.thieu


@pytest.mark.parametrize("bt,chuan,ma,cu,moi", [
    ("crossover", "CONSORT crossover 2019", "13a",
     ": trình tự sáng trước — 60 người được phân bổ, 58 người nhận can thiệp ở giai đoạn 1, 55 người ở giai đoạn 2, 54 "
     "người được phân tích.", " được báo cáo riêng."),
    ("stepped_wedge", "CONSORT-SW 2018", "16", ": 1200 quan sát ở 24 cụm, theo lịch đã phân bổ.",
     " được báo cáo theo lịch đã phân bổ."),
])
def test_cau_ke_hoach_chep_sang_ket_qua_khong_dat(bt, chuan, ma, cu, moi):
    """Câu KẾ HOẠCH của đề cương («… được báo cáo riêng») chép sang chương Kết quả qua mọi yếu tố K17 nhưng không có số
    ⇒ không đạt (trước ghi đè: đạt)."""
    md = MD_BC if bt == "crossover" else MD_SW
    assert md.count(cu) == 1
    assert _k18(md.replace(cu, moi), bt, chuan)[ma].trang_thai != "dat"


def test_mau_so_do_luong_bien_the_bat_cheo_va_bac_thang():
    """Bắt chéo: hộp theo TRÌNH TỰ và từng giai đoạn (CONSORT crossover 2019 13a/13b). Bậc thang: hộp theo ĐIỀU KIỆN,
    không có hộp «phân bổ ngẫu nhiên» từng người (ngẫu nhiên hoá thứ tự chuyển của cụm — CONSORT-SW 13a). Mã lạ ⇒ mẫu
    của mã chuỗi."""
    bc = VB.mau_so_do_luong("rct", bien_the="crossover")
    assert {h["nhanh"] for h in bc} - {""} == {"Can thiệp trước", "Chứng trước"}
    assert "Nhận can thiệp theo phân bổ ở giai đoạn 2" in {h["buoc"] for h in bc}
    sw = VB.mau_so_do_luong("rct", bien_the="stepped_wedge")
    assert {h["nhanh"] for h in sw} - {""} == {"Can thiệp", "Chứng"}
    assert "Phân bổ ngẫu nhiên" not in {h["buoc"] for h in sw}
    assert "Nhận điều kiện theo lịch đã phân bổ" in {h["buoc"] for h in sw}
    assert VB.mau_so_do_luong("rct", bien_the="la") == VB.mau_so_do_luong("rct") != sw
    assert BTTK.mau_so_do_luong(_meta("crossover")) == "crossover"
    assert BTTK.mau_so_do_luong(_meta("stepped_wedge")) == "stepped_wedge"
    assert BTTK.mau_so_do_luong({}) is None


def test_so_do_bac_thang_ban_thao_khong_chen_so_bang_de_cuong():
    """Bản thảo G7 dùng lại bảng sơ đồ với `nhan=None`: không chen «Bảng 4.1» của đề cương vào chuỗi bảng của bài báo;
    số sai/thiếu ⇒ [] (không vẽ sơ đồ bịa)."""
    de_cuong = SDC.so_do_bac_thang(24, 4)
    assert any(d.startswith("**Bảng 4.1. Sơ đồ thiết kế bậc thang: 4 trình tự × 5 giai đoạn, 24 cụm") for d in de_cuong)
    bt = SDC.so_do_bac_thang(24, 4, nhan=None)
    assert any(d.startswith("**Sơ đồ thiết kế bậc thang: 4 trình tự × 5 giai đoạn") for d in bt)
    assert not any("Bảng 4.1" in d for d in bt) and "| 1 (6 cụm) | Chứng | Can thiệp |" in "\n".join(bt)
    assert SDC.so_do_bac_thang(None, 4, nhan=None) == SDC.so_do_bac_thang(3, 4, nhan=None) == []


def _meta_sw(**g7: str) -> dict:
    return {"gate_params": {
        "G1": {"design": "rct", "inclusion_criteria": ["Tuổi từ 18"], "exclusion_criteria": ["Mang thai"],
               "bien_the_thiet_ke": {"ma": "stepped_wedge", "co_mau": {"tham_so": {"so_cum": 24, "so_buoc": 4}}}},
        "G7": dict(g7)}}


def test_khoi_bac_thang_g7_chep_du_kien_da_chot(tmp_path):
    """Phương pháp: câu dẫn văn xuôi + bảng sơ đồ (tiêu đề in đậm không đánh số là TÊN MỤC với K18 — không tự là bằng
    chứng «sơ đồ thiết kế»), tiêu chuẩn chọn người trong cụm. Kết quả: lời khai tác giả về tiến độ thực tế. Không có tóm
    tắt G6 ⇒ mẫu số, ước lượng theo giai đoạn và số phân tích ở tóm tắt giữ ô [CẦN]."""
    meta = _meta_sw(step_schedule_actual="Bốn bước bắt đầu đúng lịch vào 01/09/2027 và 01/03/2028")
    r = G7._khoi_bac_thang_g7(tmp_path, "X", meta, meta["gate_params"]["G1"], None)
    pp = "\n".join(r["phuong_phap_3"])
    assert "sơ đồ thiết kế dưới đây ghi điều kiện của từng trình tự ở mỗi giai đoạn" in pp
    assert "| 4 (6 cụm) |" in pp and "Bảng 4.1" not in pp
    assert "*Tiêu chuẩn chọn người tham gia trong mỗi cụm:* tiêu chí nhận — tuổi từ 18; tiêu chí loại — mang thai" in pp
    kq = "\n".join(r["ket_qua"])
    assert "*Tiến độ triển khai thực tế:* Bốn bước bắt đầu đúng lịch vào 01/09/2027 và 01/03/2028." in kq
    assert all("[CẦN" in d for d in r["ket_qua"] if d.startswith(("*Mẫu số", "*Ước lượng theo giai đoạn")))
    assert any(d.startswith("**Numbers analysed:** [CẦN") for d in r["tom_tat"])


def test_khoi_bac_thang_g7_vang_du_kien_la_o_can_va_khong_phai_bac_thang_la_rong(tmp_path):
    """Vắng lời khai tiến độ ⇒ ô [CẦN] cùng nhãn (K18 vẫn báo 14a thiếu); vắng số cụm/số bước ⇒ không vẽ sơ đồ, ô [CẦN];
    đề tài không phải bậc thang ⇒ mọi khoá rỗng."""
    meta = _meta_sw()
    meta["gate_params"]["G1"]["bien_the_thiet_ke"].pop("co_mau")
    r = G7._khoi_bac_thang_g7(tmp_path, "X", meta, meta["gate_params"]["G1"], None)
    assert any(d.startswith("*Tiến độ triển khai thực tế:* [CẦN") for d in r["ket_qua"])
    assert any(d.startswith("*Sơ đồ thiết kế bậc thang:* [CẦN") for d in r["phuong_phap_3"])
    assert not any(d.startswith("|") for d in r["phuong_phap_3"])
    khac = _meta("crossover")
    assert G7._khoi_bac_thang_g7(tmp_path, "X", khac, khac["gate_params"]["G1"], None) == {
        k: [] for k in ("tom_tat", "phuong_phap_3", "phuong_phap", "ket_qua")}


def _ghi_so_luong(out: Path, st: str, bien_the: str, so: dict, nhanh: dict) -> None:
    """Sổ sàng lọc theo mẫu của biến thể: hộp gốc lấy `so[buoc]`, hộp nhánh lấy lần lượt `nhanh[ten]`; lý do đầu tiên
    mang toàn bộ số của hộp loại."""
    dem: dict = {}
    with (out / f"SO_DO_LUONG_{st}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["buoc", "n", "loai", "nhanh", "ly_do"])
        for h in VB.mau_so_do_luong("rct", bien_the=bien_the):
            nh = h["nhanh"]
            if nh:
                i = dem.get(nh, 0)
                dem[nh] = i + 1
                n = nhanh[nh][i]
            else:
                n = so[h["buoc"]]
            ly = "; ".join(f"{x.split(':')[0].strip()}: {n if j == 0 else 0}"
                           for j, x in enumerate(h["ly_do"].split(";")) if x.strip()) if h["ly_do"] else ""
            w.writerow([h["buoc"], n, h["loai"], nh, ly])


def test_khoi_tuyen_chon_bac_thang_theo_dieu_kien_khong_phan_bo_ca_nhan(tmp_path):
    """§1 Tuyển chọn của bậc thang: nhánh là ĐIỀU KIỆN, câu phân bổ nói người được tuyển theo lịch chuyển của cụm —
    không «được phân bổ ngẫu nhiên vào nhóm» (từng người không được ngẫu nhiên hoá)."""
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta_sw()), encoding="utf-8", newline="\n")
    _ghi_so_luong(tmp_path, "X", "stepped_wedge",
                  {"Đánh giá đủ tiêu chuẩn": 1593, "Loại trừ": 292, "Được tuyển vào nghiên cứu": 1301},
                  {"Can thiệp": [649, 23, 626, 26, 600], "Chứng": [652, 19, 633, 33, 600]})
    k = G7.doc_so_do_luong_g7(tmp_path, "X")
    assert k, "sổ sàng lọc bậc thang đủ số và khớp số học phải dùng được"
    assert G7._nhan_nhanh_luong_g7(tmp_path) == "điều kiện"
    kt = "\n".join(G7.khoi_tuyen_chon_g7(k, "rct", None, G7._nhan_nhanh_luong_g7(tmp_path),
                                         G7._cau_phan_bo_luong_g7(tmp_path)))
    assert "được tuyển theo lịch chuyển đã phân bổ ngẫu nhiên của cụm" in kt
    assert "649" in kt and "điều kiện" in kt and "được phân bổ ngẫu nhiên vào nhóm" not in kt


def test_bat_cheo_theo_giai_doan_chi_khi_cong_thuc_nua_hieu_da_duyet():
    """G6 bắt chéo: kết cục ở TỪNG giai đoạn của từng trình tự (CONSORT crossover 2019 17a) — chỉ khi kết cục chính là
    biến phái sinh có công thức đúng dạng «(A - B) / 2»; tập mô tả = người đủ kết cục hai giai đoạn. Công thức khác hay
    thiếu cột ⇒ None (không đoán cột giai đoạn từ tên)."""
    df = pd.DataFrame({"trinh_tu": [1, 1, 0, 0, 0], "hatt_gd1": [80, 82, 90, None, 88],
                       "hatt_gd2": [86, 88, 84, 85, 82]})
    ps = {"bien": {"hieu": {"cong_thuc": "(hatt_gd1 - hatt_gd2) / 2"}}}
    r = RSA.bat_cheo_theo_giai_doan(df, "hieu", "trinh_tu", ps)
    assert r["n"] == 4 and r["cot_giai_doan"] == ["hatt_gd1", "hatt_gd2"]
    assert r["trinh_tu"]["1"]["giai_doan_1"] == {"n": 2, "mean": 81.0, "sd": 1.414}
    assert r["trinh_tu"]["0"]["giai_doan_2"]["mean"] == 83.0
    for ct in ("hatt_gd1 - hatt_gd2", "(hatt_gd1 - hatt_gd2)", "(a - b) / 2"):
        assert RSA.bat_cheo_theo_giai_doan(df, "hieu", "trinh_tu", {"bien": {"hieu": {"cong_thuc": ct}}}) is None
    assert RSA.bat_cheo_theo_giai_doan(df, "hieu", "trinh_tu", None) is None


# ──── Phần 7 — CONSORT 2025 22a/25 theo ĐƠN VỊ của biến thể (05/12/2026, trọn vòng rct_buoc_thang trượt 22a, 25) ────
# CONSORT-SW 2018 mục 13a/15: «for each treatment condition or allocated sequence»; CONSORT crossover 2019 mục 13a:
# «separately for each sequence and period», mục 15: «by sequence and period» (Hemming 2018 PMID 30413417; Dwan 2019
# PMID 31366597 — nguyên văn đọc từ toàn văn PMC).
_DAU_SW = MD_SW.split("## KẾT QUẢ")[0]
_KQ_SW = (
    "## KẾT QUẢ\n\n"
    "1302 người được tuyển theo lịch chuyển đã phân bổ ngẫu nhiên của cụm: 649 người vào điều kiện can thiệp và 653 "
    "người vào điều kiện chứng.\n\n"
    "*Điều kiện can thiệp:* Không nhận điều kiện theo lịch đã phân bổ: 23 người, vì cụm chuyển lệch lịch. Nhận điều "
    "kiện theo lịch đã phân bổ: 626 người.\n\n"
    "1200 người được đưa vào phân tích (600 người ở điều kiện can thiệp, 600 người ở điều kiện chứng).\n\n"
    "*Bảng 1. Đặc điểm nền người tham gia*\n\n| Đặc điểm | Can thiệp | Chứng |\n|---|---|---|\n| Tuổi | 61 | 62 |\n"
    "| Huyết áp tâm thu | 150 | 151 |\n")  # 30/12/2026: chuẩn đòi cả đặc điểm lâm sàng
_DAU_BC = MD_BC.split("## KẾT QUẢ")[0]
_KQ_BC = (
    "## KẾT QUẢ\n\n"
    "120 người được phân bổ ngẫu nhiên: 60 người vào trình tự sáng trước và 60 người vào trình tự tối trước.\n\n"
    "Theo từng trình tự và giai đoạn: trình tự sáng trước — 58 người nhận can thiệp ở giai đoạn 1, 55 người ở giai "
    "đoạn 2; 109 người được phân tích.\n\n"
    "*Bảng 1. Đặc điểm nền theo từng trình tự*\n\n| Đặc điểm | Sáng trước | Tối trước |\n|---|---|---|\n"
    "| Tuổi | 58 | 59 |\n| Huyết áp tâm thu | 150 | 151 |\n")


def _consort(md: str, bien_the) -> dict:
    return {r.ma: r for r in TBT.doi_chieu_ban_thao(md, "rct", bien_the=bien_the)["ket_qua"]
            if r.chuan == "CONSORT 2025" and r.ma in ("22a", "25")}


@pytest.mark.parametrize("md,bt", [(_DAU_SW + _KQ_SW, "stepped_wedge"), (_DAU_BC + _KQ_BC, "crossover")])
def test_consort_2025_22a_25_theo_don_vi_bien_the_la_dat(md, bt):
    """Bản thảo báo theo điều kiện (bậc thang) / trình tự và giai đoạn (bắt chéo) ⇒ CONSORT 2025 22a, 25 đạt."""
    kq = _consort(md, bt)
    assert {m: (kq[m].trang_thai, kq[m].thieu) for m in kq} == {"22a": ("dat", []), "25": ("dat", [])}


@pytest.mark.parametrize("md", [_DAU_SW + _KQ_SW, _DAU_BC + _KQ_BC])
def test_consort_2025_khong_khai_bien_the_van_doi_nhom(md):
    """Đơn vị biến thể chỉ áp khi biến thể được khai — RCT song song vẫn đòi «theo từng nhóm» (mẫu chung không nới)."""
    kq = _consort(md, None)
    assert "theo từng nhóm" in kq["22a"].thieu and "theo nhóm" in kq["25"].thieu


def test_consort_2025_22a_bac_thang_chi_co_khong_nhan_la_thieu():
    """Bậc thang: chỉ có hộp «Không nhận điều kiện…» (không có số NHẬN điều kiện dự định) ⇒ 22a thiếu."""
    md = _DAU_SW + _KQ_SW.replace(" Nhận điều kiện theo lịch đã phân bổ: 626 người.", "")
    assert _consort(md, "stepped_wedge")["22a"].thieu == ["số nhận điều kiện dự định"]


def test_consort_2025_22a_bat_cheo_thieu_giai_doan_la_thieu():
    """Bắt chéo: số theo trình tự nhưng không tách giai đoạn ⇒ 22a thiếu (CONSORT crossover 13a «each sequence AND
    period»)."""
    md = _DAU_BC + _KQ_BC.replace(
        "Theo từng trình tự và giai đoạn: trình tự sáng trước — 58 người nhận can thiệp ở giai đoạn 1, 55 người ở giai "
        "đoạn 2; 109 người được phân tích.", "58 người nhận can thiệp; 109 người được phân tích.")
    assert _consort(md, "crossover")["22a"].thieu == ["theo từng trình tự và giai đoạn"]


def test_consort_bien_the_rao_ten_yeu_to(monkeypatch):
    """Yếu tố thay theo biến thể phải có ở mục gốc — đổi tên yếu tố của `_CONSORT` mà quên bảng biến thể thì nổ ngay,
    không âm thầm giữ mẫu «nhóm»."""
    for bt in TBT._CONSORT_BIEN_THE:
        ten = {m.ma: {y.ten for y in m.yeu_to} for m in TBT._muc_consort(bt)}
        for ma, (_tc, doi) in TBT._CONSORT_BIEN_THE[bt].items():
            assert {y.ten for y in doi.values()} <= ten[ma]
    monkeypatch.setitem(TBT._CONSORT_BIEN_THE, "zz", {"25": ("x", {"không có yếu tố này": TBT._y("a", "b")})})
    with pytest.raises(AssertionError):
        TBT._muc_consort("zz")


# ──── Phần 8 — CONSORT 2025 24a theo đơn vị của biến thể (05/12/2026, trọn vòng bậc thang/bắt chéo 24a đạt giả) ────
# Bậc thang: sổ không có hộp «Nhận can thiệp…» mà là «Nhận điều kiện theo lịch đã phân bổ» ⇒ khối «can thiệp như đã
# triển khai» không in, 24a đạt nhờ câu MẪU SỐ «… không lọc theo tuân thủ» (mục 16). Bắt chéo: khối in «người ở NHÓM can
# thiệp trước», chỉ giai đoạn 1 — câu đó làm 22a/25 «theo nhóm» đạt giả.
_SO_BC = {"Đánh giá đủ tiêu chuẩn": 106, "Loại trừ": 21, "Phân bổ ngẫu nhiên": 85}
_NHANH_BC = {"Can thiệp trước": [42, 1, 41, 2, 39, 2, 37], "Chứng trước": [43, 2, 41, 2, 39, 2, 37]}
_SO_SW = {"Đánh giá đủ tiêu chuẩn": 1593, "Loại trừ": 292, "Được tuyển vào nghiên cứu": 1301}
_NHANH_SW = {"Can thiệp": [649, 23, 626, 26, 600], "Chứng": [652, 19, 633, 33, 600]}


def _so_bien_the(tmp_path: Path, bien_the: str) -> Path:
    meta = _meta_sw() if bien_the == "stepped_wedge" else _meta(bien_the)
    (tmp_path / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    so, nhanh = (_SO_SW, _NHANH_SW) if bien_the == "stepped_wedge" else (_SO_BC, _NHANH_BC)
    _ghi_so_luong(tmp_path, "X", bien_the, so, nhanh)
    assert G7.doc_so_do_luong_g7(tmp_path, "X"), "sổ sàng lọc biến thể đủ số và khớp số học phải dùng được"
    return tmp_path


def test_can_thiep_thuc_te_bac_thang_theo_dieu_kien(tmp_path):
    """Bậc thang: khối 24a lấy hộp «Nhận điều kiện theo lịch đã phân bổ», báo theo ĐIỀU KIỆN (không phải nhóm)."""
    d = _so_bien_the(tmp_path, "stepped_wedge")
    assert G7._can_thiep_thuc_te_g7(d, "X") == [
        "**Can thiệp như đã thực hiện:**  ",
        "*Can thiệp theo từng điều kiện như đã triển khai:* 626/649 người ở điều kiện can thiệp; 633/652 người ở điều "
        "kiện chứng thực tế nhận đúng điều kiện theo lịch đã phân bổ (sổ sàng lọc).  ", ""]


def test_can_thiep_thuc_te_bat_cheo_theo_trinh_tu_va_giai_doan(tmp_path):
    """Bắt chéo: khối 24a báo theo TRÌNH TỰ, đủ CẢ HAI giai đoạn — không «nhóm», không chỉ giai đoạn 1."""
    d = _so_bien_the(tmp_path, "crossover")
    dong = G7._can_thiep_thuc_te_g7(d, "X")[1]
    assert dong == ("*Can thiệp theo từng trình tự như đã triển khai:* trình tự can thiệp trước: 41/42 người ở giai "
                    "đoạn 1, 39/42 người ở giai đoạn 2; trình tự chứng trước: 41/43 người ở giai đoạn 1, 39/43 người "
                    "ở giai đoạn 2 thực tế nhận đúng can thiệp theo phân bổ (sổ sàng lọc).  ")
    assert "nhóm" not in dong


_MAU_SO_24A = ("Phân tích kết cục chính trên toàn bộ người được tuyển, theo điều kiện của cụm ở giai đoạn vào nghiên "
               "cứu, không lọc theo tuân thủ.")


def _muc_24a(md: str, bien_the) -> object:
    return next(r for r in TBT.doi_chieu_ban_thao(md, "rct", bien_the=bien_the)["ket_qua"]
                if r.chuan == "CONSORT 2025" and r.ma == "24a")


@pytest.mark.parametrize("cau", [
    _MAU_SO_24A, _MAU_SO_24A.replace("không lọc theo tuân thủ", "bất kể tuân thủ"),
    # 25/12/2026: mẫu 24a đòi có SỐ đi sau «tuân thủ» ⇒ hai câu trên không còn thử được chỗ chặn; câu có số mới thử được
    _MAU_SO_24A.replace("không lọc theo tuân thủ.", "không lọc theo tuân thủ (1.200 người)."),
    _MAU_SO_24A.replace("không lọc theo tuân thủ.", "bất kể tuân thủ: 1.200 người.")])
def test_24a_cau_mau_so_khong_lam_bang_chung(cau):
    """«tuân thủ» sau «lọc theo»/«bất kể» là câu MẪU SỐ của phân tích (mục 16), không nói can thiệp đã thực hiện ra
    sao ⇒ 24a thiếu."""
    md = _DAU_SW + _KQ_SW + "\n" + cau + "\n"
    assert _muc_24a(md, "stepped_wedge").thieu == ["thực hiện thực tế/tuân thủ"]


@pytest.mark.parametrize("bt", ["stepped_wedge", "crossover"])
def test_24a_khoi_g7_bien_the_la_bang_chung(tmp_path, bt):
    """Khối G7 «can thiệp như đã triển khai» của biến thể đặt vào chương Kết quả ⇒ 24a đạt (cùng câu mẫu số).

    25/12/2026: câu «58 người nhận can thiệp ở giai đoạn 1» của mẫu bắt chéo tự nó đã là bằng chứng ⇒ bỏ câu ấy, để
    phép thử chỉ còn khối G7 làm bằng chứng; bỏ luôn khối thì mục phải thiếu."""
    d = _so_bien_the(tmp_path, bt)
    dau, kq = (_DAU_SW, _KQ_SW) if bt == "stepped_wedge" else (_DAU_BC, _KQ_BC)
    than = dau + kq.replace("58 người nhận can thiệp ở giai đoạn 1, 55 người ở giai đoạn 2; ", "") + "\n"
    than += _MAU_SO_24A + "\n\n"
    assert _muc_24a(than, bt).thieu == ["thực hiện thực tế/tuân thủ"]
    md = than + "\n".join(G7._can_thiep_thuc_te_g7(d, "X")) + "\n"
    r = _muc_24a(md, bt)
    assert r.trang_thai == "dat" and "như đã triển khai" in r.bang_chung[0], r.bang_chung
