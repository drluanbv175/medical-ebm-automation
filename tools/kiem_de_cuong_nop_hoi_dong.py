#!/usr/bin/env python3
"""Kiểm bản ĐỀ CƯƠNG NỘP HỘI ĐỒNG `exports/<mã>/DE_CUONG_NOP_HOI_DONG_<mã>.md` + `.docx` (nhiệm vụ G10-T4, 15/10/2026).

Vì sao có: bác sĩ chê bản lắp máy `DE_CUONG_THONG_NHAT_<mã>` (ký hiệu hệ thống, tên biến, bảng cổng) «khó mà chấp
nhận được» để nộp Hội đồng; đề cương nộp được viết lại bằng văn phong khoa học. Viết tay thì dễ trôi khỏi quyết định đã
chốt hoặc sót ký hiệu nội bộ — công cụ này là lớp kiểm MÁY cho đầu ra đó (chất lượng văn phong, độ đúng nguồn vẫn do
`tham-dinh-dau-ra` + `kiem-chung-trich-dan` chấm chéo).

Luật (mỗi lỗi một dòng; rỗng = đạt):
  K1  có đủ cặp `.md` + `.docx`;
  K2  bản Word sinh từ CHÍNH bản `.md`: mọi đề mục cấp 1 của `.md` có trong chữ hiển thị của `.docx`, cùng tập PMID;
  K3  đủ chương mục của đề cương (đặt vấn đề · mục tiêu · tổng quan · đối tượng và phương pháp · đạo đức · dự kiến kết
      quả · kế hoạch · tài liệu tham khảo · phụ lục bản thông tin/phiếu đồng ý · phụ lục công cụ thu thập); tổng quan
      hệ thống (sr_ma) không có người tham gia nên không đòi phụ lục phiếu đồng ý;
  K4  không ký hiệu nội bộ của hệ thống (cổng G0/G4–G10, «SAP §», «§», nhãn [CẦN…], checkpoint, study_meta, pipeline,
      agent, dry-run, forced-in…); tên biến dạng `ten_bien` chỉ được ở bảng hoặc ở phụ lục;
  K5  cỡ mẫu khớp G3 (`confirmed_n` của G3_checkpoint.json có mặt trong văn bản);
  K6  mọi PMID nằm trong biên nhận rút bài A12 (`A12_RETRACTION_RECEIPT.json`) đã kiểm và sạch;
  K7  không email/số điện thoại (bỏ DOI/URL trước khi dò), không nhãn ô trống [CẦN…] (dòng chấm «………» để PI điền tay
      là hợp lệ).
  K9  biểu bảng đúng chuẩn trong chương «Dự kiến kết quả» (bác sĩ 19/11/2026: «phần trình bày biểu bảng chưa có và
      chưa đúng chuẩn»): tên bảng in đậm ĐẶT TRÊN bảng, tên hình/biểu đồ đặt DƯỚI hình, đánh số liên tục; ghi chú giải
      thích chữ viết tắt; không hàng giữ chỗ; bảng đặc điểm nền không cột p; ước lượng kèm KTC 95%; MỖI mục tiêu có bảng
      hoặc biểu đồ; có hình/biểu đồ và đủ khung bắt buộc của chuẩn báo cáo theo thiết kế (luật ở `khung_bieu_bang.py`;
      dựng/nâng cấp: `khung_bieu_bang.py --study <mã> --thay-chuong|--nang-cap --ghi`).
  K8  không dấu vết soạn thảo/máy (bác sĩ 17/11/2026): «DRAFT», «bản nháp», «do AI/trí tuệ nhân tạo soạn»,
      «máy soạn/máy sinh», «Cần bác sĩ kiểm chứng», «Mức tự động», chú thích HTML, nhãn «(giả lập)»/«GIẢ LẬP»,
      «hồ sơ chưa có». Thêm 18/11/2026: «(… đã chốt)», mã SOP-…, mã thiếu («mã KGHS»), «= 1»/«khác 9» trong văn
      xuôi, nhãn tự đánh giá, nhãn biến lặp, thời điểm huỷ bảng nối mã lệch nhau giữa các mục.
  K10 không số liệu «trôi nổi» (bác sĩ 20/11/2026: «Không có số liệu thực, chứng cứ thực hãy loại bỏ»): trong đặt vấn
      đề / tổng quan / bàn luận, mỗi mệnh đề mang số liệu kiểu kết quả (%, OR/RR/HR/PR, KTC 95%, TB ± ĐLC) phải tự mang
      trích dẫn [n]; tách mệnh đề ở «;» ngoài ngoặc. Nguồn không có trong danh mục ⇒ loại con số.
  K11 chuẩn trình bày tiếng Việt (bác sĩ 20/11/2026: «từng câu, từng chữ… từng bảng từng đồ thị phải đúng chuẩn, đúng
      định dạng»): số thập phân dấu phẩy, nhóm nghìn từ 5 chữ số, ngày dd/mm/yyyy, ngoặc kép “…”, không «vs», không chữ
      IN HOA nhấn mạnh ngoài phụ lục, loại biến không bỏ lửng «Định danh/thứ bậc», tên bảng/hình không hai ngoặc liền;
      bảng chữ viết tắt không hai mục cùng nghĩa, không mục thừa, xếp theo vần tiếng Việt. (Bảng «mỗi mức một dòng»
      ở K9.) Danh mục tài liệu tham khảo, mã, chuỗi tìm kiếm, DOI/URL/PMID được miễn. Số đo huyết áp (bác sĩ
      22/11/2026: «180/110 mmHg là số đo huyết áp phải ghi đúng định dạng» rồi «… tất cả phải đúng chuẩn») ghi
      «≥ 180/110 mmHg»: tâm thu/tâm trương liền dấu «/», một khoảng trắng rồi «mmHg»; MỌI số đo: một khoảng trắng giữa
      số và đơn vị (trừ «%»), ký hiệu đơn vị đúng chữ (mL, mg/dL, mmol/L, kg/m²), dấu so sánh cách số («≥ 18 tuổi»).
  K12 mỗi tài liệu tham khảo đỡ một câu cụ thể (bác sĩ 20/11/2026, phản biện BTM O13): không ngoặc trích gộp từ 6 tài
      liệu trở lên, không mục danh mục nào không được trích; khớp hai chiều (22/11/2026): không số trích nào ngoài
      danh mục, danh mục đánh số liên tục 1…N.
  K13 mục có PMID đúng Vancouver/NLM theo metadata biên nhận A12 (O14): hơn 6 tác giả ⇒ 6 tác giả rồi «et al.»,
      «năm;tập(số):trang», tên tạp chí viết tắt NLM, trang/mã bài khi PubMed có (22/11/2026). Biên nhận cũ chưa có các
      khoá này ⇒ bỏ qua. Mục KHÔNG PMID (22/11/2026, `loi_k13_nlm`): yếu tố bắt buộc NLM Citing Medicine theo LOẠI tài
      liệu — bài tạp chí, sách, chương sách, văn bản quy phạm, luận văn, trang web, bản tiền in.
  K14 (chỉ khi đề cương đã theo khuôn «Hướng dẫn viết đăng ký và báo cáo đề tài KH&CN cấp bệnh viện» — có
      «# CHƯƠNG 1.»; chuyển: `khuon_de_cuong_bvqy175.py`): đủ và đúng thứ tự cấu trúc mục II (danh sách cán bộ · mục lục
      · danh mục chữ viết tắt · danh mục bảng, biểu · đặt vấn đề · Chương 1–3 · tài liệu tham khảo · phụ lục); bìa có
      «ĐỀ CƯƠNG NGHIÊN CỨU», «Phiên bản đề cương: …, ngày …», «Địa danh, năm», bìa phụ có chữ ký Chủ nhiệm đề tài và
      Chủ nhiệm khoa; mục tiêu ở cuối đặt
      vấn đề, đánh số, in nghiêng đậm, tên đề tài trong ngoặc kép in đậm; tài liệu tham khảo xếp tiếng Việt trước rồi
      ngoại ngữ, mỗi nhóm theo ABC (tác giả Việt theo tên, nước ngoài theo họ, cơ quan theo chữ đầu), đánh số liền, ít
      nhất 50% xuất bản trong 10 năm; danh mục bảng, biểu khớp đúng tên bảng/hình có trong thân bài.
      13/12/2026 (`loi_k14_do_dai`): tối đa 2 mục tiêu (mục I.5), đặt vấn đề ≤ 2 trang (II.5), thân đề cương
      (đặt vấn đề → hết Chương 3) ≤ 35 trang, cả quyển ≥ 25 trang (mục II) — trang ƯỚC từ ký tự, chỉ báo khi chắc chắn.
  K15 (21/11/2026): trong đặt vấn đề/tổng quan/bàn luận, mệnh đề mang từ khái quát hay định lượng mơ hồ («phần lớn»,
      «đa số», «thường gặp», «đã được chứng minh»…) phải tự mang trích dẫn — không thì viết bằng số đếm có nguồn.
  Số liệu ↔ toàn văn của đúng tài liệu được dẫn là phép TƯ VẤN riêng: `tools/kiem_so_lieu_toan_van.py --study <mã>`.
  K17 (21/11/2026; mọi đề cương nộp, cả bản nháp cấu trúc cũ): đủ yếu tố từng mục phương pháp/kế hoạch của mọi chuẩn
      áp dụng cho thiết kế — STROBE 2007, RECORD 2015 (dữ liệu thường quy), CROSS 2021 (khảo sát), chuẩn Việt Nam
      (TT43/2024, Luật 91/2025); dòng còn ô trống «………» không tính là có yếu tố. Đo chi tiết:
      `kiem_chuan_de_cuong_theo_muc.py --study <mã> [--chi-tiet]`.
  K19 (22/11/2026; tham-dinh-dau-ra bắt trên C1a): không lời hướng dẫn của khuôn «(… — nếu …)» còn sót; mọi «chương N»
      trỏ tới chương có trong văn bản, khung bảng kết quả trỏ đúng chương «Dự kiến kết quả»; đề cương theo khuôn có khối
      ký thứ ba của bìa phụ đúng đơn vị thật (Viện ⇒ Viện trưởng, Trung tâm ⇒ Giám đốc Trung tâm, trực thuộc bệnh viện ⇒
      không có). Sửa bằng bộ sinh: `khuon_de_cuong_bvqy175.py --study <mã> --ghi` (không sửa tay).
  K20 (22/11/2026; bác sĩ: mỗi tiêu chuẩn trong mỗi phần đề cương đạt 8 nguyên tắc): ma trận phần × 8 nguyên tắc của
      `tam_nguyen_tac_de_cuong.py`. Ô 🔴 do phép đo NGOÀI K1–K19 thì CHẶN (lỗi của chính K1–K19 đã báo tại chỗ, không
      nhân đôi). Ô ⚪ «chưa đo được» chỉ BÁO kèm số lượng (cảnh báo), CHƯA chặn — chặn ⚪ khi phép đo chưa xây là làm đỏ
      giả. Cảnh báo in trục tổng 5 tiêu chí (giá trị · phương pháp · khả thi · đạo đức · kiểm chứng được) đầu tiên.
  K21 (22/11/2026; bác sĩ: «Đề cương phải được đọc từng câu từng chữ trước khi hoàn thành đưa cho tôi»): sổ đọc từng đơn
      vị `so_doc_de_cuong.py`. Đề cương ở trạng thái TRÌNH (có G10_checkpoint.json và G10 chấm sống READY/PASS) mà sổ
      phủ < 100% đơn vị của bản hiện hành (bản ghi mang băm cũ = chưa đọc) hoặc còn đơn vị «sua» chưa xử lý ⇒ CHẶN.
      Chưa tới trạng thái trình ⇒ chỉ báo tỷ lệ phủ (cảnh báo), không chặn.
  K22 (23/11/2026; bác sĩ duyệt đề xuất «bộ quét điền sai kiểu»): chốt chung `quet_dien_sai_kieu.py` — số đứng lẻ
      thành câu (Q1), ô hỏi người/vai trò điền mã số (Q2), số thập phân chưa làm tròn (Q3), dấu chấm thập phân trong câu
      tiếng Việt (Q4 — trừ số hiệu tham chiếu, phiên bản, mã, công thức, PMID/DOI), ký hiệu nội bộ của khuôn (Q5).
      Sửa ở bộ sinh, không sửa tay.

Lệnh:  python3 tools/kiem_de_cuong_nop_hoi_dong.py --study <mã> [--json]
Mã thoát: 0 đạt · 1 có lỗi · 2 thiếu tệp đề cương nộp.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import g10_quality_gate as G10  # noqa: E402
import quet_dien_sai_kieu as QDSK  # noqa: E402  (luật số lớn K11 + ngữ cảnh mã — nguồn chung, 23/11/2026)
import so_mu  # noqa: E402

TEN = "DE_CUONG_NOP_HOI_DONG_{study}"
# (nhãn hiển thị, các từ khoá — một đề mục bất kỳ chứa MỘT từ khoá là đạt; so không phân biệt hoa thường)
CHUONG_BAT_BUOC = (
    ("đặt vấn đề", ("ĐẶT VẤN ĐỀ",)),
    ("mục tiêu nghiên cứu", ("MỤC TIÊU",)),
    ("tổng quan tài liệu", ("TỔNG QUAN",)),
    ("đối tượng và phương pháp", ("ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP",)),
    ("đạo đức nghiên cứu", ("ĐẠO ĐỨC",)),
    ("dự kiến kết quả", ("DỰ KIẾN KẾT QUẢ",)),
    ("kế hoạch thực hiện", ("KẾ HOẠCH THỰC HIỆN", "TIẾN ĐỘ")),
    ("tài liệu tham khảo", ("TÀI LIỆU THAM KHẢO",)),
    ("phụ lục bản thông tin/phiếu đồng ý", ("ĐỒNG Ý THAM GIA", "ĐỒNG THUẬN")),
    ("phụ lục công cụ thu thập", ("PHIẾU KHẢO SÁT", "PHIẾU THU THẬP", "BỘ CÂU HỎI", "BỆNH ÁN NGHIÊN CỨU",
                                  "PHIẾU TRÍCH XUẤT")),
)
# 16/11/2026 (bộ sinh đề cương nộp, giả lập 15 kịch bản): tổng quan hệ thống/phân tích gộp KHÔNG có người tham gia —
# đòi phụ lục phiếu đồng ý là đòi một tài liệu không tồn tại (đề cương sẽ phải bịa ra để qua K3).
KHONG_CAN_DONG_Y = ("sr_ma",)


def _thiet_ke(out_dir: Path) -> str:
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
        return str(((meta.get("gate_params") or {}).get("G1") or {}).get("design") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""
# Ký hiệu nội bộ của hệ thống không được lọt vào văn bản nộp. Không bắt «G1–G3» vì có thể là mã câu hỏi của phiếu.
_KY_HIEU_NOI_BO = (
    (re.compile(r"\bcổng\s+G\d", re.IGNORECASE), "«cổng G…»"),
    (re.compile(r"\bG(?:0|[4-9]|10)\b"), "mã cổng G0/G4–G10"),
    (re.compile(r"\bSAP\b"), "«SAP»"),
    (re.compile(r"§"), "ký hiệu «§»"),
    (re.compile(r"\[CẦN", re.IGNORECASE), "nhãn [CẦN…]"),
    (re.compile(r"\b(?:checkpoint|study_meta|pipeline|StudySpec|dry-run|forced-in|complete-case)\b",
                re.IGNORECASE), "thuật ngữ nội bộ hệ thống"),
    (re.compile(r"\bagent\b", re.IGNORECASE), "«agent»"),
)
# K8 (17/11/2026): văn bản nộp đọc như văn bản do nhóm nghiên cứu viết — không còn dấu vết khuôn/máy/bản nháp.
_DAU_VET_MAY = (
    (re.compile(r"\bDRAFT\b"), "«DRAFT»"),
    (re.compile(r"bản\s+nháp", re.IGNORECASE), "«bản nháp»"),
    (re.compile(r"(?:do|bằng|với hỗ trợ của)\s+(?:AI|trí tuệ nhân tạo)\b|\bAI\s+hỗ trợ soạn", re.IGNORECASE),
     "«AI soạn»"),
    (re.compile(r"máy\s+(?:soạn|sinh|tự điền)|tự động sinh", re.IGNORECASE), "«máy soạn/sinh»"),
    (re.compile(r"cần bác sĩ kiểm chứng|mức tự động", re.IGNORECASE), "lời dặn của hệ"),
    (re.compile(r"<!--"), "chú thích HTML"),
    (re.compile(r"GIẢ LẬP|\(giả lập\)|hồ sơ chưa có"), "nhãn giả lập/ô chưa điền"),
    # 17/11/2026 — 11 dấu vết K1–K8 bỏ sót, lộ khi phản biện máy (Claude API) đọc đề cương BTM thật; mã hoá thành luật
    # tất định để lần sau bắt được không cần API.
    # «MAU_TRICH_SO_LIEU.csv» là tệp mẫu gửi kèm thư, không phải mã nội bộ
    (re.compile(r"(?<![\w/.-])(?!MAU_)[A-Z][A-Z0-9]*_[A-Z0-9][A-Z0-9_]*\b"), "mã tệp nội bộ (vd G0_KHOANG_TRONG)"),
    (re.compile(r"(?<![\w/.@-])[A-Za-zÀ-ỹ]{2,}\.[a-z_]{4,}\b(?![.\w])"),
     "khoá máy dính dấu chấm (vd «như.intervention»)"),
    (re.compile(r"\bgate_params\b"), "khoá gate_params"),
    (re.compile(r"\(\s*(?:quyết|chốt|duyệt)\s*\)"), "dấu quyết định «(quyết)»"),
    # «Phiếu đề xuất nhiệm vụ», «Phiếu đề xuất được trình bày không quá 04 trang»: chữ của mẫu DTCS-XDNV.01 (27/12/2026)
    (re.compile(r"phiếu đề xuất(?! (?:nhiệm vụ|được trình bày))|công cụ phân tích của hệ thống", re.IGNORECASE),
     "trỏ tài liệu/công cụ nội bộ"),
    (re.compile(r"\b(?:PI|chủ nhiệm)(?:\s+đề tài)?\s+(?:chọn|chốt|duyệt|quyết)\b[^.;()|]{0,40}\d{1,2}/\d{1,2}/\d{4}"),
     "lời ghi nguồn gốc quyết định kèm ngày"),
    (re.compile(r"\bở\s+A\d{1,2}b?\b"), "mã tài liệu nội bộ «ở A…»"),
    # trừ «theo yêu cầu của (thay cho) người tài trợ» của Mẫu 7 quy trình đầy đủ
    (re.compile(r"(?<!\(thay )\b(?:với|cho|của)\s*[;,)]"), "câu cụt sau giới từ («với;»)"),
    (re.compile(r"(?<![.…])\.\.(?![.…])"), "dấu chấm đôi"),
    # 17/11/2026 vòng đọc 1 trên 16 đề cương giả lập
    (re.compile(r"(?<!\w)(tỷ lệ|nhóm|bệnh nhân|người bệnh|kết cục) \1(?!\w)"), "lặp chữ («tỷ lệ tỷ lệ»)"),
    (re.compile(r"\b(?:EXPEDITED|EXEMPT|FULL BOARD)\b"), "tên hình thức xét duyệt tiếng Anh"),
    (re.compile(r"ghi rõ chính sách|\w…\*\*"), "ghi chú cho người soạn / tiêu đề bị cắt"),
    (re.compile(r"\|\s*(?:yeu to|ket cuc(?: chinh| phu)?|hiep bien|mo ta|phoi nhiem|dieu chinh|nhieu)\s*\|"),
     "mã vai trò không dấu trong bảng"),
    # 18/11/2026 — phản biện máy lượt 2 trên đề cương BTM thật (bác sĩ duyệt nhãn «máy đúng»): 7 dấu vết K1–K8 bỏ sót.
    (re.compile(r"\([^()]{0,24}\bđã\s+(?:chốt|duyệt)\s*\)"), "ghi chú «(… đã chốt)»"),
    (re.compile(r"\bSOP-[A-Z]{1,5}-\d{1,3}\b"), "mã quy trình nội bộ «SOP-…»"),
    (re.compile(r"\bmã\s+(?!ICD|ATC)[A-Z]{3,5}\b(?![-\d])"), "mã thiếu/mã nội bộ («mã KGHS»)"),
    # 06/12/2026 (trọn vòng thuan_tap_canh_tranh): giả thuyết H0 «(SHR = 1)» là ký hiệu thống kê hợp lệ, không phải mã
    # biến — trừ đúng các tỷ số hiệu ứng ≥ 3 chữ (HR/OR/RR 2 chữ vốn không khớp); «ACEi/ARB = 1» vẫn bị bắt. Neo đầu từ
    # để phép miễn xét TRỌN từ: không có neo, một từ được miễn (vd «csHR») vẫn bị khớp lại từ phần đuôi của nó nếu đuôi
    # đó không có trong danh sách. Hiện mọi đuôi ≥ 3 chữ của từ được miễn đều cũng được miễn nên neo chưa đổi kết quả.
    (re.compile(r"(?<![A-Za-zÀ-ỹ])(?!(?:SHR|sHR|csHR|IRR|aIRR|aHR|aOR|aRR|aPR)\s)[A-Za-zÀ-ỹ]{3,}\s=\s[0-29]\b"
                r"(?![.,]?\d)|\bkhác\s+9\b"), "mã biến trong văn xuôi («= 1», «khác 9»)"),
    (re.compile(r"\b(?:Mức tính mới|Phạm vi tra)\s*:"), "nhãn tự đánh giá nội bộ («Mức tính mới:»)"),
    (re.compile(r";\s*biến\s+[a-z]+[A-Z0-9]"), "nhãn biến lặp trong ngoặc («; biến hbA1c 3 mức»)"),
    # 18/11/2026 — đề cương BTM ghi «Đn1…Đn9» trong khi kế hoạch phân tích ghi «ĐN1…ĐN9» (bộ sinh hạ chữ nhấn mạnh).
    (re.compile(r"(?<!\w)(?:Đn|đn)\d{1,2}\b"), "mã phân tích độ nhạy bị hạ chữ («Đn2» thay «ĐN2»)"),
    # 18/11/2026 — phản biện máy lượt 3 trên BTM: chú thích tiếng Anh kiểu máy và ngày quyết định trong ngoặc.
    (re.compile(r"\(=\s*[A-Za-z][a-z]+\)"), "chú thích tiếng Anh kiểu máy («(= descriptive)»)"),
    (re.compile(r"\(quyết định\s+(?:ngày\s+)?\d{1,2}/\d{1,2}/\d{4}\)"),
     "ghi ngày quyết định nội bộ «(quyết định 28/10/2026)»"),
)
# 18/11/2026: cùng một bảng nối mã mà hai chỗ hứa hai thời điểm huỷ khác nhau (BTM: «khoá dữ liệu» ở mục đạo đức và quản
# lý dữ liệu, «kết thúc nghiên cứu» ở cam kết bảo mật) — Hội đồng đọc thấy ngay, K1–K8 không so.
_HUY_NOI_MA = {
    "khoá dữ liệu": re.compile(r"huỷ\s+sau\s+khi\s+khoá\s+dữ\s+liệu", re.IGNORECASE),
    "kết thúc nghiên cứu": re.compile(r"huỷ\s+sau\s+khi\s+kết\s+thúc\s+nghiên\s+cứu", re.IGNORECASE),
}
#: đoạn khai báo dùng trí tuệ nhân tạo mà ICMJE bắt buộc phải có: nói «bằng trí tuệ nhân tạo» ở đó là đúng, không phải
#: dấu vết soạn thảo
_KHAI_BAO_AI_RE = re.compile(r"\W*(?:Khai báo|Tuyên bố|Công bố)[^.:\n]{0,50}(?:trí tuệ nhân tạo|\bAI\b)")
_TEN_BIEN_RE = re.compile(r"(?<![\w./-])[a-z][a-z0-9]*_[a-z0-9_]+\b")
_DE_MUC_RE = re.compile(r"^(#{1,4})\s+(.*\S)\s*$", re.MULTILINE)


def _doc(p: Path) -> Optional[str]:
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _chu_docx(p: Path) -> Optional[str]:
    try:
        with zipfile.ZipFile(p) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", errors="strict")
            return G10._docx_visible_text(archive, xml)
    except (OSError, KeyError, UnicodeDecodeError, zipfile.BadZipFile):
        return None


def _chuan(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", s)).strip().upper()


def _pmid(text: str) -> set:
    return set(re.findall(r"PMID:?\s*(\d{5,9})", text))


def _dinh_dang_n(n: int) -> tuple:
    return (str(n), f"{n:,}".replace(",", "."), f"{n:,}")


def loi_k8(md: str) -> List[str]:
    """K8 — dấu vết soạn thảo/máy theo từng dòng (mỗi dòng báo mẫu đầu tiên khớp) + thời điểm huỷ bảng nối mã lệch."""
    loi: List[str] = []
    for so, dong in enumerate(md.splitlines(), 1):
        khai_bao_ai = _KHAI_BAO_AI_RE.match(dong)
        for bt, nhan in _DAU_VET_MAY:
            if bt.search(dong) and not (khai_bao_ai and nhan == "«AI soạn»"):
                loi.append(f"K8 dòng {so}: dấu vết soạn thảo/máy ({nhan})")
                break
    thoi_diem = [ten for ten, bt in _HUY_NOI_MA.items() if bt.search(md)]
    if len(thoi_diem) > 1:
        loi.append(f"K8 thời điểm huỷ bảng nối mã khác nhau giữa các mục ({' / '.join(thoi_diem)}) — thống nhất theo "
                   "quy trình dữ liệu đã chốt")
    return loi


# K10 (bác sĩ 20/11/2026: «Không có số liệu thực, chứng cứ thực hãy loại bỏ trong hệ thống nghiên cứu y khoa»).
# Phản biện máy đề cương BTM bắt «(15,32% đến 31,1%)» trong tổng quan: hai nghiên cứu trong nước có thật nhưng KHÔNG nằm
# trong danh mục tài liệu tham khảo của đề cương, câu chỉ mang [11] ở MỆNH ĐỀ SAU dấu «;» nên người đọc tưởng có
# nguồn.
# 10/12/2026 (YC-06, trọn vòng tổng quan ô): «TỔNG QUAN» chỉ khi đề mục BẮT ĐẦU bằng nó (chương «3. TỔNG QUAN TÀI
# LIỆU», mục «1.2. Tổng quan về…») — đề mục kết quả «5.2. Kết quả theo mục tiêu 1: Tổng hợp các tổng quan hệ
# thống…» từng bị coi là phần tổng quan tài liệu nên ghi chú bảng GRADE «cao, trung bình, thấp, rất thấp» bị K15 báo
# thiếu nguồn
_PHAN_CHUNG_CU_RE = re.compile(
    r"ĐẶT VẤN ĐỀ|BÀN LUẬN|^\**(?:CHƯƠNG\s+[\dIVX]+\.?\s*[:.\-–]?\s*)?(?:[\dIVX]+(?:\.\d+)*\.?\s+)?TỔNG QUAN", re.I)
_SO_KET_QUA_RE = re.compile(
    r"\d+(?:[.,]\d+)?\s?%"                                      # tỷ lệ
    r"|\b(?:a?OR|AOR|aPR|PR|RR|HR|IRR)\s*[=:]?\s*\d"           # thước đo hiệu ứng
    r"|\bKTC\s*95|\b95\s*%\s*CI"                                # khoảng tin cậy
    r"|\d\s*±\s*\d")                                            # trung bình ± độ lệch chuẩn
# 22/11/2026 (đo thật, Hội đồng Khoa học máy QC-HDKH-2.0 trên C1a): «diễn giải tỷ số chênh theo độ lớn và khoảng tin cậy
# 95%» trong «Dự kiến bàn luận» bị K10 coi là số liệu không nguồn ⇒ bản bổ sung bàn luận mục tiêu 2 bị loại hai lần. Mức
# tin cậy/mức ý nghĩa là QUY ƯỚC PHƯƠNG PHÁP, không phải kết quả nghiên cứu. Chỉ bỏ cụm quy ước khi KHÔNG có cận số theo
# sau — «KTC 95%: 0,28–0,98», «khoảng tin cậy 95% (1,1–2,3)» vẫn là kết quả và vẫn phải có nguồn.
# 07/12/2026 (trọn vòng đồng thuận hai phương pháp đo, lượt 4): «giới hạn đồng thuận 95%» của mục tiêu và bàn luận là
# MỨC γ của giới hạn Bland–Altman — cùng loại quy ước với «khoảng tin cậy 95%»; có cận số theo sau («giới hạn đồng thuận
# 95%: −6,4 đến 8,4») vẫn là kết quả và vẫn phải có nguồn.
_QUY_UOC_MUC_RE = re.compile(
    r"(?:khoảng tin cậy|KTC|độ tin cậy|mức tin cậy|mức ý nghĩa|giới hạn đồng thuận)\s*(?:là\s*)?\d+(?:[.,]\d+)?\s?%"
    r"(?!\s*[:=]?\s*\(?\s*[−-]?\d)"
    r"|\b\d+(?:[.,]\d+)?\s?%\s*(?:CI|limits? of agreement)\b(?!\s*[:=]?\s*\(?\s*[−-]?\d)", re.I)
_TRICH_DAN_RE = re.compile(r"\[\d+(?:\s*[–,-]\s*\d+)*\]")
_TRICH_BAI_BAO_RE = re.compile(_TRICH_DAN_RE.pattern + r"|\bPMID:?\s*\d{6,9}")
_HET_CAU_RE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ỹ\[(«])")


def _menh_de(cau: str) -> List[str]:
    """Tách câu thành mệnh đề ở «;» nằm NGOÀI ngoặc — «(aOR 0,53; KTC 95%: 0,28–0,98)» là một khối, không phải hai."""
    ra, sau, tang = [], [], 0
    for ky in cau:
        tang += (ky in "([") - (ky in ")]")
        if ky == ";" and tang <= 0:
            ra.append("".join(sau))
            sau = []
        else:
            sau.append(ky)
    ra.append("".join(sau))
    return [x.strip() for x in ra if x.strip()]


# 26/12/2026: chạy trên 59 bài báo thử đã có kết quả thì K10 đòi trích dẫn cho số liệu của CHÍNH bài ở Bàn luận (57 bài)
# và khuyên «loại con số», còn phần mở đầu của bài báo mang tên «GIỚI THIỆU» nên chưa từng được xét. Bài đã có kết quả
# (`bai_bao=True`): phần mở đầu xét như đề cương; Bàn luận và Phương pháp chỉ xét mệnh đề dẫn tài liệu khác, và nhận số
# tham khảo ở câu liền trước hoặc liền sau («Zhou 2016 báo RR 1,33 [1]. Phân tích gộp đó có không đồng nhất đáng kể …»).
_PHAN_MO_DAU_BAI_RE = re.compile(
    r"^\W*(?:[\dIVX]+\.?\s+)?(?:ĐẶT VẤN ĐỀ|GIỚI THIỆU|MỞ ĐẦU|INTRODUCTION|BACKGROUND)\W*$", re.I)
_PHAN_BAN_LUAN_BAI_RE = re.compile(r"BÀN LUẬN|DISCUSSION|(?<![\wÀ-ỹ])(?:PHƯƠNG PHÁP|METHODS?)(?![\wÀ-ỹ])", re.I)
#: mệnh đề nói về tài liệu khác: y văn, hướng dẫn, nghiên cứu của người khác, «Zhou 2016», «và cộng sự». «Các thử
#: nghiệm», «các tổng quan» trần là nguồn đưa vào của chính bài tổng quan nên phải có chữ «trước», «khác»…
_DAN_TAI_LIEU_RE = re.compile(
    r"(?<![\wÀ-ỹ])(?:y văn|và cộng sự|và cs|nghiên cứu (?:của|trước|khác|quốc tế|trong nước)|"
    r"(?:các|nhiều|một số|những|hầu hết|phần lớn|đa số) (?:nghiên cứu|tác giả|bằng chứng)|"
    r"(?:thử nghiệm|phân tích gộp|tổng quan) (?:trước|khác|quốc tế|gần đây|đã công bố)|"
    r"(?:hướng dẫn|khuyến cáo) (?:của|hiện hành|quốc tế|trong nước))(?![\wÀ-ỹ])"
    r"|\bet al\b|(?-i:\b[A-ZĐ][\wÀ-ỹ-]+ \(?(?:19|20)\d{2}\b)", re.I)
#: mệnh đề ở phần mở đầu bài báo nêu mục tiêu, giả thuyết hay ngưỡng định trước của chính nghiên cứu
_LOI_CUA_BAI_RE = re.compile(
    r"(?<![\wÀ-ỹ])(?:chúng tôi|nghiên cứu này|tổng quan này|mục tiêu|giả thuyết)(?![\wÀ-ỹ])", re.I)


def _menh_de_chua_co_nguon(md: str, bai_bao: bool,
                           bo_dong: Tuple[str, ...] = ()) -> Iterator[Tuple[int, str, bool, bool]]:
    """(dòng, mệnh đề không mang trích dẫn, vùng chặt, câu bên cạnh có trích dẫn) ở phần dẫn chứng cứ của đề cương hoặc
    bài báo. Vùng chặt: mỗi mệnh đề phải tự mang trích dẫn. Bài báo: «(PMID …)» chưa đổi thành số cũng là nguồn."""
    trich = _TRICH_BAI_BAO_RE if bai_bao else _TRICH_DAN_RE
    cap: Dict[int, int] = {}
    for so, dong in enumerate(md.splitlines(), 1):
        m = _DE_MUC_RE.match(dong)
        if m:
            k, ten = len(m.group(1)), m.group(2)
            cap = {c: v for c, v in cap.items() if c < k}
            if bai_bao:
                cap[k] = 2 if _PHAN_MO_DAU_BAI_RE.search(ten) else 1 if _PHAN_BAN_LUAN_BAI_RE.search(ten) else 0
                continue
            # khuôn hướng dẫn chung: «CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN» — chỉ phần «Dự kiến bàn luận» là bàn
            # luận; phần dự kiến kết quả (khung bảng, câu mô tả chỉ số) không phải câu dẫn chứng cứ
            cap[k] = 2 * (bool(_PHAN_CHUNG_CU_RE.search(ten)) and not (
                k == 1 and "DỰ KIẾN KẾT QUẢ" in ten.upper()))
            continue
        s, vung = dong.strip(), max(cap.values(), default=0)
        if not vung or not s or s.startswith(("|", "!", "```", ">", "<!--") + bo_dong):
            continue
        cac_cau = _HET_CAU_RE.split(s)
        for i, cau in enumerate(cac_cau):
            ke = vung == 1 and any(trich.search(x) for x in cac_cau[max(0, i - 1):i + 2])
            cua_bai = bai_bao and bool(_LOI_CUA_BAI_RE.search(cau))
            for md_ in _menh_de(cau):
                if not trich.search(md_):
                    yield so, md_, vung == 2 and not cua_bai, ke


def loi_k10(md: str, bai_bao: bool = False) -> List[str]:
    """K10 — trong đặt vấn đề / tổng quan / bàn luận, MỖI mệnh đề mang số liệu kiểu kết quả nghiên cứu phải tự
    mang trích dẫn [n]. Không có nguồn trong danh mục ⇒ loại con số (hoặc đưa nguồn thật vào danh mục) — không giữ
    số «trôi nổi». `bai_bao`: bài đã có kết quả — số liệu của chính bài ở Bàn luận không cần trích dẫn."""
    loi: List[str] = []
    for so, md_, chat, ke in _menh_de_chua_co_nguon(md, bai_bao):
        if not chat and (ke or not _DAN_TAI_LIEU_RE.search(md_)):
            continue
        if _SO_KET_QUA_RE.search(_QUY_UOC_MUC_RE.sub(" ", md_)):
            loi.append(f"K10 dòng {so}: số liệu không có trích dẫn trong cùng mệnh đề — «{md_[:90]}» "
                       "(không có nguồn thật trong danh mục ⇒ loại con số)")
    return loi


# K15 (bác sĩ 21/11/2026: «các lớp kiểm phải nghiêm ngặt từng câu từng chữ … tất cả đều phải dựa trên chứng cứ có độ
# tin cậy cao không được trình bày chung chung, sơ xài»). Hai đề cương thật có những mệnh đề mang «phần lớn», «mức
# thường gặp», «gần như toàn bộ», «đã được chứng minh» mà chưa tự mang [n] — khái quát/định lượng
# mơ hồ không nguồn mà K10 (chỉ bắt CON SỐ) bỏ lọt. Mỗi mệnh đề mang từ định lượng/khái quát mơ hồ phải tự mang
# trích dẫn — hoặc viết lại bằng số đếm/ví dụ cụ thể có nguồn.
_MO_HO_RE = re.compile(
    r"(?<![\wÀ-ỹ])(nhiều nghiên cứu|nhiều tác giả|nhiều bằng chứng|các nghiên cứu (?:cho thấy|đều)|y văn (?:cho thấy|"
    r"ghi nhận)|phần lớn|đa số|hầu hết|gần như toàn bộ|một số nghiên cứu|thường gặp|khá cao|rất cao|rất thấp|đáng kể|"
    r"ngày càng|đã được chứng minh|nhiều người|nhiều bệnh nhân|thường (?:được|liên quan|do|xảy ra|kéo dài)|"
    # 22/11/2026: «đã được nghiên cứu nhiều» ở mục khoảng trống của cả hai đề cương thật lọt K15
    r"(?:được )?nghiên cứu nhiều(?! (?:cơ sở|trung tâm|nơi|bệnh viện|quốc gia))|"
    r"(?:được )?(?:sử dụng|dùng|áp dụng) rộng rãi)"
    r"(?![\wÀ-ỹ])", re.I)
# 26/12/2026 (đọc 59 bài thử như phản biện): «Một giả thuyết được nêu trong y văn là …», «… theo hướng dẫn hiện hành»
# không có số tham khảo ở 26 bài mà không chốt nào bắt. Người đọc không biết y văn nào, hướng dẫn nào.
_DAN_KHONG_TEN_RE = re.compile(
    r"(?<![\wÀ-ỹ])((?:nêu|báo cáo|báo|ghi nhận|mô tả|công bố|đề cập|chứng minh|rõ nhất) (?:trong|ở) y văn|"
    r"y văn (?:báo|nêu|gợi ý|ủng hộ|chứng minh)|"
    r"(?:theo|như|phù hợp với) (?:các )?(?:hướng dẫn|khuyến cáo)(?: (?:quốc tế|lâm sàng|trong nước|điều trị|thực hành))"
    r"{0,2} (?:hiện hành|hiện nay|mới nhất))(?![\wÀ-ỹ])", re.I)
_CHU_THICH_BB = ("**Bảng", "**Hình", "**Biểu đồ", "**Sơ đồ")


def loi_k15(md: str, bai_bao: bool = False) -> List[str]:
    """K15 — trong đặt vấn đề / tổng quan / bàn luận, MỖI mệnh đề mang từ khái quát hoặc định lượng mơ hồ («phần lớn»,
    «đa số», «thường gặp», «đã được chứng minh»…) hoặc dẫn y văn, hướng dẫn mà không nêu tài liệu nào phải tự mang trích
    dẫn [n]; không có nguồn ⇒ viết lại bằng số đếm hay ví dụ cụ thể có nguồn. Tên bảng/hình không xét. Cùng vùng và cùng
    cách tách mệnh đề với K10 (`bai_bao` như K10: «phần lớn» nói về số liệu của chính bài thì không xét)."""
    loi: List[str] = []
    for so, md_, chat, ke in _menh_de_chua_co_nguon(md, bai_bao, _CHU_THICH_BB):
        khong_ten = _DAN_KHONG_TEN_RE.search(md_)
        mm = khong_ten or _MO_HO_RE.search(md_)
        if not chat and (ke or not (khong_ten or _DAN_TAI_LIEU_RE.search(md_))):
            continue
        if mm:
            loi.append(f"K15 dòng {so}: «{mm.group(0)}» không có trích dẫn trong cùng mệnh đề — «{md_[:90]}» "
                       "(viết lại bằng số đếm/ví dụ cụ thể có nguồn, hoặc gắn nguồn [n] ngay tại mệnh đề)")
    return loi


# K16 (21/11/2026): bài báo giao thức C1a (bản cũ) khẳng định đã rà «Google Scholar … thư viện luận văn … kỷ yếu» trong
# khi nhật ký PRISMA-S của chính đề tài ghi các nguồn đó «KHÔNG tra» — khẳng định một lượt tìm chưa làm là lỗi liêm
# chính mà không chốt nào bắt. Nguồn khó kiểm được nêu như ĐÃ tra (mệnh đề không có «chưa/không») phải có trong phần
# ĐÃ tra của `G0_TIM_BO_SUNG_PRISMA_S_<mã>.md`; không có nhật ký ⇒ không kết luận (không phải «đạt»).
_NGUON_KHO_KIEM = ("Google Scholar", "luận văn", "luận án", "kỷ yếu", "Scopus", "Web of Science", "ProQuest", "Embase")
_PHU_DINH_RE = re.compile(r"(?<![\wÀ-ỹ])(?:chưa|không)(?![\wÀ-ỹ])", re.I)
_DONG_TU_TRA_RE = re.compile(r"(?<![\wÀ-ỹ])(?:tra|tìm|rà|tham khảo|truy vấn|search)", re.I)


def nhat_ky_prisma_s(out_dir: Path) -> Optional[Tuple[str, str]]:
    """(phần ĐÃ tra, phần KHÔNG tra) của nhật ký PRISMA-S đề tài; không có tệp ⇒ None."""
    ds = sorted(Path(out_dir).glob("G0_TIM_BO_SUNG_PRISMA_S_*.md"))
    if not ds:
        return None
    van = ds[0].read_text(encoding="utf-8")
    m = re.search(r"^#{1,3}[^\n]*KHÔNG tra[^\n]*\n(.*?)(?=^#{1,3} |\Z)", van, re.M | re.S)
    khong = m.group(1) if m else ""
    con = van.replace(m.group(0), "") if m else van
    # dòng nhắc nguồn kèm «chưa/không» (vd «y văn không có DOI (luận văn, kỷ yếu) chưa tra») KHÔNG là bằng chứng đã tra
    da_tra = "\n".join(x for x in con.splitlines() if not _PHU_DINH_RE.search(x))
    return da_tra, khong


def loi_k16(out_dir: Path, md: str) -> List[str]:
    """K16 — câu nêu ĐÃ tra một nguồn khó kiểm phải khớp nhật ký PRISMA-S (nguồn có trong phần đã tra)."""
    nk = nhat_ky_prisma_s(out_dir)
    if nk is None:
        return []
    da_tra, _khong = nk
    loi: List[str] = []
    for so, dong in enumerate(md.splitlines(), 1):
        s = dong.strip()
        if not s or s.startswith(("#", "|", "<!--")):
            continue
        for cau in _HET_CAU_RE.split(s):
            for md_ in _menh_de(cau):
                if _PHU_DINH_RE.search(md_) or not _DONG_TU_TRA_RE.search(md_):
                    continue
                for ng in _NGUON_KHO_KIEM:
                    if ng.lower() in md_.lower() and ng.lower() not in da_tra.lower():
                        loi.append(f"K16 dòng {so}: nêu đã tra «{ng}» nhưng nhật ký PRISMA-S của đề tài không ghi lượt "
                                   f"tra nguồn này — «{md_[:90]}» (sửa câu cho khớp nhật ký, hoặc tra thật rồi ghi "
                                   "nhật ký)")
    return loi


# K11 (bác sĩ 20/11/2026: «từng câu, từng chữ, ngữ nghĩa phải chuẩn, từng bảng từng đồ thị phải đúng chuẩn, đúng định
# dạng»). Soát tay đề cương BTM/C1a gặp lặp lại: số kiểu máy (0.1; 100000; 2026-01-01), ngoặc kép thẳng/«», hai mục
# viết tắt cùng nghĩa (SD và ĐLC), mục viết tắt không dùng, bảng viết tắt không theo vần, loại biến «Định danh/thứ bậc»,
# tên bảng hai ngoặc liền «(…) (Mục tiêu 3)», «vs», chữ IN HOA nhấn mạnh trong câu («ước lượng CAO»).
_SO_THAP_PHAN_MAY_RE = re.compile(r"(?<![\w.,])0\.\d+(?![\d.])")
_SO_LON_MAY_RE = QDSK.SO_LON_RE
# «PI:PI-VIDU-01:2026-01-15:0123456789ab» là mã xác nhận của chủ nhiệm: ngày kẹp giữa hai dấu «:» không đổi, cùng cửa
# ra (`_NGAY_ISO_CUA_RA`)
_NGAY_ISO_RE = re.compile(r"(?<![\w-])(?:19|20)\d{2}-[01]\d-[0-3]\d(?![\w-]|:\w)")
_NGOAC_KEP_RE = re.compile(r"[«»]|\"[^\"\n]{1,200}\"")
_NGU_CANH_MA_RE = QDSK.NGU_CANH_MA_RE
_VS_RE = re.compile(r"(?<![\wÀ-ỹ])vs\.?(?![\wÀ-ỹ])")
_IN_HOA_NHAN_RE = re.compile(r"(?<![\wÀ-ỹ])(?:CAO|THẤP|KHÔNG|CHỈ|MỌI|PHẢI|LUÔN|TĂNG|GIẢM|ĐÚNG|SAI)(?![\wÀ-ỹ])")
_TIM_KIEM_RE = re.compile(r"\[(?:Mesh|tiab|pt|ti|tw|majr|dp)\]", re.I)
_TEN_BB_HAI_NGOAC_RE = re.compile(r"^\*\*(?:Bảng|Hình|Biểu đồ) [0-9A-Z]+\.\d+\..*\)\s*\(")
# Số đo huyết áp (bác sĩ 22/11/2026): cặp tâm thu/tâm trương — chỉ xét khi giá trị hợp lý (tâm thu 60–300 > tâm trương
# 30–200: loại ngày «17/11», tỷ số đếm «57/118») VÀ có ngữ cảnh huyết áp (đơn vị mmHg, «huyết áp», «HA», «tâm thu/
# tâm trương» trong khoảng 80 ký tự trước) — câu «Thêm huyết áp đo được từ 140/90 ở 2 lượt khám» của bảng biến BTM
# thiếu đơn vị mà không chốt nào bắt.
_HUYET_AP_RE = re.compile(r"(?P<dau>[<>≤≥]\s*)?(?<![\d/.,])(?P<tt>\d{2,3})(?P<g1>\s*)/(?P<g2>\s*)(?P<ttr>\d{2,3})"
                          r"(?![\d/.,])(?P<dv>\s*mm\s?Hg)?")
_NGU_CANH_HUYET_AP_RE = re.compile(r"(?i:huyết áp|tâm thu|tâm trương)|\bHA\b|mm\s?Hg")
_TY_SO_DEM_SAU_RE = re.compile(r"\s*(?:\(|người|ca\b|trường hợp|bệnh nhân)")
# Đơn vị dùng chung cho hai cặp nối nhau («140/90 hoặc 130/80 mmHg», tiêu đề «140/90 or 130/80 mmHg») — hợp lệ.
_DON_VI_CHUNG_SAU_RE = re.compile(r"\s*(?:hoặc|or|và|and|đến|to|–|-|,)\s*[<>≤≥]?\s*\d{2,3}\s*/\s*\d{2,3}\s*mm\s?Hg")


def loi_huyet_ap(s: str) -> Optional[str]:
    """Lỗi định dạng số đo huyết áp ĐẦU TIÊN trong một dòng (None = không có số đo huyết áp hoặc đã đúng).

    Đúng: «≥ 180/110 mmHg», «< 140/90 mmHg», «120/80 mmHg». Sai: thiếu đơn vị («từ 140/90 ở 2 lượt khám»), dính đơn vị
    («140/90mmHg»), khoảng trắng quanh «/» («140 / 90»), dấu so sánh dính số («≥180/110»)."""
    for m in _HUYET_AP_RE.finditer(s):
        tt, ttr = int(m["tt"]), int(m["ttr"])
        if not (60 <= tt <= 300 and 30 <= ttr <= 200 and tt > ttr):
            continue
        if not m["dv"] and _TY_SO_DEM_SAU_RE.match(s[m.end():]):
            continue  # tỷ số đếm «120/100 (…)», «120/100 người»
        if not (m["dv"] or _NGU_CANH_HUYET_AP_RE.search(s[max(0, m.start() - 80):m.end() + 20])):
            continue
        sai = []
        if m["g1"] or m["g2"]:
            sai.append("không để khoảng trắng quanh «/»")
        if not m["dv"]:
            if not _DON_VI_CHUNG_SAU_RE.match(s[m.end():]):
                sai.append("thiếu đơn vị mmHg")
        elif m["dv"] != " mmHg":
            sai.append("ghi « mmHg» (một khoảng trắng trước đơn vị)")
        if m["dau"] and not m["dau"].endswith((" ", "\u00a0")):
            sai.append("dấu so sánh cách số")
        if sai:
            return f"số đo huyết áp «{m.group(0).strip()}» — {', '.join(sai)} (vd «≥ 180/110 mmHg»)"
    return None


# Trình bày số đo (bác sĩ 22/11/2026: «không chỉ ghi định dạng huyết áp đúng mà tất cả phải đúng chuẩn»):
#  · giữa số và ký hiệu đơn vị có một khoảng trắng — «100 mg», «37,5 °C» (SI Brochure, BIPM 2019, §5.4.3); riêng «%»
#    viết liền như văn bản y khoa tiếng Việt và toàn bộ đầu ra G6/G7 hiện có («48,3%»);
#  · ký hiệu đơn vị đúng chữ hoa/thường — mmHg, mL, mg/dL, mmol/L, g/dL, kg/m² (không «ml», «mg/dl», «mm Hg», «kg/m2»);
#  · dấu so sánh cách số — «≥ 18 tuổi», «p < 0,001» (cách các văn bản nộp thật đang viết: «HbA1c < 7%», «ρ > 0,50»).
_DON_VI_SI = (r"mmHg|mg/dL|g/dL|g/L|mmol/L|µmol/L|μmol/L|mEq/L|mL|mg|kg|mmol|µmol|μmol|mcg|µg|μg|IU|cm|mm|°C|kPa|"
              r"lần/phút|nhịp/phút")
_SO_DINH_DON_VI_RE = re.compile(rf"(?<![\w.,/-])\d+(?:[.,]\d+)?(?:{_DON_VI_SI})(?!\w)")
_DON_VI_SAI_CHU_RE = re.compile(r"(?<![\w])(?:mm ?hg|mm Hg|MMHG|mg/dl|mmol/l|g/dl|ml(?:/ph[uú]t)?|kg/m2)(?![\w²])")
_DON_VI_DUNG = {"mmhg": "mmHg", "mm hg": "mmHg", "mg/dl": "mg/dL", "mmol/l": "mmol/L", "g/dl": "g/dL", "ml": "mL",
                "ml/phút": "mL/phút", "ml/phut": "mL/phút", "kg/m2": "kg/m²"}
_DAU_SO_SANH_DINH_RE = re.compile(r"[<>≤≥](?=\d)")


#: tiền tố thông điệp của `loi_so_do` (sau «K11 dòng N: ») — để bộ giả lập/công cụ khác lọc đúng nhóm luật số đo
TIEN_TO_LOI_SO_DO = ("số đo huyết áp", "số dính đơn vị", "ký hiệu đơn vị", "dấu so sánh dính số", "số mũ viết dính")


def la_loi_so_do(thong_diep_k11: str) -> bool:
    return str(thong_diep_k11).split(": ", 1)[-1].startswith(TIEN_TO_LOI_SO_DO)


def la_loi_so_lon(thong_diep_k11: str) -> bool:
    """Thông điệp K11 của luật số nguyên từ 5 chữ số chưa nhóm nghìn (23/11/2026 — bộ giả lập soát bản thảo G7 và báo
    cáo tổng hợp bằng luật này)."""
    return str(thong_diep_k11).split(": ", 1)[-1].startswith(QDSK.NHAN_SO_LON)


def loi_so_do(s: str) -> Optional[str]:
    """Lỗi trình bày số đo ĐẦU TIÊN trong một dòng (None = đúng chuẩn): số đo huyết áp (`loi_huyet_ap`), số dính
    đơn vị, ký hiệu đơn vị sai chữ, dấu so sánh dính số. Dòng đã bỏ mã `…`, DOI/URL/PMID trước khi gọi."""
    ha = loi_huyet_ap(s)
    if ha:
        return ha
    m = _SO_DINH_DON_VI_RE.search(s)
    if m:
        return f"số dính đơn vị «{m.group(0)}» — để một khoảng trắng giữa số và đơn vị (vd «100 mg», «37,5 °C»)"
    m = _DON_VI_SAI_CHU_RE.search(s)
    if m:
        dung = _DON_VI_DUNG.get(m.group(0).lower().replace("  ", " "), "ký hiệu SI")
        return f"ký hiệu đơn vị «{m.group(0)}» — viết «{dung}»"
    m = _DAU_SO_SANH_DINH_RE.search(s)
    if m:
        doan = s[m.start():m.start() + 12].split()[0]
        return f"dấu so sánh dính số «{doan}» — để một khoảng trắng (vd «≥ 18 tuổi», «p < 0,001»)"
    dung = so_mu.chuan_ky_hieu(s)  # bác sĩ 27/12/2026: số mũ phải đúng chuẩn định dạng — cùng bảng với cửa ra
    if dung != s:
        i = next((k for k, (a, b) in enumerate(zip(s, dung)) if a != b), 0)
        return f"số mũ viết dính «{s[max(0, i - 8):i + 6].strip()}» — viết «{dung[max(0, i - 8):i + 6].strip()}»"
    return None


# Chiều ngược của bảng viết tắt (21/11/2026 — phản biện máy C1a, bác sĩ chọn sửa trước khi PI ký G10): danh mục có
# STROBE, COSMIN, CROSS, RECORD mà vắng AGReMA dùng ở §4.8. Chỉ xét tên CHUẨN BÁO CÁO/THẨM ĐỊNH viết tắt (cùng loại, đã
# quen liệt kê trong danh mục) — không xét mọi cụm in hoa (mã biến G1/C6, tên phần mềm REDCap/eHospital là tên riêng).
_CHUAN_VIET_TAT = (
    "AGReMA", "AGREE", "AMSTAR", "CARE", "CHEERS", "CONSORT", "COREQ", "COSMIN", "CROSS", "GRADE", "GRIPP2", "MOOSE",
    "PRISMA", "PRISMA-P", "PROBAST", "QUADAS", "RECORD", "ROBINS-I", "SPIRIT", "SQUIRE", "SRQR", "STARD", "STROBE",
    "TIDieR", "TRIPOD",
)


def _khoa_van_viet(k: str) -> str:
    """Khoá xếp theo bảng chữ cái tiếng Việt cho chữ viết tắt: không phân biệt hoa thường, «Đ» sau «D»."""
    return k.upper().replace("Đ", "D~")


def loi_k11(md: str) -> List[str]:
    """K11 — chuẩn trình bày tiếng Việt của văn bản nộp (đề cương, bản thảo). Bỏ qua: danh mục tài liệu tham khảo (giữ
    nguyên văn), mã trong `…` và khối mã ```…``` (23/11/2026 — khối JSON kiểm toán ký của hồ sơ G2 «"g3_n": 25462»
    là dữ liệu máy, không phải văn xuôi), dòng chuỗi tìm kiếm ([tiab]/[Mesh]…), DOI/URL, PMID, dòng hình. Mỗi dòng
    báo một lỗi."""
    loi: List[str] = []
    dong = md.splitlines()
    trong_tltk = trong_vt = phu_luc = trong_ma = False
    vt: Dict[str, str] = {}
    vt_dong: List[int] = []
    cot_nguyen_van: set = set()
    dong_than: List[Tuple[int, str]] = []  # dòng thân bài (ngoài danh mục viết tắt, TLTK, mã)
    for so, d in enumerate(dong, 1):
        if d.strip().startswith("```"):
            trong_ma = not trong_ma
            continue
        if trong_ma:
            continue
        m = _DE_MUC_RE.match(d)
        if m:
            ten = m.group(2).upper()
            trong_tltk = "TÀI LIỆU THAM KHẢO" in ten
            trong_vt = "CHỮ VIẾT TẮT" in ten
            if len(m.group(1)) == 1:
                phu_luc = ten.startswith("PHỤ LỤC")
        if trong_vt and d.startswith("|") and not re.match(r"^\|[-\s|:]+\|$", d):
            o = [x.strip() for x in d.strip().strip("|").split("|")]
            if len(o) >= 2 and not re.match(r"(?:Chữ viết tắt|Viết tắt)$", o[0], re.I):
                vt[o[0]] = o[1]
                vt_dong.append(so)
            continue
        if trong_tltk or d.startswith("![") or _TIM_KIEM_RE.search(d):
            continue
        dong_than.append((so, re.sub(r"`[^`]*`", " ", d)))
        # 20/11/2026: cột bảng khai «(nguyên văn)» — vd «Tên bài (nguyên văn)» của bảng tài liệu ở chương tổng quan —
        # giữ đúng chữ của nguồn như danh mục tài liệu tham khảo (tiêu đề tiếng Anh dùng «vs», số không nhóm nghìn).
        if d.startswith("|"):
            o = d.strip().strip("|").split("|")
            if so < len(dong) and re.match(r"^\|[-\s|:]+\|$", dong[so].strip()):
                # 06/12/2026: cột ĐỊNH DANH (PMID, DOI, NCT, mã, ID) cũng giữ nguyên chữ như cột «nguyên văn» — số PMID
                # trong bảng bằng chứng của G0 bị báo «nhóm nghìn» hàng loạt (đo hồ sơ thật 06/12).
                cot_nguyen_van = {i for i, x in enumerate(o) if "nguyên văn" in x.lower()
                                  or re.fullmatch(r"\s*(?:PMIDs?|DOI|NCT|Mã(?: \w+)?|ID)"
                                                  r"(?:\s*/\s*(?:PMIDs?|DOI|NCT))*\s*", x)}
            elif cot_nguyen_van and not re.match(r"^\|[-\s|:]+\|$", d.strip()):
                d = "|" + "|".join(" " if i in cot_nguyen_van else x for i, x in enumerate(o)) + "|"
        else:
            cot_nguyen_van = set()
        s = G10._DOI_URL_RE.sub(" ", re.sub(r"`[^`]*`", " ", d))
        # 23/11/2026: cả DÃY PMID («PMID 36828607, 35014147») là định danh — trước đây PMID thứ hai bị đọc thành số lớn
        s = re.sub(r"PMIDs?:?\s*\d+(?:\s*(?:[,;]|và)\s*\d{5,9})*|\b10\.\d{4,9}/\S+", " ", s)
        luat = (
            (_SO_THAP_PHAN_MAY_RE, "số thập phân dùng dấu chấm — viết dấu phẩy (0,1)"),
            (_SO_LON_MAY_RE, QDSK.NHAN_SO_LON),
            (_NGAY_ISO_RE, "ngày dạng ISO — viết dd/mm/yyyy"),
            (_NGOAC_KEP_RE, "ngoặc kép thẳng hoặc «» — dùng ngoặc kép tiếng Việt “…”"),
            (_VS_RE, "«vs» — viết «so với»"),
        )
        for bt, nhan in luat:
            hit = bt.search(s)
            # Số định danh không phải số đếm («seed 20261115», «mã 40062», «Quyết định số 3869») — không nhóm nghìn.
            # 06/12/2026: qua `QDSK.la_so_dinh_danh` — nguồn duy nhất, cùng cửa ra (gồm cả dãy PMID không lặp nhãn).
            while hit and bt is _SO_LON_MAY_RE and QDSK.la_so_dinh_danh(s[:hit.start()]):
                hit = bt.search(s, hit.end())
            if hit:
                loi.append(f"K11 dòng {so}: {nhan} («{hit.group(0)[:30]}»)")
                break
        so_do = loi_so_do(s)
        if so_do:
            loi.append(f"K11 dòng {so}: {so_do}")
        if "Định danh/thứ bậc" in s or "định danh/thứ bậc" in s:
            loi.append(f"K11 dòng {so}: loại biến bỏ lửng «Định danh/thứ bậc» — ghi rõ Định danh, Thứ bậc hoặc "
                       "Định danh (chọn nhiều)")
        if _TEN_BB_HAI_NGOAC_RE.match(d.strip()):
            loi.append(f"K11 dòng {so}: tên bảng/hình có hai ngoặc đơn liền nhau — gộp hoặc bỏ phần ngoặc thừa")
        # Phụ lục (phiếu thu thập, phiếu đồng ý) được dùng chữ in hoa nhấn mạnh cho người điền («KHÔNG có trong đơn»).
        if not m and not phu_luc and not d.lstrip().startswith("**"):
            # Ô bảng viết hoa toàn bộ là NHÃN trạng thái («KHÔNG ÁP DỤNG» của bảng kiểm STROBE), không phải nhấn mạnh
            # trong câu — chỉ bắt khi chữ in hoa nằm giữa chữ thường của cùng ô/câu.
            doan = [o for o in s.split("|")] if d.lstrip().startswith("|") else [s]
            hoa = next((h for o in doan if any(ch.islower() for ch in o) for h in [_IN_HOA_NHAN_RE.search(o)] if h),
                       None)
            if hoa:
                loi.append(f"K11 dòng {so}: chữ IN HOA để nhấn mạnh trong câu («{hoa.group(0)}») — viết thường")
    if vt:
        nghia: Dict[str, List[str]] = {}
        for k, v in vt.items():
            chinh = re.sub(r"\s*\([^()]*\)\s*", " ", v).split(";")[0].strip().lower()
            nghia.setdefault(chinh, []).append(k)
        for chinh, ds in nghia.items():
            if len(ds) > 1 and chinh:
                loi.append(f"K11 bảng chữ viết tắt: {', '.join(ds)} cùng nghĩa «{chinh}» — giữ một")
        than = "\n".join(d for so, d in enumerate(dong, 1) if so not in set(vt_dong))
        i_tltk = re.search(r"^#{1,2}\s+(?:\d+\.\s*)?TÀI LIỆU THAM KHẢO", than, re.M)
        if i_tltk:
            j = re.search(r"^#{1,2}\s+PHỤ LỤC", than[i_tltk.end():], re.M)
            than = than[:i_tltk.start()] + (than[i_tltk.end() + j.start():] if j else "")
        for k in vt:
            dau = re.split(r"[,\s±]+", k)[0]
            # «ĐN» được dùng dưới dạng ĐN1–ĐN9, «MT» dưới dạng MT1–MT3 ⇒ cho phép số liền sau
            if dau and not re.search(rf"(?<![\wÀ-ỹ]){re.escape(dau)}(?:\d|(?![\wÀ-ỹ]))", than):
                loi.append(f"K11 bảng chữ viết tắt: «{k}» không xuất hiện trong văn bản — bỏ mục này")
        co_vt = {re.split(r"[,\s±]+", k)[0] for k in vt}
        for ten in _CHUAN_VIET_TAT:
            if ten in co_vt:
                continue
            mau = re.compile(rf"(?<![\wÀ-ỹ-]){re.escape(ten)}(?![\wÀ-ỹ-])")  # cùng ranh giới với bộ sinh
            so_dau = next((so for so, d in dong_than if mau.search(d)), None)
            if so_dau:
                loi.append(f"K11 bảng chữ viết tắt: «{ten}» dùng ở dòng {so_dau} mà danh mục thiếu — bổ sung mục này")
        if list(vt) != sorted(vt, key=_khoa_van_viet):
            loi.append("K11 bảng chữ viết tắt chưa xếp theo bảng chữ cái tiếng Việt")
    return loi


_TLTK_DE_MUC_RE = re.compile(r"^#{1,3}\s*(?:\d+\.?\s*)?TÀI LIỆU THAM KHẢO\s*$", re.M)
_TRICH_SO_RE = re.compile(r"\[(\d+(?:\s*[–-]\s*\d+)?(?:\s*,\s*\d+(?:\s*[–-]\s*\d+)?)*)\]")
_MUC_TLTK_RE = re.compile(r"^(\d+)\.\s+(.+)$")
TRAN_KHOI_GOP = 6  # một ngoặc trích từ 6 tài liệu trở lên ⇒ khối gộp


def _mo_rong_trich(s: str) -> List[int]:
    """«3–5, 9» ⇒ [3, 4, 5, 9]."""
    ra: List[int] = []
    for phan in s.split(","):
        phan = phan.strip().replace("–", "-")
        if "-" in phan:
            a, b = (int(x) for x in phan.split("-", 1))
            ra.extend(range(a, b + 1) if b >= a else [a, b])
        elif phan.isdigit():
            ra.append(int(phan))
    return ra


def _tach_tltk(md: str) -> tuple:
    """(dòng ngoài danh mục TLTK kèm số dòng, {số: nội dung mục TLTK}). Danh mục kết thúc ở đề mục cấp 1 kế tiếp."""
    ngoai: List[tuple] = []
    muc: Dict[int, str] = {}
    trong = False
    for so, dong in enumerate(md.splitlines(), 1):
        if _TLTK_DE_MUC_RE.match(dong):
            trong = True
            continue
        if trong and re.match(r"^#\s", dong):
            trong = False
        if trong:
            m = _MUC_TLTK_RE.match(dong.strip())
            if m:
                muc[int(m.group(1))] = m.group(2)
            continue
        ngoai.append((so, dong))
    return ngoai, muc


def loi_k12(md: str) -> List[str]:
    """K12 — mỗi tài liệu tham khảo phải đỡ một câu cụ thể (bác sĩ 20/11/2026, phản biện đề cương BTM mục O13).

    Lỗi khi (a) một ngoặc trích dẫn gộp từ `TRAN_KHOI_GOP` tài liệu trở lên — kiểu «các tài liệu khác được tham khảo khi
    xây dựng đề cương [15–36]», Hội đồng và tạp chí coi là trích dẫn độn; (b) một mục trong danh mục không được trích ở
    đâu trong thân bài và phụ lục. Tài liệu không đỡ câu nào thì bỏ khỏi danh mục."""
    ngoai, muc = _tach_tltk(md)
    loi: List[str] = []
    da_trich: set = set()
    for so, dong in ngoai:
        for m in _TRICH_SO_RE.finditer(dong):
            ds = _mo_rong_trich(m.group(1))
            da_trich.update(ds)
            if len(set(ds)) >= TRAN_KHOI_GOP:
                loi.append(f"K12 dòng {so}: khối trích dẫn gộp [{m.group(1)}] ({len(set(ds))} tài liệu) — mỗi tài liệu "
                           "phải đỡ một câu cụ thể; tài liệu không đỡ câu nào thì bỏ khỏi danh mục")
    thua = sorted(set(muc) - da_trich)
    if thua:
        loi.append(f"K12 {len(thua)} mục tài liệu tham khảo không được trích ở đâu: "
                   f"{', '.join(map(str, thua[:10]))} — gắn vào câu mà tài liệu đỡ hoặc bỏ khỏi danh mục")
    # 22/11/2026 (bác sĩ: «tài liệu tham khảo, trích dẫn … hoàn thiện đúng chuẩn»): khớp HAI CHIỀU — số trích trong thân
    # mà danh mục không có (trích ma), và danh mục đánh số không liên tục 1…N (mục bị xoá mà chưa đánh số lại)
    if muc:
        ma = sorted(da_trich - set(muc))
        if ma:
            loi.append(f"K12 {len(ma)} số trích dẫn trong thân không có trong danh mục tài liệu tham khảo: "
                       f"{', '.join(map(str, ma[:10]))} — thêm tài liệu vào danh mục hoặc sửa số trích")
        hut = sorted(set(range(1, max(muc) + 1)) - set(muc))
        if hut:
            loi.append("K12 danh mục tài liệu tham khảo đánh số không liên tục — thiếu số "
                       f"{', '.join(map(str, hut[:10]))} (đánh số lại danh mục và số trích trong thân)")
    return loi


def loi_k13(out_dir: Path, md: str) -> List[str]:
    """K13 — mục tài liệu tham khảo có PMID khớp metadata PubMed của biên nhận A12 theo Vancouver/NLM (20/11/2026,
    phản biện BTM mục O14: tác giả cắt ở 5 người không có «et al.», thiếu tập/số/trang, tên tạp chí không viết tắt).

    Chỉ kiểm khoá mà biên nhận CÓ (`n_authors`/`authors_6`, `volume`, `journal_abbr` — biên nhận từ 20/11/2026); biên
    nhận cũ không có thì bỏ qua (dựng lại biên nhận: `check_citations.py --study <mã>`). Luật: có hơn 6 tác giả ⇒ mục
    ghi 6 tác giả đầu rồi «et al.»; từ 6 tác giả trở xuống ⇒ ghi đủ, không «et al.»; có tập ⇒ có «năm;tập»; có tên
    tạp chí viết tắt NLM ⇒ mục dùng đúng tên đó. Quy tắc 6 tác giả chỉ đếm tác giả CÁ NHÂN; tác giả TẬP THỂ
    (`nhom_tac_gia`) phải có mặt, ghi sau tác giả cá nhân, ngăn bằng «;» (NLM)."""
    _, muc = _tach_tltk(md)
    try:
        meta = json.loads((Path(out_dir) / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8")).get("metadata")
    except (OSError, ValueError, AttributeError):
        return []
    if not isinstance(meta, dict):
        return []
    loi: List[str] = []
    for so, noi_dung in sorted(muc.items()):
        pm = re.search(r"PMID:\s*(\d+)", noi_dung)
        m = meta.get(pm.group(1)) if pm else None
        if not isinstance(m, dict) or m.get("status") != "resolved":
            continue
        sai: List[str] = []
        # `n_authors`/`authors_6` = tác giả CÁ NHÂN; `nhom_tac_gia` = tác giả TẬP THỂ (ghi sau, ngăn «;» — NLM, không
        # tính vào quy tắc 6 tác giả). Dấu chú thích «*» PubMed gắn vào tên bị bỏ khi so.
        tong, sau = m.get("n_authors"), m.get("authors_6")
        if isinstance(tong, int) and isinstance(sau, list) and sau and tong > 0:
            # «et al.» chỉ xét ở PHẦN TÁC GIẢ (trước «. » đầu tiên, Vancouver/NLM) — 24/11/2026: tiêu đề «Erratum for
            # Chee et al., …» từng bị đọc thành danh sách tác giả cắt cụt.
            co_et_al = re.search(r"\bet al\b", noi_dung.split(". ", 1)[0]) is not None
            cuoi = str(sau[min(tong, 6) - 1]).rstrip("*").strip()
            if tong > 6 and not co_et_al:
                sai.append(f"bài có {tong} tác giả cá nhân — ghi 6 tác giả đầu rồi «et al.»")
            elif tong <= 6 and co_et_al:
                sai.append(f"bài có {tong} tác giả cá nhân — ghi đủ, không «et al.»")
            if cuoi and cuoi not in noi_dung:
                sai.append(f"thiếu tác giả thứ {min(tong, 6)} «{cuoi}»")
        for nhom in m.get("nhom_tac_gia") or []:
            nhom = str(nhom).rstrip("*").strip()
            if nhom and nhom not in noi_dung:
                sai.append(f"thiếu tác giả tập thể «{nhom}»")
        nam = str(m.get("year") or "")[:4]
        if m.get("volume") and nam and f"{nam};{m['volume']}" not in noi_dung:
            sai.append(f"thiếu «{nam};{m['volume']}…» (năm;tập(số):trang)")
        if m.get("journal_abbr") and str(m["journal_abbr"]) not in noi_dung:
            sai.append(f"tên tạp chí viết tắt NLM là «{m['journal_abbr']}»")
        # 22/11/2026: biên nhận có trang/mã bài mà mục không ghi (vd «Medicina (Kaunas). 2025;61(5).» thiếu «:843»)
        trang = str(m.get("pages") or "").strip()
        if trang and f":{trang}" not in noi_dung.replace(": ", ":"):
            sai.append(f"thiếu trang/mã bài «:{trang}» theo PubMed")
        if m.get("pmcid") and str(m["pmcid"]).strip() not in noi_dung:  # NLM: ghi đủ PMID + PMCID khi có
            sai.append(f"thiếu «PMCID: {str(m['pmcid']).strip()}» theo PubMed")
        if sai:
            loi.append(f"K13 TLTK [{so}] (PMID {pm.group(1)}): " + "; ".join(sai))
    return loi


THIEU_TRANG = "trang hoặc mã bài (năm;tập(số):trang)"
#: Crossref không ghi trường page ⇒ vẫn đòi trang, chỉ nơi lấy (không phải căn cứ miễn — 22/11/2026)
KHONG_TRANG_CROSSREF = (" — Crossref không ghi trang: lấy trang in trên bản PDF hoặc trang bài của tạp chí; "
                        "bài điện tử không phân trang và không có mã bài ghi «[about N p.]» theo NLM")


def loi_k13_nlm(md: str, out_dir: Optional[Path] = None) -> List[str]:
    """K13 (mục KHÔNG có PMID — 22/11/2026): yếu tố bắt buộc theo NLM Citing Medicine cho đúng LOẠI tài liệu
    (`danh_muc_trich_dan.yeu_to_nlm`): bài tạp chí trong nước, văn bản quy phạm, sách, chương sách, luận văn, trang web,
    bản tiền in. Mục có PMID do `loi_k13` đối chiếu với metadata PubMed của biên nhận A12 (nguồn có thẩm quyền).

    Có sổ định danh (`toan_van_trich_dan.py dinh-danh` → `SO_DINH_DANH_TLTK_<mã>.json`) và mục sổ còn hiệu lực (băm
    dòng trùng dòng hiện hành): siêu dữ liệu lệch Crossref ⇒ lỗi kèm giá trị nguồn; thiếu trang mà Crossref có trang ⇒
    lỗi kèm trang nguồn. Crossref KHÔNG ghi trang ⇒ VẪN đòi trang (22/11/2026: bản cũ miễn yêu cầu này — xanh giả, vì
    cả 8 bài C1a Crossref không ghi trang đều in số trang trên bản PDF của tạp chí); thông điệp chỉ nơi lấy trang (bản
    PDF/trang bài của tạp chí) và cách ghi NLM cho bài điện tử thật sự không phân trang («[about N p.]»)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    so_dd: Dict[int, Dict[str, Any]] = {}
    if out_dir is not None:
        import toan_van_trich_dan as TVT  # noqa: PLC0415

        so_dd = TVT.doc_so_dinh_danh(Path(out_dir), Path(out_dir).name)
    _, muc = _tach_tltk(md)
    loi: List[str] = []
    for so, noi_dung in sorted(muc.items()):
        if re.search(r"PMID:\s*\d+", noi_dung):
            continue
        y = DMT.yeu_to_nlm(noi_dung)
        thieu = list(y["thieu"])
        e = so_dd.get(so)
        if e is not None:
            import toan_van_trich_dan as TVT  # noqa: PLC0415

            e = e if e.get("bam_dong") == TVT.bam_dong(f"{so}. {noi_dung}") or \
                e.get("bam_dong") == TVT.bam_dong(noi_dung) else None
        if e is not None and THIEU_TRANG in thieu:
            if e.get("trang_nguon"):
                thieu[thieu.index(THIEU_TRANG)] = f"{THIEU_TRANG} — Crossref ghi «{e['trang_nguon']}»"
            elif e.get("nguon_khong_co_trang") is True:
                thieu[thieu.index(THIEU_TRANG)] = THIEU_TRANG + KHONG_TRANG_CROSSREF
        if e is not None:
            thieu += [f"lệch nguồn: {x}" for x in e.get("lech") or []]
        if thieu:
            loi.append(f"K13 TLTK [{so}] ({DMT.TEN_LOAI_TLTK[y['loai']]}, NLM Citing Medicine) thiếu: "
                       + "; ".join(thieu))
    return loi


