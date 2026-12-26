"""Kịch bản BIẾN THỂ KHÓ cho bộ giả lập trọn vòng (16/11/2026 — bác sĩ: «Làm tiếp giả lập thêm các biến thể khó, mỗi
biến thể một kịch bản»).

Mỗi biến thể KẾ THỪA một kịch bản gốc của `gia_lap_dinh_ky.KICH_BAN` (sao sâu) rồi ghi đè phần khác — không chép lặp.
Sổ RIÊNG (không nhập vào KICH_BAN) để lượt giả lập định kỳ hằng ngày không phình thêm 8 đề tài nặng; chỉ bộ giả lập
trọn vòng (`tests/test_gia_lap_bien_the_kho_20261116.py`, cần GIA_LAP_TRON_VONG=1) chạy chúng.

Khoá `bien_the` (đọc bởi `gia_lap_tron_vong.sinh_du_lieu`) mô tả cách sinh dữ liệu đặc thù: không kém hơn (p_test /
p_control), cụm (mã cụm + hiệu ứng ngẫu nhiên cụm), sống còn (thời gian–biến cố có kiểm duyệt), thiếu dữ liệu MAR.
Mọi số liệu là MÔ PHỎNG; nguồn giả định có PMID đã tra PubMed (ghi ở từng chỗ).
"""
from __future__ import annotations

import copy
from typing import Any, Callable, Dict, List, Tuple

TIEN_CUU = "PROSPECTIVE_NEW_PARTICIPANTS"


def _sao(nguon: Dict[str, Any], **ghi_de: Any) -> Dict[str, Any]:
    kb = copy.deepcopy(nguon)
    kb.update(ghi_de)
    return kb


#: tỷ lệ phơi nhiễm dự kiến của thuần tập gốc (26/12/2026); biến thể không có hai nhóm, hoặc khai tỷ lệ ở bộ tính của
#: mình, thì bỏ hai ô này để đề tài không mang hai tỷ lệ
_TY_LE_HAI_NHOM = ("ty_le_nhom", "ty_le_nhom_source")


def _an_toan_tin_nhan(**ghi_de: str) -> Dict[str, str]:
    """Kế hoạch an toàn 5 mục (G2-AUTO-07) của biến thể RCT: phần của thử nghiệm tin nhắn gốc
    (`gia_lap_kich_ban_them.AN_TOAN_TIN_NHAN`) + phần riêng của biến thể (09/12/2026). Biến thể khác can thiệp ghi đè đủ
    các khoá; ``bien_co`` phải chứa các biến cố mà «kết cục an toàn» SAP của chính biến thể liệt kê."""
    from gia_lap_kich_ban_them import AN_TOAN_TIN_NHAN, ke_hoach_an_toan_thu_nghiem  # noqa: PLC0415 — tránh nhập vòng

    return ke_hoach_an_toan_thu_nghiem(**{**AN_TOAN_TIN_NHAN, **ghi_de})


def _dong(ket_cuc: str, thuoc_do: str, lay: str, gate: str, y_nghia: str) -> Dict[str, str]:
    return {"ket_cuc": ket_cuc, "thuoc_do": thuoc_do, "lay": lay, "gate": gate, "y_nghia": y_nghia}


#: Hai dòng sai lệch của thiết kế người dùng mới (dược dịch tễ, mô phỏng thử nghiệm đích). 24/12/2026: hai kịch bản chép
#: dòng của thuần tập gốc nên bài định nghĩa phơi nhiễm hai cách trái nhau: thuốc của lần cấp đầu tiên ở Phương pháp,
#: «ít nhất 80% số ngày có thuốc trong 12 tháng» ở bảng sai lệch và phần Điểm mạnh.
_NGUOI_DUNG_MOI = {
    "ten_nhieu": "Nhiễu do chỉ định: người được khởi trị thuốc ức chế bơm proton có nhiều bệnh kèm hơn",
    "phoi_nhiem": ("Xếp nhóm theo thuốc của lần cấp đầu tiên tại mốc 0, sau 12 tháng không có đơn thuốc giảm tiết "
                   "acid; không xếp lại nhóm theo thuốc dùng về sau")}


def _sai_lech(g1: Dict[str, Any], **bien_phap: str) -> List[Dict[str, str]]:
    """Bảng sai lệch của thuần tập gốc với biện pháp của CHÍNH phân tích này ở dòng nhiễu (`nhieu`) và dòng mất theo
    dõi (`mat`). 24/12/2026 (SL-10): bảy kịch bản chép nguyên bảng gốc nên hứa gán đa trị và hai độ nhạy mà SAP không
    có; bài báo in lại lời hứa ấy ở phần Điểm mạnh."""
    cho = {"nhieu": (0, "bien_phap"), "ten_nhieu": (0, "sai_lech"), "phoi_nhiem": (1, "bien_phap"),
           "mat": (3, "bien_phap")}
    return [{**d, **{cho[k][1]: v for k, v in bien_phap.items() if cho[k][0] == i}}
            for i, d in enumerate(g1["bias_controls"])]


def _thay_ma_tran(ma_tran: List[tuple], bien: str, moi: tuple) -> List[tuple]:
    return [moi if d[3] == bien else d for d in ma_tran]


def kich_ban_kho() -> Dict[str, Dict[str, Any]]:  # noqa: PLR0915 — dữ liệu kịch bản
    import gia_lap_dinh_ky as GL  # noqa: PLC0415 — tránh nhập vòng (GL nhập kich_ban_them)
    from gia_lap_kich_ban_them import _ky_g2, _nhom_gioi, _sd_khong_ap_dung, _tra_loi_sap  # noqa: PLC0415

    vi: Callable[[str], str] = GL._vi
    tt = GL.TIEN_TO_DE_TAI
    rct, coh = GL.KICH_BAN["rct_nhi_phan"], GL.KICH_BAN["thuan_tap_phoi_nhiem"]
    kb: Dict[str, Dict[str, Any]] = {}

    # ══ 1. RCT KHÔNG KÉM HƠN — tái khám qua điện thoại so với trực tiếp ═════════════════════════════════════════
    # Biên 10 điểm %: mức PI chấp nhận đổi lấy tiện lợi (giả lập — cần biện minh lâm sàng thật). p_test = p_control =
    # 60%: tỷ lệ đạt đích HA nhóm chứng TEXT4BP sau 3 tháng 48% và nhóm can thiệp 70% (PMID 35342691) — chọn giữa.
    ni = _sao(rct, study=f"{tt}RCT-KHONG-KEM", id_test="rct_ni", goc="rct_nhi_phan",
              mo_ta="RCT không kém hơn (biên hiệu số tỷ lệ −10 điểm %)",
              topic=("Tái khám qua điện thoại so với tái khám trực tiếp trong kiểm soát huyết áp sau 6 tháng ở người "
                     "tăng huyết áp điều trị ngoại trú: thử nghiệm ngẫu nhiên không kém hơn"),
              query_en=('(telephone[tiab] OR telemedicine[tiab] OR "remote consultation"[tiab] OR '
                        'telemonitoring[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND ("blood pressure '
                        'control"[tiab] OR "blood pressure"[tiab]) AND (non-inferiority[tiab] OR noninferiority[tiab] '
                        'OR follow-up[tiab])'),
              bien_the={"khong_kem": True})
    bs = ni["bien_so"]
    bs["bo_bien"] = [("nhom", "radio", "Nhóm phân bổ", "1, Tái khám qua điện thoại | 0, Tái khám trực tiếp", "", "",
                      "") if d[0] == "nhom" else d for d in bs["bo_bien"]]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "nhom", (
        "1", "nhóm tái khám qua điện thoại", "phoi_nhiem", "nhom", "nhi_phan", "R1", "danh sách ngẫu nhiên",
        "SAP §4 nhóm so sánh"))
    # 24/12/2026: tái khám qua điện thoại không gửi tin nhắn — nhãn biến cố, tiêu chí chọn, tiêu chí ngừng riêng
    bs["bo_bien"] = [(d[0], d[1], "Có biến cố bất lợi trong 6 tháng (biến cố do trì hoãn khám trực tiếp hoặc cơn tăng "
                      "huyết áp)", *d[3:]) if d[0] == "bien_co_bat_loi" else d for d in bs["bo_bien"]]
    g0, g1, g3 = ni["pi"]["G0"], ni["pi"]["G1"], ni["pi"]["G3"]
    g0.update({"intervention": "Tái khám định kỳ qua điện thoại (gọi video/thoại) mỗi tháng trong 6 tháng",
               "comparison": "Tái khám trực tiếp tại phòng khám mỗi tháng",
               "hypothesis_h0": "Tỷ lệ kiểm soát nhóm điện thoại thấp hơn nhóm trực tiếp từ 10 điểm % trở lên",
               "hypothesis_h1": "Tỷ lệ kiểm soát nhóm điện thoại thấp hơn nhóm trực tiếp không quá 10 điểm %",
               "expected_direction": "Tỷ lệ kiểm soát hai nhóm tương đương (không kém hơn quá biên 10 điểm %)",
               "test_type": "non_inferiority",
               "novelty_justification": vi("Thử nghiệm tái khám từ xa ở nước thu nhập cao; thiếu thử nghiệm không kém "
                                           "hơn tại phòng khám ngoại trú Việt Nam")})
    g1.update({"objectives": ["Đánh giá tái khám qua điện thoại có không kém hơn tái khám trực tiếp về tỷ lệ kiểm soát "
                              "huyết áp tại tháng 6 (biên −10 điểm %)"],
               "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, tái khám qua điện thoại có không kém "
                                     "hơn tái khám trực tiếp về tỷ lệ kiểm soát huyết áp sau 6 tháng không?"),
               "design_rationale": vi("Câu hỏi điều trị dạng KHÔNG KÉM HƠN — RCT song song 2 nhánh tỷ lệ 1:1, biên "
                                      "hiệu số tỷ lệ −10 điểm %"),
               "intervention_or_exposure": "Tái khám định kỳ qua điện thoại mỗi tháng trong 6 tháng",
               "comparator": "Tái khám trực tiếp tại phòng khám mỗi tháng",
               "intervention_dose_adherence": "6 lần tái khám qua điện thoại; tuân thủ = số lần gọi thành công",
               "inclusion_criteria": ["Tuổi ≥ 18", "Chẩn đoán tăng huyết áp, đang dùng ≥ 1 thuốc hạ áp",
                                      "Có điện thoại di động gọi được mỗi tháng"],
               "exclusion_criteria": ["Không nghe hoặc nói được qua điện thoại", "Đang mang thai (theo khai báo của "
                                      "người bệnh)", "Dự kiến chuyển nơi điều trị trong 6 tháng"],
               "stopping_rescue_rules": ("Chuyển sang tái khám trực tiếp khi người tham gia yêu cầu hoặc có triệu "
                                         "chứng cần khám; huyết áp ≥ 180/110 mmHg chuyển bác sĩ xử trí ngay"),
               "evidence_summary": vi("TEXT4BP (PMID 35342691) báo tỷ lệ đạt đích HA 48–70% sau 3 tháng ở nhóm can "
                                      "thiệp nhắn tin; chưa có thử nghiệm không kém hơn về tái khám qua điện thoại"),
               # 23/11/2026: bối cảnh riêng của can thiệp tái khám từ xa — không thừa hưởng câu «quên uống thuốc» của
               # kịch bản nhắn tin gốc (Giới thiệu §1 của G7 điền từ khoá này)
               "background_problem": vi("Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú còn thấp; "
                                        "tái khám trực tiếp hằng tháng đòi người bệnh đi lại nhiều lần nên dễ bị bỏ "
                                        "lỡ lần tái khám"),
               "knowledge_gap": vi("Thiếu thử nghiệm không kém hơn về tái khám qua điện thoại tại Việt Nam"),
               # 22/11/2026 (CONSORT 2010 mở rộng NI — Piaggio 2012, PMID 23268518 — mục 2a, 4a, 5, 6a)
               "ni_rationale": vi("Chọn thiết kế không kém hơn vì tái khám qua điện thoại giảm đi lại và thời gian "
                                  "chờ cho người bệnh; câu hỏi là tỷ lệ kiểm soát có giảm quá biên chấp nhận được "
                                  "không, không phải chứng minh vượt trội"),
               "ni_constancy": vi("Hiệu ứng của theo dõi có cấu trúc so với chăm sóc thường quy (cơ sở của biên) lấy "
                                  "từ TEXT4BP (PMID 35342691): quần thể tương tự (người tăng huyết áp ngoại trú đang "
                                  "dùng thuốc), nhóm chứng ở đề tài này (tái khám trực tiếp hằng tháng) khác can thiệp "
                                  "của TEXT4BP (nhắn tin), kết cục tương tự (đạt đích huyết áp) nhưng thời điểm khác "
                                  "(6 so với 3 tháng) — giả định hằng định chỉ đạt một phần, nêu là hạn chế; giả "
                                  "thuyết không kém hơn chỉ áp cho kết cục chính, kết cục phụ phân tích thăm dò")})
    g1["estimand"] = {**g1["estimand"], "treatment_condition": "Tái khám qua điện thoại so với trực tiếp",
                      "population_summary_measure": "Hiệu số tỷ lệ (điện thoại − trực tiếp); biên không kém hơn −10 "
                                                    "điểm %"}
    g3.clear()
    g3.update({"effect_size": 0.60, "effect_type": "NI_PROPORTION", "p0": 0.60, "dropout": 0.15, "alpha": 0.025,
               "power": 0.8, "hypothesis_type": "non_inferiority", "margin": 0.10,
               "outcome_direction": "higher_better", "ni_regulatory_framework": "FDA",
               "margin_justification": vi("Cách biên cố định M1/M2: M1 ≈ 22 điểm % — hiệu ứng của hỗ trợ theo dõi "
                                          "có cấu trúc so với chăm sóc thường quy (TEXT4BP: 70% so với 48% sau 3 "
                                          "tháng); giữ ≥ 50% hiệu ứng ⇒ M2 ≤ 11 điểm %; nhóm nghiên cứu chọn 10 "
                                          "điểm %"),
               "effect_source": ("PMID: 35342691 (TEXT4BP) — tỷ lệ đạt đích HA 48% (chứng) và 70% (can thiệp) sau 3 "
                                 "tháng; giả định p_test = p_control = 60% (giữa hai giá trị)"),
               "p0_source": "PMID: 35342691 — giả định tỷ lệ kiểm soát tái khám trực tiếp 60%",
               "margin_source": ("PMID: 35342691 (TEXT4BP) — tỷ lệ đạt đích HA 70% (can thiệp) so với 48% (chứng) "
                                 "sau 3 tháng ⇒ M1 ≈ 22 điểm %"),
               "dropout_source": vi("Giả định 15% mất theo dõi — chưa có nguồn y văn"),
               "effect_source_confirmed": True, "assumptions_confirmed": True, "hypothesis_confirmed": True,
               "powered_for_outcome": "Tỷ lệ người bệnh đạt kiểm soát huyết áp",
               "recruitment_feasibility_confirmed": True,
               "software": "run_g3_auto.py (hai tỷ lệ, không kém hơn — Chow 2008)"})
    kb["rct_khong_kem"] = ni

    # ══ 2. RCT THEO CỤM — chương trình nhắc thuốc ngẫu nhiên theo phòng khám ════════════════════════════════════
    # ICC 0,05 cho kết cục kiểm soát HA giữa phòng khám: giả định (PMID 35342691 không báo ICC) — cần nguồn thật.
    cum = _sao(rct, study=f"{tt}RCT-CUM", id_test="rct_cum", goc="rct_nhi_phan",
               mo_ta="RCT theo cụm (phòng khám), ICC 0,05",
               topic=("Chương trình tin nhắn nhắc uống thuốc triển khai theo phòng khám và tỷ lệ kiểm soát huyết áp "
                      "sau 6 tháng ở người tăng huyết áp ngoại trú: thử nghiệm ngẫu nhiên theo cụm"),
               bien_the={"cum": {"cot": "ma_phong_kham", "co_cum": 8, "sd_cum": 0.35}})
    bs = cum["bien_so"]
    bs["bo_bien"] = list(bs["bo_bien"]) + [("ma_phong_kham", "text", "Mã phòng khám (cụm ngẫu nhiên hoá)", "",
                                            "integer", "1", "60")]
    bs["ma_tran"] = list(bs["ma_tran"]) + [("1", "phòng khám (cụm ngẫu nhiên hoá)", "cum", "ma_phong_kham",
                                            "lien_tuc", "K1", "danh sách phòng khám", "SAP §4 hiệu chỉnh cụm")]
    g1, g3 = cum["pi"]["G1"], cum["pi"]["G3"]
    g1.update({"design_rationale": vi("Can thiệp triển khai ở cấp PHÒNG KHÁM (nhiễm chéo nếu ngẫu nhiên cá nhân) — RCT "
                                      "theo cụm, ngẫu nhiên phòng khám tỷ lệ 1:1"),
               "objectives": ["So sánh tỷ lệ kiểm soát huyết áp tại tháng 6 giữa phòng khám triển khai chương trình "
                              "tin nhắn và phòng khám chăm sóc thường quy"],
               "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, chương trình tin nhắn nhắc thuốc triển "
                                     "khai theo phòng khám có làm tăng tỷ lệ kiểm soát huyết áp sau 6 tháng không?"),
               "randomisation": vi("Ngẫu nhiên hoá theo CỤM: danh sách phòng khám ngẫu nhiên tỷ lệ 1:1 sinh bằng phần "
                                   "mềm, phân tầng theo quy mô phòng khám"),
               "recruitment_strategy": "Tuyển liên tiếp ĐÚNG 8 người bệnh đủ tiêu chuẩn mỗi phòng khám (40 phòng "
                                       "khám — cỡ chùm đều)",
               # 22/11/2026 (K18 bản thảo báo thiếu CONSORT 2025 mục 19 — ai được tiếp cận trình tự): lời khai cũ chỉ
               # nói ai phân bổ. Thử nghiệm cụm phân bổ TRƯỚC khi tuyển nên người tuyển biết nhánh — CONSORT mở rộng
               # cho thử nghiệm cụm (PMID 22951546) đòi nêu rõ điều này cùng biện pháp hạn chế sai lệch tuyển chọn.
               "allocation_concealment": ("Thống kê viên độc lập, không tham gia tuyển phòng khám hay người bệnh, sinh "
                                          "và giữ danh sách phân bổ; 40 phòng khám được ghi danh trước rồi mới phân bổ "
                                          "cùng một lượt cho cả danh sách. Vì phòng khám được phân bổ trước khi tuyển "
                                          "người bệnh, người tuyển người bệnh tại phòng khám biết nhánh của phòng khám "
                                          "mình; sai lệch tuyển chọn được hạn chế bằng cách tuyển liên tiếp đúng 8 "
                                          "người bệnh đủ tiêu chuẩn mỗi phòng khám"),
               # 22/11/2026 (CONSORT 2010 mở rộng cụm — Campbell 2012, PMID 22951546 — mục 2b, 3a, 4a, 5, 6a, 10c)
               "cluster_definition": vi("Cụm là phòng khám ngoại trú; chương trình tin nhắn (can thiệp) triển khai ở "
                                        "mức cụm (toàn phòng khám), còn mục tiêu và kết cục chính (kiểm soát huyết áp "
                                        "tháng 6) đánh giá ở mức cá nhân người bệnh"),
               "cluster_eligibility": ["Phòng khám ngoại trú thuộc chương trình của bệnh viện chủ trì, có bác sĩ "
                                       "quản lý tăng huyết áp", "Mỗi tháng có ít nhất 8 người tăng huyết áp đủ tiêu "
                                       "chuẩn đến khám", "Chưa triển khai chương trình nhắc uống thuốc bằng tin nhắn"],
               "cluster_consent": vi("Lãnh đạo từng phòng khám ký đồng ý tham gia trước khi ngẫu nhiên hoá cụm; từng "
                                     "người bệnh được giải thích và ký phiếu đồng ý sau khi phòng khám đã được phân "
                                     "bổ, trước khi thu thập số liệu")})
    # ICC: Adams 2004 (PMID 15485730) — ICC huyết áp tâm thu 0–0,052 ở 4 bộ dữ liệu chăm sóc ban đầu ⇒ 0,05 là cận
    # trên (bảo thủ). 40 phòng khám CỐ ĐỊNH (≥ 40 chùm: không cần hiệu chỉnh mẫu nhỏ — Kahan 2016) × 8 người = 320.
    g3.update({"icc": 0.05, "cluster_size": 8, "n_clusters": 40, "confirmed_n": 320, "equal_cluster_sizes": True,
               "confirmed_n_method": vi("40 phòng khám cố định của chương trình × 8 người mỗi phòng khám"),
               "icc_source": ("PMID: 15485730 (Adams 2004, J Clin Epidemiol) — ICC huyết áp tâm thu 0–0,052 trong 4 bộ "
                              "dữ liệu chăm sóc ban đầu; chọn 0,05 (cận trên, bảo thủ)")})
    cum["pi"]["G1"]["sampling_design"] = ["cum", "khac:chọn mẫu liên tiếp trong từng phòng khám"]
    kb["rct_cum"] = cum

    # ══ 3. THUẦN TẬP SỐNG CÒN — thời gian đến gãy xương (Cox) ════════════════════════════════════════════════════
    kc_sc = {"name": "Thời gian đến gãy xương đầu tiên",
             "measure": "Số tháng từ ngày bắt đầu theo dõi đến gãy xương mới có phim xác nhận; kiểm duyệt khi tử vong, "
                        "mất dấu hoặc hết 36 tháng",
             "timepoint": "Theo dõi tối đa 36 tháng", "type": "thời gian đến sự kiện"}
    sc = _sao(coh, study=f"{tt}SONG-CON", id_test="cohort_cox", goc="thuan_tap_phoi_nhiem",
              mo_ta="Thuần tập hồi cứu, thời gian đến biến cố, hiệp biến thiếu 15% (Cox sau gán đa trị, HR)",
              topic=("Sử dụng thuốc ức chế bơm proton kéo dài và thời gian đến gãy xương ở người từ 60 tuổi điều trị "
                     "ngoại trú: nghiên cứu thuần tập hồi cứu phân tích sống còn"),
              bien_the={"song_con": {"thoi_gian": "thoi_gian_den_gay", "bien_co": "gay_xuong", "toi_da": 36},
                        # 24/12/2026: SAP hứa gán đa trị mà dữ liệu mẫu không thiếu ô nào ⇒ chưa thử được
                        "thieu": {"cot": ["corticoid", "loang_xuong"], "ty_le": 0.15, "phu_thuoc": "tuoi",
                                  "ma": "KDD", "nhan": "Không có dữ liệu — hồ sơ hồi cứu không ghi"}})
    sc["pi"]["G1"].update({"critical_to_quality": vi("Hồ sơ hồi cứu thiếu ghi chép corticoid/loãng xương ~15% — kế "
                                                     "hoạch gán đa trị định trước ở SAP §6"),
                           "monitoring_plan": vi("Báo cáo tỷ lệ thiếu từng biến sau mỗi 500 hồ sơ")})
    bs = sc["bien_so"]
    bs["bo_bien"] = [d for d in bs["bo_bien"] if d[0] not in ("gay_xuong_3nam", "thoi_gian_theo_doi")] + [
        ("gay_xuong", "radio", "Gãy xương mới trong thời gian theo dõi (BIẾN CỐ)", "0, Không | 1, Có", "", "", ""),
        ("thoi_gian_den_gay", "text", "Thời gian đến gãy xương hoặc kiểm duyệt (tháng)", "", "number", "0", "36")]
    bs["ma_tran"] = [d for d in bs["ma_tran"] if d[3] != "gay_xuong_3nam"] + [
        ("1", "Thời gian đến gãy xương đầu tiên (kiểm duyệt khi tử vong/mất dấu/hết 36 tháng)", "ket_cuc_chinh",
         "thoi_gian_den_gay", "thoi_gian_den_su_kien", "KC1", "Hồ sơ (ngày biến cố/kiểm duyệt)", "§4"),
        ("1", "Gãy xương mới (chỉ báo biến cố: 1 = gãy, 0 = kiểm duyệt)", "su_kien", "gay_xuong", "nhi_phan", "SK1",
         "Hồ sơ + phim X-quang", "§4")]
    g0, g1, g3 = sc["pi"]["G0"], sc["pi"]["G1"], sc["pi"]["G3"]
    g0.update({"primary_outcome": kc_sc["name"], "primary_outcome_measure": kc_sc["measure"],
               "primary_outcome_timepoint": kc_sc["timepoint"],
               "outcomes": ["Thời gian đến gãy xương đầu tiên", "Gãy cổ xương đùi trong thời gian theo dõi"],
               "hypothesis_h0": "Nguy cơ tức thời gãy xương ở nhóm dùng PPI kéo dài bằng nhóm không dùng (HR = 1)",
               "hypothesis_h1": "Nguy cơ tức thời gãy xương ở nhóm dùng PPI kéo dài khác nhóm không dùng (HR ≠ 1)"})
    g1.update({"primary_outcome": dict(kc_sc),
               "bias_controls": _sai_lech(g1, mat=(
                   "Không loại ai theo thời gian theo dõi; người chuyển nơi khám được kiểm duyệt tại lần khám cuối; "
                   "phân tích độ nhạy loại người theo dõi dưới 12 tháng")),
               "objectives": ["So sánh thời gian đến gãy xương giữa người từ 60 tuổi dùng thuốc ức chế bơm proton kéo "
                              "dài và người không dùng"],
               "research_question": ("Ở người từ 60 tuổi điều trị ngoại trú, dùng PPI ≥ 12 tháng có làm tăng nguy cơ "
                                     "tức thời gãy xương (HR) so với không dùng không?"),
               "secondary_outcomes": ["Gãy cổ xương đùi trong thời gian theo dõi"]})
    g1["estimand"] = {**g1["estimand"], "variable": "Thời gian đến gãy xương đầu tiên",
                      "population_summary_measure": "Tỷ số nguy cơ tức thời (HR) hiệu chỉnh"}
    g3.update({"effect_size": 1.33, "effect_type": "HR", "p_event": 0.10,
               "effect_source": ("PMID: 26462494 (Zhou 2016, Osteoporos Int) — PPI và gãy xương mọi vị trí RR 1,33 "
                                 "(KTC 95% 1,15–1,54); dùng làm HR giả định (biến cố hiếm)"),
               "p_event_source": vi("Giả định 10% có biến cố trong 36 tháng — chưa có số liệu tại cơ sở"),
               "powered_for_outcome": kc_sc["name"], "software": "run_g3_auto.py (log-rank — Schoenfeld)"})
    g3.pop("p0", None)
    g3.pop("p0_source", None)
    kb["thuan_tap_song_con"] = sc

    # ══ 4. THUẦN TẬP CÓ DỮ LIỆU THIẾU — gán đa trị (MI m=20) là phân tích chính ═════════════════════════════════
    mi = _sao(coh, study=f"{tt}THIEU-MI", id_test="cohort_mi", goc="thuan_tap_phoi_nhiem",
              mo_ta="Thuần tập hồi cứu, hiệp biến thiếu 15% theo MAR (gán đa trị)",
              topic=("Sử dụng thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương ở người từ 60 tuổi điều trị ngoại "
                     "trú khi hồ sơ thiếu dữ liệu hiệp biến: nghiên cứu thuần tập hồi cứu có gán đa trị"),
              bien_the={"thieu": {"cot": ["corticoid", "loang_xuong"], "ty_le": 0.15, "phu_thuoc": "tuoi",
                                  "ma": "KDD", "nhan": "Không có dữ liệu — hồ sơ hồi cứu không ghi"}})
    mi["pi"]["G1"].update({"critical_to_quality": vi("Hồ sơ hồi cứu thiếu ghi chép corticoid/loãng xương ~15% — kế "
                                                     "hoạch gán đa trị định trước ở SAP §6"),
                           "monitoring_plan": vi("Báo cáo tỷ lệ thiếu từng biến sau mỗi 500 hồ sơ")})
    kb["thuan_tap_mi"] = mi

    _ho_so_bien_the(kb, rct, coh, _ky_g2, _nhom_gioi, _sd_khong_ap_dung, _tra_loi_sap)

    # Hai biến thể dưới đây GIỮ NGUYÊN mã đề tài + G0–G6 của kịch bản gốc (khác ở G7/G8) ⇒ dùng chung nền G0 của gốc.
    # ══ 5. TRÍCH DẪN ĐÃ RÚT — tác giả trích nhầm một bài đã rút; A12 phải chặn, tác giả thay nguồn rồi kiểm lại ══════
    # PMID 18453793 (Morisky 2008, J Clin Hypertens) mang loại xuất bản «Retracted Publication» trên PubMed (tra
    # 16/11/2026); nguồn thay: Morisky 1986 (PMID 3945130, Med Care) — tóm tắt: 75% người điểm tuân thủ cao ở năm 2 đạt
    # kiểm soát HA ở năm 5 so với 47% người điểm thấp (P < 0,01).
    rb = _sao(rct, id_test="rct_rut_bai", goc="rct_nhi_phan",
              mo_ta="RCT gốc — bản thảo trích một bài ĐÃ RÚT; A12 phải chặn, tác giả thay nguồn rồi kiểm lại")
    rb["ho_so_tron_vong"]["rut_bai"] = {
        "pmid_rut": "18453793", "pmid_thay": "3945130", "muc": "## I. GIỚI THIỆU",
        "cau_rut": ("Tuân thủ dùng thuốc kém là nguyên nhân thường gặp của huyết áp không kiểm soát; thang tự "
                    "báo cáo 8 câu được báo có giá trị dự báo kiểm soát huyết áp ở người tăng huyết áp ngoại trú "
                    "(PMID 18453793)."),
        "tltk_rut": ("Morisky DE, Ang A, Krousel-Wood M, Ward HJ. Predictive validity of a medication adherence "
                     "measure in an outpatient setting. J Clin Hypertens (Greenwich). 2008;10(5):348-54. "
                     "PMID:18453793"),
        "cau_thay": ("Tuân thủ dùng thuốc kém là nguyên nhân thường gặp của huyết áp không kiểm soát: ở người tăng "
                     "huyết áp tham gia chương trình giáo dục ngoại trú, 75% người có điểm tuân thủ cao ở năm thứ 2 "
                     "đạt kiểm soát huyết áp ở năm thứ 5, so với 47% người có điểm thấp (PMID 3945130)."),
        "tltk_thay": ("Morisky DE, Green LW, Levine DM. Concurrent and predictive validity of a self-reported "
                      "measure of medication adherence. Med Care. 1986;24(1):67-74. PMID:3945130")}
    kb["rct_rut_bai"] = rb

    # ══ 6. VÒNG SỬA SAU PHẢN BIỆN — vòng 1 «Sửa lớn», tác giả sửa, PI xác nhận lại bản thảo, vòng 2 cho nộp ═══════════
    vs = _sao(coh, id_test="cohort_vong_sua", goc="thuan_tap_phoi_nhiem",
              mo_ta="Thuần tập gốc — phản biện vòng 1 «Sửa lớn» (2 lỗi nghiêm trọng), tác giả sửa, vòng 2 cho nộp")
    them_han_che = (
        "Hạn chế về nhiễu chưa đo: hồ sơ ngoại trú không ghi mật độ xương, chỉ số khối cơ thể, hút thuốc và nguy "
        "cơ té ngã — các yếu tố liên quan cả chỉ định PPI lẫn gãy xương. Nhiễu tồn dư này thường làm ước lượng lệch "
        "XA giá trị 1, nên RR quan sát được có thể phóng đại mối liên quan; kết quả cần được kiểm chứng bằng thiết kế "
        "kiểm soát nhiễu mạnh hơn.")
    them_ket_luan = ("Đây là mối LIÊN QUAN trong một nghiên cứu quan sát hồi cứu, không đủ để kết luận PPI gây gãy "
                     "xương; quyết định ngừng hay duy trì PPI vẫn dựa trên chỉ định lâm sàng của từng người bệnh.")
    vs["ho_so_tron_vong"]["vong_sua_G8"] = {
        "vong_1": {
            "ly_do": ("Phương pháp và phân tích theo SAP, nhưng Bàn luận chưa nêu nhiễu chưa đo quan trọng và Kết luận "
                      "có thể đọc thành quan hệ nhân quả cho một thiết kế quan sát."),
            "loi": [("IV. BÀN LUẬN — hạn chế",
                     "Chưa thảo luận nhiễu chưa đo (mật độ xương, chỉ số khối cơ thể, hút thuốc, nguy cơ té ngã) và "
                     "hướng lệch của nó", "Thêm đoạn hạn chế về nhiễu chưa đo và hướng ảnh hưởng lên RR"),
                    ("V. KẾT LUẬN", "Kết luận chưa nói rõ đây là mối liên quan quan sát — dễ đọc thành nhân quả",
                     "Ghi rõ «liên quan», không suy nhân quả; nêu quyết định lâm sàng vẫn theo chỉ định")]},
        "sua": [("## IV. BÀN LUẬN", them_han_che), ("## V. KẾT LUẬN", them_ket_luan)],
        "vong_2": {
            "ly_do": ("Vòng 2: tác giả đã thêm đoạn nhiễu chưa đo ở Bàn luận và sửa Kết luận theo ngôn ngữ «liên "
                      "quan»; hai lỗi nghiêm trọng của vòng 1 đã được xử lý."),
            "doi_chieu": ["IV. BÀN LUẬN — hạn chế: đã thêm đoạn «Hạn chế về nhiễu chưa đo» (đã đọc lại bản sửa)",
                          "V. KẾT LUẬN: đã thêm câu nói rõ mối liên quan quan sát (đã đọc lại bản sửa)"],
            "kiem_co": [them_han_che[:60], them_ket_luan[:60]]}}
    kb["thuan_tap_vong_sua"] = vs

    # ══ 7. KINH TẾ Y TẾ — chi phí–hiệu quả đi kèm RCT gốc (CHEERS 2022, PMID 35017145) ═════════════════════════════
    # Chi phí MÔ PHỎNG (VND): nền 1,8 triệu ± 0,4 triệu/6 tháng; chương trình tin nhắn +600 nghìn/người; người đạt kiểm
    # soát tiết kiệm 150 nghìn (ít khám ngoài kế hoạch). Ngưỡng WTP do chủ nhiệm ấn định cho đơn vị tự nhiên.
    kt = _sao(rct, id_test="rct_kinh_te", goc="rct_nhi_phan",
              mo_ta="RCT gốc + đánh giá chi phí–hiệu quả đi kèm thử nghiệm (ICER, bootstrap, CEAC; CHEERS 2022)",
              bien_the={"kinh_te": {"cot": "chi_phi_6t", "nen": 1_800_000, "sd": 400_000, "chuong_trinh": 600_000,
                                    "tiet_kiem": 150_000}})
    bs = kt["bien_so"]
    bs["bo_bien"] = list(bs["bo_bien"]) + [("chi_phi_6t", "text", "Tổng chi phí y tế trực tiếp 6 tháng (VND, góc nhìn "
                                            "cơ sở y tế)", "", "integer", "0", "20000000")]
    bs["ma_tran"] = list(bs["ma_tran"]) + [
        ("2", "chi phí y tế trực tiếp 6 tháng (góc nhìn cơ sở y tế)", "ket_cuc_phu", "chi_phi_6t", "lien_tuc", "KT1",
         "phiếu chi phí + biểu giá dịch vụ", "SAP §16 chi phí"),
        ("2", "kiểm soát huyết áp tháng 6 (đơn vị hiệu quả)", "ket_cuc_phu", "kiem_soat_t6", "nhi_phan", "C1",
         "đo huyết áp chuẩn hoá", "SAP §16 hiệu quả"),
        ("2", "nhóm nhận tin nhắn SMS", "phoi_nhiem", "nhom", "nhi_phan", "R1", "danh sách ngẫu nhiên",
         "SAP §16 nhánh")]
    g1 = kt["pi"]["G1"]
    g1["objectives"] = list(g1["objectives"]) + [
        "Đánh giá chi phí–hiệu quả của chương trình tin nhắn so với chăm sóc thường quy trong 6 tháng (ICER: chi phí "
        "cho thêm một người đạt kiểm soát huyết áp, góc nhìn cơ sở y tế)"]
    g1["aim"] = ("Đánh giá hiệu quả và chi phí–hiệu quả của chương trình tin nhắn nhắc uống thuốc so với chăm sóc "
                 "thường quy ở người tăng huyết áp điều trị ngoại trú")
    g1["secondary_outcomes"] = list(g1.get("secondary_outcomes") or []) + [
        "Chi phí y tế trực tiếp 6 tháng (VND) và tỷ số chi phí–hiệu quả gia tăng (ICER)"]
    g1["economic_evaluation"] = {
        "loai_phan_tich": "Phân tích chi phí–hiệu quả (CEA) đi kèm thử nghiệm, trên dữ liệu cá thể",
        "perspective": "Cơ sở y tế (chi phí trực tiếp y tế do phòng khám chi trả)",
        "comparator": "Chăm sóc thường quy — nhánh chứng của thử nghiệm",
        "time_horizon": "6 tháng, bằng thời gian theo dõi (không ngoại suy)",
        "discounting": "Không chiết khấu — khung thời gian ≤ 1 năm",
        "currency_year": "VND, giá năm 2026",
        "cost_items": vi("Khám, thuốc hạ áp, xét nghiệm theo dõi (biểu giá dịch vụ của bệnh viện) và chi phí vận hành "
                         "chương trình tin nhắn (hợp đồng nhà mạng, nhân lực)"),
        "effect_measure": "Thêm một người đạt kiểm soát huyết áp tại tháng 6 (đơn vị tự nhiên)",
        # 22/11/2026 (CHEERS 2022 mục 13, 18 — chuẩn đòi nêu rõ cả khi không làm; mục 19 ở dưới): lời khai của chủ nhiệm
        "outcome_valuation": ("Không định giá theo thoả dụng: hiệu quả tính bằng số người đạt kiểm soát huyết áp (đơn "
                              "vị tự nhiên), không quy đổi QALY nên không dùng bộ trọng số thoả dụng"),
        "wtp": "5.000.000 VND cho thêm một người đạt kiểm soát huyết áp",
        "wtp_source": vi("Chủ nhiệm ấn định cho đơn vị tự nhiên — chưa có ngưỡng chuẩn quốc gia; báo CEAC 0–3 × "
                         "ngưỡng để người đọc tự đặt ngưỡng"),
        "heterogeneity": ("Không ước lượng chi phí–hiệu quả theo phân nhóm: cỡ mẫu tính cho kết cục lâm sàng chính, "
                          "không đủ lực cho phân nhóm; phân nhóm nam/nữ định trước chỉ áp cho kết cục lâm sàng"),
        "patient_involvement": ("Không có người bệnh tham gia thiết kế phân tích kinh tế (ghi rõ theo CHEERS 2022 mục "
                                "21)"),
        # 22/11/2026 (CHEERS 2022 mục 19)
        "distributional_effects": vi("Không phân tích tác động phân bố theo nhóm thu nhập hay vùng vì phiếu thu thập "
                                     "không ghi thu nhập và mẫu từ một cơ sở; nêu là hạn chế khi diễn giải"),
        "bien_nhom": "nhom", "bien_chi_phi": "chi_phi_6t", "bien_hieu_qua": "kiem_soat_t6"}
    hs = kt["ho_so_tron_vong"]
    hs["g6"] = list(hs["g6"]) + [{
        "id": "KT_chi_phi_hieu_qua", "vai": "phu", "sap_muc": "§16", "sap_neo": "ICER = ΔC/ΔE",
        "mo_ta": "Chi phí–hiệu quả 6 tháng: ICER, NMB, bootstrap 2000 lần, CEAC (CHEERS 2022)",
        "tham_so": {"loai_dac_thu": "kinh_te", "nhom": "nhom", "chi_phi": "chi_phi_6t", "hieu_qua": "kiem_soat_t6",
                    "nguong_wtp": 5000000}}]
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = list(dg["bang"]) + [
        _dong("Chi phí y tế trực tiếp 6 tháng", "Chi phí gia tăng ΔC (VND, KTC 95% bootstrap)", "delta_c",
              "G6_KT_chi_phi_hieu_qua", "ICER {icer} VND cho thêm một người đạt kiểm soát ({goc_phan_tu})"),
        _dong("Chi phí–hiệu quả tại ngưỡng WTP {wtp} VND", "Lợi ích ròng gia tăng NMB (VND, KTC 95% bootstrap)", "nmb",
              "G6_KT_chi_phi_hieu_qua", "{ceac_wtp}% lần lặp bootstrap cho thấy chi phí–hiệu quả tại ngưỡng")]
    dg["muc_2"] = dg["muc_2"] + (
        " Về kinh tế (SAP §16), chương trình tin nhắn tốn thêm {delta_c} VND mỗi người trong 6 tháng "
        "(KTC 95% bootstrap {delta_c_duoi} đến {delta_c_tren}); ICER {icer} VND cho thêm một người đạt "
        "kiểm soát huyết áp. Tại ngưỡng {wtp} VND do chủ nhiệm ấn định, NMB là {nmb} VND (KTC 95% "
        "{nmb_duoi} đến {nmb_tren}) và {ceac_wtp}% lần lặp bootstrap cho thấy chi phí–hiệu quả; ngưỡng "
        "không phải chuẩn quốc gia nên đường CEAC được báo đủ 0–3 lần ngưỡng.")
    dg["muc_4"] = dg["muc_4"] + (
        " Hạn chế của phần kinh tế: góc nhìn cơ sở y tế bỏ qua chi phí của người bệnh (đi lại, mất ngày công); khung 6 "
        "tháng không gồm biến cố tim mạch dài hạn mà kiểm soát huyết áp phòng được.")
    hs["dien_giai"] = dg
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"], "checklist": "CONSORT 2025 + CHEERS 2022 (PMID 35017145)"}
    # 23/11/2026: ô §3 «ai thực hiện can thiệp» — cùng chương trình tin nhắn, kèm ghi nguồn lực làm dữ liệu chi phí
    hs["tra_loi_G7"] = [(r"ai thuc hien can thiep", (
        "Điều dưỡng phụ trách chương trình tin nhắn (không tham gia đo huyết áp) cài lịch gửi tự động và kiểm nhật ký "
        "gửi tin hằng tuần; tuân thủ đo bằng tỷ lệ tin nhắn gửi thành công; giờ công điều dưỡng và cước tin nhắn của "
        "chương trình được ghi hằng tháng làm dữ liệu chi phí")), *hs["tra_loi_G7"]]
    # 06/12/2026 (CHEERS 2022 mục 1): tiêu đề nêu đánh giá kinh tế và các can thiệp so sánh — chủ đề G0 giữ nguyên để
    # đọc chung nền G0 của gốc. Mục 25: tác giả nêu khác biệt do sự tham gia của người bệnh tạo ra — kịch bản không có
    # người bệnh tham gia (khớp SAP §16 mục 21)
    kt["tieu_de"] = f"{kt['topic']} kèm phân tích chi phí–hiệu quả"
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "patient_involvement_effect": (
        "Không có người bệnh, cộng đồng hay bên liên quan tham gia thiết kế hay phân tích kinh tế (SAP §16) nên sự "
        "tham gia không tạo ra khác biệt nào cho cách tiếp cận hay phát hiện của nghiên cứu")}
    kb["rct_kinh_te"] = kt

    # ══ 8. HỖN HỢP GIẢI THÍCH TUẦN TỰ — RCT gốc + phỏng vấn sâu giải thích kết quả (GRAMMS, PMID 18416914) ═════════
    # Đề tài giữ mã thiết kế «rct» (cấu phần định lượng); cấu phần định tính + tích hợp khai ở G1.mixed_methods
    # (tools/hon_hop.py). Phỏng vấn sau khi khoá phân tích định lượng, chọn có chủ đích theo kết quả (đạt/không đạt
    # kiểm soát) — đúng mô hình giải thích tuần tự của Creswell & Plano Clark.
    # Giữ mã đề tài của RCT gốc ⇒ dùng chung nền G0 đã lưu (giả lập ngoại tuyến), như «kinh tế», «trích dẫn đã rút».
    hh = _sao(rct, id_test="rct_hon_hop", goc="rct_nhi_phan",
              mo_ta="RCT gốc + cấu phần định tính giải thích tuần tự (thiết kế hỗn hợp; GRAMMS + COREQ)")
    g1 = hh["pi"]["G1"]
    g1["objectives"] = list(g1["objectives"]) + [
        "Tìm hiểu trải nghiệm của người bệnh với chương trình tin nhắn và lý do đạt hoặc không đạt kiểm soát huyết áp "
        "sau 6 tháng, nhằm giải thích kết quả của thử nghiệm"]
    g1["aim"] = ("Đánh giá hiệu quả của chương trình tin nhắn nhắc uống thuốc lên kiểm soát huyết áp và tìm hiểu trải "
                 "nghiệm của người bệnh để giải thích kết quả, ở người tăng huyết áp điều trị ngoại trú")
    # 22/11/2026 (SRQR 2014 mục S3): khoảng trống của đề tài hỗn hợp gồm cả phần cấu phần định tính trả lời
    g1["knowledge_gap"] = ("Thiếu RCT tại Việt Nam với kết cục tỷ lệ kiểm soát huyết áp sau 6 tháng, và chưa có nghiên "
                           "cứu tìm hiểu vì sao một số người vẫn không đạt kiểm soát dù nhận tin nhắn")
    g1["mixed_methods"] = {
        "thiet_ke": "giai_thich_tuan_tu",
        "ly_do": vi("Thử nghiệm trả lời chương trình tin nhắn có cải thiện kiểm soát huyết áp hay không, nhưng không "
                    "cho biết vì sao một số người vẫn không đạt kiểm soát dù nhận tin nhắn; phỏng vấn sâu sau thử "
                    "nghiệm giúp giải thích kết quả và gợi ý cách điều chỉnh chương trình trước khi triển khai rộng"),
        "uu_tien": "dinh_luong",
        "cau_phan_dinh_tinh": {
            "muc_tieu": [len(g1["objectives"])],  # mục tiêu vừa thêm ở trên — cấu phần định tính trả lời
            "central_phenomenon": vi("Trải nghiệm nhận tin nhắn nhắc uống thuốc và các yếu tố giúp hoặc cản trở việc "
                                     "uống thuốc đều đặn"),
            "qualitative_approach": "Phân tích chủ đề (thematic analysis) theo Braun và Clarke",
            "chon_mau": vi("Chọn mẫu có chủ đích trong nhóm can thiệp theo kết quả tháng 6 (đạt và không đạt kiểm "
                           "soát huyết áp), đa dạng về giới và nhóm tuổi"),
            "co_mau_du_kien": "Khoảng 16–20 người (8–10 người mỗi nhóm kết quả), dừng khi đạt bão hoà",
            # 22/11/2026 (SRQR 2014 mục S10 — tính lặp của quy trình thu thập): thu thập và phân tích xen kẽ tới bão hoà
            "data_collection_method": vi("Phỏng vấn sâu bán cấu trúc 30–45 phút tại phòng khám hoặc qua điện thoại, "
                                         "ghi âm khi người tham gia đồng ý, gỡ băng nguyên văn; thu thập lặp lại song "
                                         "song với phân tích cho tới khi đạt bão hoà"),
            "saturation_criterion": "Ba cuộc phỏng vấn liên tiếp không xuất hiện mã mới",
            # 22/11/2026 (COREQ 2007, SRQR 2014): quy trình định tính PI chốt khi thiết kế — cùng khoá với đề tài định
            # tính (hon_hop.KHOA_QUY_TRINH_DINH_TINH); khớp «hai nghiên cứu viên mã hoá độc lập» ở phan_tich
            "research_paradigm": ("Hệ hình thực dụng của nghiên cứu hỗn hợp: cấu phần định tính nhằm giải thích "
                                  "kết quả định lượng từ góc nhìn người bệnh, phù hợp với mô hình giải thích tuần"
                                  " tự"),
            "interviewer": ("Người phỏng vấn là cán bộ nghiên cứu định tính của nhóm (một người, nữ, thạc sĩ y tế"
                            " công cộng), đã được tập huấn phỏng vấn sâu; nghiên cứu viên này trực tiếp phỏng "
                            "vấn, không điều trị và không quen biết người tham gia trước nghiên cứu"),
            "participant_information": ("Khi liên hệ và trước khi phỏng vấn, người phỏng vấn giới thiệu bản thân,"
                                        " vai trò trong nhóm nghiên cứu và mục đích của cấu phần định tính"),
            "researcher_reflexivity": ("Người phỏng vấn biết kết quả định lượng của thử nghiệm nên có thể thiên "
                                       "về giải thích có lợi cho chương trình tin nhắn; nhóm ghi nhật ký phản tư "
                                       "sau mỗi cuộc phỏng vấn và mời một thành viên không tham gia thiết kế "
                                       "chương trình rà soát bộ mã"),
            "participant_approach": ("Cán bộ nghiên cứu liên hệ qua điện thoại người được chọn trong nhóm can "
                                     "thiệp, giới thiệu mục đích và hẹn lịch phỏng vấn"),
            "non_participation": ("Số người từ chối tham gia hoặc rút lui và lý do được ghi vào sổ tuyển chọn của"
                                  " cấu phần định tính"),
            "interview_setting": ("Phỏng vấn tại phòng riêng của phòng khám hoặc qua điện thoại khi người tham "
                                  "gia ở xa; chỉ có người phỏng vấn và người tham gia, không có người khác có mặt"),
            "interview_guide_pilot": ("Hướng dẫn phỏng vấn bán cấu trúc (Phụ lục C) đã thử trước trên 2 người "
                                      "bệnh ngoài mẫu và giữ nguyên trong suốt quá trình thu thập"),
            "repeat_interviews": ("Mỗi người tham gia được phỏng vấn một lần, không phỏng vấn lại"),
            "recording_field_notes": ("Mọi cuộc phỏng vấn được ghi âm bằng máy ghi âm kỹ thuật số khi người tham "
                                      "gia đồng ý; người phỏng vấn ghi chép thực địa ngay sau mỗi cuộc phỏng vấn"),
            "transcript_return": ("Không gửi lại bản gỡ băng cho người tham gia; bản tóm tắt chủ đề được kiểm tra"
                                  " lại với người tham gia"),
            "coding_process": ("Bộ mã do hai nghiên cứu viên mã hoá độc lập xây dựng từ 3 bản gỡ băng đầu, cây mã"
                               " gửi kèm ở tệp bổ sung; chủ đề rút ra từ dữ liệu theo hướng quy nạp, phân tích tiến"
                               " hành song song với thu thập dữ liệu; mã được quản lý bằng bảng tính có kiểm soát"
                               " phiên bản, không dùng phần mềm phân tích định tính chuyên dụng; nhật ký quyết "
                               "định mã hoá được lưu; kết quả trình bày theo chủ đề kèm trích lời minh hoạ đã khử"
                               " định danh có mã người tham gia, cùng mô tả dày bối cảnh để người đọc đánh giá "
                               "khả năng chuyển giao"),
            "phan_tich": vi("Hai nghiên cứu viên mã hoá độc lập theo bộ mã xây dựng từ 3 bản gỡ băng đầu, thảo luận "
                            "đồng thuận; người thứ ba phân xử khi bất đồng"),
            "interview_guide": [
                {"chu_de": "Mở đầu", "cau_hoi": "Anh/chị có thể kể lại những tháng nhận tin nhắn nhắc uống thuốc?",
                 "goi_mo": ["Tin nhắn thường đến vào lúc nào trong ngày?",
                            "Anh/chị thường làm gì khi nhận được tin nhắn?"]},
                {"chu_de": "Việc uống thuốc hằng ngày", "cau_hoi": vi("Điều gì giúp anh/chị uống thuốc huyết áp đều "
                                                                     "đặn, và điều gì khiến anh/chị đôi khi quên "
                                                                     "hoặc bỏ thuốc?"),
                 "goi_mo": ["Anh/chị có thể cho một ví dụ cụ thể không?",
                            "Gia đình có vai trò gì trong việc này?"]},
                {"chu_de": "Đánh giá chương trình", "cau_hoi": vi("Theo anh/chị, tin nhắn có ích ở điểm nào và "
                                                                  "chưa phù hợp ở điểm nào?"),
                 "goi_mo": ["Nội dung, giờ gửi hoặc số lần gửi nên thay đổi thế nào?"]},
                {"chu_de": "Kết thúc", "cau_hoi": "Còn điều gì anh/chị muốn chia sẻ thêm mà chúng tôi chưa hỏi?",
                 "goi_mo": []}]},
        "tich_hop": {
            "thoi_diem": vi("Sau khi khoá phân tích định lượng: kết quả tháng 6 dùng để chọn người phỏng vấn, và hai "
                            "bộ kết quả được hợp nhất ở giai đoạn diễn giải"),
            "cach": vi("Kết nối theo chọn mẫu (kết quả định lượng xác định nhóm được mời phỏng vấn) và hợp nhất bằng "
                       "bảng tích hợp, đối chiếu từng kết quả định lượng với chủ đề định tính tương ứng"),
            "nguoi": vi("Chủ nhiệm đề tài cùng nghiên cứu viên định tính; thống kê viên tham gia đối chiếu kết quả "
                        "định lượng"),
            # 22/11/2026 (GRAMMS 2008 mục 5, 6): hạn chế phát sinh do kết hợp và hiểu biết dự kiến thu được nhờ kết hợp
            "han_che": ("Hạn chế do kết hợp hai cấu phần: người được phỏng vấn đã biết mình ở nhóm can thiệp và "
                        "kết quả huyết áp tháng 6 của mình, nên lời kể của cấu phần định tính có thể bị kết quả "
                        "định lượng định hướng; ngược lại cấu phần định lượng không đo được lý do không đạt kiểm "
                        "soát"),
            "hieu_biet_du_kien": ("Kết hợp hai cấu phần giúp giải thích vì sao một số người nhận tin nhắn vẫn "
                                  "không đạt kiểm soát huyết áp và gợi ý cách điều chỉnh nội dung, giờ gửi tin "
                                  "nhắn trước khi triển khai rộng"),
            "chu_de": [
                {"chu_de": "Hiệu quả của chương trình tin nhắn",
                 "dinh_luong": "Tỷ lệ kiểm soát huyết áp tháng 6 theo nhóm (kết cục chính)",
                 "dinh_tinh": "Trải nghiệm nhận tin nhắn và cách người bệnh phản hồi"},
                {"chu_de": "Người không đạt kiểm soát dù nhận tin nhắn",
                 "dinh_luong": "Tỷ lệ không đạt kiểm soát trong nhóm can thiệp",
                 "dinh_tinh": "Rào cản uống thuốc đều đặn"},
                {"chu_de": "Khả năng áp dụng rộng",
                 "dinh_luong": "Biến cố bất lợi theo nhóm (kết cục an toàn)",
                 "dinh_tinh": "Đề xuất điều chỉnh nội dung và giờ gửi tin nhắn"}]}}
    hs = hh["ho_so_tron_vong"]
    dg = copy.deepcopy(hs["dien_giai"])
    dg["muc_4"] = dg["muc_4"] + (
        " Cấu phần định tính giải thích (phỏng vấn sâu người nhóm can thiệp đạt và không đạt kiểm soát) được thực "
        "hiện sau khi khoá phân tích định lượng theo SAP §17; kết quả tích hợp trình bày bằng bảng tích hợp và báo "
        "cáo theo GRAMMS. Khả năng chuyển giao của kết quả định tính giới hạn ở người tăng huyết áp điều trị ngoại "
        "trú có bối cảnh tương tự, nhờ mô tả dày bối cảnh phòng khám và đặc điểm người được phỏng vấn.")
    # GRAMMS 2008 mục 5, 6 ở bàn luận: bộ sinh G7 viết từ tich_hop.han_che (G1) và chủ đề định tính theo nhóm kết quả
    # (khoi_dinh_tinh_g7) — không chép lại ở diễn giải để bản thảo khỏi nói hai lần
    hs["dien_giai"] = dg
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"],
                          "checklist": "CONSORT 2025 + GRAMMS (PMID 18416914) + COREQ (PMID 17872937)"}
    # 23/11/2026: ô §3 «ai thực hiện can thiệp» — người gửi tin tách khỏi người đo huyết áp và người phỏng vấn sâu
    hs["tra_loi_G7"] = [(r"ai thuc hien can thiep", (
        "Điều dưỡng phụ trách chương trình tin nhắn (không tham gia đo huyết áp, không phỏng vấn sâu ở cấu phần định "
        "tính) cài lịch gửi tự động và kiểm nhật ký gửi tin hằng tuần; tuân thủ đo bằng tỷ lệ tin nhắn gửi thành "
        "công")),
        # 24/12/2026: kết luận của bài hỗn hợp trả lời cả hai mục tiêu
        (r"^conclusions?$|2.3 cau tom tat", (
            "Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc làm tăng tỷ lệ kiểm soát huyết áp sau "
            "6 tháng so với chăm sóc thường quy. Người không đạt kiểm soát dù nhận tin nhắn nêu ba lý do: quên thuốc "
            "khi đi làm xa, tự giảm thuốc vì lo tác dụng phụ và tin nhắn đến lúc không tiện đọc")), *hs["tra_loi_G7"]]
    # 06/12/2026 (SRQR 2014 S1): tiêu đề nêu cấu phần định tính của thiết kế hỗn hợp, như tác giả thật viết
    hh["tieu_de"] = f"{hh['topic']} kèm phỏng vấn sâu định tính"
    kb["rct_hon_hop"] = hh
    kb["benh_chung_ghep_cap"] = _ghep_cap(GL.KICH_BAN["benh_chung"], _ky_g2, _tra_loi_sap)
    kb["benh_chung_ghep_cap_thieu"] = _ghep_cap_thieu(kb["benh_chung_ghep_cap"])
    kb["benh_chung_ghep_cap_hiem"] = _ghep_cap_hiem(kb["benh_chung_ghep_cap"])
    kb["benh_chung_long_thuan_tap"] = _benh_chung_long(kb["benh_chung_ghep_cap"], vi)  # 17/12/2026: bệnh–chứng lồng
    kb["benh_chung_ca_bat_cheo"] = _ca_bat_cheo(kb["benh_chung_ghep_cap"], vi)  # 17/12/2026: ca bắt chéo (9/23)
    # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — cùng đề tài NSAID–xuất huyết, chỉ gồm ca, Poisson có điều kiện
    kb["benh_chung_sccs"] = _sccs(GL.KICH_BAN["benh_chung"], vi)
    # 17/12/2026 (loại 12/23): liên quan di truyền — cùng đề tài NSAID–xuất huyết tiêu hoá trên, nhưng mọi người
    # tham gia đều dùng NSAID và phơi nhiễm khảo sát là KIỂU GEN CYP2C9*3 (logistic cộng tính theo số bản sao alen)
    kb["benh_chung_di_truyen"] = _di_truyen(GL.KICH_BAN["benh_chung"], vi)
    # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — đề tài PPI–gãy xương của thuần tập, đơn vị là xã/phường, khung
    # mã chuỗi cắt ngang; nhị thức âm offset log số ca kỳ vọng
    kb["cat_ngang_sinh_thai"] = _sinh_thai(GL.KICH_BAN["cat_ngang_mo_ta"], coh, vi)
    kb["cat_ngang_pls_sem"] = _pls_sem(GL.KICH_BAN["cat_ngang_mo_ta"], vi, tt, _ky_g2, _tra_loi_sap, _nhom_gioi)
    kb["rct_buoc_thang"] = _buoc_thang(kb["rct_cum"], vi)  # 04/12/2026: biến thể stepped-wedge
    kb["rct_bat_cheo"] = _bat_cheo(rct, vi, tt)  # 04/12/2026: biến thể bắt chéo 2 × 2 (Hills–Armitage)
    # 17/12/2026 (loại 13/23): thử nghiệm giai thừa 2 × 2 — cùng đề tài tin nhắn, thêm yếu tố B tự đo huyết áp tại nhà
    kb["rct_giai_thua"] = _giai_thua(rct, vi)
    kb["rct_thi_diem"] = _thi_diem(rct, vi)  # 15/12/2026: thí điểm/khả thi (CONSORT Pilot 2016)
    kb["thuan_tap_its"] = _chuoi_thoi_gian(coh, vi, tt)  # 04/12/2026: chuỗi thời gian ngắt quãng (hồi quy phân đoạn)
    # 16/12/2026: cải tiến chất lượng (SQUIRE 2.0) — cùng đề tài ITS, khai biến thể kế thừa bộ máy ITS
    kb["thuan_tap_cai_tien_cl"] = _cai_tien_chat_luong(kb["thuan_tap_its"], vi)
    # 16/12/2026: nghiên cứu triển khai (StaRI 2017) — cùng đề tài ITS, khai biến thể kế thừa bộ máy ITS
    kb["thuan_tap_trien_khai"] = _trien_khai(kb["thuan_tap_its"], vi)
    kb["thuan_tap_truoc_sau"] = _truoc_sau(coh, vi, tt)  # 05/12/2026: trước–sau ghép cặp (McNemar, t ghép cặp)
    kb["thuan_tap_mot_nhanh"] = _mot_nhanh(kb["thuan_tap_truoc_sau"], vi)  # 08/12/2026: một nhánh Simon 5/15 → 18/46
    kb["rct_do_lap"] = _do_lap(rct, vi)  # 06/12/2026: RCT đo lặp (mô hình hỗn hợp nhóm × thời gian)
    # 06/12/2026: thuần tập có tử vong cạnh tranh (Fine–Gray) — kế thừa thuần tập sống còn đã có hồ sơ trọn vòng
    kb["thuan_tap_canh_tranh"] = _canh_tranh(kb["thuan_tap_song_con"], vi)
    # 17/12/2026 (loại 8/23): ca–thuần tập — cùng đề tài sống còn, tiểu thuần tập ngẫu nhiên + mọi ca, Cox có trọng số
    kb["thuan_tap_ca_thuan_tap"] = _ca_thuan_tap(kb["thuan_tap_song_con"], vi)
    kb["thuan_tap_diem_xu_huong"] = _diem_xu_huong(coh, vi)  # 06/12/2026: thuần tập IPTW (điểm xu hướng, ATE)
    # 16/12/2026 (loại 5/23): mô phỏng thử nghiệm đích — cùng đề tài IPTW, người mới khởi trị, TARGET 2025
    kb["thuan_tap_mo_phong_tn_dich"] = _mo_phong_tn_dich(kb["thuan_tap_diem_xu_huong"], vi)
    kb["thuan_tap_duoc_dich_te_rwd"] = _duoc_dich_te_rwd(kb["thuan_tap_diem_xu_huong"], vi)
    kb["rct_nhi_thuc_am"] = _nhi_thuc_am(rct, vi)  # 06/12/2026: RCT kết cục đếm (nhị thức âm, offset log thời gian)
    kb["cat_ngang_dong_thuan"] = _dong_thuan(GL.KICH_BAN["cat_ngang_mo_ta"], vi)  # 06/12/2026: đồng thuận 2 phép đo
    kb["cat_ngang_chuoi_ca"] = _chuoi_ca(GL.KICH_BAN["cat_ngang_mo_ta"], vi)  # 08/12/2026: chuỗi ca (độ chính xác)
    # 10/12/2026 (YC-06): tổng quan ô — tái phân tích các thử nghiệm gốc duy nhất + chồng lấn (CCA), AMSTAR 2,
    # PRIOR 2022
    kb["tong_quan_o"] = _tong_quan_o(GL.KICH_BAN["tong_quan_gop"], vi)
    # 11/12/2026 (YC-06): tổng quan phạm vi — bản đồ chứng cứ (số nguồn theo nhóm, KTC Wilson, ô trống), PRISMA-ScR
    kb["tong_quan_pham_vi"] = _tong_quan_pham_vi(GL.KICH_BAN["tong_quan_gop"], vi)
    # 11/12/2026 (YC-06): gộp mạng lưới — SGLT2i, GLP-1 RA, DPP-4i với giả dược (trực tiếp + gián tiếp), PRISMA-NMA
    kb["tong_quan_gop_mang_luoi"] = _gop_mang_luoi(GL.KICH_BAN["tong_quan_gop"], vi)
    # 10/12/2026 (YC-06): ngẫu nhiên Mendel hai mẫu — bảng thống kê tóm tắt GWAS (mỗi dòng một SNP), nền G0 riêng
    kb["cat_ngang_mr"] = _ngau_nhien_mendel(GL.KICH_BAN["cat_ngang_mo_ta"], vi)
    # 16/12/2026 (loại 3/23): báo cáo ca lâm sàng — một người bệnh, 4 mốc theo dõi, CARE 2013
    kb["cat_ngang_bao_cao_ca"] = _bao_cao_ca(GL.KICH_BAN["cat_ngang_mo_ta"], vi)
    # 16/12/2026 (loại 4/23): đồng thuận chuyên gia Delphi — 12 tiêu chí × 3 vòng, thang 1–9, ACCORD 2024
    kb["cat_ngang_delphi"] = _delphi(GL.KICH_BAN["cat_ngang_mo_ta"], vi)
    # 11/12/2026 (YC-06): loạt thử nghiệm N-of-1 — giờ uống thuốc hạ áp của từng người, 3 chu kỳ, nền G0 của bắt chéo
    kb["rct_n_cua_1"] = _n_cua_1(rct, vi, tt)
    # 06/12/2026: can thiệp có nhóm chứng đồng thời không ngẫu nhiên (phân nhóm xen kẽ theo tuần, RR hiệu chỉnh nhiễu)
    kb["thuan_tap_ban_thuc_nghiem"] = _ban_thuc_nghiem(coh, vi, tt)
    # 24/11/2026: đề tài ĐỐI CHỨNG CÔNG KHAI — G5 nhập dữ liệu THẬT đã công bố (tools/gia_lap_doi_chung.py)
    import gia_lap_doi_chung as GDC  # noqa: PLC0415

    kb.update(GDC.kich_ban_doi_chung())
    import gia_lap_gioi_tinh as GGT  # noqa: PLC0415

    GGT.gan(kb)  # 26/12/2026 (SAGER 2016): lời khai về giới tính theo chủ đề và tiêu chuẩn loại của từng biến thể
    return _bo_phan_rieng_cua_bai_goc(kb, GL.KICH_BAN)


def _bo_phan_rieng_cua_bai_goc(kb: Dict[str, Dict[str, Any]], goc: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Tên bài, tóm tắt tiếng Anh (`tac_gia_G7.ban_nop`), tạp chí đích là của riêng một bài; biến thể không dùng lại.
    26/12/2026: bảy kịch bản cắt ngang chép nguyên của bài tăng huyết áp gốc, dù đề tài khác hẳn; bài PLS-SEM sập vì câu
    tiếng Anh ấy đòi số người có huyết áp được kiểm soát."""
    def cua(b: Dict[str, Any]) -> Dict[str, Any]:
        return (b.get("ho_so_tron_vong") or {}).get("tac_gia_G7") or {}

    rieng = [cua(b)["ban_nop"] for b in goc.values() if cua(b).get("ban_nop")]
    for b in kb.values():
        if cua(b).get("ban_nop") in rieng:
            b["ho_so_tron_vong"] = {**b["ho_so_tron_vong"], "tac_gia_G7": {
                k: v for k, v in cua(b).items() if k not in ("ban_nop", "target_journal")}}
    return kb


def _ghep_cap(bc: Dict[str, Any], _ky_g2: Callable, _tra_loi_sap: Callable) -> Dict[str, Any]:
    """BỆNH–CHỨNG GHÉP CẶP CÁ THỂ 1 ca : 2 chứng theo giới và tuổi ± 2 năm (23/11/2026 — điều phối giao: «logistic có
    điều kiện cho bệnh–chứng ghép cặp cá thể … dữ liệu giả lập cần một biến thể có mã bộ ghép thật»).

    Kế thừa kịch bản bệnh–chứng ghép tần suất; khác ở chỗ PI chốt matching_type individual ⇒ SAP §4 hồi quy logistic CÓ
    ĐIỀU KIỆN theo bộ ghép ⇒ G6 chạy statsmodels ConditionalLogit theo `ma_bo_ghep`, R survival::clogit, SPSS COXREG
    phân tầng. Giới, tuổi là BIẾN GHÉP (vai trò bien_ghep — hằng/gần hằng trong bộ) ⇒ không vào mô hình có điều kiện,
    nhưng vào mô hình gán đa trị. 23/11/2026 (chiều): cỡ mẫu theo Dupont 1988 (M = 2, φ), biến cố hiếm theo Firth có
    điều kiện (firth_dk)."""
    # GIỮ mã đề tài + chủ đề của kịch bản gốc (G0 trùng hệt) ⇒ đọc thẳng nền G0 đã lưu của gốc (`nen_g0_tu`, như kịch
    # bản chân thực); khác ở thiết kế chọn chứng (G1) trở đi
    gc = _sao(bc, id_test="case_control_ghep_cap", goc="benh_chung", nen_g0_tu="benh_chung",
              mo_ta="Bệnh–chứng ghép cặp cá thể 1:2 theo giới và tuổi (logistic có điều kiện theo bộ ghép)",
              bien_the={"ghep_cap": {"cot": "ma_bo_ghep", "so_chung": 2, "dung": ["gioi"], "lech": {"tuoi": 2}}})
    bs = gc["bien_so"]
    bs["bo_bien"] = list(bs["bo_bien"]) + [("ma_bo_ghep", "text", "Mã bộ ghép (một ca và 2 chứng ghép cặp với ca đó)",
                                            "", "integer", "1", "9999")]
    bs["ma_tran"] = [d for d in bs["ma_tran"] if d[3] not in ("tuoi", "gioi")] + [
        ("1", "Tuổi (biến ghép cặp cá thể, chênh ≤ 2 năm trong bộ)", "bien_ghep", "tuoi", "lien_tuc", "HB2",
         "Phỏng vấn + hồ sơ", "§6"),
        ("1", "Giới (biến ghép cặp cá thể, trùng trong bộ)", "bien_ghep", "gioi", "nhi_phan", "HB3", "Phỏng vấn",
         "§6"),
        ("1", "Bộ ghép (một ca cùng 2 chứng ghép cặp theo giới và tuổi ± 2 năm)", "bo_ghep", "ma_bo_ghep", "lien_tuc",
         "BG1", "Sổ tuyển chọn chứng", "§4")]
    g1 = gc["pi"]["G1"]
    g1.update({
        # STROBE 6b (K17): nêu tiêu chí ghép và số chứng cho mỗi ca
        "control_source": ("Người khám ngoại trú cùng cơ sở trong cùng tuần với ca, ghép cặp cá thể: mỗi ca được ghép "
                           "cặp theo đúng giới và tuổi chênh không quá 2 năm với 2 chứng (2 chứng cho mỗi ca; mỗi ca "
                           "cùng 2 chứng của mình là một bộ ghép có mã bộ ghép riêng), để nhóm chứng đại diện cho phân "
                           "bố phơi nhiễm NSAID của quần thể nguồn sinh ra ca trong cùng thời gian"),
        "matching_type": "individual",
        "study_schema_timeline": ("Xác định ca → chọn 2 chứng ghép cặp cá thể theo giới và tuổi (± 2 năm), ghi mã bộ "
                                  "ghép → phỏng vấn phơi nhiễm → trích hồ sơ đơn thuốc"),
        "bias_controls": [
            dict(g1["bias_controls"][0]),
            {**g1["bias_controls"][1],
             "bien_phap": ("Chọn chứng cùng cơ sở và cùng tuần với ca, ghép cặp cá thể 2 chứng : 1 ca theo giới và "
                           "tuổi (± 2 năm), ghi mã bộ ghép cho từng bộ")},
            {**g1["bias_controls"][2],
             "bien_phap": ("Thu thập và hiệu chỉnh trong hồi quy logistic có điều kiện theo bộ ghép; giới và tuổi đã "
                           "được kiểm soát bằng ghép cặp cá thể")}]})
    g1["estimand"] = {**g1["estimand"], "population_summary_measure": "Tỷ số chênh (OR) có điều kiện hiệu chỉnh"}
    # 23/11/2026 (chiều): cỡ mẫu bệnh–chứng ghép cặp cá thể theo Dupont 1988 (G3 run_g3_auto, không còn công thức hai tỷ
    # lệ không ghép) — M = số chứng mỗi ca, φ = tương quan phơi nhiễm giữa ca và chứng cùng bộ
    gc["pi"]["G3"].update({
        "so_chung_moi_ca": 2, "phi": 0.2,
        "phi_source": ("Giả định φ = 0,2 (tương quan phơi nhiễm vừa giữa ca và chứng cùng giới, cùng tuổi) — chưa có "
                       "số liệu tại cơ sở; lực giảm khi φ tăng (Dupont 1988, PMID 3233252)"),
        "software": "run_g3_auto.py (bệnh–chứng ghép cặp cá thể — Dupont 1988)"})
    hs = gc["ho_so_tron_vong"]
    hs["G2"] = {**hs["G2"], "public_title": "NSAID và xuất huyết tiêu hoá trên ở người cao tuổi (ghép cặp cá thể)"}
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999983")
    # thống kê viên chọn phương pháp biến cố hiếm CÓ ĐIỀU KIỆN cho thiết kế ghép (khuôn G4 chỉ đưa lựa chọn này)
    from gia_lap_kich_ban_them import TRA_LOI_FIRTH_DK  # noqa: PLC0415

    hs["tra_loi_G4"] = [(r"bien co hiem", TRA_LOI_FIRTH_DK)] + _tra_loi_sap(
        "Không áp dụng — nghiên cứu bệnh–chứng, không có can thiệp", "thuốc chống đông/chống kết tập và tiền sử loét "
        "liên quan cả việc dùng NSAID lẫn xuất huyết (gây nhiễu); giới và tuổi đã được kiểm soát bằng ghép cặp cá thể "
        "(hằng trong bộ ghép) nên không đưa vào mô hình logistic có điều kiện", "VIF < 5 cho các hiệp biến",
        "Giới (nam/nữ) — ghi trước khi xem dữ liệu", "Loại người dùng thuốc chống đông")
    for pt in hs["g6"]:  # giới, tuổi là biến ghép — không ước lượng được trong hồi quy có điều kiện
        ts = pt.get("tham_so")
        if isinstance(ts, dict) and ts.get("covariates"):
            pt["tham_so"] = {**ts, "covariates": [c for c in ts["covariates"] if c not in ("tuoi", "gioi")]}
    hs["g6"][0]["mo_ta"] = "NSAID 30 ngày và xuất huyết tiêu hoá trên (OR có điều kiện theo bộ ghép, hiệu chỉnh)"
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = [({**d, "thuoc_do": "OR thô có điều kiện (theo bộ ghép)", "lay": "or_tho_dk",
                    "y_nghia": "Gần với OR hiệu chỉnh — nhiễu đo được ít"} if d.get("lay") == "or_tho" else
                   {**d, "thuoc_do": d["thuoc_do"].replace("hồi quy logistic", "hồi quy logistic có điều kiện")})
                  for d in dg["bang"]]
    gc["ho_so_tron_vong"]["dien_giai"] = dg
    hs["dac_ta_G10"] = {**hs["dac_ta_G10"],
                        "bias_controls": ("Phơi nhiễm lấy từ hồ sơ kê đơn; chứng ghép cặp cá thể theo giới và tuổi "
                                          "(± 2 năm), mỗi bộ ghép có mã riêng, phân tích bằng hồi quy logistic có điều "
                                          "kiện theo bộ ghép hiệu chỉnh chống đông, tiền sử loét; độ nhạy loại người "
                                          "dùng chống đông"),
                        "summary": ("Bối cảnh: NSAID dùng phổ biến ở người cao tuổi. Mục tiêu: đánh giá liên quan giữa "
                                    "dùng NSAID 30 ngày và xuất huyết tiêu hoá trên. Phương pháp: bệnh–chứng ghép cặp "
                                    "cá thể, hồi quy logistic có điều kiện theo bộ ghép ước lượng OR hiệu chỉnh.")}
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"], "thiet_ke": "Bệnh–chứng ghép cặp cá thể"}
    return gc


def _ghep_cap_thieu(gc: Dict[str, Any]) -> Dict[str, Any]:
    """BỆNH–CHỨNG GHÉP CẶP CÁ THỂ CÓ GIÁ TRỊ THIẾU (23/11/2026 chiều — điều phối giao: «biến thể có giá trị thiếu»):
    hiệp biến chống đông, tiền sử loét thiếu 15 % theo MAR (phụ thuộc tuổi). Phân tích chính: gán đa trị m = 20 giữ cấu
    trúc ghép (mô hình gán gồm ca/chứng + biến ghép — Seaman & Keogh 2015, PMID 26237003), hồi quy logistic có điều
    kiện trong từng bộ, gộp Rubin; ca đầy đủ báo song song. Đối chiếu R mice + clogit + gộp Rubin."""
    k = _sao(gc, id_test="case_control_ghep_cap_thieu",
             mo_ta="Bệnh–chứng ghép cặp cá thể 1:2, hiệp biến thiếu 15% theo MAR (gán đa trị giữ cấu trúc ghép)")
    k["bien_the"] = {**k["bien_the"], "thieu": {"cot": ["chong_dong", "tien_su_loet"], "ty_le": 0.15,
                                                "phu_thuoc": "tuoi", "ma": "KDD",
                                                "nhan": "Không có dữ liệu — hồ sơ và phỏng vấn không xác định được"}}
    k["pi"]["G1"].update({"critical_to_quality": ("Hồ sơ và phỏng vấn có thể thiếu thông tin thuốc chống đông/tiền sử "
                                                  "loét ~15% — kế hoạch gán đa trị giữ cấu trúc ghép định trước ở SAP "
                                                  "§6"),
                          "monitoring_plan": "Báo cáo tỷ lệ thiếu từng biến sau mỗi 50 bộ ghép"})
    hs = k["ho_so_tron_vong"]
    hs["ky_G2"] = {**hs["ky_G2"]}
    hs["g6"][0] = {**hs["g6"][0], "mo_ta": ("NSAID 30 ngày và xuất huyết tiêu hoá trên: OR có điều kiện theo bộ ghép "
                                            "sau gán đa trị (m = 20)"),
                   "tham_so": {**hs["g6"][0]["tham_so"], "n_imputations": 20}}
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = [
        _dong("Xuất huyết tiêu hoá trên", "OR có điều kiện hiệu chỉnh sau gán đa trị (m = 20)", "pr_mi", "G6",
              "Phân tích chính theo SAP §6 ({pct_thieu}% số dòng thiếu ≥ 1 hiệp biến)"),
        _dong("Xuất huyết tiêu hoá trên", "OR có điều kiện hiệu chỉnh — ca đầy đủ", "or_hieu_chinh", "G6",
              "Đối chiếu: ca đầy đủ có thể lệch nếu thiếu không hoàn toàn ngẫu nhiên")]
    dg["muc_2"] = ("Sau gán đa trị 20 bộ dữ liệu giữ cấu trúc ghép ({pct_thieu}% số dòng thiếu ít nhất một hiệp biến), "
                   "dùng NSAID trong 30 ngày trước đi kèm odds xuất huyết tiêu hoá trên cao hơn: OR có điều kiện hiệu "
                   "chỉnh {pr_mi} (KTC 95% {pr_mi_duoi}–{pr_mi_tren}); phân tích ca đầy đủ cho OR {or_hieu_chinh} "
                   "({or_hieu_chinh_duoi}–{or_hieu_chinh_tren}). Về ý nghĩa lâm sàng, thiết kế bệnh–chứng không ước "
                   "lượng được nguy cơ tuyệt đối.")
    dg["muc_4"] = (dg["muc_4"] + " Gán đa trị đúng khi thiếu ngẫu nhiên có điều kiện (MAR), không kiểm chứng được từ "
                   "dữ liệu; nếu thiếu phụ thuộc chính giá trị bị thiếu (MNAR) thì cả hai cách đều có thể sai lệch, "
                   "nên kết quả ca đầy đủ được báo song song.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({r"khong dien truoc khi phan tich": ("Trong {n} người ({pct_thieu}% số dòng thiếu ≥ 1 hiệp biến), sau "
                                                   "gán đa trị giữ cấu trúc ghép (m = 20), dùng NSAID 30 ngày đi kèm "
                                                   "odds xuất huyết tiêu hoá trên cao hơn: OR có điều kiện hiệu chỉnh "
                                                   "{pr_mi} (KTC 95% {pr_mi_duoi}–{pr_mi_tren})."),
               r"khong chay gan da tri": ("Hiệp biến thiếu được gán đa trị m = 20 (mô hình gán gồm tình trạng ca/chứng "
                                          "và các biến ghép, giả định MAR), phân tích có điều kiện trong từng bộ, gộp "
                                          "Rubin; phân tích ca đầy đủ báo song song (SAP §6)")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"],
                          "ly_do": ("Gán đa trị giữ cấu trúc ghép theo SAP, OR có điều kiện sau gán {pr_mi} (KTC 95% "
                                    "{pr_mi_duoi}–{pr_mi_tren}) và ca đầy đủ báo song song; cần thảo luận giả định "
                                    "MAR.")}
    return k


def _ghep_cap_hiem(gc: Dict[str, Any]) -> Dict[str, Any]:
    """BỆNH–CHỨNG GHÉP CẶP CÁ THỂ ÍT CA — BIẾN CỐ HIẾM (23/11/2026 chiều — điều phối giao: «biến thể biến cố hiếm»):
    1 ca : 5 chứng, OR giả định 4,3 (NSAID không chọn lọc đơn trị, Masclee 2014, PMID 24937265) ⇒ Dupont 1988 (OR có
    điều kiện, 24/11/2026) cho 26 bộ ⇒ số ca dưới 10 × số tham số (1:4 cho 28 bộ ⇒ 30 ca sau hiệu chỉnh mất mẫu, chạm
    đúng ngưỡng EPV nên không còn là biến thể biến cố hiếm) ⇒ rào EPV chặn hồi quy có điều kiện ⇒ G6 chạy phương pháp
    SAP §5 khai: hồi quy logistic có điều kiện có phạt Firth (Heinze & Puhr 2010, PMID 20213709); R đối chiếu, SPSS
    ghi không đối chiếu được."""
    k = _sao(gc, id_test="case_control_ghep_cap_hiem",
             mo_ta="Bệnh–chứng ghép cặp cá thể 1:5 ít ca (biến cố hiếm — Firth có điều kiện)")
    k["bien_the"] = {"ghep_cap": {**k["bien_the"]["ghep_cap"], "so_chung": 5}}
    bs = k["bien_so"]
    bs["bo_bien"] = [(b[0], b[1], "Mã bộ ghép (một ca và 5 chứng ghép cặp với ca đó)", *b[3:]) if b[0] == "ma_bo_ghep"
                     else b for b in bs["bo_bien"]]
    bs["ma_tran"] = [(*d[:1], "Bộ ghép (một ca cùng 5 chứng ghép cặp theo giới và tuổi ± 2 năm)", *d[2:])
                     if d[3] == "ma_bo_ghep" else d for d in bs["ma_tran"]]
    g1 = k["pi"]["G1"]
    g1.update({
        "control_source": g1["control_source"].replace("với 2 chứng (2 chứng cho mỗi ca; mỗi ca cùng 2 chứng",
                                                       "với 5 chứng (5 chứng cho mỗi ca; mỗi ca cùng 5 chứng"),
        "study_schema_timeline": g1["study_schema_timeline"].replace("chọn 2 chứng", "chọn 5 chứng"),
        "bias_controls": [dict(g1["bias_controls"][0]),
                          {**g1["bias_controls"][1],
                           "bien_phap": g1["bias_controls"][1]["bien_phap"].replace("2 chứng : 1 ca",
                                                                                    "5 chứng : 1 ca")},
                          dict(g1["bias_controls"][2])]})
    g3 = k["pi"]["G3"]
    g3.update({"effect_size": 4.3, "so_chung_moi_ca": 5,
               "effect_source": ("PMID: 24937265 (Masclee 2014, Gastroenterology) — đơn trị NSAID không chọn lọc làm "
                                 "tăng nguy cơ xuất huyết tiêu hoá trên (IRR 4,3, phân tích chuỗi ca); dùng làm OR giả "
                                 "định cho phơi nhiễm NSAID không chọn lọc")})
    from gia_lap_kich_ban_them import TRA_LOI_FIRTH_DK  # noqa: PLC0415

    hs = k["ho_so_tron_vong"]
    hs["tra_loi_G4"] = [(r"bien co hiem", TRA_LOI_FIRTH_DK)] + [x for x in hs["tra_loi_G4"] if x[0] != r"bien co hiem"]
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = [_dong("Xuất huyết tiêu hoá trên", "OR có điều kiện có phạt Firth (biến cố hiếm)", "or_firth", "G6",
                        "Số ca dưới 10 lần số tham số — thay hồi quy có điều kiện theo SAP §5")]
    dg["muc_2"] = ("Với số ca ít so với số tham số của mô hình, hồi quy logistic có điều kiện có phạt Firth theo bộ "
                   "ghép (khai trước ở SAP §5) cho OR {or_firth} (KTC 95% hợp lý phạt hồ sơ {or_firth_duoi}–"
                   "{or_firth_tren}; p = {or_firth_p}). Về ý nghĩa lâm sàng, thiết kế bệnh–chứng không ước lượng được "
                   "nguy cơ tuyệt đối; khoảng tin cậy rộng phản ánh số ca ít.")
    dg["muc_4"] = (dg["muc_4"] + " Số ca ít nên ước lượng không chắc chắn; phương pháp có phạt Firth giảm lệch của ước "
                   "lượng khi dữ liệu thưa nhưng không thay được cỡ mẫu lớn hơn.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({r"khong dien truoc khi phan tich": ("Trong {n} người, hồi quy logistic có điều kiện có phạt Firth theo "
                                                   "bộ ghép cho OR {or_firth} (KTC 95% {or_firth_duoi}–"
                                                   "{or_firth_tren}).")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"],
                          "ly_do": ("Số ca ít; phương pháp biến cố hiếm định trước (Firth có điều kiện) cho OR "
                                    "{or_firth} (KTC 95% {or_firth_duoi}–{or_firth_tren}); cần thảo luận độ chắc chắn "
                                    "của ước lượng.")}
    return k


#: 04/12/2026 — thử nghiệm bậc thang (stepped-wedge): tham số MÔ PHỎNG của kịch bản `rct_buoc_thang`. Bộ tính
#: Hussey & Hughes 2007 (tools/co_mau_bien_the.py) với 4 bước, 8 người phân tích được mỗi phòng khám mỗi giai đoạn,
#: ICC 0,05, sd = √(0,555 × 0,445) (p̄ giữa 0,48 và 0,63), hiệu ứng 15 điểm % ⇒ 24 phòng khám, lực 82,5 %.
BUOC_THANG = {"so_cum": 24, "so_buoc": 4, "moi_cum_ky_phan_tich": 8, "moi_cum_ky_tuyen": 10, "icc": 0.05,
              "sd": 0.497, "hieu_ung": 0.15}


def _buoc_thang(cum: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:
    """THỬ NGHIỆM NGẪU NHIÊN THEO CỤM BẬC THANG (04/12/2026 — bác sĩ: «Thực hiện nâng cấp hệ thống tốt nhất theo đề
    xuất»: biến thể thiết kế ngoài 8 mã phải có kịch bản trọn vòng trên CI).

    Kế thừa kịch bản RCT theo cụm (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`); khác từ G1: mọi
    phòng khám đều nhận chương trình tin nhắn, chỉ THỨ TỰ triển khai được ngẫu nhiên hoá — 24 phòng khám, 4 bước,
    5 giai đoạn 6 tháng, cắt ngang lặp lại (người bệnh mới mỗi giai đoạn). Khối `gate_params.G1.bien_the_thiet_ke`
    mã «stepped_wedge» ⇒ G1-AUTO-02f (bộ tính Hussey & Hughes tính lại số cụm), SAP §18 (G4-AUTO-16), chuẩn
    CONSORT-SW 2018 (PMID 30413417) ở đề cương và bản thảo. Phân tích chính hiệu chỉnh GIAI ĐOẠN (hiệu ứng thời gian
    cố định — thời gian lịch là yếu tố gây nhiễu bắt buộc của thiết kế bậc thang). Mọi số liệu là MÔ PHỎNG."""
    p = BUOC_THANG
    so_gd = p["so_buoc"] + 1
    n_tuyen = p["so_cum"] * so_gd * p["moi_cum_ky_tuyen"]
    bt = _sao(cum, id_test="rct_buoc_thang", goc="rct_nhi_phan", nen_g0_tu="rct_cum",
              mo_ta=f"RCT theo cụm bậc thang (stepped-wedge): {p['so_cum']} phòng khám, {p['so_buoc']} bước",
              bien_the={"buoc_thang": {"cot_cum": "ma_phong_kham", "cot_giai_doan": "giai_doan",
                                       "so_cum": p["so_cum"], "so_buoc": p["so_buoc"], "sd_cum": 0.35,
                                       "xu_huong": 0.04}})
    bs = bt["bien_so"]
    bs["bo_bien"] = [
        ("nhom", "radio", "Phòng khám đã triển khai chương trình tin nhắn ở giai đoạn người bệnh vào nghiên cứu",
         "1, Đã triển khai | 0, Chưa triển khai (chăm sóc thường quy)", "", "", "") if d[0] == "nhom" else
        ("ngay_ngau_nhien", "text", "Ngày vào nghiên cứu", "", "date_dmy", "", "") if d[0] == "ngay_ngau_nhien" else d
        for d in bs["bo_bien"]] + [
        ("giai_doan", "radio", "Giai đoạn (6 tháng) người bệnh vào nghiên cứu",
         " | ".join(f"{j}, Giai đoạn {j}" + (" (nền — chưa phòng khám nào triển khai)" if j == 0 else "")
                    for j in range(so_gd)), "", "", "")]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "nhom", (
        "1", "phòng khám đã triển khai chương trình tin nhắn", "phoi_nhiem", "nhom", "nhi_phan", "R1",
        "lịch chuyển bậc thang đã ngẫu nhiên hoá", "SAP §4 nhóm so sánh")) + [
        ("1", "giai đoạn (thời gian lịch — hiệu ứng thời gian cố định)", "hiep_bien", "giai_doan", "thu_tu", "K2",
         "lịch chuyển bậc thang", "SAP §4 hiệu chỉnh thời gian")]
    # 04/12/2026: bậc thang không có NHÁNH phân bổ — tuân thủ đề cương định nghĩa theo ĐIỀU KIỆN của giai đoạn người
    # bệnh vào nghiên cứu (bản gốc RCT song song ghi «theo kế hoạch của nhánh phân bổ»)
    tt_nhan = ("Tuân thủ đề cương (≥ 80% tin nhắn theo kế hoạch ở giai đoạn đã triển khai, không nhận tin nhắn của "
               "chương trình ở giai đoạn chưa triển khai, không vi phạm đề cương chính)")
    bs["bo_bien"] = [(d[0], d[1], tt_nhan) + tuple(d[3:]) if d[0] == "tuan_thu_de_cuong" else d
                     for d in bs["bo_bien"]]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "tuan_thu_de_cuong", (
        "1", "tuân thủ đề cương", "tuan_thu_de_cuong", "tuan_thu_de_cuong", "nhi_phan", "C3",
        "Tuân thủ đề cương: người vào ở giai đoạn phòng khám đã triển khai nhận ≥ 80% số tin nhắn theo kế hoạch, người "
        "vào ở giai đoạn chưa triển khai không nhận tin nhắn của chương trình, và không vi phạm đề cương chính",
        "SAP §9 phân tích theo đề cương"))
    g1, g3 = bt["pi"]["G1"], bt["pi"]["G3"]
    # 04/12/2026: tiêu đề nói rõ bậc thang (CONSORT-SW 1a) — chủ đề G0 giữ nguyên để đọc chung nền G0 của gốc
    bt["tieu_de"] = f"{cum['topic']} bậc thang"
    bt["pi"]["G0"].update({
        "primary_outcome_timepoint": "Tháng thứ 6 sau khi vào nghiên cứu",
        "hypothesis_h0": ("Tỷ lệ kiểm soát huyết áp ở giai đoạn phòng khám đã triển khai chương trình tin nhắn bằng "
                          "giai đoạn chưa triển khai"),
        "hypothesis_h1": ("Tỷ lệ kiểm soát huyết áp ở giai đoạn phòng khám đã triển khai chương trình tin nhắn khác "
                          "giai đoạn chưa triển khai"),
        "expected_direction": "Giai đoạn đã triển khai có tỷ lệ kiểm soát cao hơn"})
    g1.update({
        # 04/12/2026 (CONSORT-SW 2a): nêu lý do thiết kế CỤM và lý do BẬC THANG; tỷ lệ phân bổ (SPIRIT 2025 mục 12)
        "design_rationale": vi(f"Ngẫu nhiên hoá theo cụm (phòng khám) vì chương trình tin nhắn triển khai ở mức phòng "
                               f"khám và để tránh nhiễm chéo giữa người bệnh cùng phòng khám. Ban giám đốc đã quyết "
                               f"định triển khai chương trình cho mọi phòng khám nhưng nhân lực chỉ đủ triển khai dần, "
                               f"nên chọn thiết kế bậc thang: {p['so_cum']} phòng khám chuyển sang can thiệp theo thứ "
                               f"tự ngẫu nhiên trong {p['so_buoc']} bước, tỷ lệ phân bổ cụm đều giữa "
                               f"{p['so_buoc']} trình tự ({p['so_cum'] // p['so_buoc']} phòng khám mỗi trình tự)"),
        "primary_outcome": {**g1["primary_outcome"], "timepoint": "Tháng thứ 6 sau khi vào nghiên cứu"},
        "blinding": ("Người đo huyết áp (điều dưỡng của nhóm nghiên cứu, không làm việc tại phòng khám) và thống kê "
                     "viên không biết phòng khám đã chuyển hay chưa; người tham gia và nhân viên phòng khám không làm "
                     "mù được"),
        "objectives": ["So sánh tỷ lệ kiểm soát huyết áp tại tháng 6 giữa giai đoạn phòng khám đã triển khai và chưa "
                       "triển khai chương trình tin nhắn, hiệu chỉnh xu hướng thời gian"],
        "study_period": "2027-03 đến 2030-03",
        # CONSORT-SW 14a: kế hoạch ghi ngày từng bước và sai lệch so với lịch
        "study_schema_timeline": (f"Giai đoạn 0 (6 tháng, mọi phòng khám chăm sóc thường quy) → {p['so_buoc']} bước, "
                                  f"mỗi bước 6 tháng có {p['so_cum'] // p['so_buoc']} phòng khám chuyển sang chương "
                                  "trình tin nhắn → mỗi người bệnh theo dõi 6 tháng kể từ khi vào nghiên cứu → ghi "
                                  "ngày bắt đầu từng bước và ngày mỗi phòng khám thực sự bắt đầu can thiệp; mọi sai "
                                  "lệch so với lịch dự kiến (chuyển sớm, chuyển chậm) được ghi kèm lý do và báo cáo"),
        "randomisation": vi(f"Ngẫu nhiên hoá THỨ TỰ CHUYỂN theo cụm: {p['so_cum']} phòng khám được xếp ngẫu nhiên "
                            f"bằng phần mềm vào {p['so_buoc']} bước ({p['so_cum'] // p['so_buoc']} phòng khám mỗi "
                            "bước), phân tầng theo quy mô phòng khám"),
        # CONSORT-SW 9 (giấu tới khi tuyển xong cụm) · 10a (ai sinh lịch, ai tuyển cụm, ai gán cụm vào trình tự)
        # CONSORT 2025 mục 19: người tuyển có tiếp cận trình tự hay không
        "allocation_concealment": (f"Phân bổ dựa trên cụm: thứ tự chuyển được giấu với các phòng khám cho tới khi đã "
                                   f"tuyển đủ {p['so_cum']} phòng khám — chủ nhiệm đề tài mời và tuyển các phòng khám, "
                                   "không tiếp cận trình tự chuyển trước khi tuyển đủ; "
                                   "thống kê viên độc lập (không tham gia tuyển phòng khám hay người bệnh) sinh lịch "
                                   "chuyển cùng một lượt rồi gán từng phòng khám vào trình tự theo lịch đã sinh. Mỗi "
                                   "phòng khám chỉ được báo bước của mình 4 tuần trước khi bước bắt đầu để chuẩn bị "
                                   "nhân lực; người tuyển người bệnh biết phòng khám đã hay chưa triển khai, sai lệch "
                                   f"tuyển chọn được hạn chế bằng cách tuyển liên tiếp đúng {p['moi_cum_ky_tuyen']} "
                                   "người bệnh mới đủ tiêu chuẩn mỗi phòng khám mỗi giai đoạn"),
        # CONSORT-SW 10b: cách đưa người vào cụm VÀ ai tuyển
        "recruitment_strategy": (f"Mỗi giai đoạn 6 tháng tuyển liên tiếp ĐÚNG {p['moi_cum_ky_tuyen']} người bệnh MỚI "
                                 f"đủ tiêu chuẩn mỗi phòng khám ({p['so_cum']} phòng khám × {so_gd} giai đoạn = "
                                 f"{n_tuyen} người — cắt ngang lặp lại, cỡ chùm đều); điều dưỡng nghiên cứu tại từng "
                                 "phòng khám sàng lọc và tuyển người bệnh theo thứ tự đến khám"),
        # CONSORT-SW 5: điều kiện can thiệp/chứng, duy trì hay lặp lại, mức áp dụng
        "intervention_or_exposure": ("Tin nhắn SMS tự động nhắc uống thuốc hạ áp mỗi ngày trong 6 tháng, kèm chăm sóc "
                                     "thường quy — cho người bệnh vào nghiên cứu khi phòng khám đã triển khai; phòng "
                                     "khám đã chuyển thì duy trì can thiệp tới hết nghiên cứu"),
        "comparator": ("Chăm sóc thường quy ở các giai đoạn phòng khám chưa chuyển sang chương trình (giai đoạn 0 với "
                       "mọi phòng khám và các giai đoạn trước bước chuyển của từng phòng khám)"),
        # CONSORT cụm 2b: mục tiêu ở mức cụm hay mức cá nhân
        "cluster_definition": vi("Cụm là phòng khám ngoại trú; can thiệp áp ở mức cụm (phòng khám triển khai chương "
                                 "trình theo lịch bậc thang) và tin nhắn gửi tới từng người bệnh ở mức cá nhân; mục "
                                 "tiêu và kết cục chính (kiểm soát huyết áp tháng 6) đánh giá ở mức cá nhân"),
        # CONSORT-SW 10c: ai đồng ý, khi nào, cho việc gì; có khác nhau giữa hai điều kiện không
        "cluster_consent": vi("Lãnh đạo từng phòng khám ký đồng ý tham gia và chấp nhận thời điểm triển khai do ngẫu "
                              "nhiên quyết định trước khi ngẫu nhiên hoá thứ tự; từng người bệnh được giải thích và ký "
                              "phiếu đồng ý khi vào nghiên cứu, trước khi thu thập số liệu; quy trình xin đồng ý như "
                              "nhau ở giai đoạn chứng và giai đoạn can thiệp"),
        "bien_the_thiet_ke": {
            "ma": "stepped_wedge",
            "ly_do": ("Chương trình sẽ được triển khai cho mọi phòng khám (quyết định của bệnh viện), nhưng nhân lực "
                      "chỉ đủ triển khai dần; thiết kế bậc thang đánh giá được hiệu quả trong khi mọi phòng khám đều "
                      "nhận chương trình, thứ tự triển khai do ngẫu nhiên quyết định"),
            "so_cum": (f"{p['so_cum']} phòng khám ngoại trú thuộc chương trình của bệnh viện chủ trì — toàn bộ phòng "
                       "khám đủ tiêu chuẩn cụm, không chọn mẫu cụm"),
            # CONSORT-SW 3a: số trình tự, số cụm mỗi trình tự, số giai đoạn, thời gian giữa các bước
            "lich_chuyen": (f"{p['so_buoc']} bước ({p['so_buoc']} trình tự chuyển), {so_gd} giai đoạn, mỗi giai đoạn "
                            f"6 tháng; giai đoạn 0 chưa phòng khám nào triển khai; đầu mỗi giai đoạn 1–{p['so_buoc']} "
                            f"có {p['so_cum'] // p['so_buoc']} phòng khám mỗi trình tự chuyển sang chương trình và duy "
                            "trì can thiệp đến hết nghiên cứu (phân bổ cụm đều 1:1:1:1 giữa các trình tự)"),
            "ngau_nhien_thu_tu": (f"Thống kê viên độc lập xếp ngẫu nhiên {p['so_cum']} phòng khám vào {p['so_buoc']} "
                                  "bước bằng phần mềm có hạt giống ghi lại, phân tầng theo quy mô phòng khám, cùng một "
                                  "lượt sau khi mọi phòng khám đã ghi danh"),
            "kieu_lay_mau": (f"Cắt ngang lặp lại: mỗi giai đoạn tuyển người bệnh MỚI, {p['moi_cum_ky_tuyen']} người "
                             f"mỗi phòng khám mỗi giai đoạn (dự kiến {p['moi_cum_ky_phan_tich']} người phân tích được "
                             "sau mất theo dõi 20%); mỗi người chỉ thuộc một giai đoạn"),
            "tuong_quan": ("ICC 0,05 giữa phòng khám (Adams 2004, PMID 15485730 — ICC huyết áp tâm thu 0–0,052 trong 4 "
                           "bộ dữ liệu chăm sóc ban đầu, chọn cận trên); tự tương quan cụm theo thời gian giả định "
                           "bằng 1 như mô hình Hussey & Hughes 2007 (hiệu ứng cụm không đổi qua giai đoạn) — chưa có "
                           "nguồn ước lượng tự tương quan cho kết cục này"),
            "mo_hinh": ("Hồi quy Poisson ước lượng RR; giai đoạn là hiệu ứng thời gian cố định (biến phân loại "
                        f"{so_gd} mức), hiệu chỉnh tuổi và giới; tương quan nội cụm xử lý bằng sai số chuẩn sandwich "
                        "theo phòng khám (hiệu chỉnh cỡ mẫu nhỏ, suy luận t với số bậc tự do bằng số cụm trừ một); "
                        "mô hình hiệu ứng ngẫu nhiên của cụm (Hussey & Hughes) dùng ở bước tính cỡ mẫu; không đưa "
                        "hiệu ứng cụm × giai đoạn"),
            "co_mau": {
                "phuong_phap": ("Hussey & Hughes 2007 — phương sai của ước lượng hiệu ứng can thiệp trong mô hình hiệu "
                                "ứng ngẫu nhiên cụm, hiệu ứng thời gian cố định, cắt ngang lặp lại; kết cục nhị phân "
                                "xấp xỉ chuẩn với độ lệch chuẩn √(p̄(1−p̄))"),
                "nguon": ("PMID 16829207 (Hussey & Hughes 2007); tham số: tỷ lệ nền 0,48 (PMID 35342691), ICC 0,05 "
                          "(PMID 15485730), hiệu ứng 15 điểm % — giả định thận trọng nhỏ hơn 22 điểm % của TEXT4BP "
                          "vì triển khai cấp phòng khám làm loãng hiệu ứng"),
                "ket_qua": (f"{p['so_cum']} cụm × {p['so_buoc']} bước ({so_gd} giai đoạn), "
                            f"{p['so_cum'] * so_gd * p['moi_cum_ky_phan_tich']} người phân tích được; lực 82,5%"),
                "tham_so": {"so_buoc": p["so_buoc"], "n_moi_cum_ky": p["moi_cum_ky_phan_tich"], "icc": p["icc"],
                            "sd": p["sd"], "hieu_ung": p["hieu_ung"], "so_cum": p["so_cum"], "alpha": 0.05,
                            "luc": 0.80}}}})
    g3.update({"effect_size": 1.3125, "cluster_size": so_gd * p["moi_cum_ky_tuyen"], "n_clusters": p["so_cum"],
               "confirmed_n": n_tuyen,
               # 24 cụm < 40 ⇒ G3-AUTO-12 đòi hiệu chỉnh mẫu nhỏ — khớp phân tích G6 (sandwich CR1 + t(G−1))
               "small_sample_correction": vi("sai số chuẩn sandwich CR1 với bậc tự do t(G − 1) = 23 vì chỉ có 24 cụm"),
               "effect_source": ("Giả định thận trọng: tỷ lệ kiểm soát 63% so với 48% (RR 1,3125) — hiệu số 15 điểm %, "
                                 "nhỏ hơn 22 điểm % của TEXT4BP (PMID 35342691) vì triển khai cấp phòng khám làm loãng "
                                 "hiệu ứng"),
               "confirmed_n_method": vi(f"{p['so_cum']} phòng khám × {so_gd} giai đoạn × {p['moi_cum_ky_tuyen']} người "
                                        f"(dự kiến {p['moi_cum_ky_phan_tich']} người phân tích được sau mất theo dõi "
                                        "20%) — số cụm theo Hussey & Hughes 2007 khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau")})
    bt["pi"]["G1"]["sampling_design"] = ["cum", "khac:tuyển liên tiếp người bệnh mới trong từng phòng khám mỗi giai "
                                                "đoạn"]
    hs = copy.deepcopy(cum["ho_so_tron_vong"])
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="chương trình tin nhắn của phòng khám", phan_tich="giai đoạn của phòng khám theo lịch bậc thang",
        dung_cum=("phòng khám chuyển sang chương trình đúng bước đã ngẫu nhiên hoá; chỉ ngừng triển khai cho cả cụm "
                  "khi Hội đồng Đạo đức yêu cầu vì lý do an toàn"))
    hs["tra_loi_G4"] = [(r"cau truc cum", "Hồi quy Poisson với sai số chuẩn theo cụm (cluster-robust), phòng khám là "
                                          "cụm; giai đoạn là hiệu ứng thời gian cố định theo thiết kế bậc thang")] + [
        x for x in hs["tra_loi_G4"] if x[0] != r"cau truc cum"]
    for a in hs["g6"]:
        ts = a.get("tham_so") or {}
        if a["id"] == "MT1_chinh":
            a["mo_ta"] = "Kiểm soát HA tháng 6: RR hiệu chỉnh giai đoạn, tuổi, giới; sai số theo cụm phòng khám"
            ts["covariates"] = ["giai_doan", "tuoi", "gioi"]
            ts["hiep_bien_phan_loai"] = ["giai_doan", "gioi"]
        elif a["id"] == "DN_tho":  # thiết kế bậc thang: thời gian lịch gây nhiễu ⇒ mô hình thô vẫn giữ giai đoạn
            a["mo_ta"] = "Chỉ hiệu chỉnh giai đoạn (không hiệu chỉnh tuổi, giới)"
            ts["covariates"] = ["giai_doan"]
            ts["hiep_bien_phan_loai"] = ["giai_doan"]
    dg = copy.deepcopy(hs["dien_giai"])
    dg["muc_2"] = dg["muc_2"].replace("khoảng tin cậy đã tính cấu trúc cụm phòng khám",
                                      "ước lượng đã hiệu chỉnh xu hướng thời gian (giai đoạn) và khoảng tin cậy đã "
                                      "tính cấu trúc cụm phòng khám")
    # 04/12/2026: hiệu ứng thiết kế 1 + (m − 1)·ICC của RCT cụm song song (cụm lồng trong nhánh) không áp dụng cho bậc
    # thang — bản kế thừa in «hiệu ứng thiết kế 1,71» ở bàn luận và bảng diễn giải
    dg["muc_2"] = dg["muc_2"].replace("; hiệu ứng thiết kế {de}", "")
    dg["bang"] = [{**d, "y_nghia": d["y_nghia"].replace(", hiệu ứng thiết kế {de}", "")} for d in dg["bang"]]
    # 05/12/2026 (Đ6): hiệu số THÔ của bậc thang bị thời gian lịch gây nhiễu — không quy đổi NNT (engine không tính NNT
    # khi G1 khai biến thể; bản kế thừa RCT cụm từng ghi «NNT khoảng {nnh}» từ hiệu số thô)
    dg["bang"] = [{**d, "y_nghia": "Thô, chưa hiệu chỉnh giai đoạn — không quy đổi NNT (thời gian lịch gây nhiễu)"}
                  if d["lay"] == "hieu_so_nguy_co" and d["gate"] == "G6" else d for d in dg["bang"]]
    dg["muc_4"] = ("Điểm mạnh: thứ tự triển khai do ngẫu nhiên quyết định, mọi phòng khám đều nhận chương trình, so "
                   "sánh cả trong cùng phòng khám (trước–sau khi chuyển) lẫn giữa phòng khám ở cùng giai đoạn; phân "
                   "tích hiệu chỉnh giai đoạn và tính cấu trúc cụm, cỡ mẫu {n} người. Hạn chế: thời gian lịch là "
                   "yếu tố gây nhiễu nên kết luận phụ thuộc mô hình xu hướng thời gian; giả định hiệu ứng không đổi "
                   "theo thời gian kể từ khi phòng khám triển khai; người tuyển biết phòng khám đã hay chưa triển "
                   "khai nên có thể có sai lệch chọn khi tuyển; số phòng khám ít nên độ chính xác có hạn (KTC 95% của "
                   "RR trải từ {rr_duoi} đến {rr_tren}); kết quả khái quát cho các phòng khám có cách tổ chức tương "
                   "tự.")
    hs["dien_giai"] = dg
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"], "thiet_ke": "Thử nghiệm ngẫu nhiên theo cụm bậc thang (stepped-wedge)",
                          "checklist": "CONSORT-SW 2018 (PMID 30413417)"}
    hs["dac_ta_G10"] = {**hs["dac_ta_G10"],
                        "randomization_type": (f"Ngẫu nhiên thứ tự chuyển của {p['so_cum']} phòng khám vào "
                                               f"{p['so_buoc']} bước (thiết kế bậc thang), phân tầng theo quy mô "
                                               "(SPIRIT 21b)"),
                        "allocation_access_control": ("Thống kê viên độc lập sinh và giữ lịch chuyển; chủ nhiệm mời "
                                                      "phòng khám tham gia; mỗi phòng khám được báo bước của mình 4 "
                                                      "tuần trước khi bước bắt đầu (SPIRIT 23)"),
                        # 04/12/2026: lời khai kế thừa từ RCT cá nhân nói «nhánh», «khối», «nhóm» — sai với bậc thang
                        "summary": ("Bối cảnh: tuân thủ thuốc hạ áp còn thấp. Mục tiêu: so sánh tỷ lệ kiểm soát huyết "
                                    "áp tháng 6 giữa giai đoạn phòng khám đã triển khai và chưa triển khai "
                                    "chương trình tin nhắn. Phương pháp: thử nghiệm ngẫu nhiên theo cụm bậc thang, "
                                    f"{p['so_cum']} phòng khám, {p['so_buoc']} bước; hồi quy Poisson hiệu chỉnh giai "
                                    "đoạn, sai số chuẩn theo phòng khám, ước lượng RR hiệu chỉnh."),
                        "bias_risks": ("Xu hướng thời gian (thời gian lịch gây nhiễu); không làm mù người tham gia và "
                                       "nhân viên phòng khám; người tuyển biết phòng khám đã chuyển hay chưa; nhiễm "
                                       "chéo (người bệnh giai đoạn chứng tự cài nhắc thuốc); mất theo dõi"),
                        "bias_controls": ("Ngẫu nhiên hoá thứ tự chuyển theo cụm có phân tầng, giấu lịch chuyển; hiệu "
                                          "chỉnh giai đoạn trong phân tích; tuyển liên tiếp số người cố định mỗi phòng "
                                          "khám mỗi giai đoạn; người đo huyết áp không biết phòng khám đã chuyển hay "
                                          "chưa; phân tích theo lịch đã phân bổ"),
                        "blinding_how": ("Người đo huyết áp là điều dưỡng của nhóm nghiên cứu, đo tại phòng đo riêng "
                                         "và phiếu đo không ghi giai đoạn hay trạng thái chuyển của phòng khám; thống "
                                         "kê viên nhận dữ liệu với mã điều kiện che đến khi khoá phân tích; người "
                                         "tham gia và nhân viên phòng khám biết phòng khám đã triển khai hay chưa "
                                         "(SPIRIT 24b)"),
                        "unblinding_procedure": ("Người đo huyết áp và thống kê viên không biết điều kiện; mở mã điều "
                                                 "kiện chỉ khi có biến cố cần biết, do PI quyết định và ghi biên bản "
                                                 "(SPIRIT 24c)"),
                        "concomitant_care_policy": ("Mọi điều chỉnh thuốc hạ áp theo bác sĩ điều trị ở cả hai điều "
                                                    "kiện; không cấm ứng dụng nhắc thuốc khác nhưng ghi nhận khi tái "
                                                    "khám (SPIRIT 15d)")}
    # 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể», CONSORT-SW 2018 mục 14a): đề cương chỉ có lịch DỰ KIẾN —
    # ngày thật của các bước và sai lệch so với lịch là lời khai tác giả sau khi triển khai (`gate_params.G7.
    # step_schedule_actual`); lịch khớp `study_period` (giai đoạn 0 từ 03/2027, mỗi bước 6 tháng)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "step_schedule_actual": (
        f"{p['so_buoc']} bước bắt đầu đúng lịch vào 01/09/2027, 01/03/2028, 01/09/2028 và 01/03/2029; ngày mỗi phòng "
        "khám thực sự bắt đầu gửi tin nhắn lệch tối đa 2 tuần so với lịch dự kiến (một phòng khám chậm 2 tuần vì thay "
        "điều dưỡng đầu mối), không phòng khám nào chuyển sai trình tự")}
    # 05/12/2026 (CONSORT-SW 1b): câu Kết quả kế thừa RCT cá nhân nói «người được ngẫu nhiên hoá», «nhóm nhắn tin» và
    # quy đổi NNT từ hiệu số thô — sai với bậc thang (ngẫu nhiên THỨ TỰ CHUYỂN của cụm; hiệu số thô bị thời gian lịch
    # gây nhiễu, Đ6); nêu số quan sát, số cụm, số giai đoạn và ước lượng có hiệu chỉnh giai đoạn
    ket_qua_sw = (f"Trong {{n}} người bệnh được phân tích ở {p['so_cum']} phòng khám qua {so_gd} giai đoạn, tỷ lệ kiểm "
                  "soát huyết áp tháng 6 là {pct1}% ở điều kiện đã triển khai so với {pct0}% ở điều kiện chưa triển "
                  "khai (thô); RR hiệu chỉnh giai đoạn, tuổi và giới {rr} (KTC 95% {rr_duoi}–{rr_tren}).")
    ket_luan_sw = ("Ở người tăng huyết áp điều trị ngoại trú, triển khai chương trình tin nhắn nhắc uống thuốc theo "
                   "phòng khám làm tăng tỷ lệ kiểm soát huyết áp sau 6 tháng so với chăm sóc thường quy, sau khi hiệu "
                   "chỉnh xu hướng thời gian.")
    k_kq, k_kl = r"khong dien truoc khi phan tich", r"^conclusions?$|2.3 cau tom tat"
    hs["tra_loi_G7"] = [(k_kq, ket_qua_sw), (k_kl, ket_luan_sw),
                        *[x for x in hs["tra_loi_G7"] if x[0] not in (k_kq, k_kl)]]
    bt["ho_so_tron_vong"] = hs
    return bt


#: 04/12/2026 — RCT bắt chéo 2 trình tự × 2 giai đoạn. σ trong người của huyết áp tâm trương 8 mmHg (Bulpitt 1988, PMID
#: 3042353); hiệu cần phát hiện 4 mmHg (thận trọng hơn mốc 5 mmHg tâm trương của Law 2009, PMID 19454737) ⇒ Julious
#: 2004 (PMID 15195324): 66 người phân tích được (33 mỗi trình tự), lực 80,8 %; bù bỏ cuộc 10 % ⇒ tuyển 74.
BAT_CHEO = {"n_phan_tich": 66, "n_tuyen": 74, "sd_trong": 8, "hieu_ung": 4, "tuan_gd": 8, "tuan_rua_thai": 2}


#: 26/12/2026: sổ sàng lọc của ba kịch bản (bắt chéo, giai thừa, đo lặp) có số người phân bổ lớn hơn cỡ mẫu kế hoạch;
#: tác giả phải nói vì sao (CONSORT 2025, bản giải thích mục 16a, PMID 40228832)
LY_DO_TUYEN_BU = ("nhóm nghiên cứu tuyển bù cho người không nhận can thiệp hoặc mất theo dõi để đủ số người phân "
                  "tích theo kế hoạch; Hội đồng Đạo đức chấp thuận tăng số tuyển trước khi tuyển thêm, và quyết "
                  "định này không dựa trên kết cục")


def _bat_cheo(rct: Dict[str, Any], vi: Callable[[str], str], tt: str) -> Dict[str, Any]:
    """THỬ NGHIỆM NGẪU NHIÊN BẮT CHÉO (04/12/2026 — bác sĩ: «Thực hiện nâng cấp hệ thống tốt nhất theo đề xuất»: biến
    thể thiết kế ngoài 8 mã phải có kịch bản trọn vòng trên CI; việc (b) sau bậc thang).

    Uống toàn bộ thuốc hạ áp một lần mỗi ngày buổi TỐI trước khi ngủ so với buổi SÁNG sau khi thức dậy, ở người tăng
    huyết áp ổn định: 2 trình tự (tối → sáng · sáng → tối) × 2 giai đoạn 8 tuần, rửa thải 2 tuần. Mỗi người MỘT dòng
    dữ liệu: huyết áp cuối giai đoạn 1 và giai đoạn 2; kết cục phân tích là NỬA HIỆU SỐ giai đoạn 1 − giai đoạn 2
    (trường calc, tính sau khoá) so sánh giữa hai trình tự (Hills–Armitage) — hệ số của trình tự là hiệu can thiệp
    tối − sáng đã loại hiệu ứng giai đoạn, và N giữ đúng nghĩa SỐ NGƯỜI ở G3, G5, G6. Chủ đề mới ⇒ nền G0 riêng (lượt
    trực tuyến đầu tiên lưu). Khối `gate_params.G1.bien_the_thiet_ke` mã «crossover» ⇒ G3 theo bộ tính Julious 2004,
    chuẩn CONSORT mở rộng cho thử nghiệm bắt chéo 2019 (PMID 31366597). Mọi số liệu là MÔ PHỎNG."""
    p = BAT_CHEO
    nt = p["n_tuyen"] // 2
    bt = _sao(rct, study=f"{tt}RCT-BAT-CHEO", id_test="rct_bat_cheo", goc="rct_nhi_phan",
              mo_ta="RCT bắt chéo 2 trình tự × 2 giai đoạn (uống thuốc hạ áp buổi tối so với buổi sáng)",
              topic=("Uống thuốc hạ áp buổi tối so với buổi sáng và huyết áp tâm trương phòng khám ở người tăng huyết "
                     "áp ổn định điều trị ngoại trú: thử nghiệm ngẫu nhiên bắt chéo"),
              query_en=('("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing '
                        'time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) '
                        'AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])'),
              bien_the={"bat_cheo": {
                  "cot": {"ha_ttr": ["ha_ttr_gd1", "ha_ttr_gd2"], "ha_tt": ["ha_tt_gd1", "ha_tt_gd2"]},
                  "nen": {"ha_ttr": 86, "ha_tt": 142}, "hieu_ung": {"ha_ttr": -4, "ha_tt": -6},
                  "giai_doan": {"ha_ttr": -1.5, "ha_tt": -2.0}, "sd_trong": {"ha_ttr": 8, "ha_tt": 12},
                  "sd_giua": {"ha_ttr": 7, "ha_tt": 12}, "khoang": {"ha_ttr": [40, 130], "ha_tt": [80, 220]},
                  "calc": ["nua_hieu_gd", "nua_hieu_tt"],
                  "bien_co": {"bien_co_dk_toi": 0.10, "bien_co_dk_sang": 0.08}}})
    bc = ("0, Không | 1, Có", "", "", "")
    bt["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_ngau_nhien", "text", "Ngày ngẫu nhiên hoá", "", "date_dmy", "", ""),
            ("trinh_tu", "radio", "Trình tự được phân bổ", "1, Tối trước (tối → sáng) | 0, Sáng trước (sáng → tối)",
             "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("ha_ttr_gd1", "text", "Huyết áp tâm trương phòng khám cuối giai đoạn 1 (mmHg)", "", "integer", "40",
             "130"),
            ("ha_ttr_gd2", "text", "Huyết áp tâm trương phòng khám cuối giai đoạn 2 (mmHg)", "", "integer", "40",
             "130"),
            ("ha_tt_gd1", "text", "Huyết áp tâm thu phòng khám cuối giai đoạn 1 (mmHg)", "", "integer", "80", "220"),
            ("ha_tt_gd2", "text", "Huyết áp tâm thu phòng khám cuối giai đoạn 2 (mmHg)", "", "integer", "80", "220"),
            ("nua_hieu_gd", "calc", "Nửa hiệu số huyết áp tâm trương giai đoạn 1 − giai đoạn 2 (mmHg, máy tự tính)",
             "([ha_ttr_gd1] - [ha_ttr_gd2]) / 2", "", "", ""),
            ("nua_hieu_tt", "calc", "Nửa hiệu số huyết áp tâm thu giai đoạn 1 − giai đoạn 2 (mmHg, máy tự tính)",
             "([ha_tt_gd1] - [ha_tt_gd2]) / 2", "", "", ""),
            ("tuan_thu_de_cuong", "radio", "Tuân thủ đề cương (uống ≥ 80% số liều đúng khung giờ ở cả hai giai đoạn, "
             "không vi phạm đề cương chính)", *bc),
            ("bien_co_dk_toi", "radio", "Có biến cố bất lợi trong giai đoạn uống thuốc buổi tối (chóng mặt, hạ huyết "
             "áp tư thế, tiểu đêm tăng)", *bc),
            ("bien_co_dk_sang", "radio", "Có biến cố bất lợi trong giai đoạn uống thuốc buổi sáng (chóng mặt, hạ "
             "huyết áp tư thế, tiểu đêm tăng)", *bc)],
        "ma_tran": [
            ("1", "huyết áp tâm trương phòng khám cuối giai đoạn", "ket_cuc_chinh", "nua_hieu_gd", "lien_tuc", "C1",
             "đo huyết áp chuẩn hoá; nửa hiệu số giai đoạn 1 − giai đoạn 2 (Hills–Armitage)", "SAP §4 kết cục chính"),
            ("1", "trình tự nhận can thiệp (tối trước so với sáng trước)", "phoi_nhiem", "trinh_tu", "nhi_phan", "R1",
             "danh sách ngẫu nhiên", "SAP §4 nhóm so sánh"),
            ("1", "huyết áp tâm trương phòng khám cuối giai đoạn", "dinh_nghia_thay_the", "nua_hieu_tt", "lien_tuc",
             "C2", "Huyết áp tâm thu thay cho tâm trương — tổng quan Cochrane 2024 về thời điểm dùng thuốc hạ áp báo "
             "cả hai thành phần (Wu 2024, PMID 38353289)", "SAP §9 định nghĩa thay thế"),
            ("1", "tuân thủ đề cương", "tuan_thu_de_cuong", "tuan_thu_de_cuong", "nhi_phan", "C3",
             "Tuân thủ đề cương: uống ≥ 80% số liều đúng khung giờ của điều kiện ở cả hai giai đoạn và không vi phạm "
             "đề cương chính", "SAP §9 phân tích theo đề cương"),
            ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "A1", "phiếu", "SAP §5 hiệp biến"),
            ("1", "giới", "hiep_bien", "gioi", "nhi_phan", "A2", "phiếu", "SAP §5 hiệp biến"),
            ("1", "biến cố bất lợi khi uống thuốc buổi tối (tổn hại)", "ton_hai", "bien_co_dk_toi", "nhi_phan", "S1",
             "phiếu biến cố", "SAP §15 tổn hại"),
            ("1", "biến cố bất lợi khi uống thuốc buổi sáng (tổn hại)", "ton_hai", "bien_co_dk_sang", "nhi_phan", "S2",
             "phiếu biến cố", "SAP §15 tổn hại")]}
    g0, g1, g3 = bt["pi"]["G0"], bt["pi"]["G1"], bt["pi"]["G3"]
    can_thiep = (f"Uống toàn bộ liều thuốc hạ áp đang dùng một lần mỗi ngày vào buổi tối trước khi ngủ (21–23 giờ) "
                 f"trong {p['tuan_gd']} tuần — cùng thuốc, cùng liều")
    chung = (f"Uống cùng thuốc, cùng liều một lần mỗi ngày vào buổi sáng sau khi thức dậy (6–8 giờ) trong "
             f"{p['tuan_gd']} tuần")
    ket_cuc = "Huyết áp tâm trương phòng khám"
    do_kc = "Trung bình 2 lần đo huyết áp tâm trương phòng khám (mmHg) ở lần khám cuối giai đoạn"
    moc = f"Tuần thứ {p['tuan_gd']} (lần khám cuối) của mỗi giai đoạn điều trị"
    g0.update({
        "intervention": can_thiep, "comparison": chung,
        "population": ("Người trưởng thành ≥ 18 tuổi tăng huyết áp nguyên phát ổn định đang dùng một thuốc hạ áp uống "
                       "một lần mỗi ngày, quản lý ngoại trú"),
        "outcomes": [f"{ket_cuc} cuối mỗi giai đoạn {p['tuan_gd']} tuần", "Huyết áp tâm thu phòng khám cuối mỗi "
                     "giai đoạn", "Biến cố bất lợi trong từng giai đoạn"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Huyết áp tâm trương khi uống thuốc buổi tối bằng khi uống buổi sáng",
        "hypothesis_h1": "Huyết áp tâm trương khi uống thuốc buổi tối khác khi uống buổi sáng",
        "expected_direction": "Huyết áp tâm trương khi uống buổi tối thấp hơn khi uống buổi sáng",
        "novelty_justification": vi("Tổng quan Cochrane 2024 (PMID 38353289) gồm 25 thử nghiệm, chỉ 2 thử nghiệm ở "
                                    "châu Á, và rất ít tin cậy vào chứng cứ về khác biệt giữa uống thuốc buổi tối và "
                                    "buổi sáng; chưa có thử nghiệm tại phòng khám ngoại trú Việt Nam"),
        "registry_overlap_assessment": ("Đã tra WHO ICTRP và ClinicalTrials.gov: có thử nghiệm thời điểm dùng thuốc "
                                        "hạ áp ở quần thể và bối cảnh khác, chưa có thử nghiệm tại Việt Nam"),
        "finer_novel": "Đạt — chưa có thử nghiệm tại Việt Nam (theo nền bằng chứng G0)",
        "finer_feasible": "Đạt — mỗi người là đối chứng của chính mình nên chỉ cần 74 người"})
    trinh_tu = ("Hai trình tự: tối → sáng (giai đoạn 1 uống buổi tối, giai đoạn 2 uống buổi sáng) và sáng → tối; "
                "người tham gia được phân bổ ngẫu nhiên vào hai trình tự tỷ lệ 1:1")
    g1.update({
        # CONSORT bắt chéo 3a: lý do chọn bắt chéo + đặc điểm thiết kế; SPIRIT 2025 mục 12: tỷ lệ phân bổ
        "design_rationale": vi(f"Câu hỏi so sánh hai thời điểm dùng cùng một thuốc ở bệnh mạn ổn định: tác dụng của "
                               f"thời điểm uống thuốc hồi phục sau khi đổi lại và huyết áp đo lặp lại được, nên chọn "
                               f"thử nghiệm ngẫu nhiên bắt chéo vì mỗi người là đối chứng của chính mình — hai trình "
                               f"tự × hai giai đoạn, mỗi giai đoạn {p['tuan_gd']} tuần, rửa thải {p['tuan_rua_thai']} "
                               f"tuần giữa hai giai đoạn, tỷ lệ phân bổ trình tự 1:1"),
        "research_question": ("Ở người tăng huyết áp ổn định điều trị ngoại trú, uống thuốc hạ áp buổi tối có làm "
                              "huyết áp tâm trương phòng khám khác so với uống buổi sáng không?"),
        "background_problem": ("Huyết áp tăng vào buổi sáng sớm; thời điểm uống thuốc hạ áp một lần mỗi ngày có thể "
                               "ảnh hưởng mức kiểm soát huyết áp nhưng chứng cứ còn mâu thuẫn"),
        "knowledge_gap": "Thiếu thử nghiệm tại Việt Nam so sánh uống thuốc hạ áp buổi tối với buổi sáng",
        # số liệu trích từ tóm tắt Cochrane (PMID 38353289, đối chiếu PubMed 04/12/2026) — SANRA 6 đòi ước lượng kèm
        # KTC; K10 đòi MỖI mệnh đề (tách ở «;») mang số liệu tự có trích dẫn ⇒ PMID nhắc lại ở từng mệnh đề
        "evidence_summary": ("Tổng quan Cochrane 2024 (PMID 38353289): 25 thử nghiệm, 3.016 người tăng huyết áp "
                             "nguyên phát, 10 thử nghiệm bắt chéo; biến cố bất lợi chung RR 0,89 (KTC 95% 0,67–1,20), "
                             "rút khỏi điều trị do biến cố bất lợi RR 0,76 (KTC 95% 0,47–1,23), chứng cứ rất ít tin "
                             "cậy (PMID 38353289); rất ít tin cậy vào chứng cứ rằng uống buổi tối không hơn không kém "
                             "buổi sáng trong hạ huyết áp 24 giờ (PMID 38353289)"),
        "benefit_risk_rationale": ("Cùng thuốc, cùng liều, chỉ đổi giờ uống — nguy cơ tối thiểu (chóng mặt, hạ huyết "
                                   "áp tư thế, tiểu đêm), lợi ích tiềm năng kiểm soát huyết áp tốt hơn"),
        "objectives": ["So sánh huyết áp tâm trương phòng khám cuối giai đoạn giữa điều kiện uống thuốc hạ áp buổi tối "
                       "và buổi sáng, trong cùng người tham gia"],
        "population": g0["population"],
        "inclusion_criteria": ["Tuổi ≥ 18", "Tăng huyết áp nguyên phát đang dùng đúng một thuốc hạ áp uống một lần "
                               "mỗi ngày, liều ổn định ≥ 4 tuần", "Có điện thoại di động để nhận nhắc giờ uống thuốc"],
        "exclusion_criteria": ["Làm việc ca đêm",
                               "Tăng huyết áp thứ phát hoặc tăng huyết áp áo choàng trắng đã được chẩn đoán, ghi "
                               "trong hồ sơ bệnh án",
                               "Đang mang thai (theo khai báo của người bệnh)",
                               "Dự kiến chuyển nơi điều trị trong 18 tuần"],
        # 15/12/2026 (CONSORT-Outcomes 2022): chỉ số phân tích + cách tổng hợp của kết cục chính do PI chốt ở G1
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục",
                            "analysis_metric": ("giá trị cuối mỗi giai đoạn (lần khám cuối giai đoạn), so sánh hai "
                                                "điều kiện trong cùng người"),
                            "aggregation": ("trung bình (độ lệch chuẩn) theo điều kiện; hiệu trung bình trong cùng "
                                            "người")},
        "secondary_outcomes": ["Huyết áp tâm thu phòng khám cuối mỗi giai đoạn",
                               "Biến cố bất lợi trong từng giai đoạn (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng)"],
        "estimand": {"population": "Người tăng huyết áp ổn định điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": "Uống thuốc hạ áp buổi tối so với buổi sáng",
                     "variable": "Huyết áp tâm trương phòng khám cuối giai đoạn",
                     "population_summary_measure": "Hiệu trung bình trong người (tối − sáng)",
                     "intercurrent_events_strategy": ("Treatment-policy cho đổi liều hoặc đổi thuốc; người bỏ giai "
                                                      "đoạn 2 không đóng góp nửa hiệu số (phân tích ca đầy đủ)")},
        "intervention_or_exposure": can_thiep, "comparator": chung,
        "intervention_dose_adherence": ("Một lần mỗi ngày đúng khung giờ của điều kiện; tuân thủ đo bằng đếm viên "
                                        "thuốc còn lại và nhật ký giờ uống thuốc cuối mỗi giai đoạn"),
        "randomisation": vi("Danh sách ngẫu nhiên khối hoán vị cỡ 4 sinh bằng phần mềm, phân bổ người tham gia vào "
                            "hai trình tự (tối → sáng hoặc sáng → tối) tỷ lệ 1:1"),
        # CONSORT bắt chéo 10: ai sinh trình tự, ai tuyển, ai gán vào trình tự
        "allocation_concealment": ("Thống kê viên độc lập sinh danh sách ngẫu nhiên và chuẩn bị phong bì đánh số kín, "
                                   "mờ đục; điều dưỡng nghiên cứu sàng lọc và tuyển người tham gia, không biết "
                                   "trình tự kế tiếp; sau khi người tham gia ký đồng ý, điều dưỡng mở phong bì kế "
                                   "tiếp và thông báo trình tự được phân bổ"),
        "blinding": ("Người đo huyết áp và thống kê viên không biết người tham gia đang ở điều kiện nào; người "
                     "tham gia không làm mù được (tự uống thuốc theo giờ)"),
        "follow_up_schedule": (f"Ban đầu, tuần {p['tuan_gd']} (cuối giai đoạn 1), "
                               f"tuần {p['tuan_gd'] + p['tuan_rua_thai']} (hết rửa thải), "
                               f"tuần {2 * p['tuan_gd'] + p['tuan_rua_thai']} (cuối giai đoạn 2)"),
        "study_schema_timeline": (f"Sàng lọc → ngẫu nhiên hoá trình tự → giai đoạn 1 ({p['tuan_gd']} tuần) → rửa thải "
                                  f"{p['tuan_rua_thai']} tuần (uống thuốc buổi trưa) → giai đoạn 2 ({p['tuan_gd']} "
                                  "tuần, đổi thời điểm uống) → đo huyết áp cuối mỗi giai đoạn"),
        "stopping_rescue_rules": ("Huyết áp ≥ 180/110 mmHg hoặc hạ huyết áp có triệu chứng ⇒ ngừng giai đoạn và xử "
                                  "trí theo phác đồ; người tham gia rút khỏi nghiên cứu bất kỳ lúc nào"),
        "critical_to_quality": ("Đo huyết áp chuẩn hoá (máy đã hiệu chuẩn, 2 lần đo) cùng khung giờ ở mọi lần khám; "
                                "bỏ cuộc trước giai đoạn 2 < 10%"),
        "study_period": "2027-03 đến 2028-03",
        "bien_the_thiet_ke": {
            "ma": "crossover",
            "ly_do": ("Tăng huyết áp nguyên phát là bệnh mạn ổn định và tác dụng của thời điểm uống thuốc hết sau khi "
                      "đổi lại, nên chọn thử nghiệm bắt chéo vì mỗi người là đối chứng của chính mình — loại biến "
                      "thiên giữa người và cần ít người hơn thử nghiệm song song"),
            "trinh_tu": trinh_tu,
            "giai_doan": (f"Hai giai đoạn điều trị, mỗi giai đoạn {p['tuan_gd']} tuần; không có giai đoạn dẫn nhập "
                          "(người tham gia đã dùng thuốc ổn định ≥ 4 tuần)"),
            "rua_thai": (f"Rửa thải {p['tuan_rua_thai']} tuần giữa hai giai đoạn bằng uống thuốc buổi trưa — đổi "
                         "thời điểm uống không đổi thuốc hay liều, tác dụng của thời điểm cũ hết sau vài ngày; huyết "
                         "áp đo cuối giai đoạn, cách lần đổi thời điểm ít nhất 8 tuần"),
            "mang_sang": ("Hạn chế hiệu ứng mang sang bằng rửa thải và đo cuối giai đoạn; không dùng kiểm định mang "
                          "sang làm bước chọn mô hình; khả năng còn mang sang được bàn ở phần hạn chế"),
            "mo_hinh": ("Hồi quy tuyến tính của nửa hiệu số (giai đoạn 1 − giai đoạn 2) theo trình tự "
                        "(Hills–Armitage): so sánh trong người, hệ số của trình tự là hiệu can thiệp (tối − sáng) đã "
                        "loại hiệu ứng giai đoạn; hiệu chỉnh tuổi và giới. Số người được phân bổ, nhận can thiệp dự "
                        "định và được phân tích kết cục chính được báo cáo riêng cho từng trình tự và từng giai đoạn. "
                        "Số người bị loại hoặc mất theo dõi ở mỗi bước được báo cáo kèm lý do, riêng cho từng trình tự"
                        " và từng giai đoạn. Bảng đặc điểm nền nhân khẩu và lâm sàng trình bày theo trình tự và theo "
                        "giai đoạn. Mỗi phân tích nêu số người (mẫu số) trong từng phân tích, phân tích theo trình tự "
                        "đã phân bổ ban đầu. Hiệu can thiệp được báo cáo kèm khoảng tin cậy 95% ước lượng từ so sánh "
                        "trong người, kèm trung bình kết cục của từng can thiệp ở từng giai đoạn"),
            "co_mau": {
                "phuong_phap": ("Julious 2004 — thử nghiệm bắt chéo 2 × 2, kết cục liên tục: phương sai của hiệu can "
                                "thiệp 2σw²/n với σw là độ lệch chuẩn trong người; t không trung tâm, bậc tự do n − 2"),
                "nguon": ("PMID 15195324 (Julious 2004); độ lệch chuẩn trong người của huyết áp tâm trương 8 mmHg "
                          "(Bulpitt 1988, PMID 3042353); hiệu 4 mmHg — thận trọng hơn mốc 5 mmHg tâm trương của Law "
                          "2009 (PMID 19454737)"),
                "ket_qua": (f"{p['n_phan_tich']} người phân tích được ({p['n_phan_tich'] // 2} mỗi trình tự); lực "
                            "80,8%"),
                "tham_so": {"sd_trong": p["sd_trong"], "hieu_ung": p["hieu_ung"], "alpha": 0.05, "luc": 0.80}}}})
    for k in ("p0", "p0_source"):
        g3.pop(k, None)
    g3.update({"effect_type": "MD", "effect_size": p["hieu_ung"], "sd": p["sd_trong"], "dropout": 0.1,
               "dropout_source": "Giả định thận trọng 10% cho thử nghiệm 18 tuần — chưa có nguồn y văn",
               "sd_source": ("PMID: 3042353 (Bulpitt 1988) — huyết áp tâm trương có độ lệch chuẩn trong người 8 mmHg; "
                             "dùng cho bộ tính bắt chéo Julious 2004 (PMID 15195324)"),
               "effect_source": ("Giả định thận trọng: hiệu 4 mmHg tâm trương (tối − sáng), nhỏ hơn mốc 5 mmHg tâm "
                                 "trương mà Law 2009 (PMID 19454737) gắn với giảm biến cố tim mạch"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính bắt chéo Julious 2004)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Julious 2004 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù bỏ cuộc 10% ⇒ "
                                        f"{p['n_tuyen']} người ({nt} mỗi trình tự)")})
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Uống thuốc hạ áp buổi tối hay buổi sáng", "intervention_type": "other"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999978"}
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="thời điểm uống thuốc",
        bien_co="chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng ở cả hai giai đoạn và thời gian rửa thải",
        khong_susar=("hai điều kiện dùng cùng thuốc hạ huyết áp đã cấp phép, cùng liều theo phác đồ chuẩn, chỉ "
                     "khác giờ uống; không có sản phẩm thử nghiệm"),
        ngung_tung_nguoi=("trở về giờ uống thường lệ khi có hạ huyết áp tư thế có triệu chứng, tiểu đêm làm mất "
                          "ngủ kéo dài, biến cố nghiêm trọng liên quan hoặc khi người tham gia xin rút"),
        khong_dsmb=("so sánh hai giờ uống của cùng thuốc đã cấp phép, nguy cơ tối thiểu, theo dõi ngắn, không "
                    "phân tích giữa kỳ"),
        moc_cuoi="hết giai đoạn thứ hai", phan_tich="trình tự được phân bổ",
        phieu_them="điều kiện đang nhận và giai đoạn xảy ra")
    an_toan = ("Biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng) ghi theo phiếu biến cố, quy về điều "
               "kiện đang nhận và giai đoạn xảy ra, kể cả thời gian rửa thải")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", an_toan),
        (r"dag|ly do lam sang", "Mỗi người là đối chứng của chính mình nên so sánh trong người không bị nhiễu bởi yếu "
                                "tố không đổi theo thời gian; tuổi và giới đưa vào mô hình để tăng độ chính xác theo "
                                "SAP (không phải hiệu chỉnh gây nhiễu)"),
        (r"^gia dinh", "Phân phối chuẩn của nửa hiệu số (biểu đồ Q–Q), phương sai bằng nhau giữa hai trình tự; "
                       "VIF < 5"),
        *[x for x in hs["tra_loi_G4"] if x[0] in (r"nhom nho tien dinh", r"^dieu chinh", r"bien co hiem")],
        # 24/12/2026: lời đáp RCT gốc nói «tháng 3 và tháng 6» — bắt chéo đo cuối mỗi giai đoạn 8 tuần
        (r"cai thien va theo doi tuan thu", "Đếm viên thuốc còn lại và thu nhật ký giờ uống thuốc ở lần khám cuối mỗi "
                                            "giai đoạn; điều dưỡng gọi nhắc khung giờ uống ở tuần đầu của mỗi giai "
                                            "đoạn"),
        (r"kich ban cu the", "Mô hình không hiệu chỉnh hiệp biến (so sánh thô nửa hiệu số giữa hai trình tự)"),
        # 04/12/2026 (CONSORT 2025 mục 27, 29; CONSORT bắt chéo 2019): tác hại của bắt chéo báo theo TỪNG ĐIỀU KIỆN,
        # không «theo nhóm phân bổ» — mỗi người nhận cả hai điều kiện nên hiệu số nguy cơ giữa hai trình tự không phải
        # tác hại của can thiệp (câu của RCT song song chung từng được chép sang nguyên văn)
        (r"dinh nghia ton hai|harms", "Biến cố bất lợi liên quan thời điểm uống thuốc: chóng mặt, hạ huyết áp tư thế, "
                                      "tiểu đêm tăng"),
        (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi trong TỪNG điều kiện (uống "
                                     "buổi tối, uống buổi sáng), mẫu số là số người có dữ liệu biến cố của điều kiện "
                                     "đó; KTC 95% Wilson; mang tính mô tả, không kiểm định so sánh")]
    hs["g6"].append({"id": "TH_dieu_kien", "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại",
                     "mo_ta": "Tác hại: người có ít nhất một biến cố bất lợi trong từng điều kiện",
                     "tham_so": {"ty_le": list(bt["bien_the"]["bat_cheo"]["bien_co"])}})
    for a in hs["g6"]:
        ts = a.get("tham_so") or {}
        if a["id"] == "MT1_chinh":
            a["mo_ta"] = ("Huyết áp tâm trương cuối giai đoạn: hiệu tối − sáng từ so sánh trong người "
                          "(Hills–Armitage), hiệu chỉnh tuổi, giới")
            ts.update({"outcome": "nua_hieu_gd", "group": "trinh_tu"})
        elif a["id"] == "DN_tho":
            a["mo_ta"] = "So sánh thô nửa hiệu số giữa hai trình tự (không hiệu chỉnh tuổi, giới)"
    md = "md_hieu_chinh"
    hs["dien_giai"] = {
        "bang": [_dong(ket_cuc + " cuối giai đoạn", "Hiệu trung bình trong người (tối − sáng), mmHg", md, "G6",
                       "Ước lượng từ so sánh trong người, đã loại hiệu ứng giai đoạn"),
                 _dong("Nhóm nhỏ: nữ", "Hiệu trung bình thô (tối − sáng), mmHg", "md_tho", "G6_NC_nu",
                       "Thăm dò; quá ít người để hiệu chỉnh hiệp biến"),
                 _dong("Nhóm nhỏ: nam", "Hiệu trung bình (tối − sáng), mmHg", md, "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: không hiệu chỉnh hiệp biến", "Hiệu trung bình (tối − sáng), mmHg", md, "G6_DN_tho",
                       "Ước lượng thô gần ước lượng hiệu chỉnh — so sánh trong người không phụ thuộc tuổi, giới")],
        "muc_2": ("Hiệu trung bình trong người của huyết áp tâm trương phòng khám cuối giai đoạn (tối − sáng) là "
                  "{md_hieu_chinh} mmHg (KTC 95% {md_hieu_chinh_duoi} đến {md_hieu_chinh_tren} mmHg; p = "
                  "{md_hieu_chinh_p}), ước lượng từ so sánh trong người đã loại hiệu ứng giai đoạn. Về ý nghĩa lâm "
                  "sàng, mức chênh này cần đặt cạnh mốc 5 mmHg tâm trương mà phân tích gộp Law 2009 gắn với giảm "
                  "khoảng 22% biến cố mạch vành và 41% đột quỵ (PMID 19454737). Hai trục được báo tách riêng: ý nghĩa "
                  "thống kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Tổng quan Cochrane 2024 của Wu và cộng sự gộp 25 thử nghiệm (3.016 người, 10 thử nghiệm bắt chéo) "
                  "và có rất ít tin cậy vào chứng cứ rằng uống thuốc buổi tối không hơn không kém buổi sáng trong hạ "
                  "huyết áp 24 giờ (PMID 38353289). Tổng quan đó đo huyết áp 24 giờ ở người dùng một thuốc, còn ở "
                  "đây là huyết áp phòng khám, nên chỉ đối chiếu được chiều và độ lớn tương đối."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá trình tự, mỗi người là đối chứng của chính mình, phân tích trong người "
                  "đã loại hiệu ứng giai đoạn, cỡ mẫu {n} người. Hạn chế: không làm mù người tham gia nên không loại "
                  "được sai lệch thực hiện; dù có rửa thải 2 tuần và đo cuối giai đoạn, vẫn còn khả năng hiệu ứng "
                  "mang sang; độ chính xác có hạn — KTC 95% của hiệu trải từ {md_hieu_chinh_duoi} đến "
                  "{md_hieu_chinh_tren} mmHg; chỉ đo huyết áp phòng khám, không đo huyết áp 24 giờ; kết quả chỉ khái "
                  "quát cho người dùng một thuốc hạ áp."),
        "muc_5": ("Hàm ý cho thực hành: thời điểm uống thuốc là lựa chọn không tốn kém, có thể bàn với người bệnh theo "
                  "thói quen sinh hoạt; chưa đủ để đổi khuyến cáo khi chưa có kết cục tim mạch. Hướng tiếp: thử nghiệm "
                  "đo huyết áp 24 giờ và biến cố tim mạch, ở người dùng nhiều thuốc hạ áp.")}
    hs["tra_loi_G7"] = [
        (r"ai thuc hien can thiep", ("Điều dưỡng nghiên cứu (không tham gia đo huyết áp) hướng dẫn khung giờ uống "
                                     "thuốc của từng giai đoạn, phát hộp thuốc và nhật ký giờ uống; tuân thủ đo bằng "
                                     "đếm viên thuốc còn lại cuối mỗi giai đoạn")),
        # 05/12/2026: {n} là số người được PHÂN TÍCH (đủ kết cục ở hai giai đoạn), không phải số được ngẫu nhiên hoá
        # (sổ sàng lọc: nhiều hơn — câu cũ «{n} người được ngẫu nhiên hoá» sai số)
        (r"khong dien truoc khi phan tich", ("Trong {n} người được phân tích (đủ kết cục ở hai giai đoạn), hiệu "
                                             "trung bình trong người của huyết áp tâm trương cuối giai đoạn "
                                             "(tối − sáng) là {md_hieu_chinh} mmHg (KTC 95% {md_hieu_chinh_duoi} đến "
                                             "{md_hieu_chinh_tren} mmHg).")),
        (r"^conclusions?$|2.3 cau tom tat", ("Ở người tăng huyết áp ổn định điều trị ngoại trú, uống thuốc hạ áp buổi "
                                             "tối so với buổi sáng cho hiệu huyết áp tâm trương phòng khám "
                                             "{md_hieu_chinh} mmHg (KTC 95% {md_hieu_chinh_duoi} đến "
                                             "{md_hieu_chinh_tren}).")),
        (r"khong chua ket cuc phu", ("Huyết áp tâm thu được phân tích như định nghĩa thay thế ở phân tích độ nhạy "
                                     "(SAP §9); biến cố bất lợi theo giai đoạn trình bày ở khối Tác hại theo nhóm")),
        (r"giai thich sinh hoc", ("Cơ chế giả định là uống thuốc buổi tối đưa nồng độ thuốc cao vào giai đoạn huyết "
                                  "áp tăng buổi sáng sớm; nghiên cứu này không đo huyết áp 24 giờ")),
        (r"phan tich so sanh khi co ket qua", ("Đối chiếu chi tiết ở đoạn so sánh với tổng quan Cochrane 2024 (PMID "
                                               "38353289)")),
        (r"mesh terms", "Hypertension; Antihypertensive Agents; Drug Administration Schedule; Cross-Over Studies"),
        *[x for x in hs["tra_loi_G7"] if x[0] not in (
            r"ai thuc hien can thiep", r"khong dien truoc khi phan tich", r"^conclusions?$|2.3 cau tom tat",
            r"khong chua ket cuc phu", r"giai thich sinh hoc", r"phan tich so sanh khi co ket qua", r"mesh terms")]]
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "cau_hoi": ["Bao nhiêu người bỏ cuộc ở mỗi giai đoạn của từng trình tự và đã xử lý thế nào?",
                    "Rửa thải 2 tuần có đủ khi thuốc đang dùng có thời gian bán thải dài không?"],
        "checklist": "CONSORT mở rộng cho thử nghiệm bắt chéo 2019 (PMID 31366597)",
        "checklist_thieu": ("mục sơ đồ dòng người tham gia theo trình tự và giai đoạn, mục tác hại theo giai đoạn, mục "
                            "tiếp cận đề cương"),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — ngẫu nhiên hoá", "Nêu người tạo và người giữ danh sách ngẫu nhiên trình tự "
                                                       "(CONSORT bắt chéo mục 10)"),
                      ("Kết quả — từng giai đoạn", "Bổ sung trung bình huyết áp của từng điều kiện ở từng giai đoạn "
                                                   "(CONSORT bắt chéo mục 17a)")],
        "ly_do": ("Ngẫu nhiên hoá trình tự, so sánh trong người và phân tích theo SAP đã khoá; hiệu trung bình (tối − "
                  "sáng) {md_hieu_chinh} mmHg (KTC 95% {md_hieu_chinh_duoi} đến {md_hieu_chinh_tren}). Còn vài điểm "
                  "trình bày theo CONSORT bắt chéo."),
        "ten_bai": "Uống thuốc hạ áp buổi tối so với buổi sáng: thử nghiệm ngẫu nhiên bắt chéo",
        "thiet_ke": "Thử nghiệm ngẫu nhiên bắt chéo hai trình tự × hai giai đoạn"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "allocation_access_control": ("Thống kê viên độc lập sinh và giữ danh sách ngẫu nhiên trình tự; điều dưỡng chỉ "
                                      "mở phong bì kế tiếp sau khi người tham gia ký đồng ý (SPIRIT 23)"),
        "bias_controls": ("Ngẫu nhiên hoá trình tự theo khối, giấu phân bổ; người đo huyết áp không biết điều kiện; "
                          "rửa thải và đo cuối giai đoạn; phân tích trong người theo trình tự đã phân bổ"),
        "bias_risks": ("Không làm mù người tham gia; hiệu ứng mang sang; người tham gia uống sai khung giờ; bỏ cuộc "
                       "trước giai đoạn 2"),
        "blinding_how": ("Người đo huyết áp là điều dưỡng không tham gia hướng dẫn uống thuốc, phiếu đo không ghi điều "
                         "kiện; thống kê viên nhận dữ liệu với mã trình tự che đến khi khoá phân tích; người tham gia "
                         "biết giờ mình uống thuốc (SPIRIT 24b)"),
        "comparator_rationale": ("Uống buổi sáng là thực hành phổ biến hiện nay; so sánh trực tiếp cho biết giá trị "
                                 "của việc đổi sang uống buổi tối (SPIRIT 9b)"),
        "concomitant_care_policy": ("Không đổi thuốc hay liều trong hai giai đoạn trừ khi cần vì an toàn (ghi nhận và "
                                    "báo cáo); thuốc khác dùng như thường quy (SPIRIT 15d)"),
        "limitations": ("Một cơ sở; không làm mù người tham gia; còn khả năng hiệu ứng mang sang dù có rửa thải 2 "
                        "tuần; chỉ đo huyết áp phòng khám; chỉ người dùng một thuốc hạ áp"),
        "literature_consensus": ("Các thử nghiệm về thời điểm dùng thuốc hạ áp cho kết quả không thống nhất; tổng quan "
                                 "Cochrane 2024 có rất ít tin cậy vào chứng cứ hiện có"),
        "literature_disagreements": ("Khác biệt theo cách đo huyết áp (24 giờ hay phòng khám), loại thuốc và thời "
                                     "gian theo dõi"),
        "literature_review": ("Tổng quan Cochrane 2024 (Wu, PMID 38353289) gộp 25 thử nghiệm, chỉ 2 thử nghiệm ở châu "
                              "Á; chưa có thử nghiệm tại Việt Nam"),
        "pilot": "Thử nhật ký giờ uống thuốc trên 10 người ngoài mẫu nghiên cứu; chỉnh mẫu nhật ký trước khi tuyển",
        "ppi_plan": ("Hai người bệnh tăng huyết áp góp ý vào thiết kế nghiên cứu (khung giờ uống thuốc, mẫu nhật ký) "
                     "trước khi tuyển và góp ý tờ tóm tắt kết quả gửi người tham gia (SPIRIT 11)"),
        "randomization_type": "Ngẫu nhiên khối hoán vị cỡ 4 vào hai trình tự, tỷ lệ 1:1, không phân tầng (SPIRIT 21b)",
        # CONSORT bắt chéo 19: tác hại quy về can thiệp và giai đoạn, kể cả rửa thải
        "safety_plan": ("Ghi biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng); mỗi biến cố được quy về "
                        "điều kiện đang nhận và giai đoạn xảy ra, kể cả thời gian rửa thải; huyết áp ≥ 180/110 mmHg "
                        "hoặc hạ huyết áp có triệu chứng chuyển khám ngay; người tham gia rút khỏi nghiên cứu bất kỳ "
                        "lúc nào"),
        "summary": ("Bối cảnh: thời điểm uống thuốc hạ áp có thể ảnh hưởng mức kiểm soát huyết áp. Mục tiêu: so sánh "
                    "huyết áp tâm trương phòng khám giữa uống thuốc buổi tối và buổi sáng. Phương pháp: thử nghiệm "
                    "ngẫu nhiên bắt chéo hai trình tự × hai giai đoạn 8 tuần, rửa thải 2 tuần; hồi quy tuyến tính "
                    "nửa hiệu số theo trình tự (so sánh trong người)."),
        "theoretical_framework_not_applicable": ("Thử nghiệm so sánh hai thời điểm dùng cùng một thuốc — không dựa "
                                                 "trên khung lý thuyết hành vi; logic can thiệp mô tả theo TIDieR"),
        "timeline": ("18 tháng: chuẩn bị, đạo đức, đăng ký 3 tháng; tuyển và can thiệp 9 tháng; phân tích 2 tháng; "
                     "viết và công bố 4 tháng"),
        "unblinding_procedure": ("Người đo huyết áp và thống kê viên không biết điều kiện; mở mã trình tự chỉ khi có "
                                 "biến cố cần biết, do PI quyết định và ghi biên bản (SPIRIT 24c)")}
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "sample_size_deviation_statement": LY_DO_TUYEN_BU}
    bt["ho_so_tron_vong"] = hs
    return bt


#: 17/12/2026 (phạm vi mọi loại nghiên cứu — loại 13/23, thử nghiệm giai thừa 2 × 2): tham số MÔ PHỎNG. Hiệu 5 mmHg
#: tâm thu cho mỗi yếu tố — thận trọng hơn −6,50 mmHg của TEXT4BP sau 3 tháng (PMID 35342691, yếu tố A) và −6,1 mmHg
#: của tự đo huyết áp kèm hỗ trợ tích cực sau 12 tháng (Tucker 2017, PMID 28926573, yếu tố B); độ lệch chuẩn 22 mmHg
#: là giả định thận trọng chưa có nguồn y văn; bộ tính Montgomery 2003 (PMID 14633287) giả định KHÔNG tương tác, ρ = 0
#: (không tính lợi ích ANCOVA): 608 người (152 mỗi nhóm điều trị), lực 80,0%; bù bỏ cuộc 10% ⇒ 676 (169 mỗi nhóm).
GIAI_THUA = {"n_phan_tich": 608, "n_tuyen": 676, "hieu": 5, "sd": 22, "bo_cuoc": 0.1}


def _giai_thua(rct: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA 2 × 2 (17/12/2026 — phạm vi mọi loại nghiên cứu, loại 13/23 factorial_rct).

    Kế thừa RCT tin nhắn nhắc uống thuốc (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề
    riêng `tieu_de`); khác từ G0: HAI can thiệp được đánh giá trong cùng thử nghiệm — yếu tố A tin nhắn nhắc uống thuốc,
    yếu tố B tự đo huyết áp tại nhà có hỗ trợ của điều dưỡng — mỗi người được ngẫu nhiên hoá MỘT lần vào một trong bốn
    nhóm điều trị (chứng kép · chỉ A · chỉ B · A + B) tỷ lệ 1:1:1:1. Kết cục chính là huyết áp tâm thu tháng 6 (liên
    tục), giá trị nền đo trước ngẫu nhiên hoá. Phân tích chính: phân tích giai thừa định trước — hồi quy tuyến tính theo
    hai yếu tố, hiệu chỉnh giá trị nền, tuổi, giới (bộ máy `mo_hinh_giai_thua`); báo kèm tương tác A × B, hiệu ứng mỗi
    yếu tố theo mức của yếu tố kia, nhiều nhánh so với chứng kép. Khối `gate_params.G1.bien_the_thiet_ke` mã
    «factorial_rct» ⇒ G3 theo bộ tính Montgomery 2003, chuẩn CONSORT mở rộng cho thử nghiệm giai thừa 2023 (PMID
    38051324). Mọi số liệu là MÔ PHỎNG."""
    p = GIAI_THUA
    nt = p["n_tuyen"] // 4
    gt = _sao(rct, id_test="rct_giai_thua", goc="rct_nhi_phan", nen_g0_tu="rct_nhi_phan",
              mo_ta="RCT giai thừa 2 × 2: tin nhắn nhắc uống thuốc × tự đo huyết áp tại nhà — phân tích giai thừa",
              tieu_de=("Tin nhắn nhắc uống thuốc và tự đo huyết áp tại nhà có hỗ trợ ở người tăng huyết áp điều trị "
                       "ngoại trú: thử nghiệm ngẫu nhiên giai thừa 2 × 2"),
              bien_the={"giai_thua": {"cot_a": "tin_nhan", "cot_b": "tu_do_ha", "cot_nen": "ha_tt_nen",
                                      "cot_kq": "ha_tt_t6", "nen_tb": 155, "nen_sd": 10, "khoang_nen": [140, 179],
                                      "kq_tb": 146, "rho": 0.5, "sd_du": 19, "hieu_a": -5, "hieu_b": -4,
                                      "tuong_tac": 1.5, "khoang_kq": [80, 220]}})
    bc = ("0, Không | 1, Có", "", "", "")
    gt["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_ngau_nhien", "text", "Ngày ngẫu nhiên hoá", "", "date_dmy", "", ""),
            ("tin_nhan", "radio", "Yếu tố A — tin nhắn nhắc uống thuốc", "1, Có tin nhắn | 0, Không có tin nhắn", "",
             "", ""),
            ("tu_do_ha", "radio", "Yếu tố B — tự đo huyết áp tại nhà có hỗ trợ",
             "1, Có tự đo huyết áp tại nhà | 0, Không tự đo", "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("ha_tt_nen", "text", "Huyết áp tâm thu phòng khám lúc vào, trước ngẫu nhiên hoá (mmHg)", "", "integer",
             "140", "179"),
            ("ha_tt_t6", "text", "Huyết áp tâm thu phòng khám tháng 6 (mmHg)", "", "integer", "80", "220"),
            ("tuan_thu_de_cuong", "radio", "Tuân thủ đề cương (≥ 80% số lần can thiệp theo nhóm điều trị, không vi "
             "phạm đề cương chính)", *bc),
            ("bien_co_bat_loi", "radio", "Có biến cố bất lợi trong 6 tháng (lo âu do tin nhắn hoặc do tự đo huyết áp, "
             "cơn tăng huyết áp từ 180/110 mmHg trở lên)", *bc)],
        "ma_tran": [
            ("1", "huyết áp tâm thu tháng 6", "ket_cuc_chinh", "ha_tt_t6", "lien_tuc", "C1",
             "Đo chuẩn hoá tháng 6: trung bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã hiệu chuẩn",
             "SAP §4 kết cục chính"),
            ("1", "tin nhắn nhắc uống thuốc (yếu tố A)", "phoi_nhiem", "tin_nhan", "nhi_phan", "R1",
             "danh sách ngẫu nhiên", "SAP §4 yếu tố A"),
            # mục tiêu 2 = so sánh chính B (G3-AUTO-19 / MT-03: mỗi mục tiêu G1 có dòng của nó)
            ("2", "tự đo huyết áp tại nhà có hỗ trợ (yếu tố B)", "phoi_nhiem", "tu_do_ha", "nhi_phan", "R2",
             "danh sách ngẫu nhiên", "SAP §4 yếu tố B"),
            ("1", "tuân thủ đề cương", "tuan_thu_de_cuong", "tuan_thu_de_cuong", "nhi_phan", "C3",
             "Tuân thủ đề cương: nhận ≥ 80% số lần can thiệp theo nhóm điều trị được phân bổ và không vi phạm đề cương "
             "chính", "SAP §9 phân tích theo đề cương"),
            ("1", "huyết áp tâm thu lúc vào", "hiep_bien", "ha_tt_nen", "lien_tuc", "A1",
             "Đo chuẩn hoá trước ngẫu nhiên hoá — cùng máy, cùng quy trình", "SAP §5 hiệp biến"),
            ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "A2", "phiếu", "SAP §5 hiệp biến"),
            ("1", "giới", "hiep_bien", "gioi", "nhi_phan", "A3", "phiếu", "SAP §5 hiệp biến"),
            ("1", "biến cố bất lợi (tổn hại)", "ton_hai", "bien_co_bat_loi", "nhi_phan", "S1", "phiếu biến cố",
             "SAP §15 tổn hại")]}
    g0, g1, g3 = gt["pi"]["G0"], gt["pi"]["G1"], gt["pi"]["G3"]
    yt_a = "Tin nhắn SMS tự động nhắc uống thuốc hạ áp mỗi ngày trong 6 tháng"
    yt_b = ("Tự đo huyết áp tại nhà 2 lần mỗi sáng 3 ngày mỗi tuần bằng máy đo đã kiểm định, gửi trị số qua điện "
            "thoại; điều dưỡng gọi điện tư vấn khi trị số trung bình tuần từ 135/85 mmHg trở lên")
    ket_cuc = "Huyết áp tâm thu phòng khám"
    do_kc = "Trung bình 2 lần đo huyết áp tâm thu phòng khám chuẩn hoá (mmHg)"
    moc = "Tháng thứ 6 sau ngẫu nhiên hoá"
    g0.update({
        "intervention": (f"Yếu tố A: {yt_a.lower()}; yếu tố B: tự đo huyết áp tại nhà có hỗ trợ của điều dưỡng — "
                         "phân bổ theo thiết kế giai thừa 2 × 2, kèm chăm sóc thường quy"),
        "comparison": ("Không tin nhắn nhắc và không tự đo huyết áp (nhóm chứng kép, chăm sóc thường quy); mỗi so sánh "
                       "chính là có so với không có một yếu tố"),
        "outcomes": [f"{ket_cuc} tháng 6 — hiệu số trung bình của từng yếu tố (hai so sánh chính)",
                     "Tương tác giữa tin nhắn và tự đo huyết áp", "Biến cố bất lợi trong 6 tháng"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": ("Huyết áp tâm thu tháng 6 ở người được phân tin nhắn bằng người không được phân; tương tự "
                          "với tự đo huyết áp tại nhà"),
        "hypothesis_h1": ("Huyết áp tâm thu tháng 6 ở người được phân tin nhắn khác người không được phân; tương tự "
                          "với tự đo huyết áp tại nhà"),
        "expected_direction": "Huyết áp tâm thu thấp hơn ở người được phân mỗi can thiệp",
        "novelty_justification": vi("TEXT4BP (PMID 35342691) chỉ đánh giá tin nhắn; phân tích gộp dữ liệu từng người "
                                    "(PMID 28926573) cho thấy tự đo huyết áp chỉ hạ huyết áp khi có hỗ trợ đi kèm; "
                                    "chưa có thử nghiệm tại Việt Nam đánh giá cả hai can thiệp và tương tác của chúng "
                                    "trong cùng một thử nghiệm"),
        "finer_feasible": (f"Đạt — {p['n_tuyen']} người tuyển liên tiếp tại phòng khám ngoại trú trong 12 tháng; "
                           "thiết kế giai thừa trả lời hai câu hỏi với cùng cỡ mẫu")})
    ly_do_gt = ("Chọn thiết kế giai thừa 2 × 2 vì cho phép đánh giá hai can thiệp khác cơ chế (tin nhắn nhắc uống "
                "thuốc tác động lên quên liều, tự đo huyết áp có hỗ trợ tác động lên điều chỉnh điều trị) trong cùng "
                "một thử nghiệm với cỡ mẫu của một thử nghiệm hai nhánh. Thử nghiệm không đặt giả thuyết về tương tác "
                "giữa hai can thiệp — tương tác được ước lượng kèm KTC 95% và chỉ mang tính thăm dò")
    g1.update({
        "design_rationale": vi("Câu hỏi điều trị (G0 treatment/superiority) cho HAI can thiệp — thử nghiệm ngẫu nhiên "
                               "giai thừa đầy đủ 2 × 2, bốn nhóm điều trị tỷ lệ 1:1:1:1; hai so sánh chính dùng chung "
                               "toàn bộ mẫu"),
        # mục tiêu chung (G10 §5.1 đọc `aim`; thiếu ⇒ ô «[CẦN BỔ SUNG]» trong đề cương cuối, G10-AUTO-09 REVIEW)
        "aim": ("Đánh giá hiệu quả riêng của tin nhắn nhắc uống thuốc và của tự đo huyết áp tại nhà có hỗ trợ lên "
                "huyết áp tâm thu sau 6 tháng ở người tăng huyết áp điều trị ngoại trú, trong một thử nghiệm ngẫu "
                "nhiên giai thừa 2 × 2"),
        "objectives": ["So sánh huyết áp tâm thu tháng 6 giữa người được phân tin nhắn nhắc uống thuốc và người không "
                       "được phân (so sánh chính A)",
                       "So sánh huyết áp tâm thu tháng 6 giữa người được phân tự đo huyết áp tại nhà có hỗ trợ và "
                       "người không được phân (so sánh chính B)"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc và tự đo huyết áp "
                              "tại nhà có hỗ trợ — mỗi can thiệp — có làm huyết áp tâm thu sau 6 tháng thấp hơn "
                              "không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục",
                            "analysis_metric": "giá trị tại tháng 6, hiệu chỉnh giá trị nền (ANCOVA)",
                            "aggregation": ("trung bình theo nhóm điều trị; hiệu số trung bình của từng yếu tố (phân "
                                            "tích giai thừa)")},
        "secondary_outcomes": ["Tương tác giữa tin nhắn và tự đo huyết áp đối với huyết áp tâm thu tháng 6",
                               "Biến cố bất lợi trong 6 tháng (lo âu do tin nhắn hoặc do tự đo huyết áp, cơn tăng "
                               "huyết áp)"],
        "inclusion_criteria": ["Tuổi ≥ 18", "Chẩn đoán tăng huyết áp, đang dùng ≥ 1 thuốc hạ áp",
                               "Huyết áp tâm thu phòng khám lúc vào 140–179 mmHg",
                               "Có điện thoại di động nhận được tin nhắn và gọi được"],
        "exclusion_criteria": ["Không đọc được tin nhắn", "Đang tự đo huyết áp tại nhà đều đặn",
                               "Đang mang thai (theo khai báo của người bệnh)",
                               "Dự kiến chuyển nơi điều trị trong 6 tháng"],
        "intervention_or_exposure": f"Yếu tố A: {yt_a}; yếu tố B: {yt_b}",
        "comparator": ("Mỗi so sánh chính: không được phân yếu tố đó (chăm sóc thường quy về yếu tố đó); nhóm chứng "
                       "kép không nhận can thiệp nào"),
        "follow_up_schedule": "Ban đầu (trước ngẫu nhiên hoá), tháng 3 và tháng 6",
        "study_schema_timeline": ("Sàng lọc → đo huyết áp lúc vào → ngẫu nhiên hoá MỘT lần vào bốn nhóm điều trị → "
                                  "can thiệp 6 tháng → đánh giá tháng 3 và tháng 6"),
        "intervention_dose_adherence": ("Yếu tố A: 1 tin nhắn mỗi ngày, tuân thủ đo bằng tỷ lệ tin gửi thành công; "
                                        "yếu tố B: số ngày gửi trị số tự đo trên số ngày theo lịch"),
        "evidence_summary": ("TEXT4BP: 200 người tăng huyết áp ở Nepal, tin nhắn 3 lần mỗi tuần trong 3 tháng, hiệu "
                             "huyết áp tâm thu điều chỉnh −6,50 mmHg (KTC 95% −12,6 đến −0,33) sau 3 tháng (PMID "
                             "35342691); phân tích gộp dữ liệu từng người của 15 thử nghiệm: tự đo huyết áp hạ huyết "
                             "áp tâm thu −3,2 mmHg (KTC 95% −4,9 đến −1,6) sau 12 tháng, −6,1 mmHg (KTC 95% −9,0 đến "
                             "−3,2) khi kèm hỗ trợ tích cực (PMID 28926573)"),
        "knowledge_gap": ("Thiếu thử nghiệm tại Việt Nam đánh giá đồng thời tin nhắn nhắc uống thuốc và tự đo huyết áp "
                          "tại nhà có hỗ trợ, kèm ước lượng tương tác của hai can thiệp"),
        "estimand": {"population": "Người tăng huyết áp điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": ("Mỗi so sánh chính: được phân so với không được phân một yếu tố, lấy "
                                             "trung bình trên hai mức của yếu tố kia"),
                     "variable": "Huyết áp tâm thu phòng khám tháng 6",
                     "intercurrent_events_strategy": "Treatment-policy cho ngừng can thiệp hoặc đổi thuốc hạ áp",
                     "population_summary_measure": "Hiệu số trung bình hiệu chỉnh của từng yếu tố (mmHg)"},
        "randomisation": vi("Danh sách ngẫu nhiên khối hoán vị cỡ 4 và 8 sinh bằng phần mềm, phân bổ MỘT lần vào bốn "
                            "nhóm điều trị tỷ lệ 1:1:1:1, không phân tầng"),
        "blinding": ("Người đo huyết áp và thống kê viên không biết nhóm điều trị; người tham gia không làm mù được "
                     "(tự biết mình nhận tin nhắn, tự đo huyết áp)"),
        "critical_to_quality": ("Đo huyết áp chuẩn hoá (máy đã hiệu chuẩn, 2 lần đo) ở cả bốn nhóm điều trị; mất theo "
                                "dõi < 10%"),
        "bien_the_thiet_ke": {
            "ma": "factorial_rct",
            "ly_do": ly_do_gt,
            "ly_do_giai_thua": ly_do_gt,
            "yeu_to_muc": ("Thiết kế giai thừa đầy đủ 2 × 2: hai yếu tố, mỗi yếu tố hai mức (có/không). Yếu tố A: tin "
                           "nhắn nhắc uống thuốc; yếu tố B: tự đo huyết áp tại nhà có hỗ trợ. Bốn nhóm điều trị: chứng "
                           "kép (không A, không B), chỉ A, chỉ B, A + B, tỷ lệ phân bổ 1:1:1:1. Một bộ tiêu chuẩn chọn "
                           "chung cho cả hai yếu tố (giai thừa đầy đủ, mọi người đủ điều kiện nhận cả hai can thiệp)"),
            "so_sanh_chinh": ("Hai so sánh chính. So sánh chính A: mọi người được phân tin nhắn (nhóm chỉ A và nhóm A "
                              "+ B) so với mọi người không được phân tin nhắn (nhóm chứng kép và nhóm chỉ B). So sánh "
                              "chính B: mọi người được phân tự đo huyết áp (nhóm chỉ B và nhóm A + B) so với mọi người "
                              "không được phân (nhóm chứng kép và nhóm chỉ A)"),
            "gia_dinh_tuong_tac": ("Cỡ mẫu tính cho mỗi so sánh chính (từng yếu tố) với giả định không có tương tác "
                                   "giữa hai can thiệp — hai can thiệp tác động lên hai khâu khác nhau nên hiệu ứng "
                                   "được giả định cộng gộp; cỡ mẫu này không đủ lực để phát hiện tương tác cùng độ lớn "
                                   "với hiệu ứng chính (Montgomery 2003, PMID 14633287)"),
            "dich_uoc_luong": ("Đích ước lượng của mỗi so sánh chính là hiệu ứng của một yếu tố lấy trung bình trên "
                               "hai mức của yếu tố kia. Phân tích giai thừa định trước (at the margins): hồi quy tuyến "
                               "tính theo hai yếu tố, hiệu chỉnh yếu tố kia, giá trị nền, tuổi và giới; không chọn hay "
                               "đổi cách phân tích theo kết quả kiểm định tương tác. Tương tác A × B được ước lượng "
                               "bằng số hạng tích trong mô hình, báo hệ số kèm KTC 95%. Số người được phân bổ, nhận "
                               "can thiệp dự định và được phân tích kết cục chính được báo cáo cho từng so sánh chính "
                               "và theo bốn nhóm điều trị. Bảng đặc điểm nền nhân khẩu và lâm sàng trình bày theo bốn "
                               "nhóm điều trị và theo từng so sánh chính. Mỗi phân tích nêu số người (mẫu số) trong "
                               "từng phân tích, phân tích theo nhóm đã phân bổ ban đầu. Biến cố bất lợi báo cáo theo "
                               "từng so sánh chính và theo bốn nhóm điều trị"),
            "ngau_nhien_giai_thua": ("Ngẫu nhiên hoá MỘT lần vào bốn nhóm điều trị, cùng một thời điểm cho cả hai yếu "
                                     "tố; khối hoán vị cỡ 4 và 8, không phân tầng; danh sách sinh trước bằng phần "
                                     "mềm, giữ bởi thống kê viên độc lập"),
            "co_mau": {
                "phuong_phap": ("Montgomery 2003 — thử nghiệm giai thừa 2 × 2, kết cục liên tục, phân tích giai thừa "
                                "giả định không tương tác: phương sai hiệu ứng của một yếu tố 4σ²/N; t không trung "
                                "tâm; lực phát hiện tương tác cùng độ lớn kèm theo"),
                "nguon": ("PMID 14633287 (Montgomery 2003); hiệu 5 mmHg mỗi yếu tố — thận trọng hơn −6,50 mmHg của "
                          "TEXT4BP (PMID 35342691) và −6,1 mmHg của tự đo huyết áp kèm hỗ trợ (PMID 28926573); độ lệch "
                          "chuẩn 22 mmHg là giả định thận trọng"),
                "ket_qua": (f"{p['n_phan_tich']} người phân tích được ({p['n_phan_tich'] // 4} mỗi nhóm điều trị); "
                            "lực 80,0% cho mỗi so sánh chính"),
                "tham_so": {"delta_a": p["hieu"], "delta_b": p["hieu"], "sd": p["sd"], "n": p["n_phan_tich"],
                            "alpha": 0.05, "luc": 0.80}}}})
    for k in ("p0", "p0_source"):
        g3.pop(k, None)
    g3.update({"effect_type": "MD", "effect_size": p["hieu"], "sd": p["sd"], "dropout": p["bo_cuoc"],
               "dropout_source": "Giả định thận trọng 10% cho thử nghiệm 6 tháng — chưa có nguồn y văn",
               "sd_source": ("Giả định: độ lệch chuẩn của huyết áp tâm thu tháng 6 là 22 mmHg ở người tăng huyết áp "
                             "ngoại trú — chưa có nguồn y văn; dùng cho bộ tính giai thừa Montgomery 2003 (PMID "
                             "14633287)"),
               "effect_source": ("PMID: 35342691 (TEXT4BP) — hiệu huyết áp tâm thu điều chỉnh −6,50 mmHg sau 3 tháng "
                                 "nhận tin nhắn; PMID: 28926573 (Tucker 2017) — tự đo huyết áp kèm hỗ trợ tích cực "
                                 "−6,1 mmHg sau 12 tháng; chọn thận trọng 5 mmHg cho mỗi yếu tố"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính giai thừa Montgomery 2003)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Montgomery 2003 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù bỏ cuộc 10% ⇒ "
                                        f"{p['n_tuyen']} người ({nt} mỗi nhóm điều trị)")})
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Tin nhắn nhắc uống thuốc và tự đo huyết áp tại nhà: thử nghiệm giai thừa"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999962"}
    bien_co = "lo âu do tin nhắn, lo âu do tự đo huyết áp và cơn tăng huyết áp từ 180/110 mmHg trở lên"
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="tin nhắn nhắc uống thuốc hoặc tự đo huyết áp tại nhà", bien_co=bien_co,
        khong_susar=("hai can thiệp là hành vi (tin nhắn nhắc, tự đo huyết áp), thuốc hạ huyết áp do bác sĩ điều trị "
                     "kê theo phác đồ chuẩn; không có sản phẩm thử nghiệm"),
        ngung_tung_nguoi=("ngừng can thiệp tương ứng khi người tham gia xin dừng, khi tin nhắn hoặc việc tự đo gây lo "
                          "âu ảnh hưởng sinh hoạt, hoặc khi có biến cố nghiêm trọng liên quan can thiệp"),
        khong_dsmb="hai can thiệp hành vi nguy cơ tối thiểu, theo dõi 6 tháng, không phân tích giữa kỳ",
        phan_tich="nhóm điều trị được phân bổ",
        phieu_them=("nhóm điều trị được phân bổ (một trong bốn nhóm điều trị) để tổng hợp biến cố theo từng so sánh "
                    "chính"))
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", f"Biến cố bất lợi trong 6 tháng ({bien_co}) ghi theo phiếu biến cố, tổng hợp theo từng "
                             "so sánh chính và theo bốn nhóm điều trị"),
        (r"dag|ly do lam sang", "Thử nghiệm ngẫu nhiên — ngẫu nhiên hoá cân bằng đặc điểm nền giữa bốn nhóm điều trị; "
                                "giá trị nền của huyết áp, tuổi và giới đưa vào mô hình để tăng độ chính xác (không "
                                "phải hiệu chỉnh gây nhiễu)"),
        (r"^gia dinh", "Phần dư xấp xỉ chuẩn (biểu đồ Q–Q), phương sai bằng nhau giữa bốn nhóm điều trị, quan hệ "
                       "tuyến tính với giá trị nền; VIF < 5"),
        *[x for x in hs["tra_loi_G4"] if x[0] in (r"nhom nho tien dinh", r"^dieu chinh", r"bien co hiem")],
        (r"kich ban cu the", "Mô hình không hiệu chỉnh hiệp biến (phân tích giai thừa thô chỉ gồm hai yếu tố)"),
        (r"dinh nghia ton hai|harms", f"Biến cố bất lợi trong 6 tháng theo dõi: {bien_co}"),
        (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi theo từng so sánh chính (được "
                                     "phân so với không được phân mỗi yếu tố) và theo bốn nhóm điều trị; hiệu số nguy "
                                     "cơ kèm KTC 95%, mang tính mô tả"),
        (r"cai thien va theo doi tuan thu", "Theo dõi tỷ lệ tin nhắn gửi thành công và tỷ lệ ngày gửi trị số tự đo "
                                            "theo lịch tại mỗi lần tái khám tháng 3 và 6")]
    ts_gt = {"loai_dac_thu": "giai_thua", "outcome": "ha_tt_t6", "yeu_to_a": "tin_nhan", "yeu_to_b": "tu_do_ha",
             "covariates": ["ha_tt_nen", "tuoi", "gioi"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Huyết áp tâm thu tháng 6: phân tích giai thừa — hiệu số trung bình của tin nhắn và của tự "
                           "đo huyết áp, hiệu chỉnh giá trị nền, tuổi, giới; tương tác A × B"), "tham_so": ts_gt},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_tho", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Mô hình không hiệu chỉnh hiệp biến",
                 "mo_ta": "Độ nhạy: phân tích giai thừa thô — chỉ hai yếu tố, không hiệu chỉnh hiệp biến",
                 "ke_thua": True, "tham_so": {"covariates": []}},
                *[{"id": f"TH_{ma}", "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại",
                   "mo_ta": f"Tác hại: người có ít nhất một biến cố bất lợi, so sánh chính {ma.upper()}",
                   "tham_so": {"outcome": "bien_co_bat_loi", "group": cot, "outcome_type": "binary"}}
                  for ma, cot in (("a", "tin_nhan"), ("b", "tu_do_ha"))]]
    don_vi = "Hiệu số trung bình (được phân − không được phân), mmHg"
    hs["dien_giai"] = {
        "bang": [_dong(f"{ket_cuc} tháng 6 — so sánh chính A (tin nhắn)", don_vi, "gt_a", "G6",
                       "Ước lượng chính — trung bình trên hai mức của tự đo huyết áp, đã hiệu chỉnh"),
                 _dong(f"{ket_cuc} tháng 6 — so sánh chính B (tự đo huyết áp)", don_vi, "gt_b", "G6",
                       "Ước lượng chính — trung bình trên hai mức của tin nhắn, đã hiệu chỉnh"),
                 _dong("Tương tác tin nhắn × tự đo huyết áp", "Hệ số tương tác (thang cộng), mmHg", "gt_tt", "G6",
                       "Thăm dò — thử nghiệm không đủ lực phát hiện tương tác"),
                 _dong("So sánh chính A — ước lượng thô", don_vi, "gt_a_tho", "G6",
                       "Mô hình chỉ gồm hai yếu tố, đặt cạnh ước lượng hiệu chỉnh"),
                 _dong("Nhóm nhỏ: nữ — so sánh chính A", don_vi, "gt_a", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam — so sánh chính A", don_vi, "gt_a", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: không hiệu chỉnh — so sánh chính B", don_vi, "gt_b", "G6_DN_tho",
                       "Ước lượng thô gần ước lượng hiệu chỉnh — ngẫu nhiên hoá đã cân bằng đặc điểm nền")],
        "muc_2": ("Trong phân tích giai thừa, hiệu số trung bình huyết áp tâm thu tháng 6 giữa người được phân và "
                  "không được phân tin nhắn là {gt_a} mmHg (KTC 95% {gt_a_duoi} đến {gt_a_tren}; p = {gt_a_p}); giữa "
                  "người được phân và không được phân tự đo huyết áp tại nhà là {gt_b} mmHg (KTC 95% {gt_b_duoi} đến "
                  "{gt_b_tren}; p = {gt_b_p}). Ước lượng tương tác là {gt_tt} mmHg (KTC 95% {gt_tt_duoi} đến "
                  "{gt_tt_tren}); KTC rộng vì thử nghiệm không đủ lực phát hiện tương tác, nên không phải bằng chứng "
                  "KHÔNG có tương tác. Về ý nghĩa lâm sàng, mỗi mức chênh cần đặt cạnh mốc 10 mmHg tâm thu mà phân "
                  "tích gộp Law 2009 gắn với giảm khoảng 22% biến cố mạch vành và 41% đột quỵ (PMID 19454737). Hai "
                  "trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Thử nghiệm TEXT4BP của Bhandari và cộng sự (2022) ở 200 người tăng huyết áp tại Nepal báo hiệu "
                  "huyết áp tâm thu điều chỉnh −6,50 mmHg (KTC 95% −12,6 đến −0,33) sau 3 tháng nhận tin nhắn (PMID "
                  "35342691). Phân tích gộp dữ liệu từng người của Tucker và cộng sự (2017) cho thấy tự đo huyết áp hạ "
                  "huyết áp tâm thu −6,1 mmHg (KTC 95% −9,0 đến −3,2) khi kèm hỗ trợ tích cực nhưng không rõ tác dụng "
                  "khi tự đo đơn thuần (PMID 28926573). Hai nghiên cứu đó đo ở thời điểm và quần thể khác nên chỉ đối "
                  "chiếu được chiều và độ lớn tương đối."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá một lần vào bốn nhóm điều trị, phân tích giai thừa định trước có hiệu "
                  "chỉnh giá trị nền, hai câu hỏi trả lời với cùng cỡ mẫu {n} người. Hạn chế: không làm mù người tham "
                  "gia nên không loại được sai lệch thực hiện; thử nghiệm không đủ lực phát hiện tương tác — ước "
                  "lượng tương tác thiếu chính xác (KTC 95% từ {gt_tt_duoi} đến {gt_tt_tren} mmHg) và nếu hai can "
                  "thiệp tương tác thật, hiệu ứng của mỗi yếu tố lấy trung bình trên hai mức của yếu tố kia không "
                  "phản ánh hiệu ứng khi dùng riêng lẻ; chỉ đo huyết áp phòng khám; một cơ sở, nên kết quả chỉ khái "
                  "quát cho người tăng huyết áp có điện thoại di động khám ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: hai can thiệp chi phí thấp có thể triển khai riêng hoặc phối hợp tuỳ nguồn "
                  "lực; chưa đủ để đổi khuyến cáo khi chưa có kết cục tim mạch. Hướng tiếp: thử nghiệm nhiều cơ sở đủ "
                  "lực cho tương tác, theo dõi dài hơn.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"ai thuc hien can thiep": ("Điều dưỡng phụ trách chương trình (không tham gia đo huyết áp) cài lịch gửi tin "
                                    "nhắn tự động cho người được phân yếu tố A, hướng dẫn tự đo và gọi điện tư vấn cho "
                                    "người được phân yếu tố B"),
        # CONSORT giai thừa 2023 Bảng 3 (tóm tắt): số người, kết quả TỪNG so sánh chính kèm KTC, ước lượng tương tác
        r"khong dien truoc khi phan tich": ("Trong {n} người được phân tích, so sánh chính A (tin nhắn nhắc uống "
                                            "thuốc) cho hiệu số trung bình huyết áp tâm thu tháng 6 là {gt_a} mmHg "
                                            "(KTC 95% {gt_a_duoi} đến {gt_a_tren}) và so sánh chính B (tự đo huyết áp "
                                            "tại nhà có hỗ trợ) là {gt_b} mmHg (KTC 95% {gt_b_duoi} đến {gt_b_tren}); "
                                            "tương tác A × B là {gt_tt} mmHg (KTC 95% {gt_tt_duoi} đến "
                                            "{gt_tt_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc cho "
                                            "hiệu huyết áp tâm thu tháng 6 {gt_a} mmHg (KTC 95% {gt_a_duoi} đến "
                                            "{gt_a_tren}) và tự đo huyết áp tại nhà có hỗ trợ cho {gt_b} mmHg (KTC "
                                            "95% {gt_b_duoi} đến {gt_b_tren})."),
        r"khong chua ket cuc phu": ("Tương tác giữa hai can thiệp kèm KTC 95% (thăm dò) trình bày ở phần Kết cục "
                                    "chính; biến cố bất lợi theo từng so sánh chính và theo bốn nhóm điều trị trình "
                                    "bày ở khối Tác hại theo nhóm"),
        r"giai thich sinh hoc": ("Cơ chế giả định: tin nhắn giảm quên liều, tự đo huyết áp có hỗ trợ giúp phát hiện "
                                 "sớm trị số cao để điều chỉnh điều trị; nghiên cứu này không đo tuân thủ khách quan"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với TEXT4BP (PMID 35342691) và phân "
                                              "tích gộp Tucker 2017 (PMID 28926573)"),
        r"mesh terms": ("Hypertension; Text Messaging; Blood Pressure Monitoring, Ambulatory; Medication Adherence; "
                        "Factorial Design")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": ("Tin nhắn nhắc uống thuốc và tự đo huyết áp tại nhà có hỗ trợ: thử nghiệm ngẫu nhiên giai thừa "
                    "2 × 2"),
        "thiet_ke": "Thử nghiệm ngẫu nhiên giai thừa đầy đủ 2 × 2, bốn nhóm điều trị",
        "checklist": "CONSORT mở rộng cho thử nghiệm giai thừa 2023 (PMID 38051324)",
        "ly_do": ("Ngẫu nhiên hoá một lần vào bốn nhóm điều trị và phân tích giai thừa theo SAP đã khoá; hiệu tin "
                  "nhắn {gt_a} mmHg (KTC 95% {gt_a_duoi} đến {gt_a_tren}), hiệu tự đo huyết áp {gt_b} mmHg (KTC 95% "
                  "{gt_b_duoi} đến {gt_b_tren}) đúng như tệp kết quả. Còn vài điểm trình bày theo CONSORT giai thừa."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — từng nhóm điều trị", "Bổ sung trung bình huyết áp tâm thu của từng nhóm điều trị "
                                                       "(CONSORT giai thừa 2023 mục 18b)"),
                      ("Phương pháp — tương tác", "Nêu rõ thang đánh giá tương tác (cộng) và việc không chọn mô hình "
                                                  "theo kiểm định tương tác (mục 12a)")],
        "cau_hoi": ["Hiệu ứng của mỗi can thiệp khi dùng riêng lẻ (chỉ A, chỉ B so với chứng kép) có khác hiệu ứng lấy "
                    "trung bình trên hai mức của yếu tố kia không?",
                    "Nhóm A + B có nhận nhiều tiếp xúc với nhân viên y tế hơn và điều này có làm lệch so sánh không?"],
        "checklist_thieu": ("mục dữ liệu theo từng nhóm điều trị (18b), mục tác hại theo từng so sánh chính, mục tiếp "
                            "cận đề cương")}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": ("Không làm mù người tham gia; nhiễm chéo (nhóm không được phân tự mua máy đo hoặc tự cài nhắc "
                       "thuốc); nhóm A + B nhận nhiều tiếp xúc hơn; tương tác giữa hai can thiệp"),
        "bias_controls": ("Ngẫu nhiên hoá một lần vào bốn nhóm điều trị theo khối, giấu phân bổ; người đo huyết áp "
                          "không biết nhóm; phân tích giai thừa định trước theo nhóm được phân bổ, báo kèm ước lượng "
                          "tương tác và hiệu ứng từng nhóm điều trị so với chứng kép"),
        "randomization_type": ("Ngẫu nhiên khối hoán vị cỡ 4 và 8 vào bốn nhóm điều trị, tỷ lệ 1:1:1:1, không phân "
                               "tầng (SPIRIT 21b)"),
        "literature_review": ("TEXT4BP (Bhandari 2022, PMID 35342691) báo hiệu huyết áp tâm thu −6,50 mmHg sau 3 tháng "
                              "nhận tin nhắn; phân tích gộp Tucker 2017 (PMID 28926573) cho thấy tự đo huyết áp hiệu "
                              "quả khi kèm hỗ trợ; chưa có thử nghiệm giai thừa hai can thiệp này tại Việt Nam"),
        "literature_disagreements": ("Hiệu quả tự đo huyết áp khác nhau theo mức hỗ trợ đi kèm; hiệu quả tin nhắn khác "
                                     "nhau theo tần suất và thời gian theo dõi"),
        "summary": ("Bối cảnh: kiểm soát huyết áp ngoại trú còn thấp. Mục tiêu: đánh giá tin nhắn nhắc uống thuốc và "
                    "tự đo huyết áp tại nhà có hỗ trợ trong cùng một thử nghiệm. Phương pháp: thử nghiệm ngẫu nhiên "
                    "giai thừa 2 × 2, bốn nhóm điều trị tỷ lệ 1:1:1:1; phân tích giai thừa hiệu chỉnh giá trị nền, báo "
                    "kèm tương tác."),
        "safety_plan": (f"Ghi biến cố bất lợi ({bien_co}) theo phiếu biến cố kèm nhóm điều trị được phân bổ; tổng hợp "
                        "theo từng so sánh chính; huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào chuyển khám ngay; người "
                        "tham gia rút khỏi nghiên cứu bất kỳ lúc nào"),
        "limitations": ("Một cơ sở; không làm mù người tham gia; không đủ lực phát hiện tương tác; theo dõi 6 tháng; "
                        "chỉ người có điện thoại di động")}
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "sample_size_deviation_statement": LY_DO_TUYEN_BU}
    gt["ho_so_tron_vong"] = hs
    return gt


#: 15/12/2026 — thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI trước thử nghiệm xác định của chính câu hỏi tin nhắn nhắc uống
#: thuốc (kịch bản `rct_nhi_phan`). Cỡ mẫu theo độ chính xác của tỷ lệ giữ chân kỳ vọng 80%, nửa độ rộng KTC 95% Wilson
#: ±10 điểm % (`co_mau_bien_the.co_mau_thi_diem`: 60 người, làm tròn chẵn cho phân bổ 1:1). Tỷ lệ giữ chân, tuân thủ, đủ
#: dữ liệu và kiểm soát huyết áp theo nhóm là tham số MÔ PHỎNG; ngưỡng ba mức của tiêu chí chuyển tiếp là giá trị chủ
#: nhiệm ấn định trước (giả lập) theo khung đèn giao thông của Avery 2017 (PMID 28213598).
THI_DIEM = {"n": 60, "ty_le_ky_vong": 0.8, "nua_do_rong": 0.1, "giu_chan": 0.85, "tuan_thu": 0.75, "du_du_lieu": 0.92,
            "p_nhom": {"1": 0.55, "0": 0.42}, "thang": 3}


def _thi_diem(rct: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THỬ NGHIỆM NGẪU NHIÊN THÍ ĐIỂM/KHẢ THI (15/12/2026 — bác sĩ: «Hãy hoàn chỉnh mọi vấn đề của mọi loại nghiên cứu y
    khoa»: biến thể pilot_feasibility phải có kịch bản trọn vòng G0 → G10 trên CI).

    Kế thừa RCT tin nhắn nhắc uống thuốc, nhưng mã đề tài, chủ đề, câu tìm và nền G0 RIÊNG (15/12/2026 — lượt giả lập
    đầu dùng chung nền G0 của gốc làm Tóm tắt/Giới thiệu bản thảo in chủ đề «Hiệu quả … sau 6 tháng: thử nghiệm lâm sàng
    ngẫu nhiên có đối chứng» cho một thí điểm khả thi 3 tháng; cùng luật với `cross_sectional_dong_thuan`): trước thử
    nghiệm xác định, 60 người được phân bổ ngẫu nhiên 1:1 để ước lượng ba chỉ số khả thi —
    giữ chân tới tháng 3, tuân thủ tin nhắn ở nhóm can thiệp, đủ dữ liệu kết cục — kèm KTC 95% Wilson, so với tiêu chí
    chuyển tiếp ba mức ấn định trước. Kiểm soát huyết áp tháng 3 chỉ mô tả theo nhóm để ước lượng tham số cho thử
    nghiệm xác định; không kiểm định giả thuyết hiệu quả (CONSORT Pilot 2016, PMID 27777223). Mọi số liệu là MÔ
    PHỎNG."""
    p = THI_DIEM
    th = p["thang"]
    import gia_lap_dinh_ky as GL  # noqa: PLC0415 — tránh nhập vòng (GL nhập kich_ban_them)

    td = _sao(rct, study=f"{GL.TIEN_TO_DE_TAI}RCT-THI-DIEM", id_test="rct_thi_diem", goc="rct_nhi_phan",
              mo_ta="RCT thí điểm/khả thi 1:1 (chỉ số giữ chân, tuân thủ, đủ dữ liệu kèm KTC Wilson)",
              topic=("Tuyển chọn, giữ chân và tuân thủ tin nhắn nhắc uống thuốc ở người tăng huyết áp điều trị ngoại "
                     "trú trước thử nghiệm xác định: thử nghiệm ngẫu nhiên thí điểm khả thi"),
              tieu_de=("Tin nhắn nhắc uống thuốc ở người tăng huyết áp điều trị ngoại trú: thử nghiệm ngẫu nhiên thí "
                       "điểm khả thi"),
              query_en=('("text messaging"[tiab] OR "text message"[tiab] OR SMS[tiab] OR "short message"[tiab] OR '
                        '"Text Messaging"[MeSH]) AND (hypertension[MeSH] OR hypertension[tiab] OR hypertensive[tiab]) '
                        'AND (pilot[tiab] OR feasibility[tiab] OR "Pilot Projects"[MeSH] OR "Feasibility '
                        'Studies"[MeSH])'),
              bien_the={"thi_diem": {
                  "cot_giu_chan": f"giu_chan_t{th}", "cot_tuan_thu": "tuan_thu_tin_nhan", "cot_nhom": "nhom",
                  "cot_du_du_lieu": f"du_du_lieu_t{th}", "ket_cuc": f"kiem_soat_t{th}", "ha": f"ha_tt_t{th}",
                  "nguong": 140, "giu_chan": p["giu_chan"], "tuan_thu": p["tuan_thu"],
                  "du_du_lieu": p["du_du_lieu"], "p_nhom": p["p_nhom"],
                  "mat_khi_khong_giu": ["tuan_thu_tin_nhan", f"kiem_soat_t{th}", f"ha_tt_t{th}"],
                  # tên, ngưỡng dưới của «tiến hành có sửa đổi», ngưỡng dưới của «tiến hành» (%), đúng câu `chuyen_tiep`
                  "chuyen_tiep": {f"giu_chan_t{th}": ("giữ chân", 65, 80),
                                  "tuan_thu_tin_nhan": ("tuân thủ tin nhắn", 50, 70),
                                  f"du_du_lieu_t{th}": ("đủ dữ liệu", 70, 85)}}})
    bc = ("0, Không | 1, Có", "", "", "")
    td["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_ngau_nhien", "text", "Ngày ngẫu nhiên hoá", "", "date_dmy", "", ""),
            ("nhom", "radio", "Nhóm phân bổ", "1, Tin nhắn SMS nhắc uống thuốc | 0, Chăm sóc thường quy", "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            (f"giu_chan_t{th}", "radio", f"Còn ở lại nghiên cứu tới lần khám tháng {th} (giữ chân)", *bc),
            ("tuan_thu_tin_nhan", "radio", "Tuân thủ can thiệp: xác nhận đã đọc ≥ 80% số tin nhắn nhắc trong "
             f"{th} tháng (chỉ nhóm tin nhắn)", *bc),
            (f"du_du_lieu_t{th}", "radio", f"Đủ dữ liệu kết cục lâm sàng ở tháng {th} (đo đủ 2 lần huyết áp chuẩn "
             "hoá)", *bc),
            (f"ha_tt_t{th}", "text", f"Huyết áp tâm thu tháng {th} (mmHg, trung bình 2 lần đo chuẩn hoá)", "",
             "integer", "80", "220"),
            (f"kiem_soat_t{th}", "radio", f"Kiểm soát huyết áp tháng {th} (< 140/90 mmHg)", *bc),
            ("bien_co_bat_loi", "radio", f"Có biến cố bất lợi trong {th} tháng (phàn nàn, lo âu do tin nhắn hoặc cơn "
             "tăng huyết áp)", *bc)],
        "meta_bien": {"tuan_thu_tin_nhan": {"nhanh": f"[nhom] = '1' and [giu_chan_t{th}] = '1'"},
                      f"du_du_lieu_t{th}": {"nhanh": f"[giu_chan_t{th}] = '1'"},
                      f"ha_tt_t{th}": {"nhanh": f"[du_du_lieu_t{th}] = '1'"},
                      f"kiem_soat_t{th}": {"nhanh": f"[du_du_lieu_t{th}] = '1'"}},
        "ma_tran": [
            ("1", f"Tỷ lệ giữ chân tới tháng {th}", "ket_cuc_chinh", f"giu_chan_t{th}", "nhi_phan", "KT1",
             f"Người được ngẫu nhiên hoá còn ở lại và tới lần khám tháng {th}; mẫu số là mọi người được ngẫu nhiên hoá",
             "SAP §4 chỉ số khả thi chính (tiêu chí chuyển tiếp)"),
            ("3", "nhóm nhận tin nhắn SMS", "phoi_nhiem", "nhom", "nhi_phan", "R1", "danh sách ngẫu nhiên",
             "SAP §4 nhóm phân bổ (mô tả theo nhóm)"),
            ("2", "Tỷ lệ tuân thủ tin nhắn nhắc", "ket_cuc_phu", "tuan_thu_tin_nhan", "nhi_phan", "KT2",
             "Xác nhận đọc ≥ 80% số tin nhắn (nhật ký hệ thống gửi tin + hỏi lại ở tháng 3); chỉ nhóm tin nhắn còn ở "
             "lại", "SAP §4 chỉ số khả thi (tiêu chí chuyển tiếp)"),
            ("2", "Tỷ lệ đủ dữ liệu kết cục lâm sàng", "ket_cuc_phu", f"du_du_lieu_t{th}", "nhi_phan", "KT3",
             "Đo đủ 2 lần huyết áp chuẩn hoá ở tháng 3; mẫu số là người còn ở lại",
             "SAP §4 chỉ số khả thi (tiêu chí chuyển tiếp)"),
            ("3", f"Kiểm soát huyết áp tháng {th}", "ket_cuc_phu", f"kiem_soat_t{th}", "nhi_phan", "KC1",
             "Huyết áp phòng khám trung bình 2 lần đo < 140/90 mmHg — mô tả theo nhóm, ước lượng tham số cho thử "
             "nghiệm xác định", "SAP §4 mô tả theo nhóm (không kiểm định)"),
            ("3", f"Huyết áp tâm thu tháng {th}", "ket_cuc_phu", f"ha_tt_t{th}", "lien_tuc", "KC2",
             "Đo chuẩn hoá (mmHg), giữ dạng liên tục — độ lệch chuẩn cho tính cỡ mẫu thử nghiệm xác định",
             "SAP §4 mô tả theo nhóm (không kiểm định)"),
            ("1", "tuổi", "mo_ta", "tuoi", "lien_tuc", "A1", "phiếu", "Mô tả mẫu"),
            ("1", "giới", "mo_ta", "gioi", "nhi_phan", "A2", "phiếu", "Mô tả mẫu"),
            ("1", "biến cố bất lợi (tổn hại)", "ton_hai", "bien_co_bat_loi", "nhi_phan", "S1", "phiếu biến cố",
             "SAP §15 tổn hại")]}
    g0, g1, g3 = td["pi"]["G0"], td["pi"]["G1"], td["pi"]["G3"]
    ket_cuc = f"Tỷ lệ giữ chân người tham gia tới tháng {th}"
    do_kc = (f"Số người còn ở lại và tới lần khám tháng {th} chia cho số người được ngẫu nhiên hoá, kèm KTC 95% "
             "Wilson")
    moc = f"Tháng thứ {th} sau ngẫu nhiên hoá"
    kha_thi = (f"tỷ lệ giữ chân tới tháng {th}, tỷ lệ tuân thủ tin nhắn nhắc ở nhóm can thiệp và tỷ lệ đủ dữ liệu kết "
               "cục lâm sàng")
    # Giá trị KHÔNG lặp nhãn mục «Tiêu chí chuyển tiếp ấn định trước» mà bộ sinh đã in (15/12/2026)
    chuyen_tiep = ("khung đèn giao thông (Avery 2017): giữ chân ≥ 80% · tuân thủ "
                   "tin nhắn ≥ 70% · đủ dữ liệu ≥ 85% ⇒ tiến hành thử nghiệm xác định; giữ chân 65–79% · tuân thủ "
                   "50–69% · đủ dữ liệu 70–84% ⇒ tiến hành có sửa đổi (đổi cách nhắc, tăng gọi nhắc hẹn); giữ chân "
                   "< 65% · tuân thủ < 50% · đủ dữ liệu < 70% ⇒ không tiến hành khi chưa thiết kế lại")
    g0.update({
        "outcomes": [ket_cuc, "Tỷ lệ tuân thủ tin nhắn nhắc ở nhóm can thiệp", "Tỷ lệ đủ dữ liệu kết cục lâm sàng",
                     f"Kiểm soát huyết áp tháng {th} theo nhóm (mô tả, ước lượng tham số)"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "test_type": "descriptive",
        "descriptive_justification": vi("Thử nghiệm thí điểm/khả thi: mục tiêu là ước lượng các chỉ số khả thi kèm "
                                        "KTC để quyết định có tiến hành thử nghiệm xác định, không kiểm định giả "
                                        "thuyết hiệu quả (CONSORT Pilot 2016, PMID 27777223; Thabane 2010, PMID "
                                        "20053272)"),
        "hypothesis_h0": None, "hypothesis_h1": None,
        "expected_direction": "Không áp dụng — thí điểm ước lượng chỉ số khả thi, không kiểm định hiệu quả",
        "finer_feasible": vi(f"Đạt — chỉ cần {p['n']} người trong 3 tháng tuyển tại phòng khám"),
        "finer_novel": vi("Đạt — chưa biết khả năng giữ chân và tuân thủ tin nhắn nhắc ở người tăng huyết áp ngoại "
                          "trú tại Việt Nam trước khi làm thử nghiệm xác định (theo nền bằng chứng G0)"),
        # 15/12/2026 (lượt giả lập rct_thi_diem): can thiệp và tính mới kế thừa «6 tháng»/«hiệu quả» của RCT gốc —
        # thí điểm can thiệp và theo dõi đúng {th} tháng
        "intervention": (f"Tin nhắn SMS tự động nhắc uống thuốc hạ áp hằng ngày kèm chăm sóc thường quy trong {th} "
                         "tháng"),
        "novelty_justification": vi("Các SR/MA hiện có (PMID 36828607, 35014147) báo hiệu quả tin nhắn không đồng "
                                    "nhất và chưa có số liệu tuyển, giữ chân, tuân thủ tin nhắn tại phòng khám ngoại "
                                    "trú Việt Nam — bất định cần trả lời trước thử nghiệm xác định")})
    g1.update({
        "design_rationale": vi("Thử nghiệm xác định về tin nhắn nhắc uống thuốc cần vài trăm người; trước khi đầu "
                               "tư, còn bất định về tuyển, giữ chân và tuân thủ tin nhắn tại phòng khám ngoại trú "
                               "Việt Nam. Chọn thử nghiệm ngẫu nhiên thí điểm khả thi song song 2 nhánh, tỷ lệ phân "
                               "bổ 1:1, để thử đúng quy trình ngẫu nhiên hoá và ước lượng các chỉ số khả thi kèm KTC "
                               "— không kiểm định hiệu quả"),
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, thử nghiệm ngẫu nhiên tin nhắn nhắc uống "
                              f"thuốc có khả thi không — tỷ lệ giữ chân tới tháng {th}, tuân thủ tin nhắn và đủ "
                              "dữ liệu kết cục có đạt tiêu chí chuyển tiếp sang thử nghiệm xác định không?"),
        # 15/12/2026 (G10-AUTO-09, giả lập trọn vòng): ba mục tiêu cụ thể ⇒ G10 không suy được mục tiêu chung (chỉ suy
        # khi G1 có MỘT mục tiêu) — PI chốt mục tiêu chung như rct_kinh_te/rct_hon_hop
        "aim": ("Đánh giá tính khả thi của thử nghiệm ngẫu nhiên tin nhắn nhắc uống thuốc ở người tăng huyết áp "
                "điều trị ngoại trú (giữ chân, tuân thủ can thiệp, đủ dữ liệu kết cục) để quyết định có tiến hành thử "
                "nghiệm xác định"),
        "objectives": [f"Ước lượng tỷ lệ giữ chân người tham gia tới tháng {th} kèm KTC 95%",
                       "Ước lượng tỷ lệ tuân thủ tin nhắn nhắc ở nhóm can thiệp và tỷ lệ đủ dữ liệu kết cục lâm sàng "
                       "kèm KTC 95%",
                       "Mô tả kiểm soát huyết áp theo nhóm để ước lượng tham số cho cỡ mẫu thử nghiệm xác định"],
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "nhị phân"},
        "secondary_outcomes": ["Tỷ lệ tuân thủ tin nhắn nhắc ở nhóm can thiệp", "Tỷ lệ đủ dữ liệu kết cục lâm sàng",
                               f"Kiểm soát huyết áp tháng {th} theo nhóm (mô tả)",
                               f"Huyết áp tâm thu tháng {th} theo nhóm (mô tả, độ lệch chuẩn)"],
        "estimand": {"population": "Người tăng huyết áp điều trị ngoại trú được ngẫu nhiên hoá",
                     "treatment_condition": "Quy trình thử nghiệm tin nhắn nhắc uống thuốc so với chăm sóc thường quy",
                     "variable": ket_cuc,
                     "population_summary_measure": "Tỷ lệ kèm KTC 95% Wilson trên mọi người được ngẫu nhiên hoá",
                     "intercurrent_events_strategy": ("Rút khỏi nghiên cứu hoặc mất liên lạc trước tháng 3 là sự kiện "
                                                      "của chính chỉ số giữ chân (không điền khuyết)")},
        "study_period": "2027-03 đến 2027-09",
        # 15/12/2026 (lượt giả lập rct_thi_diem): sáu trường dưới kế thừa lịch 6 tháng của RCT hiệu quả gốc — mâu
        # thuẫn kết cục khả thi đo ở tháng {th} và câu «kết thúc khi người cuối hoàn tất lần đánh giá tháng {th}»
        "intervention_or_exposure": (f"Tin nhắn SMS tự động nhắc uống thuốc hạ áp mỗi ngày trong {th} tháng, kèm "
                                     "chăm sóc thường quy"),
        "follow_up_schedule": (f"Ban đầu và tháng {th} (lần đánh giá cuối: giữ chân, tuân thủ tin nhắn, đo huyết áp "
                               "chuẩn hoá)"),
        "study_schema_timeline": (f"Sàng lọc → ngẫu nhiên hoá 1:1 → tin nhắn nhắc {th} tháng hoặc chăm sóc thường "
                                  f"quy → đánh giá tháng {th} → đối chiếu tiêu chí chuyển tiếp"),
        "intervention_dose_adherence": (f"1 tin nhắn/ngày trong {th} tháng; tuân thủ là chỉ số khả thi — xác nhận đã "
                                        "đọc ≥ 80% số tin nhắn (nhật ký hệ thống gửi tin + hỏi lại ở lần khám cuối)"),
        "knowledge_gap": ("Chưa biết tỷ lệ giữ chân, mức tuân thủ tin nhắn nhắc và khả năng đo đủ huyết áp chuẩn hoá "
                          "tại phòng khám ngoại trú Việt Nam — những bất định quyết định thử nghiệm xác định"),
        "exclusion_criteria": ["Không đọc được tin nhắn", "Đang mang thai (theo khai báo của người bệnh)",
                               f"Dự kiến chuyển nơi điều trị trong {th} tháng"],
        "bien_the_thiet_ke": {
            "ma": "pilot_feasibility",
            "ly_do": vi("Còn bất định về tuyển, giữ chân và tuân thủ tin nhắn trước thử nghiệm xác định cần vài trăm "
                        "người — thử nghiệm ngẫu nhiên thí điểm khả thi trả lời các bất định đó với cỡ mẫu nhỏ, cỡ mẫu "
                        "theo độ chính xác của chỉ số khả thi"),
            "ly_do_thi_diem": ("Thí điểm cần vì chưa biết tỷ lệ giữ chân tới tháng 3, mức tuân thủ tin nhắn nhắc và "
                               "khả năng đo đủ huyết áp chuẩn hoá tại phòng khám — những bất định quyết định thử "
                               "nghiệm xác định có làm được hay không"),
            "muc_tieu_kha_thi": (f"Mục tiêu khả thi: ước lượng {kha_thi}, mỗi chỉ số đo ở lần khám tháng {th} và "
                                 "báo kèm KTC 95% Wilson"),
            "tieu_chi_chuyen_tiep": chuyen_tiep,
            "khong_kiem_dinh_hieu_qua": ("Thí điểm không kiểm định giả thuyết hiệu quả và không báo giá trị p so sánh "
                                         "giữa nhóm; kiểm soát huyết áp chỉ mô tả theo nhóm kèm KTC để ước lượng tham "
                                         "số cho thử nghiệm xác định"),
            # 15/12/2026: giá trị KHÔNG mang lại nhãn của mục — bộ sinh đã in nhãn ⇒ đề cương nộp và SAP từng in
            # «Thử nghiệm xác định dự kiến: Thử nghiệm xác định dự kiến: …»
            "thu_nghiem_xac_dinh": ("tin nhắn nhắc uống thuốc so với chăm sóc thường quy, kết cục chính kiểm "
                                    "soát huyết áp tháng 6; thí điểm ước lượng tỷ lệ kiểm soát ở nhóm chứng và tỷ "
                                    "lệ giữ chân để tính cỡ mẫu thử nghiệm xác định"),
            "co_mau": {
                "phuong_phap": ("Cỡ mẫu thí điểm theo độ chính xác (Cocks & Torgerson 2013): nửa độ rộng KTC 95% score "
                                "Wilson của tỷ lệ giữ chân kỳ vọng"),
                "nguon": ("PMID 23195919 (Cocks & Torgerson 2013); PMID 24993581 (Teare 2014); KTC Wilson — PMID "
                          "9595616 (Newcombe 1998); tỷ lệ giữ chân kỳ vọng 80% và nửa độ rộng ±10 điểm % do chủ nhiệm "
                          "ấn định"),
                "ket_qua": (f"{p['n']} người được ngẫu nhiên hoá ({p['n'] // 2} mỗi nhóm): nửa độ rộng KTC 95% Wilson "
                            "±9,98% quanh tỷ lệ giữ chân 80%; không bù bỏ cuộc vì người bỏ cuộc là dữ liệu của chính "
                            "chỉ số giữ chân"),
                "tham_so": {"ty_le_ky_vong": p["ty_le_ky_vong"], "nua_do_rong": p["nua_do_rong"], "alpha": 0.05}}}})
    for k in ("p0", "p0_source", "effect_size", "effect_type", "effect_source", "power"):
        g3.pop(k, None)
    g3.update({"prevalence": p["ty_le_ky_vong"], "precision": p["nua_do_rong"], "dropout": 0.0,
               "hypothesis_type": "descriptive_precision",
               "prevalence_source": ("Tỷ lệ giữ chân kỳ vọng 80% do chủ nhiệm ấn định — mức tối thiểu để thử nghiệm "
                                     "xác định khả thi"),
               "dropout_source": ("Không bù bỏ cuộc — người bỏ cuộc là dữ liệu của chính chỉ số giữ chân (mẫu số là "
                                  "mọi người được ngẫu nhiên hoá)"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n"],
               "software": "run_g3_auto.py (bộ tính thí điểm — độ chính xác, KTC Wilson)",
               "confirmed_n_method": vi(f"{p['n']} người theo bộ tính thí điểm (Cocks & Torgerson 2013, KTC Wilson — "
                                        "khai ở gate_params.G1.bien_the_thiet_ke.co_mau), làm tròn chẵn cho phân bổ "
                                        "1:1, không bù bỏ cuộc")})
    td["ho_so_tron_vong"] = _ho_so_thi_diem(rct["ho_so_tron_vong"], th)
    return td


def _ho_so_thi_diem(goc: Dict[str, Any], th: int) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """Hồ sơ trọn vòng (G2 → G10) của thí điểm — sao từ hồ sơ RCT tin nhắn, ghi đè phần phân tích và diễn giải."""
    hs = copy.deepcopy(goc)
    gc, gk, du = f"giu_chan_t{th}", "tuan_thu_tin_nhan", f"du_du_lieu_t{th}"
    kc = f"kiem_soat_t{th}"
    hs["G2"] = {**hs["G2"], "public_title": "Tin nhắn nhắc uống thuốc: thử nghiệm thí điểm khả thi"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999977"}
    tl4 = dict(hs["tra_loi_G4"])
    tl4.pop(r"bien co hiem", None)
    tl4.update({
        r"dag|ly do lam sang": ("Không hiệu chỉnh hiệp biến — thí điểm ước lượng chỉ số khả thi và mô tả kết cục theo "
                                "nhóm, không ước lượng hiệu ứng nhân quả cần hiệu chỉnh"),
        r"^gia dinh": "Tỷ lệ theo phân phối nhị thức; KTC score Wilson không cần giả định xấp xỉ chuẩn",
        r"nhom nho tien dinh": ("Không có nhóm nhỏ tiền định — thí điểm không phân tích nhóm nhỏ (CONSORT Pilot 2016 "
                                "mục 12b không áp dụng)"),
        r"^dieu chinh": "Không điều chỉnh đa so sánh — không kiểm định giả thuyết, mọi ước lượng là mô tả kèm KTC",
        r"kich ban cu the": "Tỷ lệ giữ chân theo từng nhóm phân bổ",
        # 15/12/2026: lời đáp RCT gốc nói «tháng 3 và tháng 6» — thí điểm chỉ có lần đánh giá tháng {th}
        r"cai thien va theo doi tuan thu": (f"Theo dõi tỷ lệ tin nhắn gửi thành công theo nhật ký hệ thống hằng tuần "
                                            f"và xác nhận đọc tin nhắn ở lần khám tháng {th} (chỉ số tuân thủ khả "
                                            "thi)"),
        # 25/12/2026: lời đáp chung hứa «hiệu số nguy cơ kèm KTC 95%» — thí điểm không so sánh hai nhóm
        r"^cach phan tich ton hai": ("Số và tỷ lệ người có ít nhất một biến cố bất lợi ở từng nhóm theo nhóm được "
                                     "phân bổ, kèm KTC 95% Wilson; chỉ mô tả, không so sánh giữa hai nhóm và "
                                     "không báo giá trị p")})
    hs["tra_loi_G4"] = list(tl4.items())
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        moc_cuoi=f"tái khám tháng {th}",
        khong_dsmb=f"can thiệp hành vi nguy cơ tối thiểu, theo dõi {th} tháng, không phân tích giữa kỳ")
    hs["g6"] = [
        {"id": "MT1_kha_thi", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": "Chỉ số khả thi: giữ chân, tuân thủ tin nhắn, đủ dữ liệu — tỷ lệ kèm KTC 95% Wilson",
         "tham_so": {"ty_le": [gc, gk, du]}},
        {"id": "KC_tin_nhan", "vai": "phu", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": f"Huyết áp tháng {th} — nhóm tin nhắn (mô tả)",
         "tham_so": {"ty_le": [kc], "vars": ["ha_tt_t3"], "loc": "nhom == 1"}},
        {"id": "KC_chung", "vai": "phu", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": f"Huyết áp tháng {th} — nhóm chăm sóc thường quy (mô tả)",
         "tham_so": {"ty_le": [kc], "vars": ["ha_tt_t3"], "loc": "nhom == 0"}},
        {"id": "DN_giu_tin_nhan", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Tỷ lệ giữ chân theo từng nhóm",
         "mo_ta": "Tỷ lệ giữ chân theo từng nhóm phân bổ — nhóm tin nhắn", "tham_so": {"ty_le": [gc],
                                                                                         "loc": "nhom == 1"}},
        {"id": "DN_giu_chung", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Tỷ lệ giữ chân theo từng nhóm",
         "mo_ta": "Tỷ lệ giữ chân theo từng nhóm phân bổ — nhóm chăm sóc thường quy",
         "tham_so": {"ty_le": [gc], "loc": "nhom == 0"}},
        {"id": "TH_tin_nhan", "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại",
         "mo_ta": "Tác hại: người có biến cố bất lợi — nhóm tin nhắn",
         "tham_so": {"ty_le": ["bien_co_bat_loi"], "loc": "nhom == 1"}},
        {"id": "TH_chung", "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại",
         "mo_ta": "Tác hại: người có biến cố bất lợi — nhóm chăm sóc thường quy",
         "tham_so": {"ty_le": ["bien_co_bat_loi"], "loc": "nhom == 0"}}]
    tl = "tl_{}"
    hs["dien_giai"] = {
        "bang": [_dong(f"Giữ chân tới tháng {th}", "Tỷ lệ, %, KTC 95% Wilson", f"ty_le:{gc}", "G6",
                       f"{{ct_{gc}}} (≥ 80% tiến hành, 65–79% tiến hành có sửa đổi)"),
                 _dong("Tuân thủ tin nhắn (nhóm tin nhắn)", "Tỷ lệ, %, KTC 95% Wilson", f"ty_le:{gk}", "G6",
                       f"{{ct_{gk}}} (≥ 70% tiến hành, 50–69% tiến hành có sửa đổi)"),
                 _dong("Đủ dữ liệu kết cục lâm sàng", "Tỷ lệ, %, KTC 95% Wilson", f"ty_le:{du}", "G6",
                       f"{{ct_{du}}} (≥ 85% tiến hành, 70–84% tiến hành có sửa đổi)"),
                 _dong(f"Kiểm soát huyết áp tháng {th} — nhóm tin nhắn", "Tỷ lệ, %, KTC 95% Wilson", f"ty_le:{kc}",
                       "G6_KC_tin_nhan", "Mô tả — ước lượng tham số, không kiểm định"),
                 _dong(f"Kiểm soát huyết áp tháng {th} — nhóm chăm sóc thường quy", "Tỷ lệ, %, KTC 95% Wilson",
                       f"ty_le:{kc}", "G6_KC_chung", "Tỷ lệ ở nhóm chứng — tham số cho cỡ mẫu thử nghiệm xác định")],
        "muc_2": (f"Trong {{n}} người được ngẫu nhiên hoá, tỷ lệ giữ chân tới tháng {th} là {{{tl.format(gc)}}}% (KTC "
                  f"95% Wilson {{{tl.format(gc)}_duoi}}–{{{tl.format(gc)}_tren}}%); tỷ lệ tuân thủ tin nhắn ở nhóm "
                  f"tin nhắn là {{{tl.format(gk)}}}% (KTC 95% {{{tl.format(gk)}_duoi}}–{{{tl.format(gk)}_tren}}%) và "
                  f"tỷ lệ đủ dữ liệu kết cục lâm sàng là {{{tl.format(du)}}}% (KTC 95% {{{tl.format(du)}_duoi}}–"
                  f"{{{tl.format(du)}_tren}}%). Mỗi chỉ số được đặt cạnh tiêu chí chuyển tiếp ấn định trước; đây là "
                  "ước lượng khả thi, không phải hiệu quả của tin nhắn, nên không có giá trị p so sánh giữa nhóm. "
                  f"Kiểm soát huyết áp tháng {th} là {{tl_KC_tin_nhan_{kc}}}% ở nhóm tin nhắn và "
                  f"{{tl_KC_chung_{kc}}}% ở nhóm chăm sóc thường quy — chỉ mô tả, dùng làm tham số cho cỡ mẫu thử "
                  "nghiệm xác định."),
        "muc_3": ("Phân tích gộp 16 thử nghiệm của Thakkar và cộng sự (2016) cho thấy tin nhắn làm tăng tuân thủ dùng "
                  "thuốc ở bệnh mạn tính (PMID 26831740); thí điểm này không so hiệu quả mà kiểm tra quy trình tuyển, "
                  "giữ chân và đo kết cục trước khi làm thử nghiệm xác định, nên kết quả hai bên không so trực tiếp "
                  "được."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá đúng quy trình của thử nghiệm xác định, tiêu chí chuyển tiếp ấn định "
                  "trước, chỉ số khả thi báo kèm KTC 95% Wilson, cỡ mẫu {n} người theo độ chính xác. Hạn chế: KTC của "
                  "chỉ số khả thi còn rộng nên còn bất định về khả thi khi chuyển sang nhiều cơ sở; chỉ một cơ sở nên "
                  "khả năng khái quát hoá các chỉ số khả thi sang cơ sở khác còn hạn chế; tuân thủ dựa một phần vào "
                  "tự báo cáo nên có thể bị sai lệch theo hướng cao. Quy trình tuyển, gửi tin nhắn và đo kết cục áp "
                  "dụng lại được cho thử nghiệm xác định ở phòng khám có cách tổ chức tương tự; tỷ lệ giữ chân và "
                  "tuân thủ thì phải đo lại khi thêm cơ sở mới."),
        "muc_5": ("Hàm ý: theo tiêu chí chuyển tiếp định trước, {cau_chuyen_tiep}; sửa đổi đề xuất cho thử "
                  "nghiệm xác định gồm gọi nhắc hẹn trước lần khám tháng 3 và nhật ký đọc tin nhắn tự động. "
                  "Không kết luận hiệu quả của tin nhắn từ thí điểm.")}
    tl7 = dict(hs["tra_loi_G7"])
    tl7.update({
        r"khong dien truoc khi phan tich": (f"Trong {{n}} người được ngẫu nhiên hoá, tỷ lệ giữ chân tới tháng {th} là "
                                            f"{{{tl.format(gc)}}}% (KTC 95% {{{tl.format(gc)}_duoi}}–"
                                            f"{{{tl.format(gc)}_tren}}%)."),
        # 15/12/2026 (G7-AUTO-10, lượt giả lập rct_thi_diem): Kết luận gọi đủ tên kết cục chính đã chốt
        r"^conclusions?$|2.3 cau tom tat": (f"Thử nghiệm ngẫu nhiên thí điểm tin nhắn nhắc uống thuốc cho tỷ lệ giữ "
                                            f"chân người tham gia tới tháng {th} là {{{tl.format(gc)}}}% (KTC 95% "
                                            f"{{{tl.format(gc)}_duoi}}–"
                                            f"{{{tl.format(gc)}_tren}}%). Theo tiêu chí chuyển tiếp định trước, "
                                            "{cau_chuyen_tiep}."),
        r"khong chua ket cuc phu": (f"Tuân thủ tin nhắn, đủ dữ liệu và kiểm soát huyết áp tháng {th} theo nhóm được "
                                    "báo cáo mô tả kèm KTC 95% Wilson theo SAP §4"),
        r"mesh terms": "Hypertension; Text Messaging; Medication Adherence; Pilot Projects; Feasibility Studies"})
    hs["tra_loi_G7"] = list(tl7.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tin nhắn nhắc uống thuốc ở người tăng huyết áp: thử nghiệm ngẫu nhiên thí điểm khả thi",
        "thiet_ke": "Thử nghiệm ngẫu nhiên thí điểm khả thi song song hai nhánh 1:1",
        "checklist": "CONSORT mở rộng cho thử nghiệm thí điểm và khả thi 2016 (PMID 27777223)",
        "checklist_thieu": "mục 6c (tiêu chí chuyển tiếp nêu đủ ba mức ở phần tóm tắt), mục 22a (sửa đổi đề xuất)",
        "cau_hoi": ["Tiêu chí chuyển tiếp có được ấn định và đăng ký trước khi tuyển không?",
                    "Tuân thủ tin nhắn đo bằng tự báo cáo hay nhật ký hệ thống — sai lệch theo hướng nào?"],
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — chỉ số khả thi", "Đặt mỗi chỉ số cạnh ngưỡng tiêu chí chuyển tiếp trong cùng bảng "
                                                    "(CONSORT Pilot mục 6c, 17a)")],
        "ly_do": (f"Ngẫu nhiên hoá đúng quy trình, tiêu chí chuyển tiếp định trước, tỷ lệ giữ chân "
                  f"{{{tl.format(gc)}}}% (KTC 95% {{{tl.format(gc)}_duoi}}–{{{tl.format(gc)}_tren}}%). Không suy luận "
                  "hiệu quả — đúng mục tiêu thí điểm.")}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "pilot": "Toàn bộ nghiên cứu là thử nghiệm thí điểm khả thi trước thử nghiệm xác định",
        "summary": ("Bối cảnh: trước thử nghiệm xác định về tin nhắn nhắc uống thuốc còn bất định về giữ chân và tuân "
                    "thủ. Mục tiêu: ước lượng tỷ lệ giữ chân, tuân thủ tin nhắn và đủ dữ liệu kèm KTC 95%. Phương "
                    "pháp: thử nghiệm ngẫu nhiên thí điểm khả thi 1:1, tiêu chí chuyển tiếp ba mức định trước; không "
                    "kiểm định hiệu quả."),
        "limitations": ("Một cơ sở; KTC của chỉ số khả thi còn rộng; tuân thủ dựa một phần vào tự báo cáo; không "
                        "suy luận hiệu quả"),
        "timeline": "9 tháng: chuẩn bị và đạo đức 3 tháng; tuyển và theo dõi 3 tháng; phân tích và báo cáo 3 tháng",
        # 15/12/2026 (lượt giả lập rct_thi_diem): hai trường kế thừa từ hồ sơ RCT hiệu quả mang câu sai mục tiêu thí
        # điểm vào đề cương nộp («Thử nghiệm hiệu quả can thiệp…», «giá trị cộng thêm của tin nhắn»)
        "theoretical_framework_not_applicable": ("Thử nghiệm thí điểm khả thi của can thiệp hành vi đơn giản — không "
                                                 "dựa trên khung lý thuyết hành vi; logic can thiệp mô tả theo TIDieR"),
        "comparator_rationale": ("Chăm sóc thường quy là nhóm chứng dự kiến của thử nghiệm xác định; thí điểm thử quy "
                                 "trình phân bổ, giữ chân và đo kết cục ở cả hai nhánh, không ước lượng giá trị cộng "
                                 "thêm của tin nhắn (SPIRIT 9b)")}
    # 15/12/2026: CONSORT 2025 mục 29 (cân đối lợi ích và tác hại) và CONSORT Pilot 2016 mục 19a (hệ quả ngoài ý muốn
    # quan trọng) — bản thảo lượt giả lập thiếu cả hai; người viết nêu trong Bàn luận
    hs["dien_giai"]["muc_4"] += (" Trong thời gian thí điểm không ghi nhận vấn đề ngoài ý muốn nào của quy trình tin "
                                 "nhắn (gửi nhầm người, lộ thông tin sức khoẻ); biến cố bất lợi được báo cáo theo nhóm "
                                 "ở phần tác hại.")
    hs["dien_giai"]["muc_5"] += (" Về cân đối lợi ích và tác hại: thí điểm không ước lượng hiệu quả nên chưa cân đối "
                                 "được lợi ích với tác hại của tin nhắn; biến cố bất lợi theo nhóm được dùng để hoàn "
                                 "thiện kế hoạch theo dõi an toàn của thử nghiệm xác định.")
    # 15/12/2026: CONSORT Pilot 2016 mục 14b — lý do thí điểm kết thúc là lời khai tác giả sau khi kết thúc theo dõi
    # (`run_g7_auto.KHOA_TAC_GIA_BAN_THAO`), khớp lịch tuyển và theo dõi 3 tháng của `dac_ta_G10.timeline`
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "trial_end_statement": (
        f"thí điểm kết thúc theo kế hoạch khi người tham gia cuối cùng hoàn tất lần đánh giá tháng {th}; không dừng "
        "sớm và không có phân tích giữa kỳ")}
    return hs


#: 04/12/2026 — chuỗi thời gian ngắt quãng (ITS): tỷ lệ kiểm soát huyết áp hằng tháng của phòng khám, 24 tháng trước +
#: 24 tháng sau chương trình chuẩn hoá kiểm soát tăng huyết áp. Bộ tính G3 (Turner 2021, PMID 34454418): độ lệch chuẩn
#: phần dư 4 điểm % và ρ = 0,3 là GIẢ ĐỊNH (chưa có chuỗi tại cơ sở); thay đổi mức cần phát hiện 10 điểm % — chương
#: trình Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát từ 43,6% lên 80,4% trong 2001–2009 (Jaffe 2013, PMID
#: 23989679) ⇒ lực 83,8% (đã hiệu chỉnh kích thước). Nền 45% chọn gần mức 43,6% lúc bắt đầu của chương trình đó; xu
#: hướng nền, thay đổi độ dốc là tham số MÔ PHỎNG.
CHUOI_THOI_GIAN = {"so_diem_truoc": 24, "so_diem_sau": 24, "sd": 4, "rho": 0.3, "hieu_ung": 10, "nen": 45,
                   "doc_truoc": 0.15, "doi_doc": 0.2}


def _chuoi_thoi_gian(coh: Dict[str, Any], vi: Callable[[str], str], tt: str) -> Dict[str, Any]:
    """CHUỖI THỜI GIAN NGẮT QUÃNG (04/12/2026 — bác sĩ: «Thực hiện nâng cấp hệ thống tốt nhất theo đề xuất»: biến thể
    thiết kế ngoài 8 mã phải có kịch bản trọn vòng trên CI; việc (c) sau bậc thang và bắt chéo).

    Chương trình chuẩn hoá kiểm soát tăng huyết áp tại phòng khám ngoại trú (sổ quản lý người bệnh, phác đồ điều trị
    theo bậc, điều dưỡng đo lại huyết áp) bắt đầu ở tháng 25; đánh giá bằng chuỗi TỔNG HỢP tỷ lệ người tăng huyết áp
    đạt kiểm soát mỗi tháng (48 tháng, mỗi tháng MỘT dòng) — hồi cứu từ hồ sơ điện tử. Phân tích chính: hồi quy phân
    đoạn, sai số AR(1), REML, bậc tự do Satterthwaite sàn 2 (Bernal 2017, PMID 27283160; Turner 2021, PMID 34454418).
    N ở G3, G5, G6 là SỐ ĐIỂM THỜI GIAN. Chủ đề mới ⇒ nền G0 riêng (lượt trực tuyến đầu tiên lưu). Mọi số liệu là MÔ
    PHỎNG."""
    from gia_lap_kich_ban_them import _CC_DAC_THU, _sd_khong_ap_dung  # noqa: PLC0415

    p = CHUOI_THOI_GIAN
    n = p["so_diem_truoc"] + p["so_diem_sau"]
    ct = _sao(coh, study=f"{tt}THUAN-TAP-ITS", id_test="cohort_its", goc="thuan_tap_phoi_nhiem",
              mo_ta="Chuỗi thời gian ngắt quãng 24 + 24 tháng (chương trình chuẩn hoá kiểm soát tăng huyết áp)",
              topic=("Chương trình chuẩn hoá kiểm soát tăng huyết áp và tỷ lệ kiểm soát huyết áp hằng tháng tại phòng "
                     "khám ngoại trú: nghiên cứu chuỗi thời gian ngắt quãng"),
              query_en=('("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] '
                        'OR "hypertension registry"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR '
                        'hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab] OR '
                        '"controlled blood pressure"[tiab])'),
              bien_the={"chuoi_thoi_gian": {
                  "thoi_diem": "thang_thu", "so_diem_truoc": p["so_diem_truoc"], "nen": p["nen"],
                  "doc_truoc": p["doc_truoc"], "muc": p["hieu_ung"], "doi_doc": p["doi_doc"], "sd": p["sd"],
                  "rho": p["rho"], "khoang": [0, 100],
                  "ha_tt": {"cot": "ha_tt_trung_binh", "nen": 146, "he_so": -0.35, "sd": 1.5, "khoang": [100, 180]},
                  "so_nguoi": {"cot": "so_benh_nhan", "khoang": [180, 320]}}})
    ct["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã dòng (một tháng của chuỗi)", "", "", "", ""),
            ("thang_thu", "text", "Tháng thứ của chuỗi (1 = tháng đầu tiên)", "", "integer", "1", str(n)),
            ("sau_can_thiep", "radio", "Giai đoạn của tháng", "0, Trước chương trình | 1, Sau khi bắt đầu chương trình",
             "", "", ""),
            ("so_benh_nhan", "text", "Số người tăng huyết áp có lần khám trong tháng (mẫu số)", "", "integer", "0",
             "2000"),
            ("ty_le_kiem_soat", "text", "Tỷ lệ người tăng huyết áp đạt kiểm soát huyết áp trong tháng (%)", "",
             "number", "0", "100"),
            ("ha_tt_trung_binh", "text", "Huyết áp tâm thu trung bình của lần khám cuối trong tháng (mmHg)", "",
             "number", "100", "180")],
        "ma_tran": [
            ("1", "Tỷ lệ kiểm soát huyết áp hằng tháng", "ket_cuc_chinh", "ty_le_kiem_soat", "lien_tuc", "KC1",
             "Hồ sơ điện tử: người mang mã ICD-10 I10 có huyết áp lần khám cuối trong tháng < 140/90 mmHg chia cho số "
             "người mang mã ICD-10 I10 có lần khám trong tháng", "SAP §4 kết cục chính"),
            ("1", "Giai đoạn sau khi bắt đầu chương trình", "phoi_nhiem", "sau_can_thiep", "nhi_phan", "PN1",
             "Lịch triển khai chương trình (bắt đầu tháng 25)", "SAP §4 thay đổi mức và độ dốc"),
            ("1", "Tháng thứ của chuỗi", "thoi_gian", "thang_thu", "dem", "TG1", "Lịch tháng của chuỗi",
             "SAP §4 xu hướng thời gian"),
            ("1", "Tỷ lệ kiểm soát huyết áp hằng tháng", "dinh_nghia_thay_the", "ha_tt_trung_binh", "lien_tuc", "KC2",
             "Huyết áp tâm thu trung bình hằng tháng thay cho tỷ lệ đạt ngưỡng — trị số liên tục không phụ thuộc "
             "ngưỡng kiểm soát (Jaffe 2013 báo cả tỷ lệ kiểm soát, PMID 23989679)", "SAP §9 định nghĩa thay thế"),
            ("1", "Số người tăng huyết áp có lần khám trong tháng", "mo_ta", "so_benh_nhan", "dem", "MT1",
             "Hồ sơ điện tử: số người mang mã ICD-10 I10 có ít nhất một lần khám trong tháng", "Mô tả quy mô chuỗi")]}
    g0, g1, g3 = ct["pi"]["G0"], ct["pi"]["G1"], ct["pi"]["G3"]
    ket_cuc = "Tỷ lệ kiểm soát huyết áp hằng tháng"
    do_kc = ("Số người tăng huyết áp có huyết áp lần khám cuối trong tháng < 140/90 mmHg chia cho số người tăng huyết "
             "áp có ít nhất một lần khám trong tháng (%)")
    moc = f"Mỗi tháng trong {n} tháng ({p['so_diem_truoc']} tháng trước và {p['so_diem_sau']} tháng sau chương trình)"
    can_thiep = ("Chương trình chuẩn hoá kiểm soát tăng huyết áp: sổ quản lý người tăng huyết áp, phác đồ điều trị "
                 "theo bậc và điều dưỡng đo lại huyết áp khi lần đo đầu chưa đạt")
    g0.update({
        "population": ("Người tăng huyết áp có ít nhất một lần khám trong tháng tại phòng khám ngoại trú; đơn vị phân "
                       "tích là tháng"),
        "intervention": can_thiep, "comparison": "Xu hướng của chuỗi trước chương trình kéo dài sang giai đoạn sau",
        "outcomes": [ket_cuc, "Huyết áp tâm thu trung bình hằng tháng"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Chương trình không làm thay đổi mức và độ dốc của tỷ lệ kiểm soát huyết áp hằng tháng",
        "hypothesis_h1": "Chương trình làm thay đổi mức hoặc độ dốc của tỷ lệ kiểm soát huyết áp hằng tháng",
        "expected_direction": "Tỷ lệ kiểm soát tăng ngay sau khi bắt đầu chương trình (thay đổi mức dương)",
        "question_type": "therapy",
        **_finer_its(vi),
        "novelty_justification": vi("Chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát huyết áp "
                                    "từ 43,6% lên 80,4% (PMID 23989679) nhưng ở hệ thống y tế Hoa Kỳ; chưa có đánh "
                                    "giá chuỗi thời gian ngắt quãng tại phòng khám ngoại trú Việt Nam"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; nghiên cứu "
                                          "quan sát hồi cứu chuỗi tổng hợp tại một cơ sở")})
    g1.update({
        "design_rationale": vi("Chương trình đã triển khai cho toàn phòng khám từ một thời điểm xác định nên không thể "
                               "phân bổ ngẫu nhiên; dữ liệu thường quy theo tháng có sẵn trước và sau, nên chọn chuỗi "
                               "thời gian ngắt quãng — so sánh với xu hướng trước kéo dài, kiểm soát được xu hướng nền "
                               "mà nghiên cứu trước–sau đơn thuần bỏ qua"),
        "objectives": ["Ước lượng thay đổi mức và thay đổi độ dốc của tỷ lệ kiểm soát huyết áp hằng tháng sau khi bắt "
                       "đầu chương trình chuẩn hoá kiểm soát tăng huyết áp"],
        "research_question": ("Ở phòng khám ngoại trú, chương trình chuẩn hoá kiểm soát tăng huyết áp có làm thay đổi "
                              "mức và xu hướng của tỷ lệ kiểm soát huyết áp hằng tháng so với xu hướng trước chương "
                              "trình không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục"},
        "secondary_outcomes": ["Huyết áp tâm thu trung bình hằng tháng"],
        "population": g0["population"],
        "inclusion_criteria": ["Tháng có dữ liệu khám của người tăng huyết áp (mã ICD-10 I10) trong giai đoạn "
                               "nghiên cứu",
                               "Người tăng huyết áp từ 18 tuổi có ít nhất một lần đo huyết áp trong tháng"],
        "exclusion_criteria": ["Lần khám không ghi trị số huyết áp", "Người đang mang thai (mã ICD-10 O10–O16)"],
        "setting": "Phòng khám ngoại trú bệnh viện",
        "study_period": "Dữ liệu 2022-01 đến 2025-12 (chương trình bắt đầu 2024-01); phân tích 2027-03 đến 2027-06",
        "intervention_or_exposure": can_thiep,
        "comparator": "Xu hướng của 24 tháng trước chương trình kéo dài sang 24 tháng sau (phản thực)",
        "recruitment_strategy": "Trích toàn bộ lần khám của người tăng huyết áp từ hồ sơ điện tử, tổng hợp theo tháng",
        "follow_up_schedule": "Không theo dõi cá thể — mỗi tháng của chuỗi là một điểm đo",
        "estimand": {"population": "Người tăng huyết áp khám tại phòng khám trong giai đoạn nghiên cứu",
                     "treatment_condition": "Sau khi bắt đầu chương trình so với xu hướng trước kéo dài",
                     "variable": ket_cuc,
                     "intercurrent_events_strategy": ("Sự kiện đồng thời (đổi phần mềm hồ sơ, đổi hướng dẫn quốc gia)"
                                                      " ghi nhận theo tháng và bàn ở phần hạn chế"),
                     "population_summary_measure": "Thay đổi mức (điểm %) và thay đổi độ dốc (điểm % mỗi tháng)"},
        "background_problem": vi("Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp còn thấp; chương trình có sổ quản lý "
                                 "và phác đồ chuẩn hoá đã nâng tỷ lệ kiểm soát ở hệ thống y tế lớn (PMID 23989679)"),
        "evidence_summary": vi("Chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát huyết áp từ "
                               "43,6% (KTC 95%: 39,4–48,6) năm 2001 lên 80,4% (KTC 95%: 75,6–84,4) năm 2009 (PMID "
                               "23989679); trung bình quốc gia cùng kỳ chỉ tăng từ 55,4% lên 64,1% (PMID 23989679)"),
        "knowledge_gap": vi("Thiếu đánh giá có kiểm soát xu hướng nền của chương trình kiểm soát tăng huyết áp tại "
                            "phòng khám ngoại trú Việt Nam"),
        "benefit_risk_rationale": vi("Không can thiệp do nghiên cứu chỉ định; dữ liệu tổng hợp theo tháng, không định "
                                     "danh — nguy cơ duy nhất là lộ dữ liệu khi trích, khử định danh trước tổng hợp"),
        "study_schema_timeline": ("24 tháng trước chương trình → bắt đầu chương trình (tháng 25) → 24 tháng sau; tổng "
                                  "hợp tỷ lệ kiểm soát mỗi tháng từ hồ sơ"),
        "intervention_dose_adherence": ("Không can thiệp do nghiên cứu; mức triển khai chương trình ghi theo tháng (tỷ "
                                        "lệ người có tên trong sổ quản lý)"),
        "critical_to_quality": vi("Định nghĩa kiểm soát và mẫu số thống nhất mọi tháng; kiểm 5% lần khám bằng đối "
                                  "chiếu hồ sơ giấy"),
        "monitoring_plan": vi("Kiểm chất lượng trích dữ liệu sau mỗi 12 tháng của chuỗi"),
        "bias_controls": [
            {"sai_lech": "Nhiễu do sự kiện đồng thời với chương trình (đổi hướng dẫn quốc gia, đổi phần mềm hồ sơ)",
             "bien_phap": "Ghi nhận sự kiện theo tháng; phân tích độ nhạy giới hạn chuỗi sau ở 18 tháng đầu",
             "chieu": "Sự kiện cùng chiều với chương trình làm thay đổi mức được ước lượng cao hơn thực tế"},
            {"sai_lech": ("Sai lệch đo lường do thay đổi cách ghi trị số huyết áp sau chương trình (điều dưỡng đo "
                          "lại khi chưa đạt)"),
             "bien_phap": "Định nghĩa thay thế bằng huyết áp tâm thu trung bình hằng tháng (SAP §9)",
             "chieu": "Đo lại chọn lọc làm tỷ lệ kiểm soát sau chương trình cao hơn thực tế"},
            {"sai_lech": "Sai lệch chọn do thay đổi thành phần người bệnh theo thời gian (mẫu số thay đổi)",
             "bien_phap": "Mô tả số người tăng huyết áp mỗi tháng; chuẩn hoá định nghĩa mẫu số cho mọi tháng",
             "chieu": "Chiều lệch không xác định trước; người nặng rời phòng khám làm tỷ lệ cao hơn thực tế"}],
        # 08/12/2026: lời khai «nhóm nghiên cứu có phân bổ tiến cứu vào can thiệp không» là quyết định THIẾT KẾ ⇒ khoá
        # chuẩn gate_params.G1.interventional (G2 đọc khi lập đăng ký/ICF — trước G8); chương trình do phòng khám
        # triển khai, nghiên cứu chỉ phân tích chuỗi ⇒ không phải thử nghiệm (ICMJE không bắt buộc đăng ký).
        "interventional": False,
        "bien_the_thiet_ke": {
            "ma": "interrupted_time_series",
            "ly_do": ("Chương trình áp dụng cho toàn phòng khám từ một tháng xác định; chuỗi tháng dài trước và sau "
                      "cho phép tách tác động của chương trình khỏi xu hướng nền"),
            "chuoi_du_lieu": (f"Hồ sơ điện tử ngoại trú, tổng hợp theo tháng — {n} tháng liên tiếp, mỗi tháng một tỷ "
                              "lệ kiểm soát huyết áp"),
            "thoi_diem_can_thiep": ("Chương trình bắt đầu tháng 25 (01/2024); không khai giai đoạn chuyển tiếp — tháng "
                                    "25 là điểm sau đầu tiên"),
            "mo_hinh": ("Hồi quy phân đoạn: Y = β0 + β1·tháng + β2·giai đoạn sau + β3·(tháng − 25)·giai đoạn sau; β2 "
                        "là thay đổi mức ngay sau chương trình, β3 là thay đổi độ dốc mỗi tháng (Bernal 2017)"),
            "tu_tuong_quan": ("Sai số tự tương quan bậc 1, ước lượng REML, bậc tự do Satterthwaite sàn 2 (Turner "
                              "2021); chuỗi 48 tháng ghi nhận nhưng không mô hình hoá mùa vụ — bàn ở phần hạn chế"),
            "su_kien_dong_thoi": ("Không có chuỗi đối chứng; sự kiện đồng thời ghi nhận theo tháng, độ nhạy giới hạn "
                                  "chuỗi sau ở 18 tháng đầu"),
            "so_diem_truoc": p["so_diem_truoc"], "so_diem_sau": p["so_diem_sau"],
            "co_mau": {
                "phuong_phap": ("Turner 2021 — mô phỏng chuỗi sai số AR(1), hồi quy phân đoạn REML + bậc tự do "
                                "Satterthwaite; lực phát hiện thay đổi mức"),
                "nguon": ("PMID 34454418 (Turner 2021); thay đổi mức 10 điểm % thận trọng so với mức tăng 43,6% → "
                          "80,4% của Jaffe 2013 (PMID 23989679); độ lệch chuẩn phần dư 4 điểm % và ρ = 0,3 là giả "
                          "định — chưa có chuỗi tại cơ sở"),
                "ket_qua": (f"{p['so_diem_truoc']} điểm trước + {p['so_diem_sau']} điểm sau can thiệp ({n} điểm thời "
                            "gian); lực 83,8%"),
                "tham_so": {"sd": p["sd"], "rho": p["rho"], "hieu_ung": p["hieu_ung"], "he_so": "muc",
                            "alpha": 0.05, "luc": 0.80}}}})
    for k in ("p0", "p0_source", "dropout", "dropout_source", *_TY_LE_HAI_NHOM):
        g3.pop(k, None)
    g3.update({"effect_type": "MD", "effect_size": p["hieu_ung"], "sd": p["sd"],
               "sd_source": ("Giả định độ lệch chuẩn phần dư 4 điểm % của tỷ lệ kiểm soát hằng tháng — chưa có chuỗi "
                             "tại cơ sở; dùng cho bộ tính chuỗi thời gian ngắt quãng (Turner 2021, PMID 34454418)"),
               "effect_source": ("PMID: 23989679 (Jaffe 2013) — tỷ lệ kiểm soát tăng từ 43,6% lên 80,4% sau chương "
                                 "trình; thay đổi mức 10 điểm % là giả định thận trọng"),
               "powered_for_outcome": ket_cuc, "confirmed_n": n,
               "software": "run_g3_auto.py (bộ tính chuỗi thời gian ngắt quãng — Turner 2021)",
               "confirmed_n_method": vi(f"{p['so_diem_truoc']} điểm trước + {p['so_diem_sau']} điểm sau theo bộ tính "
                                        "Turner 2021 (khai ở gate_params.G1.bien_the_thiet_ke.co_mau); điểm thời gian "
                                        "không bù bỏ cuộc")})
    ct["ho_so_tron_vong"] = _ho_so_its(coh, _CC_DAC_THU, _sd_khong_ap_dung)
    return ct


def _finer_its(vi: Callable[[str], str]) -> Dict[str, str]:
    return {"finer_feasible": vi("Đạt — hồ sơ điện tử lưu đủ 48 tháng, trích tự động theo tháng"),
            "finer_interesting": vi("Đạt — phòng khám cần biết chương trình có thực sự nâng tỷ lệ kiểm soát"),
            "finer_novel": vi("Đạt — chưa có đánh giá chuỗi thời gian ngắt quãng tại Việt Nam (theo nền bằng "
                              "chứng G0)"),
            "finer_ethical": vi("Đạt — dữ liệu hồi cứu tổng hợp theo tháng, không định danh"),
            "finer_relevant": vi("Đạt — kết quả dùng để quyết định duy trì và mở rộng chương trình")}


def _ho_so_its(coh: Dict[str, Any], cc_dac_thu: Dict[str, Any], sd_khong_ap_dung: Callable) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của kịch bản chuỗi thời gian ngắt quãng — sao từ thuần tập gốc, ghi đè phần khác."""
    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Chương trình kiểm soát tăng huyết áp và tỷ lệ kiểm soát huyết áp",
                "health_condition": "Tăng huyết áp nguyên phát (ICD-10 I10)"}
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Không áp dụng — nghiên cứu quan sát hồi cứu chuỗi tổng hợp, không có can thiệp do "
                             "nghiên cứu chỉ định"),
        (r"dag|ly do lam sang", "Không hiệu chỉnh hiệp biến cá thể — đơn vị phân tích là tháng; nhiễu thay đổi chậm "
                                "theo thời gian được kiểm soát bằng xu hướng nền trước chương trình (β1)"),
        (r"^gia dinh", "Tuyến tính của xu hướng trong từng giai đoạn (biểu đồ chuỗi + đường khớp), phần dư tự tương "
                       "quan bậc 1, phương sai không đổi theo thời gian"),
        (r"nhom nho tien dinh", "Không áp dụng — chuỗi tổng hợp theo tháng, không có dữ liệu cá thể để phân nhóm"),
        (r"^dieu chinh", "Không điều chỉnh — một kết cục chính; định nghĩa thay thế và độ nhạy chỉ diễn giải thăm dò"),
        (r"kich ban cu the", "Giới hạn chuỗi sau can thiệp ở 18 tháng đầu (bỏ 6 tháng cuối)")]
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Tỷ lệ kiểm soát huyết áp hằng tháng: thay đổi mức và độ dốc (hồi quy phân đoạn AR(1))",
                 "tham_so": {"loai_dac_thu": "chuoi_thoi_gian", "outcome": "ty_le_kiem_soat",
                             "thoi_diem": "thang_thu", "sau_can_thiep": "sau_can_thiep"}},
                cc_dac_thu,
                sd_khong_ap_dung("chuỗi thời gian — định nghĩa thay thế dựng từ ma trận (huyết áp tâm thu trung bình)"),
                {"id": "DN_18_thang", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Giới hạn chuỗi sau can thiệp ở 18 tháng đầu",
                 "mo_ta": "Chỉ 18 tháng đầu sau chương trình (tháng 1–42)", "ke_thua": True,
                 "tham_so": {"loc": "thang_thu <= 42"}}]
    hs["dien_giai"] = {
        "bang": [_dong("Tỷ lệ kiểm soát huyết áp hằng tháng", "Thay đổi mức (β2), điểm %", "its_muc", "G6",
                       "Mức tăng ngay sau khi bắt đầu chương trình, so với xu hướng trước kéo dài"),
                 _dong("Tỷ lệ kiểm soát huyết áp hằng tháng", "Thay đổi độ dốc (β3), điểm % mỗi tháng", "its_doc", "G6",
                       "Xu hướng sau chương trình so với trước; đọc cùng thay đổi mức"),
                 _dong("Độ nhạy: 18 tháng đầu sau chương trình", "Thay đổi mức (β2), điểm %", "its_muc",
                       "G6_DN_18_thang", "Thay đổi mức khi bỏ 6 tháng cuối của chuỗi"),
                 _dong("Định nghĩa thay thế: huyết áp tâm thu trung bình", "Thay đổi mức (β2), mmHg", "its_muc",
                       "G6_DN_dinh_nghia_ha_tt_trung_binh", "Huyết áp giảm là cùng chiều với tỷ lệ kiểm soát tăng")],
        "muc_2": ("Ngay sau khi bắt đầu chương trình, tỷ lệ kiểm soát huyết áp hằng tháng thay đổi {its_muc} điểm % "
                  "(KTC 95% {its_muc_duoi} đến {its_muc_tren}; p = {its_muc_p}) so với xu hướng trước kéo dài; độ dốc "
                  "thay đổi {its_doc} điểm % mỗi tháng (KTC 95% {its_doc_duoi} đến {its_doc_tren}). Về ý nghĩa lâm "
                  "sàng, mức thay đổi này cần đặt cạnh mức tăng 43,6% → 80,4% sau 8 năm của chương trình Kaiser "
                  "Permanente (PMID 23989679). Hai trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ "
                  "lớn lâm sàng."),
        "muc_3": ("Chương trình của Jaffe và cộng sự (2013) ở Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát "
                  "huyết áp từ 43,6% lên 80,4% trong 2001–2009, trong khi trung bình quốc gia chỉ tăng từ 55,4% lên "
                  "64,1% (PMID 23989679). Nghiên cứu đó mô tả xu hướng theo năm của một hệ thống y tế lớn, còn ở đây "
                  "là chuỗi tháng của một phòng khám có kiểm soát xu hướng nền, nên chỉ đối chiếu được chiều và độ "
                  "lớn tương đối."),
        "muc_4": ("Điểm mạnh: chuỗi {n} tháng đủ dài ở cả hai giai đoạn, mô hình có kiểm soát xu hướng nền và tự "
                  "tương quan. Hạn chế: không có chuỗi đối chứng nên sự kiện đồng thời (đổi hướng dẫn, đổi phần mềm "
                  "hồ sơ) gây nhiễu theo thời gian và có thể nhầm với tác động của chương trình; không mô hình hoá "
                  "mùa vụ; sai lệch đo lường do điều dưỡng đo lại huyết áp có thể làm tỷ lệ kiểm soát sau chương "
                  "trình cao hơn thực tế (phóng đại thay đổi mức); ρ ước lượng từ chính chuỗi {n} điểm nên khoảng tin "
                  "cậy kém chính xác hơn khi chuỗi ngắn; kết quả chỉ khái quát cho phòng khám có cách tổ chức tương "
                  "tự."),
        # 24/12/2026: kết quả độ nhạy đã có thì nói kết quả, không viết «nếu … vững»
        "muc_5": ("Hàm ý cho thực hành: huyết áp tâm thu trung bình cũng giảm ngay sau mốc và ước lượng gần như không "
                  "đổi khi bỏ 6 tháng cuối, nên phòng khám có căn cứ duy trì chương trình; định nghĩa thay thế vẫn "
                  "dùng trị số của lần đo lại nên chưa loại hết sai lệch đo lường, và chưa đủ để kết luận về biến cố "
                  "tim mạch. Hướng tiếp: chuỗi có đối chứng ở phòng khám chưa triển khai và đánh giá chi phí.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong chuỗi {n} tháng, ngay sau khi bắt đầu chương trình tỷ lệ kiểm soát "
                                            "huyết áp thay đổi {its_muc} điểm % (KTC 95% {its_muc_duoi} đến "
                                            "{its_muc_tren}) và độ dốc thay đổi {its_doc} điểm % mỗi tháng (KTC 95% "
                                            "{its_doc_duoi} đến {its_doc_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Tại phòng khám ngoại trú, tỷ lệ kiểm soát huyết áp hằng tháng thay đổi "
                                            "{its_muc} điểm % ngay sau khi bắt đầu chương trình chuẩn hoá kiểm soát "
                                            "tăng huyết áp, so với xu hướng trước kéo dài."),
        r"khong chua ket cuc phu": ("Huyết áp tâm thu trung bình hằng tháng được phân tích như định nghĩa thay thế ở "
                                    "phân tích độ nhạy (SAP §9)"),
        r"khong chay gan da tri": ("Chuỗi không có tháng thiếu dữ liệu nên không gán đa trị; phân tích ca đầy đủ là "
                                   "phân tích chính (khớp SAP §6)"),
        r"giai thich sinh hoc": ("Cơ chế giả định là phác đồ theo bậc rút ngắn thời gian tăng liều và điều dưỡng đo "
                                 "lại giảm phân loại sai do tăng huyết áp áo choàng trắng; nghiên cứu này không đánh "
                                 "giá cơ chế"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với chương trình Kaiser Permanente "
                                              "(Jaffe 2013, PMID 23989679)"),
        r"mesh terms": "Hypertension; Quality Improvement; Interrupted Time Series Analysis; Blood Pressure"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Chương trình chuẩn hoá kiểm soát tăng huyết áp: chuỗi thời gian ngắt quãng",
        "thiet_ke": "Chuỗi thời gian ngắt quãng (hồi cứu, chuỗi tổng hợp theo tháng)",
        "ly_do": ("Hồi quy phân đoạn theo SAP đã khoá có kiểm soát xu hướng nền và tự tương quan; thay đổi mức "
                  "{its_muc} điểm % (KTC 95% {its_muc_duoi} đến {its_muc_tren}). Còn vài điểm trình bày và sự kiện "
                  "đồng thời cần bàn."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — sự kiện đồng thời", "Liệt kê sự kiện đồng thời theo tháng (đổi hướng dẫn, đổi "
                                                          "phần mềm hồ sơ)"),
                      ("Kết quả — biểu đồ chuỗi", "Thêm biểu đồ chuỗi kèm đường phản thực (xu hướng trước kéo dài)")],
        "cau_hoi": ["Có sự kiện nào khác trong tháng 25 có thể giải thích thay đổi mức không?",
                    "Mẫu số (số người tăng huyết áp có lần khám) có thay đổi sau chương trình không?"],
        "checklist": "STROBE + RECORD (dữ liệu thu thập thường quy)", "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": "mục 13 (dòng dữ liệu theo tháng), mục 16c (thay đổi tuyệt đối tại các mốc)"}
    # 08/12/2026 (khoá hệ G8): ITS là biến thể ICMJE «PI phải khai» (bien_the_thiet_ke.BIEN_THE_CAN_KHAI_ICMJE) — đề tài
    # này đánh giá HỒI CỨU chuỗi tổng hợp của một chương trình không do nhóm nghiên cứu phân bổ (tra_loi_G4 «không có
    # can thiệp do nghiên cứu chỉ định») ⇒ không phải thử nghiệm; thiếu lời khai thì G8-AUTO-07/08 REVIEW.
    hs["tham_so_G8"] = {**hs["tham_so_G8"], "primary_outcome": "Tỷ lệ kiểm soát huyết áp hằng tháng (ty_le_kiem_soat)",
                        "interventional": False}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": ("Sự kiện đồng thời với chương trình; thay đổi cách đo và ghi huyết áp; thay đổi thành phần "
                       "người bệnh theo thời gian; không có chuỗi đối chứng"),
        "bias_controls": ("Mô hình có xu hướng nền và tự tương quan; định nghĩa thay thế bằng huyết áp tâm thu trung "
                          "bình; độ nhạy giới hạn chuỗi sau ở 18 tháng đầu"),
        "timeline": "12 tháng: chuẩn bị và đạo đức 3 tháng; trích dữ liệu 3 tháng; phân tích 2 tháng; viết 4 tháng",
        "literature_review": ("Chương trình Kaiser Permanente (Jaffe 2013, PMID 23989679) nâng tỷ lệ kiểm soát từ "
                              "43,6% lên 80,4%; chưa có chuỗi thời gian ngắt quãng tại Việt Nam"),
        "theoretical_framework_not_applicable": ("Đánh giá chương trình cải tiến chất lượng bằng dữ liệu thường quy — "
                                                 "không dựa trên khung lý thuyết hành vi; logic chương trình mô tả "
                                                 "bằng sơ đồ thành phần"),
        "literature_consensus": ("Chương trình có sổ quản lý và phác đồ chuẩn hoá đi kèm tỷ lệ kiểm soát huyết áp tăng "
                                 "(Jaffe 2013, PMID 23989679); chứng cứ đó là đánh giá quan sát trước–sau, không có "
                                 "nhóm đối chứng ngẫu nhiên"),
        "literature_disagreements": "Độ lớn khác nhau theo hệ thống y tế, thành phần chương trình và cách đo huyết áp",
        "summary": ("Bối cảnh: tỷ lệ kiểm soát huyết áp ở người tăng huyết áp còn thấp. Mục tiêu: ước lượng thay đổi "
                    "mức và độ dốc của tỷ lệ kiểm soát hằng tháng sau chương trình chuẩn hoá. Phương pháp: chuỗi thời "
                    "gian ngắt quãng 24 + 24 tháng từ hồ sơ điện tử, hồi quy phân đoạn sai số AR(1), REML."),
        "pilot": ("Thử truy vấn tổng hợp trên 3 tháng ngoài giai đoạn nghiên cứu; đối chiếu với đếm tay từ hồ sơ trước "
                  "khi trích chính thức"),
        "limitations": ("Một cơ sở; không có chuỗi đối chứng; không mô hình hoá mùa vụ; định nghĩa kiểm soát dựa trên "
                        "lần đo cuối trong tháng"),
        "routine_code_validation": ("Đối chiếu mã ICD-10 I10 với chẩn đoán ghi trong hồ sơ của 100 lần khám chọn ngẫu "
                                    "nhiên ở đợt thử truy vấn"),
        "routine_database_access": ("Nhóm nghiên cứu được đơn vị cấp quyền truy vấn hồ sơ điện tử ngoại trú giai đoạn "
                                    "2022–2025; quản lý dữ liệu chạy truy vấn tổng hợp, người phân tích chỉ nhận chuỗi "
                                    "tổng hợp theo tháng")}
    return hs


def _cai_tien_chat_luong(its: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:
    """CẢI TIẾN CHẤT LƯỢNG đánh giá bằng chuỗi thời gian ngắt quãng (16/12/2026 — phạm vi mọi loại nghiên cứu: loại
    «quality_improvement», chuẩn SQUIRE 2.0, PMID 26369893, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản ITS (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`):
    cùng chương trình chuẩn hoá kiểm soát tăng huyết áp, nay được trình bày đúng bản chất là MỘT SÁNG KIẾN CẢI TIẾN do
    tổ cải tiến của phòng khám thiết kế theo Mô hình cải tiến (chu trình PDSA) và triển khai từ tháng 25; đề tài khai
    biến thể `quality_improvement` (kế thừa bộ máy ITS — hồi quy phân đoạn, bộ tính số điểm thời gian) cùng các yếu tố
    SQUIRE 2.0: vấn đề tại chỗ (mục 3), khung lý thuyết (5), bối cảnh và đánh giá liên tục (7, 10b), can thiệp và đội
    (8a, 8b), diễn tiến theo thời gian (13a), thước đo quá trình–kết cục–cân bằng (10a), hệ quả ngoài ý muốn và chi phí
    (13e, 15e). Nhóm nghiên cứu đánh giá HỒI CỨU, không phân bổ người tham gia ⇒ không phải thử nghiệm theo ICMJE (PI
    khai). Mọi số liệu là MÔ PHỎNG."""
    ql = _sao(its, id_test="cohort_cai_tien_chat_luong", nen_g0_tu="thuan_tap_its",
              mo_ta=("Cải tiến chất lượng (SQUIRE 2.0) đánh giá bằng chuỗi thời gian ngắt quãng 24 + 24 tháng (sáng "
                     "kiến kiểm soát tăng huyết áp)"),
              tieu_de=("Sáng kiến cải tiến chất lượng kiểm soát tăng huyết áp tại phòng khám ngoại trú: đánh giá bằng "
                       "chuỗi thời gian ngắt quãng"))
    g1 = ql["pi"]["G1"]
    g1.update({
        "design_rationale": vi("Sáng kiến cải tiến chất lượng do tổ cải tiến của phòng khám triển khai cho toàn phòng "
                               "khám từ một tháng xác định nên không thể phân bổ ngẫu nhiên; dữ liệu thường quy theo "
                               "tháng có sẵn trước và sau, nên tác động của sáng kiến được đánh giá bằng chuỗi thời "
                               "gian ngắt quãng — so sánh với xu hướng trước kéo dài, kiểm soát được xu hướng nền mà "
                               "đánh giá trước–sau đơn thuần bỏ qua; báo cáo theo SQUIRE 2.0"),
        # 16/12/2026: mức kiểm soát tại chỗ nêu bằng lời (rà soát nội bộ của tổ cải tiến không phải nguồn có thể trích
        # dẫn — K10 loại con số không có nguồn thật trong danh mục)
        "background_problem": vi("Tại phòng khám ngoại trú, rà soát của tổ cải tiến cho thấy chưa đến một nửa người "
                                 "tăng huyết áp đạt huyết áp mục tiêu ở lần khám cuối trong tháng; huyết áp không kiểm "
                                 "soát là gánh nặng chính của phòng khám (tái khám, tăng liều chậm). Chương trình có "
                                 "sổ quản lý và phác đồ chuẩn hoá đã nâng tỷ lệ kiểm soát ở hệ thống y tế lớn (PMID "
                                 "23989679)"),
    })
    k = g1["bien_the_thiet_ke"]
    k.update({
        "ma": "quality_improvement",
        "ly_do": ("Sáng kiến cải tiến do tổ cải tiến của phòng khám triển khai cho toàn phòng khám từ 01/2024; chuỗi "
                  "tháng dài trước và sau cho phép tách tác động của sáng kiến khỏi xu hướng nền; báo cáo theo SQUIRE "
                  "2.0"),
        "van_de_tai_cho": ("Tại phòng khám ngoại trú, rà soát của tổ cải tiến cho thấy chưa đến một nửa người tăng "
                           "huyết áp đạt huyết áp mục tiêu ở lần khám cuối trong tháng; tầm quan trọng: huyết áp không "
                           "kiểm soát làm tăng lượt tái khám và chậm tăng liều — vấn đề tại chỗ tổ cải tiến chọn ưu "
                           "tiên"),
        "khung_ly_thuyet": ("Mô hình cải tiến (Model for Improvement) với chu trình Lập kế hoạch–Thực hiện–Nghiên "
                            "cứu–Hành động (PDSA); lý do kỳ vọng can thiệp có hiệu quả: sổ quản lý không bỏ sót người "
                            "chưa đạt, phác đồ theo bậc rút ngắn thời gian tăng liều, điều dưỡng đo lại giảm phân loại "
                            "sai — cùng các thành phần của chương trình Kaiser Permanente (PMID 23989679)"),
        "boi_canh": ("Phòng khám ngoại trú một bệnh viện, 180–320 người tăng huyết áp có lần khám mỗi tháng, hồ sơ "
                     "điện tử dùng từ 2022; yếu tố bối cảnh (số điều dưỡng, đổi phần mềm hồ sơ, đổi hướng dẫn quốc "
                     "gia, thuốc sẵn có) được tổ cải tiến ghi nhận hằng tháng trong suốt dự án"),
        "can_thiep_cai_tien": ("Ba thành phần triển khai đồng loạt từ tháng 25: sổ quản lý người tăng huyết áp rà soát "
                               "hằng tuần, phác đồ điều trị theo bậc đặt tại bàn khám, điều dưỡng đo lại huyết áp "
                               "sau 5 "
                               "phút khi lần đo đầu ≥ 140/90 mmHg; đội cải tiến gồm 1 bác sĩ trưởng nhóm, 2 bác sĩ "
                               "điều "
                               "trị, 2 điều dưỡng và 1 nhân viên công nghệ thông tin"),
        "chu_trinh_cai_tien": ("Trước mốc, đội thử quy trình trên giấy và với nhân viên (không áp dụng cho người bệnh) "
                               "qua hai chu trình PDSA; tháng 25 triển khai cho mọi buồng khám; sau mốc, điều chỉnh "
                               "nhỏ "
                               "(giờ rà soát sổ, mẫu phiếu đo lại) ghi theo tháng trên dòng thời gian dự án, không đổi "
                               "mốc phân tích"),
        "thuoc_do": ("Thước đo kết cục: tỷ lệ người tăng huyết áp đạt < 140/90 mmHg ở lần khám cuối trong tháng; "
                     "thước đo quá trình: tỷ lệ người có tên trong sổ quản lý, tỷ lệ lần khám được đo lại khi lần đầu "
                     "chưa đạt (báo cáo mô tả theo tháng từ sổ cải tiến); thước đo cân bằng: số lần khám ghi hạ huyết "
                     "áp có triệu chứng; định nghĩa vận hành thống nhất mọi tháng, độ tin cậy kiểm bằng đối chiếu 5% "
                     "lần khám với hồ sơ giấy"),
        "he_qua_ngoai_y_muon": ("Tổ cải tiến ghi hằng tháng hệ quả ngoài ý muốn (hạ huyết áp có triệu chứng, thời "
                                "gian chờ khám, khối lượng việc của điều dưỡng) và chi phí (giờ công điều dưỡng, in "
                                "phác đồ); báo cáo mô tả, không kiểm định"),
        "ben_vung": ("Sau 24 tháng, sổ quản lý và phác đồ theo bậc được đưa vào quy trình thường quy của phòng khám, "
                     "tổ cải tiến rà thước đo quá trình mỗi quý; phần bàn luận đánh giá tính bền vững qua độ dốc sau "
                     "mốc và mức phụ thuộc vào nhân lực điều dưỡng")})
    ql["ho_so_tron_vong"] = _ho_so_cai_tien_chat_luong(its["ho_so_tron_vong"])
    return ql


def _ho_so_cai_tien_chat_luong(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của kịch bản cải tiến chất lượng — sao từ hồ sơ ITS, ghi đè lời trình bày SQUIRE 2.0
    (bàn luận: điểm mạnh 14b, tác động lên con người và hệ thống 15c, khác biệt so với dự kiến 15d, tính hữu ích 17a,
    bền vững 17b, khả năng lan rộng 17c, hàm ý 17d, bước tiếp theo 17e)."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "Sáng kiến cải tiến chất lượng kiểm soát tăng huyết áp tại phòng khám"}
    dg = hs["dien_giai"]
    dg["muc_4"] = dg["muc_4"].replace(
        "Điểm mạnh: chuỗi {n} tháng", "Điểm mạnh: sáng kiến được thiết kế theo Mô hình cải tiến và đánh giá bằng "
                                      "chuỗi {n} tháng")
    dg["muc_5"] = ("Thay đổi mức quan sát được ({its_muc} điểm %) được đặt cạnh mức kỳ vọng 10 điểm % dùng khi tính "
                   "số điểm thời gian; khác biệt giữa hai con số, nếu có, cần đọc cùng bối cảnh của phòng khám (số "
                   "điều dưỡng, đổi phần mềm hồ sơ). Can thiệp cải tiến đi cùng thay đổi của tỷ lệ kiểm soát ngay từ"
                   " tháng bắt đầu, đúng mục tiêu của sáng kiến, nhưng thiết kế không có chuỗi đối chứng nên chưa "
                   "tách được phần do sự kiện khác cùng lúc. Tác động lên nhân viên và quy trình: điều dưỡng nhận "
                   "thêm việc đo lại, sổ quản lý thành một bước cố định của buổi khám. Hàm ý cho thực hành: huyết "
                   "áp tâm thu trung bình cũng giảm ngay sau mốc và thay đổi mức gần như không đổi khi bỏ 6 tháng "
                   "cuối, nên sáng kiến hữu ích cho phòng khám và có căn cứ duy trì; tính bền vững phụ thuộc nhân "
                   "lực điều dưỡng; chưa đủ để kết luận về biến cố tim mạch. "
                   "Khả năng nhân rộng sang phòng khám khác cần đánh giá bối cảnh tương tự. Bước tiếp theo: nghiên "
                   "cứu tiếp bằng chuỗi có đối chứng ở phòng khám chưa triển khai và đánh giá chi phí.")
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Sáng kiến cải tiến chất lượng kiểm soát tăng huyết áp: chuỗi thời gian ngắt quãng",
        "thiet_ke": "Cải tiến chất lượng đánh giá bằng chuỗi thời gian ngắt quãng (hồi cứu, chuỗi tổng hợp theo tháng)",
        "checklist": "SQUIRE 2.0 + STROBE + RECORD (dữ liệu thu thập thường quy)"}
    g10 = {k: v for k, v in hs["dac_ta_G10"].items() if k != "theoretical_framework_not_applicable"}
    g10.update({
        "theoretical_framework": ("Mô hình cải tiến (Model for Improvement) với chu trình PDSA; logic sáng kiến: sổ "
                                  "quản lý, phác đồ theo bậc và đo lại huyết áp rút ngắn thời gian đạt kiểm soát"),
        "summary": ("Bối cảnh: tỷ lệ kiểm soát huyết áp ở người tăng huyết áp tại phòng khám còn thấp. Mục tiêu: ước "
                    "lượng thay đổi mức và độ dốc của tỷ lệ kiểm soát hằng tháng sau sáng kiến cải tiến chất lượng. "
                    "Phương pháp: chuỗi thời gian ngắt quãng 24 + 24 tháng từ hồ sơ điện tử, hồi quy phân đoạn sai số "
                    "AR(1), REML; báo cáo theo SQUIRE 2.0.")})
    hs["dac_ta_G10"] = g10
    # SQUIRE 2.0 mục 13c, 13d, 13e, 14a — điều nhóm thực hiện quan sát được sau triển khai: lời khai tác giả G7 theo
    # khoá `bao_cao_tac_gia` của sổ biến thể (bộ giả lập chép trước lượt sinh bản thảo — `_khai_truoc_ban_thao`)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "bien_the_bao_cao": {
        "boi_canh_tuong_tac": ("Hai tháng phòng khám thiếu một điều dưỡng ở năm thứ hai sau mốc cản trở việc đo lại "
                               "huyết áp; tỷ lệ lần khám được đo lại giảm trong hai tháng này, cùng lúc với tỷ lệ kiểm "
                               "soát thấp hơn xu hướng sau mốc; đổi phần mềm hồ sơ không làm gián đoạn sổ quản lý"),
        "he_qua_ngoai_y_muon_thuc_te": ("Thời gian chờ khám tăng trong ba tháng đầu triển khai rồi trở về mức trước; "
                                        "không ghi nhận tăng số lần khám có hạ huyết áp triệu chứng; giờ công điều "
                                        "dưỡng cho việc đo lại là chi phí chính"),
        "lien_he_muc_tieu": ("Thay đổi mức sau mốc trả lời mục tiêu ước lượng tác động của sáng kiến, phù hợp lý do "
                             "kỳ vọng là sổ quản lý và đo lại rút ngắn thời gian đạt kiểm soát; số liệu chưa đủ để kết "
                             "luận độ dốc có đổi sau mốc")}}
    return hs


def _trien_khai(its: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:
    """NGHIÊN CỨU TRIỂN KHAI đánh giá bằng chuỗi thời gian ngắt quãng (16/12/2026 — phạm vi mọi loại nghiên cứu: loại
    «implementation», chuẩn StaRI 2017, PMID 28264797, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản ITS (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`):
    cùng chương trình kiểm soát tăng huyết áp, nay trình bày theo HAI CỘT của StaRI — can thiệp có bằng chứng (phác đồ
    theo bậc + sổ quản lý + đo lại huyết áp, theo chương trình Kaiser Permanente, PMID 23989679) và CHIẾN LƯỢC TRIỂN
    KHAI đưa nó vào thực hành (tập huấn, nhắc việc trên hồ sơ điện tử, kiểm toán–phản hồi hằng tháng, người hỗ trợ tại
    chỗ) theo khung CFIR. Đề tài khai biến thể `implementation` (kế thừa bộ máy ITS — hồi quy phân đoạn, bộ tính số
    điểm thời gian) cùng 12 yếu tố StaRI, mỗi yếu tố in ĐÚNG phần chuẩn chấm: khung CFIR/RE-AIM ở Tổng quan (mục 4),
    mục tiêu triển khai cạnh câu hỏi (5), bối cảnh + nghiên cứu lồng ở Thiết kế (7, 10), điểm triển khai ở tiêu chuẩn
    chọn (8), chiến lược + can thiệp ở 4.5 (9), kết cục triển khai + đánh giá quá trình ở Biến số (11, 12), dữ liệu
    quá trình/trung thành/tác hại/mở rộng–bền vững ở Dự kiến bàn luận (19, 20, 22, 24, 26). Đặt vấn đề nêu khoảng cách
    bằng chứng–thực hành KHÔNG kèm con số không nguồn (K10). Nhóm nghiên cứu đánh giá HỒI CỨU, không phân bổ người tham
    gia ⇒ không phải thử nghiệm theo ICMJE (PI khai). Mọi số liệu là MÔ PHỎNG."""
    tk = _sao(its, id_test="cohort_trien_khai", nen_g0_tu="thuan_tap_its",
              mo_ta=("Nghiên cứu triển khai (StaRI 2017) đánh giá bằng chuỗi thời gian ngắt quãng 24 + 24 tháng (triển "
                     "khai phác đồ kiểm soát tăng huyết áp)"),
              tieu_de=("Triển khai phác đồ kiểm soát tăng huyết áp dựa trên bằng chứng tại phòng khám ngoại trú: "
                       "nghiên cứu triển khai đánh giá bằng chuỗi thời gian ngắt quãng"))
    g1 = tk["pi"]["G1"]
    g1.update({
        "design_rationale": vi("Chiến lược triển khai được áp cho toàn phòng khám từ một tháng xác định nên không thể "
                               "phân bổ ngẫu nhiên; dữ liệu thường quy theo tháng có sẵn trước và sau, nên tác động "
                               "của việc triển khai được đánh giá bằng chuỗi thời gian ngắt quãng — so với xu hướng "
                               "trước kéo dài, kiểm soát xu hướng nền; phần đặc thù triển khai báo cáo theo StaRI "
                               "2017, phần thiết kế đánh giá theo STROBE"),
        "background_problem": vi("Phác đồ theo bậc kèm sổ quản lý đã nâng tỷ lệ kiểm soát huyết áp ở hệ thống y tế "
                                 "lớn (PMID 23989679), nhưng tại phòng khám ngoại trú phác đồ chưa được áp dụng đầy "
                                 "đủ: rà soát nội bộ cho thấy nhiều lần khám có huyết áp chưa đạt không được đo lại "
                                 "hay tăng bậc điều trị — khoảng cách giữa bằng chứng và thực hành mà nghiên cứu triển "
                                 "khai nhằm thu hẹp"),
    })
    k = g1["bien_the_thiet_ke"]
    k.update({
        "ma": "implementation",
        "ly_do": ("Chiến lược triển khai áp cho toàn phòng khám từ 01/2024; chuỗi tháng dài trước và sau cho phép tách "
                  "tác động của việc triển khai khỏi xu hướng nền; báo cáo theo StaRI 2017"),
        "khung_trien_khai": ("Khung CFIR (đặc điểm can thiệp, bối cảnh bên trong, cá nhân, quá trình triển khai) định "
                             "hướng chọn chiến lược, RE-AIM định hướng kết cục triển khai; cơ chế kỳ vọng: nhắc việc "
                             "và kiểm toán–phản hồi rút ngắn thời gian tăng bậc điều trị, từ đó tăng tỷ lệ đạt kiểm "
                             "soát"),
        "muc_tieu_trien_khai": ("Sau sáu tháng triển khai, ít nhất 80% lần khám có huyết áp lần đầu chưa đạt được đo "
                                "lại (tiếp nhận) và ít nhất 90% người tăng huyết áp có tên trong sổ quản lý (bao phủ); "
                                "mục tiêu về can thiệp là mục tiêu 1 — thay đổi mức và độ dốc của tỷ lệ kiểm soát "
                                "huyết áp"),
        "chien_luoc_trien_khai": ("Gồm tập huấn bác sĩ và điều dưỡng về phác đồ (2 buổi), nhắc việc trên hồ sơ điện tử "
                                  "khi huyết áp lần đo đầu ≥ 140/90 mmHg, kiểm toán–phản hồi hằng tháng tỷ lệ kiểm "
                                  "soát theo buồng khám và một người hỗ trợ tại chỗ"),
        "can_thiep_bang_chung": ("Phác đồ điều trị theo bậc đặt tại bàn khám, sổ quản lý người tăng huyết áp rà soát "
                                 "hằng tuần và đo lại huyết áp sau 5 phút khi lần đầu chưa đạt — các thành phần của "
                                 "chương trình Kaiser Permanente đã nâng tỷ lệ kiểm soát (PMID 23989679)"),
        "boi_canh_trien_khai": ("Phòng khám ngoại trú một bệnh viện, hồ sơ điện tử từ 2022; rào cản: thiếu điều dưỡng "
                                "giờ cao điểm, thời gian khám ngắn; thuận lợi: lãnh đạo khoa ủng hộ, phác đồ quốc gia "
                                "cùng chiều; thay đổi bối cảnh (nhân lực, phần mềm, hướng dẫn) ghi nhận hằng tháng"),
        "diem_trien_khai": ("Một điểm triển khai: 6 buồng khám, 8 bác sĩ, 6 điều dưỡng, 1 nhân viên công nghệ thông "
                            "tin; quần thể đích của can thiệp là người tăng huyết áp ≥ 18 tuổi có lần khám trong tháng "
                            "(180–320 người mỗi tháng)"),
        "nghien_cuu_long": ("Không có nghiên cứu lồng hay nhóm tuyển cho nhiệm vụ bổ sung; ý kiến nhân viên chỉ ghi "
                            "qua biên bản các buổi kiểm toán–phản hồi thường kỳ"),
        "ket_cuc_trien_khai": ("Tỷ lệ lần khám có thực hiện đo lại khi lần đầu chưa đạt (tiếp nhận phác đồ, mục tiêu "
                               "định trước ≥ 80%) và tỷ lệ người có tên trong sổ quản lý (độ bao phủ, mục tiêu ≥ 90%), "
                               "lấy từ nhật ký hồ sơ điện tử; kết cục sức khoẻ của can thiệp: tỷ lệ người đạt < 140/90 "
                               "mmHg ở lần khám cuối trong tháng — phân tích chính bằng chuỗi thời gian"),
        "danh_gia_qua_trinh": ("Số lượt nhắc việc được hiển thị và được phản hồi, số buổi kiểm toán–phản hồi đã tổ "
                               "chức, tỷ lệ buồng khám nhận phản hồi đúng hạn (chỉ số quá trình từ nhật ký hệ thống); "
                               "mô tả theo tháng"),
        "trung_thanh_thich_ung": ("Mô tả theo tháng chỉ số quá trình (nhắc việc, kiểm toán–phản hồi) đặt cạnh cơ chế "
                                  "kỳ vọng; trung thành: đối chiếu hằng tháng các thành phần cốt lõi (đo lại, rà sổ, "
                                  "phác đồ) với kế hoạch; thích ứng: thay đổi giờ rà soát sổ, mẫu phiếu đo lại theo "
                                  "góp ý nhân viên, ghi trên dòng thời gian dự án — không đổi thành phần cốt lõi, "
                                  "không đổi mốc phân tích"),
        "tac_hai_ngoai_y_muon": ("Hằng tháng: hạ huyết áp có triệu chứng, thời gian chờ khám, tải việc của điều dưỡng; "
                                 "báo cáo cùng kết cục chính"),
        "mo_rong_ben_vung": ("Mở rộng quy mô chiến lược sang các phòng khám khác của bệnh viện và tính bền vững của "
                             "can thiệp sau khi dừng người hỗ trợ tại chỗ; báo cáo nguồn lực và chi phí của chiến lược "
                             "(giờ tập huấn, giờ công kiểm toán–phản hồi) và của can thiệp (giờ công đo lại)")})
    tk["ho_so_tron_vong"] = _ho_so_trien_khai(its["ho_so_tron_vong"])
    return tk


def _ho_so_trien_khai(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của kịch bản nghiên cứu triển khai — sao từ hồ sơ ITS, ghi đè lời trình bày StaRI 2017
    (bàn luận: tóm tắt, điểm mạnh–hạn chế, so sánh 25; hàm ý chính sách–thực hành, khả năng mở rộng, bền vững 26)."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "Triển khai phác đồ kiểm soát tăng huyết áp tại phòng khám ngoại trú"}
    dg = hs["dien_giai"]
    dg["muc_4"] = dg["muc_4"].replace(
        "Điểm mạnh: chuỗi {n} tháng", "Điểm mạnh: chiến lược triển khai xây theo khung CFIR và được đánh giá bằng "
                                      "chuỗi {n} tháng")
    dg["muc_5"] = ("Thay đổi mức quan sát được ({its_muc} điểm %) được đặt cạnh mức kỳ vọng 10 điểm % dùng khi tính số "
                   "điểm thời gian; đọc cùng trung thành với các thành phần cốt lõi và thay đổi bối cảnh (nhân lực "
                   "điều dưỡng, đổi phần mềm hồ sơ). Hàm ý cho chính sách và thực hành: huyết áp tâm thu trung "
                   "bình cũng giảm ngay sau mốc và ước lượng gần như không đổi khi bỏ 6 tháng cuối, nên có căn cứ thử "
                   "mở rộng chiến lược sang các phòng khám khác của bệnh viện; định nghĩa thay thế vẫn dùng trị số "
                   "của lần đo lại nên chưa loại hết sai lệch đo lường; tính bền vững của can thiệp phụ thuộc duy trì "
                   "kiểm toán–phản hồi và nhân lực điều dưỡng; chưa đủ để kết luận về biến cố tim mạch. Nghiên cứu "
                   "tiếp: chuỗi có đối chứng ở phòng khám chưa triển khai và đánh giá chi phí của chiến lược.")
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Triển khai phác đồ kiểm soát tăng huyết áp: nghiên cứu triển khai, chuỗi thời gian ngắt quãng",
        "thiet_ke": ("Nghiên cứu triển khai đánh giá bằng chuỗi thời gian ngắt quãng (hồi cứu, chuỗi tổng hợp theo "
                     "tháng)"),
        "checklist": "StaRI 2017 + STROBE + RECORD (dữ liệu thu thập thường quy)"}
    g10 = {k: v for k, v in hs["dac_ta_G10"].items() if k != "theoretical_framework_not_applicable"}
    g10.update({
        "theoretical_framework": ("Khung CFIR cho chiến lược triển khai; logic: tập huấn, nhắc việc và kiểm toán–phản "
                                  "hồi tăng tiếp nhận phác đồ theo bậc, phác đồ rút ngắn thời gian đạt kiểm soát"),
        "summary": ("Bối cảnh: phác đồ kiểm soát tăng huyết áp có bằng chứng chưa được áp dụng đầy đủ tại phòng khám. "
                    "Mục tiêu: ước lượng thay đổi mức và độ dốc của tỷ lệ kiểm soát hằng tháng sau khi triển khai "
                    "phác đồ bằng chiến lược nhiều thành phần. Phương pháp: nghiên cứu triển khai, chuỗi thời gian "
                    "ngắt quãng 24 + 24 tháng từ hồ sơ điện tử, hồi quy phân đoạn sai số AR(1), REML; báo cáo theo "
                    "StaRI 2017.")})
    hs["dac_ta_G10"] = g10
    # StaRI 2017 mục 18–24 — điều nhóm thực hiện quan sát được sau triển khai: lời khai tác giả G7 theo khoá
    # `bao_cao_tac_gia` của sổ biến thể (bộ giả lập chép trước lượt sinh bản thảo — `_khai_truoc_ban_thao`)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "bien_the_bao_cao": {
        "ket_qua_trien_khai": ("Theo nhật ký hồ sơ điện tử, tỷ lệ lần khám được đo lại khi lần đầu chưa đạt tăng từ "
                               "41% ở tháng đầu sau mốc lên 82% ở tháng thứ sáu và ở mức 80–86% trong các tháng sau "
                               "(mục tiêu định trước ≥ 80%); tỷ lệ người có tên trong sổ quản lý tăng từ 58% lên 92% "
                               "ở tháng thứ sáu và ở mức 90–94% trong các tháng sau (mục tiêu ≥ 90%); kết cục triển "
                               "khai báo cáo tách khỏi kết cục sức khoẻ của can thiệp"),
        "qua_trinh_trung_thanh": ("Nhắc việc hiển thị ở 88% lần khám có huyết áp chưa đạt và kiểm toán–phản hồi được "
                                  "tổ chức ở cả 24 tháng, phù hợp cơ chế kỳ vọng; trung thành: ba thành phần "
                                  "cốt lõi được duy trì đúng kế hoạch; thích ứng: đổi giờ rà sổ và mẫu phiếu đo lại, "
                                  "không đổi thành phần cốt lõi"),
        "boi_canh_tac_hai": ("Thay đổi bối cảnh: hai tháng thiếu một điều dưỡng ở năm thứ hai và đổi phần mềm hồ sơ "
                             "điện tử; tác hại và hệ quả ngoài ý muốn: thời gian chờ khám tăng trong ba tháng đầu rồi "
                             "trở về mức trước, không ghi nhận tăng hạ huyết áp có triệu chứng"),
        "nguon_luc_nhom_nho": ("Nguồn lực của chiến lược gồm giờ tập huấn, giờ công kiểm toán–phản hồi và người hỗ trợ "
                               "tại chỗ; chi phí chính của can thiệp là giờ công điều dưỡng cho việc đo lại; không có "
                               "nhóm tuyển cho nhiệm vụ bổ sung, đặc điểm người tăng huyết áp các tháng sau mốc tương "
                               "tự trước mốc nên chuỗi đại diện cho quần thể đích")}}
    return hs


#: 05/12/2026 — TRƯỚC–SAU GHÉP CẶP không nhóm chứng (M7 bước 3): người tăng huyết áp vào liên tiếp lúc phòng khám bắt
#: đầu chương trình chuẩn hoá kiểm soát tăng huyết áp, đo huyết áp chuẩn hoá lúc vào và sau 6 tháng. Bộ tính G3 McNemar
#: (Connor 1987, PMID 3567305): tỷ lệ cặp CHỈ đạt kiểm soát ở lần sau p₁₀ = 0,25 và CHỈ đạt ở lần trước p₀₁ = 0,10 là
#: GIẢ ĐỊNH (chưa có số liệu tại cơ sở; hiệu ròng 15 điểm % thận trọng so với mức tăng 43,6% → 80,4% sau 8 năm của
#: Kaiser Permanente — Jaffe 2013, PMID 23989679) ⇒ 120 người phân tích được, lực 80,1%; bù 15% mất dấu ⇒ 142.
#: Bộ sinh huyết áp tâm thu: lúc vào ~ N(142; 12), sau = lúc vào + N(−7; 21), kiểm soát = < 140 mmHg — ra đúng các tỷ
#: lệ cặp bất tương hợp giả định ở trên (tương quan hai lần đo ≈ 0,5). Mọi số liệu là MÔ PHỎNG.
TRUOC_SAU = {"n_phan_tich": 120, "bo_cuoc": 0.15, "n_tuyen": 142, "p_chi_sau": 0.25, "p_chi_truoc": 0.10,
             "nen": 142, "sd_nen": 12, "doi": -7, "sd_doi": 21, "nguong": 140, "so_mat_dau": 22}


def _finer_truoc_sau(vi: Callable[[str], str]) -> Dict[str, str]:
    return {"finer_feasible": vi("Đạt — phòng khám nhận khoảng 30 người tăng huyết áp mới mỗi tháng; tuyển 142 người "
                                 "trong 6 tháng"),
            "finer_interesting": vi("Đạt — phòng khám cần biết người bệnh có đạt kiểm soát tốt hơn sau khi vào chương "
                                    "trình"),
            "finer_novel": vi("Đạt — chưa có đánh giá trước–sau đo chuẩn hoá trên cùng người tại phòng khám ngoại trú "
                              "Việt Nam (theo nền bằng chứng G0)"),
            "finer_ethical": vi("Đạt — chỉ đo huyết áp chuẩn hoá hai lần trong chăm sóc thường quy, có phiếu đồng ý"),
            "finer_relevant": vi("Đạt — kết quả dùng để quyết định duy trì chương trình và thiết kế đánh giá có nhóm "
                                 "chứng")}


def _truoc_sau(coh: Dict[str, Any], vi: Callable[[str], str], tt: str) -> Dict[str, Any]:
    """TRƯỚC–SAU GHÉP CẶP không nhóm chứng (05/12/2026 — bác sĩ: «Hoàn thiện các vấn đề còn lại», M7 bước 3: biến thể
    before_after phải có kịch bản trọn vòng trên CI như ITS và bắt chéo).

    Phòng khám ngoại trú bắt đầu chương trình chuẩn hoá kiểm soát tăng huyết áp (sổ quản lý, phác đồ theo bậc, điều
    dưỡng đo lại huyết áp). Người tăng huyết áp vào liên tiếp lúc chương trình bắt đầu — KHÔNG chọn theo huyết áp cực
    đoan (hạn chế hồi quy về trung bình) — được điều dưỡng nghiên cứu đo huyết áp chuẩn hoá lúc vào và sau 6 tháng.
    Kết cục chính: kiểm soát huyết áp tâm thu < 140 mmHg (nhị phân, hiệu tỷ lệ ghép cặp + KTC Newcombe, McNemar); kết
    cục phụ: huyết áp tâm thu (t ghép cặp). Một dòng mỗi người, lần đo trước/sau là hai cột ghép bằng vai trò
    `do_truoc` của ma trận (MT-13). Tiến cứu có phiếu đồng ý ⇒ G2 tuyển người mới, đăng ký trước người đầu tiên. Chủ đề
    mới ⇒ nền G0 riêng (lượt trực tuyến đầu tiên lưu). Mọi số liệu là MÔ PHỎNG."""
    from gia_lap_kich_ban_them import _ky_g2  # noqa: PLC0415

    p = TRUOC_SAU
    ct = _sao(coh, study=f"{tt}THUAN-TAP-TRUOC-SAU", id_test="cohort_truoc_sau", goc="thuan_tap_phoi_nhiem",
              mo_ta="Trước–sau ghép cặp không nhóm chứng (đo huyết áp lúc vào và sau 6 tháng chương trình)",
              topic=("Kiểm soát huyết áp sau 6 tháng tham gia chương trình chuẩn hoá kiểm soát tăng huyết áp so với "
                     "lúc vào chương trình ở người tăng huyết áp ngoại trú: nghiên cứu trước–sau không nhóm chứng"),
              query_en=('("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] '
                        'OR "hypertension program*"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR '
                        'hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab]) '
                        'AND ("before-after"[tiab] OR "pre-post"[tiab] OR "Controlled Before-After Studies"[MeSH] '
                        'OR "uncontrolled before-after"[tiab])'),
              bien_the={"truoc_sau": {
                  "ha_truoc": "ha_tt_truoc", "ha_sau": "ha_tt_sau", "ks_truoc": "kiem_soat_truoc",
                  "ks_sau": "kiem_soat_sau", "theo_doi": "tai_kham_t6", "nen": p["nen"], "sd_nen": p["sd_nen"],
                  "doi": p["doi"], "sd_doi": p["sd_doi"], "nguong": p["nguong"], "khoang": [80, 220],
                  "so_mat_dau": p["so_mat_dau"]}})
    dat = "1, Đạt (< 140 mmHg) | 0, Chưa đạt (≥ 140 mmHg)"
    ct["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã người tham gia", "", "", "", ""),
            ("ngay_vao", "text", "Ngày vào nghiên cứu (đo lần 1)", "", "date_dmy", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 0, Nữ", "", "", ""),
            ("so_thuoc_nen", "text", "Số thuốc hạ huyết áp đang dùng lúc vào", "", "integer", "1", "4"),
            ("ha_tt_truoc", "text", "Huyết áp tâm thu lúc vào (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "80", "220"),
            ("kiem_soat_truoc", "radio", "Kiểm soát huyết áp tâm thu lúc vào", dat, "", "", ""),
            ("tai_kham_t6", "radio", "Đo lại huyết áp ở tháng 6", "1, Có đo lại tháng 6 | 0, Không đo được (mất dấu)",
             "", "", ""),
            # 05/12/2026 (lượt trọn vòng ts3; STROBE 14c, TREND 2004 mục 14): đề cương hẹn «đo lần 2 ở tháng 6 (± 2
            # tuần)» — không ghi ngày đo lần 2 thì không kiểm được cửa sổ đo và không tóm tắt được thời gian theo dõi.
            ("ngay_do_sau", "text", "Ngày đo huyết áp lần 2 (tháng 6)", "", "date_dmy", "", ""),
            ("ha_tt_sau", "text", "Huyết áp tâm thu tháng 6 (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "80", "220"),
            ("kiem_soat_sau", "radio", "Kiểm soát huyết áp tâm thu tháng 6", dat, "", "", "")],
        "meta_bien": {"ha_tt_sau": {"nhanh": "[tai_kham_t6] = '1'"},
                      "kiem_soat_sau": {"nhanh": "[tai_kham_t6] = '1'"},
                      "ngay_do_sau": {"nhanh": "[tai_kham_t6] = '1'"}},
        "ma_tran": [
            ("1", "Kiểm soát huyết áp tâm thu", "ket_cuc_chinh", "kiem_soat_sau", "nhi_phan", "KC1",
             "Đo chuẩn hoá tháng 6: trung bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã hiệu chuẩn; đạt khi "
             "< 140 mmHg (ngưỡng kiểm soát huyết áp tâm thu, cố định trước khi thu dữ liệu)",
             "SAP §4 kết cục chính (lần đo sau)"),
            ("1", "Kiểm soát huyết áp tâm thu", "do_truoc", "kiem_soat_truoc", "nhi_phan", "KC1T",
             "Đo chuẩn hoá lúc vào: cùng máy, cùng quy trình với lần đo tháng 6", "SAP §4 lần đo trước (ghép cặp)"),
            ("1", "Huyết áp tâm thu", "ket_cuc_phu", "ha_tt_sau", "lien_tuc", "KC2",
             "Đo chuẩn hoá tháng 6 (mmHg), giữ dạng liên tục — không phân nhóm",
             "Kết cục phụ — t ghép cặp (lần đo sau)"),
            ("1", "Huyết áp tâm thu", "do_truoc", "ha_tt_truoc", "lien_tuc", "KC2T",
             "Đo chuẩn hoá lúc vào (mmHg)", "Kết cục phụ — lần đo trước (ghép cặp)"),
            ("1", "Tuổi", "mo_ta", "tuoi", "lien_tuc", "MT1", "Phiếu thu thập lúc vào", "Mô tả mẫu"),
            ("1", "Giới", "mo_ta", "gioi", "nhi_phan", "MT2", "Phiếu thu thập lúc vào", "Mô tả mẫu"),
            ("1", "Số thuốc hạ huyết áp lúc vào", "mo_ta", "so_thuoc_nen", "dem", "MT3", "Đơn thuốc lúc vào",
             "Mô tả mẫu"),
            ("1", "Đo lại huyết áp ở tháng 6", "mo_ta", "tai_kham_t6", "nhi_phan", "MT4",
             "Phiếu thu thập tháng 6", "Mô tả mất dấu (TREND)")]}
    g0, g1, g3 = ct["pi"]["G0"], ct["pi"]["G1"], ct["pi"]["G3"]
    ket_cuc = "Kiểm soát huyết áp tâm thu sau 6 tháng"
    do_kc = ("Huyết áp tâm thu < 140 mmHg (trung bình 2 lần đo chuẩn hoá) ở lần đo tháng 6, so với lần đo lúc vào trên "
             "cùng người")
    moc = "Lúc vào chương trình và sau 6 tháng"
    phu = "Huyết áp tâm thu sau 6 tháng so với lúc vào (mmHg) trên cùng người"
    can_thiep = ("Chương trình chuẩn hoá kiểm soát tăng huyết áp: sổ quản lý người tăng huyết áp, phác đồ điều trị "
                 "theo bậc và điều dưỡng đo lại huyết áp khi lần đo đầu chưa đạt")
    g0.update({
        "population": "Người tăng huyết áp từ 18 tuổi điều trị ngoại trú, vào chương trình khi chương trình bắt đầu",
        "intervention": can_thiep, "comparison": "Lần đo lúc vào chương trình của chính người đó (không nhóm chứng)",
        "outcomes": [ket_cuc, phu], "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc,
        "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng bằng tỷ lệ lúc vào trên cùng người",
        "hypothesis_h1": "Tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng khác tỷ lệ lúc vào trên cùng người",
        "expected_direction": "Tỷ lệ kiểm soát sau 6 tháng cao hơn lúc vào (hiệu tỷ lệ dương)",
        "question_type": "therapy",
        **_finer_truoc_sau(vi),
        "novelty_justification": vi("Chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát huyết áp "
                                    "từ 43,6% lên 80,4% (PMID 23989679) nhưng ở hệ thống y tế Hoa Kỳ; chưa có đánh "
                                    "giá đo chuẩn hoá trên cùng người tại phòng khám ngoại trú Việt Nam"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; nghiên cứu "
                                          "trước–sau tiến cứu tại một cơ sở")})
    g1.update({
        "design_rationale": vi("Chương trình áp dụng cho toàn phòng khám cùng lúc nên không có nhóm chứng đồng thời "
                               "trong cơ sở; chưa có chuỗi thường quy đủ dài để làm chuỗi thời gian ngắt quãng. Chọn "
                               "trước–sau ghép cặp: mỗi người là đối chứng của chính mình, đo chuẩn hoá cùng quy trình "
                               "ở hai lần — biết rõ giới hạn về xu hướng nền và sự kiện đồng thời (ROBINS-I)"),
        "objectives": ["Ước lượng thay đổi tỷ lệ kiểm soát huyết áp tâm thu và huyết áp tâm thu trung bình sau 6 tháng "
                       "tham gia chương trình chuẩn hoá kiểm soát tăng huyết áp so với lúc vào chương trình, trên cùng "
                       "người bệnh"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, sau 6 tháng tham gia chương trình chuẩn hoá "
                              "kiểm soát tăng huyết áp, tỷ lệ kiểm soát huyết áp tâm thu có thay đổi so với lúc vào "
                              "chương trình trên cùng người không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "nhị phân"},
        "secondary_outcomes": [phu],
        "population": g0["population"],
        "inclusion_criteria": ["Người từ 18 tuổi có chẩn đoán tăng huyết áp (ICD-10 I10) đang điều trị ngoại trú",
                               "Vào chương trình trong 6 tháng đầu triển khai, đồng ý tham gia"],
        "exclusion_criteria": ["Đang mang thai (tự khai lúc vào chương trình)",
                               "Bệnh nặng dự kiến không tái khám được trong 6 tháng (ung thư giai đoạn cuối, lọc máu "
                               "chu kỳ)"],
        "setting": "Phòng khám ngoại trú bệnh viện",
        "study_period": "Tuyển 2027-04 đến 2027-09; đo lần 2 đến 2028-03; phân tích 2028-04 đến 2028-06",
        "intervention_or_exposure": can_thiep,
        "comparator": "Lần đo lúc vào chương trình của chính người đó",
        "recruitment_strategy": ("Mời liên tiếp mọi người tăng huyết áp đủ tiêu chuẩn vào chương trình trong 6 tháng "
                                 "đầu, không chọn theo trị số huyết áp"),
        "sampling_design": ["khac:chọn mẫu liên tiếp"],
        "data_collection_method": ("Thu mới: điều dưỡng nghiên cứu đo huyết áp chuẩn hoá (trung bình 2 lần đo sau 5 "
                                   "phút nghỉ, máy đo tự động đã hiệu chuẩn) lúc vào và sau 6 tháng, ghi phiếu thu "
                                   "thập"),
        "follow_up_schedule": "Đo lần 2 ở tháng 6 (± 2 tuần); gọi nhắc trước hẹn 1 tuần",
        "stopping_rescue_rules": ("Huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào ⇒ chuyển ngay bác sĩ điều trị; nghiên "
                                  "cứu không chỉ định thuốc"),
        "estimand": {"population": "Người tăng huyết áp vào chương trình khi chương trình bắt đầu",
                     "treatment_condition": "Sau 6 tháng tham gia chương trình so với lúc vào (cùng người)",
                     "variable": ket_cuc,
                     "intercurrent_events_strategy": ("Mất dấu không đo được tháng 6: phân tích ca đủ hai lần đo; mô "
                                                      "tả đặc điểm lúc vào của người mất dấu (TREND)"),
                     "population_summary_measure": "Hiệu tỷ lệ ghép cặp (sau − trước, điểm %) kèm KTC 95% Newcombe"},
        "background_problem": vi("Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp còn thấp; chương trình có sổ quản lý "
                                 "và phác đồ chuẩn hoá đã nâng tỷ lệ kiểm soát ở hệ thống y tế lớn (PMID 23989679)"),
        "evidence_summary": vi("Chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát huyết áp từ "
                               "43,6% (KTC 95%: 39,4–48,6) năm 2001 lên 80,4% (KTC 95%: 75,6–84,4) năm 2009 (PMID "
                               "23989679); đó là đánh giá quan sát theo năm, không có nhóm đối chứng ngẫu nhiên"),
        "knowledge_gap": vi("Thiếu đánh giá đo chuẩn hoá trên cùng người của chương trình kiểm soát tăng huyết áp "
                            "tại phòng khám ngoại trú Việt Nam"),
        "benefit_risk_rationale": vi("Không can thiệp do nghiên cứu chỉ định; người tham gia chỉ được đo huyết áp "
                                     "chuẩn hoá thêm — lợi ích phát hiện huyết áp chưa đạt sớm, nguy cơ tối thiểu"),
        "study_schema_timeline": ("Vào chương trình → đo lần 1 (lúc vào) → chăm sóc theo chương trình 6 tháng → đo "
                                  "lần 2 (tháng 6)"),
        # 05/12/2026 (lượt trọn vòng ts3 — TREND 2004 mục 4/6/9): các yếu tố can thiệp, độ giá trị công cụ, làm mù
        "intervention_dose_adherence": ("Cường độ theo phác đồ của chương trình, không do nghiên cứu chỉ định: tái "
                                        "khám mỗi tháng trong 6 tháng, đo lại huyết áp khi lần đo đầu chưa đạt; điều "
                                        "dưỡng gọi nhắc trước mỗi hẹn để tăng tuân thủ tái khám; ghi số lần khám "
                                        "trong 6 tháng để mô tả mức tham gia"),
        "intervention_provider": ("Điều dưỡng chương trình đo lại huyết áp và cập nhật sổ quản lý; bác sĩ điều trị "
                                  "chỉnh thuốc theo phác đồ theo bậc"),
        "intervention_delivery": "Trực tiếp, từng người, tại mỗi lần tái khám theo lịch của chương trình",
        "intervention_setting": "Phòng khám ngoại trú bệnh viện — cùng nơi tuyển người tham gia",
        "blinding": ("Không làm mù người tham gia và người thực hiện can thiệp vì chương trình áp dụng công khai cho "
                     "toàn phòng khám; điều dưỡng đo lần tháng 6 không xem kết quả lần đo lúc vào"),
        "critical_to_quality": vi("Máy đo tự động đã được kiểm định độ chính xác theo giao thức AAMI/ESH/ISO và hiệu "
                                  "chuẩn trước khi tuyển; cùng máy đo, cùng quy trình đo ở hai lần; điều dưỡng đo "
                                  "không xem kết quả lần trước"),
        "monitoring_plan": vi("Kiểm 10% phiếu thu thập mỗi tháng tuyển; theo dõi tỷ lệ mất dấu"),
        "bias_controls": [
            {"sai_lech": "Nhiễu do xu hướng nền và sự kiện đồng thời (không có nhóm chứng)",
             "bien_phap": "Ghi nhận sự kiện đồng thời; diễn giải hiệu như thay đổi, không phải tác động nhân quả",
             "chieu": "Xu hướng cải thiện chung làm hiệu sau − trước cao hơn tác động thật của chương trình"},
            {"sai_lech": "Hồi quy về trung bình",
             # 05/12/2026 (lượt trọn vòng ts2): «độ nhạy loại…» không có chữ «phân tích độ nhạy» ⇒ thống kê viên không
             # nối được với SAP §9 (DC-SAI-LECH SL-05 «[CẦN §]»)
             "bien_phap": ("Tuyển liên tiếp, không chọn theo huyết áp cực đoan; lần đo là trung bình 2 lần đo; phân "
                           "tích độ nhạy loại người có huyết áp tâm thu lúc vào ≥ 160 mmHg"),
             "chieu": "Người có huyết áp lúc vào cao bất thường tự giảm ở lần sau, phóng đại hiệu"},
            {"sai_lech": "Sai lệch do mất dấu (người không đo được tháng 6)",
             "bien_phap": "Gọi nhắc trước hẹn; mô tả đặc điểm lúc vào của người mất dấu so với người đủ hai lần đo",
             "chieu": "Người kiểm soát kém dễ bỏ tái khám hơn ⇒ hiệu cao hơn thực tế"}],
        # 08/12/2026: lời khai «nhóm nghiên cứu có phân bổ tiến cứu vào can thiệp không» là quyết định THIẾT KẾ ⇒ khoá
        # chuẩn gate_params.G1.interventional (G2 đọc khi lập đăng ký/ICF — trước G8); chương trình do phòng khám
        # triển khai, nghiên cứu chỉ tuyển và đo ⇒ không phải thử nghiệm (ICMJE không bắt buộc đăng ký).
        "interventional": False,
        "bien_the_thiet_ke": {
            "ma": "before_after",
            "ly_do": ("Chương trình triển khai cho toàn phòng khám cùng lúc, không có nhóm chứng đồng thời; đo chuẩn "
                      "hoá trên cùng người trước và sau là thiết kế khả thi nhất trong cơ sở"),
            "ly_do_khong_nhom_chung": ("Mọi người tăng huyết áp của phòng khám đều vào chương trình từ cùng thời điểm "
                                       "— không còn người cùng cơ sở để làm nhóm chứng đồng thời"),
            "do_luong": ("Cùng máy đo tự động đã hiệu chuẩn, cùng quy trình (trung bình 2 lần đo sau 5 phút nghỉ), "
                         "lần đo lúc vào và lần đo tháng 6 cách nhau 6 tháng"),
            "ghep_cap": "Ghép cặp: cùng người được đo hai lần; phân tích ca đủ cả hai lần đo",
            "xu_huong_nen": ("Không có chuỗi trước chương trình để ước lượng xu hướng nền; ghi nhận sự kiện đồng thời "
                             "(đổi hướng dẫn quốc gia, đổi thuốc trong danh mục) và bàn ở phần hạn chế"),
            "hoi_quy_trung_binh": ("Tuyển liên tiếp, không chọn theo huyết áp cực đoan; mỗi lần đo là trung bình 2 lần "
                                   "đo; phân tích độ nhạy loại người có huyết áp tâm thu lúc vào ≥ 160 mmHg"),
            "co_mau": {
                "phuong_phap": "McNemar — Connor 1987: hiệu hai tỷ lệ ghép cặp, kiểm định hai phía",
                "nguon": ("PMID 3567305 (Connor 1987); tỷ lệ cặp bất tương hợp p₁₀ = 0,25 và p₀₁ = 0,10 là giả định — "
                          "chưa có số liệu tại cơ sở; hiệu ròng 15 điểm % thận trọng so với mức tăng 43,6% → 80,4% của "
                          "Jaffe 2013 (PMID 23989679)"),
                "ket_qua": (f"{p['n_phan_tich']} người phân tích được (đủ hai lần đo); lực 80,1%; bù "
                            f"{round(100 * p['bo_cuoc'])}% mất dấu ⇒ tuyển {p['n_tuyen']} người"),
                "tham_so": {"ket_cuc": "nhi_phan", "p_chi_sau": p["p_chi_sau"], "p_chi_truoc": p["p_chi_truoc"],
                            "alpha": 0.05, "luc": 0.80, "ghep_cap": True}}}})
    for k in _TY_LE_HAI_NHOM:
        g3.pop(k, None)
    g3.update({"effect_type": "RR", "effect_size": 1.35, "p0": 0.436,
               "p0_source": ("PMID: 23989679 (Jaffe 2013) — tỷ lệ kiểm soát huyết áp lúc bắt đầu chương trình 43,6% "
                             "(KTC 95%: 39,4–48,6)"),
               "effect_source": ("PMID: 23989679 (Jaffe 2013) — tỷ lệ kiểm soát tăng từ 43,6% lên 80,4% sau chương "
                                 "trình; tăng 15 điểm % (RR ≈ 1,35) sau 6 tháng là giả định thận trọng"),
               "dropout": p["bo_cuoc"],
               "dropout_source": "Giả định 15% không đo được tháng 6 (mất dấu) — chưa có số liệu tại cơ sở",
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính trước–sau ghép cặp — McNemar, Connor 1987)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo bộ tính McNemar (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù 15% mất dấu ⇒ "
                                        f"{p['n_tuyen']} người")})
    ct["ho_so_tron_vong"] = _ho_so_truoc_sau(coh, _ky_g2)
    return ct


def _ho_so_truoc_sau(coh: Dict[str, Any], ky_g2: Callable) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của kịch bản trước–sau ghép cặp — sao từ thuần tập gốc, ghi đè phần khác."""
    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["G2"] = {"protocol_version": "1.0", "icf_version": "1.0",
                "public_title": "Kiểm soát huyết áp trước và sau 6 tháng chương trình chuẩn hoá tăng huyết áp",
                "health_condition": "Tăng huyết áp nguyên phát (ICD-10 I10)", "recruitment_mode": TIEN_CUU,
                "registration_required": True, "registration_registry": "ClinicalTrials.gov"}
    hs["ky_G2"] = ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999977")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Không áp dụng — nghiên cứu không chỉ định can thiệp; huyết áp ≥ 180/110 mmHg ở bất kỳ "
                             "lần đo nào được chuyển ngay bác sĩ điều trị"),
        # «Biến độc lập đưa vào» không còn là ô hỏi: SAP §5 in lời khai «không có mô hình đa biến» của sổ biến thể
        (r"^gia dinh", "Hiệu sau − trước xấp xỉ phân phối chuẩn (biểu đồ tần suất, Q–Q) cho t ghép cặp; McNemar tiệm "
                       "cận cần đủ cặp bất tương hợp (b + c ≥ 10), ít hơn thì đọc mid-p"),
        (r"nhom nho tien dinh", "Không có nhóm nhỏ tiền định — cỡ mẫu tính cho một phép so sánh trong toàn mẫu"),
        (r"^dieu chinh", "Không điều chỉnh — một kết cục chính; huyết áp tâm thu (kết cục phụ) và độ nhạy chỉ diễn "
                         "giải thăm dò"),
        (r"kich ban cu the", "Loại người có huyết áp tâm thu lúc vào ≥ 160 mmHg (hạn chế hồi quy về trung bình)")]
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Kiểm soát huyết áp tâm thu < 140 mmHg: tháng 6 so với lúc vào trên cùng người (hiệu tỷ lệ "
                           "ghép cặp, KTC Newcombe, McNemar)"),
                 "tham_so": {"loai_dac_thu": "truoc_sau", "truoc": "kiem_soat_truoc", "sau": "kiem_soat_sau",
                             "kieu_ket_cuc": "nhi_phan"}},
                {"id": "MT1_ha_tt", "vai": "phu", "sap_muc": "§2",
                 "sap_neo": "Huyết áp tâm thu sau 6 tháng so với lúc vào",
                 "mo_ta": "Huyết áp tâm thu: hiệu trung bình tháng 6 − lúc vào trên cùng người (t ghép cặp)",
                 "tham_so": {"loai_dac_thu": "truoc_sau", "truoc": "ha_tt_truoc", "sau": "ha_tt_sau",
                             "kieu_ket_cuc": "lien_tuc"}},
                # không có độ nhạy «ca đủ so với gán đa trị»: phân tích chính đã là ca đủ ghép cặp và SAP §6 không gán
                # đa trị (BT.sap_g4 «du_lieu_thieu») — một mục như thế chỉ lặp lại phân tích chính
                # ngưỡng 160 (tăng huyết áp độ 2): với nền 142 ± 12 mmHg loại ≈ 7% người — 180 gần như không loại ai
                {"id": "DN_vao_duoi_160", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Loại người có huyết áp tâm thu lúc vào ≥ 160 mmHg",
                 "mo_ta": "Loại người có huyết áp tâm thu lúc vào ≥ 160 mmHg (hồi quy về trung bình)", "ke_thua": True,
                 "tham_so": {"loc": "ha_tt_truoc < 160"}}]
    hs["dien_giai"] = {
        "bang": [_dong("Kiểm soát huyết áp tâm thu < 140 mmHg", "Hiệu tỷ lệ ghép cặp (tháng 6 − lúc vào), điểm %",
                       "ts_hieu_ty_le", "G6", "Thay đổi tỷ lệ kiểm soát trên cùng người; chưa tách được xu hướng nền"),
                 _dong("Huyết áp tâm thu", "Hiệu trung bình (tháng 6 − lúc vào), mmHg", "ts_hieu_tb", "G6_MT1_ha_tt",
                       "Âm là huyết áp giảm; đọc cùng tỷ lệ kiểm soát"),
                 _dong("Độ nhạy: loại huyết áp lúc vào ≥ 160 mmHg", "Hiệu tỷ lệ ghép cặp, điểm %", "ts_hieu_ty_le",
                       "G6_DN_vao_duoi_160", "Hiệu khi bỏ người có trị số lúc vào cực đoan (hồi quy về trung bình)")],
        "muc_2": ("Trên {n} người đủ hai lần đo, tỷ lệ kiểm soát huyết áp tâm thu thay đổi {ts_hieu_ty_le} điểm % "
                  "sau 6 tháng so với lúc vào (KTC 95% {ts_hieu_ty_le_duoi} đến {ts_hieu_ty_le_tren}; p = "
                  "{ts_hieu_ty_le_p}); huyết áp tâm thu trung bình thay đổi {ts_hieu_tb} mmHg (KTC 95% "
                  "{ts_hieu_tb_duoi} đến {ts_hieu_tb_tren}). Đây là thay đổi trên cùng người, không phải tác động "
                  "nhân quả của chương trình: không có nhóm chứng nên xu hướng nền và sự kiện đồng thời chưa được "
                  "tách. Về ý nghĩa lâm sàng: cứ 100 người được theo dõi thì có thêm khoảng {ts_hieu_ty_le} người đạt "
                  "huyết áp tâm thu < 140 mmHg ở tháng 6 so với lúc vào; đề cương chưa khai trước ngưỡng thay đổi có ý "
                  "nghĩa lâm sàng có nguồn nên không kết luận mức thay đổi là đủ lớn. Mức thay đổi cần đặt cạnh mức "
                  "tăng 43,6% → 80,4% sau 8 năm của chương trình Kaiser Permanente (PMID 23989679)."),
        "muc_3": ("Chương trình của Jaffe và cộng sự (2013) ở Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát "
                  "huyết áp từ 43,6% lên 80,4% trong 2001–2009 (PMID 23989679). Nghiên cứu đó mô tả xu hướng theo năm "
                  "của một hệ thống y tế lớn, còn ở đây là hai lần đo chuẩn hoá trên cùng người sau 6 tháng, nên chỉ "
                  "đối chiếu được chiều và độ lớn tương đối."),
        "muc_4": ("Điểm mạnh: tiến cứu, đo chuẩn hoá cùng quy trình ở hai lần, tuyển liên tiếp. Hạn chế: không có "
                  "nhóm chứng nên không tách được xu hướng nền và sự kiện đồng thời; hồi quy về trung bình có thể "
                  "phóng đại hiệu dù đã tuyển liên tiếp và đo trung bình 2 lần; người mất dấu có thể kiểm soát kém "
                  "hơn nên hiệu trên ca đủ hai lần đo có thể cao hơn thực tế; hiệu ứng Hawthorne khi người bệnh biết "
                  "được đo lại; kết quả chỉ khái quát cho phòng khám có cách tổ chức tương tự."),
        "muc_5": ("Hàm ý cho thực hành: thay đổi vững ở độ nhạy là tín hiệu để duy trì chương trình, nhưng chưa đủ để "
                  "quy thay đổi cho chương trình. Hướng tiếp: đánh giá có nhóm chứng (phòng khám chưa triển "
                  "khai) hoặc chuỗi thời gian ngắt quãng khi đủ dữ liệu thường quy.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trên {n} người đủ hai lần đo, tỷ lệ kiểm soát huyết áp tâm thu thay đổi "
                                            "{ts_hieu_ty_le} điểm % sau 6 tháng so với lúc vào (KTC 95% "
                                            "{ts_hieu_ty_le_duoi} đến {ts_hieu_ty_le_tren}); huyết áp tâm thu trung "
                                            "bình thay đổi {ts_hieu_tb} mmHg."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp ngoại trú, tỷ lệ kiểm soát huyết áp tâm thu "
                                            "thay đổi {ts_hieu_ty_le} điểm % sau 6 tháng tham gia chương trình chuẩn "
                                            "hoá so với lúc vào; thiết kế không nhóm chứng nên đây là thay đổi, chưa "
                                            "phải tác động nhân quả."),
        r"khong chua ket cuc phu": ("Huyết áp tâm thu (kết cục phụ) được phân tích bằng t ghép cặp trên cùng người "
                                    "(SAP §2)"),
        r"khong chay gan da tri": ("Phân tích ca đủ hai lần đo theo SAP §4; người mất dấu không gán đa trị, đặc điểm "
                                   "lúc vào của họ được mô tả riêng (khớp SAP §6)"),
        r"giai thich sinh hoc": ("Cơ chế giả định là phác đồ theo bậc rút ngắn thời gian tăng liều và điều dưỡng đo "
                                 "lại giảm phân loại sai do tăng huyết áp áo choàng trắng; nghiên cứu này không đánh "
                                 "giá cơ chế"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với chương trình Kaiser Permanente "
                                              "(Jaffe 2013, PMID 23989679)"),
        r"mesh terms": "Hypertension; Quality Improvement; Controlled Before-After Studies; Blood Pressure",
        # 06/12/2026 (TREND 2004 mục 20, 22): ba ô diễn giải bộ sinh G7 để trống cho tác giả — nhóm tác giả viết
        r"dien giai xet ky vong dinh truoc": (
            "Kết quả bác bỏ giả thuyết không (tỷ lệ kiểm soát lúc vào và ở tháng 6 bằng nhau): tỷ lệ tăng "
            "{ts_hieu_ty_le} điểm % (KTC 95% {ts_hieu_ty_le_duoi} đến {ts_hieu_ty_le_tren}), cùng chiều với huyết áp "
            "tâm thu trung bình giảm. Khoảng tin cậy rộng phản ánh cỡ mẫu {n} cặp; chỉ có một kết cục chính nên kết "
            "luận chính không chịu vấn đề so sánh bội, kết cục phụ và phân tích độ nhạy chỉ bổ trợ. Độ lớn thay đổi "
            "có thể bị phóng đại bởi hồi quy về trung bình, xu hướng nền và mất dấu (xem Hạn chế)"),
        r"thanh cong, rao can va muc trung thanh": (
            "Chương trình được triển khai như thiết kế trong suốt 6 tháng: sổ quản lý được cập nhật ở các lần tái "
            "khám và phác đồ theo bậc được dùng làm chuẩn kê đơn; rào cản chính là người bệnh đi làm khó tái khám "
            "đúng tháng và có tháng thiếu thuốc bậc 3 trong danh mục bảo hiểm. Mức trung thành không được đo định "
            "lượng (không có bảng kiểm thực hiện từng lần khám) — một hạn chế khi diễn giải"),
        r"boi canh chung cu va ly thuyet hien hanh": (
            "Thay đổi cùng chiều với tổng quan hệ thống về chiến lược cải tiến chất lượng cho tăng huyết áp [2] và "
            "với chương trình dài hạn của Kaiser Permanente (PMID 23989679). Chương trình không dựa trên một lý "
            "thuyết hành vi; theo logic chương trình, phác đồ theo bậc và đo lại nhắm vào quán tính điều trị (không "
            "tăng liều khi chưa đạt đích) — kết quả phù hợp với logic đó nhưng thiết kế không kiểm định được cơ chế")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Kiểm soát huyết áp trước và sau 6 tháng chương trình chuẩn hoá: nghiên cứu trước–sau",
        "thiet_ke": "Trước–sau ghép cặp không nhóm chứng (tiến cứu, đo hai lần trên cùng người)",
        "ly_do": ("Phân tích ghép cặp theo SAP đã khoá; tỷ lệ kiểm soát thay đổi {ts_hieu_ty_le} điểm % (KTC 95% "
                  "{ts_hieu_ty_le_duoi} đến {ts_hieu_ty_le_tren}). Cần bàn rõ hơn giới hạn không nhóm chứng và mất "
                  "dấu."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — mất dấu", "Báo số người mất dấu và đặc điểm lúc vào của họ (TREND mục 16)"),
                      ("Kết quả — bảng ghép cặp", "Thêm bảng 2 × 2 cặp (đạt/chưa đạt lúc vào × tháng 6)")],
        "cau_hoi": ["Có sự kiện nào trong 6 tháng (đổi hướng dẫn, đổi thuốc) có thể giải thích thay đổi không?",
                    "Người mất dấu khác người đủ hai lần đo ra sao về huyết áp lúc vào?"],
        "checklist": "TREND (nghiên cứu can thiệp không ngẫu nhiên)", "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": "mục 16 (số phân tích mỗi nhóm, người mất dấu), mục 20 (diễn giải theo nguồn sai lệch)"}
    # 08/12/2026 (khoá hệ G8): trước–sau là biến thể ICMJE «PI phải khai» (bien_the_thiet_ke.BIEN_THE_CAN_KHAI_ICMJE).
    # Chương trình do PHÒNG KHÁM triển khai cho mọi người tăng huyết áp, nghiên cứu chỉ tuyển và đo (tra_loi_G4 «nghiên
    # cứu không chỉ định can thiệp») ⇒ PI khai không phải thử nghiệm; đăng ký NCT là tự nguyện (ICMJE khuyến khích).
    hs["tham_so_G8"] = {**hs["tham_so_G8"],
                        "primary_outcome": "Kiểm soát huyết áp tâm thu sau 6 tháng so với lúc vào (kiem_soat_sau)",
                        "interventional": False}
    hs["dac_ta_G10"] = {
        **{k: v for k, v in hs["dac_ta_G10"].items()
           if k not in ("routine_code_validation", "routine_database_access")},
        "bias_risks": ("Không có nhóm chứng (xu hướng nền, sự kiện đồng thời); hồi quy về trung bình; mất dấu; hiệu "
                       "ứng Hawthorne"),
        # 05/12/2026: cùng ngưỡng độ nhạy 160 mmHg với G1/SAP §9 (bản cũ còn 180 sau khi đổi ngưỡng)
        "bias_controls": ("Tuyển liên tiếp, đo chuẩn hoá trung bình 2 lần, cùng quy trình hai lần đo; phân tích độ "
                          "nhạy loại huyết áp tâm thu lúc vào ≥ 160 mmHg; mô tả người mất dấu"),
        "timeline": "18 tháng: chuẩn bị và đạo đức 3 tháng; tuyển 6 tháng; đo lần 2 đến tháng 12; phân tích và viết 6 "
                    "tháng",
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, quản lý dữ liệu, 2 điều dưỡng nghiên cứu",
        "budget": "Kinh phí đơn vị cấp cho đo huyết áp chuẩn hoá, gọi nhắc tái khám và phân tích",
        "literature_review": ("Chương trình Kaiser Permanente (Jaffe 2013, PMID 23989679) nâng tỷ lệ kiểm soát từ "
                              "43,6% lên 80,4%; chưa có đánh giá đo chuẩn hoá trên cùng người tại Việt Nam"),
        "theoretical_framework_not_applicable": ("Đánh giá chương trình cải tiến chất lượng — không dựa trên khung lý "
                                                 "thuyết hành vi; logic chương trình mô tả bằng sơ đồ thành phần"),
        "literature_consensus": ("Chương trình có sổ quản lý và phác đồ chuẩn hoá đi kèm tỷ lệ kiểm soát huyết áp tăng "
                                 "(Jaffe 2013, PMID 23989679); chứng cứ đó là đánh giá quan sát, không có nhóm đối "
                                 "chứng ngẫu nhiên"),
        "literature_disagreements": "Độ lớn khác nhau theo hệ thống y tế, thành phần chương trình và cách đo huyết áp",
        "summary": ("Bối cảnh: tỷ lệ kiểm soát huyết áp ở người tăng huyết áp còn thấp. Mục tiêu: ước lượng thay đổi "
                    "tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng chương trình chuẩn hoá so với lúc vào. Phương pháp: "
                    "trước–sau ghép cặp tiến cứu, đo chuẩn hoá hai lần trên cùng người, hiệu tỷ lệ ghép cặp kèm KTC "
                    "Newcombe và kiểm định McNemar."),
        "pilot": "Thử quy trình đo chuẩn hoá và phiếu thu thập trên 10 người ngoài mẫu; chỉnh phiếu trước khi tuyển",
        # TREND 2004 mục 19: kế hoạch ghi nhận biến cố bất lợi (05/12/2026, lượt trọn vòng ts3)
        "safety_plan": ("Không can thiệp do nghiên cứu; huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào được chuyển ngay "
                        "bác sĩ điều trị; biến cố bất lợi nghiêm trọng trong 6 tháng (nhập viện, ngất, té ngã có chấn "
                        "thương) ghi vào sổ biến cố của nghiên cứu — tách khỏi bộ dữ liệu phân tích —, báo cáo Hội "
                        "đồng Đạo đức theo quy trình đơn vị và tổng hợp số người trong báo cáo kết quả; sự cố bảo mật "
                        "dữ liệu báo cáo theo quy trình đơn vị"),
        "limitations": "Một cơ sở; không có nhóm chứng; chỉ hai lần đo; mất dấu có thể không ngẫu nhiên"}
    # 06/12/2026 (CI #534 — TREND 2004 mục 19 ở bản thảo): đề cương chỉ có KẾ HOẠCH an toàn (`safety_plan`); số biến cố
    # thật là lời khai tác giả tổng hợp từ sổ biến cố sau khi triển khai (`gate_params.G7.adverse_events_actual`), khớp
    # các loại biến cố kế hoạch an toàn nêu (nhập viện, ngất, té ngã có chấn thương; chuyển khi ≥ 180/110 mmHg)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "adverse_events_actual": (
        "Trong 6 tháng, sổ biến cố của nghiên cứu ghi nhận 3 người nhập viện (2 vì bệnh tim mạch, 1 vì viêm phổi) và "
        "1 người ngất khi đứng dậy, không người nào té ngã có chấn thương; 5 người có huyết áp ≥ 180/110 mmHg ở ít "
        "nhất một lần đo được chuyển ngay bác sĩ điều trị; bác sĩ điều trị không đánh giá biến cố nào là do chương "
        "trình")}
    return hs


BAN_THUC_NGHIEM = {"p0": 0.48, "rr": 1.25, "bo_cuoc": 0.10, "nen": 150, "sd_nen": 12, "lech_nen": 4,
                   "nguong": 140, "he_so_nen": 0.04, "so_tuan": 26}


def _finer_ban_thuc_nghiem(vi: Callable[[str], str]) -> Dict[str, str]:
    return {"finer_feasible": vi("Đạt — phòng khám nhận khoảng 40 người tăng huyết áp chưa kiểm soát mỗi tuần; tuyển "
                                 "đủ cỡ mẫu trong 26 tuần"),
            "finer_interesting": vi("Đạt — phòng khám cần biết chương trình có làm tăng tỷ lệ kiểm soát so với chăm "
                                    "sóc thường quy trước khi mở rộng"),
            "finer_novel": vi("Đạt — chưa có đánh giá có nhóm chứng đồng thời của chương trình kiểm soát tăng huyết "
                              "áp tại phòng khám ngoại trú Việt Nam (theo nền bằng chứng G0)"),
            "finer_ethical": vi("Đạt — nhóm chứng nhận chăm sóc thường quy đầy đủ; chỉ đo huyết áp chuẩn hoá thêm, có "
                                "phiếu đồng ý"),
            "finer_relevant": vi("Đạt — kết quả dùng để quyết định mở rộng chương trình cho toàn phòng khám")}


def _ban_thuc_nghiem(coh: Dict[str, Any], vi: Callable[[str], str], tt: str) -> Dict[str, Any]:
    """CAN THIỆP CÓ NHÓM CHỨNG KHÔNG NGẪU NHIÊN (quasi-experimental, 06/12/2026 — bác sĩ: «Hoàn thiện các vấn đề còn
    lại», M7: biến thể quasi_experimental phải có kịch bản trọn vòng trên CI như ITS, bắt chéo và trước–sau; TREND 2004
    mới kiểm chứng trên đề cương MỘT nhóm — `tieu_chi_chuan_de_cuong.CHUAN_CHUA_CO_VAN_BAN` đòi văn bản CÓ nhóm chứng).

    Phòng khám ngoại trú thí điểm chương trình chuẩn hoá kiểm soát tăng huyết áp (sổ quản lý, phác đồ theo bậc, điều
    dưỡng đo lại huyết áp). Chương trình chỉ đủ nhân lực một nửa thời gian ⇒ PHÂN NHÓM XEN KẼ THEO TUẦN LỊCH: người tăng
    huyết áp chưa kiểm soát đến khám trong tuần lẻ vào chương trình, tuần chẵn nhận chăm sóc thường quy (nhóm chứng ĐỒNG
    THỜI, cùng cơ sở). Phân nhóm đoán trước được ⇒ nguy cơ chọn người có chủ đích lúc mời tham gia (ROBINS-I miền 1);
    bộ sinh mô phỏng đúng điều đó: huyết áp lúc vào của nhóm chương trình cao hơn `lech_nen` mmHg, và huyết áp lúc vào
    tiên lượng kiểm soát ⇒ so sánh thô lệch, mô hình hiệu chỉnh nhiễu (Poisson sai số robust, RR hiệu chỉnh) là
    phân tích chính. Kết cục chính: kiểm soát huyết áp tâm thu < 140 mmHg ở tháng 6; kết cục phụ: huyết áp tâm thu
    tháng 6 (hồi quy tuyến tính hiệu chỉnh). Tiến cứu có phiếu đồng ý ⇒ G2 tuyển người mới, đăng ký trước người đầu
    tiên. Chủ đề mới ⇒ nền G0 riêng (lượt trực tuyến đầu tiên lưu). Mọi số liệu là MÔ PHỎNG."""
    p = BAN_THUC_NGHIEM
    ct = _sao(coh, study=f"{tt}THUAN-TAP-BAN-THUC-NGHIEM", id_test="cohort_quasi", goc="thuan_tap_phoi_nhiem",
              mo_ta=("Can thiệp có nhóm chứng đồng thời không ngẫu nhiên (phân nhóm xen kẽ theo tuần lịch, hiệu chỉnh "
                     "nhiễu)"),
              topic=("Chương trình chuẩn hoá kiểm soát tăng huyết áp so với chăm sóc thường quy lên tỷ lệ kiểm soát "
                     "huyết áp sau 6 tháng ở người tăng huyết áp ngoại trú: nghiên cứu can thiệp có nhóm chứng không "
                     "ngẫu nhiên"),
              query_en=('("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] '
                        'OR "hypertension program*"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR '
                        'hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab]) '
                        'AND ("Non-Randomized Controlled Trials as Topic"[MeSH] OR "quasi-experimental"[tiab] OR '
                        '"non-randomized"[tiab] OR "nonrandomized"[tiab] OR "controlled before-after"[tiab])'),
              bien_the={"ban_thuc_nghiem": {
                  "nhom": "nhom_ct", "tuan": "tuan_vao", "ngay": "ngay_vao", "ha_vao": "ha_tt_vao",
                  "theo_doi": "tai_kham_t6", "ha_sau": "ha_tt_t6", "ks_sau": "kiem_soat_t6", "nen": p["nen"],
                  "sd_nen": p["sd_nen"], "lech_nen": p["lech_nen"], "p0": p["p0"], "rr": p["rr"],
                  "he_so_nen": p["he_so_nen"], "nguong": p["nguong"], "khoang": [80, 220],
                  "bo_cuoc": p["bo_cuoc"], "so_tuan": p["so_tuan"]}})
    dat = "1, Đạt (< 140 mmHg) | 0, Chưa đạt (≥ 140 mmHg)"
    ct["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã người tham gia", "", "", "", ""),
            ("ngay_vao", "text", "Ngày vào nghiên cứu (đo lần 1)", "", "date_dmy", "", ""),
            ("tuan_vao", "text", "Tuần lịch vào nghiên cứu (1–26; tuần lẻ = chương trình)", "", "integer", "1", "26"),
            ("nhom_ct", "radio", "Nhóm theo tuần vào (PHÂN NHÓM KHÔNG NGẪU NHIÊN)",
             "1, Chương trình chuẩn hoá | 0, Chăm sóc thường quy", "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 0, Nữ", "", "", ""),
            ("so_thuoc_nen", "text", "Số thuốc hạ huyết áp đang dùng lúc vào", "", "integer", "1", "4"),
            ("dtd", "yesno", "Đái tháo đường týp 2 (chẩn đoán trong hồ sơ)", "", "", "", ""),
            ("ha_tt_vao", "text", "Huyết áp tâm thu lúc vào (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "80", "220"),
            ("tai_kham_t6", "radio", "Đo lại huyết áp ở tháng 6", "1, Có đo lại tháng 6 | 0, Không đo được (mất dấu)",
             "", "", ""),
            ("ha_tt_t6", "text", "Huyết áp tâm thu tháng 6 (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "80", "220"),
            ("kiem_soat_t6", "radio", "Kiểm soát huyết áp tâm thu tháng 6 (KẾT CỤC CHÍNH)", dat, "", "", "")],
        "meta_bien": {"ha_tt_t6": {"nhanh": "[tai_kham_t6] = '1'"},
                      "kiem_soat_t6": {"nhanh": "[tai_kham_t6] = '1'"}},
        "ma_tran": [
            ("1", "Kiểm soát huyết áp tâm thu tháng 6", "ket_cuc_chinh", "kiem_soat_t6", "nhi_phan", "KC1",
             "Đo chuẩn hoá tháng 6: trung bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã hiệu chuẩn; đạt khi "
             "< 140 mmHg (ngưỡng cố định trước khi thu dữ liệu)", "SAP §4 kết cục chính"),
            ("1", "Huyết áp tâm thu tháng 6", "ket_cuc_phu", "ha_tt_t6", "lien_tuc", "KC2",
             "Đo chuẩn hoá tháng 6 (mmHg), giữ dạng liên tục — không phân nhóm",
             "Kết cục phụ — hồi quy tuyến tính hiệu chỉnh biến nhiễu"),
            ("1", "Chương trình chuẩn hoá kiểm soát tăng huyết áp", "phoi_nhiem", "nhom_ct", "nhi_phan", "PN1",
             "Phân nhóm theo tuần lịch vào nghiên cứu (tuần lẻ = chương trình) — không ngẫu nhiên",
             "SAP §4 nhóm so sánh"),
            ("1", "Huyết áp tâm thu lúc vào", "hiep_bien", "ha_tt_vao", "lien_tuc", "HB1",
             "Đo chuẩn hoá lúc vào: cùng máy, cùng quy trình với lần đo tháng 6", "SAP §5 biến nhiễu (DAG)"),
            ("1", "Tuổi", "hiep_bien", "tuoi", "lien_tuc", "HB2", "Phiếu thu thập lúc vào", "SAP §5 biến nhiễu (DAG)"),
            ("1", "Giới", "hiep_bien", "gioi", "nhi_phan", "HB3", "Phiếu thu thập lúc vào", "SAP §5 biến nhiễu (DAG)"),
            ("1", "Số thuốc hạ huyết áp lúc vào", "hiep_bien", "so_thuoc_nen", "dem", "HB4", "Đơn thuốc lúc vào",
             "SAP §5 biến nhiễu (DAG)"),
            ("1", "Đái tháo đường týp 2", "hiep_bien", "dtd", "nhi_phan", "HB5", "Hồ sơ bệnh án (ICD-10 E11)",
             "SAP §5 biến nhiễu (DAG)"),
            ("1", "Đo lại huyết áp ở tháng 6", "mo_ta", "tai_kham_t6", "nhi_phan", "MT1",
             "Phiếu thu thập tháng 6", "Mô tả mất dấu theo nhóm (TREND)")]}
    g0, g1, g3 = ct["pi"]["G0"], ct["pi"]["G1"], ct["pi"]["G3"]
    ket_cuc = "Kiểm soát huyết áp tâm thu sau 6 tháng"
    do_kc = "Huyết áp tâm thu < 140 mmHg (trung bình 2 lần đo chuẩn hoá) ở lần đo tháng 6"
    moc = "Tháng 6 sau khi vào nghiên cứu"
    phu = "Huyết áp tâm thu tháng 6 (mmHg), so sánh hai nhóm có hiệu chỉnh biến nhiễu"
    can_thiep = ("Chương trình chuẩn hoá kiểm soát tăng huyết áp: sổ quản lý người tăng huyết áp, phác đồ điều trị "
                 "theo bậc và điều dưỡng đo lại huyết áp khi lần đo đầu chưa đạt")
    g0.update({
        "population": "Người tăng huyết áp từ 18 tuổi chưa kiểm soát, điều trị ngoại trú",
        "intervention": can_thiep,
        "comparison": "Chăm sóc thường quy đồng thời tại cùng phòng khám (nhóm chứng không ngẫu nhiên)",
        "outcomes": [ket_cuc, phu], "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc,
        "primary_outcome_timepoint": moc,
        "hypothesis_h0": ("Tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng ở nhóm chương trình bằng nhóm chăm sóc "
                          "thường quy"),
        "hypothesis_h1": ("Tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng ở nhóm chương trình khác nhóm chăm sóc "
                          "thường quy"),
        "expected_direction": "Nhóm chương trình có tỷ lệ kiểm soát cao hơn",
        "test_type": "superiority", "question_type": "therapy",
        **_finer_ban_thuc_nghiem(vi),
        "novelty_justification": vi("Thử nghiệm ngẫu nhiên TEXT4BP ở Nepal cho thấy can thiệp hỗ trợ nâng tỷ lệ đạt "
                                    "đích huyết áp sau 3 tháng (70% so với 48%; PMID 35342691) nhưng là can thiệp tin "
                                    "nhắn ở bệnh viện tuyến cuối; chưa có đánh giá có nhóm chứng đồng thời của chương "
                                    "trình chuẩn hoá tại phòng khám ngoại trú Việt Nam"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; nghiên cứu "
                                          "can thiệp không ngẫu nhiên tiến cứu tại một cơ sở")})
    g1.update({
        "design_rationale": vi("Chương trình chỉ đủ nhân lực một nửa thời gian nên phòng khám áp dụng xen kẽ theo tuần "
                               "lịch; ban giám đốc không chấp nhận phân bổ ngẫu nhiên từng người vì làm xáo trộn lịch "
                               "điều dưỡng. Chọn can thiệp có nhóm chứng đồng thời không ngẫu nhiên: nhóm chứng cùng "
                               "cơ sở, cùng giai đoạn, cùng quy trình đo — biết rõ giới hạn nhiễu do phân nhóm không "
                               "ngẫu nhiên (ROBINS-I)"),
        "objectives": ["So sánh tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng giữa người tăng huyết áp vào chương trình "
                       "chuẩn hoá kiểm soát tăng huyết áp và người nhận chăm sóc thường quy đồng thời, có hiệu chỉnh "
                       "biến nhiễu"],
        "research_question": ("Ở người tăng huyết áp chưa kiểm soát điều trị ngoại trú, chương trình chuẩn hoá kiểm "
                              "soát tăng huyết áp có làm tăng tỷ lệ kiểm soát huyết áp tâm thu sau 6 tháng so với "
                              "chăm sóc thường quy không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "nhị phân"},
        "secondary_outcomes": [phu],
        "population": g0["population"],
        "inclusion_criteria": ["Người từ 18 tuổi có chẩn đoán tăng huyết áp (ICD-10 I10) đang điều trị ngoại trú",
                               "Huyết áp tâm thu lúc vào ≥ 140 mmHg (trung bình 2 lần đo chuẩn hoá)",
                               "Đến khám trong 26 tuần tuyển, đồng ý tham gia"],
        "exclusion_criteria": ["Đang mang thai (tự khai lúc vào)",
                               "Bệnh nặng dự kiến không tái khám được trong 6 tháng (ung thư giai đoạn cuối, lọc máu "
                               "chu kỳ)",
                               "Đã vào nghiên cứu ở tuần trước (mỗi người chỉ vào một lần)"],
        "setting": "Phòng khám ngoại trú bệnh viện",
        "study_period": "Tuyển 2027-04 đến 2027-09; đo tháng 6 đến 2028-03; phân tích 2028-04 đến 2028-06",
        "intervention_or_exposure": can_thiep,
        "comparator": "Chăm sóc thường quy đồng thời tại cùng phòng khám (tuần chẵn)",
        "recruitment_strategy": ("Mời liên tiếp mọi người đủ tiêu chuẩn đến khám trong 26 tuần; nhóm do tuần lịch "
                                 "quyết định (tuần lẻ = chương trình, tuần chẵn = chăm sóc thường quy)"),
        "sampling_design": ["khac:chọn mẫu liên tiếp"],
        "data_collection_method": ("Thu mới: điều dưỡng nghiên cứu đo huyết áp chuẩn hoá (trung bình 2 lần đo sau 5 "
                                   "phút nghỉ, máy đo tự động đã hiệu chuẩn) lúc vào và sau 6 tháng, ghi phiếu thu "
                                   "thập"),
        "follow_up_schedule": "Đo lần 2 ở tháng 6 (± 2 tuần); gọi nhắc trước hẹn 1 tuần ở cả hai nhóm",
        "stopping_rescue_rules": ("Huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào ⇒ chuyển ngay bác sĩ điều trị ở cả hai "
                                  "nhóm; nghiên cứu không chỉ định thuốc"),
        "estimand": {"population": "Người tăng huyết áp chưa kiểm soát đến khám trong giai đoạn tuyển",
                     "treatment_condition": "Chương trình chuẩn hoá so với chăm sóc thường quy",
                     "variable": ket_cuc,
                     "intercurrent_events_strategy": ("Mất dấu không đo được tháng 6: phân tích ca đủ; so sánh đặc "
                                                      "điểm lúc vào của người mất dấu giữa hai nhóm (TREND)"),
                     "population_summary_measure": "Nguy cơ tương đối (RR) hiệu chỉnh biến nhiễu kèm KTC 95%"},
        "background_problem": vi("Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú còn thấp; can "
                                 "thiệp hỗ trợ có cấu trúc đã nâng tỷ lệ đạt đích huyết áp trong thử nghiệm ngẫu nhiên "
                                 "(PMID 35342691)"),
        "evidence_summary": vi("Thử nghiệm ngẫu nhiên TEXT4BP (200 người, Nepal) báo tỷ lệ đạt đích huyết áp sau 3 "
                               "tháng 70% ở nhóm can thiệp so với 48% ở nhóm chăm sóc thường quy (p = 0,006; PMID "
                               "35342691); chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát từ "
                               "43,6% lên 80,4% trong đánh giá quan sát không nhóm chứng (PMID 23989679)"),
        "knowledge_gap": vi("Thiếu đánh giá có nhóm chứng đồng thời của chương trình chuẩn hoá kiểm soát tăng huyết "
                            "áp tại phòng khám ngoại trú Việt Nam"),
        "benefit_risk_rationale": vi("Không can thiệp do nghiên cứu chỉ định thuốc; nhóm chứng nhận chăm sóc thường "
                                     "quy đầy đủ; người tham gia chỉ được đo huyết áp chuẩn hoá thêm — nguy cơ tối "
                                     "thiểu"),
        "study_schema_timeline": ("Đến khám (tuần lẻ ⇒ chương trình; tuần chẵn ⇒ chăm sóc thường quy) → đo lần 1 lúc "
                                  "vào → 6 tháng theo nhóm → đo lần 2 (tháng 6)"),
        # TREND 2004 mục 4: chi tiết can thiệp CỦA TỪNG NHÓM (cả nhóm chứng)
        "intervention_dose_adherence": ("Nhóm chương trình: tái khám mỗi tháng trong 6 tháng, đo lại huyết áp khi lần "
                                        "đo đầu chưa đạt, tăng bậc theo phác đồ; nhóm chứng: tái khám theo hẹn thường "
                                        "quy của bác sĩ điều trị; ghi số lần khám trong 6 tháng ở cả hai nhóm để mô tả "
                                        "mức tham gia"),
        "intervention_provider": ("Nhóm chương trình: điều dưỡng chương trình đo lại huyết áp và cập nhật sổ quản lý, "
                                  "bác sĩ chỉnh thuốc theo phác đồ theo bậc; nhóm chứng: bác sĩ điều trị theo thực "
                                  "hành thường quy"),
        "intervention_delivery": "Trực tiếp, từng người, tại mỗi lần tái khám",
        "intervention_setting": "Phòng khám ngoại trú bệnh viện — cùng nơi cho cả hai nhóm",
        "blinding": ("Không làm mù người tham gia và người thực hiện can thiệp; điều dưỡng đo lần tháng 6 không biết "
                     "nhóm của người được đo (đo ở phòng riêng, phiếu không ghi nhóm)"),
        "critical_to_quality": vi("Máy đo tự động đã được kiểm định độ chính xác theo giao thức AAMI/ESH/ISO và hiệu "
                                  "chuẩn trước khi tuyển; cùng máy đo, cùng quy trình ở hai nhóm; danh sách tuần lịch "
                                  "chốt trước khi tuyển, người mời tham gia ghi mọi người đủ tiêu chuẩn đến khám (kể "
                                  "cả người từ chối) để kiểm chọn người có chủ đích"),
        "monitoring_plan": vi("Kiểm 10% phiếu thu thập mỗi tháng tuyển; so số người được mời và vào nghiên cứu theo "
                              "tuần ở hai nhóm; theo dõi tỷ lệ mất dấu theo nhóm"),
        "bias_controls": [
            {"sai_lech": "Nhiễu do phân nhóm không ngẫu nhiên (chọn người có chủ đích khi biết tuần chương trình)",
             "bien_phap": ("Mời liên tiếp mọi người đủ tiêu chuẩn, ghi sổ mời theo tuần; hiệu chỉnh huyết áp lúc vào, "
                           "tuổi, giới, số thuốc nền và đái tháo đường bằng hồi quy Poisson đa biến theo DAG; phân "
                           "tích độ nhạy so sánh thô không hiệu chỉnh"),
             "chieu": ("Nếu người có huyết áp lúc vào cao được mời vào tuần chương trình nhiều hơn, so sánh thô "
                       "đánh giá thấp tác dụng của chương trình")},
            {"sai_lech": "Lây nhiễm can thiệp sang nhóm chứng (cùng phòng khám, cùng bác sĩ)",
             "bien_phap": ("Sổ quản lý và phác đồ theo bậc chỉ mở cho người của tuần chương trình; ghi số lần "
                           "nhóm chứng được đo lại theo phác đồ"),
             "chieu": "Nhóm chứng nhận một phần chương trình kéo hiệu về phía không"},
            {"sai_lech": "Sai lệch do mất dấu (người không đo được tháng 6)",
             "bien_phap": "Gọi nhắc trước hẹn ở cả hai nhóm; so sánh tỷ lệ mất dấu và đặc điểm lúc vào của người mất "
                          "dấu giữa hai nhóm",
             "chieu": "Mất dấu khác nhau giữa hai nhóm làm lệch hiệu theo chiều chưa biết trước"},
            # 06/12/2026 (lượt trọn vòng 2: K17 RECORD 6.2): biến nhiễu đái tháo đường lấy từ mã ICD-10 E11 của hồ sơ
            # (dữ liệu thu thập thường quy) ⇒ người viết đề cương thật nêu cách tự kiểm định mã
            {"sai_lech": "Phân loại sai đái tháo đường týp 2 khi chỉ dựa vào mã ICD-10 E11 trong hồ sơ",
             "bien_phap": ("Đối chiếu mã ICD-10 E11 trong hồ sơ với đơn thuốc hạ đường huyết và kết quả HbA1c gần "
                           "nhất của mọi người tham gia lúc vào; không khớp thì hỏi lại người bệnh và ghi theo kết quả "
                           "đối chiếu"),
             "chieu": ("Phân loại sai không khác biệt giữa hai nhóm làm hiệu chỉnh theo đái tháo đường chưa đủ, ước "
                       "lượng hiệu chỉnh còn lệch về phía ước lượng thô")}],
        "bien_the_thiet_ke": {
            "ma": "quasi_experimental",
            "ly_do": ("Chương trình chỉ đủ nhân lực một nửa thời gian và không được phân bổ ngẫu nhiên từng người; "
                      "phân nhóm xen kẽ theo tuần lịch tạo nhóm chứng đồng thời cùng cơ sở"),
            "phan_nhom": ("Phân nhóm KHÔNG ngẫu nhiên theo tuần lịch đến khám: tuần lẻ vào chương trình, tuần chẵn "
                          "chăm sóc thường quy; đơn vị phân nhóm là từng người (theo tuần đến khám), đơn vị phân tích "
                          "là từng người; danh sách tuần chốt trước khi tuyển"),
            "nhom_chung": ("Nhóm chứng ĐỒNG THỜI: người đủ tiêu chuẩn đến khám tuần chẵn trong cùng 26 tuần, cùng "
                           "phòng khám, cùng quy trình đo — không dùng nhóm chứng lịch sử"),
            "nhieu": ("Biến nhiễu đo lúc vào chọn theo sơ đồ DAG: huyết áp tâm thu lúc vào, tuổi, giới, số thuốc hạ "
                      "huyết áp đang dùng, đái tháo đường týp 2 — liên quan cả khả năng được mời vào tuần chương trình "
                      "lẫn khả năng kiểm soát huyết áp"),
            "hieu_chinh": ("Hồi quy Poisson sai số robust ước lượng RR hiệu chỉnh theo năm biến nhiễu (giả định: không "
                           "còn nhiễu chưa đo, dạng tuyến tính của biến liên tục, không đa cộng tuyến); phân tích độ "
                           "nhạy so sánh thô không hiệu chỉnh để thấy độ lớn nhiễu")}})
    g3.update({"effect_type": "RR", "effect_size": p["rr"], "p0": p["p0"],
               "p0_source": ("PMID: 35342691 (Bhandari 2022, TEXT4BP) — tỷ lệ đạt đích huyết áp sau 3 tháng ở nhóm "
                             "chăm sóc thường quy 48%"),
               "effect_source": ("PMID: 35342691 (Bhandari 2022, TEXT4BP) — đạt đích 70% so với 48% (RR ≈ 1,46); RR "
                                 "1,25 (48% → 60%) là giả định thận trọng cho chương trình không ngẫu nhiên"),
               "dropout": p["bo_cuoc"],
               "dropout_source": "Giả định 10% không đo được tháng 6 (mất dấu) — chưa có số liệu tại cơ sở",
               "ty_le_nhom": 0.5,
               "ty_le_nhom_source": ("Phân nhóm theo tuần lịch xen kẽ, 13 tuần chương trình và 13 tuần chăm sóc thường "
                                     "quy, nên dự kiến hai nhóm bằng nhau"),
               "alpha": 0.05, "power": 0.8, "hypothesis_type": "superiority",
               "powered_for_outcome": ket_cuc,
               "software": "run_g3_auto.py (so sánh hai tỷ lệ — thuần tập)"})
    ct["ho_so_tron_vong"] = _ho_so_ban_thuc_nghiem(coh)
    return ct


def _ke_hoach_an_toan_chuong_trinh(dung_toan_bo: str) -> Dict[str, str]:
    """Kế hoạch an toàn 5 mục (G2-AUTO-07) do CHỦ NHIỆM khai cho thử nghiệm chương trình chuẩn hoá kiểm soát tăng huyết
    áp (một nhánh, bán thực nghiệm).

    08/12/2026: G2 nay xếp hai thiết kế này là thử nghiệm can thiệp theo ICMJE nên đòi kế hoạch an toàn riêng như RCT.
    Nội dung an toàn là quyết định của chủ nhiệm — giả lập chỉ chép nguyên văn vào tệp (`_dien_ke_hoach_an_toan`).
    Khoá = số mục của `g2_quality_gate.MUC_KE_HOACH_AN_TOAN`; ``dung_toan_bo`` là quy tắc dừng toàn nghiên cứu riêng
    của từng thiết kế."""
    return {
        # 09/12/2026: kể đủ biến cố mà «kết cục an toàn» SAP của hai thiết kế liệt kê (nhập viện, ngất, té ngã có
        # chấn thương) — chốt đối chiếu SAP ↔ kế hoạch an toàn trong test_gia_lap_ke_hoach_an_toan_20261209
        "1": ("Biến cố bất lợi: mọi sự cố sức khoẻ bất lợi từ lúc vào nghiên cứu đến tháng 6, có hay không liên quan "
              "chương trình — kể cả hạ huyết áp có triệu chứng, ngất, té ngã có chấn thương. Biến cố bất lợi nghiêm "
              "trọng: tử vong, đe doạ tính mạng, nhập viện hoặc kéo dài nằm viện, tàn tật. SUSAR không áp dụng — "
              "chương trình dùng thuốc hạ huyết áp đã cấp phép theo phác đồ chuẩn, "
              "không có sản phẩm thử nghiệm. Phân độ nhẹ, vừa, nặng theo mức ảnh hưởng sinh hoạt; đánh giá liên quan "
              "với chương trình (chắc chắn, có thể, không liên quan)."),
        "2": ("Biến cố bất lợi nghiêm trọng: nghiên cứu viên báo chủ nhiệm trong 24 giờ kể từ khi biết; chủ nhiệm báo "
              "Hội đồng Đạo đức theo thời hạn trong quy trình của Hội đồng. Biến cố không nghiêm trọng: tổng hợp hằng "
              "tháng và nêu trong báo cáo định kỳ gửi Hội đồng."),
        "3": ("Từng người: ngừng chương trình khi hạ huyết áp có triệu chứng tái diễn, có biến cố nghiêm trọng liên "
              "quan chương trình hoặc người tham gia xin rút; huyết áp từ 180/110 mmHg trở lên được chuyển ngay bác sĩ "
              "điều trị. Toàn nghiên cứu: " + dung_toan_bo),
        "4": ("Không lập DSMB/DMC: can thiệp tổ chức chăm sóc nguy cơ tối thiểu, dùng thuốc đã cấp phép theo phác đồ "
              "chuẩn, theo dõi 6 tháng. Chủ nhiệm rà sổ biến cố hằng tháng và báo Hội đồng Đạo đức."),
        "5": ("Phiếu biến cố bất lợi của nghiên cứu: ngày xảy ra, mô tả, mức độ, tính nghiêm trọng, liên quan với "
              "chương trình, xử trí, kết cục. Phiếu lưu trong sổ biến cố, tách khỏi bộ dữ liệu phân tích, không ghi "
              "thông tin định danh."),
    }


def _ho_so_ban_thuc_nghiem(coh: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của kịch bản can thiệp có nhóm chứng không ngẫu nhiên — sao từ thuần tập gốc, ghi đè
    phần khác (cùng phương pháp phân tích chính: Poisson sai số robust, RR hiệu chỉnh)."""
    from gia_lap_kich_ban_them import _CC_MI, _ky_g2, _nhom_gioi  # noqa: PLC0415

    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["G2"] = {"protocol_version": "1.0", "icf_version": "1.0",
                "public_title": ("Chương trình chuẩn hoá kiểm soát tăng huyết áp so với chăm sóc thường quy: nghiên "
                                 "cứu can thiệp có nhóm chứng không ngẫu nhiên"),
                "health_condition": "Tăng huyết áp nguyên phát (ICD-10 I10)", "recruitment_mode": TIEN_CUU,
                "registration_required": True, "registration_registry": "ClinicalTrials.gov",
                # 08/12/2026: thử nghiệm không ngẫu nhiên ⇒ G2 hỏi mục đích chính (TRDS 15) và kế hoạch an toàn
                # (G2-AUTO-07) — PI khai
                "primary_purpose": "Health Services Research", "safety_plan_confirmed": True}
    hs["ke_hoach_an_toan"] = _ke_hoach_an_toan_chuong_trinh(
        "dừng khi Hội đồng Đạo đức yêu cầu vì lý do an toàn; không có phân tích giữa kỳ nên không dừng sớm vì "
        "hiệu quả.")
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999976")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Biến cố bất lợi nghiêm trọng trong 6 tháng (nhập viện, ngất, té ngã có chấn thương) ghi "
                             "theo phiếu biến cố ở cả hai nhóm; huyết áp ≥ 180/110 mmHg được chuyển ngay bác sĩ điều "
                             "trị"),
        (r"dag|ly do lam sang", "huyết áp tâm thu lúc vào, tuổi, giới, số thuốc hạ huyết áp đang dùng và đái tháo "
                                "đường liên quan cả khả năng được mời vào tuần chương trình (phân nhóm đoán trước "
                                "được) lẫn kiểm soát huyết áp tháng 6 (gây nhiễu trên DAG); không đưa biến trung gian "
                                "(số lần khám, số thuốc tháng 6)"),
        (r"^gia dinh", "Kiểm dạng tuyến tính của tuổi và huyết áp lúc vào, VIF < 5; không còn nhiễu chưa đo (giả định "
                       "không kiểm được — bàn ở hạn chế)"),
        (r"nhom nho tien dinh", "Giới (nam/nữ) — ghi trước khi xem dữ liệu"),
        (r"^dieu chinh", "Không điều chỉnh — một kết cục chính; huyết áp tâm thu (kết cục phụ), nhóm nhỏ theo giới "
                         "và độ nhạy chỉ diễn giải thăm dò"),
        (r"kich ban cu the", "Mô hình không hiệu chỉnh biến nhiễu (so sánh thô hai nhóm)")]
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Kiểm soát huyết áp tháng 6: chương trình so với chăm sóc thường quy (RR hiệu chỉnh nhiễu)",
                 "tham_so": {"outcome": "kiem_soat_t6", "group": "nhom_ct",
                             "covariates": ["ha_tt_vao", "tuoi", "gioi", "so_thuoc_nen", "dtd"],
                             "hiep_bien_phan_loai": ["gioi"]}},
                {"id": "MT2_ha_tt", "vai": "phu", "sap_muc": "§2", "sap_neo": "Huyết áp tâm thu tháng 6",
                 "mo_ta": ("Huyết áp tâm thu tháng 6: hiệu trung bình chương trình − chăm sóc thường quy (hồi quy "
                           "tuyến tính hiệu chỉnh cùng năm biến nhiễu)"),
                 "tham_so": {"outcome": "ha_tt_t6", "group": "nhom_ct",
                             "covariates": ["ha_tt_vao", "tuoi", "gioi", "so_thuoc_nen", "dtd"],
                             "hiep_bien_phan_loai": ["gioi"]}},
                *_nhom_gioi(1, 0),
                {"id": "DN_tho", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Mô hình không hiệu chỉnh biến nhiễu", "mo_ta": "So sánh thô hai nhóm (không hiệu chỉnh)",
                 "ke_thua": True, "tham_so": {"covariates": None, "hiep_bien_phan_loai": None}},
                # 06/12/2026 (lượt trọn vòng 2: đề cương nộp K11 «vs»): SAP §9 chép dòng «Complete case vs MI» của
                # khuôn thuần tập (đề tài gán đa trị) nhưng G6 không có mục khớp ⇒ đặc tả G6 dựng mục chờ làm tay mang
                # nguyên chữ SAP lên Bảng 5.5 của đề cương — người phân tích khai đủ mọi phân tích độ nhạy của SAP
                _CC_MI]
    hs["dien_giai"] = {
        "bang": [_dong("Kiểm soát huyết áp tâm thu tháng 6", "RR hiệu chỉnh (Poisson, sai số robust)",
                       "pr_hieu_chinh", "G6", "Chương trình so với chăm sóc thường quy sau hiệu chỉnh năm biến nhiễu"),
                 _dong("Kiểm soát huyết áp tâm thu tháng 6", "Hiệu số nguy cơ thô", "hieu_so_nguy_co", "G6",
                       "Số người đạt kiểm soát thêm trên 100 người vào chương trình (chưa hiệu chỉnh)"),
                 _dong("Huyết áp tâm thu tháng 6", "Hiệu trung bình hiệu chỉnh (chương trình − thường quy), mmHg",
                       "md_hieu_chinh", "G6_MT2_ha_tt", "Âm là huyết áp thấp hơn ở nhóm chương trình; đọc cùng tỷ lệ "
                       "kiểm soát"),
                 _dong("Nhóm nhỏ: nữ", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: so sánh thô", "RR không hiệu chỉnh", "pr_hieu_chinh", "G6_DN_tho",
                       "Khác RR hiệu chỉnh cho thấy độ lớn nhiễu do phân nhóm không ngẫu nhiên")],
        "muc_2": ("Sau hiệu chỉnh huyết áp lúc vào, tuổi, giới, số thuốc nền và đái tháo đường, người vào chương trình "
                  "có tỷ lệ kiểm soát huyết áp tâm thu tháng 6 cao hơn nhóm chăm sóc thường quy (RR hiệu chỉnh {rr}; "
                  "KTC 95% {rr_duoi}–{rr_tren}). Về ý nghĩa lâm sàng, hiệu số nguy cơ thô khoảng {rd_phan_tram} điểm "
                  "phần trăm ({pct1}% so với {pct0}%), khoảng tin cậy của hiệu số thô chứa 0 nên không quy ra số "
                  "người cần can thiệp. Huyết áp tâm thu tháng 6 (kết cục phụ) chênh {md_hieu_chinh} mmHg giữa nhóm "
                  "chương trình và nhóm chăm sóc thường quy sau hiệu chỉnh (KTC 95% {md_hieu_chinh_duoi} đến "
                  "{md_hieu_chinh_tren}). Đây là ước lượng của thiết kế không ngẫu nhiên: hiệu chỉnh chỉ loại được "
                  "nhiễu đã đo, nên chưa phải tác động nhân quả chắc chắn của chương trình. Hai trục được báo tách "
                  "riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Thử nghiệm ngẫu nhiên TEXT4BP của Bhandari và cộng sự (2022) báo tỷ lệ đạt đích huyết áp sau 3 "
                  "tháng 70% ở nhóm can thiệp so với 48% ở nhóm chăm sóc thường quy (PMID 35342691). Can thiệp đó là "
                  "tin nhắn ở bệnh viện tuyến cuối và thời điểm đo là 3 tháng, nên chỉ đối chiếu được chiều và độ "
                  "lớn tương đối."),
        "muc_4": ("Điểm mạnh: tiến cứu, nhóm chứng đồng thời cùng cơ sở, đo chuẩn hoá cùng quy trình, người đo tháng "
                  "6 không biết nhóm, mô hình hiệu chỉnh khai trước theo DAG. Hạn chế: phân nhóm theo tuần lịch đoán "
                  "trước được nên có thể còn nhiễu do chọn người khi mời tham gia mà hiệu chỉnh không loại hết (nhiễu "
                  "chưa đo); lây nhiễm can thiệp sang nhóm chứng có thể kéo ước lượng về phía không; mất dấu có thể "
                  "khác giữa hai nhóm; kết quả chỉ khái quát cho phòng khám có cách tổ chức tương tự."),
        "muc_5": ("Hàm ý cho thực hành: kết quả cùng chiều ở mô hình hiệu chỉnh và độ nhạy là tín hiệu ủng hộ mở rộng "
                  "chương trình, nhưng chưa đủ thay cho thử nghiệm ngẫu nhiên. Hướng tiếp: thử nghiệm ngẫu nhiên theo "
                  "cụm phòng khám hoặc bậc thang khi mở rộng chương trình.")}
    # 24/12/2026 (TREND 2004 mục 19): lời khai tác giả tổng hợp từ sổ biến cố, theo từng nhóm và đúng các loại biến cố
    # kế hoạch an toàn nêu; hồ sơ chưa khai nên ô này từng bị mẫu «tac gia» điền tên người
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "adverse_events_actual": (
        "Trong 6 tháng, sổ biến cố ghi nhận 4 người nhập viện ở nhóm chương trình và 5 người ở nhóm chăm sóc thường "
        "quy, 1 người ngất khi đứng dậy ở nhóm chương trình, không người nào té ngã có chấn thương; 6 người (3 người "
        "mỗi nhóm) có huyết áp ≥ 180/110 mmHg ở lần đo tháng 6 được chuyển ngay bác sĩ điều trị; bác sĩ điều trị đánh "
        "giá ca ngất có thể liên quan tăng liều thuốc theo phác đồ")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {n} người được phân tích, nhóm chương trình có tỷ lệ kiểm soát "
                                            "huyết áp tâm thu cao hơn nhóm chăm sóc thường quy: RR hiệu chỉnh {rr} "
                                            "(KTC 95% {rr_duoi}–{rr_tren}); hiệu số nguy cơ thô {rd_phan_tram} điểm "
                                            "phần trăm ({pct1}% so với {pct0}%); huyết áp tâm thu tháng 6 chênh "
                                            "{md_hieu_chinh} mmHg sau hiệu chỉnh (KTC 95% {md_hieu_chinh_duoi} đến "
                                            "{md_hieu_chinh_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp chưa kiểm soát khám ngoại trú, chương trình chuẩn "
                                            "hoá đi kèm tỷ lệ kiểm soát huyết áp tâm thu tháng 6 cao hơn chăm sóc "
                                            "thường quy sau hiệu chỉnh nhiễu; thiết kế không ngẫu nhiên nên còn nhiễu "
                                            "chưa đo."),
        r"khong chua ket cuc phu": ("Huyết áp tâm thu tháng 6 (kết cục phụ) được phân tích bằng hồi quy tuyến tính "
                                    "hiệu chỉnh cùng năm biến nhiễu (SAP §2)"),
        r"khong chay gan da tri": ("Phân tích ca đủ đo tháng 6 theo SAP §4; người mất dấu không gán đa trị, đặc điểm "
                                   "lúc vào của họ được so sánh giữa hai nhóm (khớp SAP §6)"),
        r"giai thich sinh hoc": ("Cơ chế giả định là phác đồ theo bậc rút ngắn thời gian tăng liều và điều dưỡng đo "
                                 "lại giảm phân loại sai do tăng huyết áp áo choàng trắng; nghiên cứu này không đánh "
                                 "giá cơ chế"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với thử nghiệm TEXT4BP (Bhandari "
                                              "2022, PMID 35342691)"),
        r"mesh terms": "Hypertension; Quality Improvement; Non-Randomized Controlled Trials as Topic; Blood Pressure",
        # 06/12/2026 (lượt trọn vòng 3 — TREND 2004 mục 20, 22): ba ô diễn giải bộ sinh G7 để trống cho tác giả — nhóm
        # tác giả viết; dẫn chứng cứ bằng số tài liệu đầu của bản thảo (tổng quan/chương trình cải tiến chất lượng của
        # nền G0), không tự viết số liệu ngoài các ước lượng G6 đã kiểm
        r"dien giai xet ky vong dinh truoc": (
            "Kết quả bác bỏ giả thuyết không (tỷ lệ kiểm soát huyết áp tâm thu tháng 6 bằng nhau ở hai nhóm): RR hiệu "
            "chỉnh {rr} (KTC 95% {rr_duoi}–{rr_tren}), cùng chiều với huyết áp tâm thu tháng 6 thấp hơn ở nhóm chương "
            "trình. Chỉ có một kết cục chính nên kết luận chính không chịu vấn đề so sánh bội; kết cục phụ và phân "
            "tích độ nhạy chỉ bổ trợ. Sai lệch còn lại: nhiễu chưa đo do phân nhóm theo tuần đoán trước được, lây "
            "nhiễm can thiệp sang nhóm chứng (kéo ước lượng về phía không) và mất dấu khác nhau giữa hai nhóm (xem "
            "Hạn chế)"),
        r"thanh cong, rao can va muc trung thanh": (
            "Chương trình được triển khai như thiết kế ở các tuần lẻ trong 26 tuần tuyển: sổ quản lý được cập nhật ở "
            "các lần tái khám và phác đồ theo bậc được dùng làm chuẩn kê đơn ở nhóm chương trình; rào cản chính là "
            "người bệnh đi làm khó tái khám đúng tháng và có tháng thiếu thuốc bậc 3 trong danh mục bảo hiểm. Mức "
            "trung thành không được đo định lượng (không có bảng kiểm thực hiện từng lần khám), và không đo được mức "
            "nhóm chứng tiếp xúc với phác đồ của chương trình — một hạn chế khi diễn giải"),
        r"boi canh chung cu va ly thuyet hien hanh": (
            "Chiều hiệu ứng phù hợp với y văn về chương trình cải tiến chất lượng kiểm soát tăng huyết áp [1]. "
            "Chương trình không dựa trên một lý thuyết hành vi; theo logic chương trình, phác đồ theo bậc và đo lại "
            "nhắm vào quán tính điều trị (không tăng liều khi chưa đạt đích) — kết quả phù hợp với logic đó nhưng "
            "thiết kế không kiểm định được cơ chế")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": ("Chương trình chuẩn hoá kiểm soát tăng huyết áp: nghiên cứu can thiệp có nhóm chứng không ngẫu "
                    "nhiên"),
        "thiet_ke": "Can thiệp có nhóm chứng đồng thời không ngẫu nhiên (phân nhóm xen kẽ theo tuần lịch, tiến cứu)",
        "ly_do": ("Phân tích theo SAP đã khoá; RR hiệu chỉnh {rr} (KTC 95% {rr_duoi}–{rr_tren}) đúng như tệp kết quả. "
                  "Cần bàn rõ hơn nhiễu do phân nhóm đoán trước được và lây nhiễm can thiệp."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — phân nhóm", "Báo số người được mời và số vào nghiên cứu theo tuần ở hai nhóm "
                                                  "(TREND mục 8)"),
                      ("Kết quả — mất dấu", "Báo số người mất dấu và đặc điểm lúc vào theo nhóm (TREND mục 13, 16)")],
        "cau_hoi": ["Số người được mời nhưng từ chối có khác giữa tuần chương trình và tuần chứng không?",
                    "Nhóm chứng có được đo lại huyết áp theo phác đồ của chương trình không (lây nhiễm)?"],
        "checklist": "TREND (nghiên cứu can thiệp không ngẫu nhiên)", "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": "mục 8 (số người được mời theo tuần ở hai nhóm), mục 20 (diễn giải theo nguồn sai lệch)"}
    hs["tham_so_G8"] = {**hs["tham_so_G8"],
                        "primary_outcome": "Kiểm soát huyết áp tâm thu sau 6 tháng (kiem_soat_t6)"}
    hs["dac_ta_G10"] = {
        **{k: v for k, v in hs["dac_ta_G10"].items()
           if k not in ("routine_code_validation", "routine_database_access")},
        "bias_risks": ("Nhiễu do phân nhóm không ngẫu nhiên đoán trước được (chọn người khi mời); lây nhiễm can thiệp "
                       "sang nhóm chứng; mất dấu khác nhau giữa hai nhóm"),
        "bias_controls": ("Mời liên tiếp và ghi sổ mời theo tuần; hiệu chỉnh năm biến nhiễu theo DAG bằng hồi quy "
                          "Poisson sai số robust; độ nhạy so sánh thô; người đo tháng 6 không biết nhóm"),
        "timeline": "18 tháng: chuẩn bị và đạo đức 3 tháng; tuyển 6 tháng; đo tháng 6 đến tháng 12; phân tích và viết "
                    "6 tháng",
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, quản lý dữ liệu, 2 điều dưỡng nghiên cứu",
        "budget": "Kinh phí đơn vị cấp cho đo huyết áp chuẩn hoá, gọi nhắc tái khám và phân tích",
        "literature_review": ("Thử nghiệm ngẫu nhiên TEXT4BP (Bhandari 2022, PMID 35342691) nâng tỷ lệ đạt đích huyết "
                              "áp từ 48% lên 70% sau 3 tháng; chưa có đánh giá có nhóm chứng của chương trình chuẩn "
                              "hoá tại Việt Nam"),
        "theoretical_framework_not_applicable": ("Đánh giá chương trình cải tiến chất lượng — không dựa trên khung lý "
                                                 "thuyết hành vi; mô hình nhân quả trình bày bằng DAG"),
        "literature_consensus": ("Can thiệp hỗ trợ có cấu trúc đi kèm tỷ lệ kiểm soát huyết áp cao hơn (Bhandari 2022, "
                                 "PMID 35342691; Jaffe 2013, PMID 23989679)"),
        "literature_disagreements": "Độ lớn khác nhau theo thành phần chương trình, thời điểm đo và hệ thống y tế",
        "summary": ("Bối cảnh: tỷ lệ kiểm soát huyết áp ở người tăng huyết áp ngoại trú còn thấp. Mục tiêu: so sánh tỷ "
                    "lệ kiểm soát huyết áp tâm thu sau 6 tháng giữa chương trình chuẩn hoá và chăm sóc thường quy. "
                    "Phương pháp: can thiệp có nhóm chứng đồng thời không ngẫu nhiên (phân nhóm xen kẽ theo tuần "
                    "lịch), hồi quy Poisson sai số robust ước lượng RR hiệu chỉnh nhiễu."),
        "pilot": "Thử quy trình đo chuẩn hoá, sổ mời theo tuần và phiếu thu thập trên 10 người ngoài mẫu",
        "safety_plan": ("Không can thiệp thuốc do nghiên cứu; huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào được chuyển "
                        "ngay bác sĩ điều trị; biến cố bất lợi nghiêm trọng trong 6 tháng (nhập viện, ngất, té ngã có "
                        "chấn thương) ghi vào sổ biến cố của nghiên cứu ở cả hai nhóm, báo cáo Hội đồng Đạo đức theo "
                        "quy trình đơn vị và tổng hợp số người theo nhóm trong báo cáo kết quả; sự cố bảo mật dữ liệu "
                        "báo cáo theo quy trình đơn vị; không có phân tích giữa kỳ về hiệu quả và không lập ban giám "
                        "sát dữ liệu độc lập — chương trình tổ chức lại chăm sóc theo phác đồ đang áp dụng, nguy cơ "
                        "tối thiểu, theo dõi 6 tháng; quy tắc dừng vì an toàn: chủ nhiệm rà sổ biến cố hằng tháng, "
                        "biến cố bất lợi nghiêm trọng ở nhóm chương trình cao rõ so với nhóm chứng ⇒ tạm dừng tuyển và "
                        "báo Hội đồng Đạo đức"),
        # 09/12/2026: can thiệp có nhóm chứng không ngẫu nhiên là thử nghiệm theo ICMJE ⇒ tám nguyên tắc đề cương đòi
        # TN-DD-08 (SPIRIT 2025 mục 28b: phân tích giữa kỳ/quy tắc dừng/ban giám sát, hoặc nêu rõ không có và lý do).
        # Sửa FIXTURE cho hợp lệ, không nới luật chấm.
        "limitations": "Một cơ sở; phân nhóm không ngẫu nhiên đoán trước được; có thể lây nhiễm can thiệp; mất dấu"}
    return hs


#: 06/12/2026 — RCT đo lặp (phần B M1 đánh giá cổng G6): huyết áp tâm thu đo ở tháng 0, 2, 4, 6. Bộ tính Heo & Leon
#: 2010 (PMID 20496206) cho tương tác nhóm × thời gian: σ toàn phần 20 mmHg và ρ = 0,5 là GIẢ ĐỊNH (chưa có nguồn đã
#: đối chiếu); hiệu độ dốc 1 mmHg/tháng — thận trọng hơn mức ≈ 2,2 mmHg/tháng suy từ hiệu −6,50 mmHg sau 3 tháng của
#: TEXT4BP (PMID 35342691) ⇒ 314 người phân tích được (157 mỗi nhóm), lực 80,0%; bù bỏ cuộc 15% ⇒ tuyển 370. Tham số
#: mô phỏng: nền 150 mmHg, nhóm chứng giảm 1 mmHg/tháng, nhóm tin nhắn giảm thêm 1 mmHg/tháng (đúng hiệu thiết kế),
#: σ giữa người = σ trong người = 20·√0,5 ≈ 14,14 mmHg (ρ = 0,5).
DO_LAP = {"n_phan_tich": 314, "n_tuyen": 370, "sd": 20, "tuong_quan": 0.5, "hieu_doc": 1, "thoi_diem": [0, 2, 4, 6],
          "bo_cuoc": 0.15, "nen": 150, "doc_chung": -1.0}


def _do_lap(rct: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THỬ NGHIỆM NGẪU NHIÊN ĐO LẶP (06/12/2026 — bác sĩ duyệt phương án (b) của đánh giá cổng G6: «Mỗi họ là một PR:
    hàm phân tích + họ trong HO_SAP/_HO_SCRIPT + kịch bản giả lập trọn vòng + kiểm chéo R» — họ do_lap, M1).

    Kế thừa RCT tin nhắn nhắc uống thuốc (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề
    riêng `tieu_de`); khác từ G1: kết cục chính là huyết áp tâm thu LIÊN TỤC đo ở tháng 0 (trước ngẫu nhiên hoá), 2, 4
    và 6, dữ liệu dạng RỘNG — một dòng mỗi người, một cột mỗi lần đo, ghép bằng vai `lan_do` của ma trận (MT-14). Phân
    tích chính: mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên trên mọi lần đo sẵn có, ước lượng chính là hiệu độ dốc
    nhóm × thời gian (REML, bậc tự do Satterthwaite); độ nhạy GEE trao đổi được và chỉ người đủ 4 lần đo. Khối
    `gate_params.G1.bien_the_thiet_ke` mã «repeated_measures» ⇒ G3 theo bộ tính Heo & Leon 2010. Bỏ cuộc đơn điệu 15%:
    các lần đo sau để trống theo logic nhánh của trường «lần đo cuối cùng». Mọi số liệu là MÔ PHỎNG."""
    p = DO_LAP
    cot = ["ha_tt_t0", "ha_tt_t2", "ha_tt_t4", "ha_tt_t6"]
    nt = p["n_tuyen"] // 2
    s = round(p["sd"] * p["tuong_quan"] ** 0.5, 2)
    dl = _sao(rct, id_test="rct_do_lap", goc="rct_nhi_phan", nen_g0_tu="rct_nhi_phan",
              mo_ta="RCT đo lặp: huyết áp tâm thu ở tháng 0, 2, 4, 6 — mô hình hỗn hợp nhóm × thời gian",
              tieu_de=("Tin nhắn nhắc uống thuốc và diễn tiến huyết áp tâm thu trong 6 tháng ở người tăng huyết áp "
                       "điều trị ngoại trú: thử nghiệm ngẫu nhiên có đối chứng đo lặp"),
              bien_the={"do_lap": {"cot": cot, "moc": p["thoi_diem"], "nen": p["nen"], "doc_chung": p["doc_chung"],
                                   "hieu_doc": -p["hieu_doc"], "sd_giua": s, "sd_trong": s, "khoang": [80, 220],
                                   "bo_cuoc": p["bo_cuoc"], "theo_doi": "lan_do_cuoi"}})
    ha = "Huyết áp tâm thu phòng khám {} (mmHg, trung bình 2 lần đo chuẩn hoá)"
    dl["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_ngau_nhien", "text", "Ngày ngẫu nhiên hoá", "", "date_dmy", "", ""),
            ("nhom", "radio", "Nhóm phân bổ", "1, Tin nhắn nhắc uống thuốc | 0, Chăm sóc thường quy", "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("ha_tt_t0", "text", ha.format("lúc vào — tháng 0, trước ngẫu nhiên hoá"), "", "integer", "80", "220"),
            ("lan_do_cuoi", "radio", "Lần đo cuối cùng đo được theo lịch",
             "0, Tháng 0 (chỉ lần đo lúc vào) | 2, Tháng 2 | 4, Tháng 4 | 6, Tháng 6 (đủ lịch)", "", "", ""),
            ("ha_tt_t2", "text", ha.format("tháng 2"), "", "integer", "80", "220"),
            ("ha_tt_t4", "text", ha.format("tháng 4"), "", "integer", "80", "220"),
            ("ha_tt_t6", "text", ha.format("tháng 6"), "", "integer", "80", "220"),
            ("bien_co_bat_loi", "radio", "Có biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì "
             "tin nhắn)", "0, Không | 1, Có", "", "", "")],
        # bỏ cuộc đơn điệu: lần đo sau mốc cuối cùng đo được ẩn theo logic nhánh (không phải ô trống bắt buộc)
        "meta_bien": {c: {"nhanh": f"[lan_do_cuoi] >= {t}"} for c, t in zip(cot[1:], p["thoi_diem"][1:])},
        "ma_tran": [
            ("1", "huyết áp tâm thu", "ket_cuc_chinh", "ha_tt_t6", "lien_tuc", "C1",
             "Đo chuẩn hoá tháng 6 (lần đo cuối của lịch): trung bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã "
             "hiệu chuẩn", "SAP §4 kết cục chính — lần đo cuối của quỹ đạo"),
            # MT-14: lần đo sớm hơn khai theo THỨ TỰ lịch đo, cùng mục tiêu · khái niệm · kiểu với kết cục chính
            ("1", "huyết áp tâm thu", "lan_do", "ha_tt_t0", "lien_tuc", "C1A",
             "Đo chuẩn hoá lúc vào (tháng 0, trước ngẫu nhiên hoá) — cùng máy, cùng quy trình",
             "SAP §4 lần đo tháng 0"),
            ("1", "huyết áp tâm thu", "lan_do", "ha_tt_t2", "lien_tuc", "C1B", "Đo chuẩn hoá tháng 2",
             "SAP §4 lần đo tháng 2"),
            ("1", "huyết áp tâm thu", "lan_do", "ha_tt_t4", "lien_tuc", "C1C", "Đo chuẩn hoá tháng 4",
             "SAP §4 lần đo tháng 4"),
            ("1", "nhóm nhận tin nhắn nhắc uống thuốc", "phoi_nhiem", "nhom", "nhi_phan", "R1", "danh sách ngẫu nhiên",
             "SAP §4 nhóm so sánh"),
            ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "A1", "phiếu", "Đặc điểm nền (Bảng 1)"),
            ("1", "giới", "hiep_bien", "gioi", "nhi_phan", "A2", "phiếu", "Đặc điểm nền (Bảng 1)"),
            ("1", "lần đo cuối cùng đo được", "mo_ta", "lan_do_cuoi", "thu_tu", "F1", "phiếu theo dõi",
             "Mô tả bỏ cuộc theo thời điểm (CONSORT 2025 mục 13)"),
            ("1", "biến cố bất lợi (tổn hại)", "ton_hai", "bien_co_bat_loi", "nhi_phan", "S1", "phiếu biến cố",
             "SAP §15 tổn hại")]}
    g0, g1, g3 = dl["pi"]["G0"], dl["pi"]["G1"], dl["pi"]["G3"]
    ket_cuc = "Huyết áp tâm thu phòng khám"
    do_kc = "Trung bình 2 lần đo huyết áp tâm thu phòng khám chuẩn hoá (mmHg) ở mỗi lần đo theo lịch"
    moc = "Tháng 0 (trước ngẫu nhiên hoá), 2, 4 và 6 — ước lượng chính là hiệu độ dốc trong 6 tháng"
    g0.update({
        "outcomes": [f"{ket_cuc} đo lặp ở tháng 0, 2, 4 và 6 (hiệu độ dốc giữa hai nhóm)",
                     "Huyết áp tâm thu ở từng thời điểm đo", "Biến cố bất lợi trong 6 tháng"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Độ dốc huyết áp tâm thu theo thời gian ở nhóm tin nhắn bằng nhóm chăm sóc thường quy",
        "hypothesis_h1": "Độ dốc huyết áp tâm thu theo thời gian ở nhóm tin nhắn khác nhóm chăm sóc thường quy",
        "expected_direction": "Huyết áp tâm thu giảm nhanh hơn ở nhóm tin nhắn (hiệu độ dốc âm)",
        "novelty_justification": vi("TEXT4BP (PMID 35342691) đo huyết áp một lần sau 3 tháng ở Nepal; các tổng quan "
                                    "(PMID 36828607, 35014147) báo hiệu quả tin nhắn không đồng nhất; chưa có thử "
                                    "nghiệm tại Việt Nam theo dõi quỹ đạo huyết áp tâm thu bằng nhiều lần đo trong 6 "
                                    "tháng"),
        "finer_feasible": f"Đạt — {p['n_tuyen']} người tuyển liên tiếp tại phòng khám ngoại trú trong 12 tháng"})
    g1.update({
        "design_rationale": vi("Câu hỏi điều trị (G0 treatment/superiority) — thử nghiệm ngẫu nhiên song song 2 nhánh, "
                               "tỷ lệ 1:1; huyết áp thay đổi dần trong 6 tháng nên kết cục được đo lặp ở tháng 0, 2, "
                               "4 và 6 và phân tích bằng mô hình hỗn hợp trên mọi lần đo"),
        "objectives": ["So sánh độ dốc huyết áp tâm thu phòng khám trong 6 tháng (tháng 0, 2, 4, 6) giữa nhóm nhận tin "
                       "nhắn nhắc uống thuốc và nhóm chăm sóc thường quy"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc có làm huyết áp tâm "
                              "thu giảm nhanh hơn trong 6 tháng so với chăm sóc thường quy không?"),
        # 15/12/2026 (CONSORT-Outcomes 2022): chỉ số phân tích + cách tổng hợp của kết cục chính do PI chốt ở G1
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục",
                            "analysis_metric": ("thay đổi so với ban đầu theo thời gian — độ dốc huyết áp tâm thu từ "
                                                "tháng 0 đến tháng 6"),
                            "aggregation": "trung bình theo nhóm; hiệu độ dốc trung bình giữa hai nhóm"},
        "secondary_outcomes": ["Huyết áp tâm thu ở từng thời điểm đo (tháng 2, 4, 6) theo nhóm",
                               "Biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn)"],
        "follow_up_schedule": "Tháng 0 (lúc vào, trước ngẫu nhiên hoá), tháng 2, tháng 4 và tháng 6 (± 2 tuần)",
        "study_schema_timeline": ("Sàng lọc → đo huyết áp tháng 0 → ngẫu nhiên hoá → can thiệp 6 tháng → đo huyết áp "
                                  "tháng 2, 4 và 6"),
        "critical_to_quality": ("Đo huyết áp chuẩn hoá (máy đã hiệu chuẩn, 2 lần đo) cùng quy trình ở cả 4 lần đo; "
                                "bỏ cuộc trước tháng 6 < 15%"),
        "data_collection_method": ("Điều dưỡng nghiên cứu đo huyết áp chuẩn hoá và ghi phiếu thu thập ở tháng 0, 2, 4 "
                                   "và 6; ghi lần đo cuối cùng đo được khi người tham gia bỏ cuộc"),
        "evidence_summary": ("Tổng quan hệ thống (PMID 36828607) cho thấy can thiệp số giảm huyết áp tâm thu so với "
                             "chăm sóc thường quy, bằng chứng mức thấp (PMID 36828607); TEXT4BP: 200 người tăng huyết "
                             "áp ở Nepal, tin nhắn 3 lần mỗi tuần trong 3 tháng, hiệu huyết áp tâm thu điều chỉnh "
                             "−6,50 mmHg (KTC 95% −12,6 đến −0,33) sau 3 tháng (PMID 35342691)"),
        "knowledge_gap": "Thiếu thử nghiệm tại Việt Nam theo dõi quỹ đạo huyết áp tâm thu bằng nhiều lần đo trong 6 "
                         "tháng khi nhận tin nhắn nhắc uống thuốc",
        "estimand": {"population": "Người tăng huyết áp điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": "Tin nhắn nhắc uống thuốc so với chăm sóc thường quy",
                     "variable": "Huyết áp tâm thu phòng khám đo ở tháng 0, 2, 4 và 6",
                     "intercurrent_events_strategy": ("Treatment-policy cho ngừng nhận tin nhắn hoặc đổi thuốc; lần đo "
                                                      "sau khi bỏ cuộc không điền khuyết — mô hình hỗn hợp dùng mọi "
                                                      "lần đo sẵn có (giả định MAR)"),
                     "population_summary_measure": ("Hiệu độ dốc trung bình (tin nhắn − chăm sóc thường quy), mmHg "
                                                    "mỗi tháng")},
        "bien_the_thiet_ke": {
            "ma": "repeated_measures",
            "ly_do": ("Huyết áp thay đổi dần trong 6 tháng và đo lặp được bằng cùng quy trình; dùng mọi lần đo trên "
                      "cùng người tăng độ chính xác so với một lần đo cuối và giữ người bỏ cuộc giữa chừng trong phân "
                      "tích"),
            "lich_do": ("4 lần đo ở tháng 0 (lúc vào, trước ngẫu nhiên hoá), 2, 4 và 6; cửa sổ ± 2 tuần quanh mỗi "
                        "mốc"),
            "mo_hinh": ("Mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên theo người: huyết áp tâm thu ~ nhóm + thời "
                        "gian + nhóm × thời gian; ước lượng chính là hệ số nhóm × thời gian (hiệu độ dốc, mmHg mỗi "
                        "tháng); thời gian tính bằng tháng kể từ ngẫu nhiên hoá"),
            "tuong_quan": ("Tương quan trong người giữa các lần đo 0,5 (trao đổi được) — giả định thận trọng, chưa có "
                           "nguồn y văn đã đối chiếu; thống kê viên đối chiếu với ICC của mô hình sau phân tích"),
            "du_lieu_thieu": ("MAR — người bỏ cuộc vẫn đóng góp các lần đo đã có, không điền khuyết; độ nhạy chỉ trên "
                              "người đủ 4 lần đo"),
            "co_mau": {
                "phuong_phap": ("Heo & Leon 2010 — tương tác nhóm × thời gian trong mô hình hỗn hợp tuyến tính: "
                                "phương sai của hiệu độ dốc 2σ²(1 − ρ)/(n·Σ(t − t̄)²) với n là số người mỗi nhóm; "
                                "xấp xỉ chuẩn"),
                "nguon": ("PMID 20496206 (Heo & Leon 2010); hiệu độ dốc 1 mmHg mỗi tháng — thận trọng hơn hiệu −6,50 "
                          "mmHg sau 3 tháng của TEXT4BP (PMID 35342691)"),
                "ket_qua": (f"{p['n_phan_tich']} người phân tích được ({p['n_phan_tich'] // 2} mỗi nhóm); lực "
                            "80,0%"),
                "tham_so": {"sd": p["sd"], "tuong_quan": p["tuong_quan"], "hieu_ung": p["hieu_doc"],
                            "thoi_diem": p["thoi_diem"], "n": p["n_phan_tich"], "alpha": 0.05, "luc": 0.80}}}})
    for k in ("p0", "p0_source"):
        g3.pop(k, None)
    g3.update({"effect_type": "MD", "effect_size": p["hieu_doc"], "sd": p["sd"], "dropout": p["bo_cuoc"],
               "dropout_source": "Giả định thận trọng 15% cho thử nghiệm 6 tháng có 4 lần đo — chưa có nguồn y văn",
               "sd_source": ("Giả định: độ lệch chuẩn toàn phần của huyết áp tâm thu 20 mmHg ở người tăng huyết áp "
                             "ngoại trú — chưa có nguồn y văn; dùng cho bộ tính đo lặp Heo & Leon 2010 (PMID "
                             "20496206)"),
               "effect_source": ("PMID: 35342691 (TEXT4BP) — hiệu huyết áp tâm thu điều chỉnh −6,50 mmHg (KTC 95% "
                                 "−12,6 đến −0,33) sau 3 tháng, tức khoảng 2,2 mmHg mỗi tháng; chọn thận trọng hiệu độ "
                                 "dốc 1 mmHg mỗi tháng"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính đo lặp Heo & Leon 2010)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Heo & Leon 2010 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù bỏ cuộc 15% ⇒ "
                                        f"{p['n_tuyen']} người ({nt} mỗi nhóm)")})
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Tin nhắn nhắc uống thuốc và huyết áp tâm thu đo lặp trong 6 tháng"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999975"}
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(  # đo lặp: biến cố theo «kết cục an toàn» của SAP biến thể
        bien_co="chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn và cơn tăng huyết áp từ 180/110 mmHg trở lên")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn) ghi "
                             "theo phiếu biến cố, so theo nhóm phân bổ"),
        (r"dag|ly do lam sang", "Thử nghiệm ngẫu nhiên — ngẫu nhiên hoá cân bằng đặc điểm nền; tuổi và giới chỉ mô tả "
                                "ở Bảng 1, không đưa vào mô hình chính; lần đo lúc vào là một điểm của quỹ đạo trong "
                                "mô hình hỗn hợp"),
        (r"^gia dinh", "Phần dư và hệ số chặn ngẫu nhiên xấp xỉ chuẩn (biểu đồ Q–Q); quỹ đạo tuyến tính theo thời "
                       "gian ở mỗi nhóm (biểu đồ trung bình theo thời điểm); phương sai không đổi giữa các lần đo"),
        *[x for x in hs["tra_loi_G4"] if x[0] in (r"nhom nho tien dinh", r"^dieu chinh", r"bien co hiem")],
        (r"kich ban cu the", "Chỉ người đủ 4 lần đo theo lịch (ca đầy đủ)"),
        # §15 theo ĐÚNG dữ liệu và lịch của đề tài: bộ dữ liệu chỉ có biến cố bất lợi (có/không) — không có biến cố
        # nghiêm trọng; tái khám tháng 2, 4, 6 (lời đáp mặc định của RCT gốc nói «tháng 3 và tháng 6» và «nghiêm trọng»)
        (r"dinh nghia ton hai|harms", "Biến cố bất lợi trong 6 tháng theo dõi: chóng mặt, hạ huyết áp tư thế, phiền vì "
                                      "tin nhắn"),
        (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi ở từng nhóm theo nhóm được phân "
                                     "bổ; hiệu số nguy cơ kèm KTC 95%, mang tính mô tả"),
        (r"cai thien va theo doi tuan thu", "Theo dõi tỷ lệ tin nhắn gửi thành công theo kế hoạch và tự báo cáo dùng "
                                            "thuốc tại mỗi lần tái khám tháng 2, 4 và 6")]
    ts_dl = {"loai_dac_thu": "do_lap", "outcome": "ha_tt", "ma_nguoi": "record_id", "thoi_diem": "thang",
             "nhom": "nhom", "cot_lan_do": cot, "moc_lan_do": p["thoi_diem"], "mo_hinh_do_lap": "lmm",
             "kieu_ket_cuc": "lien_tuc"}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Huyết áp tâm thu tháng 0–6: hiệu độ dốc nhóm × thời gian (mô hình hỗn hợp, REML, "
                           "Satterthwaite)"), "tham_so": ts_dl},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_gee", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "GEE tương quan trao đổi được",
                 "mo_ta": "Độ nhạy: GEE tương quan trao đổi được, sai số chuẩn vững", "ke_thua": True,
                 "tham_so": {"mo_hinh_do_lap": "gee"}},
                {"id": "DN_du_lich", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Chỉ người đủ 4 lần đo theo lịch",
                 "mo_ta": "Độ nhạy: chỉ người đủ 4 lần đo theo lịch (ca đầy đủ)", "ke_thua": True,
                 "tham_so": {"loc": "lan_do_cuoi == 6"}}]
    dlh, don_vi = "dl_hieu_doc", "Hiệu độ dốc (tin nhắn − chăm sóc thường quy), mmHg mỗi tháng"
    hs["dien_giai"] = {
        "bang": [_dong("Huyết áp tâm thu tháng 0–6", don_vi, dlh, "G6",
                       "Âm là huyết áp nhóm tin nhắn giảm nhanh hơn nhóm chăm sóc thường quy"),
                 _dong("Nhóm nhỏ: nữ", don_vi, dlh, "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", don_vi, dlh, "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: GEE trao đổi được", don_vi, dlh, "G6_DN_gee",
                       "Cùng chiều với mô hình hỗn hợp khi kết quả vững với cách mô hình hoá tương quan"),
                 _dong("Độ nhạy: người đủ 4 lần đo", don_vi, dlh, "G6_DN_du_lich",
                       "Ước lượng khi bỏ người thiếu lần đo — lệch nhiều gợi ý bỏ cuộc không ngẫu nhiên")],
        "muc_2": ("Hiệu độ dốc huyết áp tâm thu giữa nhóm tin nhắn và nhóm chăm sóc thường quy là {dl_hieu_doc} mmHg "
                  "mỗi tháng (KTC 95% {dl_hieu_doc_duoi} đến {dl_hieu_doc_tren}; p = {dl_hieu_doc_p}), ước lượng từ "
                  "mô hình hỗn hợp trên mọi lần đo sẵn có. Về ý nghĩa lâm sàng, mức chênh tích luỹ sau 6 tháng cần đặt "
                  "cạnh mốc 10 mmHg tâm thu mà phân tích gộp Law 2009 gắn với giảm khoảng 22% biến cố mạch vành và "
                  "41% đột quỵ (PMID 19454737). Hai trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với "
                  "độ lớn lâm sàng."),
        "muc_3": ("Thử nghiệm TEXT4BP của Bhandari và cộng sự (2022) ở 200 người tăng huyết áp tại Nepal, tin nhắn 3 "
                  "lần mỗi tuần trong 3 tháng, báo hiệu huyết áp tâm thu điều chỉnh −6,50 mmHg (KTC 95% −12,6 đến "
                  "−0,33) (PMID 35342691). Thử nghiệm đó đo một lần sau 3 tháng, còn ở đây là quỹ đạo 4 lần đo trong "
                  "6 tháng, nên chỉ đối chiếu được chiều và độ lớn tương đối."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá, đo chuẩn hoá cùng quy trình ở 4 lần, mô hình hỗn hợp dùng mọi lần đo "
                  "sẵn có nên giữ người bỏ cuộc giữa chừng, cỡ mẫu {n} người. Hạn chế: không làm mù người tham gia "
                  "nên không loại được sai lệch thực hiện; mô hình giả định quỹ đạo tuyến tính và lần đo thiếu là MAR "
                  "— bỏ cuộc phụ thuộc trị số huyết áp chưa đo (MNAR) có thể làm lệch ước lượng; độ chính xác có hạn "
                  "— KTC 95% của hiệu độ dốc trải từ {dl_hieu_doc_duoi} đến {dl_hieu_doc_tren} mmHg mỗi tháng; chỉ đo "
                  "huyết áp phòng khám; một cơ sở, nên kết quả chỉ khái quát cho người tăng huyết áp dùng điện thoại "
                  "di động khám ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: tin nhắn nhắc uống thuốc là can thiệp chi phí thấp; chưa đủ để đổi khuyến cáo "
                  "khi chưa có kết cục tim mạch. Hướng tiếp: thử nghiệm nhiều cơ sở, theo dõi dài hơn và đo huyết áp "
                  "24 giờ.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"ai thuc hien can thiep": ("Điều dưỡng phụ trách chương trình tin nhắn (không tham gia đo huyết áp) cài lịch "
                                    "gửi tự động theo giờ uống thuốc của từng người, kiểm nhật ký gửi tin hằng tuần "
                                    "và gửi lại tin bị lỗi"),
        r"khong dien truoc khi phan tich": ("Trong {n} người được phân tích, hiệu độ dốc huyết áp tâm thu (tin "
                                            "nhắn − chăm sóc thường quy) là {dl_hieu_doc} mmHg mỗi tháng (KTC 95% "
                                            "{dl_hieu_doc_duoi} đến {dl_hieu_doc_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc so với "
                                            "chăm sóc thường quy cho hiệu độ dốc huyết áp tâm thu {dl_hieu_doc} mmHg "
                                            "mỗi tháng (KTC 95% {dl_hieu_doc_duoi} đến {dl_hieu_doc_tren}) trong 6 "
                                            "tháng."),
        r"khong chua ket cuc phu": ("Huyết áp tâm thu ở từng thời điểm theo nhóm (trung bình, độ lệch chuẩn, KTC 95%) "
                                    "báo cùng kết cục chính ở bảng kết cục theo thời điểm đo; biến cố bất lợi báo ở "
                                    "mục Tác hại theo nhóm"),
        r"khong chay gan da tri": ("Không gán đa trị — mô hình hỗn hợp dùng mọi lần đo sẵn có (likelihood đầy đủ, "
                                   "giả định MAR), khớp SAP §6"),
        r"giai thich sinh hoc": ("Cơ chế giả định là tin nhắn giảm quên liều, tăng tuân thủ dùng thuốc nên huyết áp "
                                 "giảm dần theo thời gian; nghiên cứu này không đo tuân thủ khách quan"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với TEXT4BP (PMID 35342691)"),
        r"mesh terms": "Hypertension; Text Messaging; Medication Adherence; Blood Pressure; Longitudinal Studies"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tin nhắn nhắc uống thuốc và diễn tiến huyết áp tâm thu trong 6 tháng: thử nghiệm ngẫu nhiên đo lặp",
        "thiet_ke": "Thử nghiệm ngẫu nhiên có đối chứng, hai nhánh song song, kết cục đo lặp 4 lần",
        "ly_do": ("Ngẫu nhiên hoá và phân tích mô hình hỗn hợp theo SAP đã khoá; hiệu độ dốc {dl_hieu_doc} mmHg mỗi "
                  "tháng (KTC 95% {dl_hieu_doc_duoi} đến {dl_hieu_doc_tren}) đúng như tệp kết quả. Còn vài điểm trình "
                  "bày theo CONSORT."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — từng thời điểm", "Bổ sung số người có lần đo ở từng thời điểm theo nhóm (CONSORT "
                                                   "2025 mục 13)"),
                      ("Phương pháp — mô hình", "Nêu rõ cấu trúc hiệu ứng ngẫu nhiên và cách tính bậc tự do")],
        "cau_hoi": ["Bao nhiêu người thiếu từng lần đo ở mỗi nhóm và bỏ cuộc có liên quan trị số huyết áp lần trước "
                    "không?", "Quỹ đạo huyết áp có tuyến tính theo thời gian không, hay giảm nhiều ở 2 tháng đầu rồi "
                              "chững lại?"],
        "checklist_thieu": ("mục số người có lần đo ở từng thời điểm theo nhóm, mục tác hại (biến cố bất lợi do tin "
                            "nhắn), mục tiếp cận đề cương")}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": ("Không làm mù người tham gia; nhiễm chéo (nhóm chứng tự cài nhắc thuốc); bỏ cuộc trước tháng "
                       "6 có thể phụ thuộc trị số huyết áp"),
        "bias_controls": ("Ngẫu nhiên hoá theo khối, giấu phân bổ; người đo huyết áp không biết nhánh; phân tích theo "
                          "ý định điều trị bằng mô hình hỗn hợp trên mọi lần đo sẵn có; độ nhạy trên người đủ 4 lần "
                          "đo"),
        "literature_review": ("TEXT4BP (Bhandari 2022, PMID 35342691) báo hiệu huyết áp tâm thu −6,50 mmHg sau 3 "
                              "tháng nhận tin nhắn; chưa có thử nghiệm đo lặp quỹ đạo huyết áp tại Việt Nam"),
        "literature_disagreements": ("Độ lớn tác động khác nhau theo tần suất tin nhắn, thời gian theo dõi và cách đo "
                                     "huyết áp"),
        "summary": ("Bối cảnh: tuân thủ thuốc hạ áp còn thấp. Mục tiêu: so sánh độ dốc huyết áp tâm thu trong 6 tháng "
                    "giữa nhóm nhận tin nhắn nhắc thuốc và chăm sóc thường quy. Phương pháp: thử nghiệm ngẫu nhiên hai "
                    "nhánh, đo huyết áp ở tháng 0, 2, 4 và 6; mô hình hỗn hợp tuyến tính, ước lượng hiệu độ dốc nhóm × "
                    "thời gian."),
        "safety_plan": ("Ghi biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn) ở mỗi lần đo; người "
                        "tham gia rút khỏi nghiên cứu bất kỳ lúc nào; huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào "
                        "chuyển khám ngay"),
        "limitations": ("Một cơ sở; không làm mù người tham gia; theo dõi 6 tháng; giả định quỹ đạo tuyến tính và lần "
                        "đo thiếu là MAR; chỉ người có điện thoại nhận tin nhắn")}
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "sample_size_deviation_statement": LY_DO_TUYEN_BU}
    dl["ho_so_tron_vong"] = hs
    return dl


#: 06/12/2026 (phần B M2 — kịch bản trọn vòng nguy cơ cạnh tranh): tham số MÔ PHỎNG. Tỷ lệ mắc tích luỹ gãy xương 36
#: tháng ở nhóm không phơi nhiễm 8% và tử vong trước gãy xương khoảng 12% là GIẢ ĐỊNH (chưa có số liệu tại cơ sở); SHR
#: 1,33 lấy từ RR 1,33 của Zhou 2016 (PMID 26462494). ψ = tỷ lệ quan sát được gãy xương sau mất dấu 10% (bảo thủ).
#: 06/12/2026 (lượt 5 trọn vòng): tỷ lệ nhóm phơi nhiễm 0,3 — đúng tỷ lệ bộ sinh dữ liệu mô phỏng gán cho biến nhị phân
#: (`gia_lap_tron_vong.sinh_du_lieu`, Bernoulli 0,3). Bản đầu khai 0,5 không lý do: với Latouche 2004 p(1 − p) đạt cực
#: đại ở 0,5 nên đó là giả định cho N NHỎ NHẤT (4542 người) — thiếu lực khi nhóm phơi nhiễm chỉ khoảng 30%.
CANH_TRANH = {"n_phan_tich": 5407, "n_tuyen": 6008, "shr": 1.33, "psi": 0.085, "ty_le_nhom": 0.3, "cif0_36": 0.08,
              "chet_36": 0.12, "mat_dau": 0.10, "bo_hs": 0.10, "toi_da": 36, "moc_cif": [12, 24, 36]}


def _canh_tranh(sc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THUẦN TẬP CÓ NGUY CƠ CẠNH TRANH (06/12/2026 — bác sĩ duyệt phương án (b) của đánh giá cổng G6: «Mỗi họ là một PR:
    hàm phân tích + họ trong HO_SAP/_HO_SCRIPT + kịch bản giả lập trọn vòng + kiểm chéo R» — họ canh_tranh, M2).

    Kế thừa thuần tập PPI–gãy xương phân tích sống còn (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc,
    `nen_g0_tu`; tiêu đề riêng `tieu_de`). Bản gốc KIỂM DUYỆT người tử vong — ở người từ 60 tuổi tử vong là biến cố
    CẠNH TRANH (xảy ra thì gãy xương không còn xảy ra được): 1 − Kaplan–Meier ước lượng quá tỷ lệ mắc tích luỹ, HR Cox
    chỉ là hazard theo nguyên nhân (Austin 2016, PMID 26858290) — chính hạn chế mà hồ sơ gốc tự nêu ở G6.5/G8. Ở đây
    kết cục mã 0/1/2 (kiểm duyệt · gãy xương · tử vong trước gãy xương); phân tích chính Fine–Gray (SHR hiệu chỉnh),
    báo kèm HR theo nguyên nhân cho cả hai loại biến cố và tỷ lệ mắc tích luỹ Aalen–Johansen ở tháng 12, 24, 36. Khối
    `gate_params.G1.bien_the_thiet_ke` mã «competing_risks» ⇒ G3 theo bộ tính Latouche 2004. Mọi số liệu là MÔ PHỎNG."""
    p = CANH_TRANH
    ct = _sao(sc, id_test="cohort_canh_tranh", goc="thuan_tap_phoi_nhiem", nen_g0_tu="thuan_tap_song_con",
              mo_ta="Thuần tập hồi cứu, thời gian đến gãy xương có tử vong cạnh tranh (Fine–Gray, SHR)",
              tieu_de=("Sử dụng thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương khi có tử vong cạnh tranh ở người "
                       "từ 60 tuổi điều trị ngoại trú: nghiên cứu thuần tập hồi cứu phân tích nguy cơ cạnh tranh"),
              bien_the={"canh_tranh": {"thoi_gian": "thoi_gian_den_bien_co", "su_kien": "ket_cuc_theo_doi",
                                       "toi_da": p["toi_da"], "shr": p["shr"], "cif0": p["cif0_36"],
                                       "chet": p["chet_36"], "mat_dau": p["mat_dau"]}})
    bs = ct["bien_so"]
    bs["bo_bien"] = [d for d in bs["bo_bien"] if d[0] not in ("gay_xuong", "thoi_gian_den_gay")] + [
        ("ket_cuc_theo_doi", "radio", "Kết cục khi kết thúc theo dõi (BIẾN CỐ — mã nguy cơ cạnh tranh)",
         "0, Kiểm duyệt (hết 36 tháng hoặc mất dấu, chưa gãy xương) | 1, Gãy xương mới | 2, Tử vong trước khi gãy "
         "xương", "", "", ""),
        ("thoi_gian_den_bien_co", "text", "Thời gian đến gãy xương, tử vong hoặc kiểm duyệt (tháng)", "", "number",
         "0", "36")]
    bs["ma_tran"] = [d for d in bs["ma_tran"] if d[3] not in ("thoi_gian_den_gay", "gay_xuong", "so_thang_ppi")] + [
        ("1", "Số tháng dùng PPI liên tục trước ngày bắt đầu theo dõi", "mo_ta", "so_thang_ppi", "lien_tuc", "PN2",
         "Đơn thuốc cấp phát", "Đặc điểm nền (Bảng 1)"),
        ("1", "Thời gian đến gãy xương đầu tiên khi có tử vong cạnh tranh (kiểm duyệt khi mất dấu hoặc hết 36 tháng)",
         "ket_cuc_chinh", "thoi_gian_den_bien_co", "thoi_gian_den_su_kien", "KC1", "Hồ sơ (ngày biến cố/kiểm duyệt)",
         "§4"),
        ("1", "Kết cục khi kết thúc theo dõi (0 = kiểm duyệt, 1 = gãy xương, 2 = tử vong trước gãy xương)", "su_kien",
         "ket_cuc_theo_doi", "danh_dinh", "SK1", "Hồ sơ + phim X-quang + giấy báo tử", "§4")]
    g0, g1, g3 = ct["pi"]["G0"], ct["pi"]["G1"], ct["pi"]["G3"]
    ket_cuc = "Thời gian đến gãy xương đầu tiên khi có tử vong cạnh tranh"
    do_kc = ("Số tháng từ ngày bắt đầu theo dõi đến gãy xương mới có phim xác nhận; tử vong trước gãy xương là biến cố "
             "cạnh tranh (không kiểm duyệt); kiểm duyệt khi mất dấu hoặc hết 36 tháng")
    moc = "Theo dõi tối đa 36 tháng; tỷ lệ mắc tích luỹ báo ở tháng 12, 24 và 36"
    g0.update({"primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
               "outcomes": [ket_cuc, "Tử vong trước gãy xương (biến cố cạnh tranh)",
                            "Tỷ lệ mắc tích luỹ gãy xương ở tháng 12, 24 và 36"],
               "hypothesis_h0": ("Hazard dưới phân phối của gãy xương ở nhóm dùng PPI kéo dài bằng nhóm không dùng "
                                 "(SHR = 1)"),
               "hypothesis_h1": ("Hazard dưới phân phối của gãy xương ở nhóm dùng PPI kéo dài khác nhóm không dùng "
                                 "(SHR ≠ 1)")})
    g1.update({
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "thời gian đến sự kiện"},
        "bias_controls": _sai_lech(
            g1, nhieu=("Hiệu chỉnh đa biến theo DAG (tuổi, corticoid toàn thân, loãng xương trước đó) trong mô hình "
                       "Fine–Gray; phân tích độ nhạy SHR thô, không hiệu chỉnh"),
            mat=("Không loại ai theo thời gian theo dõi; người chuyển nơi khám được kiểm duyệt tại lần khám cuối; "
                 "tử vong tính là biến cố cạnh tranh, không tính là kiểm duyệt")),
        "objectives": ["So sánh tỷ lệ mắc tích luỹ gãy xương trong 36 tháng giữa người từ 60 tuổi dùng thuốc ức chế "
                       "bơm proton kéo dài và người không dùng, khi tử vong là biến cố cạnh tranh"],
        "research_question": ("Ở người từ 60 tuổi điều trị ngoại trú, dùng PPI ≥ 12 tháng có làm tăng nguy cơ tuyệt "
                              "đối gãy xương (tỷ lệ mắc tích luỹ, SHR) so với không dùng khi tính đến tử vong cạnh "
                              "tranh không?"),
        "secondary_outcomes": ["Tử vong trước gãy xương (biến cố cạnh tranh) — HR theo nguyên nhân",
                               "Tỷ lệ mắc tích luỹ gãy xương ở tháng 12, 24 và 36 theo nhóm"],
        "design_rationale": vi("Câu hỏi tác hại (G0 harm) trên hồ sơ ngoại trú có sẵn — thuần tập hồi cứu; ở người từ "
                               "60 tuổi tử vong trong 36 tháng không hiếm và ngăn gãy xương xảy ra, nên phân tích "
                               "thời gian đến biến cố theo khung nguy cơ cạnh tranh (Fine–Gray) thay cho Cox coi tử "
                               "vong là kiểm duyệt")})
    g1["estimand"] = {**g1["estimand"], "variable": ket_cuc,
                      "intercurrent_events_strategy": ("Tử vong trước gãy xương: chiến lược biến cố cạnh tranh "
                                                       "(composite không gộp — giữ là biến cố riêng, ước lượng tỷ lệ "
                                                       "mắc tích luỹ có tính tử vong); ngừng PPI sau ngày bắt đầu: "
                                                       "chiến lược theo phơi nhiễm ban đầu"),
                      "population_summary_measure": ("Tỷ số hazard dưới phân phối (SHR) hiệu chỉnh và tỷ lệ mắc "
                                                     "tích luỹ gãy xương ở tháng 36 theo nhóm")}
    g1["bien_the_thiet_ke"] = {
        "ma": "competing_risks",
        "ly_do": ("Người từ 60 tuổi có nguy cơ tử vong đáng kể trong 36 tháng; tử vong ngăn gãy xương xảy ra nên coi "
                  "là kiểm duyệt làm 1 − Kaplan–Meier ước lượng quá nguy cơ gãy xương — câu hỏi về nguy cơ tuyệt đối "
                  "cần mô hình hazard dưới phân phối"),
        "bien_co_quan_tam": "Gãy xương mới có phim X-quang xác nhận (mã 1 của biến kết cục theo dõi)",
        "bien_co_canh_tranh": ("Tử vong do mọi nguyên nhân trước gãy xương (mã 2), xác định qua giấy báo tử và hồ sơ "
                               "hành chính; một loại biến cố cạnh tranh duy nhất"),
        "uoc_luong": ("Ước lượng chính SHR Fine–Gray hiệu chỉnh tuổi, corticoid toàn thân và loãng xương (câu hỏi "
                      "nguy cơ tuyệt đối); báo kèm HR theo nguyên nhân của gãy xương và của tử vong"),
        "moc_cif": "Tỷ lệ mắc tích luỹ Aalen–Johansen của gãy xương theo nhóm ở tháng 12, 24 và 36",
        "co_mau": {
            "phuong_phap": ("Latouche 2004 — mô hình hazard dưới phân phối, hiệp biến nhị phân: N = (z₁₋α/₂ + "
                            "z₁₋β)²/(log²(SHR)·ψ·p(1 − p)), ψ là tỷ lệ quan sát được biến cố quan tâm"),
            "nguon": ("PMID 15490425 (Latouche 2004); công thức viết lại nguyên dạng ở PMID 38910129 (Tanaka 2024); "
                      "SHR 1,33 lấy từ RR 1,33 của Zhou 2016 (PMID 26462494); ψ 0,085 giả định từ tỷ lệ mắc tích luỹ "
                      "8% ở nhóm không phơi nhiễm và mất dấu 10%; tỷ lệ nhóm phơi nhiễm 0,3 giả định, chưa có số "
                      "liệu tỷ lệ dùng PPI dài hạn tại cơ sở (N lớn hơn thiết kế hai nhóm bằng nhau vì p(1 − p) < "
                      "0,25)"),
            "ket_qua": f"{p['n_phan_tich']} người phân tích được; lực 80,0%",
            "tham_so": {"shr": p["shr"], "psi": p["psi"], "ty_le_nhom": p["ty_le_nhom"], "n": p["n_phan_tich"],
                        "alpha": 0.05, "luc": 0.80}}}
    for k in ("p0", "p0_source", *_TY_LE_HAI_NHOM):
        g3.pop(k, None)
    g3.update({"effect_type": "HR", "effect_size": p["shr"], "p_event": p["psi"], "dropout": p["bo_hs"],
               "effect_source": ("PMID: 26462494 (Zhou 2016, Osteoporos Int) — PPI và gãy xương mọi vị trí RR 1,33 "
                                 "(KTC 95% 1,15–1,54); dùng làm SHR giả định (Tanaka 2024, PMID 38910129: SHR ≈ HR "
                                 "theo nguyên nhân × tỷ số sống còn hai nhóm khi biến cố quan tâm hiếm)"),
               "p_event_source": vi("Giả định ψ = 8,5% quan sát được gãy xương trong 36 tháng (tỷ lệ mắc tích luỹ 8% "
                                    "ở nhóm không dùng PPI, mất dấu 10%) — chưa có số liệu tại cơ sở"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính nguy cơ cạnh tranh Latouche 2004)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Latouche 2004 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù 10% hồ sơ thiếu dữ liệu theo "
                                        f"dõi ⇒ {p['n_tuyen']} hồ sơ")})
    hs = copy.deepcopy(sc["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "PPI kéo dài và nguy cơ gãy xương khi có tử vong cạnh tranh"}
    hs["tra_loi_G4"] = [
        (r"^gia dinh", "Hazard dưới phân phối tỷ lệ — kiểm bằng tương tác nhóm × log thời gian (Wald vững); EPV ≥ 10 "
                       "tính trên số gãy xương"),
        (r"kich ban cu the", "Mô hình Fine–Gray không hiệu chỉnh biến nhiễu (SHR thô)"),
        *[x for x in hs["tra_loi_G4"] if x[0] not in (r"^gia dinh", r"kich ban cu the")]]
    ts_ct = {"loai_dac_thu": "canh_tranh", "thoi_gian": "thoi_gian_den_bien_co", "su_kien": "ket_cuc_theo_doi",
             "nhom": "ppi_dai_han", "covariates": ["tuoi", "corticoid", "loang_xuong"], "moc_cif": p["moc_cif"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Gãy xương khi có tử vong cạnh tranh: SHR hiệu chỉnh (Fine–Gray)", "tham_so": ts_ct},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_tho", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Mô hình Fine–Gray không hiệu chỉnh biến nhiễu",
                 "mo_ta": "Độ nhạy: SHR thô (Fine–Gray không hiệu chỉnh)", "ke_thua": True,
                 "tham_so": {"covariates": []}}]
    don_vi = "SHR hiệu chỉnh (Fine–Gray)"
    hs["dien_giai"] = {
        "bang": [_dong("Gãy xương khi có tử vong cạnh tranh", don_vi, "ct_shr", "G6",
                       "Tăng hazard dưới phân phối — đọc cùng tỷ lệ mắc tích luỹ theo nhóm"),
                 _dong("Gãy xương — hazard theo nguyên nhân", "HR theo nguyên nhân (Cox)", "ct_hr_nn", "G6",
                       "Hướng nguyên nhân; gần SHR khi tử vong không khác giữa hai nhóm"),
                 _dong("Nhóm nhỏ: nữ", "SHR hiệu chỉnh", "ct_shr", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", "SHR hiệu chỉnh", "ct_shr", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: SHR thô", "SHR (Fine–Gray không hiệu chỉnh)", "ct_shr", "G6_DN_tho",
                       "Gần SHR hiệu chỉnh khi nhiễu đo được ít")],
        "muc_2": ("Dùng PPI kéo dài đi kèm hazard dưới phân phối của gãy xương cao hơn (SHR hiệu chỉnh {ct_shr}; KTC "
                  "95% {ct_shr_duoi}–{ct_shr_tren}; p = {ct_shr_p}), với {ct_bien_co} ca gãy xương và {ct_canh_tranh} "
                  "ca tử vong trước gãy xương trong {n} người. Tỷ lệ mắc tích luỹ gãy xương ở tháng 36 là "
                  "{ct_cif1_cuoi}% ở nhóm dùng PPI kéo dài so với {ct_cif0_cuoi}% ở nhóm không dùng — đây là nguy cơ "
                  "tuyệt đối đã tính tử vong cạnh tranh, khác 1 − Kaplan–Meier. HR theo nguyên nhân của gãy xương là "
                  "{ct_hr_nn} (KTC 95% {ct_hr_nn_duoi}–{ct_hr_nn_tren}). Hai trục được báo tách riêng: ý nghĩa thống "
                  "kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Ước lượng cùng chiều với phân tích gộp quan sát của Zhou và cộng sự (2016): gãy xương mọi vị trí RR "
                  "1,33 (KTC 95% 1,15–1,54) ở người dùng PPI (PMID 26462494). Bài đó báo RR từ các nghiên cứu không "
                  "mô hình hoá tử vong cạnh tranh, nên chỉ đối chiếu chiều và độ lớn."),
        "muc_4": ("Điểm mạnh: mô hình hoá tử vong là biến cố cạnh tranh, báo cả SHR lẫn HR theo nguyên nhân như "
                  "khuyến cáo (Latouche 2013, PMID 23415868), cỡ mẫu {n} người. Hạn chế: nhiễu do chỉ định và nhiễu "
                  "tồn dư của thiết kế hồi cứu có thể làm SHR cao hơn thực tế; SHR gộp tác động lên cả gãy xương lẫn "
                  "tử vong nên không đọc theo hướng nguyên nhân; ước lượng dựa trên giả định hazard dưới phân phối tỷ "
                  "lệ; kết quả chỉ khái quát cho người từ 60 tuổi khám ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: cân nhắc rà soát chỉ định PPI kéo dài ở người cao tuổi có nguy cơ gãy xương; "
                  "chưa đủ để đổi khuyến cáo khi chưa có thử nghiệm ngừng thuốc. Hướng tiếp: thuần tập nhiều cơ sở có "
                  "dữ liệu mật độ xương.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {n} người ({ct_bien_co} ca gãy xương, {ct_canh_tranh} ca tử vong "
                                            "trước gãy xương), dùng PPI kéo dài đi kèm hazard dưới phân phối của gãy "
                                            "xương cao hơn: SHR hiệu chỉnh {ct_shr} (KTC 95% {ct_shr_duoi}–"
                                            "{ct_shr_tren}). Tỷ lệ mắc tích luỹ gãy xương ở tháng 36 là "
                                            "{ct_cif1_cuoi}% ở nhóm dùng PPI kéo dài và {ct_cif0_cuoi}% ở nhóm không "
                                            "dùng."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, dùng PPI kéo dài liên quan với nguy cơ "
                                            "tuyệt đối gãy xương cao hơn khi đã tính tử vong cạnh tranh."),
        r"khong chua ket cuc phu": ("Tử vong trước gãy xương: HR theo nguyên nhân {ct_hr_tv} (KTC 95% "
                                    "{ct_hr_tv_duoi}–{ct_hr_tv_tren}). Tỷ lệ mắc tích luỹ gãy xương ở tháng 12, 24 và "
                                    "36 lần lượt là {ct_cif0_moc} ở nhóm không dùng và {ct_cif1_moc} ở nhóm dùng PPI "
                                    "kéo dài"),
        r"mesh terms": "Proton Pump Inhibitors; Fractures, Bone; Aged; Risk Assessment; Proportional Hazards Models"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "PPI kéo dài và nguy cơ gãy xương khi có tử vong cạnh tranh",
        "ly_do": ("Phân tích nguy cơ cạnh tranh theo SAP, SHR hiệu chỉnh {ct_shr} (KTC 95% "
                  "{ct_shr_duoi}–{ct_shr_tren}). Còn vài điểm trình bày."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                      ("Kết quả — tỷ lệ mắc tích luỹ", "Thêm đường Aalen–Johansen theo nhóm và số người còn nguy cơ "
                                                       "theo mốc"),
                      ("Phương pháp — giả định", "Báo kiểm định hazard dưới phân phối tỷ lệ")],
        "cau_hoi": ["Tử vong trước gãy xương có khác giữa hai nhóm không và điều đó ảnh hưởng SHR thế nào?",
                    "Vì sao chọn SHR làm ước lượng chính thay cho HR theo nguyên nhân?"]}
    hs["tham_so_G8"] = {**hs["tham_so_G8"], "primary_outcome": ket_cuc}
    ct["ho_so_tron_vong"] = hs
    return ct


#: 17/12/2026 (loại 8/23 — ca–thuần tập): tham số MÔ PHỎNG. Thuần tập nguồn N = 14.000 người từ 60 tuổi; tỷ lệ gãy xương
#: trong 36 tháng p_D = 0,08 (giả định, chưa có số liệu tại cơ sở); tỷ lệ dùng PPI kéo dài γ = 0,3 (giả định); HR 1,33
#: lấy từ RR 1,33 của Zhou 2016 (PMID 26462494). Bộ tính `co_mau_bien_the.co_mau_ca_thuan_tap` (Hu 2014, PMID 24889145,
#: L = 1; α 0,05; lực 0,80) ⇒ tiểu thuần tập 768 người (tỷ lệ chọn 5,5%) cùng khoảng 1059 ca ngoài tiểu thuần tập — 1827
#: người đo phơi nhiễm, dự kiến 1120 ca. Bộ sinh `gia_lap_tron_vong._sinh_ca_thuan_tap`: hazard mũ theo phơi nhiễm và
#: tuổi, corticoid, loãng xương (phơi nhiễm độc lập hiệp biến ⇒ HR có điều kiện 1,33), 5% mất dấu, kiểm duyệt
#: ở 36 tháng.
CA_THUAN_TAP = {"n_thuan_tap": 14000, "p_d": 0.08, "ty_le_nhom": 0.3, "hr": 1.33, "n": 1827, "n_tieu": 768,
                "ca_ngoai": 1059, "so_ca": 1120, "toi_da": 36, "mat_dau": 0.05,
                "he_so": {"tuoi": 0.03, "corticoid": 0.5, "loang_xuong": 0.6}}


def _ca_thuan_tap(sc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """CA–THUẦN TẬP (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «case_cohort», STROBE 2007 của mã chuỗi thuần tập +
    khuyến nghị báo cáo ca–thuần tập Sharp 2014 (PMID 24972092), phải đi trọn G0 → G10 trên CI).

    Kế thừa thuần tập PPI–gãy xương phân tích sống còn (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc,
    `nen_g0_tu`; tiêu đề riêng `tieu_de`). Bản gốc trích phơi nhiễm cho mọi người; ở đây thời lượng dùng PPI và tỷ lệ số
    ngày có thuốc phải trích TAY từ đơn cấp phát nhiều năm — tốn kém nếu làm cho 14.000 người. Thuần tập nguồn xác định
    ngày vào, ngày kết thúc theo dõi và MỌI ca gãy xương từ hồ sơ điện tử; phơi nhiễm và hiệp biến chỉ trích cho tiểu
    thuần tập ngẫu nhiên đơn (chọn lúc vào, không phụ thuộc biến cố) cùng mọi ca. Phân tích chính Cox có trọng số
    Prentice, độ nhạy Barlow, sai số chuẩn vững theo người (Barlow 1999, PMID 10580779; Therneau & Li 1999, PMID
    10408179). Khối `gate_params.G1.bien_the_thiet_ke` mã «case_cohort» ⇒ G3 theo bộ tính Hu 2014. Số liệu MÔ PHỎNG."""
    p = CA_THUAN_TAP
    ct = _sao(sc, id_test="cohort_ca_thuan_tap", goc="thuan_tap_phoi_nhiem", nen_g0_tu="thuan_tap_song_con",
              mo_ta=("Ca–thuần tập trong thuần tập hồi cứu (tiểu thuần tập ngẫu nhiên đơn cùng mọi ca, Cox có trọng số "
                     "Prentice/Barlow)"),
              tieu_de=("Sử dụng thuốc ức chế bơm proton kéo dài và thời gian đến gãy xương ở người từ 60 tuổi điều trị "
                       "ngoại trú: nghiên cứu ca–thuần tập"),
              bien_the={"ca_thuan_tap": {"thoi_gian": "thoi_gian_den_gay", "bien_co": "gay_xuong",
                                         "tieu_thuan_tap": "tieu_thuan_tap", **{k: p[k] for k in (
                                             "n_thuan_tap", "n_tieu", "p_d", "ty_le_nhom", "hr", "toi_da", "mat_dau",
                                             "he_so")}}})
    bs = ct["bien_so"]
    bs["bo_bien"] = list(bs["bo_bien"]) + [
        ("tieu_thuan_tap", "radio", "Thuộc tiểu thuần tập ngẫu nhiên (PHẦN MẪU)",
         "0, Không — ca ngoài tiểu thuần tập | 1, Có — chọn ngẫu nhiên vào tiểu thuần tập lúc vào", "", "", "")]
    bs["ma_tran"] = [d for d in bs["ma_tran"] if d[3] != "so_thang_ppi"] + [
        ("1", "Số tháng dùng PPI liên tục trước ngày bắt đầu theo dõi", "mo_ta", "so_thang_ppi", "lien_tuc", "PN2",
         "Đơn thuốc cấp phát (trích tay)", "Đặc điểm nền (Bảng 1)"),
        ("1", "Thuộc tiểu thuần tập ngẫu nhiên (1 = tiểu thuần tập, 0 = ca ngoài tiểu thuần tập)", "tieu_thuan_tap",
         "tieu_thuan_tap", "nhi_phan", "TT1", "Sổ chọn tiểu thuần tập (số ngẫu nhiên trên danh sách thuần tập)", "§4")]
    bs["ma_tran"] = [(*d[:6], "Đơn thuốc cấp phát (trích tay)", *d[7:]) if d[3] == "ppi_dai_han" else d
                     for d in bs["ma_tran"]]
    g1, g3 = ct["pi"]["G1"], ct["pi"]["G3"]
    g1.update({
        "design_rationale": vi("Câu hỏi tác hại (G0 harm) trên hồ sơ ngoại trú có sẵn — thuần tập hồi cứu 14.000 "
                               "người; thời lượng dùng PPI và tỷ lệ số ngày có thuốc phải trích tay từ đơn cấp phát "
                               "nhiều năm nên làm cho toàn thuần tập tốn kém — thiết kế ca–thuần tập chỉ trích phơi "
                               "nhiễm cho tiểu thuần tập ngẫu nhiên và mọi ca gãy xương, vẫn ước lượng tỷ số hazard "
                               "của toàn thuần tập"),
        "population": ("Thuần tập nguồn: người từ 60 tuổi điều trị ngoại trú, có ít nhất 2 lần khám trong năm trước "
                       "ngày bắt đầu theo dõi; mẫu ca–thuần tập gồm tiểu thuần tập ngẫu nhiên và mọi ca gãy xương"),
        "objectives": ["Ước lượng tỷ số hazard gãy xương của dùng thuốc ức chế bơm proton kéo dài so với không dùng ở "
                       "người từ 60 tuổi điều trị ngoại trú, bằng thiết kế ca–thuần tập trong thuần tập hồi cứu"],
        "data_collection_method": ("Trích hồ sơ bệnh án điện tử: ngày bắt đầu, kết thúc theo dõi và gãy xương xác định "
                                   "cho toàn thuần tập nguồn; phơi nhiễm PPI và hiệp biến trích tay theo cùng phiếu, "
                                   "cùng định nghĩa cho tiểu thuần tập và mọi ca, người trích không biết tình "
                                   "trạng ca"),
        "sampling_design": ["khac:tiểu thuần tập chọn ngẫu nhiên đơn từ toàn thuần tập nguồn lúc vào; mọi ca gãy xương "
                            "của thuần tập"],
        "study_schema_timeline": ("Xác định thuần tập nguồn và ngày bắt đầu theo dõi → chọn tiểu thuần tập ngẫu nhiên "
                                  "lúc vào → theo dõi 3 năm qua hồ sơ, xác định mọi ca gãy xương → trích phơi nhiễm và "
                                  "hiệp biến cho tiểu thuần tập và mọi ca"),
        "bias_controls": [*_sai_lech(g1, nhieu=(
            "Hiệu chỉnh đa biến theo DAG (tuổi, corticoid toàn thân, loãng xương trước đó) trong mô hình Cox có trọng "
            "số; phân tích độ nhạy HR thô, không hiệu chỉnh"))[:3], {
            "sai_lech": ("Sai lệch chọn tiểu thuần tập (chọn phụ thuộc tình trạng bệnh hoặc loại người về sau thành "
                         "ca)"),
            "bien_phap": ("Chọn tiểu thuần tập bằng số ngẫu nhiên trên danh sách toàn thuần tập lúc vào, trước khi xác "
                          "định ca; giữ cả người về sau thành ca; Cox có trọng số Prentice (chính) và Barlow (độ "
                          "nhạy) với sai số chuẩn vững theo người"),
            "chieu": "Chọn tiểu thuần tập không ngẫu nhiên làm tỷ số hazard lệch, chiều không xác định trước"}],
        "bien_the_thiet_ke": {
            "ma": "case_cohort",
            "ly_do": ("Phơi nhiễm (thời lượng dùng PPI, tỷ lệ số ngày có thuốc) phải trích tay từ đơn cấp phát nhiều "
                      "năm — làm cho toàn thuần tập 14.000 người tốn kém; ca–thuần tập chỉ trích cho tiểu thuần tập "
                      "ngẫu nhiên và mọi ca, vẫn ước lượng tỷ số hazard của thuần tập nguồn"),
            "thuan_tap_nguon": ("Người từ 60 tuổi điều trị ngoại trú tại phòng khám, có ít nhất 2 lần khám trong năm "
                                "trước ngày bắt đầu theo dõi, dữ liệu 2020-01 đến 2025-12; theo dõi qua hồ sơ từ ngày "
                                "bắt đầu đến gãy xương, tử vong, mất dấu hoặc 3 năm; số người trước và sau tiêu chí "
                                "loại báo ở sơ đồ luồng"),
            "dinh_nghia_ca": ("Ca là gãy xương mới có phim X-quang xác nhận trong thời gian theo dõi; xác định cho "
                              "TOÀN thuần tập nguồn bằng mã chẩn đoán đối chiếu phim, cả trong lẫn ngoài tiểu "
                              "thuần tập"),
            "chon_tieu_thuan_tap": ("Mẫu ngẫu nhiên đơn 768 người (tỷ lệ chọn 5,5%) từ danh sách toàn thuần tập lúc "
                                    "vào, bằng số ngẫu nhiên sinh trước khi xác định ca — gồm cả người về sau thành "
                                    "ca; cỡ theo lực của Cox có trọng số (Hu 2014)"),
            "phoi_nhiem_cung_cach_do": ("Phơi nhiễm PPI (≥ 80% số ngày có thuốc trong 12 tháng) và hiệp biến trích "
                                        "tay từ đơn cấp phát trước ngày bắt đầu theo dõi, cùng phiếu, cùng người "
                                        "trích cho tiểu thuần tập và mọi ca; người trích không biết tình trạng ca"),
            "trong_so_sai_so_vung": ("Cox có trọng số Prentice cho phân tích chính và Barlow (nghịch đảo tỷ lệ chọn "
                                     "768/14.000) cho độ nhạy; sai số chuẩn vững theo người (Barlow 1994; Therneau & "
                                     "Li 1999); trùng thời điểm theo Breslow"),
            "kiem_hazard_ti_le": ("Tương tác phơi nhiễm × log thời gian trong mô hình Cox có trọng số, kiểm Wald với "
                                  "sai số chuẩn vững"),
            "mo_ta_phan_mau": ("Báo số người của thuần tập nguồn, tiểu thuần tập, ca trong và ngoài tiểu thuần tập "
                               "trước và sau tiêu chí loại, tỷ lệ chọn; đặc điểm nền theo nhóm phơi nhiễm trong "
                               "tiểu thuần tập; tỷ suất gãy xương theo nhóm trên 1000 người–tháng"),
            "co_mau": {
                "phuong_phap": ("Hu 2014 — lực của Cox có trọng số cho thiết kế ca–thuần tập (L = 1 tầng): cỡ tiểu "
                                "thuần tập theo N thuần tập nguồn, tỷ lệ biến cố p_D, tỷ lệ phơi nhiễm γ và HR"),
                "nguon": ("PMID 24889145 (Hu 2014); PMID 15606422 (Cai & Zeng 2004); HR 1,33 lấy từ RR 1,33 của Zhou "
                          "2016 (PMID 26462494); p_D 0,08 và γ 0,3 giả định, chưa có số liệu tại cơ sở"),
                "ket_qua": (f"{p['n']} người đo phơi nhiễm — tiểu thuần tập {p['n_tieu']} người cùng khoảng "
                            f"{p['ca_ngoai']} ca ngoài tiểu thuần tập; lực 80,0%"),
                "tham_so": {"n_thuan_tap": p["n_thuan_tap"], "p_d": p["p_d"], "ty_le_nhom": p["ty_le_nhom"],
                            "hr": p["hr"], "n": p["n"], "alpha": 0.05, "luc": 0.80}}}})
    g1["estimand"] = {**g1["estimand"],
                      "population": "Thuần tập nguồn người từ 60 tuổi điều trị ngoại trú tại cơ sở",
                      "population_summary_measure": ("Tỷ số hazard (HR) hiệu chỉnh của thuần tập nguồn, ước lượng bằng "
                                                     "Cox có trọng số Prentice")}
    for k in ("p0", "p0_source", *_TY_LE_HAI_NHOM):
        g3.pop(k, None)
    g3.update({"effect_type": "HR", "effect_size": p["hr"], "p_event": p["p_d"], "dropout": 0.0,
               "dropout_source": vi("Không bù bỏ cuộc — ngày theo dõi và gãy xương xác định từ hồ sơ điện tử cho toàn "
                                    "thuần tập; người mất dấu được kiểm duyệt ở lần khám cuối, không rời mẫu"),
               "p_event_source": vi("Giả định 8% người của thuần tập có gãy xương trong 36 tháng — chưa có số liệu tại "
                                    "cơ sở"),
               "confirmed_n": p["n"], "software": "run_g3_auto.py (bộ tính ca–thuần tập Hu 2014)",
               "confirmed_n_method": vi(f"{p['n']} người đo phơi nhiễm theo Hu 2014 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau): tiểu thuần tập "
                                        f"{p['n_tieu']} người cùng khoảng {p['ca_ngoai']} ca ngoài tiểu thuần tập")})
    hs = copy.deepcopy(sc["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "PPI kéo dài và gãy xương ở người cao tuổi (ca–thuần tập)"}
    hs["tra_loi_G4"] = [
        (r"^gia dinh", "Hazard tỷ lệ của Cox có trọng số — kiểm bằng tương tác phơi nhiễm × log thời gian (Wald "
                       "vững); EPV ≥ 10 tính trên số ca"),
        (r"kich ban cu the", "Mô hình Cox có trọng số không hiệu chỉnh biến nhiễu (HR thô)"),
        *[x for x in hs["tra_loi_G4"] if x[0] not in (r"^gia dinh", r"kich ban cu the")]]
    ts_ct = {"loai_dac_thu": "ca_thuan_tap", "thoi_gian": "thoi_gian_den_gay", "bien_co": "gay_xuong",
             "tieu_thuan_tap": "tieu_thuan_tap", "nhom": "ppi_dai_han", "n_thuan_tap": p["n_thuan_tap"],
             "covariates": ["tuoi", "corticoid", "loang_xuong"], "phuong_phap_chinh": "prentice"}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Thời gian đến gãy xương: HR hiệu chỉnh (Cox có trọng số Prentice)", "tham_so": ts_ct},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_tho", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Mô hình Cox có trọng số không hiệu chỉnh biến nhiễu",
                 "mo_ta": "Độ nhạy: HR thô (Cox có trọng số không hiệu chỉnh)", "ke_thua": True,
                 "tham_so": {"covariates": []}}]
    hs["dien_giai"] = {
        "bang": [_dong("Thời gian đến gãy xương", "HR hiệu chỉnh (Cox có trọng số Prentice)", "ctt_hr", "G6",
                       "Tăng nguy cơ tức thời — đọc cùng tỷ suất gãy xương theo nhóm"),
                 _dong("Thời gian đến gãy xương", "HR hiệu chỉnh (Cox có trọng số Barlow — độ nhạy)", "ctt_hr_phu",
                       "G6", "Gần HR Prentice khi cách đặt trọng số không đổi kết luận"),
                 _dong("Nhóm nhỏ: nữ", "HR hiệu chỉnh", "ctt_hr", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", "HR hiệu chỉnh", "ctt_hr", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: HR thô", "HR (Cox có trọng số không hiệu chỉnh)", "ctt_hr", "G6_DN_tho",
                       "Gần HR hiệu chỉnh khi nhiễu đo được ít")],
        "muc_2": ("Dùng PPI kéo dài đi kèm nguy cơ tức thời gãy xương cao hơn (HR hiệu chỉnh {ctt_hr}; KTC 95% "
                  "{ctt_hr_duoi}–{ctt_hr_tren}; p = {ctt_hr_p}), ước lượng trên tiểu thuần tập {ctt_n_tieu} người "
                  "(tỷ lệ chọn {ctt_ty_le_chon}% của thuần tập {ctt_n_thuan_tap} người) cùng {ctt_n_ca} ca gãy xương. "
                  "Tỷ suất gãy xương là {ctt_ty_suat1} so với {ctt_ty_suat0} trên 1000 người–tháng ở nhóm dùng và "
                  "không dùng PPI kéo dài; trọng số Barlow cho HR {ctt_hr_phu} (KTC 95% {ctt_hr_phu_duoi}–"
                  "{ctt_hr_phu_tren}). Hai trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn "
                  "lâm sàng."),
        "muc_3": ("Ước lượng cùng chiều với phân tích gộp quan sát của Zhou và cộng sự (2016): gãy xương mọi vị trí RR "
                  "1,33 (KTC 95% 1,15–1,54) ở người dùng PPI (PMID 26462494). Thước đo khác (RR so với HR) nên chỉ đối "
                  "chiếu chiều và độ lớn."),
        "muc_4": ("Điểm mạnh: ca xác định cho toàn thuần tập nguồn, tiểu thuần tập chọn ngẫu nhiên trước khi biết ca, "
                  "phân tích Cox có trọng số với sai số chuẩn vững theo người; chỉ trích tay phơi nhiễm cho {n} người "
                  "thay vì toàn thuần tập. Hạn chế: kém hiệu quả hơn phân tích toàn thuần tập; nhiễu do chỉ định và "
                  "nhiễu tồn dư của thiết kế hồi cứu có thể làm HR cao hơn thực tế; tử vong là biến cố cạnh tranh "
                  "chưa mô hình hoá; kết quả chỉ khái quát cho người từ 60 tuổi khám ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: cân nhắc rà soát chỉ định PPI kéo dài ở người cao tuổi có nguy cơ gãy xương; "
                  "chưa đủ để đổi khuyến cáo khi chưa có thử nghiệm ngừng thuốc. Hướng tiếp: thuần tập nhiều cơ sở có "
                  "dữ liệu mật độ xương.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {ctt_n_ca} ca gãy xương và tiểu thuần tập {ctt_n_tieu} người của "
                                            "thuần tập {ctt_n_thuan_tap} người, dùng PPI kéo dài đi kèm nguy cơ tức "
                                            "thời gãy xương cao hơn: HR hiệu chỉnh {ctt_hr} (KTC 95% {ctt_hr_duoi}–"
                                            "{ctt_hr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, dùng PPI kéo dài liên quan với nguy cơ "
                                            "tức thời gãy xương cao hơn trong thiết kế ca–thuần tập."),
        r"khong chua ket cuc phu": "{kc_phu_khong_phan_tich}",
        r"mesh terms": ("Proton Pump Inhibitors; Fractures, Bone; Aged; Case-Cohort Studies; Proportional Hazards "
                         "Models")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"], "thiet_ke": "Ca–thuần tập trong thuần tập hồi cứu",
        "ten_bai": "PPI kéo dài và gãy xương ở người cao tuổi: nghiên cứu ca–thuần tập",
        "ly_do": ("Phân tích ca–thuần tập theo SAP, HR hiệu chỉnh {ctt_hr} (KTC 95% {ctt_hr_duoi}–{ctt_hr_tren}) bằng "
                  "Cox có trọng số Prentice. Còn vài điểm trình bày."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                      ("Kết quả — phần mẫu", "Thêm sơ đồ số người của thuần tập nguồn, tiểu thuần tập, ca trong và "
                                             "ngoài tiểu thuần tập"),
                      ("Phương pháp — giả định", "Báo kiểm định hazard tỷ lệ của mô hình có trọng số")],
        "cau_hoi": ["Tiểu thuần tập được chọn trước hay sau khi xác định ca, và có gồm người về sau thành ca không?",
                    "Vì sao chọn trọng số Prentice cho phân tích chính?"]}
    hs["tham_so_G8"] = {**hs["tham_so_G8"], "primary_outcome": "Thời gian đến gãy xương đầu tiên"}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        "bias_risks": ("Nhiễu do chỉ định PPI; sai lệch phân loại phơi nhiễm từ đơn cấp phát; chọn tiểu thuần tập "
                       "không ngẫu nhiên; mất theo dõi"),
        "bias_controls": ("Tiểu thuần tập chọn ngẫu nhiên đơn lúc vào, gồm cả người về sau thành ca; phơi nhiễm trích "
                          "cùng phiếu cho tiểu thuần tập và ca, người trích không biết tình trạng ca; Cox có trọng số "
                          "Prentice hiệu chỉnh theo DAG, độ nhạy Barlow và HR thô"),
        "summary": ("Bối cảnh: PPI được kê kéo dài phổ biến ở người cao tuổi. Mục tiêu: ước lượng tỷ số hazard gãy "
                    "xương của dùng PPI kéo dài. Phương pháp: ca–thuần tập trong thuần tập hồi cứu 14.000 người, tiểu "
                    "thuần tập ngẫu nhiên cùng mọi ca gãy xương, Cox có trọng số Prentice ước lượng HR hiệu chỉnh."),
        "limitations": ("Một cơ sở ngoại trú; phơi nhiễm từ đơn cấp phát (không đo tuân thủ); kém hiệu quả hơn phân "
                        "tích toàn thuần tập; tử vong cạnh tranh chưa mô hình hoá")})
    hs["dac_ta_G10"] = g10
    ct["ho_so_tron_vong"] = hs
    return ct


#: 06/12/2026 (M3): tham số kịch bản IPTW — N theo `co_mau_bien_the.co_mau_iptw` (p0 0,08, RR 1,33 ⇒ p1 0,1064; tỷ lệ
#: điều trị 0,3; c-statistic 0,70; ATE; α 0,05; lực 0,80 ⇒ 5653 người, VIF 1,275), bù 10% hồ sơ thiếu ⇒ 6282. Bộ sinh
#: `gia_lap_tron_vong._sinh_diem_xu_huong`: điều trị và kết cục cùng phụ thuộc tuổi, corticoid, loãng xương (nhiễu do
#chỉ : định), RR điều kiện 1,33.
DIEM_XU_HUONG = {"n_phan_tich": 5653, "n_tuyen": 6282, "ty_le_dieu_tri": 0.3, "c": 0.70, "p0": 0.08, "rr": 1.33,
                 "p1": 0.1064, "bo_hs": 0.10,
                 "he_so_xu_huong": {"tuoi": 0.04, "corticoid": 0.9, "loang_xuong": 0.7},
                 "he_so_ket_cuc": {"tuoi": 0.02, "corticoid": 0.5, "loang_xuong": 0.6}}


def _diem_xu_huong(coh: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THUẦN TẬP PHÂN TÍCH BẰNG IPTW (06/12/2026 — bác sĩ duyệt phương án (b) của đánh giá cổng G6: «Mỗi họ là một PR:
    hàm phân tích + họ trong HO_SAP/_HO_SCRIPT + kịch bản giả lập trọn vòng + kiểm chéo R» — họ diem_xu_huong, M3).

    Kế thừa thuần tập PPI–gãy xương (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc). Bản gốc hiệu chỉnh nhiễu bằng
    hồi quy Poisson vững (RR có điều kiện); ở đây cùng câu hỏi tác hại được trả lời bằng trọng số nghịch đảo xác suất
    điều trị theo điểm xu hướng: điểm xu hướng là xác suất được kê PPI kéo dài theo tuổi, corticoid toàn thân, loãng
    xương (biến gây nhiễu định trước trên DAG); ước lượng chính là hiệu nguy cơ biên có trọng số (ATE), báo kèm RR/OR có
    trọng số, cân bằng (|SMD| < 0,1), chồng lấn và cỡ mẫu hiệu dụng. Bộ sinh dữ liệu tạo nhiễu do chỉ định thật (điều
    trị và kết cục cùng phụ thuộc ba biến). Khối `gate_params.G1.bien_the_thiet_ke` mã «propensity_weighting» ⇒ G3 theo
    bộ tính Austin 2021 (N_RCT × VIF). Mọi số liệu là MÔ PHỎNG."""
    p = DIEM_XU_HUONG
    hb = ["tuoi", "corticoid", "loang_xuong"]
    dx = {"nhom": "ppi_dai_han", "ket_cuc": "gay_xuong_3nam", "ty_le_dieu_tri": p["ty_le_dieu_tri"],
          "he_so_xu_huong": dict(p["he_so_xu_huong"]), "he_so_ket_cuc": dict(p["he_so_ket_cuc"]), "p0": p["p0"],
          "rr": p["rr"]}
    ct = _sao(coh, id_test="cohort_iptw", goc="thuan_tap_phoi_nhiem", nen_g0_tu="thuan_tap_phoi_nhiem",
              mo_ta="Thuần tập hồi cứu, trọng số nghịch đảo xác suất điều trị theo điểm xu hướng (IPTW, ATE)",
              tieu_de=("Sử dụng thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương ở người từ 60 tuổi điều trị ngoại "
                       "trú: nghiên cứu thuần tập hồi cứu với trọng số nghịch đảo xác suất điều trị theo điểm xu "
                       "hướng"),
              bien_the={"diem_xu_huong": dx})
    # định nghĩa thay thế LIÊN TỤC của phơi nhiễm (so_thang_ppi, SAP §9 của gốc) chỉ chạy được với hồi quy — IPTW cần
    # nhóm nhị phân ⇒ khai lại là biến mô tả Bảng 1 (cùng cách kịch bản nguy cơ cạnh tranh); bộ sinh dữ liệu vẫn sinh
    # số tháng SAU nhóm phơi nhiễm đã tạo lại nên hai biến nhất quán (≥ 12 tháng ⇔ dùng PPI kéo dài)
    bs = ct["bien_so"]
    bs["ma_tran"] = [d for d in bs["ma_tran"] if d[3] != "so_thang_ppi"] + [
        ("1", "Số tháng dùng PPI liên tục trước ngày bắt đầu theo dõi", "mo_ta", "so_thang_ppi", "lien_tuc", "PN2",
         "Đơn thuốc cấp phát", "Đặc điểm nền (Bảng 1)")]
    g0, g1, g3 = ct["pi"]["G0"], ct["pi"]["G1"], ct["pi"]["G3"]
    g0.update({"hypothesis_h0": ("Nguy cơ gãy xương 3 năm nếu cả quần thể dùng PPI kéo dài bằng nguy cơ nếu cả quần "
                                 "thể không dùng (hiệu nguy cơ biên bằng 0)"),
               "hypothesis_h1": ("Nguy cơ gãy xương 3 năm nếu cả quần thể dùng PPI kéo dài khác nguy cơ nếu cả quần "
                                 "thể không dùng (hiệu nguy cơ biên khác 0)")})
    g1.update({
        "design_rationale": vi("Câu hỏi tác hại (G0 harm) với phơi nhiễm không thể phân bổ ngẫu nhiên — thuần tập hồi "
                               "cứu từ hồ sơ có sẵn; người được kê PPI kéo dài thường lớn tuổi hơn, dùng corticoid và "
                               "đã loãng xương (nhiễu do chỉ định), nên cân bằng hai nhóm bằng trọng số nghịch đảo xác "
                               "suất điều trị theo điểm xu hướng và ước lượng hiệu nguy cơ biên cho cả quần thể"),
        # tỷ số nguy cơ và tỷ số chênh là thước đo khác của CHÍNH kết cục chính (khai ở estimand), không phải kết
        # cục phụ
        "secondary_outcomes": ["Gãy cổ xương đùi trong 3 năm"],
        "bias_controls": _sai_lech(
            g1, nhieu=("Cân bằng tuổi, corticoid toàn thân và loãng xương trước đó bằng trọng số nghịch đảo xác suất "
                       "điều trị, kiểm hiệu chuẩn hoá trước khi xem kết cục; phân tích độ nhạy ước lượng ATT"),
            mat=("Không loại ai theo thời gian theo dõi; báo số người thiếu kết cục theo từng nhóm và so đặc điểm "
                 "nền của họ với người còn lại"))})
    g1["estimand"] = {**g1["estimand"],
                      "population_summary_measure": ("Hiệu nguy cơ biên gãy xương 3 năm có trọng số IPTW (ATE — cả "
                                                     "quần thể nghiên cứu), kèm tỷ số nguy cơ có trọng số")}
    g1["bien_the_thiet_ke"] = {
        "ma": "propensity_weighting",
        "ly_do": ("Phơi nhiễm do bác sĩ chỉ định theo đặc điểm người bệnh (tuổi, corticoid, loãng xương) cũng là yếu "
                  "tố nguy cơ gãy xương — nhiễu do chỉ định; IPTW tạo quần thể giả cân bằng các biến gây nhiễu đo "
                  "được, kiểm được cân bằng trước khi xem kết cục, và cho ước lượng biên đọc được như hiệu nguy cơ "
                  "tuyệt đối"),
        "uoc_luong": ("ATE — hiệu nguy cơ nếu cả quần thể nghiên cứu dùng so với không dùng PPI kéo dài, vì câu "
                      "hỏi rà soát kê PPI áp cho mọi người từ 60 tuổi khám ngoại trú; ATT báo ở phân tích độ nhạy"),
        "mo_hinh_diem_xu_huong": ("Hồi quy logistic của dùng PPI kéo dài theo tuổi (tuyến tính), corticoid toàn thân "
                                  "và loãng xương trước đó — các biến gây nhiễu định trước trên DAG; không đưa biến "
                                  "trung gian hay biến chỉ liên quan điều trị"),
        "can_bang": ("Hiệu chuẩn hoá tuyệt đối có trọng số < 0,1 cho từng biến (Austin 2009); còn lệch ⇒ báo cáo là vi "
                     "phạm giả định, không đổi mô hình sau khi xem kết cục"),
        "chong_lan": ("Báo khoảng điểm xu hướng chung và số người ngoài khoảng, trọng số lớn nhất và cỡ mẫu hiệu dụng "
                      "Kish theo nhóm; không cắt trọng số trong phân tích chính"),
        "co_mau": {
            "phuong_phap": ("Austin 2021 — N = ⌈N_RCT × VIF⌉: N_RCT so sánh hai tỷ lệ phân bổ không bằng nhau (Fleiss "
                            "1980), VIF của trọng số ATE theo tỷ lệ điều trị và c-statistic của mô hình điểm xu hướng"),
            "nguon": ("PMID 34510501 (Austin 2021); PMID 26625475 (Fleiss 1980); p0 8% và RR 1,33 từ Zhou 2016 (PMID "
                      "26462494) ⇒ p1 10,64%; tỷ lệ điều trị 0,3 và c-statistic 0,70 giả định, chưa có số liệu tại cơ "
                      "sở"),
            "ket_qua": f"{p['n_phan_tich']} người phân tích được; lực 80,0%",
            "tham_so": {"ket_cuc": "nhi_phan", "p0": p["p0"], "p1": p["p1"], "ty_le_dieu_tri": p["ty_le_dieu_tri"],
                        "c_statistic": p["c"], "trong_so": "ATE", "n": p["n_phan_tich"], "alpha": 0.05,
                        "luc": 0.80}}}
    for k in _TY_LE_HAI_NHOM:
        g3.pop(k, None)
    g3.update({"powered_for_outcome": g1["primary_outcome"]["name"], "confirmed_n": p["n_tuyen"], "dropout": p["bo_hs"],
               "software": "run_g3_auto.py (bộ tính điểm xu hướng IPTW — Austin 2021)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Austin 2021 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù 10% hồ sơ thiếu dữ liệu theo "
                                        f"dõi ⇒ {p['n_tuyen']} hồ sơ")})
    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "PPI kéo dài và gãy xương ở người cao tuổi — phân tích điểm xu hướng"}
    hs["tra_loi_G4"] = [
        (r"^gia dinh", "Cân bằng sau trọng số |SMD| < 0,1 từng biến gây nhiễu; tính dương — điểm xu hướng hai nhóm "
                       "chồng lấn, báo số người ngoài khoảng chung; không có nhiễu không đo được (giả định không kiểm "
                       "được, bàn ở hạn chế)"),
        (r"kich ban cu the", "Ước lượng ATT (trọng số 1 và e/(1 − e)) thay cho ATE"),
        *[x for x in hs["tra_loi_G4"] if x[0] not in (r"^gia dinh", r"kich ban cu the")]]
    ts = {"loai_dac_thu": "diem_xu_huong", "outcome": "gay_xuong_3nam", "nhom": "ppi_dai_han", "covariates": hb,
          "kieu_ket_cuc": "nhi_phan", "uoc_luong": "ATE"}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Nguy cơ gãy xương 3 năm: hiệu nguy cơ biên có trọng số IPTW (ATE)", "tham_so": ts},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_att", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Ước lượng ATT (trọng số 1 và e/(1 − e)) thay cho ATE",
                 "mo_ta": "Độ nhạy: ước lượng ATT (người dùng PPI kéo dài)", "ke_thua": True,
                 "tham_so": {"uoc_luong": "ATT"}}]
    don_vi = "Hiệu nguy cơ có trọng số IPTW (ATE, điểm %)"
    hs["dien_giai"] = {
        "bang": [_dong("Gãy xương mọi vị trí trong 3 năm", don_vi, "dx_rd", "G6",
                       "Nguy cơ tuyệt đối tăng thêm nếu cả quần thể dùng PPI kéo dài"),
                 _dong("Gãy xương mọi vị trí trong 3 năm", "Tỷ số nguy cơ có trọng số IPTW", "dx_rr", "G6",
                       "Tăng nguy cơ tương đối; đọc cùng hiệu nguy cơ"),
                 _dong("Nhóm nhỏ: nữ", don_vi, "dx_rd", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", don_vi, "dx_rd", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: ATT", "Hiệu nguy cơ có trọng số IPTW (ATT, điểm %)", "dx_rd", "G6_DN_att",
                       "Hiệu ứng ở người thực sự được kê PPI kéo dài")],
        "muc_2": ("Sau trọng số IPTW, hai nhóm cân bằng theo tuổi, corticoid và loãng xương (|SMD| lớn nhất "
                  "{dx_smd_max}; cỡ mẫu hiệu dụng {dx_ess1} người ở nhóm dùng PPI kéo dài, {dx_ess0} người ở nhóm "
                  "không dùng). Nếu cả quần thể dùng PPI kéo dài, nguy cơ gãy xương 3 năm cao hơn {dx_rd} điểm phần "
                  "trăm (KTC 95% {dx_rd_duoi}–{dx_rd_tren}; p = {dx_rd_p}) — {dx_pct1}% so với {dx_pct0}% có trọng số; "
                  "tỷ số nguy cơ có trọng số {dx_rr} (KTC 95% {dx_rr_duoi}–{dx_rr_tren}), trong {dx_n} người. Hai trục "
                  "được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": hs["dien_giai"]["muc_3"],
        "muc_4": ("Điểm mạnh: cân bằng các biến gây nhiễu định trước được kiểm trước khi đọc kết cục, ước lượng biên "
                  "đọc được như nguy cơ tuyệt đối, cỡ mẫu {dx_n} người tính theo hệ số phóng đại phương sai của trọng "
                  "số (Austin 2021). Hạn chế: IPTW chỉ cân bằng biến gây nhiễu ĐO ĐƯỢC — nhiễu không đo (thể trạng, "
                  "té ngã, liều PPI) vẫn có thể làm ước lượng cao hơn thực; sai số chuẩn sandwich coi trọng số là cố "
                  "định nên KTC có thể hơi rộng; phân loại phơi nhiễm từ đơn cấp phát; kết quả chỉ khái quát cho "
                  "người từ 60 tuổi khám ngoại trú ở cơ sở tương tự."),
        "muc_5": hs["dien_giai"]["muc_5"]}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {dx_n} người, sau trọng số IPTW (|SMD| lớn nhất {dx_smd_max}), dùng "
                                            "PPI kéo dài đi kèm nguy cơ gãy xương 3 năm cao hơn {dx_rd} điểm phần trăm "
                                            "(KTC 95% {dx_rd_duoi}–{dx_rd_tren}); tỷ số nguy cơ có trọng số {dx_rr} "
                                            "(KTC 95% {dx_rr_duoi}–{dx_rr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, sau cân bằng nhiễu do chỉ định bằng "
                                            "điểm xu hướng, dùng PPI kéo dài liên quan với nguy cơ gãy xương cao hơn; "
                                            "hiệu số tuyệt đối nhỏ. Cần rà chỉ định khi kê PPI kéo dài."),
        r"mesh terms": "Proton Pump Inhibitors; Fractures, Bone; Aged; Propensity Score; Cohort Studies"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "PPI kéo dài và gãy xương ở người từ 60 tuổi — phân tích điểm xu hướng",
        "ly_do": ("IPTW theo SAP đã khoá, cân bằng đạt (|SMD| lớn nhất {dx_smd_max}); hiệu nguy cơ {dx_rd} điểm phần "
                  "trăm (KTC 95% {dx_rd_duoi}–{dx_rd_tren}). Còn vài điểm trình bày."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                      ("Kết quả — cân bằng", "Thêm biểu đồ SMD trước/sau trọng số (love plot) và phân bố điểm xu hướng "
                                             "theo nhóm"),
                      ("Phương pháp — trọng số", "Báo trọng số lớn nhất và lý do không cắt trọng số")],
        "cau_hoi": ["Có biến gây nhiễu quan trọng nào chưa đo (thể trạng, té ngã) và chiều sai lệch dự kiến?",
                    "Vì sao chọn ATE làm ước lượng chính thay cho ATT?"]}
    ct["ho_so_tron_vong"] = hs
    return ct


def _doi_chu_nguoi_dung_moi(hs: Dict[str, Any], nhom_1: str, nhom_0: str) -> None:
    """Hai bài phái sinh của kịch bản IPTW so người MỚI khởi trị; chữ «dùng PPI kéo dài» của bài gốc còn trong bảng
    diễn giải, tên phân tích và Bàn luận làm bài nói sai phơi nhiễm (đọc như phản biện 24/12/2026)."""
    doi = (("nếu cả quần thể dùng PPI kéo dài", f"nếu cả quần thể {nhom_1}"),
           ("người thực sự được kê PPI kéo dài", f"người thực sự {nhom_1}"),
           ("ở nhóm dùng PPI kéo dài", f"ở nhóm {nhom_1}"), ("ở nhóm không dùng", f"ở nhóm {nhom_0}"),
           ("khi kê PPI kéo dài", f"khi {nhom_1}"), ("người dùng PPI kéo dài", f"người {nhom_1}"))

    def _doi(x: Any) -> Any:
        if isinstance(x, str):
            for cu, moi in doi:
                x = x.replace(cu, moi)
            return x
        if isinstance(x, dict):
            return {k: _doi(v) for k, v in x.items()}
        return [_doi(v) for v in x] if isinstance(x, list) else x

    hs["dien_giai"], hs["g6"] = _doi(hs["dien_giai"]), _doi(hs["g6"])


def _mo_phong_tn_dich(dx: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """MÔ PHỎNG THỬ NGHIỆM ĐÍCH bằng dữ liệu quan sát (16/12/2026 — phạm vi mọi loại nghiên cứu: loại
    «target_trial_emulation», chuẩn TARGET 2025, PMID 40903028/40899949, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản IPTW PPI–gãy xương (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của thuần tập gốc, `nen_g0_tu`; tiêu
    đề riêng `tieu_de`), nay đặt câu hỏi dưới dạng ĐỀ CƯƠNG của một thử nghiệm ngẫu nhiên thực dụng giả định (Hernán &
    Robins 2016, PMID 26994063) rồi ánh xạ từng thành phần sang hồ sơ điện tử: người MỚI khởi trị (khoảng rửa thuốc 12
    tháng) thay cho người đang dùng, mốc 0 trùng lúc đủ tiêu chuẩn – phân nhóm – bắt đầu theo dõi (tránh sai lệch thời
    gian bất tử), bỏ tiêu chuẩn loại dựa trên thông tin sau mốc 0 («theo dõi < 6 tháng» của gốc), hai chiến lược phân
    biệt được ngay tại mốc 0 (không khoảng ân hạn, không cần nhân bản), tương phản theo ý định điều trị đo bằng hiệu
    nguy cơ và tỷ số nguy cơ có trọng số IPTW (bộ máy `propensity_weighting`). Mỗi cặp «đặc tả | mô phỏng» của TARGET
    mục 6–7 là một mục sổ biến thể, in ĐÚNG phần chuẩn chấm. Mọi số liệu là MÔ PHỎNG."""
    tt = _sao(dx, id_test="cohort_mo_phong_thu_nghiem_dich", nen_g0_tu="thuan_tap_phoi_nhiem",
              mo_ta=("Mô phỏng thử nghiệm đích bằng hồ sơ điện tử (người mới khởi trị PPI, tương phản theo ý định điều "
                     "trị, IPTW — TARGET 2025)"),
              tieu_de=("Khởi trị thuốc ức chế bơm proton và nguy cơ gãy xương ở người từ 60 tuổi điều trị ngoại trú: "
                       "mô phỏng thử nghiệm đích bằng dữ liệu hồ sơ điện tử"))
    # phơi nhiễm = chiến lược tại mốc 0; số tháng có thuốc SAU mốc 0 chỉ mô tả tuân thủ (TARGET 7b), không phân nhóm
    bs = tt["bien_so"]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "ppi_dai_han", (
        "1", "Khởi trị thuốc ức chế bơm proton tại mốc 0", "phoi_nhiem", "ppi_dai_han", "nhi_phan", "PN1",
        "Đơn cấp mã ATC A02BC tại lần khám mốc 0", "§4"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "so_thang_ppi", (
        "1", "Số tháng có thuốc ức chế bơm proton tính từ mốc 0 (mô tả tuân thủ chiến lược)", "mo_ta", "so_thang_ppi",
        "lien_tuc", "PN2", "Đơn thuốc cấp phát", "Đặc điểm nền (Bảng 1)"))
    bs["bo_bien"] = [(b[0], b[1], "Khởi trị PPI tại lần khám mốc 0 (PHƠI NHIỄM)", *b[3:]) if b[0] == "ppi_dai_han"
                     else (b[0], b[1], "Số tháng có thuốc PPI tính từ mốc 0 (mô tả tuân thủ)", *b[3:])
                     if b[0] == "so_thang_ppi" else b for b in bs["bo_bien"]]
    g0, g1 = tt["pi"]["G0"], tt["pi"]["G1"]
    g0.update({"intervention": ("Khởi trị thuốc ức chế bơm proton tại lần khám đủ tiêu chuẩn (chiến lược 1 của thử "
                                "nghiệm đích)"),
               "comparison": "Không khởi trị thuốc ức chế bơm proton tại lần khám đó (chiến lược 2)",
               "hypothesis_h0": ("Nguy cơ gãy xương 3 năm nếu cả quần thể được khởi trị PPI bằng nguy cơ nếu cả quần "
                                 "thể không khởi trị (hiệu nguy cơ biên bằng 0)"),
               "hypothesis_h1": ("Nguy cơ gãy xương 3 năm nếu cả quần thể được khởi trị PPI khác nguy cơ nếu cả quần "
                                 "thể không khởi trị (hiệu nguy cơ biên khác 0)"),
               "expected_direction": "Chiến lược khởi trị PPI có nguy cơ gãy xương cao hơn"})
    g1.update({
        "design_rationale": vi("Câu hỏi tác hại (G0 harm) cần câu trả lời nhân quả, nhưng thử nghiệm ngẫu nhiên phân "
                               "bổ khởi trị PPI để đo gãy xương không khả thi; câu hỏi được đặc tả thành đề cương của "
                               "một thử nghiệm đích thực dụng rồi mô phỏng bằng hồ sơ điện tử sẵn có — người mới khởi "
                               "trị, mốc 0 trùng lúc đủ tiêu chuẩn và phân nhóm, hiệu chỉnh nhiễu nền bằng trọng số "
                               "nghịch đảo xác suất điều trị; báo cáo theo TARGET 2025"),
        "research_question": ("Ở người từ 60 tuổi điều trị ngoại trú chưa dùng thuốc ức chế bơm proton trong 12 tháng "
                              "trước, khởi trị thuốc ức chế bơm proton so với không khởi trị có làm tăng nguy cơ gãy "
                              "xương trong 3 năm không?"),
        "objectives": ["Ước lượng hiệu nguy cơ gãy xương mọi vị trí trong 3 năm giữa chiến lược khởi trị thuốc ức chế "
                       "bơm proton và chiến lược không khởi trị ở người từ 60 tuổi điều trị ngoại trú, bằng mô phỏng "
                       "thử nghiệm đích"],
        "inclusion_criteria": ["Tuổi ≥ 60 tại lần khám đủ tiêu chuẩn (mốc 0)",
                               "Có ≥ 2 lần khám ngoại trú trong 12 tháng trước mốc 0",
                               "Không có đơn thuốc ức chế bơm proton trong 12 tháng trước mốc 0 (người mới khởi trị)"],
        # bỏ «Theo dõi < 6 tháng» của thuần tập gốc: loại theo thông tin SAU mốc 0 là sai lệch chọn (TARGET 7d)
        "bias_controls": _sai_lech(g1, **_NGUOI_DUNG_MOI, mat=(
            "Không loại ai theo thời gian theo dõi; báo số người thiếu kết cục theo từng chiến lược và so đặc điểm nền "
            "của họ với người còn lại")),
        "exclusion_criteria": ["Gãy xương trong 12 tháng trước mốc 0", "Ung thư di căn xương hoặc đa u tuỷy"],
        "intervention_or_exposure": ("Chiến lược 1: khởi trị thuốc ức chế bơm proton tại lần khám mốc 0 (đơn cấp mã "
                                     "ATC A02BC) và duy trì theo chỉ định của bác sĩ điều trị"),
        "comparator": ("Chiến lược 2: không khởi trị thuốc ức chế bơm proton tại lần khám mốc 0 (chăm sóc thường quy)"),
        "follow_up_schedule": "Theo dõi qua hồ sơ từ mốc 0 đến gãy xương, tử vong, mất dấu hoặc tròn 3 năm",
        "study_schema_timeline": ("Lần khám đủ tiêu chuẩn (mốc 0 — đủ tiêu chuẩn, phân nhóm và bắt đầu theo dõi cùng "
                                  "lúc) → theo dõi 3 năm qua hồ sơ"),
        "intervention_dose_adherence": ("Không can thiệp; chiến lược xác định bằng đơn cấp tại mốc 0; số tháng có "
                                        "thuốc sau mốc 0 chỉ mô tả tuân thủ, không dùng để phân nhóm"),
        "knowledge_gap": vi("Chưa có thử nghiệm ngẫu nhiên về khởi trị PPI và gãy xương; thuần tập trước chủ yếu so "
                            "người đang dùng thuốc nên dễ sai lệch thời gian bất tử")})
    g1["estimand"] = {**g1["estimand"],
                      "treatment_condition": ("Khởi trị so với không khởi trị thuốc ức chế bơm proton tại mốc 0, theo "
                                              "ý định điều trị"),
                      "population_summary_measure": ("Hiệu nguy cơ biên gãy xương 3 năm có trọng số IPTW (ATE — cả "
                                                     "quần thể đích), kèm tỷ số nguy cơ có trọng số")}
    k = g1["bien_the_thiet_ke"]
    k.update({
        "ma": "target_trial_emulation",
        "ly_do": ("Câu hỏi nhân quả về khởi trị một thuốc, chưa có và khó có thử nghiệm ngẫu nhiên; đặc tả thử nghiệm "
                  "đích trước rồi mô phỏng bằng hồ sơ điện tử giúp tránh sai lệch do thiết kế (thời gian bất tử, chọn "
                  "người đang dùng), để còn lại chủ yếu nhiễu nền — xử lý bằng IPTW; báo cáo theo TARGET 2025"),
        "ly_do_mo_phong": ("Chưa có thử nghiệm ngẫu nhiên nào phân bổ khởi trị thuốc ức chế bơm proton để đo gãy "
                           "xương, và một thử nghiệm như vậy không khả thi vì tác hại hiếm, cần theo dõi nhiều năm; "
                           "dữ liệu hồ sơ điện tử sẵn có đủ để đặc tả rồi mô phỏng thử nghiệm đích thực dụng, thay "
                           "cho thiết kế so người đang dùng thuốc dễ sai lệch thời gian bất tử"),
        "cau_hoi_nhan_qua": ("Ở người từ 60 tuổi điều trị ngoại trú chưa dùng thuốc ức chế bơm proton trong 12 tháng "
                             "trước, chiến lược khởi trị so với không khởi trị tại lần khám đủ tiêu chuẩn làm thay đổi "
                             "nguy cơ gãy xương mọi vị trí trong 3 năm kể từ mốc 0 bao nhiêu"),
        "nguon_du_lieu": ("Hồ sơ bệnh án điện tử ngoại trú của một bệnh viện, thu thập cho mục đích khám chữa bệnh và "
                          "thanh toán, không vì nghiên cứu; gồm chẩn đoán mã ICD-10, đơn thuốc cấp phát và kết quả "
                          "chẩn đoán hình ảnh, giai đoạn 2020–2025; không liên kết nguồn khác"),
        "tieu_chuan_thu_nghiem_dich": ("Thử nghiệm đích tuyển người ≥ 60 tuổi khám ngoại trú, chưa dùng thuốc ức chế "
                                       "bơm proton trong 12 tháng trước, không gãy xương trong 12 tháng trước, không "
                                       "ung thư di căn xương hay đa u tuỷ; vận hành bằng dữ liệu: tuổi từ ngày sinh "
                                       "trong hồ sơ, khoảng rửa thuốc 12 tháng không có đơn mã ATC A02BC, gãy xương và "
                                       "ung thư theo mã ICD-10 trong 12 tháng trước mốc 0; chỗ chưa khớp: hồ sơ không "
                                       "ghi thuốc mua ngoài nên người tự mua thuốc có thể lọt vào"),
        "chien_luoc_dieu_tri": ("Chiến lược 1: khởi trị thuốc ức chế bơm proton liều chuẩn tại lần khám mốc 0 và duy "
                                "trì theo chỉ định của bác sĩ điều trị; chiến lược 2: không khởi trị tại lần khám mốc "
                                "0 (chăm sóc thường quy, vẫn được khởi trị về sau nếu có chỉ định); không dùng khoảng "
                                "ân hạn — hai chiến lược phân biệt được ngay tại mốc 0; ngừng hay đổi thuốc sau mốc 0 "
                                "không đổi nhóm; vận hành bằng dữ liệu: đơn cấp mã ATC A02BC tại lần khám mốc 0, số "
                                "tháng có thuốc sau mốc 0 chỉ để mô tả tuân thủ"),
        "phan_nhom_moc_khoi_dau": ("Thử nghiệm đích phân bổ ngẫu nhiên người đủ tiêu chuẩn vào một trong hai chiến "
                                   "lược, nhãn mở — người tham gia và bác sĩ biết chiến lược nhận; bản mô phỏng xếp "
                                   "mỗi người vào một chiến lược tại mốc 0 theo đơn cấp ở lần khám đủ tiêu chuẩn đầu "
                                   "tiên trong giai đoạn dữ liệu; mốc 0 trùng lúc đủ tiêu chuẩn, lúc phân nhóm và lúc "
                                   "bắt đầu theo dõi; kết thúc theo dõi ở gãy xương, tử vong, mất dấu (không còn lần "
                                   "khám nào trong 12 tháng) hoặc tròn 3 năm — tử vong và mất dấu xác định từ hồ sơ "
                                   "bệnh viện"),
        "ket_cuc_thu_nghiem_dich": ("Gãy xương mọi vị trí trong 3 năm kể từ mốc 0 là kết cục chính của thử nghiệm "
                                    "đích; xác định bằng mã ICD-10 (S22, S32, S42, S52, S62, S72, S82, M48.4, M80) kèm "
                                    "phim X-quang trong hồ sơ; kiểm lại 10% hồ sơ có mã gãy xương bằng đọc phim để ước "
                                    "lượng giá trị dự báo dương của cách xác định"),
        "tuong_phan_nhan_qua": ("Hiệu ứng theo ý định điều trị (ITT) là tương phản chính: so sánh nguy cơ gãy xương 3 "
                                "năm giữa hai nhóm xếp tại mốc 0, bất kể tuân thủ chiến lược về sau; thước đo tuyệt "
                                "đối là hiệu nguy cơ, thước đo tương đối là tỷ số nguy cơ có trọng số; hiệu ứng theo "
                                "đề cương (tuân thủ trọn chiến lược) cần trọng số theo thời gian cho nhiễu thay đổi "
                                "theo thời gian nên không ước lượng ở đề tài này"),
        "gia_dinh_dinh_danh": ("Hiệu ứng theo ý định điều trị được định danh khi hai nhóm hoán đổi được có điều kiện "
                               "theo biến gây nhiễu đo tại mốc 0 (không có nhiễu không đo được — thay cho phân bổ ngẫu "
                               "nhiên), có tính dương (mọi tổ hợp biến nền đều có người ở cả hai chiến lược) và chiến "
                               "lược đủ rõ; biến gây nhiễu chọn theo DAG: tuổi từ hồ sơ, corticoid toàn thân từ đơn "
                               "cấp trong 12 tháng trước mốc 0, loãng xương từ mã chẩn đoán ICD-10 M80–M81 trước mốc "
                               "0; mất dấu giả định không phụ thuộc kết cục khi đã biết các biến này"),
        # câu chép NGUYÊN VĂN cụm neo của phân tích ATT ở SAP §9 (đặc tả G6 `DN_att`) — mệnh đề phân tích phụ ở SAP §18
        # phải truy nguyên được về một mục đặc tả (`chay_sap_g6.kiem_phu_sap`), nếu không G6 từ chối chạy
        "phan_tich_bo_sung_mo_phong": ("Định trước (SAP §9) — ước lượng ATT (trọng số 1 và e/(1 − e)) thay cho "
                                       "ATE, để đánh giá độ vững của kết quả trước lựa chọn quần "
                                       "thể đích; nhóm nhỏ theo giới chỉ mang tính thăm dò")})
    hs = copy.deepcopy(dx["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Khởi trị PPI và gãy xương ở người cao tuổi — mô phỏng thử nghiệm đích"}
    _doi_chu_nguoi_dung_moi(hs, "khởi trị PPI", "không khởi trị PPI")
    dg = hs["dien_giai"]
    dg["bang"] = [{**d, "ket_cuc": d["ket_cuc"].replace("Gãy xương mọi vị trí trong 3 năm",
                                                          "Gãy xương mọi vị trí trong 3 năm (ý định điều trị)")}
                  for d in dg["bang"]]
    dg["muc_2"] = dg["muc_2"].replace("Nếu cả quần thể dùng PPI kéo dài", "Theo ý định điều trị, nếu cả quần thể "
                                                                         "được khởi trị PPI")
    dg["muc_4"] = ("Điểm mạnh: câu hỏi được đặc tả thành đề cương thử nghiệm đích trước khi phân tích — người mới "
                   "khởi trị, mốc 0 trùng lúc đủ tiêu chuẩn và phân nhóm nên tránh được sai lệch thời gian bất tử; "
                   "cân bằng các biến gây nhiễu định trước được kiểm trước khi đọc kết cục; cỡ mẫu {dx_n} người tính "
                   "theo hệ số phóng đại phương sai của trọng số (Austin 2021). Hạn chế: khác biệt giữa thử nghiệm "
                   "đích và bản mô phỏng — không phân bổ ngẫu nhiên nên kết quả chỉ nhân quả khi giả định không có "
                   "nhiễu không đo được đúng (thể trạng, té ngã chưa đo) — nhiễu do chỉ định còn sót có thể làm ước "
                   "lượng cao hơn thực tế; thuốc mua ngoài không ghi trong hồ sơ làm phân loại sai phơi nhiễm, thường "
                   "kéo ước lượng về phía giá trị không; chỉ ước lượng hiệu ứng theo ý định điều trị; kết quả khái "
                   "quát cho người từ 60 tuổi khám ngoại trú ở cơ sở tương tự.")
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {dx_n} người mới khởi trị hoặc không khởi trị, sau trọng số IPTW "
                                            "(|SMD| lớn nhất {dx_smd_max}), chiến lược khởi trị PPI đi kèm nguy cơ gãy "
                                            "xương 3 năm cao hơn {dx_rd} điểm phần trăm theo ý định điều trị (KTC 95% "
                                            "{dx_rd_duoi}–{dx_rd_tren}); tỷ số nguy cơ có trọng số {dx_rr} (KTC 95% "
                                            "{dx_rr_duoi}–{dx_rr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, mô phỏng thử nghiệm đích bằng hồ sơ "
                                            "điện tử cho thấy khởi trị PPI liên quan với nguy cơ gãy xương cao hơn, "
                                            "hiệu số tuyệt đối nhỏ, nếu giả định không có nhiễu không đo được là "
                                            "đúng. Cần rà chỉ định trước khi khởi trị PPI."),
        r"mesh terms": ("Proton Pump Inhibitors; Fractures, Bone; Aged; Propensity Score; Cohort Studies; Causality")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Khởi trị PPI và gãy xương ở người từ 60 tuổi — mô phỏng thử nghiệm đích",
        "thiet_ke": "Nghiên cứu quan sát mô phỏng thử nghiệm đích (hồ sơ điện tử, người mới khởi trị, IPTW)",
        "checklist": "TARGET 2025"}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        # TARGET 2025 mục 16 — kế hoạch bàn hạn chế ở đề cương (5.5): khác biệt đích–mô phỏng + nhiễu không đo được
        "limitations": ("Một cơ sở ngoại trú; khác biệt giữa thử nghiệm đích và bản mô phỏng — hồ sơ không ghi thuốc "
                        "mua ngoài nên chiến lược khởi trị có thể bị phân loại sai, và không ước lượng hiệu ứng theo "
                        "đề cương; nhiễu không đo được (thể trạng, nguy cơ té ngã) có thể còn sau trọng số vì giả định "
                        "hoán đổi có điều kiện không kiểm được bằng dữ liệu; kết cục dựa hồ sơ có phim — có thể bỏ sót "
                        "gãy không đi khám"),
        "bias_controls": ("Đặc tả thử nghiệm đích trước khi phân tích; người mới khởi trị (khoảng rửa thuốc 12 tháng); "
                          "mốc 0 trùng lúc đủ tiêu chuẩn và phân nhóm; IPTW theo DAG, kiểm cân bằng trước khi đọc kết "
                          "cục"),
        "summary": ("Bối cảnh: chưa có thử nghiệm ngẫu nhiên về khởi trị PPI và gãy xương ở người cao tuổi. Mục tiêu: "
                    "ước lượng hiệu nguy cơ gãy xương 3 năm giữa khởi trị và không khởi trị PPI. Phương pháp: mô phỏng "
                    "thử nghiệm đích bằng hồ sơ bệnh án điện tử (người mới khởi trị, tương phản theo ý định điều trị), "
                    "trọng số nghịch đảo xác suất điều trị theo điểm xu hướng; báo cáo theo TARGET 2025.")})
    hs["dac_ta_G10"] = g10
    # TARGET 2025 mục 10, 11, 16 — điều chỉ biết sau khi chạy dữ liệu: lời khai tác giả G7 theo khoá `bao_cao_tac_gia`
    # của sổ biến thể (bộ giả lập chép trước lượt sinh bản thảo — `_khai_truoc_ban_thao`)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "bien_the_bao_cao": {
        "theo_doi_thuc_te": ("Thời gian theo dõi tính từ mốc 0; {THEO_DOI}; hồ sơ không tách được tử vong với chuyển "
                             "nơi khám nên cả hai nằm trong số người không còn lần khám"),
        "du_lieu_thieu_thuc_te": "{THIEU}",
        "khac_biet_dich_mo_phong": ("Bản mô phỏng khác thử nghiệm đích ở ba điểm: không phân bổ ngẫu nhiên (thay bằng "
                                    "giả định không có nhiễu không đo được sau trọng số), thuốc mua ngoài không ghi "
                                    "trong hồ sơ, và chỉ ước lượng hiệu ứng theo ý định điều trị; thể trạng và nguy cơ "
                                    "té ngã chưa đo được có thể làm ước lượng cao hơn thực")}}
    # 24/12/2026: số người kết thúc theo dõi theo lý do và số người thiếu dữ liệu đếm từ chính bộ dữ liệu đã khoá
    # (`gia_lap_tron_vong._dem_theo_doi`); câu viết sẵn từng nói «chủ yếu do mất dấu» mà không kèm con số nào
    hs["dem_tu_du_lieu_khoa"] = {
        "nhom": "ppi_dai_han", "ten_nhom": {"1": "khởi trị PPI", "0": "không khởi trị"},
        "thoi_gian": "thoi_gian_theo_doi", "don_vi": "tháng", "han": 36, "ten_han": "đủ 3 năm",
        "bien_co": "gay_xuong_3nam", "ten_bien_co": "gãy xương",
        "bien": {"tuoi": "tuổi", "gioi": "giới", "ppi_dai_han": "thuốc khởi trị", "corticoid": "dùng corticoid",
                 "loang_xuong": "loãng xương", "gay_xuong_3nam": "kết cục gãy xương"}}
    tt["ho_so_tron_vong"] = hs
    return tt


def _duoc_dich_te_rwd(dx: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """DƯỢC DỊCH TỄ HỌC trên dữ liệu thu thập thường quy (17/12/2026 — phạm vi mọi loại nghiên cứu: loại
    «pharmacoepi_rwd», chuẩn RECORD-PE 2018, PMID 30429167, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản IPTW PPI–gãy xương (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của thuần tập gốc, `nen_g0_tu`; tiêu
    đề riêng `tieu_de`), nay dựng theo thiết kế chuẩn của ngành: người dùng MỚI thuốc ức chế bơm proton so với người
    dùng mới thuốc kháng thụ thể H2 — nhóm SO SÁNH HOẠT CHẤT cùng chỉ định (Ray 2003, PMID 14585769; Lund 2015, PMID
    26954351) — trên đơn cấp phát của hệ thống thông tin bệnh viện, hiệu chỉnh nhiễu còn lại bằng IPTW (bộ máy
    `propensity_weighting`). Mỗi nhóm mục RECORD-PE (định nghĩa phơi nhiễm thuốc, cửa sổ phơi nhiễm, nhóm so sánh, hệ
    thống sinh hồ sơ thuốc, kiểm giả định, nhiều cách phân tích) là một mục sổ biến thể, in ĐÚNG phần chuẩn chấm. Mọi
    số liệu là MÔ PHỎNG."""
    tt = _sao(dx, id_test="cohort_duoc_dich_te_rwd", nen_g0_tu="thuan_tap_phoi_nhiem",
              mo_ta=("Dược dịch tễ học trên hồ sơ điện tử (người dùng mới PPI so với người dùng mới thuốc kháng H2, "
                     "IPTW — RECORD-PE 2018)"),
              tieu_de=("Người mới dùng thuốc ức chế bơm proton so với thuốc kháng thụ thể H2 và nguy cơ gãy xương ở "
                       "người từ 60 tuổi điều trị ngoại trú: thuần tập dược dịch tễ học trên dữ liệu hồ sơ điện tử"))
    bs = tt["bien_so"]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "ppi_dai_han", (
        "1", "Khởi trị thuốc ức chế bơm proton (so với khởi trị thuốc kháng H2) tại mốc 0", "phoi_nhiem",
        "ppi_dai_han", "nhi_phan", "PN1", "Đơn cấp mã ATC A02BC (PPI) hoặc A02BA (kháng H2) tại lần cấp mốc 0", "§4"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "so_thang_ppi", (
        "1", "Số tháng được cấp PPI sau mốc 0 (mô tả)", "mo_ta", "so_thang_ppi", "lien_tuc",
        "PN2", "Đơn thuốc cấp phát", "Đặc điểm nền (Bảng 1)"))
    bs["bo_bien"] = [(b[0], b[1], "Khởi trị PPI so với khởi trị thuốc kháng H2 tại mốc 0 (PHƠI NHIỄM)", *b[3:])
                     if b[0] == "ppi_dai_han"
                     else (b[0], b[1], "Số tháng được cấp PPI sau mốc 0 (mô tả)", *b[3:])
                     if b[0] == "so_thang_ppi" else b for b in bs["bo_bien"]]
    g0, g1 = tt["pi"]["G0"], tt["pi"]["G1"]
    g0.update({"intervention": "Khởi trị thuốc ức chế bơm proton (người dùng mới)",
               "comparison": "Khởi trị thuốc kháng thụ thể H2 (người dùng mới, nhóm so sánh hoạt chất cùng chỉ định)",
               "hypothesis_h0": ("Nguy cơ gãy xương 3 năm ở người mới dùng PPI bằng nguy cơ ở người mới dùng thuốc "
                                 "kháng H2 (hiệu nguy cơ biên bằng 0)"),
               "hypothesis_h1": ("Nguy cơ gãy xương 3 năm ở người mới dùng PPI khác nguy cơ ở người mới dùng thuốc "
                                 "kháng H2 (hiệu nguy cơ biên khác 0)"),
               "expected_direction": "Người mới dùng PPI có nguy cơ gãy xương cao hơn"})
    g1.update({
        "design_rationale": vi("Câu hỏi an toàn thuốc trong thực hành (G0 harm) trả lời bằng đơn cấp phát sẵn có "
                               "của hệ thống thông tin bệnh viện; thiết kế người dùng mới – so sánh hoạt chất (người "
                               "mới dùng thuốc kháng H2 cùng chỉ định) giảm nhiễu do chỉ định và sai lệch người đang "
                               "dùng, nhiễu còn lại hiệu chỉnh bằng trọng số nghịch đảo xác suất điều trị; báo cáo "
                               "theo STROBE, RECORD và RECORD-PE 2018"),
        "research_question": ("Ở người từ 60 tuổi điều trị ngoại trú mới bắt đầu dùng thuốc giảm tiết acid, khởi trị "
                              "thuốc ức chế bơm proton so với khởi trị thuốc kháng thụ thể H2 có làm tăng nguy cơ gãy "
                              "xương trong 3 năm không?"),
        "objectives": ["Ước lượng hiệu nguy cơ gãy xương mọi vị trí trong 3 năm giữa người mới dùng thuốc ức chế bơm "
                       "proton và người mới dùng thuốc kháng thụ thể H2 ở người từ 60 tuổi điều trị ngoại trú, bằng "
                       "thuần tập dược dịch tễ học trên dữ liệu hồ sơ điện tử"],
        "inclusion_criteria": ["Tuổi ≥ 60 tại lần cấp thuốc đầu tiên (mốc 0)",
                               "Có ≥ 2 lần khám ngoại trú trong 12 tháng trước mốc 0",
                               "Được cấp thuốc ức chế bơm proton hoặc thuốc kháng H2 lần đầu, không có đơn thuốc giảm "
                               "tiết acid nào trong 12 tháng trước mốc 0 (người dùng mới)"],
        "exclusion_criteria": ["Gãy xương trong 12 tháng trước mốc 0", "Ung thư di căn xương hoặc đa u tuỷy",
                               "Được cấp cả hai nhóm thuốc trong cùng ngày mốc 0"],
        "bias_controls": _sai_lech(g1, **_NGUOI_DUNG_MOI, mat=(
            "Không loại ai theo thời gian theo dõi; báo số người thiếu kết cục theo từng nhóm thuốc và so đặc điểm nền "
            "của họ với người còn lại")),
        "intervention_or_exposure": ("Khởi trị thuốc ức chế bơm proton: lần cấp đầu tiên mã ATC A02BC trên hệ thống "
                                     "thông tin bệnh viện"),
        "comparator": ("Khởi trị thuốc kháng thụ thể H2: lần cấp đầu tiên mã ATC A02BA (nhóm so sánh hoạt chất cùng "
                       "chỉ định)"),
        "follow_up_schedule": "Theo dõi qua hồ sơ từ mốc 0 đến gãy xương, tử vong, mất dấu hoặc tròn 3 năm",
        "study_schema_timeline": ("Khoảng rửa thuốc và cửa sổ đo hiệp biến 12 tháng trước mốc 0 → lần cấp thuốc đầu "
                                  "tiên (mốc 0) → theo dõi 3 năm qua hồ sơ"),
        "intervention_dose_adherence": ("Không can thiệp; nhóm xác định bằng thuốc khởi trị tại mốc 0; số tháng có "
                                        "thuốc sau mốc 0 chỉ mô tả thời gian dùng, không dùng để phân nhóm"),
        "knowledge_gap": vi("Thuần tập trước về PPI và gãy xương chủ yếu so người đang dùng với người không dùng nên "
                            "dễ nhiễu do chỉ định; còn thiếu thuần tập người dùng mới có nhóm so sánh hoạt chất ở "
                            "người cao tuổi ngoại trú")})
    g1["estimand"] = {**g1["estimand"],
                      "treatment_condition": ("Khởi trị thuốc ức chế bơm proton so với khởi trị thuốc kháng thụ thể "
                                              "H2 tại mốc 0, theo nhóm khởi trị ban đầu"),
                      "population_summary_measure": ("Hiệu nguy cơ biên gãy xương 3 năm có trọng số IPTW (ATE — cả "
                                                     "quần thể người dùng mới), kèm tỷ số nguy cơ có trọng số")}
    k = g1["bien_the_thiet_ke"]
    k.update({
        "ma": "pharmacoepi_rwd",
        "ly_do": ("Câu hỏi an toàn của một thuốc đang dùng rộng rãi, trả lời bằng dữ liệu cấp phát thường quy; thiết "
                  "kế người dùng mới – so sánh hoạt chất giảm nhiễu do chỉ định và sai lệch người đang dùng, phần "
                  "nhiễu còn lại xử lý bằng IPTW; báo cáo theo RECORD-PE 2018"),
        "thiet_ke_duoc_dich_te": ("Thuần tập hồi cứu người dùng mới – so sánh hoạt chất: người mới dùng thuốc ức chế "
                                  "bơm proton so với người mới dùng thuốc kháng thụ thể H2, đều có khoảng rửa thuốc "
                                  "12 tháng; đề tài chỉ dùng một thiết kế này"),
        "so_do_thiet_ke": ("Mốc 0 của sơ đồ thiết kế là ngày cấp thuốc đầu tiên; khoảng rửa thuốc và cửa sổ đo hiệp "
                           "biến là 12 tháng trước mốc 0; cửa sổ phơi nhiễm bắt đầu từ mốc 0, không dùng độ trễ; theo "
                           "dõi 3 năm"),
        "moc_so_do_thiet_ke": {"don_vi": "tháng", "moc_0": "ngày cấp thuốc đầu tiên", "cua_so": [
            {"nhan": "Khoảng rửa thuốc", "tu": -12, "den": 0}, {"nhan": "Cửa sổ đo hiệp biến", "tu": -12, "den": 0},
            {"nhan": "Cửa sổ phơi nhiễm", "tu": 0, "den": 36}, {"nhan": "Theo dõi kết cục", "tu": 0, "den": 36}]},
        "tieu_chuan_vao_nghien_cuu": ("Áp dụng lần lượt theo thứ tự: (1) có lần cấp thuốc ức chế bơm proton hoặc thuốc "
                                      "kháng H2 trong giai đoạn 2020–2022; (2) tuổi ≥ 60 tại lần cấp đó; (3) không có "
                                      "đơn thuốc giảm tiết acid nào trong 12 tháng trước; (4) có ≥ 2 lần khám trong 12 "
                                      "tháng trước; (5) loại tiêu chuẩn loại trừ; không giới hạn theo chỉ định cụ thể "
                                      "vì hai thuốc cùng chỉ định; chỉ lấy lần khởi trị đầu tiên — mỗi người vào "
                                      "nghiên cứu một lần"),
        "dinh_nghia_phoi_nhiem_thuoc": ("Phơi nhiễm được định nghĩa là nhóm thuốc của lần cấp đầu tiên tại mốc 0, "
                                        "xây dựng từ danh mục mã ATC A02BC (ức chế bơm proton) và A02BA (kháng thụ "
                                        "thể H2) do dược sĩ lâm sàng rà; nguồn thông tin dùng thuốc của từng người là "
                                        "đơn cấp phát lưu trên hệ thống thông tin bệnh viện"),
        "cua_so_phoi_nhiem": ("Mỗi người được coi là phơi nhiễm từ mốc 0 suốt 3 năm theo dõi theo nhóm khởi trị ban "
                              "đầu (cửa sổ phơi nhiễm), vì câu hỏi là tác động của quyết định khởi trị; cắt trái (left "
                              "truncation) được hạn chế nhờ khoảng rửa thuốc 12 tháng — người đã dùng thuốc từ trước "
                              "bị loại; cách quy biến cố: mọi gãy xương sau mốc 0 quy cho thuốc khởi trị ban đầu (từng "
                              "dùng kể từ mốc 0), không quy theo thuốc đang dùng tại thời điểm biến cố"),
        "nhom_so_sanh_hoat_chat": ("Người mới dùng thuốc kháng thụ thể H2 là nhóm so sánh hoạt chất, chọn vì cùng chỉ "
                                   "định (trào ngược, khó tiêu, dự phòng loét) nên giảm nhiễu do chỉ định so với nhóm "
                                   "không dùng thuốc; người được cấp cả hai thuốc cùng ngày mốc 0 bị loại, đổi thuốc "
                                   "hoặc thêm thuốc nhóm kia sau mốc 0 không đổi nhóm phân tích"),
        "he_thong_y_te_nguon_don": ("Bác sĩ phòng khám ngoại trú kê đơn trên hệ thống thông tin bệnh viện (HIS), đơn "
                                    "được cấp phát tại khoa dược theo bảo hiểm y tế và lưu tự động; dữ liệu thu thập "
                                    "cho khám chữa bệnh và thanh toán, giai đoạn 2019–2025"),
        "kiem_gia_dinh_phan_tich": ("Kiểm tính dương bằng phân bố điểm xu hướng chồng lấn giữa hai nhóm và cắt bỏ "
                                    "vùng không chồng lấn nếu có; kiểm cân bằng các biến gây nhiễu bằng SMD < 0,1 sau "
                                    "trọng số trước khi đọc kết cục"),
        # câu chép NGUYÊN VĂN cụm neo của phân tích ATT ở SAP §9 (đặc tả G6 `DN_att`) — mệnh đề phân tích phụ ở SAP §18
        # phải truy nguyên được về một mục đặc tả (`chay_sap_g6.kiem_phu_sap`), nếu không G6 từ chối chạy
        "nhieu_cach_phan_tich": ("Định trước (SAP §9) — ước lượng ATT (trọng số 1 và e/(1 − e)) thay cho ATE, để "
                                 "đánh giá độ vững của kết quả trước lựa chọn quần thể đích; nhóm nhỏ theo giới chỉ "
                                 "mang tính thăm dò")})
    hs = copy.deepcopy(dx["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Người mới dùng PPI so với kháng H2 và gãy xương ở người cao tuổi"}
    _doi_chu_nguoi_dung_moi(hs, "khởi trị PPI", "khởi trị thuốc kháng H2")
    dg = hs["dien_giai"]
    dg["muc_2"] = dg["muc_2"].replace("Nếu cả quần thể dùng PPI kéo dài", "Nếu cả quần thể người dùng mới khởi trị "
                                                                         "PPI thay vì thuốc kháng H2")
    dg["muc_4"] = ("Điểm mạnh: thiết kế người dùng mới – so sánh hoạt chất cùng chỉ định giảm nhiễu do chỉ định và "
                   "tránh sai lệch người đang dùng; cân bằng các biến gây nhiễu định trước được kiểm trước khi đọc "
                   "kết cục; cỡ mẫu {dx_n} người tính theo hệ số phóng đại phương sai của trọng số (Austin 2021). Hạn "
                   "chế: thuốc mua ở nhà thuốc ngoài bệnh viện không ghi trong hồ sơ nên ghi nhận phơi nhiễm chưa đầy "
                   "đủ, thường kéo ước lượng về phía giá trị không; nhiễu do chỉ định còn lại (người bệnh nặng hơn "
                   "được ưu tiên kê PPI) có thể làm ước lượng cao hơn thực tế, còn hiệu ứng người tuân thủ khoẻ mạnh "
                   "kéo theo chiều ngược lại; kết quả khái quát cho người từ 60 tuổi khám ngoại trú ở cơ sở tương tự.")
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {dx_n} người dùng mới, sau trọng số IPTW (|SMD| lớn nhất "
                                            "{dx_smd_max}), người mới dùng PPI có nguy cơ gãy xương 3 năm cao hơn "
                                            "người mới dùng thuốc kháng H2 {dx_rd} điểm phần trăm (KTC 95% "
                                            "{dx_rd_duoi}–{dx_rd_tren}); tỷ số nguy cơ có trọng số {dx_rr} (KTC 95% "
                                            "{dx_rr_duoi}–{dx_rr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, thuần tập người dùng mới – so sánh "
                                            "hoạt chất trên hồ sơ điện tử cho thấy khởi trị PPI liên quan với nguy cơ "
                                            "gãy xương cao hơn khởi trị thuốc kháng H2, hiệu số tuyệt đối nhỏ. Cần rà "
                                            "chỉ định trước khi chọn PPI."),
        r"mesh terms": ("Proton Pump Inhibitors; Histamine H2 Antagonists; Fractures, Bone; Aged; "
                        "Pharmacoepidemiology; Propensity Score")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Người mới dùng PPI so với kháng H2 và gãy xương — thuần tập dược dịch tễ học",
        "thiet_ke": "Thuần tập dược dịch tễ học người dùng mới – so sánh hoạt chất trên hồ sơ điện tử (IPTW)",
        "checklist": "STROBE 2007 + RECORD 2015 + RECORD-PE 2018"}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        # RECORD-PE 19.1.a, 20.a — kế hoạch bàn hạn chế ở đề cương (5.5): mức ghi nhận thuốc + nhiễu do chỉ định
        "limitations": ("Một cơ sở ngoại trú; thuốc mua ở nhà thuốc ngoài bệnh viện không được ghi nên ghi nhận phơi "
                        "nhiễm thuốc chưa đầy đủ và có thể phân loại sai nhóm; nhiễu do chỉ định còn lại (người bệnh "
                        "nặng hơn được ưu tiên kê PPI) và hiệu ứng người tuân thủ khoẻ mạnh có thể còn sau trọng số; "
                        "kết cục dựa hồ sơ có phim — có thể bỏ sót gãy không đi khám"),
        "bias_controls": ("Người dùng mới (khoảng rửa thuốc 12 tháng); nhóm so sánh hoạt chất cùng chỉ định; quy biến "
                          "cố theo thuốc khởi trị ban đầu; IPTW theo DAG, kiểm cân bằng trước khi đọc kết cục"),
        "summary": ("Bối cảnh: thuần tập trước về PPI và gãy xương dễ nhiễu do chỉ định. Mục tiêu: ước lượng hiệu nguy "
                    "cơ gãy xương 3 năm giữa người mới dùng PPI và người mới dùng thuốc kháng H2. Phương pháp: thuần "
                    "tập dược dịch tễ học người dùng mới – so sánh hoạt chất trên đơn cấp phát của hồ sơ bệnh án điện "
                    "tử, trọng số nghịch đảo xác suất điều trị theo điểm xu hướng; báo cáo theo RECORD-PE 2018.")})
    hs["dac_ta_G10"] = g10
    # RECORD-PE 19.1.a, 20.a — điều chỉ biết sau khi chạy dữ liệu: lời khai tác giả G7 theo khoá `bao_cao_tac_gia` của
    # sổ biến thể (bộ giả lập chép trước lượt sinh bản thảo — `_khai_truoc_ban_thao`)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "bien_the_bao_cao": {
        "muc_ghi_nhan_thuoc": ("Cơ sở dữ liệu chỉ ghi nhận thuốc cấp phát tại bệnh viện; thuốc mua ở nhà thuốc ngoài "
                               "bệnh viện không có trong hồ sơ, nên một phần người nhóm kháng H2 có thể đã tự dùng PPI "
                               "— sai phân loại này nhiều khả năng kéo ước lượng về phía không"),
        "nhieu_do_chi_dinh": ("Nhiễu do chỉ định còn lại là giải thích thay thế: người có triệu chứng nặng hơn được ưu "
                              "tiên kê PPI và có thể yếu hơn; hiệu ứng người tuân thủ khoẻ mạnh ít khả năng vì phân "
                              "tích theo nhóm khởi trị ban đầu; nhóm so sánh hoạt chất cùng chỉ định đã giảm phần lớn "
                              "nhiễu này")}}
    tt["ho_so_tron_vong"] = hs
    return tt


def _benh_chung_long(gc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """BỆNH–CHỨNG LỒNG TRONG THUẦN TẬP (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «nested_case_control», STROBE
    2007 của mã chuỗi bệnh–chứng, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản bệnh–chứng ghép cặp cá thể 1:2 (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 đã lưu của bệnh–chứng
    gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`), nay đặt trong một THUẦN TẬP NGUỒN tiến cứu: người từ 60 tuổi quản lý
    ngoại trú được ghi đơn thuốc ở mỗi lần khám; ca là mọi xuất huyết tiêu hoá trên lần đầu phát sinh trong 2 năm theo
    dõi; với mỗi ca, 2 chứng được chọn ngẫu nhiên trong TẬP NGUY CƠ tại ngày chỉ điểm (thành viên còn theo dõi và chưa
    xuất huyết), ghép giới và tuổi ± 2 năm, kể cả người về sau thành ca (Ernster 1994, PMID 7845919; Lubin & Gail 1984,
    PMID 6375751). Phơi nhiễm lấy từ đơn thuốc ghi TRƯỚC biến cố — không phỏng vấn hồi tưởng. Bộ máy giữ nguyên: cỡ mẫu
    Dupont 1988, hồi quy logistic có điều kiện theo mã bộ ghép. Mọi số liệu là MÔ PHỎNG."""
    nc = _sao(gc, id_test="case_control_long_thuan_tap",
              mo_ta=("Bệnh–chứng lồng trong thuần tập tiến cứu (chứng lấy theo tập nguy cơ tại ngày chỉ điểm, ghép 1:2 "
                     "theo giới và tuổi, logistic có điều kiện)"),
              tieu_de=("Sử dụng thuốc chống viêm không steroid và xuất huyết tiêu hoá trên ở người từ 60 tuổi quản lý "
                       "ngoại trú: nghiên cứu bệnh–chứng lồng trong thuần tập"))
    bs = nc["bien_so"]
    nguon_ho_so = {"Phỏng vấn có hình thuốc + hồ sơ": "Đơn thuốc ghi ở các lần khám thuần tập trước ngày chỉ điểm",
                   "Phỏng vấn + hồ sơ": "Phiếu khám thuần tập trước ngày chỉ điểm",
                   "Phỏng vấn": "Phiếu vào thuần tập"}
    bs["ma_tran"] = [(*d[:6], nguon_ho_so.get(d[6], d[6]), *d[7:]) for d in bs["ma_tran"]]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "ma_bo_ghep", (
        "1", "Bộ ghép (một ca cùng 2 chứng lấy từ tập nguy cơ tại ngày chỉ điểm, ghép giới và tuổi ± 2 năm)", "bo_ghep",
        "ma_bo_ghep", "lien_tuc", "BG1", "Sổ lấy mẫu tập nguy cơ", "§4"))
    bs["bo_bien"] = [(b[0], b[1], "Mã bộ ghép (một ca và 2 chứng lấy từ tập nguy cơ tại ngày chỉ điểm của ca)", *b[3:])
                     if b[0] == "ma_bo_ghep" else b for b in bs["bo_bien"]]
    g0, g1 = nc["pi"]["G0"], nc["pi"]["G1"]
    thoi_diem = "Tại ngày chỉ điểm (ngày nhập viện của ca; cùng ngày đó cho các chứng của ca)"
    g0.update({"population": ("Người từ 60 tuổi trong thuần tập quản lý ngoại trú: ca xuất huyết tiêu hoá trên phát "
                              "sinh trong thời gian theo dõi và chứng lấy từ tập nguy cơ của cùng thuần tập"),
               "primary_outcome_timepoint": thoi_diem,
               "finer_feasible": "Đạt — thuần tập ngoại trú người từ 60 tuổi đủ lớn để sinh đủ ca trong 2 năm",
               "finer_ethical": ("Đạt — dùng dữ liệu thuần tập đã có đồng ý, không can thiệp, nguy cơ tối thiểu")})
    g1["primary_outcome"] = {**g1["primary_outcome"], "timepoint": thoi_diem}
    g1.update({
        "design_rationale": vi("Biến cố tương đối hiếm trong một thuần tập ngoại trú đang theo dõi; trích chi tiết đơn "
                               "thuốc (loại, liều NSAID và thuốc phối hợp) cho toàn thuần tập tốn kém — bệnh–chứng "
                               "lồng trong thuần tập chỉ trích cho ca và các chứng lấy theo tập nguy cơ, giữ ưu điểm "
                               "phơi nhiễm được ghi trước biến cố"),
        "objectives": ["Ước lượng liên quan giữa dùng NSAID trong 30 ngày trước ngày chỉ điểm và xuất huyết tiêu hoá "
                       "trên ở người từ 60 tuổi quản lý ngoại trú, bằng nghiên cứu bệnh–chứng lồng trong thuần tập"],
        "research_question": ("Trong thuần tập người từ 60 tuổi quản lý ngoại trú, dùng NSAID trong 30 ngày trước có "
                              "liên quan với xuất huyết tiêu hoá trên không?"),
        "population": ("Người từ 60 tuổi trong thuần tập quản lý ngoại trú: ca xuất huyết tiêu hoá trên phát sinh "
                       "trong theo dõi; chứng là thành viên thuần tập chưa xuất huyết tại ngày chỉ điểm của ca"),
        "inclusion_criteria": ["Tuổi ≥ 60 khi vào thuần tập",
                               "Thành viên thuần tập quản lý ngoại trú, có đơn thuốc ghi ở mỗi lần khám",
                               "Ca: xuất huyết tiêu hoá trên lần đầu xác nhận qua nội soi trong thời gian theo dõi",
                               "Chứng: thành viên thuần tập còn theo dõi, chưa xuất huyết tiêu hoá trên tại ngày chỉ "
                               "điểm của ca"],
        "exclusion_criteria": ["Xơ gan có giãn tĩnh mạch thực quản", "Ung thư đường tiêu hoá trên",
                               "Xuất huyết tiêu hoá trên trước khi vào thuần tập"],
        "setting": "Phòng khám ngoại trú và khoa tiêu hoá bệnh viện",
        "study_period": "2027-03 đến 2029-02",
        "intervention_or_exposure": ("Phơi nhiễm NSAID trong 30 ngày trước ngày chỉ điểm, lấy từ đơn thuốc ghi ở các "
                                     "lần khám thuần tập"),
        "case_definition": ("Thành viên thuần tập nhập viện lần đầu vì nôn máu hoặc đi ngoài phân đen trong thời gian "
                            "theo dõi, nội soi xác định tổn thương chảy máu ở thực quản, dạ dày hoặc tá tràng"),
        # STROBE 6a/6b (K17): nguồn chứng trong thuần tập, lý do chọn, tiêu chí ghép và số chứng mỗi ca
        "control_source": ("Thuần tập người từ 60 tuổi quản lý ngoại trú: với mỗi ca, chọn ngẫu nhiên 2 chứng trong số "
                           "thành viên thuần tập còn theo dõi và chưa xuất huyết tiêu hoá trên tại ngày chỉ điểm của "
                           "ca (tập nguy cơ), ghép cặp theo đúng giới và tuổi chênh không quá 2 năm (2 chứng cho mỗi "
                           "ca); người về sau thành ca vẫn được chọn làm chứng trước đó và một người có thể làm chứng "
                           "cho hơn một ca; mỗi ca cùng 2 chứng của mình là một bộ ghép có mã riêng — để nhóm chứng "
                           "đại diện cho phân bố phơi nhiễm NSAID của thuần tập nguồn tại thời điểm ca xảy ra"),
        "recruitment_strategy": ("Tuyển liên tiếp người từ 60 tuổi đến khám vào thuần tập; xác định mọi ca phát sinh "
                                 "trong theo dõi; chọn chứng bằng chương trình lấy mẫu tập nguy cơ từ danh sách thuần "
                                 "tập"),
        "follow_up_schedule": ("Thuần tập theo dõi qua các lần tái khám định kỳ 3 tháng trong 2 năm; ca và chứng không "
                               "cần lần khám thêm"),
        "study_schema_timeline": ("Vào thuần tập, ghi đơn thuốc ở mỗi lần khám → theo dõi 2 năm → ca xuất huyết tiêu "
                                  "hoá trên (ngày chỉ điểm) → chọn 2 chứng từ tập nguy cơ cùng ngày, ghép giới và tuổi "
                                  "± 2 năm, ghi mã bộ ghép → trích đơn thuốc 30 ngày trước ngày chỉ điểm cho ca và "
                                  "chứng"),
        "intervention_dose_adherence": ("Không can thiệp; phơi nhiễm đo bằng đơn thuốc ghi trong thuần tập trước biến "
                                        "cố"),
        "critical_to_quality": vi("Người trích đơn thuốc không biết bộ ghép nào là ca, nào là chứng; cùng cửa sổ 30 "
                                  "ngày trước ngày chỉ điểm cho ca và chứng"),
        "monitoring_plan": vi("Kiểm chất lượng trích đơn thuốc hằng tháng trên 10% số bộ ghép"),
        "benefit_risk_rationale": vi("Không can thiệp; chỉ dùng dữ liệu thuần tập của người đã đồng ý tham gia"),
        "data_collection_method": ("Thu mới: người vào thuần tập ký phiếu đồng ý, đơn thuốc và chẩn đoán được ghi theo "
                                   "phiếu thu thập ở mỗi lần khám; ca và chứng của nghiên cứu lồng lấy từ dữ liệu "
                                   "thuần tập, phơi nhiễm trích theo cùng phiếu, cùng định nghĩa và cùng cửa sổ 30 "
                                   "ngày trước ngày chỉ điểm cho cả hai nhóm"),
        "sampling_design": ["khac:chọn mẫu liên tiếp vào thuần tập; chứng lấy ngẫu nhiên theo tập nguy cơ"],
        "bias_controls": [
            {"sai_lech": "Sai lệch thông tin về phơi nhiễm NSAID giữa ca và chứng",
             "bien_phap": ("Phơi nhiễm lấy từ đơn thuốc ghi ở các lần khám thuần tập TRƯỚC biến cố, cùng cửa sổ 30 "
                           "ngày trước ngày chỉ điểm cho ca và chứng; người trích không biết tình trạng ca/chứng"),
             "chieu": ("Thuốc tự mua không có trong đơn làm phân loại sai không khác biệt, kéo tỷ số chênh về phía "
                       "không")},
            {"sai_lech": "Sai lệch chọn chứng (loại người về sau thành ca hoặc chọn chứng ngoài tập nguy cơ)",
             "bien_phap": ("Chọn chứng ngẫu nhiên trong tập nguy cơ tại ngày chỉ điểm của ca, giữ cả người về sau "
                           "thành ca; ghép cặp cá thể 2 chứng : 1 ca theo giới và tuổi (± 2 năm), ghi mã bộ ghép"),
             "chieu": ("Loại người về sau thành ca khỏi nhóm chứng làm tỷ số chênh lệch xa giá trị thuần tập (Lubin & "
                       "Gail 1984)")},
            {**g1["bias_controls"][2]}],
        "bien_the_thiet_ke": {
            "ma": "nested_case_control",
            "ly_do": ("Câu hỏi nguyên nhân của một biến cố tương đối hiếm trong thuần tập ngoại trú đang theo dõi; "
                      "trích chi tiết đơn thuốc chỉ cho ca và mẫu chứng theo tập nguy cơ thay vì toàn thuần tập, giữ "
                      "phơi nhiễm ghi trước biến cố"),
            "thuan_tap_nguon": ("Người từ 60 tuổi quản lý ngoại trú tại phòng khám, vào thuần tập liên tiếp từ "
                                "2027-03 và theo dõi qua tái khám định kỳ 3 tháng trong 2 năm; đơn thuốc và chẩn đoán "
                                "ghi theo phiếu thu thập ở mỗi lần khám"),
            "dinh_nghia_ca_ngay_chi_diem": ("Mọi thành viên thuần tập nhập viện lần đầu vì xuất huyết tiêu hoá trên "
                                            "trong theo dõi, xác nhận qua nội soi; ngày chỉ điểm là ngày nhập viện"),
            "lay_mau_tap_nguy_co": ("Với mỗi ca, chương trình lấy mẫu chọn ngẫu nhiên chứng trong số thành viên còn "
                                    "theo dõi và chưa xuất huyết tại ngày chỉ điểm; người về sau thành ca vẫn được "
                                    "chọn làm chứng trước đó, một người có thể làm chứng cho hơn một ca"),
            "tieu_chi_ghep_so_chung": ("Ghép theo thời gian theo dõi (cùng ngày chỉ điểm), đúng giới và tuổi chênh "
                                       "không quá 2 năm; 2 chứng cho mỗi ca"),
            "phoi_nhiem_truoc_ngay_chi_diem": ("Có ít nhất một đơn NSAID bao phủ một ngày trong 30 ngày trước ngày chỉ "
                                               "điểm, trích từ đơn thuốc ghi trước biến cố bằng cùng phiếu trích cho "
                                               "ca và 2 chứng của ca"),
            "phan_tich_tap_nguy_co": ("Hồi quy logistic có điều kiện theo mã bộ ghép; vì chứng lấy theo tập nguy cơ, "
                                      "tỷ số chênh có điều kiện ước lượng tỷ số nguy cơ tức thời của thuần tập nguồn "
                                      "theo mô hình nguy cơ tỷ lệ (Lubin & Gail 1984)")}})
    g1["estimand"] = {**g1["estimand"], "population": "Thuần tập người từ 60 tuổi quản lý ngoại trú tại cơ sở",
                      "intercurrent_events_strategy": ("Không áp dụng (phơi nhiễm đo một lần trong cửa sổ 30 ngày "
                                                       "trước ngày chỉ điểm)"),
                      "population_summary_measure": ("Tỷ số chênh có điều kiện hiệu chỉnh — ước lượng tỷ số nguy cơ "
                                                     "tức thời của thuần tập nguồn")}
    hs = nc["ho_so_tron_vong"]
    hs["G2"] = {**hs["G2"], "public_title": "NSAID và xuất huyết tiêu hoá trên ở người cao tuổi (bệnh–chứng lồng)"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999984"}
    dg = copy.deepcopy(hs["dien_giai"])
    dg["muc_2"] = ("Dùng NSAID trong 30 ngày trước đi kèm odds xuất huyết tiêu hoá trên cao hơn có ý nghĩa thống kê "
                   "(OR có điều kiện hiệu chỉnh {or_hieu_chinh}; KTC 95% {or_hieu_chinh_duoi}–{or_hieu_chinh_tren}; p "
                   "= {or_hieu_chinh_p}). Vì chứng lấy theo tập nguy cơ trong thuần tập, tỷ số chênh này ước lượng tỷ "
                   "số nguy cơ tức thời của thuần tập nguồn. Về ý nghĩa lâm sàng, nguy cơ tuyệt đối và số người dùng "
                   "NSAID thêm cho một ca xuất huyết cần tỷ lệ biến cố của toàn thuần tập, không suy ra từ riêng ca và "
                   "chứng.")
    dg["muc_4"] = ("Điểm mạnh: ca xác định bằng nội soi trong một thuần tập đã xác định, chứng lấy theo tập nguy cơ, "
                   "phơi nhiễm lấy từ đơn thuốc ghi trước biến cố nên không có sai lệch nhớ lại; cỡ mẫu {n} người, "
                   "phân tích theo SAP đã khoá. Hạn chế: thuốc tự mua không có trong đơn làm phân loại sai phơi "
                   "nhiễm, thường kéo ước lượng về phía không; nhiễu tồn dư (rượu, Helicobacter pylori, aspirin liều "
                   "thấp) có thể lệch theo cả hai hướng; một cơ sở, chỉ khái quát cho người từ 60 tuổi quản lý ngoại "
                   "trú.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {n} người của các bộ ghép lấy từ thuần tập, dùng NSAID 30 ngày đi "
                                            "kèm odds xuất huyết tiêu hoá trên cao hơn: OR có điều kiện hiệu chỉnh "
                                            "{or_hieu_chinh} (KTC 95% {or_hieu_chinh_duoi}–{or_hieu_chinh_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Trong thuần tập người từ 60 tuổi quản lý ngoại trú, dùng NSAID trong 30 "
                                            "ngày trước liên quan với xuất huyết tiêu hoá trên; cần cân nhắc chỉ định "
                                            "và bảo vệ dạ dày."),
        r"diem manh khac": ("Ca xác định bằng nội soi trong thuần tập; phơi nhiễm ghi trước biến cố"),
        r"mesh terms": ("Anti-Inflammatory Agents, Non-Steroidal; Gastrointestinal Hemorrhage; Aged; Case-Control "
                        "Studies; Cohort Studies")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"], "thiet_ke": "Bệnh–chứng lồng trong thuần tập",
                          "cau_hoi": ["Chứng lấy theo tập nguy cơ tại ngày chỉ điểm hay từ người chưa từng là ca?",
                                      "Aspirin liều thấp được xử lý thế nào trong định nghĩa phơi nhiễm?"]}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        "bias_risks": "Phân loại sai phơi nhiễm do thuốc tự mua; nhiễu tồn dư; chọn chứng ngoài tập nguy cơ",
        "bias_controls": ("Phơi nhiễm lấy từ đơn thuốc ghi trước biến cố; chứng lấy ngẫu nhiên theo tập nguy cơ tại "
                          "ngày chỉ điểm, ghép giới và tuổi (± 2 năm), mỗi bộ ghép có mã riêng; hồi quy logistic có "
                          "điều kiện theo bộ ghép hiệu chỉnh chống đông, tiền sử loét; độ nhạy loại người dùng chống "
                          "đông"),
        "timeline": ("36 tháng: chuẩn bị và đạo đức 3 tháng; tuyển và theo dõi thuần tập 24 tháng; trích đơn thuốc "
                     "và phân tích 4 tháng; viết và công bố 5 tháng"),
        "limitations": ("Một cơ sở; thuốc tự mua không có trong đơn nên phân loại sai phơi nhiễm; không đo liều NSAID; "
                        "nhiễu tồn dư"),
        "summary": ("Bối cảnh: NSAID dùng phổ biến ở người cao tuổi. Mục tiêu: đánh giá liên quan giữa dùng NSAID 30 "
                    "ngày và xuất huyết tiêu hoá trên. Phương pháp: bệnh–chứng lồng trong thuần tập ngoại trú, chứng "
                    "lấy theo tập nguy cơ, hồi quy logistic có điều kiện theo bộ ghép ước lượng OR hiệu chỉnh."),
        "instrument": {"name": ("Phiếu trích đơn thuốc 30 ngày trước ngày chỉ điểm từ dữ liệu thuần tập (soạn cho đề "
                                "tài)"),
                       "source": "Đơn thuốc ghi ở các lần khám thuần tập (ma trận G3)",
                       "note": ("Không phải thang đo/PROM — phiếu trích sự kiện dùng thuốc; thử trên 20 hồ sơ ngoài "
                                "mẫu trước khi trích")}})
    hs["dac_ta_G10"] = g10
    return nc


def _ca_bat_cheo(gc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """CA BẮT CHÉO (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «case_crossover», STROBE 2007 của mã chuỗi
    bệnh–chứng, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản bệnh–chứng ghép cặp cá thể 1:2 (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 đã lưu của bệnh–chứng
    gốc; tiêu đề riêng `tieu_de`), nay CHỈ GỒM CA: người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên; mỗi
    người tự làm chứng — dùng NSAID trong cửa sổ nguy cơ 30 ngày ngay trước ngày chỉ điểm so với 2 cửa sổ đối chứng 30
    ngày của CHÍNH người đó (ngày 61–90 và 121–150 trước), cách nhau 30 ngày rửa trôi (Maclure 1991, PMID 1985444;
    Maclure & Mittleman 2000, PMID 10884952; Mittleman 1995, PMID 7785679). Mỗi người là một bộ ghép 3 dòng (1 cửa sổ
    nguy cơ + 2 cửa sổ đối chứng): tuổi, giới, tiền sử loét là đặc điểm KHÔNG ĐỔI (giống nhau trong bộ — tự triệt tiêu
    trong logistic có điều kiện); chỉ dùng thuốc chống đông theo cửa sổ vào mô hình. Bộ máy giữ nguyên: cỡ mẫu Dupont
    1988 (M = 2 cửa sổ đối chứng, φ = 0,3), logistic có điều kiện theo mã bộ ghép. Mọi số liệu là MÔ PHỎNG."""
    from gia_lap_kich_ban_them import TRA_LOI_FIRTH_DK, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    cc = _sao(gc, id_test="case_control_ca_bat_cheo",
              mo_ta=("Ca bắt chéo (chỉ gồm ca; mỗi người một cửa sổ nguy cơ 30 ngày và 2 cửa sổ đối chứng cùng độ "
                     "dài, logistic có điều kiện theo người)"),
              tieu_de=("Sử dụng thuốc chống viêm không steroid và xuất huyết tiêu hoá trên ở người từ 60 tuổi: nghiên "
                       "cứu ca bắt chéo"),
              bien_the={"ghep_cap": {"cot": "ma_bo_ghep", "so_chung": 2, "dung": ["gioi", "tuoi", "tien_su_loet"],
                                     "cot_thu_tu": "thu_tu_cua_so"}})
    bs = cc["bien_so"]
    nguon_ho_so = {"Phỏng vấn có hình thuốc + hồ sơ": "Hồ sơ kê đơn bao phủ cửa sổ 30 ngày (cùng phiếu cho 3 cửa sổ)",
                   "Phỏng vấn + hồ sơ": "Hồ sơ kê đơn và bệnh án",
                   "Phỏng vấn": "Bệnh án lúc nhập viện"}
    bs["ma_tran"] = [(*d[:6], nguon_ho_so.get(d[6], d[6]), *d[7:]) for d in bs["ma_tran"]]
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "nhom_ca", (
        "1", "Cửa sổ nguy cơ (1) so với cửa sổ đối chứng (0) của cùng người", "ket_cuc_chinh", "nhom_ca", "nhi_phan",
        "TC1", "Lịch cửa sổ theo ngày chỉ điểm (ca xác định qua nội soi)", "§4"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "nsaid_30ngay", (
        "1", "Dùng NSAID trong cửa sổ 30 ngày", "phoi_nhiem", "nsaid_30ngay", "nhi_phan", "PN1",
        "Hồ sơ kê đơn bao phủ cửa sổ 30 ngày (cùng phiếu cho 3 cửa sổ)", "§4"))
    # 23/12/2026: định nghĩa thay thế phải mang CÙNG khái niệm với dòng phơi nhiễm vừa đổi tên. Trước bản vá dòng này
    # giữ tên khái niệm của kịch bản gốc ⇒ `dinh_nghia_thay_the` không khớp dòng nào, rơi về mặc định «thay cho kết
    # cục chính»: G6 lấy số ngày dùng NSAID (0–30) làm KẾT CỤC của logistic có điều kiện mà vẫn ghi «đã chạy».
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "so_ngay_nsaid_30", (
        "1", "Dùng NSAID trong cửa sổ 30 ngày", "dinh_nghia_thay_the", "so_ngay_nsaid_30", "lien_tuc", "PN2",
        "Số ngày dùng NSAID trong cửa sổ 30 ngày ở thang liên tục, hiệu ứng trên mỗi 1 SD — thang đo gốc thay cho "
        "«có dùng» (Altman & Royston 2006, PMID 16675816)", "§9"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "chong_dong", (
        "1", "Thuốc chống đông dùng trong cửa sổ (đổi theo cửa sổ)", "hiep_bien", "chong_dong", "nhi_phan", "PN2",
        "Hồ sơ kê đơn và bệnh án", "§5"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "tien_su_loet", (
        "1", "Tiền sử loét (đặc điểm không đổi của người bệnh, trùng trong bộ)", "bien_ghep", "tien_su_loet",
        "nhi_phan", "HB1", "Hồ sơ kê đơn và bệnh án", "§6"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "tuoi", (
        "1", "Tuổi (đặc điểm của người bệnh, trùng trong bộ)", "bien_ghep", "tuoi", "lien_tuc", "HB2",
        "Hồ sơ kê đơn và bệnh án", "§6"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "gioi", (
        "1", "Giới (đặc điểm của người bệnh, trùng trong bộ)", "bien_ghep", "gioi", "nhi_phan", "HB3",
        "Bệnh án lúc nhập viện", "§6"))
    bs["ma_tran"] = _thay_ma_tran(bs["ma_tran"], "ma_bo_ghep", (
        "1", "Bộ ghép (một người bệnh: cửa sổ nguy cơ cùng 2 cửa sổ đối chứng của chính người đó)", "bo_ghep",
        "ma_bo_ghep", "lien_tuc", "BG1", "Lịch cửa sổ theo ngày chỉ điểm", "§4"))
    # 24/12/2026 (đọc trọn bài như phản biện): Phương pháp hứa kiểm xu hướng phơi nhiễm mà Kết quả không báo gì. Thứ tự
    # cửa sổ cho phép chạy phép kiểm đó bằng bộ máy sẵn có: hai phân tích độ nhạy, mỗi phân tích một cửa sổ đối chứng
    bs["ma_tran"].append(("1", "Thứ tự cửa sổ của người bệnh (để kiểm xu hướng phơi nhiễm theo thời gian)", "phan_tang",
                          "thu_tu_cua_so", "danh_dinh", "TC2", "Lịch cửa sổ theo ngày chỉ điểm", "§9"))
    nhan_moi = {"ma_bo_ghep": ("Mã bộ ghép (mã người bệnh — một cửa sổ nguy cơ và 2 cửa sổ đối chứng)", None),
                "nhom_ca": ("Cửa sổ nguy cơ (1) hay cửa sổ đối chứng (0)", "0, Cửa sổ đối chứng | 1, Cửa sổ nguy cơ")}
    bs["bo_bien"] = [(b[0], b[1], nhan_moi[b[0]][0], nhan_moi[b[0]][1] or b[3], *b[4:]) if b[0] in nhan_moi else b
                     for b in bs["bo_bien"]]
    bs["bo_bien"].append(("thu_tu_cua_so", "radio", "Thứ tự cửa sổ tính từ ngày chỉ điểm",
                          "0, Cửa sổ nguy cơ (ngày 1–30) | 1, Cửa sổ đối chứng gần (ngày 61–90) | "
                          "2, Cửa sổ đối chứng xa (ngày 121–150)", "", "", ""))
    g0, g1 = cc["pi"]["G0"], cc["pi"]["G1"]
    thoi_diem = "Cửa sổ 30 ngày ngay trước ngày chỉ điểm (ngày nhập viện), so với 2 cửa sổ đối chứng cùng độ dài"
    g0.update({"population": ("Người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên — chỉ gồm ca, mỗi người "
                              "tự làm chứng qua các cửa sổ thời gian trước biến cố"),
               "primary_outcome_timepoint": thoi_diem,
               # 24/12/2026: giả thuyết thừa kế của bệnh–chứng gốc nói «nhóm ca» và «nhóm chứng», hai nhóm không có
               "outcomes": ["Xuất huyết tiêu hoá trên (phơi nhiễm ở cửa sổ nguy cơ so với cửa sổ đối chứng của cùng "
                            "người)", "Liên quan theo từng loại NSAID"],
               "hypothesis_h0": ("Odds dùng NSAID ở cửa sổ nguy cơ bằng ở cửa sổ đối chứng của cùng người (OR có điều "
                                 "kiện bằng 1)"),
               "hypothesis_h1": ("Odds dùng NSAID ở cửa sổ nguy cơ khác ở cửa sổ đối chứng của cùng người (OR có điều "
                                 "kiện ≠ 1)"),
               "expected_direction": "Cửa sổ nguy cơ có tỷ lệ dùng NSAID cao hơn cửa sổ đối chứng",
               "finer_feasible": "Đạt — đủ ca nhập viện trong 2 năm, không cần tuyển người chứng",
               "finer_ethical": "Đạt — không can thiệp, chỉ trích hồ sơ kê đơn của người đã đồng ý, nguy cơ tối thiểu"})
    g1["primary_outcome"] = {**g1["primary_outcome"], "timepoint": thoi_diem}
    g1.update({
        "design_rationale": vi("NSAID thường dùng từng đợt ngắn; nguy cơ xuất huyết tăng nhanh khi đang dùng rồi giảm "
                               "sau ngừng; biến cố khởi phát đột ngột — ca bắt chéo so mỗi người với chính mình, loại "
                               "nhiễu do đặc điểm không đổi (tiền sử loét, thể trạng, nhiễm Helicobacter pylori mạn) "
                               "và không cần chọn người chứng (Maclure & Mittleman 2000)"),
        "objectives": ["Ước lượng liên quan giữa dùng NSAID trong 30 ngày trước và xuất huyết tiêu hoá trên ở người từ "
                       "60 tuổi, bằng thiết kế ca bắt chéo so mỗi người với chính mình"],
        "research_question": ("Ở người từ 60 tuổi, dùng NSAID trong 30 ngày trước có làm tăng nguy cơ tức thời xuất "
                              "huyết tiêu hoá trên so với các giai đoạn không dùng của chính người đó không?"),
        "population": ("Người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên xác nhận qua nội soi (chỉ gồm "
                       "ca; mỗi người tự đối chứng qua 2 cửa sổ thời gian trước biến cố)"),
        "inclusion_criteria": ["Tuổi ≥ 60",
                               "Nhập viện lần đầu vì xuất huyết tiêu hoá trên, xác nhận qua nội soi",
                               "Có hồ sơ kê đơn liên tục tại cơ sở ít nhất 150 ngày trước ngày nhập viện"],
        "exclusion_criteria": ["Xơ gan có giãn tĩnh mạch thực quản", "Ung thư đường tiêu hoá trên",
                               "Xuất huyết tiêu hoá trên trước đó"],
        "setting": "Khoa tiêu hoá bệnh viện và phòng khám ngoại trú kê đơn",
        "study_period": "2027-03 đến 2029-02",
        "intervention_or_exposure": ("Dùng NSAID trong cửa sổ 30 ngày: cửa sổ nguy cơ ngày 1–30 trước ngày chỉ điểm; "
                                     "2 cửa sổ đối chứng ngày 61–90 và 121–150 trước, lấy từ hồ sơ kê đơn"),
        "case_definition": ("Ca bệnh là người từ 60 tuổi nhập viện lần đầu vì nôn máu hoặc đi ngoài phân đen, nội soi "
                            "xác định tổn thương chảy máu ở thực quản, dạ dày hoặc tá tràng; ngày chỉ điểm là ngày "
                            "khởi phát triệu chứng"),
        # STROBE 6a/6b (K17): không có người chứng — nguồn «chứng» là thời gian đối chứng của chính ca, nêu số cửa sổ
        "control_source": ("Không chọn người chứng — nhóm chứng là thời gian đối chứng của chính ca: mỗi ca được ghép "
                           "theo chính người bệnh với 2 cửa sổ đối chứng 30 ngày (tỷ lệ 1:2) ở ngày 61–90 và 121–150 "
                           "trước ngày chỉ điểm, cùng độ dài với cửa sổ nguy cơ, cách nhau 30 ngày rửa trôi, chọn "
                           "một chiều về quá khứ vì sau xuất huyết người bệnh ngừng NSAID; mỗi ca cùng 3 cửa sổ của "
                           "mình là một bộ ghép có mã riêng — để cửa sổ đối chứng đại diện cho phân bố phơi nhiễm "
                           "NSAID thường ngày của chính người bệnh"),
        "recruitment_strategy": "Tuyển liên tiếp mọi người bệnh đủ tiêu chuẩn nhập viện vì xuất huyết tiêu hoá trên",
        "follow_up_schedule": "Không theo dõi sau nhập viện — phơi nhiễm trích từ hồ sơ trước ngày chỉ điểm",
        "study_schema_timeline": ("Ca nhập viện (ngày chỉ điểm), nội soi xác nhận → ký đồng ý → trích hồ sơ kê đơn cho "
                                  "cửa sổ nguy cơ (ngày 1–30) và 2 cửa sổ đối chứng (ngày 61–90, 121–150 trước) → ghi "
                                  "mã bộ ghép theo người"),
        "intervention_dose_adherence": "Không can thiệp; phơi nhiễm đo bằng hồ sơ kê đơn ghi trước biến cố",
        "critical_to_quality": vi("Người trích hồ sơ không biết cửa sổ nào là cửa sổ nguy cơ (lịch cửa sổ do người "
                                  "khác lập); cùng phiếu, cùng định nghĩa cho cả 3 cửa sổ"),
        "monitoring_plan": vi("Kiểm chất lượng trích hồ sơ hằng tháng trên 10% số người bệnh"),
        "benefit_risk_rationale": vi("Không can thiệp; chỉ trích hồ sơ kê đơn của người bệnh đã đồng ý tham gia"),
        "data_collection_method": ("Thu mới: người bệnh ký phiếu đồng ý khi nhập viện; phơi nhiễm đo bằng phương pháp "
                                   "trích hồ sơ kê đơn theo phiếu thu thập, cùng định nghĩa cho cửa sổ nguy cơ và 2 "
                                   "cửa sổ đối chứng"),
        "sampling_design": ["khac:chọn mẫu liên tiếp ca nhập viện; mỗi ca tự đối chứng qua 2 cửa sổ trước biến cố"],
        "bias_controls": [
            {"sai_lech": "Sai lệch thông tin về phơi nhiễm NSAID giữa cửa sổ nguy cơ và cửa sổ đối chứng",
             "bien_phap": ("Phơi nhiễm lấy từ hồ sơ kê đơn ghi trước biến cố, cùng phiếu và cùng định nghĩa cho cả 3 "
                           "cửa sổ; người trích không biết cửa sổ nào là cửa sổ nguy cơ"),
             "chieu": ("Thuốc tự mua không có trong hồ sơ làm phân loại sai không khác biệt, kéo tỷ số chênh về phía "
                       "không")},
            {"sai_lech": "Sai lệch do xu hướng phơi nhiễm theo thời gian và do chọn thời gian đối chứng",
             # không hứa «phân tích độ nhạy đổi độ dài cửa sổ»: G6 của kịch bản không chạy phân tích đó (lượt giả lập
             # 17/12/2026 nối lời hứa vào bản chép G1 ở SAP §18 — có chữ mà không có phân tích). 24/12/2026: lời hứa
             # «so tần suất dùng giữa 2 cửa sổ đối chứng» cũng không có phân tích nào ⇒ nay là hai phân tích độ nhạy,
             # mỗi câu nêu đúng chữ của SAP §9 để thống kê viên nối được (DC-SAI-LECH SL-05)
             "bien_phap": ("Cửa sổ đối chứng cùng độ dài, cách đều và có khoảng rửa trôi; kiểm xu hướng phơi nhiễm "
                           "bằng phân tích độ nhạy chỉ dùng cửa sổ đối chứng gần (ngày 61–90); phân tích độ nhạy chỉ "
                           "dùng cửa sổ đối chứng xa (ngày 121–150); chọn một chiều về quá khứ vì biến cố làm ngừng "
                           "NSAID (Janes 2005)"),
             "chieu": ("Dùng NSAID tăng dần trước biến cố (ví dụ do đau tăng) kéo tỷ số chênh ra xa giá trị không")},
            {**g1["bias_controls"][2],
             "bien_phap": ("Đặc điểm không đổi của người bệnh tự triệt tiêu do so trong cùng người; dùng thuốc chống "
                           "đông theo từng cửa sổ được hiệu chỉnh trong hồi quy logistic có điều kiện theo người")}],
        "bien_the_thiet_ke": {
            "ma": "case_crossover",
            "ly_do": ("Phơi nhiễm gián đoạn, ngắn ngày; hiệu ứng tức thời và thoáng qua; biến cố khởi phát đột ngột — "
                      "so mỗi người với chính mình loại nhiễu do đặc điểm không đổi và tránh sai lệch chọn người "
                      "chứng"),
            "nguon_ca_ngay_chi_diem": ("Mọi người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên trong "
                                       "2027-03 đến 2029-02, xác nhận qua nội soi; ngày chỉ điểm là ngày khởi phát "
                                       "triệu chứng; không chọn người chứng"),
            "cua_so_nguy_co": ("30 ngày ngay trước ngày chỉ điểm (ngày 1–30) — nguy cơ xuất huyết do NSAID tăng từ "
                               "những tuần đầu dùng thuốc và giảm sau khi ngừng"),
            "cua_so_doi_chung": ("2 cửa sổ đối chứng mỗi ca, cùng độ dài 30 ngày, ở ngày 61–90 và 121–150 trước ngày "
                                 "chỉ điểm (cách nhau 30 ngày rửa trôi); chọn một chiều về quá khứ vì sau xuất huyết "
                                 "người bệnh ngừng NSAID"),
            "phoi_nhiem_cung_cach": ("Có ít nhất một đơn NSAID bao phủ một ngày của cửa sổ, trích từ hồ sơ kê đơn bằng "
                                     "cùng phiếu cho cả 3 cửa sổ của cùng người"),
            "gia_dinh_thiet_ke": ("NSAID dùng từng đợt, hiệu ứng lên niêm mạc xuất hiện nhanh và giảm sau ngừng, xuất "
                                  "huyết khởi phát đột ngột; kiểm giả định không có xu hướng phơi nhiễm bằng hai "
                                  "phân tích độ nhạy, mỗi phân tích chỉ dùng một cửa sổ đối chứng (gần hay xa ngày "
                                  "chỉ điểm): hai tỷ số chênh khác nhau rõ thì nêu xu hướng phơi nhiễm ở hạn chế"),
            "phan_tich_tu_doi_chung": ("Hồi quy logistic có điều kiện theo người (bộ ghép), hiệu chỉnh dùng thuốc "
                                       "chống đông theo cửa sổ; tuổi, giới, tiền sử loét không đổi trong người nên tự "
                                       "triệt tiêu; tỷ số chênh có điều kiện ước lượng tỷ số nguy cơ tức thời khi đang "
                                       "dùng so với không dùng (Maclure 1991)")}})
    g1["estimand"] = {**g1["estimand"],
                      "population": "Người từ 60 tuổi nhập viện vì xuất huyết tiêu hoá trên tại cơ sở",
                      "intercurrent_events_strategy": ("Không áp dụng (phơi nhiễm đo trong các cửa sổ cố định trước "
                                                       "ngày chỉ điểm)"),
                      "population_summary_measure": ("Tỷ số chênh có điều kiện hiệu chỉnh — ước lượng tỷ số nguy cơ "
                                                     "tức thời khi đang dùng so với không dùng NSAID")}
    cc["pi"]["G3"].update({
        "phi": 0.3,
        "phi_source": ("Giả định φ = 0,3 (tương quan phơi nhiễm giữa cửa sổ nguy cơ và cửa sổ đối chứng của CÙNG một "
                       "người, cao hơn giữa hai người ghép cặp) — chưa có số liệu tại cơ sở; lực giảm khi φ tăng "
                       "(Dupont 1988, PMID 3233252)"),
        "p0_source": ("Giả định 15% cửa sổ đối chứng 30 ngày của người từ 60 tuổi có dùng NSAID — chưa có số liệu tại "
                      "cơ sở"),
        "software": "run_g3_auto.py (ca bắt chéo: M = 2 cửa sổ đối chứng mỗi ca — Dupont 1988)"})
    hs = cc["ho_so_tron_vong"]
    hs["G2"] = {**hs["G2"], "public_title": "NSAID và xuất huyết tiêu hoá trên ở người cao tuổi (ca bắt chéo)"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999985"}
    hs["tra_loi_G4"] = [(r"bien co hiem", TRA_LOI_FIRTH_DK)] + _tra_loi_sap(
        "Không áp dụng — nghiên cứu ca bắt chéo, không có can thiệp", "thuốc chống đông dùng trong cửa sổ liên quan cả "
        "việc dùng NSAID lẫn xuất huyết (gây nhiễu đổi theo cửa sổ); tuổi, giới, tiền sử loét là đặc điểm không đổi "
        "của người bệnh (hằng trong bộ ghép) nên tự triệt tiêu, không đưa vào mô hình logistic có điều kiện",
        "VIF < 5 cho các hiệp biến", "Giới (nam/nữ) — ghi trước khi xem dữ liệu",
        "Loại người có tiền sử loét dạ dày tá tràng; Chỉ dùng cửa sổ đối chứng gần (ngày 61–90); Chỉ dùng cửa sổ đối "
        "chứng xa (ngày 121–150)")
    # Chỉ hiệp biến ĐỔI THEO CỬA SỔ vào mô hình có điều kiện. Độ nhạy «loại cửa sổ có dùng chống đông» của gốc không
    # dùng được: lọc theo hiệp biến đổi theo cửa sổ cắt rời bộ ghép và để mô hình không còn hiệp biến nào (đặc tả G6
    # từ chối danh sách hiệp biến rỗng). Thay bằng giới hạn ở người chưa từng loét — tiền sử loét không đổi trong
    # người nên lọc giữ trọn bộ ghép.
    for pt in hs["g6"]:
        ts = pt.get("tham_so")
        if isinstance(ts, dict) and ts.get("covariates"):
            pt["tham_so"] = {**ts, "covariates": [c for c in ts["covariates"] if c == "chong_dong"]}
        if pt.get("id") == "DN_khong_chong_dong":
            pt.update({"id": "DN_khong_tien_su_loet", "sap_neo": "Loại người có tiền sử loét dạ dày tá tràng",
                       "mo_ta": "Chỉ người chưa từng loét dạ dày tá tràng (giữ trọn bộ ghép)",
                       "tham_so": {"loc": "tien_su_loet == 0", "covariates": ["chong_dong"]}})
    # bỏ một cửa sổ đối chứng vẫn giữ mỗi người đủ một cặp (nguy cơ, đối chứng) nên bộ ghép không bị cắt rời
    hs["g6"] += [{"id": f"DN_cua_so_{ma}", "vai": "do_nhay", "sap_muc": "§9",
                  "sap_neo": f"Chỉ dùng cửa sổ đối chứng {ten}", "ke_thua": True,
                  "mo_ta": f"Chỉ so với cửa sổ đối chứng {ten} ngày chỉ điểm ({ngay}), kiểm xu hướng phơi nhiễm",
                  "tham_so": {"loc": f"thu_tu_cua_so != {bo}", "covariates": ["chong_dong"]}}
                 for ma, ten, ngay, bo in (("gan", "gần", "ngày 61–90", 2), ("xa", "xa", "ngày 121–150", 1))]
    hs["g6"][0]["mo_ta"] = ("NSAID trong cửa sổ 30 ngày và xuất huyết tiêu hoá trên (OR có điều kiện theo người, hiệu "
                            "chỉnh chống đông)")
    dg = copy.deepcopy(hs["dien_giai"])
    for r in dg["bang"]:
        if r["lay"] == "or_hieu_chinh" and r["gate"] == "G6":
            r["y_nghia"] = "Odds dùng NSAID ở cửa sổ nguy cơ cao hơn cửa sổ đối chứng của cùng người"
        elif r["lay"] == "or_tho_dk":
            r["thuoc_do"] = "OR thô có điều kiện (theo người)"
        elif r["gate"] == "G6_DN_khong_chong_dong":
            r.update({"ket_cuc": "Độ nhạy: loại người có tiền sử loét", "gate": "G6_DN_khong_tien_su_loet",
                      "y_nghia": "Liên quan còn ở người chưa từng loét"})
    dg["bang"] += [{"ket_cuc": f"Độ nhạy: chỉ cửa sổ đối chứng {ten}", "thuoc_do": "OR hiệu chỉnh",
                    "lay": "or_hieu_chinh", "gate": f"G6_DN_cua_so_{ma}",
                    "y_nghia": "Kiểm xu hướng phơi nhiễm: so với kết quả của cửa sổ đối chứng còn lại"}
                   for ma, ten in (("gan", "gần (ngày 61–90)"), ("xa", "xa (ngày 121–150)"))]
    dg["muc_2"] = ("Dùng NSAID trong cửa sổ 30 ngày trước đi kèm odds xuất huyết tiêu hoá trên cao hơn có ý nghĩa "
                   "thống kê (OR có điều kiện hiệu chỉnh {or_hieu_chinh}; KTC 95% "
                   "{or_hieu_chinh_duoi}–{or_hieu_chinh_tren}; p = {or_hieu_chinh_p}). Vì mỗi người so với chính mình, "
                   "tỷ số chênh này ước lượng tỷ số nguy cơ tức thời khi đang dùng so với khi không dùng NSAID. Về ý "
                   "nghĩa lâm sàng, thiết kế chỉ gồm ca không cho nguy cơ tuyệt đối; số người dùng NSAID thêm cho một "
                   "ca xuất huyết cần tỷ lệ biến cố nền của quần thể.")
    dg["muc_4"] = ("Điểm mạnh: mỗi người tự làm chứng nên đặc điểm không đổi (tiền sử loét, thể trạng, nhiễm "
                   "Helicobacter pylori mạn) không gây nhiễu, không có sai lệch chọn người chứng, phơi nhiễm lấy từ "
                   "hồ sơ kê đơn ghi trước biến cố; cỡ mẫu {n} cửa sổ, phân tích theo SAP đã khoá. Hạn chế: thuốc tự "
                   "mua không có trong hồ sơ làm phân loại sai phơi nhiễm, thường kéo ước lượng về phía không; dùng "
                   "NSAID tăng dần trước biến cố (do đau tăng) có thể kéo ước lượng ra xa giá trị không, nên bảng trên "
                   "báo riêng tỷ số chênh với từng cửa sổ đối chứng để người đọc tự so; nhiễu đổi "
                   "theo thời gian chưa đo (aspirin liều thấp tự mua, rượu) có thể lệch theo cả hai hướng; một cơ sở, "
                   "chỉ khái quát cho người từ 60 tuổi nhập viện.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {n} cửa sổ thời gian của các người bệnh (mỗi người một cửa sổ nguy "
                                            "cơ và 2 cửa sổ đối chứng), dùng NSAID trong cửa sổ 30 ngày đi kèm odds "
                                            "xuất huyết tiêu hoá trên cao hơn: OR có điều kiện hiệu chỉnh "
                                            "{or_hieu_chinh} (KTC 95% {or_hieu_chinh_duoi}–{or_hieu_chinh_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi, đợt dùng NSAID trong 30 ngày trước liên quan với "
                                            "nguy cơ tức thời xuất huyết tiêu hoá trên cao hơn; cần cân nhắc chỉ định "
                                            "và bảo vệ dạ dày cả khi dùng ngắn ngày."),
        r"diem manh khac": ("Mỗi người tự làm chứng; phơi nhiễm ghi trước biến cố"),
        r"mesh terms": ("Anti-Inflammatory Agents, Non-Steroidal; Gastrointestinal Hemorrhage; Aged; Cross-Over "
                        "Studies; Case-Control Studies")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {**hs["phan_bien_G8"], "thiet_ke": "Ca bắt chéo",
                          "gop_y_nho": [hs["phan_bien_G8"]["gop_y_nho"][0],
                                        ("Phương pháp — phơi nhiễm", "Ghi rõ mốc tính của cửa sổ nguy cơ và từng cửa "
                                         "sổ đối chứng (STROBE mục 7)"),
                                        ("Phương pháp — chọn thời gian đối chứng", "Ghi rõ lý do chọn hai cửa sổ đối "
                                         "chứng và khoảng rửa trôi (STROBE mục 6b)")],
                          "checklist": "STROBE (bệnh–chứng, thiết kế ca bắt chéo)",
                          "checklist_thieu": ("mục 6b (lý do chọn thời gian đối chứng), mục 12d (xử lý các cửa sổ của "
                                              "cùng một người trong phân tích)"),
                          "cau_hoi": ["Có xu hướng dùng NSAID tăng dần trước biến cố làm lệch so sánh không?",
                                      "Độ dài cửa sổ nguy cơ 30 ngày dựa trên căn cứ nào?"]}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        "bias_risks": "Phân loại sai phơi nhiễm do thuốc tự mua; xu hướng phơi nhiễm theo thời gian; nhiễu đổi theo "
                      "thời gian chưa đo",
        "bias_controls": ("Mỗi người tự làm chứng qua 2 cửa sổ đối chứng cùng độ dài, có rửa trôi; phơi nhiễm lấy từ "
                          "hồ sơ kê đơn ghi trước biến cố bằng cùng phiếu; hồi quy logistic có điều kiện theo người "
                          "hiệu chỉnh chống đông theo cửa sổ; độ nhạy loại người có tiền sử loét và dùng riêng từng "
                          "cửa sổ đối chứng"),
        "timeline": ("30 tháng: chuẩn bị và đạo đức 3 tháng; tuyển ca và trích hồ sơ 24 tháng; phân tích và viết, "
                     "công bố 3 tháng"),
        "limitations": ("Một cơ sở; thuốc tự mua không có trong hồ sơ nên phân loại sai phơi nhiễm; không đo liều "
                        "NSAID; xu hướng phơi nhiễm theo thời gian"),
        "summary": ("Bối cảnh: NSAID dùng từng đợt ngắn phổ biến ở người cao tuổi. Mục tiêu: đánh giá liên quan giữa "
                    "dùng NSAID trong 30 ngày trước và xuất huyết tiêu hoá trên. Phương pháp: ca bắt chéo, mỗi người "
                    "tự đối chứng qua 2 cửa sổ trước biến cố, hồi quy logistic có điều kiện theo người ước lượng OR "
                    "hiệu chỉnh."),
        "instrument": {"name": "Phiếu trích hồ sơ kê đơn theo cửa sổ 30 ngày (soạn cho đề tài)",
                       "source": "Hồ sơ kê đơn tại cơ sở (ma trận G3)",
                       "note": ("Không phải thang đo/PROM — phiếu trích sự kiện dùng thuốc theo lịch cửa sổ; thử trên "
                                "20 hồ sơ ngoài mẫu trước khi trích")}})
    hs["dac_ta_G10"] = g10
    return cc


#: 06/12/2026 (phần B M4 — kịch bản trọn vòng kết cục ĐẾM): tham số MÔ PHỎNG. Tỷ suất nền r0 = 0,10 liều bỏ lỡ mỗi ngày
#: lấy từ Vrijens 2008 (PMID 18480115: hộp thuốc điện tử của 4783 người tăng huyết áp — người còn dùng thuốc bỏ khoảng
#: 10% liều đã kê mỗi ngày); IRR 0,80 (giảm 20% liều bỏ lỡ) là MCID do chủ nhiệm ấn định; tham số phân tán k = 1,0
#: (NB2, Var = μ + kμ²) là giả định thận trọng, chưa có số liệu tại cơ sở. Zhu & Lakkis 2014 (PMID 24038204) phương
#: pháp 3, thời gian theo dõi kỳ vọng 170 ngày (lịch 182 ngày, khoảng 10% ngừng sớm) ⇒ 336 người mỗi nhóm, 672 phân
#: tích được, lực 80%; bù 5% người không có số liệu theo dõi nào ⇒ tuyển 708. Bộ sinh: 10% người ngừng ở ngày đều trong
#: [14, 182), γ ~ Gamma(1/k, k), số liều bỏ lỡ ~ Poisson(r0 · IRR^nhóm · t · γ).
NHI_THUC_AM = {"n_phan_tich": 672, "n_tuyen": 708, "r0": 0.10, "irr": 0.80, "k": 1.0, "mu_t": 170, "toi_da": 182,
               "bo_cuoc": 0.10, "bo_cuoc_som": 14, "mat_han": 0.05}


def _nhi_thuc_am(rct: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THỬ NGHIỆM NGẪU NHIÊN KẾT CỤC ĐẾM (06/12/2026 — bác sĩ duyệt phương án (b) của đánh giá cổng G6: «Mỗi họ là một
    PR: hàm phân tích + họ trong HO_SAP/_HO_SCRIPT + kịch bản giả lập trọn vòng + kiểm chéo R» — họ nhi_thuc_am, M4).

    Kế thừa RCT tin nhắn nhắc uống thuốc (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề
    riêng `tieu_de`); khác từ G1: kết cục chính là SỐ LIỀU thuốc hạ áp bỏ lỡ ghi bằng hộp thuốc điện tử trong thời gian
    theo dõi thực — kết cục đếm, quá phân tán (người bỏ nhiều, người không bỏ liều nào), thời gian theo dõi khác nhau
    khi ngừng sớm. Phân tích chính: hồi quy nhị thức âm NB2 liên kết log, offset log số ngày theo dõi (vai «thoi_gian»
    của ma trận), hiệu chỉnh tuổi và giới theo SAP §5; ước lượng chính là tỷ số tỷ suất (IRR) của nhóm. Độ nhạy: không
    hiệu chỉnh. Khối `gate_params.G1.bien_the_thiet_ke` mã «count_outcome» ⇒ G3 theo bộ tính Zhu & Lakkis 2014. Mọi số
    liệu là MÔ PHỎNG."""
    p = NHI_THUC_AM
    nt = p["n_tuyen"] // 2
    nb = _sao(rct, id_test="rct_nhi_thuc_am", goc="rct_nhi_phan", nen_g0_tu="rct_nhi_phan",
              mo_ta="RCT kết cục đếm: số liều thuốc bỏ lỡ trong 6 tháng — hồi quy nhị thức âm, offset log thời gian",
              tieu_de=("Tin nhắn nhắc uống thuốc và số liều thuốc hạ áp bỏ lỡ trong 6 tháng ở người tăng huyết áp điều "
                       "trị ngoại trú: thử nghiệm ngẫu nhiên có đối chứng"),
              bien_the={"nhi_thuc_am": {"ket_cuc": "so_lieu_bo_lo", "thoi_gian": "so_ngay_theo_doi",
                                        "hoan_thanh": "theo_doi_du", "r0": p["r0"], "irr": p["irr"], "k": p["k"],
                                        "toi_da": p["toi_da"], "bo_cuoc": p["bo_cuoc"],
                                        "bo_cuoc_som": p["bo_cuoc_som"]}})
    nb["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_ngau_nhien", "text", "Ngày ngẫu nhiên hoá", "", "date_dmy", "", ""),
            ("nhom", "radio", "Nhóm phân bổ", "1, Tin nhắn nhắc uống thuốc | 0, Chăm sóc thường quy", "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("so_ngay_theo_doi", "text", "Số ngày theo dõi bằng hộp thuốc điện tử (từ ngẫu nhiên hoá đến lần đọc hộp "
             "cuối)", "", "integer", "1", str(p["toi_da"])),
            ("theo_doi_du", "radio", "Hoàn thành 6 tháng theo dõi", "1, Đủ 182 ngày | 0, Ngừng theo dõi trước 6 tháng",
             "", "", ""),
            ("so_lieu_bo_lo", "text", "Số liều thuốc hạ áp bỏ lỡ trong thời gian theo dõi (hộp thuốc điện tử)", "",
             "integer", "0", str(p["toi_da"])),
            ("bien_co_bat_loi", "radio", "Có biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì "
             "tin nhắn)", "0, Không | 1, Có", "", "", "")],
        "ma_tran": [
            ("1", "số liều thuốc hạ áp bỏ lỡ", "ket_cuc_chinh", "so_lieu_bo_lo", "dem", "C1",
             "Hộp thuốc điện tử ghi mỗi lần mở nắp; liều bỏ lỡ là ngày không mở hộp trong khung giờ uống thuốc đã kê",
             "SAP §4 kết cục chính"),
            ("1", "thời gian theo dõi", "thoi_gian", "so_ngay_theo_doi", "lien_tuc", "T1",
             "Số ngày hộp thuốc điện tử ghi nhận, từ ngẫu nhiên hoá đến lần đọc hộp cuối",
             "SAP §4 offset log thời gian theo dõi"),
            ("1", "nhóm nhận tin nhắn nhắc uống thuốc", "phoi_nhiem", "nhom", "nhi_phan", "R1", "danh sách ngẫu nhiên",
             "SAP §4 nhóm so sánh"),
            ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "A1", "phiếu", "SAP §5 hiệp biến"),
            ("1", "giới", "hiep_bien", "gioi", "nhi_phan", "A2", "phiếu", "SAP §5 hiệp biến"),
            ("1", "hoàn thành 6 tháng theo dõi", "mo_ta", "theo_doi_du", "nhi_phan", "F1", "phiếu theo dõi",
             "Mô tả ngừng theo dõi sớm (CONSORT 2025 mục 13)"),
            ("1", "biến cố bất lợi (tổn hại)", "ton_hai", "bien_co_bat_loi", "nhi_phan", "S1", "phiếu biến cố",
             "SAP §15 tổn hại")]}
    g0, g1, g3 = nb["pi"]["G0"], nb["pi"]["G1"], nb["pi"]["G3"]
    # Tên kết cục nêu cả KHÁI NIỆM (tuân thủ dùng thuốc — miền đo mà truy vấn G0 kế thừa phủ bằng "Medication
    # Adherence"[MeSH]) lẫn CÁCH ĐO (số liều bỏ lỡ); chỉ ghi cách đo thì G0-AUTO-08 không đối chiếu được khái niệm.
    ket_cuc = "Số liều thuốc hạ áp bỏ lỡ (chỉ số tuân thủ dùng thuốc)"
    do_kc = ("Số liều bỏ lỡ ghi bằng hộp thuốc điện tử trên số ngày theo dõi thực (tỷ suất liều bỏ lỡ mỗi ngày theo "
             "dõi)")
    # SPIRIT 2025 mục 16 đòi THỜI ĐIỂM đánh giá: bộ sinh viết «đánh giá tại <mốc>» ⇒ mốc mở đầu bằng tháng
    moc = ("Tháng 6 (182 ngày) — số liều bỏ lỡ cộng dồn từ ngẫu nhiên hoá, hoặc đến lần đọc hộp cuối khi ngừng theo "
           "dõi sớm")
    g0.update({
        "outcomes": [f"{ket_cuc} trong 6 tháng theo hộp thuốc điện tử (tỷ suất mỗi ngày theo dõi)",
                     "Tỷ lệ người không bỏ liều nào trong thời gian theo dõi", "Biến cố bất lợi trong 6 tháng"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Tỷ suất liều bỏ lỡ ở nhóm tin nhắn bằng nhóm chăm sóc thường quy (tỷ số tỷ suất bằng 1)",
        "hypothesis_h1": "Tỷ suất liều bỏ lỡ ở nhóm tin nhắn khác nhóm chăm sóc thường quy (tỷ số tỷ suất khác 1)",
        "expected_direction": "Nhóm tin nhắn bỏ lỡ ít liều hơn (tỷ số tỷ suất nhỏ hơn 1)",
        "novelty_justification": vi("Vrijens 2008 (PMID 18480115) theo dõi hộp thuốc điện tử cho thấy người dùng thuốc "
                                    "hạ áp bỏ khoảng 10% liều mỗi ngày; TEXT4BP (PMID 35342691) đo huyết áp chứ không "
                                    "đếm liều bỏ lỡ; chưa có thử nghiệm tại Việt Nam đếm liều bỏ lỡ bằng hộp thuốc "
                                    "điện tử khi nhận tin nhắn nhắc uống thuốc"),
        "finer_feasible": f"Đạt — {p['n_tuyen']} người tuyển liên tiếp tại phòng khám ngoại trú trong 12 tháng"})
    g1.update({
        "design_rationale": vi("Câu hỏi điều trị (G0 treatment/superiority) — thử nghiệm ngẫu nhiên song song 2 nhánh, "
                               "tỷ lệ 1:1; kết cục là SỐ liều bỏ lỡ (đếm, quá phân tán, thời gian theo dõi khác nhau "
                               "khi ngừng sớm) nên phân tích bằng hồi quy nhị thức âm có offset log thời gian theo "
                               "dõi"),
        "objectives": ["So sánh tỷ suất liều thuốc hạ áp bỏ lỡ trong 6 tháng (hộp thuốc điện tử) giữa nhóm nhận tin "
                       "nhắn nhắc uống thuốc và nhóm chăm sóc thường quy"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc có làm giảm số liều "
                              "thuốc hạ áp bỏ lỡ trong 6 tháng so với chăm sóc thường quy không?"),
        # 15/12/2026 (CONSORT-Outcomes 2022): chỉ số phân tích + cách tổng hợp của kết cục chính do PI chốt ở G1
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "đếm",
                            "analysis_metric": ("giá trị cuối — số liều bỏ lỡ cộng dồn đến tháng 6 trên số ngày theo "
                                                "dõi thực"),
                            "aggregation": "tỷ suất liều bỏ lỡ mỗi ngày theo dõi, theo nhóm"},
        "secondary_outcomes": ["Tỷ lệ người không bỏ liều nào trong thời gian theo dõi",
                               "Biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn)"],
        "follow_up_schedule": ("Ngẫu nhiên hoá (phát hộp thuốc điện tử), đọc hộp ở tháng 2, tháng 4 và tháng 6 (± 2 "
                               "tuần)"),
        "study_schema_timeline": ("Sàng lọc → ngẫu nhiên hoá, phát hộp thuốc điện tử → can thiệp 6 tháng → đọc hộp "
                                  "tháng 2, 4 và 6"),
        "critical_to_quality": ("Hộp thuốc điện tử hoạt động và đọc được ở mọi lần tái khám; ghi đúng ngày ngừng theo "
                                "dõi khi người tham gia ngừng sớm"),
        "data_collection_method": ("Điều dưỡng nghiên cứu phát hộp thuốc điện tử lúc ngẫu nhiên hoá, đọc dữ liệu hộp ở "
                                   "tháng 2, 4 và 6; ghi số ngày theo dõi thực và số liều bỏ lỡ"),
        "evidence_summary": ("Vrijens 2008: hộp thuốc điện tử của 4783 người tăng huyết áp trong 21 nghiên cứu pha IV "
                             "— người còn dùng thuốc bỏ khoảng 10% liều đã kê mỗi ngày (PMID 18480115); TEXT4BP: 200 "
                             "người tăng huyết áp ở Nepal, tin nhắn 3 lần mỗi tuần trong 3 tháng, hiệu huyết áp tâm "
                             "thu điều chỉnh −6,50 mmHg (KTC 95% −12,6 đến −0,33) sau 3 tháng (PMID 35342691)"),
        "knowledge_gap": ("Thiếu thử nghiệm tại Việt Nam đo trực tiếp số liều thuốc hạ áp bỏ lỡ bằng hộp thuốc điện tử "
                          "khi nhận tin nhắn nhắc uống thuốc"),
        "estimand": {"population": "Người tăng huyết áp điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": "Tin nhắn nhắc uống thuốc so với chăm sóc thường quy",
                     "variable": "Số liều thuốc hạ áp bỏ lỡ trên số ngày theo dõi bằng hộp thuốc điện tử",
                     "intercurrent_events_strategy": ("Treatment-policy cho ngừng nhận tin nhắn hoặc đổi thuốc; người "
                                                      "ngừng theo dõi sớm đóng góp số liều bỏ lỡ và số ngày đã theo "
                                                      "dõi (offset log), không điền khuyết"),
                     "population_summary_measure": ("Tỷ số tỷ suất liều bỏ lỡ (tin nhắn / chăm sóc thường quy), hiệu "
                                                    "chỉnh tuổi và giới")},
        "bien_the_thiet_ke": {
            "ma": "count_outcome",
            "ly_do": ("Kết cục là số liều bỏ lỡ — số đếm quá phân tán (nhiều người không bỏ liều nào, một số người bỏ "
                      "nhiều) với thời gian theo dõi khác nhau giữa người; hồi quy nhị thức âm có offset log thời gian "
                      "giữ thông tin số lượng và dùng mọi ngày đã theo dõi"),
            "ket_cuc_dem": "Số liều thuốc hạ áp bỏ lỡ ghi bằng hộp thuốc điện tử, số nguyên từ 0",
            "thoi_gian_theo_doi": ("Số ngày hộp thuốc điện tử ghi nhận từ ngẫu nhiên hoá đến lần đọc hộp cuối (tối đa "
                                   "182 ngày); vào mô hình qua offset log"),
            "phan_tan": ("NB2: phương sai = μ + kμ², k ước lượng hợp lý cực đại; báo kiểm định tỷ số hợp lý so với "
                         "Poisson"),
            "so_khong": ("Báo số người có 0 liều bỏ lỡ quan sát được so với kỳ vọng theo mô hình; không dùng mô hình "
                         "zero-inflated khi SAP không khai"),
            "co_mau": {
                "phuong_phap": ("Zhu & Lakkis 2014 — so sánh hai tỷ suất nhị thức âm, phương pháp 3 (phương sai dưới "
                                "H0 theo tỷ suất gộp), xấp xỉ chuẩn trên thang log"),
                "nguon": ("PMID 24038204 (Zhu & Lakkis 2014); tỷ suất nền 0,10 liều bỏ lỡ mỗi ngày theo Vrijens 2008 "
                          "(PMID 18480115); tỷ số tỷ suất 0,80 là MCID do chủ nhiệm ấn định; k = 1,0 và thời gian theo "
                          "dõi kỳ vọng 170 ngày là giả định, chưa có số liệu tại cơ sở"),
                "ket_qua": (f"{p['n_phan_tich']} người phân tích được ({p['n_phan_tich'] // 2} mỗi nhóm); lực "
                            "80,0%"),
                "tham_so": {"r0": p["r0"], "irr": p["irr"], "k": p["k"], "mu_t": p["mu_t"],
                            "n": p["n_phan_tich"], "alpha": 0.05, "luc": 0.80}}}})
    g3.update({"effect_type": "RR", "effect_size": p["irr"], "p0": p["r0"], "dropout": p["mat_han"],
               "p0_source": ("PMID: 18480115 (Vrijens 2008) — tỷ suất nền 0,10 liều bỏ lỡ mỗi ngày theo dõi; là tỷ "
                             "SUẤT của bộ tính nhị thức âm (Zhu & Lakkis 2014), công thức hai tỷ lệ của mã chuỗi chỉ "
                             "để đối chiếu"),
               "effect_source": ("MCID do chủ nhiệm ấn định: tỷ số tỷ suất liều bỏ lỡ 0,80 (giảm 20%) — mức thay đổi "
                                 "tuân thủ có ý nghĩa với người tăng huyết áp; nền tỷ suất theo Vrijens 2008 (PMID "
                                 "18480115)"),
               "dropout_source": ("Giả định 5% người không có số liệu theo dõi nào sau ngẫu nhiên hoá (không nhận hoặc "
                                  "làm mất hộp thuốc điện tử) — chưa có nguồn y văn; người ngừng sớm vẫn phân tích nhờ "
                                  "offset log thời gian"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính nhị thức âm Zhu & Lakkis 2014)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Zhu & Lakkis 2014 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù 5% không có số liệu theo dõi ⇒ "
                                        f"{p['n_tuyen']} người ({nt} mỗi nhóm)")})
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Tin nhắn nhắc uống thuốc và số liều thuốc hạ áp bỏ lỡ trong 6 tháng"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999974"}
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(  # kết cục đếm: biến cố theo «kết cục an toàn» của SAP biến thể
        bien_co="chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn và cơn tăng huyết áp từ 180/110 mmHg trở lên")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Biến cố bất lợi trong 6 tháng (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn) ghi "
                             "theo phiếu biến cố, so theo nhóm phân bổ"),
        (r"^gia dinh", "Số liều bỏ lỡ theo phân phối nhị thức âm NB2 (phương sai = μ + kμ²); log tỷ suất tuyến tính "
                       "theo nhóm và hiệp biến; offset log thời gian đúng (tỷ suất không đổi theo thời gian theo dõi); "
                       "kiểm định tỷ số hợp lý so với Poisson; số người có 0 liều bỏ lỡ quan sát so với kỳ vọng"),
        *[x for x in hs["tra_loi_G4"] if x[0] in (r"dag|ly do lam sang", r"nhom nho tien dinh", r"^dieu chinh",
                                                   r"bien co hiem")],
        (r"kich ban cu the", "Mô hình nhị thức âm không hiệu chỉnh hiệp biến"),
        (r"dinh nghia ton hai|harms", "Biến cố bất lợi trong 6 tháng theo dõi: chóng mặt, hạ huyết áp tư thế, phiền vì "
                                      "tin nhắn"),
        (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi ở từng nhóm theo nhóm được phân "
                                     "bổ; hiệu số nguy cơ kèm KTC 95%, mang tính mô tả"),
        (r"cai thien va theo doi tuan thu", "Theo dõi tỷ lệ tin nhắn gửi thành công theo kế hoạch; dữ liệu hộp thuốc "
                                            "điện tử đọc ở tháng 2, 4 và 6 là kết cục chính, không dùng để can thiệp")]
    ts_nb = {"loai_dac_thu": "nhi_thuc_am", "outcome": "so_lieu_bo_lo", "nhom": "nhom", "covariates": ["tuoi", "gioi"],
             "thoi_gian_phoi_nhiem": "so_ngay_theo_doi"}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Số liều bỏ lỡ: tỷ số tỷ suất nhóm (nhị thức âm NB2, offset log số ngày theo dõi, hiệu "
                           "chỉnh tuổi, giới)"), "tham_so": ts_nb},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_tho", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Mô hình nhị thức âm không hiệu chỉnh hiệp biến",
                 "mo_ta": "Độ nhạy: tỷ số tỷ suất thô (nhị thức âm không hiệu chỉnh)", "ke_thua": True,
                 "tham_so": {"covariates": []}}]
    don_vi = "Tỷ số tỷ suất liều bỏ lỡ (tin nhắn / chăm sóc thường quy), hiệu chỉnh"
    hs["dien_giai"] = {
        "bang": [_dong("Số liều thuốc hạ áp bỏ lỡ trong 6 tháng", don_vi, "nb_irr", "G6",
                       "Nhỏ hơn 1 là nhóm tin nhắn bỏ lỡ ít liều hơn trên mỗi ngày theo dõi; KTC 95% so với MCID "
                       "0,80: {nb_mcid}"),
                 _dong("Nhóm nhỏ: nữ", don_vi, "nb_irr", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", don_vi, "nb_irr", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: không hiệu chỉnh", "Tỷ số tỷ suất thô (nhị thức âm)", "nb_irr", "G6_DN_tho",
                       "Gần ước lượng hiệu chỉnh vì ngẫu nhiên hoá cân bằng tuổi, giới")],
        "muc_2": ("Tỷ suất liều bỏ lỡ ở nhóm tin nhắn bằng {nb_irr} lần nhóm chăm sóc thường quy (tỷ số tỷ suất hiệu "
                  "chỉnh; KTC 95% {nb_irr_duoi}–{nb_irr_tren}; p = {nb_irr_p}), với {nb_bien_co1} liều bỏ lỡ trong "
                  "{nb_ngay1} ngày theo dõi ở nhóm tin nhắn so với {nb_bien_co0} liều trong {nb_ngay0} ngày ở nhóm "
                  "chăm sóc thường quy (tỷ suất thô {nb_ty_suat1} so với {nb_ty_suat0} liều mỗi ngày), trong {nb_n} "
                  "người. Dữ liệu quá phân tán rõ (θ = {nb_theta}; kiểm định tỷ số hợp lý so với Poisson "
                  "{nb_lr_p}), nên mô hình Poisson sẽ cho KTC hẹp giả. Về ý nghĩa lâm sàng, KTC 95% đặt cạnh MCID "
                  "là tỷ số tỷ suất 0,80 (giảm 20%) chủ nhiệm ấn định khi tính cỡ mẫu: {nb_mcid}. Hai trục được báo "
                  "tách riêng: ý nghĩa thống kê không "
                  "đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Vrijens và cộng sự (2008) theo dõi hộp thuốc điện tử của 4783 người tăng huyết áp và thấy người còn "
                  "dùng thuốc bỏ khoảng 10% liều mỗi ngày (PMID 18480115); tỷ suất thô ở nhóm chăm sóc thường quy ở "
                  "đây đặt cạnh mức đó. Thử nghiệm TEXT4BP (PMID 35342691) đo huyết áp chứ không đếm liều bỏ lỡ, nên "
                  "chỉ đối chiếu được chiều tác động."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá, kết cục đo khách quan bằng hộp thuốc điện tử, mô hình nhị thức âm có "
                  "offset log giữ người ngừng theo dõi sớm trong phân tích, cỡ mẫu {nb_n} người. Hạn chế: mở hộp "
                  "không chắc là đã uống thuốc nên có thể có sai lệch đo lường; không làm mù người tham gia; giả định "
                  "tỷ suất bỏ liều không đổi theo thời gian theo dõi; người ngừng sớm có thể bỏ liều nhiều hơn trước "
                  "khi ngừng; độ chính xác có hạn — KTC 95% của tỷ số tỷ suất trải từ {nb_irr_duoi} đến "
                  "{nb_irr_tren}; một cơ sở, nên kết quả chỉ khái quát cho người tăng huyết áp dùng điện thoại di "
                  "động khám ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: tin nhắn nhắc uống thuốc là can thiệp chi phí thấp; giảm liều bỏ lỡ chưa đủ để "
                  "đổi khuyến cáo khi chưa đo huyết áp và kết cục tim mạch. Hướng tiếp: thử nghiệm nhiều cơ sở đo cả "
                  "huyết áp và tuân thủ bằng hộp thuốc điện tử.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"ai thuc hien can thiep": ("Điều dưỡng phụ trách chương trình tin nhắn (không tham gia đọc hộp thuốc) cài "
                                    "lịch gửi tự động theo giờ uống thuốc của từng người, kiểm nhật ký gửi tin hằng "
                                    "tuần và gửi lại tin bị lỗi"),
        r"khong dien truoc khi phan tich": ("Trong {nb_n} người được phân tích, tỷ số tỷ suất liều bỏ lỡ (tin "
                                            "nhắn / chăm sóc thường quy) là {nb_irr} (KTC 95% "
                                            "{nb_irr_duoi}–{nb_irr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp điều trị ngoại trú, tin nhắn nhắc uống thuốc so với "
                                            "chăm sóc thường quy cho tỷ số tỷ suất liều thuốc bỏ lỡ {nb_irr} (KTC 95% "
                                            "{nb_irr_duoi}–{nb_irr_tren}) trong 6 tháng."),
        r"khong chua ket cuc phu": "Biến cố bất lợi trình bày ở khối Tác hại theo nhóm",
        r"khong chay gan da tri": ("Không gán đa trị — người ngừng theo dõi sớm đóng góp số liều bỏ lỡ và số ngày đã "
                                   "theo dõi qua offset log, khớp SAP §6"),
        r"giai thich sinh hoc": ("Cơ chế giả định là tin nhắn đúng giờ uống thuốc giảm quên liều; nghiên cứu này không "
                                 "đo nồng độ thuốc trong máu"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với Vrijens 2008 (PMID 18480115) và "
                                              "TEXT4BP (PMID 35342691)"),
        r"mesh terms": "Hypertension; Text Messaging; Medication Adherence; Antihypertensive Agents; Negative Binomial "
                       "Distribution"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tin nhắn nhắc uống thuốc và số liều thuốc hạ áp bỏ lỡ trong 6 tháng: thử nghiệm ngẫu nhiên",
        "thiet_ke": "Thử nghiệm ngẫu nhiên có đối chứng, hai nhánh song song, kết cục đếm",
        "ly_do": ("Ngẫu nhiên hoá và hồi quy nhị thức âm theo SAP đã khoá; tỷ số tỷ suất {nb_irr} (KTC 95% "
                  "{nb_irr_duoi}–{nb_irr_tren}) đúng như tệp kết quả. Còn vài điểm trình bày theo CONSORT."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — phân bố", "Bổ sung biểu đồ phân bố số liều bỏ lỡ theo nhóm và số người có 0 liều bỏ "
                                            "lỡ"),
                      ("Phương pháp — mô hình", "Nêu rõ offset log thời gian theo dõi và cách ước lượng θ")],
        "cau_hoi": ["Người ngừng theo dõi sớm có tỷ suất bỏ liều khác người theo dõi đủ 6 tháng không?",
                    "Mở hộp thuốc điện tử phản ánh việc uống thuốc tới mức nào ở quần thể này?"],
        "checklist_thieu": ("mục số người ngừng theo dõi sớm theo nhóm, mục tác hại (biến cố bất lợi do tin nhắn), "
                            "mục tiếp cận đề cương")}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": ("Không làm mù người tham gia; nhiễm chéo (nhóm chứng tự cài nhắc thuốc); mở hộp không đồng "
                       "nghĩa uống thuốc; ngừng theo dõi sớm có thể liên quan mức bỏ liều"),
        "bias_controls": ("Ngẫu nhiên hoá theo khối, giấu phân bổ; người đọc hộp thuốc không biết nhánh; phân tích "
                          "theo ý định điều trị bằng hồi quy nhị thức âm offset log thời gian, giữ người ngừng sớm"),
        "literature_review": ("Vrijens 2008 (PMID 18480115): người tăng huyết áp bỏ khoảng 10% liều mỗi ngày theo hộp "
                              "thuốc điện tử; TEXT4BP (PMID 35342691) báo hiệu huyết áp tâm thu sau 3 tháng nhận tin "
                              "nhắn; chưa có thử nghiệm đếm liều bỏ lỡ tại Việt Nam"),
        "literature_disagreements": ("Độ lớn tác động khác nhau theo tần suất tin nhắn, thời gian theo dõi và cách đo "
                                     "tuân thủ"),
        "summary": ("Bối cảnh: tuân thủ thuốc hạ áp còn thấp. Mục tiêu: so sánh tỷ suất liều bỏ lỡ trong 6 tháng giữa "
                    "nhóm nhận tin nhắn nhắc thuốc và chăm sóc thường quy. Phương pháp: thử nghiệm ngẫu nhiên hai "
                    "nhánh, đếm liều bỏ lỡ bằng hộp thuốc điện tử; hồi quy nhị thức âm offset log số ngày theo dõi, "
                    "ước lượng tỷ số tỷ suất."),
        "safety_plan": ("Ghi biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, phiền vì tin nhắn) ở mỗi lần tái khám; "
                        "người tham gia rút khỏi nghiên cứu bất kỳ lúc nào; huyết áp ≥ 180/110 mmHg ở bất kỳ lần khám "
                        "nào chuyển khám ngay"),
        "limitations": ("Một cơ sở; không làm mù người tham gia; mở hộp không chắc đã uống thuốc; giả định tỷ suất bỏ "
                        "liều không đổi theo thời gian; chỉ người có điện thoại nhận tin nhắn")}
    nb["ho_so_tron_vong"] = hs
    return nb


#: 06/12/2026 (phần B M5 — đánh giá cổng G6, bác sĩ duyệt phương án (b)): tham số kịch bản trọn vòng ĐỒNG THUẬN hai
#: phương pháp đo. Ngưỡng chấp nhận Δ = 10 mmHg là ngưỡng lâm sàng chủ nhiệm ấn định trước; độ chệch μ = 1 mmHg và độ
#: lệch chuẩn của hiệu σ = 3,8 mmHg là GIẢ ĐỊNH chưa có số liệu tại cơ sở (Altunkan 2007, PMID 17338963, báo hiệu máy
#: thuỷ ngân − máy cổ tay −2,5 ± 5,3 mmHg nhưng so với máy thuỷ ngân, không so với máy bắp tay tự động). Lu 2016 (PMID
#: 27838682) với γ = 95%, α = 0,05, lực 80% (lực chính xác, KTC giới hạn √(3s²/n)) ⇒ 148 người phân tích được (lực
#: 80,2%; bản xấp xỉ t không trung tâm cũ cho 140 — thiếu cỡ mẫu, xem `co_mau_bien_the.luc_bland_altman`); bù 5% không
#: đủ hai phép đo ⇒ tuyển 156. Bộ sinh:
#: huyết áp thật ~ N(140, 18) cắt trong [95, 210]; mỗi máy cộng sai số độc lập rồi làm tròn mmHg (`_sinh_dong_thuan`).
DONG_THUAN = {"n_phan_tich": 148, "n_tuyen": 156, "chech": 1.0, "sd_hieu": 3.8, "nguong": 10.0, "tb_that": 140.0,
              "sd_that": 18.0, "min_that": 95.0, "max_that": 210.0, "mat_han": 0.05}


def _dong_thuan(cn: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """CẮT NGANG ĐỒNG THUẬN HAI PHƯƠNG PHÁP ĐO (06/12/2026 — bác sĩ duyệt phương án (b) của đánh giá cổng G6: «Mỗi họ
    là một PR: hàm phân tích + họ trong HO_SAP/_HO_SCRIPT + kịch bản giả lập trọn vòng + kiểm chéo R» — họ dong_thuan,
    M5).

    Kế thừa cắt ngang người tăng huyết áp điều trị ngoại trú (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc,
    `nen_g0_tu`; tiêu đề riêng `tieu_de`); khác từ G1: mỗi người được đo huyết áp tâm thu bằng máy cổ tay tự động
    (phương pháp cần đánh giá) và máy bắp tay tự động đã kiểm định (phương pháp so sánh) trong cùng lần khám. Phân tích
    chính: Bland–Altman (độ chệch, giới hạn đồng thuận 95% kèm KTC, chệch tỷ lệ) đối chiếu ngưỡng chấp nhận ±10 mmHg
    định trước, kèm ICC(A,1) đồng thuận tuyệt đối. Khối `gate_params.G1.bien_the_thiet_ke` mã «method_agreement» ⇒ G3
    theo bộ tính Lu 2016. Ma trận khai vai «phep_do_so_sanh» cho máy bắp tay ⇒ G6 lấy cặp phép đo theo ma trận, không
    đoán theo tên biến. Mọi số liệu là MÔ PHỎNG."""
    p = DONG_THUAN
    dl = int(p["nguong"])
    ten = ("Đồng thuận huyết áp tâm thu đo bằng máy cổ tay tự động và máy bắp tay tự động đã kiểm định ở người tăng "
           "huyết áp điều trị ngoại trú: nghiên cứu cắt ngang")
    # Lượt 3 (06/12/2026): kế thừa nền G0 của gốc làm Bảng 3.1 của đề cương nộp in câu tìm «tỷ lệ kiểm soát huyết áp»
    # cho một câu hỏi về đồng thuận hai máy đo — chủ đề KHÁC gốc ⇒ mã đề tài, chủ đề và câu tìm riêng, nền G0 riêng
    # (`tests/fixtures/gia_lap_nen_g0/cat_ngang_dong_thuan/`, lưu ở lượt có mạng — GiaLap.luu_nen_g0)
    import gia_lap_dinh_ky as GL  # noqa: PLC0415 — tránh nhập vòng (GL nhập kich_ban_them)

    kb = _sao(cn, study=f"{GL.TIEN_TO_DE_TAI}CAT-NGANG-DONG-THUAN", id_test="cross_sectional_dong_thuan",
              goc="cat_ngang_mo_ta",
              mo_ta="Cắt ngang đồng thuận hai phương pháp đo huyết áp — Bland–Altman, ngưỡng chấp nhận định trước",
              topic=ten, tieu_de=ten,
              query_en=('("blood pressure monitors"[MeSH] OR "blood pressure monitor*"[tiab] OR "blood pressure '
                        'device*"[tiab] OR sphygmomanomet*[tiab]) AND wrist[tiab] AND (hypertension[MeSH] OR '
                        'hypertens*[tiab]) AND (agreement[tiab] OR "Bland-Altman"[tiab] OR accuracy[tiab] OR '
                        'validation[tiab] OR comparison[tiab])'),
              bien_the={"dong_thuan": {"phuong_phap_a": "ha_tt_co_tay", "phuong_phap_b": "ha_tt_bap_tay",
                                       "chech": p["chech"], "sd_hieu": p["sd_hieu"], "tb_that": p["tb_that"],
                                       "sd_that": p["sd_that"], "min_that": p["min_that"],
                                       "max_that": p["max_that"]}})
    kb["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_kham", "text", "Ngày khám khảo sát", "", "date_dmy", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "110"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("thu_tu_do", "radio", "Thứ tự đo (theo danh sách ngẫu nhiên)",
             "1, Máy bắp tay trước | 2, Máy cổ tay trước", "", "", ""),
            ("ha_tt_bap_tay", "text", "Huyết áp tâm thu đo bằng máy bắp tay tự động đã kiểm định (mmHg)", "",
             "integer", "60", "260"),
            ("ha_tt_co_tay", "text", "Huyết áp tâm thu đo bằng máy cổ tay tự động (mmHg)", "", "integer", "60",
             "260")],
        "ma_tran": [
            ("1", "huyết áp tâm thu đo bằng máy cổ tay", "ket_cuc_chinh", "ha_tt_co_tay", "lien_tuc", "M1",
             "Máy đo huyết áp cổ tay tự động, cổ tay trái ngang tim, ngồi nghỉ 5 phút, trung bình 2 lần đo",
             "SAP §4 phương pháp cần đánh giá (Bland–Altman)"),
            ("1", "huyết áp tâm thu đo bằng máy bắp tay", "phep_do_so_sanh", "ha_tt_bap_tay", "lien_tuc", "M2",
             "Máy đo huyết áp bắp tay tự động đã kiểm định theo chuẩn AAMI/ESH/ISO, băng quấn theo chu vi cánh tay, "
             "tay phải, trung bình 2 lần đo",
             "SAP §4 phương pháp so sánh (Bland–Altman)"),
            ("1", "tuổi", "mo_ta", "tuoi", "lien_tuc", "A1", "phiếu", "SAP §3 mô tả"),
            ("1", "giới", "mo_ta", "gioi", "nhi_phan", "A2", "phiếu", "SAP §3 mô tả"),
            ("1", "thứ tự đo", "mo_ta", "thu_tu_do", "nhi_phan", "O1", "danh sách ngẫu nhiên thứ tự đo",
             "SAP §9 độ nhạy theo thứ tự đo")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    ket_cuc = "Đồng thuận huyết áp tâm thu giữa máy cổ tay và máy bắp tay"
    do_kc = ("Hiệu huyết áp tâm thu máy cổ tay trừ máy bắp tay trên cùng người: độ chệch và giới hạn đồng thuận 95% "
             f"(Bland–Altman) đối chiếu ngưỡng chấp nhận ±{dl} mmHg định trước")
    moc = "Tại lần khám khảo sát — hai máy đo trong cùng lần khám, cách nhau không quá 5 phút"
    g0.update({
        "intervention": "Phương pháp đo cần đánh giá: máy đo huyết áp cổ tay tự động",
        "comparison": "Phương pháp so sánh: máy đo huyết áp bắp tay tự động đã kiểm định",
        "outcomes": [f"{ket_cuc} (độ chệch, giới hạn đồng thuận 95% so với ±{dl} mmHg)",
                     "Hệ số tương quan nội lớp ICC(A,1) đồng thuận tuyệt đối", "Chệch tỷ lệ theo mức huyết áp"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Không áp dụng — nghiên cứu đồng thuận ước lượng giới hạn đồng thuận, không kiểm định giả "
                         "thuyết",
        "hypothesis_h1": "Không áp dụng — nghiên cứu đồng thuận ước lượng giới hạn đồng thuận, không kiểm định giả "
                         "thuyết",
        "expected_direction": ("Không áp dụng — ước lượng độ chệch và giới hạn đồng thuận 95% kèm KTC, đối chiếu "
                               f"±{dl} mmHg"),
        "descriptive_justification": vi("Mục tiêu là ước lượng mức đồng thuận của máy cổ tay so với máy bắp tay (độ "
                                        "chệch, giới hạn đồng thuận 95%) và đối chiếu với ngưỡng chấp nhận lâm sàng "
                                        "định trước; không so sánh hai nhóm người"),
        "novelty_justification": vi("Chuẩn AAMI/ESH/ISO 2018 (PMID 29386350) quy định kiểm định máy đo huyết áp trong "
                                    "điều kiện chuẩn hoá; chưa có số liệu đồng thuận máy cổ tay với máy bắp tay ở "
                                    "người tăng huyết áp khám ngoại trú tại cơ sở này"),
        "finer_feasible": f"Đạt — {p['n_tuyen']} người tuyển liên tiếp tại phòng khám ngoại trú trong 3 tháng"})
    g1.update({
        "design_rationale": vi("Câu hỏi đồng thuận hai phương pháp đo (G0 descriptive) — cắt ngang, mỗi người đo bằng "
                               "cả hai máy trong cùng lần khám; phân tích Bland–Altman đối chiếu ngưỡng chấp nhận định "
                               "trước"),
        "objectives": [f"Xác định độ chệch và giới hạn đồng thuận 95% của huyết áp tâm thu đo bằng máy cổ tay tự động "
                       f"so với máy bắp tay tự động đã kiểm định, đối chiếu ngưỡng chấp nhận ±{dl} mmHg, ở người tăng "
                       "huyết áp điều trị ngoại trú"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, huyết áp tâm thu đo bằng máy cổ tay tự động "
                              f"có đồng thuận với máy bắp tay tự động đã kiểm định trong ngưỡng ±{dl} mmHg không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục"},
        "secondary_outcomes": ["Hệ số tương quan nội lớp ICC(A,1) đồng thuận tuyệt đối",
                               "Chệch tỷ lệ theo mức huyết áp (hồi quy hiệu theo trung bình hai phép đo)"],
        "intervention_or_exposure": "Phương pháp đo cần đánh giá: máy đo huyết áp cổ tay tự động",
        "comparator": "Máy đo huyết áp bắp tay tự động đã kiểm định theo chuẩn AAMI/ESH/ISO",
        "recruitment_strategy": ("Chọn mẫu liên tiếp người bệnh đủ tiêu chuẩn đến khám, không chọn theo mức huyết áp, "
                                 "để phủ phạm vi huyết áp thường gặp ở phòng khám"),
        "study_schema_timeline": ("Sàng lọc → đồng ý tham gia → ngồi nghỉ 5 phút → đo hai máy theo thứ tự ngẫu nhiên "
                                  "trong cùng lần khám"),
        "data_collection_method": ("Hai điều dưỡng đã tập huấn, mỗi người đo một máy; thứ tự đo theo danh sách ngẫu "
                                   "nhiên; mỗi máy đo 2 lần cách 1 phút, ghi trung bình; người đo máy này không biết "
                                   "kết quả máy kia"),
        "critical_to_quality": ("Máy bắp tay đã kiểm định và hiệu chuẩn; băng quấn đúng cỡ; tư thế cổ tay ngang tim; "
                                "người đo không biết kết quả máy kia"),
        "estimand": {"population": "Người tăng huyết áp điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": "Máy cổ tay tự động so với máy bắp tay tự động đã kiểm định (cùng người)",
                     "variable": "Hiệu huyết áp tâm thu máy cổ tay trừ máy bắp tay",
                     "intercurrent_events_strategy": "Không áp dụng (một lần đo)",
                     "population_summary_measure": ("Độ chệch và giới hạn đồng thuận 95% kèm KTC 95% (Bland–Altman), "
                                                    f"đối chiếu ±{dl} mmHg")},
        # SANRA 2019 mục 1 (K17, lượt 4 có mạng 07/12/2026): đặt vấn đề phải nêu VÌ SAO vấn đề quan trọng với thực hành
        # — câu cũ chỉ tả hiện trạng. Lập luận (máy lệch ⇒ quyết định chỉnh thuốc lệch) không mang số liệu, không cần
        # nguồn riêng; câu kiểm định chuẩn hoá có nguồn [AAMI/ESH/ISO 2018] do bộ sinh đề cương đặt ngay sau
        "background_problem": vi("Người tăng huyết áp có thể tự đo huyết áp tại nhà bằng máy cổ tay nhưng trị số của "
                                 "máy cổ tay ít khi được đối chiếu với máy bắp tay ở phòng khám; máy đo cho trị số "
                                 "lệch có nguy cơ dẫn tới chỉnh thuốc hạ áp sai — tăng liều không cần thiết hoặc bỏ "
                                 "sót huyết áp chưa kiểm soát"),
        "knowledge_gap": vi("Thiếu số liệu đồng thuận máy cổ tay với máy bắp tay tự động đã kiểm định ở người tăng "
                            "huyết áp khám ngoại trú tại cơ sở này"),
        # câu bằng chứng chép đúng số trong tóm tắt PubMed (PMID 17338963, Eur J Intern Med 2007) — kho A12
        "evidence_summary": ("Nghiên cứu trên 139 người bệnh (PMID 17338963) đo huyết áp bằng máy thuỷ ngân rồi bằng "
                             "máy cổ tay có cảm biến tư thế trên cùng tay, phân tích Bland–Altman: hiệu huyết áp tâm "
                             "thu giữa máy thuỷ ngân và máy cổ tay là −2,5 ± 5,3 mmHg"),
        "bias_controls": [
            # STROBE 2007 mục 9 (K17, lượt 4): tên nguồn sai lệch nêu LOẠI sai lệch (đo lường/thông tin), không chỉ
            # tình huống
            {"sai_lech": "Sai lệch đo lường do thứ tự đo (huyết áp giảm dần khi ngồi nghỉ lâu hơn)",
             # «phân tích độ nhạy» viết đủ chữ để thống kê viên nối với SAP §9 (DC-SAI-LECH SL-05 «[CẦN §]» — lượt 2)
             "bien_phap": ("Thứ tự hai máy theo danh sách ngẫu nhiên; ghi thứ tự đo; phân tích độ nhạy chỉ gồm người "
                           "đo máy bắp tay trước"),
             "chieu": "Máy đo sau thường cho trị số thấp hơn nên độ chệch có thể lệch về phía máy đo trước"},
            {"sai_lech": "Sai lệch thông tin do người đo biết kết quả máy kia",
             "bien_phap": "Hai điều dưỡng đo độc lập, ghi vào hai phiếu riêng, không xem phiếu của nhau",
             "chieu": "Người đo biết kết quả máy kia có xu hướng ghi gần trị số đó nên giới hạn đồng thuận bị thu hẹp "
                      "giả"}],
        "bien_the_thiet_ke": {
            "ma": "method_agreement",
            "ly_do": ("Câu hỏi là hai máy đo cùng một đại lượng có thay thế được cho nhau trong ngưỡng lâm sàng không "
                      "— Bland–Altman ước lượng độ chệch và giới hạn đồng thuận 95% kèm KTC để đối chiếu ngưỡng chấp "
                      "nhận định trước; hệ số tương quan Pearson không đo đồng thuận"),
            "phuong_phap_thu": ("Máy đo huyết áp cổ tay tự động (dao động kế), cổ tay trái ngang tim, người bệnh ngồi "
                                "nghỉ 5 phút; điều dưỡng thứ nhất đo 2 lần cách 1 phút, ghi trung bình"),
            "phuong_phap_so_sanh": ("Máy đo huyết áp bắp tay tự động đã kiểm định theo chuẩn AAMI/ESH/ISO (PMID "
                                    "29386350), hiệu chuẩn định kỳ, băng quấn theo chu vi cánh tay, tay phải; điều "
                                    "dưỡng thứ hai đo 2 lần cách 1 phút, ghi trung bình"),
            "nguong_chap_nhan": (f"Δ = {dl} mmHg cho hiệu huyết áp tâm thu — mức chênh chủ nhiệm ấn định trước khi thu "
                                 "thập: chênh lớn hơn làm đổi quyết định chỉnh thuốc ở phòng khám"),
            "dong_thoi_mu": ("Hai máy đo trong cùng lần khám, cách nhau không quá 5 phút, thứ tự theo danh sách ngẫu "
                             "nhiên; mỗi điều dưỡng chỉ đọc một máy và không biết kết quả máy kia"),
            "pham_vi_gia_tri": ("Người tăng huyết áp tuyển liên tiếp, không chọn theo mức huyết áp, để phủ phạm vi "
                                "huyết áp tâm thu thường gặp ở phòng khám (khoảng 100–200 mmHg)"),
            "nguoi_do_lap_lai": ("Hai điều dưỡng đã tập huấn đo huyết áp theo quy trình chuẩn của phòng khám, mỗi "
                                 "người chỉ đo một máy; mỗi máy đo 2 lần cách 1 phút trên mỗi người và lấy trung bình "
                                 "hai lần làm giá trị phân tích, nên mỗi người tham gia có 4 lần đo"),
            "co_mau": {
                "phuong_phap": ("Quy tắc Lu 2016 — lực để cận ngoài KTC 95% của cả hai giới hạn đồng thuận 95% nằm "
                                "trong ±Δ, tính lực chính xác; KTC của giới hạn đồng thuận theo √(3s²/n) (Bland và "
                                "Altman 1999), cùng công thức phân tích G6 dùng"),
                "nguon": (f"PMID 27838682 (Lu 2016); Δ = {dl} mmHg là ngưỡng chủ nhiệm ấn định; độ chệch 1 mmHg và độ "
                          "lệch chuẩn của hiệu 3,8 mmHg là giả định, chưa có số liệu tại cơ sở (PMID 17338963 báo "
                          "−2,5 ± 5,3 mmHg nhưng so với máy thuỷ ngân)"),
                "ket_qua": f"{p['n_phan_tich']} người phân tích được; lực 80,2%",
                "tham_so": {"nguong_lam_sang": p["nguong"], "sd_hieu": p["sd_hieu"], "chech": p["chech"],
                            "n": p["n_phan_tich"], "alpha": 0.05, "luc": 0.80,
                            "se_gioi_han": "bland_altman_1999"}}}})
    g3.update({"dropout": p["mat_han"],
               "prevalence_source": vi("Công thức ước lượng một tỷ lệ của mã chuỗi cắt ngang chỉ để đối chiếu — cỡ "
                                       "mẫu theo bộ tính đồng thuận Lu 2016 (PMID 27838682) khai ở "
                                       "gate_params.G1.bien_the_thiet_ke.co_mau"),
               "dropout_source": ("Giả định 5% người không đủ hai phép đo (máy báo lỗi lặp lại, người bệnh từ chối đo "
                                  "lần hai) — chưa có nguồn y văn"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính đồng thuận Bland–Altman, Lu 2016)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Lu 2016 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù 5% không đủ hai phép đo ⇒ "
                                        f"{p['n_tuyen']} người")})
    hs = copy.deepcopy(cn["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Đồng thuận máy đo huyết áp cổ tay và bắp tay ở người điều trị ngoại trú"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999973"}
    hs["tra_loi_G4"] = _tra_loi_sap_dt(vi)
    ts_dt = {"loai_dac_thu": "dong_thuan", "phuong_phap_a": "ha_tt_co_tay", "phuong_phap_b": "ha_tt_bap_tay",
             "nguong_lam_sang": p["nguong"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": (f"Đồng thuận huyết áp tâm thu máy cổ tay − máy bắp tay: Bland–Altman (±{dl} mmHg) + "
                           "ICC(A,1)"), "tham_so": ts_dt},
                *[a for a in hs["g6"] if a["id"] in ("NC_nam", "NC_nu")],
                {"id": "DN_thu_tu", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Chỉ người đo máy bắp tay trước",
                 "mo_ta": "Độ nhạy: chỉ người đo máy bắp tay trước (thứ tự đo)", "ke_thua": True,
                 "tham_so": {"loc": "thu_tu_do == 1"}}]
    don_vi = "mmHg (KTC 95%)"
    hs["dien_giai"] = {
        "bang": [_dong("Độ chệch huyết áp tâm thu (máy cổ tay − máy bắp tay)", f"Độ chệch Bland–Altman, {don_vi}",
                       "dt_chech", "G6", "Dương là máy cổ tay đo cao hơn máy bắp tay"),
                 _dong("Giới hạn đồng thuận 95% — cận dưới", f"Giới hạn đồng thuận Bland–Altman, {don_vi}",
                       "dt_loa_duoi", "G6", f"Đối chiếu −{dl} mmHg định trước: {{dt_ket_luan_ngan}}"),
                 _dong("Giới hạn đồng thuận 95% — cận trên", f"Giới hạn đồng thuận Bland–Altman, {don_vi}",
                       "dt_loa_tren", "G6", f"Đối chiếu +{dl} mmHg định trước: {{dt_ket_luan_ngan}}"),
                 _dong("Hệ số tương quan nội lớp", "ICC(A,1) đồng thuận tuyệt đối (KTC 95%)", "dt_icc", "G6",
                       "Xếp loại theo Koo & Li 2016: {dt_icc_xep_loai}; không thay giới hạn đồng thuận"),
                 _dong("Nhóm nhỏ: nữ", f"Độ chệch Bland–Altman, {don_vi}", "dt_chech", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", f"Độ chệch Bland–Altman, {don_vi}", "dt_chech", "G6_NC_nam", "Thăm dò"),
                 _dong("Độ nhạy: chỉ người đo máy bắp tay trước", f"Độ chệch Bland–Altman, {don_vi}", "dt_chech",
                       "G6_DN_thu_tu", "Gần ước lượng chính nếu thứ tự đo không làm lệch độ chệch")],
        "muc_2": ("Huyết áp tâm thu đo bằng máy cổ tay chênh với máy bắp tay trung bình {dt_chech} mmHg (độ chệch; KTC "
                  "95% {dt_chech_duoi} đến {dt_chech_tren} mmHg) trong {dt_n} người. Giới hạn đồng thuận 95% từ "
                  "{dt_loa_duoi} mmHg (KTC 95% {dt_loa_duoi_duoi} đến {dt_loa_duoi_tren}) đến {dt_loa_tren} mmHg (KTC "
                  "95% {dt_loa_tren_duoi} đến {dt_loa_tren_tren}); {dt_ngoai} người ({dt_ngoai_pct}%) có hiệu nằm "
                  "ngoài giới hạn. Đối chiếu ngưỡng chấp nhận ±" + str(dl) + " mmHg chủ nhiệm ấn định trước khi thu "
                  "thập: {dt_ket_luan}. Chệch tỷ lệ: độ dốc của hiệu theo trung bình hai phép đo {dt_ct_doc} "
                  "({dt_ct_p}). ICC(A,1) đồng thuận tuyệt đối bằng {dt_icc} (KTC 95% {dt_icc_duoi}–{dt_icc_tren}); "
                  "ICC cao một phần vì huyết áp giữa người dao động rộng, nên kết luận đồng thuận dựa trên giới hạn "
                  "đồng thuận chứ không dựa trên ICC. Hai trục được báo tách riêng: độ chính xác của ước lượng (KTC) "
                  "không đồng nghĩa với mức chênh chấp nhận được về lâm sàng."),
        "muc_3": ("Altunkan và cộng sự (2007) so máy cổ tay có cảm biến tư thế với máy thuỷ ngân trên 139 người bệnh "
                  "và báo hiệu huyết áp tâm thu −2,5 ± 5,3 mmHg (PMID 17338963); phương pháp so sánh ở đây là máy bắp "
                  "tay tự động đã kiểm định, không phải máy thuỷ ngân, nên hai độ chệch không so trực tiếp được. Chuẩn "
                  "AAMI/ESH/ISO 2018 (PMID 29386350) dùng cho kiểm định máy trong điều kiện chuẩn hoá, khác mục tiêu "
                  "đồng thuận tại phòng khám của nghiên cứu này."),
        "muc_4": ("Điểm mạnh: cỡ mẫu {dt_n} người theo bộ tính Lu 2016, ngưỡng chấp nhận định trước, thứ tự đo ngẫu "
                  "nhiên, người đo không biết kết quả máy kia. Hạn chế: mỗi máy chỉ đo trong một lần khám nên không "
                  "tách được sai số đo lặp của từng máy; hai tay khác nhau có thể chênh huyết áp thật — chênh giữa "
                  "hai tay cộng vào hiệu nên giới hạn đồng thuận rộng hơn thực, tức đánh giá thấp mức đồng thuận của "
                  "hai máy; một cơ sở và một loại máy cổ tay, nên kết quả chỉ khái quát cho loại máy này ở người tăng "
                  "huyết áp khám ngoại trú tại cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: giới hạn đồng thuận cho biết một lần đo bằng máy cổ tay có thể chênh máy bắp "
                  "tay tới bao nhiêu ở từng người — mức đó quyết định có dùng trị số máy cổ tay tại nhà để chỉnh thuốc "
                  "được không. Hướng tiếp: nghiên cứu có đo lặp từng máy để tách sai số đo lặp, và đối chiếu với huyết "
                  "áp lưu động 24 giờ.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {dt_n} người tăng huyết áp điều trị ngoại trú, độ chệch huyết áp "
                                            "tâm thu máy cổ tay trừ máy bắp tay là {dt_chech} mmHg (KTC 95% "
                                            "{dt_chech_duoi} đến {dt_chech_tren}); giới hạn đồng thuận 95% từ "
                                            "{dt_loa_duoi} đến {dt_loa_tren} mmHg."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp điều trị ngoại trú, giới hạn đồng thuận 95% của máy "
                                            "cổ tay so với máy bắp tay từ {dt_loa_duoi} đến {dt_loa_tren} mmHg; đối "
                                            "chiếu ngưỡng ±" + str(dl) + " mmHg định trước: {dt_ket_luan}."),
        r"khong chua ket cuc phu": ("ICC(A,1) đồng thuận tuyệt đối và chệch tỷ lệ báo cùng kết cục chính ở trên, vì "
                                    "tính trên cùng các cặp số đo"),
        r"khong chay gan da tri": ("Không gán đa trị — phân tích chính gồm người đủ cả hai phép đo (ca đầy đủ), khớp "
                                   "SAP §6"),
        r"giai thich sinh hoc": ("Máy cổ tay đo ở động mạch quay xa tim hơn và phụ thuộc tư thế cổ tay so với tim; "
                                 "nghiên cứu này không đo trực tiếp ảnh hưởng của tư thế"),
        r"diem manh khac": "Ngưỡng chấp nhận và cách phân tích Bland–Altman, ICC đều định trước",
        r"phan tich so sanh khi co ket qua": ("Đối chiếu chi tiết ở đoạn so sánh với Altunkan 2007 (PMID 17338963) và "
                                              "chuẩn AAMI/ESH/ISO 2018 (PMID 29386350)"),
        r"mesh terms": "Hypertension; Blood Pressure Determination; Blood Pressure Monitors; Wrist; Reproducibility of "
                       "Results"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Đồng thuận máy đo huyết áp cổ tay và máy bắp tay ở người tăng huyết áp ngoại trú",
        "thiet_ke": "Cắt ngang đồng thuận hai phương pháp đo (Bland–Altman)",
        "ly_do": ("Ngưỡng chấp nhận định trước, giới hạn đồng thuận {dt_loa_duoi} đến {dt_loa_tren} mmHg kèm KTC. Còn "
                  "vài điểm trình bày theo GRRAS và STROBE."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — đo huyết áp", "Ghi rõ loại máy, cỡ băng quấn, tay đo và tư thế cổ tay (GRRAS "
                                                    "mục 2 và 8)"),
                      ("Kết quả — biểu đồ", "Bổ sung biểu đồ Bland–Altman có vẽ ngưỡng ±" + str(dl) + " mmHg")],
        "cau_hoi": ["Hai tay khác nhau có chênh huyết áp thật đáng kể ở quần thể này không?",
                    "Ngưỡng ±" + str(dl) + " mmHg được chọn dựa trên căn cứ nào và chốt trước khi thu thập chưa?"],
        "checklist_thieu": "mục số người không đủ hai phép đo và lý do, mục thứ tự đo theo danh sách ngẫu nhiên"}
    hs["dac_ta_G10"] = {
        **{k: v for k, v in hs["dac_ta_G10"].items()},
        "bias_risks": ("Thứ tự đo (huyết áp giảm dần khi ngồi nghỉ); người đo biết kết quả máy kia; hai tay khác nhau; "
                       "tư thế cổ tay không ngang tim"),
        "bias_controls": ("Thứ tự đo theo danh sách ngẫu nhiên; hai điều dưỡng đo độc lập, phiếu riêng; tư thế chuẩn "
                          "hoá; độ nhạy chỉ người đo máy bắp tay trước"),
        "literature_review": ("Altunkan 2007 (PMID 17338963) so máy cổ tay với máy thuỷ ngân trên 139 người bệnh; "
                              "chuẩn AAMI/ESH/ISO 2018 (PMID 29386350) quy định kiểm định máy đo huyết áp; số liệu "
                              "đồng thuận máy cổ tay với máy bắp tay tự động ở phòng khám ngoại trú Việt Nam còn ít"),
        "literature_consensus": ("Máy đo huyết áp phải được kiểm định theo chuẩn thống nhất trước khi dùng lâm sàng "
                                 "(PMID 29386350)"),
        "literature_disagreements": "Độ chệch của máy cổ tay khác nhau theo loại máy, tư thế đo và phương pháp so sánh",
        "summary": ("Bối cảnh: máy cổ tay được dùng nhiều tại nhà nhưng ít được đối chiếu với máy bắp tay. Mục tiêu: "
                    "xác định độ chệch và giới hạn đồng thuận của máy cổ tay so với máy bắp tay đã kiểm định. Phương "
                    "pháp: cắt ngang, mỗi người đo bằng hai máy theo thứ tự ngẫu nhiên; Bland–Altman đối chiếu ±"
                    + str(dl) + " mmHg định trước, kèm ICC(A,1)."),
        "pilot": "Thử quy trình đo hai máy trên 10 người ngoài mẫu nghiên cứu",
        "safety_plan": ("Không có can thiệp; người có huyết áp ≥ 180/110 mmHg khi đo được chuyển khám ngay theo quy "
                        "trình phòng khám"),
        "limitations": "Một cơ sở; một loại máy cổ tay; mỗi máy đo một lần khám; hai tay khác nhau",
        # gốc cắt ngang mô tả viết «mục tiêu là ước lượng tỷ lệ» — sai cho nghiên cứu đồng thuận (lượt 3)
        "theoretical_framework_not_applicable": ("Nghiên cứu đồng thuận đo lường — không dựa trên khung lý thuyết; "
                                                 "mục tiêu là ước lượng độ chệch và giới hạn đồng thuận của hai "
                                                 "phương pháp đo trên cùng người")}
    # 07/12/2026 (GRRAS 2011 mục 11, 12 trên bản thảo — K18 áp chuẩn biến thể từ #534): số người đo thực tế, đặc điểm
    # và số lần đo đã thực hiện là lời khai tác giả theo nhật ký đo (`gate_params.G7.measurement_conduct_actual`); khớp
    # quy trình đã định ở khối biến thể (`nguoi_do_lap_lai`)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "measurement_conduct_actual": (
        "2 điều dưỡng thực hiện toàn bộ 4 lần đo trên mỗi người tham gia (mỗi điều dưỡng chỉ đo một máy, đo 2 lần cách "
        "1 phút); cả hai đã tập huấn đo huyết áp theo quy trình chuẩn của phòng khám, kinh nghiệm đo huyết áp 6 năm và "
        "9 năm; không thay người đo trong suốt thời gian thu thập")}
    kb["ho_so_tron_vong"] = hs
    return kb


def _tra_loi_sap_dt(vi: Callable[[str], str]) -> List[Tuple[str, str]]:
    """Câu trả lời G4 (SAP) của kịch bản đồng thuận — cùng bộ mẫu ô `_tra_loi_sap` của kịch bản cắt ngang."""
    from gia_lap_kich_ban_them import _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    return _tra_loi_sap(
        "Không áp dụng — nghiên cứu cắt ngang so sánh hai phương pháp đo, không có can thiệp điều trị",
        vi("Không áp dụng — mục tiêu ước lượng đồng thuận hai phép đo trên cùng người, không ước lượng hiệu ứng nhân "
           "quả; không hiệu chỉnh hiệp biến"),
        ("Hiệu hai phép đo xấp xỉ phân phối chuẩn (Shapiro–Wilk và biểu đồ Bland–Altman); không chệch tỷ lệ (hồi quy "
         "hiệu theo trung bình hai phép đo); độ phân tán của hiệu không đổi theo mức huyết áp"),
        "Giới (nam/nữ) — ghi trước khi xem dữ liệu", "Chỉ người đo máy bắp tay trước")

def _ho_so_bien_the(kb, rct, coh, _ky_g2, _nhom_gioi, _sd_khong_ap_dung, _tra_loi_sap) -> None:  # noqa: PLR0913
    """Hồ sơ trọn vòng (G2 → G10) của từng biến thể — sao từ kịch bản gốc, ghi đè phần khác."""
    gia_dinh_poisson = "Kiểm quá phân tán (Pearson χ²/df), dạng tuyến tính của tuổi, VIF < 5"
    nhom_gioi = "Giới (nam/nữ) — ghi trước khi xem dữ liệu"

    # ── 1. không kém hơn
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"].update({"public_title": "Tái khám qua điện thoại so với trực tiếp trong kiểm soát huyết áp",
                     "intervention_type": "other"})
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999981")
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="hình thức tái khám",
        bien_co="biến cố do trì hoãn khám trực tiếp: huyết áp ≥ 180/110 mmHg, nhập viện",
        khong_susar=("can thiệp là cách tổ chức tái khám, thuốc hạ huyết áp do bác sĩ điều trị kê theo phác đồ chuẩn; "
                     "không có sản phẩm thử nghiệm"),
        ngung_tung_nguoi=("chuyển sang tái khám trực tiếp khi người tham gia có triệu chứng cần khám, khi có biến cố "
                          "nghiêm trọng hoặc khi người tham gia xin"),
        khong_dsmb=("can thiệp tổ chức chăm sóc nguy cơ tối thiểu, thuốc theo phác đồ chuẩn, theo dõi 6 tháng, không "
                    "phân tích giữa kỳ"))
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Biến cố do trì hoãn khám trực tiếp (huyết áp ≥ 180/110 mmHg, nhập viện) ghi theo phiếu biến cố",
        "tuổi và giới là yếu tố tiên lượng mạnh của kiểm soát huyết áp, hiệu chỉnh để tăng độ chính xác",
        "Kiểm dạng tuyến tính của tuổi; VIF < 5", nhom_gioi, "Phân tích theo đề cương (per-protocol)")
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Kiểm soát HA tháng 6: hiệu số tỷ lệ điện thoại − trực tiếp so với biên −10 điểm %",
                 "tham_so": {"outcome": "kiem_soat_t6", "group": "nhom", "covariates": ["tuoi", "gioi"],
                             "hiep_bien_phan_loai": ["gioi"]}},
                *_nhom_gioi(1, 2),
                {"id": "DN_ca_day_du", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Complete case vs MI",
                 "mo_ta": "Phân tích ca đầy đủ (không gán đa trị) đối chiếu với phân tích chính", "ke_thua": True,
                 "tham_so": {"n_imputations": 0}},
                _sd_khong_ap_dung("kết cục và nhóm so sánh đều nhị phân — định nghĩa thay thế chưa khai cụ thể"),
                # 22/11/2026: biến tuân thủ đề cương có trong bộ biến RCT (vai trò tuan_thu_de_cuong) ⇒ dựng từ ma trận
                {"id": "DN_theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "tu_ma_tran": "theo_de_cuong",
                 "mo_ta": "Phân tích theo đề cương"}]
    hs["dien_giai"] = {
        "bang": [_dong("Kiểm soát huyết áp tháng 6", "Hiệu số tỷ lệ (điện thoại − trực tiếp)", "hieu_so_nguy_co",
                       "G6", "So với biên −{bien_ni} điểm %: {ni_ket_luan}"),
                 # SAP §4 của thử nghiệm không kém hơn: phân tích chính là HIỆU SỐ TỶ LỆ so với biên — không có RR
                 _dong("Nhóm nhỏ: nữ", "Hiệu số tỷ lệ", "hieu_so_nguy_co", "G6_NC_nu", "Thăm dò"),
                 _dong("Nhóm nhỏ: nam", "Hiệu số tỷ lệ", "hieu_so_nguy_co", "G6_NC_nam", "Thăm dò")],
        "muc_2": ("Hiệu số tỷ lệ kiểm soát huyết áp (điện thoại − trực tiếp) là {hieu_so_phan_tram} điểm % (KTC 95% "
                  "{hieu_so_duoi_pt} đến {hieu_so_tren_pt} điểm %). Cận dưới KTC so với biên −{bien_ni} điểm %: "
                  "{ni_ket_luan}. Trong thử nghiệm không kém hơn, kết luận dựa trên VỊ TRÍ cận dưới KTC so với biên, "
                  "không dựa trên giá trị p của kiểm định vượt trội. Về ý nghĩa lâm sàng, biên 10 điểm % là mức nhóm "
                  "nghiên cứu chấp nhận đổi lấy sự tiện lợi của tái khám từ xa."),
        "muc_3": ("Thử nghiệm TEXT4BP (PMID 35342691) báo tỷ lệ đạt đích huyết áp 70% ở nhóm nhắn tin so với 48% ở "
                  "nhóm chứng sau 3 tháng; số liệu đó dùng để giả định tỷ lệ kiểm soát khoảng 60% khi tính cỡ mẫu. "
                  "Can thiệp và thiết kế khác (vượt trội, nhắn tin) nên chỉ đối chiếu mức tỷ lệ nền."),
        "muc_4": ("Điểm mạnh: ngẫu nhiên hoá, biên định trước trong SAP, cỡ mẫu {n} người. Hạn "
                  "chế: phân tích theo đề cương chỉ gồm người tuân thủ (≥ 80% số lần can thiệp theo nhánh) nên có "
                  "thể có sai lệch chọn sau ngẫu nhiên hoá và phải đọc cùng ITT; không làm mù người tham gia; độ chính "
                  "xác có hạn — KTC 95% của hiệu số trải từ {hieu_so_duoi_pt} đến {hieu_so_tren_pt} điểm %; một cơ "
                  "sở, nên kết quả chỉ khái quát cho người tăng huyết áp ổn định khám tại cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: {ni_ham_y}. Hướng tiếp: đo tuân thủ đề cương, đánh giá chi phí và sự hài "
                  "lòng."),
    }
    tl = dict(hs["tra_loi_G7"])
    tl.update({r"khong dien truoc khi phan tich": ("Trong {n} người được phân tích, hiệu số tỷ lệ kiểm soát huyết "
                                                   "áp (điện thoại − trực tiếp) là {hieu_so_phan_tram} điểm % (KTC 95% "
                                                   "{hieu_so_duoi_pt} đến {hieu_so_tren_pt}); so với biên −{bien_ni} "
                                                   "điểm %: {ni_ket_luan}."),
               # 01/12/2026 (G7-AUTO-10): Kết luận gọi tên kết cục chính đã chốt rồi nêu phán quyết so với biên
               r"^conclusions?$|2.3 cau tom tat": ("Về tỷ lệ người bệnh đạt kiểm soát huyết áp, tái khám qua điện "
                                                   "thoại được so với tái khám trực tiếp theo biên không kém hơn 10 "
                                                   "điểm %: {ni_ket_luan}."),
               r"phan tich so sanh khi co ket qua": ("Đối chiếu tỷ lệ nền với TEXT4BP (PMID 35342691)"),
               r"mesh terms": "Hypertension; Telemedicine; Equivalence Trial; Blood Pressure",
               # 24/12/2026: cơ chế của tái khám qua điện thoại, không phải «tin nhắn giảm quên liều» của RCT gốc
               r"giai thich sinh hoc": ("Cơ chế giả định là hai hình thức tái khám cùng cho phép chỉnh thuốc và nhắc "
                                        "tuân thủ mỗi tháng; nghiên cứu này không đo riêng từng thành phần"),
               # 23/11/2026: ô §3 «ai thực hiện can thiệp» — can thiệp của kịch bản này là TÁI KHÁM QUA ĐIỆN THOẠI
               r"ai thuc hien can thiep": ("Hai điều dưỡng phòng khám được tập huấn gọi tái khám hằng tháng theo "
                                           "kịch bản chuẩn; chủ nhiệm rà phiếu ghi cuộc gọi của ngẫu nhiên 10% số lần "
                                           "gọi để kiểm soát chất lượng; tuân thủ đo bằng số lần gọi thành công trên "
                                           "6 lần theo kế hoạch"),
               # thống kê viên viết lại đoạn diễn giải NI của G6 (chiều nhóm là quyết định người — engine không đoán)
               r"dien giai non.?inferiority": ("Nhóm 1 (tái khám qua điện thoại) là nhóm THỬ NGHIỆM, nhóm 0 (tái khám "
                                               "trực tiếp) là CHỨNG. Hiệu số tỷ lệ kiểm soát (thử − chứng) "
                                               "{hieu_so_phan_tram} điểm % (KTC 95% {hieu_so_duoi_pt} đến "
                                               "{hieu_so_tren_pt}); so với biên −{bien_ni} điểm %: {ni_ket_luan}. Kết "
                                               "luận dựa trên vị trí cận dưới KTC, không dựa trên p vượt trội.")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"].update({
        "ten_bai": "Tái khám qua điện thoại so với trực tiếp trong kiểm soát huyết áp",
        "thiet_ke": "Thử nghiệm ngẫu nhiên không kém hơn",
        "ly_do": ("Biên không kém hơn định trước, hiệu số tỷ lệ {hieu_so_phan_tram} điểm % (KTC 95% "
                  "{hieu_so_duoi_pt} đến {hieu_so_tren_pt}); cần đọc cùng phân tích theo đề cương."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng MeSH"),
                      ("Phương pháp — biên", "Biện minh biên 10 điểm % bằng dữ liệu lâm sàng (CONSORT mở rộng NI)"),
                      ("Kết quả — per-protocol", "Báo cáo phân tích theo đề cương cạnh ITT")],
        "cau_hoi": ["Biên 10 điểm % được chọn dựa trên nghiên cứu nào?",
                    "Bao nhiêu người ở nhóm điện thoại phải chuyển sang khám trực tiếp?"],
        "checklist": "CONSORT 2010 mở rộng không kém hơn (PMID 23268518)"})
    hs["dac_ta_G10"].update({
        "summary": ("Bối cảnh: tái khám từ xa có thể giảm gánh nặng đi lại. Mục tiêu: đánh giá tái khám qua điện thoại "
                    "có không kém hơn tái khám trực tiếp về kiểm soát huyết áp 6 tháng. Phương pháp: RCT không kém "
                    "hơn, biên hiệu số tỷ lệ −10 điểm %."),
        "comparator_rationale": "Tái khám trực tiếp là chuẩn chăm sóc hiện tại — so sánh không kém hơn (SPIRIT 9b)",
        "blinding_how": ("Tách riêng người gọi tái khám và người đo huyết áp; phiếu đo không ghi nhánh; thống kê viên "
                         "nhận dữ liệu với mã nhánh che (A/B) đến khi khoá phân tích; tái khám qua điện thoại và trực "
                         "tiếp không thể làm giống nhau nên người tham gia biết nhánh (SPIRIT 24b)"),
        "ppi_plan": ("Hai người bệnh tăng huyết áp góp ý nội dung kịch bản và giờ gọi tái khám trước khi tuyển; kết "
                     "quả gửi người tham gia bằng tờ tóm tắt (SPIRIT 11)"),
        "literature_review": "TEXT4BP (PMID 35342691) cho tỷ lệ đạt đích HA nền; chưa có thử nghiệm không kém hơn "
                             "tương tự tại Việt Nam"})
    kb["rct_khong_kem"]["ho_so_tron_vong"] = hs

    # ── 2. cụm
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"].update({"public_title": "Chương trình tin nhắn theo phòng khám và kiểm soát huyết áp"})
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999982")
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="chương trình tin nhắn của phòng khám",
        dung_cum=("phòng khám chỉ ngừng triển khai chương trình cho cả cụm khi Hội đồng Đạo đức yêu cầu vì lý do "
                  "an toàn"))
    for pt in hs["g6"]:  # phân tích không kế thừa (chính, nhóm con) khai cột cụm; kế thừa thì nhận từ chính
        if pt.get("tham_so") and not pt.get("chua_tu_dong") and not pt.get("ke_thua"):
            pt["tham_so"] = {**pt["tham_so"], "cot_cum": "ma_phong_kham"}
    hs["g6"][0]["mo_ta"] = "Kiểm soát HA tháng 6: RR hiệu chỉnh, sai số theo cụm phòng khám"
    hs["dien_giai"] = copy.deepcopy(hs["dien_giai"])
    hs["dien_giai"]["bang"] = [
        _dong("Kiểm soát huyết áp tháng 6", "RR hiệu chỉnh (Poisson, sai số theo cụm)", "pr_hieu_chinh", "G6",
              "ICC {icc}, hiệu ứng thiết kế {de}"),
        _dong("Kiểm soát huyết áp tháng 6", "Hiệu số nguy cơ (sai số theo cụm)", "hieu_so_nguy_co", "G6",
              "Số người cần can thiệp (NNT) khoảng {nnh}"),
        _dong("Nhóm nhỏ: nữ", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nu", "Thăm dò"),
        _dong("Nhóm nhỏ: nam", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nam", "Thăm dò")]
    hs["dien_giai"]["muc_2"] = (
        "Chương trình tin nhắn đi kèm tỷ lệ kiểm soát huyết áp tháng 6 cao hơn (RR hiệu chỉnh {rr}; KTC 95% "
        "{rr_duoi}–{rr_tren}; p = {p}), khoảng tin cậy đã tính cấu trúc cụm phòng khám (ICC {icc}; hiệu ứng thiết kế "
        "{de}). Về ý nghĩa lâm sàng, hiệu số tuyệt đối khoảng {rd_phan_tram} điểm % ({pct1}% so với {pct0}%). Hai trục "
        "được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng.")
    hs["dien_giai"]["muc_4"] = (
        "Điểm mạnh: ngẫu nhiên hoá theo cụm tránh nhiễm chéo giữa người bệnh cùng phòng khám, phân tích tính ICC, cỡ "
        "mẫu {n} người. Hạn chế: số cụm ít làm KTC theo cụm kém ổn định nên ước lượng thiếu chính xác, người bệnh "
        "trong cùng phòng khám không độc lập; không làm mù và biết trước nhánh của phòng khám nên có thể có sai lệch "
        "chọn khi tuyển người; kết quả khái quát cho các phòng khám có cách tổ chức tương tự.")
    hs["phan_bien_G8"].update({"thiet_ke": "Thử nghiệm ngẫu nhiên theo cụm",
                               "ten_bai": "Chương trình tin nhắn theo phòng khám và kiểm soát huyết áp",
                               "checklist": "CONSORT 2010 mở rộng thử nghiệm cụm (PMID 22951546)"})
    hs["dac_ta_G10"].update({"randomization_type": "Ngẫu nhiên theo cụm (phòng khám) tỷ lệ 1:1, phân tầng theo quy "
                                                   "mô (SPIRIT 21b)",
                             # 22/11/2026 (CONSORT mở rộng cụm mục 10a): người sinh trình tự, mời và phân bổ CỤM — bản
                             # kế thừa từ RCT cá nhân («người tuyển mở phong bì kế tiếp») sai với thiết kế cụm
                             "allocation_access_control": ("Thống kê viên độc lập sinh và giữ danh sách phân bổ phòng "
                                                           "khám; chủ nhiệm mời phòng khám tham gia; sau khi lãnh đạo "
                                                           "phòng khám đồng ý, thống kê viên thông báo nhánh cho "
                                                           "phòng khám (SPIRIT 23)")})
    # thống kê viên chọn cách tính cấu trúc cụm ở SAP §4 (khớp G6: Poisson sai số chuẩn theo cụm phòng khám)
    # 23/11/2026: RCT gốc khai Firth cho biến cố hiếm; thiết kế CỤM giữ mô tả chính xác (Firth thường không có sai số
    # chuẩn theo cụm — chay_sap_g6 `kiem` chặn Firth kèm cột cụm; từ 30/11/2026 khuôn §5 theo cụm đưa hai lựa chọn
    # mo_ta_chinh_xac · firth_bootstrap_cum — kịch bản này giữ lựa chọn thứ nhất)
    from gia_lap_kich_ban_them import TRA_LOI_MO_TA_CHINH_XAC  # noqa: PLC0415

    hs["tra_loi_G4"] = [(r"cau truc cum", "Hồi quy Poisson với sai số chuẩn theo cụm (cluster-robust), phòng khám là "
                                          "cụm"), (r"bien co hiem", TRA_LOI_MO_TA_CHINH_XAC)] + [
        x for x in hs.get("tra_loi_G4") or [] if x[0] != r"bien co hiem"]
    # 23/11/2026: thống kê viên xét cảnh báo SỐ CỤM mà G6 gắn dưới mọi ước lượng theo cụm (§3 và từng phân tích độ nhạy
    # ở §5) — một quyết định, khớp cách tính cấu trúc cụm đã chốt ở SAP §4; trước đây ô này rơi về «chưa có thông tin»
    hs["tra_loi_G7"] = [(r"ai thuc hien can thiep",  # 23/11/2026: tin nhắn triển khai theo PHÒNG KHÁM (cụm)
                         "Điều dưỡng đầu mối tại mỗi phòng khám thuộc nhánh can thiệp cài lịch gửi tin tự động cho "
                         "người bệnh của phòng khám mình và kiểm nhật ký gửi tin hằng tuần; nhóm nghiên cứu đối chiếu "
                         "tỷ lệ tin gửi thành công theo từng phòng khám hằng tháng"),
                        (r"g6 canh bao gan voi so o tren: so cum",
                         "Thống kê viên đã xét cảnh báo số cụm: giữ sai số chuẩn hiệu chỉnh cụm có hiệu "
                         "chỉnh cỡ mẫu nhỏ và suy luận theo phân phối t với số bậc tự do bằng số cụm trừ một, đúng "
                         "cách tính cấu trúc cụm đã chốt ở SAP")] + list(hs.get("tra_loi_G7") or [])
    kb["rct_cum"]["ho_so_tron_vong"] = hs

    # ── 3. sống còn
    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["G2"].update({"public_title": "PPI kéo dài và thời gian đến gãy xương ở người cao tuổi"})
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Không áp dụng — nghiên cứu quan sát hồi cứu, không có can thiệp do nghiên cứu chỉ định",
        "tuổi, corticoid toàn thân và loãng xương trước đó liên quan cả chỉ định PPI lẫn nguy cơ gãy xương (gây nhiễu "
        "trên DAG)", "Giả định nguy cơ tương xứng kiểm bằng phần dư Schoenfeld (cox.zph)", nhom_gioi,
        "Loại người theo dõi dưới 12 tháng")
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Thời gian đến gãy xương: HR hiệu chỉnh sau gán đa trị (Cox, MI m=20)",
                 "tham_so": {"time": "thoi_gian_den_gay", "event": "gay_xuong", "group": "ppi_dai_han",
                             "covariates": ["tuoi", "corticoid", "loang_xuong"], "n_imputations": 20}},
                *_nhom_gioi(1, 0),
                {"id": "DN_ca_day_du", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Complete case vs MI",
                 "mo_ta": "Phân tích ca đầy đủ (không gán đa trị) đối chiếu MI", "ke_thua": True,
                 "tham_so": {"n_imputations": 0}},
                _sd_khong_ap_dung("phơi nhiễm nhị phân — định nghĩa thay thế chưa khai cụ thể"),
                {"id": "DN_theo_doi_12t", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Loại người theo dõi dưới 12 tháng", "mo_ta": "Chỉ người theo dõi ≥ 12 tháng",
                 "ke_thua": True, "tham_so": {"loc": "thoi_gian_den_gay >= 12"}}]
    hs["dien_giai"] = copy.deepcopy(hs["dien_giai"])
    hs["dien_giai"]["bang"] = [
        _dong("Thời gian đến gãy xương", "HR hiệu chỉnh sau gán đa trị (Cox, MI m=20)", "hr_mi", "G6",
              "Phân tích chính theo SAP §6 ({pct_thieu}% số dòng thiếu ≥ 1 biến); đọc cùng tỷ lệ biến cố"),
        _dong("Thời gian đến gãy xương", "HR hiệu chỉnh, ca đầy đủ (Cox)", "hr_hieu_chinh", "G6",
              "Đối chiếu: ca đầy đủ có thể lệch nếu thiếu không hoàn toàn ngẫu nhiên"),
        _dong("Thời gian đến gãy xương", "HR thô, ca đầy đủ (Cox)", "hr_tho", "G6", "Gần HR hiệu chỉnh của ca đầy đủ"),
        _dong("Nhóm nhỏ: nữ", "HR hiệu chỉnh sau gán đa trị", "hr_mi", "G6_NC_nu", "Thăm dò"),
        _dong("Nhóm nhỏ: nam", "HR hiệu chỉnh sau gán đa trị", "hr_mi", "G6_NC_nam", "Thăm dò"),
        _dong("Độ nhạy: theo dõi ≥ 12 tháng", "HR hiệu chỉnh sau gán đa trị", "hr_mi", "G6_DN_theo_doi_12t",
              "Không đổi chiều khi loại người theo dõi ngắn")]
    hs["dien_giai"]["muc_2"] = (
        "Sau gán đa trị 20 bộ dữ liệu cho hiệp biến thiếu ({pct_thieu}% số dòng thiếu ít nhất một biến), dùng PPI "
        "kéo dài đi kèm nguy cơ tức thời gãy xương cao hơn: HR hiệu chỉnh {hr_mi} (KTC 95% {hr_mi_duoi}–{hr_mi_tren}; "
        "p = {hr_mi_p}), với {bien_co_sc} biến cố trong {n} người; phân tích ca đầy đủ cho HR {hr_hieu_chinh} "
        "({hr_hieu_chinh_duoi}–{hr_hieu_chinh_tren}). Về ý nghĩa lâm sàng, tới tháng {nc_moc} có {nc_1}% người dùng "
        "PPI kéo dài gãy xương so với {nc_0}% người không dùng, chênh {nc_hieu} điểm phần trăm (KTC 95% "
        "{nc_duoi}–{nc_tren}); đây là số thô, chưa hiệu chỉnh hiệp biến.")
    hs["dien_giai"]["muc_3"] = (
        "Ước lượng cùng chiều với phân tích gộp quan sát của Zhou và cộng sự (2016): gãy xương mọi vị trí RR 1,33 (KTC "
        "95% 1,15–1,54) ở người dùng PPI (PMID 26462494). Thước đo khác (RR so với HR) nên chỉ đối chiếu chiều và độ "
        "lớn.")
    hs["dien_giai"]["muc_4"] = (
        "Điểm mạnh: dùng trọn thông tin thời gian và kiểm duyệt, gán đa trị định trước ở SAP §6 và báo song song ca "
        "đầy đủ, cỡ mẫu {n} người. Hạn chế: gán đa trị chỉ đúng khi dữ liệu thiếu ngẫu nhiên có điều kiện (MAR), điều "
        "không kiểm chứng được từ dữ liệu; số biến cố ít hơn số mà phép tính cỡ mẫu cần nên khoảng tin cậy rộng hơn dự "
        "kiến; nhiễu tồn dư của thiết kế hồi cứu. Tử vong là biến cố cạnh tranh chưa mô hình hoá, "
        "có thể làm ước tính cao nguy cơ tích luỹ gãy xương theo Kaplan–Meier, còn nhiễu do chỉ định có thể làm HR "
        "cao hơn thực; kết quả chỉ khái quát cho người từ 60 tuổi khám ngoại trú.")
    tl = dict(hs["tra_loi_G7"])
    tl.update({r"khong dien truoc khi phan tich": ("Trong {n} người ({bien_co_sc} biến cố; {pct_thieu}% số dòng thiếu "
                                                   "≥ 1 hiệp biến), sau gán đa trị (m = 20) dùng PPI kéo dài đi kèm "
                                                   "nguy cơ tức thời gãy xương cao hơn: HR hiệu chỉnh {hr_mi} (KTC 95% "
                                                   "{hr_mi_duoi}–{hr_mi_tren}). Nguy cơ tích luỹ tới tháng {nc_moc} là "
                                                   "{nc_1}% so với {nc_0}% (chưa hiệu chỉnh)."),
               r"khong chay gan da tri": ("Hiệp biến thiếu được gán đa trị m = 20 (MICE, giả định MAR; mô hình gán có "
                                          "chỉ báo biến cố và nguy cơ tích luỹ Nelson–Aalen); phân tích ca đầy đủ báo "
                                          "song song (SAP §6)"),
               r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi khám ngoại trú, dùng PPI kéo dài liên quan với "
                                                   "nguy cơ tức thời gãy xương cao hơn."),
               r"khong chua ket cuc phu": "{kc_phu_khong_phan_tich}"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"].update({"ten_bai": "PPI kéo dài và thời gian đến gãy xương",
                               "ly_do": ("Phân tích sống còn theo SAP, HR hiệu chỉnh sau gán đa trị {hr_mi} (KTC 95% "
                                         "{hr_mi_duoi}–{hr_mi_tren}), ca đầy đủ báo song song; cần báo kiểm định nguy "
                                         "cơ tương xứng và biến cố cạnh tranh."),
                               "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                                             ("Kết quả — Kaplan–Meier", "Thêm đường Kaplan–Meier và số người còn nguy "
                                                                        "cơ theo mốc"),
                                             ("Phương pháp — PH", "Báo kiểm định phần dư Schoenfeld (cox.zph)")]})
    hs["tham_so_G8"]["primary_outcome"] = "Thời gian đến gãy xương đầu tiên"
    kb["thuan_tap_song_con"]["ho_so_tron_vong"] = hs

    # ── 4. dữ liệu thiếu + MI
    hs = copy.deepcopy(coh["ho_so_tron_vong"])
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Không áp dụng — nghiên cứu quan sát hồi cứu, không có can thiệp do nghiên cứu chỉ định",
        "tuổi, corticoid toàn thân và loãng xương trước đó liên quan cả chỉ định PPI lẫn nguy cơ gãy xương (gây nhiễu "
        "trên DAG)", gia_dinh_poisson, nhom_gioi, "Loại người theo dõi dưới 12 tháng")
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Nguy cơ gãy xương 3 năm: RR hiệu chỉnh sau gán đa trị (MI m=20)",
                 "tham_so": {"outcome": "gay_xuong_3nam", "group": "ppi_dai_han",
                             "covariates": ["tuoi", "corticoid", "loang_xuong"], "n_imputations": 20}},
                *_nhom_gioi(1, 0),
                {"id": "DN_ca_day_du", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Complete case vs MI",
                 "mo_ta": "Phân tích ca đầy đủ (không gán đa trị) đối chiếu MI", "ke_thua": True,
                 "tham_so": {"n_imputations": 0}},
                _sd_khong_ap_dung("phơi nhiễm và kết cục nhị phân — định nghĩa thay thế chưa khai cụ thể"),
                {"id": "DN_theo_doi_12t", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Loại người theo dõi dưới 12 tháng", "mo_ta": "Chỉ người theo dõi ≥ 12 tháng",
                 "ke_thua": True, "tham_so": {"loc": "thoi_gian_theo_doi >= 12"}}]
    hs["dien_giai"] = copy.deepcopy(hs["dien_giai"])
    hs["dien_giai"]["bang"] = [
        _dong("Gãy xương mọi vị trí trong 3 năm", "RR hiệu chỉnh sau gán đa trị (MI m=20)", "pr_mi", "G6",
              "Phân tích chính theo SAP §6 ({pct_thieu}% số dòng thiếu ≥ 1 biến)"),
        _dong("Gãy xương mọi vị trí trong 3 năm", "RR hiệu chỉnh — ca đầy đủ", "pr_hieu_chinh", "G6",
              "Đối chiếu: ca đầy đủ có thể lệch nếu thiếu không hoàn toàn ngẫu nhiên"),
        # 05/12/2026 (Đ6, CI giả lập khối 4): kết cục nhị phân chính của thuần tập phải có dòng hiệu số nguy cơ + KTC
        # và NNH của ENGINE — bảng thay thế của biến thể MI từng bỏ dòng này (bảng thuần tập gốc có). Chỉ hiệp biến
        # thiếu (gán đa trị); phơi nhiễm và kết cục đủ ⇒ hiệu số thô tính trên toàn bộ người tham gia.
        _dong("Gãy xương mọi vị trí trong 3 năm", "Hiệu số nguy cơ thô", "hieu_so_nguy_co", "G6",
              "Độ lớn tuyệt đối: thêm khoảng {rd_phan_tram} ca gãy xương trên 100 người trong 3 năm (NNH {nnh})"),
        _dong("Nhóm nhỏ: nữ", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nu", "Thăm dò"),
        _dong("Nhóm nhỏ: nam", "RR hiệu chỉnh", "pr_hieu_chinh", "G6_NC_nam", "Thăm dò")]
    hs["dien_giai"]["muc_2"] = (
        "Sau gán đa trị 20 bộ dữ liệu cho hiệp biến thiếu ({pct_thieu}% số dòng thiếu ít nhất một biến), dùng PPI kéo "
        "dài đi kèm nguy cơ gãy xương cao hơn: RR hiệu chỉnh {pr_mi} (KTC 95% {pr_mi_duoi}–{pr_mi_tren}); phân "
        "tích ca đầy đủ cho RR {pr_hieu_chinh} ({pr_hieu_chinh_duoi}–{pr_hieu_chinh_tren}). Về ý nghĩa lâm sàng, "
        "hiệu số nguy cơ khoảng {rd_phan_tram} điểm % trong 3 năm ({pct1}% so với {pct0}%), tức NNH {nnh}. Hai trục "
        "được báo tách riêng.")
    hs["dien_giai"]["muc_4"] = (
        "Điểm mạnh: kế hoạch gán đa trị định trước (SAP §6), báo song song ca đầy đủ, cỡ mẫu {n} người. Hạn chế: gán "
        "đa trị đúng khi thiếu ngẫu nhiên có điều kiện (MAR) — không kiểm chứng được từ dữ liệu; nếu thiếu phụ thuộc "
        "chính giá trị bị thiếu (MNAR) thì cả hai cách đều có thể sai lệch. Hướng của sai lệch phụ thuộc cơ chế "
        "thiếu, nên kết quả ca đầy đủ được báo song song để người đọc thấy độ lớn chênh lệch; nhiễu do chỉ định còn "
        "sót (người nhiều bệnh nền được kê PPI hơn) có thể làm ước lượng cao hơn thực tế, và kết quả chỉ khái quát "
        "cho người từ 60 tuổi khám ngoại trú.")
    tl = dict(hs["tra_loi_G7"])
    tl.update({r"khong dien truoc khi phan tich": ("Trong {n} người ({pct_thieu}% số dòng thiếu ≥ 1 hiệp biến), sau "
                                                   "gán đa trị (m = 20) dùng PPI kéo dài đi kèm nguy cơ gãy xương cao "
                                                   "hơn: RR hiệu chỉnh {pr_mi} (KTC 95% {pr_mi_duoi}–{pr_mi_tren})."),
               r"khong chay gan da tri": ("Hiệp biến thiếu được gán đa trị m = 20 (MICE, giả định MAR); phân tích ca "
                                          "đầy đủ báo song song (SAP §6)")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"].update({"ly_do": ("Gán đa trị theo SAP, RR sau MI {pr_mi} (KTC 95% {pr_mi_duoi}–{pr_mi_tren}) "
                                         "và ca đầy đủ báo song song; cần thảo luận giả định MAR."),
                               "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                                             ("Phương pháp — MI", "Liệt kê biến trong mô hình gán và số vòng lặp"),
                                             ("Thảo luận — MNAR", "Thêm phân tích độ nhạy delta-adjustment cho MNAR")]})
    kb["thuan_tap_mi"]["ho_so_tron_vong"] = hs


def danh_sach() -> List[Tuple[str, str]]:
    """(mã kịch bản, id test) theo thứ tự — cho tệp test trọn vòng."""
    return [(ma, kb["id_test"]) for ma, kb in kich_ban_kho().items()]


# ══ PLS-SEM — khảo sát cắt ngang có cấu trúc tiềm ẩn (23/11/2026) ════════════════════════════════════════════════════
_LIKERT = "1, Rất không đồng ý | 2, Không đồng ý | 3, Phân vân | 4, Đồng ý | 5, Rất đồng ý"
_CAU_PLS = (
    ("GT", "Giao tiếp bác sĩ – người bệnh", "A", (
        ("gt_1", "Bác sĩ giải thích rõ về bệnh và thuốc cho tôi"),
        ("gt_2", "Bác sĩ lắng nghe điều tôi lo lắng"),
        ("gt_3", "Tôi có đủ thời gian hỏi bác sĩ khi khám"))),
    ("HB", "Hiểu biết về bệnh tăng huyết áp", "B", (
        ("hb_1", "Tôi biết huyết áp mục tiêu của mình"),
        ("hb_2", "Tôi biết tác hại của tăng huyết áp không kiểm soát"),
        ("hb_3", "Tôi biết cách dùng và tác dụng phụ thường gặp của thuốc"))),
    ("NT", "Niềm tin vào điều trị", "A", (
        ("nt_1", "Thuốc hạ áp giúp tôi phòng biến chứng"),
        ("nt_2", "Lợi ích của thuốc lớn hơn phiền toái khi dùng"),
        ("nt_3", "Tôi tin điều trị hiện tại phù hợp với tôi"))),
    ("TT", "Tuân thủ điều trị", "A", (
        ("tt_1", "Tôi uống thuốc đúng giờ mỗi ngày"),
        ("tt_2", "Tôi không tự ý bỏ thuốc khi thấy khoẻ"),
        ("tt_3", "Tôi không quên uống thuốc trong tuần qua"))),
)
_DD_PLS = [["GT", "NT"], ["HB", "NT"], ["GT", "TT"], ["HB", "TT"], ["NT", "TT"]]


def _pls_sem(cn: Dict[str, Any], vi: Callable[[str], str], tt: str, _ky_g2: Callable, _tra_loi_sap: Callable,
             _nhom_gioi: Callable) -> Dict[str, Any]:
    """CẮT NGANG PHÂN TÍCH BẰNG PLS-SEM (23/11/2026 — bác sĩ: «PLS-SEM tốt nhất, tương tự SPSS/R»).

    Khảo sát người tăng huyết áp điều trị ngoại trú: bốn cấu trúc tiềm ẩn đo bằng câu hỏi Likert 1–5 — giao tiếp bác
    sĩ – người bệnh (kết quả, Mode A), hiểu biết về bệnh (CẤU TẠO, Mode B), niềm tin vào điều trị (Mode A), tuân thủ
    điều trị (Mode A); năm đường dẫn giả thuyết. PI chốt mô hình ở G1 (gate_params.G1.pls_sem) ⇒ SAP §4 in khối
    PLS-SEM ⇒ G6 chạy pls_sem.py (seminr chính + cSEM kiểm chéo) ⇒ G7 chép bảng trình bày theo Hair 2019. Cỡ mẫu theo
    căn bậc hai nghịch đảo (Kock & Hadaya 2018) với |β_min| = 0,20. Dữ liệu MÔ PHỎNG từ mô hình cấu trúc đã khai
    (bien_the.pls_sem)."""
    kb = _sao(cn, study=f"{tt}CAT-NGANG-PLS-SEM", id_test="cross_sectional_pls_sem", goc="cat_ngang_mo_ta",
              mo_ta="Cắt ngang phân tích bằng PLS-SEM (4 cấu trúc tiềm ẩn, 1 cấu trúc cấu tạo)",
              topic=("Giao tiếp bác sĩ – người bệnh, hiểu biết về bệnh, niềm tin vào điều trị và tuân thủ điều trị ở "
                     "người tăng huyết áp điều trị ngoại trú: nghiên cứu cắt ngang phân tích bằng mô hình PLS-SEM"),
              query_en=('(hypertension[MeSH] OR hypertension[tiab]) AND ("medication adherence"[MeSH] OR '
                        'adherence[tiab]) AND ("physician-patient relations"[MeSH] OR communication[tiab] OR '
                        '"health literacy"[tiab] OR knowledge[tiab]) AND ("structural equation"[tiab] OR "path '
                        'analysis"[tiab] OR "partial least squares"[tiab])'),
              bien_the={"pls_sem": {
                  "cau_truc": [{"ma": "GT", "muc": ["gt_1", "gt_2", "gt_3"], "mode": "A", "tai": 0.82},
                               {"ma": "HB", "muc": ["hb_1", "hb_2", "hb_3"], "mode": "B", "trong_so": [0.5, 0.4, 0.3],
                                "r_chi_bao": 0.3},
                               {"ma": "NT", "muc": ["nt_1", "nt_2", "nt_3"], "mode": "A", "tai": 0.8},
                               {"ma": "TT", "muc": ["tt_1", "tt_2", "tt_3"], "mode": "A", "tai": 0.8}],
                  "duong_dan": [["NT", {"GT": 0.35, "HB": 0.25}], ["TT", {"GT": 0.15, "HB": 0.15, "NT": 0.4}]],
                  "duong_dan_chinh": "NT -> TT", "r_ngoai": 0.3, "sd_nhieu": 0.8},
                  # phiếu tự điền: câu bỏ trống ghi mã thiếu dự án «BTR» (câu bắt buộc không để ô trống)
                  "thieu": {"cot": ["gt_3", "nt_3", "tt_3"], "ty_le": 0.03, "phu_thuoc": "tuoi", "ma": "BTR",
                            "nhan": "Bỏ trống — người trả lời không đánh dấu câu này"}})
    muc = [(m, nhan) for _ma, _ten, _mode, ds in _CAU_PLS for m, nhan in ds]
    kb["bien_so"] = {
        "bo_bien": [("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
                    ("ngay_kham", "text", "Ngày khám khảo sát", "", "date_dmy", "", ""),
                    ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "110"),
                    ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
                    *[(m, "radio", nhan, _LIKERT, "", "", "") for m, nhan in muc],
                    ("diem_tt", "calc", "Điểm tuân thủ trung bình 3 câu (1–5, máy tự tính)",
                     "([tt_1] + [tt_2] + [tt_3]) / 3", "", "", "")],
        "ma_tran": [("1", "tuân thủ điều trị (điểm trung bình thang tuân thủ)", "ket_cuc_chinh", "diem_tt",
                     "lien_tuc", "D1", "thang tuân thủ 3 câu", "SAP §2 kết cục chính; cấu trúc TT ở SAP §4"),
                    *[("1", f"{ten.lower()} — câu {m}", "yeu_to", m, "thu_tu", f"C{i + 1}", "phỏng vấn bộ câu hỏi",
                       "SAP §4 mô hình đo lường PLS-SEM")
                      for i, (ma, ten, _mode, ds) in enumerate(_CAU_PLS) for m, _nhan in ds],
                    ("1", "tuổi", "mo_ta", "tuoi", "lien_tuc", "A1", "phiếu", "SAP §3 mô tả"),
                    ("1", "giới", "mo_ta", "gioi", "nhi_phan", "A2", "phiếu", "SAP §3 mô tả")],
    }
    g0, g1 = kb["pi"]["G0"], kb["pi"]["G1"]
    g0.update({
        "intervention": "Không áp dụng — nghiên cứu quan sát (yếu tố khảo sát: giao tiếp, hiểu biết, niềm tin)",
        "comparison": "Không áp dụng — mô hình cấu trúc trên một nhóm",
        "outcomes": ["Tuân thủ điều trị thuốc hạ áp (cấu trúc tiềm ẩn đo bằng 3 câu)",
                     "Ảnh hưởng của giao tiếp, hiểu biết và niềm tin lên tuân thủ (hệ số đường dẫn)"],
        "primary_outcome": "Tuân thủ điều trị thuốc hạ áp",
        # cùng chuỗi cách đo với G1 (nhất quán xuyên cổng)
        "primary_outcome_measure": ("Thang tuân thủ 3 câu Likert 1–5 (cấu trúc TT của mô hình PLS-SEM); tuân thủ dùng "
                                    "thuốc đo bằng bộ câu hỏi như nghiên cứu mô hình cấu trúc tại Thượng Hải (PMID "
                                    "36803662)"),
        "primary_outcome_timepoint": "Tại lần khám khảo sát",
        "hypothesis_h0": "Hệ số đường dẫn từ niềm tin vào điều trị đến tuân thủ điều trị bằng 0",
        "hypothesis_h1": "Hệ số đường dẫn từ niềm tin vào điều trị đến tuân thủ điều trị khác 0",
        "expected_direction": "Niềm tin vào điều trị cao hơn đi kèm tuân thủ tốt hơn (hệ số dương)",
        "test_type": "superiority", "question_type": "harm",
        "novelty_justification": vi("Chưa có mô hình cấu trúc giao tiếp – hiểu biết – niềm tin – tuân thủ ở người "
                                    "tăng huyết áp ngoại trú tại cơ sở này")})
    g0.pop("descriptive_justification", None)
    g1.update({
        "design_rationale": vi("Câu hỏi về liên quan giữa các cấu trúc tiềm ẩn đo một lần — cắt ngang phân tích; "
                               "mô hình cấu trúc ước lượng bằng PLS-SEM"),
        # động từ mục tiêu theo khuôn STROBE mục 3 của K17 (Phân tích/Ước tính/Xác định…)
        "objectives": ["Phân tích ảnh hưởng của giao tiếp bác sĩ – người bệnh, hiểu biết về bệnh và niềm tin vào "
                       "điều trị lên tuân thủ điều trị ở người tăng huyết áp điều trị ngoại trú"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú, giao tiếp bác sĩ – người bệnh, hiểu biết về "
                              "bệnh và niềm tin vào điều trị ảnh hưởng thế nào đến tuân thủ điều trị?"),
        "primary_outcome": {"name": "Tuân thủ điều trị thuốc hạ áp",
                            "measure": ("Thang tuân thủ 3 câu Likert 1–5 (cấu trúc TT của mô hình PLS-SEM); "
                                        "tuân thủ dùng thuốc đo bằng bộ câu hỏi như nghiên cứu mô hình cấu trúc tại "
                                        "Thượng Hải (PMID 36803662)"),
                            "timepoint": "Tại lần khám khảo sát", "type": "liên tục"},
        "secondary_outcomes": ["Ảnh hưởng của giao tiếp, hiểu biết và niềm tin lên tuân thủ (hệ số đường dẫn)"],
        "intervention_or_exposure": "Giao tiếp bác sĩ – người bệnh, hiểu biết về bệnh, niềm tin vào điều trị",
        "data_collection_method": "Phỏng vấn bộ câu hỏi 12 câu Likert tại phòng khám, ghi vào phiếu thu thập",
        "critical_to_quality": "Bộ câu hỏi phỏng vấn chuẩn hoá, điều tra viên tập huấn, đọc nguyên văn câu hỏi",
        "estimand": {
            "population": "Người tăng huyết áp điều trị ngoại trú đủ tiêu chuẩn",
            "treatment_condition": "Không áp dụng (quan sát)",
            "variable": "Tuân thủ điều trị (cấu trúc tiềm ẩn TT)",
            "intercurrent_events_strategy": "Không áp dụng (một lần đo)",
            "population_summary_measure": "Hệ số đường dẫn PLS-SEM kèm KTC 95% bootstrap phân vị"},
        "background_problem": vi("Tuân thủ điều trị thuốc hạ áp ở người điều trị ngoại trú chưa được đo cùng các yếu "
                                 "tố giao tiếp, hiểu biết và niềm tin"),
        "knowledge_gap": vi("Thiếu mô hình cấu trúc các yếu tố tâm lý – giao tiếp của tuân thủ điều trị tại cơ sở này"),
        # câu bằng chứng chép đúng số trong abstract PubMed (PMID 36803662, BMC Cardiovasc Disord 2023) — kho A12
        "evidence_summary": ("Nghiên cứu cắt ngang cộng đồng trên 1697 người tăng huyết áp tại Thượng Hải (PMID "
                             "36803662) thu thập tuân thủ dùng thuốc bằng bộ câu hỏi và dùng mô hình phương trình cấu "
                             "trúc, ghi nhận tỷ lệ người bệnh tuân thủ thuốc ở mức thấp là 38,54%; hiểu biết sức khoẻ "
                             "ảnh hưởng trực tiếp lên tuân thủ (β = 0,291) "
                             "và hỗ trợ xã hội ảnh hưởng trực tiếp lên tuân thủ (β = 0,165)"),
        "bias_controls": [
            {"sai_lech": "Sai lệch chọn do chọn mẫu liên tiếp người đến khám",
             "bien_phap": "Tuyển liên tiếp mọi người đủ tiêu chuẩn trong các ngày khám; ghi số người từ chối và lý do",
             "chieu": "Người tái khám đều đặn thường tuân thủ tốt hơn nên mức tuân thủ có thể được ước lượng cao hơn"},
            {"sai_lech": "Sai lệch mong muốn xã hội khi tự khai tuân thủ",
             "bien_phap": ("Điều tra viên không phải bác sĩ điều trị; phỏng vấn riêng, nhắc không có câu trả lời "
                           "đúng sai"),
             "chieu": "Người bệnh có xu hướng khai tuân thủ tốt hơn thực tế nên hệ số đường dẫn có thể bị thu nhỏ"}],
        "pls_sem": {
            "cau_truc": [{"ma": ma, "ten": ten, "muc": [m for m, _n in ds], "mode": mode}
                         for ma, ten, mode, ds in _CAU_PLS],
            "duong_dan": [list(x) for x in _DD_PLS],
            "bien_minh": ("Mục tiêu giải thích và dự báo tuân thủ (cấu trúc đích TT) trên mô hình có cấu trúc CẤU TẠO "
                          "(hiểu biết về bệnh là chỉ số gộp ba hiểu biết riêng, không phải nhân tố chung) — tình huống "
                          "Hair và cộng sự 2019 khuyến nghị PLS-SEM; CB-SEM giả định mọi cấu trúc là nhân tố chung"),
            "bootstrap": 5000, "plspredict": {"k": 10, "lap": 10, "dich": ["TT"]}, "du_lieu_thieu": "listwise"},
    })
    g3 = kb["pi"]["G3"]
    g3.clear()
    g3.update({"effect_size": 0.2, "effect_type": "PLS_PATH", "alpha": 0.05, "power": 0.8, "dropout": 0.1,
               "hypothesis_type": "superiority",
               # nguồn |β_min| là nghiên cứu trước có số liệu thật trong abstract PubMed (kho A12): β 0,165 và 0,291
               "effect_source": ("PMID: 36803662 (nghiên cứu cắt ngang tại Thượng Hải) — các hệ số đường dẫn trực tiếp "
                                 "tới tuân thủ ghi nhận 0,165 và 0,291; chọn |β_min| = 0,20 trong khoảng này"),
               "dropout_source": "Giả định 10% phiếu không dùng được — chưa có nguồn y văn",
               "effect_source_confirmed": True, "assumptions_confirmed": True, "hypothesis_confirmed": True,
               # tên kết cục chính G1 (G3-HUMAN-04): lực cho các hệ số đường dẫn tới cấu trúc tuân thủ, nhỏ nhất 0,20
               "powered_for_outcome": "Tuân thủ điều trị thuốc hạ áp",
               "recruitment_feasibility_confirmed": True,
               "software": "run_g3_auto.py (PLS-SEM — căn bậc hai nghịch đảo, Kock & Hadaya 2018)"})
    hs = kb["ho_so_tron_vong"]
    hs["G2"] = {**hs["G2"], "public_title": "Giao tiếp, hiểu biết, niềm tin và tuân thủ điều trị tăng huyết áp"}
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999979")
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Không áp dụng — nghiên cứu cắt ngang quan sát, không có can thiệp", "các cấu trúc tiền tố theo mô hình lý "
        "thuyết G1 — không thêm biến hiệu chỉnh ngoài mô hình", "VIF < 3 cho chỉ báo cấu tạo và cấu trúc tiền tố",
        "Giới (nam/nữ) — ghi trước khi xem dữ liệu", "Ô thiếu thay bằng trung bình chỉ báo")
    hs["g6"] = [{"id": "MT1_pls_sem", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": "Mô hình PLS-SEM: giao tiếp, hiểu biết, niềm tin → tuân thủ điều trị",
                 "tham_so": {"pls_sem": "pls_pm", "bootstrap_pls": 5000}},
                *_nhom_gioi(1, 2),
                {"id": "DN_trung_binh", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "ô thiếu thay bằng trung bình chỉ báo", "ke_thua": True,
                 "mo_ta": "Độ nhạy: ô thiếu thay bằng trung bình chỉ báo (phân tích chính: listwise)",
                 "tham_so": {"du_lieu_thieu": "trung_binh"}}]
    hs["dien_giai"] = {
        "bang": [{"ket_cuc": "Niềm tin vào điều trị → tuân thủ điều trị", "thuoc_do": "Hệ số đường dẫn PLS-SEM (β)",
                  "lay": "pls_beta", "gate": "G6", "y_nghia": "Giả thuyết chính — ảnh hưởng dương trung bình"},
                 {"ket_cuc": "Nhóm nhỏ: nam", "thuoc_do": "β (niềm tin → tuân thủ)", "lay": "pls_beta",
                  "gate": "G6_NC_nam", "y_nghia": "Mô tả theo nhóm định trước; thăm dò"},
                 {"ket_cuc": "Nhóm nhỏ: nữ", "thuoc_do": "β (niềm tin → tuân thủ)", "lay": "pls_beta",
                  "gate": "G6_NC_nu", "y_nghia": "Mô tả theo nhóm định trước; thăm dò"}],
        "muc_2": ("Niềm tin vào điều trị có ảnh hưởng dương lên tuân thủ điều trị (β = {pls_beta}; KTC 95% bootstrap "
                  "{pls_beta_duoi}–{pls_beta_tren}). Đây là ước lượng của mô hình cấu trúc trên dữ liệu cắt "
                  "ngang: hệ số đường dẫn mô tả liên quan có hướng theo mô hình lý thuyết, không chứng minh quan hệ "
                  "nhân quả. Về ý nghĩa lâm sàng, hệ số chuẩn hoá này cho biết người có niềm tin vào điều trị cao hơn "
                  "một độ lệch chuẩn có điểm tuân thủ cao hơn khoảng {pls_beta} độ lệch chuẩn khi giao tiếp và hiểu "
                  "biết như nhau; thang tuân thủ chưa có ngưỡng khác biệt tối thiểu có ý nghĩa lâm sàng nên độ lớn "
                  "này chưa quy đổi được thành tỷ lệ người bệnh dùng thuốc đúng."),
        "muc_3": ("Nghiên cứu cắt ngang cộng đồng tại Thượng Hải (PMID 36803662) dùng mô hình phương trình cấu trúc "
                  "hiệp phương sai ghi nhận hiểu biết sức khoẻ ảnh hưởng trực tiếp lên tuân thủ (β = 0,291). Thang đo, "
                  "phương pháp ước lượng và quần thể khác nhau nên hai hệ số không so trực tiếp được."),
        "muc_4": ("Điểm mạnh: cỡ mẫu {n} người theo tính toán G3, mô hình định trước ở SAP, ước lượng bằng seminr và "
                  "kiểm chéo độc lập bằng cSEM. Hạn chế: một thời điểm đo nên không xác định chiều thời gian; tuân thủ "
                  "tự khai có thể bị sai lệch mong muốn xã hội — người bệnh khai tuân thủ cao hơn thực tế làm thu hẹp "
                  "phân tán điểm tuân thủ nên hệ số đường dẫn tới tuân thủ có xu hướng bị ước lượng thấp; một cơ sở "
                  "nên khái quát cho người tăng huyết áp điều trị ngoại trú ở cơ sở tương tự."),
        "muc_5": ("Hàm ý cho thực hành: cải thiện giao tiếp và củng cố niềm tin vào điều trị là đích can thiệp có thể "
                  "thử ở phòng khám. Hướng tiếp: thử nghiệm can thiệp giao tiếp có đo tuân thủ khách quan.")}
    hs["tra_loi_G7"] = [
        ("khong dien truoc khi phan tich", "Trong {n} người tăng huyết áp điều trị ngoại trú, niềm tin vào điều trị "
         "ảnh hưởng dương lên tuân thủ điều trị: β = {pls_beta} (KTC 95% {pls_beta_duoi}–{pls_beta_tren})."),
        ("^conclusions?$|2.3 cau tom tat", "Niềm tin vào điều trị liên quan dương với tuân thủ điều trị ở người tăng "
         "huyết áp điều trị ngoại trú; hệ số đường dẫn của mô hình cấu trúc trên dữ liệu cắt ngang không chứng minh "
         "quan hệ nhân quả."),
        ("khong chua ket cuc phu", "Ảnh hưởng của giao tiếp và hiểu biết lên tuân thủ trình bày ở bảng mô hình cấu "
         "trúc PLS-SEM (Kết quả, mục kết cục chính)"),
        ("khong chay gan da tri", "Không gán đa trị — ô thiếu xử lý theo SAP §4 (listwise), độ nhạy thay trung bình "
         "chỉ báo theo SAP §9"),
        *[x for x in hs["tra_loi_G7"] if x[0] not in ("khong dien truoc khi phan tich",
                                                       "^conclusions?$|2.3 cau tom tat",
                                                       "khong chua ket cuc phu", "khong chay gan da tri",
                                                       "mesh terms", "phan tich so sanh khi co ket qua",
                                                       "giai thich sinh hoc")],
        ("giai thich sinh hoc", "Không áp dụng — nghiên cứu hành vi, không đánh giá cơ chế sinh học"),
        ("phan tich so sanh khi co ket qua", "Đối chiếu ở đoạn so sánh với nghiên cứu Thượng Hải (PMID 36803662)"),
        ("mesh terms", "Hypertension; Medication Adherence; Physician-Patient Relations; Latent Class Analysis")]
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"], "ten_bai": "Giao tiếp, niềm tin và tuân thủ điều trị ở người tăng huyết áp ngoại trú",
        "thiet_ke": "Cắt ngang phân tích — mô hình PLS-SEM",
        "ly_do": ("Mô hình định trước ở SAP, β niềm tin → tuân thủ {pls_beta} (KTC 95% "
                  "{pls_beta_duoi}–{pls_beta_tren}) đúng như tệp kết quả. Còn vài điểm trình bày theo STROBE và Hair "
                  "2019."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                      ("Phương pháp — bộ câu hỏi", "Nêu nguồn gốc và quy trình thích nghi bộ câu hỏi (STROBE mục 8)")],
        "cau_hoi": ["Vì sao hiểu biết về bệnh được mô hình hoá là cấu trúc cấu tạo?",
                    "Đã kiểm sai lệch phương pháp chung (common method bias) chưa?"]}
    hs["dac_ta_G10"] = {
        **{k: v for k, v in hs["dac_ta_G10"].items() if k != "theoretical_framework_not_applicable"},
        "bias_risks": "Sai lệch chọn (một cơ sở); sai lệch mong muốn xã hội khi tự khai tuân thủ; sai lệch phương pháp "
                      "chung do mọi câu hỏi cùng một lần phỏng vấn",
        "bias_controls": "Chọn liên tiếp theo danh sách khám; điều tra viên không phải bác sĩ điều trị; mô hình định "
                         "trước và kiểm chéo độc lập bằng cSEM",
        "literature_review": "Mô hình phương trình cấu trúc trên 1697 người tăng huyết áp tại Thượng Hải (PMID "
                             "36803662) cho thấy hiểu biết sức khoẻ và hỗ trợ xã hội ảnh hưởng trực tiếp lên tuân thủ; "
                             "mô hình cấu trúc tại phòng khám ngoại trú Việt Nam còn ít",
        "theoretical_framework": "Mô hình niềm tin sức khoẻ: giao tiếp và hiểu biết ảnh hưởng niềm tin, niềm tin ảnh "
                                 "hưởng hành vi tuân thủ — năm đường dẫn ở SAP §4",
        # 01/12/2026 (TN-HL-04): đặt vấn đề nói về kết cục chính CÓ NGUỒN — số liệu đúng tóm tắt PubMed
        "literature_consensus": ("Tuân thủ điều trị thuốc hạ áp còn thấp: trong nghiên cứu cộng đồng trên 1.697 người "
                                 "tăng huyết áp, 38,54% có mức tuân thủ dùng thuốc thấp (PMID 36803662)"),
        "literature_disagreements": "Độ lớn liên quan khác nhau theo thang đo tuân thủ và bối cảnh",
        "summary": ("Bối cảnh: tuân thủ điều trị tăng huyết áp chưa được đo cùng yếu tố giao tiếp và niềm tin. Mục "
                    "tiêu: phân tích ảnh hưởng của giao tiếp, hiểu biết và niềm tin lên tuân thủ. Phương pháp: cắt "
                    "ngang, mô hình PLS-SEM (seminr, kiểm chéo cSEM)."),
        "pilot": "Thử bộ câu hỏi trên 15 người ngoài mẫu nghiên cứu",
        "limitations": "Một cơ sở; một thời điểm đo; tuân thủ tự khai",
        # bộ câu hỏi là thang đo ⇒ hệ không tự điền công cụ (quyet_dinh_da_chot) — chủ nhiệm khai ở G10
        "instrument": {
            "name": ("Bộ câu hỏi 12 câu Likert 1–5 đo bốn cấu trúc của mô hình: giao tiếp bác sĩ – người bệnh, hiểu "
                     "biết về bệnh, niềm tin vào điều trị, tuân thủ điều trị"),
            "source": ("nhóm nghiên cứu xây dựng theo khung mô hình niềm tin sức khoẻ; thử trên 15 người ngoài mẫu "
                       "trước thu thập chính"),
            "note": ("Độ tin cậy và giá trị đo lường đánh giá trên dữ liệu chính theo Hair và cộng sự 2019 (tải, "
                     "Cronbach α, ρA, ρC, AVE, HTMT; chỉ báo cấu tạo: VIF, trọng số), ngưỡng định trước ở kế hoạch "
                     "phân tích thống kê.")}}
    kb["ho_so_tron_vong"] = hs
    return kb


# ══ THỬ NGHIỆM MỘT NHÁNH hai giai đoạn Simon (08/12/2026 — việc 3 của bản đối chiếu yêu cầu hoàn thiện 07/12) ═══════
#: p0 = 0,30 · p1 = 0,50 · α một phía 0,05 · lực 80% ⇒ Simon tối ưu 5/15 → 18/46 (bộ tính `co_mau_bien_the.tinh
#: ("single_arm")`, khớp bảng gốc Simon 1989 PMID 2702835). Tham số mô phỏng huyết áp: nền 150 ± 8 mmHg (người chưa
#: kiểm soát, rút lại tới khi ≥ 140), thay đổi tháng 6 −20 ± 12 mmHg, 7% mất dấu — GIẢ ĐỊNH của bộ mô phỏng, chọn để
#: lượt mô phỏng (seed cố định) đi qua giai đoạn 1 (6/15 > 5) và chạy đủ cả hai giai đoạn; nhánh dừng sau giai đoạn 1
#: được kiểm bằng test riêng của bộ máy (`tests/test_mo_hinh_mot_nhanh_20261208.py`).
MOT_NHANH = {"p0": 0.30, "p1": 0.50, "n1": 15, "r1": 5, "n": 46, "r": 18, "nen": 150, "sd_nen": 8, "doi": -20,
             "sd_doi": 12, "nguong": 140, "mat_dau": 0.07}


def _mot_nhanh(ts: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """THỬ NGHIỆM MỘT NHÁNH hai giai đoạn Simon (08/12/2026 — bác sĩ: «Thực hiện tất cả các vấn đề hoàn thiện cho tôi
    đảm bảo sự trung thực…», việc 3: biến thể single_arm phải có kịch bản trọn vòng G0 → G10 trên CI).

    Kế thừa kịch bản trước–sau (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề riêng
    `tieu_de`): cùng chương trình chuẩn hoá kiểm soát tăng huyết áp, nhưng chỉ tuyển người ĐANG chưa kiểm soát (huyết áp
    tâm thu ≥ 140 mmHg dù dùng thuốc) và hỏi câu hỏi khác — tỷ lệ đáp ứng sau 6 tháng có vượt ngưỡng không chấp nhận
    p0 = 30% không, để quyết định có triển khai rộng. Thiết kế Simon tối ưu: giai đoạn 1 tuyển 15 người, ≤ 5 đáp ứng thì
    dừng; qua thì tuyển đủ 46 người, > 18 đáp ứng thì bác bỏ H0. Phân tích chính: bộ máy G6 `mo_hinh_mot_nhanh.py` (p,
    KTC 90% và ước lượng không chệch trung vị theo thứ tự giai đoạn — Koyama & Chen 2008, PMID 17960777). Mất dấu tính
    là không đáp ứng theo định nghĩa kết cục (quy ước ITT của thiết kế). Mọi số liệu là MÔ PHỎNG."""
    p = MOT_NHANH
    mn = _sao(ts, id_test="cohort_mot_nhanh", goc="thuan_tap_phoi_nhiem", nen_g0_tu="thuan_tap_truoc_sau",
              mo_ta="Thử nghiệm một nhánh hai giai đoạn Simon (tỷ lệ đáp ứng huyết áp so với p0 = 30%)",
              tieu_de=("Tỷ lệ đáp ứng huyết áp sau 6 tháng chương trình chuẩn hoá kiểm soát tăng huyết áp ở người tăng "
                       "huyết áp chưa kiểm soát điều trị ngoại trú: thử nghiệm một nhánh hai giai đoạn Simon"),
              bien_the={"mot_nhanh": {
                  "dap_ung": "dap_ung", "giai_doan": "giai_doan", "ha_vao": "ha_tt_vao", "ha_sau": "ha_tt_sau",
                  "theo_doi": "tai_kham_t6", "ngay_vao": "ngay_vao", "n1": p["n1"], "r1": p["r1"], "nen": p["nen"],
                  "sd_nen": p["sd_nen"], "doi": p["doi"], "sd_doi": p["sd_doi"], "nguong": p["nguong"],
                  "khoang": [80, 220], "ty_le_mat_dau": p["mat_dau"]}})
    dap = "1, Đáp ứng (< 140 mmHg ở tháng 6) | 0, Không đáp ứng (≥ 140 mmHg hoặc không đo được ở tháng 6)"
    mn["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã người tham gia", "", "", "", ""),
            ("ngay_vao", "text", "Ngày vào nghiên cứu (đo lần 1)", "", "date_dmy", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
            ("gioi", "radio", "Giới", "1, Nam | 0, Nữ", "", "", ""),
            ("so_thuoc_nen", "text", "Số thuốc hạ huyết áp đang dùng lúc vào", "", "integer", "1", "4"),
            ("ha_tt_vao", "text", "Huyết áp tâm thu lúc vào (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "140", "220"),
            ("giai_doan", "radio", "Giai đoạn tuyển của thiết kế hai giai đoạn",
             "1, Giai đoạn 1 (15 người đầu) | 2, Giai đoạn 2", "", "", ""),
            ("tai_kham_t6", "radio", "Đo lại huyết áp ở tháng 6", "1, Có đo lại tháng 6 | 0, Không đo được (mất dấu)",
             "", "", ""),
            ("ngay_do_sau", "text", "Ngày đo huyết áp lần 2 (tháng 6)", "", "date_dmy", "", ""),
            ("ha_tt_sau", "text", "Huyết áp tâm thu tháng 6 (mmHg, trung bình 2 lần đo chuẩn hoá)", "", "integer",
             "80", "220"),
            ("dap_ung", "radio", "Đáp ứng huyết áp ở tháng 6", dap, "", "", "")],
        "meta_bien": {"ha_tt_sau": {"nhanh": "[tai_kham_t6] = '1'"},
                      "ngay_do_sau": {"nhanh": "[tai_kham_t6] = '1'"}},
        "ma_tran": [
            ("1", "Đáp ứng huyết áp tâm thu", "ket_cuc_chinh", "dap_ung", "nhi_phan", "KC1",
             "Đo chuẩn hoá tháng 6: trung bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã hiệu chuẩn; đáp ứng khi "
             "< 140 mmHg; không đo được ở tháng 6 tính là không đáp ứng (quy ước ITT, cố định trước khi thu dữ liệu)",
             "SAP §4 kết cục chính (tỷ lệ đáp ứng so với p0)"),
            ("1", "Giai đoạn tuyển", "giai_doan", "giai_doan", "danh_dinh", "TK1",
             "Thứ tự tuyển: 15 người đầu là giai đoạn 1, người sau là giai đoạn 2", "SAP §4 thiết kế hai giai đoạn"),
            ("1", "Huyết áp tâm thu", "ket_cuc_phu", "ha_tt_sau", "lien_tuc", "KC2",
             "Đo chuẩn hoá tháng 6 (mmHg), giữ dạng liên tục — không phân nhóm",
             "Kết cục phụ — mô tả thăm dò tháng 6 so với lúc vào trên cùng người, không kiểm định"),
            ("1", "Huyết áp tâm thu", "do_truoc", "ha_tt_vao", "lien_tuc", "KC2T",
             "Đo chuẩn hoá lúc vào (mmHg): cùng máy, cùng quy trình với lần đo tháng 6",
             "Kết cục phụ — lần đo lúc vào (mô tả cùng người)"),
            ("1", "Tuổi", "mo_ta", "tuoi", "lien_tuc", "MT1", "Phiếu thu thập lúc vào", "Mô tả mẫu"),
            ("1", "Giới", "mo_ta", "gioi", "nhi_phan", "MT2", "Phiếu thu thập lúc vào", "Mô tả mẫu"),
            ("1", "Số thuốc hạ huyết áp lúc vào", "mo_ta", "so_thuoc_nen", "dem", "MT3", "Đơn thuốc lúc vào",
             "Mô tả mẫu"),
            ("1", "Đo lại huyết áp ở tháng 6", "mo_ta", "tai_kham_t6", "nhi_phan", "MT4",
             "Phiếu thu thập tháng 6", "Mô tả mất dấu (TREND)")]}
    g0, g1, g3 = mn["pi"]["G0"], mn["pi"]["G1"], mn["pi"]["G3"]
    ket_cuc = "Đáp ứng huyết áp tâm thu sau 6 tháng"
    do_kc = ("Huyết áp tâm thu < 140 mmHg (trung bình 2 lần đo chuẩn hoá) ở tháng 6; không đo được ở tháng 6 tính là "
             "không đáp ứng")
    moc = "Tháng 6 sau khi vào chương trình"
    phu = "Huyết áp tâm thu sau 6 tháng so với lúc vào (mmHg) trên cùng người"
    quan_the = ("Người tăng huyết áp từ 18 tuổi điều trị ngoại trú, đang dùng thuốc hạ huyết áp mà huyết áp tâm thu "
                "lúc vào ≥ 140 mmHg")
    g0.update({
        "population": quan_the,
        "comparison": ("Không có nhóm chứng — tỷ lệ đáp ứng so với ngưỡng không chấp nhận p0 = 30% chủ nhiệm ấn định "
                       "trước"),
        "outcomes": [ket_cuc, phu], "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc,
        "primary_outcome_timepoint": moc,
        "hypothesis_h0": "Tỷ lệ đáp ứng huyết áp tâm thu sau 6 tháng không vượt 30% (π ≤ 0,30)",
        "hypothesis_h1": "Tỷ lệ đáp ứng huyết áp tâm thu sau 6 tháng vượt 30%, mức mong muốn 50% (π ≥ 0,50)",
        "expected_direction": "Tỷ lệ đáp ứng cao hơn ngưỡng không chấp nhận 30% (kiểm định một phía)",
        "question_type": "therapy",
        "finer_feasible": vi("Đạt — phòng khám có khoảng 20 người tăng huyết áp chưa kiểm soát mới mỗi tháng; tuyển "
                             "tối đa 46 người trong 6 tháng, giai đoạn 1 chỉ 15 người"),
        "finer_interesting": vi("Đạt — phòng khám cần biết chương trình có đưa đủ người chưa kiểm soát về đích để đáng "
                                "triển khai rộng không"),
        "finer_novel": vi("Đạt — chưa có thử nghiệm đo chuẩn hoá ở người chưa kiểm soát của chương trình này tại phòng "
                          "khám ngoại trú Việt Nam (theo nền bằng chứng G0)"),
        "finer_ethical": vi("Đạt — chương trình theo phác đồ đã dùng, đo huyết áp chuẩn hoá, có phiếu đồng ý; dừng sớm "
                            "nếu giai đoạn 1 cho thấy không hiệu quả để không đưa thêm người vào"),
        "finer_relevant": vi("Đạt — kết quả quyết định triển khai chương trình rộng hay thiết kế lại trước khi đánh giá"
                             " có nhóm chứng"),
        "novelty_justification": vi("Chương trình của Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát huyết áp "
                                    "từ 43,6% lên 80,4% (PMID 23989679) ở hệ thống y tế Hoa Kỳ; chưa có thử nghiệm "
                                    "đo chuẩn hoá trên người chưa kiểm soát tại phòng khám ngoại trú Việt Nam"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; thử nghiệm "
                                          "một nhánh tiến cứu tại một cơ sở")})
    g1.update({
        "design_rationale": vi("Câu hỏi là chương trình có đạt mức đáp ứng đủ để triển khai rộng không, chưa phải so "
                               "sánh hiệu quả với chăm sóc thường quy; thử nghiệm một nhánh hai giai đoạn Simon trả lời"
                               " câu hỏi đó với cỡ mẫu nhỏ và dừng sớm khi giai đoạn 1 không đạt. Không có nhóm chứng "
                               "nên tỷ lệ đáp ứng chỉ so với ngưỡng định trước, không ước lượng tác động nhân quả"),
        # 08/12/2026: mục tiêu KHÔNG mang số (K10 — ngưỡng đích 140 mmHg và p0 30% đã có nguồn ở phương pháp/cỡ mẫu)
        "objectives": ["Ước lượng tỷ lệ đáp ứng huyết áp sau 6 tháng chương trình chuẩn hoá kiểm soát tăng huyết áp ở "
                       "người chưa kiểm soát và kiểm định tỷ lệ đó có vượt ngưỡng không chấp nhận định trước không"],
        "research_question": ("Ở người tăng huyết áp điều trị ngoại trú chưa kiểm soát dù đang dùng thuốc, tỷ lệ đáp "
                              "ứng huyết áp tâm thu sau 6 tháng chương trình chuẩn hoá kiểm soát tăng huyết áp có vượt "
                              "30% không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "nhị phân"},
        "secondary_outcomes": [phu],
        "population": quan_the,
        "inclusion_criteria": ["Người từ 18 tuổi có chẩn đoán tăng huyết áp (ICD-10 I10) đang điều trị ngoại trú",
                               "Đang dùng ít nhất một thuốc hạ huyết áp và huyết áp tâm thu lúc vào ≥ 140 mmHg (trung "
                               "bình 2 lần đo chuẩn hoá)", "Đồng ý tham gia"],
        "comparator": "Không có nhóm chứng — tỷ lệ đáp ứng so với ngưỡng không chấp nhận p0 = 30% định trước",
        "recruitment_strategy": ("Mời liên tiếp mọi người đủ tiêu chuẩn tới khám; 15 người đầu là giai đoạn 1, chỉ "
                                 "tuyển tiếp giai đoạn 2 khi giai đoạn 1 có trên 5 người đáp ứng"),
        "estimand": {"population": quan_the,
                     "treatment_condition": "6 tháng tham gia chương trình chuẩn hoá kiểm soát tăng huyết áp",
                     "variable": ket_cuc,
                     "intercurrent_events_strategy": ("Mất dấu hoặc không đo được tháng 6: tính là không đáp ứng "
                                                      "(chiến lược tổng hợp — composite); mô tả đặc điểm lúc vào của "
                                                      "người mất dấu"),
                     "population_summary_measure": ("Tỷ lệ đáp ứng kèm KTC 90% và ước lượng không chệch trung vị "
                                                    "theo thứ tự giai đoạn (Koyama & Chen 2008)")},
        "background_problem": vi("Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú còn thấp; chương "
                                 "trình có sổ quản lý và phác đồ chuẩn hoá đã nâng tỷ lệ kiểm soát ở hệ thống y tế lớn "
                                 "(PMID 23989679)"),
        "knowledge_gap": vi("Chưa biết chương trình đưa được bao nhiêu người chưa kiểm soát về đích tại phòng khám "
                            "ngoại trú Việt Nam"),
        "study_schema_timeline": ("Vào chương trình (huyết áp tâm thu ≥ 140 mmHg) → đo lần 1 → chăm sóc theo chương "
                                  "trình 6 tháng → đo lần 2 (tháng 6) → sau 15 người: quyết định dừng hoặc tuyển tiếp "
                                  "giai đoạn 2"),
        "stopping_rescue_rules": ("Dừng tuyển sau giai đoạn 1 nếu ≤ 5/15 người đáp ứng (dừng vì không hiệu quả theo "
                                  "thiết kế Simon); huyết áp ≥ 180/110 mmHg ở bất kỳ lần đo nào ⇒ chuyển ngay bác sĩ "
                                  "điều trị"),
        # 08/12/2026 (lượt trọn vòng 3 — TREND 2004 mục 4 và 9 đo thật còn thiếu): chi tiết can thiệp và làm mù
        "intervention_dose_adherence": ("Tái khám mỗi tháng trong 6 tháng theo phác đồ của chương trình, đo lại huyết "
                                        "áp khi lần đo đầu chưa đạt và tăng bậc thuốc theo phác đồ; điều dưỡng gọi "
                                        "nhắc trước mỗi hẹn để tăng tuân thủ tái khám; ghi số lần khám trong 6 tháng "
                                        "để mô tả mức tham gia"),
        "intervention_provider": ("Điều dưỡng chương trình đo lại huyết áp và cập nhật sổ quản lý; bác sĩ điều trị "
                                  "chỉnh thuốc theo phác đồ theo bậc"),
        "intervention_delivery": "Trực tiếp, từng người, tại mỗi lần tái khám theo lịch của chương trình",
        "intervention_setting": "Phòng khám ngoại trú bệnh viện — cùng nơi tuyển người tham gia",
        "blinding": ("Không làm mù người tham gia và người thực hiện can thiệp (một nhánh, chương trình áp dụng công "
                     "khai); điều dưỡng đo huyết áp tháng 6 không chuyển tải chương trình và không xem kết quả lần đo "
                     "lúc vào; thống kê viên chạy phân tích theo SAP đã khoá"),
        "bias_controls": [
            {"sai_lech": "Không có nhóm chứng (xu hướng chung, sự kiện đồng thời)",
             "bien_phap": "So với ngưỡng p0 chủ nhiệm ấn định trước; ghi nhận sự kiện đồng thời; diễn giải là tỷ lệ "
                          "đáp ứng, không phải tác động nhân quả",
             "chieu": "Xu hướng cải thiện chung làm tỷ lệ đáp ứng cao hơn phần do chương trình"},
            # 08/12/2026: STROBE 9 đòi nêu đúng LOẠI sai lệch — hồi quy về trung bình sinh ra từ sai số đo lường ngẫu
            # nhiên và dao động sinh học trong người khi tuyển theo ngưỡng
            {"sai_lech": "Hồi quy về trung bình (sai số đo lường ngẫu nhiên và dao động huyết áp trong người)",
             "bien_phap": "Lần đo lúc vào là trung bình 2 lần đo chuẩn hoá; tuyển liên tiếp, không chọn theo trị số "
                          "cực đoan",
             "chieu": "Người có huyết áp lúc vào cao bất thường tự giảm ở lần sau, làm tỷ lệ đáp ứng cao hơn thực"},
            {"sai_lech": "Sai lệch chọn do mất dấu (người không đánh giá được ở tháng 6)",
             "bien_phap": ("Hạn chế mất dấu bằng gọi nhắc trước hẹn; người mất dấu tính là không đáp ứng; mô tả đặc "
                           "điểm lúc vào của họ; phân tích độ nhạy chỉ trên người đánh giá được"),
             "chieu": "Quy ước tính mất dấu là không đáp ứng làm tỷ lệ đáp ứng thấp hơn thực nếu người mất dấu có "
                      "đáp ứng"}],
        "bien_the_thiet_ke": {
            "ma": "single_arm",
            "ly_do": ("Câu hỏi G0 là tỷ lệ đáp ứng của chương trình có vượt ngưỡng không chấp nhận p0 = 30% không — một"
                      " tỷ lệ so với ngưỡng định trước, không phải so sánh hai nhóm; thử nghiệm một nhánh hai giai đoạn"
                      " trả lời đúng câu hỏi này với ít người nhất khi chương trình không hiệu quả"),
            "ly_do_mot_nhanh": ("Câu hỏi là chương trình có đạt mức đáp ứng đủ để triển khai rộng không; thử nghiệm "
                                "có nhóm chứng chỉ đáng làm khi mức đáp ứng vượt ngưỡng — thiết kế Simon cho phép dừng "
                                "sớm với ít người khi chương trình không hiệu quả"),
            "nguong_dap_ung": ("p0 = 30% (không chấp nhận) và p1 = 50% (mong muốn) do chủ nhiệm ấn định — giả định, "
                               "chưa có số liệu tại cơ sở; p0 thấp hơn tỷ lệ kiểm soát chung 43,6% lúc bắt đầu chương "
                               "trình Kaiser Permanente (Jaffe 2013, PMID 23989679) vì quần thể chỉ gồm người chưa "
                               "kiểm soát"),
            "so_sanh_ngoai": ("Không dùng nhóm chứng ngoài hay lịch sử để kết luận; chỉ đặt cạnh số liệu chương trình "
                              "Kaiser Permanente (PMID 23989679) ở phần bàn luận"),
            "giam_sai_lech": ("Mời liên tiếp mọi người đủ tiêu chuẩn đến khám và ghi sổ mời (kể cả người từ chối) để "
                              "tránh chọn người có tiên lượng tốt; ngưỡng p0, định nghĩa đáp ứng và quy tắc dừng chốt "
                              "trước khi tuyển; kết cục đo bằng máy đo tự động bởi điều dưỡng không chuyển tải chương "
                              "trình; không kết luận tác động từ so sánh với số liệu ngoài — khi đặt cạnh ở phần bàn "
                              "luận chỉ dùng nguồn có quần thể tương đồng về tiêu chuẩn chọn và cùng định nghĩa đáp "
                              "ứng"),
            "quy_tac_dung": ("Giai đoạn 1: 15 người; ≤ 5 người đáp ứng ⇒ dừng vì không hiệu quả. Qua giai đoạn 1 ⇒ "
                             "tuyển đủ 46 người; > 18 người đáp ứng ⇒ bác bỏ H0 (π ≤ 0,30)"),
            "an_toan": ("Ghi biến cố bất lợi nghiêm trọng (nhập viện, ngất, té ngã có chấn thương) và hạ huyết áp có "
                        "triệu chứng vào sổ biến cố; huyết áp ≥ 180/110 mmHg chuyển ngay bác sĩ điều trị"),
            "co_mau": {
                "phuong_phap": "Simon 1989 — thiết kế hai giai đoạn tối ưu, α một phía 0,05, lực 80%",
                "nguon": ("PMID 2702835 (Simon 1989); p0 = 0,30 và p1 = 0,50 là giả định của chủ nhiệm — chưa có số "
                          "liệu tại cơ sở; mức tăng 20 điểm % thận trọng so với mức tăng 43,6% → 80,4% của Jaffe "
                          "2013 (PMID 23989679)"),
                "ket_qua": ("Simon tối ưu 5/15 → 18/46: giai đoạn 1 15 người, dừng nếu ≤ 5 đáp ứng; tổng 46 người, bác "
                            "bỏ H0 nếu > 18 đáp ứng (EN(p0) = 23,6; PET(p0) = 0,72; α thực 0,050; lực thực 80,3%); mất "
                            "dấu tính là không đáp ứng nên không bù cỡ mẫu"),
                "tham_so": {"p0": p["p0"], "p1": p["p1"], "alpha": 0.05, "beta": 0.20, "loai": "toi_uu"}}}})
    for k in ("ly_do_khong_nhom_chung", "do_luong", "ghep_cap", "xu_huong_nen", "hoi_quy_trung_binh"):
        g1["bien_the_thiet_ke"].pop(k, None)
    # 08/12/2026: kế thừa G1 của trước–sau (khai không can thiệp) — một nhánh do NGHIÊN CỨU phân bổ tiến cứu vào can
    # thiệp ⇒ thử nghiệm theo ICMJE, PI khai đúng (để lời khai kế thừa thì G2/G8 báo mâu thuẫn — đúng luật).
    g1["interventional"] = True
    g3.update({"effect_type": "RR", "effect_size": round(p["p1"] / p["p0"], 3), "p0": p["p0"],
               "p0_source": ("Giả định của chủ nhiệm — chưa có số liệu tại cơ sở: p0 = 30% đáp ứng sau 6 tháng ở người "
                             "chưa kiểm soát, thấp hơn tỷ lệ kiểm soát chung 43,6% lúc bắt đầu chương trình Kaiser "
                             "Permanente (PMID: 23989679, Jaffe 2013)"),
               "effect_source": ("Giả định của chủ nhiệm: p1 = 50% (tăng 20 điểm %, tỷ số 1,667) — thận trọng so với "
                                 "mức tăng 43,6% → 80,4% của chương trình Kaiser Permanente (PMID: 23989679)"),
               "dropout": 0.0,
               "dropout_source": ("Không bù mất dấu — thiết kế Simon tính người mất dấu là không đáp ứng (ITT), cỡ "
                                  "mẫu 46 là số tuyển tối đa"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n"],
               "software": "run_g3_auto.py (bộ tính thử nghiệm một nhánh — Simon 1989 tối ưu)",
               "confirmed_n_method": vi("46 người (tối đa) theo bộ tính Simon tối ưu 5/15 → 18/46 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau); không bù mất dấu vì mất dấu tính là "
                                        "không đáp ứng")})
    mn["ho_so_tron_vong"] = _ho_so_mot_nhanh(mn["ho_so_tron_vong"])
    return mn


def _ho_so_mot_nhanh(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của thử nghiệm một nhánh — sao từ hồ sơ trước–sau, ghi đè phần khác."""
    from gia_lap_kich_ban_them import _ky_g2  # noqa: PLC0415

    p = MOT_NHANH
    hs = copy.deepcopy(goc)
    # 08/12/2026: thử nghiệm không ngẫu nhiên ⇒ G2 hỏi mục đích chính (TRDS 15) và kế hoạch an toàn (G2-AUTO-07) — PI
    # khai: chương trình tổ chức chăm sóc; dừng toàn nghiên cứu theo quy tắc Simon định trước
    hs["G2"] = {**hs["G2"], "public_title": "Tỷ lệ đáp ứng huyết áp sau 6 tháng chương trình chuẩn hoá: thử nghiệm "
                                            "một nhánh", "primary_purpose": "Health Services Research",
                "safety_plan_confirmed": True}
    hs["ke_hoach_an_toan"] = _ke_hoach_an_toan_chuong_trinh(
        "dừng tuyển sau giai đoạn 1 nếu không quá 5/15 người đáp ứng (quy tắc Simon định trước); dừng khi Hội đồng Đạo "
        "đức yêu cầu vì lý do an toàn.")
    hs["ky_G2"] = _ky_g2(TIEN_CUU, "REGISTERED", registry="ClinicalTrials.gov", ma_dk="NCT99999976")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", "Biến cố bất lợi nghiêm trọng (nhập viện, ngất, té ngã có chấn thương) và hạ huyết áp có "
                             "triệu chứng — mô tả số người và tỷ lệ; huyết áp ≥ 180/110 mmHg chuyển ngay bác sĩ điều "
                             "trị"),
        (r"^gia dinh", "Kết cục nhị phân độc lập giữa người; số người giai đoạn 1 và tổng số đúng thiết kế (15 và 46) —"
                       " cỡ mẫu thực khác thiết kế thì suy luận theo thứ tự giai đoạn không áp dụng, báo cáo lệch"),
        (r"nhom nho tien dinh", "Không có nhóm nhỏ tiền định — cỡ mẫu tính cho một kiểm định trong toàn mẫu"),
        (r"^dieu chinh", "Không điều chỉnh — một kết cục chính; huyết áp tâm thu (kết cục phụ) chỉ diễn giải thăm dò"),
        # 08/12/2026: độ nhạy THẬT cho quy ước ITT của Simon — chỉ người đánh giá được kết cục (bỏ người mất dấu thay
        # vì tính là không đáp ứng), nhị thức chính xác một giai đoạn (cùng bộ máy `mo_hinh_mot_nhanh`, nhánh một giai
        # đoạn); số người khác n1/n nên KHÔNG suy luận theo thứ tự giai đoạn
        (r"kich ban cu the", "Chỉ người đánh giá được kết cục ở tháng 6 (bỏ người mất dấu thay vì tính là không đáp "
                             "ứng): tỷ lệ đáp ứng với KTC chính xác Clopper–Pearson 90% và phép thử nhị thức chính xác "
                             "một phía so với p0 = 30%, không theo thiết kế hai giai đoạn — đánh giá ảnh hưởng của quy "
                             "ước tính mất dấu là không đáp ứng")]
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Tỷ lệ đáp ứng huyết áp tâm thu < 140 mmHg ở tháng 6 so với p0 = 30% sau thiết kế Simon "
                           "5/15 → 18/46 (p, KTC 90% và ước lượng không chệch trung vị theo thứ tự giai đoạn)"),
                 "tham_so": {"loai_dac_thu": "mot_nhanh", "outcome": "dap_ung", "p0": p["p0"],
                             "giai_doan": "giai_doan", "n1": p["n1"], "r1": p["r1"], "n_ke_hoach": p["n"],
                             "r": p["r"]}},
                {"id": "MT1_ha_tt", "vai": "phu", "sap_muc": "§2",
                 "sap_neo": "Huyết áp tâm thu sau 6 tháng so với lúc vào",
                 "mo_ta": "Huyết áp tâm thu: hiệu trung bình tháng 6 − lúc vào trên cùng người (t ghép cặp)",
                 "tham_so": {"loai_dac_thu": "truoc_sau", "truoc": "ha_tt_vao", "sau": "ha_tt_sau",
                             "kieu_ket_cuc": "lien_tuc"}},
                {"id": "DN_danh_gia_duoc", "vai": "do_nhay", "sap_muc": "§9",
                 "sap_neo": "Chỉ người đánh giá được kết cục ở tháng 6",
                 "mo_ta": ("Chỉ người đánh giá được kết cục ở tháng 6 (bỏ người mất dấu) — nhị thức chính xác so với "
                           "p0 = 30%"),
                 "tham_so": {"loai_dac_thu": "mot_nhanh", "outcome": "dap_ung", "p0": p["p0"],
                             "loc": "tai_kham_t6 == 1"}}]
    hs["dien_giai"] = {
        "bang": [_dong("Đáp ứng huyết áp tâm thu < 140 mmHg", "Tỷ lệ đáp ứng (không chệch trung vị; KTC mức 90%), %",
                       "mn_ty_le", "G6", "So với p0 = 30%: {mn_ket_luan_ngan}"),
                 _dong("Huyết áp tâm thu", "Hiệu trung bình (tháng 6 − lúc vào), mmHg", "ts_hieu_tb", "G6_MT1_ha_tt",
                       "Âm là huyết áp giảm; chỉ trên người đo được tháng 6"),
                 _dong("Độ nhạy: chỉ người đánh giá được kết cục", "Tỷ lệ đáp ứng (nhị thức; KTC mức 90%), %",
                       "mn_ty_le", "G6_DN_danh_gia_duoc",
                       "Bỏ người mất dấu thay vì tính là không đáp ứng — tỷ lệ cao hơn nếu quy ước ITT làm thấp đi")],
        "muc_2": ("Trong {mn_n} người tuyển theo thiết kế Simon, giai đoạn 1 có {mn_x1}/{mn_n1} người đáp ứng (vượt "
                  "ngưỡng dừng {mn_r1}) nên thử nghiệm tuyển tiếp giai đoạn 2. Tổng cộng {mn_x}/{mn_n} người đáp ứng "
                  "(tỷ lệ thô {mn_ty_le_tho}%); ước lượng không chệch trung vị của tỷ lệ đáp ứng là {mn_ty_le}% (KTC "
                  "90% {mn_ty_le_duoi}–{mn_ty_le_tren}%), kiểm định một phía theo thứ tự giai đoạn {mn_p}. "
                  "{mn_ket_luan}. Huyết áp tâm thu trung bình của người đo được tháng 6 thay đổi {ts_hieu_tb} mmHg (KTC"
                  " 95% {ts_hieu_tb_duoi} đến {ts_hieu_tb_tren}). Đây là tỷ lệ đáp ứng so với ngưỡng định trước, không "
                  "phải tác động nhân quả của chương trình: không có nhóm chứng nên xu hướng chung và hồi quy về trung "
                  "bình chưa được tách. Về ý nghĩa lâm sàng: khoảng {mn_ty_le}% số người chưa kiểm soát vào chương "
                  "trình đạt huyết áp tâm thu < 140 mmHg ở tháng 6, so với mức 30% mà nhóm nghiên cứu coi là không "
                  "đáng triển khai."),
        "muc_3": ("Chương trình của Jaffe và cộng sự (2013) ở Kaiser Permanente Bắc California nâng tỷ lệ kiểm soát "
                  "huyết áp từ 43,6% lên 80,4% trong 2001–2009 (PMID 23989679). Nghiên cứu đó mô tả tỷ lệ kiểm soát "
                  "của toàn bộ người tăng huyết áp trong một hệ thống y tế lớn theo năm, còn ở đây là tỷ lệ đáp ứng "
                  "sau 6 tháng ở người đang chưa kiểm soát, nên chỉ đối chiếu được chiều."),
        "muc_4": ("Điểm mạnh: ngưỡng p0 và quy tắc dừng định trước, suy luận đúng thiết kế hai giai đoạn (Koyama & "
                  "Chen 2008), đo chuẩn hoá. Hạn chế: không có nhóm chứng nên không tách được xu hướng chung và hồi "
                  "quy về trung bình; tuyển người có huyết áp lúc vào ≥ 140 mmHg làm hồi quy về trung bình rõ hơn; "
                  "quy ước tính mất dấu là không đáp ứng có thể đánh giá thấp tỷ lệ đáp ứng (xem độ nhạy chỉ trên "
                  "người đánh giá được); cỡ mẫu nhỏ nên KTC rộng; một cơ sở nên kết quả chỉ khái quát cho phòng khám "
                  "ngoại trú có cách tổ chức và quần thể người chưa kiểm soát tương tự."),
        "muc_5": ("Hàm ý cho thực hành: tỷ lệ đáp ứng vượt ngưỡng định trước là căn cứ để chuyển sang đánh giá có nhóm "
                  "chứng (chăm sóc thường quy) trước khi triển khai rộng, không phải bằng chứng tác động. Hướng tiếp: "
                  "thử nghiệm ngẫu nhiên theo cụm phòng khám hoặc chuỗi thời gian ngắt quãng khi có dữ liệu thường "
                  "quy.")}
    tl = dict(hs["tra_loi_G7"])
    for k in (r"khong chay gan da tri", r"dien giai xet ky vong dinh truoc"):
        tl.pop(k, None)
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {mn_n} người chưa kiểm soát, {mn_x} người đáp ứng; ước lượng không "
                                            "chệch trung vị của tỷ lệ đáp ứng {mn_ty_le}% (KTC 90% {mn_ty_le_duoi}–"
                                            "{mn_ty_le_tren}%), kiểm định một phía so với p0 = 30% {mn_p}."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp chưa kiểm soát điều trị ngoại trú, tỷ lệ đáp ứng "
                                            "huyết áp tâm thu sau 6 tháng chương trình chuẩn hoá là {mn_ty_le}%; "
                                            "{mn_ket_luan_ngan}. Thiết kế một nhánh nên đây chưa phải tác động nhân "
                                            "quả."),
        r"khong chua ket cuc phu": ("Huyết áp tâm thu (kết cục phụ) được phân tích bằng t ghép cặp tháng 6 so với lúc "
                                    "vào trên người đo được (SAP §2)"),
        r"khong chay gan da tri": ("Không gán đa trị — mất dấu tính là không đáp ứng theo định nghĩa kết cục (khớp "
                                   "SAP §6)"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu ở đoạn so sánh với chương trình Kaiser Permanente (Jaffe "
                                              "2013, PMID 23989679)"),
        r"mesh terms": "Hypertension; Quality Improvement; Clinical Trials, Phase II as Topic; Blood Pressure",
        r"dien giai xet ky vong dinh truoc": (
            "Kết quả so với giả thuyết định trước: {mn_ket_luan}; ước lượng không chệch trung vị {mn_ty_le}% (KTC 90% "
            "{mn_ty_le_duoi}–{mn_ty_le_tren}%). KTC rộng phản ánh cỡ mẫu {mn_n} người; chỉ có một kết cục chính nên "
            "kết luận chính không chịu vấn đề so sánh bội. Độ lớn có thể bị phóng đại bởi hồi quy về trung bình và xu "
            "hướng chung (xem Hạn chế)")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tỷ lệ đáp ứng huyết áp sau 6 tháng chương trình chuẩn hoá: thử nghiệm một nhánh hai giai đoạn",
        "thiet_ke": "Thử nghiệm một nhánh hai giai đoạn Simon (tiến cứu, một cơ sở)",
        "ly_do": ("Suy luận đúng thiết kế hai giai đoạn theo SAP đã khoá; tỷ lệ đáp ứng {mn_ty_le}% (KTC 90% "
                  "{mn_ty_le_duoi}–{mn_ty_le_tren}%). Cần bàn rõ hơn giới hạn không nhóm chứng và hồi quy về trung "
                  "bình."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — mất dấu", "Báo số người mất dấu theo từng giai đoạn và đặc điểm lúc vào của họ"),
                      ("Kết quả — luồng người", "Thêm sơ đồ luồng theo giai đoạn 1 và giai đoạn 2")],
        "cau_hoi": ["Ngưỡng p0 = 30% dựa trên căn cứ nào và chốt trước khi tuyển chưa?",
                    "Có sự kiện nào trong 6 tháng (đổi hướng dẫn, đổi thuốc) có thể giải thích tỷ lệ đáp ứng không?"],
        "checklist": "TREND (nghiên cứu can thiệp không ngẫu nhiên)", "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": "mục 16 (số phân tích theo giai đoạn, người mất dấu), mục 20 (diễn giải theo nguồn sai "
                           "lệch)"}
    # 08/12/2026 (khoá hệ G8): kịch bản kế thừa tham số của trước–sau, nơi PI khai `interventional: False` (chương trình
    # do phòng khám triển khai). Một nhánh thì NGHIÊN CỨU phân bổ tiến cứu người tham gia vào can thiệp ⇒ là thử nghiệm
    # theo ICMJE («with or without concurrent comparison or control groups») — PI khai đúng là True; để lời khai kế thừa
    # thì G8-AUTO-07 báo mâu thuẫn (đúng luật). Sửa FIXTURE cho hợp lệ, không nới luật chấm.
    hs["tham_so_G8"] = {**{k: v for k, v in hs["tham_so_G8"].items() if k != "interventional"},
                        "primary_outcome": "Đáp ứng huyết áp tâm thu sau 6 tháng (dap_ung)",
                        "interventional": True}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": "Không có nhóm chứng (xu hướng chung, sự kiện đồng thời); hồi quy về trung bình; mất dấu",
        "bias_controls": ("Ngưỡng p0 và quy tắc dừng định trước; đo chuẩn hoá trung bình 2 lần, cùng quy trình hai lần "
                          "đo; mất dấu tính là không đáp ứng; mô tả người mất dấu"),
        "timeline": "18 tháng: chuẩn bị và đạo đức 3 tháng; tuyển tối đa 6 tháng; đo tháng 6 đến tháng 12; phân tích và"
                    " viết 6 tháng",
        "literature_review": ("Chương trình Kaiser Permanente (Jaffe 2013, PMID 23989679) nâng tỷ lệ kiểm soát từ "
                              "43,6% lên 80,4%; chưa có thử nghiệm ở người chưa kiểm soát tại Việt Nam"),
        "summary": ("Bối cảnh: tỷ lệ kiểm soát huyết áp ở người tăng huyết áp ngoại trú còn thấp. Mục tiêu: ước lượng "
                    "tỷ lệ đáp ứng huyết áp tâm thu sau 6 tháng chương trình chuẩn hoá và kiểm định tỷ lệ đó có vượt "
                    "30% không. Phương pháp: thử nghiệm một nhánh hai giai đoạn Simon 5/15 → 18/46; suy luận theo thứ "
                    "tự giai đoạn (Koyama & Chen 2008)."),
        "safety_plan": ("Biến cố bất lợi nghiêm trọng trong 6 tháng (nhập viện, ngất, té ngã có chấn thương) và hạ "
                        "huyết áp có triệu chứng ghi vào sổ biến cố của nghiên cứu — tách khỏi bộ dữ liệu phân tích —, "
                        "báo cáo Hội đồng Đạo đức theo quy trình đơn vị; huyết áp ≥ 180/110 mmHg chuyển ngay bác sĩ "
                        "điều trị; dừng tuyển sau giai đoạn 1 nếu ≤ 5/15 người đáp ứng"),
        "limitations": "Một cơ sở; không có nhóm chứng; cỡ mẫu nhỏ; mất dấu tính là không đáp ứng"}
    return hs


# ══ CHUỖI CA tuyển liên tiếp (08/12/2026 — việc 3 của bản đối chiếu yêu cầu hoàn thiện 07/12) ══════════════════════
#: Cỡ mẫu theo ĐỘ CHÍNH XÁC (bộ tính `co_mau_bien_the.tinh("case_series")` — Rothman & Greenland 2018, PMID 29912015;
#: KTC score Wilson — Newcombe 1998, PMID 9595616): tỷ lệ giả định p = 0,5 (cỡ mẫu lớn nhất khi chưa có ước tính tại cơ
#: sở — cùng quy ước kịch bản cắt ngang gốc), nửa độ rộng ±10 điểm % ⇒ 93 ca có kết cục; bù 10% không tái khám tuần 12
#: ⇒ tuyển 104 ca. p = 0,5 cũng là tham số sinh dữ liệu mô phỏng (bộ sinh cắt ngang của `gia_lap_tron_vong`).
CHUOI_CA = {"p": 0.5, "d": 0.1, "n": 93, "mat_theo_doi": 0.1, "n_tuyen": 104}


def _chuoi_ca(cn: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """CHUỖI CA tuyển liên tiếp (08/12/2026 — bác sĩ: «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung
    thực…», việc 3: biến thể case_series phải có kịch bản trọn vòng G0 → G10 trên CI).

    Kế thừa cắt ngang người tăng huyết áp điều trị ngoại trú (cùng mã đề tài + chủ đề «tỷ lệ kiểm soát huyết áp» ⇒ đọc
    thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`); khác từ G1: tuyển liên tiếp và đầy đủ mọi người MỚI
    chẩn đoán tăng huyết áp khởi trị thuốc hạ áp tại phòng khám, đánh giá kết cục ở lần tái khám tuần 12. Không có nhóm
    so sánh, không kiểm định giả thuyết: kết cục chính là tỷ lệ kiểm soát huyết áp kèm KTC 95% Wilson (G6 «ty_le»). Khối
    `gate_params.G1.bien_the_thiet_ke` mã «case_series» ⇒ G3 theo bộ tính độ chính xác (thay công thức của mã chuỗi cắt
    ngang). Chuẩn báo cáo: phần áp dụng của STROBE (sổ biến thể không có chuẩn riêng); đánh giá phương pháp theo bảng
    kiểm JBI cho chuỗi ca (Munn 2020, PMID 33038125). Mọi số liệu là MÔ PHỎNG."""
    p = CHUOI_CA
    ten = ("Tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị ở người tăng huyết áp mới chẩn đoán điều trị ngoại trú: "
           "chuỗi ca")
    kb = _sao(cn, id_test="cross_sectional_chuoi_ca", goc="cat_ngang_mo_ta", nen_g0_tu="cat_ngang_mo_ta",
              mo_ta="Chuỗi ca tuyển liên tiếp — tỷ lệ kiểm soát huyết áp tuần 12, cỡ mẫu theo độ chính xác (Wilson)",
              tieu_de=ten)
    kb["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("ngay_kham", "text", "Ngày tái khám tuần 12 (đánh giá kết cục)", "", "date_dmy", "", ""),
            ("tuoi", "text", "Tuổi lúc chẩn đoán (năm)", "", "integer", "18", "110"),
            ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
            ("so_thuoc", "text", "Số thuốc hạ áp khởi trị", "", "integer", "1", "3"),
            ("ha_tt_vao", "text", "Huyết áp tâm thu lúc chẩn đoán, trung bình 2 lần đo (mmHg)", "", "integer", "140",
             "220"),
            ("ha_tt_tb", "text", "Huyết áp tâm thu tuần 12, trung bình 2 lần đo (mmHg)", "", "integer", "60", "260"),
            ("kiem_soat_ha", "radio", "Đạt kiểm soát huyết áp ở tuần 12 (< 140/90 mmHg)", "0, Không | 1, Có", "", "",
             ""),
            ("kiem_soat_ha_130", "calc", "Đạt đích huyết áp tâm thu < 130 mmHg ở tuần 12 (máy tự tính)",
             "if([ha_tt_tb] < 130, 1, 0)", "", "", ""),
            ("thuoc_khac", "text", "Thuốc khác đang dùng, ghi rõ", "", "", "", "")],
        "ma_tran": [
            ("1", "tỷ lệ kiểm soát huyết áp ở tuần 12", "ket_cuc_chinh", "kiem_soat_ha", "nhi_phan", "C1",
             "Đo huyết áp chuẩn hoá ở lần tái khám tuần 12 (máy đã hiệu chuẩn, ngồi nghỉ 5 phút, trung bình 2 lần đo); "
             "kiểm soát khi < 140/90 mmHg", "SAP §4 tỷ lệ + KTC 95% Wilson"),
            ("1", "tỷ lệ kiểm soát huyết áp ở tuần 12", "dinh_nghia_thay_the", "kiem_soat_ha_130", "nhi_phan", "C2",
             "Đích huyết áp tâm thu < 130 mmHg theo hướng dẫn ACC/AHA 2017 (Whelton 2018, PMID 29133356)",
             "SAP §9 định nghĩa thay thế"),
            ("1", "tuổi", "mo_ta", "tuoi", "lien_tuc", "A1", "phiếu lúc chẩn đoán", "SAP §3 mô tả"),
            ("1", "giới", "mo_ta", "gioi", "nhi_phan", "A2", "phiếu lúc chẩn đoán", "SAP §3 mô tả"),
            ("1", "số thuốc hạ áp khởi trị", "mo_ta", "so_thuoc", "dem", "B1", "đơn thuốc khởi trị", "SAP §3 mô tả"),
            ("1", "huyết áp tâm thu lúc chẩn đoán", "mo_ta", "ha_tt_vao", "lien_tuc", "B2",
             "Đo chuẩn hoá lúc chẩn đoán: cùng máy, cùng quy trình với lần đo tuần 12", "SAP §3 mô tả")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    ket_cuc = "Tỷ lệ người bệnh đạt kiểm soát huyết áp ở tuần 12"
    do_kc = "Huyết áp phòng khám trung bình 2 lần đo < 140/90 mmHg ở lần tái khám tuần 12"
    moc = "Tuần 12 sau khởi trị (lần tái khám thường quy, cho phép ± 2 tuần)"
    quan_the = ("Người trưởng thành ≥ 18 tuổi mới chẩn đoán tăng huyết áp khởi trị thuốc hạ áp tại phòng khám ngoại "
                "trú")
    g0.update({
        "population": quan_the,
        "intervention": ("Không áp dụng — chuỗi ca mô tả; khởi trị thuốc hạ áp theo thực hành thường quy là yếu tố "
                         "định nghĩa ca, không phải can thiệp nghiên cứu"),
        "comparison": "Không áp dụng — chuỗi ca không có nhóm so sánh",
        "outcomes": ["Tỷ lệ kiểm soát huyết áp (< 140/90 mmHg) ở tuần 12 sau khởi trị",
                     "Đặc điểm lúc chẩn đoán và phác đồ khởi trị"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "expected_direction": "Không áp dụng — ước lượng tỷ lệ kèm khoảng tin cậy 95% Wilson",
        "descriptive_justification": vi("Mục tiêu là mô tả tỷ lệ kiểm soát huyết áp sau 12 tuần ở một chuỗi ca người "
                                        "mới khởi trị để làm nền cho cải tiến chất lượng; không có nhóm so sánh nên "
                                        "không kiểm định giả thuyết"),
        "finer_feasible": vi(f"Đạt — tuyển liên tiếp {p['n_tuyen']} ca người mới chẩn đoán khởi trị trong giai đoạn "
                             "tuyển 6 tháng tại phòng khám ngoại trú"),
        "finer_novel": vi("Đạt — chưa có số liệu tỷ lệ kiểm soát sau khởi trị ở người mới chẩn đoán tại phòng khám "
                          "ngoại trú Việt Nam (theo nền bằng chứng G0)"),
        "novelty_justification": vi("Chưa có số liệu tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị cho người mới chẩn "
                                    "đoán tại phòng khám ngoại trú này"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; chuỗi ca "
                                          "tiến cứu tại một cơ sở")})
    g1.update({
        "design_rationale": vi("Câu hỏi mô tả (G0 descriptive) về kết cục sau khởi trị ở người mới chẩn đoán — chuỗi "
                               "ca tuyển liên tiếp, đánh giá một lần ở tuần 12; không có nhóm so sánh nên chỉ mô tả tỷ "
                               "lệ, không ước lượng tác động của điều trị"),
        "objectives": ["Mô tả tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị ở người tăng huyết áp mới chẩn đoán điều "
                       "trị ngoại trú"],
        "research_question": ("Ở người tăng huyết áp mới chẩn đoán khởi trị tại phòng khám ngoại trú, tỷ lệ đạt kiểm "
                              "soát huyết áp sau 12 tuần là bao nhiêu?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "nhị phân"},
        "secondary_outcomes": ["Đặc điểm lúc chẩn đoán và phác đồ khởi trị"],
        "population": quan_the,
        "inclusion_criteria": ["Tuổi ≥ 18",
                               "Mới chẩn đoán tăng huyết áp (ICD-10 I10) và khởi trị thuốc hạ áp lần đầu tại phòng "
                               "khám trong giai đoạn tuyển"],
        "exclusion_criteria": ["Đang mang thai (theo khai báo của người bệnh)",
                               "Tăng huyết áp thứ phát đã được chẩn đoán (theo kết luận chuyên khoa người bệnh "
                               "xuất trình khi khám tuyển)",
                               "Không đồng ý tham gia"],
        "study_period": "2027-03 đến 2027-12",
        "intervention_or_exposure": ("Không có can thiệp nghiên cứu — mọi ca khởi trị thuốc hạ áp theo thực hành "
                                     "thường quy (yếu tố định nghĩa ca)"),
        "recruitment_strategy": ("Tuyển liên tiếp và đầy đủ mọi người mới chẩn đoán và khởi trị trong giai đoạn tuyển; "
                                 "sổ khởi trị của phòng khám làm khung, ghi cả người từ chối và lý do"),
        "follow_up_schedule": "Một lần đánh giá kết cục ở lần tái khám thường quy tuần 12 sau khởi trị (± 2 tuần)",
        "estimand": {"population": quan_the,
                     "treatment_condition": "Khởi trị thuốc hạ áp theo thực hành thường quy (yếu tố định nghĩa ca)",
                     "variable": "Đạt kiểm soát huyết áp (< 140/90 mmHg) ở tuần 12 sau khởi trị",
                     "intercurrent_events_strategy": ("Ca không đánh giá được ở tuần 12 (mất theo dõi, chuyển cơ sở): "
                                                      "báo số ca và lý do; dữ liệu thiếu xử lý theo SAP §6, đối chiếu "
                                                      "phân tích ca đầy đủ"),
                     "population_summary_measure": "Tỷ lệ kèm khoảng tin cậy 95% Wilson"},
        "background_problem": vi("Kiểm soát huyết áp sau khởi trị ở người mới chẩn đoán chưa được đo định kỳ tại phòng "
                                 "khám"),
        "knowledge_gap": vi("Thiếu số liệu tỷ lệ kiểm soát sau khởi trị ở người mới chẩn đoán tại cơ sở này"),
        "study_schema_timeline": ("Chẩn đoán tăng huyết áp và khởi trị (tuyển liên tiếp) → ghi đặc điểm lúc chẩn đoán "
                                  "→ tái khám tuần 12: đo huyết áp chuẩn hoá → kết cục"),
        # 08/12/2026 (lượt trọn vòng 5): tiêu chí loại «… ghi trong hồ sơ bệnh án» khớp điều kiện dữ liệu thường quy
        # của K17 ⇒ RECORD áp, mà dòng cũ «ghi … từ hồ sơ khám» làm đề tài thành HỖN HỢP (thu mới + hồ sơ) — bộ sinh đề
        # cương khi đó viết MỌI nguồn số liệu là «không thu thập cho câu hỏi nghiên cứu» (sai với lần đo tuần 12).
        # Chuỗi ca mẫu là TIẾN CỨU hoàn toàn: nghiên cứu viên ghi phiếu ngay tại lần khám chẩn đoán; tiêu chí loại xác
        # định khi khám tuyển. Đề tài hỗn hợp thật khai phần dữ liệu có sẵn và PI quyết RECORD (skill_standards).
        "data_collection_method": ("Nghiên cứu viên ghi đặc điểm lúc chẩn đoán và đơn thuốc khởi trị vào phiếu thu "
                                   "thập ngay tại lần khám chẩn đoán; đo huyết áp chuẩn hoá 2 lần ở lần tái khám tuần "
                                   "12, ghi vào phiếu thu thập"),
        "bias_controls": [
            {"sai_lech": "Sai lệch chọn khi tuyển (bỏ sót ca hoặc chọn ca có tiên lượng tốt)",
             "bien_phap": ("Tuyển liên tiếp và đầy đủ theo sổ khởi trị của phòng khám; ghi số người từ chối và lý do; "
                           "so đặc điểm người từ chối với người tham gia"),
             "chieu": ("Bỏ sót người khởi trị ở ngày đông khám (thường nặng hơn) làm tỷ lệ kiểm soát được ước lượng "
                       "cao hơn thực tế")},
            {"sai_lech": "Sai lệch do mất theo dõi trước tuần 12",
             "bien_phap": ("Gọi nhắc trước hẹn tuần 12; báo số ca mất theo dõi, lý do và đặc điểm lúc chẩn đoán của "
                           "họ; kết cục thiếu không gán giá trị, phân tích chính là ca đầy đủ theo SAP §6"),
             "chieu": ("Người bỏ tái khám thường kiểm soát kém hơn nên tỷ lệ trên ca có kết cục có thể được ước lượng "
                       "cao hơn thực tế")},
            {"sai_lech": "Sai lệch đo lường huyết áp (hiệu ứng áo choàng trắng)",
             "bien_phap": "Đo chuẩn hoá bằng máy đã hiệu chuẩn, ngồi nghỉ 5 phút, đo 2 lần, cùng quy trình hai lần đo",
             "chieu": ("Huyết áp đo tại phòng khám cao hơn huyết áp thường ngày nên tỷ lệ kiểm soát có thể được ước "
                       "lượng thấp hơn thực tế")}],
        "sampling_design": ["khac:tuyển liên tiếp và đầy đủ (chuỗi ca)"],
        "bien_the_thiet_ke": {
            "ma": "case_series",
            "ly_do": ("Câu hỏi G0 mô tả kết cục sau khởi trị ở một nhóm người cùng định nghĩa ca (mới chẩn đoán, khởi "
                      "trị tại phòng khám), không có nhóm so sánh — chuỗi ca tuyển liên tiếp là thiết kế đúng; cỡ mẫu "
                      "theo độ chính xác của tỷ lệ, không theo lực"),
            "dinh_nghia_ca": ("Người ≥ 18 tuổi mới chẩn đoán tăng huyết áp (ICD-10 I10; huyết áp phòng khám "
                              "≥ 140/90 mmHg ở ít nhất hai lần khám) và khởi trị thuốc hạ áp lần đầu tại phòng khám"),
            "tuyen_lien_tiep": ("Tuyển liên tiếp và đầy đủ mọi ca thoả định nghĩa trong giai đoạn tuyển 6 tháng "
                                "(03/2027–08/2027) theo sổ khởi trị; không chọn lọc; ghi người từ chối và lý do"),
            "thong_tin_ca": ("Mỗi ca ghi tuổi, giới, huyết áp tâm thu lúc chẩn đoán, số thuốc hạ áp khởi trị và thuốc "
                             "khác đang dùng"),
            "theo_doi": ("Kết cục là kiểm soát huyết áp (< 140/90 mmHg, trung bình 2 lần đo chuẩn hoá) ở lần tái khám "
                         "thường quy tuần 12 sau khởi trị (± 2 tuần); ca không tái khám được báo là mất theo dõi kèm "
                         "lý do"),
            "co_mau": {
                "phuong_phap": ("Cỡ mẫu theo độ chính xác (Rothman & Greenland 2018): nửa độ rộng KTC 95% score Wilson "
                                "của tỷ lệ kiểm soát"),
                "nguon": ("PMID 29912015 (Rothman & Greenland 2018); KTC Wilson — PMID 9595616 (Newcombe 1998); tỷ lệ "
                          "giả định p = 0,5 cho cỡ mẫu lớn nhất khi chưa có ước tính tại cơ sở; nửa độ rộng ±10 điểm % "
                          "do chủ nhiệm ấn định"),
                "ket_qua": (f"{p['n']} ca có kết cục ở tuần 12: nửa độ rộng KTC 95% Wilson ±9,96% quanh tỷ lệ giả định "
                            f"50%; bù {int(p['mat_theo_doi'] * 100)}% mất theo dõi ⇒ tuyển {p['n_tuyen']} ca"),
                "tham_so": {"ty_le_ky_vong": p["p"], "nua_do_rong": p["d"], "alpha": 0.05}}}})
    g3.update({"prevalence": p["p"], "precision": p["d"], "dropout": p["mat_theo_doi"],
               "prevalence_source": ("Giả định p = 0,5 cho cỡ mẫu lớn nhất khi chưa có ước tính tỷ lệ kiểm soát sau "
                                     "khởi trị tại cơ sở"),
               "dropout_source": "Giả định 10% không tái khám tuần 12 — chưa có số liệu tại cơ sở",
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính chuỗi ca — độ chính xác, KTC Wilson)",
               "confirmed_n_method": vi(f"{p['n_tuyen']} ca: {p['n']} ca có kết cục theo bộ tính chuỗi ca (Rothman & "
                                        "Greenland 2018, KTC Wilson — khai ở gate_params.G1.bien_the_thiet_ke.co_mau), "
                                        f"bù {int(p['mat_theo_doi'] * 100)}% mất theo dõi")})
    kb["ho_so_tron_vong"] = _ho_so_chuoi_ca(kb["ho_so_tron_vong"])
    return kb


def _ho_so_chuoi_ca(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của chuỗi ca — sao từ hồ sơ cắt ngang mô tả, ghi đè phần nói về thiết kế."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "Tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị: chuỗi ca"}
    tl4 = dict(hs["tra_loi_G4"])
    tl4["ket cuc an toan"] = ("Không áp dụng — chuỗi ca mô tả, điều trị theo thực hành thường quy, không có can thiệp "
                              "nghiên cứu")
    hs["tra_loi_G4"] = list(tl4.items())
    # phân tích chính ĐÃ là ca đầy đủ (SAP §6 của biến thể): độ nhạy «Complete case vs MI» của khuôn cắt ngang chỉ
    # lặp lại nó
    hs["g6"] = [a for a in hs["g6"] if a["id"] != "DN_ca_day_du"]
    dg = hs["dien_giai"]
    dg["bang"][0] = {**dg["bang"][0], "ket_cuc": "Kiểm soát huyết áp (< 140/90 mmHg) ở tuần 12",
                     "y_nghia": "Tỷ lệ người mới khởi trị đạt đích sau 12 tuần"}
    dg["muc_2"] = ("Trong chuỗi {n_ty_le} ca mới chẩn đoán khởi trị có kết cục ở tuần 12, {so_su_kien} ca đạt kiểm "
                   "soát huyết áp: tỷ lệ {ty_le}% (KTC 95% Wilson {ty_le_duoi}–{ty_le_tren}%). Đây là ước lượng mô tả "
                   "của chuỗi ca, không có nhóm so sánh và không kiểm định giả thuyết nên không có giá trị p, cũng "
                   "không phải tác động của điều trị. Về ý nghĩa lâm sàng: cứ 100 người mới khởi trị thì khoảng "
                   "{ty_le} người đạt đích sau 12 tuần — số còn lại cần được rà soát điều trị ở lần tái khám này.")
    dg["muc_3"] = ("NCD-RisC ước tính năm 2019 tỷ lệ kiểm soát 23% (nữ) và 18% (nam) trong số người tăng huyết áp toàn "
                   "cầu (PMID 34450083). Mẫu số khác nhau: NCD-RisC tính trên mọi người tăng huyết áp kể cả chưa chẩn "
                   "đoán, chưa điều trị, còn chuỗi ca này chỉ gồm người mới chẩn đoán đã khởi trị, đánh giá ở tuần 12, "
                   "nên hai con số không so trực tiếp được.")
    dg["muc_4"] = ("Điểm mạnh: tuyển liên tiếp và đầy đủ theo sổ khởi trị, cỡ mẫu {n} ca theo bộ tính độ chính xác, "
                   "đo huyết áp chuẩn hoá cùng quy trình, phân tích theo SAP đã khoá. Hạn chế: không có nhóm so sánh "
                   "nên không tách được phần do điều trị với diễn tiến tự nhiên và hồi quy về trung bình; một mốc "
                   "đánh giá (tuần 12) nên không biết kiểm soát có duy trì; người bỏ tái khám thường kiểm soát kém "
                   "hơn nên tỷ lệ trên ca có kết cục có thể được ước lượng cao hơn thực tế; một cơ sở nên kết quả chỉ "
                   "khái quát cho phòng khám ngoại trú có cách khởi trị và quần thể tương tự.")
    dg["muc_5"] = ("Hàm ý cho thực hành: lần tái khám tuần 12 là điểm rà soát cho người chưa đạt đích (tăng liều, phối "
                   "hợp thuốc, tuân thủ). Hướng tiếp: theo dõi dọc tỷ lệ kiểm soát duy trì và nghiên cứu có nhóm so "
                   "sánh khi đánh giá một chương trình cải tiến.")
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong chuỗi {n_ty_le} ca mới chẩn đoán khởi trị, {so_su_kien} ca đạt kiểm "
                                            "soát huyết áp ở tuần 12: tỷ lệ {ty_le}% (KTC 95% Wilson {ty_le_duoi}–"
                                            "{ty_le_tren}%)."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người tăng huyết áp mới chẩn đoán khởi trị tại phòng khám ngoại trú, "
                                            "{ty_le}% đạt kiểm soát huyết áp sau 12 tuần; chuỗi ca không có nhóm so "
                                            "sánh nên đây là mô tả, không phải tác động của điều trị."),
        r"khong chua ket cuc phu": ("Đặc điểm lúc chẩn đoán và phác đồ khởi trị (số thuốc hạ áp khởi trị, huyết áp "
                                    "tâm thu lúc chẩn đoán) được mô tả ở Bảng 1 theo SAP §3"),
        r"khong chay gan da tri": ("Không gán đa trị: tỷ lệ tính trên ca có kết cục ở tuần 12 theo SAP §6; số ca mất "
                                   "theo dõi, lý do và đặc điểm lúc chẩn đoán của họ được báo cáo riêng"),
        r"mesh terms": "Hypertension; Antihypertensive Agents; Blood Pressure; Outpatients"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị ở người tăng huyết áp mới chẩn đoán: chuỗi ca",
        "thiet_ke": "Chuỗi ca tuyển liên tiếp (tiến cứu, một cơ sở)",
        "ly_do": ("Định nghĩa ca và tuyển liên tiếp rõ, cỡ mẫu theo độ chính xác, tỷ lệ {ty_le}% (KTC 95% Wilson "
                  "{ty_le_duoi}–{ty_le_tren}%) đúng như tệp kết quả. Cần bàn rõ hơn giới hạn không có nhóm so sánh."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — luồng ca", "Thêm sơ đồ luồng: số ca khởi trị, từ chối, mất theo dõi trước tuần 12")],
        "cau_hoi": ["Sổ khởi trị có ghi đủ mọi ca trong giai đoạn tuyển không, có ca nào bị bỏ sót?",
                    "Đích huyết áp < 140/90 mmHg có điều chỉnh cho người cao tuổi hoặc đái tháo đường không?"],
        "checklist": "STROBE (phần áp dụng cho chuỗi ca) và bảng kiểm JBI cho chuỗi ca",
        "checklist_dat": "20/22 mục STROBE (91%)",
        "checklist_thieu": "mục 13 (sơ đồ luồng ca), mục 12d (xử lý ca mất theo dõi)"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": "Sai lệch chọn khi tuyển; mất theo dõi trước tuần 12; sai số đo huyết áp; không có nhóm so sánh",
        "bias_controls": ("Tuyển liên tiếp và đầy đủ theo sổ khởi trị; gọi nhắc trước hẹn tuần 12; đo huyết áp chuẩn "
                          "hoá hai lần, lấy trung bình"),
        "timeline": ("15 tháng: chuẩn bị và đạo đức 3 tháng; tuyển 6 tháng; đánh giá tuần 12 tới tháng 9 của thu thập; "
                     "phân tích và viết 3 tháng"),
        "summary": ("Bối cảnh: kiểm soát huyết áp sau khởi trị ở người mới chẩn đoán chưa được đo tại phòng khám. Mục "
                    "tiêu: mô tả tỷ lệ kiểm soát huyết áp sau 12 tuần khởi trị. Phương pháp: chuỗi ca tuyển liên tiếp, "
                    "tỷ lệ và KTC 95% Wilson; cỡ mẫu theo độ chính xác."),
        "limitations": "Một cơ sở; không có nhóm so sánh; một mốc đánh giá (tuần 12); mất theo dõi"}
    return hs


# ══ BÁO CÁO CA LÂM SÀNG (16/12/2026 — loại 3/23 «Phạm vi mọi loại nghiên cứu», biến thể case_report) ══════════════════
#: Một người bệnh, bốn mốc theo dõi định trước (ngày tính từ lần khám đầu) — cùng lịch khai ở
#: `gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.thoi_diem` (bộ tính G3 `co_mau_bien_the._tinh_bao_cao_ca` kiểm, G6
#: `bien_the_thiet_ke.moc_thoi_gian_ca` đọc). Huyết áp tâm thu phòng khám (mmHg) và kali máu (mmol/L) ở từng mốc.
#: Mọi số liệu là MÔ PHỎNG.
BAO_CAO_CA = {"ngay": [0, 14, 90, 180], "ha_tt": [168, 158, 134, 128], "kali": [3.1, 3.6, 4.3, 4.4]}


def _bao_cao_ca(cn: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """BÁO CÁO CA LÂM SÀNG (16/12/2026 — bác sĩ: «Tất cả vấn đề được thực hiện từng phiên riêng rẽ để hoàn thiện hệ
    thống tốt nhất»; loại 3/23: biến thể case_report phải đi trọn G0 → G10 trên CI).

    Kế thừa cắt ngang người tăng huyết áp điều trị ngoại trú (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc,
    `nen_g0_tu`; tiêu đề riêng `tieu_de`); khác từ G1: MỘT người bệnh — tăng huyết áp kháng trị kèm hạ kali máu, chẩn
    đoán cường aldosteron nguyên phát tại phòng khám ngoại trú, điều trị spironolacton rồi cắt tuyến thượng thận trái
    nội soi. Dữ liệu G5 là MỘT dòng (số đo ở 4 mốc định trước); G6: diễn tiến huyết áp tâm thu (chỉ số chính)
    và kali máu (chỉ số phụ) theo dòng thời gian — bộ máy `mo_hinh_mo_ta_ca` (mô tả, không KTC, không kiểm định). Khối
    `gate_params.G1.bien_the_thiet_ke` mã «case_report» ⇒ chuẩn báo cáo CARE 2013 (Gagnier 2013, PMID 24228906) thay
    STROBE; chất lượng phương pháp theo Murad 2018 (PMID 29420178). Hướng dẫn tầm soát dẫn Funder 2016 (PMID
    26934393). Mọi số liệu là MÔ PHỎNG; ca là hư cấu."""
    p = BAO_CAO_CA
    ngay = p["ngay"]
    cot_ha = [f"ha_tt_n{d}" for d in ngay]
    cot_k = [f"kali_n{d}" for d in ngay]
    hang = {"record_id": "CA-001", "tuoi": 46, "gioi": 2, "so_thuoc_vao": 3, "so_thuoc_cuoi": 1, "dong_y_cong_bo": 1,
            **dict(zip(cot_ha, p["ha_tt"])), **dict(zip(cot_k, p["kali"]))}
    ten = ("Tăng huyết áp kháng trị do cường aldosteron nguyên phát phát hiện khi khám ngoại trú: báo cáo ca")
    kb = _sao(cn, id_test="cross_sectional_bao_cao_ca", goc="cat_ngang_mo_ta", nen_g0_tu="cat_ngang_mo_ta",
              mo_ta="Báo cáo ca — diễn tiến huyết áp tâm thu và kali máu qua 4 mốc theo dõi (CARE 2013)",
              tieu_de=ten, bien_the={"mo_ta_ca": {"hang": hang}})
    bo_bien = [("record_id", "text", "Mã ca (đã khử định danh)", "", "", "", ""),
               ("tuoi", "text", "Tuổi lúc khám đầu (năm)", "", "integer", "18", "110"),
               ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", ""),
               ("so_thuoc_vao", "text", "Số thuốc hạ áp đang dùng lúc khám đầu", "", "integer", "0", "6"),
               ("so_thuoc_cuoi", "text", "Số thuốc hạ áp ở mốc ngày 180", "", "integer", "0", "6"),
               ("dong_y_cong_bo", "radio", "Người bệnh đã ký đồng ý cho công bố ca (CARE 2013 mục 13)",
                "0, Không | 1, Có", "", "", "")]
    for d in ngay:
        bo_bien += [
            (f"ha_tt_n{d}", "text", f"Huyết áp tâm thu phòng khám ngày {d}, trung bình 2 lần đo (mmHg)", "", "integer",
             "80", "260"),
            (f"kali_n{d}", "text", f"Kali máu ngày {d} (mmol/L)", "", "number", "2", "7")]
    kn_ha, kn_k = "huyết áp tâm thu phòng khám", "kali máu"
    kb["bien_so"] = {
        "bo_bien": bo_bien,
        "ma_tran": [
            ("1", kn_ha, "ket_cuc_chinh", cot_ha[-1], "lien_tuc", "C1",
             f"Huyết áp tâm thu phòng khám ngày {ngay[-1]} (mốc cuối): máy đo tự động đã hiệu chuẩn, ngồi nghỉ 5 phút, "
             "trung bình 2 lần đo", f"SAP §4 diễn tiến — mốc ngày {ngay[-1]}"),
            # mốc sớm hơn: vai «lan_do» theo THỨ TỰ mốc, cùng mục tiêu · khái niệm · kiểu với kết cục chính
            # (`run_g6_auto.ap_mo_ta_ca` ghép cột mốc từ đây — G6 không đoán theo tên biến)
            *[("1", kn_ha, "lan_do", c, "lien_tuc", f"C1{chr(65 + i)}", f"Huyết áp tâm thu phòng khám ngày {d}",
               f"SAP §4 diễn tiến — mốc ngày {d}") for i, (c, d) in enumerate(zip(cot_ha[:-1], ngay[:-1]))],
            ("1", kn_k, "ket_cuc_phu", cot_k[-1], "lien_tuc", "C2", f"Kali máu ngày {ngay[-1]} (mốc cuối)",
             f"SAP §4 chỉ số phụ — mốc ngày {ngay[-1]}"),
            *[("1", kn_k, "lan_do", c, "lien_tuc", f"C2{chr(65 + i)}", f"Kali máu ngày {d}",
               f"SAP §4 chỉ số phụ — mốc ngày {d}") for i, (c, d) in enumerate(zip(cot_k[:-1], ngay[:-1]))],
            ("1", "tuổi", "mo_ta", "tuoi", "lien_tuc", "A1", "hồ sơ khám đầu", "Thông tin người bệnh (CARE 5a)"),
            ("1", "giới", "mo_ta", "gioi", "nhi_phan", "A2", "hồ sơ khám đầu", "Thông tin người bệnh (CARE 5a)"),
            ("1", "số thuốc hạ áp lúc khám đầu", "mo_ta", "so_thuoc_vao", "dem", "B1", "đơn thuốc lúc khám đầu",
             "Điều trị trước (CARE 5c)"),
            ("1", "số thuốc hạ áp ở mốc cuối", "mo_ta", "so_thuoc_cuoi", "dem", "B2", "đơn thuốc ngày 180",
             "Theo dõi và kết cục (CARE 10a)"),
            ("1", "đồng ý cho công bố", "mo_ta", "dong_y_cong_bo", "nhi_phan", "E1", "phiếu đồng ý công bố",
             "CARE 13")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    ket_cuc = "Huyết áp tâm thu phòng khám"
    do_kc = "Trung bình 2 lần đo huyết áp tâm thu phòng khám (mmHg) ở mỗi mốc theo dõi"
    moc = "Ngày " + ", ".join(str(d) for d in ngay[:-1]) + f" và {ngay[-1]} tính từ lần khám đầu"
    quan_the = ("Một người bệnh tăng huyết áp kháng trị kèm hạ kali máu khám tại phòng khám ngoại trú, chẩn đoán cường "
                "aldosteron nguyên phát")
    g0.update({
        "population": quan_the,
        "intervention": ("Không áp dụng — báo cáo ca mô tả; chẩn đoán và điều trị theo thực hành thường quy "
                         "(spironolacton, cắt tuyến thượng thận nội soi) được trình bày, không phải can thiệp "
                         "nghiên cứu"),
        "comparison": "Không áp dụng — báo cáo ca không có nhóm so sánh",
        "outcomes": [f"Diễn tiến huyết áp tâm thu phòng khám qua {len(ngay)} mốc theo dõi định trước",
                     "Diễn tiến kali máu qua cùng các mốc"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "expected_direction": "Không áp dụng — mô tả diễn tiến của một người bệnh, không kiểm định giả thuyết",
        "descriptive_justification": vi("Mục tiêu là trình bày một ca tăng huyết áp kháng trị do cường aldosteron "
                                        "nguyên phát phát hiện tại phòng khám ngoại trú để nhắc tầm soát; một người "
                                        "bệnh, không có nhóm so sánh nên không kiểm định giả thuyết"),
        "finer_feasible": vi("Đạt — hồ sơ ngoại trú và hồ sơ phẫu thuật của người bệnh có đủ số đo ở cả bốn mốc; "
                             "người bệnh đã đồng ý cho công bố"),
        "finer_novel": vi("Đạt — ca cường aldosteron nguyên phát phát hiện từ tăng huyết áp kháng trị tại phòng khám "
                          "ngoại trú ít được báo cáo trong nước (theo nền bằng chứng G0)"),
        "novelty_justification": vi("Chưa có báo cáo ca tại phòng khám ngoại trú này về tầm soát cường aldosteron "
                                    "nguyên phát ở người tăng huyết áp kháng trị kèm hạ kali máu"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; báo cáo "
                                          "ca hồi cứu một người bệnh không cần đăng ký thử nghiệm")})
    g1.update({
        "design_rationale": vi("Câu hỏi mô tả (G0 descriptive) về diễn tiến của MỘT người bệnh có biểu hiện đáng chú ý "
                               "— báo cáo ca theo CARE 2013; không có nhóm so sánh nên chỉ mô tả, không ước lượng tác "
                               "động của điều trị cho quần thể"),
        "objectives": ["Mô tả diễn tiến huyết áp tâm thu và kali máu của một người bệnh tăng huyết áp kháng trị do "
                       f"cường aldosteron nguyên phát từ lần khám đầu tới ngày {ngay[-1]} qua chẩn đoán và điều trị"],
        "research_question": ("Ở một người bệnh tăng huyết áp kháng trị kèm hạ kali máu phát hiện tại phòng khám ngoại "
                              "trú, huyết áp tâm thu và kali máu diễn tiến thế nào qua chẩn đoán và điều trị cường "
                              "aldosteron nguyên phát?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục"},
        "secondary_outcomes": ["Kali máu (mmol/L) ở cùng các mốc theo dõi"],
        "population": quan_the,
        "inclusion_criteria": ["Người bệnh của báo cáo ca: tăng huyết áp kháng trị kèm hạ kali máu, chẩn đoán cường "
                               "aldosteron nguyên phát và theo dõi tại phòng khám ngoại trú",
                               "Người bệnh đồng ý bằng văn bản cho công bố ca"],
        "exclusion_criteria": ["Không áp dụng — báo cáo một ca chọn theo lý do báo cáo, không có tiêu chuẩn loại trừ"],
        "study_period": "2027-03 đến 2027-06",
        "intervention_or_exposure": ("Không có can thiệp nghiên cứu — chẩn đoán và điều trị cường aldosteron "
                                     "nguyên phát "
                                     "theo thực hành thường quy được mô tả"),
        "comparator": "Không áp dụng — báo cáo ca không có nhóm so sánh",
        "recruitment_strategy": ("Không tuyển — người bệnh được chọn vì lý do báo cáo (cường aldosteron nguyên phát "
                                 "phát hiện từ tăng huyết áp kháng trị tại phòng khám ngoại trú); ký đồng ý cho công "
                                 "bố trước khi trích hồ sơ"),
        "follow_up_schedule": ("Bốn mốc theo dõi thường quy: ngày " + ", ".join(str(d) for d in ngay[:-1])
                               + f" và {ngay[-1]} tính từ lần khám đầu"),
        "estimand": {"population": "Một người bệnh của báo cáo ca",
                     "treatment_condition": ("Chẩn đoán và điều trị cường aldosteron nguyên phát theo thực hành "
                                             "thường quy"),
                     "variable": "Huyết áp tâm thu phòng khám ở từng mốc theo dõi",
                     "intercurrent_events_strategy": ("Mọi thay đổi thuốc trong theo dõi ghi trên dòng thời gian "
                                                      "(mô tả, không hiệu chỉnh); không có mốc thiếu"),
                     "population_summary_measure": ("Giá trị từng mốc, thay đổi tuyệt đối và tương đối so với ngày 0 "
                                                    "— mô tả một người bệnh, không suy rộng")},
        "background_problem": vi("Cường aldosteron nguyên phát là nguyên nhân tăng huyết áp thứ phát chữa được nhưng "
                                 "thường bị bỏ sót ở người tăng huyết áp kháng trị điều trị ngoại trú"),
        "knowledge_gap": vi("Thiếu báo cáo ca tại phòng khám ngoại trú trong nước minh hoạ đường tầm soát từ "
                            "tăng huyết "
                            "áp kháng trị kèm hạ kali máu"),
        "evidence_summary": ("Hướng dẫn của Hội Nội tiết Hoa Kỳ khuyến cáo tầm soát cường aldosteron nguyên phát ở "
                             "người tăng huyết áp kháng trị hoặc kèm hạ kali máu bằng tỷ số aldosteron/renin, xác định "
                             "bằng nghiệm pháp, rồi lấy máu tĩnh mạch thượng thận trước phẫu thuật (Funder 2016, PMID "
                             "26934393). Trong 1.616 người bệnh tăng huyết áp kháng trị khám ngoại trú, 182 người "
                             "(11,3%) có cường aldosteron nguyên phát và chỉ 45,6% trong số đó hạ kali máu (Douma "
                             "2008, PMID 18539224)"),
        "benefit_risk_rationale": ("Không có can thiệp nghiên cứu; nguy cơ duy nhất là lộ danh tính — khử định danh và "
                                   "đồng ý cho công bố bằng văn bản"),
        "intervention_dose_adherence": ("Không áp dụng — liều, thay đổi liều và tuân thủ của điều trị thường quy được "
                                        "mô tả trong phần trình bày ca"),
        "stopping_rescue_rules": "Không áp dụng — báo cáo ca hồi cứu, không có can thiệp nghiên cứu",
        "critical_to_quality": ("Số đo huyết áp lấy từ hồ sơ có quy trình đo chuẩn hoá (máy tự động đã hiệu chuẩn, "
                                "ngồi nghỉ 5 phút, trung bình 2 lần đo); kali máu từ phòng xét nghiệm của bệnh viện; "
                                "khử định danh trước khi trích"),
        "study_schema_timeline": ("Khám đầu (ngày 0): hạ kali máu, lấy máu tầm soát, ngừng lợi tiểu thiazid → ngày 14: "
                                  "chẩn đoán xác định, khởi trị spironolacton → lấy máu tĩnh mạch thượng thận → ngày "
                                  "60: cắt tuyến thượng thận trái nội soi → tái khám ngày 90 và 180"),
        "data_collection_method": ("Nghiên cứu viên trích hồ sơ bệnh án ngoại trú và hồ sơ phẫu thuật của người bệnh "
                                   "vào phiếu thu thập đã khử định danh (chỉ ghi số ngày tính từ lần khám đầu, không "
                                   "ghi ngày thật) sau khi người bệnh ký đồng ý cho công bố"),
        "bias_controls": [
            {"sai_lech": "Sai lệch chọn ca để báo cáo (chỉ báo ca có kết cục tốt)",
             "bien_phap": ("Nêu lý do báo cáo là đường tầm soát và chẩn đoán, không phải kết cục; trình bày cả biến cố "
                           "bất lợi và các mốc chưa đạt đích"),
             "chieu": "Phóng đại lợi ích của chẩn đoán và điều trị khi chỉ ca thành công được công bố"},
            {"sai_lech": "Sai lệch thông tin khi trích hồ sơ",
             "bien_phap": ("Lấy số đo từ hồ sơ có ngày và quy trình đo chuẩn hoá; hai người trích độc lập, đối chiếu "
                           "chênh lệch"),
             "chieu": "Không xác định — phụ thuộc mốc bị ghi sai"},
            {"sai_lech": "Nhiễu do thay đổi thuốc đồng thời (ngừng lợi tiểu thiazid, bù kali)",
             "bien_phap": ("Ghi đủ mọi thay đổi thuốc trên dòng thời gian; phân tích độ nhạy lấy mốc ngày 14 làm gốc "
                           "(sau khi ngừng thiazid và bù kali)"),
             "chieu": "Quy toàn bộ cải thiện huyết áp và kali máu cho điều trị đặc hiệu"}],
        "sampling_design": ["khac:một người bệnh chọn theo lý do báo cáo (báo cáo ca)"],
        "bien_the_thiet_ke": {
            "ma": "case_report",
            "ly_do": ("Câu hỏi G0 mô tả diễn tiến của một người bệnh có biểu hiện đáng chú ý tại phòng khám ngoại trú "
                      "— báo cáo ca theo CARE 2013 là thiết kế đúng; một người bệnh theo định nghĩa, không tính cỡ mẫu "
                      "theo lực hay độ chính xác"),
            "ly_do_bao_cao": vi("Ca này bổ sung cho y văn một đường tầm soát cường aldosteron nguyên phát bắt đầu ngay "
                                "tại phòng khám ngoại trú từ tăng huyết áp kháng trị kèm hạ kali máu do lợi tiểu; bối "
                                "cảnh: hướng dẫn khuyến cáo tầm soát ở nhóm người này bằng tỷ số aldosteron/renin "
                                "(Funder 2016, PMID 26934393) nhưng thực hành ngoại trú thường bỏ sót"),
            "thong_tin_nguoi_benh": ("Nữ, 46 tuổi, nhân viên văn phòng (đã khử định danh); lý do khám: đau đầu, mệt, "
                                     "chuột rút về đêm; triệu chứng chính là huyết áp không kiểm soát dù dùng ba "
                                     "thuốc"),
            "tien_su_benh_kem": ("Tiền sử tăng huyết áp 5 năm; gia đình không có người tăng huyết áp trẻ hay đột quỵ "
                                 "sớm; không hút thuốc, không uống rượu, tâm lý–xã hội ổn định; không bệnh kèm khác; "
                                 "điều trị trước: amlodipin 10 mg, losartan 100 mg và hydroclorothiazid 25 mg mỗi ngày "
                                 "trong 2 năm, huyết áp vẫn ≥ 160/100 mmHg"),
            "kham_lam_sang": ("Khám: huyết áp 168/102 mmHg (trung bình 2 lần đo), mạch 78 lần/phút, chỉ số khối cơ "
                              "thể 23 kg/m², không có dấu hiệu Cushing, không có tiếng thổi động mạch thận"),
            "dong_thoi_gian": ("Dòng thời gian trình bày bằng bảng và hình: ngày 0 khám đầu, lấy máu tầm soát, ngừng "
                               "hydroclorothiazid; ngày 14 chẩn đoán xác định, khởi trị spironolacton; ngày 40 lấy máu "
                               "tĩnh mạch thượng thận; ngày 60 phẫu thuật; ngày 90 và 180 tái khám"),
            "danh_gia_chan_doan": ("Xét nghiệm: kali máu 3,1 mmol/L, tỷ số aldosteron/renin tăng, nghiệm pháp truyền "
                                   "muối dương tính; chẩn đoán hình ảnh: cắt lớp vi tính thấy u tuyến thượng thận trái "
                                   "1,5 cm; lấy máu tĩnh mạch thượng thận xác định tiết một bên. Khó khăn: lợi tiểu "
                                   "thiazid và thuốc chẹn thụ thể angiotensin làm sai lệch tỷ số aldosteron/renin. "
                                   "Chẩn đoán phân biệt: tăng huyết áp kháng trị giả (không tuân thủ, đo sai), "
                                   "hẹp động "
                                   "mạch thận, hội chứng Cushing, u tuỷ thượng thận. Tiên lượng: tiết một bên, phẫu "
                                   "thuật được — tiên lượng tốt"),
            "can_thiep_dieu_tri": ("Điều trị nội khoa rồi phẫu thuật: ngày 0 ngừng hydroclorothiazid, bù kali clorid "
                                   "uống; ngày 14 khởi trị spironolacton liều 50 mg uống mỗi ngày, thời gian dùng 46 "
                                   "ngày tới khi phẫu thuật; ngày 60 cắt tuyến thượng thận trái nội soi rồi ngừng "
                                   "spironolacton; điều chỉnh sau mổ (lý do: huyết áp đạt đích): giảm liều amlodipin "
                                   "còn 5 mg, ngừng losartan"),
            "theo_doi_ket_cuc": ("Huyết áp tâm thu và kali máu ở bốn mốc tái khám (bảng dòng thời gian của ca); "
                                 "tuân thủ thuốc đánh giá bằng đếm viên mỗi lần tái khám, dung nạp tốt; "
                                 "biến cố bất lợi: đau tức vú khi dùng spironolacton, hết sau khi ngừng thuốc; "
                                 "không có "
                                 "biến chứng phẫu thuật"),
            "quan_diem_nguoi_benh": ("Quan điểm và trải nghiệm của người bệnh thu bằng một câu hỏi mở ở lần tái khám "
                                     "ngày 180, ghi nguyên văn vào hồ sơ"),
            "ke_hoach_ban_luan": ("Điểm mạnh và hạn chế của cách xử trí ca, đối chiếu y văn về tầm soát cường "
                                  "aldosteron nguyên phát, lập luận nhân quả giữa phẫu thuật và diễn tiến huyết áp "
                                  "(trình tự thời gian, loại trừ nguyên nhân khác), bài học chính cho phòng khám "
                                  "ngoại trú"),
            "dong_y_cong_bo": ("Người bệnh đã ký đồng ý bằng văn bản cho công bố ca và hình ảnh; khử định danh bằng "
                               "cách bỏ tên, mã hồ sơ, ngày thật và mọi chi tiết nhận diện"),
            "co_mau": {
                "phuong_phap": "Báo cáo ca (CARE 2013): một người bệnh theo định nghĩa thiết kế",
                "nguon": "PMID 24228906 (Gagnier 2013, CARE); PMID 28529185 (Riley 2017)",
                "ket_qua": (f"1 người bệnh, {len(ngay)} mốc theo dõi định trước (ngày "
                            + ", ".join(str(d) for d in ngay) + ")"),
                "tham_so": {"n": 1, "thoi_diem": list(ngay)}}}})
    for kk in ("prevalence", "precision", "prevalence_source"):
        g3.pop(kk, None)
    g3.update({"dropout": 0,
               "dropout_source": "Không áp dụng — một người bệnh, hồ sơ có đủ số đo ở mọi mốc định trước",
               "powered_for_outcome": ket_cuc, "confirmed_n": 1,
               "software": "run_g3_auto.py (bộ tính báo cáo ca — CARE 2013)",
               "confirmed_n_method": vi("1 người bệnh theo định nghĩa báo cáo ca (CARE 2013 — khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau); không bù bỏ cuộc")})
    kb["ho_so_tron_vong"] = _ho_so_bao_cao_ca(kb["ho_so_tron_vong"], cot_ha, cot_k, ngay)
    return kb


def _ho_so_bao_cao_ca(goc: Dict[str, Any], cot_ha: List[str], cot_k: List[str], ngay: List[int]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của báo cáo ca — sao từ hồ sơ cắt ngang mô tả, ghi đè phần nói về thiết kế, người
    bệnh và kết quả."""
    from gia_lap_kich_ban_them import _ky_g2, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    hs = copy.deepcopy(goc)
    hs["G2"] = {"protocol_version": "1.0", "icf_version": "1.0",
                "public_title": "Tăng huyết áp kháng trị do cường aldosteron nguyên phát: báo cáo ca",
                "health_condition": "Cường aldosteron nguyên phát (ICD-10 E26.0); tăng huyết áp thứ phát "
                                    "(ICD-10 I15.2)",
                "recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA", "registration_required": False}
    # phiếu đồng ý cho công bố (CARE 13) là ICF của báo cáo ca — không xin miễn
    hs["ky_G2"] = _ky_g2("RETROSPECTIVE_SECONDARY_DATA", "NOT_REQUIRED")
    goc_14 = "Lấy mốc ngày 14 làm gốc (sau khi ngừng lợi tiểu thiazid và bù kali)"
    hs["tra_loi_G4"] = _tra_loi_sap(
        ("Không áp dụng — báo cáo ca hồi cứu, không có can thiệp nghiên cứu; biến cố bất lợi của điều trị "
         "thường quy mô "
         "tả trong phần trình bày ca (CARE 10a)"),
        ("Không áp dụng — báo cáo ca một người bệnh không ước lượng hiệu ứng nhân quả bằng mô hình; lập luận nhân quả "
         "theo Murad 2018 ở phần bàn luận"),
        "Không có giả định phân phối — mô tả giá trị từng mốc, không kiểm định",
        "Không áp dụng — một người bệnh, không có nhóm nhỏ",
        goc_14)
    ts = {"loai_dac_thu": "mo_ta_ca", "cot_moc": list(cot_ha), "ngay_moc": [float(d) for d in ngay],
          "cot_phu": list(cot_k)}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": (f"Diễn tiến huyết áp tâm thu (chỉ số chính) và kali máu (chỉ số phụ) qua {len(ngay)} mốc "
                           "— mô tả một người bệnh"),
                 "tham_so": ts},
                {"id": "DN_moc_14", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": goc_14,
                 "mo_ta": "Độ nhạy: bỏ mốc ngày 0, lấy ngày 14 làm gốc — tách phần do ngừng thiazid và bù kali",
                 "tham_so": {**ts, "cot_moc": list(cot_ha[1:]), "ngay_moc": [float(d) for d in ngay[1:]],
                             "cot_phu": list(cot_k[1:])}}]
    hs["dien_giai"] = {
        "bang": [_dong("Huyết áp tâm thu phòng khám — ngày 180", "mmHg", "ca_cuoi:1", "G6",
                       "Đạt đích dưới 130 mmHg sau phẫu thuật"),
                 _dong("Huyết áp tâm thu — thay đổi so với ngày 0", "mmHg", "ca_thay_doi:1", "G6",
                       "Giảm rõ sau chẩn đoán và điều trị đặc hiệu, với ít thuốc hạ áp hơn"),
                 _dong("Kali máu — ngày 180", "mmol/L", "ca_cuoi:2", "G6", "Về giới hạn bình thường, không cần "
                                                                           "bù kali"),
                 _dong("Độ nhạy: thay đổi huyết áp tâm thu so với ngày 14", "mmHg", "ca_thay_doi:1", "G6_DN_moc_14",
                       "Phần lớn mức giảm xảy ra sau điều trị đặc hiệu, không chỉ do ngừng thiazid và bù kali")],
        "muc_2": ("Huyết áp tâm thu phòng khám giảm từ {ca1_dau} mmHg ở lần khám đầu xuống {ca1_cuoi} mmHg ở ngày 180 "
                  "(thay đổi {ca1_thay_doi} mmHg, {ca1_thay_doi_pt}%), qua {ca_so_moc} mốc theo dõi trong "
                  "{ca_theo_doi} "
                  "ngày; kali máu tăng từ {ca2_dau} lên {ca2_cuoi} mmol/L. Đây là mô tả một người bệnh, không "
                  "có nhóm so "
                  "sánh nên không có khoảng tin cậy hay giá trị p và không suy rộng cho quần thể. Về ý nghĩa lâm sàng: "
                  "người bệnh đạt đích huyết áp với một thuốc thay vì ba và hết hạ kali máu."),
        "muc_3": ("Hướng dẫn của Hội Nội tiết Hoa Kỳ khuyến cáo tầm soát cường aldosteron nguyên phát ở người tăng "
                  "huyết áp kháng trị hoặc kèm hạ kali máu và lấy máu tĩnh mạch thượng thận để chọn người được phẫu "
                  "thuật (Funder 2016, PMID 26934393); diễn tiến của ca này phù hợp với đường xử trí đó."),
        "muc_4": ("Điểm mạnh: số đo theo quy trình chuẩn hoá ở bốn mốc định trước, dòng thời gian ghi đủ mọi thay đổi "
                  "thuốc, chẩn đoán xác định có lấy máu tĩnh mạch thượng thận. Hạn chế: một người bệnh nên không suy "
                  "rộng; không có nhóm so sánh; nhiều thay đổi thuốc đồng thời (ngừng thiazid, bù kali, spironolacton "
                  "rồi phẫu thuật) nên không tách hẳn phần đóng góp của từng bước — phân tích độ nhạy lấy ngày 14 làm "
                  "gốc vẫn cho mức giảm rõ. Nguồn sai lệch: gây nhiễu do thay đổi thuốc đồng thời và hồi quy về "
                  "trung bình có thể phóng đại mức giảm quy cho phẫu thuật (ước lượng cao hơn thực). Lập luận nhân "
                  "quả: huyết áp giảm theo đúng trình tự sau phẫu thuật, "
                  "đã loại "
                  "trừ các nguyên nhân tăng huyết áp thứ phát khác."),
        "muc_5": ("Bài học chính: người tăng huyết áp kháng trị kèm hạ kali máu, nhất là hạ kali khi dùng lợi "
                  "tiểu, nên "
                  "được tầm soát cường aldosteron nguyên phát ngay tại phòng khám ngoại trú. Hướng tiếp: rà hồ sơ "
                  "người tăng huyết áp kháng trị của phòng khám để ước lượng tỷ lệ đã được tầm soát.")}
    hs["tra_loi_G7"] = [
        (r"khong dien truoc khi phan tich", ("Người bệnh nữ 46 tuổi đến khám vì triệu chứng đau đầu, mệt; khám thấy "
                                             "huyết áp {ca1_dau} mmHg dù dùng ba thuốc, kali máu {ca2_dau} mmol/L; "
                                             "chẩn đoán cường aldosteron nguyên phát, điều trị spironolacton rồi cắt "
                                             "tuyến thượng thận trái nội soi; kết cục ở ngày 180: huyết áp {ca1_cuoi} "
                                             "mmHg (thay đổi {ca1_thay_doi} mmHg), kali máu {ca2_cuoi} mmol/L.")),
        (r"^conclusions?$|2.3 cau tom tat", ("Bài học: tăng huyết áp kháng trị kèm hạ kali máu là gợi ý tầm soát cường "
                                             "aldosteron nguyên phát ngay tại phòng khám ngoại trú; ở ca này chẩn "
                                             "đoán và phẫu thuật đưa huyết áp tâm thu về {ca1_cuoi} mmHg với một "
                                             "thuốc.")),
        (r"khong chua ket cuc phu", ("Kali máu ở các mốc theo dõi báo cùng huyết áp ở bảng dòng thời gian của ca")),
        (r"giai thich sinh hoc", ("Aldosteron tiết tự chủ từ u tuyến thượng thận gây giữ natri, mất kali và tăng huyết "
                                  "áp; cắt bỏ nguồn tiết một bên chữa được nguyên nhân")),
        (r"phan tich so sanh khi co ket qua", ("Đối chiếu với hướng dẫn tầm soát của Hội Nội tiết Hoa Kỳ (PMID "
                                               "26934393)")),
        (r"mesh terms", "Hyperaldosteronism; Hypertension; Hypokalemia; Adrenalectomy"),
        *[x for x in hs["tra_loi_G7"] if x[0] not in (
            r"khong dien truoc khi phan tich", r"^conclusions?$|2.3 cau tom tat", r"khong chua ket cuc phu",
            r"giai thich sinh hoc", r"phan tich so sanh khi co ket qua", r"mesh terms")]]
    hs["tac_gia_G7"] = {
        **hs.get("tac_gia_G7", {}),
        "bien_the_bao_cao": {
            "quan_diem_thuc_te": ("Người bệnh chia sẻ đã nhiều năm uống ba loại thuốc mà huyết áp vẫn cao; sau mổ "
                                  "chỉ còn một thuốc, hết chuột rút về đêm và thấy bớt mệt"),
            "bai_hoc_chinh": ("Bài học chính: tăng huyết áp kháng trị kèm hạ kali máu, nhất là hạ kali khi dùng lợi "
                              "tiểu, là thông điệp để tầm soát cường aldosteron nguyên phát bằng tỷ số "
                              "aldosteron/renin ngay tại phòng khám ngoại trú")}}
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Tăng huyết áp kháng trị do cường aldosteron nguyên phát phát hiện khi khám ngoại trú: "
                   "báo cáo ca",
        "thiet_ke": "Báo cáo ca lâm sàng (hồi cứu, một người bệnh)",
        "ly_do": ("Lý do báo cáo rõ, dòng thời gian đủ mốc, huyết áp tâm thu giảm từ {ca1_dau} xuống {ca1_cuoi} mmHg. "
                  "Cần bàn rõ hơn giới hạn của nhiều thay đổi thuốc đồng thời."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Trình bày ca — chẩn đoán", "Ghi giá trị tỷ số aldosteron/renin và ngưỡng của phòng xét "
                                                   "nghiệm (CARE 8a)")],
        "cau_hoi": ["Tỷ số aldosteron/renin được lấy khi còn dùng losartan — đã hiệu chỉnh cách diễn giải chưa?",
                    "Có theo dõi kali máu sớm sau mổ để phát hiện tăng kali máu không?"],
        "checklist": "CARE 2013 (PMID 24228906)",
        "checklist_dat": "28/30 mục CARE (93%)",
        "checklist_thieu": "mục 8a (giá trị xét nghiệm cụ thể kèm ngưỡng), mục 10c (tác dụng ngoài dự kiến sau mổ)"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), bác sĩ phẫu thuật, người trích hồ sơ thứ hai",
        "bias_risks": "Sai lệch chọn ca để báo cáo; sai lệch thông tin khi trích hồ sơ; nhiều thay đổi thuốc đồng thời",
        "bias_controls": ("Trình bày cả biến cố bất lợi và mốc chưa đạt đích; hai người trích hồ sơ độc lập; "
                          "ghi đủ mọi "
                          "thay đổi thuốc trên dòng thời gian; phân tích độ nhạy lấy ngày 14 làm gốc"),
        "timeline": "4 tháng: đồng ý công bố và đạo đức 1 tháng; trích hồ sơ 1 tháng; viết và công bố 2 tháng",
        "summary": ("Bối cảnh: cường aldosteron nguyên phát thường bị bỏ sót ở người tăng huyết áp kháng trị "
                    "ngoại trú. "
                    "Mục tiêu: trình bày một ca phát hiện tại phòng khám ngoại trú. Phương pháp: báo cáo ca theo CARE "
                    "2013, diễn tiến huyết áp tâm thu và kali máu qua bốn mốc theo dõi."),
        "limitations": "Một người bệnh; không có nhóm so sánh; nhiều thay đổi thuốc đồng thời; hồi cứu từ hồ sơ",
        # 16/12/2026: tổng quan y văn của gói G10 phải nói về ĐÚNG chủ đề ca và chỉ dẫn nguồn bản thảo đã dẫn — trường
        # kế thừa từ cắt ngang mô tả dẫn NCD-RisC (PMID 34450083) chỉ có ở đề cương G10 ⇒ lượt quét A12 lúc lắp gói
        # ghi lại biên nhận SAU khi G9 khoá ⇒ manifest G9 vỡ ⇒ G10 bị chặn.
        "literature_review": ("Hướng dẫn của Hội Nội tiết Hoa Kỳ khuyến cáo tầm soát cường aldosteron nguyên phát ở "
                              "người tăng huyết áp kháng trị hoặc kèm hạ kali máu bằng tỷ số aldosteron/renin (Funder "
                              "2016, PMID 26934393); trong 1.616 người bệnh tăng huyết áp kháng trị khám ngoại trú, "
                              "182 người (11,3%) có cường aldosteron nguyên phát (Douma 2008, PMID 18539224)"),
        "theoretical_framework_not_applicable": ("Báo cáo ca lâm sàng mô tả một người bệnh — không dựa trên khung lý "
                                                 "thuyết; mục tiêu là trình bày diễn tiến và bài học lâm sàng"),
        "literature_consensus": ("Cường aldosteron nguyên phát không hiếm ở người tăng huyết áp kháng trị và nên được "
                                 "tầm soát ở nhóm này (Funder 2016, PMID 26934393)"),
        "literature_disagreements": ("Hạ kali máu không phải dấu hiệu bắt buộc: chỉ 45,6% người cường aldosteron "
                                     "nguyên phát trong một nhóm tăng huyết áp kháng trị có hạ kali máu (Douma 2008, "
                                     "PMID 18539224)"),
        "pilot": "Không áp dụng — báo cáo ca hồi cứu từ hồ sơ, không có công cụ thu thập cần thử trước",
        "safety_plan": ("Không có can thiệp nghiên cứu; điều trị theo thực hành thường quy; nguy cơ lộ danh tính được "
                        "kiểm soát bằng khử định danh và đồng ý công bố bằng văn bản")}
    return hs


#: 16/12/2026 — ĐỒNG THUẬN DELPHI (loại 4/23): hội đồng chuyên gia chấm 12 tiêu chí chuyển khám chuyên khoa tim mạch cho
#: người tăng huyết áp ngoại trú qua 3 vòng, thang 1–9. Bộ tính G3 (`co_mau_bien_the._tinh_delphi`): cần ≥ 23 người
#: phản hồi ở vòng cuối (Akins 2005, PMID 16321161), phản hồi vòng 1 kỳ vọng 80%, giữ lại 90% mỗi vòng sau ⇒ còn 64,8%
#: số mời ⇒ mời 36. Dữ liệu MÔ PHỎNG tất định: 30 người phản hồi vòng 1, 27 vòng 2, 25 vòng 3 (bỏ cuộc đơn điệu); mỗi
#: mục khai (tỷ lệ chấm 7–9, tỷ lệ chấm 1–3) theo vòng — ở vòng cuối 6 mục đạt đồng thuận đưa vào (ngưỡng 75%), 3 mục
#: đạt đồng thuận loại, 3 mục chưa đồng thuận; ngưỡng 80% (độ nhạy) ⇒ 5 mục đưa vào.
DELPHI = {
    "n_moi": 36, "phan_hoi": [30, 27, 25], "so_vong": 3, "nguong": 0.75, "n_toi_thieu": 23, "p_phan_hoi": 0.8,
    "ty_le_giu": 0.9,
    "muc": [
        ("Tăng huyết áp kháng trị: không đạt đích dù dùng đủ ba nhóm thuốc ở liều tối ưu, có lợi tiểu",
         [(0.80, 0.07), (0.85, 0.04), (0.92, 0.04)]),
        ("Nghi tăng huyết áp thứ phát: khởi phát trước 30 tuổi, hạ kali máu tự phát hoặc tăng huyết áp kịch phát",
         [(0.70, 0.10), (0.78, 0.07), (0.88, 0.04)]),
        ("Tăng huyết áp kèm suy tim mới phát hiện", [(0.67, 0.10), (0.74, 0.07), (0.80, 0.04)]),
        ("Tăng huyết áp kèm đau ngực nghi hội chứng vành", [(0.77, 0.07), (0.85, 0.04), (0.88, 0.04)]),
        ("Tăng huyết áp kèm rung nhĩ mới phát hiện", [(0.73, 0.10), (0.81, 0.07), (0.84, 0.04)]),
        ("Phì đại thất trái trên điện tâm đồ", [(0.50, 0.20), (0.56, 0.15), (0.60, 0.12)]),
        ("Bệnh thận mạn với mức lọc cầu thận ước tính 30–59 mL/phút/1,73 m²",
         [(0.30, 0.40), (0.26, 0.48), (0.20, 0.56)]),
        ("Phụ nữ tăng huyết áp đang có thai hoặc dự định có thai", [(0.60, 0.13), (0.70, 0.11), (0.76, 0.08)]),
        ("Không đạt đích huyết áp sau 3 tháng dùng hai thuốc", [(0.47, 0.23), (0.48, 0.22), (0.52, 0.20)]),
        ("Tăng huyết áp độ 1 mới phát hiện, chưa tổn thương cơ quan đích",
         [(0.10, 0.63), (0.07, 0.74), (0.04, 0.84)]),
        ("Đã đạt đích huyết áp ổn định với một thuốc", [(0.13, 0.70), (0.11, 0.78), (0.08, 0.88)]),
        ("Người cao tuổi tăng huyết áp tâm thu đơn độc đã đạt đích", [(0.07, 0.77), (0.04, 0.85), (0.04, 0.92)])]}


def _hang_delphi() -> List[Dict[str, Any]]:
    """Dữ liệu G5 MÔ PHỎNG tất định của nghiên cứu Delphi: mỗi dòng một thành viên đã phản hồi vòng 1; với mỗi mục ở
    mỗi vòng, `a` = làm tròn (tỷ lệ 7–9 × số phản hồi) người chấm 7–9, `b` người chấm 1–3, còn lại chấm 4–6, rồi xoay
    vòng theo mục × vòng để điểm không dồn vào cùng người. Người thứ i phản hồi vòng r khi i < số phản hồi vòng r ⇒ bỏ
    cuộc đơn điệu; cột `vong_cuoi` là vòng cuối cùng người đó phản hồi (logic nhánh của các cột vòng sau)."""
    p = DELPHI
    n, ph = p["phan_hoi"][0], p["phan_hoi"]
    hang: List[Dict[str, Any]] = [
        {"record_id": f"CG-{i + 1:02d}", "chuyen_nganh": i % 3 + 1, "noi_cong_tac": (i // 3) % 3 + 1,
         "so_nam_kinh_nghiem": 5 + (i * 7) % 21, "vong_cuoi": max(r + 1 for r in range(len(ph)) if i < ph[r])}
        for i in range(n)]
    for j, (_, vong) in enumerate(p["muc"], 1):
        for r, (p_dy, p_lo) in enumerate(vong, 1):
            k = ph[r - 1]
            a, b = int(p_dy * k + 0.5), int(p_lo * k + 0.5)
            diem = [7 + x % 3 for x in range(a)] + [1 + x % 3 for x in range(b)] + [4 + x % 3 for x in range(k - a - b)]
            lech = (j * 7 + r * 3) % k
            diem = diem[lech:] + diem[:lech]
            for i in range(n):
                hang[i][f"m{j:02d}_v{r}"] = diem[i] if i < k else None
    return hang


def _delphi(cn: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """ĐỒNG THUẬN CHUYÊN GIA DELPHI (16/12/2026 — bác sĩ: «Tất cả vấn đề được thực hiện từng phiên riêng rẽ để hoàn
    thiện hệ thống tốt nhất»; loại 4/23: biến thể consensus_delphi phải đi trọn G0 → G10 trên CI).

    Kế thừa cắt ngang người tăng huyết áp điều trị ngoại trú (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 của gốc,
    `nen_g0_tu`; tiêu đề riêng `tieu_de`); khác từ G1: đơn vị phân tích là TIÊU CHÍ, không phải người bệnh — hội đồng
    chuyên gia (bác sĩ tim mạch, nội tổng quát, y học gia đình) chấm 12 tiêu chí chuyển khám chuyên khoa tim mạch cho
    người tăng huyết áp ngoại trú qua 3 vòng Delphi cải biên, thang 1–9, phản hồi nhóm giữa các vòng. Dữ liệu G5: mỗi
    dòng một thành viên, một cột mỗi mục × vòng (vòng sớm hơn là vai «lan_do» của ma trận, vòng cuối là kết cục); G6:
    bộ máy `mo_hinh_delphi` (phần trăm chấm 7–9 và 1–3, trung vị, tứ phân vị; đồng thuận định trước ≥ 75% — Diamond
    2014, PMID 24581294) — mô tả, không KTC, không kiểm định. Khối `gate_params.G1.bien_the_thiet_ke` mã
    «consensus_delphi» ⇒ chuẩn báo cáo ACCORD 2024 (Gattrell 2024, PMID 38261576) thay STROBE. Bối cảnh lâm sàng dẫn
    tuyên bố khoa học AHA 2018 về tăng huyết áp kháng trị (Carey 2018, PMID 30354828). Mọi số liệu là MÔ PHỎNG; hội
    đồng là hư cấu."""
    p = DELPHI
    so_vong, muc = p["so_vong"], p["muc"]
    cot = [[f"m{j:02d}_v{r}" for r in range(1, so_vong + 1)] for j in range(1, len(muc) + 1)]
    hang = _hang_delphi()
    nguong_pt = round(p["nguong"] * 100)
    ten = ("Bộ tiêu chí chuyển khám chuyên khoa tim mạch cho người tăng huyết áp ngoại trú: nghiên cứu đồng thuận "
           "Delphi cải biên")
    kb = _sao(cn, id_test="cross_sectional_dong_thuan_delphi", goc="cat_ngang_mo_ta", nen_g0_tu="cat_ngang_mo_ta",
              mo_ta=(f"Đồng thuận Delphi — {len(muc)} tiêu chí chuyển khám chấm qua {so_vong} vòng, thang 1–9 "
                     "(ACCORD 2024)"),
              tieu_de=ten, bien_the={"delphi": {"hang": hang, "n_moi": p["n_moi"]}})
    bo_bien = [("record_id", "text", "Mã thành viên hội đồng (đã khử định danh)", "", "", "", ""),
               ("chuyen_nganh", "radio", "Chuyên ngành", "1, Tim mạch | 2, Nội tổng quát | 3, Y học gia đình", "", "",
                ""),
               ("noi_cong_tac", "radio", "Nơi công tác", "1, Tuyến trung ương | 2, Tuyến tỉnh | 3, Tuyến cơ sở", "",
                "", ""),
               ("so_nam_kinh_nghiem", "text", "Số năm kinh nghiệm điều trị tăng huyết áp", "", "integer", "1", "50"),
               ("vong_cuoi", "radio", "Vòng cuối cùng thành viên phản hồi", "1, Vòng 1 | 2, Vòng 2 | 3, Vòng 3", "",
                "", "")]
    for j, (ten_muc, _) in enumerate(muc, 1):
        for r in range(1, so_vong + 1):
            bo_bien.append((f"m{j:02d}_v{r}", "text", f"Tiêu chí {j} ({ten_muc}) — điểm vòng {r}, thang 1–9", "",
                            "integer", "1", "9"))
    ma_tran = []
    for j, (ten_muc, _) in enumerate(muc, 1):
        kn = f"mức đồng ý với tiêu chí {j}"
        vai = "ket_cuc_chinh" if j == 1 else "ket_cuc_phu"
        ma_tran.append(("1", kn, vai, cot[j - 1][-1], "lien_tuc", f"C{j}",
                        f"Điểm chấm vòng {so_vong} (vòng cuối), thang 1–9, phiếu điện tử ẩn danh",
                        f"SAP §4 phân loại vòng cuối — tiêu chí {j}"))
        # vòng sớm hơn: vai «lan_do» theo THỨ TỰ vòng, cùng mục tiêu · khái niệm · kiểu với kết cục của mục
        # (`run_g6_auto.ap_delphi` ghép cột vòng từ đây — G6 không đoán theo tên biến)
        ma_tran += [("1", kn, "lan_do", c, "lien_tuc", f"C{j}{chr(65 + i)}", f"Điểm chấm vòng {i + 1}, thang 1–9",
                     f"SAP §4 diễn tiến qua các vòng — tiêu chí {j}") for i, c in enumerate(cot[j - 1][:-1])]
    ma_tran += [
        ("1", "chuyên ngành", "mo_ta", "chuyen_nganh", "danh_dinh", "A1", "phiếu thông tin thành viên",
         "Đặc điểm thành viên (ACCORD R3)"),
        ("1", "nơi công tác", "mo_ta", "noi_cong_tac", "danh_dinh", "A2", "phiếu thông tin thành viên",
         "Đặc điểm thành viên (ACCORD R3)"),
        ("1", "số năm kinh nghiệm", "mo_ta", "so_nam_kinh_nghiem", "lien_tuc", "A3", "phiếu thông tin thành viên",
         "Đặc điểm thành viên (ACCORD R3)"),
        ("1", "vòng cuối cùng phản hồi", "mo_ta", "vong_cuoi", "thu_tu", "F1", "nhật ký phản hồi của thư ký",
         "Phản hồi từng vòng (ACCORD R3)")]
    kb["bien_so"] = {
        "bo_bien": bo_bien,
        # bỏ cuộc đơn điệu: cột của vòng sau vòng cuối cùng thành viên phản hồi ẩn theo logic nhánh (không phải ô trống
        # bắt buộc)
        "meta_bien": {c: {"nhanh": f"[vong_cuoi] >= {r}"} for g in cot for r, c in enumerate(g, 1) if r > 1},
        "ma_tran": ma_tran}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    ket_cuc = "Đồng thuận của hội đồng chuyên gia về từng tiêu chí chuyển khám"
    do_kc = (f"Phần trăm thành viên chấm 7–9 (và 1–3) trên thang 1–9 cho từng tiêu chí; đồng thuận khi ≥ {nguong_pt}% "
             "chấm 7–9 (đưa vào) hoặc 1–3 (loại)")
    moc = f"Vòng {so_vong} (vòng cuối) của quá trình Delphi"
    quan_the = ("Hội đồng chuyên gia gồm bác sĩ tim mạch, nội tổng quát và y học gia đình điều trị người tăng huyết "
                "áp ngoại trú")
    g0.update({
        "population": quan_the,
        "intervention": "Không áp dụng — nghiên cứu đồng thuận chuyên gia, không có can thiệp",
        "comparison": "Không áp dụng — nghiên cứu đồng thuận không có nhóm so sánh",
        "outcomes": [f"Phân loại cuối của từng tiêu chí (đưa vào, loại, chưa đồng thuận) sau {so_vong} vòng",
                     "Số thành viên và phần trăm phản hồi ở từng vòng"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "expected_direction": "Không áp dụng — mô tả ý kiến của hội đồng, không kiểm định giả thuyết",
        "descriptive_justification": vi("Mục tiêu là xây dựng bộ tiêu chí chuyển khám chuyên khoa tim mạch từ ý kiến "
                                        "đồng thuận của hội đồng chuyên gia khi chưa có bộ tiêu chí áp được cho phòng "
                                        "khám ngoại trú; hội đồng chọn có chủ đích, không kiểm định giả thuyết"),
        "finer_feasible": vi(f"Đạt — mời {p['n_moi']} chuyên gia qua thư điện tử, phiếu điện tử trực tuyến, ba vòng "
                             "trong khoảng 3 tháng"),
        "finer_novel": vi("Đạt — chưa có bộ tiêu chí chuyển khám chuyên khoa tim mạch cho người tăng huyết áp ngoại "
                          "trú được xây dựng bằng đồng thuận chuyên gia trong nước (theo nền bằng chứng G0)"),
        "novelty_justification": vi("Chưa có nghiên cứu đồng thuận nào về tiêu chí chuyển khám chuyên khoa tim mạch "
                                    "cho người tăng huyết áp ngoại trú tại cơ sở này"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng")})
    g1.update({
        "design_rationale": vi("Câu hỏi là tiêu chí nào nên chuyển người tăng huyết áp ngoại trú sang chuyên khoa tim "
                               "mạch khi bằng chứng trực tiếp còn thiếu — nghiên cứu đồng thuận chuyên gia bằng kỹ "
                               "thuật Delphi cải biên (ACCORD 2024); đơn vị phân tích là tiêu chí, hội đồng chọn có "
                               "chủ "
                               "đích nên chỉ mô tả, không suy rộng"),
        # K10 (đề cương nộp): mục tiêu không mang con số không trích dẫn — ngưỡng và số vòng nằm ở định nghĩa đồng
        # thuận (bien_the_thiet_ke, có nguồn Diamond 2014)
        "objectives": ["Xác định các tiêu chí chuyển khám chuyên khoa tim mạch cho người tăng huyết áp ngoại trú đạt "
                       "đồng thuận của hội đồng chuyên gia theo định nghĩa đồng thuận định trước qua các vòng Delphi"],
        "research_question": ("Theo đồng thuận của hội đồng chuyên gia, những tiêu chí nào nên dùng để chuyển người "
                              "tăng huyết áp điều trị ngoại trú sang khám chuyên khoa tim mạch?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục"},
        "secondary_outcomes": ["Số thành viên và phần trăm phản hồi ở từng vòng (so với số được mời)",
                               "Trung vị và tứ phân vị điểm chấm của từng tiêu chí ở từng vòng"],
        "population": quan_the,
        "inclusion_criteria": ["Bác sĩ tim mạch, nội tổng quát hoặc y học gia đình có ít nhất 5 năm kinh nghiệm điều "
                               "trị tăng huyết áp ngoại trú",
                               "Đang công tác tại bệnh viện tuyến trung ương, tuyến tỉnh hoặc tuyến cơ sở",
                               "Đồng ý tham gia bằng phiếu đồng ý điện tử trước vòng 1"],
        "exclusion_criteria": ["Thành viên ban điều hành (không tham gia chấm điểm)",
                               "Bác sĩ đã tham gia thử phiếu"],
        "study_period": "2027-03 đến 2027-08",
        "intervention_or_exposure": "Không có can thiệp — thành viên chấm điểm từng tiêu chí qua các vòng Delphi",
        "comparator": "Không áp dụng — nghiên cứu đồng thuận không có nhóm so sánh",
        "recruitment_strategy": (f"Ban điều hành lập danh sách {p['n_moi']} chuyên gia đủ tiêu chuẩn từ hội chuyên "
                                 "ngành và mạng lưới bệnh viện, mời qua thư điện tử kèm phiếu đồng ý điện tử"),
        "follow_up_schedule": (f"{so_vong} vòng chấm điểm trực tuyến, mỗi vòng mở 2 tuần, cách nhau 2 tuần để ban điều "
                               "hành tổng hợp phản hồi nhóm"),
        "estimand": {"population": "Hội đồng chuyên gia đã phản hồi ít nhất một vòng",
                     "treatment_condition": "Không áp dụng — không có can thiệp",
                     "variable": "Phần trăm thành viên chấm 7–9 cho từng tiêu chí ở vòng cuối",
                     "intercurrent_events_strategy": ("Thành viên không phản hồi một vòng bị bỏ khỏi mẫu số của vòng "
                                                      "đó, không điền khuyết; số phản hồi từng vòng báo so với số "
                                                      "được mời"),
                     "population_summary_measure": ("Phần trăm chấm 7–9 và 1–3, trung vị và tứ phân vị — mô tả ý kiến "
                                                    "của chính hội đồng, không suy rộng")},
        # K15: không khái quát «thường được…» khi không có nguồn — nêu vấn đề của chính đơn vị
        "background_problem": vi("Tại đơn vị, việc chuyển người tăng huyết áp điều trị ngoại trú sang chuyên khoa tim "
                                 "mạch chưa theo một bộ tiêu chí thống nhất — người cần lại không được chuyển, người "
                                 "không cần lại chiếm chỗ khám chuyên khoa"),
        "knowledge_gap": vi("Chưa có bộ tiêu chí chuyển khám chuyên khoa tim mạch cho người tăng huyết áp ngoại trú áp "
                            "được cho phòng khám tuyến cơ sở trong nước; thiếu thử nghiệm so sánh các bộ tiêu chí "
                            "chuyển khám"),
        "evidence_summary": ("Tuyên bố khoa học của Hội Tim mạch Hoa Kỳ định nghĩa tăng huyết áp kháng trị là huyết "
                             "áp trên đích dù dùng đồng thời ba nhóm thuốc ở liều tối đa dung nạp, khuyến cáo tầm soát "
                             "tăng huyết áp thứ phát và chuyển chuyên gia tăng huyết áp khi huyết áp vẫn không kiểm "
                             "soát (Carey 2018, PMID 30354828). Trong 100 nghiên cứu Delphi, định nghĩa đồng thuận phổ "
                             "biến nhất là phần trăm đồng ý với ngưỡng trung vị 75% (Diamond 2014, PMID 24581294)"),
        "benefit_risk_rationale": ("Không có can thiệp; nguy cơ duy nhất là lộ ý kiến cá nhân của thành viên — chấm "
                                   "ẩn danh, chỉ thư ký giữ khoá mã thành viên"),
        "intervention_dose_adherence": "Không áp dụng — nghiên cứu đồng thuận, không có can thiệp",
        "stopping_rescue_rules": (f"Dừng sau đúng {so_vong} vòng định trước, kể cả khi còn tiêu chí chưa đồng thuận "
                                  "(báo cáo là chưa đồng thuận)"),
        "critical_to_quality": ("Định nghĩa đồng thuận và số vòng khoá trước vòng 1; phiếu điện tử bắt buộc chấm đủ "
                                "mọi "
                                "tiêu chí trước khi gửi; phản hồi nhóm giữa các vòng do ban điều hành soạn theo mẫu cố "
                                "định"),
        "study_schema_timeline": ("Chuẩn bị (tháng 1): rà hướng dẫn, dựng danh sách tiêu chí, thử phiếu → vòng 1 (tuần "
                                  "1–2) → tổng hợp, phản hồi nhóm (tuần 3–4) → vòng 2 (tuần 5–6) → tổng hợp (tuần 7–8) "
                                  "→ vòng 3 (tuần 9–10) → phân tích và viết báo cáo"),
        "data_collection_method": ("Phiếu điện tử trực tuyến: mỗi thành viên chấm cá nhân, độc lập từng tiêu chí trên "
                                   "thang 1–9 và ghi bình luận tự do; thư ký xuất dữ liệu đã khử định danh (mã thành "
                                   "viên CG-xx) sau mỗi vòng"),
        "bias_controls": [
            {"sai_lech": "Sai lệch chọn thành viên (hội đồng không đại diện cho người sẽ dùng bộ tiêu chí)",
             "bien_phap": ("Mời cân đối ba chuyên ngành và ba tuyến; báo đặc điểm thành viên ở từng vòng"),
             "chieu": "Bộ tiêu chí nghiêng theo quan điểm của chuyên ngành chiếm đa số trong hội đồng"},
            {"sai_lech": "Sai lệch do bỏ cuộc giữa các vòng",
             "bien_phap": ("Nhắc qua thư điện tử hai lần mỗi vòng; báo số và phần trăm phản hồi từng vòng; so đặc điểm "
                           "người ở lại và người bỏ cuộc"),
             "chieu": "Người bất đồng dễ bỏ cuộc hơn nên phần trăm đồng ý ở vòng cuối có thể cao giả"},
            {"sai_lech": "Sai lệch theo số đông do phản hồi nhóm giữa các vòng",
             "bien_phap": ("Ẩn danh hoàn toàn giữa các thành viên; phản hồi nhóm gồm cả phân bố điểm và tóm tắt bình "
                           "luận trái chiều; phân tích độ nhạy với ngưỡng đồng thuận 80% thay cho 75%"),
             "chieu": "Đồng thuận đạt được do áp lực theo số đông hơn là do đổi nhận định"}],
        "sampling_design": ["khac:hội đồng chuyên gia chọn có chủ đích theo tiêu chuẩn định trước (Delphi)"],
        "bien_the_thiet_ke": {
            "ma": "consensus_delphi",
            "ly_do": ("Câu hỏi về tiêu chí chuyển khám khi bằng chứng trực tiếp còn thiếu — đồng thuận chuyên gia bằng "
                      "kỹ thuật Delphi cải biên là thiết kế đúng (ACCORD 2024); đơn vị phân tích là tiêu chí; cỡ hội "
                      "đồng theo số người phản hồi tối thiểu ở vòng cuối, không theo lực"),
            "ly_do_dong_thuan": vi("Chọn phương pháp đồng thuận chuyên gia (Delphi) vì chưa có bộ tiêu chí chuyển khám "
                                   "chuyên khoa tim mạch cho người tăng huyết áp ngoại trú và thiếu thử nghiệm so sánh "
                                   "các cách chuyển khám; Delphi cho phép chuyên gia ở nhiều tuyến góp ý ẩn danh mà "
                                   "không cần họp trực tiếp"),
            "muc_dich_pham_vi": vi("Bộ tiêu chí dành cho bác sĩ điều trị người tăng huyết áp tại phòng khám ngoại trú "
                                   "tuyến tỉnh và tuyến cơ sở; phạm vi áp dụng: các cơ sở khám ngoại trú trong mạng "
                                   "lưới bệnh viện"),
            "dang_ky": ("Đề cương đăng ký trước trên ClinicalTrials.gov (mã NCT99999972) trước khi mở vòng 1; mọi thay "
                        "đổi so với đề cương đăng ký được ghi kèm lý do"),
            "ban_dieu_hanh": ("Ban điều hành gồm chủ nhiệm đề tài (bác sĩ nội tim mạch), một bác sĩ y học gia đình và "
                              "một nhà phương pháp học; ban điều hành không tham gia chấm điểm, chỉ dựng danh sách "
                              "tiêu "
                              "chí, soạn phản hồi nhóm và phân tích"),
            "tieu_chi_thanh_vien": (f"Tiêu chuẩn chọn thành viên: bác sĩ chuyên ngành tim mạch, nội tổng quát hoặc y "
                                    "học gia đình có ít nhất 5 năm kinh nghiệm điều trị tăng huyết áp ngoại trú; cần ≥ "
                                    f"{p['n_toi_thieu']} người phản hồi ở vòng cuối (Akins 2005) nên mời "
                                    f"{p['n_moi']} chuyên gia; ban điều hành chịu trách nhiệm chọn"),
            "tuyen_thanh_vien": (f"Ban điều hành gửi {p['n_moi']} thư mời qua thư điện tử kèm tóm tắt đề cương "
                                 "và phiếu đồng ý điện tử; không tuyển thêm sau khi mở vòng 1"),
            "vai_tro_nguoi_benh": ("Người bệnh không tham gia chấm điểm; hai người bệnh tăng huyết áp góp ý cách diễn "
                                   "đạt các tiêu chí ở bước chuẩn bị"),
            "xay_dung_muc": ("Danh sách tiêu chí ban đầu dựng từ các hướng dẫn và tuyên bố khoa học về tăng huyết áp "
                             "hiện hành và ý kiến của ban điều hành; thành viên được đề xuất thêm tiêu chí ở vòng 1"),
            "tom_tat_bang_chung": ("Ban điều hành soạn bản tóm tắt bằng chứng một trang cho từng tiêu chí và gửi kèm "
                                   "phiếu vòng 1"),
            "phuong_phap_dong_thuan": (f"Kỹ thuật Delphi cải biên {so_vong} vòng trực tuyến; điều chỉnh so với Delphi "
                                       "gốc: vòng 1 dùng danh sách tiêu chí có sẵn thay cho câu hỏi mở. Mục tiêu từng "
                                       "vòng: vòng 1 chấm điểm và đề xuất tiêu chí mới, vòng 2 chấm lại sau khi xem "
                                       "phản hồi nhóm, vòng 3 chấm lần cuối để phân loại; mỗi vòng mở 2 tuần"),
            "cach_trinh_bay_muc": ("Mỗi tiêu chí trình bày bằng một câu kèm định nghĩa ngắn; phương án trả lời là "
                                   "thang "
                                   "1–9 (1–3 không nên chuyển, 4–6 phân vân, 7–9 nên chuyển); thành viên ghi giải "
                                   "thích cho điểm chấm và được đề xuất thêm tiêu chí ở vòng 1"),
            "dinh_nghia_dong_thuan": (f"Đồng thuận đưa vào khi ≥ {nguong_pt}% thành viên chấm 7–9; đồng thuận loại khi "
                                      f"≥ {nguong_pt}% thành viên chấm 1–3; còn lại là chưa đồng thuận. Lý do: "
                                      f"{nguong_pt}% là trung vị ngưỡng của các nghiên cứu Delphi (Diamond 2014)"),
            "cham_lai_muc": ("Tiêu chí đã đạt đồng thuận vẫn được chấm lại ở vòng sau để kiểm độ ổn định; phân loại "
                             f"cuối lấy theo vòng {so_vong}"),
            "thu_phan_hoi": ("Phiếu điện tử trực tuyến; mỗi thành viên chấm cá nhân, độc lập, không họp nhóm"),
            "tong_hop_phan_hoi": ("Với từng tiêu chí ở từng vòng: số điểm, trung vị, tứ phân vị, phần trăm chấm 7–9 và "
                                  "1–3; bình luận tự do được hai thành viên ban điều hành phân tích nội dung độc lập "
                                  "rồi thống nhất"),
            "thu_phieu": ("Ban điều hành thử phiếu và tài liệu trên ba bác sĩ không thuộc hội đồng (một mỗi chuyên "
                          "ngành) để kiểm cách diễn đạt và thời gian trả lời; sửa câu chữ trước vòng 1"),
            "phan_hoi_giua_vong": ("Sau mỗi vòng, phản hồi cho thành viên gồm phần trăm chấm 7–9, trung vị của nhóm, "
                                   "điểm của chính người đó ở vòng trước và tóm tắt bình luận"),
            "an_danh": ("Thành viên trả lời ẩn danh với nhau; chỉ thư ký giữ khoá mã thành viên, ban điều hành chỉ "
                        "nhận dữ liệu đã khử định danh"),
            "tham_gia": ("Nhắc qua thư điện tử ở ngày 7 và ngày 12 của mỗi vòng; không có thù lao; phiếu và tài liệu "
                         "bằng tiếng Việt, câu ngắn dễ đọc"),
            "to_chuc_bao_tro": "Không có tổ chức bảo trợ hay tán thành kết quả đồng thuận",
            "co_mau": {
                "phuong_phap": ("Đồng thuận Delphi: số người phản hồi tối thiểu ở vòng cuối (Akins 2005), bù phản hồi "
                                "vòng 1 và giữ lại qua các vòng sau ra số chuyên gia cần mời"),
                "nguon": ("PMID 16321161 (Akins 2005 — hội đồng 23 chuyên gia cho kết quả ổn định); PMID 38261576 "
                          "(ACCORD 2024); phản hồi vòng 1 80% và giữ lại 90% mỗi vòng là giả định, chưa có số liệu "
                          "tại cơ sở"),
                "ket_qua": (f"{p['n_moi']} chuyên gia được mời; {p['n_toi_thieu']} người phản hồi ở vòng cuối là mức "
                            "tối thiểu"),
                "tham_so": {"n_toi_thieu": p["n_toi_thieu"], "so_vong": so_vong, "p_phan_hoi": p["p_phan_hoi"],
                            "ty_le_giu": p["ty_le_giu"], "nguong_dong_thuan": p["nguong"], "n_moi": p["n_moi"]}}}})
    con_lai = p["p_phan_hoi"] * p["ty_le_giu"] ** (so_vong - 1)
    g3.update({"dropout": round(1 - con_lai, 3),
               "prevalence_source": vi("Công thức ước lượng một tỷ lệ của mã chuỗi cắt ngang chỉ để đối chiếu — cỡ "
                                       "hội đồng theo bộ tính đồng thuận Delphi (Akins 2005, PMID 16321161) khai ở "
                                       "gate_params.G1.bien_the_thiet_ke.co_mau"),
               # Q4: dấu phẩy thập phân trong văn bản đề cương
               "dropout_source": (f"1 − {p['p_phan_hoi']:g} × {p['ty_le_giu']:g}² = ".replace(".", ",")
                                  + f"{round(100 * (1 - con_lai), 1):g}".replace(".", ",")
                                  + "% số mời không phản hồi vòng cuối — phản hồi vòng "
                                  "1 80% và giữ lại 90% mỗi vòng là giả định, chưa có nguồn y văn tại cơ sở"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_moi"],
               "software": "run_g3_auto.py (bộ tính đồng thuận Delphi — Akins 2005)",
               "confirmed_n_method": vi(f"{p['n_toi_thieu']} người phản hồi ở vòng cuối (Akins 2005, khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù không phản hồi và bỏ cuộc qua "
                                        f"{so_vong} vòng ⇒ mời {p['n_moi']} chuyên gia")})
    kb["ho_so_tron_vong"] = _ho_so_delphi(kb["ho_so_tron_vong"], [c for g in cot for c in g], ten)
    return kb


def _ho_so_delphi(goc: Dict[str, Any], cot_muc: List[str], ten: str) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của nghiên cứu đồng thuận Delphi — sao từ hồ sơ cắt ngang mô tả, ghi đè phần nói về
    thiết kế, hội đồng và kết quả."""
    from gia_lap_kich_ban_them import _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    p = DELPHI
    nguong_pt = round(p["nguong"] * 100)
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "Đồng thuận chuyên gia về tiêu chí chuyển khám tim mạch cho người tăng "
                                            "huyết áp ngoại trú"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999972"}
    dn_80 = "Ngưỡng đồng thuận 80% thay cho 75%"
    hs["tra_loi_G4"] = _tra_loi_sap(
        ("Không áp dụng — nghiên cứu đồng thuận chuyên gia không có can thiệp nên không có kết cục an toàn; nguy cơ lộ "
         "ý kiến cá nhân kiểm soát bằng chấm ẩn danh"),
        ("Không áp dụng — nghiên cứu đồng thuận mô tả ý kiến hội đồng, không ước lượng tác động nên không có sơ đồ "
         "nhân quả"),
        "Không có giả định phân phối — phần trăm, trung vị và tứ phân vị của điểm chấm, không kiểm định",
        "Không áp dụng — hội đồng chọn có chủ đích, đặc điểm thành viên chỉ mô tả theo vòng",
        dn_80)
    ts = {"loai_dac_thu": "delphi", "cot_muc": list(cot_muc), "so_vong": p["so_vong"],
          "nguong_dong_thuan": p["nguong"], "n_moi": p["n_moi"],
          "vars": ["chuyen_nganh", "noi_cong_tac", "so_nam_kinh_nghiem"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": (f"Phân loại {len(p['muc'])} tiêu chí sau {p['so_vong']} vòng Delphi — phần trăm chấm 7–9 và "
                           f"1–3, trung vị, tứ phân vị; đồng thuận ≥ {nguong_pt}%"),
                 "tham_so": ts},
                {"id": "DN_nguong_80", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": dn_80,
                 "mo_ta": "Độ nhạy: ngưỡng đồng thuận 80% — số tiêu chí đưa vào và loại thay đổi thế nào",
                 "tham_so": {**ts, "nguong_dong_thuan": 0.8}}]
    hs["dien_giai"] = {
        "bang": [_dong("Tiêu chí 1 — tăng huyết áp kháng trị", "Tỷ lệ chấm 7–9 ở vòng cuối", "dp_muc:1", "G6",
                       f"Đạt đồng thuận đưa vào (≥ {nguong_pt}%)"),
                 _dong("Số tiêu chí đạt đồng thuận đưa vào", "Số tiêu chí", "dp_so:dua_vao", "G6",
                       "Tạo thành bộ tiêu chí chuyển khám đề xuất"),
                 _dong("Số tiêu chí đạt đồng thuận loại", "Số tiêu chí", "dp_so:loai", "G6",
                       "Không nên là lý do chuyển khám chuyên khoa"),
                 _dong("Phản hồi vòng cuối", "Tỷ lệ trên số chuyên gia được mời", "dp_phan_hoi", "G6",
                       "Dưới 0,70 — bỏ cuộc giữa các vòng là nguồn sai lệch cần bàn"),
                 _dong("Độ nhạy: số tiêu chí đưa vào ở ngưỡng 80%", "Số tiêu chí", "dp_so:dua_vao", "G6_DN_nguong_80",
                       "Một tiêu chí sát ngưỡng rơi khỏi bộ tiêu chí khi nâng ngưỡng")],
        "muc_2": ("Trong {dp_moi} chuyên gia được mời, {dp_ph1} người phản hồi vòng 1 ({dp_ph1_pt}%), {dp_ph2} người "
                  "vòng 2 ({dp_ph2_pt}%) và {dp_ph_cuoi} người vòng cuối ({dp_ph_cuoi_pt}%). Sau {dp_vong} vòng, "
                  "{dp_dua_vao} trong {dp_so_muc} tiêu chí đạt đồng thuận đưa vào (ít nhất {dp_nguong}% thành viên "
                  "chấm "
                  "7–9), {dp_loai} tiêu chí đạt đồng thuận loại và {dp_chua} tiêu chí chưa đồng thuận; {dp_doi} tiêu "
                  "chí đổi phân loại ở vòng cuối. Tăng huyết áp kháng trị được {dp_m1}% thành viên chấm 7–9 ở vòng "
                  "cuối. Đây là ý kiến của một hội đồng chọn có chủ đích nên không có khoảng tin cậy hay giá trị p và "
                  "không suy rộng. Về ý nghĩa lâm sàng, {dp_dua_vao} tiêu chí đưa vào là bộ tiêu chí chuyển khám đề "
                  "xuất cho phòng khám tuyến cơ sở — cần thử áp dụng và đo số ca chuyển phù hợp trước khi dùng rộng."),
        "muc_3": ("Tiêu chí có đồng thuận cao nhất — tăng huyết áp kháng trị và nghi tăng huyết áp thứ phát — trùng "
                  "với "
                  "tình huống tuyên bố khoa học của Hội Tim mạch Hoa Kỳ khuyến cáo tầm soát tăng huyết áp thứ phát và "
                  "chuyển chuyên gia khi huyết áp vẫn không kiểm soát (Carey 2018, PMID 30354828). Ngưỡng đồng thuận "
                  f"{nguong_pt}% trùng trung vị ngưỡng của các nghiên cứu Delphi (Diamond 2014, PMID 24581294)."),
        "muc_4": ("Điểm mạnh: định nghĩa đồng thuận, số vòng và ngưỡng khoá trước vòng 1; chấm ẩn danh; hội đồng cân "
                  "đối ba chuyên ngành và ba tuyến; phân tích độ nhạy với ngưỡng 80%. Hạn chế: hội đồng chọn có chủ "
                  "đích nên không suy rộng; phản hồi vòng cuối dưới 70% số được mời; người bất đồng có thể bỏ cuộc "
                  "nhiều "
                  "hơn (sai lệch do bỏ cuộc) nên phần trăm đồng ý ở vòng cuối có thể cao hơn thực tế; phản hồi nhóm "
                  "giữa các vòng có thể tạo đồng thuận theo số đông. Đồng thuận không phải bằng chứng về hiệu quả của "
                  "việc chuyển khám."),
        "muc_5": ("Hướng tiếp: thử áp dụng bộ tiêu chí đạt đồng thuận tại phòng khám ngoại trú tuyến cơ sở và đánh giá "
                  "tỷ lệ chuyển khám phù hợp; các tiêu chí chưa đồng thuận cần thêm bằng chứng trước khi đưa vào.")}
    hs["tra_loi_G7"] = [
        (r"khong dien truoc khi phan tich", ("{dp_ph_cuoi} trong {dp_moi} chuyên gia được mời ({dp_ph_cuoi_pt}%) phản "
                                             "hồi vòng cuối; sau {dp_vong} vòng Delphi, {dp_dua_vao} trong "
                                             "{dp_so_muc} tiêu chí đạt đồng thuận đưa vào, {dp_loai} tiêu chí đạt "
                                             "đồng thuận loại và {dp_chua} tiêu chí chưa đồng thuận; tăng huyết áp "
                                             "kháng trị được {dp_m1}% thành viên chấm 7–9.")),
        (r"^conclusions?$|2.3 cau tom tat", ("Hội đồng chuyên gia đồng thuận {dp_dua_vao} tiêu chí chuyển khám chuyên "
                                             "khoa tim mạch cho người tăng huyết áp ngoại trú, đứng đầu là tăng huyết "
                                             "áp kháng trị; bộ tiêu chí cần được thử áp dụng trước khi khuyến cáo "
                                             "rộng.")),
        (r"khong chua ket cuc phu", ("Phần trăm chấm 7–9 của mọi tiêu chí ở từng vòng báo cùng kết cục chính ở trên")),
        (r"giai thich sinh hoc", ("Không áp dụng cơ chế sinh học — kết quả là ý kiến của hội đồng chuyên gia; lý do "
                                  "lâm sàng của từng tiêu chí tóm tắt từ bình luận tự do")),
        (r"phan tich so sanh khi co ket qua", ("Đối chiếu với tuyên bố khoa học của Hội Tim mạch Hoa Kỳ về tăng huyết "
                                               "áp kháng trị (PMID 30354828)")),
        (r"mesh terms", "Delphi Technique; Consensus; Hypertension; Referral and Consultation"),
        *[x for x in hs["tra_loi_G7"] if x[0] not in (
            r"khong dien truoc khi phan tich", r"^conclusions?$|2.3 cau tom tat", r"khong chua ket cuc phu",
            r"giai thich sinh hoc", r"phan tich so sanh khi co ket qua", r"mesh terms")]]
    hs["tac_gia_G7"] = {
        **hs.get("tac_gia_G7", {}),
        "bien_the_bao_cao": {
            "thoi_gian_thuc_hien": ("Vòng 1 mở từ tháng 3/2027, mỗi vòng mở 2 tuần, cách nhau 2 tuần; ba vòng hoàn tất "
                                    "trong 10 tuần, phân tích trong 4 tuần; không gia hạn vòng nào"),
            "sai_lech_de_cuong": "Không có thay đổi so với đề cương đăng ký",
            "muc_sua_bo": ("Không bỏ tiêu chí nào; sau vòng 1, ban điều hành sửa câu chữ tiêu chí 2 (thêm «hạ kali máu "
                           "tự phát») theo bình luận của thành viên; không có tiêu chí mới đủ điều kiện thêm vào vòng "
                           "2"),
            "doi_chieu_y_van": ("Các tiêu chí đạt đồng thuận đưa vào phù hợp với tuyên bố khoa học của Hội Tim mạch "
                                "Hoa Kỳ về tăng huyết áp kháng trị (Carey 2018, PMID 30354828); tiêu chí bệnh thận mạn "
                                "chưa đồng thuận vì thành viên cho rằng nên chuyển thận học hơn là tim mạch")}}
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": ten,
        "thiet_ke": "Nghiên cứu đồng thuận chuyên gia — kỹ thuật Delphi cải biên ba vòng",
        "ly_do": ("Định nghĩa đồng thuận khoá trước, báo cáo phản hồi từng vòng; {dp_dua_vao} tiêu chí đạt đồng thuận "
                  "đưa vào. Cần bàn rõ hơn ảnh hưởng của bỏ cuộc giữa các vòng."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Kết quả — đặc điểm thành viên", "Trình bày đặc điểm thành viên theo từng vòng, so người ở lại "
                                                        "và người bỏ cuộc (ACCORD R3)")],
        "cau_hoi": ["Bình luận tự do được phân tích bằng phương pháp nào và ai làm?",
                    "Có so đặc điểm thành viên bỏ cuộc với người ở lại không?"],
        "checklist": "ACCORD 2024 (PMID 38261576)",
        "checklist_dat": "33/35 mục ACCORD (94%)",
        "checklist_thieu": "mục R3 (đặc điểm thành viên theo từng vòng), mục O2 (xung đột lợi ích từng thành viên)"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), ban điều hành ba người, thư ký giữ khoá mã thành viên",
        "bias_risks": "Sai lệch chọn thành viên; sai lệch do bỏ cuộc giữa các vòng; đồng thuận theo số đông",
        "bias_controls": ("Hội đồng cân đối ba chuyên ngành và ba tuyến; nhắc hai lần mỗi vòng và báo phản hồi từng "
                          "vòng; chấm ẩn danh; phân tích độ nhạy với ngưỡng 80%"),
        "timeline": "6 tháng: chuẩn bị và đạo đức 1 tháng; ba vòng Delphi 2,5 tháng; phân tích và công bố 2,5 tháng",
        "summary": ("Bối cảnh: chưa có bộ tiêu chí chuyển khám chuyên khoa tim mạch cho người tăng huyết áp ngoại trú. "
                    "Mục tiêu: xác định tiêu chí đạt đồng thuận của hội đồng chuyên gia. Phương pháp: Delphi cải biên "
                    f"ba vòng, thang 1–9, đồng thuận khi ≥ {nguong_pt}% chấm 7–9 (ACCORD 2024)."),
        "limitations": ("Hội đồng chọn có chủ đích; bỏ cuộc giữa các vòng; đồng thuận không phải bằng chứng về hiệu "
                        "quả"),
        # 16/12/2026: tổng quan y văn của gói G10 chỉ dẫn nguồn bản thảo đã dẫn (bẫy A12 — xem `_ho_so_bao_cao_ca`)
        "literature_review": ("Tuyên bố khoa học của Hội Tim mạch Hoa Kỳ khuyến cáo tầm soát tăng huyết áp thứ phát ở "
                              "người tăng huyết áp kháng trị và chuyển chuyên gia khi huyết áp vẫn không kiểm soát "
                              "(Carey 2018, PMID 30354828); định nghĩa đồng thuận phổ biến nhất trong nghiên cứu "
                              "Delphi "
                              "là phần trăm đồng ý với ngưỡng trung vị 75% (Diamond 2014, PMID 24581294)"),
        "theoretical_framework_not_applicable": ("Nghiên cứu đồng thuận chuyên gia — không dựa trên khung lý thuyết; "
                                                 "mục tiêu là tổng hợp ý kiến của hội đồng theo quy trình định trước"),
        "literature_consensus": ("Tăng huyết áp kháng trị cần tầm soát nguyên nhân thứ phát và chuyển chuyên gia khi "
                                 "không kiểm soát (Carey 2018, PMID 30354828)"),
        "literature_disagreements": ("Định nghĩa đồng thuận trong nghiên cứu Delphi khác nhau nhiều và thường không "
                                     "định trước (Diamond 2014, PMID 24581294)"),
        "pilot": "Thử phiếu và tài liệu trên ba bác sĩ không thuộc hội đồng trước vòng 1",
        "safety_plan": ("Không có can thiệp; nguy cơ lộ ý kiến cá nhân kiểm soát bằng chấm ẩn danh và chỉ thư ký giữ "
                        "khoá mã thành viên"),
        # phiếu chấm do ban điều hành soạn ⇒ hệ không tự điền công cụ (quyet_dinh_da_chot) — chủ nhiệm khai ở G10
        # (G10-AUTO-09: «Công cụ đo lường» không còn ô chờ trong đề cương thống nhất)
        "instrument": {
            "name": (f"Phiếu chấm Delphi điện tử: {len(p['muc'])} tiêu chí chuyển khám, mỗi tiêu chí chấm thang 1–9 "
                     "(1–3 không nên chuyển, 4–6 phân vân, 7–9 nên chuyển) kèm ô bình luận tự do; phiếu thông tin "
                     "thành viên (chuyên ngành, nơi công tác, số năm kinh nghiệm)"),
            "source": ("ban điều hành soạn danh sách tiêu chí từ tuyên bố khoa học của Hội Tim mạch Hoa Kỳ về tăng "
                       "huyết áp kháng trị (Carey 2018, PMID 30354828); thử trên ba bác sĩ ngoài hội đồng trước "
                       "vòng 1"),
            "note": ("Phiếu chấm ý kiến chuyên gia, không phải thang đo tâm trắc; thang 1–9 và định nghĩa đồng thuận "
                     "định trước theo Diamond 2014 (PMID 24581294).")}}
    return hs


# ══ TỔNG QUAN Ô (tổng quan của các tổng quan hệ thống) ═══════════════════════════════════════════════════════════════
#: Ba tổng quan hệ thống MÔ PHỎNG (nhãn hư cấu TQ-A/B/C) và năm tìm kiếm cuối của mỗi tổng quan: một thử nghiệm gốc
#: (mã «TNxx-năm» của bộ sinh sr_ma) thuộc tổng quan khi năm công bố ≤ năm tìm cuối ⇒ ma trận trích dẫn tất định, không
#: rút số ngẫu nhiên (không đổi số liệu mô phỏng của tổng quan gộp gốc).
TONG_QUAN_O = {"cot": [["trong_tq_a", 2018], ["trong_tq_b", 2020], ["trong_tq_c", 2024]],
               "nhan": {"trong_tq_a": "TQ-A (tìm tới 2018)", "trong_tq_b": "TQ-B (tìm tới 2020)",
                        "trong_tq_c": "TQ-C (tìm tới 2024)"}}


def _tong_quan_o(tq: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """TỔNG QUAN Ô — tổng quan của các tổng quan hệ thống (10/12/2026, YC-06 của «Khoá hệ thống nghiên cứu»: biến thể
    umbrella_review phải có kịch bản trọn vòng G0 → G10 trên CI).

    Kế thừa tổng quan hệ thống và phân tích gộp SGLT2 ↔ nhập viện vì suy tim ở người đái tháo đường típ 2 (cùng mã đề
    tài + chủ đề ⇒ đọc thẳng nền G0 của gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`). Đơn vị đưa vào là TỔNG QUAN HỆ THỐNG
    (không tìm thêm nghiên cứu gốc); dữ liệu G5 là bảng các thử nghiệm gốc DUY NHẤT trích từ các tổng quan kèm ma trận
    trích dẫn (cột 0/1 «có trong tổng quan X»). G6: tái phân tích gộp các thử nghiệm gốc duy nhất (không đếm trùng),
    tỷ lệ phủ đã hiệu chỉnh CCA (Pieper 2014, PMID 24581293) và tái phân tích riêng tập thử nghiệm của từng tổng quan
    (so kết luận giữa các tổng quan — PRIOR 2022 mục 22a). Chất lượng tổng quan: AMSTAR 2 (Shea 2017, PMID 28935701).
    Khối `gate_params.G1.bien_the_thiet_ke` mã «umbrella_review» ⇒ chuẩn báo cáo PRIOR 2022 (PMID 35944924). Mọi số
    liệu là MÔ PHỎNG; ba tổng quan đưa vào là nhãn hư cấu."""
    ten = ("Thuốc ức chế SGLT2 và nhập viện vì suy tim ở người đái tháo đường típ 2 không có suy tim lúc đầu: tổng "
           "quan ô các tổng quan hệ thống và phân tích gộp")
    kb = _sao(tq, id_test="sr_ma_tong_quan_o", goc="tong_quan_gop", nen_g0_tu="tong_quan_gop",
              mo_ta="Tổng quan ô — tái phân tích thử nghiệm gốc duy nhất, chồng lấn CCA, AMSTAR 2 (PRIOR 2022)",
              tieu_de=ten, bien_the={"tong_quan_o": copy.deepcopy(TONG_QUAN_O)})
    bo = list(kb["bien_so"]["bo_bien"])
    bo = [(b[0], b[1], "RoB 2 — đánh giá chung (lấy từ tổng quan; đánh giá lại khi tổng quan báo thiếu)", *b[3:])
          if b[0] == "rob2_tong" else b for b in bo]
    bo += [(c, "yesno", f"Thử nghiệm có trong {TONG_QUAN_O['nhan'][c]}", "", "", "", "")
           for c, _nam in TONG_QUAN_O["cot"]]
    kb["bien_so"] = {"bo_bien": bo, "ma_tran": list(kb["bien_so"]["ma_tran"]) + [
        ("1", f"Thử nghiệm có trong {TONG_QUAN_O['nhan'][c]}", "mo_ta", c, "nhi_phan", f"OV{i + 1}",
         "Ma trận trích dẫn (hai người lập độc lập)", "§5 chồng lấn (CCA)")
        for i, (c, _nam) in enumerate(TONG_QUAN_O["cot"])]}
    g0, g1 = kb["pi"]["G0"], kb["pi"]["G1"]
    g0.update({
        "novelty_justification": vi("Đã có nhiều tổng quan hệ thống và phân tích gộp với tập thử nghiệm chồng lấn và "
                                    "kết luận khác nhau về độ lớn lợi ích — chưa có tổng quan ô tổng hợp, đánh giá "
                                    "chất lượng và đo mức chồng lấn của chúng"),
        "registry_overlap_assessment": vi("Đã tra PROSPERO: chưa có tổng quan ô đăng ký trùng câu hỏi")})
    muc_bt = {
        "tieu_chi_tong_quan": (
            "Đơn vị đưa vào là tổng quan hệ thống các thử nghiệm ngẫu nhiên (kèm phân tích gộp hay chỉ tổng hợp mô "
            "tả); chỉ tổng hợp các tổng quan, không tìm thêm nghiên cứu gốc ngoài các tổng quan. Một tổng quan hệ "
            "thống được định nghĩa là tổng quan có câu hỏi rõ, tìm kiếm có hệ thống ở ít nhất hai cơ sở dữ liệu, "
            "tiêu chuẩn chọn định trước và đánh giá nguy cơ sai lệch của nghiên cứu gốc. Khi hai tổng quan chồng lấn "
            "về quần thể, can thiệp, so sánh và kết cục (PICO), giữ lại tất cả tổng quan cho phần mô tả và đánh giá "
            "chất lượng; tổng quan mới nhất, chất lượng cao nhất theo AMSTAR 2 được dùng làm nguồn chính khi diễn "
            "giải"),
        "chong_lan": (
            "Nhận diện chồng lấn nghiên cứu gốc giữa các tổng quan bằng ma trận trích dẫn (mỗi dòng một thử nghiệm "
            "gốc duy nhất, mỗi cột một tổng quan) do hai người lập độc lập; định lượng mức chồng lấn cho kết cục chính "
            "bằng tỷ lệ phủ đã hiệu chỉnh (corrected covered area, CCA — Pieper 2014, PMID 24581293). Tái phân tích "
            "gộp chỉ dùng mỗi thử nghiệm gốc một lần để không đếm trùng người tham gia; mức chồng lấn được trình bày "
            "bằng bảng ma trận trích dẫn kèm CCA"),
        "danh_gia_chat_luong": (
            "Hai người đánh giá độc lập chất lượng phương pháp của từng tổng quan bằng AMSTAR 2 (Shea 2017, PMID "
            "28935701), bất đồng do người thứ ba quyết định; bảng trình bày đánh giá AMSTAR 2 của từng tổng quan. "
            "Nguy cơ sai lệch của các nghiên cứu gốc lấy từ tổng quan (RoB 2 do tổng quan báo); tự đánh giá lại bằng "
            "RoB 2 khi tổng quan báo thiếu hoặc có sai sót, và bảng trình bày nguy cơ sai lệch của các nghiên cứu gốc "
            "kèm nguồn (lấy từ tổng quan hay đánh giá lại). Sai lệch do báo cáo được xét ở mức tổng quan (AMSTAR 2 "
            "mục 15) và ở mức nghiên cứu gốc (kiểm định Egger khi có ít nhất 10 thử nghiệm)"),
        "mau_thuan": (
            "Khi dữ liệu hoặc kết quả không thống nhất giữa các tổng quan (số biến cố, số người, ước lượng gộp), đối "
            "chiếu với bài gốc của thử nghiệm và dùng số của bài gốc; khác biệt kết quả giữa các tổng quan được tái "
            "phân tích riêng tập thử nghiệm của từng tổng quan và bàn luận nguyên nhân (thời điểm tìm, tiêu chuẩn "
            "chọn, mô hình gộp)"),
        "do_chac_chan": (
            "Độ chắc chắn của bằng chứng cho từng kết cục đánh giá lại theo GRADE trên tái phân tích các thử nghiệm "
            "gốc duy nhất; mức GRADE do từng tổng quan báo được lấy từ tổng quan và đặt cạnh để so")}
    g1.update({
        "design_rationale": vi("Đã có nhiều tổng quan hệ thống và phân tích gộp về cùng câu hỏi, chồng lấn thử "
                               "nghiệm và khác nhau về độ lớn lợi ích — tổng quan ô tổng hợp các tổng quan, đánh giá "
                               "chất lượng bằng AMSTAR 2, đo mức chồng lấn và tái phân tích các thử nghiệm gốc duy "
                               "nhất"),
        "objectives": ["Tổng hợp các tổng quan hệ thống và phân tích gộp về hiệu quả của thuốc ức chế SGLT2 lên nhập "
                       "viện vì suy tim ở người đái tháo đường típ 2 không có suy tim lúc đầu, đánh giá chất lượng và "
                       "mức chồng lấn của chúng"],
        "research_question": ("Các tổng quan hệ thống và phân tích gộp về thuốc ức chế SGLT2 ở người đái tháo đường "
                              "típ 2 không có suy tim lúc đầu cho thấy gì về nhập viện vì suy tim, với chất lượng và "
                              "mức chồng lấn ra sao?"),
        # «có hoặc không phân tích gộp» từng làm K18 bỏ bằng chứng PRISMA 5 (cụm «không phân tích» là lời «không
        # cung cấp thông tin» của luật dùng chung) — câu của dữ liệu giả lập, sửa câu chứ không nới luật
        "inclusion_criteria": ["Tổng quan hệ thống các thử nghiệm ngẫu nhiên có đối chứng, kèm phân tích gộp hay chỉ "
                               "tổng hợp mô tả",
                               "Người trưởng thành đái tháo đường típ 2 không có suy tim lúc đầu",
                               "So sánh thuốc ức chế SGLT2 với giả dược hoặc điều trị chuẩn",
                               "Báo cáo nhập viện vì suy tim",
                               "Không giới hạn ngôn ngữ, năm công bố hay tình trạng xuất bản"],
        "exclusion_criteria": ["Tổng quan tường thuật không tìm kiếm có hệ thống",
                               "Tổng quan chỉ gồm người suy tim lúc đầu",
                               "Tổng quan gộp chung nghiên cứu quan sát với thử nghiệm mà không tách được"],
        "information_sources": ["PubMed/MEDLINE", "Embase", "Cochrane Database of Systematic Reviews",
                                "Epistemonikos", "PROSPERO",
                                "Tài liệu xám: báo cáo đánh giá công nghệ y tế (HTA) và danh mục tham khảo của các "
                                "tổng quan đưa vào"],
        "search_strategy": ("Chiến lược tìm kết hợp MeSH và từ khoá cho thuốc ức chế SGLT2, ĐTĐ típ 2 và bộ lọc tổng "
                            "quan hệ thống/phân tích gộp; báo cáo theo PRISMA-S"),
        "study_selection_process": ("Hai người sàng lọc độc lập tiêu đề–tóm tắt rồi toàn văn các tổng quan; bất đồng "
                                    "do người thứ ba quyết định"),
        "estimand": {"population": "Người ĐTĐ típ 2 không suy tim lúc đầu trong các thử nghiệm gốc của các tổng quan",
                     "treatment_condition": "SGLT2 so với giả dược hoặc điều trị chuẩn",
                     "variable": "Nhập viện vì suy tim",
                     "intercurrent_events_strategy": "Theo định nghĩa của từng thử nghiệm gốc (ITT)",
                     "population_summary_measure": ("RR gộp tái phân tích trên các thử nghiệm gốc duy nhất (mô hình "
                                                    "hiệu ứng ngẫu nhiên DerSimonian–Laird)")},
        "background_problem": vi("Nhiều tổng quan hệ thống về thuốc ức chế SGLT2 và nhập viện vì suy tim cho ước "
                                 "lượng khác nhau, chồng lấn thử nghiệm và chất lượng không đồng đều"),
        "knowledge_gap": vi("Chưa có tổng hợp các tổng quan kèm đánh giá chất lượng và mức chồng lấn cho riêng người "
                            "không có suy tim lúc đầu"),
        "study_schema_timeline": ("Đăng ký PROSPERO → tìm tổng quan → sàng lọc → AMSTAR 2 → ma trận trích dẫn và CCA "
                                  "→ trích thử nghiệm gốc → tái phân tích gộp → GRADE"),
        "critical_to_quality": vi("Hai người đánh giá AMSTAR 2 và lập ma trận trích dẫn độc lập"),
        "monitoring_plan": vi("Đối chiếu số liệu thử nghiệm với bài gốc khi các tổng quan báo không thống nhất"),
        "bien_the_thiet_ke": {
            "ma": "umbrella_review",
            "ly_do": ("Câu hỏi đã có nhiều tổng quan hệ thống với kết luận khác nhau — tổng quan ô là thiết kế đúng để "
                      "tổng hợp, đánh giá chất lượng và đo chồng lấn; tái phân tích các thử nghiệm gốc duy nhất tránh "
                      "đếm trùng người tham gia"),
            **muc_bt}})
    kb["ho_so_tron_vong"] = _ho_so_tong_quan_o(kb["ho_so_tron_vong"])
    return kb


def _ho_so_tong_quan_o(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của tổng quan ô — sao từ hồ sơ tổng quan gộp, ghi đè phần nói về thiết kế."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "SGLT2 và nhập viện vì suy tim ở ĐTĐ típ 2: tổng quan ô"}
    # PRISMA 2020 mục 16b: tổng quan đọc toàn văn có vẻ đạt tiêu chí nhưng bị loại — tổng quan THẬT, PMID và tác giả
    # đầu tra PubMed 10/12/2026; lý do loại đọc từ phần Phương pháp của tóm tắt (quần thể chỉ gồm người suy tim)
    hs["sang_loc_toan_van_loai"] = [
        {"bao_cao": "Phân tích gộp EMPEROR-Reduced và DAPA-HF", "trich_dan": "Zannad và cộng sự 2020, PMID 32877652",
         "nhom_ly_do": "Sai quần thể", "ly_do": "chỉ gộp thử nghiệm ở người suy tim phân suất tống máu giảm"},
        {"bao_cao": "Phân tích gộp năm thử nghiệm SGLT2 ở suy tim",
         "trich_dan": "Vaduganathan và cộng sự 2022, PMID 36041474", "nhom_ly_do": "Sai quần thể",
         "ly_do": "chỉ gộp thử nghiệm ở người suy tim (mọi phân suất tống máu)"}]
    tl4 = dict(hs["tra_loi_G4"])
    tl4.update({
        r"dieu kien gop": ("Tái phân tích gộp các thử nghiệm gốc DUY NHẤT trích từ các tổng quan (mỗi thử nghiệm một "
                           "lần, không đếm trùng) khi có ít nhất 2 thử nghiệm báo cùng kết cục và tương đồng lâm sàng"),
        r"tong hop khi khong gop": ("Tổng hợp mô tả theo hướng dẫn SWiM: bảng đặc điểm, kết luận và AMSTAR 2 của "
                                    "từng tổng quan, ma trận trích dẫn kèm CCA"),
        r"kich ban cu the": ("Loại nghiên cứu nguy cơ sai lệch cao; Tái phân tích riêng tập thử nghiệm của từng tổng "
                             "quan")})
    hs["tra_loi_G4"] = list(tl4.items())
    cot = [c for c, _nam in TONG_QUAN_O["cot"]]
    # mục kế thừa tham số của mục chính: None ⇒ bộ ghép bỏ khoá (chồng lấn chỉ tính một lần ở §4)
    hs["g6"] = [
        {"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": ("RR gộp nhập viện vì suy tim tái phân tích trên các thử nghiệm gốc duy nhất (ngẫu nhiên DL) + RR "
                   "cố định, τ², I²; ma trận trích dẫn và CCA"),
         "tham_so": {"loai_dac_thu": "gop", "nhan_nghien_cuu": "study_id", "su_kien_can_thiep": "bien_co_can_thiep",
                     "n_can_thiep": "n_can_thiep", "su_kien_chung": "bien_co_chung", "n_chung": "n_chung",
                     "cot_tong_quan": cot}},
        {"id": "NC_thuoc", "vai": "nhom_con", "sap_muc": "§7", "sap_neo": "Loại thuốc SGLT2",
         "mo_ta": "Phân nhóm theo thuốc SGLT2 (gộp riêng từng thuốc, Q giữa nhóm)", "ke_thua": True,
         "tham_so": {"phan_nhom": "thuoc_sglt2", "cot_tong_quan": None}},
        {"id": "DN_co_dinh", "vai": "do_nhay", "sap_muc": "§9",
         "sap_neo": "Hiệu ứng cố định so với hiệu ứng ngẫu nhiên",
         "mo_ta": "RR gộp hiệu ứng cố định (nghịch đảo phương sai)", "ke_thua": True,
         "tham_so": {"mo_hinh": "co_dinh", "cot_tong_quan": None}},
        {"id": "DN_rob_thap", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Loại nghiên cứu nguy cơ sai lệch cao",
         "mo_ta": "Loại thử nghiệm RoB 2 «cao»", "ke_thua": True,
         "tham_so": {"loc": "rob2_tong != 3", "cot_tong_quan": None}},
        *[{"id": f"TQ_{c[-1].upper()}", "vai": "do_nhay", "sap_muc": "§9",
           "sap_neo": "Tái phân tích riêng tập thử nghiệm của từng tổng quan",
           "mo_ta": f"Tái phân tích tập thử nghiệm của {TONG_QUAN_O['nhan'][c]}", "ke_thua": True,
           "tham_so": {"loc": f"{c} == 1", "cot_tong_quan": None}} for c in cot]]
    _ho_so_sau_g6_tong_quan_o(hs)
    return hs


def _ho_so_sau_g6_tong_quan_o(hs: Dict[str, Any]) -> None:
    """Hồ sơ sau G6 (G6.5 → G10) của tổng quan ô — lời văn nói về TỔNG QUAN CÁC TỔNG QUAN: tái phân tích trên thử
    nghiệm gốc duy nhất, chồng lấn (CCA — chỗ giữ {cca_pct}/{cca_muc} đọc từ engine), AMSTAR 2, chuẩn PRIOR 2022.
    So sánh y văn giữ đúng bài thật đã dùng ở tổng quan gộp (Zelniker 2019, PMID 30424892)."""
    import gia_lap_ho_so_sau_g6 as HS  # noqa: PLC0415 — tránh nhập vòng

    moi = HS._ho_so(
        ten_bai=("Thuốc ức chế SGLT2 và nhập viện vì suy tim ở người đái tháo đường típ 2: tổng quan ô các tổng "
                 "quan hệ thống và phân tích gộp"),
        thiet_ke="Tổng quan ô (tổng quan của các tổng quan hệ thống)",
        bang=[
            HS._dong("Nhập viện vì suy tim — thử nghiệm gốc duy nhất", "RR gộp (ngẫu nhiên, DerSimonian–Laird)",
                     "rr_gop", "G6", "Giảm khoảng {rr_gop_muc} nguy cơ tương đối"),
            HS._dong("Nhập viện vì suy tim — thử nghiệm gốc duy nhất", "RR gộp (cố định)", "rr_gop_co_dinh", "G6",
                     "Gần trùng mô hình ngẫu nhiên"),
            *[HS._dong(f"Tái phân tích tập thử nghiệm của {TONG_QUAN_O['nhan'][c]}", "RR gộp (ngẫu nhiên)", "rr_gop",
                       f"G6_TQ_{c[-1].upper()}", "Cùng chiều với kết quả trên tập thử nghiệm gốc duy nhất")
              for c, _nam in TONG_QUAN_O["cot"]],
        ],
        muc=(
            ("{so_tong_quan} tổng quan đưa vào chứa {so_tn_goc} thử nghiệm gốc duy nhất ({so_luot_dua_vao} lượt đưa "
             "vào); mức chồng lấn theo CCA là {cca_pct}% («{cca_muc}»), nên kết quả của từng tổng quan không độc "
             "lập với nhau. Tái phân tích gộp {k} thử nghiệm gốc duy nhất (mỗi thử nghiệm một lần) cho RR nhập viện "
             "vì suy tim {rr_gop} (KTC 95% {rr_gop_duoi}–{rr_gop_tren}); I² {i2_pct}%, τ² {tau2}. Về ý nghĩa lâm "
             "sàng, mức giảm khoảng {rr_gop_muc} nguy cơ tương đối là đáng kể; nguy cơ tuyệt đối phụ thuộc nguy cơ "
             "nền của từng nhóm người bệnh."),
            ("Chiều và độ lớn phù hợp với phân tích gộp 3 thử nghiệm kết cục tim mạch (34.322 người) của Zelniker và "
             "cộng sự (2019): SGLT2i giảm tử vong tim mạch hoặc nhập viện vì suy tim với HR 0,77 (KTC 95% 0,71–0,84), "
             "lợi ích tương tự dù có hay không tiền sử suy tim (PMID 30424892). Kết cục khác nhau (gộp so với riêng "
             "nhập viện vì suy tim). Ba tổng quan đưa vào cho kết luận cùng chiều; "
             "khác biệt về độ chính xác giữa các tổng quan chủ yếu do tổng quan tìm muộn hơn có thêm thử nghiệm."),
            # PRISMA 2020 mục 23c (hạn chế của CHÍNH quy trình tổng quan, cùng đoạn) và PRIOR 2022 mục 22a (khác biệt
            # giữa các tổng quan) — đoạn này vào §5 Hạn chế của Bàn luận bản thảo
            ("Điểm mạnh: tái phân tích trên thử nghiệm gốc duy nhất nên không đếm trùng người tham gia, đo chồng lấn "
             "bằng ma trận trích dẫn và CCA, hai người đánh giá AMSTAR 2 độc lập. Hạn chế của quy trình tổng quan "
             "này: chiến lược tìm kiếm nhắm tới tổng quan hệ thống nên chỉ phủ thử nghiệm mà các tổng quan đã tìm "
             "được — thử nghiệm công bố sau lần tìm của tổng quan mới nhất không có mặt; nguy cơ sai lệch của thử "
             "nghiệm gốc phần lớn lấy từ các tổng quan; mức chồng lấn cao làm các tổng quan không phải nguồn chứng cứ "
             "độc lập. Ba tổng quan cho kết luận cùng chiều; khác biệt về độ chính xác giữa các tổng quan chủ yếu do "
             "tổng quan tìm muộn hơn có thêm thử nghiệm."),
            ("Hàm ý cho thực hành: chứng cứ tổng hợp từ các tổng quan ủng hộ cân nhắc SGLT2i ở người đái tháo đường "
             "típ 2 có nguy cơ tim mạch để giảm nhập viện vì suy tim; khuyến cáo 10.42 của Hiệp hội Đái tháo đường Hoa "
             "Kỳ cũng nêu SGLT2i cho người đái tháo đường típ 2 có bệnh tim mạch do xơ vữa, nhiều yếu tố nguy cơ "
             "hoặc bệnh thận mạn (PMID 43183014). Hướng tiếp: cập nhật khi có tổng quan mới và đánh giá lại mức chắc "
             "chắn GRADE cho từng kết cục."),
        ),
        tra_loi_g7=HS._tra_loi_g7(
            ket_qua=("{so_tong_quan} tổng quan chứa {so_tn_goc} thử nghiệm gốc duy nhất (CCA {cca_pct}%, «{cca_muc}»); "
                     "tái phân tích {k} thử nghiệm: SGLT2i giảm nhập viện vì suy tim với RR {rr_gop} (KTC 95% "
                     "{rr_gop_duoi}–{rr_gop_tren}); I² {i2_pct}%."),
            ket_luan=("Các tổng quan hệ thống thống nhất rằng ở người đái tháo đường típ 2 không có suy tim lúc đầu, "
                      "SGLT2i giảm nhập viện vì suy tim khoảng {rr_gop_muc}."),
            ket_cuc_phu="{kc_phu_khong_phan_tich}",
            du_lieu_thieu="Tổng hợp ở cấp tổng quan và thử nghiệm — không có dữ liệu thiếu cấp cá nhân (khớp SAP §6)",
            giai_thich=("Một giả thuyết được nêu trong y văn là tác dụng lợi niệu thải natri và giảm tiền gánh (PMID "
                        "30132036); tổng quan ô này không đánh giá cơ chế"),
            diem_manh=("Hai người đánh giá AMSTAR 2 và trích dữ liệu độc lập; ma trận trích dẫn và CCA"),
            so_sanh="Đối chiếu ở đoạn so sánh với Zelniker 2019 (PMID 30424892)",
            mesh=("Sodium-Glucose Transporter 2 Inhibitors; Heart Failure; Diabetes Mellitus, Type 2; Systematic "
                  "Reviews as Topic; Meta-Analysis"),
        ),
        ly_do=("Tìm tổng quan ở nhiều nguồn, AMSTAR 2 từng tổng quan, ma trận trích dẫn và CCA {cca_pct}%; RR gộp "
               "trên thử nghiệm gốc duy nhất {rr_gop} (KTC 95% {rr_gop_duoi}–{rr_gop_tren}) đúng như tệp kết quả. Cần "
               "bàn rõ hơn khác biệt giữa các tổng quan và sai lệch báo cáo ở hai mức."),
        gop_y=[
            ("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ MeSH"),
            ("Kết quả — chồng lấn", "Trình bày ma trận trích dẫn kèm CCA cho từng kết cục (PRIOR 2022 mục 17)"),
            ("Bàn luận — khác biệt giữa các tổng quan", "Bàn khác biệt kết quả giữa các tổng quan và lý do (PRIOR "
                                                        "2022 mục 22a)"),
        ],
        cau_hoi=["Các tổng quan có định nghĩa nhập viện vì suy tim thống nhất không?",
                 "Khi một thử nghiệm có số liệu khác nhau giữa hai tổng quan, nhóm đã đối chiếu với bài gốc chưa?"],
        checklist=("PRIOR 2022", "25/27 mục (93%)",
                   "mục 13 (sai lệch báo cáo ở mức tổng quan và thử nghiệm gốc), mục 22a (khác biệt kết quả giữa các "
                   "tổng quan)"),
        dac_ta=HS._dac_ta_g10(
            team=("Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, 2 người sàng lọc, trích dữ liệu và đánh giá "
                  "AMSTAR 2 độc lập"),
            budget="Kinh phí đơn vị cấp cho truy cập toàn văn và phân tích",
            bias_risks=("Chồng lấn thử nghiệm gốc giữa các tổng quan; tổng quan chất lượng thấp; sai lệch công bố ở "
                        "mức tổng quan và thử nghiệm gốc"),
            bias_controls=("Tái phân tích trên thử nghiệm gốc duy nhất; ma trận trích dẫn và CCA; AMSTAR 2 do hai "
                           "người độc lập; đối chiếu bài gốc khi số liệu giữa các tổng quan không khớp"),
            timeline=("8 tháng: đăng ký PROSPERO và tìm 1 tháng; sàng lọc, trích và AMSTAR 2 trong 3 tháng; phân tích "
                      "2 tháng; viết và công bố 2 tháng"),
            literature_review=("Zelniker 2019 (PMID 30424892) gộp 3 thử nghiệm kết cục tim mạch; nhiều tổng quan sau "
                               "đó lặp lại câu hỏi với tập thử nghiệm chồng lấn nhau, cần tổng hợp ở mức tổng quan"),
            theoretical_framework_not_applicable=("Tổng quan ô chứng cứ can thiệp — không dựa trên khung lý thuyết"),
            literature_consensus="Các tổng quan nhất quán rằng SGLT2i giảm nhập viện vì suy tim",
            literature_disagreements=("Các tổng quan khác nhau về tập thử nghiệm đưa vào và độ chính xác của ước lượng "
                                      "gộp"),
            summary=("Bối cảnh: nhiều tổng quan hệ thống về SGLT2i và nhập viện vì suy tim có tập thử nghiệm chồng "
                     "lấn. Mục tiêu: tổng hợp các tổng quan và tái phân tích trên thử nghiệm gốc duy nhất ở người đái "
                     "tháo đường típ 2. Phương pháp: tổng quan ô theo PRIOR 2022, AMSTAR 2, ma trận trích dẫn và CCA, "
                     "gộp RR bằng mô hình ngẫu nhiên DerSimonian–Laird."),
            pilot="Thử chiến lược tìm và phiếu trích trên 2 tổng quan đã biết",
            safety_plan="Không có người tham gia — tổng quan dữ liệu đã công bố",
            limitations=("Chỉ phủ thử nghiệm các tổng quan đã tìm được; nguy cơ sai lệch thử nghiệm gốc phần lớn lấy "
                         "từ tổng quan; chồng lấn cao; khác biệt kết quả giữa các tổng quan (thời điểm tìm, tiêu chuẩn "
                         "chọn, mô hình gộp) sẽ được bàn luận nguyên nhân"),
            search_strings_full=('PubMed: ("Sodium-Glucose Transporter 2 Inhibitors"[MeSH] OR gliflozin*[tiab]) AND '
                                 '("Heart Failure"[MeSH] OR "heart failure"[tiab]) AND ("Diabetes Mellitus, Type '
                                 '2"[MeSH] OR "type 2 diabetes"[tiab]) AND (systematic review[pt] OR meta-analysis[pt] '
                                 'OR "systematic review"[tiab]); không giới hạn ngôn ngữ; câu lệnh tương ứng cho '
                                 'Embase, Cochrane Database of Systematic Reviews, Epistemonikos và PROSPERO'),
            rob_assessment_process=("AMSTAR 2 cho từng tổng quan; hai người đánh giá độc lập, bất đồng do người thứ ba "
                                    "quyết định; RoB 2 của thử nghiệm gốc lấy từ tổng quan, đánh giá lại khi thiếu "
                                    "hoặc sai sót"),
            protocol_amendment_plan=("Mọi sửa đổi quan trọng của đề cương (tiêu chuẩn chọn tổng quan, kết cục, cách xử "
                                     "lý chồng lấn) được cập nhật trên PROSPERO trước khi áp dụng, ghi vào nhật ký "
                                     "sửa đổi kèm ngày và lý do, và báo cáo trong bài tổng quan ô"),
        ),
    )
    moi["tra_loi_G7"] = [*moi["tra_loi_G7"], (
        r"^limitations$", "Chỉ phủ thử nghiệm các tổng quan đã tìm được; nguy cơ sai lệch thử nghiệm gốc phần lớn lấy "
                          "từ tổng quan; mức chồng lấn giữa các tổng quan cao.")]
    # PRIOR 2022 mục 18a: mức AMSTAR 2 của TỪNG tổng quan là phán đoán của hai người đánh giá — lời khai tác giả G7
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "review_quality_ratings": (
        "; ".join(f"{TONG_QUAN_O['nhan'][c]}: {m}" for (c, _nam), m in zip(TONG_QUAN_O["cot"],
                                                                          ("thấp", "trung bình", "cao")))
        + " (AMSTAR 2, hai người đánh giá độc lập)")}
    for k in ("dien_giai", "tra_loi_G7", "phan_bien_G8", "dac_ta_G10"):
        hs[k] = moi[k]


# ══ TỔNG QUAN PHẠM VI (scoping review — lập bản đồ chứng cứ) ═════════════════════════════════════════════════════════
#: Tham số MÔ PHỎNG bảng lập bản đồ (đọc bởi `gia_lap_tron_vong._sinh_pham_vi`): mỗi dòng một NGUỒN bằng chứng hư cấu
#: «NGxx-năm». Mã loại nguồn: 1 thử nghiệm ngẫu nhiên · 2 nghiên cứu quan sát · 3 tổng quan hệ thống/phân tích gộp · 4
#: hướng dẫn/đồng thuận; mã định nghĩa: 1 hội đồng thẩm định biến cố · 2 mã chẩn đoán hành chính · 3 gộp với tử vong tim
#: mạch · 4 không định nghĩa rõ. Xác suất 0 là KHOẢNG TRỐNG THIẾT KẾ của kịch bản (thử nghiệm không dùng mã hành chính;
#: hướng dẫn không tự định nghĩa; tổng quan luôn báo định nghĩa) — bản đồ phải hiện đúng các ô trống đó. Mọi tỷ lệ là
#: GIẢ ĐỊNH của kịch bản, không phải nhận định về y văn.
PHAM_VI = {"hat_giong": 20261211, "so_nguon": 42, "nam_tu": 2015, "nam_den": 2026,
           "ty_le_loai": {"1": 0.35, "2": 0.30, "3": 0.25, "4": 0.10},
           "dinh_nghia_theo_loai": {"1": {"1": 0.70, "2": 0.0, "3": 0.25, "4": 0.05},
                                    "2": {"1": 0.10, "2": 0.65, "3": 0.05, "4": 0.20},
                                    "3": {"1": 0.45, "2": 0.15, "3": 0.40, "4": 0.0},
                                    "4": {"1": 0.0, "2": 0.0, "3": 0.0, "4": 1.0}},
           "ty_le_khu_vuc": {"1": 0.40, "2": 0.30, "3": 0.25, "4": 0.05},
           "ty_le_tai_lieu_xam": 0.15,
           # PRISMA-ScR mục 27: lập bản đồ cả nguồn tài trợ của từng nguồn được đưa vào
           "ty_le_tai_tro": {"1": 0.45, "2": 0.25, "3": 0.10, "4": 0.20}}
#: Nhãn REDCap — KHÔNG chứa chữ số (bộ tự kiểm số của G7 coi mọi chữ số trong bản thảo là số phải có ở tóm tắt G6)
LOAI_NGUON = ("1, Thử nghiệm ngẫu nhiên | 2, Nghiên cứu quan sát | 3, Tổng quan hệ thống hoặc phân tích gộp | "
              "4, Hướng dẫn hoặc đồng thuận")
DINH_NGHIA_KET_CUC = ("1, Hội đồng thẩm định biến cố | 2, Mã chẩn đoán hành chính | 3, Gộp với tử vong tim mạch | "
                      "4, Không định nghĩa rõ")
KHU_VUC = "1, Bắc Mỹ | 2, Châu Âu | 3, Châu Á | 4, Nhiều khu vực"
TAI_TRO = "1, Công nghiệp dược | 2, Công lập hoặc phi lợi nhuận | 3, Không có tài trợ | 4, Không báo cáo"


def _tong_quan_pham_vi(tq: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """TỔNG QUAN PHẠM VI — lập bản đồ chứng cứ (11/12/2026, YC-06 của «Khoá hệ thống nghiên cứu»: biến thể
    scoping_review phải có kịch bản trọn vòng G0 → G10 trên CI).

    Cùng chủ đề SGLT2 ↔ suy tim ở người đái tháo đường típ 2 với tổng quan gộp gốc (cùng mã đề tài ⇒ đọc thẳng nền G0
    của gốc, `nen_g0_tu`), nhưng câu hỏi là PHẠM VI: các nghiên cứu ĐỊNH NGHĨA và đo «nhập viện vì suy tim» thế nào, ở
    loại nguồn nào — khung PCC (JBI Manual 2024 §10.2.3), câu hỏi mô tả, không có giả thuyết. Đơn vị là NGUỒN bằng chứng
    (thử nghiệm, nghiên cứu quan sát, tổng quan, hướng dẫn); dữ liệu G5 là bảng lập bản đồ (data charting) mỗi dòng một
    nguồn. G3 không có cỡ mẫu (lý do của sổ biến thể — không gộp hiệu ứng). G6: bộ máy `mo_hinh_ban_do.py` — số nguồn
    theo loại kèm KTC 95% Wilson, bảng chéo loại nguồn × cách định nghĩa, ô không có nguồn là khoảng trống chứng cứ;
    không gộp, không kiểm định. Khối `gate_params.G1.bien_the_thiet_ke` mã «scoping_review» ⇒ PRISMA-ScR 2018 (PMID
    30178033), phương pháp JBI 2020 (PMID 33038124). Mọi số liệu là MÔ PHỎNG; các nguồn «NGxx» là hư cấu."""
    ten = ("Định nghĩa và cách đo nhập viện vì suy tim trong các nghiên cứu về thuốc ức chế SGLT2 ở người đái tháo "
           "đường típ 2: tổng quan phạm vi")
    kb = _sao(tq, id_test="sr_ma_tong_quan_pham_vi", goc="tong_quan_gop", nen_g0_tu="tong_quan_gop",
              mo_ta="Tổng quan phạm vi — lập bản đồ chứng cứ (số nguồn theo nhóm, KTC Wilson, ô trống), PRISMA-ScR",
              tieu_de=ten, bien_the={"pham_vi": copy.deepcopy(PHAM_VI)})
    kb["bien_so"] = {
        "bo_bien": [
            ("study_id", "text", "Mã nguồn (tác giả–năm)", "", "", "", ""),
            ("nam_cong_bo", "text", "Năm công bố", "", "integer", "2000", "2027"),
            ("loai_nguon", "radio", "Loại nguồn bằng chứng", LOAI_NGUON, "", "", ""),
            ("dinh_nghia_ket_cuc", "radio", "Cách định nghĩa nhập viện vì suy tim", DINH_NGHIA_KET_CUC, "", "", ""),
            ("khu_vuc", "radio", "Khu vực tiến hành", KHU_VUC, "", "", ""),
            ("tai_lieu_xam", "yesno", "Tài liệu xám (chưa đăng trên tạp chí có bình duyệt)", "", "", "", ""),
            ("nguon_tai_tro", "radio", "Nguồn tài trợ của nguồn bằng chứng", TAI_TRO, "", "", ""),
            ("trich_dan", "text", "Trích dẫn của nguồn (tác giả, năm)", "", "", "", "")],
        "ma_tran": [
            ("1", "Loại nguồn bằng chứng", "ket_cuc_chinh", "loai_nguon", "danh_dinh", "BD1",
             "Biểu mẫu lập bản đồ (hai người trích xuất dữ liệu độc lập)", "§4"),
            ("1", "Cách định nghĩa nhập viện vì suy tim", "phan_tang", "dinh_nghia_ket_cuc", "danh_dinh", "BD2",
             "Biểu mẫu lập bản đồ (hai người trích xuất dữ liệu độc lập)", "§4"),
            ("1", "Năm công bố", "mo_ta", "nam_cong_bo", "lien_tuc", "BD3", "Biểu mẫu lập bản đồ", "§5"),
            ("2", "Khu vực tiến hành", "mo_ta", "khu_vuc", "danh_dinh", "BD4", "Biểu mẫu lập bản đồ", "§2"),
            ("1", "Tài liệu xám", "mo_ta", "tai_lieu_xam", "nhi_phan", "BD5", "Biểu mẫu lập bản đồ", "§9"),
            ("1", "Nguồn tài trợ của nguồn", "mo_ta", "nguon_tai_tro", "danh_dinh", "BD6", "Biểu mẫu lập bản đồ",
             "§2")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    # mục tiêu chung của PI (G1.aim — G10 in ở «Mục tiêu chung»; thiếu thì ô [CẦN] dù danh sách mục tiêu đã chốt)
    g1["aim"] = ("Lập bản đồ cách định nghĩa và đo nhập viện vì suy tim trong các nghiên cứu về thuốc ức chế SGLT2 ở "
                 "người đái tháo đường típ 2, theo loại nguồn bằng chứng, và chỉ ra khoảng trống chứng cứ")
    kc = {"name": "Cách định nghĩa nhập viện vì suy tim theo loại nguồn",
          "measure": ("Số nguồn và tỷ lệ (%) theo loại nguồn và theo cách định nghĩa nhập viện vì suy tim, kèm KTC 95% "
                      "Wilson; bảng chéo hai chiều"),
          "timepoint": "Tại lần tìm kiếm cuối", "type": "danh định"}
    g0.update({
        "khung_cau_hoi": "pcc",
        "population": "Người trưởng thành đái tháo đường típ 2 không có suy tim lúc vào nghiên cứu",
        "concept": ("Cách định nghĩa và đo kết cục nhập viện vì suy tim trong các nghiên cứu về thuốc ức chế SGLT2"),
        "context": ("Mọi loại nguồn bằng chứng (thử nghiệm ngẫu nhiên, nghiên cứu quan sát, tổng quan hệ thống, hướng "
                    "dẫn hoặc đồng thuận), mọi quốc gia, công bố từ 2015"),
        "intervention": "Không áp dụng — tổng quan phạm vi (khái niệm: cách định nghĩa nhập viện vì suy tim)",
        "comparison": "Không áp dụng — tổng quan phạm vi, không có nhóm so sánh",
        "outcomes": [kc["name"], "Khu vực tiến hành của các nguồn"],
        "primary_outcome": kc["name"], "primary_outcome_measure": kc["measure"],
        "primary_outcome_timepoint": kc["timepoint"],
        "hypothesis_h0": "Không áp dụng — tổng quan phạm vi mô tả",
        "hypothesis_h1": "Không áp dụng — tổng quan phạm vi mô tả",
        "expected_direction": "Không áp dụng — tổng quan phạm vi mô tả",
        "test_type": "descriptive", "question_type": "descriptive",
        "descriptive_justification": vi("Mục tiêu là lập bản đồ cách định nghĩa kết cục và loại nguồn, không ước "
                                        "lượng hay so sánh hiệu quả"),
        **{k: vi(v) for k, v in (
            ("finer_feasible", "Đạt — dữ liệu đã công bố, không cần tuyển người"),
            ("finer_interesting", "Đạt — định nghĩa kết cục không thống nhất làm khó so sánh và gộp các nghiên cứu"),
            ("finer_novel", "Đạt — chưa có bản đồ các cách định nghĩa nhập viện vì suy tim theo loại nguồn (theo nền "
                            "bằng chứng G0)"),
            ("finer_ethical", "Đạt — chỉ dùng dữ liệu đã công bố"),
            ("finer_relevant", "Đạt — giúp chọn định nghĩa kết cục cho nghiên cứu và tổng quan sau"))},
        "bo_ket_cuc_cot_loi": {"ngay_tra": "<HOM_NAY>", "ket_qua": "khong_ap_dung",
                               "ly_do": ("Tổng quan phạm vi khung PCC lập bản đồ khái niệm, không có kết cục so sánh "
                                         "giữa các nhóm")},
        "novelty_justification": vi("Các tổng quan hệ thống đã có ước lượng hiệu quả nhưng chưa mô tả các nghiên cứu "
                                    "định nghĩa nhập viện vì suy tim thế nào và khác nhau ra sao theo loại nguồn"),
        "registry_overlap_assessment": vi("Đã tra Open Science Framework và PROSPERO: chưa có tổng quan phạm vi đăng "
                                          "ký trùng câu hỏi")})
    muc_bt = {
        "khung_pcc": (
            "Dân số (Population) là người trưởng thành đái tháo đường típ 2 không có suy tim lúc vào nghiên cứu; khái "
            "niệm (Concept) là cách định nghĩa và đo kết cục nhập viện vì suy tim trong các nghiên cứu về thuốc ức chế "
            "SGLT2; bối cảnh (Context) là mọi loại nguồn bằng chứng ở mọi quốc gia, công bố từ 2015"),
        "dang_ky_de_cuong": (
            "Đề cương đăng ký trên Open Science Framework (OSF Registries) trước khi tìm kiếm; mọi sửa đổi được ghi "
            "kèm ngày và lý do trên bản đăng ký"),
        "bieu_mau_trich": (
            "Biểu mẫu lập bản đồ dữ liệu (data charting) được thử trước trên năm nguồn bởi hai người rồi hiệu chỉnh; "
            "biểu mẫu gồm các biến cần trích xuất: loại nguồn, cách định nghĩa nhập viện vì suy tim, khu vực, năm công "
            "bố, tài liệu xám và nguồn tài trợ của từng nguồn được đưa vào (định nghĩa và mã của từng biến ở Phụ lục "
            "D); hai người lập bản đồ độc lập, đối chiếu và liên hệ tác giả để xác nhận dữ liệu khi định nghĩa trong "
            "nguồn không rõ"),
        "danh_gia_chat_luong": (
            "Không đánh giá phê bình từng nguồn vì mục tiêu là lập bản đồ cách định nghĩa kết cục, không đánh giá hiệu "
            "quả (mục tuỳ chọn của PRISMA-ScR; JBI 2020)"),
        "tong_hop": (
            "Tổng hợp bằng bản đồ chứng cứ: bảng tần suất số nguồn theo loại nguồn và theo cách định nghĩa, bảng chéo "
            "hai chiều với ô không có nguồn là khoảng trống chứng cứ, kèm mô tả tường thuật — không gộp hiệu ứng")}
    g1.update({
        "design_rationale": vi("Câu hỏi về cách định nghĩa kết cục và loại nguồn hiện có, không về hiệu quả — tổng "
                               "quan phạm vi là thiết kế phù hợp để lập bản đồ khái niệm và chỉ ra khoảng trống chứng "
                               "cứ (JBI 2020)"),
        "objectives": [("Lập bản đồ cách định nghĩa nhập viện vì suy tim theo loại nguồn trong các nghiên cứu về thuốc "
                        "ức chế SGLT2 ở người đái tháo đường típ 2 không có suy tim lúc đầu"),
                       "Mô tả khu vực tiến hành của các nguồn"],
        "research_question": ("Ở người đái tháo đường típ 2 không có suy tim lúc đầu, các nghiên cứu về thuốc ức chế "
                              "SGLT2 định nghĩa và đo nhập viện vì suy tim thế nào, và cách định nghĩa khác nhau ra "
                              "sao theo loại nguồn?"),
        "primary_outcome": dict(kc),
        "secondary_outcomes": ["Khu vực tiến hành của các nguồn"],
        "inclusion_criteria": ["Nguồn bằng chứng bất kỳ loại nào (thử nghiệm ngẫu nhiên, nghiên cứu quan sát, tổng "
                               "quan hệ thống hoặc phân tích gộp, hướng dẫn hoặc đồng thuận)",
                               "Người trưởng thành đái tháo đường típ 2 không có suy tim lúc đầu",
                               "Có thuốc ức chế SGLT2 và báo cáo nhập viện vì suy tim",
                               "Công bố từ 2015, mọi ngôn ngữ, gồm tài liệu xám"],
        "exclusion_criteria": ["Nguồn chỉ gồm người suy tim lúc đầu", "Bài bình luận, thư không có dữ liệu",
                               "Không tách được nhóm không suy tim"],
        "intervention_or_exposure": ("Không áp dụng — tổng quan phạm vi (khái niệm: cách định nghĩa nhập viện vì suy "
                                     "tim)"),
        "comparator": "Không áp dụng — tổng quan phạm vi, không có nhóm so sánh",
        "information_sources": ["PubMed/MEDLINE", "Embase", "Cochrane Library", "ClinicalTrials.gov",
                                "Tài liệu xám: trang web hội chuyên ngành tim mạch và nội tiết, báo cáo đánh giá công "
                                "nghệ y tế, danh mục tham khảo của các nguồn đưa vào"],
        "search_strategy": ("Chiến lược tìm kết hợp MeSH và từ khoá cho thuốc ức chế SGLT2, ĐTĐ típ 2 và suy tim, "
                            "không giới hạn thiết kế; báo cáo theo PRISMA-S"),
        "search_period": "Từ 01/01/2015 đến ngày tìm cuối 30/06/2027",
        "study_selection_process": ("Hai người sàng lọc độc lập tiêu đề–tóm tắt rồi toàn văn; bất đồng do người thứ ba "
                                    "quyết định"),
        "estimand": {"population": "Không áp dụng (tổng quan phạm vi)", "treatment_condition": "Không áp dụng",
                     "variable": "Không áp dụng", "intercurrent_events_strategy": "Không áp dụng",
                     "population_summary_measure": "Không áp dụng — số nguồn và tỷ lệ theo nhóm, không ước lượng hiệu "
                                                   "ứng"},
        "background_problem": vi("Các nghiên cứu về thuốc ức chế SGLT2 dùng nhiều cách định nghĩa nhập viện vì suy "
                                 "tim, làm khó so sánh và gộp kết quả"),
        "evidence_summary": vi("Các thử nghiệm kết cục tim mạch lớn báo nhập viện vì suy tim, thường trong kết cục "
                               "gộp với tử vong tim mạch"),
        "knowledge_gap": vi("Chưa có bản đồ các cách định nghĩa nhập viện vì suy tim theo loại nguồn ở người không có "
                            "suy tim lúc đầu"),
        "study_schema_timeline": ("Đăng ký OSF → tìm kiếm → sàng lọc → thử biểu mẫu lập bản đồ → lập bản đồ dữ liệu → "
                                  "bản đồ chứng cứ và mô tả"),
        "critical_to_quality": vi("Hai người lập bản đồ độc lập trên biểu mẫu đã thử trước"),
        "monitoring_plan": vi("Đối chiếu bảng lập bản đồ sau mỗi mười nguồn"),
        # sổ kiểm soát sai lệch có CHIỀU ảnh hưởng dự kiến (đề cương nộp lượt 4 để ô «chiều ảnh hưởng» trống)
        "bias_controls": [
            {"sai_lech": "Bỏ sót tài liệu xám và nguồn ngoài tạp chí",
             "bien_phap": "Tìm trang hội chuyên ngành, báo cáo đánh giá công nghệ y tế và danh mục tham khảo",
             "chieu": ("Bản đồ nghiêng về định nghĩa của thử nghiệm đã công bố, số nguồn dùng mã hành chính bị ước "
                       "lượng thấp")},
            {"sai_lech": "Phân loại định nghĩa không nhất quán giữa hai người lập bản đồ",
             "bien_phap": "Biểu mẫu thử trước, hai người lập bản đồ độc lập, đối chiếu và người thứ ba phân xử",
             "chieu": "Không định trước chiều — làm nhòe ranh giới giữa các nhóm định nghĩa"},
            {"sai_lech": "Nguồn không báo rõ định nghĩa nhập viện vì suy tim",
             "bien_phap": "Liên hệ tác giả để xác nhận; không xác nhận được thì xếp nhóm «không định nghĩa rõ»",
             "chieu": "Nhóm «không định nghĩa rõ» lớn hơn thực tế nếu tác giả không phản hồi"}],
        "bien_the_thiet_ke": {
            "ma": "scoping_review",
            "ly_do": ("Câu hỏi về cách định nghĩa kết cục và loại nguồn — tổng quan phạm vi lập bản đồ khái niệm, "
                      "không gộp hiệu ứng (JBI 2020; PRISMA-ScR 2018)"),
            **muc_bt}})
    # G3: tổng quan phạm vi KHÔNG có cỡ mẫu — bỏ tham số RIS của gốc; người chốt ghi cùng lý do của sổ biến thể
    for k in ("confirmed_n", "p0", "power", "ris_giam_nguy_co_tuong_doi", "ris_d2"):
        g3.pop(k, None)
    g3.update({"confirmed_n_method": ("Không tính cỡ mẫu — tổng quan phạm vi lập bản đồ mọi nguồn đạt tiêu chí, không "
                                      "gộp hiệu ứng; số nguồn do tìm kiếm có hệ thống quyết định"),
               "software": "Không áp dụng — không tính cỡ mẫu",
               "hypothesis_type": "descriptive",
               # G3-HUMAN-04: tên kết cục chính của G1 (không có phép tính lực nào cho nó — tổng quan không gộp)
               "powered_for_outcome": kc["name"]})
    kb["ho_so_tron_vong"] = _ho_so_tong_quan_pham_vi(kb["ho_so_tron_vong"])
    return kb


def _ho_so_tong_quan_pham_vi(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của tổng quan phạm vi — sao từ hồ sơ tổng quan gộp, ghi đè phần nói về thiết kế.
    Báo cáo loại khi đọc toàn văn (PRISMA 2020 mục 16b) giữ đúng ba thử nghiệm THẬT của gốc — cũng sai quần thể với
    tổng quan phạm vi này (chỉ người suy tim)."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "Định nghĩa nhập viện vì suy tim trong nghiên cứu SGLT2: tổng quan phạm vi",
                "registration_registry": "OSF Registries"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registry": "OSF Registries", "--g2-registration-id": "osf.io/gialap1"}
    tl4 = dict(hs["tra_loi_G4"])
    tl4.update({
        r"thuoc do hieu ung": ("Không áp dụng — tổng quan phạm vi không ước lượng hiệu ứng; số nguồn và tỷ lệ (%) theo "
                               "nhóm kèm KTC 95% Wilson"),
        r"dieu kien gop": "Không gộp hiệu ứng — tổng quan phạm vi lập bản đồ chứng cứ (JBI 2020)",
        r"tong hop khi khong gop": ("Bản đồ chứng cứ: bảng tần suất và bảng chéo loại nguồn × cách định nghĩa nhập "
                                    "viện vì suy tim, ô không có nguồn là khoảng trống; mô tả tường thuật theo khái "
                                    "niệm"),
        r"phan mem": "R 4.6 (base); kiểm chéo SPSS 31",
        r"packages": "base R 4.6 (không cần gói ngoài)",
        r"ket cuc an toan": "Không áp dụng — tổng quan phạm vi",
        r"dag|ly do lam sang": "Không áp dụng — lập bản đồ ở cấp nguồn, không suy luận nhân quả",
        r"^gia dinh": "Không có mô hình — đếm mô tả; KTC 95% Wilson cho tỷ lệ",
        r"nhom nho tien dinh": "Không áp dụng — tổng quan phạm vi mô tả, không phân nhóm",
        r"^dieu chinh": "Không điều chỉnh — không kiểm định giả thuyết",
        r"kich ban cu the": "Loại tài liệu xám"})
    hs["tra_loi_G4"] = list(tl4.items())
    hs["g6"] = [
        {"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": ("Bản đồ chứng cứ: số nguồn theo loại nguồn (tỷ lệ, KTC 95% Wilson) và bảng chéo loại nguồn × cách "
                   "định nghĩa nhập viện vì suy tim; ô không có nguồn"),
         "tham_so": {"loai_dac_thu": "ban_do", "cot": "loai_nguon", "cot_cheo": "dinh_nghia_ket_cuc",
                     "nhan_nguon": "study_id"}},
        {"id": "MT2_khu_vuc", "vai": "phu", "sap_muc": "§2", "sap_neo": "Khu vực tiến hành của các nguồn",
         "mo_ta": "Số nguồn theo khu vực tiến hành (tỷ lệ, KTC 95% Wilson)",
         "tham_so": {"loai_dac_thu": "ban_do", "cot": "khu_vuc", "nhan_nguon": "study_id"}},
        {"id": "DN_bo_xam", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Loại tài liệu xám",
         "mo_ta": "Bản đồ chứng cứ chỉ trên nguồn đã đăng trên tạp chí có bình duyệt", "ke_thua": True,
         "tham_so": {"loc": "tai_lieu_xam == 0"}}]
    _ho_so_sau_g6_tong_quan_pham_vi(hs)
    return hs


def _ho_so_sau_g6_tong_quan_pham_vi(hs: Dict[str, Any]) -> None:
    """Hồ sơ sau G6 (G6.5 → G10) của tổng quan phạm vi — lời văn nói về LẬP BẢN ĐỒ: số nguồn theo nhóm, ô trống
    (chỗ giữ {so_nguon}/{nhom_nhieu_nhat}/{so_o_trong}/{o_trong_ds} đọc từ engine), không gộp, PRISMA-ScR 2018. So sánh
    y văn giữ đúng bài thật đã dùng ở tổng quan gộp (Zelniker 2019, PMID 30424892) với đúng mệnh đề đã kiểm."""
    import gia_lap_ho_so_sau_g6 as HS  # noqa: PLC0415 — tránh nhập vòng

    nhan = [n.split(", ", 1)[1] for n in LOAI_NGUON.split(" | ")]
    moi = HS._ho_so(
        ten_bai=("Định nghĩa và cách đo nhập viện vì suy tim trong các nghiên cứu về thuốc ức chế SGLT2 ở người đái "
                 "tháo đường típ 2: tổng quan phạm vi"),
        thiet_ke="Tổng quan phạm vi (scoping review)",
        bang=[HS._dong(f"Loại nguồn: {n}", "Tỷ lệ nguồn (%), KTC 95% Wilson", f"bd_nhom:{i}", "G6",
                       f"{{bd_{i}_n}}/{{so_nguon}} nguồn — mô tả, không kiểm định")
              for i, n in enumerate(nhan, 1)],
        muc=(
            # PRISMA-ScR 2018 mục 24: tóm tắt kết quả chính GẮN với câu hỏi và mục tiêu của tổng quan
            ("Về câu hỏi của tổng quan, bản đồ chứng cứ lập từ {so_nguon} nguồn đạt tiêu chí cho thấy cách định nghĩa "
             "nhập viện vì suy tim thay đổi theo loại nguồn. "
             "Nhóm nhiều nhất là «{nhom_nhieu_nhat}», {nhom_nhieu_nhat_moi}{nhom_nhieu_nhat_n} nguồn "
             "({nhom_nhieu_nhat_pct}%). Bảng chéo loại nguồn × cách định nghĩa có {so_o_trong}/{so_o} ô không có nguồn "
             "nào — khoảng trống chứng cứ: "
             "{o_trong_ds}. Về ý nghĩa lâm sàng, cách định nghĩa khác nhau giữa các loại nguồn làm khó so sánh trực "
             "tiếp và gộp kết quả; bản đồ chỉ cho biết chứng cứ tập trung ở đâu, không cho biết thuốc nào hiệu quả."),
            ("Phân tích gộp ba thử nghiệm kết cục tim mạch (34.322 người) của Zelniker và cộng sự (2019) dùng kết cục "
             "gộp tử vong tim mạch hoặc nhập viện vì suy tim (PMID 30424892) — phù hợp với nhóm định nghĩa «gộp với tử "
             "vong tim mạch» trên bản đồ. Các nguồn quan sát dùng mã chẩn đoán hành "
             "chính nhiều hơn, nên ước lượng từ hai loại nguồn đo những biến cố không hoàn toàn giống nhau."),
            # PRISMA 2020 mục 23b (hạn chế của bằng chứng được đưa vào) và 23c (của CHÍNH quy trình tổng quan) — đoạn
            # này vào §5 Hạn chế của Bàn luận
            ("Điểm mạnh: đăng ký đề cương trước, tìm nhiều nguồn gồm tài liệu xám, biểu mẫu lập bản đồ thử trước và "
             "hai người lập bản đồ độc lập. Hạn chế của bằng chứng được đưa vào: một số nguồn không định nghĩa rõ "
             "nhập viện vì suy tim (xếp vào nhóm «không định nghĩa rõ»), và vì không đánh giá phê bình từng nguồn "
             "(mục tuỳ chọn) nên bản đồ không cho biết chất lượng của các nghiên cứu. Hạn chế của quy trình tổng quan "
             "này: chỉ tìm từ 2015; định nghĩa được phân loại theo bốn nhóm định trước nên có thể làm mất chi tiết "
             "của từng nghiên cứu; tài liệu xám có thể chưa được tìm hết."),
            ("Hàm ý cho nghiên cứu: các thử nghiệm và tổng quan sau nên báo rõ định nghĩa nhập viện vì suy tim, ưu "
             "tiên định nghĩa có hội đồng thẩm định biến cố; nghiên cứu quan sát dùng mã hành chính cần kiểm định mã. "
             "Hướng tiếp: lấp các ô trống của bản đồ và cập nhật khi có nguồn mới."),
        ),
        tra_loi_g7=HS._tra_loi_g7(
            ket_qua=("{so_nguon} nguồn được lập bản đồ; nhóm nhiều nhất là «{nhom_nhieu_nhat}» "
                     "({nhom_nhieu_nhat_moi}{nhom_nhieu_nhat_n} nguồn, {nhom_nhieu_nhat_pct}%); {so_o_trong}/{so_o} ô "
                     "của bảng chéo loại nguồn × cách định nghĩa không có nguồn nào."),
            ket_luan=("Các nghiên cứu về thuốc ức chế SGLT2 định nghĩa nhập viện vì suy tim theo nhiều cách khác nhau "
                      "giữa các loại nguồn; còn khoảng trống chứng cứ ở một số cặp loại nguồn và định nghĩa."),
            ket_cuc_phu="Khu vực tiến hành của các nguồn trình bày ở bảng mô tả (mục tiêu phụ)",
            du_lieu_thieu=("Lập bản đồ ở cấp nguồn — nguồn không báo một mục được đếm riêng, không gán (khớp SAP §6)"),
            giai_thich="Không áp dụng — tổng quan phạm vi mô tả, không đánh giá cơ chế",
            diem_manh=("Đăng ký đề cương trước; biểu mẫu lập bản đồ thử trước, hai người lập bản đồ độc lập"),
            so_sanh="Đối chiếu ở đoạn so sánh với Zelniker 2019 (PMID 30424892)",
            mesh=("Sodium-Glucose Transporter 2 Inhibitors; Heart Failure; Hospitalization; Diabetes Mellitus, Type 2; "
                  "Outcome Assessment, Health Care"),
        ),
        ly_do=("Tìm nhiều nguồn gồm tài liệu xám, biểu mẫu lập bản đồ thử trước, hai người độc lập; bản đồ chứng cứ "
               "{so_nguon} nguồn với {so_o_trong}/{so_o} ô trống. Cần nêu rõ lý do không đánh giá phê bình nguồn và "
               "cách phân loại định nghĩa."),
        gop_y=[
            ("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ MeSH"),
            ("Kết quả — bản đồ", "Trình bày bảng chéo kèm danh sách ô trống ngay dưới bảng (PRISMA-ScR, tổng hợp "
                                 "kết quả)"),
            ("Phương pháp — lập bản đồ", "Nêu rõ biểu mẫu đã thử trước trên bao nhiêu nguồn và ai lập bản đồ"),
        ],
        cau_hoi=["Bốn nhóm định nghĩa được định trước hay rút ra trong khi lập bản đồ?",
                 "Khi một nguồn báo nhiều định nghĩa, nhóm đã xếp theo định nghĩa của kết cục chính chưa?"],
        checklist=("PRISMA-ScR 2018", "20/22 mục (91%)",
                   "mục 12 (đánh giá phê bình nguồn — tuỳ chọn, cần nêu lý do không làm), mục 18 (đặc điểm từng nguồn "
                   "theo khái niệm)"),
        dac_ta=HS._dac_ta_g10(
            team=("Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, 2 người sàng lọc và lập bản đồ dữ liệu độc "
                  "lập"),
            budget="Kinh phí đơn vị cấp cho truy cập toàn văn và phân tích",
            bias_risks=("Bỏ sót tài liệu xám; phân loại định nghĩa không nhất quán giữa người lập bản đồ; sai lệch "
                        "công bố"),
            bias_controls=("Tìm nhiều nguồn gồm tài liệu xám; biểu mẫu thử trước và hai người lập bản đồ độc lập, đối "
                           "chiếu; liên hệ tác giả khi định nghĩa không rõ"),
            timeline=("7 tháng: đăng ký OSF và tìm 1 tháng; sàng lọc và lập bản đồ 3 tháng; tổng hợp 1 tháng; viết và "
                      "công bố 2 tháng"),
            literature_review=("Zelniker 2019 (PMID 30424892) gộp ba thử nghiệm kết cục tim mạch với kết cục gộp; các "
                               "nghiên cứu khác dùng định nghĩa nhập viện vì suy tim khác nhau, cần lập bản đồ"),
            theoretical_framework_not_applicable="Tổng quan phạm vi lập bản đồ khái niệm — không dựa trên khung lý "
                                                 "thuyết",
            literature_consensus=("Nhập viện vì suy tim là thành phần của kết cục gộp chính trong các thử nghiệm kết "
                                  "cục tim mạch của thuốc ức chế SGLT2 (Zelniker 2019, PMID 30424892)"),
            literature_disagreements="Các nghiên cứu khác nhau về cách định nghĩa và thẩm định nhập viện vì suy tim",
            summary=("Bối cảnh: các nghiên cứu về thuốc ức chế SGLT2 định nghĩa nhập viện vì suy tim khác nhau. Mục "
                     "tiêu: lập bản đồ cách định nghĩa theo loại nguồn ở người đái tháo đường típ 2. Phương pháp: tổng "
                     "quan phạm vi theo JBI 2020 và PRISMA-ScR; hai người trích xuất dữ liệu độc lập bằng biểu mẫu lập "
                     "bản đồ; bản đồ chứng cứ (số nguồn, tỷ lệ, KTC 95% Wilson, ô trống), không gộp hiệu ứng."),
            pilot="Thử biểu mẫu lập bản đồ trên năm nguồn bởi hai người rồi hiệu chỉnh",
            safety_plan="Không có người tham gia — tổng quan dữ liệu đã công bố",
            limitations=("Không đánh giá phê bình từng nguồn; chỉ tìm từ 2015; phân loại định nghĩa theo bốn nhóm định "
                         "trước; tài liệu xám có thể chưa tìm hết"),
            search_strings_full=('PubMed: ("Sodium-Glucose Transporter 2 Inhibitors"[MeSH] OR gliflozin*[tiab]) AND '
                                 '("Heart Failure"[MeSH] OR "heart failure"[tiab]) AND ("Diabetes Mellitus, Type '
                                 '2"[MeSH] OR "type 2 diabetes"[tiab]) AND ("2015/01/01"[dp] : "3000"[dp]); không giới '
                                 'hạn thiết kế hay ngôn ngữ; câu lệnh tương ứng cho Embase, Cochrane Library và '
                                 'ClinicalTrials.gov'),
            rob_assessment_process=("Không đánh giá phê bình từng nguồn — tổng quan phạm vi lập bản đồ khái niệm (mục "
                                    "tuỳ chọn của PRISMA-ScR); nêu lý do trong đề cương và bài báo"),
            protocol_amendment_plan=("Mọi sửa đổi quan trọng của đề cương (tiêu chí chọn, biểu mẫu lập bản đồ, nhóm "
                                     "định nghĩa) được cập nhật trên OSF trước khi áp dụng, ghi vào nhật ký sửa đổi "
                                     "kèm ngày và lý do, và báo cáo trong bài tổng quan phạm vi"),
        ),
    )
    moi["tra_loi_G7"] = [*moi["tra_loi_G7"], (
        r"^limitations$", ("Không đánh giá phê bình từng nguồn; chỉ tìm từ 2015; phân loại định nghĩa theo bốn nhóm "
                           "định trước."))]
    for k in ("dien_giai", "tra_loi_G7", "phan_bien_G8", "dac_ta_G10"):
        hs[k] = moi[k]
    # tổng quan dữ liệu đã công bố: không có dữ liệu cá thể người tham gia để «giữ bảo mật» — chia sẻ biểu mẫu lập bản
    # đồ đã điền, danh sách nguồn và mã phân tích (PRISMA-ScR — tính minh bạch; JBI 2020)
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "data_sharing_statement": (
        "Tổng quan chỉ dùng dữ liệu đã công bố, không có dữ liệu cá thể người tham gia; biểu mẫu lập bản đồ đã điền "
        "cho từng nguồn, danh sách nguồn đưa vào và mã phân tích được công bố kèm bài trên OSF")}


# ══ GỘP MẠNG LƯỚI (11/12/2026 — YC-06) ═══════════════════════════════════════════════════════════════════════════════
#: Tham số MÔ PHỎNG bảng trích xuất (đọc bởi `gia_lap_tron_vong._sinh_gop_mang_luoi`): 24 thử nghiệm HAI NHÁNH trên mạng
#: lưới bốn nút (giả dược, SGLT2i, GLP-1 RA, DPP-4i) có cả so sánh với giả dược lẫn so sánh trực tiếp giữa thuốc (vòng
#: kín ⇒ đo được không nhất quán). Chiều hiệu ứng neo y văn đã tra PubMed 11/12/2026: phân tích gộp mạng lưới 764 thử
#: nghiệm (421.346 người) của Palmer 2021 — SGLT2i giảm nhập viện vì suy tim nhiều hơn GLP-1 RA (PMID 33441402). Độ lớn
#: log HR thật, τ, tỷ lệ biến cố, cỡ mẫu, thời gian theo dõi và tỷ lệ RoB 2 là GIẢ ĐỊNH của kịch bản, không phải nhận
#: định về y văn; các thử nghiệm «TNxx» là hư cấu.
GOP_MANG_LUOI = {"hat_giong": 20261213, "tham_chieu": "Giả dược",
                 "so_sanh": [["SGLT2i", "Giả dược", 7], ["GLP-1 RA", "Giả dược", 6], ["DPP-4i", "Giả dược", 5],
                             ["SGLT2i", "DPP-4i", 2], ["GLP-1 RA", "DPP-4i", 2], ["SGLT2i", "GLP-1 RA", 2]],
                 "log_hr_that": {"Giả dược": 0.0, "SGLT2i": -0.36, "GLP-1 RA": -0.10, "DPP-4i": 0.02},
                 "tau": 0.05, "n_tu": 1200, "n_den": 9000, "ty_le_bien_co_nam": 0.012, "theo_doi_tu": 1.5,
                 "theo_doi_den": 4.5, "ty_le_rob": {"1": 0.6, "2": 0.3, "3": 0.1}, "nam_tu": 2015, "nam_den": 2025}
#: tham số G6 của bộ máy gộp mạng lưới — dùng chung cho phân tích chính và độ nhạy (kế thừa)
#: 11/12/2026 (lượt trọn vòng 5, K18 PRISMA 2020 mục 19a + PRISMA-NMA S4): bốn cột số người/số biến cố từng nhánh —
#: chỉ trình bày bảng từng thử nghiệm và số người theo so sánh, không vào mô hình
TS_GOP_MANG_LUOI = {"loai_dac_thu": "gop_mang_luoi", "nhan_nghien_cuu": "study_id", "can_thiep_1": "can_thiep_1",
                    "can_thiep_2": "can_thiep_2", "hieu_ung": "log_hr", "sai_so": "se_log_hr",
                    "can_thiep_tham_chieu": "Giả dược", "huong_tot": "nho_tot", "thang_hieu_ung": "log",
                    "ten_hieu_ung": "HR",
                    "so_nguoi_1": "n_nhanh_1", "so_nguoi_2": "n_nhanh_2", "bien_co_1": "bien_co_1",
                    "bien_co_2": "bien_co_2"}


def _gop_mang_luoi(tq: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """PHÂN TÍCH GỘP MẠNG LƯỚI — tổng quan hệ thống có gộp mạng lưới (11/12/2026, YC-06 của «Khoá hệ thống nghiên cứu»:
    biến thể network_meta_analysis phải có kịch bản trọn vòng G0 → G10 trên CI).

    Cùng chủ đề nhập viện vì suy tim ở người đái tháo đường típ 2 với tổng quan gộp gốc (cùng mã đề tài ⇒ đọc thẳng nền
    G0 của gốc, `nen_g0_tu`), nhưng so sánh BA nhóm thuốc (SGLT2i, đồng vận thụ thể GLP-1, ức chế DPP-4) với giả dược
    và với nhau, dùng cả chứng cứ trực tiếp lẫn gián tiếp. Dữ liệu G5 là bảng trích xuất mỗi dòng MỘT thử nghiệm hai
    nhánh (log HR và sai số chuẩn của kết cục chính, hai can thiệp, cỡ mẫu, thời gian theo dõi, RoB 2). G6: bộ máy
    `mo_hinh_gop_mang_luoi.py` — gộp mạng lưới tần suất (Rücker 2012, PMID 26053424), hiệu ứng ngẫu nhiên τ² mô men,
    HR so với giả dược, không nhất quán thiết kế × điều trị (Higgins 2012, PMID 26062084) và tách nút (Dias 2010, PMID
    20213715), P-score (Rücker & Schwarzer 2015, PMID 26227148). Khối `gate_params.G1.bien_the_thiet_ke` mã
    «network_meta_analysis» ⇒ PRISMA-NMA 2015 (PMID 26030634), độ tin cậy CINeMA (PMID 32243458). Mọi số liệu là MÔ
    PHỎNG; các thử nghiệm «TNxx» là hư cấu."""
    ten = ("Thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 và ức chế DPP-4 với nhập viện vì suy tim ở người đái tháo đường "
           "típ 2: tổng quan hệ thống và phân tích gộp mạng lưới")
    kb = _sao(tq, id_test="sr_ma_gop_mang_luoi", goc="tong_quan_gop", nen_g0_tu="tong_quan_gop",
              mo_ta=("Gộp mạng lưới — HR so với giả dược (trực tiếp + gián tiếp), không nhất quán, P-score, "
                     "PRISMA-NMA"),
              tieu_de=ten, bien_the={"gop_mang_luoi": copy.deepcopy(GOP_MANG_LUOI)})
    kb["bien_so"] = {
        "bo_bien": [
            ("study_id", "text", "Mã thử nghiệm (tác giả–năm)", "", "", "", ""),
            ("ma_dang_ky", "text", "Mã đăng ký thử nghiệm (bản ghi đăng ký là báo cáo nguồn)", "", "", "", ""),
            ("can_thiep_1", "text", "Can thiệp nhánh 1 (SGLT2i, GLP-1 RA, DPP-4i hoặc Giả dược)", "", "", "", ""),
            ("can_thiep_2", "text", "Can thiệp nhánh 2 — nhánh so sánh của cùng thử nghiệm", "", "", "", ""),
            ("log_hr", "text", "log HR nhập viện vì suy tim, nhánh 1 so với nhánh 2", "", "number", "-3", "3"),
            ("se_log_hr", "text", "Sai số chuẩn của log HR", "", "number", "0", "2"),
            ("n_ngau_nhien", "text", "Số người được phân bổ ngẫu nhiên (hai nhánh)", "", "integer", "20", "100000"),
            ("n_nhanh_1", "text", "Số người được phân bổ ngẫu nhiên vào nhánh 1", "", "integer", "10", "50000"),
            ("n_nhanh_2", "text", "Số người được phân bổ ngẫu nhiên vào nhánh 2", "", "integer", "10", "50000"),
            ("bien_co_1", "text", "Số người nhập viện vì suy tim ở nhánh 1", "", "integer", "0", "50000"),
            ("bien_co_2", "text", "Số người nhập viện vì suy tim ở nhánh 2", "", "integer", "0", "50000"),
            ("theo_doi_nam", "text", "Thời gian theo dõi trung vị (năm)", "", "number", "0", "10"),
            ("rob2_tong", "radio", "RoB 2 — đánh giá chung", "1, Thấp | 2, Có lo ngại | 3, Cao", "", "", "")],
        "ma_tran": [
            ("1", "Nhập viện vì suy tim (log HR nhánh 1 so với nhánh 2)", "ket_cuc_chinh", "log_hr", "lien_tuc", "KC1",
             "Bảng trích xuất kép (hai người độc lập)", "§4"),
            ("1", "Sai số chuẩn của log HR", "sai_so_ket_cuc", "se_log_hr", "lien_tuc", "KC2",
             "Bảng trích xuất kép (hai người độc lập)", "§4"),
            # 11/12/2026 (lượt trọn vòng 5, PRISMA 2020 mục 9): nguồn nói rõ số người trích và độc lập — bản thảo in
            # nguồn của biến phơi nhiễm ở §3 Phương pháp
            ("1", "Can thiệp nhánh 1", "phoi_nhiem", "can_thiep_1", "van_ban", "TX1",
             "Bảng trích xuất kép (hai người trích xuất độc lập)", "§4"),
            ("1", "Can thiệp nhánh 2", "phoi_nhiem", "can_thiep_2", "van_ban", "TX2",
             "Bảng trích xuất kép (hai người trích xuất độc lập)", "§4"),
            ("1", "Nguy cơ sai lệch", "phan_tang", "rob2_tong", "thu_tu", "RB1", "RoB 2 (hai người độc lập)", "§9"),
            ("1", "Cỡ mẫu thử nghiệm", "mo_ta", "n_ngau_nhien", "lien_tuc", "MT1", "Bảng trích xuất", "§5 bắc cầu"),
            ("1", "Số người nhánh 1", "mo_ta", "n_nhanh_1", "lien_tuc", "MT3", "Bảng trích xuất kép", "§4"),
            ("1", "Số người nhánh 2", "mo_ta", "n_nhanh_2", "lien_tuc", "MT4", "Bảng trích xuất kép", "§4"),
            ("1", "Số biến cố nhánh 1", "mo_ta", "bien_co_1", "lien_tuc", "MT5", "Bảng trích xuất kép", "§4"),
            ("1", "Số biến cố nhánh 2", "mo_ta", "bien_co_2", "lien_tuc", "MT6", "Bảng trích xuất kép", "§4"),
            ("1", "Thời gian theo dõi", "mo_ta", "theo_doi_nam", "lien_tuc", "MT2", "Bảng trích xuất", "§5 bắc cầu")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    g0.update({
        "intervention": "Thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 hoặc ức chế DPP-4",
        "comparison": ("Giả dược hoặc một thuốc khác trong mạng lưới — so sánh trực tiếp và gián tiếp qua giả dược "
                       "làm nút chung"),
        "primary_outcome_measure": ("Nhập viện vì suy tim — HR so với giả dược ước lượng bằng gộp mạng lưới từ log HR "
                                    "và sai số chuẩn của từng thử nghiệm"),
        "hypothesis_h0": "Nguy cơ nhập viện vì suy tim như nhau giữa mỗi nhóm thuốc và giả dược (HR = 1)",
        "hypothesis_h1": "Ít nhất một nhóm thuốc có nguy cơ nhập viện vì suy tim khác giả dược (HR ≠ 1)",
        "expected_direction": "SGLT2i giảm nhập viện vì suy tim nhiều hơn GLP-1 RA và DPP-4i",
        "novelty_justification": vi("Các phân tích gộp cặp đôi so từng nhóm thuốc với giả dược; chưa có so sánh đồng "
                                    "thời ba nhóm thuốc ở riêng người không có suy tim lúc đầu dùng cả chứng cứ trực "
                                    "tiếp lẫn gián tiếp"),
        "registry_overlap_assessment": vi("Đã tra PROSPERO: chưa có phân tích gộp mạng lưới đăng ký trùng câu hỏi")})
    muc_bt = {
        "mang_luoi": (
            "Bốn nút của mạng lưới: giả dược, thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 và ức chế DPP-4. Mọi thuốc và "
            "mọi liều của cùng một nhóm được gộp vào cùng một nút vì giả định hiệu ứng nhóm (cùng cơ chế tác dụng), "
            "giả định này được kiểm lại ở phần bắc cầu. Giả dược là nút tham chiếu. Sơ đồ mạng lưới dự kiến có cả so "
            "sánh với giả dược và so sánh trực tiếp giữa các nhóm thuốc, "
            "trình bày bằng hình học mạng lưới (độ dày cạnh theo số thử nghiệm)"),
        "bac_cau": (
            "Đánh giá giả định bắc cầu (transitivity) bằng cách so phân bố các biến điều chỉnh hiệu ứng giữa các so "
            "sánh trực tiếp: tuổi, eGFR, tỷ lệ bệnh tim mạch do xơ vữa nền, thời gian theo dõi và nguy cơ biến cố ở "
            "nhánh giả dược; khác biệt lớn ⇒ không gộp mạng lưới mà tổng hợp từng cặp"),
        "khong_nhat_quan": (
            "Kiểm tra không nhất quán toàn cục bằng mô hình thiết kế × điều trị (tách Q thành trong và giữa thiết kế — "
            "Higgins 2012) và cục bộ bằng tách nút trực tiếp so với gián tiếp (Dias 2010) cho mọi so sánh có cả hai "
            "nguồn chứng cứ"),
        "mo_hinh": (
            "Khung tần suất theo lý thuyết đồ thị (Rücker 2012), hiệu ứng ngẫu nhiên với một τ² chung cho mọi so sánh "
            "(giả định không đồng nhất như nhau giữa các so sánh), hiệu ứng cố định trình bày song song; kết cục phân "
            "tích trên thang log HR"),
        "xep_hang": (
            "Xếp hạng bằng P-score (Rücker & Schwarzer 2015 — tương đương tần suất của SUCRA); P-score chỉ mô tả, "
            "luôn diễn giải cùng HR và KTC 95%, không dùng một mình để chọn thuốc"),
        "do_chac_chan": (
            "Độ tin cậy của chứng cứ cho từng kết quả so sánh đánh giá bằng CINeMA (Nikolakopoulou 2020) sáu miền: "
            "sai lệch trong "
            "nghiên cứu, sai lệch báo cáo, tính gián tiếp, độ không chính xác, không đồng nhất và không nhất quán; hai "
            "người đánh giá độc lập")}
    g1.update({
        # 11/12/2026 (lượt trọn vòng 3 — PRISMA-NMA mục 3): lý do phải nói VÌ SAO cần phân tích gộp mạng lưới
        "design_rationale": vi("Chọn phân tích gộp mạng lưới vì câu hỏi cần so sánh đồng thời ba nhóm thuốc trong khi "
                               "thử nghiệm so sánh trực tiếp từng cặp thuốc còn ít; mạng lưới kết hợp chứng cứ trực "
                               "tiếp và gián tiếp qua giả dược làm nút chung (PRISMA-NMA 2015)"),
        "objectives": ["So sánh hiệu quả của thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 và ức chế DPP-4 với giả dược "
                       "và với nhau lên nhập viện vì suy tim ở người đái tháo đường típ 2 không có suy tim lúc đầu"],
        "research_question": ("Ở người đái tháo đường típ 2 không có suy tim lúc đầu, thuốc ức chế SGLT2, đồng vận thụ "
                              "thể GLP-1 và ức chế DPP-4 khác nhau thế nào về nhập viện vì suy tim so với giả dược và "
                              "so với nhau?"),
        "primary_outcome": {"name": "Nhập viện vì suy tim",
                            "measure": ("HR so với giả dược ước lượng bằng gộp mạng lưới (hiệu ứng ngẫu nhiên) từ log "
                                        "HR và sai số chuẩn của từng thử nghiệm"),
                            "timepoint": "Thời gian theo dõi dài nhất của từng thử nghiệm",
                            "type": "thời gian đến biến cố"},
        "inclusion_criteria": ["Thử nghiệm ngẫu nhiên có đối chứng hai nhánh",
                               "Người trưởng thành đái tháo đường típ 2 không có suy tim lúc đầu",
                               "So sánh hai trong các can thiệp: thuốc ức chế SGLT2, đồng vận thụ thể GLP-1, ức chế "
                               "DPP-4, giả dược",
                               "Báo cáo HR nhập viện vì suy tim kèm KTC 95% hoặc đủ dữ liệu để tính",
                               # PRISMA-P mục 8 — đặc điểm báo cáo
                               "Không giới hạn ngôn ngữ, năm xuất bản hay tình trạng xuất bản (gồm kết quả chỉ đăng "
                               "trên cơ sở đăng ký thử nghiệm)"],
        "exclusion_criteria": ["Thử nghiệm chỉ tuyển người suy tim lúc đầu", "Theo dõi dưới 24 tuần",
                               "Thử nghiệm có hơn hai nhánh (cần mô hình tương quan giữa các so sánh)"],
        "intervention_or_exposure": "Thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 hoặc ức chế DPP-4, mọi thuốc và liều",
        "comparator": "Giả dược hoặc một nhóm thuốc khác trong mạng lưới",
        "estimand": {"population": "Người ĐTĐ típ 2 không suy tim lúc đầu trong các thử nghiệm hai nhánh",
                     "treatment_condition": "Mỗi nhóm thuốc so với giả dược và so với nhau",
                     "variable": "Nhập viện vì suy tim (thời gian đến biến cố)",
                     "intercurrent_events_strategy": "Theo định nghĩa của từng thử nghiệm gốc (ITT)",
                     "population_summary_measure": ("HR gộp mạng lưới so với giả dược (hiệu ứng ngẫu nhiên, τ² mô men "
                                                    "chung)")},
        "background_problem": vi("Bác sĩ cần chọn giữa ba nhóm thuốc hạ đường huyết có dữ liệu tim mạch nhưng thử "
                                 "nghiệm so sánh trực tiếp giữa các nhóm còn ít"),
        "evidence_summary": vi("Các thử nghiệm kết cục tim mạch so từng nhóm thuốc với giả dược; một số thử nghiệm "
                               "so sánh trực tiếp hai nhóm thuốc"),
        "knowledge_gap": vi("Chưa có ước lượng đồng thời ba nhóm thuốc cho riêng người không có suy tim lúc đầu dùng "
                            "cả chứng cứ trực tiếp và gián tiếp"),
        # mỗi bước là một câu đầy đủ (bộ sinh đề cương đánh số từng bước tách bằng «→»; lượt 3 in «Tìm kiếm.»)
        "study_schema_timeline": (
            "Đăng ký đề cương trên PROSPERO trước khi tìm kiếm → Tìm kiếm có hệ thống trên các cơ sở dữ liệu và cơ sở "
            "đăng ký thử nghiệm → Hai người sàng lọc độc lập tiêu đề–tóm tắt rồi toàn văn → Hai người trích xuất log "
            "HR, sai số chuẩn và đánh giá RoB 2 độc lập → Đánh giá giả định bắc cầu trước khi gộp → Gộp mạng lưới "
            "hiệu ứng ngẫu nhiên và xếp hạng P-score → Kiểm tra không nhất quán toàn cục và cục bộ → Đánh giá độ tin "
            "cậy của chứng cứ bằng CINeMA"),
        # PRISMA-P mục 12 — liệt kê biến cần trích xuất
        "critical_to_quality": vi("Dữ liệu cần trích xuất từ mỗi thử nghiệm (thiết kế, cỡ mẫu, hai can thiệp, log HR "
                                  "và sai số chuẩn của kết cục chính, thời gian theo dõi, RoB 2) do hai người trích "
                                  "xuất độc lập rồi đối chiếu"),
        # STROBE 19 / PRISMA-P 14: sổ sai lệch có CHIỀU ảnh hưởng (lượt 3 in «Chiều ảnh hưởng dự kiến: ………»)
        "bias_controls": [
            {"sai_lech": "Vi phạm giả định bắc cầu",
             "chieu": ("Không đoán trước được chiều — ước lượng gián tiếp lệch theo hướng của biến điều chỉnh hiệu ứng "
                       "phân bố không đều"),
             "bien_phap": ("So phân bố tuổi, eGFR, bệnh tim mạch do xơ vữa nền, thời gian theo dõi giữa các so sánh "
                           "trực tiếp trước khi gộp; khác biệt lớn thì tổng hợp từng cặp")},
            {"sai_lech": "Không nhất quán giữa chứng cứ trực tiếp và gián tiếp",
             "chieu": "Hai chiều — ước lượng mạng lưới nghiêng về nguồn chứng cứ có trọng số lớn hơn",
             "bien_phap": ("Tách Q thiết kế × điều trị và tách nút; báo cáo riêng chứng cứ trực tiếp và gián tiếp khi "
                           "p < 0,05")},
            {"sai_lech": "Sai lệch công bố",
             "chieu": "Thường phóng đại lợi ích — HR lệch xa 1 về phía có lợi",
             "bien_phap": ("Tìm cả cơ sở đăng ký thử nghiệm; biểu đồ phễu và Egger khi có từ 10 thử nghiệm mỗi so "
                           "sánh; miền sai lệch báo cáo của CINeMA")},
            {"sai_lech": "Sai lệch trong từng thử nghiệm",
             "chieu": "Thử nghiệm nguy cơ sai lệch cao thường phóng đại hiệu quả",
             # 11/12/2026 (lượt 4): «phân tích độ nhạy» viết đủ chữ kèm đúng điều nó làm ở SAP §9 để thống kê viên
             # nối được dòng đối chiếu (DC-SAI-LECH SL-05 «[CẦN §]»)
             "bien_phap": ("RoB 2 hai người độc lập; phân tích độ nhạy loại thử nghiệm nguy cơ sai lệch cao (RoB 2) "
                           "rồi chạy lại mạng lưới; miền tương ứng của CINeMA")}],
        "monitoring_plan": vi("Đối chiếu bảng trích xuất sau mỗi năm thử nghiệm"),
        "bien_the_thiet_ke": {
            "ma": "network_meta_analysis",
            "ly_do": ("Cần so sánh đồng thời ba nhóm thuốc trong khi thử nghiệm so sánh trực tiếp từng cặp thuốc còn "
                      "ít — gộp mạng lưới kết hợp chứng cứ trực tiếp và gián tiếp (PRISMA-NMA 2015; CINeMA)"),
            **muc_bt}})
    cu = g3.get("confirmed_n_method") or ""
    assert cu.startswith("RIS cho kết cục chính:"), cu[:40]
    g3["confirmed_n_method"] = cu.replace("RIS cho kết cục chính:", "RIS cho so sánh trực tiếp chính của mạng lưới "
                                          "(SGLT2i so với giả dược), kết cục chính:", 1)
    kb["ho_so_tron_vong"] = _ho_so_gop_mang_luoi(kb["ho_so_tron_vong"])
    return kb


def _ho_so_gop_mang_luoi(goc: Dict[str, Any]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của phân tích gộp mạng lưới — sao từ hồ sơ tổng quan gộp, ghi đè phần nói về thiết
    kế. Báo cáo loại khi đọc toàn văn (PRISMA 2020 mục 16b) giữ đúng các thử nghiệm THẬT của gốc (chỉ người suy tim)."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"], "public_title": "SGLT2i, GLP-1 RA, DPP-4i và nhập viện vì suy tim: gộp mạng lưới"}
    tl4 = dict(hs["tra_loi_G4"])
    tl4.update({
        r"phan mem": "Python 3 (bộ máy mo_hinh_gop_mang_luoi); kiểm chéo R 4.6 (base) và SPSS 31 (MATRIX)",
        r"packages": "base R 4.6 (đại số ma trận, không cần gói ngoài); SPSS MATRIX",
        r"nhom nho tien dinh": ("Không áp dụng — biến điều chỉnh hiệu ứng được xem xét qua đánh giá bắc cầu (SAP §5); "
                                "hồi quy gộp mạng lưới không định trước"),
        r"^dieu chinh": ("Không điều chỉnh đa so sánh — một kết cục chính; các so sánh trong mạng lưới trình bày kèm "
                         "KTC 95%"),
        # kịch bản PI thêm ở §9 phải KHÁC dòng khuôn của biến thể (do_nhay_sr đã in «bỏ RoB 2 cao») — trùng thì SAP và
        # đề cương in một phân tích hai lần (lượt trọn vòng 3)
        r"kich ban cu the": "Loại thử nghiệm theo dõi dưới 2 năm rồi chạy lại mạng lưới"})
    hs["tra_loi_G4"] = list(tl4.items())
    hs["g6"] = [
        {"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
         "mo_ta": ("Gộp mạng lưới tần suất: HR nhập viện vì suy tim của SGLT2i, GLP-1 RA, DPP-4i so với giả dược (hiệu "
                   "ứng ngẫu nhiên và cố định), τ², I², không nhất quán thiết kế × điều trị, tách nút, P-score"),
         "tham_so": dict(TS_GOP_MANG_LUOI)},
        {"id": "DN_rob_thap", "vai": "do_nhay", "sap_muc": "§9",
         "sap_neo": "Loại thử nghiệm nguy cơ sai lệch cao (RoB 2) rồi chạy lại mạng lưới",
         "mo_ta": "Gộp mạng lưới bỏ các thử nghiệm RoB 2 «cao»", "ke_thua": True,
         "tham_so": {"loc": "rob2_tong != 3"}},
        {"id": "DN_theo_doi", "vai": "do_nhay", "sap_muc": "§9",
         "sap_neo": "Loại thử nghiệm theo dõi dưới 2 năm rồi chạy lại mạng lưới",
         "mo_ta": "Gộp mạng lưới bỏ các thử nghiệm theo dõi dưới 2 năm", "ke_thua": True,
         "tham_so": {"loc": "theo_doi_nam >= 2"}}]
    _ho_so_sau_g6_gop_mang_luoi(hs)
    return hs


def _ho_so_sau_g6_gop_mang_luoi(hs: Dict[str, Any]) -> None:
    """Hồ sơ sau G6 (G6.5 → G10) của phân tích gộp mạng lưới — lời văn nói về MẠNG LƯỚI: HR so với giả dược của từng
    nhóm thuốc (chỗ giữ {nma_<mã>} đọc từ engine), không nhất quán, P-score chỉ mô tả, PRISMA-NMA 2015. So sánh y văn
    dùng bài thật đã tra PubMed 11/12/2026 (Palmer 2021, PMID 33441402) với đúng mệnh đề của phần tóm tắt."""
    import gia_lap_ho_so_sau_g6 as HS  # noqa: PLC0415 — tránh nhập vòng

    moi = HS._ho_so(
        ten_bai=("Thuốc ức chế SGLT2, đồng vận thụ thể GLP-1 và ức chế DPP-4 với nhập viện vì suy tim ở người đái tháo "
                 "đường típ 2: tổng quan hệ thống và phân tích gộp mạng lưới"),
        thiet_ke="Tổng quan hệ thống và phân tích gộp mạng lưới",
        bang=[
            HS._dong("Nhập viện vì suy tim — SGLT2i so với giả dược", "HR (gộp mạng lưới, ngẫu nhiên)",
                     "nma_so_ref:SGLT2i", "G6", "Giảm khoảng một phần ba nguy cơ tương đối"),
            HS._dong("Nhập viện vì suy tim — GLP-1 RA so với giả dược", "HR (gộp mạng lưới, ngẫu nhiên)",
                     "nma_so_ref:GLP-1 RA", "G6", "Giảm ít hơn SGLT2i"),
            HS._dong("Nhập viện vì suy tim — DPP-4i so với giả dược", "HR (gộp mạng lưới, ngẫu nhiên)",
                     "nma_so_ref:DPP-4i", "G6", "KTC 95% chứa 1 — chưa thấy khác biệt"),
            HS._dong("SGLT2i so với giả dược — bỏ thử nghiệm RoB 2 cao", "HR (gộp mạng lưới, ngẫu nhiên)",
                     "nma_so_ref:SGLT2i", "G6_DN_rob_thap", "Cùng chiều với phân tích chính")],
        muc=(
            ("Mạng lưới gồm {so_tn} thử nghiệm hai nhánh, {so_can_thiep} can thiệp và {so_thiet_ke} so sánh trực "
             "tiếp. So với giả dược (hiệu ứng ngẫu nhiên), SGLT2i giảm nhập viện vì suy tim với HR {nma_sglt2i} (KTC "
             "95% {nma_sglt2i_duoi}–{nma_sglt2i_tren}), GLP-1 RA với HR {nma_glp1ra} (KTC 95% {nma_glp1ra_duoi}–"
             "{nma_glp1ra_tren}), còn DPP-4i có HR {nma_dpp4i} (KTC 95% {nma_dpp4i_duoi}–{nma_dpp4i_tren}). Không "
             "đồng nhất thấp (τ² {tau2}, I² {i2_pct}%); không thấy không nhất quán giữa thiết kế (Q {q_giua}, bậc tự "
             "do {df_giua}, p {p_giua}) và {so_tach_nut_lech}/{so_tach_nut} so sánh tách nút có p < 0,05. Xếp hạng "
             "theo P-score: {xep_hang_ds} — chỉ mô tả, đọc cùng HR và KTC. Về ý nghĩa lâm sàng, mức giảm khoảng một "
             "phần ba nguy cơ tương đối với SGLT2i là đáng kể; nguy cơ tuyệt đối phụ thuộc nguy cơ nền của từng "
             "người bệnh."),
            ("Chiều kết quả phù hợp với phân tích gộp mạng lưới tần suất hiệu ứng ngẫu nhiên của Palmer và cộng sự "
             "(2021) trên 764 thử nghiệm (421.346 người): SGLT2i giảm nhập viện vì suy tim nhiều hơn GLP-1 RA (PMID "
             "33441402). Quần thể khác nhau (tổng quan đó gồm cả người có suy tim và nhiều mức nguy cơ, tổng quan này "
             "chỉ người không có suy tim lúc đầu). Ước lượng gián tiếp giữa các nhóm "
             "thuốc dựa nhiều vào giả dược làm nút chung, nên phụ thuộc giả định bắc cầu."),
            # PRISMA 2020 mục 23b–23c (hạn chế của bằng chứng và của quy trình) — đoạn này vào §5 Hạn chế của Bàn luận
            ("Điểm mạnh: đăng ký đề cương trước, trích xuất kép và RoB 2 hai người, đánh giá không nhất quán cả toàn "
             "cục lẫn cục bộ. Hạn chế của bằng chứng được đưa vào: phần lớn so sánh giữa các nhóm thuốc là gián tiếp; "
             "mỗi nút gộp nhiều thuốc và liều của cùng nhóm (giả định hiệu ứng nhóm). Hạn chế của quy trình tổng quan "
             "này: chỉ đưa vào thử nghiệm hai nhánh; dưới 10 thử nghiệm cho mỗi so sánh nên sai lệch công bố chỉ đánh "
             "giá trong miền sai lệch báo cáo của CINeMA; P-score không thay khoảng tin cậy; giả định bắc cầu và giả "
             "định nhất quán chỉ kiểm được ở các vòng khép kín của mạng lưới — không phát hiện không nhất quán không "
             "chứng minh mạng lưới nhất quán."),
            ("Hàm ý cho thực hành: ở người đái tháo đường típ 2 không có suy tim, chứng cứ mạng lưới ủng hộ ưu tiên "
             "cân nhắc SGLT2i khi mục tiêu là giảm nhập viện vì suy tim; khuyến cáo 10.42 của Hiệp hội Đái tháo đường "
             "Hoa Kỳ nêu cả SGLT2i và GLP-1 RA cho người có bệnh tim mạch do xơ vữa, nhiều yếu tố nguy cơ hoặc "
             "bệnh thận mạn (PMID 43183014). Hướng tiếp: thử nghiệm đối đầu SGLT2i với GLP-1 RA và cập nhật mạng lưới "
             "khi có thử nghiệm mới."),
        ),
        tra_loi_g7=HS._tra_loi_g7(
            ket_qua=("Mạng lưới {so_tn} thử nghiệm, {so_can_thiep} can thiệp: so với giả dược, SGLT2i HR {nma_sglt2i} "
                     "(KTC 95% {nma_sglt2i_duoi}–{nma_sglt2i_tren}), GLP-1 RA HR {nma_glp1ra} (KTC 95% "
                     "{nma_glp1ra_duoi}–{nma_glp1ra_tren}), DPP-4i HR {nma_dpp4i} (KTC 95% {nma_dpp4i_duoi}–"
                     "{nma_dpp4i_tren}); I² {i2_pct}%, không nhất quán giữa thiết kế p {p_giua}."),
            ket_luan=("Ở người đái tháo đường típ 2 không có suy tim lúc đầu, SGLT2i giảm nhập viện vì suy tim nhiều "
                      "nhất trong ba nhóm thuốc; GLP-1 RA giảm ít hơn; DPP-4i chưa thấy khác giả dược."),
            ket_cuc_phu="{kc_phu_khong_phan_tich}",
            du_lieu_thieu=("Gộp ở cấp thử nghiệm — thử nghiệm không báo log HR và sai số chuẩn được ghi lại, không gán "
                           "(khớp SAP §6)"),
            giai_thich="Không áp dụng — tổng quan không đánh giá cơ chế",
            diem_manh=("Đăng ký đề cương trước; trích xuất kép, RoB 2 hai người; đánh giá không nhất quán toàn cục và "
                       "cục bộ"),
            so_sanh="Đối chiếu ở đoạn so sánh với Palmer 2021 (PMID 33441402)",
            mesh=("Sodium-Glucose Transporter 2 Inhibitors; Glucagon-Like Peptide-1 Receptor Agonists; Dipeptidyl-"
                  "Peptidase IV Inhibitors; Heart Failure; Diabetes Mellitus, Type 2; Network Meta-Analysis"),
        ),
        ly_do=("Đánh giá bắc cầu và không nhất quán toàn cục lẫn cục bộ, trình bày HR so với giả dược kèm KTC và "
               "P-score chỉ mô tả. Cần nêu rõ đóng góp của chứng cứ gián tiếp và cách gộp thuốc vào nút."),
        gop_y=[
            ("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ MeSH"),
            ("Kết quả — mạng lưới", "Đặt hình học mạng lưới ngay trước bảng HR so với giả dược (PRISMA-NMA S3)"),
            ("Phương pháp — nút", "Nêu rõ thuốc và liều gộp vào từng nút và lý do giả định hiệu ứng nhóm"),
        ],
        cau_hoi=["Các biến điều chỉnh hiệu ứng đã so giữa những so sánh trực tiếp nào, và chênh lệch lớn nhất là gì?",
                 "Có thử nghiệm nhiều nhánh nào bị loại không, và loại chúng có làm đổi mạng lưới không?"],
        checklist=("PRISMA-NMA 2015", "30/32 mục (94%)",
                   "mục 15 và 22 (sai lệch công bố — dưới 10 thử nghiệm mỗi so sánh, chỉ đánh giá trong CINeMA), mục "
                   "S5 (phân tích bổ sung — chưa có hồi quy gộp mạng lưới)"),
        dac_ta=HS._dac_ta_g10(
            team=("Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, 2 người sàng lọc, trích xuất và đánh giá RoB 2 "
                  "độc lập"),
            budget="Kinh phí đơn vị cấp cho truy cập toàn văn và phân tích",
            bias_risks=("Vi phạm giả định bắc cầu; không nhất quán giữa chứng cứ trực tiếp và gián tiếp; sai lệch công "
                        "bố; sai lệch trong từng thử nghiệm"),
            bias_controls=("Đánh giá bắc cầu trước khi gộp; kiểm không nhất quán toàn cục và cục bộ; RoB 2 hai người, "
                           "độ nhạy bỏ thử nghiệm nguy cơ cao; CINeMA cho từng so sánh"),
            timeline=("8 tháng: đăng ký PROSPERO và tìm 1 tháng; sàng lọc và trích xuất 3 tháng; phân tích mạng lưới "
                      "và CINeMA 2 tháng; viết và công bố 2 tháng"),
            literature_review=("Palmer 2021 (PMID 33441402) gộp mạng lưới 764 thử nghiệm: SGLT2i giảm nhập viện vì suy "
                               "tim nhiều hơn GLP-1 RA; chưa có ước lượng riêng cho người không có suy tim lúc đầu"),
            theoretical_framework_not_applicable="Tổng quan hệ thống có gộp mạng lưới — không dựa trên khung lý thuyết",
            literature_consensus=("Thuốc ức chế SGLT2 giảm nhập viện vì suy tim nhiều hơn đồng vận thụ thể GLP-1 "
                                  "(Palmer 2021, PMID 33441402)"),
            literature_disagreements="Độ lớn lợi ích ở người không có suy tim lúc đầu và vị trí của DPP-4i",
            summary=("Bối cảnh: chưa có so sánh đồng thời ba nhóm thuốc hạ đường huyết về nhập viện vì suy tim ở người "
                     "không có suy tim. Mục tiêu: so sánh SGLT2i, GLP-1 RA và DPP-4i với giả dược và với nhau. Phương "
                     "pháp: tổng quan hệ thống và gộp mạng lưới tần suất theo PRISMA-NMA; hiệu ứng ngẫu nhiên, không "
                     "nhất quán thiết kế × điều trị và tách nút, P-score, CINeMA."),
            pilot="Thử biểu mẫu trích xuất trên năm thử nghiệm bởi hai người rồi hiệu chỉnh",
            safety_plan="Không có người tham gia — tổng quan dữ liệu đã công bố",
            # PRISMA-NMA mục 25 — bàn giả định bắc cầu, tính nhất quán và hình học mạng lưới
            limitations=("Phần lớn so sánh giữa thuốc là gián tiếp nên kết quả dựa vào giả định bắc cầu và tính nhất "
                         "quán giữa chứng cứ trực tiếp và gián tiếp, vốn chỉ kiểm được ở các so sánh có vòng khép kín; "
                         "hình học mạng lưới thưa ở các so sánh đối đầu; gộp thuốc theo nhóm; chỉ thử nghiệm hai "
                         "nhánh; sai lệch công bố khó đánh giá khi dưới 10 thử nghiệm mỗi so sánh"),
            search_strings_full=('PubMed: ("Sodium-Glucose Transporter 2 Inhibitors"[MeSH] OR gliflozin*[tiab] OR '
                                 '"Glucagon-Like Peptide-1 Receptor Agonists"[MeSH] OR "Dipeptidyl-Peptidase IV '
                                 'Inhibitors"[MeSH] OR gliptin*[tiab]) AND ("Diabetes Mellitus, Type 2"[MeSH] OR "type '
                                 '2 diabetes"[tiab]) AND randomized controlled trial[pt]; câu lệnh tương ứng cho '
                                 'Embase, Cochrane CENTRAL và ClinicalTrials.gov'),
            rob_assessment_process=("Hai người đánh giá độc lập RoB 2 cho kết cục chính của từng thử nghiệm, bất đồng "
                                    "do người thứ ba quyết định; độ tin cậy kết quả mạng lưới theo CINeMA"),
            protocol_amendment_plan=("Mọi sửa đổi quan trọng của đề cương (tiêu chí chọn, cách gộp nút, mô hình) được "
                                     "cập nhật trên PROSPERO trước khi áp dụng, ghi vào nhật ký sửa đổi kèm ngày và lý "
                                     "do, và báo cáo trong bài tổng quan"),
        ),
    )
    moi["tra_loi_G7"] = [*moi["tra_loi_G7"], (
        r"^limitations$", ("Phần lớn so sánh giữa thuốc là gián tiếp; gộp thuốc theo nhóm; chỉ thử nghiệm hai nhánh."))]
    for k in ("dien_giai", "tra_loi_G7", "phan_bien_G8", "dac_ta_G10"):
        hs[k] = moi[k]
    hs["tac_gia_G7"] = {**(hs.get("tac_gia_G7") or {}), "data_sharing_statement": (
        "Tổng quan chỉ dùng dữ liệu đã công bố, không có dữ liệu cá thể người tham gia; bảng trích xuất log HR và RoB "
        "2 của từng thử nghiệm, danh sách thử nghiệm đưa vào và mã phân tích được công bố kèm bài trên OSF")}


# ══ NGẪU NHIÊN MENDEL HAI MẪU (10/12/2026 — YC-06) ═══════════════════════════════════════════════════════════════════
#: Tham số MÔ PHỎNG bảng thống kê tóm tắt (đọc bởi `gia_lap_tron_vong._sinh_mr`). Neo y văn đã tra PubMed 10/12/2026:
#: GWAS phơi nhiễm BMI tới 339.224 người, 97 locus đạt p < 5 × 10⁻⁸, giải thích ~2,7% biến thiên BMI (Locke 2015, PMID
#: 25673413); GWAS kết cục huyết áp tâm thu UK Biobank N = 458.577 người châu Âu (Evangelou 2018, PMID 30224653 — số
#: người đọc ở toàn văn PMC6284793); hiệu ứng nhân quả mô phỏng 1,65 mmHg trên mỗi SD BMI lấy đúng ước lượng ngẫu nhiên
#: Mendel của Lyall 2017 (PMID 28678979). SD huyết áp tâm thu 20 mmHg, tỷ lệ và độ lớn đa hiệu là GIẢ ĐỊNH của kịch bản.
NGAU_NHIEN_MENDEL = {"so_snp": 97, "n_phoi_nhiem": 339224, "n_ket_cuc": 458577, "beta_nhan_qua": 1.65,
                     "sd_ket_cuc": 20.0, "ty_le_da_hieu": 0.1, "sd_da_hieu": 0.04, "hat_giong": 20261210,
                     "r2_xz": 0.027}


def _ngau_nhien_mendel(cn: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """NGẪU NHIÊN MENDEL HAI MẪU (10/12/2026, YC-06 của «Khoá hệ thống nghiên cứu»: biến thể mendelian_randomization
    phải có kịch bản trọn vòng G0 → G10 trên CI).

    Mã chuỗi cắt ngang (sổ biến thể cho cohort/case_control/cross_sectional) nhưng CHỦ ĐỀ KHÁC gốc ⇒ mã đề tài, chủ đề,
    câu tìm và nền G0 riêng (`tests/fixtures/gia_lap_nen_g0/cat_ngang_mr/`, lưu ở lượt có mạng — như kịch bản đồng
    thuận). Câu hỏi: BMI có làm tăng huyết áp tâm thu không — công cụ là các SNP liên quan BMI ở mức toàn hệ gen; dữ
    liệu G5 là BẢNG THỐNG KÊ TÓM TẮT (mỗi dòng một SNP hư cấu «SNP_GLxxx»: β/SE với phơi nhiễm và kết cục, alen đã hài
    hoà), không có người tham gia ⇒ G2 miễn xét (EXEMPT), miễn phiếu đồng ý, không tuyển người. G3 theo bộ tính Brion
    2013 (PMID 24159078). G6: bộ máy `mo_hinh_mr.py` (IVW tác động ngẫu nhiên nhân tính chính; MR-Egger, trung vị có
    trọng số; F, Q, I²GX), vai cột lấy theo ma trận (ma_bien_the, sai_so_phoi_nhiem, sai_so_ket_cuc). Chuẩn báo cáo
    STROBE-MR 2021 (PMID 34698778). Mọi số liệu là MÔ PHỎNG."""
    import gia_lap_dinh_ky as GL  # noqa: PLC0415 — tránh nhập vòng (GL nhập kich_ban_them)

    p = NGAU_NHIEN_MENDEL
    ten = ("Chỉ số khối cơ thể và huyết áp tâm thu ở người trưởng thành: nghiên cứu ngẫu nhiên Mendel hai mẫu trên "
           "thống kê tóm tắt GWAS")
    kb = _sao(cn, study=f"{GL.TIEN_TO_DE_TAI}NGAU-NHIEN-MENDEL", id_test="cross_sectional_mr", goc="cat_ngang_mo_ta",
              mo_ta=("Ngẫu nhiên Mendel hai mẫu BMI → huyết áp tâm thu — IVW, MR-Egger, trung vị có trọng số "
                     "(STROBE-MR)"),
              topic=ten, tieu_de=ten,
              query_en=('("Mendelian Randomization Analysis"[MeSH] OR "mendelian randomi*"[tiab]) AND ("body mass '
                        'index"[MeSH] OR "body mass index"[tiab] OR BMI[tiab] OR adiposity[tiab]) AND ("blood '
                        'pressure"[MeSH] OR "blood pressure"[tiab] OR hypertension[MeSH] OR hypertension[tiab])'),
              bien_the={"mr": {k: p[k] for k in ("so_snp", "n_phoi_nhiem", "n_ket_cuc", "beta_nhan_qua", "sd_ket_cuc",
                                                 "ty_le_da_hieu", "sd_da_hieu", "hat_giong")}})
    kb["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã dòng dữ liệu (mỗi dòng một SNP)", "", "", "", ""),
            ("snp", "text", "Mã biến thể di truyền (SNP — mã hư cấu của bộ mô phỏng)", "", "", "", ""),
            ("alen_hieu_ung", "text", "Alen hiệu ứng (alen tăng BMI sau hài hoà; một chữ A/C/G/T)", "", "", "", ""),
            ("alen_khac", "text", "Alen còn lại (một chữ A/C/G/T)", "", "", "", ""),
            ("eaf", "text", "Tần số alen hiệu ứng", "", "number", "0", "1"),
            ("beta_x", "text", "β SNP–BMI (độ lệch chuẩn BMI trên mỗi alen hiệu ứng)", "", "number", "-1", "1"),
            ("se_x", "text", "Sai số chuẩn của β SNP–BMI", "", "number", "0", "1"),
            ("beta_y", "text", "β SNP–huyết áp tâm thu (mmHg trên mỗi alen hiệu ứng)", "", "number", "-5", "5"),
            ("se_y", "text", "Sai số chuẩn của β SNP–huyết áp tâm thu (mmHg)", "", "number", "0", "5")],
        "ma_tran": [
            ("1", "hiệu ứng nhân quả của BMI lên huyết áp tâm thu", "ket_cuc_chinh", "beta_y", "lien_tuc", "Y1",
             "β SNP–huyết áp tâm thu từ thống kê tóm tắt GWAS UK Biobank (Evangelou 2018, PMID 30224653)",
             "SAP §4 ngẫu nhiên Mendel (IVW)"),
            ("1", "sai số chuẩn của β SNP–huyết áp tâm thu", "sai_so_ket_cuc", "se_y", "lien_tuc", "Y2",
             "Sai số chuẩn của β SNP–huyết áp tâm thu (cùng GWAS)", "SAP §4 trọng số nghịch đảo phương sai"),
            # STROBE-MR 4d: dòng «Biến độc lập (phơi nhiễm…)» của đề cương in khái niệm này — nêu phơi nhiễm và cách đo,
            # không chép khái niệm của kết cục
            ("1", "chỉ số khối cơ thể do di truyền, đo bằng β SNP–BMI của GWAS GIANT 2015", "phoi_nhiem", "beta_x",
             "lien_tuc", "X1",
             "β SNP–BMI từ thống kê tóm tắt GWAS GIANT (Locke 2015, PMID 25673413)", "SAP §4 ngẫu nhiên Mendel"),
            ("1", "sai số chuẩn của β SNP–BMI", "sai_so_phoi_nhiem", "se_x", "lien_tuc", "X2",
             "Sai số chuẩn của β SNP–BMI (cùng GWAS)", "SAP §4 thống kê F, trung vị có trọng số"),
            ("1", "biến thể di truyền làm biến công cụ", "ma_bien_the", "snp", "van_ban", "S1",
             "Mã SNP sau gom cụm và hài hoà alen", "SAP §4 đơn vị phân tích"),
            ("1", "tần số alen hiệu ứng", "mo_ta", "eaf", "lien_tuc", "S2", "GWAS phơi nhiễm",
             "SAP §3 mô tả; §9 độ nhạy"),
            ("1", "alen hiệu ứng", "mo_ta", "alen_hieu_ung", "van_ban", "S3", "GWAS phơi nhiễm, sau hài hoà",
             "SAP §3 mô tả"),
            ("1", "alen còn lại", "mo_ta", "alen_khac", "van_ban", "S4", "GWAS phơi nhiễm, sau hài hoà",
             "SAP §3 mô tả")]}
    g0, g1, g3 = kb["pi"]["G0"], kb["pi"]["G1"], kb["pi"]["G3"]
    ket_cuc = "Hiệu ứng nhân quả của chỉ số khối cơ thể lên huyết áp tâm thu"
    do_kc = ("Thay đổi huyết áp tâm thu (mmHg) trên mỗi độ lệch chuẩn BMI tăng do di truyền — ước lượng nghịch đảo "
             "phương sai (IVW) từ các SNP liên quan BMI")
    moc = "Huyết áp tâm thu đo lúc vào UK Biobank (thống kê tóm tắt GWAS — không theo dõi người)"
    quan_the = ("Người trưởng thành tổ tiên châu Âu trong hai GWAS công bố: GIANT 2015 (BMI) và UK Biobank (huyết áp "
                "tâm thu)")
    g0.pop("descriptive_justification", None)
    g0.update({
        "population": quan_the,
        "intervention": ("Phơi nhiễm: chỉ số khối cơ thể (BMI) cao hơn do di truyền — đại diện bằng các SNP liên quan "
                         "BMI ở mức toàn hệ gen"),
        "comparison": "BMI thấp hơn do di truyền (so sánh theo mỗi độ lệch chuẩn BMI)",
        "outcomes": ["Huyết áp tâm thu (mmHg) — hiệu ứng nhân quả trên mỗi độ lệch chuẩn BMI",
                     "Đa hiệu ngang có hướng (hệ số chặn MR-Egger) và không đồng nhất giữa các SNP (Q Cochran)"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": "BMI không có hiệu ứng nhân quả lên huyết áp tâm thu (ước lượng β IVW bằng 0)",
        "hypothesis_h1": "BMI có hiệu ứng nhân quả lên huyết áp tâm thu (ước lượng β IVW khác 0)",
        "expected_direction": "BMI cao hơn do di truyền làm tăng huyết áp tâm thu",
        "test_type": "superiority", "question_type": "harm",
        "finer_feasible": vi("Đạt — thống kê tóm tắt của hai GWAS đã công bố, tải được công khai; phân tích trên máy "
                             "đơn vị trong 4 tháng"),
        "finer_interesting": vi("Đạt — béo phì và tăng huyết áp cùng gặp nhiều ở người khám ngoại trú"),
        "finer_novel": vi("Đạt — ước lượng hai mẫu với bộ SNP độc lập của GWAS BMI lớn và GWAS huyết áp UK Biobank, "
                          "kèm phân tích bổ sung dưới giả định khác về đa hiệu (theo nền bằng chứng G0)"),
        "finer_ethical": vi("Đạt — chỉ dùng thống kê tóm tắt công bố, không có dữ liệu cá thể"),
        "finer_relevant": vi("Đạt — độ lớn hiệu ứng nhân quả giúp tư vấn giảm cân để hạ huyết áp ở phòng khám"),
        "novelty_justification": vi("Ước lượng nhân quả đã công bố khác nhau theo bộ SNP và phương pháp; Lyall 2017 "
                                    "(PMID 28678979) dùng dữ liệu cá thể một mẫu — cần ước lượng hai mẫu trên thống "
                                    "kê tóm tắt kèm đánh giá đa hiệu"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; ngẫu nhiên "
                                          "Mendel trên thống kê tóm tắt công bố, không tuyển người")})
    muc_bt = {
        "cong_cu_di_truyen": (
            "SNP liên quan BMI ở mức toàn hệ gen (p < 5 × 10⁻⁸) trong GWAS GIANT 2015 (Locke 2015, PMID 25673413: 97 "
            "locus, giải thích khoảng 2,7% biến thiên BMI); gom cụm loại mất cân bằng liên kết (r² < 0,001 trong cửa "
            "sổ 10.000 kb, giữ SNP có p nhỏ nhất); không chọn SNP sau khi xem liên quan với kết cục"),
        "nguon_du_lieu": (
            "Phân tích hồi cứu một lần trên thống kê tóm tắt GWAS công bố, không có dữ liệu cá thể: phơi nhiễm từ "
            "GIANT 2015 (tới 339.224 người tham gia được phân tích, tổ tiên châu Âu, PMID 25673413); kết cục từ GWAS "
            "huyết áp tâm thu UK Biobank (458.577 người tham gia được phân tích, tổ tiên châu Âu, Evangelou 2018, PMID "
            "30224653). Hai mẫu cùng tổ tiên; GIANT 2015 không gồm người UK Biobank nên không chồng lấn mẫu"),
        # 10/12/2026 (lượt trọn vòng 8, K18 STROBE 2007 13a = STROBE-MR 10a «numbers of individuals at each stage»):
        # nêu số người ĐƯỢC PHÂN TÍCH ở từng GWAS nguồn — luồng §1 của bản thảo đếm SNP, không đếm người
        "gia_dinh_iv": (
            "Ba giả định biến công cụ: (1) liên quan — thống kê F từng SNP, cảnh báo khi F < 10 (Burgess & Thompson "
            "2011, PMID 21414999); (2) độc lập với nhiễu — hai GWAS đã hiệu chỉnh thành phần chính, cùng tổ tiên; "
            "(3) loại trừ (không đa hiệu ngang) — hệ số chặn MR-Egger (Bowden 2015, PMID 26050253), Q Cochran, so "
            "IVW với trung vị có trọng số (Bowden 2016, PMID 27061298); I²GX đánh giá giả định NOME (Bowden 2016, "
            "PMID 27616674)"),
        "phuong_phap_chinh": (
            "Phân tích chính: IVW tác động ngẫu nhiên nhân tính (Burgess 2013, PMID 24114802). Phân tích bổ sung: "
            "MR-Egger và trung vị có trọng số; ước lượng trình bày trên mỗi độ lệch chuẩn BMI kèm KTC 95%")}
    n_kc = f"{p['n_ket_cuc']:,}".replace(",", ".")  # nhóm nghìn kiểu Việt (K11)
    g1.update({
        "design_rationale": vi("Câu hỏi nhân quả (G0 harm) mà phơi nhiễm BMI không phân bổ ngẫu nhiên được và liên "
                               "quan quan sát bị nhiễu bởi lối sống — ngẫu nhiên Mendel dùng biến thể di truyền (phân "
                               "bố ngẫu nhiên khi thụ thai) làm biến công cụ; hai mẫu trên thống kê tóm tắt GWAS công "
                               "bố"),
        "objectives": ["Ước lượng hiệu ứng nhân quả của chỉ số khối cơ thể lên huyết áp tâm thu bằng ngẫu nhiên Mendel "
                       "hai mẫu trên thống kê tóm tắt GWAS công bố"],
        # STROBE-MR 3: nêu ngẫu nhiên Mendel chỉ ước tính nhân quả DƯỚI các giả định riêng (lượt 6, K17 đề cương nộp)
        "research_question": ("Ở người trưởng thành tổ tiên châu Âu, BMI cao hơn do di truyền có làm tăng huyết áp tâm "
                              "thu không, và tăng bao nhiêu mmHg trên mỗi độ lệch chuẩn BMI, khi ước tính nhân quả "
                              "dưới ba giả định biến công cụ (liên quan, độc lập, loại trừ)?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục"},
        "secondary_outcomes": ["Đa hiệu ngang có hướng (hệ số chặn MR-Egger)",
                               "Không đồng nhất giữa các SNP (Q Cochran)"],
        "population": quan_the,
        "inclusion_criteria": ["SNP liên quan BMI đạt p < 5 × 10⁻⁸ trong GWAS phơi nhiễm",
                               "SNP độc lập sau gom cụm (r² < 0,001 trong cửa sổ 10.000 kb)",
                               "SNP có trong GWAS kết cục và hài hoà được alen"],
        "exclusion_criteria": ["SNP palindrome không xác định được mạch (tần số alen gần 0,5)",
                               "SNP không có trong GWAS kết cục (không thay bằng SNP đại diện)"],
        "setting": ("Thống kê tóm tắt GWAS công bố (GIANT 2015; UK Biobank) — phân tích tại phòng khám ngoại trú bệnh "
                    "viện (đơn vị chủ trì)"),
        "study_period": "2027-03 đến 2027-06",
        "intervention_or_exposure": ("Phơi nhiễm: BMI (mỗi độ lệch chuẩn) do di truyền; biến công cụ là các SNP liên "
                                     "quan BMI"),
        "comparator": "Không áp dụng — ngẫu nhiên Mendel so sánh theo liều (mỗi độ lệch chuẩn BMI)",
        "recruitment_strategy": ("Không tuyển người — chọn SNP theo luồng định trước (ngưỡng toàn hệ gen, gom cụm, hài "
                                 "hoà alen) từ thống kê tóm tắt công bố"),
        "follow_up_schedule": "Không theo dõi — thống kê tóm tắt GWAS",
        "estimand": {"population": quan_the,
                     "treatment_condition": "BMI cao hơn 1 độ lệch chuẩn suốt đời do di truyền so với BMI tham chiếu",
                     "variable": "Huyết áp tâm thu (mmHg)",
                     "intercurrent_events_strategy": "Không áp dụng (thống kê tóm tắt, một lần đo trong GWAS)",
                     "population_summary_measure": "Hiệu ứng nhân quả (mmHg trên mỗi SD BMI) — IVW kèm KTC 95%"},
        "background_problem": vi("Béo phì và tăng huyết áp cùng gặp nhiều ở người khám ngoại trú; liên quan quan sát "
                                 "giữa BMI và huyết áp có thể bị nhiễu bởi lối sống và điều kiện kinh tế–xã hội, nên "
                                 "chưa rõ giảm BMI làm giảm huyết áp bao nhiêu — con số này cần cho tư vấn giảm cân "
                                 "tại phòng khám"),
        # câu bằng chứng chép đúng số trong tóm tắt PubMed (PMID 28678979, JAMA Cardiol 2017) — kho A12
        "evidence_summary": ("Nghiên cứu ngẫu nhiên Mendel trên 119.859 người tham gia UK Biobank (PMID 28678979) dùng "
                             "điểm nguy cơ di truyền gồm 93 SNP liên quan BMI: mỗi độ lệch chuẩn BMI cao hơn do di "
                             "truyền đi kèm huyết áp tâm thu cao hơn 1,65 mmHg (KTC 95% 0,78–2,52 mmHg)"),
        # «Khoảng trống» nêu thẳng (STROBE 2007 mục 2 — lý do thực hiện); KHÔNG khẳng định «chưa có nghiên cứu nào»
        "knowledge_gap": vi("Khoảng trống cần lấp: ước lượng nhân quả đã công bố khác nhau theo bộ SNP và phương pháp; "
                            "cần ước lượng hai mẫu với bộ SNP độc lập của GWAS BMI lớn và GWAS huyết áp tâm thu UK "
                            "Biobank, kèm phân tích bổ sung dưới giả định khác về đa hiệu"),
        "benefit_risk_rationale": ("Không có người tham gia, không can thiệp — chỉ dùng thống kê tóm tắt công bố, "
                                   "không có nguy cơ cho cá nhân"),
        "study_schema_timeline": ("Tải thống kê tóm tắt hai GWAS → chọn SNP (ngưỡng toàn hệ gen, gom cụm) → hài hoà "
                                  "alen → IVW, MR-Egger, trung vị có trọng số"),
        "intervention_dose_adherence": "N/A — không có can thiệp, không có người tham gia",
        "stopping_rescue_rules": "N/A — không có người tham gia, không can thiệp",
        "critical_to_quality": ("Hài hoà alen đúng mạch giữa hai GWAS; ngưỡng chọn SNP định trước; hai GWAS cùng tổ "
                                "tiên, không chồng lấn mẫu"),
        "monitoring_plan": "Hai người kiểm độc lập bảng SNP sau hài hoà alen trước khi khoá dữ liệu",
        "data_collection_method": ("Tải thống kê tóm tắt công bố của hai GWAS (β, sai số chuẩn, alen hiệu ứng, tần số "
                                   "alen) từ kho dữ liệu công khai; chọn SNP và hài hoà alen bằng kịch bản phân tích; "
                                   "không thu thập dữ liệu trên người"),
        "sampling_design": ["khac:chọn SNP theo luồng định trước (ngưỡng toàn hệ gen, gom cụm, hài hoà alen)"],
        "bias_controls": [
            {"sai_lech": "Sai lệch do công cụ yếu (weak instrument bias)",
             "bien_phap": ("Chỉ dùng SNP đạt ngưỡng toàn hệ gen; báo thống kê F từng SNP; hai GWAS không chồng lấn "
                           "mẫu"),
             "chieu": ("Khi mẫu phơi nhiễm độc lập với mẫu kết cục, công cụ yếu kéo ước lượng về phía 0 (Pierce & "
                       "Burgess 2013, PMID 23863760)")},
            {"sai_lech": "Sai lệch do đa hiệu ngang (vi phạm giả định loại trừ)",
             "bien_phap": "Đặt MR-Egger và trung vị có trọng số cạnh IVW; báo Q Cochran và hệ số chặn MR-Egger",
             "chieu": "Đa hiệu có hướng dương làm ước lượng IVW cao hơn hiệu ứng nhân quả thật"},
            # phân tầng quần thể là NHIỄU của liên quan SNP–tính trạng (STROBE 9: nguồn + biện pháp cùng dòng)
            {"sai_lech": "Nhiễu do phân tầng quần thể",
             "bien_phap": ("Kiểm soát bằng hai GWAS cùng tổ tiên châu Âu, đã hiệu chỉnh thành phần chính di "
                           "truyền"),
             "chieu": "Có thể lệch theo cả hai chiều tuỳ cấu trúc quần thể còn sót"}],
        "risk_register": [
            {"id": "R1", "loai": "Nguồn dữ liệu", "rui_ro": "Kho thống kê tóm tắt đổi phiên bản hoặc ngừng cung cấp",
             "giam_thieu": "Tải và lưu bản thống kê tóm tắt kèm mã băm ngay khi bắt đầu",
             "capa": "Ghi phiên bản thay thế và báo cáo sai lệch so với đề cương", "chu_nhan": "Quản lý dữ liệu",
             "xac_suat": "Thấp", "tac_dong": "Trung bình", "trang_thai": "Mở"},
            {"id": "R2", "loai": "Sai lệch", "rui_ro": "Đa hiệu ngang hoặc công cụ yếu làm lệch ước lượng chính",
             "giam_thieu": "Áp dụng đúng các biện pháp trong bảng kiểm soát sai lệch của đề cương",
             "capa": "Đặt cạnh MR-Egger và trung vị có trọng số; nêu chiều sai lệch ở phần hạn chế",
             "chu_nhan": "Nhà phương pháp", "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"},
            {"id": "R3", "loai": "Phân tích số liệu", "rui_ro": "Hài hoà alen sai mạch làm đổi dấu β của một số SNP",
             "giam_thieu": "Hai người kiểm độc lập bảng hài hoà; loại SNP palindrome không xác định được mạch",
             "capa": "Chạy lại phân tích sau khi sửa bảng hài hoà; ghi vào nhật ký sai lệch",
             "chu_nhan": "Thống kê viên", "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"}],
        "bien_the_thiet_ke": {
            "ma": "mendelian_randomization",
            "ly_do": ("Câu hỏi nhân quả về một phơi nhiễm không phân bổ ngẫu nhiên được (BMI) — biến thể di truyền làm "
                      "biến công cụ tránh nhiễu do lối sống; thống kê tóm tắt GWAS công bố đủ lớn nên dùng thiết kế "
                      "hai mẫu"),
            **muc_bt,
            "co_mau": {
                "phuong_phap": ("Lực của ngẫu nhiên Mendel theo Brion 2013 (PMID 24159078): một công cụ tổng hợp, kết "
                                "cục liên tục, α hai phía 0,05; n là cỡ mẫu GWAS kết cục"),
                "nguon": ("ρ² = 0,027 — các SNP giải thích khoảng 2,7% biến thiên BMI (Locke 2015, PMID 25673413); "
                          "hiệu ứng cần phát hiện 1,65 mmHg trên mỗi SD BMI (Lyall 2017, PMID 28678979); độ lệch "
                          "chuẩn huyết áp tâm thu 20 mmHg là giả định của chủ nhiệm, chưa có nguồn cho đúng quần thể "
                          "GWAS"),
                "ket_qua": (f"{n_kc} người ở GWAS kết cục (Evangelou 2018, PMID 30224653): lực 100,0% để "
                            "phát hiện 1,65 mmHg trên mỗi SD BMI"),
                "tham_so": {"r2_xz": p["r2_xz"], "beta_yx": p["beta_nhan_qua"], "var_x": 1,
                            "var_y": p["sd_ket_cuc"] ** 2, "alpha": 0.05, "luc": 0.80, "n": p["n_ket_cuc"],
                            "ket_cuc": "lien_tuc"}}}})
    # khung vượt trội: G0 khai H0/H1 cho hiệu ứng nhân quả và N do lực của bộ tính Brion 2013 quyết định (không phải độ
    # chính xác của một tỷ lệ — mã chuỗi cắt ngang giữ «descriptive_precision» thì G0 ≠ G3, chặn ký G4)
    g3.update({"dropout": 0.0, "powered_for_outcome": ket_cuc, "confirmed_n": p["n_ket_cuc"],
               "hypothesis_type": "superiority",
               "prevalence_source": vi("Công thức ước lượng một tỷ lệ của mã chuỗi cắt ngang chỉ để đối chiếu — lực "
                                       "theo bộ tính ngẫu nhiên Mendel Brion 2013 (PMID 24159078) khai ở "
                                       "gate_params.G1.bien_the_thiet_ke.co_mau"),
               "dropout_source": ("Không áp dụng — thống kê tóm tắt GWAS đã công bố, không mất người tham gia; SNP "
                                  "không dùng được báo ở luồng chọn SNP"),
               "software": "run_g3_auto.py (bộ tính ngẫu nhiên Mendel, Brion 2013)",
               "confirmed_n_method": vi(f"{n_kc} người là cỡ mẫu GWAS kết cục đã công bố (Evangelou 2018, "
                                        "PMID 30224653); lực theo Brion 2013 khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau")})
    kb["ho_so_tron_vong"] = _ho_so_mr(cn["ho_so_tron_vong"], vi)
    return kb


def _ho_so_mr(goc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:
    """Hồ sơ trọn vòng (G2 → G10) của ngẫu nhiên Mendel — sao từ hồ sơ cắt ngang mô tả, ghi đè phần nói về thiết kế,
    người tham gia và kết quả."""
    from gia_lap_kich_ban_them import _ky_g2, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    hs = copy.deepcopy(goc)
    hs["G2"] = {"protocol_version": "1.0", "public_title": "Chỉ số khối cơ thể và huyết áp tâm thu: ngẫu nhiên Mendel",
                "health_condition": "Tăng huyết áp nguyên phát (ICD-10 I10); béo phì (ICD-10 E66)",
                "recruitment_mode": "NOT_APPLICABLE", "registration_required": False, "icf_waiver_requested": True}
    hs["ky_G2"] = _ky_g2("NOT_APPLICABLE", "NOT_REQUIRED", mien_icf=True, quyet_dinh="EXEMPT")
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Không áp dụng — không có người tham gia, không có can thiệp (thống kê tóm tắt GWAS công bố)",
        vi("Không áp dụng — ngẫu nhiên Mendel thay hiệu chỉnh nhiễu bằng biến công cụ di truyền; không chọn hiệp biến"),
        ("Ba giả định biến công cụ: F từng SNP (liên quan), hai GWAS cùng tổ tiên đã hiệu chỉnh thành phần chính (độc "
         "lập), hệ số chặn MR-Egger và Q Cochran (loại trừ); I²GX cho giả định NOME của MR-Egger"),
        # «Không áp dụng» (không «Không có nhóm nhỏ tiền định»): nhãn SAP §7 «Nhóm nhỏ tiền định: Không có …» bộ kiểm
        # K17 không đọc là phủ định ⇒ STROBE 7 đòi biến điều chỉnh tác động cho một đề tài không phân nhóm
        "Không áp dụng — thống kê tóm tắt không có dữ liệu cá thể để phân nhóm",
        "Chỉ SNP có tần số alen hiệu ứng ≥ 0,2")
    ts_mr = {"loai_dac_thu": "mr", "snp": "snp", "beta_x": "beta_x", "se_x": "se_x", "beta_y": "beta_y",
             "se_y": "se_y", "eaf": "eaf", "so_lan_bootstrap": 1000}
    # MR-Egger và trung vị có trọng số do CÙNG bộ máy MT1_chinh xuất ⇒ neo thêm «MR-Egger» phủ mệnh đề «phân tích bổ
    # sung» ở SAP §4/§18 (hop_dong_sap.menh_de_phan_tich_phu), không dựng mục đặc tả chạy lại lần hai
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4> | MR-Egger",
                 "mo_ta": "Ngẫu nhiên Mendel hai mẫu BMI → huyết áp tâm thu: IVW + MR-Egger + trung vị có trọng số",
                 "tham_so": ts_mr},
                {"id": "DN_eaf", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Chỉ SNP có tần số alen hiệu ứng ≥ 0,2",
                 "mo_ta": "Độ nhạy: chỉ SNP có tần số alen hiệu ứng ≥ 0,2", "ke_thua": True,
                 "tham_so": {"loc": "eaf >= 0.2"}}]
    dv = "mmHg trên mỗi SD BMI (KTC 95%)"
    hs["dien_giai"] = {
        "bang": [_dong("Huyết áp tâm thu — IVW (phân tích chính)", dv, "mr_ivw", "G6",
                       "Hiệu ứng nhân quả ước lượng khi mọi SNP là công cụ hợp lệ"),
                 _dong("Huyết áp tâm thu — MR-Egger (độ dốc)", dv, "mr_egger", "G6",
                       "Cho phép đa hiệu có hướng (giả định InSIDE); kém chính xác hơn IVW"),
                 _dong("Huyết áp tâm thu — trung vị có trọng số", dv, "mr_trung_vi", "G6",
                       "Đúng khi ≥ 50% trọng số đến từ SNP hợp lệ"),
                 _dong("Độ nhạy: SNP có tần số alen hiệu ứng ≥ 0,2", dv, "mr_ivw", "G6_DN_eaf",
                       "Gần ước lượng chính nếu SNP tần số thấp không làm lệch kết quả")],
        # lượt 7 (K18 STROBE 20 cắt ngang, STROBE-MR 16b): ước lượng nhân quả nêu kèm điều kiện giả định, không «làm
        # tăng» trơn
        "muc_2": ("Dưới ba giả định biến công cụ, trên {mr_n_snp} SNP làm biến công cụ, ước lượng nhân quả IVW là "
                  "huyết áp tâm thu cao hơn {mr_ivw} mmHg trên mỗi độ lệch chuẩn BMI cao hơn do di truyền (KTC 95% "
                  "{mr_ivw_duoi} đến {mr_ivw_tren}; p {mr_ivw_p}). Hai phân tích "
                  "bổ sung cùng chiều: trung vị có trọng số {mr_trung_vi} mmHg (KTC 95% {mr_trung_vi_duoi} đến "
                  "{mr_trung_vi_tren}) và MR-Egger {mr_egger} mmHg (KTC 95% {mr_egger_duoi} đến {mr_egger_tren}). Hệ "
                  "số chặn MR-Egger {mr_chan} (KTC 95% {mr_chan_duoi} đến {mr_chan_tren}; {mr_p_chan}) và Q Cochran "
                  "{mr_q} ({mr_p_q}) là căn cứ đánh giá đa hiệu ngang có hướng. Công cụ đủ mạnh: F trung bình "
                  "{mr_f_tb}, thấp nhất {mr_f_min}, {mr_f_duoi} dưới ngưỡng {mr_nguong_f}; I²GX = {mr_i2gx}. Về ý "
                  "nghĩa lâm sàng: ước lượng là hiệu ứng của chênh lệch BMI suốt đời do di truyền, không phải hiệu "
                  "quả của giảm cân trong vài tháng."),
        "muc_3": ("Lyall và cộng sự (2017) dùng điểm nguy cơ di truyền 93 SNP trên 119.859 người UK Biobank và báo "
                  "huyết áp tâm thu cao hơn 1,65 mmHg (KTC 95% 0,78–2,52) trên mỗi độ lệch chuẩn BMI (PMID 28678979). "
                  "Nghiên cứu đó dùng dữ liệu cá thể một mẫu, còn nghiên cứu này dùng thống kê tóm tắt hai mẫu và bộ "
                  "SNP của GIANT 2015, nên hai ước lượng không trùng hoàn toàn quần thể và cách chọn công cụ."),
        "muc_4": ("Điểm mạnh: công cụ di truyền tránh nhiễu do lối sống của liên quan quan sát, hai GWAS lớn cùng tổ "
                  "tiên và không chồng lấn mẫu, phân tích chính và bổ sung định trước trong SAP đã khoá. Hạn chế: ba "
                  "giả định biến công cụ không kiểm định trực tiếp được — đa hiệu ngang có hướng làm lệch IVW theo "
                  "dấu của hệ số chặn MR-Egger, nên đặt cạnh MR-Egger và trung vị có trọng số; công cụ yếu trong "
                  "thiết kế hai mẫu kéo ước lượng về phía không (Pierce & Burgess 2013); ước lượng phản ánh chênh "
                  "lệch BMI suốt đời, có thể lớn hơn hiệu quả của giảm cân ngắn hạn; hai GWAS đều là người tổ tiên "
                  "châu Âu nên chưa khái quát trực tiếp sang quần thể người Việt Nam (khác tổ tiên)."),
        "muc_5": ("Hàm ý cho thực hành: nếu ba giả định biến công cụ thoả, kết quả ủng hộ quan hệ nhân quả giữa BMI và "
                  "huyết áp tâm thu, là căn cứ cho tư "
                  "vấn kiểm soát cân nặng ở người tăng huyết áp. Hướng tiếp: ngẫu nhiên Mendel trên GWAS quần thể Đông "
                  "Á và thử nghiệm can thiệp giảm cân có đo huyết áp.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trên {mr_n_snp} SNP làm biến công cụ, ước lượng nhân quả IVW là huyết áp "
                                            "tâm thu cao hơn {mr_ivw} mmHg trên mỗi độ lệch chuẩn BMI cao hơn do di "
                                            "truyền (KTC 95% {mr_ivw_duoi} đến {mr_ivw_tren})."),
        # G7-AUTO-10 (lượt 7): Kết luận phải nhắc kết cục chính đã chốt
        r"^conclusions?$|2.3 cau tom tat": ("Hiệu ứng nhân quả của chỉ số khối cơ thể lên huyết áp tâm thu, ước "
                                            "tính dưới ba giả định biến công cụ, là {mr_ivw} mmHg trên mỗi độ lệch "
                                            "chuẩn BMI (IVW); MR-Egger và trung vị có trọng số cùng chiều."),
        r"khong chua ket cuc phu": ("Hệ số chặn MR-Egger và Q Cochran báo cùng kết cục chính ở trên, trong câu về giả "
                                    "định biến công cụ"),
        r"khong chay gan da tri": ("Không gán đa trị — phân tích chỉ gồm SNP có đủ β và sai số chuẩn ở cả hai GWAS (ca "
                                   "đầy đủ), khớp SAP §6"),
        r"giai thich sinh hoc": ("Mô mỡ tăng hoạt hoá hệ thần kinh giao cảm và hệ renin–angiotensin–aldosteron; nghiên "
                                 "cứu này không đo trực tiếp các cơ chế đó"),
        r"diem manh khac": "Phân tích chính và hai phương pháp bổ sung đều định trước trong kế hoạch phân tích",
        r"phan tich so sanh khi co ket qua": ("Đối chiếu ở đoạn so sánh với Lyall 2017 (PMID 28678979)"),
        r"mesh terms": ("Mendelian Randomization Analysis; Body Mass Index; Blood Pressure; Hypertension; Genome-Wide "
                        "Association Study")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["tac_gia_G7"] = {**hs["tac_gia_G7"],
                        "author_contributions": ("Tác giả 1: ý tưởng, thiết kế, chọn SNP, viết bản thảo; Tác giả 2: kế "
                                                 "hoạch phân tích, phân tích số liệu, duyệt bản thảo (CRediT)"),
                        "data_sharing_statement": ("Thống kê tóm tắt GWAS dùng trong nghiên cứu đã công bố công khai "
                                                   "(GIANT 2015; UK Biobank); bảng SNP sau hài hoà alen, mã phân tích "
                                                   "và từ điển dữ liệu được cung cấp theo yêu cầu gửi tác giả liên "
                                                   "lạc")}
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": "Chỉ số khối cơ thể và huyết áp tâm thu: nghiên cứu ngẫu nhiên Mendel hai mẫu",
        "thiet_ke": "Ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt GWAS",
        "ly_do": ("Luồng chọn SNP định trước, IVW {mr_ivw} mmHg (KTC 95% {mr_ivw_duoi} đến {mr_ivw_tren}) kèm "
                  "MR-Egger và trung vị có trọng số. Cần trình bày rõ hơn theo STROBE-MR."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — dữ liệu", "Ghi rõ phiên bản và nơi tải thống kê tóm tắt của hai GWAS (STROBE-MR "
                                                "mục 5)")],
        "cau_hoi": ["Bộ SNP có loại SNP liên quan trực tiếp huyết áp (đa hiệu ngang) trước khi phân tích không?",
                    "Độ lệch chuẩn huyết áp tâm thu dùng cho tính lực lấy từ đâu?"],
        "checklist": "STROBE-MR 2021",
        "checklist_dat": "18/20 mục (90%)",
        "checklist_thieu": "mục 5 (nơi lấy thống kê tóm tắt), mục 4c (luồng chọn SNP)"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, quản lý dữ liệu",
        "budget": "Kinh phí đơn vị cấp cho phân tích (không thu thập dữ liệu)",
        "bias_risks": "Công cụ yếu; đa hiệu ngang; phân tầng quần thể; hài hoà alen sai mạch",
        "bias_controls": ("Ngưỡng toàn hệ gen và báo F; MR-Egger, trung vị có trọng số, Q Cochran; hai GWAS cùng tổ "
                          "tiên, không chồng lấn; hai người kiểm bảng hài hoà"),
        "timeline": "6 tháng: chuẩn bị 1 tháng; tải và hài hoà dữ liệu 1 tháng; phân tích 2 tháng; viết 2 tháng",
        "literature_review": ("Lyall 2017 (PMID 28678979) ước lượng ngẫu nhiên Mendel trên dữ liệu cá thể UK Biobank; "
                              "GWAS BMI (Locke 2015, PMID 25673413) và GWAS huyết áp (Evangelou 2018, PMID 30224653) "
                              "cung cấp thống kê tóm tắt cho thiết kế hai mẫu"),
        "theoretical_framework_not_applicable": ("Nghiên cứu ngẫu nhiên Mendel — khung là lý thuyết biến công cụ (ba "
                                                 "giả định) chứ không phải khung lý thuyết hành vi; mục tiêu là ước "
                                                 "lượng hiệu ứng nhân quả"),
        "literature_consensus": "BMI cao hơn do di truyền đi kèm huyết áp tâm thu cao hơn (PMID 28678979)",
        "literature_disagreements": "Độ lớn ước lượng khác nhau theo bộ SNP, quần thể và phương pháp xử lý đa hiệu",
        "summary": ("Bối cảnh: liên quan quan sát giữa BMI và huyết áp bị nhiễu bởi lối sống. Mục tiêu: ước lượng hiệu "
                    "ứng nhân quả của BMI lên huyết áp tâm thu. Phương pháp: ngẫu nhiên Mendel hai mẫu trên thống kê "
                    "tóm tắt GWAS; IVW chính, MR-Egger và trung vị có trọng số bổ sung."),
        "pilot": "Không áp dụng — không thu thập dữ liệu; chạy thử kịch bản hài hoà alen trên 5 SNP",
        "safety_plan": "Không có người tham gia, không can thiệp — không có kế hoạch an toàn cho người tham gia",
        # STROBE-MR 15: hạn chế phải xét tính hợp lệ của giả định biến công cụ (vi phạm do đa hiệu)
        "limitations": ("Vi phạm giả định loại trừ do đa hiệu ngang không kiểm định trực tiếp được (chỉ đánh giá "
                        "gián tiếp qua hệ số chặn MR-Egger); quần thể tổ tiên châu Âu; BMI suốt đời")}
    return hs


# ══ LOẠT THỬ NGHIỆM N-of-1 (11/12/2026 — YC-06, biến thể n_of_1) ════════════════════════════════════════════════════
#: 31 người phân tích được theo bộ tính Jiang 2025 (σ = 8 mmHg Bulpitt 1988; ψ = 4 mmHg giả định; k = 3; Δ = 4 mmHg),
#: bù 10% bỏ cuộc ⇒ 35 người tuyển. Mỗi giai đoạn 2 tuần, mỗi chu kỳ một cặp giai đoạn (sáng/tối) thứ tự ngẫu nhiên.
N_CUA_1 = {"n_phan_tich": 31, "n_tuyen": 35, "sd_trong": 8, "sd_tuong_tac": 4, "so_chu_ky": 3, "hieu_ung": 4,
           "tuan_gd": 2}


def _n_cua_1(rct: Dict[str, Any], vi: Callable[[str], str], tt: str) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu
    """LOẠT THỬ NGHIỆM N-of-1 (11/12/2026 — YC-06: dựng kịch bản trọn vòng cho biến thể n_of_1, bác sĩ «Tiếp tục»).

    Chọn giờ uống thuốc hạ áp cho TỪNG người: mỗi người tăng huyết áp ổn định qua 3 chu kỳ, mỗi chu kỳ hai giai đoạn
    2 tuần (uống toàn bộ thuốc buổi sáng · buổi tối) thứ tự ngẫu nhiên trong chu kỳ. Kết cục mỗi chu kỳ là hiệu huyết áp
    tâm trương phòng khám tối − sáng (trường calc, tính sau khoá). Mỗi người MỘT dòng dữ liệu. G6: hiệu từng người (KTC
    t, k − 1 bậc tự do) + hiệu gộp (t một mẫu trên trung bình từng người) + thành phần phương sai — bộ máy
    `mo_hinh_n_cua_1` (Jiang 2025, PMID 40690192; CENT 2015, PMID 25976398). Cùng câu hỏi lâm sàng với kịch bản bắt
    chéo ⇒ dùng lại nền G0 đã lưu của `rct_bat_cheo` (cùng truy vấn). Mọi số liệu là MÔ PHỎNG."""
    p = N_CUA_1
    k = p["so_chu_ky"]
    ck = range(1, k + 1)
    cot_a, cot_b = [f"ha_sang_{j}" for j in ck], [f"ha_toi_{j}" for j in ck]
    hieu = [f"hieu_ck{j}" for j in ck]
    # nền G0 kế thừa đòi CÙNG mã đề tài với kịch bản gốc (`GiaLap.nap_nen_g0`) — như bậc thang kế thừa RCT cụm: chủ đề
    # là của nền, tiêu đề riêng nêu «N-of-1» (CENT 2015 mục 1a)
    bt = _sao(rct, study=f"{tt}RCT-BAT-CHEO", id_test="rct_n_cua_1", goc="rct_nhi_phan", nen_g0_tu="rct_bat_cheo",
              mo_ta="Loạt thử nghiệm N-of-1: 3 chu kỳ sáng/tối thứ tự ngẫu nhiên (chọn giờ uống thuốc hạ áp)",
              topic=("Uống thuốc hạ áp buổi tối so với buổi sáng và huyết áp tâm trương phòng khám ở người tăng huyết "
                     "áp ổn định điều trị ngoại trú: thử nghiệm ngẫu nhiên bắt chéo"),
              tieu_de=("Uống thuốc hạ áp buổi tối so với buổi sáng và huyết áp tâm trương phòng khám ở từng người tăng "
                       "huyết áp ổn định điều trị ngoại trú: loạt thử nghiệm N-of-1 ngẫu nhiên"),
              query_en=('("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing '
                        'time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) '
                        'AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])'),
              bien_the={"n_cua_1": {
                  "cot_a": cot_a, "cot_b": cot_b, "cot_thu_tu": [f"thu_tu_{j}" for j in ck], "calc": hieu,
                  "nen": 86, "hieu_ung": -p["hieu_ung"], "sd_tuong_tac": p["sd_tuong_tac"],
                  "sd_trong": p["sd_trong"], "sd_giua": 7, "khoang": [40, 130], "thieu": 2,
                  "cot_do_du": [f"do_du_ck{j}" for j in ck],
                  "bien_co": {"bien_co_toi": 0.12, "bien_co_sang": 0.08}}})
    bc = ("0, Không | 1, Có", "", "", "")
    bo_bien = [("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
               ("ngay_vao", "text", "Ngày vào nghiên cứu", "", "date_dmy", "", ""),
               ("tuoi", "text", "Tuổi (năm)", "", "integer", "18", "100"),
               ("gioi", "radio", "Giới", "1, Nam | 2, Nữ", "", "", "")]
    for j in ck:
        bo_bien += [
            (f"thu_tu_{j}", "radio", f"Thứ tự được phân bổ ở chu kỳ {j}",
             "1, Tối trước (tối → sáng) | 0, Sáng trước (sáng → tối)", "", "", ""),
            (f"do_du_ck{j}", "radio", f"Đo đủ huyết áp cuối cả hai giai đoạn của chu kỳ {j}",
             "1, Đo đủ | 0, Lỡ hẹn đo (thiếu kết cục chu kỳ)", "", "", ""),
            (f"ha_sang_{j}", "text", f"Huyết áp tâm trương phòng khám cuối giai đoạn uống buổi sáng, chu kỳ {j} (mmHg)",
             "", "integer", "40", "130"),
            (f"ha_toi_{j}", "text", f"Huyết áp tâm trương phòng khám cuối giai đoạn uống buổi tối, chu kỳ {j} (mmHg)",
             "", "integer", "40", "130"),
            (f"hieu_ck{j}", "calc", f"Hiệu huyết áp tâm trương tối − sáng, chu kỳ {j} (mmHg, máy tự tính)",
             f"[ha_toi_{j}] - [ha_sang_{j}]", "", "", "")]
    bo_bien += [
        ("tuan_thu_de_cuong", "radio", "Tuân thủ đề cương (uống ≥ 80% số liều đúng khung giờ ở mọi giai đoạn, không "
         "vi phạm đề cương chính)", *bc),
        ("bien_co_toi", "radio", "Có biến cố bất lợi trong các giai đoạn uống thuốc buổi tối (chóng mặt, hạ huyết áp "
         "tư thế, tiểu đêm tăng)", *bc),
        ("bien_co_sang", "radio", "Có biến cố bất lợi trong các giai đoạn uống thuốc buổi sáng (chóng mặt, hạ huyết áp "
         "tư thế, tiểu đêm tăng)", *bc)]
    kn = "hiệu huyết áp tâm trương phòng khám tối − sáng"
    bt["bien_so"] = {
        "bo_bien": bo_bien,
        # lỡ hẹn đo là thiếu CÓ CHỦ ĐÍCH của đề cương: lần đo chỉ hỏi khi cờ «đo đủ» = 1 (logic nhánh REDCap như
        # `tai_kham_t6` của kịch bản bắt chéo) ⇒ G5 không coi ô trống là truy vấn thiếu trường bắt buộc
        "meta_bien": {c: {"nhanh": f"[do_du_ck{j}] = '1'"}
                      for j in ck for c in (f"ha_sang_{j}", f"ha_toi_{j}")},
        "ma_tran": [
            ("1", kn, "ket_cuc_chinh", hieu[-1], "lien_tuc", "C1",
             f"Hiệu tối − sáng của chu kỳ {k} (chu kỳ cuối): huyết áp tâm trương phòng khám cuối mỗi giai đoạn, trung "
             "bình 2 lần đo sau 5 phút nghỉ, máy đo tự động đã hiệu chuẩn", "SAP §4 kết cục chính — chu kỳ cuối"),
            # chu kỳ sớm hơn: vai «lan_do» theo THỨ TỰ chu kỳ, cùng mục tiêu · khái niệm · kiểu với kết cục chính
            # (`run_g6_auto.ap_n_cua_1` ghép cột chu kỳ từ đây — G6 không đoán theo tên biến)
            *[("1", kn, "lan_do", hieu[j - 1], "lien_tuc", f"C1{chr(64 + j)}", f"Hiệu tối − sáng của chu kỳ {j}",
               f"SAP §4 chu kỳ {j}") for j in range(1, k)],
            *[("1", f"đo đủ kết cục chu kỳ {j}", "mo_ta", f"do_du_ck{j}", "nhi_phan", f"MT{j}",
               f"Phiếu khám cuối chu kỳ {j}", "Mô tả lỡ hẹn đo (CENT 2015 mục 13)") for j in ck],
            ("1", "tuân thủ đề cương", "tuan_thu_de_cuong", "tuan_thu_de_cuong", "nhi_phan", "C3",
             "Tuân thủ đề cương: uống ≥ 80% số liều đúng khung giờ của giai đoạn ở mọi giai đoạn và không vi phạm đề "
             "cương chính", "SAP §9 phân tích theo đề cương"),
            ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "A1", "phiếu", "Đặc điểm nền (Bảng 1)"),
            ("1", "giới", "hiep_bien", "gioi", "nhi_phan", "A2", "phiếu", "Đặc điểm nền (Bảng 1)"),
            ("1", "biến cố bất lợi khi uống thuốc buổi tối (tổn hại)", "ton_hai", "bien_co_toi", "nhi_phan", "S1",
             "phiếu biến cố", "SAP §15 tổn hại"),
            ("1", "biến cố bất lợi khi uống thuốc buổi sáng (tổn hại)", "ton_hai", "bien_co_sang", "nhi_phan", "S2",
             "phiếu biến cố", "SAP §15 tổn hại")]}
    g0, g1, g3 = bt["pi"]["G0"], bt["pi"]["G1"], bt["pi"]["G3"]
    tg = p["tuan_gd"]
    can_thiep = (f"Uống toàn bộ liều thuốc hạ áp đang dùng một lần mỗi ngày vào buổi tối trước khi ngủ (21–23 giờ) "
                 f"trong giai đoạn {tg} tuần của mỗi chu kỳ — cùng thuốc, cùng liều")
    chung = (f"Uống cùng thuốc, cùng liều một lần mỗi ngày vào buổi sáng sau khi thức dậy (6–8 giờ) trong giai đoạn "
             f"{tg} tuần còn lại của mỗi chu kỳ")
    ket_cuc = "Huyết áp tâm trương phòng khám"
    do_kc = ("Trung bình 2 lần đo huyết áp tâm trương phòng khám (mmHg) ở lần khám cuối mỗi giai đoạn; kết cục của "
             "chu kỳ là hiệu tối − sáng")
    moc = f"Cuối mỗi giai đoạn {tg} tuần của {k} chu kỳ (tuần {2 * tg}, {4 * tg} và {6 * tg})"
    g0.update({
        "intervention": can_thiep, "comparison": chung,
        "population": ("Người trưởng thành ≥ 18 tuổi tăng huyết áp nguyên phát ổn định đang dùng một thuốc hạ áp uống "
                       "một lần mỗi ngày, quản lý ngoại trú"),
        "outcomes": [f"{ket_cuc}: hiệu tối − sáng của từng người qua {k} chu kỳ và hiệu trung bình quần thể",
                     "Biến cố bất lợi trong từng điều kiện"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": ("Hiệu trung bình quần thể của huyết áp tâm trương khi uống thuốc buổi tối so với buổi sáng "
                          "bằng 0"),
        "hypothesis_h1": ("Hiệu trung bình quần thể của huyết áp tâm trương khi uống thuốc buổi tối so với buổi sáng "
                          "khác 0"),
        "expected_direction": "Huyết áp tâm trương khi uống buổi tối thấp hơn khi uống buổi sáng ở phần lớn người",
        "novelty_justification": vi("Tổng quan Cochrane 2024 (PMID 38353289) gồm 25 thử nghiệm và rất ít tin cậy vào "
                                    "chứng cứ về khác biệt giữa uống thuốc buổi tối và buổi sáng ở mức nhóm; chưa có "
                                    "loạt thử nghiệm N-of-1 cho biết người nào hưởng lợi khi đổi giờ uống"),
        "registry_overlap_assessment": ("Đã tra WHO ICTRP và ClinicalTrials.gov: có thử nghiệm thời điểm dùng thuốc "
                                        "hạ áp song song và bắt chéo, chưa có loạt thử nghiệm N-of-1 tại Việt Nam"),
        "finer_novel": "Đạt — chưa có loạt thử nghiệm N-of-1 về giờ uống thuốc hạ áp tại Việt Nam",
        "finer_feasible": f"Đạt — mỗi người là đối chứng của chính mình qua {k} chu kỳ nên chỉ cần 35 người"})
    g1.update({
        # CENT 2015 mục 3a: lý do chọn N-of-1 + đặc điểm thiết kế (số chu kỳ, độ dài giai đoạn, rửa thải)
        "design_rationale": vi(f"Câu hỏi là giờ uống nào tốt hơn cho TỪNG người: tăng huyết áp là bệnh mạn ổn định, "
                               f"tác dụng của giờ uống hồi phục sau khi đổi lại và huyết áp đo lặp lại được, nên chọn "
                               f"loạt thử nghiệm N-of-1 — {k} chu kỳ, mỗi chu kỳ hai giai đoạn {tg} tuần (sáng, tối) "
                               f"thứ tự ngẫu nhiên, đo cuối giai đoạn; gộp các người cho hiệu trung bình quần thể"),
        "research_question": ("Ở người tăng huyết áp ổn định điều trị ngoại trú, uống thuốc hạ áp buổi tối so với buổi "
                              "sáng làm huyết áp tâm trương phòng khám của từng người và trung bình quần thể khác bao "
                              "nhiêu?"),
        "background_problem": ("Thời điểm uống thuốc hạ áp một lần mỗi ngày có thể ảnh hưởng mức kiểm soát huyết áp "
                               "nhưng chứng cứ mức nhóm còn mâu thuẫn và đáp ứng có thể khác nhau giữa người"),
        "knowledge_gap": "Thiếu chứng cứ ở mức từng người về giờ uống thuốc hạ áp — thử nghiệm song song chỉ cho hiệu "
                         "trung bình nhóm",
        "evidence_summary": ("Tổng quan Cochrane 2024 (PMID 38353289): 25 thử nghiệm, 3.016 người tăng huyết áp "
                             "nguyên phát; biến cố bất lợi chung RR 0,89 (KTC 95% 0,67–1,20), chứng cứ rất ít tin "
                             "cậy (PMID 38353289); rất ít tin cậy vào chứng cứ rằng uống buổi tối không hơn không kém "
                             "buổi sáng trong hạ huyết áp 24 giờ (PMID 38353289)"),
        "benefit_risk_rationale": ("Cùng thuốc, cùng liều, chỉ đổi giờ uống — nguy cơ thấp (chóng mặt, hạ huyết áp "
                                   "tư thế, tiểu đêm); lợi ích trực tiếp: mỗi người biết giờ uống phù hợp với mình"),
        # MỘT mục tiêu: hiệu từng người và hiệu gộp dùng CHUNG các cột chu kỳ của ma trận (G3-AUTO-19 đòi mỗi mục
        # tiêu có dòng riêng trong ma trận mục tiêu–biến)
        "objectives": [f"Ước lượng hiệu huyết áp tâm trương phòng khám tối − sáng của từng người qua {k} chu kỳ và "
                       "hiệu trung bình quần thể khi gộp loạt thử nghiệm N-of-1"],
        "population": g0["population"],
        # CENT 2015 mục 4a / SPENT 2019 mục 10: bệnh, tiêu chuẩn chẩn đoán, bệnh kèm, điều trị đang dùng đồng thời
        "inclusion_criteria": ["Tuổi ≥ 18",
                               "Tăng huyết áp nguyên phát đã được chẩn đoán theo tiêu chuẩn chẩn đoán của phác đồ tăng "
                               "huyết áp đơn vị đang áp dụng (huyết áp phòng khám ≥ 140/90 mmHg ở ít nhất hai lần "
                               "khám)",
                               "Điều trị nền là đúng một thuốc hạ áp uống một lần mỗi ngày, liều ổn định ≥ 4 tuần",
                               "Có điện thoại di động để nhận nhắc giờ uống thuốc"],
        "exclusion_criteria": ["Làm việc ca đêm",
                               "Tăng huyết áp thứ phát hoặc tăng huyết áp áo choàng trắng đã được chẩn đoán theo "
                               "kết luận của bác sĩ chuyên khoa tim mạch hoặc nội tiết trên giấy ra viện, phiếu khám "
                               "chuyên khoa",
                               "Bệnh kèm dự kiến phải đổi thuốc hạ áp trong 14 tuần (suy tim mất bù, bệnh thận mạn "
                               "đang lọc máu); bệnh kèm khác được ghi nhận lúc vào, không loại trừ",
                               "Thuốc đang dùng đồng thời làm thay đổi huyết áp (thuốc chống viêm không steroid hằng "
                               "ngày, corticoid toàn thân); thuốc khác ghi nhận lúc vào và giữ nguyên trong thời gian "
                               "nghiên cứu",
                               "Đang mang thai (theo khai báo của người bệnh)",
                               "Dự kiến chuyển nơi điều trị trong 14 tuần"],
        # 15/12/2026 (CONSORT-Outcomes 2022): chỉ số phân tích + cách tổng hợp của kết cục chính do PI chốt ở G1
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc, "type": "liên tục",
                            "analysis_metric": "giá trị cuối mỗi giai đoạn; kết cục của chu kỳ là hiệu tối − sáng",
                            "aggregation": "trung bình hiệu tối − sáng qua các chu kỳ"},
        "secondary_outcomes": [f"Biến cố bất lợi trong từng điều kiện (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng), "
                               f"đánh giá tại tuần "
                               f"{', '.join(str(j * tg) for j in range(1, 2 * k))} và {2 * k * tg} (lần khám cuối "
                               f"mỗi giai đoạn)"],
        "estimand": {"population": "Người tăng huyết áp ổn định điều trị ngoại trú đủ tiêu chuẩn",
                     "treatment_condition": "Uống thuốc hạ áp buổi tối so với buổi sáng",
                     "variable": "Hiệu huyết áp tâm trương phòng khám tối − sáng của mỗi chu kỳ",
                     "population_summary_measure": "Hiệu trung bình quần thể (tối − sáng) và hiệu của từng người",
                     "intercurrent_events_strategy": ("Treatment-policy cho đổi liều hoặc đổi thuốc; người thiếu hiệu "
                                                      "ở một chu kỳ không vào phân tích chính (ca đầy đủ)")},
        "intervention_or_exposure": can_thiep, "comparator": chung,
        "intervention_dose_adherence": ("Một lần mỗi ngày đúng khung giờ của giai đoạn; tuân thủ đo bằng đếm viên "
                                        "thuốc còn lại và nhật ký giờ uống thuốc cuối mỗi giai đoạn"),
        # CENT 2015 mục 8a–8c, SPENT 2019 mục 16a: lý do ngẫu nhiên hoá thứ tự, ràng buộc (theo cặp), trình tự đầy
        # đủ dự kiến (mã A = uống buổi sáng, B = uống buổi tối — cùng quy ước «B − A» của SAP), ràng buộc ở tài liệu
        # riêng
        "randomisation": vi(f"Danh sách ngẫu nhiên sinh bằng phần mềm cho từng người: ở mỗi chu kỳ trong {k} chu kỳ, "
                            "thứ tự hai giai đoạn ngẫu nhiên theo cặp — AB hoặc BA (A là uống buổi sáng, B là uống "
                            f"buổi tối), tỷ lệ 1:1; trình tự đầy đủ của một người gồm {2 * k} giai đoạn, ví dụ ABBAAB. "
                            "Thứ tự được ngẫu nhiên hoá nhằm tránh xu hướng theo thời gian và kỳ vọng của người tham "
                            "gia làm sai lệch hiệu so sánh. Chi tiết ràng buộc của danh sách để ở tài liệu riêng, "
                            "người tuyển không xem được"),
        "allocation_concealment": ("Thống kê viên độc lập sinh danh sách thứ tự và chuẩn bị phong bì đánh số kín, mờ "
                                   "đục theo từng người và từng chu kỳ; điều dưỡng nghiên cứu chỉ mở phong bì của chu "
                                   "kỳ kế tiếp khi chu kỳ trước kết thúc"),
        "blinding": ("Người đo huyết áp và thống kê viên không biết người tham gia đang ở giai đoạn nào; người tham "
                     "gia không làm mù được (tự uống thuốc theo giờ)"),
        "follow_up_schedule": ", ".join(f"tuần {tg * i}" for i in range(1, 2 * k + 1)) + " (cuối mỗi giai đoạn)",
        "study_schema_timeline": (f"Sàng lọc và ký phiếu đồng ý → mở phong bì thứ tự của chu kỳ, uống thuốc theo giờ "
                                  f"của giai đoạn đầu trong {tg} tuần rồi theo giờ còn lại trong {tg} tuần → đo huyết "
                                  f"áp phòng khám cuối mỗi giai đoạn → lặp lại cho đủ {k} chu kỳ → báo kết quả của "
                                  "chính người đó khi hoàn thành"),
        "stopping_rescue_rules": ("Huyết áp ≥ 180/110 mmHg hoặc hạ huyết áp có triệu chứng ⇒ ngừng giai đoạn và xử "
                                  "trí theo phác đồ; người tham gia rút khỏi nghiên cứu bất kỳ lúc nào"),
        # CENT 2015 mục 6a.2: tính chất đo lường của công cụ đo kết cục
        "critical_to_quality": ("Đo huyết áp chuẩn hoá bằng máy đo tự động đã được kiểm định độ chính xác lâm sàng "
                                "và hiệu chuẩn định kỳ; lấy trung bình 2 lần đo để tăng độ tin cậy, "
                                "cùng khung giờ ở mọi lần khám; bỏ cuộc trước khi hoàn thành mọi chu kỳ < 10%"),
        "study_period": "2027-03 đến 2028-03",
        "bias_controls": [
            {"sai_lech": "Không làm mù người tham gia (tự uống thuốc theo giờ)",
             "chieu": "Có thể phóng đại hiệu của điều kiện người tham gia kỳ vọng tốt hơn",
             "bien_phap": ("Người đo huyết áp không biết giai đoạn; kết cục là huyết áp đo bằng máy tự động, không "
                           "phải tự báo cáo")},
            {"sai_lech": "Hiệu ứng mang sang từ giờ uống của giai đoạn trước",
             "chieu": "Kéo hiệu B − A về 0 (thu nhỏ khác biệt giữa hai giờ uống)",
             "bien_phap": f"Đo cuối giai đoạn {tg} tuần — phần đầu giai đoạn đóng vai rửa thải"},
            {"sai_lech": "Uống sai khung giờ của giai đoạn",
             "chieu": "Kéo hiệu B − A về 0",
             "bien_phap": ("Tin nhắn nhắc giờ uống; đếm viên thuốc và nhật ký giờ uống; phân tích độ nhạy theo đề "
                           "cương (per-protocol)")},
            {"sai_lech": "Bỏ cuộc trước khi hoàn thành mọi chu kỳ",
             "chieu": "Không xác định — phụ thuộc lý do bỏ cuộc có liên quan đáp ứng hay không",
             "bien_phap": "Báo cáo số người và lý do theo chu kỳ ở sơ đồ luồng; phân tích độ nhạy chỉ hai chu kỳ đầu"}],
        "bien_the_thiet_ke": {
            "ma": "n_of_1",
            "ly_do": ("Câu hỏi về giờ uống thuốc phù hợp cho từng người, bệnh mạn ổn định và tác dụng của giờ uống hết "
                      "sau khi đổi lại, nên chọn loạt thử nghiệm N-of-1 — mỗi người là đối chứng của chính mình qua "
                      "nhiều chu kỳ, cho cả hiệu của từng người lẫn hiệu trung bình quần thể khi gộp"),
            "so_chu_ky": (f"{k} chu kỳ, mỗi chu kỳ hai giai đoạn {tg} tuần (một giai đoạn uống buổi sáng, một giai "
                          f"đoạn uống buổi tối); tổng {2 * k * tg} tuần; mọi người tham gia theo cùng một lịch — "
                          "thiết kế không điều chỉnh riêng cho từng người"),
            # 11/12/2026 (lượt trọn vòng 8, CENT 2015 mục 8b «type of randomisation; details of any restriction»):
            # ngẫu nhiên theo cặp trong chu kỳ = khối cỡ 2 — nêu rõ ràng buộc, không chỉ «theo cặp»
            "thu_tu_ngau_nhien": ("Thứ tự hai giai đoạn trong mỗi chu kỳ ngẫu nhiên theo khối cỡ 2 (mỗi chu kỳ là một "
                                  "khối AB hoặc BA, tỷ lệ 1:1), không phân tầng, bằng danh sách sinh trước cho từng "
                                  "người, giấu bằng phong bì kín theo chu kỳ"),
            "rua_thai": ("Không có giai đoạn rửa thải riêng — đổi giờ uống không đổi thuốc hay liều, tác dụng của giờ "
                         f"cũ hết sau vài ngày; huyết áp đo cuối giai đoạn {tg} tuần nên phần đầu giai đoạn đóng vai "
                         "rửa thải"),
            "lam_mu": ("Người đo huyết áp và thống kê viên không biết giai đoạn; người tham gia không làm mù được (tự "
                       "uống thuốc theo giờ)"),
            "ket_cuc_lap": ("Huyết áp tâm trương phòng khám đo bằng máy tự động đã được kiểm định độ chính xác lâm "
                            "sàng và hiệu chuẩn định kỳ, trung bình 2 lần đo, ở cuối mỗi giai đoạn của "
                            f"{k} chu kỳ ({2 * k} lần đo mỗi người)"),
            # CENT 2015 mục 12c / SPENT 2019 mục 20a2 (tương quan trong người, hiệu ứng giai đoạn, mang sang) và kế
            # hoạch báo cáo CENT mục 13a.1, 13c, 14b, 16, 17a.1, 18, 19 — đúng những gì G6 tính và G7 trình bày
            "mo_hinh": ("Phân tích từng người: hiệu tối − sáng trung bình qua các chu kỳ kèm KTC 95% theo t; gộp: kiểm "
                        "định t một mẫu trên trung bình từng người (mô hình hai tầng Jiang 2025), báo kèm độ lệch "
                        "chuẩn tương tác điều trị × người. Tương quan giữa các lần đo trong cùng một người được xử lý "
                        "bằng cách lấy hiệu trong từng chu kỳ rồi tóm mỗi người thành một trung bình (tầng một) trước "
                        "khi gộp (tầng hai). Hiệu ứng giai đoạn được xử lý bằng thiết kế: thứ tự ngẫu nhiên theo cặp "
                        "trong từng chu kỳ làm hiệu ứng giai đoạn triệt tiêu trung bình trong hiệu B − A; không ước "
                        "lượng riêng vì 3 chu kỳ không đủ lực. Hiệu ứng mang sang được hạn chế bằng đo cuối giai đoạn "
                        "và bàn ở phần hạn chế. Kế hoạch báo cáo: số và trình tự giai đoạn đã hoàn thành của từng "
                        "người, mọi thay đổi so với kế hoạch kèm lý do; người rút hoặc bỏ cuộc sau phân bổ kèm lý do "
                        "và giai đoạn xảy ra; giai đoạn hay thử nghiệm của một người bị dừng sớm kèm lý do (sơ đồ "
                        "luồng, CENT 2015 mục 13–14). Số giai đoạn được phân tích theo từng điều kiện (uống buổi tối, "
                        "uống buổi sáng) và số thử nghiệm được gộp vào ước lượng quần thể (CENT 2015 mục 16). Kết quả "
                        "từng chu kỳ của mỗi người và kết quả từng người trình bày bằng biểu đồ rừng (CENT 2015 mục "
                        "17a). Báo cáo độ lệch chuẩn trong người σ, độ lệch chuẩn tương tác ψ và tương quan giữa các "
                        "lần đo trong cùng một người (CENT 2015 mục 18). Biến cố bất lợi được báo "
                        "cáo theo từng điều kiện (CENT 2015 mục 19)"),
            "co_mau": {
                "phuong_phap": ("Jiang 2025 — gộp loạt thử nghiệm N-of-1, kết cục liên tục: phương sai của trung bình "
                                "từng người ψ² + 2σ²/k (σ độ lệch chuẩn trong người mỗi giai đoạn, ψ độ lệch chuẩn "
                                "tương tác điều trị × người); t không trung tâm, bậc tự do m − 1 (Senn 2019)"),
                "nguon": ("PMID 40690192 (Jiang 2025); PMID 28882093 (Senn 2019); độ lệch chuẩn trong người của huyết "
                          "áp tâm trương 8 mmHg (Bulpitt 1988, PMID 3042353); hiệu 4 mmHg — thận trọng hơn mốc 5 mmHg "
                          "tâm trương của Law 2009 (PMID 19454737); ψ = 4 mmHg là giả định thận trọng (chưa có nguồn "
                          "đo trực tiếp)"),
                "ket_qua": f"{p['n_phan_tich']} người phân tích được, mỗi người {k} chu kỳ; lực 80,3%",
                "tham_so": {"sd_trong": p["sd_trong"], "sd_tuong_tac": p["sd_tuong_tac"], "so_chu_ky": k,
                            "hieu_ung": p["hieu_ung"], "alpha": 0.05, "luc": 0.80}}}})
    for kk in ("p0", "p0_source"):
        g3.pop(kk, None)
    g3.update({"effect_type": "MD", "effect_size": p["hieu_ung"], "sd": p["sd_trong"], "dropout": 0.1,
               "dropout_source": "Giả định thận trọng 10% cho thử nghiệm 12 tuần — chưa có nguồn y văn",
               "sd_source": ("PMID: 3042353 (Bulpitt 1988) — huyết áp tâm trương có độ lệch chuẩn trong người 8 mmHg; "
                             "dùng cho bộ tính loạt N-of-1 Jiang 2025 (PMID 40690192)"),
               "effect_source": ("Giả định thận trọng: hiệu 4 mmHg tâm trương (tối − sáng), nhỏ hơn mốc 5 mmHg tâm "
                                 "trương mà Law 2009 (PMID 19454737) gắn với giảm biến cố tim mạch"),
               "powered_for_outcome": ket_cuc, "confirmed_n": p["n_tuyen"],
               "software": "run_g3_auto.py (bộ tính loạt N-of-1 Jiang 2025)",
               "confirmed_n_method": vi(f"{p['n_phan_tich']} người phân tích được theo Jiang 2025 (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau), bù bỏ cuộc 10% ⇒ "
                                        f"{p['n_tuyen']} người")})
    hs = copy.deepcopy(rct["ho_so_tron_vong"])
    hs["G2"] = {**hs["G2"], "public_title": "Chọn giờ uống thuốc hạ áp cho từng người", "intervention_type": "other"}
    hs["ky_G2"] = {**hs["ky_G2"], "--g2-registration-id": "NCT99999971"}
    hs["ke_hoach_an_toan"] = _an_toan_tin_nhan(
        can_thiep="thời điểm uống thuốc",
        bien_co="chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng ở mọi giai đoạn của các chu kỳ",
        khong_susar=("hai điều kiện dùng cùng thuốc hạ huyết áp đã cấp phép, cùng liều theo phác đồ chuẩn, chỉ "
                     "khác giờ uống; không có sản phẩm thử nghiệm"),
        ngung_tung_nguoi=("trở về giờ uống thường lệ khi có hạ huyết áp tư thế có triệu chứng, tiểu đêm làm mất "
                          "ngủ kéo dài, biến cố nghiêm trọng liên quan hoặc khi người tham gia xin rút"),
        khong_dsmb=("so sánh hai giờ uống của cùng thuốc đã cấp phép trên từng người, nguy cơ thấp, theo dõi "
                    "ngắn, không phân tích giữa kỳ"),
        moc_cuoi="hết chu kỳ cuối", phan_tich="điều kiện đang nhận ở giai đoạn xảy ra",
        phieu_them="điều kiện đang nhận, chu kỳ và giai đoạn xảy ra")
    an_toan = ("Biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng) ghi theo phiếu biến cố, quy về điều "
               "kiện đang nhận, chu kỳ và giai đoạn xảy ra")
    hs["tra_loi_G4"] = [
        (r"ket cuc an toan", an_toan),
        (r"dag|ly do lam sang", "Mỗi người là đối chứng của chính mình nên hiệu tối − sáng trong cùng chu kỳ không bị "
                                "nhiễu bởi yếu tố không đổi theo thời gian; thứ tự ngẫu nhiên trong từng chu kỳ cân "
                                "bằng xu hướng theo thời gian; không hiệu chỉnh hiệp biến"),
        (r"^gia dinh", "Phân phối chuẩn của trung bình hiệu từng người (Shapiro–Wilk, biểu đồ Q–Q); hiệu ứng mang "
                       "sang không đáng kể nhờ đo cuối giai đoạn"),
        (r"nhom nho tien dinh", "Không có nhóm nhỏ tiền định — khác biệt đáp ứng giữa người được mô tả bằng hiệu của "
                                "từng người và độ lệch chuẩn tương tác điều trị × người"),
        (r"^dieu chinh", "Không điều chỉnh — một kết cục chính (hiệu trung bình quần thể); hiệu của từng người là "
                         "ước lượng mô tả, không kiểm định bội"),
        (r"bien co hiem", "Không áp dụng — kết cục chính là biến liên tục (hiệu huyết áp); biến cố bất lợi chỉ mô tả "
                          "tỷ lệ theo điều kiện"),
        (r"kich ban cu the", "Chỉ dùng hai chu kỳ đầu (bỏ chu kỳ cuối): cùng phép tính từng người và gộp — kiểm "
                             "độ ổn định của ước lượng theo số chu kỳ"),
        (r"neu khong co phan tich giua ky", f"So sánh hai giờ uống của cùng thuốc đã cấp phép, theo dõi {2 * k * tg} "
                                            "tuần; phân tích giữa kỳ không đem lại lợi ích cho người tham gia"),
        (r"neu khong can dmc", "Cùng thuốc, cùng liều đã cấp phép, chỉ đổi giờ uống; chủ nhiệm theo dõi an toàn qua "
                               "phiếu biến cố cuối mỗi giai đoạn và báo Hội đồng Đạo đức theo quy định"),
        (r"cai thien va theo doi tuan thu", f"Tin nhắn nhắc giờ uống theo khung giờ của giai đoạn; đếm viên thuốc còn "
                                            f"lại và đối chiếu nhật ký giờ uống tại lần khám cuối mỗi giai đoạn (tuần "
                                            f"{tg} đến tuần {2 * k * tg})"),
        (r"dinh nghia ton hai|harms", "Biến cố bất lợi liên quan thời điểm uống thuốc: chóng mặt, hạ huyết áp tư thế, "
                                      "tiểu đêm tăng"),
        (r"^cach phan tich ton hai", "Số và tỷ lệ người có ít nhất một biến cố bất lợi trong TỪNG điều kiện (uống "
                                     "buổi tối, uống buổi sáng), mẫu số là số người có dữ liệu biến cố của điều kiện "
                                     "đó; KTC 95% Wilson; mang tính mô tả, không kiểm định so sánh")]
    ts_n1 = {"loai_dac_thu": "n_cua_1", "cot_chu_ky": hieu, "nhan_nguoi": "record_id"}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": (f"Huyết áp tâm trương: hiệu tối − sáng của từng người qua {k} chu kỳ (KTC t) và hiệu "
                           "trung bình quần thể (t một mẫu trên trung bình từng người)"),
                 "tham_so": dict(ts_n1)},
                {"id": "DN_theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Phân tích theo đề cương",
                 "mo_ta": "Chỉ người tuân thủ đề cương ở mọi giai đoạn — cùng phép tính từng người và gộp",
                 "ke_thua": True, "tham_so": {"loc": "tuan_thu_de_cuong == 1"}},
                {"id": "DN_hai_chu_ky", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": "Chỉ dùng hai chu kỳ đầu",
                 "mo_ta": "Chỉ dùng hai chu kỳ đầu — cùng phép tính từng người và gộp",
                 "tham_so": {**ts_n1, "cot_chu_ky": hieu[:2]}},
                {"id": "TH_dieu_kien", "vai": "phu", "sap_muc": "§15", "sap_neo": "Cách phân tích tổn hại",
                 "mo_ta": "Tác hại: người có ít nhất một biến cố bất lợi trong từng điều kiện",
                 "tham_so": {"ty_le": ["bien_co_toi", "bien_co_sang"]}}]
    dv = "Hiệu trung bình quần thể (tối − sáng), mmHg"
    hs["dien_giai"] = {
        "bang": [_dong(ket_cuc + " — gộp loạt N-of-1", dv, "n1_gop", "G6",
                       "Ước lượng chính: t một mẫu trên trung bình từng người; hiệu của từng người ở biểu đồ rừng"),
                 _dong("Độ nhạy: chỉ người tuân thủ đề cương", dv, "n1_gop", "G6_DN_theo_de_cuong",
                       "Cùng phép tính trên người tuân thủ đề cương ở mọi giai đoạn"),
                 _dong("Độ nhạy: chỉ hai chu kỳ đầu", dv, "n1_gop", "G6_DN_hai_chu_ky",
                       "Cùng phép tính trên hai chu kỳ đầu của mỗi người")],
        "muc_2": ("Hiệu trung bình quần thể của huyết áp tâm trương phòng khám (tối − sáng) là {n1_gop} mmHg (KTC 95% "
                  "{n1_gop_duoi} đến {n1_gop_tren} mmHg; p = {n1_gop_p}), ước lượng bằng gộp loạt thử nghiệm N-of-1 "
                  "trên trung bình từng người. Về ý nghĩa lâm sàng, mức chênh này cần đặt cạnh mốc 5 mmHg tâm trương "
                  "mà phân tích gộp Law 2009 gắn với giảm khoảng 22% biến cố mạch vành và 41% đột quỵ (PMID "
                  "19454737). {n1_cau_ca_nhan} Hai trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với "
                  "độ lớn lâm sàng."),
        "muc_3": ("Tổng quan Cochrane 2024 của Wu và cộng sự gộp 25 thử nghiệm (3.016 người) và có rất ít tin cậy vào "
                  "chứng cứ rằng uống thuốc buổi tối không hơn không kém buổi sáng trong hạ huyết áp 24 giờ (PMID "
                  "38353289). Tổng quan đó cho hiệu trung bình nhóm, còn loạt N-of-1 này cho thêm hiệu của từng người "
                  "và độ phân tán đáp ứng giữa người, nên chỉ đối chiếu được chiều và độ lớn tương đối của hiệu gộp."),
        "muc_4": ("Điểm mạnh: thứ tự ngẫu nhiên trong từng chu kỳ, mỗi người là đối chứng của chính mình qua 3 chu "
                  "kỳ, ước lượng cả hiệu từng người lẫn hiệu gộp, cỡ mẫu {n} người. Hạn chế: không làm mù người tham "
                  "gia nên không loại được sai lệch thực hiện; không có rửa thải riêng nên vẫn còn khả năng hiệu ứng "
                  "mang sang; chỉ 3 chu kỳ nên hiệu của từng người thiếu chính xác (KTC rộng); chỉ đo huyết áp phòng "
                  "khám; kết quả chỉ khái quát cho người dùng một thuốc hạ áp."),
        "muc_5": ("Hàm ý cho thực hành: giờ uống thuốc là lựa chọn không tốn kém; kết quả riêng của từng người trong "
                  "3 chu kỳ chưa đủ chính xác để tự nó quyết định giờ uống, và chưa đủ để đổi khuyến cáo khi chưa có "
                  "kết cục tim mạch. Hướng tiếp: loạt N-of-1 nhiều chu kỳ hơn đo huyết áp 24 giờ, ở người dùng nhiều "
                  "thuốc hạ áp.")}
    hs["tra_loi_G7"] = [
        (r"ai thuc hien can thiep", ("Điều dưỡng nghiên cứu (không tham gia đo huyết áp) hướng dẫn khung giờ uống "
                                     "thuốc của từng giai đoạn, phát hộp thuốc và nhật ký giờ uống; tuân thủ đo bằng "
                                     "đếm viên thuốc còn lại cuối mỗi giai đoạn")),
        (r"khong dien truoc khi phan tich", ("Trong {n} người được phân tích (đủ hiệu ở mọi chu kỳ), hiệu trung bình "
                                             "quần thể của huyết áp tâm trương phòng khám (tối − sáng) là {n1_gop} "
                                             "mmHg (KTC 95% {n1_gop_duoi} đến {n1_gop_tren} mmHg).")),
        (r"^conclusions?$|2.3 cau tom tat", ("Ở người tăng huyết áp ổn định điều trị ngoại trú, loạt thử nghiệm "
                                             "N-of-1 so sánh uống thuốc hạ áp buổi tối với buổi sáng cho hiệu trung "
                                             "bình quần thể của huyết áp tâm trương phòng khám {n1_gop} mmHg (KTC 95% "
                                             "{n1_gop_duoi} đến {n1_gop_tren}).")),
        (r"khong chua ket cuc phu", "Biến cố bất lợi theo từng điều kiện trình bày ở khối Tác hại theo nhóm"),
        (r"giai thich sinh hoc", ("Cơ chế giả định là uống thuốc buổi tối đưa nồng độ thuốc cao vào giai đoạn huyết "
                                  "áp tăng buổi sáng sớm; nghiên cứu này không đo huyết áp 24 giờ")),
        (r"phan tich so sanh khi co ket qua", ("Đối chiếu chi tiết ở đoạn so sánh với tổng quan Cochrane 2024 (PMID "
                                               "38353289)")),
        (r"mesh terms", "Hypertension; Antihypertensive Agents; Drug Administration Schedule; N-of-1 Trials as Topic"),
        *[x for x in hs["tra_loi_G7"] if x[0] not in (
            r"ai thuc hien can thiep", r"khong dien truoc khi phan tich", r"^conclusions?$|2.3 cau tom tat",
            r"khong chua ket cuc phu", r"giai thich sinh hoc", r"phan tich so sanh khi co ket qua", r"mesh terms")]]
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "cau_hoi": ["Bao nhiêu người ngừng trước khi hoàn thành mọi chu kỳ, ở chu kỳ nào, và đã xử lý thế nào?",
                    "Không có rửa thải riêng — đo cuối giai đoạn 2 tuần có đủ loại hiệu ứng mang sang không?"],
        "checklist": "CENT 2015 (PMID 25976398)",
        "checklist_thieu": ("mục sơ đồ dòng người tham gia theo chu kỳ, mục kết quả từng người kèm độ chính xác, mục "
                            "tiếp cận đề cương"),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — ngẫu nhiên hoá", "Nêu người tạo và người giữ danh sách thứ tự theo chu kỳ "
                                                       "(CENT mục 8–10)"),
                      ("Kết quả — từng người", "Bổ sung bảng hiệu từng người kèm KTC bên cạnh biểu đồ rừng (CENT mục "
                                               "17a)")],
        "ly_do": ("Thứ tự ngẫu nhiên trong từng chu kỳ, so sánh trong người và phân tích theo SAP đã khoá; hiệu trung "
                  "bình quần thể (tối − sáng) {n1_gop} mmHg (KTC 95% {n1_gop_duoi} đến {n1_gop_tren}). Còn vài điểm "
                  "trình bày theo CENT."),
        "ten_bai": "Uống thuốc hạ áp buổi tối so với buổi sáng: loạt thử nghiệm N-of-1",
        "thiet_ke": f"Loạt thử nghiệm N-of-1, {k} chu kỳ sáng/tối thứ tự ngẫu nhiên"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "allocation_access_control": ("Thống kê viên độc lập sinh và giữ danh sách thứ tự theo người và chu kỳ; điều "
                                      "dưỡng chỉ mở phong bì của chu kỳ kế tiếp khi chu kỳ trước kết thúc (SPIRIT 23)"),
        "bias_controls": ("Thứ tự ngẫu nhiên trong từng chu kỳ, giấu phân bổ; người đo huyết áp không biết giai đoạn; "
                          "đo cuối giai đoạn; phân tích trong người theo SAP đã khoá"),
        "bias_risks": ("Không làm mù người tham gia; hiệu ứng mang sang; người tham gia uống sai khung giờ; bỏ cuộc "
                       "trước khi hoàn thành mọi chu kỳ"),
        "blinding_how": ("Người đo huyết áp là điều dưỡng không tham gia hướng dẫn uống thuốc, phiếu đo không ghi giai "
                         "đoạn; thống kê viên nhận dữ liệu với mã thứ tự che đến khi khoá phân tích; người tham gia "
                         "biết giờ mình uống thuốc (SPIRIT 24b)"),
        "comparator_rationale": ("Uống buổi sáng là thực hành phổ biến hiện nay; so sánh trên chính từng người cho "
                                 "biết người nào hưởng lợi khi đổi sang uống buổi tối (SPIRIT 9b)"),
        "concomitant_care_policy": ("Không đổi thuốc hay liều trong các chu kỳ trừ khi cần vì an toàn (ghi nhận và "
                                    "báo cáo); thuốc khác dùng như thường quy (SPIRIT 15d)"),
        "limitations": ("Một cơ sở; không làm mù người tham gia; không có rửa thải riêng nên còn khả năng hiệu ứng "
                        "mang sang; chỉ 3 chu kỳ nên KTC từng người rộng; chỉ đo huyết áp phòng khám"),
        "literature_consensus": ("Các thử nghiệm về thời điểm dùng thuốc hạ áp cho kết quả không thống nhất; tổng quan "
                                 "Cochrane 2024 có rất ít tin cậy vào chứng cứ hiện có"),
        "literature_disagreements": ("Khác biệt theo cách đo huyết áp (24 giờ hay phòng khám), loại thuốc và thời "
                                     "gian theo dõi"),
        "literature_review": ("Tổng quan Cochrane 2024 (Wu, PMID 38353289) gộp 25 thử nghiệm song song và bắt chéo; "
                              "chưa có loạt thử nghiệm N-of-1 tại Việt Nam"),
        "pilot": "Thử nhật ký giờ uống thuốc trên 10 người ngoài mẫu nghiên cứu; chỉnh mẫu nhật ký trước khi tuyển",
        "ppi_plan": ("Hai người bệnh tăng huyết áp góp ý vào thiết kế nghiên cứu (khung giờ uống thuốc, cách báo kết "
                     "quả của chính người tham gia) trước khi tuyển (SPIRIT 11)"),
        "randomization_type": (f"Ngẫu nhiên thứ tự hai giai đoạn trong từng chu kỳ theo cặp (AB hoặc BA), {k} chu kỳ "
                               "mỗi người, tỷ lệ 1:1, không phân tầng (SPIRIT 21b)"),
        "safety_plan": ("Ghi biến cố bất lợi (chóng mặt, hạ huyết áp tư thế, tiểu đêm tăng); mỗi biến cố được quy về "
                        "điều kiện đang nhận, chu kỳ và giai đoạn xảy ra; huyết áp ≥ 180/110 mmHg hoặc hạ huyết áp có "
                        "triệu chứng chuyển khám ngay; người tham gia rút khỏi nghiên cứu bất kỳ lúc nào"),
        "summary": ("Bối cảnh: thời điểm uống thuốc hạ áp có thể ảnh hưởng mức kiểm soát huyết áp và đáp ứng có thể "
                    "khác nhau giữa người. Mục tiêu: ước lượng hiệu huyết áp tâm trương phòng khám tối − sáng của "
                    "từng người và trung bình quần thể. Phương pháp: loạt thử nghiệm N-of-1, 3 chu kỳ hai giai đoạn 2 "
                    "tuần thứ tự ngẫu nhiên; hiệu từng người kèm KTC t và gộp bằng t một mẫu trên trung bình từng "
                    "người."),
        "theoretical_framework_not_applicable": ("Thử nghiệm so sánh hai thời điểm dùng cùng một thuốc — không dựa "
                                                 "trên khung lý thuyết hành vi; logic can thiệp mô tả theo TIDieR"),
        "timeline": ("18 tháng: chuẩn bị, đạo đức, đăng ký 3 tháng; tuyển và can thiệp 9 tháng; phân tích 2 tháng; "
                     "viết và công bố 4 tháng"),
        "unblinding_procedure": ("Người đo huyết áp và thống kê viên không biết giai đoạn; mở mã thứ tự chỉ khi có "
                                 "biến cố cần biết, do PI quyết định và ghi biên bản (SPIRIT 24c)")}
    bt["ho_so_tron_vong"] = hs
    return bt


#: 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): tham số MÔ PHỎNG. Giai đoạn quan sát 365 ngày như nhau mọi ca (năm
#: lịch 2025); cửa sổ nguy cơ 30 ngày đầu của đợt NSAID (ngày 0–29); IRR 1,84 lấy từ RR 1,84 của ibuprofen
#: (Castellsague 2012, PMID 23137151 — mức thấp nhất trong các NSAID thông dụng). Bộ tính
#: `co_mau_bien_the.co_mau_sccs` (Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518; α 0,05; lực 0,80) ⇒ 188
#: ca có bắt đầu đợt NSAID trong giai đoạn quan sát (lực chính xác 80,3%, khoảng 27 biến cố trong cửa sổ nguy cơ). Bộ
#: sinh `gia_lap_tron_vong._sinh_sccs`: ngày bắt đầu NSAID đều trong ngày 31–336 (cửa sổ nguy cơ và cửa sổ 30 ngày trước
#: phơi nhiễm nằm trọn trong giai đoạn quan sát), ngày biến cố rút theo mô hình Farrington với IRR 1,84 và không có
#: phơi nhiễm phụ thuộc biến cố (IRR cửa sổ trước = 1). 1520 ca xuất huyết xác định trong năm (giả định — chưa có số
#: liệu tại cơ sở) ⇒ hộp «không có phơi nhiễm bắt đầu trong giai đoạn quan sát» của sơ đồ luồng.
SCCS = {"irr": 1.84, "cua_so": 30, "quan_sat": 365, "n": 188, "e_min": 31, "e_max": 336, "n_ca_xac_dinh": 1520,
        "bien_co_nguy_co": 27}


def _sccs(bc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """CHUỖI CA TỰ ĐỐI CHỨNG (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «self_controlled_case_series», STROBE 2007
    của mã chuỗi thuần tập + hướng dẫn phương pháp Whitaker 2006, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản bệnh–chứng NSAID–xuất huyết tiêu hoá trên (cùng mã đề tài + chủ đề ⇒ đọc thẳng nền G0 đã lưu của
    gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`), nay CHỈ GỒM CA: người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu
    hoá trên trong năm 2025 và có bắt đầu một đợt NSAID trong cùng năm. Khác ca bắt chéo (so PHƠI NHIỄM giữa các cửa sổ
    trước biến cố, logistic có điều kiện): ở đây so TỶ SUẤT BIẾN CỐ trong 30 ngày đầu đợt NSAID với mọi thời gian còn
    lại của chính người đó (Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518; Petersen 2016, PMID 27618829) —
    Poisson có điều kiện theo người, offset log độ dài khoảng (bộ máy `mo_hinh_sccs`, họ «sccs» độc quyền). Thiết kế G1
    «cohort» (mã chuỗi của biến thể — dẫn từ mô hình thuần tập Poisson); hồi cứu, miễn phiếu đồng ý như thuần tập hồi
    cứu. Phân tích chính có mô hình phụ kiểm phơi nhiễm phụ thuộc biến cố (cửa sổ 30 ngày trước); độ nhạy tách cửa sổ
    trước thành tham số riêng và thu ngắn cửa sổ nguy cơ còn 14 ngày. Mọi số liệu là MÔ PHỎNG."""
    from gia_lap_kich_ban_them import _ky_g2, _nhom_gioi, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    p = SCCS
    cuoi = p["cua_so"] - 1
    cs = _sao(bc, id_test="cohort_sccs", nen_g0_tu="benh_chung", thiet_ke="cohort",
              mo_ta=("Chuỗi ca tự đối chứng (chỉ gồm ca; cửa sổ nguy cơ 30 ngày đầu đợt NSAID so với thời gian đối "
                     "chứng của chính người bệnh, Poisson có điều kiện theo người)"),
              tieu_de=("Khởi dùng thuốc chống viêm không steroid và xuất huyết tiêu hoá trên ở người từ 60 tuổi: "
                       "nghiên cứu chuỗi ca tự đối chứng"),
              bien_the={"sccs": {"cot_quan_sat": "so_ngay_quan_sat", "cot_bien_co": "ngay_xhth",
                                 "cot_phoi_nhiem": "ngay_khoi_nsaid", "quan_sat": p["quan_sat"], "cua_so_dau": 0,
                                 "cua_so_cuoi": cuoi, "irr": p["irr"], "irr_truoc": 1.0, "truoc": 30,
                                 "e_min": p["e_min"], "e_max": p["e_max"], "n_ca_xac_dinh": p["n_ca_xac_dinh"]}})
    ngay = str(p["quan_sat"])
    cs["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("so_ngay_quan_sat", "text", "Số ngày của giai đoạn quan sát (01/01/2025–31/12/2025, định trước như nhau "
             "mọi ca)", "", "integer", "1", ngay),
            ("ngay_xhth", "text", "Ngày xuất huyết tiêu hoá trên (KẾT CỤC CHÍNH — ngày thứ mấy của giai đoạn quan "
             "sát, ngày khởi phát triệu chứng)", "", "integer", "1", ngay),
            ("ngay_khoi_nsaid", "text", "Ngày bắt đầu đợt NSAID (PHƠI NHIỄM — ngày thứ mấy của giai đoạn quan sát, "
             "ngày của đơn NSAID đầu tiên)", "", "integer", "1", ngay),
            ("tuoi", "text", "Tuổi (năm) vào đầu giai đoạn quan sát", "", "integer", "60", "110"),
            ("gioi", "radio", "Giới", "0, Nữ | 1, Nam", "", "", ""),
            ("tien_su_loet", "yesno", "Tiền sử loét dạ dày–tá tràng", "", "", "", "")],
        "ma_tran": [
            ("1", "Xuất huyết tiêu hoá trên (ngày biến cố trong giai đoạn quan sát)", "ket_cuc_chinh", "ngay_xhth",
             "dem", "KC1", "Bệnh án nội trú: ngày khởi phát triệu chứng, nội soi xác nhận tổn thương chảy máu", "§4"),
            ("1", "Số ngày của giai đoạn quan sát", "thoi_gian", "so_ngay_quan_sat", "lien_tuc", "TG1",
             "Lịch giai đoạn quan sát định trước (năm lịch 2025)", "§4 offset log độ dài khoảng"),
            ("1", "Ngày bắt đầu đợt NSAID", "phoi_nhiem", "ngay_khoi_nsaid", "dem", "PN1",
             "Hồ sơ kê đơn: ngày của đơn NSAID đầu tiên trong giai đoạn quan sát", "§4"),
            ("1", "Tuổi vào đầu giai đoạn quan sát", "mo_ta", "tuoi", "lien_tuc", "MT1", "Bệnh án",
             "Đặc điểm của chuỗi ca (Bảng 1)"),
            ("1", "Giới", "mo_ta", "gioi", "nhi_phan", "MT2", "Bệnh án", "Đặc điểm của chuỗi ca (Bảng 1)"),
            ("1", "Tiền sử loét dạ dày–tá tràng", "mo_ta", "tien_su_loet", "nhi_phan", "MT3",
             "Hồ sơ kê đơn và bệnh án", "Đặc điểm của chuỗi ca (Bảng 1)")]}
    g0, g1, g3 = cs["pi"]["G0"], cs["pi"]["G1"], cs["pi"]["G3"]
    thoi_diem = ("Trong giai đoạn quan sát 365 ngày (năm lịch 2025): 30 ngày đầu đợt NSAID so với thời gian đối chứng "
                 "của chính người bệnh")
    do_kc = ("Nôn máu hoặc đi ngoài phân đen kèm nội soi xác định tổn thương chảy máu ở thực quản, dạ dày hoặc tá "
             "tràng; ngày biến cố là ngày khởi phát triệu chứng, tính theo ngày thứ của giai đoạn quan sát")
    g0.update({
        "population": ("Người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên và có bắt đầu một đợt NSAID "
                       "trong cùng giai đoạn quan sát — chỉ gồm ca, mỗi người tự đối chứng qua thời gian"),
        "intervention": "Bắt đầu một đợt NSAID — cửa sổ nguy cơ 30 ngày đầu kể từ ngày bắt đầu",
        "comparison": "Thời gian đối chứng của chính người bệnh: mọi ngày quan sát ngoài cửa sổ nguy cơ",
        "outcomes": ["Xuất huyết tiêu hoá trên (tỷ suất trong cửa sổ nguy cơ so với thời gian đối chứng)",
                     "Liên quan theo từng loại NSAID"],
        "primary_outcome_measure": do_kc,
        "primary_outcome_timepoint": thoi_diem,
        "hypothesis_h0": ("Tỷ suất xuất huyết tiêu hoá trên trong 30 ngày đầu đợt NSAID bằng tỷ suất ở thời gian đối "
                          "chứng của cùng người (IRR = 1)"),
        "hypothesis_h1": ("Tỷ suất xuất huyết tiêu hoá trên trong 30 ngày đầu đợt NSAID khác tỷ suất ở thời gian đối "
                          "chứng của cùng người (IRR ≠ 1)"),
        "expected_direction": "Tỷ suất xuất huyết trong 30 ngày đầu đợt NSAID cao hơn thời gian đối chứng",
        "finer_feasible": "Đạt — hồ sơ bệnh án và hồ sơ kê đơn năm 2025 có sẵn, đủ ca không cần tuyển người chứng",
        "finer_ethical": "Đạt — dữ liệu hồi cứu đã khử định danh, không can thiệp, nguy cơ tối thiểu"})
    for k in ("case_definition", "control_source", "matching_type"):
        g1.pop(k, None)
    g1.update({
        "design": "cohort",
        "design_rationale": vi("NSAID thường dùng từng đợt; nguy cơ xuất huyết tăng nhanh trong những tuần đầu dùng "
                               "thuốc; biến cố khởi phát đột ngột, ngày biến cố và ngày bắt đầu đơn thuốc có sẵn trong "
                               "hồ sơ — chuỗi ca tự đối chứng so tỷ suất biến cố của mỗi người giữa cửa sổ nguy cơ và "
                               "thời gian còn lại của chính người đó, loại nhiễu do đặc điểm không đổi (tiền sử loét, "
                               "thể trạng, nhiễm Helicobacter pylori mạn) và không cần người chứng (Whitaker 2006)"),
        "objectives": ["Ước lượng tỷ số tỷ suất xuất huyết tiêu hoá trên trong 30 ngày đầu đợt NSAID so với thời gian "
                       "đối chứng ở người từ 60 tuổi, bằng thiết kế chuỗi ca tự đối chứng"],
        "research_question": ("Ở người từ 60 tuổi, 30 ngày đầu của một đợt NSAID có làm tăng tỷ suất xuất huyết tiêu "
                              "hoá trên so với thời gian không dùng của chính người đó không?"),
        "primary_outcome": {"name": "Xuất huyết tiêu hoá trên", "measure": do_kc, "timepoint": thoi_diem,
                            "type": "đếm (số biến cố theo khoảng thời gian của từng ca, phân tích bằng tỷ suất)"},
        "secondary_outcomes": ["Xuất huyết tiêu hoá trên theo từng loại NSAID",
                               "Xuất huyết tiêu hoá trên khi dùng đồng thời NSAID và thuốc chống đông"],
        "population": ("Người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên xác nhận qua nội soi trong năm "
                       "2025, có bắt đầu một đợt NSAID trong cùng năm (chỉ gồm ca; mỗi người tự đối chứng qua thời "
                       "gian)"),
        "inclusion_criteria": ["Tuổi ≥ 60 vào đầu giai đoạn quan sát",
                               "Nhập viện lần đầu vì xuất huyết tiêu hoá trên trong giai đoạn quan sát, xác nhận qua "
                               "nội soi",
                               "Có đơn NSAID đầu tiên trong giai đoạn quan sát và không có đơn NSAID trong 12 tháng "
                               "trước đó",
                               "Có hồ sơ kê đơn tại cơ sở suốt giai đoạn quan sát"],
        "exclusion_criteria": ["Xơ gan có giãn tĩnh mạch thực quản", "Ung thư đường tiêu hoá trên",
                               "Xuất huyết tiêu hoá trên trước giai đoạn quan sát"],
        "setting": "Khoa tiêu hoá bệnh viện và phòng khám ngoại trú kê đơn",
        "study_period": "Dữ liệu 2025-01 đến 2025-12; trích hồ sơ và phân tích 2027-03 đến 2027-08",
        "intervention_or_exposure": ("Bắt đầu một đợt NSAID (đơn NSAID đầu tiên trong giai đoạn quan sát); cửa sổ nguy "
                                     "cơ là ngày 0–29 kể từ ngày bắt đầu"),
        "comparator": ("Thời gian đối chứng của chính ca: mọi ngày quan sát ngoài cửa sổ nguy cơ, cả trước và sau đợt "
                       "NSAID"),
        "recruitment_strategy": "Trích toàn bộ ca đủ tiêu chuẩn từ cơ sở dữ liệu bệnh viện năm 2025",
        "follow_up_schedule": ("Không theo dõi tiến cứu — mỗi ca được quan sát qua hồ sơ trong giai đoạn quan sát định "
                               "trước 01/01/2025–31/12/2025"),
        "estimand": {"population": ("Người từ 60 tuổi có xuất huyết tiêu hoá trên và bắt đầu đợt NSAID trong giai "
                                    "đoạn quan sát tại cơ sở"),
                     "treatment_condition": "30 ngày đầu đợt NSAID so với thời gian đối chứng của cùng người",
                     "variable": "Xuất huyết tiêu hoá trên (ngày biến cố đầu tiên)",
                     "intercurrent_events_strategy": ("Chính sách điều trị — ngừng NSAID sớm không đổi cửa sổ nguy cơ "
                                                      "định trước; chỉ lấy biến cố đầu tiên"),
                     "population_summary_measure": ("Tỷ số tỷ suất (IRR) có điều kiện theo người của cửa sổ nguy cơ "
                                                    "so với thời gian đối chứng")},
        "study_schema_timeline": ("Xác định giai đoạn quan sát (năm lịch 2025) → xác định mọi ca xuất huyết tiêu hoá "
                                  "trên qua bệnh án và nội soi → trích ngày đơn NSAID đầu tiên trong giai đoạn quan "
                                  "sát → chia thời gian mỗi ca thành cửa sổ nguy cơ và thời gian đối chứng"),
        "intervention_dose_adherence": "Không can thiệp; phơi nhiễm là ngày của đơn NSAID đầu tiên trong hồ sơ kê đơn",
        "critical_to_quality": vi("Người trích ngày đơn NSAID không biết ngày biến cố (hai người trích hai nguồn); "
                                  "cùng phiếu, cùng định nghĩa cho mọi ca"),
        "monitoring_plan": vi("Kiểm lại 10% hồ sơ bằng người trích thứ hai"),
        "benefit_risk_rationale": vi("Không can thiệp; dữ liệu hồi cứu đã khử định danh trước phân tích"),
        "data_collection_method": ("Trích hồ sơ bệnh án điện tử hồi cứu: ngày khởi phát xuất huyết (bệnh án nội trú, "
                                   "nội soi xác nhận) và ngày đơn NSAID đầu tiên trong giai đoạn quan sát (hồ sơ kê "
                                   "đơn), cùng phiếu trích cho mọi ca"),
        "sampling_design": ["khac:mọi ca xuất huyết tiêu hoá trên trong giai đoạn quan sát có bắt đầu đợt NSAID trong "
                            "giai đoạn đó; không chọn người chứng"],
        "bias_controls": [
            {"sai_lech": "Phơi nhiễm phụ thuộc biến cố (xuất huyết làm hoãn hoặc tránh kê NSAID về sau)",
             # biện pháp viết «phân tích độ nhạy <điều nó làm>» đúng chữ SAP §9 ⇒ bảng nối sai lệch–SAP neo được
             # (lượt giả lập 17/12/2026: «… ở phân tích độ nhạy (Farrington 1995)» neo nhầm vào chữ trích dẫn ở §4)
             "bien_phap": ("Chỉ lấy đợt NSAID đầu tiên; ước lượng IRR của cửa sổ 30 ngày ngay trước ngày bắt đầu NSAID "
                           "ở mô hình phụ của phân tích chính (Farrington 1995); phân tích độ nhạy tách cửa sổ 30 "
                           "ngày ngay trước ngày bắt đầu NSAID thành tham số riêng"),
             "chieu": ("Bác sĩ tránh kê NSAID sau xuất huyết nên ít biến cố rơi vào thời gian ngay trước phơi nhiễm, "
                       "tỷ suất đối chứng thấp đi ⇒ IRR lệch lên")},
            {"sai_lech": "Sai lệch thông tin về ngày bắt đầu NSAID",
             "bien_phap": ("Ngày bắt đầu lấy từ hồ sơ kê đơn ghi trước biến cố, cùng phiếu cho mọi ca; người trích "
                           "ngày đơn thuốc không biết ngày biến cố"),
             "chieu": "Thuốc tự mua không có trong hồ sơ làm phân loại sai không khác biệt, kéo IRR về phía 1"},
            {"sai_lech": "Nhiễu đổi theo thời gian trong giai đoạn quan sát",
             "bien_phap": ("Giai đoạn quan sát ngắn 365 ngày như nhau mọi ca; đặc điểm không đổi của người bệnh tự "
                           "triệt tiêu do so trong cùng người; phân tích độ nhạy thu ngắn cửa sổ nguy cơ còn 14 ngày "
                           "đầu"),
             "chieu": ("Đợt đau cấp (lý do kê NSAID) hoặc aspirin liều thấp tự mua trùng thời điểm có thể kéo IRR theo "
                       "cả hai hướng")}],
        "bien_the_thiet_ke": {
            "ma": "self_controlled_case_series",
            "ly_do": ("Phơi nhiễm ngắn ngày, gián đoạn, có ngày bắt đầu rõ trong hồ sơ kê đơn; biến cố cấp, khởi phát "
                      "đột ngột; chỉ cần dữ liệu ca — so mỗi người với chính mình loại nhiễu do đặc điểm không đổi và "
                      "tránh sai lệch chọn người chứng (Whitaker 2006)"),
            "nguon_ca_giai_doan_quan_sat": ("Mọi người từ 60 tuổi nhập viện lần đầu vì xuất huyết tiêu hoá trên trong "
                                            "năm 2025, xác nhận qua nội soi; ngày biến cố là ngày khởi phát triệu "
                                            "chứng; giai đoạn quan sát định trước theo lịch 01/01/2025–31/12/2025 (365 "
                                            "ngày) như nhau mọi ca, không phụ thuộc biến cố; chỉ gồm ca có bắt đầu "
                                            "đợt NSAID trong giai đoạn quan sát"),
            "cua_so_nguy_co": ("Ngày 0–29 kể từ ngày của đơn NSAID đầu tiên — nguy cơ xuất huyết do NSAID tăng từ "
                               "những tuần đầu dùng thuốc"),
            "thoi_gian_doi_chung": ("Mọi ngày quan sát ngoài cửa sổ nguy cơ của chính ca, cả trước và sau đợt NSAID; "
                                    "cửa sổ 30 ngày ngay trước ngày bắt đầu NSAID ước lượng riêng ở mô hình phụ để "
                                    "kiểm phơi nhiễm phụ thuộc biến cố"),
            "do_cung_cach": ("Ngày bắt đầu NSAID từ hồ sơ kê đơn và ngày biến cố từ bệnh án nội trú, cùng phiếu trích, "
                             "cùng định nghĩa cho mọi khoảng thời gian của cùng ca"),
            "gia_dinh_thiet_ke": ("Biến cố không làm đổi phơi nhiễm về sau — kiểm bằng IRR cửa sổ trước phơi nhiễm, "
                                  "vi phạm thì tách cửa sổ trước phơi nhiễm thành tham số riêng; biến cố không rút "
                                  "ngắn giai đoạn quan sát; chỉ lấy biến cố đầu tiên; tỷ suất nền coi như không đổi "
                                  "trong giai đoạn quan sát 365 ngày; vi phạm khác thì nêu ở hạn chế"),
            "phan_tich_tu_doi_chung": ("Poisson có điều kiện theo người, offset log số ngày của từng khoảng; tỷ số tỷ "
                                       "suất (IRR) của cửa sổ nguy cơ so với thời gian đối chứng kèm KTC 95% Wald; "
                                       "tuổi, giới, tiền sử loét không đổi trong người nên tự triệt tiêu (Farrington "
                                       "1995)"),
            "mo_ta_chuoi_ca": ("Báo số ca xác định, số ca có bắt đầu NSAID trong giai đoạn quan sát, số ca bị loại và "
                               "phân tích; số biến cố và người–ngày theo từng khoảng; phân bố ngày biến cố quanh ngày "
                               "bắt đầu NSAID"),
            "co_mau": {
                "phuong_phap": ("Farrington 1995; Whitaker 2006 — lực chính xác của kiểm định Wald trên log IRR, lấy "
                                "điều kiện một biến cố mỗi ca: số biến cố trong cửa sổ nguy cơ theo nhị thức với xác "
                                "suất π = rρ/(rρ + 1 − r), r là tỷ lệ độ dài cửa sổ nguy cơ trên giai đoạn quan sát"),
                "nguon": ("PMID 7766778 (Farrington 1995); PMID 16220518 (Whitaker 2006); IRR 1,84 lấy từ RR 1,84 của "
                          "ibuprofen (Castellsague 2012, PMID 23137151) — mức thấp nhất trong các NSAID thông dụng; "
                          "cửa sổ 30 ngày và giai đoạn quan sát 365 ngày theo thiết kế"),
                "ket_qua": (f"{p['n']} ca có bắt đầu đợt NSAID trong giai đoạn quan sát (khoảng "
                            f"{p['bien_co_nguy_co']} biến cố trong cửa sổ nguy cơ); lực 80,3%"),
                "tham_so": {"irr": p["irr"], "cua_so": p["cua_so"], "cua_so_dau": 0, "quan_sat": p["quan_sat"],
                            "n": p["n"], "alpha": 0.05, "luc": 0.80}}}})
    # p0 của khuôn RR (G3-AUTO-08 đòi nguồn): ở chuỗi ca tự đối chứng KHÔNG phải tỷ lệ ước lượng mà là đại lượng THEO
    # THIẾT KẾ — xác suất một biến cố rơi vào cửa sổ nguy cơ khi IRR = 1, r = độ dài cửa sổ / giai đoạn quan sát (vào π
    # của bộ tính)
    g3.update({"effect_type": "RR", "effect_size": p["irr"], "dropout": 0.0,
               "p0": round(p["cua_so"] / p["quan_sat"], 4),
               "p0_source": vi("Không phải tỷ lệ ước lượng — theo thiết kế: khi IRR = 1, xác suất một biến cố rơi vào "
                               "cửa sổ nguy cơ bằng tỷ lệ độ dài cửa sổ trên giai đoạn quan sát, r = 30/365 "
                               "(Farrington 1995; Whitaker 2006)"),
               "effect_source": ("PMID: 23137151 (Castellsague 2012, Drug Saf) — ibuprofen và biến chứng tiêu hoá "
                                 "trên RR 1,84 (KTC 95% 1,54–2,20), mức thấp nhất trong các NSAID thông dụng; dùng làm "
                                 "IRR cần phát hiện của cửa sổ nguy cơ"),
               "dropout_source": vi("Không bù bỏ cuộc — ngày biến cố, ngày đơn NSAID và giai đoạn quan sát trích từ hồ "
                                    "sơ có sẵn; ca thiếu ngày báo ở sơ đồ luồng"),
               "confirmed_n": p["n"],
               "software": "run_g3_auto.py (bộ tính chuỗi ca tự đối chứng — Farrington 1995; Whitaker 2006)",
               "confirmed_n_method": vi(f"{p['n']} ca có bắt đầu đợt NSAID trong giai đoạn quan sát theo lực chính xác "
                                        "của kiểm định Wald trên log IRR (khai ở gate_params.G1.bien_the_thiet_ke."
                                        "co_mau)")})
    hs = copy.deepcopy(bc["ho_so_tron_vong"])
    hs["G2"] = {**{k: v for k, v in hs["G2"].items() if k != "registration_registry"},
                "public_title": "NSAID và xuất huyết tiêu hoá trên ở người cao tuổi (chuỗi ca tự đối chứng)",
                "recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA", "registration_required": False,
                "icf_waiver_requested": True}
    hs["ky_G2"] = _ky_g2("RETROSPECTIVE_SECONDARY_DATA", "NOT_REQUIRED", mien_icf=True)
    truoc = "Tách cửa sổ 30 ngày ngay trước ngày bắt đầu NSAID thành tham số riêng"
    ngan = "Thu ngắn cửa sổ nguy cơ còn 14 ngày đầu"
    hs["tra_loi_G4"] = _tra_loi_sap(
        "Không áp dụng — nghiên cứu chuỗi ca tự đối chứng, không có can thiệp", "Không áp dụng — đặc điểm không đổi "
        "của người bệnh (giới, tiền sử loét, thể trạng) tự triệt tiêu do so trong cùng người; không đưa hiệp biến vào "
        "mô hình Poisson có điều kiện", "Tỷ suất nền không đổi trong giai đoạn quan sát 365 ngày; biến cố không làm "
        "đổi phơi nhiễm về sau — kiểm bằng IRR cửa sổ 30 ngày trước phơi nhiễm, vi phạm thì tách cửa sổ trước phơi "
        "nhiễm thành tham số riêng và báo IRR cửa sổ nguy cơ của mô hình đó; ít nhất 10 biến cố trong cửa sổ nguy cơ",
        "Giới (nam/nữ) — ghi trước khi xem dữ liệu", f"{truoc}. {ngan} (ngày 0–13)")
    ts_sc = {"loai_dac_thu": "sccs", "quan_sat": "so_ngay_quan_sat", "bien_co": "ngay_xhth",
             "phoi_nhiem": "ngay_khoi_nsaid", "cua_so_dau": 0, "cua_so_cuoi": cuoi}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Xuất huyết tiêu hoá trên trong 30 ngày đầu đợt NSAID: IRR (Poisson có điều kiện theo "
                           "người) + mô hình phụ cửa sổ trước phơi nhiễm"), "tham_so": ts_sc},
                *_nhom_gioi(1, 0),
                {"id": "DN_truoc", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": truoc,
                 "mo_ta": "Độ nhạy: cửa sổ 30 ngày trước phơi nhiễm là tham số riêng trong mô hình chính",
                 "ke_thua": True, "tham_so": {"cua_so_truoc": 30}},
                {"id": "DN_ngan", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": ngan,
                 "mo_ta": "Độ nhạy: cửa sổ nguy cơ ngày 0–13", "ke_thua": True, "tham_so": {"cua_so_cuoi": 13}}]
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = [
        _dong("Xuất huyết tiêu hoá trên", "IRR cửa sổ nguy cơ ngày 0–29 (Poisson có điều kiện theo người)", "sccs_irr",
              "G6", "Tỷ suất xuất huyết trong 30 ngày đầu đợt NSAID cao hơn thời gian đối chứng của cùng người"),
        _dong("Kiểm phơi nhiễm phụ thuộc biến cố", "IRR cửa sổ 30 ngày trước ngày bắt đầu NSAID (mô hình phụ)",
              "sccs_irr_truoc", "G6", "Gần 1 khi xuất huyết không làm hoãn hay thúc đẩy việc bắt đầu NSAID"),
        _dong("Nhóm nhỏ: nữ", "IRR cửa sổ nguy cơ", "sccs_irr", "G6_NC_nu", "Thăm dò"),
        _dong("Nhóm nhỏ: nam", "IRR cửa sổ nguy cơ", "sccs_irr", "G6_NC_nam", "Thăm dò"),
        _dong("Độ nhạy: tách cửa sổ trước phơi nhiễm", "IRR cửa sổ nguy cơ", "sccs_irr", "G6_DN_truoc",
              "Tách 30 ngày trước đợt thuốc khỏi thời gian đối chứng, để thời gian này không kéo lệch tỷ suất nền"),
        _dong("Độ nhạy: cửa sổ nguy cơ 14 ngày", "IRR cửa sổ nguy cơ ngày 0–13", "sccs_irr", "G6_DN_ngan",
              "Cửa sổ nguy cơ ngắn hơn nên ít biến cố hơn")]
    dg["muc_2"] = ("Bắt đầu một đợt NSAID đi kèm tỷ suất xuất huyết tiêu hoá trên cao hơn trong 30 ngày đầu so với "
                   "thời gian đối chứng của chính người bệnh (IRR {sccs_irr}; KTC 95% {sccs_irr_duoi}–{sccs_irr_tren}; "
                   "p = {sccs_irr_p}), ước lượng trên {sccs_n} ca với {sccs_bc_nc} biến cố trong cửa sổ nguy cơ và "
                   "{sccs_bc_dc} biến cố ở thời gian đối chứng. Vì mỗi ca tự đối chứng, IRR đã loại nhiễu do đặc điểm "
                   "không đổi của người bệnh; thiết kế chỉ gồm ca nên không cho nguy cơ tuyệt đối. Hai trục được báo "
                   "tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng.")
    dg["muc_4"] = ("Điểm mạnh: mỗi ca tự làm chứng nên đặc điểm không đổi (tiền sử loét, thể trạng, nhiễm "
                   "Helicobacter pylori mạn) không gây nhiễu, không có sai lệch chọn người chứng; ngày đơn NSAID và "
                   "ngày biến cố lấy từ hồ sơ ghi trước; phân tích theo SAP đã khoá; phơi nhiễm phụ thuộc biến cố "
                   "được kiểm bằng cửa sổ trước phơi nhiễm (IRR {sccs_irr_truoc}). Hạn chế: thuốc tự mua không có "
                   "trong hồ sơ làm phân loại sai phơi nhiễm, thường kéo IRR về phía 1; tỷ suất nền được giả định "
                   "không đổi trong 365 ngày, chưa tách theo khoảng thời gian trong năm; tử vong sau xuất huyết có "
                   "thể rút ngắn giai đoạn quan sát; nhiễu đổi theo thời gian chưa đo (đợt đau cấp, aspirin liều thấp "
                   "tự mua) có thể lệch theo cả hai hướng; một cơ sở, chỉ khái quát cho người từ 60 tuổi.")
    dg["muc_5"] = ("Hàm ý cho thực hành: cân nhắc kỹ chỉ định và bảo vệ dạ dày trong đợt dùng NSAID ở người cao "
                   "tuổi. Hướng tiếp: chuỗi ca tự đối chứng nhiều cơ sở, tách theo loại NSAID và theo khoảng "
                   "thời gian trong năm.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trong {sccs_n} ca xuất huyết tiêu hoá trên có bắt đầu đợt NSAID trong "
                                            "giai đoạn quan sát, tỷ suất xuất huyết trong 30 ngày đầu đợt NSAID cao "
                                            "hơn thời gian đối chứng của chính người bệnh: IRR {sccs_irr} (KTC 95% "
                                            "{sccs_irr_duoi}–{sccs_irr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi, 30 ngày đầu của một đợt NSAID liên quan với tỷ suất "
                                            "xuất huyết tiêu hoá trên cao hơn; cần cân nhắc chỉ định và bảo vệ dạ dày "
                                            "ngay từ đầu đợt dùng."),
        r"khong chua ket cuc phu": "{kc_phu_khong_phan_tich}",
        r"diem manh khac": ("Mỗi ca tự làm chứng; ngày phơi nhiễm và ngày biến cố lấy từ hồ sơ ghi trước"),
        r"mesh terms": ("Anti-Inflammatory Agents, Non-Steroidal; Gastrointestinal Hemorrhage; Aged; Research Design; "
                        "Poisson Distribution")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"], "thiet_ke": "Chuỗi ca tự đối chứng",
        "ten_bai": "Khởi dùng NSAID và xuất huyết tiêu hoá trên ở người từ 60 tuổi: chuỗi ca tự đối chứng",
        "ly_do": ("Phân tích chuỗi ca tự đối chứng theo SAP, IRR {sccs_irr} (KTC 95% {sccs_irr_duoi}–{sccs_irr_tren}) "
                  "bằng Poisson có điều kiện theo người. Còn vài điểm trình bày theo STROBE."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Thay bằng thuật ngữ MeSH"),
                      ("Kết quả — chuỗi ca", "Thêm số biến cố và người–ngày theo từng khoảng (STROBE mục 13a, 14a)"),
                      ("Phương pháp — giả định", "Nêu rõ cách kiểm phơi nhiễm phụ thuộc biến cố bằng cửa sổ trước "
                                                 "phơi nhiễm")],
        "cau_hoi": ["Giai đoạn quan sát có bị rút ngắn ở người tử vong sau xuất huyết không?",
                    "Độ dài cửa sổ nguy cơ 30 ngày dựa trên căn cứ nào?"],
        "checklist": "STROBE (thuần tập — chuỗi ca tự đối chứng)",
        "checklist_thieu": ("mục 12d (giai đoạn quan sát ngắn hơn định trước), mục 13a (số ca ở từng bước chọn chuỗi "
                            "ca)")}
    g10 = dict(hs["dac_ta_G10"])
    g10.update({
        "bias_risks": ("Phơi nhiễm phụ thuộc biến cố; phân loại sai phơi nhiễm do thuốc tự mua; nhiễu đổi theo thời "
                       "gian chưa đo; giai đoạn quan sát bị biến cố rút ngắn"),
        "bias_controls": ("Mỗi ca tự đối chứng qua thời gian ngoài cửa sổ nguy cơ; ngày đơn NSAID và ngày biến cố lấy "
                          "từ hồ sơ bằng cùng phiếu; Poisson có điều kiện theo người; kiểm phơi nhiễm phụ thuộc biến "
                          "cố bằng cửa sổ trước phơi nhiễm; độ nhạy cửa sổ nguy cơ 14 ngày"),
        "timeline": ("12 tháng: chuẩn bị và đạo đức 3 tháng; trích hồ sơ 4 tháng; phân tích 2 tháng; viết và công bố "
                     "3 tháng"),
        "limitations": ("Một cơ sở; thuốc tự mua không có trong hồ sơ nên phân loại sai phơi nhiễm; tỷ suất nền giả "
                        "định không đổi trong năm; giai đoạn quan sát có thể bị tử vong rút ngắn"),
        "summary": ("Bối cảnh: NSAID dùng từng đợt phổ biến ở người cao tuổi. Mục tiêu: ước lượng tỷ số tỷ suất xuất "
                    "huyết tiêu hoá trên trong 30 ngày đầu đợt NSAID. Phương pháp: chuỗi ca tự đối chứng, mỗi ca so "
                    "cửa sổ nguy cơ với thời gian đối chứng của chính mình, Poisson có điều kiện theo người "
                    "ước lượng IRR."),
        "pilot": "Thử phiếu trích hồ sơ trên 20 hồ sơ ngoài mẫu nghiên cứu",
        "instrument": {"name": "Phiếu trích ngày biến cố và ngày đơn NSAID đầu tiên (soạn cho đề tài)",
                       "source": "Bệnh án nội trú và hồ sơ kê đơn tại cơ sở (ma trận G3)",
                       "note": ("Không phải thang đo/PROM — phiếu trích sự kiện theo ngày của giai đoạn quan sát; thử "
                                "trên 20 hồ sơ ngoài mẫu trước khi trích")},
        # RECORD 2015 6.2 + 12.1 (dữ liệu thu thập thường quy): cách kiểm định mã chọn ca và mức truy cập cơ sở dữ
        # liệu — khớp định nghĩa biến cố đã chốt (nội soi xác nhận) và phiếu thử trên 20 hồ sơ ở trên
        "routine_code_validation": ("Chưa có nghiên cứu kiểm định mã ICD-10 xuất huyết tiêu hoá trên tại cơ sở; nhóm "
                                    "tự kiểm định bằng cách đối chiếu mã chẩn đoán với biên bản nội soi cho mọi ca và "
                                    "đối chiếu ngày đơn NSAID với hồ sơ kê đơn của 20 hồ sơ đợt thử phiếu"),
        "routine_database_access": ("Nhóm nghiên cứu được đơn vị cấp quyền truy xuất bệnh án nội trú và hồ sơ kê đơn "
                                    "điện tử của ca đủ tiêu chuẩn năm 2025; 2 người trích hồ sơ truy xuất, người phân "
                                    "tích chỉ nhận bộ dữ liệu đã khử định danh")})
    hs["dac_ta_G10"] = g10
    cs["ho_so_tron_vong"] = hs
    return cs


#: 17/12/2026 (loại 11/23 — nghiên cứu sinh thái): tham số MÔ PHỎNG. Mỗi dòng một xã/phường; số ca kỳ vọng = dân số
#: từ 60 tuổi × 3 năm × tỷ suất chuẩn 13,3/1000 người–năm (GIẢ ĐỊNH của kịch bản — chưa có số liệu tại địa bàn); tỷ lệ
#: dùng PPI kéo dài của khu vực ~ N(20; 12) điểm %, cắt trong 1–60. Tỷ số tỷ suất cần phát hiện 1,031 cho mỗi 10 điểm %
#: lấy từ RR cá thể 1,33 của gãy xương mọi vị trí (Zhou 2016, PMID 26462494) quy đổi theo mô hình tuyến tính của tỷ suất
#: khu vực (Morgenstern 1995, PMID 7639884): tỷ suất = tỷ suất nền × (1 + (RR − 1) × tỷ lệ phơi nhiễm) ⇒ từ 20% lên 30%:
#: 1,099/1,066 = 1,031. Bộ tính `co_mau_bien_the.co_mau_sinh_thai` (Lyles 2007, PMID 16817148; Hsieh 1998, PMID 9699234;
#: α 0,05; lực 0,80; α quá phân tán 0,02; R² hiệp biến 0,25) ⇒ tối thiểu 287 khu vực; khung mẫu 302 xã/phường, đủ số
#: liệu 290 (lực 80,5%). Hai hiệp biến khu vực tương quan dương với phơi nhiễm (corticoid kéo dài, hộ nghèo).
SINH_THAI = {"rr": 1.031, "delta": 10, "sd_x": 12, "ky_vong": 60, "qua_phan_tan": 0.02, "r2_hiep_bien": 0.25,
             "n": 290, "n_khung": 302}


def _sinh_thai(cn: Dict[str, Any], coh: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915
    """NGHIÊN CỨU SINH THÁI (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «ecological», STROBE 2007 của mã chuỗi cắt
    ngang; khái niệm và phương pháp theo Morgenstern 1995, phải đi trọn G0 → G10 trên CI).

    Khung mã chuỗi cắt ngang (G1 «cross_sectional» của kịch bản cắt ngang mô tả) nhưng ĐỀ TÀI của thuần tập PPI–gãy
    xương (cùng mã đề tài + chủ đề + câu tìm ⇒ đọc thẳng nền G0 đã lưu của thuần tập gốc, `nen_g0_tu`; tiêu đề riêng
    `tieu_de`). Đơn vị phân tích là KHU VỰC (xã/phường): số ca gãy xương mới ở người từ 60 tuổi trong 3 năm so với số ca
    kỳ vọng chuẩn hoá gián tiếp theo tuổi–giới, theo tỷ lệ dùng PPI kéo dài của khu vực, hiệu chỉnh hai hiệp biến khu
    vực. Dữ liệu G5 là số liệu GỘP (không có dữ liệu cá thể) ⇒ G2 miễn xét (EXEMPT), miễn phiếu đồng ý, không tuyển
    người. G3 theo bộ tính sinh thái (Lyles 2007 + Hsieh 1998). G6: bộ máy `mo_hinh_sinh_thai.py` (nhị thức âm offset
    log E — họ «sinh_thai» độc quyền; quasi-Poisson bổ sung; VIF; SMR theo tam phân vị). Kết luận dừng ở mức khu vực
    (Greenland & Robins 1994, PMID 8178788). Mọi số liệu là MÔ PHỎNG."""
    from gia_lap_kich_ban_them import _ky_g2, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    p = SINH_THAI
    ten = ("Mức sử dụng thuốc ức chế bơm proton theo xã/phường và tỷ suất gãy xương ở người từ 60 tuổi: nghiên cứu "
           "sinh thái")
    kb = _sao(cn, study=coh["study"], topic=coh["topic"], query_en=coh["query_en"],
              id_test="cross_sectional_sinh_thai", goc="cat_ngang_mo_ta", nen_g0_tu="thuan_tap_phoi_nhiem",
              mo_ta=("Nghiên cứu sinh thái (đơn vị là xã/phường; nhị thức âm offset log số ca kỳ vọng, tỷ số tỷ suất "
                     "mỗi 10 điểm % dùng PPI kéo dài)"),
              tieu_de=ten,
              bien_the={"sinh_thai": {
                  "cot_dan_so": "dan_so_60", "cot_ky_vong": "so_ca_ky_vong", "cot_phoi_nhiem": "pt_ppi_keo_dai",
                  "cot_ket_cuc": "so_ca_gay_xuong", "rr": p["rr"], "delta": p["delta"], "tb_x": 20, "sd_x": p["sd_x"],
                  "x_min": 1, "x_max": 60, "qua_phan_tan": p["qua_phan_tan"], "dan_min": 800, "dan_max": 2500,
                  "so_nam": 3, "ty_suat_chuan": 0.0133, "n_khung": p["n_khung"],
                  "he_so_hiep_bien": {"pt_corticoid": (5, 0.08, 2, 0.2), "pt_ho_ngheo": (8, 0.15, 4, 0.5)},
                  "he_so_ket_cuc": {"pt_corticoid": 0.02, "pt_ho_ngheo": 0.01}}})
    kb["xac_nhan"] = copy.deepcopy(coh.get("xac_nhan") or kb.get("xac_nhan"))
    kb["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã khu vực (mỗi dòng một xã/phường — mã nghiên cứu, không dùng mã hành chính)", "",
             "", "", ""),
            ("dan_so_60", "text", "Dân số từ 60 tuổi của khu vực (người, giữa giai đoạn 2023–2025)", "", "integer",
             "100", "20000"),
            ("so_ca_gay_xuong", "text", "Số ca gãy xương mới ở người từ 60 tuổi của khu vực trong 2023–2025 (KẾT CỤC "
             "CHÍNH)", "", "integer", "0", "3000"),
            ("so_ca_ky_vong", "text", "Số ca gãy xương kỳ vọng chuẩn hoá gián tiếp theo tuổi–giới (2023–2025)", "",
             "number", "0", "3000"),
            ("pt_ppi_keo_dai", "text", "Tỷ lệ người từ 60 tuổi dùng thuốc ức chế bơm proton kéo dài của khu vực (%, "
             "PHƠI NHIỄM)", "", "number", "0", "100"),
            ("pt_corticoid", "text", "Tỷ lệ người từ 60 tuổi dùng corticoid toàn thân kéo dài của khu vực (%)", "",
             "number", "0", "100"),
            ("pt_ho_ngheo", "text", "Tỷ lệ hộ nghèo của khu vực (%)", "", "number", "0", "100")],
        "ma_tran": [
            ("1", "tỷ suất gãy xương của khu vực (số ca gãy xương mới ở người từ 60 tuổi)", "ket_cuc_chinh",
             "so_ca_gay_xuong", "dem", "KC1",
             "Hồ sơ khám chữa bệnh: chẩn đoán gãy xương mới có phim X-quang, theo xã/phường cư trú", "SAP §4"),
            ("1", "số ca gãy xương kỳ vọng chuẩn hoá gián tiếp theo tuổi–giới", "thoi_gian", "so_ca_ky_vong",
             "lien_tuc", "TG1", "Dân số khu vực theo nhóm tuổi–giới × tỷ suất chuẩn của toàn địa bàn",
             "SAP §4 offset log số ca kỳ vọng"),
            ("1", "mức sử dụng thuốc ức chế bơm proton kéo dài của khu vực", "phoi_nhiem", "pt_ppi_keo_dai",
             "lien_tuc", "PN1", "Cơ sở dữ liệu kê đơn: người từ 60 tuổi có đơn PPI ≥ 12 tháng liên tục, chia dân "
             "số từ 60 tuổi", "SAP §4"),
            ("1", "tỷ lệ dùng corticoid toàn thân kéo dài của khu vực", "hiep_bien", "pt_corticoid", "lien_tuc",
             "HB1", "Cơ sở dữ liệu kê đơn, cùng định nghĩa ≥ 12 tháng", "SAP §5 hiệp biến khu vực"),
            ("1", "tỷ lệ hộ nghèo của khu vực", "hiep_bien", "pt_ho_ngheo", "lien_tuc", "HB2",
             "Danh sách hộ nghèo của chính quyền xã/phường", "SAP §5 hiệp biến khu vực"),
            ("1", "dân số từ 60 tuổi của khu vực", "mo_ta", "dan_so_60", "lien_tuc", "MT1", "Thống kê dân số",
             "Bảng 1 đặc điểm khu vực")]}
    pi = kb["pi"]
    pi["G0"] = copy.deepcopy(coh["pi"]["G0"])
    g0, g1, g3 = pi["G0"], pi["G1"], pi["G3"]
    ket_cuc = "Tỷ suất gãy xương ở người từ 60 tuổi theo khu vực"
    do_kc = ("Số ca gãy xương mới (chẩn đoán gãy xương có phim X-quang trong hồ sơ, theo xã/phường cư trú) ở người từ "
             "60 tuổi của khu vực, so với số ca kỳ vọng chuẩn hoá gián tiếp theo tuổi–giới")
    moc = "Cộng dồn 3 năm 2023–2025"
    quan_the = ("Các xã/phường của địa bàn nghiên cứu — số liệu gộp về người từ 60 tuổi cư trú tại mỗi khu vực, không "
                "có dữ liệu cá thể")
    g0.update({
        "population": quan_the,
        "intervention": ("Phơi nhiễm khu vực: tỷ lệ người từ 60 tuổi dùng thuốc ức chế bơm proton kéo dài (≥ 12 tháng "
                         "liên tục)"),
        "comparison": "Khu vực có tỷ lệ dùng PPI kéo dài thấp hơn (so sánh theo mỗi 10 điểm phần trăm)",
        "outcomes": ["Tỷ suất gãy xương ở người từ 60 tuổi theo khu vực (số ca quan sát so với số ca kỳ vọng)",
                     "Tỷ suất gãy cổ xương đùi theo khu vực"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": ("Tỷ suất gãy xương của khu vực không liên quan với tỷ lệ dùng PPI kéo dài (tỷ số tỷ suất "
                          "mỗi 10 điểm phần trăm bằng 1)"),
        "hypothesis_h1": ("Tỷ suất gãy xương của khu vực liên quan với tỷ lệ dùng PPI kéo dài (tỷ số tỷ suất mỗi 10 "
                          "điểm phần trăm khác 1)"),
        "expected_direction": "Khu vực dùng PPI kéo dài nhiều hơn có tỷ suất gãy xương cao hơn",
        "finer_feasible": vi("Đạt — số liệu gộp theo xã/phường có sẵn trong thống kê dân số, cơ sở dữ liệu kê đơn và "
                             "hồ sơ khám chữa bệnh; trích và phân tích trong 6 tháng"),
        "finer_novel": vi("Đạt — chưa có số liệu mức quần thể về sử dụng PPI kéo dài và gãy xương tại địa bàn (theo "
                          "nền bằng chứng G0)"),
        "finer_ethical": vi("Đạt — chỉ dùng số liệu gộp theo khu vực, không có dữ liệu cá thể, không can thiệp"),
        "finer_relevant": vi("Đạt — chỉ ra khu vực cần ưu tiên rà soát kê PPI kéo dài ở người cao tuổi"),
        "novelty_justification": vi("Các phân tích gộp nghiên cứu quan sát cá thể (PMID 26462494) báo nguy cơ gãy "
                                    "xương tăng vừa phải ở người dùng PPI; chưa có mô tả mức quần thể theo xã/phường "
                                    "tại địa bàn"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; nghiên cứu "
                                          "sinh thái trên số liệu gộp, không tuyển người"),
        "ket_cuc_quan_trong_voi_nguoi_benh": (f"Kết cục chính «{ket_cuc}» gắn trực tiếp với gánh nặng gãy xương của "
                                              "người cao tuổi tại địa bàn (nhận định của PI giả lập)")})
    muc_bt = {
        "don_vi_khu_vuc": (
            "Đơn vị phân tích là xã/phường. Khung mẫu: mọi xã/phường của địa bàn nghiên cứu (302 khu vực). Đưa vào khu "
            "vực có đủ dân số theo nhóm tuổi–giới, số ca gãy xương và tỷ lệ dùng PPI kéo dài của 2023–2025; loại khu "
            "vực thiếu dân số theo tuổi–giới (không tính được số ca kỳ vọng) hoặc thiếu số liệu kê đơn. Đơn vị phân "
            "tích là khu vực, không phải người"),
        "phoi_nhiem_khu_vuc": (
            "Tỷ lệ người từ 60 tuổi của khu vực có đơn thuốc ức chế bơm proton ≥ 12 tháng liên tục (≥ 80% số ngày có "
            "thuốc) trong 2022, chia dân số từ 60 tuổi — đo trước giai đoạn kết cục 2023–2025 (độ trễ 1 năm); tỷ số "
            "tỷ suất trình bày cho mỗi Δ = 10 điểm phần trăm"),
        "ket_cuc_ky_vong": (
            "Ca gãy xương mới: chẩn đoán gãy xương (ICD-10 S22, S32, S42, S52, S62, S72, S82, M48.4, M80) có phim "
            "X-quang trong hồ sơ, đếm theo xã/phường cư trú. Số ca kỳ vọng chuẩn hoá gián tiếp: dân số khu vực theo 8 "
            "nhóm tuổi–giới × tỷ suất gãy xương chuẩn của toàn địa bàn cùng nhóm, cộng 3 năm; dân số chuẩn là toàn địa "
            "bàn nghiên cứu, tỷ suất chuẩn tính trên chính số liệu 2023–2025 (Dufault & Klar 2011)"),
        "hiep_bien_khu_vuc": (
            "Hai hiệp biến khu vực chọn theo sơ đồ nhân quả cấp khu vực: tỷ lệ dùng corticoid toàn thân kéo dài "
            "(liên quan cả kê PPI lẫn loãng xương) và tỷ lệ hộ nghèo (liên quan tiếp cận khám và nguy cơ ngã); tuổi và "
            "giới kiểm soát qua số ca kỳ vọng; đa cộng tuyến đánh giá bằng hệ số phóng đại phương sai (Morgenstern "
            "1995)"),
        "nguy_bien_sinh_thai": (
            "Kết luận chỉ ở mức khu vực: liên quan giữa tỷ lệ dùng PPI và tỷ suất gãy xương của xã/phường không cho "
            "biết người dùng PPI có nguy cơ cao hơn người không dùng; sai lệch sinh thái và nhiễu cấp cá thể không "
            "kiểm soát được bằng dữ liệu gộp — nêu ở phần hạn chế (Greenland & Robins 1994)"),
        "phan_tich_sinh_thai": (
            "Hồi quy nhị thức âm NB2 theo khu vực, offset log số ca kỳ vọng, hiệu chỉnh hai hiệp biến khu vực; tỷ số "
            "tỷ suất mỗi 10 điểm phần trăm dùng PPI kéo dài kèm KTC 95%; kiểm định tỷ số hợp lý so với Poisson; "
            "quasi-Poisson bổ sung; SMR theo tam phân vị phơi nhiễm (Gardner 1995)")}
    g1.update({
        "design_rationale": vi("Câu hỏi về liên quan mức quần thể giữa kê PPI kéo dài và gánh nặng gãy xương của từng "
                               "khu vực, nhằm chỉ ra nơi cần ưu tiên rà soát kê đơn; số liệu gộp theo xã/phường có sẵn "
                               "trong thống kê thường quy, không cần trích hồ sơ từng người — nghiên cứu sinh thái "
                               "nhiều khu vực, một giai đoạn (Morgenstern 1995)"),
        "objectives": ["Ước lượng tỷ số tỷ suất gãy xương ở người từ 60 tuổi theo mỗi 10 điểm phần trăm dùng thuốc ức "
                       "chế bơm proton kéo dài của khu vực, bằng nghiên cứu sinh thái trên các xã/phường của địa bàn"],
        "research_question": ("Ở các xã/phường của địa bàn, khu vực có tỷ lệ người từ 60 tuổi dùng thuốc ức chế bơm "
                              "proton kéo dài cao hơn có tỷ suất gãy xương ở người từ 60 tuổi cao hơn không, sau khi "
                              "chuẩn hoá theo tuổi–giới và hiệu chỉnh hiệp biến khu vực?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc,
                            "type": "đếm (số ca theo khu vực, phân tích bằng tỷ suất so với số ca kỳ vọng)"},
        "secondary_outcomes": ["Tỷ suất gãy cổ xương đùi theo khu vực"],
        "population": quan_the,
        "inclusion_criteria": ["Xã/phường thuộc địa bàn nghiên cứu trong suốt 2022–2025 (không sáp nhập, chia tách)",
                               "Có dân số từ 60 tuổi theo nhóm tuổi–giới của giai đoạn 2023–2025",
                               "Có số liệu kê đơn PPI năm 2022 và số ca gãy xương 2023–2025"],
        "exclusion_criteria": ["Khu vực thiếu dân số từ 60 tuổi theo nhóm tuổi–giới (không tính được số ca kỳ vọng)",
                               "Khu vực thiếu số liệu kê đơn PPI"],
        "setting": ("Các xã/phường của địa bàn một tỉnh — đơn vị chủ trì: phòng khám ngoại trú bệnh viện; số liệu từ "
                    "thống kê dân số, cơ sở dữ liệu kê đơn và hồ sơ khám chữa bệnh"),
        "study_period": "Dữ liệu 2022-01 đến 2025-12; trích số liệu gộp và phân tích 2027-03 đến 2027-08",
        "intervention_or_exposure": ("Tỷ lệ người từ 60 tuổi dùng thuốc ức chế bơm proton kéo dài của khu vực (%, năm "
                                     "2022)"),
        "comparator": "Khu vực có tỷ lệ dùng PPI kéo dài thấp hơn (so sánh theo mỗi 10 điểm phần trăm)",
        "recruitment_strategy": ("Không tuyển người — lấy toàn bộ xã/phường của địa bàn có đủ số liệu gộp theo tiêu "
                                 "chuẩn chọn"),
        "follow_up_schedule": "Không theo dõi người — số ca đếm cộng dồn 2023–2025 của mỗi khu vực",
        "estimand": {"population": "Các xã/phường của địa bàn nghiên cứu có đủ số liệu",
                     "treatment_condition": ("Tỷ lệ dùng PPI kéo dài của khu vực cao hơn 10 điểm phần trăm so với "
                                             "thấp hơn"),
                     "variable": "Số ca gãy xương ở người từ 60 tuổi so với số ca kỳ vọng chuẩn hoá (2023–2025)",
                     "intercurrent_events_strategy": "Không áp dụng (số liệu gộp theo khu vực, không theo dõi người)",
                     "population_summary_measure": ("Tỷ số tỷ suất mỗi 10 điểm phần trăm (nhị thức âm, hiệu chỉnh "
                                                    "hiệp biến khu vực)")},
        "background_problem": vi("Dùng thuốc ức chế bơm proton đi kèm nguy cơ gãy xương cao hơn (PMID 26462494); mức "
                                 "kê PPI kéo dài và gánh nặng gãy xương khác nhau giữa các xã/phường, nhưng chưa có số "
                                 "liệu mức quần thể để ưu tiên rà soát kê đơn"),
        "evidence_summary": copy.deepcopy(coh["pi"]["G1"]["evidence_summary"]),
        "knowledge_gap": vi("Khoảng trống cần lấp: chưa có mô tả mức quần thể (theo xã/phường) về liên quan giữa tỷ lệ "
                            "dùng PPI kéo dài và tỷ suất gãy xương ở người cao tuổi tại địa bàn"),
        "benefit_risk_rationale": ("Không có người tham gia, không can thiệp — chỉ dùng số liệu gộp theo khu vực, nguy "
                                   "cơ tối thiểu"),
        "study_schema_timeline": ("Lập khung 302 xã/phường → trích dân số theo tuổi–giới, số ca gãy xương 2023–2025 và "
                                  "tỷ lệ dùng PPI kéo dài 2022 → tính số ca kỳ vọng chuẩn hoá gián tiếp → hồi quy nhị "
                                  "thức âm theo khu vực"),
        "intervention_dose_adherence": "N/A — không có can thiệp, không có người tham gia",
        "stopping_rescue_rules": "N/A — không có người tham gia, không can thiệp",
        "critical_to_quality": vi("Cùng định nghĩa ca gãy xương và phơi nhiễm cho mọi khu vực; dân số chuẩn và tỷ suất "
                                  "chuẩn khai trước khi trích số liệu"),
        "monitoring_plan": vi("Hai người kiểm độc lập bảng số liệu khu vực trước khi khoá dữ liệu"),
        "data_collection_method": ("Trích số liệu gộp theo xã/phường từ thống kê dân số (dân số theo tuổi–giới), cơ sở "
                                   "dữ liệu kê đơn (tỷ lệ dùng PPI và corticoid kéo dài) và hồ sơ khám chữa bệnh (số "
                                   "ca gãy xương theo nơi cư trú); không thu thập dữ liệu trên người"),
        "sampling_design": ["khac:mọi xã/phường của địa bàn có đủ số liệu gộp — không chọn mẫu người"],
        "bias_controls": [
            {"sai_lech": "Ngụy biện sinh thái (sai lệch giữa cấp khu vực và cấp cá thể)",
             "bien_phap": ("Kết luận dừng ở mức khu vực, không suy ra nguy cơ của người dùng PPI; nêu ở phần hạn chế "
                           "(Greenland & Robins 1994)"),
             "chieu": ("Liên quan khu vực có thể lớn hơn, nhỏ hơn hoặc ngược chiều liên quan cá thể — không dự đoán "
                       "được chiều")},
            {"sai_lech": "Nhiễu cấp khu vực",
             # «hiệp biến cấp khu vực định trước» cùng chữ SAP §4 ⇒ thống kê viên nối được dòng đối chiếu (SL-05)
             "bien_phap": ("Hiệu chỉnh hai hiệp biến cấp khu vực định trước (corticoid kéo dài, hộ nghèo); tuổi và "
                           "giới kiểm soát qua số ca kỳ vọng chuẩn hoá; báo hệ số phóng đại phương sai"),
             "chieu": "Khu vực dùng nhiều PPI cũng dùng nhiều corticoid ⇒ tỷ số tỷ suất chưa hiệu chỉnh lệch lên"},
            {"sai_lech": "Phân loại sai phơi nhiễm trong khu vực",
             "bien_phap": ("Phơi nhiễm từ cơ sở dữ liệu kê đơn, cùng định nghĩa ≥ 12 tháng cho mọi khu vực, đo năm "
                           "2022 trước giai đoạn kết cục"),
             "chieu": "PPI tự mua không có trong dữ liệu kê đơn; với dữ liệu gộp, sai lệch có thể theo cả hai chiều"}],
        "risk_register": [
            {"id": "R1", "loai": "Nguồn dữ liệu", "rui_ro": "Thiếu số liệu kê đơn hoặc dân số theo tuổi–giới ở một số "
             "khu vực", "giam_thieu": "Đối chiếu sớm danh sách khu vực có đủ số liệu với khung mẫu",
             "capa": "Báo số khu vực bị loại kèm lý do ở sơ đồ luồng", "chu_nhan": "Quản lý dữ liệu",
             "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"},
            {"id": "R2", "loai": "Sai lệch", "rui_ro": "Nhiễu cấp khu vực và ngụy biện sinh thái",
             "giam_thieu": "Áp dụng đúng các biện pháp trong bảng kiểm soát sai lệch của đề cương",
             "capa": "Nêu chiều sai lệch ở phần hạn chế; không suy luận cấp cá thể", "chu_nhan": "Nhà phương pháp",
             "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"},
            {"id": "R3", "loai": "Phân tích số liệu", "rui_ro": "Tính sai số ca kỳ vọng do lệch nhóm tuổi–giới",
             "giam_thieu": "Hai người kiểm độc lập bảng dân số và tỷ suất chuẩn",
             "capa": "Chạy lại phân tích sau khi sửa; ghi vào nhật ký sai lệch", "chu_nhan": "Thống kê viên",
             "xac_suat": "Thấp", "tac_dong": "Trung bình", "trang_thai": "Mở"}],
        "bien_the_thiet_ke": {
            "ma": "ecological",
            "ly_do": ("Câu hỏi ở mức quần thể (gánh nặng gãy xương của từng xã/phường theo mức kê PPI kéo dài), số "
                      "liệu gộp có sẵn từ thống kê thường quy — nghiên cứu sinh thái nhiều khu vực, không cần dữ liệu "
                      "cá thể (Morgenstern 1995)"),
            **muc_bt,
            "co_mau": {
                "phuong_phap": ("Lực Wald của hệ số phơi nhiễm trong hồi quy nhị thức âm có offset (Lyles 2007), hiệu "
                                "chỉnh hiệp biến bằng hệ số phóng đại phương sai 1/(1 − R²) (Hsieh 1998); α hai phía "
                                "0,05"),
                "nguon": ("PMID 16817148 (Lyles 2007); PMID 9699234 (Hsieh 1998); tỷ số tỷ suất 1,031 mỗi 10 điểm % "
                          "quy đổi từ RR cá thể 1,33 (Zhou 2016, PMID 26462494) theo mô hình tuyến tính của tỷ suất "
                          "khu vực (Morgenstern 1995, PMID 7639884) quanh tỷ lệ dùng PPI 20%; độ lệch chuẩn phơi "
                          "nhiễm 12 điểm %, 60 ca kỳ vọng mỗi khu vực, α quá phân tán 0,02 và R² hiệp biến 0,25 là giả "
                          "định của chủ nhiệm, chưa có số liệu tại địa bàn"),
                "ket_qua": (f"{p['n']} khu vực có đủ số liệu (tối thiểu 287 khu vực); lực 80,5% phát hiện tỷ số tỷ "
                            "suất 1,031 mỗi 10 điểm phần trăm"),
                "tham_so": {k: p[k] for k in ("rr", "delta", "sd_x", "ky_vong", "qua_phan_tan", "r2_hiep_bien", "n")}
                | {"alpha": 0.05, "luc": 0.80}}}})
    g3.update({"dropout": 0.0, "powered_for_outcome": ket_cuc, "confirmed_n": p["n"],
               "hypothesis_type": "superiority",
               "prevalence_source": vi("Công thức ước lượng một tỷ lệ của mã chuỗi cắt ngang chỉ để đối chiếu — lực "
                                       "theo bộ tính nghiên cứu sinh thái (Lyles 2007, PMID 16817148; Hsieh 1998, "
                                       "PMID 9699234) khai ở gate_params.G1.bien_the_thiet_ke.co_mau"),
               "dropout_source": ("Không áp dụng — số liệu gộp theo khu vực, không mất người tham gia; khu vực thiếu "
                                  "số liệu báo ở sơ đồ luồng"),
               "software": "run_g3_auto.py (bộ tính nghiên cứu sinh thái — Lyles 2007; Hsieh 1998)",
               "confirmed_n_method": vi(f"{p['n']} khu vực theo lực Wald của hồi quy nhị thức âm có offset (khai ở "
                                        "gate_params.G1.bien_the_thiet_ke.co_mau)")})
    kb["ho_so_tron_vong"] = _ho_so_sinh_thai(cn["ho_so_tron_vong"], vi, _ky_g2, _tra_loi_sap)
    return kb


def _ho_so_sinh_thai(goc: Dict[str, Any], vi: Callable[[str], str], ky_g2: Callable,
                     tra_loi_sap: Callable) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """Hồ sơ trọn vòng (G2 → G10) của nghiên cứu sinh thái — sao từ hồ sơ cắt ngang mô tả, ghi đè phần nói về thiết kế,
    người tham gia và kết quả."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {"protocol_version": "1.0",
                "public_title": "Sử dụng thuốc ức chế bơm proton và gãy xương theo xã/phường (nghiên cứu sinh thái)",
                "health_condition": "Gãy xương ở người cao tuổi (ICD-10 S72, M80)",
                "recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA", "registration_required": False,
                "icf_waiver_requested": True}
    # hồi cứu số liệu thứ cấp đã gộp (STROBE 4 «hướng thời gian» của đề cương nộp lấy từ G2)
    hs["ky_G2"] = ky_g2("RETROSPECTIVE_SECONDARY_DATA", "NOT_REQUIRED", mien_icf=True, quyet_dinh="EXEMPT")
    dan_so = "Chỉ khu vực có từ 1000 người từ 60 tuổi trở lên"
    hs["tra_loi_G4"] = tra_loi_sap(
        "Không áp dụng — nghiên cứu sinh thái trên số liệu gộp, không có người tham gia, không có can thiệp",
        vi("Hiệp biến khu vực chọn theo sơ đồ nhân quả cấp khu vực: tỷ lệ dùng corticoid toàn thân kéo dài và tỷ lệ "
           "hộ nghèo liên quan cả mức kê PPI lẫn tỷ suất gãy xương; tuổi và giới kiểm soát qua số ca kỳ vọng chuẩn "
           "hoá gián tiếp"),
        ("Số ca theo khu vực tuân phân phối nhị thức âm với offset log số ca kỳ vọng; log tỷ suất tuyến tính theo phơi "
         "nhiễm khu vực; báo kiểm định tỷ số hợp lý so với Poisson; hệ số phóng đại phương sai dưới 5; ít nhất 10 khu "
         "vực cho mỗi tham số của mô hình"),
        "Không áp dụng — số liệu gộp theo khu vực không có đặc điểm từng người để phân nhóm",
        dan_so)
    ts_st = {"loai_dac_thu": "sinh_thai", "outcome": "so_ca_gay_xuong", "ky_vong": "so_ca_ky_vong",
             "phoi_nhiem": "pt_ppi_keo_dai", "delta": 10, "covariates": ["pt_corticoid", "pt_ho_ngheo"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Nghiên cứu sinh thái: tỷ số tỷ suất gãy xương mỗi 10 điểm % dùng PPI kéo dài (nhị thức "
                           "âm offset log số ca kỳ vọng) + quasi-Poisson + SMR theo tam phân vị"), "tham_so": ts_st},
                {"id": "DN_dan_so", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": dan_so,
                 "mo_ta": "Độ nhạy: chỉ khu vực có từ 1000 người từ 60 tuổi", "ke_thua": True,
                 "tham_so": {"loc": "dan_so_60 >= 1000"}},
                # SAP §4 hứa «phân tích bổ sung quasi-Poisson» trong câu ⇒ mục riêng neo đúng mệnh đề (chay_sap_g6
                # chặn phân tích phụ viết trong câu mà đặc tả không có); cùng bộ máy, đọc khối quasi_poisson
                {"id": "PP_quasi_poisson", "vai": "phu", "sap_muc": "§4", "sap_neo": "phân tích bổ sung quasi-Poisson",
                 "mo_ta": "Phân tích bổ sung quasi-Poisson (sai số chuẩn nhân căn φ Pearson)", "ke_thua": True}]
    dv = "Tỷ số tỷ suất mỗi 10 điểm % dùng PPI kéo dài (KTC 95%)"
    hs["dien_giai"] = {
        "bang": [_dong("Gãy xương ở người từ 60 tuổi — nhị thức âm (phân tích chính)", dv, "st_rr", "G6",
                       "Liên quan mức khu vực sau chuẩn hoá tuổi–giới và hiệu chỉnh hiệp biến khu vực"),
                 _dong("Gãy xương — quasi-Poisson (phân tích bổ sung)", dv, "st_rr_qp", "G6_PP_quasi_poisson",
                       "Cùng chiều với phân tích chính khi kết luận không phụ thuộc giả định phân phối"),
                 _dong("Độ nhạy: khu vực có từ 1000 người từ 60 tuổi", dv, "st_rr", "G6_DN_dan_so",
                       "Gần ước lượng chính khi khu vực nhỏ không chi phối kết quả")],
        "muc_2": ("Trên {st_n} xã/phường, mỗi 10 điểm phần trăm người từ 60 tuổi dùng thuốc ức chế bơm proton kéo dài "
                  "cao hơn đi kèm tỷ suất gãy xương ở người từ 60 tuổi gấp {st_rr} lần (KTC 95% {st_rr_duoi}–"
                  "{st_rr_tren}; p = {st_rr_p}), sau chuẩn hoá tuổi–giới và hiệu chỉnh hai hiệp biến khu vực. Phân "
                  "tích bổ sung quasi-Poisson cho {st_rr_qp} (KTC 95% {st_rr_qp_duoi}–{st_rr_qp_tren}). SMR của tam "
                  "phân vị phơi nhiễm thấp nhất là {st_smr_1} và cao nhất là {st_smr_3}. Đây là liên quan ở mức khu "
                  "vực: không suy ra được người dùng PPI có nguy cơ cao hơn người không dùng. Hai trục được báo tách "
                  "riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng."),
        "muc_3": ("Phân tích gộp 18 nghiên cứu quan sát cá thể (Zhou 2016, PMID 26462494) báo RR 1,33 (KTC 95% "
                  "1,15–1,54) cho gãy xương mọi vị trí ở người dùng PPI. Hai con số không so trực tiếp được: RR của "
                  "phân tích gộp so người dùng với người không dùng, còn tỷ số tỷ suất ở đây so khu vực theo mỗi 10 "
                  "điểm phần trăm dùng PPI và chịu sai lệch sinh thái."),
        "muc_4": ("Điểm mạnh: mọi xã/phường của địa bàn có đủ số liệu, số ca kỳ vọng chuẩn hoá gián tiếp theo "
                  "tuổi–giới, phơi nhiễm đo trước giai đoạn kết cục, phân tích theo SAP đã khoá. Hạn chế: ngụy biện "
                  "sinh thái — liên quan khu vực không cho biết nguy cơ của từng người (Greenland & Robins 1994); "
                  "nhiễu cấp cá thể (loãng xương, ngã, thể trạng) không đo được bằng dữ liệu gộp; PPI tự mua không có "
                  "trong dữ liệu kê đơn nên phơi nhiễm đo thiếu không đều giữa khu vực, với dữ liệu gộp sai lệch có "
                  "thể lệch theo cả hai hướng; nhiễu cấp khu vực còn sót (tỷ lệ loãng xương, mức tiếp cận đo mật độ "
                  "xương) có thể phóng đại liên quan; di cư giữa khu vực làm lệch mẫu số; một tỉnh, một giai đoạn."),
        "muc_5": ("Hàm ý cho thực hành: kết quả giúp chọn xã/phường cần ưu tiên rà soát kê PPI kéo dài ở người cao "
                  "tuổi, không dùng để đánh giá nguy cơ của từng người bệnh. Kết quả chỉ khái quát cho các xã/phường "
                  "của địa bàn và người từ 60 tuổi trong giai đoạn 2023–2025. Hướng tiếp: thuần tập có dữ liệu cá "
                  "thể tại các khu vực có SMR cao.")}
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trên {st_n} xã/phường, mỗi 10 điểm phần trăm dùng PPI kéo dài cao hơn đi "
                                            "kèm tỷ suất gãy xương ở người từ 60 tuổi gấp {st_rr} lần (KTC 95% "
                                            "{st_rr_duoi}–{st_rr_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Tỷ suất gãy xương ở người từ 60 tuổi theo khu vực tăng theo tỷ lệ dùng "
                                            "PPI kéo dài của xã/phường; kết luận ở mức khu vực, không suy ra nguy cơ "
                                            "của từng người."),
        r"khong chua ket cuc phu": "{kc_phu_khong_phan_tich}",
        r"khong chay gan da tri": ("Không gán đa trị — phân tích chỉ gồm khu vực có đủ số liệu (khu vực đầy đủ), khu "
                                   "vực thiếu số liệu báo ở sơ đồ luồng, khớp SAP §6"),
        r"giai thich sinh hoc": ("PPI giảm hấp thu canxi; nghiên cứu này ở mức khu vực nên không đánh giá cơ chế ở "
                                 "từng người"),
        r"diem manh khac": "Mô hình chính và phân tích độ nhạy quasi-Poisson đều định trước trong kế hoạch phân tích",
        r"phan tich so sanh khi co ket qua": ("Đối chiếu ở đoạn so sánh với Zhou 2016 (PMID 26462494)"),
        r"mesh terms": "Proton Pump Inhibitors; Fractures, Bone; Aged; Ecological Studies; Small-Area Analysis"})
    hs["tra_loi_G7"] = list(tl.items())
    hs["tac_gia_G7"] = {**hs["tac_gia_G7"],
                        "author_contributions": ("Tác giả 1: ý tưởng, thiết kế, trích số liệu gộp, viết bản thảo; Tác "
                                                 "giả 2: kế hoạch phân tích, phân tích số liệu, duyệt bản thảo "
                                                 "(CRediT)"),
                        "data_sharing_statement": ("Bảng số liệu gộp theo khu vực (đã thay mã hành chính bằng mã "
                                                   "nghiên cứu), mã phân tích và từ điển dữ liệu được cung cấp theo "
                                                   "yêu cầu gửi tác giả liên lạc; không có dữ liệu cá thể")}
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": ("Sử dụng thuốc ức chế bơm proton theo xã/phường và gãy xương ở người từ 60 tuổi: nghiên cứu sinh "
                    "thái"),
        "thiet_ke": "Nghiên cứu sinh thái (dữ liệu gộp theo khu vực)",
        "ly_do": ("Phân tích sinh thái theo SAP, tỷ số tỷ suất {st_rr} (KTC 95% {st_rr_duoi}–{st_rr_tren}) mỗi 10 "
                  "điểm phần trăm bằng nhị thức âm có offset. Cần nói rõ hơn giới hạn suy luận mức khu vực."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — số ca kỳ vọng", "Ghi rõ dân số chuẩn và tỷ suất chuẩn của chuẩn hoá gián tiếp "
                                                      "(STROBE mục 8)")],
        "cau_hoi": ["Di cư giữa các xã/phường trong 2022–2025 có làm lệch mẫu số không?",
                    "Độ trễ 1 năm giữa phơi nhiễm và kết cục dựa trên căn cứ nào?"],
        "checklist": "STROBE (cắt ngang — nghiên cứu sinh thái)",
        "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": "mục 12b (tương tác — không áp dụng), mục 13a (số khu vực ở từng bước)"}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "team": "Chủ nhiệm đề tài (BS. Nguyễn Văn A), thống kê viên, quản lý dữ liệu",
        "budget": "Kinh phí đơn vị cấp cho trích số liệu gộp và phân tích",
        "bias_risks": ("Ngụy biện sinh thái; nhiễu cấp khu vực và cấp cá thể; phân loại sai phơi nhiễm do PPI tự mua; "
                       "di cư giữa khu vực"),
        "bias_controls": ("Kết luận dừng ở mức khu vực; chuẩn hoá gián tiếp theo tuổi–giới; hiệu chỉnh hai hiệp biến "
                          "khu vực, báo VIF; phơi nhiễm đo trước giai đoạn kết cục; độ nhạy bỏ khu vực nhỏ"),
        "timeline": ("8 tháng: chuẩn bị và đạo đức 2 tháng; trích số liệu gộp 2 tháng; phân tích 2 tháng; viết 2 "
                     "tháng"),
        "literature_review": ("Phân tích gộp nghiên cứu quan sát cá thể (Zhou 2016, PMID 26462494) ghi nhận nguy cơ "
                              "gãy xương tăng ở người dùng PPI; nguyên lý và giới hạn của nghiên cứu sinh thái theo "
                              "Morgenstern 1995 (PMID 7639884) và Greenland & Robins 1994 (PMID 8178788)"),
        "theoretical_framework_not_applicable": ("Nghiên cứu sinh thái dịch tễ học — không dựa trên khung lý thuyết "
                                                 "hành vi; mô hình nhân quả cấp khu vực trình bày bằng sơ đồ"),
        "literature_consensus": ("Các nghiên cứu quan sát cá thể cùng chiều: dùng PPI đi kèm nguy cơ gãy xương tăng "
                                 "nhẹ–vừa (PMID 26462494)"),
        "literature_disagreements": ("Độ lớn liên quan khác nhau theo vị trí gãy và thời gian dùng; liên quan mức quần "
                                     "thể có thể khác liên quan cá thể"),
        "summary": ("Bối cảnh: mức kê PPI kéo dài và gánh nặng gãy xương khác nhau giữa các xã/phường. Mục tiêu: ước "
                    "lượng tỷ số tỷ suất gãy xương ở người từ 60 tuổi theo tỷ lệ dùng PPI kéo dài của khu vực. Phương "
                    "pháp: nghiên cứu sinh thái trên các xã/phường, hồi quy nhị thức âm với offset log số ca kỳ vọng "
                    "chuẩn hoá gián tiếp."),
        "pilot": "Thử phiếu trích số liệu gộp trên số liệu năm 2021 của 10 xã/phường trước khi trích chính thức",
        "safety_plan": "Không có người tham gia, không can thiệp — không có kế hoạch an toàn cho người tham gia",
        "instrument": {"name": "Phiếu trích số liệu gộp theo khu vực (soạn cho đề tài)",
                       "source": "Thống kê dân số, cơ sở dữ liệu kê đơn và hồ sơ khám chữa bệnh (ma trận G3)",
                       "note": ("Không phải thang đo/PROM — phiếu trích số liệu gộp theo xã/phường; thử trên số liệu "
                                "năm 2021 của 10 xã/phường")},
        "limitations": ("Ngụy biện sinh thái — không suy luận nguy cơ cá thể; nhiễu cấp cá thể không đo được; PPI tự "
                        "mua không có trong dữ liệu kê đơn; di cư giữa khu vực; một tỉnh, một giai đoạn"),
        "routine_code_validation": ("Chưa có nghiên cứu kiểm định mã ICD-10 gãy xương tại địa bàn; nhóm tự kiểm định "
                                    "bằng cách đối chiếu mã chẩn đoán với phim X-quang trên mẫu hồ sơ của đợt thử "
                                    "phiếu và đối chiếu tỷ lệ dùng PPI tính từ cơ sở dữ liệu kê đơn với số liệu cấp "
                                    "phát của 10 xã/phường"),
        "routine_database_access": ("Nhóm nghiên cứu được đơn vị và cơ quan quản lý cấp quyền nhận bảng số liệu gộp "
                                    "theo xã/phường (dân số theo tuổi–giới, số ca gãy xương, tỷ lệ dùng PPI và "
                                    "corticoid kéo dài) — không nhận dữ liệu cá thể")}
    return hs


#: 17/12/2026 (loại 12/23 — nghiên cứu liên quan di truyền): tham số MÔ PHỎNG của kịch bản. Biến thể định trước là
#: CYP2C9*3 (rs1057910) — alen chuyển hoá kém của enzym chuyển hoá phần lớn NSAID; cả ca lẫn chứng đều là người từ 60
#: tuổi CÓ dùng NSAID trong 30 ngày trước ngày chỉ điểm, nên phơi nhiễm khảo sát là KIỂU GEN. Tỷ số chênh cần phát hiện
#: 1,74 cho mỗi bản sao alen *3 và tần số alen thứ yếu 0,068 ở nhóm chứng quy từ Figueiras 2016 (PMID 26544900,
#: bệnh–chứng đa trung tâm 577 ca / 1343 chứng: người mang *3 dùng NSAID > 0,5 DDD có OR 16,92 (KTC 95% 4,96–57,59) so
#: với 9,72 (4,55–20,76) ở người không mang ⇒ OR mỗi bản sao alen ≈ 1,74; 177/1343 người nhóm chứng mang *3 ⇒ tần số
#: alen thứ yếu ≈ 0,068). Bộ tính `co_mau_bien_the._tinh_di_truyen` (Slager & Schaid 2001, PMID 11588398; α 0,05; lực
#: 0,90; 2 chứng mỗi ca; hệ số nội phối F = 0) ⇒ 320 ca và 640 chứng; lấy mẫu máu 984 người để trừ hao mẫu không đọc
#: được kiểu gen. Tỷ lệ người dân tộc Kinh 93% là GIẢ ĐỊNH của kịch bản (dùng cho độ nhạy phân tầng quần thể).
DI_TRUYEN = {"or_moi_alen": 1.74, "maf": 0.068, "hwe_f": 0.0, "ty_le_chung": 2, "luc": 0.90, "n": 960, "n_ca": 320,
             "n_chung": 640, "n_lay_mau": 984, "p0_mang": 0.1314, "ty_le_kinh": 0.93}


def _di_truyen(bc: Dict[str, Any], vi: Callable[[str], str]) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """NGHIÊN CỨU LIÊN QUAN DI TRUYỀN (17/12/2026 — phạm vi mọi loại nghiên cứu: loại «genetic_association», STROBE
    2007 của mã chuỗi bệnh–chứng CỘNG phần bổ sung STREGA 2009, phải đi trọn G0 → G10 trên CI).

    Kế thừa kịch bản bệnh–chứng NSAID–xuất huyết tiêu hoá trên (cùng mã đề tài + chủ đề + câu tìm ⇒ đọc thẳng nền G0 đã
    lưu của gốc, `nen_g0_tu`; tiêu đề riêng `tieu_de`), nay THU HẸP quần thể: cả ca lẫn chứng đều là người từ 60 tuổi CÓ
    dùng NSAID trong 30 ngày trước ngày chỉ điểm, và phơi nhiễm khảo sát là KIỂU GEN CYP2C9*3 (rs1057910) — số bản sao
    alen thứ yếu 0/1/2. Khác bệnh–chứng gốc (phơi nhiễm là thuốc, hỏi bằng phỏng vấn): ở đây phơi nhiễm có từ lúc sinh,
    đo bằng xét nghiệm, nên không có sai lệch nhớ lại và không bị bệnh tác động ngược; đổi lại có hai nguy cơ riêng —
    lỗi định kiểu gen và nhiễu do phân tầng quần thể (STREGA 2009, PMID 19189221; Wigginton 2005, PMID 15789306; Price
    2006, PMID 16862161). Mô hình chính là hồi quy logistic CỘNG TÍNH theo số bản sao alen, hiệu chỉnh tuổi và giới
    (bộ máy `mo_hinh_lien_quan_di_truyen.py`, họ SAP «di_truyen» độc quyền); báo kèm tần số kiểu gen và tần số alen hai
    nhóm, cân bằng Hardy–Weinberg ở nhóm chứng bằng kiểm định CHÍNH XÁC, kiểm định xu hướng Cochran–Armitage trên bảng
    kiểu gen (Sasieni 1997, PMID 9423247) và các mô hình bổ sung trội, lặn, kiểu gen 2 bậc tự do. G3 theo bộ tính liên
    quan di truyền (Slager & Schaid 2001). G2 KHÔNG miễn phiếu đồng ý: có lấy mẫu máu để định kiểu gen. Mọi số liệu là
    MÔ PHỎNG."""
    from gia_lap_kich_ban_them import _ky_g2, _nhom_gioi, _tra_loi_sap  # noqa: PLC0415 — tránh nhập vòng

    p = DI_TRUYEN
    ten = ("Đa hình CYP2C9*3 và xuất huyết tiêu hoá trên ở người từ 60 tuổi dùng thuốc chống viêm không steroid: "
           "nghiên cứu bệnh–chứng liên quan di truyền")
    dt = _sao(bc, id_test="case_control_di_truyen", nen_g0_tu="benh_chung", tieu_de=ten,
              mo_ta=("Nghiên cứu liên quan di truyền bệnh–chứng (phơi nhiễm là kiểu gen CYP2C9*3; hồi quy logistic "
                     "cộng tính theo số bản sao alen thứ yếu, tỷ số chênh mỗi bản sao alen)"),
              bien_the={"di_truyen": {
                  "cot_nhom": "nhom_ca", "cot_kieu_gen": "kieu_gen", "cot_dan_toc": "dan_toc_kinh",
                  "ty_le_kinh": p["ty_le_kinh"], "maf": p["maf"], "hwe_f": p["hwe_f"],
                  "or_moi_alen": p["or_moi_alen"]}})
    kieu_gen = ("0, Đồng hợp alen chính (*1/*1) | 1, Dị hợp (*1/*3) | 2, Đồng hợp alen thứ yếu (*3/*3)")
    dt["bien_so"] = {
        "bo_bien": [
            ("record_id", "text", "Mã nghiên cứu", "", "", "", ""),
            ("nhom_ca", "radio", "Nhóm (KẾT CỤC CHÍNH: xuất huyết tiêu hoá trên)",
             "0, Chứng | 1, Ca xuất huyết tiêu hoá trên", "", "", ""),
            ("kieu_gen", "radio", "Kiểu gen CYP2C9*3 (rs1057910) — số bản sao alen thứ yếu (PHƠI NHIỄM)", kieu_gen,
             "", "", ""),
            ("tuoi", "text", "Tuổi (năm)", "", "integer", "60", "110"),
            ("gioi", "radio", "Giới", "0, Nữ | 1, Nam", "", "", ""),
            ("dan_toc_kinh", "yesno", "Dân tộc Kinh (tự khai — dùng cho ghép theo dân tộc và độ nhạy phân tầng quần "
             "thể)", "", "", "", ""),
            ("tien_su_loet", "yesno", "Tiền sử loét dạ dày–tá tràng", "", "", "", "")],
        "ma_tran": [
            ("1", "Xuất huyết tiêu hoá trên", "ket_cuc_chinh", "nhom_ca", "nhi_phan", "TC1",
             "Định nghĩa ca qua nội soi", "SAP §4"),
            ("1", "Kiểu gen CYP2C9*3 (số bản sao alen thứ yếu)", "phoi_nhiem", "kieu_gen", "thu_tu", "PN1",
             "Định kiểu gen bằng real-time PCR đầu dò TaqMan trên mẫu máu tĩnh mạch EDTA, người đọc không biết nhóm",
             "SAP §4"),
            ("1", "Tuổi (biến ghép theo tần suất)", "hiep_bien", "tuoi", "lien_tuc", "HB1", "Phỏng vấn + hồ sơ",
             "SAP §5 hiệp biến định trước"),
            ("1", "Giới (biến ghép theo tần suất)", "hiep_bien", "gioi", "nhi_phan", "HB2", "Phỏng vấn",
             "SAP §5 hiệp biến định trước"),
            ("1", "Dân tộc tự khai (biến ghép theo tần suất)", "mo_ta", "dan_toc_kinh", "nhi_phan", "MT1",
             "Phỏng vấn", "Bảng 1 và độ nhạy SAP §9"),
            ("1", "Tiền sử loét dạ dày–tá tràng", "mo_ta", "tien_su_loet", "nhi_phan", "MT2", "Phỏng vấn + hồ sơ",
             "Bảng 1 đặc điểm hai nhóm")]}
    g0, g1, g3 = dt["pi"]["G0"], dt["pi"]["G1"], dt["pi"]["G3"]
    ket_cuc = "Xuất huyết tiêu hoá trên (ca so với chứng)"
    do_kc = ("Nôn máu hoặc đi ngoài phân đen kèm nội soi xác định tổn thương chảy máu ở thực quản, dạ dày hoặc tá "
             "tràng; nhóm chứng là người khám ngoại trú cùng cơ sở không có xuất huyết tiêu hoá")
    moc = "Tại lần tuyển (ngày chỉ điểm là ngày nhập viện của ca và ngày khám của chứng tương ứng)"
    quan_the = ("Người từ 60 tuổi có dùng thuốc chống viêm không steroid trong 30 ngày trước ngày chỉ điểm: ca là "
                "người nhập viện vì xuất huyết tiêu hoá trên, chứng là người khám ngoại trú cùng cơ sở không xuất "
                "huyết")
    g0.update({
        "population": quan_the,
        "intervention": "Kiểu gen CYP2C9*3 (rs1057910) — mang 1 hoặc 2 bản sao alen thứ yếu",
        "comparison": "Không mang alen *3 (đồng hợp alen chính) — so sánh theo mỗi bản sao alen thứ yếu",
        "outcomes": ["Xuất huyết tiêu hoá trên theo số bản sao alen CYP2C9*3",
                     "Liên quan theo mô hình trội và mô hình lặn"],
        "primary_outcome": ket_cuc, "primary_outcome_measure": do_kc, "primary_outcome_timepoint": moc,
        "hypothesis_h0": ("Tỷ số chênh xuất huyết tiêu hoá trên cho mỗi bản sao alen CYP2C9*3 bằng 1 (tần số kiểu gen "
                          "ở nhóm ca như nhóm chứng)"),
        "hypothesis_h1": "Tỷ số chênh xuất huyết tiêu hoá trên cho mỗi bản sao alen CYP2C9*3 khác 1",
        "expected_direction": "Người mang alen *3 có odds xuất huyết tiêu hoá trên cao hơn",
        "finer_feasible": vi("Đạt — khoa tiêu hoá tiếp nhận đủ ca mỗi năm; khoa sinh học phân tử của đơn vị đã chạy "
                             "thường quy real-time PCR đầu dò TaqMan"),
        "finer_novel": vi("Đạt — chưa có số liệu về kiểu gen CYP2C9*3 và xuất huyết tiêu hoá trên ở người cao tuổi "
                          "dùng NSAID tại Việt Nam (theo nền bằng chứng G0)"),
        "finer_ethical": vi("Đạt — lấy thêm 2 mL máu tĩnh mạch khi người tham gia đồng ý; chỉ định kiểu gen một biến "
                            "thể định trước, không giải trình tự toàn bộ, không trả kết quả di truyền cho cá nhân"),
        "finer_relevant": vi("Đạt — nếu liên quan rõ, có thể cân nhắc thận trọng hơn khi kê NSAID cho người mang alen "
                             "chuyển hoá kém"),
        "novelty_justification": vi("Bệnh–chứng đa trung tâm ở Tây Ban Nha (PMID 26544900) ghi nhận nguy cơ xuất huyết "
                                    "tiêu hoá trên ở người dùng NSAID cao hơn rõ khi mang CYP2C9*3; tần số alen và bối "
                                    "cảnh kê đơn ở người Việt Nam chưa được mô tả"),
        "registry_overlap_assessment": vi("Đã tra WHO ICTRP và ClinicalTrials.gov, không thấy đề tài trùng; nghiên cứu "
                                          "quan sát có lấy mẫu sinh học tại một cơ sở"),
        "ket_cuc_quan_trong_voi_nguoi_benh": (f"Kết cục chính «{ket_cuc}» là biến cố nhập viện, đe doạ tính mạng ở "
                                              "người cao tuổi (nhận định của PI giả lập)")})
    muc_bt = {
        "chon_gen_bien_the": (
            "Biến thể định trước: CYP2C9*3 (rs1057910; c.1075A>C, p.Ile359Leu), danh pháp theo dbSNP. Cơ sở sinh học: "
            "CYP2C9 chuyển hoá phần lớn NSAID; alen *3 làm giảm hoạt tính enzym nên nồng độ thuốc và mức ức chế "
            "prostaglandin bảo vệ niêm mạc cao hơn ở cùng liều. Bằng chứng liên quan trước đó: bệnh–chứng đa trung tâm "
            "577 ca và 1343 chứng (Figueiras 2016, PMID 26544900) báo nguy cơ xuất huyết tiêu hoá trên khi dùng NSAID "
            "> 0,5 DDD là OR 16,92 (KTC 95% 4,96–57,59) ở người mang *3 so với 9,72 (4,55–20,76) ở người không mang. "
            "Tần số alen thứ yếu dự kiến ở quần thể nghiên cứu khoảng 0,068, suy từ 177/1343 người nhóm chứng mang "
            "alen *3 của chính nghiên cứu đó — chưa có số liệu tại địa bàn, nêu là giả định ở phần hạn chế"),
        "dinh_kieu_gen": (
            "Mẫu: 2 mL máu tĩnh mạch ống EDTA lấy tại lần tuyển, bảo quản −20 °C tối đa 30 ngày trước khi tách DNA "
            "bằng bộ kit thương mại. Định kiểu gen bằng real-time PCR với đầu dò TaqMan cho rs1057910; gọi alen bằng "
            "thuật toán phân biệt alen của phần mềm máy, ghi tên và phiên bản phần mềm vào nhật ký xét nghiệm. Nơi "
            "làm xét nghiệm: khoa sinh học phân tử của đơn vị chủ trì. Kiểu gen của ca và của chứng được gán đồng "
            "thời, trong CÙNG lô xét nghiệm theo thứ tự ngẫu nhiên (không chạy ca và chứng theo lô riêng); kỹ "
            "thuật viên đọc kết quả không biết người đó là ca hay chứng. Chất lượng: 5% số mẫu chạy lặp mù để đo "
            "tỷ lệ lỗi, báo tỷ lệ gọi được của từng nhóm và tỷ lệ bất đồng giữa hai lần chạy"),
        "hardy_weinberg": (
            "Xét ở nhóm CHỨNG bằng kiểm định CHÍNH XÁC (Wigginton 2005, PMID 15789306) — không dùng χ² vì alen thứ yếu "
            "hiếm (tần số dự kiến 0,068) làm χ² phồng sai lầm loại I. Ngưỡng p < 0,001 coi là lệch. Khi lệch: kiểm lại "
            "chất lượng định kiểu gen (đọc lại đường khuếch đại, chạy lại mẫu nghi ngờ, đối chiếu mẫu lặp mù) và xét "
            "phân tầng quần thể TRƯỚC khi diễn giải liên quan; không loại người tham gia chỉ vì kết quả kiểm định"),
        "mo_hinh_di_truyen": (
            "Mô hình di truyền định trước là CỘNG TÍNH trên thang log-odds: số bản sao alen thứ yếu (0, 1, 2) vào hồi "
            "quy logistic không điều kiện, hiệu chỉnh tuổi và giới; ước lượng chính là tỷ số chênh cho mỗi bản sao "
            "alen. Mô hình trội, mô hình lặn và mô hình kiểu gen 2 bậc tự do là phân tích BỔ SUNG, nêu rõ trước khi "
            "xem dữ liệu. Phân tích theo KIỂU GEN trên bảng 3 × 2, không theo alen — bảng alen coi mỗi người là hai "
            "quan sát độc lập nên sai khi quần thể lệch cân bằng (Sasieni 1997, PMID 9423247)"),
        "phan_tang_quan_the": (
            "Ca và chứng chọn từ CÙNG quần thể nguồn (người từ 60 tuổi dùng NSAID khám và điều trị tại cơ sở), chứng "
            "ghép theo tần suất theo dân tộc tự khai cùng giới và nhóm tuổi 5 năm. KHÔNG hiệu chỉnh bằng thành phần "
            "chính vì chỉ định kiểu gen một biến thể, không có dấu ấn toàn hệ gen để ước lượng thành phần — nêu rõ là "
            "không dùng phương pháp nào ngoài ghép theo dân tộc (STREGA 2009 mục 12h; Price 2006, PMID 16862161); độ "
            "nhạy giới hạn ở người dân tộc Kinh"),
        "suy_luan_kieu_gen": (
            "Chỉ dùng kiểu gen ĐO TRỰC TIẾP của một biến thể; không suy luận kiểu gen từ dấu ấn lân cận, không dựng "
            "đơn bội và không điền khuyết kiểu gen. Mẫu không đọc được kiểu gen báo ở sơ đồ luồng kèm lý do (STREGA "
            "2009 mục 12g, 13a)"),
        "bao_cao_dau_hay_nhan_rong": (
            "Nỗ lực NHÂN RỘNG: liên quan CYP2C9*3 với xuất huyết tiêu hoá trên khi dùng NSAID đã được báo cáo ở quần "
            "thể châu Âu (Figueiras 2016, PMID 26544900); đề tài kiểm lại liên quan đó ở người Việt Nam từ 60 tuổi, "
            "không phải báo cáo đầu tiên. Coi là nhân rộng thành công khi tỷ số chênh mỗi bản sao alen cùng chiều "
            "(> 1) và KTC 95% không chứa 1"),
        "nhieu_so_sanh": (
            "Một biến thể định trước với MỘT mô hình chính (cộng tính) nên kiểm định chính KHÔNG hiệu chỉnh nhiều so "
            "sánh; ba mô hình bổ sung (trội, lặn, kiểu gen 2 bậc tự do) và nhóm nhỏ là phân tích thăm dò, không dùng "
            "để khẳng định liên quan, nên không tạo dương tính giả cho kết luận chính. Báo cáo kết quả của mọi mô "
            "hình đã chạy, kể cả mô hình không có ý nghĩa"),
        "quan_he_ho_hang": (
            "Khi tuyển, hỏi quan hệ họ hàng: người có quan hệ huyết thống bậc 1 (cha mẹ, anh chị em ruột, con) với "
            "một người đã vào nghiên cứu thì không tuyển, để các đối tượng độc lập; không ước lượng quan hệ họ hàng "
            "từ dữ liệu gen vì chỉ định kiểu gen một biến thể")}
    g1.update({
        "design_rationale": vi("Câu hỏi về liên quan giữa một biến thể di truyền định trước và một biến cố tương đối "
                               "hiếm ở người dùng NSAID — bệnh–chứng là thiết kế hiệu quả nhất; phơi nhiễm là kiểu "
                               "gen nên đo bằng xét nghiệm trên mẫu máu, không phụ thuộc trí nhớ của người tham gia "
                               "(STREGA 2009, PMID 19189221)"),
        "objectives": ["So sánh tần số kiểu gen CYP2C9*3 giữa người từ 60 tuổi dùng NSAID bị xuất huyết tiêu hoá trên "
                       "và người cùng tuổi dùng NSAID không xuất huyết, ước lượng tỷ số chênh cho mỗi bản sao alen "
                       "thứ yếu"],
        "research_question": ("Ở người từ 60 tuổi có dùng NSAID, mang alen CYP2C9*3 có liên quan với odds xuất huyết "
                              "tiêu hoá trên cao hơn không?"),
        "primary_outcome": {"name": ket_cuc, "measure": do_kc, "timepoint": moc,
                            "type": "nhị phân (ca so với chứng; phơi nhiễm là số bản sao alen thứ yếu)"},
        "secondary_outcomes": ["Liên quan theo mô hình trội (mang ít nhất một bản sao alen *3)",
                               "Liên quan theo mô hình lặn (đồng hợp alen thứ yếu)"],
        "population": quan_the,
        "inclusion_criteria": ["Tuổi ≥ 60", "Có dùng thuốc chống viêm không steroid trong 30 ngày trước ngày chỉ điểm",
                               "Ca: xuất huyết tiêu hoá trên xác nhận qua nội soi",
                               "Chứng: khám ngoại trú cùng cơ sở trong cùng tuần, không xuất huyết tiêu hoá",
                               "Đồng ý tham gia và đồng ý lấy mẫu máu để định kiểu gen"],
        "exclusion_criteria": ["Xơ gan có giãn tĩnh mạch thực quản", "Ung thư đường tiêu hoá trên",
                               "Đã truyền máu khối lượng lớn trong 30 ngày trước khi lấy mẫu, vì DNA của người hiến "
                               "máu có thể lẫn vào mẫu và làm sai kiểu gen",
                               "Không lấy được mẫu máu hoặc không đọc được kiểu gen"],
        "setting": ("Khoa tiêu hoá và phòng khám ngoại trú bệnh viện; định kiểu gen tại khoa sinh học phân tử của đơn "
                    "vị chủ trì"),
        "study_period": "2027-03 đến 2028-08",
        "intervention_or_exposure": "Kiểu gen CYP2C9*3 (rs1057910) — số bản sao alen thứ yếu 0, 1 hoặc 2",
        "comparator": "Đồng hợp alen chính (*1/*1) — so sánh theo mỗi bản sao alen thứ yếu",
        "case_definition": ("Người từ 60 tuổi dùng NSAID trong 30 ngày, nhập viện vì nôn máu hoặc đi ngoài phân đen, "
                            "nội soi xác định tổn thương chảy máu ở thực quản, dạ dày hoặc tá tràng"),
        "control_source": ("Người từ 60 tuổi dùng NSAID trong 30 ngày, khám ngoại trú cùng cơ sở trong cùng tuần với "
                           "ca, ghép theo tần suất theo dân tộc tự khai, giới và nhóm tuổi 5 năm (không ghép cặp cá "
                           "thể), tỷ lệ 2 chứng : 1 ca, để nhóm chứng đại diện cho phân bố kiểu gen của quần thể "
                           "nguồn sinh ra ca"),
        "matching_type": "frequency",
        "recruitment_strategy": ("Tuyển liên tiếp ca đủ tiêu chuẩn; chọn chứng theo danh sách khám cùng tuần, ghép "
                                 "theo tần suất dân tộc – giới – nhóm tuổi"),
        "follow_up_schedule": "Không theo dõi — phỏng vấn một lần, lấy mẫu máu một lần và trích hồ sơ",
        "estimand": {"population": "Người từ 60 tuổi dùng NSAID tại cơ sở, có kiểu gen đọc được",
                     "treatment_condition": "Thêm một bản sao alen CYP2C9*3 (0 → 1 → 2)",
                     "variable": "Xuất huyết tiêu hoá trên (ca so với chứng)",
                     "intercurrent_events_strategy": "Không áp dụng (kiểu gen có từ lúc sinh, không đổi theo thời "
                                                     "gian)",
                     "population_summary_measure": "Tỷ số chênh cho mỗi bản sao alen thứ yếu (hiệu chỉnh tuổi, giới)"},
        "background_problem": vi("Nguy cơ xuất huyết tiêu hoá trên khi dùng NSAID khác nhau giữa người bệnh; một phần "
                                 "khác biệt đến từ kiểu gen enzym chuyển hoá thuốc (PMID 26544900)"),
        "evidence_summary": vi("Bệnh–chứng đa trung tâm 577 ca và 1343 chứng (Figueiras 2016, PMID 26544900) báo nguy "
                               "cơ xuất huyết tiêu hoá trên khi dùng NSAID > 0,5 DDD là OR 16,92 (KTC 95% 4,96–57,59) "
                               "ở người mang CYP2C9*3 so với 9,72 (KTC 95% 4,55–20,76) ở người không mang; phân tích "
                               "gộp trước đó (Agúndez 2009, PMID 19422321) cũng ghi nhận liên quan giữa alen chuyển "
                               "hoá kém của CYP2C9 và biến chứng tiêu hoá do NSAID"),
        "knowledge_gap": vi("Khoảng trống cần lấp: chưa có số liệu về tần số alen CYP2C9*3 và liên quan với xuất huyết "
                            "tiêu hoá trên ở người cao tuổi dùng NSAID tại Việt Nam"),
        "benefit_risk_rationale": ("Không can thiệp điều trị; nguy cơ của việc lấy thêm 2 mL máu là tối thiểu (đau, "
                                   "bầm tại chỗ); dữ liệu di truyền là dữ liệu cá nhân nhạy cảm nên lưu tách mã và chỉ "
                                   "dùng cho biến thể định trước"),
        "study_schema_timeline": ("Xác định ca đủ tiêu chuẩn → chọn 2 chứng ghép theo tần suất dân tộc – giới – nhóm "
                                  "tuổi → phỏng vấn và lấy mẫu máu → định kiểu gen mù nhóm theo lô trộn → phân tích "
                                  "logistic cộng tính"),
        "intervention_dose_adherence": "Không can thiệp; phơi nhiễm là kiểu gen, đo một lần bằng xét nghiệm",
        "stopping_rescue_rules": "Không áp dụng — nghiên cứu quan sát",
        "critical_to_quality": vi("Mẫu ca và chứng chạy cùng lô, người đọc kết quả không biết nhóm; tỷ lệ gọi được và "
                                  "tỷ lệ lỗi của mẫu lặp mù báo trước khi phân tích liên quan"),
        "monitoring_plan": vi("Kiểm nhật ký xét nghiệm và đối chiếu mẫu lặp mù hằng tháng"),
        "data_collection_method": ("Thu mới từ người tham gia sau khi ký phiếu đồng thuận: phỏng vấn trực tiếp theo "
                                   "phiếu (tuổi, giới, dân tộc tự khai, thuốc dùng 30 ngày) và lấy 2 mL máu tĩnh mạch "
                                   "để định kiểu gen; tiền sử loét dạ dày–tá tràng ghi theo lời khai, đối chiếu đơn "
                                   "thuốc người bệnh mang theo; chẩn đoán ca do bác sĩ nội soi ghi thẳng vào phiếu "
                                   "nghiên cứu; bảng phân tích chỉ mang mã nghiên cứu"),
        "sampling_design": ["khac:tuyển liên tiếp ca; chứng ghép theo tần suất dân tộc – giới – nhóm tuổi, 2 chứng "
                            "mỗi ca"],
        "bias_controls": [
            {"sai_lech": "Phân loại sai phơi nhiễm do lỗi định kiểu gen",
             "bien_phap": ("Mẫu ca và chứng chạy CÙNG lô theo thứ tự ngẫu nhiên, người đọc kết quả không biết nhóm; "
                           "5% mẫu lặp mù đo tỷ lệ lỗi; cân bằng Hardy–Weinberg ở nhóm chứng bằng kiểm định chính "
                           "xác; báo tỷ lệ gọi được của từng nhóm"),
             "chieu": ("Lỗi không phụ thuộc nhóm kéo tỷ số chênh về phía 1; lỗi theo lô riêng cho ca và chứng có thể "
                       "lệch theo cả hai chiều")},
            {"sai_lech": "Nhiễu do phân tầng quần thể",
             "bien_phap": ("Ca và chứng từ cùng quần thể nguồn, ghép theo dân tộc tự khai (ghép theo tần suất), cùng "
                           "giới và nhóm tuổi 5 năm; hiệp biến định trước (tuổi, giới) trong mô hình; độ nhạy giới "
                           "hạn ở người dân tộc Kinh"),
             "chieu": ("Nếu nhóm dân tộc có cả tần số alen và nguy cơ nền khác nhau, tỷ số chênh chưa ghép có thể lệch "
                       "theo cả hai chiều")},
            {"sai_lech": "Chọn nhóm chứng không đại diện cho quần thể nguồn",
             "bien_phap": ("Chứng là người khám ngoại trú cùng cơ sở, cùng tuần, cùng tiêu chuẩn dùng NSAID; tiêu "
                           "chuẩn loại trừ như nhau cho hai nhóm"),
             "chieu": ("Nếu người khám ngoại trú có tần số alen khác quần thể sinh ra ca, tỷ số chênh lệch theo chiều "
                       "không dự đoán được")},
            {"sai_lech": "Sai lệch do sống sót chọn lọc",
             "bien_phap": ("Tuyển ca liên tiếp ngay khi nhập viện, kể cả ca nặng; ca tử vong trước khi lấy mẫu báo ở "
                           "sơ đồ luồng"),
             "chieu": ("Nếu người mang alen *3 có biến cố nặng hơn và tử vong trước khi tuyển, tỷ số chênh lệch xuống "
                       "thấp")}],
        "risk_register": [
            {"id": "R1", "loai": "Xét nghiệm", "rui_ro": "Tỷ lệ mẫu không đọc được kiểu gen cao hơn dự kiến",
             "giam_thieu": "Lấy mẫu 984 người cho mục tiêu 960 người có kiểu gen đọc được; chạy lại mẫu hỏng một lần",
             "capa": "Báo số mẫu không đọc được kèm lý do ở sơ đồ luồng; so tỷ lệ gọi được giữa hai nhóm",
             "chu_nhan": "Quản lý dữ liệu", "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"},
            {"id": "R2", "loai": "Sai lệch", "rui_ro": "Lỗi định kiểu gen khác nhau giữa ca và chứng",
             "giam_thieu": "Trộn mẫu hai nhóm vào cùng lô, người đọc mù nhóm, 5% mẫu lặp mù",
             "capa": "Chạy lại toàn bộ lô khi tỷ lệ bất đồng của mẫu lặp vượt 1%", "chu_nhan": "Nhà phương pháp",
             "xac_suat": "Thấp", "tac_dong": "Cao", "trang_thai": "Mở"},
            {"id": "R3", "loai": "Đạo đức – bảo mật", "rui_ro": "Lộ dữ liệu di truyền của người tham gia",
             "giam_thieu": "Lưu bảng nối mã tách khỏi dữ liệu phân tích, chỉ chủ nhiệm giữ; mẫu huỷ sau khi hoàn tất",
             "capa": "Báo sự cố theo quy trình an toàn thông tin của bệnh viện", "chu_nhan": "Chủ nhiệm đề tài",
             "xac_suat": "Thấp", "tac_dong": "Cao", "trang_thai": "Mở"},
            {"id": "R4", "loai": "Phân tích số liệu",
             "rui_ro": ("Ô đồng hợp thứ yếu quá ít người nên mô hình kiểu gen 2 bậc tự do không hội tụ, và dữ liệu "
                        "kiểu gen thiếu không ngẫu nhiên làm lệch ước lượng"),
             "giam_thieu": ("Mô hình chính là cộng tính theo số bản sao alen (không cần ô đồng hợp đủ lớn); mô hình 2 "
                            "bậc tự do chỉ là phân tích độ nhạy, báo kèm cỡ từng ô; so đặc điểm nền giữa người có và "
                            "không có kiểu gen đọc được trước khi phân tích chính"),
             "capa": ("Khi ô đồng hợp thứ yếu dưới 5 người thì chỉ báo mô hình cộng tính và nêu rõ ở hạn chế; khi tỷ "
                      "lệ kiểu gen thiếu lệch giữa hai nhóm thì chạy thêm phân tích đa quy nạp theo SAP"),
             "chu_nhan": "Thống kê viên", "xac_suat": "Trung bình", "tac_dong": "Trung bình", "trang_thai": "Mở"}],
        "bien_the_thiet_ke": {
            "ma": "genetic_association",
            "ly_do": ("Phơi nhiễm khảo sát là một biến thể di truyền định trước (CYP2C9*3), đo bằng xét nghiệm trên "
                      "mẫu máu; phân tích theo kiểu gen với mô hình cộng tính và các mục bổ sung của STREGA 2009 "
                      "(cân bằng Hardy–Weinberg, phân tầng quần thể, chất lượng định kiểu gen) — nghiên cứu liên quan "
                      "di truyền bệnh–chứng một biến thể"),
            **muc_bt,
            "co_mau": {
                "phuong_phap": ("Lực của kiểm định xu hướng Cochran–Armitage trên bảng kiểu gen với điểm 0, 1, 2 bản "
                                "sao alen thứ yếu — cùng thang điểm với mô hình cộng tính của phân tích chính; phương "
                                "sai của thống kê xu hướng tính riêng dưới giả thuyết không và giả thuyết đối, KHÔNG "
                                "giả định cân bằng Hardy–Weinberg (Slager & Schaid 2001); α hai phía 0,05, lực 0,90, "
                                "2 chứng mỗi ca"),
                "nguon": ("PMID 11588398 (Slager & Schaid 2001); PMID 9423247 (Sasieni 1997 — phân tích theo kiểu "
                          "gen, không theo alen); tỷ số chênh 1,74 cho mỗi bản sao alen và tần số alen thứ yếu 0,068 ở "
                          "nhóm chứng quy từ Figueiras 2016 (PMID 26544900): người mang CYP2C9*3 dùng NSAID > 0,5 DDD "
                          "có OR 16,92 (KTC 95% 4,96–57,59) so với 9,72 (4,55–20,76) ở người không mang, và 177/1343 "
                          "người nhóm chứng mang alen *3; hệ số nội phối F = 0 (cân bằng Hardy–Weinberg) là giả định "
                          "của chủ nhiệm, chưa có số liệu tại địa bàn"),
                "ket_qua": (f"{p['n_ca']} ca và {p['n_chung']} chứng (tổng {p['n']} người có kiểu gen đọc được); lực "
                            "90,0% phát hiện tỷ số chênh 1,74 cho mỗi bản sao alen thứ yếu; lấy mẫu máu "
                            f"{p['n_lay_mau']} người để trừ hao mẫu không đọc được kiểu gen"),
                "tham_so": {"or_moi_alen": p["or_moi_alen"], "maf_chung": p["maf"], "ty_le_chung": p["ty_le_chung"],
                            "hwe_f": p["hwe_f"], "alpha": 0.05, "luc": p["luc"], "n": p["n"]}}}})
    g3.update({
        "effect_size": p["or_moi_alen"], "effect_type": "OR", "p0": p["p0_mang"], "dropout": 0.0,
        # α và lực là của G3 (chủ) — phải TRÙNG khai ở G1 co_mau.tham_so, nếu không G3-AUTO-04 báo lệch và bộ tính
        # tính lại N theo lực mặc định 0,80 (708) thay vì 0,90 (960)
        "alpha": 0.05, "power": p["luc"],
        "confirmed_n": p["n"], "hypothesis_type": "superiority", "powered_for_outcome": ket_cuc,
        "effect_source": ("PMID: 26544900 (Figueiras 2016, Pharmacogenet Genomics) — bệnh–chứng 577 ca và 1343 "
                          "chứng: xuất huyết tiêu hoá trên khi dùng NSAID > 0,5 DDD có OR 16,92 (KTC 95% 4,96–57,59) "
                          "ở người mang CYP2C9*3 so với 9,72 (4,55–20,76) ở người không mang, tương ứng tỷ số chênh "
                          "khoảng 1,74 cho mỗi bản sao alen thứ yếu trên thang log-cộng tính"),
        "p0_source": vi("Tỷ lệ người mang ít nhất một bản sao alen CYP2C9*3 ở nhóm chứng 13,1% suy từ 177/1343 người "
                        "nhóm chứng của Figueiras 2016 (PMID 26544900); công thức OR của mã chuỗi bệnh–chứng chỉ để "
                        "đối chiếu — cỡ mẫu theo bộ tính nghiên cứu liên quan di truyền (Slager & Schaid 2001, PMID "
                        "11588398) khai ở gate_params.G1.bien_the_thiet_ke.co_mau"),
        "dropout_source": ("Không bù bỏ cuộc — phỏng vấn và lấy mẫu một lần; lấy mẫu máu 984 người để còn 960 người "
                           "có kiểu gen đọc được, mẫu không đọc được báo ở sơ đồ luồng kèm lý do"),
        "software": "run_g3_auto.py (bộ tính nghiên cứu liên quan di truyền — Slager & Schaid 2001)",
        "confirmed_n_method": vi(f"{p['n']} người ({p['n_ca']} ca và {p['n_chung']} chứng) theo lực của kiểm định xu "
                                 "hướng Cochran–Armitage trên bảng kiểu gen (khai ở gate_params.G1.bien_the_thiet_ke."
                                 "co_mau)")})
    dt["ho_so_tron_vong"] = _ho_so_di_truyen(bc["ho_so_tron_vong"], vi, _ky_g2, _tra_loi_sap, _nhom_gioi)
    return dt


def _ho_so_di_truyen(goc: Dict[str, Any], vi: Callable[[str], str], ky_g2: Callable, tra_loi_sap: Callable,
                     nhom_gioi: Callable) -> Dict[str, Any]:  # noqa: PLR0915 — dữ liệu kịch bản
    """Hồ sơ trọn vòng (G2 → G10) của nghiên cứu liên quan di truyền — sao từ hồ sơ bệnh–chứng, ghi đè phần nói về
    phơi nhiễm (kiểu gen), xét nghiệm định kiểu gen và kết quả."""
    hs = copy.deepcopy(goc)
    hs["G2"] = {**hs["G2"],
                "public_title": "Kiểu gen CYP2C9*3 và xuất huyết tiêu hoá trên ở người cao tuổi dùng NSAID",
                "health_condition": "Xuất huyết tiêu hoá trên (ICD-10 K92.2)"}
    # Tiến cứu, CÓ lấy mẫu máu để định kiểu gen ⇒ KHÔNG miễn phiếu đồng ý (khác chuỗi ca tự đối chứng hồi cứu)
    hs["ky_G2"] = ky_g2("PROSPECTIVE_NEW_PARTICIPANTS", "REGISTERED", registry="ClinicalTrials.gov",
                        ma_dk="NCT99999912")
    kinh = "Chỉ người dân tộc Kinh"
    hs["tra_loi_G4"] = tra_loi_sap(
        ("Không áp dụng cho điều trị — nghiên cứu quan sát, không can thiệp; biến cố tại chỗ lấy máu (đau, bầm, ngất "
         "do lấy máu) ghi vào hồ sơ và báo theo quy trình của đơn vị"),
        vi("Hiệp biến định trước: tuổi và giới — hai yếu tố liên quan cả nguy cơ xuất huyết tiêu hoá trên lẫn cấu trúc "
           "tuổi–giới của quần thể nguồn, và là biến ghép theo tần suất nên phải vào mô hình logistic không điều "
           "kiện. Vì ghép theo tần suất (theo dân tộc, giới và nhóm tuổi) chứ không ghép từng cặp, phân tích tính đến "
           "ghép bằng cách hiệu chỉnh theo các biến ghép trong mô hình, không dùng hồi quy logistic có điều kiện theo "
           "cặp; kiểu gen có từ lúc sinh nên không chịu tác động ngược của bệnh hay của thuốc"),
        ("Log-odds tuyến tính theo số bản sao alen thứ yếu — kiểm bằng cách so mô hình cộng tính với mô hình kiểu gen "
         "2 bậc tự do (kiểm định tỷ số hợp lý 1 bậc tự do); cân bằng Hardy–Weinberg ở nhóm chứng bằng kiểm định chính "
         "xác, ngưỡng p < 0,001; mỗi ô kiểu gen × nhóm có ít nhất 5 người; ít nhất 10 người mỗi tham số của mô hình"),
        "Giới (nam/nữ) — ghi trước khi xem dữ liệu",
        f"{kinh} (ghép theo dân tộc — mục phân tầng quần thể của đề cương)")
    ts_dt = {"loai_dac_thu": "di_truyen", "nhom": "nhom_ca", "kieu_gen": "kieu_gen",
             "covariates": ["tuoi", "gioi"]}
    hs["g6"] = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "sap_neo": "<§4>",
                 "mo_ta": ("Liên quan di truyền: tỷ số chênh xuất huyết tiêu hoá trên cho mỗi bản sao alen CYP2C9*3 "
                           "(logistic cộng tính, hiệu chỉnh tuổi và giới) + tần số kiểu gen, cân bằng Hardy–Weinberg, "
                           "xu hướng Cochran–Armitage, mô hình trội/lặn/2 bậc tự do"), "tham_so": ts_dt},
                *nhom_gioi(1, 0),
                {"id": "DN_kinh", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": kinh,
                 "mo_ta": "Độ nhạy: chỉ người dân tộc Kinh (ghép theo dân tộc, phân tầng quần thể)", "ke_thua": True,
                 "tham_so": {"loc": "dan_toc_kinh == 1"}},
                # hai phân tích BỔ SUNG của cùng một lượt (engine trả sẵn trong `dac_thu`): ước lượng thô ở SAP §4 và
                # ba mô hình di truyền khác ở SAP §18 — neo phải nằm TRONG mệnh đề SAP viết ra chúng
                {"id": "PP_tho", "vai": "phu", "sap_muc": "§4",
                 "sap_neo": "ước lượng thô của cùng mô hình cộng tính",
                 "mo_ta": "Phân tích bổ sung: ước lượng thô của mô hình cộng tính (chỉ kiểu gen, STROBE 16a)",
                 "ke_thua": True},
                {"id": "PP_mo_hinh_khac", "vai": "phu", "sap_muc": "§18",
                 "sap_neo": "là phân tích bổ sung, nêu rõ trước khi xem dữ liệu",
                 "mo_ta": ("Phân tích bổ sung: mô hình trội, mô hình lặn và mô hình kiểu gen 2 bậc tự do (kiểm tỷ số "
                           "khả dĩ so với mô hình chỉ hiệp biến)"),
                 "ke_thua": True}]
    dv = "OR cho mỗi bản sao alen CYP2C9*3 (KTC 95%)"
    dg = copy.deepcopy(hs["dien_giai"])
    dg["bang"] = [
        _dong("Xuất huyết tiêu hoá trên — mô hình cộng tính (phân tích chính)", dv + ", hiệu chỉnh tuổi và giới",
              "dtr_or", "G6", "Odds xuất huyết tăng theo mỗi bản sao alen chuyển hoá kém"),
        _dong("Xuất huyết tiêu hoá trên — mô hình cộng tính thô", dv + ", chỉ kiểu gen", "dtr_or_tho", "G6",
              "Gần ước lượng hiệu chỉnh khi tuổi và giới không gây nhiễu nhiều"),
        _dong("Mô hình trội (mang ít nhất một bản sao alen *3)", "OR so với đồng hợp alen chính (KTC 95%)",
              "dtr_or_troi", "G6", "Phân tích bổ sung, không thay ước lượng chính"),
        _dong("Nhóm nhỏ: nữ", dv, "dtr_or", "G6_NC_nu", "Thăm dò"),
        _dong("Nhóm nhỏ: nam", dv, "dtr_or", "G6_NC_nam", "Thăm dò"),
        _dong("Độ nhạy: chỉ người dân tộc Kinh", dv, "dtr_or", "G6_DN_kinh",
              "Gần ước lượng chính khi phân tầng quần thể không chi phối kết quả")]
    dg["muc_2"] = ("Trên {n} người có kiểu gen đọc được, mỗi bản sao alen CYP2C9*3 đi kèm odds xuất huyết tiêu hoá "
                   "trên gấp {dtr_or} lần (KTC 95% {dtr_or_duoi}–{dtr_or_tren}; p = {dtr_or_p}) sau hiệu chỉnh tuổi "
                   "và giới; ước lượng thô là {dtr_or_tho} (KTC 95% {dtr_or_tho_duoi}–{dtr_or_tho_tren}). Mô hình "
                   "trội cho {dtr_or_troi} (KTC 95% {dtr_or_troi_duoi}–{dtr_or_troi_tren}). Về ý nghĩa lâm sàng, "
                   "thiết kế bệnh–chứng không ước lượng được nguy cơ tuyệt đối; kiểu gen không đổi được nên con số "
                   "này nói về phân tầng nguy cơ khi cân nhắc kê NSAID, không nói về một can thiệp. Hai trục được báo "
                   "tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng.")
    dg["muc_3"] = ("Bệnh–chứng đa trung tâm 577 ca và 1343 chứng (Figueiras 2016, PMID 26544900) báo nguy cơ xuất "
                   "huyết tiêu hoá trên khi dùng NSAID > 0,5 DDD là OR 16,92 (KTC 95% 4,96–57,59) ở người mang "
                   "CYP2C9*3 so với 9,72 (4,55–20,76) ở người không mang. Hai con số không so trực tiếp được: bài đó "
                   "so người dùng NSAID với người không dùng trong từng nhóm kiểu gen, còn ở đây mọi người tham gia "
                   "đều dùng NSAID và so theo số bản sao alen.")
    dg["muc_4"] = ("Điểm mạnh: phơi nhiễm là kiểu gen nên không có sai lệch nhớ lại và không bị bệnh tác động ngược; "
                   "mẫu của ca và chứng chạy cùng lô, người đọc kết quả không biết nhóm, có mẫu lặp mù; cân bằng "
                   "Hardy–Weinberg ở nhóm chứng được kiểm bằng kiểm định chính xác; phân tích theo kiểu gen đúng SAP "
                   "đã khoá. Hạn chế: chỉ một biến thể định trước nên không loại trừ vai trò của biến thể khác trong "
                   "cùng gen hay của CYP2C8; phân tầng quần thể chỉ kiểm soát bằng ghép theo dân tộc tự khai, không "
                   "có dấu ấn toàn hệ gen để hiệu chỉnh bằng thành phần chính; alen thứ yếu hiếm nên ô đồng hợp alen "
                   "thứ yếu rất ít người và KTC của mô hình lặn rộng; chứng chọn tại bệnh viện có thể không đại diện "
                   "cho quần thể nguồn; một cơ sở, chỉ khái quát cho người từ 60 tuổi dùng NSAID. Hướng của sai lệch: "
                   "nếu người khám ngoại trú làm chứng có tần số alen *3 cao hơn quần thể sinh ra ca thì tỷ số chênh "
                   "bị ước lượng thấp, kéo ước lượng về phía giá trị không; ngược lại, nếu người mang alen *3 có biến "
                   "cố nặng và tử vong trước khi lấy mẫu thì nhóm ca thiếu người mang alen, cũng làm giảm mối liên "
                   "quan; lỗi định kiểu gen không phụ thuộc nhóm (mẫu trộn lô, đọc mù) nên sai lệch do phân loại sai "
                   "cũng kéo về phía không chứ không phóng đại; độ lớn của các sai lệch này chưa lượng hoá được vì "
                   "không có số liệu tần số alen của quần thể nguồn tại địa bàn.")
    dg["muc_5"] = ("Hàm ý cho thực hành: kết quả gợi ý cân nhắc thận trọng hơn và bảo vệ dạ dày khi kê NSAID cho "
                   "người mang alen chuyển hoá kém, nhưng chưa đủ để khuyến cáo xét nghiệm kiểu gen trước khi kê — "
                   "điều đó cần nghiên cứu về hiệu quả và chi phí của chiến lược xét nghiệm. Hướng tiếp: nghiên cứu "
                   "nhiều cơ sở, thêm biến thể CYP2C9*2 và CYP2C8*3, có đo liều và thời gian dùng NSAID.")
    hs["dien_giai"] = dg
    tl = dict(hs["tra_loi_G7"])
    tl.update({
        r"khong dien truoc khi phan tich": ("Trên {n} người có kiểu gen đọc được, mỗi bản sao alen CYP2C9*3 đi kèm "
                                            "odds xuất huyết tiêu hoá trên gấp {dtr_or} lần (KTC 95% {dtr_or_duoi}–"
                                            "{dtr_or_tren})."),
        r"^conclusions?$|2.3 cau tom tat": ("Ở người từ 60 tuổi dùng NSAID, mang alen CYP2C9*3 liên quan với odds "
                                            "xuất huyết tiêu hoá trên cao hơn; cần thận trọng hơn khi kê NSAID cho "
                                            "người mang alen chuyển hoá kém."),
        r"khong chua ket cuc phu": ("Kết cục phụ (mô hình trội và mô hình lặn) trình bày ở bảng kết quả bổ sung theo "
                                    "SAP §2"),
        r"khong chay gan da tri": ("Không gán đa trị — phân tích gồm người có kiểu gen đọc được (ca đầy đủ), mẫu "
                                   "không đọc được kiểu gen báo ở sơ đồ luồng kèm lý do, khớp SAP §6"),
        r"giai thich sinh hoc": ("Alen CYP2C9*3 làm giảm hoạt tính enzym chuyển hoá NSAID nên nồng độ thuốc và mức ức "
                                 "chế prostaglandin bảo vệ niêm mạc cao hơn ở cùng liều; nghiên cứu này không đo nồng "
                                 "độ thuốc nên không kiểm được cơ chế"),
        r"diem manh khac": ("Phơi nhiễm đo bằng xét nghiệm, mẫu hai nhóm chạy cùng lô và người đọc mù nhóm"),
        r"phan tich so sanh khi co ket qua": ("Đối chiếu ở đoạn so sánh với Figueiras 2016 (PMID 26544900)"),
        r"mesh terms": ("Cytochrome P-450 CYP2C9; Anti-Inflammatory Agents, Non-Steroidal; Gastrointestinal "
                        "Hemorrhage; Aged; Polymorphism, Single Nucleotide; Case-Control Studies")})
    hs["tra_loi_G7"] = list(tl.items())
    hs["tac_gia_G7"] = {**hs["tac_gia_G7"],
                        "data_sharing_statement": ("Bảng dữ liệu đã khử định danh (kiểu gen, nhóm, tuổi, giới) và mã "
                                                   "phân tích được cung cấp theo yêu cầu gửi tác giả liên lạc, sau "
                                                   "khi có thoả thuận sử dụng dữ liệu; không chia sẻ mẫu sinh học và "
                                                   "không công bố dữ liệu di truyền ở mức cá nhân")}
    hs["phan_bien_G8"] = {
        **hs["phan_bien_G8"],
        "ten_bai": ("Đa hình CYP2C9*3 và xuất huyết tiêu hoá trên ở người từ 60 tuổi dùng NSAID: nghiên cứu "
                    "bệnh–chứng liên quan di truyền"),
        "thiet_ke": "Nghiên cứu liên quan di truyền bệnh–chứng (một biến thể định trước)",
        "ly_do": ("Phân tích theo kiểu gen đúng SAP, tỷ số chênh {dtr_or} (KTC 95% {dtr_or_duoi}–{dtr_or_tren}) cho "
                  "mỗi bản sao alen bằng logistic cộng tính; cân bằng Hardy–Weinberg ở nhóm chứng và chất lượng định "
                  "kiểu gen được báo. Cần nói rõ hơn giới hạn của việc chỉ xét một biến thể."),
        "gop_y_nho": [("Từ khoá (trang đầu)", "Dòng từ khoá do máy tách từng chữ của tiêu đề — thay bằng thuật ngữ "
                                              "MeSH"),
                      ("Phương pháp — định kiểu gen", "Ghi rõ phiên bản phần mềm gọi alen và tỷ lệ bất đồng của mẫu "
                                                      "lặp mù (STREGA 2009 mục 8b)"),
                      ("Kết quả — số người định kiểu gen", "Thêm số người được thử và số người định kiểu gen thành "
                                                           "công ở từng nhóm (STREGA 2009 mục 13a)")],
        "cau_hoi": ["Mẫu của ca và của chứng có được chạy xen kẽ trong cùng lô không, hay theo lô riêng?",
                    "Vì sao chọn CYP2C9*3 mà không xét đồng thời CYP2C9*2 và CYP2C8*3?"],
        "checklist": "STROBE (bệnh–chứng) + STREGA 2009",
        "checklist_dat": "20/22 mục (91%)",
        "checklist_thieu": ("mục 6b (tiêu chí ghép nhóm chứng), mục 12d (xử lý ghép theo tần suất trong phân tích)")}
    hs["dac_ta_G10"] = {
        **hs["dac_ta_G10"],
        "bias_risks": ("Phân loại sai do lỗi định kiểu gen; nhiễu do phân tầng quần thể; chọn nhóm chứng không đại "
                       "diện; sống sót chọn lọc ở ca nặng"),
        "bias_controls": ("Mẫu hai nhóm chạy cùng lô theo thứ tự ngẫu nhiên, người đọc mù nhóm, 5% mẫu lặp mù; cân "
                          "bằng Hardy–Weinberg ở nhóm chứng bằng kiểm định chính xác; ghép theo tần suất dân tộc – "
                          "giới – nhóm tuổi và hiệu chỉnh tuổi, giới; độ nhạy giới hạn ở người dân tộc Kinh"),
        "timeline": ("18 tháng: chuẩn bị và đạo đức 3 tháng; tuyển và lấy mẫu 8 tháng; định kiểu gen 2 tháng; phân "
                     "tích 2 tháng; viết và công bố 3 tháng"),
        "literature_review": ("Figueiras 2016 (PMID 26544900) ghi nhận nguy cơ xuất huyết tiêu hoá trên do NSAID cao "
                              "hơn rõ ở người mang CYP2C9*3; phân tích gộp Agúndez 2009 (PMID 19422321) cùng chiều; "
                              "chuẩn báo cáo theo STREGA 2009 (PMID 19189221)"),
        "theoretical_framework_not_applicable": ("Nghiên cứu dịch tễ học di truyền — không dựa trên khung lý thuyết "
                                                 "hành vi; mô hình nhân quả trình bày bằng sơ đồ, kiểu gen là phơi "
                                                 "nhiễm có từ lúc sinh"),
        "literature_consensus": ("Các nghiên cứu cùng chiều: alen chuyển hoá kém của CYP2C9 đi kèm nguy cơ biến chứng "
                                 "tiêu hoá do NSAID cao hơn"),
        "literature_disagreements": ("Độ lớn khác nhau theo quần thể và theo loại NSAID; vai trò của CYP2C9*2 và "
                                     "CYP2C8*3 chưa thống nhất"),
        "summary": ("Bối cảnh: nguy cơ xuất huyết tiêu hoá trên khi dùng NSAID khác nhau giữa người bệnh, một phần do "
                    "kiểu gen enzym chuyển hoá thuốc. Mục tiêu: ước lượng tỷ số chênh xuất huyết tiêu hoá trên cho "
                    "mỗi bản sao alen CYP2C9*3 ở người từ 60 tuổi dùng NSAID. Phương pháp: bệnh–chứng liên quan di "
                    "truyền, định kiểu gen rs1057910, hồi quy logistic cộng tính theo số bản sao alen."),
        "pilot": "Chạy thử định kiểu gen trên 20 mẫu ngoài nghiên cứu để chốt quy trình và ngưỡng gọi alen",
        "safety_plan": ("Không có can thiệp điều trị; biến cố tại chỗ lấy máu xử trí theo quy trình điều dưỡng; sự cố "
                        "bảo mật dữ liệu di truyền báo theo quy trình an toàn thông tin của bệnh viện"),
        "limitations": ("Chỉ một biến thể định trước; phân tầng quần thể chỉ kiểm soát bằng ghép theo dân tộc tự "
                        "khai; ô đồng hợp alen thứ yếu rất ít người; chứng chọn tại bệnh viện; một cơ sở"),
        "instrument": {"name": ("Bộ câu hỏi phỏng vấn cấu trúc (thuốc dùng 30 ngày, dân tộc tự khai) kèm phiếu trích "
                                "hồ sơ và nhật ký định kiểu gen (soạn cho đề tài)"),
                       "source": "Phỏng vấn trực tiếp + hồ sơ bệnh án + kết quả xét nghiệm (ma trận G3)",
                       "note": ("Không phải thang đo/PROM — bộ câu hỏi sự kiện dùng thuốc và phiếu trích kết quả xét "
                                "nghiệm; thử trên 10 người và 20 mẫu ngoài nghiên cứu trước khi thu thập")}}
    return hs
