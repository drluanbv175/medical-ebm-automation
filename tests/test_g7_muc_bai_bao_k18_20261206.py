"""06/12/2026 — bộ sinh G7 viết các mục bài báo mà K18 vừa có tiêu chí (PR «chặn mục K18 chưa đo»).

Đo trọn vòng sau khi K18 có tiêu chí cho 35 mục bài báo: bản thảo kinh tế y tế thiếu CHEERS 2022 mục 1 (tiêu đề),
2 (tóm tắt không có kết quả kinh tế, không có phân tích bất định), 25 (khác biệt do sự tham gia của người bệnh); bản
thảo mô hình dự báo thiếu TRIPOD+AI 2 (T7† — loại mô hình và kiểm định nội); bản thảo định tính và hỗn hợp thiếu
COREQ 32 (chủ đề phụ/trường hợp khác biệt), bản định tính còn bị báo thiếu COREQ 30 vì mã trích lời là mã bản gỡ
băng («GB04»).

Cách vá: G7 chép số kinh tế và số mô hình từ tóm tắt G6 qua ĐÚNG đường kiểm của `dung_ket_cuc_phu_g6`
(`_dong_g6_da_kiem`); CHEERS 25 và COREQ 32 là lời khai tác giả (`KHOA_TAC_GIA_BAN_THAO`) — vắng ⇒ ô [CẦN] cùng dòng
nhãn (K18 báo thiếu). Vai nhóm phân tích định tính giả lập xếp chủ đề phụ theo quy tắc định trước (dưới 1/5 số bản
gỡ băng). Chuẩn: CHEERS 2022 — Husereau 2022 (PMID 35017145); TRIPOD+AI — Collins 2024 (PMC11019967); COREQ — Tong
2007 (PMID 17872937).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_tron_vong as GL  # noqa: E402
import hon_hop as HH  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402

_KT = {"loai_dac_thu": "kinh_te", "n_total": 218,
       "dac_thu": {"delta_c": 649953.2, "ci_95_delta_c": [542091.7, 760654.4], "delta_e": 0.2,
                   "ci_95_delta_e": [0.079, 0.329], "icer": 3249763.0,
                   "goc_phan_tu": "Đông Bắc (tốn hơn, hiệu quả hơn) — tính ICER, so ngưỡng WTP",
                   "nguong_wtp": 5000000.0, "nmb_tai_wtp": 350047.0, "ci_95_nmb": [-293299.0, 1056091.0],
                   "bootstrap": {"so_lap": 2000}, "ceac": [{"wtp": 0.0, "ty_le_chi_phi_hieu_qua": 0.0},
                                                           {"wtp": 5000000.0, "ty_le_chi_phi_hieu_qua": 0.853}]}}
_DB = {"loai_dac_thu": "du_bao", "n_total": 900,
       "dac_ta_phan_tich": {"loai_dac_thu": "du_bao", "covariates": ["tuoi", "lvef", "ntprobnp", "egfr"],
                            "bootstrap": 500},
       "dac_thu": {"n": 900, "n_bien_co": 182, "bootstrap": {"B": 500}}}
_SAP16 = {"Sự tham gia của người bệnh/bên liên quan (CHEERS 2022 mục 21)":
          "Không có người bệnh tham gia thiết kế phân tích kinh tế"}


def _cham(md: str, chuan: str, ma: str, thiet_ke: str):
    bt = TBT.tach_ban_thao(md, nghiem=True)
    muc = next(m for m in TBT.danh_sach_muc_ban_thao(chuan, thiet_ke) or [] if m.ma == ma)
    return K.cham_muc(muc, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=True)


def _bai(tom_tat: str = "", ket_qua: str = "") -> str:
    return ("# Phân tích chi phí–hiệu quả của tin nhắn nhắc thuốc so với chăm sóc thường quy\n\n## TÓM TẮT\n\n"
            "**Background:** Góc nhìn cơ sở y tế.\n\n**Design:** Thử nghiệm ngẫu nhiên.\n\n" + tom_tat
            + "\n## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\n" + ket_qua + "\n## BÀN LUẬN\n\nBàn luận.\n\n"
            "## KẾT LUẬN\n\nKết luận.\n")


# ═════════════════ CHEERS 2022 mục 2 — dòng «Economic evaluation» ═════════════════
def test_cau_kinh_te_g6_chep_dung_so_va_ceac_tai_nguong():
    cau = G7._cau_kinh_te_g6(_KT)
    for phan in ("ΔC 649.953 (KTC 95% 542.092 đến 760.654)", "ΔE 0,200 (KTC 95% 0,079 đến 0,329)",
                 "ICER 3.249.763 (góc phần tư Đông Bắc)", "bootstrap 2000 lần lặp",
                 "(WTP) 5.000.000 là 350.047", "(CEAC) 0,853 tại ngưỡng này", G7.NHAN_DOI_CHIEU_G6):
        assert phan in cau, (phan, cau)
    # CEAC chỉ chép đúng điểm ở ngưỡng WTP — không lấy điểm WTP 0
    assert "(CEAC) 0,000" not in cau and "(CEAC) 0.000" not in cau
    assert G7._cau_kinh_te_g6({**_KT, "loai_dac_thu": "du_bao"}) == ""
    assert G7._cau_kinh_te_g6({"loai_dac_thu": "kinh_te", "dac_thu": {"delta_c": 1.0}}) == ""


def test_dong_g6_da_kiem_chi_nhan_dong_qua_tu_kiem(monkeypatch):
    """Dòng chỉ được dùng khi `dung_ket_cuc_phu_g6` đã chép nó (qua tự kiểm số); phân tích bị đổi thành ô [CẦN THỐNG KÊ
    VIÊN] ⇒ None — không có đường chép số riêng."""
    def qua(out_dir, vai="phu", chon=None, khoi_fn=None, **_k):
        return ["*Kết cục phụ*", "", "**`KT`** (SAP §16) — n = 218", *G7.hien_so_g6(khoi_fn(_KT, "t.json", "G6_KT"))]

    def truot(out_dir, vai="phu", chon=None, khoi_fn=None, **_k):
        khoi_fn(_KT, "t.json", "G6_KT")
        return ["**`KT`** (SAP §16): [CẦN THỐNG KÊ VIÊN — tự kiểm: số không có nguyên văn trong t.json: 649953]  "]

    monkeypatch.setattr(G7, "dung_ket_cuc_phu_g6", qua)
    d = G7._dong_g6_da_kiem(Path("."), "phu", lambda pt: True, G7._cau_kinh_te_g6)
    assert d == G7.hien_so_g6(G7._cau_kinh_te_g6(_KT)) and "0,853" in d, d
    monkeypatch.setattr(G7, "dung_ket_cuc_phu_g6", truot)
    assert G7._dong_g6_da_kiem(Path("."), "phu", lambda pt: True, G7._cau_kinh_te_g6) is None


def test_tom_tat_kinh_te_va_cheers_25(monkeypatch, tmp_path):
    """Chỉ khi SAP có §16; G6 chưa đạt ⇒ ô [CẦN KẾT QUẢ THẬT]; CHEERS 25 chép lời khai tác giả, vắng ⇒ ô kèm điều SAP
    §16 đã định. Dòng chép được làm K18 CHEERS 2 và 25 đạt; ô ⇒ 25 thiếu."""
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: None)
    assert G7._tom_tat_kinh_te_g7(tmp_path, "S") == [] and G7._cheers_25_g7(tmp_path, "S", {}) == []
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: dict(_SAP16))
    monkeypatch.setattr(G7, "_dong_g6_da_kiem", lambda *a: None)
    assert G7._tom_tat_kinh_te_g7(tmp_path, "S")[0].startswith("**Economic evaluation:** [CẦN KẾT QUẢ THẬT —")
    o = G7._cheers_25_g7(tmp_path, "S", {})[0]
    assert "[CẦN —" in o and "SAP §16 đã định: Không có người bệnh tham gia" in o, o
    assert _cham(_bai(ket_qua=o + "\n"), "CHEERS 2022", "25", "economic").trang_thai == "thieu"

    monkeypatch.setattr(G7, "_dong_g6_da_kiem", lambda *a: G7.hien_so_g6(G7._cau_kinh_te_g6(_KT)))
    tt = G7._tom_tat_kinh_te_g7(tmp_path, "S")[0]
    meta = {"gate_params": {"G7": {"patient_involvement_effect": "Không có người bệnh hay cộng đồng tham gia nên "
                                                                 "không tạo ra khác biệt nào cho cách tiếp cận."}}}
    c25 = G7._cheers_25_g7(tmp_path, "S", meta)[0]
    assert "[CẦN" not in c25 and "cách tiếp cận." in c25 and ".." not in c25, c25
    md = _bai(tom_tat=tt.replace(G7.NHAN_DOI_CHIEU_G6, "") + "\n", ket_qua=c25 + "\n")
    for ma in ("1", "2", "25"):
        r = _cham(md, "CHEERS 2022", ma, "economic")
        assert r.trang_thai == "dat", (ma, r.thieu)


def test_khoi_chuan_noi_dong_kinh_te_va_mo_hinh(monkeypatch, tmp_path):
    """Khối chuẩn báo cáo G7 nối dòng kinh tế + CHEERS 25 (có §16) và dòng xây dựng mô hình (thiết kế dự báo)."""
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {}}}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: dict(_SAP16))
    k = G7.khoi_chuan_bao_cao_g7(tmp_path, "S", "rct", None, [])
    assert any(x.startswith("**Economic evaluation:**") for x in k["tom_tat"]), k["tom_tat"]
    assert any("(CHEERS 2022 mục 25)" in x for x in k["ket_qua"]), k["ket_qua"]
    assert any("CHEERS 2022 mục 1" in x for x in k["goi_y_tieu_de"]), k["goi_y_tieu_de"]
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: None)
    k = G7.khoi_chuan_bao_cao_g7(tmp_path, "S", "prediction", None, [])
    assert any(x.startswith("**Model development:** [CẦN KẾT QUẢ THẬT") for x in k["tom_tat"]), k["tom_tat"]
    assert not any("Economic" in x for x in k["tom_tat"]) and not k["goi_y_tieu_de"]


def test_kich_ban_kinh_te_khai_cheers_1_va_25(monkeypatch, tmp_path):
    """Kịch bản trọn vòng rct_kinh_te: tiêu đề nêu đánh giá kinh tế + can thiệp so sánh (CHEERS 1); lời khai tác giả
    về sự tham gia của người bệnh làm dòng CHEERS 25 của G7 đạt."""
    import gia_lap_bien_the_kho as BTK  # noqa: PLC0415
    kt = BTK.kich_ban_kho()["rct_kinh_te"]
    md = f"# {kt['tieu_de']}\n\n## TÓM TẮT\n\nTóm tắt.\n\n## KẾT QUẢ\n\nKết quả.\n"
    assert _cham(md, "CHEERS 2022", "1", "economic").trang_thai == "dat", kt["tieu_de"]
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: dict(_SAP16))
    meta = {"gate_params": {"G7": dict(kt["ho_so_tron_vong"]["tac_gia_G7"])}}
    c25 = G7._cheers_25_g7(tmp_path, "S", meta)[0]
    assert "[CẦN" not in c25, c25
    assert _cham(_bai(ket_qua=c25 + "\n"), "CHEERS 2022", "25", "economic").trang_thai == "dat"


def test_hon_hop_goi_y_va_tieu_de_srqr_s1(monkeypatch, tmp_path):
    """Đề tài hỗn hợp: G7 gợi ý tiêu đề nêu cấu phần định tính (SRQR S1 — khuyến nghị); dòng gợi ý KHÔNG được tính là
    tiêu đề. Kịch bản rct_hon_hop viết tiêu đề như tác giả thật ⇒ SRQR S1 đạt, không còn cảnh báo."""
    import gia_lap_bien_the_kho as BTK  # noqa: PLC0415
    hh = BTK.kich_ban_kho()["rct_hon_hop"]
    meta = {"gate_params": {"G1": dict(hh["pi"]["G1"])}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: None)
    k = G7.khoi_chuan_bao_cao_g7(tmp_path, "S", "rct", None, [])
    goi_y = [x for x in k["goi_y_tieu_de"] if "SRQR 2014 S1" in x]
    assert len(goi_y) == 1, k["goi_y_tieu_de"]
    duoi = "\n\n## TÓM TẮT\n\nTóm tắt.\n\n## KẾT QUẢ\n\nKết quả.\n"
    assert _cham(f"# {hh['topic']}\n\n{goi_y[0]}{duoi}", "SRQR 2014", "S1", "qualitative").trang_thai == "canh_bao"
    assert _cham(f"# {hh['tieu_de']}{duoi}", "SRQR 2014", "S1", "qualitative").trang_thai == "dat", hh["tieu_de"]
    monkeypatch.setattr(HH, "khoi", lambda m: None)
    assert not [x for x in G7.khoi_chuan_bao_cao_g7(tmp_path, "S", "rct", None, [])["goi_y_tieu_de"]
                if "SRQR" in x]


# ═════════════════ TRIPOD+AI 2 — T7† «loại mô hình và kiểm định nội» ═════════════════
def test_cau_mo_hinh_du_bao_va_k18_t7():
    cau = G7._cau_mo_hinh_du_bao_g6(_DB)
    for phan in ("hồi quy logistic", "`tuoi`, `lvef`, `ntprobnp`, `egfr`", "900 người có 182 biến cố",
                 "bootstrap 500 lần lặp"):
        assert phan in cau, (phan, cau)
    t7 = next(y for m in TBT.danh_sach_muc_ban_thao("TRIPOD+AI 2024", "prediction") if m.ma == "2"
              for y in m.yeu_to if y.ten.startswith("loại mô hình"))
    assert re.search(t7.mau, cau, re.IGNORECASE), cau
    # không có bootstrap (chưa kiểm định nội) hay không đúng loại ⇒ không viết
    khong_bs = {**_DB, "dac_thu": {"n": 900, "n_bien_co": 182}}
    assert G7._cau_mo_hinh_du_bao_g6(khong_bs) == ""
    assert G7._cau_mo_hinh_du_bao_g6({**_DB, "loai_dac_thu": "kinh_te"}) == ""


# ═════════════════ COREQ 32 — chủ đề phụ / trường hợp khác biệt ═════════════════
def _meta_dt(g7: dict) -> dict:
    return {"gate_params": {"G1": {"design": "qualitative", "research_question": "Trải nghiệm ra sao?"}, "G7": g7}}


def test_khoi_dinh_tinh_coreq_32(tmp_path):
    ket = G7.khoi_dinh_tinh_g7(tmp_path, _meta_dt({}), {})["ket_qua"]
    dong = next(x for x in ket if x.startswith("*Chủ đề phụ và trường hợp khác biệt:*"))
    assert "[CẦN —" in dong, dong
    md = ("# Trải nghiệm tiêm insulin: nghiên cứu định tính\n\n## TÓM TẮT\n\nTóm tắt.\n\n## KẾT QUẢ\n\n"
          + "\n".join(ket) + "\n\n## BÀN LUẬN\n\nBàn luận.\n")
    assert _cham(md, "COREQ 2007", "32", "qualitative").trang_thai == "thieu"
    ket = G7.khoi_dinh_tinh_g7(tmp_path, _meta_dt({"minor_themes_diverse_cases": "Chủ đề «C» (3/20 bản gỡ băng)."}),
                               {})["ket_qua"]
    dong = next(x for x in ket if x.startswith("*Chủ đề phụ và trường hợp khác biệt:*"))
    assert dong == "*Chủ đề phụ và trường hợp khác biệt:* Chủ đề «C» (3/20 bản gỡ băng).  ", dong
    md = md.split("## KẾT QUẢ")[0] + "## KẾT QUẢ\n\n" + "\n".join(ket) + "\n\n## BÀN LUẬN\n\nBàn luận.\n"
    assert _cham(md, "COREQ 2007", "32", "qualitative").trang_thai == "dat"


def test_khoa_tac_gia_moi_trong_hop_dong():
    """Bộ giả lập chép lời khai tác giả theo `KHOA_TAC_GIA_BAN_THAO` (`_khai_truoc_ban_thao`)."""
    assert {"patient_involvement_effect", "minor_themes_diverse_cases"} <= set(G7.KHOA_TAC_GIA_BAN_THAO)


def test_gia_lap_chu_de_phu_theo_quy_tac_dinh_truoc(monkeypatch, tmp_path):
    """Chủ đề có ở DƯỚI 1/5 số bản gỡ băng là chủ đề phụ (4/20 thì không); không chủ đề nào ⇒ nêu không tách; đề tài
    không có cấu phần định tính ⇒ ""."""
    monkeypatch.setattr(G7, "_ket_qua_dinh_tinh_de_tai", lambda out_dir: {
        "chu_de": [("A", 8), ("B", 4), ("C", 3), ("D", 3)], "tong_ban": 20})
    o = SimpleNamespace(out=tmp_path)
    phu = GL.TronVong._chu_de_phu_tac_gia(o, _meta_dt({}))
    assert "«C» (3/20 bản gỡ băng); «D» (3/20 bản gỡ băng)" in phu and "«B»" not in phu, phu
    md = ("# Trải nghiệm: nghiên cứu định tính\n\n## TÓM TẮT\n\nTóm tắt.\n\n## KẾT QUẢ\n\n"
          f"*Chủ đề phụ và trường hợp khác biệt:* {phu}.  \n\n## BÀN LUẬN\n\nBàn luận.\n")
    assert _cham(md, "COREQ 2007", "32", "qualitative").trang_thai == "dat"
    monkeypatch.setattr(G7, "_ket_qua_dinh_tinh_de_tai", lambda out_dir: {"chu_de": [("A", 8), ("B", 4)],
                                                                          "tong_ban": 12})
    assert GL.TronVong._chu_de_phu_tac_gia(o, _meta_dt({})).startswith("Không tách chủ đề phụ")
    assert GL.TronVong._chu_de_phu_tac_gia(o, {"gate_params": {"G1": {"design": "rct"}}}) == ""
    assert HH.nguon_dinh_tinh(_meta_dt({}))


def test_gia_lap_khai_chu_de_phu_truoc_ban_thao(tmp_path):
    """`_khai_truoc_ban_thao` ghi lời khai chủ đề phụ vào `gate_params.G7` khi còn trống, không ghi đè lời đã có."""
    luu: dict = {"m": _meta_dt({})}
    o = SimpleNamespace(kb={}, out=tmp_path, study="ZZ", thiet_ke="qualitative", du_lieu={},
                        _meta=lambda: json.loads(json.dumps(luu["m"])),
                        _ghi_meta=lambda m: luu.update(m=m), _chu_de_phu_tac_gia=lambda m: "Chủ đề phụ «C»",
                        _mo_ta_chu_de_tac_gia=lambda m: {"A": "Nội dung A"},
                        _bao_hoa_tac_gia=lambda m: "", _tac_gia_g7=dict)
    GL.TronVong._khai_truoc_ban_thao(o)
    assert luu["m"]["gate_params"]["G7"]["minor_themes_diverse_cases"] == "Chủ đề phụ «C»"
    assert "gate_params.G7.minor_themes_diverse_cases" in o.du_lieu["khai_truoc_ban_thao"]
    luu["m"] = _meta_dt({"minor_themes_diverse_cases": "Lời tác giả"})
    GL.TronVong._khai_truoc_ban_thao(o)
    assert luu["m"]["gate_params"]["G7"]["minor_themes_diverse_cases"] == "Lời tác giả"
