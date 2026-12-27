#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CHUẨN KHOÁ — một khâu chỉ được KHOÁ khi MỌI chuẩn của khâu đã đo và đều đạt; còn ô ⚪ thì không khoá (03/12/2026).

VÌ SAO CÓ. Bác sĩ 03/12/2026 hỏi (nguyên văn): «…khi một vấn đề được chốt đã xây dựng nguyên tắc chốt,khoá vấn đề
nhưng sao vẫn cứ để tình trạng sửa đi sửa lại ,tình trạng như vậy thì còn gọi gì là nguyên tắc,ai phải chịu trách
nhiệm lỗ hổng này», rồi duyệt bốn bước khắc phục: «làm theo thứ tự 1 → 2 → 3 → 4 các bước chưa». Đo trên vết kiểm toán
hai đề tài thật (02/12 00:07Z → 03/12): 4 CAPA, 8 lần mở khoá, 1 lần khoá bị phá. Gốc chung: lần khoá (`so_khoa chup`)
chỉ CHÉP trạng thái «chấm sống đang khoá» (bộ chấm cổng + chữ ký/xác nhận) — không đo lại khâu theo ĐỦ chuẩn đang áp
dụng. Lỗi nằm sẵn trong khâu đã khoá, mỗi lỗi lộ ra là một lần mở khoá: BTM G1 khoá 02/12 khi ô TN-QC-10 (sổ rủi ro
thiếu khâu phân tích) đã ⚪ từ 01/12; chuẩn trích dẫn (toàn văn 18/11, rút bài) chỉ đo ở G10-AUTO-12 ⇒ C1a đổi TLTK
03/12 chạm G0/G1/G3 đã khoá.

CHUẨN KHOÁ của khâu GN = NĂM TRỤC (bốn trục đo + kiểm cuối năm trục); mỗi trục trả DAT · CHUA_DAT (🔴) · CHUA_DO (⚪):
  ba_truc   — `nguyen_tac_cong.trinh_ky` (tiêu chí bộ chấm · nguyên tắc cổng · QMS). Bỏ ĐÚNG lý do «CAPA <mã> còn mở»
              của CAPA đang mở phiên bản khâu này (khoá lại là bước của chính CAPA đó — không tự chặn mình). Bác sĩ cho
              qua ĐÚNG bộ lý do hiện tại (BAC_SI_CHO_QUA) ⇒ đạt trục này (quyền bác sĩ — P-08).
  ma_tran   — mọi phép đo của ma trận 8 nguyên tắc (`tam_nguyen_tac_de_cuong.tinh`) THUỘC khâu GN theo
              `khau_cua_phep_do` (mã «Gn-…» ⇒ Gn; mã có chủ riêng ở `KHAU_PHEP_DO`; còn lại theo phần đề cương ở
              `KHAU_CUA_PHAN`). Ô 🔴 ⇒ CHUA_DAT; ô ⚪ ⇒ CHUA_DO. Mã «NQ:» thuộc trục nhat_quan (không đếm hai lần).
  nhat_quan — thông số xuyên cổng (`nhat_quan_xuyen_cong.doi_chieu`) mà GN là khâu MUỘN NHẤT có ghi: lệch ⇒ CHUA_DAT;
              cần xem / chưa đủ nơi để so ⇒ CHUA_DO. Khâu sau phải theo khâu trước đã khoá — lệch với khâu SAU chưa
              khoá thuộc về khâu sau, không chặn khâu trước.
  trich_dan — mọi định danh (PMID/DOI) trong văn bản luận cứ của GN (`so_khoa.van_ban_luan_cu`): đã bị loại khỏi danh
              mục · đã rút/có thông báo quan ngại · không lấy được toàn văn mà không được bác sĩ giữ ⇒ CHUA_DAT; chưa có
              kết luận rút bài / chưa có biên nhận toàn văn / còn làn chưa thử ⇒ CHUA_DO. Đưa luật toàn văn (bác sĩ
              18/11) và kiểm rút bài về ĐÚNG khâu dùng nguồn, không chờ G10. Kết luận rút bài QUÁ HẠN: trong thời gian
              thực hiện đề tài chỉ là ghi chú (không chặn khâu); khi khoá đề tài (`khoa_de_tai.py` kiểm lại MỌI khâu)
              ⇒ CHUA_DO — bác sĩ 14/12/2026, `han_bien_nhan_de_tai`.
              Sổ phân xử kiểm máy (Claude API) còn mục «máy đúng — chưa sửa» thuộc khâu ⇒ CHUA_DAT; sổ hỏng ⇒
              CHUA_DO (14/12/2026, CAPA-20261214-02 — `duyet_kiem_may_api.muc_chua_sua`).
              Riêng G0: bảng sàng lọc G0 lệch BẢN GHI NGUỒN có câu neo nguyên văn (mức liên quan suy theo thang
              18/11 + 21/11, cách đo, «n = …», cặp «k nghiên cứu … N người») ⇒ CHUA_DAT; nguồn chưa có bản ghi /
              câu neo không tìm thấy ⇒ CHUA_DO (16/12/2026 — `doi_chieu_nguon_g0.muc_chan`; gốc: 15/25 lần mở
              cổng là lỗi nội dung lọt khoá, CAPA-20261214-01/-02).
              KHOÁ HAI PHA (QĐ-5, bác sĩ duyệt 21/12/2026 «Duyệt B — hai pha, không chờ (Khuyến nghị)»): mọi loại
              kiểm máy API của khâu (G0: kiểm tổng quan G0-T3/T4 · G10: A12 + phản biện máy) phải đã chạy trên ĐÚNG
              dấu vân tay bản ứng viên và phân xử xong; thiếu/lệch/cũ/chưa phân xử ⇒ CHUA_DO, không khoá
              (`duyet_kiem_may_api.kiem_tren_ung_vien`). Đề tài giả lập (study_kind=synthetic_test) ngoài luật.
  nam_truc  — KIỂM CUỐI NĂM TRỤC (10/12/2026; bác sĩ: «Một cổng ,một hệ thống nghiên cứu y khoa và một nghiên cứu y khoa
              được khoá sau khi vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng
              tái lập.»): gom phép đo ĐÃ CÓ của khâu vào khoa học · đạo đức · chất lượng · truy vết · tái lập — nguyên
              tắc cổng theo nhãn «chung» (KH/HL/KQ · DD/TR · CL · TT · TL), nguyên tắc xuyên cổng NTC-XN, tiêu chí
              bổ sung ở `config/nam_truc_khoa.json` (lấp 10 ô cổng × trục không có nguyên tắc nào gắn nhãn; mỗi
              dòng nêu chuẩn trong sổ quy chuẩn đã áp dụng cho cổng), ô ma trận của khâu theo cột; QMS → chất lượng,
              trích dẫn → truy vết, nhất quán → khoa học đi kèm. Trục không có phép đo RIÊNG nào ⇒ ⚪ — khâu không
              khoá được.
Kết luận khâu: có 🔴 ⇒ CHUA_DAT; không 🔴 mà có ⚪ ⇒ CHUA_DO; còn lại DAT. Phép đo hỏng ⇒ ⚪ của trục đó, không bao giờ
xanh. Chỉ DAT mới được khoá (`so_khoa chup` gọi `danh_gia` trước khi ghi khoá — bước 2).

KIỂM TOÁN (bước 1): `kiem-toan` chấm lại MỌI khoá hiện có — mọi mục sổ khoá (kể cả đang mở bởi CAPA) và mọi khâu chấm
sống đang khoá — theo đúng chuẩn trên. Khoá không đạt ⇒ 🔴 «khoá hiện có KHÔNG đạt chuẩn» (mở CAPA, sửa tại nguồn);
khoá còn ⚪ ⇒ «khoá hiện có còn phần chưa đo» (hệ đo tiếp). Khoá mà MỌI lý do 🔴 là CAPA chưa đóng có liệt kê khâu đó
(08/12/2026) ⇒ ⏳ «chờ khâu trước khoá lại (CAPA-…)» / 🟡 «phải mở lại theo CAPA» / ⏳ «chờ đóng CAPA» — không đề xuất
CAPA mới; `ket` vẫn CHUA_DAT, CAPA đã đóng ⇒ lại 🔴 (`LOAI_THEO_CAPA`). Chỉ đọc; `--ghi` chỉ lưu báo cáo
`qms/KIEM_TOAN_KHOA.json`
và MỘT sự kiện GHI_CHU vào vết kiểm toán — không mở khoá, không sửa tài liệu, không ký.

Lệnh:
  python3 tools/chuan_khoa.py kiem --study <mã> --cong G1 [--json]     # 0 DAT · 1 CHUA_DAT · 2 CHUA_DO · 3 tham số sai
  python3 tools/chuan_khoa.py kiem-toan (--study <mã> ... | --tat-ca) [--json] [--ghi] [--goc <thư mục có exports/>]
      # 0 mọi khoá đạt · 1 khoá CHUA_DAT hoặc khâu đang mở chưa đủ chuẩn · 2 còn ⚪
  python3 tools/chuan_khoa.py trich-dan --study <mã> [--json]          # trục trích dẫn MỌI khâu một lượt (0 · 1 · 2)
  python3 tools/chuan_khoa.py ban-do                                   # bảng phép đo → khâu (để rà)

TRÍCH DẪN MỌI KHÂU (07/12/2026): bác sĩ hỏi lần hai vì sao một vấn đề trích dẫn sửa đi sửa lại. Đo: `kiem` chỉ chấm khâu
đang khoá và báo «còn làn chưa thử» không nói làn nào, nên mỗi lượt lộ một việc mới. Nay `trich-dan` liệt kê đủ việc của
G0…G10 một lần, mỗi mục «còn làn chưa thử» nêu làn thiếu + lệnh, `kiem GN` nhắc khi khâu khác còn việc.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qms_chung as Q  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
DAT, CHUA_DAT, CHUA_DO = "DAT", "CHUA_DAT", "CHUA_DO"
TRUC = ("ba_truc", "ma_tran", "nhat_quan", "trich_dan", "nam_truc")
TEN_TRUC = {"ba_truc": "ba trục cổng (tiêu chí · nguyên tắc · QMS)", "ma_tran": "ma trận 8 nguyên tắc",
            "nhat_quan": "nhất quán xuyên cổng", "trich_dan": "trích dẫn (toàn văn · rút bài · loại bỏ)",
            "nam_truc": "kiểm cuối năm trục (khoa học · đạo đức · chất lượng · truy vết · tái lập)"}