# K14 (21/11/2026 — bác sĩ gửi hướng dẫn chung kèm bộ mẫu BVQY175, chọn áp sát hướng dẫn). Thứ tự đề mục cấp 1 theo
# mục II «Cấu trúc theo quy định»; mẫu so trên đề mục đã chuẩn hoá (in hoa, bỏ dấu nhấn mạnh).
KHUON_THU_TU = (
    ("danh sách cán bộ tham gia thực hiện đề tài", r"^DANH SÁCH CÁC CÁN BỘ"),
    ("mục lục", r"^MỤC LỤC$"),
    ("danh mục các chữ viết tắt", r"^DANH MỤC CÁC CHỮ VIẾT TẮT"),
    ("danh mục các bảng, biểu", r"^DANH MỤC CÁC BẢNG"),
    ("đặt vấn đề", r"^ĐẶT VẤN ĐỀ$"),
    ("Chương 1. Tổng quan tài liệu", r"^CHƯƠNG 1\.\s+TỔNG QUAN"),
    ("Chương 2. Đối tượng và phương pháp nghiên cứu", r"^CHƯƠNG 2\.\s+ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP"),
    ("Chương 3. Dự kiến kết quả và bàn luận", r"^CHƯƠNG 3\.\s+DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN"),
    ("tài liệu tham khảo", r"^TÀI LIỆU THAM KHẢO$"),
    ("phụ lục", r"^PHỤ LỤC"),
)
NGUONG_10_NAM = 0.5  # hướng dẫn chung mục II.9: «Ít nhất phải có 50% tài liệu tham khảo được xuất bản trong 10 năm»
_DIA_DANH_NAM_RE = re.compile(r"^\*\*[^*\n]+,\s*((?:19|20)\d{2})\*\*\s*$", re.M)
_CHU_THICH_KHUON_RE = re.compile(r"^\*\*(Bảng|Hình|Biểu đồ|Sơ đồ)\s+([0-9A-Z]+\.\d+)\.\s")
_NAM_TAP_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})\s*;")
_NAM_RE = re.compile(r"(?<![\d/])((?:19|20)\d{2})(?![\d/])")
# 13/12/2026 — bác sĩ gửi lại hướng dẫn chung (hd-dang-ky-bao-cao-dtbv…, sha256 b02b88c8…); đối chiếu thấy ba yêu cầu
# chưa có phép đo: mục I.5 «tối đa 2 mục tiêu»; mục II «Số trang tối thiểu 25 trang, tối đa 30-35 trang»; mục II.5 đặt
# vấn đề «tối đa là 2 trang». Số trang ƯỚC từ số ký tự (bộ sinh .md không có trang thật): trần đo bằng hằng số RỘNG TAY
# (nhiều ký tự/trang ⇒ ít trang nhất) để chỉ báo khi CHẮC CHẮN vượt; sàn đo bằng hằng số CHẶT (ít ký tự/trang ⇒ nhiều
# trang nhất) để chỉ báo khi CHẮC CHẮN thiếu.
# [đính chính 13/12/2026 — HIỆU CHUẨN bằng Word thật] hằng rộng tay cũ 2.500 ký tự/trang là ƯỚC ĐOÁN («≈ 1.900–2.000
# ký tự/trang văn xuôi; bảng tốn chỗ hơn nên 2.500 là cận rộng tay» — lập luận ngược: bảng tốn chỗ ⇒ ÍT ký tự mỗi
# trang hơn). Đo: xuất bản .docx khuôn BVQY175 sang PDF bằng Microsoft Word, đếm trang thân (trang có đề mục ĐẶT VẤN
# ĐỀ → trước trang TÀI LIỆU THAM KHẢO): BTM 113.292 ký tự = 77 trang (1.471 ký tự/trang), C1a 137.213 ký tự = 97 trang
# (1.415 ký tự/trang).
# Hằng 2.500 báo «≥ 45 trang» cho bản thật 77 trang. Bản dàn trang đầu tiên (thân ước theo ký tự) đo lại trên Word: BTM
# 35 trang, C1a 40 trang — phần thân còn lại nhiều BẢNG nên ít chữ mỗi trang (1.065–1.310 ký tự/trang) ⇒ ký tự đơn thuần
# không ước được. Mô hình hai thành phần, khớp bình phương nhỏ nhất trên 4 bản đo (2 đề tài × đầy đủ/dàn trang), sai số
# lớn nhất 3 trang: trang ≈ ký tự văn xuôi / 1.479 + hàng bảng (không tính dòng kẻ) / 12,4. RỘNG TAY (K14 chỉ báo khi
# chắc chắn): 1.600 ký tự và 14 hàng mỗi trang. ĐO (bộ dàn trang nhắm mục tiêu, ước dư): 1.450 ký tự và 12 hàng mỗi
# trang; mục tiêu 31 trang = trần 35 trừ sai số lớn nhất của mô hình và một trang ngắt chương.
SO_MUC_TIEU_TOI_DA = 2
SO_TRANG_TOI_THIEU = 25
SO_TRANG_TOI_DA = 35
SO_TRANG_DAT_VAN_DE_TOI_DA = 2
KY_TU_MOI_TRANG_RONG = 1600
HANG_BANG_MOI_TRANG_RONG = 14
KY_TU_MOI_TRANG_CHAT = 1900
KY_TU_MOI_TRANG_DO = 1450
HANG_BANG_MOI_TRANG_DO = 12
SO_TRANG_MUC_TIEU_BAN_NOP = 31


