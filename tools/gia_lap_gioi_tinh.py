#!/usr/bin/env python3
"""Lời khai về giới tính (SAGER 2016) của chủ nhiệm GIẢ LẬP — 26/12/2026.

Kịch bản nào định trước phân nhóm nam, nữ ở kế hoạch phân tích thì chủ nhiệm phải khai điều SAGER 2016 đòi ở
`gate_params.G1.gioi_tinh` (`gioi_tinh_sager.NOI_DUNG`), như chủ nhiệm đề tài thật. Mỗi chủ đề dẫn một bài có thật; câu
về khác biệt nam, nữ chỉ nói điều tóm tắt của bài nêu (đọc trên PubMed 26/12/2026). Kịch bản không có phân nhóm này thì
không khai.
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, Mapping, MutableMapping

PHAN_NHOM = "Giới (nam/nữ)"
KHAI_NIEM = "Đề tài xét giới tính theo nghĩa sinh học (nam, nữ), không xét giới theo nghĩa vai trò xã hội"
GHI_KHI_KHAM = "Giới tính được ghi theo giấy tờ tuỳ thân khi người bệnh đăng ký khám"
LAY_TU_HO_SO = "Giới tính được lấy từ phần hành chính của hồ sơ bệnh án điện tử"
DAO_DUC_CHUNG = "Nam và nữ được mời tham gia theo cùng một quy trình lấy đồng ý, không phân biệt giới tính"
DAO_DUC_CO_THAI = ("Tình trạng mang thai được hỏi riêng tư, chỉ để xét tiêu chuẩn loại trừ, và câu trả lời không ảnh "
                   "hưởng tới việc điều trị của người bệnh")
LOAI_CO_THAI = ("Người đang mang thai không được tuyển vì đích huyết áp và thuốc hạ áp dùng trong thai kỳ khác với "
                "người không mang thai")

_HUYET_AP = {
    "khac_biet_da_biet": "Theo ước tính toàn cầu năm 2019, tỷ lệ người tăng huyết áp được kiểm soát ở nữ cao hơn ở "
                         "nam, 23% so với 18% (NCD-RisC 2021, PMID 34450083)",
    "nghien_cuu_truoc": "Nghiên cứu vừa dẫn trình bày riêng cho nam và nữ các chỉ số từ phát hiện, điều trị đến kiểm "
                        "soát",
    "ly_do_loai_co_thai": LOAI_CO_THAI,
}
CHU_DE: Dict[str, Dict[str, str]] = {
    "huyet_ap": {**_HUYET_AP, "du_kien": "Đề tài dự kiến tỷ lệ kiểm soát huyết áp có thể khác nhau giữa nam và nữ"},
    "huyet_ap_can_thiep": {
        **_HUYET_AP, "du_kien": "Đề tài chưa có căn cứ để dự kiến hiệu quả của can thiệp khác nhau giữa nam và nữ"},
    "duy_tri_thuoc_ha_ap": {
        "khac_biet_da_biet": "Phân tích gộp 82 nghiên cứu quan sát chưa thấy nam và nữ khác nhau về tuân thủ thuốc hạ "
                             "áp (tỷ số chênh 1,04; KTC 95% 1,00–1,09) (Biffi 2020, PMID 32641331)",
        "nghien_cuu_truoc": "Các nghiên cứu được gộp đều báo cáo mức tuân thủ theo giới tính, nhưng tác giả kết luận "
                            "chưa đủ bằng chứng dứt khoát về khác biệt giữa nam và nữ",
        "du_kien": "Đề tài chưa có căn cứ để dự kiến hiệu quả của can thiệp khác nhau giữa nam và nữ",
        "ly_do_loai_co_thai": LOAI_CO_THAI},
    "gio_uong_thuoc": {
        "khac_biet_da_biet": "Trong một thử nghiệm bắt chéo trên 103 người, kết quả so sánh uống thuốc buổi sáng với "
                             "buổi tối không khác nhau khi phân tầng theo giới tính (Poulter 2018, PMID 30354703)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn có phân tích phân tầng theo giới tính",
        "du_kien": "Đề tài chưa có căn cứ để dự kiến hiệu quả của giờ uống thuốc khác nhau giữa nam và nữ",
        "ly_do_loai_co_thai": LOAI_CO_THAI},
    "ppi_gay_xuong": {
        "khac_biet_da_biet": "Phân tích gộp 11 nghiên cứu quan sát thấy mối liên quan giữa thuốc ức chế bơm proton và "
                             "gãy xương tương tự ở nam và nữ (Yu 2011, PMID 21605729)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn phân tích riêng cho nam và nữ",
        "du_kien": "Đề tài dự kiến mối liên quan không khác nhau giữa nam và nữ"},
    "ppi_mat_do_xuong": {
        "khac_biet_da_biet": "Phân tích gộp 11 nghiên cứu quan sát thấy mối liên quan giữa thuốc ức chế bơm proton và "
                             "gãy xương tương tự ở nam và nữ (Yu 2011, PMID 21605729)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn phân tích riêng cho nam và nữ; thuần tập SWAN về mật độ xương chỉ gồm "
                            "nữ (Solomon 2015, PMID 25156141) nên không cho biết kết quả ở nam",
        "du_kien": "Đề tài dự kiến mối liên quan với mật độ xương không khác nhau giữa nam và nữ"},
    "nsaid_xuat_huyet": {
        "khac_biet_da_biet": "Ở một nghiên cứu bệnh–chứng trên 875 ca và 2.682 chứng, tỷ số chênh của xuất huyết tiêu "
                             "hoá trên khi dùng thuốc giảm đau và thuốc chống viêm không steroid khác nhau theo giới "
                             "tính (Laporte 1991, PMID 1670734)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn có ước lượng tỷ số chênh theo giới tính",
        "du_kien": "Đề tài dự kiến mối liên quan có thể khác nhau giữa nam và nữ"},
    "fib4": {
        "khac_biet_da_biet": "Ở 18.759 người bệnh có sinh thiết gan từ 41 nước, diện tích dưới đường cong của các xét "
                             "nghiệm không xâm lấn gần như không khác nhau theo giới tính (Younossi 2026, PMID "
                             "41616900)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn phân tích độ chính xác theo giới tính, tuổi, đái tháo đường típ 2 và "
                            "béo phì",
        "du_kien": "Đề tài dự kiến độ chính xác của xét nghiệm không khác nhau giữa nam và nữ"},
    "suy_tim": {
        "khac_biet_da_biet": "Trong một sổ bộ 532 người suy tim mới khởi phát, giới tính nữ không đi kèm khác biệt về "
                             "tái nhập viện vì suy tim, HR 1,29 với khoảng tin cậy 95% từ 0,66 đến 2,53 (Vicent 2025, "
                             "PMID 40037478)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn so sánh đặc điểm, điều trị và tiên lượng theo giới tính",
        "du_kien": "Đề tài dự kiến hiệu năng của mô hình không khác nhau giữa nam và nữ"},
    "tuan_thu": {
        "khac_biet_da_biet": "Ở 76 người bệnh tăng huyết áp được định lượng thuốc trong huyết thanh, tỷ lệ không tuân "
                             "thủ ở nữ cao hơn ở nam, 34% so với 21% (Holmes 2021, PMID 38560412)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn phân tích tuân thủ theo giới tính và theo nhóm thuốc",
        "du_kien": "Đề tài dự kiến mức tuân thủ có thể khác nhau giữa nam và nữ",
        "ly_do_loai_co_thai": LOAI_CO_THAI},
    "may_co_tay": {
        "khac_biet_da_biet": "Khi đo huyết áp ở cổ tay và ở cánh tay trên cùng 85 người, chênh lệch tâm thu giữa hai "
                             "vị trí đo ở nam lớn hơn ở nữ (Palatini 2004, PMID 15096904)",
        "nghien_cuu_truoc": "Nghiên cứu vừa dẫn xét chênh lệch giữa hai vị trí đo theo giới tính, tuổi và chỉ số khối "
                            "cơ thể",
        "du_kien": "Đề tài dự kiến độ chệch giữa hai máy đo có thể khác nhau giữa nam và nữ",
        "ly_do_loai_co_thai": "Người đang mang thai không được tuyển vì máy đo huyết áp phải được kiểm định riêng ở "
                              "người mang thai"},
}
#: kịch bản → chủ đề; biến thể không có tên ở đây dùng chủ đề của kịch bản gốc (`goc`)
THEO_KICH_BAN = {"rct_nhi_phan": "huyet_ap_can_thiep", "cat_ngang_mo_ta": "huyet_ap",
                 "thuan_tap_phoi_nhiem": "ppi_gay_xuong", "benh_chung": "nsaid_xuat_huyet", "chan_doan": "fib4",
                 "mo_hinh_du_bao": "suy_tim", "rct_bat_cheo": "gio_uong_thuoc", "cat_ngang_pls_sem": "tuan_thu",
                 "rct_song_con": "duy_tri_thuoc_ha_ap", "thuan_tap_so_do": "ppi_mat_do_xuong",
                 "cat_ngang_dong_thuan": "may_co_tay",
                 "thuan_tap_ban_thuc_nghiem": "huyet_ap_can_thiep",
                 "benh_chung_sccs": "nsaid_xuat_huyet", "benh_chung_di_truyen": "nsaid_xuat_huyet"}


def _chuoi(v: Any) -> Iterator[str]:
    if isinstance(v, str):
        yield v
    elif isinstance(v, Mapping):
        for w in v.values():
            yield from _chuoi(w)
    elif isinstance(v, (list, tuple)):
        for w in v:
            yield from _chuoi(w)


def co_phan_nhom(kb: Mapping[str, Any]) -> bool:
    """Chủ nhiệm giả lập trả lời ở G4 rằng phân nhóm định trước là nam, nữ."""
    return any(PHAN_NHOM in s for s in _chuoi((kb.get("ho_so_tron_vong") or {}).get("tra_loi_G4")))


def chu_de(ten: str, kho: Mapping[str, Mapping[str, Any]]) -> str:
    """Chủ đề của một kịch bản, lần theo kịch bản gốc; không xác định được ⇒ lỗi, không dùng câu của đề tài khác."""
    da_qua = []
    while ten not in THEO_KICH_BAN:
        da_qua.append(ten)
        ten = str((kho.get(ten) or {}).get("goc") or "")
        if not ten or ten in da_qua:
            raise KeyError(f"kịch bản {da_qua[0]} có phân nhóm nam, nữ mà chưa khai chủ đề ở gia_lap_gioi_tinh")
    return THEO_KICH_BAN[ten]


def khoi(ten_chu_de: str, kb: Mapping[str, Any]) -> Dict[str, str]:
    """Lời khai về giới tính của một kịch bản: phần theo chủ đề, cộng cách xác định giới tính và vấn đề đạo đức theo
    cách thu thập và tiêu chuẩn loại của chính kịch bản."""
    g2 = (kb.get("ho_so_tron_vong") or {}).get("G2") or {}
    hoi_cuu = g2.get("recruitment_mode") == "RETROSPECTIVE_SECONDARY_DATA"
    loai_thai = any("mang thai" in s for s in _chuoi(kb["pi"]["G1"].get("exclusion_criteria")))
    ra = {"khai_niem": KHAI_NIEM, "cach_xac_dinh": LAY_TU_HO_SO if hoi_cuu else GHI_KHI_KHAM, **CHU_DE[ten_chu_de]}
    if not loai_thai:
        ra.pop("ly_do_loai_co_thai", None)
    if not hoi_cuu:
        ra["dao_duc"] = DAO_DUC_CO_THAI if loai_thai else DAO_DUC_CHUNG
    return ra


def gan(kho: MutableMapping[str, Dict[str, Any]]) -> None:
    """Gắn (hoặc gỡ) khối `gioi_tinh` ở G1 của từng kịch bản. Khối của biến thể tính lại từ chính biến thể: khối chép từ
    kịch bản gốc có thể sai chủ đề, sai tiêu chuẩn loại, hoặc biến thể đã bỏ phân nhóm nam, nữ."""
    for ten, kb in kho.items():
        g1 = (kb.get("pi") or {}).get("G1")
        if not isinstance(g1, dict):
            continue
        moi = {k: v for k, v in g1.items() if k != "gioi_tinh"}
        if co_phan_nhom(kb):
            moi["gioi_tinh"] = khoi(chu_de(ten, kho), kb)
        kb["pi"] = {**kb["pi"], "G1": moi}
