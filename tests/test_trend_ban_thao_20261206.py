"""TREND 2004 ở bản thảo G7 cho biến thể can thiệp không ngẫu nhiên — 06/12/2026.

Vì sao có tệp này: PR #534 cho K18 (bản thảo) cộng chuẩn báo cáo RIÊNG của biến thể thiết kế. Trọn vòng
`cohort_truoc_sau` (trước–sau không nhóm chứng — chuẩn của biến thể là TREND 2004, Des Jarlais DC và cs. Am J Public
Health 2004;94(3):361-6, PMID 14998794) đỏ ở CI: bản thảo thiếu TREND 2, 4, 5, 6, 8, 9, 16, 18, 19 và báo cáo tổng hợp
thiếu 4, 6, 8, 9, 16, 18, 19 — dù đề cương nộp đạt đủ các mục này (K17). Nguyên nhân gốc kép:

1. Bộ sinh G7 không chép các dữ kiện TREND mà bộ sinh đề cương nộp đã dùng (khung lý thuyết, điều kiện so sánh và các
   yếu tố can thiệp G1, câu phân bổ của sổ biến thể, làm mù, bảo đảm chất lượng đo) và không viết quần thể phân tích
   (SAP §4), phân tích định trước/thăm dò (đặc tả SAP G6), biến cố bất lợi (lời khai tác giả từ sổ biến cố). Báo cáo
   tổng hợp lấy chương Phương pháp/Kết quả từ bản thảo nên thiếu theo.
2. TREND 5 dùng tiêu chí ĐỀ CƯƠNG (dòng liệt kê «Mục tiêu cụ thể» mở bằng động từ) cho bài báo — bài báo nêu mục tiêu
   bằng câu văn xuôi cuối Giới thiệu, như STROBE 3 đã có tiêu chí bài báo riêng.

Sau khi vá, trọn vòng còn ba mục «chưa đo» (TREND 1, 20, 22 — mục «chỉ áp khi viết bài báo», bảng đề cương không có
yếu tố, K18 không có tiêu chí bài báo) mà chốt giả lập không tính là trượt. Vá tại nguồn theo đúng gạch đầu dòng Bảng 1
bản gốc (PMC1448256): mục 1 — tóm tắt nêu cách phân bổ đơn vị vào can thiệp và quần thể đích (bộ sinh G7 chép câu phân
bổ của sổ biến thể vào dòng «Allocation»); mục 20 — diễn giải xét giả thuyết, sai lệch, độ chính xác, đa phân tích; cơ
chế can thiệp; thành công, rào cản và mức trung thành khi triển khai; hàm ý; mục 22 — chứng cứ hiện có VÀ lý thuyết
hiện hành. Ba ô diễn giải là nhận định của tác giả: bộ sinh để trống, kịch bản giả lập điền như tác giả.

Bộ test kiểm từng đường: khối `_khoi_trend_g7` (kích hoạt đúng biến thể, chép đúng dữ kiện, ô [CẦN] khi vắng), nối dây
vào `khoi_chuan_bao_cao_g7`, tiêu chí bài báo TREND 1, 5, 20, 22 của K18 (giả thuyết vẫn bắt buộc; tiêu chí đề cương
K17 giữ nguyên), lời khai biến cố bất lợi và lời diễn giải của kịch bản trước–sau. Nội dung bản thảo đầy đủ đạt từng
mục TREND được đo bằng trọn vòng CI (`kiem_gia_lap_16 --kich-ban cohort_truoc_sau`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

STUDY = "ZZTEST-TREND"

#: dữ kiện G1 của kịch bản trước–sau (chép rút gọn từ `gia_lap_bien_the_kho._ho_so_truoc_sau`)
G1_DU = {
    "design": "cohort", "bien_the_thiet_ke": {"ma": "before_after"},
    "comparator": "Lần đo lúc vào chương trình của chính người đó",
    "intervention_provider": "Điều dưỡng chương trình đo lại huyết áp; bác sĩ điều trị chỉnh thuốc theo phác đồ",
    "intervention_delivery": "Trực tiếp, từng người, tại mỗi lần tái khám",
    "intervention_setting": "Phòng khám ngoại trú bệnh viện",
    "intervention_dose_adherence": "Tái khám mỗi tháng trong 6 tháng; điều dưỡng gọi nhắc trước mỗi hẹn",
    "blinding": "Không làm mù người tham gia vì chương trình áp dụng công khai; người đo không xem lần đo trước",
    "critical_to_quality": "Máy đo tự động đã được kiểm định độ chính xác và hiệu chuẩn trước khi tuyển",
}
LY_THUYET = "Đánh giá chương trình cải tiến chất lượng — không dựa trên khung lý thuyết hành vi"
BAT_LOI = "Sổ biến cố ghi nhận 3 người nhập viện và 1 người ngất; không biến cố nào do chương trình"


def _ghi_meta(tmp_path: Path, g1: dict, meta_them: dict | None = None, g7: dict | None = None) -> Path:
    out = tmp_path / STUDY
    out.mkdir(parents=True, exist_ok=True)
    meta = {"gate_params": {"G1": g1, **({"G7": g7} if g7 else {})}, **(meta_them or {})}
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return out


def _khoi(out: Path) -> dict:
    meta = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    return G7._khoi_trend_g7(out, STUDY, meta, meta["gate_params"]["G1"], "cohort")


# ── (1) kích hoạt đúng biến thể
def test_khoi_trend_rong_khi_bien_the_khong_khai_trend(tmp_path):
    """Không khai biến thể, hoặc biến thể có chuẩn riêng khác TREND (bậc thang: CONSORT-SW) ⇒ mọi khoá rỗng — bản thảo
    của các thiết kế đó không đổi."""
    for g1 in ({"design": "cohort"}, {"design": "rct", "bien_the_thiet_ke": {"ma": "stepped_wedge"}}):
        ra = _khoi(_ghi_meta(tmp_path / str(len(g1)), g1))
        assert ra and not any(ra.values()), ra


# ── (2) chép đúng dữ kiện, ô [CẦN] khi vắng
def test_khoi_trend_chep_du_kien_g1_dac_ta_va_loi_khai(tmp_path):
    """Đủ dữ kiện ⇒ mỗi yếu tố TREND một dòng mang ĐÚNG giá trị đã chốt, không ô chờ: lý thuyết (mục 2, văn xuôi không
    nhãn nghiêng ở Giới thiệu), điều kiện so sánh và các yếu tố can thiệp (4), câu phân bổ của sổ biến thể (8), làm mù
    (9), chất lượng đo (6), biến cố bất lợi từ lời khai tác giả (19); câu nêu báo cáo theo TREND 2004 kèm nguồn."""
    ra = _khoi(_ghi_meta(tmp_path, G1_DU, {"theoretical_framework_not_applicable": LY_THUYET},
                         {"adverse_events_actual": BAT_LOI}))
    gt = "\n".join(ra["gioi_thieu"])
    assert LY_THUYET in gt and "*" not in gt and "[CẦN" not in gt
    pp3 = "\n".join(ra["phuong_phap_3"])
    assert "TREND 2004" in pp3 and "PMID 14998794" in pp3
    for k in ("comparator", "intervention_provider", "intervention_delivery", "intervention_setting",
              "intervention_dose_adherence", "blinding"):
        assert G1_DU[k] in pp3, k
    assert "*Đơn vị và cách phân bổ:* không phân bổ — " in pp3 and "trước–sau ghép cặp" in pp3
    assert "[CẦN" not in pp3
    assert G1_DU["critical_to_quality"] in "\n".join(ra["phuong_phap"])
    kq = "\n".join(ra["ket_qua"])
    assert f"*Biến cố bất lợi và tác dụng ngoài ý muốn:* {BAT_LOI}." in kq
    tt = "\n".join(ra["tom_tat"])
    assert "**Allocation:** không phân bổ — " in tt and "[CẦN" not in tt


def test_khoi_trend_o_can_khi_vang_du_kien(tmp_path):
    """Vắng dữ kiện ⇒ ô [CẦN — …] cùng dòng nhãn cho TỪNG yếu tố (K18 vẫn báo thiếu), không câu nào dựng thay; không có
    hợp đồng SAP/đặc tả G6 ⇒ quần thể phân tích và định trước/thăm dò là ô chờ (không đoán từ chữ SAP)."""
    ra = _khoi(_ghi_meta(tmp_path, {"design": "cohort", "bien_the_thiet_ke": {"ma": "before_after"}}))
    assert "[CẦN —" in ra["gioi_thieu"][0]
    for nhan in ("Điều kiện so sánh", "Người thực hiện can thiệp", "Cách và đơn vị chuyển tải", "Nơi chuyển tải",
                 "Liều lượng, thời lượng và hoạt động tăng tuân thủ", "Làm mù"):
        assert f"*{nhan}:* [CẦN —" in "\n".join(ra["phuong_phap_3"]), nhan
    assert "*Bảo đảm chất lượng đo lường:* [CẦN —" in "\n".join(ra["phuong_phap"])
    kq = "\n".join(ra["ket_qua"])
    for nhan in ("Quần thể phân tích", "Phân tích định trước và thăm dò", "Biến cố bất lợi và tác dụng ngoài ý muốn"):
        assert f"*{nhan}:* [CẦN —" in kq, nhan


def test_khoi_trend_dien_giai_luon_la_o_cho_tac_gia(tmp_path):
    """TREND 20, 22 là NHẬN ĐỊNH của nhóm tác giả: kể cả khi đủ mọi dữ kiện, ba ô diễn giải cuối §6 Bàn luận vẫn là ô
    [CẦN] có nhãn — máy không viết thay."""
    ra = _khoi(_ghi_meta(tmp_path, G1_DU, {"theoretical_framework_not_applicable": LY_THUYET},
                         {"adverse_events_actual": BAT_LOI}))
    bl = "\n".join(ra["ban_luan_ap_dung"])
    assert "TREND 2004 (mục 20, 22)" in bl
    for nhan in _NHAN_DIEN_GIAI:
        assert f"*{nhan}:* [CẦN —" in bl, nhan


_NHAN_DIEN_GIAI = ("Diễn giải xét kỳ vọng định trước, sai lệch và độ chính xác",
                   "Thành công, rào cản và mức trung thành khi triển khai",
                   "Kết quả trong bối cảnh chứng cứ và lý thuyết hiện hành")


# ── (3) nối dây vào khối chuẩn báo cáo của bản thảo
def test_khoi_chuan_bao_cao_g7_goi_khoi_trend(tmp_path):
    """`khoi_chuan_bao_cao_g7` (khối G7 chèn vào bản thảo theo chỗ đặt) mang các dòng TREND của biến thể trước–sau."""
    out = _ghi_meta(tmp_path, G1_DU, {"theoretical_framework_not_applicable": LY_THUYET})
    ra = G7.khoi_chuan_bao_cao_g7(out, STUDY, "cohort")
    assert LY_THUYET in "\n".join(ra["gioi_thieu"])
    assert G1_DU["intervention_provider"] in "\n".join(ra["phuong_phap_3"])
    assert "*Quần thể phân tích:*" in "\n".join(ra["ket_qua"])
    assert "**Allocation:**" in "\n".join(ra["tom_tat"])
    assert "TREND 2004 (mục 20, 22)" in "\n".join(ra["ban_luan_ap_dung"])


# ── (4) tiêu chí bài báo TREND 5
_MD = ("# Kiểm soát huyết áp trước và sau chương trình: nghiên cứu trước–sau không nhóm chứng\n\n"
       "## TÓM TẮT CÓ CẤU TRÚC\n\n**Objective:** Ước lượng thay đổi tỷ lệ kiểm soát huyết áp.\n\n"
       "## I. GIỚI THIỆU\n\nTỷ lệ kiểm soát huyết áp còn thấp[1].\n\n{muc_tieu}\n\n"
       "## II. PHƯƠNG PHÁP\n\nNghiên cứu trước–sau không nhóm chứng, tiến cứu.\n\n"
       "## III. KẾT QUẢ\n\n[CẦN — số liệu]\n")
_MUC_TIEU = "Nghiên cứu này nhằm ước lượng thay đổi tỷ lệ kiểm soát huyết áp sau 6 tháng so với lúc vào."
_GIA_THUYET = " Chúng tôi giả thuyết rằng tỷ lệ kiểm soát sau 6 tháng khác tỷ lệ lúc vào."


def _trend(md: str, ma: str):
    kq = TBT.doi_chieu_ban_thao(md, "cohort", bien_the="before_after")
    return next(r for r in kq["ket_qua"] if r.chuan == "TREND 2004" and r.ma == ma)


def test_k18_trend_5_nhan_muc_tieu_van_xuoi_cua_bai_bao():
    """Bài báo nêu mục tiêu bằng câu văn xuôi cuối Giới thiệu ⇒ TREND 5 đạt khi có cả giả thuyết; thiếu giả thuyết ⇒
    vẫn THIẾU (bảng gốc TREND đòi «objectives and hypotheses» — không nới như STROBE 3)."""
    assert _trend(_MD.format(muc_tieu=_MUC_TIEU + _GIA_THUYET), "5").trang_thai == "dat"
    r = _trend(_MD.format(muc_tieu=_MUC_TIEU), "5")
    assert r.trang_thai == "thieu" and any("giả thuyết" in str(x) for x in r.thieu), r


def test_k17_trend_5_de_cuong_giu_tieu_chi_dong_liet_ke():
    """Tiêu chí ĐỀ CƯƠNG không đổi: mục tiêu cụ thể là dòng liệt kê mở bằng động từ (`TC.MUC_TIEU_CU_THE`); tiêu chí bài
    báo dùng chung một hằng với STROBE 3."""
    muc = next(m for m in K.danh_sach_muc("TREND 2004", "cohort") if m.ma == "5")
    assert muc.yeu_to[0].mau == TC.MUC_TIEU_CU_THE
    assert TBT._GHI_DE[("TREND 2004", "5")]["yeu_to"][0].mau == TBT.MUC_TIEU_CU_THE_BT
    assert TBT._GHI_DE[("STROBE 2007", "3")]["yeu_to"][0].mau == TBT.MUC_TIEU_CU_THE_BT


# ── (5) lời khai của kịch bản trước–sau
def test_kich_ban_truoc_sau_khai_bien_co_bat_loi_truoc_g7():
    """Kịch bản trước–sau khai `adverse_events_actual` cho vai tác giả G7 và khoá nằm trong hằng khoá bộ sinh đọc ⇒ bộ
    giả lập khai TRƯỚC lượt sinh bản thảo (`_khai_truoc_ban_thao`); khung lý thuyết là khoá đặc tả PI khai trước G7."""
    hs = BTK.kich_ban_kho()["thuan_tap_truoc_sau"]["ho_so_tron_vong"]
    assert "sổ biến cố" in hs["tac_gia_G7"]["adverse_events_actual"]
    assert "adverse_events_actual" in G7.KHOA_TAC_GIA_BAN_THAO
    assert hs["dac_ta_G10"]["theoretical_framework_not_applicable"]
    assert "theoretical_framework_not_applicable" in G7.KHOA_DAC_TA_BAN_THAO


def test_kich_ban_truoc_sau_dien_ba_o_dien_giai_dung_vai_tac_gia(tmp_path):
    """Ba ô diễn giải của bản thảo G7 được bộ giả lập xếp «đúng vai — tác giả viết» bằng lời của kịch bản, KHÔNG bị
    bảng giá trị đã chốt chiếm (nhãn có chữ «giả thuyết» từng sẽ bị điền giả thuyết G0 — «hỏi lại điều đã chốt»)."""
    ra = _khoi(_ghi_meta(tmp_path, G1_DU))
    van = "\n".join(ra["ban_luan_ap_dung"])
    hs = BTK.kich_ban_kho()["thuan_tap_truoc_sau"]["ho_so_tron_vong"]
    meta = {"gate_params": {"G0": {"hypothesis_h0": "Tỷ lệ bằng nhau", "hypothesis_h1": "Tỷ lệ khác nhau"},
                            "G1": G1_DU}}
    cac_o = GL.phan_loai_o(van, "G7", "G7_A8.md", meta, {}, "cohort", list(hs["tra_loi_G7"]) + list(GL.TRA_LOI_CHUNG),
                           {})
    assert len(cac_o) == 3, cac_o
    for o in cac_o:
        assert o["loai"] == "moi_dung_vai", o
    dien = GL.dien_o(van, cac_o)
    assert "giả thuyết" in dien and "trung thành" in dien and "lý thuyết" in dien


# ── (6) tiêu chí bài báo TREND 1, 20, 22
_MD_TT = ("# Kiểm soát huyết áp: nghiên cứu trước–sau không nhóm chứng\n\n## TÓM TẮT CÓ CẤU TRÚC\n\n"
          "**Design:** Nghiên cứu trước–sau không nhóm chứng.  \n**Participants:** {pt}  \n{phan_bo}\n\n"
          "## I. GIỚI THIỆU\n\nTỷ lệ kiểm soát còn thấp[1].\n")
_PHAN_BO = "**Allocation:** không phân bổ — mọi người đủ tiêu chuẩn đều nhận can thiệp; so sánh trong người.  "


def test_k18_trend_1_tom_tat_neu_phan_bo_va_quan_the():
    """TREND 1: tóm tắt nêu cách phân bổ đơn vị (câu «không phân bổ — …» của thiết kế một nhóm vẫn là thông tin phân
    bổ) và quần thể đích; thiếu dòng phân bổ hoặc nhãn quần thể còn ô trống ⇒ THIẾU đúng yếu tố."""
    pt = "Người từ 18 tuổi tăng huyết áp điều trị ngoại trú"
    assert _trend(_MD_TT.format(pt=pt, phan_bo=_PHAN_BO), "1").trang_thai == "dat"
    r = _trend(_MD_TT.format(pt=pt, phan_bo=""), "1")
    assert r.trang_thai == "thieu" and r.thieu == ["cách phân bổ đơn vị vào can thiệp"], r
    r = _trend(_MD_TT.format(pt="[CẦN — tiêu chí nhận]", phan_bo=_PHAN_BO), "1")
    assert r.trang_thai == "thieu" and r.thieu == ["quần thể đích hoặc mẫu nghiên cứu"], r


_MD_BL = ("# Kiểm soát huyết áp: nghiên cứu trước–sau không nhóm chứng\n\n## III. KẾT QUẢ\n\n"
          "Tỷ lệ kiểm soát tăng 19,2 điểm % (KTC 95% 7,7 đến 29,9).\n\n## IV. BÀN LUẬN\n\n"
          "**§1 Tóm tắt phát hiện chính:**  \n{gia_thuyet}Hồi quy về trung bình có thể phóng đại độ lớn — một hạn "
          "chế.\n\n**§2 Đối chiếu với y văn:**  \nThay đổi tương tự các chương trình cải tiến chất lượng khác [1].\n\n"
          "**§3 Giải thích cơ chế:**  \nCơ chế giả định là phác đồ theo bậc rút ngắn thời gian tăng liều.\n\n"
          "**§6 Ý nghĩa:**  \nHàm ý cho thực hành: duy trì chương trình. Hướng tiếp: đánh giá có nhóm chứng khi mở "
          "rộng triển khai sang phòng khám khác.\n\n"
          "*Thành công, rào cản và mức trung thành khi triển khai:* {trien_khai}  \n"
          "*Kết quả trong bối cảnh chứng cứ và lý thuyết hiện hành:* {ly_thuyet}  \n")
_GT = "Kết quả bác bỏ giả thuyết không. "
_TK = "Chương trình được triển khai như thiết kế; người bệnh đi làm khó tái khám đúng tháng."
_LT = "Chương trình không dựa trên một lý thuyết hành vi; kết quả phù hợp với logic chương trình."


def _bl(**kw) -> str:
    return _MD_BL.format(**{"gia_thuyet": _GT, "trien_khai": _TK, "ly_thuyet": _LT, **kw})


def _trend_kq(md: str, ma: str):
    kq = TBT.doi_chieu_ban_thao(md, "cohort", co_so_lieu=True, bien_the="before_after")
    return next(r for r in kq["ket_qua"] if r.chuan == "TREND 2004" and r.ma == ma)


def test_k18_trend_20_du_bon_gach_dau_dong():
    """TREND 20 đạt khi Bàn luận có đủ: diễn giải xét giả thuyết, sai lệch/hạn chế, cơ chế, triển khai, hàm ý. Ô diễn
    giải còn trống KHÔNG được tính dù nhãn có chữ «trung thành», «rào cản»; chữ «triển khai» trơn («mở rộng triển khai
    sang phòng khám khác») không phải bàn việc triển khai can thiệp; thiếu giả thuyết ⇒ thiếu đúng yếu tố đó."""
    assert _trend_kq(_bl(), "20").trang_thai == "dat"
    r = _trend_kq(_bl(trien_khai="[CẦN — can thiệp được triển khai đúng thiết kế tới đâu]"), "20")
    assert r.trang_thai == "thieu" and r.thieu == ["thành công, rào cản, mức trung thành khi triển khai"], r
    r = _trend_kq(_bl(gia_thuyet=""), "20")
    assert r.trang_thai == "thieu" and r.thieu == ["diễn giải xét giả thuyết"], r


def test_k18_trend_22_chung_cu_va_ly_thuyet():
    """TREND 22 đòi CẢ hai vế «current evidence and current theory»: đối chiếu y văn có trích dẫn đã có mà ô lý thuyết
    còn trống ⇒ THIẾU vế lý thuyết."""
    assert _trend_kq(_bl(), "22").trang_thai == "dat"
    r = _trend_kq(_bl(ly_thuyet="[CẦN — diễn giải theo khung lý thuyết]"), "22")
    assert r.trang_thai == "thieu" and r.thieu == ["đặt trong lý thuyết hoặc logic chương trình"], r


def test_k18_trend_khong_con_muc_chua_do_tren_ban_thao():
    """Mọi mục TREND 2004 có tiêu chí bài báo — không mục nào «chưa đo» trên một bản thảo có số liệu (trước đây 1, 20,
    22 «chưa đo» trên mọi bản thảo TREND)."""
    kq = TBT.doi_chieu_ban_thao(_bl(), "cohort", co_so_lieu=True, bien_the="before_after")
    chua_do = [r.ma for r in kq["ket_qua"] if r.chuan == "TREND 2004" and r.trang_thai == "chua_do"]
    assert chua_do == [], chua_do