def _so_ky_tu(dong: Sequence[str]) -> int:
    """Số ký tự văn bản của một đoạn markdown: bỏ dòng kẻ bảng/kẻ ngang, dấu định dạng (#, *, |), gộp khoảng trắng."""
    van = re.sub(r"^[\s|:\-]*-{3,}[\s|:\-]*$", " ", "\n".join(dong), flags=re.M)
    van = re.sub(r"[#*|]", " ", van)
    return len(re.sub(r"\s+", " ", van).strip())


_DONG_KE_BANG_RE = re.compile(r"^\s*\|[\s|:\-]+\|\s*$")


def uoc_trang(dong: Sequence[str], ky_tu: float = KY_TU_MOI_TRANG_RONG,
              hang: float = HANG_BANG_MOI_TRANG_RONG) -> float:
    """Số trang Word ƯỚC của một đoạn markdown khuôn BVQY175: ký tự văn xuôi / `ky_tu` + hàng bảng (bỏ dòng kẻ) /
    `hang`. Hiệu chuẩn 13/12/2026 trên bản Word thật (xem hằng số ở trên)."""
    bang = [d for d in dong if d.strip().startswith("|")]
    so_hang = sum(1 for d in bang if not _DONG_KE_BANG_RE.match(d))
    van = [d for d in dong if not d.strip().startswith("|")]
    return _so_ky_tu(van) / ky_tu + so_hang / hang