BIEU_TUONG = {DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪"}
TEP_BAO_CAO = "KIEM_TOAN_KHOA.json"
SCHEMA_BAO_CAO = "chuan_khoa/kiem_toan/v1"
TAC_NHAN = {"vai": "he_thong", "ma": "chuan_khoa"}

# Phần đề cương (skill_standards.DE_CUONG_SECTION_KEYS) → khâu CHỊU TRÁCH NHIỆM nội dung phần đó (nơi nội dung được tạo
# và khoá: gate_params/tệp GN_* của khâu). Căn cứ từng dòng là trường/tệp thật của khâu (đo trên study_meta 03/12/2026).
KHAU_CUA_PHAN: Dict[str, str] = {
    "tomtat": "G10",          # tóm tắt lắp ráp ở đề cương thống nhất G10
    "datvande": "G1",         # gate_params.G1.background_problem / knowledge_gap
    "tongquan": "G0",         # G0_TONG_HOP_BANG_CHUNG (tổng hợp bằng chứng) + khoảng trống G0
    "cauhoi": "G0",           # PICO/FINER/giả thuyết ở gate_params.G0
    "muctieu": "G1",          # gate_params.G1.objectives
    "thietke": "G1",          # gate_params.G1.design + G1_A2_PROTOCOL_DESIGN
    "doituong": "G1",         # gate_params.G1.inclusion/exclusion/recruitment
    "bienso": "G3",           # G3_BO_BIEN_SO
    "comau": "G3",            # G3_A4_SAMPLE_SIZE
    "congcu": "G1",           # công cụ đo trong G1_A2 (+ data_collection_method)
    "quantri_dulieu": "G5",   # G5_A6_DATA_MGMT
    "sap": "G4",              # G4_A5_SAP_FINAL
    "dukien_ketqua": "G4",    # khung bảng trống của SAP
    "sailech": "G1",          # gate_params.G1.bias_controls
    "daoduc": "G2",           # G2_A3_ETHICS_PACKAGE
    "phobien": "G1",          # kế hoạch phổ biến thuộc đề cương lõi G1
    "tiendo": "G1",           # G1_A13_IMPLEMENTATION_PLAN
    "tltk": "G10",            # danh mục TLTK lắp ráp ở G10
}
# Phép đo có chủ RIÊNG (nguồn dữ liệu của phép đo nằm ở khâu khác phần đề cương hiển thị nó). Ba dòng đầu trùng
# governor_nghien_cuu._MT_KHAU (test khoá hai bảng không lệch).
KHAU_PHEP_DO: Dict[str, str] = {
    "DC-PHAI-SINH": "G6",     # công thức biến phái sinh duyệt sau khi khoá G5, dùng ở G6
    "TN-KQ-01": "G6",         # so kết quả với SAP — cần dữ liệu đã khoá
    "TN-QC-05": "G5",         # luật kiểm dữ liệu chạy ở G5 (tham số T0 = ngày Hội đồng Y đức duyệt)
    "TN-QC-10": "G1",         # sổ rủi ro = gate_params.G1.risk_register (CAPA-20261203-01 của BTM)
    "TN-DD-04": "G2",         # FINER «đạo đức» G0 «ĐẠT CÓ ĐIỀU KIỆN» chỉ khép khi Hội đồng Y đức duyệt biện pháp (G2);
                              # «KHÔNG ĐẠT» đã chặn ở chính bộ chấm G0 (trục ba_truc của G0)
}
_TIEN_TO_KHAU_RIENG = (("HDKH:", "G10"),)  # biên bản Hội đồng Khoa học xét ĐÚNG bản đề cương thống nhất (G10)
_MA_CONG = re.compile(r"^(G(?:10|[0-9]))-")
_KHONG_DO = re.compile(r"chưa đo được|không đo được|không kiểm được|không đọc được")

TrucKq = Dict[str, Any]
Nguon = Dict[str, Callable[..., Any]]


def _so_cong(g: Optional[str]) -> int:
    return Q.CONG.index(g) if g in Q.CONG else -1


def khau_cua_phep_do(ma: str, phan: Optional[str]) -> Optional[str]:
    """Khâu chịu trách nhiệm MỘT ô phép đo (mã, phần). Mã «NQ:» ⇒ None (trục nhat_quan đo); không xác định ⇒ None."""
    ma = str(ma or "")
    if ma.startswith("NQ:"):
        return None
    if ma in KHAU_PHEP_DO:
        return KHAU_PHEP_DO[ma]
    for tien_to, g in _TIEN_TO_KHAU_RIENG:
        if ma.startswith(tien_to):
            return g
    m = _MA_CONG.match(ma)
    if m:
        return m.group(1)
    return KHAU_CUA_PHAN.get(str(phan or ""))


def _truc(do: Sequence[str] = (), chua_do: Sequence[str] = (), ghi_chu: Sequence[str] = ()) -> TrucKq:
    do, chua_do = list(dict.fromkeys(do)), list(dict.fromkeys(chua_do))
    return {"ket": CHUA_DAT if do else CHUA_DO if chua_do else DAT, "do": do, "chua_do": chua_do,
            "ghi_chu": list(ghi_chu)}


def _khong_do(ly_do: str) -> TrucKq:
    return _truc(chua_do=[f"không đo được — {ly_do}"])


# ───────────────────────────────────────────────────────────────────────────── bốn trục (hàm thuần trên dữ liệu đo)
def truc_ba_truc(tk: Dict[str, Any], gate: str, capa_mo: Optional[str],
                 capa_dang_mo_khau: Sequence[str] = (), truoc_ky: bool = False) -> TrucKq:
    """Trục 1 từ kết quả `trinh_ky` (+ `_ket_trach` = kết luận trách nhiệm cổng).

    Lý do «CAPA <mã> … còn mở» của `capa_mo` (CAPA đang mở phiên bản CHÍNH khâu này) bị bỏ — khoá lại là bước của nó.
    Lý do của CAPA trong `capa_dang_mo_khau` (CAPA đang mở phiên bản một khâu KHÁC — chỉ truyền khi KIỂM TOÁN một khoá
    đã có) thành ghi chú «chờ khâu đó khoá lại»: khoá đã có không hỏng vì khâu trước đang sửa có kiểm soát, nhưng phải
    chấm lại sau khi khâu đó khoá lại (`can_cham_lai_vi`). Khi KHOÁ MỚI thì không truyền ⇒ vẫn chặn (P-04 thứ tự).

    `truoc_ky=True` (kiểm gói ký TRƯỚC khi trình — NTD-00, governor ⑧): phần hệ đã xong, chỉ còn tiêu chí người chờ ký
    (`DUOC_TRINH`/`AGENT_XONG_CHO_NGUOI`) là trạng thái ĐÚNG của một gói sắp trình ⇒ ghi chú, không phải 🔴."""
    if not isinstance(tk, dict):
        return _khong_do("kết quả trình ký sai dạng")
    tt = tk.get("trang_thai")
    if tt == "KHONG_DO_DUOC":
        return _truc(chua_do=[str(x) for x in tk.get("ly_do_chan") or []] or [f"bộ chấm {gate} không đo được"])
    if tt == "BAC_SI_CHO_QUA":
        luc = (tk.get("quyet_dinh_bac_si") or {}).get("luc")
        return _truc(ghi_chu=[f"bác sĩ cho qua đúng bộ lý do hiện tại lúc {luc}"])
    rieng = f"CAPA {capa_mo} " if capa_mo else None
    cho = tuple(f"CAPA {m} " for m in capa_dang_mo_khau if m and m != capa_mo)
    ly = [str(x) for x in tk.get("ly_do_chan") or [] if not (rieng and str(x).startswith(rieng))]
    ghi = [f"chờ khâu khác khoá lại — {x}" for x in ly if cho and x.startswith(cho)]
    con = [x for x in ly if not (cho and x.startswith(cho))]
    do = [x for x in con if not _KHONG_DO.search(x)]
    chua_do = [x for x in con if _KHONG_DO.search(x)]
    if do or chua_do:
        return _truc(do, chua_do, ghi)
    ket = tk.get("_ket_trach")
    if tt == "DA_XAC_NHAN" or ket == "DAT_TIEU_CHI":
        return _truc(ghi_chu=ghi)
    if ket == "AGENT_XONG_CHO_NGUOI" or tt == "DUOC_TRINH":
        viec = "; ".join(f"{v.get('id')} [{v.get('vai')}]" for v in tk.get("viec_cua_nguoi") or [])
        ly_nguoi = f"tiêu chí người của {gate} chưa được xác nhận/ký còn hiệu lực{': ' + viec if viec else ''}"
        if truoc_ky:
            return _truc(ghi_chu=[*ghi, f"trước khi ký: {ly_nguoi} — đúng trạng thái gói sắp trình"])
        return _truc([ly_nguoi])
    return _khong_do(f"không xác định được kết luận trách nhiệm {gate} ({ket!r}, {tt!r})")


def cho_chinh_chu_ky(pd: Any, gate: str) -> bool:
    """Ô ma trận ⚪ chỉ vì CHỜ CHÍNH CHỮ KÝ của khâu `gate` (21/12/2026 — TN-DD-04 khép bằng chữ ký Hội đồng Y đức G2).

    Đủ cả ba: phép đo có chủ riêng là `gate` (`KHAU_PHEP_DO`), trạng thái `chua_do`, và chi tiết mở đầu đúng tiền tố
    hợp đồng `tam_nguyen_tac_de_cuong.CHO_CHU_KY_KHAU` + « <gate>». Thiếu một điều ⇒ False (⚪ vẫn chặn)."""
    if not isinstance(pd, dict) or pd.get("trang_thai") != "chua_do" or KHAU_PHEP_DO.get(pd.get("ma")) != gate:
        return False
    import tam_nguyen_tac_de_cuong as T  # noqa: PLC0415

    tien_to = f"{T.CHO_CHU_KY_KHAU} {gate}"
    return any(str(x).startswith(tien_to) for x in pd.get("chi_tiet") or [])


def truc_ma_tran(mt: Dict[str, Any], gate: str, truoc_ky: bool = False) -> TrucKq:
    """Trục 2 từ JSON ma trận 8 nguyên tắc — chỉ các ô có khâu chịu trách nhiệm = `gate`.

    `truoc_ky=True` (kiểm gói TRƯỚC khi trình): ô ⚪ chỉ chờ CHÍNH chữ ký của khâu (`cho_chinh_chu_ky`) là trạng thái
    đúng của gói sắp trình ⇒ ghi chú, cùng cách trục ba_truc xử lý tiêu chí người chờ ký. Khi khoá (không `truoc_ky`)
    ô đó vẫn ⚪ tới khi chữ ký có hiệu lực làm phép đo xanh."""
    o = mt.get("o") if isinstance(mt, dict) else None
    if not isinstance(o, dict):
        return _khong_do("ma trận 8 nguyên tắc sai dạng")
    do: List[str] = []
    chua_do: List[str] = []
    ghi: List[str] = []
    for phan, hang in o.items():
        for nt, o_ in (hang.items() if isinstance(hang, dict) else ()):
            for pd in (o_ or {}).get("phep_do") or [] if isinstance(o_, dict) else []:
                if not isinstance(pd, dict) or khau_cua_phep_do(pd.get("ma"), phan) != gate:
                    continue
                tt = pd.get("trang_thai")
                if tt not in ("do", "chua_do"):
                    continue
                ct = "; ".join(str(x) for x in pd.get("chi_tiet") or [])[:220]
                dong = f"{pd.get('ma')} [{phan}×{nt}]: {ct or pd.get('ten') or ''}".strip()
                if truoc_ky and cho_chinh_chu_ky(pd, gate):
                    ghi.append(f"trước khi ký: {dong} — đúng trạng thái gói sắp trình")
                    continue
                (do if tt == "do" else chua_do).append(dong)
    return _truc(do, chua_do, ghi)


def _cong_cua_thong_so(ts: Dict[str, Any]) -> List[str]:
    import phan_tich_tac_dong as PTD  # noqa: PLC0415

    return sorted({n["cong"] for n in PTD._noi_cua(ts)}, key=_so_cong)


def khau_chu_thong_so(ts: Dict[str, Any]) -> Optional[str]:
    """Khâu phải xử lý một thông số chưa khớp. Lệch / cần xem ⇒ khâu MUỘN NHẤT đã ghi (khâu sau theo khâu trước đã
    khoá). Chưa đủ nơi để so ⇒ khâu chịu trách nhiệm KẾ TIẾP sau nơi đã ghi (`cong_trach_nhiem` của
    nhat_quan_xuyen_cong) — vd alpha mới có ở G3 ⇒ G4 phải ghi; không chặn G3 vì khâu sau chưa tới. Trục tự khai
    `khau_xu_ly` ⇒ đúng khâu đó (đặc tả phân tích còn lỗi thì G4 sửa trước khi khoá, dù G6 mới là nơi ghi muộn nhất)."""
    if ts.get("khau_xu_ly") in Q.CONG:
        return str(ts["khau_xu_ly"])
    noi = _cong_cua_thong_so(ts)
    tn = sorted({g for g in ts.get("cong_trach_nhiem") or [] if g in Q.CONG}, key=_so_cong)
    if ts.get("muc") == "chua_du":
        sau = [g for g in tn if _so_cong(g) > (_so_cong(noi[-1]) if noi else -1)]
        return sau[0] if sau else (noi[-1] if noi else None)
    return noi[-1] if noi else (tn[-1] if tn else None)


def truc_nhat_quan(thong_so: List[Dict[str, Any]], gate: str) -> TrucKq:
    """Trục 3 — thông số chưa khớp mà `gate` là khâu phải xử lý (`khau_chu_thong_so`)."""
    if not isinstance(thong_so, list):
        return _khong_do("nhất quán xuyên cổng sai dạng")
    do: List[str] = []
    chua_do: List[str] = []
    for ts in thong_so:
        if not isinstance(ts, dict) or ts.get("muc") == "khop":
            continue
        cong = _cong_cua_thong_so(ts)
        if khau_chu_thong_so(ts) != gate:
            continue
        dong = (f"{ts.get('ten') or ts.get('ma')} ({ts.get('muc')}; nơi ghi {', '.join(cong) or 'chưa có'}): "
                f"{ts.get('ghi_chu') or ''}")
        if ts.get("muc") in ("lech_cung", "lech_mem"):
            do.append(dong[:300])
        elif ts.get("muc") in ("can_xem", "chua_du"):
            chua_do.append(dong[:300])
    return _truc(do, chua_do)


def truc_trich_dan(out_dir: Path, study: str, gate: str, meta: Optional[Dict[str, Any]] = None) -> TrucKq:
    """Trục 4 — luật toàn văn + rút bài + danh mục loại bỏ cho MỌI định danh khâu `gate` dẫn."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    import so_khoa as K  # noqa: PLC0415
    import toan_van_trich_dan as TV  # noqa: PLC0415

    out_dir = Path(out_dir)
    dd = sorted(DMT.dinh_danh(K.van_ban_luan_cu(out_dir, study, gate, meta)))
    if not dd:
        return _truc(ghi_chu=[f"văn bản luận cứ của {gate} không dẫn PMID/DOI nào"])
    bn, loi_bn = TV.doc_bien_nhan(out_dir, study)
    giu, _loi_giu = TV.doc_giu(out_dir, study)
    so = TV.so_xac_minh(out_dir, study)
    loai = {str(k).lower() for k in (DMT.loai_bo(out_dir, study) or {})}
    try:
        tltk, _vb = TV.tltk_de_tai(out_dir, study)
    except Exception:  # noqa: BLE001 — không tách được TLTK chỉ làm mất quyền «giữ», không phải lỗi trục
        tltk = []
    do: List[str] = []
    chua_do: List[str] = []
    ghi: List[str] = []
    for k in dd:
        ma = k.split(":", 1)[1]
        # Cùng MỘT nguồn có thể mang cả PMID lẫn DOI: khâu dẫn bằng DOI, sổ rút bài ghi theo PMID (C1a G3 dẫn
        # doi:10.1093/ije/dyv113, sổ ghi pmid:26174515 ⇒ ⚪ giả 03/12). Gom mọi khoá tương đương từ TLTK + biên nhận.
        t = next((x for x in tltk if k in {str(z).lower() for z in x.get("khoa") or []}), None)
        muc = TV._tim_muc([k], bn) if bn else None
        khoa = sorted({k} | {str(z).lower() for z in (t or {}).get("khoa") or []}
                      | {str(z).lower() for z in (muc or {}).get("khoa") or []})
        if loai & set(khoa):
            do.append(f"{ma}: đã bị LOẠI khỏi danh mục trích dẫn mà {gate} vẫn dẫn — sửa tại nguồn {gate}")
            continue
        rut, mo_rut = TV._kiem_rut(khoa, so)
        if rut == "rut":
            do.append(f"{ma}: nguồn ĐÃ RÚT/có thông báo quan ngại ({mo_rut}) — {gate} không được dẫn")
            continue
        if rut in ("chua", "cu"):
            chua_do.append(f"{ma}: rút bài — {mo_rut}")
        elif rut == "ok_cu":  # 14/12/2026: quá hạn nhưng chưa khoá đề tài ⇒ không chặn khâu, vẫn ghi ra
            ghi.append(f"{ma}: rút bài — {mo_rut}")
        muc = muc or (TV._tim_muc(khoa, bn) if bn else None)
        kl = TV.ket_luan_muc(muc) if muc else "khong_do"
        if kl == "co":
            continue
        mg = TV._tim_muc(khoa, giu) if giu and t else None
        giu_kq = TV._giu_hop_le(t, mg, so)[0] if mg and t else None
        if giu_kq == "giu":
            continue
        if giu_kq == "vo_hieu":
            do.append(f"{ma}: quyền giữ trích dẫn đã mất hiệu lực (bài đã rút)")
        elif kl == "khong_lay_duoc":
            do.append(f"{ma}: KHÔNG lấy được toàn văn (đã thử đủ làn) và không được giữ hợp lệ — luật toàn văn 18/11")
        elif bn is None:
            chua_do.append(f"{ma}: chưa có biên nhận toàn văn ({loi_bn or TV.TEP_BIEN_NHAN.format(study=study)})")
        else:
            # 07/12/2026: nêu ĐÚNG làn còn thiếu + lệnh — «còn làn chưa thử» trơn khiến mỗi lượt chỉ lộ một việc.
            lan = (TV.mo_ta_lan_con_thieu(muc, study, ma) if kl == "chua_thu_het"
                   else f"đo: {TV.LENH_LAN['truy_cap_mo'].format(study=study, ma=ma)}" if kl == "khong_do" else "")
            chua_do.append(f"{ma}: toàn văn «{TV.TEN_KET_LUAN.get(kl, kl)}»"
                           + (f"; giữ: {giu_kq}" if giu_kq else "") + (f" — {lan}" if lan else ""))
    return _truc(do, chua_do, [f"{len(dd)} định danh trong văn bản luận cứ {gate}"] + ghi)


def trich_dan_moi_khau(out_dir: Path, study: str, meta: Optional[Dict[str, Any]] = None,
                       truc: Optional[Callable[..., TrucKq]] = None) -> Dict[str, Any]:
    """Trục trích dẫn của MỌI khâu G0…G10 trong MỘT lượt — danh sách ĐẦY ĐỦ việc còn lại, để làm hết một lần.

    VÌ SAO (07/12/2026, bác sĩ hỏi vì sao một vấn đề trích dẫn sửa đi sửa lại nhiều lần): `kiem` chỉ chấm khâu đang
    khoá, nên việc trích dẫn của khâu sau chỉ lộ ra SAU khi khâu trước đã khoá, và mỗi lượt sửa chỉ thấy một việc. Hàm
    này chỉ ĐỌC; không khoá, không đổi kết luận khoá của khâu nào. Phép đo một khâu hỏng ⇒ ⚪ của khâu đó, không bao
    giờ xanh."""
    truc = truc or truc_trich_dan
    out_dir = Path(out_dir)
    if meta is None:
        try:
            meta = Q.doc_json(out_dir / "study_meta.json")
        except (OSError, ValueError):
            meta = None
    khau: Dict[str, TrucKq] = {}
    for g in Q.CONG:
        try:
            khau[g] = truc(out_dir, study, g, meta)
        except Exception as exc:  # noqa: BLE001 — lỗi đo phải hiện ra là ⚪, không im lặng như «đạt»
            khau[g] = _khong_do(f"trục trích dẫn {g}: {type(exc).__name__}: {str(exc)[:160]}")
    kets = {x["ket"] for x in khau.values()}
    ket = CHUA_DAT if CHUA_DAT in kets else CHUA_DO if CHUA_DO in kets else DAT
    con_mo = {g: len(x["do"]) + len(x["chua_do"]) for g, x in khau.items() if x["do"] or x["chua_do"]}
    return {"study": study, "ket": ket, "khau": khau, "con_mo": con_mo}


def goi_y_khau_khac(kq_moi_khau: Dict[str, Any], gate: str) -> Optional[str]:
    """Một dòng nhắc trong `kiem GN` khi khâu KHÁC còn việc trích dẫn (chỉ thông tin — không tính vào khoá GN)."""
    khac = {g: n for g, n in (kq_moi_khau.get("con_mo") or {}).items() if g != gate}
    if not khac:
        return None
    ds = " · ".join(f"{g} {n} mục" for g, n in sorted(khac.items(), key=lambda x: _so_cong(x[0])))
    return (f"  ℹ trích dẫn các khâu khác còn việc (không tính vào khoá {gate}): {ds} — danh sách đầy đủ, làm hết một "
            f"lần: python3 tools/chuan_khoa.py trich-dan --study {kq_moi_khau['study']}")


def in_trich_dan_moi_khau(kq: Dict[str, Any]) -> str:
    dong = [f"{BIEU_TUONG[kq['ket']]} trích dẫn MỌI khâu {kq['study']}: {kq['ket']}"
            + (f" — còn việc ở {', '.join(kq['con_mo'])}" if kq["con_mo"] else "")]
    for g, x in kq["khau"].items():
        dong.append(f"  {BIEU_TUONG[x['ket']]} {g}: " + ("; ".join(x.get("ghi_chu") or []) or x["ket"]))
        dong += [f"      🔴 {v}" for v in x["do"]] + [f"      ⚪ {v}" for v in x["chua_do"]]
    return "\n".join(dong)


# ───────────────────────────────────────────────────────────────────────────── trục 5: kiểm cuối năm trục (10/12/2026)
# Bác sĩ 10/12/2026 (nguyên văn): «Một cổng ,một hệ thống nghiên cứu y khoa và một nghiên cứu y khoa được khoá sau khi
# vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập.» Trục này gom các
# phép đo ĐÃ CÓ của khâu vào năm trục; trục không có phép đo RIÊNG nào áp dụng cho khâu ⇒ ⚪ (không khoá được).
NAM_TRUC: Tuple[Tuple[str, str], ...] = (("khoa_hoc", "Tính khoa học"), ("dao_duc", "Đạo đức"),
                                         ("chat_luong", "Chất lượng"), ("truy_vet", "Truy vết"),
                                         ("tai_lap", "Khả năng tái lập"))
# Cột ma trận 8 nguyên tắc của từng trục — CÙNG định nghĩa với `khoa_de_tai.COT_MA_TRAN` (test giữ hai bảng khớp).
COT_CUA_TRUC: Dict[str, Tuple[str, ...]] = {
    "khoa_hoc": ("khoa_hoc", "hop_le_tin_cay", "khach_quan"),
    "dao_duc": ("dao_duc", "ton_trong"),
    "chat_luong": ("kiem_soat_cl",),
    "truy_vet": ("trung_thuc",),
    "tai_lap": ("tai_lap",),
}
# Nhãn «chung» của nguyên tắc cổng (config/nguyen_tac_cong.json::nguyen_tac_chung) ↔ cột ma trận cùng nghĩa.
COT_CUA_NHAN: Dict[str, str] = {"KH": "khoa_hoc", "HL": "hop_le_tin_cay", "KQ": "khach_quan", "DD": "dao_duc",
                                "TR": "ton_trong", "CL": "kiem_soat_cl", "TT": "trung_thuc", "TL": "tai_lap"}
TEP_NAM_TRUC = BASE / "config" / "nam_truc_khoa.json"
SCHEMA_NAM_TRUC = "nam_truc_khoa/v1"
_MAU_NT = {"🟢": "dat", "🔴": "do", "⚪": "chua_do"}
_MAU_MT = {"xanh": "dat", "do": "do", "chua_do": "chua_do", "khong_ap_dung": "kad"}


def truc_cua_nhan(nhan: str) -> Optional[str]:
    cot = COT_CUA_NHAN.get(nhan)
    return next((t for t, ds in COT_CUA_TRUC.items() if cot in ds), None)


def doc_nam_truc(tep: Path = TEP_NAM_TRUC) -> Dict[str, Any]:
    d = Q.doc_json(tep)
    if d.get("schema") != SCHEMA_NAM_TRUC:
        raise ValueError(f"{tep}: schema phải là {SCHEMA_NAM_TRUC}")
    return d


def phu_nam_truc(ntc: Dict[str, Any], cau_hinh: Dict[str, Any]) -> Dict[str, Dict[str, List[str]]]:
    """KHUNG khai báo năm trục — {cổng: {trục: [phép đo RIÊNG đã khai]}}: nguyên tắc cổng/xuyên cổng gắn nhãn của trục
    + tiêu chí bổ sung `config/nam_truc_khoa.json`. Ô rỗng = trục của cổng đó chưa có phép đo nào (khoá hệ thống đọc
    bảng này — `khoa_he_thong.py` điều kiện (9))."""
    phu: Dict[str, Dict[str, List[str]]] = {}
    xn = list(ntc.get("nguyen_tac_xuyen_cong") or [])
    for cong in Q.CONG:
        phu[cong] = {t: [] for t, _ in NAM_TRUC}
        for nt in list(((ntc.get("cong") or {}).get(cong)) or []) + xn:
            for t in {truc_cua_nhan(x) for x in nt.get("chung") or []}:
                if t in phu[cong]:
                    phu[cong][t].append(f"nguyên tắc {nt.get('ma')}")
        for t, ds in ((cau_hinh.get("bo_sung") or {}).get(cong) or {}).items():
            if t in phu[cong]:
                phu[cong][t] += [f"tiêu chí {b.get('tieu_chi')}" for b in ds if isinstance(b, dict)]
    return phu


def _tt_tieu_chi(ma: str, st: Optional[str], co_dieu_kien: Sequence[str]) -> Tuple[str, str]:
    """Trạng thái MỘT tiêu chí bộ chấm ⇒ (dat · do · chua_do · cho_nguoi · kad, ghi chú)."""
    if st == "PASS":
        return "dat", "đạt"
    if st == "BLOCK":
        return "do", "CHẶN"
    if st == "REVIEW":
        return ("cho_nguoi", "chờ người xác nhận") if "-HUMAN-" in ma else ("do", "cần xem")
    if st is None and ma in co_dieu_kien:
        return "kad", "không áp dụng (tiêu chí có điều kiện)"
    return "chua_do", f"bộ chấm chưa phát tiêu chí ({st!r}) — chưa đo được"


def _nguon_nam_truc(gate: str, tk: Any, mt: Any, truc_khac: Dict[str, TrucKq], ntc: Dict[str, Any],
                    cau_hinh: Dict[str, Any], co_dieu_kien: Sequence[str]) -> Dict[str, List[Dict[str, Any]]]:
    """Mọi phép đo của khâu, xếp theo trục. `rieng=True` = phép đo đo ĐÚNG trục (nguyên tắc gắn nhãn, tiêu chí bổ sung,
    ô ma trận) — chỉ loại này tính là «trục có phép đo»; ba trục còn lại của chuẩn khoá đi kèm, không tính phủ."""
    nguon: Dict[str, List[Dict[str, Any]]] = {t: [] for t, _ in NAM_TRUC}

    def them(truc: Optional[str], ten: str, tt: str, ghi: str, rieng: bool = True, phan_chieu: bool = True) -> None:
        if truc in nguon:
            nguon[truc].append({"nguon": ten, "tt": tt, "ghi": ghi[:200], "rieng": rieng, "phan_chieu": phan_chieu})

    tk = tk if isinstance(tk, dict) else {}
    mau_nt = {n.get("ma"): n for n in tk.get("nguyen_tac") or [] if isinstance(n, dict)}
    for nt in list(((ntc.get("cong") or {}).get(gate)) or []):
        n = mau_nt.get(nt["ma"])
        pc = n is not None  # màu nguyên tắc đã nằm trong lý do của trục ba_truc; thiếu hẳn kết quả là phát hiện MỚI
        if n is None:
            tt, ghi = "chua_do", "chưa có kết quả chấm nguyên tắc"
        elif n.get("mau") == "🟡":
            tt = "cho_nguoi" if str(n.get("ly_do") or "").startswith("chờ người xác nhận") else "do"
            ghi = str(n.get("ly_do") or "")
        else:
            tt, ghi = _MAU_NT.get(n.get("mau"), "chua_do"), str(n.get("ly_do") or "")
        for t in {truc_cua_nhan(x) for x in nt.get("chung") or []}:
            them(t, f"nguyên tắc {nt['ma']}", tt, ghi, phan_chieu=pc)
    kbt = (truc_khac.get("ba_truc") or {}).get("ket")
    tt_xn = {DAT: "dat", CHUA_DAT: "do"}.get(kbt, "chua_do")
    for nt in ntc.get("nguyen_tac_xuyen_cong") or []:
        for t in {truc_cua_nhan(x) for x in nt.get("chung") or []}:
            them(t, f"nguyên tắc xuyên cổng {nt['ma']}", tt_xn, f"ba trục cổng: {kbt}")
    st_tc = tk.get("_tieu_chi")
    for t, ds in ((cau_hinh.get("bo_sung") or {}).get(gate) or {}).items():
        for b in ds:
            if not isinstance(st_tc, dict):
                tt, ghi = "chua_do", "chưa có trạng thái tiêu chí của bộ chấm"
            else:
                tt, ghi = _tt_tieu_chi(b["tieu_chi"], st_tc.get(b["tieu_chi"]), co_dieu_kien)
            # Tiêu chí ĐÃ phát mà chưa đạt: bảng trách nhiệm (trục ba_truc) đã nêu; chưa phát/thiếu dữ kiện là MỚI.
            them(t, f"tiêu chí {b['tieu_chi']} ({b['chuan']})", tt, ghi, phan_chieu=tt != "chua_do")
    o = mt.get("o") if isinstance(mt, dict) else None
    if not isinstance(o, dict):
        for t, _ in NAM_TRUC:
            them(t, "ma trận 8 nguyên tắc", "chua_do", "ma trận không đo được", rieng=False)
    else:
        for t, cots in COT_CUA_TRUC.items():
            for cot in cots:
                tts = [("cho_chu_ky" if cho_chinh_chu_ky(pd, gate) else _MAU_MT.get(pd.get("trang_thai"), "chua_do"))
                       for phan, hang in o.items() if isinstance(hang, dict)
                       for pd in ((hang.get(cot) or {}).get("phep_do") or [] if isinstance(hang.get(cot), dict) else [])
                       if isinstance(pd, dict) and khau_cua_phep_do(pd.get("ma"), phan) == gate]
                tts = [x for x in tts if x != "kad"]
                if tts:
                    tt = ("do" if "do" in tts else "chua_do" if "chua_do" in tts
                          else "cho_chu_ky" if "cho_chu_ky" in tts else "dat")
                    them(t, f"ma trận — cột {cot}", tt, f"{len(tts)} phép đo của {gate}")
    bt = truc_khac.get("ba_truc") or {}
    ql = [x for x in list(bt.get("do") or []) if _la_qms(x)]
    ql_cd = [x for x in list(bt.get("chua_do") or []) if _la_qms(x)]
    them("chat_luong", "QMS của khâu (vết kiểm toán · sổ khoá · CAPA · hội đồng)",
         "do" if ql else "chua_do" if ql_cd else "dat", "; ".join((ql + ql_cd)[:2]) or "sạch", rieng=False)
    for t, k in (("truy_vet", "trich_dan"), ("khoa_hoc", "nhat_quan")):
        r = truc_khac.get(k) or {}
        them(t, f"trục {k} của chuẩn khoá", {DAT: "dat", CHUA_DAT: "do"}.get(r.get("ket"), "chua_do"),
             "; ".join(list(r.get("do") or []) + list(r.get("chua_do") or []))[:200] or "đạt", rieng=False)
    return nguon


def _la_qms(ly_do: str) -> bool:
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    return NTC.truc_cua_ly_do(str(ly_do)) == "chat_luong"


def truc_nam_truc(gate: str, tk: Any, mt: Any, truc_khac: Dict[str, TrucKq], *, truoc_ky: bool = False,
                  ntc: Optional[Dict[str, Any]] = None, cau_hinh: Optional[Dict[str, Any]] = None,
                  co_dieu_kien: Optional[Sequence[str]] = None) -> TrucKq:
    """Trục 5 — KIỂM CUỐI NĂM TRỤC của khâu: khoa học · đạo đức · chất lượng · truy vết · tái lập.

    Mỗi trục: có phép đo 🔴 ⇒ 🔴; còn ⚪ ⇒ ⚪; không có phép đo RIÊNG nào (nguyên tắc gắn nhãn, tiêu chí bổ sung ở
    config/nam_truc_khoa.json, ô ma trận của khâu) ⇒ ⚪ «trục không có phép đo nào áp dụng». «Chờ người xác nhận» là 🔴
    như trục ba_truc, trừ khi kiểm gói TRƯỚC khi ký (`truoc_ky`). Bác sĩ cho qua đúng bộ lý do hiện tại (BAC_SI_CHO_QUA)
    ⇒ phép đo của nguyên tắc/tiêu chí thành ghi chú — nhưng trục KHÔNG có phép đo vẫn ⚪ (khoảng trống của hệ, không
    nằm trong bộ lý do bác sĩ đã xét)."""
    if ntc is None:
        import nguyen_tac_cong as NTC  # noqa: PLC0415

        ntc = NTC.doc()
        co_dieu_kien = NTC.TIEU_CHI_CO_DIEU_KIEN if co_dieu_kien is None else co_dieu_kien
    cau_hinh = doc_nam_truc() if cau_hinh is None else cau_hinh
    cho_qua = isinstance(tk, dict) and tk.get("trang_thai") == "BAC_SI_CHO_QUA"
    nguon = _nguon_nam_truc(gate, tk, mt, truc_khac, ntc, cau_hinh, tuple(co_dieu_kien or ()))
    do: List[str] = []
    chua_do: List[str] = []
    ghi: List[str] = []
    phan_chieu: List[Tuple[str, str]] = []
    nam: Dict[str, Any] = {}
    for t, ten in NAM_TRUC:
        ds = nguon[t]
        for x in ds:
            if x["tt"] == "cho_nguoi":
                x["tt"] = "ghi" if truoc_ky else "do"
            if x["tt"] == "cho_chu_ky":  # ô chờ CHÍNH chữ ký của khâu (21/12): trước ký ⇒ ghi chú; khoá ⇒ vẫn ⚪
                x["tt"] = "ghi" if truoc_ky else "chua_do"
            if cho_qua and x["rieng"] and x["tt"] in ("do", "chua_do"):
                x["tt"] = "ghi"
        xd = [x for x in ds if x["tt"] == "do"]
        xc = [x for x in ds if x["tt"] == "chua_do"]
        co_rieng = [x for x in ds if x["rieng"] and x["tt"] != "kad"]
        # Chỉ phát hiện MỚI vào do/chua_do (phép đo phản chiếu đã nằm ở trục khác — nêu lại sẽ làm sai phân loại
        # «chờ CAPA» và lặp lý do); phần phản chiếu vẫn quyết kết luận trục ở `nam` và ở `phan_chieu`.
        for loai, ds_tt, dich in (("do", xd, do), ("chua_do", xc, chua_do)):
            moi = [x for x in ds_tt if not x["phan_chieu"]]
            if moi:
                dich.append(f"{t}: " + "; ".join(f"{x['nguon']} — {x['ghi']}"[:140] for x in moi[:3])
                            + (f" (+{len(moi) - 3})" if len(moi) > 3 else ""))
            if len(moi) < len(ds_tt):
                phan_chieu.append((loai, f"{t}: " + "; ".join(x["nguon"] for x in ds_tt if x["phan_chieu"])[:200]))
        if not co_rieng:
            chua_do.append(f"{t}: trục không có phép đo nào áp dụng cho {gate} — hệ phải xây phép đo")
        ghi += [f"{t}: {x['nguon']} — {x['ghi']}"[:160] for x in ds if x["tt"] == "ghi"][:2]
        ket = CHUA_DAT if xd else CHUA_DO if (xc or not co_rieng) else DAT
        nam[t] = {"ten": ten, "ket": ket, "phep_do": ds}
    kq = _truc(do, chua_do, ghi)
    kets = [v["ket"] for v in nam.values()]
    kq["ket"] = CHUA_DAT if CHUA_DAT in kets else CHUA_DO if CHUA_DO in kets else DAT
    kq["nam"] = nam
    kq["phan_chieu"] = phan_chieu
    return kq


# ───────────────────────────────────────────────────────────────────────────── nguồn đo thật (thay được trong test)
def _ba_truc_that(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    import hoi_dong_cong as HD  # noqa: PLC0415
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    trach = HD.trach_nhiem(study, gate, out_dir)
    tk = NTC.trinh_ky(study, gate, out_dir, trach=trach)
    tk["_ket_trach"] = trach.get("ket_luan")
    # Trạng thái từng tiêu chí bộ chấm — trục nam_truc đọc tiêu chí bổ sung (config/nam_truc_khoa.json).
    tk["_tieu_chi"] = {r["id"]: r["status"] for r in trach.get("tieu_chi") or [] if isinstance(r, dict)}
    return tk


def _ma_tran_that(study: str, out_dir: Path) -> Dict[str, Any]:
    import tam_nguyen_tac_de_cuong as T  # noqa: PLC0415

    return T.tinh(out_dir, study)


def _thong_so_that(study: str, out_dir: Path) -> List[Dict[str, Any]]:
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    return list(NQ.doi_chieu(out_dir, study).get("thong_so") or [])


def _kiem_may_that(study: str, gate: str, out_dir: Path) -> Tuple[List[str], List[str]]:
    import duyet_kiem_may_api as KM  # noqa: PLC0415

    return KM.muc_chua_sua(study, gate, Path(out_dir).resolve().parent.parent)


def _ung_vien_that(study: str, gate: str, out_dir: Path) -> Tuple[List[str], List[str]]:
    """QĐ-5 khoá hai pha: (chưa đo, ghi chú) — kiểm máy API của khâu đã chạy trên đúng bản ứng viên chưa."""
    import duyet_kiem_may_api as KM  # noqa: PLC0415

    if not KM.loai_cua_cong(gate):
        return [], []
    import gate_contract as GC  # noqa: PLC0415
    import so_khoa as SK  # noqa: PLC0415

    goc = Path(out_dir).resolve().parent.parent
    if GC.is_synthetic_test_study(study, goc):
        return [], ["đề tài giả lập (study_kind=synthetic_test) — QĐ-5 không đòi kiểm máy API trên dữ liệu giả"]
    return KM.kiem_tren_ung_vien(study, gate, SK.noi_dung_khoa(Path(out_dir), gate)[0], goc)


def _doi_chieu_nguon_that(study: str, gate: str, out_dir: Path) -> Tuple[List[str], List[str]]:
    import doi_chieu_nguon_g0 as DCN  # noqa: PLC0415

    return DCN.muc_chan(study, gate, Path(out_dir))


def gop_doi_chieu_nguon(td: TrucKq, lech: Sequence[str] = (), chua_do: Sequence[str] = (),
                        loi: Optional[str] = None) -> TrucKq:
    """Gộp chốt NỘI DUNG G0 (16/12/2026, `doi_chieu_nguon_g0.muc_chan`) vào trục trích dẫn: ô bảng G0 lệch bản ghi
    nguồn ⇒ 🔴; nguồn chưa có bản ghi / câu neo không tìm thấy / phép đo hỏng ⇒ ⚪ — không bao giờ «đạt» khi chưa đo.
    Không có gì để gộp (khâu khác G0, không có bảng G0) ⇒ trả nguyên trục."""
    if not lech and not chua_do and not loi:
        return td
    return _truc(list(td["do"]) + [f"nội dung G0: {x}" for x in lech],
                 list(td["chua_do"]) + [f"nội dung G0: {x}" for x in chua_do]
                 + ([f"nội dung G0: không đo được — {loi}"] if loi else []),
                 list(td.get("ghi_chu") or []))


def _quyet_dinh_that(study: str, gate: str, out_dir: Path) -> Tuple[List[str], List[str]]:
    import lan_quyet_dinh as LQD  # noqa: PLC0415

    return LQD.muc_chan(study, gate, Path(out_dir))


def gop_quyet_dinh(td: TrucKq, trai: Sequence[str] = (), lich_su: Sequence[str] = (),
                   loi: Optional[str] = None) -> TrucKq:
    """Gộp chốt LAN QUYẾT ĐỊNH (20/12/2026, LH-03 — `lan_quyet_dinh.muc_chan`) vào trục nhất quán: nội dung khoá của
    khâu còn câu trái một quyết định áp mọi đề tài ⇒ 🔴; sổ quyết định hỏng ⇒ ⚪ — không bao giờ «đạt» khi chưa đo; câu
    trái trong tài liệu lịch sử (ngày trong tên sớm hơn quyết định) chỉ ghi chú. Không có gì để gộp ⇒ trả nguyên
    trục."""
    if not trai and not lich_su and not loi:
        return td
    return _truc(list(td["do"]) + [f"quyết định áp mọi đề tài: {x}" for x in trai],
                 list(td["chua_do"]) + ([f"quyết định áp mọi đề tài: không đo được — {loi}"] if loi else []),
                 list(td.get("ghi_chu") or []) + [f"quyết định áp mọi đề tài (lịch sử): {x}" for x in lich_su])


def gop_kiem_may(td: TrucKq, chan: Sequence[str] = (), ghi: Sequence[str] = (),
                 loi: Optional[str] = None) -> TrucKq:
    """Gộp sổ phân xử kiểm máy vào trục trích dẫn (14/12/2026, CAPA-20261214-02 — xem
    `duyet_kiem_may_api.muc_chua_sua`): mục «máy đúng — chưa sửa» của khâu ⇒ 🔴; sổ đọc không được ⇒ ⚪; mục «máy
    bỏ sót lỗi — chưa sửa» chỉ ghi chú. Không có gì để gộp ⇒ trả nguyên trục."""
    if not chan and not ghi and not loi:
        return td
    return _truc(list(td["do"]) + [f"kiểm máy: {x}" for x in chan],
                 list(td["chua_do"]) + ([f"kiểm máy: không đo được — {loi}"] if loi else []),
                 list(td.get("ghi_chu") or []) + [f"kiểm máy: {x}" for x in ghi])


def gop_ung_vien(td: TrucKq, chua_do: Sequence[str] = (), ghi: Sequence[str] = (),
                 loi: Optional[str] = None) -> TrucKq:
    """Gộp chốt KHOÁ HAI PHA (QĐ-5, 21/12/2026 — `duyet_kiem_may_api.kiem_tren_ung_vien`) vào trục trích dẫn: kiểm máy
    API của khâu chưa chạy trên đúng bản ứng viên / chưa phân xử xong ⇒ ⚪; phép đo hỏng ⇒ ⚪ — không bao giờ «đạt» khi
    chưa đo. Không có gì để gộp (khâu không có kiểm máy API) ⇒ trả nguyên trục."""
    if not chua_do and not ghi and not loi:
        return td
    tien_to = "kiểm trên bản ứng viên (QĐ-5)"
    return _truc(list(td["do"]),
                 list(td["chua_do"]) + [f"{tien_to}: {x}" for x in chua_do]
                 + ([f"{tien_to}: không đo được — {loi}"] if loi else []),
                 list(td.get("ghi_chu") or []) + [f"{tien_to}: {x}" for x in ghi])


def nguon_that() -> Nguon:
    return {"doi_chieu_nguon": _doi_chieu_nguon_that,
            "ba_truc": _ba_truc_that, "ma_tran": _ma_tran_that, "thong_so": _thong_so_that,
            "quyet_dinh": _quyet_dinh_that,
            "trich_dan": truc_trich_dan, "kiem_may": _kiem_may_that, "ung_vien": _ung_vien_that}


class BoDem:
    """Bộ nhớ đệm trong MỘT lượt: ma trận và nhất quán đo một lần cho mọi khâu của cùng đề tài."""

    def __init__(self, nguon: Optional[Nguon] = None):
        self.nguon = {**nguon_that(), **(nguon or {})}
        self._dem: Dict[Tuple[str, str], Any] = {}

    def lay(self, ten: str, study: str, out_dir: Path) -> Any:
        k = (ten, study)
        if k not in self._dem:
            try:
                self._dem[k] = ("ok", self.nguon[ten](study, out_dir))
            except Exception as exc:  # noqa: BLE001 — phép đo hỏng = ⚪ của trục, không phải «đạt»
                self._dem[k] = ("loi", f"{type(exc).__name__}: {str(exc)[:160]}")
        return self._dem[k]


def danh_gia(study: str, gate: str, out_dir: Path, *, capa_mo: Optional[str] = None,
             capa_dang_mo_khau: Sequence[str] = (), meta: Optional[Dict[str, Any]] = None,
             bo_dem: Optional[BoDem] = None, truoc_ky: bool = False) -> Dict[str, Any]:
    """Chuẩn khoá của MỘT khâu. `capa_mo` = CAPA đang mở phiên bản khâu này (lý do «CAPA … còn mở» của chính nó bỏ);
    `capa_dang_mo_khau` chỉ dùng khi kiểm toán khoá đã có (xem `truc_ba_truc`)."""
    if gate not in Q.CONG:
        raise ValueError(f"mã cổng lạ: {gate!r}")
    out_dir = Path(out_dir)
    bd = bo_dem or BoDem()
    truc: Dict[str, TrucKq] = {}
    tk: Any = None
    try:
        tk = bd.nguon["ba_truc"](study, gate, out_dir)
        truc["ba_truc"] = truc_ba_truc(tk, gate, capa_mo, capa_dang_mo_khau, truoc_ky)
    except Exception as exc:  # noqa: BLE001
        truc["ba_truc"] = _khong_do(f"trình ký {gate}: {type(exc).__name__}: {str(exc)[:160]}")
    tt, mt = bd.lay("ma_tran", study, out_dir)
    truc["ma_tran"] = (truc_ma_tran(mt, gate, truoc_ky=truoc_ky) if tt == "ok"
                       else _khong_do(f"ma trận 8 nguyên tắc: {mt}"))
    mt_nam = mt if tt == "ok" else None
    tt, ts = bd.lay("thong_so", study, out_dir)
    truc["nhat_quan"] = truc_nhat_quan(ts, gate) if tt == "ok" else _khong_do(f"nhất quán xuyên cổng: {ts}")
    try:
        trai_qd, ls_qd = bd.nguon["quyet_dinh"](study, gate, out_dir)
        truc["nhat_quan"] = gop_quyet_dinh(truc["nhat_quan"], trai_qd, ls_qd)
    except Exception as exc:  # noqa: BLE001 — sổ quyết định hỏng = ⚪, không bao giờ «đạt»
        truc["nhat_quan"] = gop_quyet_dinh(truc["nhat_quan"], loi=f"{type(exc).__name__}: {str(exc)[:160]}")
    try:
        truc["trich_dan"] = bd.nguon["trich_dan"](out_dir, study, gate, meta)
    except Exception as exc:  # noqa: BLE001
        truc["trich_dan"] = _khong_do(f"trích dẫn {gate}: {type(exc).__name__}: {str(exc)[:160]}")
    try:
        chan_km, ghi_km = bd.nguon["kiem_may"](study, gate, out_dir)
        truc["trich_dan"] = gop_kiem_may(truc["trich_dan"], chan_km, ghi_km)
    except Exception as exc:  # noqa: BLE001 — sổ phân xử hỏng = ⚪, không bao giờ «đạt»
        truc["trich_dan"] = gop_kiem_may(truc["trich_dan"], loi=f"{type(exc).__name__}: {str(exc)[:160]}")
    try:
        lech_ng, chua_ng = bd.nguon["doi_chieu_nguon"](study, gate, out_dir)
        truc["trich_dan"] = gop_doi_chieu_nguon(truc["trich_dan"], lech_ng, chua_ng)
    except Exception as exc:  # noqa: BLE001 — sổ bản ghi nguồn hỏng = ⚪, không bao giờ «đạt»
        truc["trich_dan"] = gop_doi_chieu_nguon(truc["trich_dan"], loi=f"{type(exc).__name__}: {str(exc)[:160]}")
    try:
        chua_uv, ghi_uv = bd.nguon["ung_vien"](study, gate, out_dir)
        truc["trich_dan"] = gop_ung_vien(truc["trich_dan"], chua_uv, ghi_uv)
    except Exception as exc:  # noqa: BLE001 — QĐ-5: không đo được kiểm trên bản ứng viên = ⚪, không bao giờ «đạt»
        truc["trich_dan"] = gop_ung_vien(truc["trich_dan"], loi=f"{type(exc).__name__}: {str(exc)[:160]}")
    try:
        truc["nam_truc"] = truc_nam_truc(gate, tk, mt_nam, truc, truoc_ky=truoc_ky)
    except Exception as exc:  # noqa: BLE001 — kiểm cuối hỏng = ⚪, không bao giờ «đạt»
        truc["nam_truc"] = _khong_do(f"kiểm cuối năm trục {gate}: {type(exc).__name__}: {str(exc)[:160]}")
    do = [f"[{t}] {x}" for t in TRUC for x in truc[t]["do"]]
    chua_do = [f"[{t}] {x}" for t in TRUC for x in truc[t]["chua_do"]]
    # Fail-closed: kết luận năm trục tệ hơn mọi lý do đã nêu (phép đo phản chiếu mà trục gốc không báo) ⇒ nêu ra.
    k5 = truc["nam_truc"].get("ket")
    for loai, dong in truc["nam_truc"].get("phan_chieu") or []:
        if loai == "do" and k5 == CHUA_DAT and not do:
            do.append(f"[nam_truc] {dong}")
        elif loai == "chua_do" and not do and not chua_do and k5 == CHUA_DO:
            chua_do.append(f"[nam_truc] {dong}")
    ket = CHUA_DAT if do else CHUA_DO if chua_do else DAT
    return {"study": study, "gate": gate, "ket": ket, "capa_mo": capa_mo, "truc": truc, "do": do, "chua_do": chua_do,
            "truoc_ky": truoc_ky, "bam": Q.bam({"gate": gate, "do": do, "chua_do": chua_do})}


def ma_thoat(ket: str) -> int:
    return {DAT: 0, CHUA_DAT: 1, CHUA_DO: 2}.get(ket, 2)


def tom_tat(kq: Dict[str, Any], toi_da: int = 6) -> str:
    """Một chuỗi gọn cho lời từ chối khoá / vết kiểm toán."""
    phan = [f"{BIEU_TUONG[kq['ket']]} {kq['gate']} {kq['ket']}"]
    ds = kq["do"] + kq["chua_do"]
    if ds:
        phan.append("; ".join(x[:160] for x in ds[:toi_da]) + (f" (+{len(ds) - toi_da})" if len(ds) > toi_da else ""))
    return " — ".join(phan)


# ───────────────────────────────────────────────────────────────────────────── bước 1: kiểm toán mọi khoá hiện có
def _gate_song_dang_khoa(study: str, out_dir: Path) -> Dict[str, bool]:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    kq = BDM.phan_tich(study, out_dir)
    return {r["gate"]: r.get("da_khoa_song", r.get("da_khoa")) is True for r in kq["cong"]}


# ───────────────────────────────────────────────────── khoá chỉ hỏng vì CAPA CHƯA ĐÓNG có liệt kê khâu (08/12/2026)
# Lỗi thật: BTM — CAPA-20261203-01 (DANG_KHAC_PHUC) khai `khau_phai_mo_lai` [G0, G1, G3]; G1 đã mở lại và khoá v2, G0 và
# G3 chưa mở. Sổ khoá không còn `mo_boi_capa` nào ⇒ `capa_khau` rỗng ⇒ G0/G1/G3 đều «🔴 khoá hiện có KHÔNG đạt chuẩn —
# mở CAPA» với lý do DUY NHẤT «CAPA CAPA-20261203-01 … còn mở ở G0[, G1]» — đề xuất mở CAPA cho đúng việc CAPA đang mở
# đã quản. Phân loại lại (KHÔNG nới chuẩn: `ket` giữ CHUA_DAT, lý do giữ nguyên; chỉ đổi `loai` = việc phải làm):
#   CHO_KHAU_TRUOC_CAPA   ⏳ còn khâu TRƯỚC trong cùng CAPA chưa khoá lại (phải mở lại mà chưa mở · đang mở bởi CAPA ·
#                            chưa có trong sổ) — P-04: khâu trước khoá lại trước, khâu này chấm lại sau;
#   PHAI_MO_LAI_THEO_CAPA 🟡 không còn khâu trước chờ, nhưng CAPA khai CHÍNH khâu này phải mở lại mà chưa mở — việc hệ
#                            `so_khoa.py mo` theo CAPA đó;
#   CHO_DONG_CAPA         ⏳ khâu đã khoá lại trong CAPA, không còn khâu trước chờ — chờ đánh giá hiệu lực/đóng CAPA.
# Điều kiện (fail-closed): MỌI lý do 🔴 của khoá là «CAPA <mã> …» của CAPA CHƯA đóng (không DONG/HUY) mà CAPA đó LIỆT KÊ
# khâu này (`khau_phai_mo_lai` ∪ `pham_vi.cong` ∪ khoá của `ly_do_khong_mo` — khâu người đã xét là không phải mở lại).
# Còn lý do khác · CAPA không liệt kê khâu · CAPA đã đóng (lý do khâu trước còn hỏng là lý do khác) · không đo được CAPA
# hoặc vết kiểm toán ⇒ giữ KHOA_KHONG_DAT 🔴.
LOAI_THEO_CAPA = ("CHO_KHAU_TRUOC_CAPA", "PHAI_MO_LAI_THEO_CAPA", "CHO_DONG_CAPA")
_CAPA_DA_DONG = ("DONG", "HUY")
_LY_DO_CAPA = re.compile(r"^\[ba_truc\] CAPA (\S+) \(")


def capa_chua_dong_theo_khau(qd: Path) -> Dict[str, Dict[str, List[str]]]:
    """{mã: {"khau": khâu CAPA liệt kê, "chua_mo": khâu phải mở lại mà chưa mở, "khong_mo": khâu người đã xét không phải
    mở lại}} của mọi CAPA CHƯA đóng. Bản ghi CAPA hỏng / vết kiểm toán hỏng ⇒ ValueError (người gọi: không phân loại
    lại — khoá giữ 🔴, lỗi thành ⚪)."""
    import capa as CP  # noqa: PLC0415 — nhập muộn (kéo theo so_khoa, vet_kiem_toan)
    import vet_kiem_toan as V  # noqa: PLC0415

    ds = CP.ds_capa(qd)
    hong = [str(c.get("ma")) for c in ds if c.get("_hong")]
    if hong:
        raise ValueError(f"bản ghi CAPA hỏng ({', '.join(hong)})")
    mo = [c for c in ds if c.get("trang_thai") not in _CAPA_DA_DONG]
    if not mo:
        return {}
    ok, loi, _ = V.kiem_chuoi(qd)
    if not ok:
        raise ValueError(f"vết kiểm toán hỏng ({loi[0] if loi else '?'}) — không đo được khâu đã mở theo CAPA")
    su_kien = V.doc(qd)
    ra: Dict[str, Dict[str, List[str]]] = {}
    for c in mo:
        ah = c.get("anh_huong") if isinstance(c.get("anh_huong"), dict) else {}
        khong_mo = [g for g in (ah.get("ly_do_khong_mo") or {}) if g in Q.CONG]
        khau = set(ah.get("khau_phai_mo_lai") or []) | set((c.get("pham_vi") or {}).get("cong") or []) | set(khong_mo)
        ra[str(c.get("ma"))] = {"khau": sorted((g for g in khau if g in Q.CONG), key=_so_cong),
                                "chua_mo": CP.khau_chua_mo_theo_capa(qd, c, su_kien), "khong_mo": khong_mo}
    return ra


def _cho_khoa_lai(h: str, ma: str, c: Dict[str, List[str]], cong_so: Dict[str, Any]) -> bool:
    """Khâu `h` của CAPA `ma` CHƯA khoá lại xong: phải mở lại mà chưa mở · đang mở bởi chính CAPA · chưa có trong sổ."""
    if h in c["chua_mo"]:
        return True
    e = cong_so.get(h)
    if isinstance(e, dict):
        return str(e.get("mo_boi_capa") or "") == ma
    return h not in c["khong_mo"]


def phan_loai_theo_capa(gate: str, do: Sequence[str], capa: Dict[str, Dict[str, List[str]]],
                        cong_so: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Hàm thuần: khoá `gate` (KHOA_KHONG_DAT) mà MỌI lý do 🔴 quy được cho CAPA chưa đóng có liệt kê `gate` ⇒ phân loại
    theo CAPA (xem khối chú thích trên); không thoả ⇒ None (giữ 🔴)."""
    if not do:
        return None
    ma_ly: List[str] = []
    for v in do:
        m = _LY_DO_CAPA.match(str(v))
        if not m or m.group(1) not in capa or gate not in capa[m.group(1)]["khau"]:
            return None
        ma_ly.append(m.group(1))
    ma_ly = sorted(set(ma_ly))
    truoc = sorted({h for ma in ma_ly for h in capa[ma]["khau"]
                    if _so_cong(h) < _so_cong(gate) and _cho_khoa_lai(h, ma, capa[ma], cong_so)}, key=_so_cong)
    tu_mo_lai = any(gate in capa[ma]["chua_mo"] for ma in ma_ly)
    ten = ", ".join(ma_ly)
    if truoc:
        loai = "CHO_KHAU_TRUOC_CAPA"
        ghi = (f"chờ khâu trước khoá lại ({ten}: {', '.join(truoc)}) — không mở CAPA mới; chấm lại khoá này sau khi "
               "khâu trước khoá lại" + ("; sau đó khâu này cũng phải mở lại theo CAPA" if tu_mo_lai else ""))
    elif tu_mo_lai:
        loai = "PHAI_MO_LAI_THEO_CAPA"
        ghi = f"{ten} khai khâu này PHẢI MỞ LẠI mà chưa mở — việc hệ: `so_khoa.py mo` theo {ten} (không mở CAPA mới)"
    else:
        loai = "CHO_DONG_CAPA"
        ghi = f"đã khoá lại trong {ten} — chờ đánh giá hiệu lực và đóng CAPA (không mở CAPA mới)"
    return {"loai": loai, "capa": ma_ly, "khau_truoc": truoc, "phai_mo_lai": tu_mo_lai, "ghi_chu": ghi}


def kiem_toan_de_tai(study: str, goc: Path = BASE, *, nguon: Optional[Nguon] = None,
                     trang_thai: Optional[Callable[[str, Path], Dict[str, bool]]] = None) -> Dict[str, Any]:
    """Chấm chuẩn khoá cho MỌI khoá hiện có của một đề tài. Không ghi gì."""
    import so_khoa as K  # noqa: PLC0415

    out_dir = Path(goc) / "exports" / study
    qd = Q.thu_muc_qms(study, Path(goc))
    so = K.doc_so(qd)
    cong_so = so.get("cong") if isinstance(so.get("cong"), dict) else {}
    tu_choi = so.get("tu_choi") if isinstance(so.get("tu_choi"), dict) else {}
    loi: List[str] = []
    try:
        song = (trang_thai or _gate_song_dang_khoa)(study, out_dir)
    except Exception as exc:  # noqa: BLE001
        song, loi = {}, [f"không đo được khâu chấm sống đang khoá: {type(exc).__name__}: {str(exc)[:160]}"]
    try:
        meta = Q.doc_json(out_dir / "study_meta.json")
    except (OSError, ValueError):
        meta = None
    bd = BoDem(nguon)
    khau = sorted(set(cong_so) | {g for g, v in song.items() if v}, key=_so_cong)
    capa_khau = sorted({str(e.get("mo_boi_capa")) for e in cong_so.values() if isinstance(e, dict)
                        and e.get("mo_boi_capa")})
    try:
        capa_cd = capa_chua_dong_theo_khau(qd)
    except Exception as exc:  # noqa: BLE001 — không đo được CAPA ⇒ không phân loại lại (khoá giữ 🔴), báo ⚪
        capa_cd = {}
        loi.append(f"không đo được CAPA chưa đóng theo khâu: {type(exc).__name__}: {str(exc)[:160]}")
    ra: List[Dict[str, Any]] = []
    for g in khau:
        e = cong_so.get(g) or {}
        capa = e.get("mo_boi_capa") or ((e.get("ban_nhap") or {}).get("capa") if isinstance(e.get("ban_nhap"), dict)
                                        else None)
        kq = danh_gia(study, g, out_dir, capa_mo=capa, capa_dang_mo_khau=capa_khau, meta=meta, bo_dem=bd)
        kq.update({"trong_so": g in cong_so, "khoa_song": bool(song.get(g)), "mo_boi_capa": capa,
                   "phien_ban": e.get("phien_ban_hien_hanh"), "khoa_luc": e.get("khoa_luc")})
        if capa:
            kq["loai"] = "DANG_MO_CO_KIEM_SOAT"
        elif g not in cong_so and g in tu_choi:
            kq["loai"] = "TU_CHOI_KHOA"  # sổ khoá đã từ chối khoá (bước 2, 03/12/2026): chưa phải khoá — việc hệ
        elif g not in cong_so:
            kq["loai"] = "KHOA_SONG_CHUA_VAO_SO"
        else:
            kq["loai"] = {DAT: "KHOA_DAT", CHUA_DAT: "KHOA_KHONG_DAT", CHUA_DO: "KHOA_CON_CHUA_DO"}[kq["ket"]]
            pl = phan_loai_theo_capa(g, kq["do"], capa_cd, cong_so) if kq["loai"] == "KHOA_KHONG_DAT" else None
            if pl:
                kq["loai"], kq["theo_capa"] = pl["loai"], pl  # `ket`/`do` giữ nguyên — không nới chuẩn
        ra.append(kq)
    dem = {k: sum(1 for x in ra if x["loai"] == k) for k in
           ("KHOA_DAT", "KHOA_KHONG_DAT", "KHOA_CON_CHUA_DO", "DANG_MO_CO_KIEM_SOAT", "KHOA_SONG_CHUA_VAO_SO",
            "TU_CHOI_KHOA", *LOAI_THEO_CAPA)}
    return {"study": study, "luc": Q.bay_gio(), "khau": ra, "dem": dem, "loi": loi}


CON_VIEC_MO = "CON_VIEC_MO"
BIEU_TUONG[CON_VIEC_MO] = "🟡"


def ket_de_tai(kt: Dict[str, Any]) -> str:
    """Kết luận kiểm toán một đề tài: khoá (không mở bởi CAPA) không đạt ⇒ CHUA_DAT; còn ⚪ hoặc lỗi đo ⇒ CHUA_DO; khoá
    hiện có đều đạt nhưng khâu đang mở có kiểm soát (hoặc bị sổ khoá từ chối khoá) chưa đủ chuẩn để khoá ⇒ CON_VIEC_MO;
    còn lại DAT. Khoá chỉ hỏng vì CAPA chưa đóng có liệt kê khâu (`LOAI_THEO_CAPA`, 08/12/2026) là việc CAPA đang quản ⇒
    không tính CHUA_DAT của đề tài, nhưng ô ⚪ của nó VẪN tính CHUA_DO (không giấu phần chưa đo)."""
    theo_capa = [x for x in kt["khau"] if x["loai"] in LOAI_THEO_CAPA]
    khoa = [x for x in kt["khau"] if x["loai"] not in ("DANG_MO_CO_KIEM_SOAT", "TU_CHOI_KHOA", *LOAI_THEO_CAPA)]
    if any(x["ket"] == CHUA_DAT for x in khoa):
        return CHUA_DAT
    if kt["loi"] or any(x["ket"] == CHUA_DO for x in khoa) or any(x.get("chua_do") for x in theo_capa):
        return CHUA_DO
    if any(x["ket"] != DAT for x in kt["khau"]):
        return CON_VIEC_MO
    return DAT


def ghi_kiem_toan(kt: Dict[str, Any], goc: Path = BASE) -> Dict[str, Any]:
    """Lưu báo cáo + MỘT sự kiện GHI_CHU vào vết kiểm toán của đề tài (không đổi sổ khoá, không mở khoá)."""
    import vet_kiem_toan as V  # noqa: PLC0415

    qd = Q.thu_muc_qms(kt["study"], Path(goc))
    qd.mkdir(parents=True, exist_ok=True)
    bao_cao = {"schema": SCHEMA_BAO_CAO, **kt, "ket_luan": ket_de_tai(kt)}
    bao_cao["bam"] = Q.bam({k: v for k, v in bao_cao.items() if k != "bam"})
    Q.ghi_json(qd / TEP_BAO_CAO, bao_cao)
    dem = ", ".join(f"{k} {v}" for k, v in kt["dem"].items() if v)
    ly = f"kiểm toán chuẩn khoá mọi khoá hiện có: {bao_cao['ket_luan']} ({dem or 'không có khoá nào'})"
    ct = {"kiem": "kiem_toan_khoa", "bam_bao_cao": bao_cao["bam"], "ket_luan": bao_cao["ket_luan"],
          "khau": {x["gate"]: {"loai": x["loai"], "ket": x["ket"], "bam": x["bam"]} for x in kt["khau"]}}
    sk = V.ghi_su_kien(qd, "GHI_CHU", "SO_KHOA", dict(TAC_NHAN), ly, ct)
    return {"tep": str(qd / TEP_BAO_CAO), "stt": sk["stt"], "bam": bao_cao["bam"]}


# ───────────────────────────────────────────────────────────────────────────── in
def in_danh_gia(kq: Dict[str, Any]) -> str:
    dong = [f"{BIEU_TUONG[kq['ket']]} chuẩn khoá {kq['study']} {kq['gate']}: {kq['ket']}"
            + (f" (đang mở bởi {kq['capa_mo']})" if kq.get("capa_mo") else "")]
    for t in TRUC:
        x = kq["truc"][t]
        dong.append(f"  {BIEU_TUONG[x['ket']]} {TEN_TRUC[t]}: {x['ket']}")
        dong += [f"      🔴 {v}" for v in x["do"]] + [f"      ⚪ {v}" for v in x["chua_do"]]
    return "\n".join(dong)


_NHAN_LOAI = {"KHOA_DAT": "🟢 khoá đạt chuẩn",
              "KHOA_KHONG_DAT": "🔴 khoá hiện có KHÔNG đạt chuẩn — mở CAPA, sửa tại nguồn",
              "KHOA_CON_CHUA_DO": "⚪ khoá hiện có còn phần chưa đo — hệ đo tiếp (không bao giờ tính xanh)",
              "DANG_MO_CO_KIEM_SOAT": "🟡 đang mở có kiểm soát — các mục dưới phải xong trước khi khoá lại",
              "KHOA_SONG_CHUA_VAO_SO": "🟡 chấm sống đang khoá nhưng chưa vào sổ khoá",
              "TU_CHOI_KHOA": "🟡 sổ khoá TỪ CHỐI khoá vì chuẩn chưa đạt — hệ làm cho đạt mọi chuẩn rồi "
                              "`so_khoa.py chup`",
              "CHO_KHAU_TRUOC_CAPA": "⏳ chờ khâu trước khoá lại trong CAPA đang mở — không mở CAPA mới",
              "PHAI_MO_LAI_THEO_CAPA": "🟡 CAPA đang mở khai khâu này PHẢI MỞ LẠI mà chưa mở — việc hệ theo CAPA đó",
              "CHO_DONG_CAPA": "⏳ đã khoá lại trong CAPA đang mở — chờ đánh giá hiệu lực/đóng CAPA"}


def in_kiem_toan(kt: Dict[str, Any]) -> str:
    dong = [f"{BIEU_TUONG[ket_de_tai(kt)]} KIỂM TOÁN KHOÁ {kt['study']}: {ket_de_tai(kt)}"]
    dong += [f"  ⚪ {x}" for x in kt["loi"]]
    for x in kt["khau"]:
        dong.append(f"  {x['gate']} — {_NHAN_LOAI[x['loai']]} (chuẩn: {x['ket']}"
                    + (f"; phiên bản v{x['phien_ban']}" if x.get("phien_ban") else "") + ")")
        if x.get("theo_capa"):
            dong.append(f"      {_NHAN_LOAI[x['loai']][:1]} {x['theo_capa']['ghi_chu']}")
        dau = "      ↳ lý do (CAPA đang quản) " if x.get("theo_capa") else "      🔴 "
        dong += [f"{dau}{v}" for v in x["do"]] + [f"      ⚪ {v}" for v in x["chua_do"]]
        dong += [f"      · {v}" for t in TRUC for v in x["truc"][t].get("ghi_chu") or [] if v.startswith("chờ")]
    return "\n".join(dong)


def ban_do() -> List[Tuple[str, str]]:
    return sorted(KHAU_CUA_PHAN.items()) + sorted(KHAU_PHEP_DO.items())


def main(argv: Optional[Sequence[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Chuẩn khoá từng khâu + kiểm toán mọi khoá hiện có.")
    sub = ap.add_subparsers(dest="viec", required=True)
    p = sub.add_parser("kiem")
    p.add_argument("--study", required=True)
    p.add_argument("--cong", required=True)
    p.add_argument("--capa-mo")
    p.add_argument("--truoc-ky", action="store_true",
                   help="kiểm gói ký TRƯỚC khi trình: tiêu chí người chờ ký là ghi chú, không phải 🔴 (NTD-00)")
    p.add_argument("--goc", type=Path, default=BASE)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("kiem-toan")
    p.add_argument("--study", action="append", default=[])
    p.add_argument("--tat-ca", action="store_true")
    p.add_argument("--goc", type=Path, default=BASE)
    p.add_argument("--json", action="store_true")
    p.add_argument("--ghi", action="store_true")
    sub.add_parser("ban-do")
    p = sub.add_parser("trich-dan", help="trục trích dẫn của MỌI khâu G0…G10 một lượt (chỉ đọc)")
    p.add_argument("--study", required=True)
    p.add_argument("--goc", type=Path, default=BASE)
    p.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if a.viec == "ban-do":
        for k, g in ban_do():
            print(f"{k:16} → {g}")
        return 0
    if a.viec == "trich-dan":
        if not Q.ma_de_tai_hop_le(a.study):
            print("tham số sai: --study", file=sys.stderr)
            return 3
        kq = trich_dan_moi_khau(Path(a.goc) / "exports" / a.study, a.study)
        print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_trich_dan_moi_khau(kq))
        return ma_thoat(kq["ket"])
    if a.viec == "kiem":
        if not Q.ma_de_tai_hop_le(a.study) or a.cong not in Q.CONG:
            print("tham số sai: --study/--cong", file=sys.stderr)
            return 3
        out_dir = Path(a.goc) / "exports" / a.study
        kq = danh_gia(a.study, a.cong, out_dir, capa_mo=a.capa_mo, truoc_ky=a.truoc_ky)
        print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_danh_gia(kq))
        if not a.json:
            dong = goi_y_khau_khac(trich_dan_moi_khau(out_dir, a.study), a.cong)
            if dong:
                print(dong)
        return ma_thoat(kq["ket"])
    studies = list(a.study)
    if a.tat_ca:
        studies += sorted(p.name for p in (Path(a.goc) / "exports").iterdir()
                          if (p / "qms" / "SO_KHOA.json").is_file() and p.name not in studies)
    if not studies or not all(Q.ma_de_tai_hop_le(s) for s in studies):
        print("tham số sai: cần --study <mã> hoặc --tat-ca", file=sys.stderr)
        return 3
    ds = [kiem_toan_de_tai(s, Path(a.goc)) for s in studies]
    for kt in ds:
        kt["ket_luan"] = ket_de_tai(kt)
    if a.ghi:
        for kt in ds:
            kt["da_ghi"] = ghi_kiem_toan(kt, Path(a.goc))
    if a.json:
        print(json.dumps(ds if len(ds) > 1 else ds[0], ensure_ascii=False, indent=1))
    else:
        print("\n\n".join(in_kiem_toan(kt) for kt in ds))
    kets = [kt["ket_luan"] for kt in ds]
    return 1 if CHUA_DAT in kets or CON_VIEC_MO in kets else 2 if CHUA_DO in kets else 0


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