TIEU_CHI_CHO_QUA_MUC_TIEU = "K14-SO-MUC-TIEU"
# 14/12/2026: luật đặt vấn đề ≤ 2 trang — nguồn chữ là ô G1/G0 đã khoá của bác sĩ, máy không rút gọn thay ⇒ bác sĩ chọn
# rút gọn tại nguồn (CAPA) hoặc cho qua (TQ-03); quyết định gắn băm ĐÚNG đoạn đặt vấn đề, chữ đổi ⇒ hết hiệu lực
TIEU_CHI_CHO_QUA_DAT_VAN_DE = "K14-DO-DAI-DAT-VAN-DE"
CONG_K14 = "G10"  # K14 thuộc G10-T4 (bản đề cương nộp Hội đồng)


def muc_tieu_de_cuong(md: str) -> List[str]:
    """Các dòng mục tiêu đánh số dưới «## MỤC TIÊU…» của ĐẶT VẤN ĐỀ (đề cương cấu trúc mới); không có ⇒ []."""
    dong = md.splitlines()
    h1 = [so for so, d in enumerate(dong, 1) if re.match(r"^#\s", d)]
    i_dvd = next((so for so in h1 if _chuan(dong[so - 1][2:]) == "ĐẶT VẤN ĐỀ"), None)
    if i_dvd is None:
        return []
    het = next((so for so in h1 if so > i_dvd), len(dong) + 1)
    dvd = dong[i_dvd:het - 1]
    i_mt = next((k for k, d in enumerate(dvd) if re.match(r"^##\s+MỤC TIÊU", d)), None)
    return [] if i_mt is None else [d for d in dvd[i_mt + 1:] if re.match(r"^\d+\.\s", d)]


def doan_dat_van_de(md: str) -> List[str]:
    """Các dòng của ĐẶT VẤN ĐỀ (gồm «## MỤC TIÊU…» cuối phần) tới trước đề mục cấp 1 kế tiếp; không có ⇒ []."""
    dong = md.splitlines()
    h1 = [so for so, d in enumerate(dong, 1) if re.match(r"^#\s", d)]
    i_dvd = next((so for so in h1 if _chuan(dong[so - 1][2:]) == "ĐẶT VẤN ĐỀ"), None)
    if i_dvd is None:
        return []
    het = next((so for so in h1 if so > i_dvd), len(dong) + 1)
    return dong[i_dvd:het - 1]


def bam_dat_van_de(md: str) -> str:
    """Băm đoạn đặt vấn đề (bỏ dòng trống, chuẩn hoá khoảng trắng): cho qua độ dài gắn đúng chữ này — sửa chữ ⇒ hết
    hiệu lực, phải đo lại."""
    return hashlib.sha256("\n".join(_chuan(d) for d in doan_dat_van_de(md) if d.strip()).encode("utf-8")).hexdigest()


def bam_muc_tieu(md: str) -> str:
    """Băm bộ mục tiêu (đã chuẩn hoá khoảng trắng): quyết định cho qua gắn đúng bộ này — mục tiêu đổi ⇒ hết hiệu lực."""
    return hashlib.sha256("\n".join(_chuan(d) for d in muc_tieu_de_cuong(md)).encode("utf-8")).hexdigest()


def cho_qua_muc_tieu(out_dir: Path, study: str) -> Optional[Dict[str, Any]]:
    """Quyết định «cho qua» MỚI NHẤT của bác sĩ cho luật số mục tiêu K14 (TQ-03) — xem `_cho_qua_k14`."""
    return _cho_qua_k14(out_dir, study, TIEU_CHI_CHO_QUA_MUC_TIEU)


def cho_qua_dat_van_de(out_dir: Path, study: str) -> Optional[Dict[str, Any]]:
    """Quyết định «cho qua» MỚI NHẤT của bác sĩ cho luật độ dài đặt vấn đề K14 (TQ-03) — xem `_cho_qua_k14`."""
    return _cho_qua_k14(out_dir, study, TIEU_CHI_CHO_QUA_DAT_VAN_DE)


def _cho_qua_k14(out_dir: Path, study: str, tieu_chi: str) -> Optional[Dict[str, Any]]:
    """Quyết định «cho qua» MỚI NHẤT của bác sĩ cho một tiêu chí K14 (TQ-03) trong vết kiểm toán QMS của đề tài.

    Fail-closed: sổ không đọc được hoặc chuỗi băm gãy ⇒ None (luật vẫn đỏ). Chỉ nhận đúng sự kiện QUYET_DINH_BAC_SI
    của cổng G10 có `quyet_dinh=cho_qua_tieu_chi` và `tieu_chi` đúng tiêu chí được hỏi."""
    try:
        import qms_chung as Q  # noqa: PLC0415
        import vet_kiem_toan as V  # noqa: PLC0415

        qd = Q.thu_muc_qms(study, Path(out_dir).parent.parent)
        if not V.kiem_chuoi(qd)[0]:
            return None
        ds = [s for s in V.su_kien_cua(qd, CONG_K14) if s.get("loai") == "QUYET_DINH_BAC_SI"
              and (s.get("chi_tiet") or {}).get("quyet_dinh") == "cho_qua_tieu_chi"
              and (s.get("chi_tiet") or {}).get("tieu_chi") == tieu_chi]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return ds[-1] if ds else None


def ghi_cho_qua_muc_tieu(out_dir: Path, study: str, ma_bac_si: str, loi_bac_si: str) -> Dict[str, Any]:
    """GHI NGUYÊN VĂN quyết định cho qua (TQ-03) của bác sĩ cho luật số mục tiêu K14 — chỉ khi luật ĐANG đỏ.

    Gắn băm bộ mục tiêu hiện tại; không đổi đề cương, không đổi G0, không ký cổng.
    Agent chỉ ghi khi bác sĩ nói trong chat."""
    import qms_chung as Q  # noqa: PLC0415
    import vet_kiem_toan as V  # noqa: PLC0415

    if not Q.co_noi_dung(loi_bac_si):
        raise ValueError("cần NGUYÊN VĂN lời quyết định của bác sĩ (--loi)")
    md = _doc(Path(out_dir) / (TEN.format(study=study) + ".md"))
    if md is None:
        raise ValueError("chưa có bản đề cương nộp Hội đồng (.md) để gắn quyết định")
    mt = muc_tieu_de_cuong(md)
    if len(mt) <= SO_MUC_TIEU_TOI_DA:
        raise ValueError(f"đề cương có {len(mt)} mục tiêu — luật số mục tiêu K14 không đỏ, không có gì để cho qua")
    qd = Q.thu_muc_qms(study, Path(out_dir).parent.parent)
    return V.ghi_su_kien(qd, "QUYET_DINH_BAC_SI", CONG_K14, {"vai": "bac_si", "ma": ma_bac_si}, loi_bac_si.strip(),
                         {"quyet_dinh": "cho_qua_tieu_chi", "tieu_chi": TIEU_CHI_CHO_QUA_MUC_TIEU,
                          "ma_tham_quyen": "TQ-03", "so_muc_tieu": len(mt), "bam_muc_tieu": bam_muc_tieu(md)})


def ghi_cho_qua_dat_van_de(out_dir: Path, study: str, ma_bac_si: str, loi_bac_si: str) -> Dict[str, Any]:
    """GHI NGUYÊN VĂN quyết định cho qua (TQ-03) của bác sĩ cho luật độ dài đặt vấn đề K14 — chỉ khi luật ĐANG đỏ.

    Gắn băm đoạn đặt vấn đề hiện tại + số trang ước lúc quyết; không đổi đề cương, không đổi G0/G1, không ký cổng.
    Agent chỉ ghi khi bác sĩ nói trong chat."""
    import qms_chung as Q  # noqa: PLC0415
    import vet_kiem_toan as V  # noqa: PLC0415

    if not Q.co_noi_dung(loi_bac_si):
        raise ValueError("cần NGUYÊN VĂN lời quyết định của bác sĩ (--loi)")
    md = _doc(Path(out_dir) / (TEN.format(study=study) + ".md"))
    if md is None:
        raise ValueError("chưa có bản đề cương nộp Hội đồng (.md) để gắn quyết định")
    trang = uoc_trang(doan_dat_van_de(md))
    if trang <= SO_TRANG_DAT_VAN_DE_TOI_DA:
        raise ValueError(f"đặt vấn đề ước {trang:.1f} trang — luật độ dài K14 không đỏ, không có gì để cho qua")
    qd = Q.thu_muc_qms(study, Path(out_dir).parent.parent)
    return V.ghi_su_kien(qd, "QUYET_DINH_BAC_SI", CONG_K14, {"vai": "bac_si", "ma": ma_bac_si}, loi_bac_si.strip(),
                         {"quyet_dinh": "cho_qua_tieu_chi", "tieu_chi": TIEU_CHI_CHO_QUA_DAT_VAN_DE,
                          "ma_tham_quyen": "TQ-03", "trang_uoc": round(trang, 2), "bam_dat_van_de": bam_dat_van_de(md)})


def _bam(qd: Optional[Dict[str, Any]], khoa: str) -> Optional[str]:
    """Băm mà một quyết định cho qua đã gắn (None nếu chưa có quyết định)."""
    return ((qd or {}).get("chi_tiet") or {}).get(khoa)


def loi_k14_do_dai(md: str, bam_cho_qua: Optional[str] = None, bam_cho_qua_dvd: Optional[str] = None) -> List[str]:
    """K14 (13/12/2026) — số mục tiêu, độ dài đặt vấn đề và số trang của đề cương theo hướng dẫn chung.
    Thân đề cương = từ «ĐẶT VẤN ĐỀ» tới trước «TÀI LIỆU THAM KHẢO» (cách hiểu NHẸ nhất của trần 35 trang); sàn 25 trang
    tính trên cả quyển (cách hiểu nhẹ nhất của sàn). Đề cương cấu trúc cũ ⇒ bỏ qua (rỗng). `bam_cho_qua` = băm bộ mục
    tiêu bác sĩ đã cho qua (TQ-03): chỉ miễn đúng luật số mục tiêu và chỉ khi bộ mục tiêu chưa đổi."""
    if not re.search(r"^# CHƯƠNG 1\.", md, re.M):
        return []
    loi: List[str] = []
    dong = md.splitlines()
    h1 = [(so, _chuan(d[2:])) for so, d in enumerate(dong, 1) if re.match(r"^#\s", d)]
    i_dvd = next((so for so, t in h1 if t == "ĐẶT VẤN ĐỀ"), None)
    i_tl = next((so for so, t in h1 if t == "TÀI LIỆU THAM KHẢO"), None)
    if i_dvd is not None:
        het = next((so for so, _t in h1 if so > i_dvd), len(dong) + 1)
        dvd = dong[i_dvd:het - 1]
        i_mt = next((k for k, d in enumerate(dvd) if re.match(r"^##\s+MỤC TIÊU", d)), None)
        if i_mt is not None:
            muc_tieu = [d for d in dvd[i_mt + 1:] if re.match(r"^\d+\.\s", d)]
            if len(muc_tieu) > SO_MUC_TIEU_TOI_DA and bam_cho_qua != bam_muc_tieu(md):
                loi.append(f"K14 có {len(muc_tieu)} mục tiêu nghiên cứu — hướng dẫn chung mục I.5 cho tối đa "
                           f"{SO_MUC_TIEU_TOI_DA} mục tiêu (mục tiêu chốt ở G0: sửa tại nguồn G0, không sửa đề cương; "
                           f"hoặc bác sĩ cho qua TQ-03: --cho-qua-muc-tieu --ma <mã> --loi \"<nguyên văn>\")")
        trang_dvd = uoc_trang(dvd)
        # `bam_cho_qua_dvd` = băm đoạn đặt vấn đề bác sĩ đã cho qua (TQ-03, 14/12/2026) — chỉ miễn đúng luật này
        if trang_dvd > SO_TRANG_DAT_VAN_DE_TOI_DA and bam_cho_qua_dvd != bam_dat_van_de(md):
            loi.append(f"K14 đặt vấn đề ước ≥ {trang_dvd:.1f} trang ({_so_ky_tu(dvd)} ký tự, tính rộng tay "
                       f"{KY_TU_MOI_TRANG_RONG} ký tự/trang — hiệu chuẩn trên Word thật 13/12/2026) — hướng dẫn chung "
                       f"mục II.5: tối đa {SO_TRANG_DAT_VAN_DE_TOI_DA} trang (nguồn chữ là ô G1/G0 đã khoá: "
                       f"rút gọn tại nguồn qua CAPA, hoặc bác sĩ cho qua TQ-03: --cho-qua-dat-van-de --ma <mã> "
                       f"--loi \"<nguyên văn>\")")
        if i_tl is not None and i_tl > i_dvd:
            # 13/12/2026: đo THÂN CỦA BẢN WORD NỘP — bản .md đầy đủ được dàn trang (`rut_gon_ban_nop`: dời nguyên văn
            # chi tiết sang phụ lục) trước khi xuất Word; đo .md đầy đủ là đo một văn bản không ai nộp.
            import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415 — tránh nạp vòng

            dn = KDC.rut_gon_ban_nop(md)[0].split("\n")
            a = next((i for i, d in enumerate(dn) if d == "# ĐẶT VẤN ĐỀ"), None)
            b = next((i for i, d in enumerate(dn) if d == "# TÀI LIỆU THAM KHẢO"), None)
            than = dn[a:b] if a is not None and b is not None else dong[i_dvd - 1:i_tl - 1]
            trang = uoc_trang(than)
            if trang > SO_TRANG_TOI_DA:
                loi.append(f"K14 thân bản Word nộp (Đặt vấn đề → hết Chương 3, sau khi dời chi tiết sang phụ lục) ước "
                           f"≥ {trang:.0f} trang (tính rộng tay {KY_TU_MOI_TRANG_RONG} ký tự văn xuôi và "
                           f"{HANG_BANG_MOI_TRANG_RONG} hàng bảng mỗi trang — hiệu chuẩn trên Word thật 13/12/2026) — "
                           f"hướng dẫn chung mục II: tối thiểu {SO_TRANG_TOI_THIEU}, tối đa 30–{SO_TRANG_TOI_DA} trang")
    # cả quyển gồm cả phụ lục ⇒ dàn trang bản nộp (chỉ dời chỗ) không đổi số ký tự cả quyển
    ca_quyen = _so_ky_tu(dong) / KY_TU_MOI_TRANG_CHAT
    if ca_quyen < SO_TRANG_TOI_THIEU:
        loi.append(f"K14 cả quyển đề cương ước ≤ {ca_quyen:.0f} trang (tính chặt {KY_TU_MOI_TRANG_CHAT} ký tự/trang) — "
                   f"hướng dẫn chung mục II: tối thiểu {SO_TRANG_TOI_THIEU} trang")
    return loi


def loi_k14_ban_word(md: str, docx_chu: Optional[str]) -> List[str]:
    """K14 (13/12/2026) — bản Word phải ĐÚNG bố cục nộp: thân dài quá mục tiêu ⇒ bộ xuất Word dời chi tiết sang phụ lục
    «NỘI DUNG CHI TIẾT…»; Word thiếu phụ lục đó (xuất trước khi có bộ dàn trang) hoặc thừa (đề cương đã ngắn lại) ⇒ đỏ.
    Không có bản Word ⇒ K1 đã báo, ở đây im."""
    if docx_chu is None or not re.search(r"^# CHƯƠNG 1\.", md, re.M):
        return []
    import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415 — tránh nạp vòng

    can = bool(KDC.rut_gon_ban_nop(md)[1])
    co = _chuan(KDC.TEN_PHU_LUC_CHI_TIET) in _chuan(docx_chu)
    if can and not co:
        return ["K14 bản Word chưa dàn trang nộp (thân dài quá trần, thiếu phụ lục «" + KDC.TEN_PHU_LUC_CHI_TIET
                + "») — xuất lại Word: tools/khuon_de_cuong_bvqy175.py --study <mã> --xuat-word"]
    if co and not can:
        return ["K14 bản Word mang phụ lục «" + KDC.TEN_PHU_LUC_CHI_TIET + "» mà bản .md không cần dời — Word cũ, "
                "xuất lại: tools/khuon_de_cuong_bvqy175.py --study <mã> --xuat-word"]
    return []



def _nam_xuat_ban(muc: str) -> Optional[int]:
    """Năm xuất bản của một mục: «năm;tập» (bài báo Vancouver); không có thì năm cuối cùng đứng trước DOI/URL/PMID."""
    m = _NAM_TAP_RE.search(muc)
    if m:
        return int(m.group(1))
    truoc = re.split(r"doi:|https?://|PMID", muc, maxsplit=1)[0]
    ds = _NAM_RE.findall(truoc)
    return int(ds[-1]) if ds else None


def loi_k14(md: str, nam: Optional[int] = None) -> List[str]:
    """K14 — đề cương đã theo khuôn hướng dẫn chung (có «# CHƯƠNG 1.») phải đúng cấu trúc và trình bày của khuôn.
    Đề cương cấu trúc cũ ⇒ bỏ qua (rỗng). `nam` = năm của đề cương (mặc định lấy ở dòng «Địa danh, năm» của bìa)."""
    if not re.search(r"^# CHƯƠNG 1\.", md, re.M):
        return []
    import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415 — tránh nạp vòng (bộ chuyển khuôn gọi bộ kiểm này)

    loi: List[str] = []
    dong = md.splitlines()
    h1 = [(so, _chuan(d[2:])) for so, d in enumerate(dong, 1) if re.match(r"^#\s", d)]
    vi_tri: List[Tuple[str, int]] = []
    for nhan, mau in KHUON_THU_TU:
        i = next((k for k, (_so, t) in enumerate(h1) if re.search(mau, t)), None)
        if i is None:
            loi.append(f"K14 thiếu phần «{nhan}» (hướng dẫn chung mục II — cấu trúc theo quy định)")
        else:
            vi_tri.append((nhan, i))
    for (n1, i1), (n2, i2) in zip(vi_tri, vi_tri[1:]):
        if i2 < i1:
            loi.append(f"K14 «{n2}» đứng trước «{n1}» — sai thứ tự cấu trúc của hướng dẫn chung")
    # bìa + bìa phụ (phụ lục 6, 7 của hướng dẫn)
    dau_h1 = h1[0][0] - 1 if h1 else len(dong)
    bia = "\n".join(dong[:dau_h1])
    bia_chuan = _chuan(bia)
    if "ĐỀ CƯƠNG NGHIÊN CỨU" not in bia_chuan:
        loi.append("K14 bìa thiếu dòng «ĐỀ CƯƠNG NGHIÊN CỨU ĐỀ TÀI KHOA HỌC VÀ CÔNG NGHỆ CẤP BỆNH VIỆN»")
    nam_bia = _DIA_DANH_NAM_RE.findall(bia)
    if not nam_bia:
        loi.append("K14 bìa thiếu dòng «Địa danh, năm» (in đậm)")
    if not re.search(r"^\**\s*Phiên bản đề cương\s*:", bia, re.M | re.I):
        loi.append("K14 bìa thiếu dòng «Phiên bản đề cương: …, ngày …» (Hội đồng đòi trên mọi tài liệu nộp)")
    if bia_chuan.count("CHỦ NHIỆM ĐỀ TÀI") < 2 or "CHỦ NHIỆM KHOA" not in bia_chuan:
        loi.append("K14 bìa phụ thiếu khối họ tên và chữ ký của Chủ nhiệm đề tài và Chủ nhiệm khoa")
    if nam is None:
        nam = int(nam_bia[-1]) if nam_bia else datetime.now().year
    # đặt vấn đề: tên đề tài trong ngoặc kép in đậm; mục tiêu ở cuối, đánh số, in nghiêng đậm
    i_dvd = next((so for so, t in h1 if t == "ĐẶT VẤN ĐỀ"), None)
    if i_dvd is not None:
        het = next((so for so, _t in h1 if so > i_dvd), len(dong) + 1)
        dvd = dong[i_dvd:het - 1]
        if not any(re.search(r"“\*\*.+?\*\*”", d) for d in dvd):
            loi.append("K14 đặt vấn đề chưa ghi tên đề tài trong ngoặc kép, in đậm (“**…**”)")
        i_mt = next((k for k, d in enumerate(dvd) if re.match(r"^##\s+MỤC TIÊU", d)), None)
        if i_mt is None:
            loi.append("K14 mục tiêu nghiên cứu phải viết ở cuối phần đặt vấn đề (đề mục «MỤC TIÊU NGHIÊN CỨU»)")
        else:
            muc_tieu = [d for d in dvd[i_mt + 1:] if re.match(r"^\d+\.\s", d)]
            if not muc_tieu:
                loi.append("K14 mục tiêu nghiên cứu chưa đánh số thứ tự")
            for d in muc_tieu:
                if not re.match(r"^\d+\.\s+\*\*\*.+\*\*\*\s*$", d):
                    loi.append(f"K14 mục tiêu «{d[:50]}» chưa in nghiêng, đậm")
                    break
    # tài liệu tham khảo: theo ngôn ngữ, ABC, số liền, ≥ 50% trong 10 năm
    _ngoai, muc = _tach_tltk(md)
    if muc:
        so = sorted(muc)
        if so != list(range(1, len(so) + 1)):
            loi.append("K14 tài liệu tham khảo đánh số không liền từ 1")
        thu_tu = [muc[k] for k in so]
        la_viet = [KDC.la_tieng_viet(v) for v in thu_tu]
        if True in la_viet and False in la_viet and la_viet.index(False) < len(la_viet) - la_viet[::-1].index(True) - 1:
            loi.append("K14 tài liệu tham khảo chưa xếp riêng theo ngôn ngữ (tiếng Việt trước, tiếng nước ngoài sau)")
        else:
            for nhom in ([v for v, t in zip(thu_tu, la_viet) if t], [v for v, t in zip(thu_tu, la_viet) if not t]):
                khoa = [KDC.khoa_tac_gia(v) for v in nhom]
                sai = next((i for i in range(1, len(khoa)) if khoa[i] < khoa[i - 1]), None)
                if sai is not None:
                    loi.append(f"K14 tài liệu tham khảo chưa theo ABC: «{nhom[sai][:40]}» đứng sau "
                               f"«{nhom[sai - 1][:40]}»")
        nam_xb = [_nam_xuat_ban(v) for v in thu_tu]
        co_nam = [x for x in nam_xb if x]
        if co_nam:
            moi = sum(1 for x in co_nam if x >= nam - 9)
            if moi / len(co_nam) < NGUONG_10_NAM:
                loi.append(f"K14 chỉ {moi}/{len(co_nam)} tài liệu tham khảo xuất bản trong 10 năm ({nam - 9}–{nam}) "
                           "— hướng dẫn chung đòi ít nhất 50%")
    # danh mục bảng, biểu ↔ tên bảng/hình trong thân bài
    i_dm = next((so for so, t in h1 if t.startswith("DANH MỤC CÁC BẢNG")), None)
    if i_dm is not None:
        het = next((so for so, _t in h1 if so > i_dm), len(dong) + 1)
        dm = set()
        for d in dong[i_dm:het - 1]:
            m = re.match(r"^\|\s*((?:Bảng|Hình|Biểu đồ|Sơ đồ)\s+[0-9A-Z]+\.\d+)\s*\|", d)
            if m:
                dm.add(m.group(1))
        than = {f"{m.group(1)} {m.group(2)}" for d in dong[het - 1:] for m in [_CHU_THICH_KHUON_RE.match(d)] if m}
        thieu, thua = sorted(than - dm), sorted(dm - than)
        if thieu:
            loi.append(f"K14 danh mục bảng, biểu thiếu: {', '.join(thieu[:6])}")
        if thua:
            loi.append(f"K14 danh mục bảng, biểu có mục không thấy trong thân bài: {', '.join(thua[:6])}")
    return loi


# K19 (22/11/2026 — chốt cuối tham-dinh-dau-ra bắt trên đề cương C1a hai lỗi K1–K17 bỏ sót, cùng gốc «khuôn chép
# nguyên»): «| Khung bảng kết quả | Theo chương 5 |» trỏ tới một chương không có (khuôn chỉ có Chương 1–3; «5» là số
# chương của cấu trúc cũ) và khối ký «VIỆN TRƯỞNG — (Họ tên và chữ ký — nếu Khoa trực thuộc Viện)» chép nguyên lời hướng
# dẫn của khuôn, sai đơn vị thật (Khoa C1a thuộc Trung tâm C1). Bác sĩ 17/11: văn bản nộp đọc như văn bản thật.
_LOI_HUONG_DAN_KHUON_RE = re.compile(r"\([^()\n]*\s[—–-]\s*nếu\s[^()\n]*\)", re.I)
_THAM_CHIEU_CHUONG_RE = re.compile(r"(?<!\w)(?i:chương)\s+(\d+)(?![\d.]?\d)")
_NHAN_KY_CAP_TREN = {"VIỆN TRƯỞNG": "vien", "GIÁM ĐỐC TRUNG TÂM": "trung_tam"}


def loi_k19(md: str, don_vi: str = "") -> List[str]:
    """K19 — dấu vết khuôn và tham chiếu chương: (1) không lời hướng dẫn của khuôn «(… — nếu …)» ngoài danh mục tài liệu
    tham khảo; (2) mọi «chương N» trỏ tới chương có trong văn bản (khuôn: «# CHƯƠNG N.»; cấu trúc cũ: «# N. …»), câu nói
    về khung bảng trỏ đúng chương «Dự kiến kết quả»; (3) đề cương theo khuôn: khối ký thứ ba của bìa phụ khớp đơn vị
    thật — Khoa thuộc Viện ⇒ «VIỆN TRƯỞNG», thuộc Trung tâm ⇒ «GIÁM ĐỐC TRUNG TÂM», trực thuộc bệnh viện ⇒ không có khối
    thứ ba. `don_vi` = đơn vị của chủ nhiệm trong study_meta (ưu tiên); không có thì đọc đơn vị trong chính đề cương;
    không đọc được đơn vị ⇒ không xét (3)."""
    loi: List[str] = []
    dong = md.splitlines()
    khuon = bool(re.search(r"^# CHƯƠNG 1\.", md, re.M))
    mau_chuong = r"^#\s+CHƯƠNG\s+(\d+)\.\s*(.*)$" if khuon else r"^#\s+(\d+)\.\s+(.*)$"
    chuong = {m.group(1): _chuan(m.group(2)) for d in dong for m in [re.match(mau_chuong, d)] if m}
    chuong_kq = next((n for n, t in chuong.items() if "DỰ KIẾN KẾT QUẢ" in t), None)
    ngoai, _muc = _tach_tltk(md)
    for so, d in ngoai:
        if d.startswith("#"):
            continue
        m_hd = _LOI_HUONG_DAN_KHUON_RE.search(d)
        if m_hd:
            loi.append(f"K19 dòng {so}: còn lời hướng dẫn của khuôn «{m_hd.group(0)[:70]}» — văn bản nộp chỉ ghi điều "
                       "đã xác định theo hồ sơ")
        if not chuong:
            continue
        for m in _THAM_CHIEU_CHUONG_RE.finditer(d):
            if m.group(1) not in chuong:
                loi.append(f"K19 dòng {so}: «{m.group(0)}» trỏ tới chương không có (văn bản có chương "
                           f"{', '.join(sorted(chuong, key=int))})")
            elif chuong_kq and m.group(1) != chuong_kq and re.search(r"(?i)khung bảng", d):
                loi.append(f"K19 dòng {so}: khung bảng kết quả nằm ở chương {chuong_kq}, không phải «{m.group(0)}»")
    if not khuon:
        return loi
    import goi_bao_ve_hoi_dong as GB  # noqa: PLC0415
    import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415 — tránh nạp vòng (bộ chuyển khuôn gọi bộ kiểm này)

    dau_h1 = next((i for i, d in enumerate(dong) if re.match(r"^#\s", d)), len(dong))
    co = {loai for d in dong[:dau_h1] for nhan, loai in _NHAN_KY_CAP_TREN.items() if d.strip() == f"**{nhan}**"}
    mh = KDC.trich_thong_tin(dong, GB.doc_muc(dong))
    loai, ten = KDC.don_vi_cap_tren(don_vi, mh.don_vi, "\n".join(KDC._dong_co_quan(dong)))
    if loai == "khong_ro":
        return loi
    if loai in KDC.KY_CAP_TREN and loai not in co:
        loi.append(f"K19 bìa phụ thiếu khối ký «{KDC.KY_CAP_TREN[loai]}» — hồ sơ khai Khoa thuộc «{ten}»")
    for x in sorted(co - {loai}):
        noi = f"Khoa thuộc «{ten}»" if ten else "Khoa trực thuộc bệnh viện"
        loi.append(f"K19 bìa phụ có khối ký «{KDC.KY_CAP_TREN[x]}» nhưng hồ sơ khai {noi} — khối ký theo đơn vị thật "
                   "(sửa: khuon_de_cuong_bvqy175.py --study <mã> --ghi)")
    return loi


def loi_k17(md: str, thiet_ke: str, bien_the: Optional[str] = None) -> List[str]:
    """K17 (21/11/2026, bác sĩ: «từng tiêu chuẩn trong từng cấu trúc đề cương phải đạt tiêu chuẩn», cho MỌI thiết kế) —
    đề cương nộp phải đủ yếu tố của từng mục phương pháp/kế hoạch của MỌI chuẩn áp dụng cho thiết kế — danh sách
    sống là `kiem_chuan_de_cuong_theo_muc.chuan_ap_dung` (chuẩn cơ sở theo mã thiết kế, chuẩn Việt Nam TT43/2024 +
    Luật 91/2025, chuẩn có điều kiện như COSMIN/RECORD/CROSS/phần mở rộng CONSORT, chuẩn của biến thể); không chép
    danh sách vào đây vì nó đổi theo từng đợt thêm chuẩn (22/11/2026 — gỡ tập miễn chặn «chờ bộ sinh phủ»). Bộ đo ở
    `kiem_chuan_de_cuong_theo_muc.py`; so khớp trên dòng logic — ngắt dòng cứng giữa đoạn không làm thiếu giả
    (02/12/2026, `phang_hoa_ngat_dong`).

    Hai loại «chưa đo được» (đo sống 02/12/2026): chuẩn CƠ SỞ của thiết kế chưa đo (`chuan_co_so_chua_do` — hiện còn
    TREND 2004 trong `TC.CHUAN_CHUA_CO_VAN_BAN` trừ biến thể trước–sau đã kiểm chứng (`TC.DA_KIEM_CHUNG_THEO_BIEN_THE`,
    05/12/2026), mã thiết kế ngoài bảng, chuẩn biến thể chưa có nguồn bảng gốc, ISPOR
    BIA GPP II 2014 khi thay CHEERS làm chuẩn của đề tài chỉ phân tích tác động ngân sách) là LỖI — không báo đạt;
    SQUIRE 2.0 và CARE 2013 đã đo từ 22/11/2026. Chuẩn KÈM THEO có điều kiện chưa đo (vd ISPOR BIA bên cạnh CHEERS)
    và mục thiếu của chuẩn đã đối chiếu nhưng chưa bật chặn (`TC.CHUAN_DA_DOI_CHIEU_CHUA_CHAN`, hiện rỗng) chỉ CẢNH
    BÁO (`canh_bao_k17`, in ⚠ kèm) — không tính là đạt.

    Chặn MỌI đề cương nộp, cả bản nháp cấu trúc cũ 1–7 (21/11/2026): trước đó chỉ chặn bản theo khuôn «# CHƯƠNG 1.»
    (cùng điều kiện K14) vì bộ sinh còn tạo đề cương thiếu ~50 mục chuẩn trên 8 giả lập; nay bộ sinh dựng từng mục từ
    quyết định đã chốt và 8 thiết kế giả lập đạt K17, nên bản nháp cũng phải đạt trước khi đến tay Hội đồng. Dòng còn ô
    trống «………» không làm bằng chứng cho yếu tố nào (`kiem_chuan_de_cuong_theo_muc.o_trong_quanh`).

    `bien_the` (02/12/2026): mã biến thể thiết kế (`gate_params.G1.bien_the_thiet_ke.ma`) — chuẩn báo cáo riêng của
    biến thể (CONSORT-SW, PRIOR, STROBE-MR…) đo như chuẩn cơ sở; chuẩn chưa có nguồn bảng gốc ⇒ «chưa đo được» (lỗi)."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return KCM.loi_k17(md, thiet_ke, bien_the)


def loi_k9(out_dir: Path, md: str, thiet_ke: str) -> List[str]:
    """K9 — biểu bảng của chương «Dự kiến kết quả» (luật và chuẩn ở `khung_bieu_bang`)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import khung_bieu_bang as KBB  # noqa: PLC0415

    bt = ""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
        mt = ((meta.get("gate_params") or {}).get("G1") or {}).get("objectives") or []
        so_mt = len([x for x in (mt if isinstance(mt, list) else [mt]) if str(x).strip()])
        bt = str(BTTK.khoi(meta).get("ma") or "")
    except (OSError, ValueError, AttributeError):
        so_mt = 0
    return KBB.kiem_bieu_bang(md, thiet_ke, so_mt, goc=Path(out_dir), bien_the=bt)


def canh_bao_k17(out_dir: Path, study: str) -> List[str]:
    """Cảnh báo K17 không chặn nộp (chuẩn chờ bộ sinh phủ / chưa đối chiếu bảng gốc) — in kèm, không đổi mã thoát."""
    md_p = Path(out_dir) / (TEN.format(study=study) + ".md")
    md = _doc(md_p) if md_p.is_file() else None
    if md is None:
        return []
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return KCM.canh_bao_k17(md, _thiet_ke(Path(out_dir)), KCM.bien_the_cua(Path(out_dir)))


def canh_bao_phap_ly(out_dir: Path, study: str) -> List[str]:
    """Cảnh báo văn bản pháp luật mới (22/12/2026: các luật sửa Luật 15/2023/QH15, Nghị định 330/2026; 23/12/2026: Luật
    Dữ liệu 60/2024/QH15, danh mục dữ liệu cốt lõi, quan trọng, Thông tư 230/2026/TT-BQP) — in kèm, không chặn nộp,
    không đổi mã thoát. Danh sách và căn cứ: `can_cu_dao_duc.py`."""
    md_p = Path(out_dir) / (TEN.format(study=study) + ".md")
    md = _doc(md_p) if md_p.is_file() else None
    if md is None:
        return []
    import can_cu_dao_duc as CCDD  # noqa: PLC0415

    return [f"Pháp lý: {d}" for d in CCDD.canh_bao_van_ban_moi(md) + CCDD.canh_bao_tt_230_bqp(md)
            + CCDD.canh_bao_luat_du_lieu(md)]


def loi_k20(out_dir: Path, study: str, loi_truoc: List[str]) -> List[str]:
    """K20 — ô 🔴 của ma trận 8 nguyên tắc do phép đo ngoài K1–K19 (chặn). ⚪ chỉ báo ở `canh_bao_k20`."""
    import tam_nguyen_tac_de_cuong as TNT  # noqa: PLC0415

    return TNT.loi_k20(out_dir, study, loi_truoc)


def loi_k21(out_dir: Path, study: str) -> List[str]:
    """K21 — đang trình mà sổ đọc từng đơn vị chưa phủ 100% bản hiện hành hoặc còn đơn vị «sua» (chặn)."""
    import so_doc_de_cuong as SDD  # noqa: PLC0415

    return SDD.loi_k21(out_dir, study)


def canh_bao_k20_k21(out_dir: Path, study: str) -> List[str]:
    """Cảnh báo không chặn: trục tổng 5 tiêu chí + số ô ⚪ (K20), tỷ lệ phủ sổ đọc khi chưa trình (K21)."""
    import so_doc_de_cuong as SDD  # noqa: PLC0415
    import tam_nguyen_tac_de_cuong as TNT  # noqa: PLC0415

    return TNT.canh_bao_k20(out_dir, study) + SDD.canh_bao_k21(out_dir, study)


def canh_bao_k23(out_dir: Path, study: str) -> List[str]:
    """K23 — phần Đặt vấn đề và Tổng quan đã đủ chưa (`do_tong_quan_de_cuong`): chỉ NHẮC, không giữ cổng."""
    import do_tong_quan_de_cuong as DTQ  # noqa: PLC0415

    return DTQ.canh_bao(DTQ.do_de_tai(Path(out_dir), study))


def loi_k22(md: str) -> List[str]:
    """K22 — điền sai kiểu (chốt chung `quet_dien_sai_kieu.quet`, dùng cho đề cương nộp lẫn bản thảo tạp chí)."""
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

    return [f"K22 {x}" for x in QDSK.quet(md)]


def kiem(out_dir: Path, study: str) -> List[str]:
    """Danh sách lỗi của bản đề cương nộp Hội đồng (rỗng = đạt). Thiếu tệp `.md` ⇒ một lỗi K1."""
    out_dir = Path(out_dir)
    md_p = out_dir / (TEN.format(study=study) + ".md")
    docx_p = out_dir / (TEN.format(study=study) + ".docx")
    loi: List[str] = []
    if not md_p.is_file():
        return [f"K1 chưa có {md_p.name}"]
    md = _doc(md_p)
    if md is None:
        return [f"K1 không đọc được {md_p.name}"]
    docx_chu = _chu_docx(docx_p) if docx_p.is_file() else None
    if docx_chu is None:
        loi.append(f"K1 thiếu hoặc hỏng {docx_p.name} (xuất lại: tools/sinh_de_cuong_nop_hoi_dong.py --ghi)")

    de_muc = [(len(m.group(1)), m.group(2)) for m in _DE_MUC_RE.finditer(md)]
    if docx_chu is not None:
        chu = _chuan(docx_chu)
        thieu = [dm for cap, dm in de_muc if cap == 1 and _chuan(dm) not in chu]
        if thieu:
            loi.append(f"K2 bản Word không khớp bản .md — thiếu đề mục: {'; '.join(thieu[:3])} (xuất lại Word)")
        if _pmid(md) != _pmid(docx_chu):
            loi.append("K2 bản Word không khớp bản .md — tập PMID khác nhau (xuất lại Word)")

    tat_ca_de_muc = " | ".join(_chuan(dm) for _, dm in de_muc)
    tk = _thiet_ke(out_dir)
    for nhan, tu in CHUONG_BAT_BUOC:
        if tk in KHONG_CAN_DONG_Y and nhan.startswith("phụ lục bản thông tin"):
            continue
        if not any(t in tat_ca_de_muc for t in tu):
            loi.append(f"K3 thiếu chương/mục «{nhan}»")

    chuong = ""
    for so, dong in enumerate(md.splitlines(), 1):
        m = _DE_MUC_RE.match(dong)
        if m and len(m.group(1)) == 1:
            chuong = _chuan(m.group(2))
        sach = G10._DOI_URL_RE.sub(" ", dong)
        for bt, nhan in _KY_HIEU_NOI_BO:
            # 19/11/2026: «G4 (eGFR 15–29)» là giai đoạn eGFR theo KDIGO, không phải mã cổng — chỉ miễn khi chính dòng
            # đó nói eGFR (khung biểu bảng luôn ghi kèm khoảng eGFR cho các mức G1–G5).
            if nhan == "mã cổng G0/G4–G10" and re.search(r"eGFR", sach):
                continue
            if bt.search(sach):
                loi.append(f"K4 dòng {so}: {nhan}")
                break
        if not chuong.startswith("PHỤ LỤC") and not dong.lstrip().startswith("|"):
            ten = _TEN_BIEN_RE.findall(sach)
            if ten:
                loi.append(f"K4 dòng {so}: tên biến trong văn xuôi ({', '.join(ten[:2])}) — dồn về bảng/phụ lục")

    try:
        g3 = json.loads((out_dir / "G3_checkpoint.json").read_text(encoding="utf-8"))
        n = g3.get("confirmed_n") if g3.get("confirmed_n") not in (None, "") else g3.get("n_adjusted")
        n = int(n)
    except (OSError, ValueError, TypeError, AttributeError):
        n = None
    if n is None:
        loi.append("K5 không đọc được cỡ mẫu đã chốt từ G3_checkpoint.json — không đối chiếu được")
    elif not any(re.search(rf"(?<![\d.,]){re.escape(s)}(?![\d])", md) for s in _dinh_dang_n(n)):
        loi.append(f"K5 cỡ mẫu đã chốt ở G3 ({n}) không xuất hiện trong đề cương nộp")
    # F2 (16/10/2026, diễn tập C1a): đề cương nộp dùng DE 1,78 / N tối thiểu 808 (có hệ số biến thiên cỡ cụm) trong khi
    # G3 ghi DE 1,38 / 626 — K5 cũ chỉ so N chốt nên không thấy. Nay DE và N tối thiểu của G3 cũng phải có mặt.
    if n is not None:
        de = g3.get("design_effect") if isinstance(g3, dict) else None
        n_min = g3.get("n_adjusted") if isinstance(g3, dict) else None
        if isinstance(de, (int, float)) and float(de) > 1:
            dang = {f"{float(de):.2f}", f"{float(de):.2f}".replace(".", ",")}
            if not any(re.search(rf"(?<![\d.,]){re.escape(x)}(?![\d])", md) for x in dang):
                loi.append(f"K5 hiệu ứng thiết kế G3 (DE {float(de):.2f}) không xuất hiện trong đề cương nộp — "
                           "đề cương dùng con số khác G3? Đồng bộ hai bên (chạy lại G3 hoặc sửa đề cương)")
        if isinstance(n_min, (int, float)) and int(n_min) != n:
            if not any(re.search(rf"(?<![\d.,]){re.escape(x)}(?![\d])", md) for x in _dinh_dang_n(int(n_min))):
                loi.append(f"K5 cỡ mẫu tối thiểu G3 ({int(n_min)}) không xuất hiện trong đề cương nộp")

    pm = _pmid(md)
    if pm:
        try:
            rc = json.loads((out_dir / "A12_RETRACTION_RECEIPT.json").read_text(encoding="utf-8"))
            da_kiem = {str(x) for x in rc.get("pmids_checked") or []}
            sach_rc = rc.get("all_clean") is True
        except (OSError, ValueError, AttributeError):
            da_kiem, sach_rc = set(), False
        chua = sorted(pm - da_kiem)
        if chua:
            loi.append(f"K6 {len(chua)} PMID chưa có trong biên nhận A12: {', '.join(chua[:6])} — chạy "
                       "check_citations.py --study với hợp PMID của bản lắp và bản nộp")
        elif not sach_rc:
            loi.append("K6 biên nhận A12 chưa ghi all_clean=true")

    for so, dong in enumerate(md.splitlines(), 1):
        if G10._PLACEHOLDER_RE.search(dong):
            loi.append(f"K7 dòng {so}: nhãn ô trống [CẦN…]/<…>")
    loi.extend(loi_k8(md))
    loi.extend(loi_k9(out_dir, md, tk))
    loi.extend(loi_k10(md))
    loi.extend(loi_k11(md))
    loi.extend(loi_k12(md))
    loi.extend(loi_k13(out_dir, md))
    loi.extend(loi_k13_nlm(md, out_dir))
    loi.extend(loi_k14(md))
    qd_k14 = cho_qua_muc_tieu(out_dir, study)
    qd_dvd = cho_qua_dat_van_de(out_dir, study)
    loi.extend(loi_k14_do_dai(md, _bam(qd_k14, "bam_muc_tieu"), _bam(qd_dvd, "bam_dat_van_de")))
    loi.extend(loi_k14_ban_word(md, docx_chu))
    loi.extend(loi_k15(md))
    loi.extend(loi_k16(out_dir, md))
    import kiem_chuan_de_cuong_theo_muc as _KCM  # noqa: PLC0415

    loi.extend(loi_k17(md, tk, _KCM.bien_the_cua(out_dir)))
    try:
        import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415

        dv = KDC.don_vi_ho_so(json.loads((out_dir / "study_meta.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        dv = ""
    loi.extend(loi_k19(md, dv))
    loi.extend(loi_k22(md))
    if G10._co_lien_lac_ca_nhan(md) or (docx_chu is not None and G10._co_lien_lac_ca_nhan(docx_chu)):
        loi.append("K7 có email/số điện thoại — PII liên lạc để dòng chấm cho PI điền tay ngoài hệ thống")
    loi.extend(loi_k21(out_dir, study) + loi_k20(out_dir, study, loi))
    return loi


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm bản đề cương nộp Hội đồng (G10-T4).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cho-qua-muc-tieu", action="store_true",
                    help="GHI NGUYÊN VĂN quyết định cho qua (TQ-03) của bác sĩ cho luật số mục tiêu K14")
    ap.add_argument("--cho-qua-dat-van-de", action="store_true",
                    help="GHI NGUYÊN VĂN quyết định cho qua (TQ-03) của bác sĩ cho luật độ dài đặt vấn đề K14")
    ap.add_argument("--ma", default="", help="mã người quyết định (cùng --cho-qua-…)")
    ap.add_argument("--loi", default="", help="nguyên văn lời bác sĩ (cùng --cho-qua-…)")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    if a.cho_qua_muc_tieu:
        try:
            sk = ghi_cho_qua_muc_tieu(out_dir, a.study, a.ma, a.loi)
        except ValueError as exc:
            print(f"✗ không ghi: {exc}")
            return 2
        print(f"✓ đã ghi quyết định cho qua K14 số mục tiêu (TQ-03) — sự kiện #{sk['stt']}, "
              f"{sk['chi_tiet']['so_muc_tieu']} mục tiêu, băm {sk['chi_tiet']['bam_muc_tieu'][:12]}")
        return 0
    if a.cho_qua_dat_van_de:
        try:
            sk = ghi_cho_qua_dat_van_de(out_dir, a.study, a.ma, a.loi)
        except ValueError as exc:
            print(f"✗ không ghi: {exc}")
            return 2
        print(f"✓ đã ghi quyết định cho qua K14 độ dài đặt vấn đề (TQ-03) — sự kiện #{sk['stt']}, ước "
              f"{sk['chi_tiet']['trang_uoc']} trang, băm {sk['chi_tiet']['bam_dat_van_de'][:12]}")
        return 0
    loi = kiem(out_dir, a.study)
    canh = (canh_bao_k20_k21(out_dir, a.study) + canh_bao_k17(out_dir, a.study)
            + canh_bao_k23(out_dir, a.study) + canh_bao_phap_ly(out_dir, a.study))
    qd_k14 = cho_qua_muc_tieu(out_dir, a.study)
    if qd_k14 and not any(d.startswith("K14 có ") for d in loi):
        canh.append(f"K14 số mục tiêu: bác sĩ cho qua (TQ-03) lúc {qd_k14.get('luc')} — «{qd_k14.get('ly_do')}»")
    qd_dvd = cho_qua_dat_van_de(out_dir, a.study)
    if qd_dvd and not any(d.startswith("K14 đặt vấn đề") for d in loi):
        canh.append(f"K14 độ dài đặt vấn đề: bác sĩ cho qua (TQ-03) lúc {qd_dvd.get('luc')} — «{qd_dvd.get('ly_do')}»")
    ket: Dict[str, Any] = {"study": a.study, "dat": not loi, "loi": loi, "canh_bao": canh}
    if a.json:
        print(json.dumps(ket, ensure_ascii=False, indent=2))
    else:
        print(f"Đề cương nộp Hội đồng — {a.study}: {'ĐẠT' if not loi else f'{len(loi)} lỗi'}")
        for d in loi:
            print(f"  ✗ {d}")
        for d in canh:
            print(f"  ⚠ {d}")
        print("Cần bác sĩ kiểm chứng.")
    if loi and loi[0].startswith("K1 chưa có"):
        return 2
    return 0 if not loi else 1


if __name__ == "__main__":
    raise SystemExit(main())
