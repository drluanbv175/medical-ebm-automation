#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ban_nop_g7.py — BẢN SẠCH gửi tạp chí của bản thảo G7 và tệp Word đi kèm.

Vì sao (23/12/2026, đọc sản phẩm giả lập như một phản biện của tạp chí): tệp Word `G7_A8_MANUSCRIPT_<mã>.docx` chỉ được
dựng một lần lúc sinh khung, nên khi bản .md đã viết xong thì Word vẫn là bản nháp đầy ô [CẦN…] — đúng tệp người dùng mở
để gửi tạp chí. Bản .md là bản TRUY NGUYÊN (mang tên tệp G6, mã phân tích, PMID để cổng đối chiếu từng số), không phải
bản cho phản biện đọc.

Công cụ này dựng bản sạch từ .md (KHÔNG sửa .md, KHÔNG đổi số liệu hay nội dung khoa học):
- bỏ tên tệp máy, mã phân tích, mã cổng, tên biến máy; mã nhóm đổi thành tên nhóm của từ điển G5;
- PMID trong thân đổi thành số tham khảo; danh mục đánh số theo thứ tự xuất hiện, tài liệu không được dẫn thì không in
  (khuyến cáo ICMJE về tài liệu tham khảo) và được liệt kê để người viết biết;
- nhãn tóm tắt và tiêu đề mục bằng tiếng Việt;
- chi tiết phân nhóm, độ nhạy và hình phụ chuyển sang «Kết quả bổ sung»; phần chính giữ bảng tổng hợp của bản diễn giải
  G6 (mỗi ước lượng một dòng, kèm khoảng tin cậy).
Con số chỉ đổi cách trình bày khoảng («-0,31–-0,01» thành «-0,31 đến -0,01»); `so_mat` liệt kê số nào của bản .md không
còn trong bản sạch để cổng G7 chặn.

Dùng (chạy sau `go_khung_ban_thao_g7.py --ap-dung`, lệnh đó tự gọi):
  python3 tools/ban_nop_g7.py --study <mã> [--ghi | --so-word]
`--so-word` liệt kê chỗ người viết đã sửa thẳng trong tệp Word để đưa vào bản .md; `--ghi` không làm mất chỗ sửa đó: tệp
Word có chữ khác lúc máy dựng được giữ lại dưới tên `.bak-<giờ>.docx`.
Mã thoát: 0 Word khớp bản .md (hoặc vừa ghi) · 1 Word chưa khớp · 2 không thấy bản thảo.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import itertools
import json
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
from bisect import bisect_left, bisect_right
from contextlib import contextmanager
from datetime import datetime
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import bang_hinh_ban_nop as BH  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import placeholder_contract as PC  # noqa: E402
import quet_dien_sai_kieu as QDSK  # noqa: E402

NHAN_TOM_TAT = {
    "Background": "Đặt vấn đề", "Objective": "Mục tiêu", "Design": "Thiết kế", "Setting": "Địa điểm và thời gian",
    "Participants": "Đối tượng", "Intervention/Exposure": "Can thiệp/phơi nhiễm", "Outcomes": "Kết cục",
    "Intervention": "Can thiệp", "Exposure": "Phơi nhiễm",
    "Results": "Kết quả", "Conclusions": "Kết luận", "Registration": "Đăng ký", "Keywords": "Từ khoá",
    "Eligibility criteria": "Tiêu chuẩn chọn", "Information sources": "Nguồn thông tin", "Funding": "Tài trợ",
    "Synthesis methods": "Phương pháp tổng hợp", "Risk of bias": "Nguy cơ sai lệch", "Limitations": "Hạn chế",
    "Included studies": "Nghiên cứu được đưa vào", "Allocation": "Cách phân bổ", "Clusters": "Cụm",
    "Crossover design": "Thiết kế bắt chéo", "Stepped-wedge design": "Thiết kế bậc thang",
    "Data source": "Nguồn dữ liệu", "Model development": "Xây dựng mô hình",
    "Numbers analysed": "Số người được phân tích", "Economic evaluation": "Đánh giá kinh tế",
    "Numbers randomised and analysed": "Số người được phân bổ và được phân tích",
    "Budget impact": "Tác động ngân sách", "Phenomenon of interest": "Hiện tượng nghiên cứu",
    "Index test": "Xét nghiệm đánh giá", "Predictors": "Yếu tố dự báo", "Harms": "Tác hại",
}
#: tổng quan đếm nguồn hoặc nghiên cứu, không đếm người tham gia (PRISMA 2020 mục 16; PRISMA-ScR mục 14)
_TONG_QUAN = (
    (re.compile(r"^\*\*Tuyển chọn người tham gia(?=:?\*\*)", re.M), "**Tuyển chọn {dv}"),
    (re.compile(r"^Số người được phân tích(?=: )", re.M), "Số {dv} được phân tích"),
    (re.compile(r"\bSơ đồ luồng người tham gia/nghiên cứu\b"), "Sơ đồ luồng chọn {dv}"),
)
#: 24/12/2026: bài mà đơn vị đếm là khu vực, SNP hoặc điểm thời gian (`run_g7_auto.don_vi_dem_g7`): các câu khuôn nói
#: «người» trong khi số là số khu vực («Số người được phân tích: 290» cho 290 khu vực)
_DON_VI_KHAC_NGUOI = (*_TONG_QUAN,
                      (re.compile(r"\bĐặc điểm nền người tham gia(?= \(N = )"), "Đặc điểm {dv}"),
                      (re.compile(r"\bsố người \(phần trăm\) của mức nêu"), "số {dv} (phần trăm) của mức nêu"),
                      (re.compile(r"\bphần trăm tính trên số người có dữ liệu"),
                       "phần trăm tính trên số {dv} có dữ liệu"))
#: tên mô hình của tóm tắt G6 → cách gọi trong bài báo
TEN_MO_HINH = {
    "logistic": "hồi quy logistic", "logistic_mi": "hồi quy logistic sau gán đa trị",
    "poisson_robust_hc0": "hồi quy Poisson với sai số chuẩn vững",
    "poisson_hc0_mi": "hồi quy Poisson với sai số chuẩn vững sau gán đa trị",
    "poisson_cluster_mi": "hồi quy Poisson với sai số chuẩn vững theo cụm sau gán đa trị",
    "linear": "hồi quy tuyến tính", "linear_mi": "hồi quy tuyến tính sau gán đa trị", "cox": "hồi quy Cox",
    "cox_mi": "hồi quy Cox sau gán đa trị",
    "poisson_robust_cluster": "hồi quy Poisson với sai số chuẩn vững theo cụm",
    "logistic_dk": "hồi quy logistic có điều kiện", "logistic_dk_mi": "hồi quy logistic có điều kiện sau gán đa trị",
    "ordinal_logit_po": "hồi quy logistic thứ tự (tỷ số chênh tỷ lệ)",
    "partial_po": "hồi quy logistic thứ tự (tỷ số chênh tỷ lệ một phần)",
    "linear_sensitivity": "hồi quy tuyến tính (phân tích độ nhạy)",
    "firth_dk": "hồi quy logistic có điều kiện với phạt Firth",
}


def _ha_dau(cum: Any) -> str:
    """Hạ chữ đầu để ghép vào giữa câu, giữ chữ viết tắt («HbA1c», «RoB 2»)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(cum)


def _duoi_ten_mo_hinh(truoc: str, ma: str) -> str:
    """Tên mô hình nối sau tiêu đề bảng. 25/12/2026: tiêu đề «Mô hình đa biến Poisson sai số chuẩn vững …» còn nối thêm
    «hồi quy Poisson với sai số chuẩn vững» — tiêu đề đã nêu mô hình thì chỉ nối phần nó chưa nói (theo cụm, sau gán đa
    trị)."""
    ten = TEN_MO_HINH.get(ma, ma.replace("_", " "))
    goc = "hồi quy Poisson với sai số chuẩn vững"
    if ten.startswith(goc) and re.search(r"Poisson sai số", truoc):
        them = [x for x in ("theo cụm", "sau gán đa trị") if x in ten[len(goc):] and x not in truoc]
        return "" if not them else " — " + ", ".join(f"sai số chuẩn {x}" if x == "theo cụm" else x for x in them)
    return f" — {ten}"


_CHEP_TU = re.compile(r"^\*[^*]*\b[Cc]hép (?:nguyên văn )?từ (?:chỉ mục|tóm tắt|sổ)[^*]*\*\s*$")
_DONG_MAY = re.compile(r"^\*(?:Số liệu đã vẽ:|Bảng 1 gồm đúng các biến nền G6|Bảng 1 có \d+ biến — tự sinh|"
                       r"Bảng kiểm chấm lại tự động)|"
                       r"^Định dạng theo hướng dẫn tác giả:|^Cần bác sĩ kiểm chứng\.?\s*$")
#: «n < 5»: số người của chính phân tích cũng qua quy tắc ô nhỏ
_TIEU_DE_PT = re.compile(r"^\*\*`([A-Za-z0-9_]+)`\*\*(?: \(SAP §[^)]*\))? — (.+?) — `G6_[^`]+`"
                         r"(?:, n (= [\d.]+(?: [^\d,]+, [\d.]+ [^\d,]+?)?|< \d+))?\s*$")
#: dòng tiêu đề của một phân tích ở bản sạch: «**Tên** (n = 385)», «**Tên** (n < 5)»
_CO_SO_NGUOI = re.compile(r"\*\* \(n [=<] ")
#: 24/12/2026: dòng kiểm quy trình định tính mở bằng mã phân tích, không có tên tệp bảng ở cuối
_TIEU_DE_ID = re.compile(r"^\*\*`[A-Za-z0-9_]+`\*\*(?: \(SAP §[^)]*\))? — ([^:`]+): ")
#: số mục của bảng kiểm báo cáo trong tiêu đề chỉ giúp người soạn đối chiếu; bảng kiểm kèm bài đã có cột mục
_TEN_CHUAN = (r"(?:CONSORT|STROBE|STREGA|STARD|TRIPOD|PRISMA|SRQR|COREQ|GRAMMS|CHEERS|RECORD|TREND|CARE|ACCORD|TARGET|"
              r"SQUIRE|StaRI|GRRAS|PRIOR|CENT|CROSS|COSMIN|SAGER|GRIPP2|ROB-ME)(?:-[A-Z][A-Za-z]*|\+AI)?"
              r"(?: (?:mở rộng )?(?:giai thừa|bắt chéo|bậc thang|cụm|thí điểm|không kém hơn))?(?: (?:\d{4}|2\.0))?")
_SO_MUC = r"[MR]?\d{1,2}(?:\.\d{1,2})?[a-z]?(?:(?:/|–|, | và )[MR]?\d{1,2}[a-z]?)*"
#: 26/12/2026: «**Dữ liệu thường quy (RECORD 2015):**», «**Trình bày ca (CARE 2013 mục 5–10):**» còn ở 18/50 bài vì mẫu
#: cũ đòi chữ «mục» và thiếu mười ba tên chuẩn
_MUC_CHUAN = re.compile(rf" \((?:{_TEN_CHUAN}(?![\w-])[^()]*|mục {_SO_MUC})\)(?=:?\*)|"
                        rf" — {_TEN_CHUAN} mục {_SO_MUC}(?=:?\*)")
#: 24/12/2026 (đọc bài liên quan di truyền): số mục của bảng kiểm nằm giữa câu văn: «(STREGA 2009 mục 8b)», «(mục 12g)»
_MUC_CHUAN_CAU = (
    re.compile(rf" \((?:ghi rõ theo )?{_TEN_CHUAN} mục {_SO_MUC}(?: cho [^()]*)?\)"),
    re.compile(r" \(mục \d{1,2}[a-z]\)"),
    re.compile(rf"(?<=[^\s(])[,;] {_TEN_CHUAN} (?:mục )?\d{{1,2}}[a-z]?(?=\))"),
    re.compile(rf"(?<=\(){_TEN_CHUAN} mục {_SO_MUC}; "),
    re.compile(r"(?<=[ -][12]\d\d\d), hộp \d{1,2}(?=\))"),
)
_MUC_DAM = re.compile(r"^(\*\*)§\d+[a-z]?\s+")
_NGOAC_ANH = re.compile(r" \((?:Literature context|Mechanistic interpretation|Strengths|Limitations|Implications|Bias|"
                        r"COI|Vancouver format|SAP)\)")
_XOA = (
    re.compile(r"\s*\(G\d+(?:, xem §\d+[a-z]?)?\)"),
    re.compile(r"\s*\((?:xem )?§\d+[a-z]?\)"),
    re.compile(r"\s*\(G6 tự sinh[^)]*\)"),
    re.compile(r"\s*\(xem (?:thiết kế G1|Phụ lục[^)]*)\)"),
    re.compile(r"\s*\(chi tiết xem [^)]*checkpoint\)"),
    re.compile(r"\s*\(SAP(?: đã khoá)? §\d+[a-z]?(?:[^()]*)?\)"),
)
_PMID_NGOAC = re.compile(r"\s*\(\s*PMID:?\s*\d{6,9}(?:\s*[;,]\s*(?:PMID:?\s*)?\d{6,9})*\s*\)")
_PMID_LE = re.compile(r"[,;]?\s*\bPMID:?\s*(\d{6,9})\b")
#: «…, PMID 11111111, 22222222)»: mã thứ hai không có chữ PMID đứng trước nên từng ở lại bài thành một số trơ
_PMID_DAY = re.compile(r"(\bPMID:?\s*\d{6,9})((?:\s*[,;]\s*\d{6,9}\b)+)")
_TLTK_DONG = re.compile(r"^\[(\d+)\]\s+(.*)$")
_TRICH = re.compile(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]")
_KHOANG_AM = re.compile(r"(-\d[\d.]*(?:,\d+)?)–(-?\d[\d.]*(?:,\d+)?)|(\d[\d.]*(?:,\d+)?)–(-\d[\d.]*(?:,\d+)?)")
#: câu chỉ có ích cho người vận hành hệ, không phải nội dung khoa học của bài
_CAU_NOI_BO = (
    # 25/12/2026: dấu chấm hàng nghìn («14.778») không phải hết câu
    re.compile(r"\s*Công thức của mã thiết kế chuỗi (?:[^.]|\.(?=\d))*?— chỉ để đối chiếu, không dùng cho thiết kế này"
               r"[.,]?"),
    # 24/12/2026: tham số của công thức một tỷ lệ, bài đồng thuận hai phép đo không dùng tới
    re.compile(r", với tỷ lệ ước tính = [\d,]+ \((?:[^()]|\([^()]*\))*chỉ để đối chiếu(?:[^()]|\([^()]*\))*\)"),
    re.compile(r" qua công cụ phân tích của hệ thống"),
    re.compile(r"\s*(?<=[.;]) ?Biến `[^`]+`;?(?=\s|$)"),
    re.compile(r" \(nhãn từ từ điển G5\)"),
    re.compile(r" — G6(?=\))"),
    re.compile(r" \((?:bootstrap )?như G6\)"),
    re.compile(r"; giá trị chép từ dữ liệu đã khoá qua G6, mã lựa chọn đổi sang nhãn từ điển G5"),
    re.compile(r"; phiên bản thực chạy ghi trong tóm tắt G6"),
    re.compile(r" \(số từ [^()]*, đã kiểm số học\)"),
    re.compile(r" \| trạng thái do K18 chấm trên bản thảo"),
    re.compile(r"(?<=đã báo cáo) theo K18"),
    re.compile(r"(?<=\| )đạt trên bản thảo này(?= \|)"),
    re.compile(r" \(biến và lý do chọn theo phần phân tích đa biến của SAP đã khoá\)"),
    re.compile(r" cố định trong công cụ [\w/]+\.py"),
    re.compile(r" \(bộ máy [a-z0-9_]+\)"),
    re.compile(r" ở mục §\d+[a-z]?(?= của kế hoạch phân tích)"),
    re.compile(r"(?<=định trước) ở §\d+[a-z]?"),
    re.compile(r"(?<=phép kiểm \()G6; "),
    re.compile(r"(?<=\(cỡ mẫu) G3(?= tính theo cụm\))"),
    re.compile(r"(?<=cảnh báo số cụm) của G6"),
    re.compile(r" \(G\d+_[\w.]+\)"),
    # 24/12/2026 (đọc bài liên quan di truyền, bài ca tự đối chứng): câu của máy còn nhắc khâu phân tích
    re.compile(r"(?<=Lưu ý) diễn giải của G6(?=:)"),
    re.compile(r"(?<=\(đếm trước khi loại), G6(?=\))"),
    # 24/12/2026 (quét 60 bản sạch): bài n-of-1, gộp mạng lưới, ngẫu nhiên Mendel, bắt chéo và 21 bài có sổ sàng lọc
    re.compile(r"(?<=trước khi loại), G6(?=;)"),
    re.compile(r" \(chỉ mục chạy trọn SAP, G6\)"),
    re.compile(r"(?<=\()G6; (?=n = )"),
    re.compile(r" \(kết quả G6\)"),
    re.compile(r"(?<=hình kết quả) G6"),
    re.compile(r" theo chiều G6 ghi(?= \()"),
    re.compile(r"(?<=SNP) của G6|(?<=biểu đồ rừng) của G6"),
    re.compile(r"(?<=\(sổ sàng lọc), hộp «[^»]*»"),
)
#: chữ của hệ đổi sang chữ của bài báo (không xoá được vì câu còn cần nó)
_DOI_CHU_HE = (
    (re.compile(r"G6 không chạy phân tích phân nhóm"), "không phân tích phân nhóm"),
    (re.compile(r"\(ngoài kế hoạch phân tích và phạm vi bộ máy\)"), "(ngoài kế hoạch phân tích)"),
    (re.compile(r"bộ tính cỡ mẫu G3"), "phép tính cỡ mẫu"),
    (re.compile(r"(?<=\d) biến G0\b"), " biến giải thích định trước"),
    (re.compile(r"ở bảng của §3 Kết cục chính"), "ở bảng kết cục chính"),
    # phụ lục bảng kiểm gửi kèm bài: K18 là tên bộ chấm của hệ
    (re.compile(r"\| Ghi chú K18 \|"), "| Nơi báo cáo, ghi chú |"),
    (re.compile(r"(Không đăng ký) — (không bắt buộc với nghiên cứu này) \(đã chốt ở hồ sơ đạo đức\)"), r"\1, vì \2"),
    (re.compile(r"^### 📋 Bảng kiểm mở rộng bắt buộc:"), "### Bảng kiểm kèm theo:"),
    (re.compile(r"\bK18 thiếu: "), "còn thiếu: "),
    (re.compile(r"\bK18 chưa có tiêu chí tự động cho mục này — đối chiếu tay"), "tác giả tự đối chiếu mục này"),
    (re.compile(r": K18 chưa có tiêu chí tự động(?= \|)"), ""),
)
_SO = re.compile(r"\d[\d.]*(?:,\d+)?")
MUC_PHU = re.compile(r"^\*\*(?:§\d+[a-z]?\s+)?(?:Phân nhóm tiền định|Phân tích nhạy cảm|Phân tích độ nhạy)")
TIEU_DE_BO_SUNG = "## KẾT QUẢ BỔ SUNG"
TIEU_DE_TLTK = "## TÀI LIỆU THAM KHẢO"
#: số hình giữ ở phần chính: sơ đồ luồng và hình của phân tích chính
SO_HINH_CHINH = 2


#: 24/12/2026: «được tính theo bộ tính của biến thể <tên thiết kế> — <nguồn>: …»: tên bộ tính là của hệ
_CO_MAU_BIEN_THE = re.compile(r"(Cỡ mẫu được tính (?:cho kết cục(?: chính)? \([^()]*\) )?)theo bộ tính của biến thể "
                              r"(?:[^()—]|\([^()]*\))+ — ")


def _viet_so_khoang(t: str) -> str:
    return _KHOANG_AM.sub(lambda m: f"{m[1] or m[3]} đến {m[2] or m[4]}", t)


def _la_chu_thich(bien: str, chu: str, nhan: Mapping[str, Any]) -> bool:
    """«tuoi (tuổi)»: tên biến máy đi kèm lời giải nghĩa — chỉ giữ lời."""
    khong_dau = unicodedata.normalize("NFD", chu.casefold().replace("đ", "d"))
    khong_dau = "".join(c for c in khong_dau if c.isalnum() and not unicodedata.combining(c))
    if bien not in nhan:
        return False
    # 24/12/2026: «lvef (Phân suất tống máu)» — lời giải nghĩa là phần đầu của nhãn từ điển
    goc = str((nhan[bien] or {}).get("nhan") if isinstance(nhan[bien], dict) else nhan[bien] or "").casefold()
    if len(chu.strip()) >= 4 and goc.startswith(chu.strip().casefold()):
        return True
    # «dtd (đái tháo đường)»: tên biến là chữ cái đầu của lời giải nghĩa
    dau = "".join(t[:1] for t in re.split(r"[\s–-]+", chu.casefold().replace("đ", "d")) if t[:1].isalnum())
    return khong_dau.startswith(bien.split("_")[0][:3]) or dau == bien.split("_")[0]


def _bo_nhan_lap(d: str) -> str:
    """«Huyết áp ban đầu, trung bình 2 lần đo (mmHg) (huyết áp ban đầu)» ⇒ bỏ lời giải nghĩa lặp lại đầu nhãn."""
    def _thay(m: re.Match) -> str:
        return m[1] if m[1].strip(" *").casefold().startswith(m[2].strip().casefold()) else m[0]

    return re.sub(r"([^|:;.()]+(?:\([^()]*\))?) \(([^()]{4,})\)", _thay, d)


def _kem_don_vi(so: Optional[str], nhan: str, bien: str) -> str:
    """«33 (đơn vị của `x`)» ⇒ «33 tháng»; ở đầu cột ⇒ «(tháng)»; nhãn không nêu đơn vị ⇒ dẫn tên biến."""
    dv = re.search(r"\(([^()\d]{1,20})\)\s*$", nhan or "")
    if dv:
        return f"{so} {dv[1]}" if so else f" ({dv[1]})"
    return f"{so or ''} (đơn vị của {nhan or bien})"


#: cụm nguyên âm mà chữ Việt thật luôn mang dấu («uô», «iê», «ưu», «êu»), viết trần là chữ bỏ dấu của máy
_CHU_KHONG_DAU = re.compile(r"uo|ie|ye|uu|eu|^gioi$")
#: đứng ngay sau tên cuối của một danh sách: hết câu, dấu câu, hoặc chữ nối không thể là vế sau của một từ ghép
_HET_DANH_SACH = re.compile(r"\s*(?:[.;,:*()|=−–—]|$)|\s+(?:và|hoặc|trong|với|ở|so với|khi|là)(?!\w)")
#: chữ số rồi tới đơn vị là số đếm («nhóm 2 lần/ngày»), không phải mã nhóm
_DON_VI_DEM = re.compile(r"\s+(?:người|bệnh nhân|ca|lần|liều|viên|giờ|phút|ngày|tuần|tháng|năm|tuổi|biến|nghiên cứu)"
                         r"(?!\w)")
_DANH_SACH_TEN = re.compile(
    r"((?:[Hh]iệp biến định trước|[Hh]iệp biến|[Bb]iến định trước|[Đđ]ịnh trước|[Hh]iệu chỉnh(?: theo| cho)?):? )"
    r"([^\s,;.:*()|]+(?:(?:, (?:và )?| và )[^\s,;.:*()|]+)*)")


def _trung_chu_viet(ten: str) -> bool:
    """Tên cột hay mã nhóm viết y như một chữ Việt không dấu («can», «cao», «tim», «ca», «dung»)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return (ten.isascii() and ten.islower() and bool(QD._AM_TIET_VIET.fullmatch(ten))
            and not _CHU_KHONG_DAU.search(ten))


def _la_ten_may(ten: str, sau: str) -> bool:
    """Chữ đứng trần, không nháy ngược, là tên của máy chứ không phải chữ của câu.

    25/12/2026: đề tài có cột `can`, `cao` và mã nhóm `ca`, `dung` thì bản nộp in «hiệu chỉnh cân nặng thiệp», «hiệu
    chỉnh chiều cao huyết áp», «nhóm ca bệnh bệnh»."""
    if _HET_DANH_SACH.match(sau):
        return True
    return not (_DON_VI_DEM.match(sau) if ten.isdigit() else _trung_chu_viet(ten))


def _doi_danh_sach_ten(d: str, nhan: Callable[[str], str], doi: Callable[[str], str]) -> str:
    """«hiệu chỉnh cho tuoi, gioi và can» ⇒ nhãn. Lấy các tên có nhãn liền nhau tính từ đầu; tên cuối trùng chữ Việt
    mà câu còn nối tiếp («hiệu chỉnh can thiệp») thì không phải tên."""
    def _mot(m: re.Match) -> str:
        phan = re.split(r"(, (?:và )?| và )", m[2])  # tên, ngăn, tên, ngăn, …
        n = next((i for i, x in enumerate(phan[::2]) if not nhan(x)), len(phan[::2]))
        while n and not _la_ten_may(phan[2 * n - 2], "".join(phan[2 * n - 1:]) + m.string[m.end():]):
            n -= 1
        return m[1] + "".join(doi(x) if i % 2 == 0 and i < 2 * n else x for i, x in enumerate(phan))

    return _DANH_SACH_TEN.sub(_mot, d)


def _doi_khoi_ten_may(d: str, nhan: Mapping[str, Any], nhom: Mapping[str, str]) -> str:
    """Tên biến, mã nhóm, mã mô hình trong một dòng → chữ của người đọc."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    def _nhan(b: str) -> str:
        goc, _, ma = b.partition("___")  # ô chọn nhiều của REDCap: <biến>___<mã>
        v = nhan.get(goc)
        ten = str((v or {}).get("nhan") if isinstance(v, dict) else v or "").strip()
        chon = str(((v or {}).get("ma") or {}).get(ma) or "").strip() if ma and isinstance(v, dict) else ""
        return f"{ten}: {chon}" if ten and chon else ten

    def _nhan_thuong(b: str) -> str:
        return _ha_dau((_nhan(b) or b).split(" (")[0])

    def _trong_nhay(m: re.Match) -> str:
        # 25/12/2026: «hiệu chỉnh yếu tố kia và `ha_vao`» từng ra «… và Huyết áp tâm thu» — giữa câu thì hạ chữ đầu
        ten = _nhan(m[1])
        if not ten:
            return TEN_MO_HINH.get(m[1]) or m[1]
        return QD.nhan_giua_cau(ten, m.string[:m.start()])

    # 28/12/2026: bỏ tên biến thì chữ sau nó thành chữ đầu dòng, phải viết hoa (17 trong 61 bài mở bằng chữ thường)
    d = re.sub(r"^(- )`[A-Za-z0-9_]+` — (\w?)", lambda m: m[1] + m[2].upper(), d)
    # 24/12/2026: mốc và tổng thời gian theo dõi mang đơn vị của cột thời gian — lấy từ ngoặc cuối của nhãn từ điển
    d = re.sub(r"(\d\S*)? \(đơn vị của (?:biến )?`([A-Za-z0-9_]+)`\)",
               lambda m: _kem_don_vi(m[1], _nhan(m[2]), m[2]), d)
    # bản thảo G7 đã thay tên cột bằng nhãn trước bước này: «32 (đơn vị của Thời gian đến gãy xương (tháng))»
    d = re.sub(r"(\d\S*)? \(đơn vị của (?:biến )?((?!`)[^()|]+\([^()\d]{1,20}\))\)",
               lambda m: _kem_don_vi(m[1], m[2], m[2]), d)
    # 26/12/2026: «mỗi 1000 đơn vị người–thời gian (tháng)» ⇒ «mỗi 1000 người–tháng»
    d = re.sub(r"(?:đơn vị )?\b([Nn])gười–thời gian \((ngày|tuần|tháng|năm)\)", r"\1gười–\2", d)
    d = re.sub(r"\s*\((?:G6|G5)(?:, `[^`]+`)+\)", "", d)
    d = re.sub(r"\((?:G6|G5)(?:, `[^`]+`)+;\s*", "(", d)
    d = re.sub(r"\s*— mô hình `([A-Za-z0-9_]+)`(, n = [\d.]+)?",
               lambda m: _duoi_ten_mo_hinh(d[:m.start()], m[1]) + (m[2] or ""), d)
    if nhom:
        d = re.sub(r"\((\S+) so với (\S+)\)",
                   lambda m: f"({nhom[m[1]]} so với {nhom[m[2]]})" if m[1] in nhom and m[2] in nhom else m[0], d)
        d = re.sub(r"\b([Nn])hóm `?([^\s`|():;,]+)`?(?=[\s(:;,|).]|$)",
                   lambda m: (f"{m[1]}hóm {nhom[m[2]]}" if m[2] in nhom and _la_ten_may(m[2], m.string[m.end():])
                              else m[0]), d)
        d = re.sub(r"`([^`]+)`", lambda m: f"nhóm {nhom[m[1]]}" if m[1] in nhom else m[0], d)
    d = re.sub(r"((?:hiệp biến|định trước|hiệu chỉnh(?: theo)?):? )(`\w+`(?:, `\w+`)*)",
               lambda m: m[1] + ", ".join(_nhan_thuong(x.strip("`")) for x in m[2].split(", ")), d)
    d = re.sub(r"`([A-Za-z][A-Za-z0-9_]*)`", _trong_nhay, d)
    # lời giải nghĩa có thể mang ngoặc riêng: «gioi (Giới (biến ghép theo tần suất))» (24/12/2026, bài bệnh–chứng)
    d = re.sub(r"\b([a-z][a-z0-9_]*) \(((?:[^()]|\([^()]*\))+)\)",
               lambda m: QD.nhan_giua_cau(m[2], m.string[:m.start()]) if _la_chu_thich(m[1], m[2], nhan) else m[0], d)
    d = re.sub(r"((?:yếu tố dự báo|phơi nhiễm|hiệp biến|kết cục) )([a-z][a-z0-9_]{2,})(?=:)",
               lambda m: m[1] + (_nhan_thuong(m[2]) if _nhan(m[2]) and not _trung_chu_viet(m[2]) else m[2]), d)
    d = _doi_danh_sach_ten(d, _nhan, _nhan_thuong)
    if "](" not in d:
        d = re.sub(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b(?!\.[a-z])",
                   lambda m: QD.nhan_giua_cau(_nhan(m[0]), m.string[:m.start()]) or m[0], d)
    d = _bo_nhan_lap(d)
    d = re.sub(r"`([^`]*)`", r"\1", d)  # còn trong dấu mã là chữ thường của bài, vd tên nhóm «Toàn bộ»
    return re.sub(r"\b([Nn]hóm)(?: phơi nhiễm)? [Nn]hóm\b", r"\1", d)


def _bo_so_muc(d: str) -> str:
    """«(STREGA 2009 mục 8b)» giữa câu: chỗ ghi để người soạn đối chiếu bảng kiểm, bài báo không in."""
    for mau in _MUC_CHUAN_CAU:
        d = mau.sub("", d)
    return d


def _lam_sach_dong(d: str, nhan: Mapping[str, Any], nhom: Mapping[str, str]) -> Optional[str]:
    """Một dòng của bản sạch; None = bỏ dòng chỉ dành cho máy đối chiếu."""
    if _CHEP_TU.match(d) or _DONG_MAY.match(d):
        return None
    for mau in _CAU_NOI_BO:
        d = mau.sub("", d)
    for mau, chu in _DOI_CHU_HE:
        d = mau.sub(chu, d)
    d = BH.CON_TRO_BIEN.sub("", d)
    m = _TIEU_DE_PT.match(d)
    if m:
        ten = _MUC_CHUAN.sub("", f"{_bo_so_muc(_doi_khoi_ten_may(BH.ten_gon_pt(m[2]), nhan, nhom))}**")
        ten = re.sub(r",? (?:đã chọn )?(?:theo|như) SAP §\d+[a-z]?(?:[–-]§?\d+[a-z]?)?", "", ten)
        return f"**{ten}" + (f" (n {m[3]})" if m[3] else "")
    d = _TIEU_DE_ID.sub(r"**\1:** ", d)
    if d.startswith("**") and _MUC_DAM.match(d):
        d = _MUC_DAM.sub(r"\1", d)
    if d.startswith(("**", "#", "*")):
        d = _NGOAC_ANH.sub("", d)
        d = re.sub(r"^(\*\*(?:Đặc điểm [^*\n]{2,60}?|Kết cục chính|Kết cục phụ)) — Bảng \d(?=:?\*\*)", r"\1", d)
        d = _MUC_CHUAN.sub("", d)
        d = re.sub(r"^(\*\*Tuyển chọn) — (?:\w[\w+ ]*flow diagram(?: \([^)]*\))?|Mô tả tuyển chọn tường thuật)"
                   r"(?=:?\*\*)", r"\1 người tham gia", d)
    t = re.match(r"^\*\*([A-Za-z/ ]+):\*\*", d)
    if t and t[1] in NHAN_TOM_TAT:
        d = f"**{NHAN_TOM_TAT[t[1]]}:**" + d[t.end():]
    # 27/12/2026: mã phân tích sau tên của nó chỉ để đối chiếu ở bản làm việc; bỏ khi còn dấu mã, trước bước đổi tên máy
    d = re.sub(r"^((?:So|Không so) với phân tích [^`\n]*?) \(`[A-Za-z0-9_]+`\)", r"\1", d)
    d = _doi_khoi_ten_may(d, nhan, nhom)
    if d.startswith("*Nhóm (mã trong dữ liệu khoá):*"):
        return None  # chú giải mã nhóm: bản sạch đã viết tên nhóm ở mọi chỗ
    if re.match(r"^[²³⁴⁵⁶⁷⁸⁹]\s*(?:Không có|Không áp dụng)\b", d):
        return None  # đơn vị thứ hai của tác giả mà người viết trả lời «Không có»
    d = re.sub(r"^\*?Ghi chú của G6:\*?", "Ghi chú:", d).replace("Cảnh báo của G6: ", "Lưu ý: ")
    d = re.sub(r"(\(m = \d+), G6(?=\))", r"\1", d)
    d = d.replace("các biến nền G6 đã phân tích (theo SAP/đặc tả G6)", "các biến nền định trước")
    d = _CO_MAU_BIEN_THE.sub(r"\1theo ", d)
    d = re.sub(r"\bBáo cáo theo thêm (.+?) — chuẩn", r"Bài cũng theo \1, chuẩn", d)
    if not d.startswith("|"):  # bảng kiểm kèm bài giữ số mục
        d = _bo_so_muc(d)
    # 23/12/2026 (bản nộp của thử nghiệm cụm): dòng mở đầu khối ước lượng theo cụm là câu của máy
    d = re.sub(r" — G6 hiệu chỉnh cụm «(.+?)» \(SE sandwich theo cụm; ([\d.]+) cụm; n phân tích = ([\d.]+)\)",
               r": sai số chuẩn vững theo cụm «\1», \2 cụm, n = \3", d)
    d = re.sub(r"^G6 (?=loại [\d.]+ hàng thiếu mã cụm)", "Đã ", d)
    for mau in _XOA:
        d = mau.sub("", d)
    d = re.sub(r"^Phân tích(?: \(G6\))?: N = ", "Số người được phân tích: ", d)
    d = re.sub(r"^Cỡ mẫu kế hoạch(?: \(G3\))?: N = ", "Cỡ mẫu kế hoạch: ", d)
    d = re.sub(r"^Số người theo nhóm(?: \(G6\))?:", "Số người theo nhóm:", d)
    d = re.sub(r"\btheo SAP §\d+[a-z]?", "theo kế hoạch phân tích", d)
    d = re.sub(r"\bSAP §\d+[a-z]?", "kế hoạch phân tích", d)
    d = d.replace("ước tính theo G3", "ước tính ở bước tính cỡ mẫu").replace("(K18)", "").replace("K18: ", "")
    d = re.sub(r"\btheo tính toán G3\b", "theo tính toán trước", d).replace("ở bảng G6", "ở bảng kết quả")
    d = re.sub(r"(?<=Cỡ mẫu chốt trước khi thu thập dữ liệu) \(G3\)", "", d)
    d = d.replace("| văn bản không có điều kiện: ", "| không có tình huống này: ")
    d = re.sub(r"\bp = ([<>])\s*", r"p \1 ", d)
    if not d.startswith("|"):  # 28/12/2026: nhãn đối chiếu đứng giữa hai câu, bỏ đi thì còn hai dấu cách liền nhau
        d = re.sub(r"(?<=\S) {2,}(?=\S)", " ", d)
    return _viet_so_khoang(d)


#: 24/12/2026: mục cơ chế mà người viết trả lời «Không áp dụng» (bài dự báo, chẩn đoán) không in thành mục của bài báo
_CO_CHE_BO = re.compile(r"^\*\*Giải thích cơ chế:?\*\*[ \t]*\n+Không áp dụng\b[^\n]*\n+", re.M)
#: chữ của hệ và cụm tiếng Anh còn lọt vào câu văn → chữ của bài báo tiếng Việt
_THUAT_NGU = (
    (re.compile(r"\bbộ biến G\d+\b"), "bộ biến số"),
    (re.compile(r" ở §\d+[a-z]?\b"), " trong kế hoạch phân tích"),
    # nhãn đoạn viết «Bảng …» mà dưới nó là một câu, không phải bảng
    (re.compile(r"^\*Bảng nguy cơ sai lệch của các nghiên cứu gốc (?=\([^)]*\):\*)", re.M),
     "*Báo cáo nguy cơ sai lệch của các nghiên cứu gốc "),
    (re.compile(r"^\*Bảng đánh giá chất lượng (\([^)]*\)) của từng tổng quan:\*", re.M),
     r"*Báo cáo chất lượng của từng tổng quan \1:*"),
    # 25/12/2026: cùng một bài gọi «Phân tích nhạy cảm» ở nhãn và «phân tích độ nhạy» ở mọi câu; «nhạy cảm» còn là
    # chữ của dữ liệu cá nhân nhạy cảm
    (re.compile(r"\b([Pp])hân tích nhạy cảm\b"), r"\1hân tích độ nhạy"),
    (re.compile(r"\b[Cc]omplete case (?:vs|so với) MI\b"), "phân tích ca đầy đủ so với gán đa trị"),
    (re.compile(r"\bMultiple Imputation \(MI, ?m ?= ?(\d+), ?method ?= ?pmm\)"),
     r"gán đa trị (multiple imputation, m = \1, ghép trung bình dự báo)"),
    (re.compile(r"\bsai số chuẩn robust\b"), "sai số chuẩn vững"),
    (re.compile(r"\bICF phiên bản:? "), "phiếu đồng thuận phiên bản "),
    (re.compile(r"\bTT(\d+/\d{4}/TT-[A-Z])"), r"Thông tư \1"),
    # 24/12/2026 (bài định tính): bốn tiêu chí Lincoln và Guba
    (re.compile(r"\bCredibility(?=:)"), "tính đáng tin (credibility)"),
    (re.compile(r"\bTransferability(?=:)"), "tính chuyển giao (transferability)"),
    (re.compile(r"\bDependability(?=:)"), "tính nhất quán (dependability)"),
    (re.compile(r"\bConfirmability(?=:)"), "tính xác nhận (confirmability)"),
    (re.compile(r"(?:đã thực hiện|nhật ký kiểm lại với người tham gia(?: \(member checking\))?), "
                r"([\d.]+)/\1 mục ghi đủ nội dung"), r"đã thực hiện, nhật ký có \1 mục"),
    (re.compile(r"\bsai số robust\b"), "sai số chuẩn vững"),
    (re.compile(r"\bd_z\b"), "dz của Cohen"),
    (re.compile(r"\b95% ?CI\b"), "KTC 95%"),
    # 24/12/2026 (bài một nhánh, bài đồng thuận): «chủ nhiệm ấn định trước» là chữ của hồ sơ đề tài
    (re.compile(r"\bchủ nhiệm(?: đề tài)?(?= (?:ấn định|định trước|chọn|coi|giả định))|(?<=giả định của )chủ nhiệm"
                r"(?: đề tài)?"), "nhóm nghiên cứu"),
    (re.compile(r"\s*(?:[—–;,-]\s*máy tự tính(?=\))|\(máy tự tính\))"), ""),
    (re.compile(r"(?<=chỉ thay biến) \(khai ở bộ biến số, trước khi xem dữ liệu\)"), ", định trước khi xem dữ liệu"),
    # 24/12/2026 (bài bậc thang, bắt chéo): «chỉ người có «Tuân thủ đề cương (≥ 80%…)» = 1» là câu điều kiện lọc của máy
    (re.compile(r"\b([Cc]hỉ người có) «?[Tt](uân thủ[^«»;|=\n]{0,400}?)»? = 1\b"), r"\1 t\2"),
    # 24/12/2026 (bài không kém hơn): «Nhóm 1 (tái khám qua điện thoại)» đổi mã thành tên thì tên đứng hai lần
    (re.compile(r"\b([^\W\d][^()|\n]{2,80}?) \(\1\)", re.IGNORECASE), r"\1"),
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), r"\3/\2/\1"),
    (re.compile(r"(?<![\d;:(/-])\b(20\d{2})-(0[1-9]|1[0-2])\b(?!-)"), lambda m: f"tháng {int(m[2])}/{m[1]}"),
    (re.compile(r"\b(T|t)hử nghiệm Ngẫu nhiên Đối chứng\b"), r"\1hử nghiệm ngẫu nhiên có đối chứng"),
    (re.compile(r"\b(N|n)ghiên cứu (Cắt ngang Mô tả|Đoàn hệ|Bệnh-Chứng|Độ chính xác Chẩn đoán|Định tính|"
                r"Phát triển/Đánh giá Mô hình Tiên lượng)\b"), lambda m: f"{m[1]}ghiên cứu {m[2].lower()}"),
    (re.compile(r"\b(T|t)ổng quan [Hh]ệ thống / [Pp]hân tích gộp\b"), r"\1ổng quan hệ thống và phân tích gộp"),
    # 25/12/2026 (đọc 59 bài như phản biện): chữ của đề cương và của bộ máy còn đứng trong câu của bài
    (re.compile(r"\bnghiên cứu thử nghiệm ngẫu nhiên đối chứng\b"), "thử nghiệm ngẫu nhiên có đối chứng"),
    (re.compile(r"\b((?:[Nn]ghiên cứu|[Tt]hiết kế|[Tt]hử nghiệm|[Tt]ổng quan)\b[^().;:\n|]{3,90}) "
                r"\([A-Z][a-z]+(?:[ /-]+[A-Za-z]+)*\)"), r"\1"),
    (re.compile(r"Tỷ lệ «((?:[^«»\n]|«[^»\n]*»)+?)(?:: ([^:«»()\n]+))?»: ([\d.]+/[\d.]+) = ([\d,]+%) "
                r"\((KTC 95% [^;()\n]+); Wilson score(?: \(giả định quan sát độc lập\))?\)"),
     lambda m: f"{m[1]}{'' if m[2] in (None, 'Có', '1', 'Đúng') else f' ({_ha_dau(m[2])})'}: {m[3]} ({m[4]}; {m[5]}, "
               "phương pháp Wilson)"),
    (re.compile(r"^(\*Tiêu chí loại:\*) Không áp dụng — (\w)", re.M), lambda m: f"{m[1]} {m[2].upper()}"),
    # 27/12/2026: câu định nghĩa kết cục của kế hoạch phân tích («Được xét nghiệm đủ — = 1 khi …; = 0 khi …»)
    (re.compile(r"\s*—\s*= 1 khi\b"), ": bằng 1 khi"),
    (re.compile(r"(?<=; )= 0 khi\b"), "bằng 0 khi"),
)
#: thử nghiệm và thuần tập có tỷ số nguy cơ là ước lượng chính: tỷ số chênh thô của bảng 2×2 không phải thước đo SAP
#: chốt, đứng cạnh RR làm người đọc nhầm (RR thô đã có ở bảng riêng)
_OR_THO = re.compile(r"^Ước lượng thô(?:[^:(]*)\([^)]*\): OR = ")
#: hàng đầu của bảng RR hoặc PR: phân tích này lấy tỷ số nguy cơ (tỷ số tỷ lệ hiện mắc) làm thước đo
_BANG_RR = re.compile(r"^\|[^|]*\|(?: (?:RR|PR) thô [^|]*\|)? (?:RR|PR) hiệu chỉnh \|")
_MD_THO = re.compile(r"^(Hiệu số trung bình thô([^:]*): MD = -?[\d.]+(?:,\d+)?(?: \((?:95% CI|KTC 95%) [^()]*\))?)\s*$")
_PHEP_KIEM = re.compile(r"^Ước lượng của phép kiểm \([^:]*ngược chiều MD thô ở trên\): (.*?)\s*$", re.I)
_MD_KTC = re.compile(r"^MD\s*=\s*(-?[\d.]+(?:,\d+)?) \((?:95% ?CI|KTC 95%) (-?[\d.]+(?:,\d+)?)\s*(?:–|đến)\s*"
                     r"(-?[\d.]+(?:,\d+)?)\)$")
_TRUNG_VI = re.compile(r"^Median diff\s*=\s*(-?\d+(?:[.,]\d+)?)$")
_TAC_HAI = re.compile(r"^\*\*(?:`[A-Za-z0-9_]+`\*\*(?: \(SAP §[^)]*\))? — )?Tác hại\b(?! theo nhóm)")
_BO_TAC_HAI = re.compile(r"^(?:\||\*[^*]+\*\s*$|Ước lượng thô|p (?:[=<>]|chính xác)|Gán đa trị|"
                         r"Mô hình (?:đa biến|chỉ có biến nhóm)\b)")
#: khối tác hại có ước lượng theo cụm: chỉ giữ số người, hiệu số nguy cơ đã tính cụm và ô còn chờ người điền
_TAC_HAI_CUM = re.compile(r"^Hiệu chỉnh cụm \((?:(?! so với ).)*\): RD = ")
_GIU_TAC_HAI_CUM = re.compile(r"^(?:\s*$|Nhóm |\[|Các? cụm|Đã loại )")
#: 24/12/2026: khối đã có ước lượng tính cấu trúc cụm thì số và p «giả định quan sát độc lập» chỉ là số đối chiếu của
#: bản làm việc (khoảng tin cậy hẹp giả); bài báo in cả hai làm người đọc không biết tin số nào
_UOC_LUONG_CUM = re.compile(r"^Hiệu chỉnh cụm \(.*?\): (OR|RD|MD) = ")
_OR_CUM = re.compile(r"^Hiệu chỉnh cụm \(.*?\): OR = ")
_DOC_LAP = re.compile(r"giả định quan sát độc lập", re.I)
_TEN_UOC_LUONG_CUM = {"RD": "Hiệu số nguy cơ", "MD": "Hiệu số trung bình", "OR": "Tỷ số chênh"}


def _thiet_ke(out_dir: Path) -> str:
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    meta = meta if isinstance(meta, dict) else {}
    g1 = (meta.get("gate_params") or {}).get("G1") or {}
    return str(g1.get("design") or meta.get("design_code") or "")


def bang_kiem_nop_kem(md: str, out_dir: Path, study: str) -> str:
    """Tệp bảng kiểm chuẩn báo cáo nộp RIÊNG kèm bài: mỗi chuẩn của bài một bảng, có nơi báo cáo là chương và đoạn của
    bản gửi đi. "" khi bản thảo còn ô chờ hoặc không chấm được (25/12/2026: tạp chí đòi tệp này, cổng G9 bắt phải có, mà
    không khâu nào dựng; bộ giả lập chỉ chép bảng chính)."""
    import run_g7_auto as G7  # noqa: PLC0415

    if "[CẦN" in md:
        return ""
    sach = ban_sach(md, Path(out_dir), study)[0]
    thiet_ke, bien_the, k18 = _k18_ban_gui(sach, Path(out_dir))
    if not k18:
        return ""
    ten_bai = next((d[2:].strip() for d in sach.split("\n") if d.startswith("# ")), "")
    bang = G7.bang_kiem_ban_gui_g7(k18, thiet_ke, bien_the, cap="##")
    for chuan in (c for c, ds in k18.items() if not ds):  # chuẩn máy chưa có tiêu chí: người điền thật ở tệp này
        bang = bang.replace(_CHUA_CO_TIEU_CHI, f"[CẦN — điền bảng kiểm gốc của {G7.ten_doc_chuan_g7(chuan)}: mục, nơi "
                                               "báo cáo trong bài]", 1)
    return ("# BẢNG KIỂM CHUẨN BÁO CÁO\n\n" + (f"**Bài:** {ten_bai}\n\n" if ten_bai else "") + _CAU_COT_CUOI + "\n\n"
            + bang.rstrip() + "\n")


def ghi_word_nop_kem(md: str, dich: Path, la_thu: bool = False) -> str:
    """Bản Word của một tệp nộp kèm (bảng kiểm, thư gửi tạp chí); bản cũ mà người đã sửa chữ thì sao lại trước. Trả câu
    báo. `la_thu`: khuôn thư một trang."""
    if dich.is_file() and dau_trong_word(dich) == dau_ban_md(md):
        return f"{dich.name} giữ nguyên"
    import md2docx_vn as M2D  # noqa: PLC0415

    luu = giu_ban_sua_tay(dich)
    M2D.markdown_to_docx(md, dich, journal_profile=M2D.HO_SO_THU if la_thu else None)
    dong_dau(dich, dau_ban_md(md))
    return f"kèm {dich.name}" + (f", đã sao {luu.name}" if luu else "")


def _don_vi_bai(out_dir: Path) -> str:
    """Đơn vị đếm trong bản nộp: tổng quan theo `_don_vi_tong_quan`, loại khác theo `run_g7_auto.don_vi_dem_g7`."""
    if _thiet_ke(Path(out_dir)) == "sr_ma":
        return _don_vi_tong_quan(out_dir)
    import run_g7_auto as G7  # noqa: PLC0415

    return G7.don_vi_dem_g7(Path(out_dir))


def _don_vi_tong_quan(out_dir: Path) -> str:
    """Đơn vị đếm trong bản nộp của tổng quan: «nguồn bằng chứng» khi không gộp, «nghiên cứu» khi có gộp."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "nghiên cứu"
    return "nguồn bằng chứng" if isinstance(meta, dict) and BTTK.khong_gop_dinh_luong(meta) else "nghiên cứu"


def _chuan_thuat_ngu(van: str, thiet_ke: str, don_vi: str = "") -> str:
    """Chữ nội bộ, cụm tiếng Anh → chữ của bài báo; thiết kế đo nguy cơ tích luỹ thì mô hình Poisson vững cho tỷ số
    nguy cơ (RR), không phải tỷ số tỷ lệ hiện mắc (PR). Danh mục tài liệu giữ nguyên chữ của nguồn."""
    from dien_giai_ket_qua import THIET_KE_HIEU_SO_NGUY_CO  # noqa: PLC0415

    dau = van.find(TIEU_DE_TLTK)
    dau = len(van) if dau < 0 else dau
    het = van.find("\n## ", dau + 5)
    het = len(van) if het < 0 else het

    def _doi(t: str) -> str:
        for mau, thay in _THUAT_NGU:
            t = mau.sub(thay, t)
        # đơn vị của tổng quan không áp cho nghiên cứu trên người và ngược lại
        dv = don_vi or ("nghiên cứu" if thiet_ke == "sr_ma" else "người")
        khac_nguoi = dv not in ("người", "nghiên cứu", "nguồn bằng chứng")
        for mau, thay in _TONG_QUAN if thiet_ke == "sr_ma" else _DON_VI_KHAC_NGUOI if khac_nguoi else ():
            t = mau.sub(thay.format(dv=dv), t)
        t = t.replace("Sơ đồ luồng người tham gia/nghiên cứu", "Sơ đồ luồng người tham gia")
        if thiet_ke in THIET_KE_HIEU_SO_NGUY_CO:
            t = re.sub(r"\bPR\b", "RR", re.sub(r"\b([Tt])ỷ số tỷ lệ hiện mắc(?: \(PR\))?", r"\1ỷ số nguy cơ (RR)", t))
        return t

    return _doi(van[:dau]) + van[dau:het] + _doi(van[het:])


#: trích dẫn đầy đủ (tên tạp chí, năm, tập, trang) đứng giữa câu của bài dù nguồn đã có số ở danh mục tài liệu
_HO_TAT = r"[A-ZÀ-Ỹ][\w’'-]+(?: [A-ZÀ-Ỹ][\w’'-]+)? [A-Z]{1,3}"
_DAN_TRONG_NGOAC = re.compile(rf" \({_HO_TAT}(?:,| et al\b| và cs\b)(?:[^()\n]|\([^()\n]*\))*\)")
#: tên chuẩn viết bằng lời rồi tới tác giả của chính chuẩn đó: «(CONSORT mở rộng không kém hơn, Piaggio 2012 [8])»
_DAN_CHUAN_VA_TAC_GIA = re.compile(rf" \((?:{_TEN_CHUAN}|JBI \d{{4}})(?:,| —) [A-ZÀ-Ỹ][\w’'-]+ \d{{4}}"
                                   r"(?P<so>(?: ?\[\d+\])+)\)")
_DAN_SAU_GACH = re.compile(r" — (?P<ho>[A-ZÀ-Ỹ][\w’'-]+(?: [A-ZÀ-Ỹ][\w’'-]+)?) [A-Z]{1,3}(?P<cs> et al\b| và cs\b)?\.? "
                           r"[^\[\]\n]{5,200}?\b(?:19|20)\d\d ?;[^\[\]\n]{1,40}?(?P<so>(?: ?\[\d+\])+)")


def _dan_gon(van: str) -> str:
    """Trong câu chỉ để số tham khảo: «(Langan SM et al. BMJ 2018;363:k3532 [7])» ⇒ «[7]»; «công thức cho … — Dupont
    WD. Power calculations … 1988;44:1157–68 [7]» ⇒ «công thức cho … của Dupont [7]». Không có số thì giữ nguyên.
    26/12/2026: 28/59 bài chép nguyên trích dẫn vào câu; 39/41 bài còn «(Altman & Royston 2006 [7])», nay là «[7]»."""
    import cap_trich_dan as CTD  # noqa: PLC0415

    def _ngoac(m: "re.Match[str]") -> str:
        so = re.findall(r"\[\d+\]", m[0])
        return f" {''.join(so)}" if so else m[0]

    def _gach(d: str) -> str:
        m = _DAN_SAU_GACH.search(d)
        if not m:
            return d
        noi = "của" if "công thức" in re.split(r"[.;] ", d[:m.start()])[-1] else "theo"
        return f"{d[:m.start()]} {noi} {m['ho']}{' và cộng sự' if m['cs'] else ''} {m['so'].strip()}{d[m.end():]}"

    def _dong(d: str) -> str:
        for mau in (_DAN_TRONG_NGOAC, CTD.NGOAC_CO_SO, _DAN_CHUAN_VA_TAC_GIA):
            d = mau.sub(_ngoac, d)
        return _gach(d)

    return "\n".join(d if _TLTK_DONG.match(d) else _dong(d) for d in van.split("\n"))


#: khối can thiệp, phơi nhiễm mà đề cương trả lời «Không áp dụng»: bài không cần khối đó
_KHOI_KHONG_AP_DUNG = re.compile(r"^\*\*(?:Can thiệp|Phơi nhiễm)[^*\n]*:\*\*[ \t]*\n\*Mô tả [^*\n]*:\*[ \t]*\n"
                                 r"- Không áp dụng — [^\n]*\n(?:[ \t]*\n)*", re.M)
_BANG_SAI_LECH = re.compile(r"^\| Nguồn sai lệch \| Biện pháp kiểm soát \| Chiều tác động có thể có \|[ \t]*\n"
                            r"\|[-| :]+\|[ \t]*\n((?:\|.*(?:\n|\Z))+)", re.M)


#: khối xét nghiệm của phần Phương pháp chỉ có tên biến, khi ngay sau nó là khối đầy đủ của bài chẩn đoán
_KHOI_XET_NGHIEM_LAP = re.compile(r"^\*\*Xét nghiệm đánh giá:\*\*[ \t]*\n\*Mô tả[^\n]*\n(?:- [^\n]*\n)+(?:[ \t]*\n)*"
                                  r"(?=\*\*Xét nghiệm đánh giá và chuẩn tham chiếu:\*\*)", re.M)


#: danh sách nguồn sai lệch chỉ kể một lần (26/12/2026): 37/59 bài chép lại cả danh sách ở Điểm mạnh (73–219 từ), 14
#: bài chép chiều tác động ở cả Phương pháp lẫn Hạn chế. STROBE mục 9 (Phương pháp) hỏi biện pháp, mục 19 (Bàn luận) hỏi
#: chiều tác động
_MANH_SAI_LECH = re.compile(r"^(\*\(\d\)\* Mỗi nguồn sai lệch tiềm ẩn xác định ở thiết kế có biện pháp kiểm soát định "
                            r"trước) — [^\n]+$", re.M)
_CHIEU_O_BAN_LUAN = "chiều tác động có thể có:*"
_DAN_SAI_LECH = "biện pháp kiểm soát từng nguồn và chiều tác động có thể có lên ước lượng:"


def _van_xuoi_phuong_phap(van: str) -> str:
    """Bảng nguồn sai lệch của phần Phương pháp (không số, không tên) thành đoạn văn, mỗi nguồn một dòng; bỏ khối can
    thiệp hay phơi nhiễm chỉ có «Không áp dụng»; «(RCT)» chỉ giải nghĩa một lần trong thân bài (25/12/2026). Danh sách
    nguồn sai lệch đã có ở Phương pháp thì Điểm mạnh chỉ dẫn tới đó; chiều tác động đã nêu ở Hạn chế thì Phương pháp
    không nêu lại."""
    co_chieu = _CHIEU_O_BAN_LUAN in van
    co_bang = bool(_BANG_SAI_LECH.search(van))

    def _dong(m: "re.Match[str]") -> str:
        ra = []
        for d in m[1].strip().split("\n"):
            o = [CTB.hoa_dau(x.strip().rstrip(".")) for x in d.strip().strip("|").split("|")]
            if len(o) != 3:
                return m[0]
            # nhãn và biện pháp đứng chung một câu: phép kiểm chuẩn báo cáo đọc «nguồn … cách xử lý» trong một câu
            nguon = re.sub(r"^([^:(]+): ([^()]+)$", r"\1 (\2)", o[0])
            ra.append(f"*{nguon}:* {o[1]}." + ("  " if co_chieu else f" {o[2]}.  "))
        return "\n".join(ra) + "\n"

    if co_bang and co_chieu:
        van = van.replace(_DAN_SAI_LECH, "biện pháp kiểm soát từng nguồn (chiều tác động nêu ở phần Bàn luận):", 1)
    if co_bang:
        van = _MANH_SAI_LECH.sub(r"\1 (mục Kiểm soát sai lệch).  ", van)

    van = _KHOI_XET_NGHIEM_LAP.sub("", _KHOI_KHONG_AP_DUNG.sub("", _BANG_SAI_LECH.sub(_dong, van)))
    than = van.find("\n## I. ")
    i = van.find(" (RCT)", max(than, 0))
    return van if than < 0 or i < 0 else van[:i + 6] + van[i + 6:].replace(" (RCT)", "")


def _mot_ten_thiet_ke(van: str) -> str:
    """Một tên cho một thiết kế (24/12/2026): tên bài viết «nghiên cứu thuần tập» mà Tóm tắt, Phương pháp và Điểm mạnh
    viết «nghiên cứu đoàn hệ» — cùng nghĩa, người đọc tưởng hai thiết kế. Theo từ tác giả dùng ở tên bài; tên bài không
    dùng từ nào hoặc dùng cả hai ⇒ giữ nguyên. Danh mục tài liệu giữ chữ của nguồn."""
    ten = van.split("\n", 1)[0].casefold() if van.startswith("# ") else ""
    cap = [x for x in ("thuần tập", "đoàn hệ") if x in ten]
    if len(cap) != 1:
        return van
    khac = "đoàn hệ" if cap[0] == "thuần tập" else "thuần tập"
    dau = van.find(TIEU_DE_TLTK)
    dau = len(van) if dau < 0 else dau
    het = van.find("\n## ", dau + 5)
    het = len(van) if het < 0 else het

    def _doi(m: "re.Match[str]") -> str:
        return CTB.hoa_dau(cap[0]) if m.group(0)[:1].isupper() else cap[0]

    mau = re.compile(khac, re.I)
    return mau.sub(_doi, van[:dau]) + van[dau:het] + mau.sub(_doi, van[het:])


#: một bài, một cách viết (26/12/2026): chữ của bộ sinh, của khâu G6 và của người viết gặp nhau trong cùng một bài
_NHAN_THAM_DO = re.compile(r"^(\*\*)Nhóm nhỏ tiền định: ([^—*\n]+?) — _Phân tích thăm dò:[^_\n]*_\*\*", re.M)
_DAU_PHAN_NHOM = re.compile(r"^\*\*Phân nhóm (?:tiền định|định trước):\*\*[ \t]*\n", re.M)
_NHAN_THAM_DO_KHAC = re.compile(r"^(\*\*)([^\n]+?) — _Phân tích thăm dò:[^_\n]*_\*\*", re.M)
_CAU_THAM_DO = ("Phân tích thăm dò: giá trị p chưa hiệu chỉnh cho nhiều phép so sánh, chỉ để tạo giả thuyết, không "
                "dùng để kết luận.  \n")
_CAU_NHAN_THAM_DO = _CAU_THAM_DO.replace("Phân tích thăm dò:", "Phân tích ghi «thăm dò»:")


def _dau_toan(m: "re.Match[str]") -> str:
    return f" {'−' if m[1] == '-' else m[1]} "


def _cau_he_so_thiet_ke(m: "re.Match[str]") -> str:
    """«Đã áp design effect cụm (DE=1+((CV²+1)m-1)×ICC, CV=0,14 — Rutterford 2015, PT (17)=1,39, m=20, …» ⇒ câu văn:
    công thức và trị số trước, hệ số biến thiên và nguồn công thức sau (27/12/2026: bài in «Rutterford 2015, PT (17) =
    1,39»)."""
    cong_thuc, _, kem = m[1].partition(", ")
    cv, _, nguon = kem.partition(" — ")
    them = (f", với {re.sub(r'=(?=[0-9])', ' = ', cv)}" if cv else "") + (
        f" ({re.sub(r'PT [(]([0-9]+)[)]', lambda k: f'phương trình {k[1]}', nguon)})" if nguon else "")
    return (f"Hiệu chỉnh theo cụm với hệ số thiết kế (DE) bằng {re.sub(' *([+×−-]) *', _dau_toan, cong_thuc)} = {m[2]}"
            f"{them}, trong đó m = {m[3]} người mỗi cụm và ICC = {m[4]}: số người tăng từ {m[5]} lên {m[6]}, khoảng "
            f"{m[7]} cụm")


def _don_vi_phoi_nhiem(m: "re.Match[str]") -> str:
    """«hiệu ứng cho mỗi 21,7 đơn vị «Số tháng dùng PPI…»» ⇒ «Ước lượng tính cho mỗi 21,7 tháng tăng thêm của …».
    Đơn vị nằm giữa nhãn cũng nhận: «Tuổi (năm) tại lượt khám đầu tiên» (27/12/2026)."""
    so, nhan = m["so"], m["nhan"]
    dem = re.match(r"Số (ngày|tuần|tháng|năm|giờ|lần)\b", nhan)
    ngoac = re.search(r" \(([^()]+)\)$", nhan) or re.search(r" \(([^()\d]{1,15})\)", nhan)
    thang = bool(ngoac and re.match(r"thang\b", ngoac[1]))  # «(thang 0–100)» nói khoảng giá trị, đơn vị là điểm
    dv = dem[1] if dem else "điểm" if thang else ngoac[1] if ngoac else "đơn vị"
    ten = nhan[:ngoac.start()] + nhan[ngoac.end():] if ngoac and not dem and not thang else nhan
    dau = f"Ước lượng{m['cua']} ứng với" if m["cua"] else "Ước lượng tính cho"
    return f"{dau} mỗi {so} {dv} tăng thêm của «{ten}»."


_DIEM_CAT = re.compile(r"(?P<dau>^Các điểm cắt chia nhóm theo phân vị) \(theo đơn vị ghi ở tên biến\) — "
                       r"(?P<cat>[^\n]+)", re.M)
_DIEM_CAT_QUY_DOI = re.compile(r"(?P<ten>[^.;:\n]+?) \(đơn vị (?P<he>\d+) (?P<dv>[^()]+)\): "
                               r"(?P<so>\d[\d,]*(?:; \d[\d,]*)*)")


def _diem_cat_don_vi_goc(m: "re.Match[str]") -> str:
    """Điểm cắt của biến đã chia đơn vị đổi về đơn vị gốc: «Thời gian mắc (đơn vị 5 năm): 1; 1,8; 2,8» ⇒ «Thời gian mắc
    (năm): 5; 9; 14» (27/12/2026: người đọc phải tự nhân năm)."""
    def doi(k: "re.Match[str]") -> str:
        so = [round(float(x.replace(",", ".")) * int(k["he"]), 1) for x in k["so"].split("; ")]
        return f"{k['ten']} ({k['dv']}): " + "; ".join(f"{x:g}".replace(".", ",") for x in so)

    return f"{m['dau']}: {_DIEM_CAT_QUY_DOI.sub(doi, m['cat'])}"


_MOT_KIEU = (
    (_DIEM_CAT, _diem_cat_don_vi_goc),
    (re.compile(r"\bĐơn vị phơi nhiễm(?P<cua> của mô hình tuyến tính)?: hiệu ứng cho mỗi (?P<so>[\d.,]+) đơn vị "
                r"«(?P<nhan>[^»\n]+)»\."), _don_vi_phoi_nhiem),
    (re.compile(r"\bSo sánh thô hai nhóm không áp dụng: biến nhóm («[^»\n]+» có \d+ mức) — không so sánh thô hai nhóm "
                r"\([^()\n]*\); xem mô hình đa biến"), r"Không so sánh thô hai nhóm vì \1; xem mô hình đa biến"),
    (re.compile(r"\bNhóm nhỏ (?:tiền định: )?hiệu năng\b"), "Hiệu năng"),
    (re.compile(r"\bNhóm nhỏ tiền định: ([^—*\]\n]+?) — ([^\s—][^—\]\n]*)"),
     lambda m: f"Phân nhóm {m[1]}: {_ha_dau(m[2])}"),
    (re.compile(r"\bNhóm nhỏ tiền định: "), "Phân nhóm "),
    (re.compile(r"\bNhóm nhỏ\b"), "Phân nhóm"),
    (re.compile(r"(?<!thảo luận )\bnhóm nhỏ\b(?! hơn)"), "phân nhóm"),
    (re.compile(r"\btiền định\b"), "định trước"),
    # «của đề tài», «đề tài này» là chữ của hồ sơ; tên vai và mã số đề tài giữ nguyên
    (re.compile(r"(?<!chủ nhiệm )(?<!mã )(?<!tên )(?<!mã số )\bđề tài\b(?! (?:cấp|mã|số)\b|:)"), "nghiên cứu"),
    (re.compile(r"\bAUROC\b"), "AUC"),
    # 26/12/2026: «Hai trục» là chữ của quy trình thẩm định, 29/59 bài chép vào Bàn luận
    (re.compile(r"\bHai trục được báo tách riêng: (\w)"), lambda m: m[1].upper()),
    (re.compile(r" ?\bHai trục được báo tách riêng\."), ""),
    (re.compile(r"\byếu tố ([AB]) = «?Yếu tố \1 — ([^«»,;]+?)»?(?=[,;])"), r"yếu tố \1 là \2"),
    # một thuật ngữ tiếng Việt cho mỗi khái niệm, đúng tên ở từ điển chữ viết tắt (OR: tỷ số chênh, HR: tỷ số nguy cơ
    # tức thời); trước đó cùng một bài viết «odds» ở câu kết luận và «tỷ số chênh» ở chú giải
    (re.compile(r"\blog-odds\b"), "logarit số chênh"),
    (re.compile(r"(?<!proportional )\bodds\b(?! ratio)"), "số chênh"),
    (re.compile(r"\bOdds\b(?! [Rr]atio)"), "Số chênh"),
    (re.compile(r"\bCox proportional hazards \(HR\) \+ Kaplan–Meier, log-rank\b"),
     "hồi quy Cox nguy cơ tỷ lệ (HR); Kaplan–Meier và kiểm định log-rank"),
    (re.compile(r"\bhazard tỷ lệ\b"), "nguy cơ tỷ lệ"),
    (re.compile(r"\bhazard\b"), "nguy cơ tức thời"),
    # RR, RD và người không còn theo dõi được (26/12/2026): ba bài điểm xu hướng viết «tỷ số nguy cơ», «hiệu nguy cơ» ở
    # Kết quả rồi «nguy cơ tương đối», «hiệu số nguy cơ» ở Bàn luận; chín bài lẫn «mất dấu» với «mất theo dõi»
    (re.compile(r"\bTỷ số nguy cơ\b(?! tức thời| dưới phân)"), "Nguy cơ tương đối"),
    (re.compile(r"\btỷ số nguy cơ\b(?! tức thời| dưới phân)"), "nguy cơ tương đối"),
    (re.compile(r"(?<![Dd]ấu )(?<![Tt]ín )\b([Hh])iệu nguy cơ\b"), r"\1iệu số nguy cơ"),
    # sáu bài bệnh–chứng viết cả «nhóm bệnh» lẫn «nhóm ca bệnh»; «nhóm bệnh tim mạch» là chuyện khác nên giữ
    (re.compile(r"\b([Nn])hóm bệnh(?= (?:và|so với|(?:cao|thấp|lớn|nhỏ|nhiều|ít) hơn(?: so với)?) nhóm chứng\b| *\|)"),
     r"\1hóm ca bệnh"),
    # tên nhóm giữa câu: «Được phân bổ nhóm Chỉ A», tiêu đề cột «Nhóm Chứng kép». Chỉ các chữ này, vì «nhóm Kinh» là tên
    (re.compile(r"\b([Nn]hóm )(Chỉ|Chứng|Can thiệp|Đối chứng|Ca bệnh)\b"), lambda m: m[1] + m[2].lower()),
    (re.compile(r"\bmất theo dõi \(mất dấu\)"), "mất theo dõi"),
    (re.compile(r"\b([Mm])ất dấu\b(?! (?:cách|phẩy|vết)\b)"), r"\1ất theo dõi"),
    (re.compile(r"\bphân tích chính là complete case \(([^()\n]+)\)(?: cho dữ liệu thiếu)?"),
     r"phân tích chính dùng \1 (complete case)"),
    (re.compile(r"\(complete case \+ (?=gán đa trị|MI\b)"), "(ca đầy đủ và "),
    (re.compile(r"(?<=\(không gán đa trị\) đối chiếu )MI\b"), "gán đa trị"),
    (re.compile(r"\bcalibration-in-the-large\b"), "hiệu chuẩn tổng thể"),
    (re.compile(r"(?<!\()\bmeta-regression\b"), "hồi quy gộp (meta-regression)"),
    (re.compile(r"\bStepped-wedge design(?=:)"), "Thiết kế bậc thang"),
    (re.compile(r"\bpilot/feasibility RCT\b"), "pilot/feasibility"),
    # lời công thức của tệp G3 cũ chưa hết câu: «… d = 0,05 Đã áp design effect cụm»
    (re.compile(r"(?<=[\w%)]) +(?=Đã áp design effect cụm \(DE=)"), ". "),
    (re.compile(r"\bĐã áp design effect cụm \(DE=([^\n]+?)=([\d,]+), m=([\d,]+), ICC=([\d,]+)\): n ([\d.]+)→"
                r"([\d.]+) \(~(\d+) cụm\)"), _cau_he_so_thiet_ke),
    (re.compile(r"\bkhóa\b"), "khoá"),
    # «⇒» là ký hiệu của hồ sơ, bài báo viết bằng chữ (26/12/2026: còn ở 19 trong 60 bài). Trước một con số là phép
    # tính, trước chiều của sai lệch là nguyên nhân, còn lại là điều kiện
    (re.compile(r"\s*⇒\s*(?=\d[\d.]* (?:bộ ghép|người))"), ", cần "),
    (re.compile(r"\s*⇒\s*(?=(?:[Nn] = |còn |M2 |KTC |giới hạn )[^.\n]{0,40}\d)"), ", suy ra "),
    (re.compile(r"\s*⇒\s*(?=[^.\n]{0,80}?(?:(?:cao|thấp) hơn|lệch (?:lên|xuống)|thu nhỏ|phóng đại)[^.\n]{0,20}\.)"),
     " nên "),
    (re.compile(r"\s*⇒\s*"), " thì "),
    (re.compile(r"(?<=[)φ])=(?=\d)"), " = "),
    (re.compile(r"\b([Bb])ệnh-([Cc])hứng\b"), r"\1ệnh–\2hứng"),
    (re.compile(r"(?<![\w/&?.])([Nn])=(?=\d)"), r"\1 = "),
    (re.compile(r"\bWriting - (?=original|review)"), "Writing – "),
    # 27/12/2026: số bảng của đề cương trong ngoặc («Cân nặng lúc vào viện (Bảng 3.2)») không trỏ tới bảng nào của bài
    (re.compile(r" ?\((?:xem )?(?:Bảng|Hình) \d+(?:\.\d+)+(?: của đề cương)?\)"), ""),
    (QDSK.NHAC_BANG_DE_CUONG, QDSK.ghi_cua_de_cuong),
    # «(đề cương (8))», «(SAP §8.2)»: mục của kế hoạch phân tích, chỉ để người soạn đối chiếu
    (re.compile(r" ?\((?:đề cương|kế hoạch phân tích(?: thống kê)?|SAP)"
                r"(?: (?:§|mục )?\d+(?:\.\d+)*[a-z]?(?: \(\d+[a-z]?\))?| \(\d+[a-z]?\))\)"), ""),
    # «(Độ đàn hồi gan (kPa)):» ⇒ «(Độ đàn hồi gan, kPa):»
    (re.compile(r"^(\*[^*()\n]+ \([^()\n]+?) \(([^()\n]+)\)\)(?=:\*)", re.M), r"\1, \2)"),
)


#: danh sách viết liền trong một câu: tiêu chí nhận, tiêu chí loại, kết cục phụ
_DONG_LIET_KE = re.compile(r"^(\*Tiêu chí (?:nhận|loại):\* |\*Kết cục phụ:\* *\n)([^\n]+)", re.M)


def _liet_ke_giua_cau(van: str) -> str:
    """Mục thứ hai trở đi của danh sách viết liền mở bằng chữ thường, vì đứng sau dấu chấm phẩy («Tuổi ≥ 60; Có dùng …»
    ở 58 trong 59 bài, trong khi Tóm tắt cùng bài viết «Tuổi ≥ 60; có dùng …»). Chữ viết tắt và tên riêng giữ nguyên."""
    return _DONG_LIET_KE.sub(lambda m: m[1] + re.sub(r"(?<=; )[^;\n]+", lambda x: _ha_dau(x[0]), m[2]), van)


def _mot_kieu_viet(van: str) -> str:
    """Hai cách viết của cùng một chữ về một cách; danh mục tài liệu giữ chữ của nguồn. 59/59 bài lẫn «khoá» với
    «khóa», 47 bài gọi cùng một phân tích là «nhóm nhỏ» ở bảng và «phân nhóm» ở lời văn, 41 bài viết cả «N = 786» lẫn
    «N=262». Lời dặn «thăm dò» lặp ở tên từng phân tích (một bài 14 lần) nay nói một lần ở trước phân tích đầu tiên."""
    dau = van.find(TIEU_DE_TLTK)
    dau = len(van) if dau < 0 else dau
    het = van.find("\n## ", dau + 5)
    het = len(van) if het < 0 else het

    def _sua(chu: str) -> str:
        chu, n = _NHAN_THAM_DO.subn(r"\1Phân nhóm \2**", chu)
        if n:
            chu = _DAU_PHAN_NHOM.sub(lambda m: f"{m[0]}\n{_CAU_THAM_DO}", chu, count=1)
        dau_tien = _NHAN_THAM_DO_KHAC.search(chu)
        if dau_tien:
            i = dau_tien.start()
            chu = f"{chu[:i]}{_CAU_NHAN_THAM_DO}\n" + _NHAN_THAM_DO_KHAC.sub(
                lambda m: f"{m[1]}{f'{m[2][:-1]}; thăm dò)' if m[2].endswith(')') else f'{m[2]} (thăm dò)'}**", chu[i:])
        for mau, thay in _MOT_KIEU:
            chu = mau.sub(thay, chu)
        return CTB.ten_chan_doan(_liet_ke_giua_cau(chu))

    return _sua(van[:dau]) + van[dau:het] + _sua(van[het:])


def _nhom_cua(out_dir: Path, nhan: Mapping[str, Any]) -> Dict[str, str]:
    """{mã nhóm → tên nhóm viết thường} của phân tích chính (đặc tả G6 + từ điển G5)."""
    try:
        tom = json.loads((Path(out_dir) / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    dt = tom.get("dac_ta_phan_tich") if isinstance(tom, dict) else None
    dt = dt if isinstance(dt, dict) else {}
    t1 = tom.get("table1") if isinstance(tom, dict) and isinstance(tom.get("table1"), dict) else {}
    bien = next((str(dt[k]) for k in ("group", "nhom", "bien_nhom", "phoi_nhiem")
                 if isinstance(dt.get(k), str) and dt[k].strip()), str(t1.get("bien_nhom") or ""))
    ma = (nhan.get(bien) or {}).get("ma") if isinstance(nhan.get(bien), dict) else None
    import run_g7_auto as G7  # noqa: PLC0415

    ra: Dict[str, str] = {}
    for k, v in G7.ten_muc_co_khong((nhan.get(bien) or {}).get("nhan"), ma or {}).items():
        ten = str(v).strip()
        if ten:
            ten = _ha_dau(ten)
            ra[str(k)] = ra[f"{k}.0"] = ten
    return ra


_DOI_TRONG_CAU = re.compile(r"\bdoi:\s*(10\.[^\s;]+?)(?=[),.;]*(?:\s|$|\)))", re.I)


def _nguon_chi_co_doi() -> Dict[str, Tuple[str, str]]:
    """{DOI viết thường: (trích dẫn đầy đủ, DOI)} của nguồn phương pháp không có PMID (tạp chí ngoài y khoa, sách) mà bộ
    sinh viết vào bài; dữ kiện đã đối chiếu Crossref và kiểm rút bài ở chính sổ nguồn đó."""
    import mo_hinh_canh_tranh as CT  # noqa: PLC0415
    import pls_sem as PLS  # noqa: PLC0415

    return {doi.lower(): (ten, doi) for ten, doi in (*PLS.NGUON.values(), CT.NGUON_FINE_GRAY)}


def _doi_vao_danh_muc(than: str, sau: str, dong: Dict[int, str]) -> Tuple[str, str]:
    """«(Kock & Hadaya 2018, doi:10.1111/isj.12131)» ⇒ «(Kock & Hadaya 2018 [3])», và nguồn đó vào `dong`.

    26/12/2026: danh mục chỉ dựng từ PMID, nên bài PLS-SEM dẫn bốn nguồn phương pháp ngoài danh mục, một nguồn in trọn
    trích dẫn giữa câu ở bốn chỗ. DOI không có ở danh mục lẫn sổ nguồn thì giữ nguyên chữ, không đoán."""
    so: Dict[str, int] = {}
    for n, d in dong.items():
        for x in _DOI_TRONG_CAU.findall(d):
            so.setdefault(x.lower(), n)
    can = [x.lower() for x in _DOI_TRONG_CAU.findall(than + sau)]
    kho = _nguon_chi_co_doi() if any(x not in so for x in can) else {}
    for x in can:
        if x not in so and x in kho:
            so[x] = max(dong, default=0) + 1
            dong[so[x]] = f"{kho[x][0]}. doi:{kho[x][1]}."

    def _doi(chu: str) -> str:
        for x, n in so.items():
            if x in kho:
                chu = re.sub(rf"\s*\({re.escape(kho[x][0])}\. doi:{re.escape(x)}\)", f" [{n}]", chu, flags=re.I)
            chu = re.sub(rf"\s*\(doi:\s*{re.escape(x)}\)|,?\s*\bdoi:\s*{re.escape(x)}(?![\w/-])", f" [{n}]", chu,
                         flags=re.I)
        return chu

    return _doi(than), _doi(sau)


_DINH_DANH_NGUON = re.compile(r"\bPMID:?\s*(\d{6,9})\b|" + _DOI_TRONG_CAU.pattern, re.I)


def _ten_nam_co_so(than: str, sau: str, dong: Dict[int, str], kho: Iterable[str] = ()) -> Tuple[str, str]:
    """«quy tắc Lu 2016» ⇒ «quy tắc Lu 2016 [8]»: nêu tác giả và năm thì kèm số, trừ khi câu đã có số đó; ngoặc chỉ gồm
    nguồn thì nguồn nào cũng kèm số. Nguồn chưa có trong danh mục mà đề tài đã xác minh (`kho`), hoặc có ở sổ nguồn chỉ
    có DOI và sổ chuẩn báo cáo, thì vào `dong`. Tóm tắt không dẫn tài liệu, nên ngoặc chỉ gồm nguồn ở đó bỏ đi."""
    import cap_trich_dan as CTD  # noqa: PLC0415

    def ma(d: str) -> set:
        return {x.lower() for m in _DINH_DANH_NGUON.finditer(d) for x in m.groups() if x}

    khoa: Dict[str, int] = {x: n for n, d in dong.items() for x in ma(d)}
    tang: List[Dict[int, str]] = [dict(dong), {}, {}]
    for i, ds in ((1, kho), (2, (*(f"{ten}. doi:{doi}." for ten, doi in _nguon_chi_co_doi().values()),
                                 *CTD.CHUAN_BAO_CAO.values()))):
        for d in ds:
            if ma(d) and not ma(d) & khoa.keys():
                n = max((*dong, *tang[1], *tang[2]), default=0) + 1
                tang[i][n] = d
                khoa.update(dict.fromkeys(ma(d), n))
    nguon = {**tang[2], **tang[1], **tang[0]}
    chuan = {ten: next(khoa[x] for x in ma(d) if x in khoa) for ten, d in CTD.NGUON_THEO_TEN.items()}
    tim = CTD.bo_tim_ten_nam(*tang)

    def _bo(m: "re.Match[str]") -> str:
        co = {x[0] for x, _n in tim(m[1])} | set(chuan)
        return "" if all(x["ten"] in co for x in CTD.MOT_NGUON.finditer(m[1])) else m[0]

    def _gan(d: str) -> str:
        khop = {m.end(): n for m, n in tim(d)}
        dat: Dict[int, int] = {}
        trong = []
        for g in CTD.NGOAC_NGUON.finditer(d):
            trong.append(g.span())
            for x in CTD.MOT_NGUON.finditer(d, *g.span(1)):
                n = chuan.get(x["ten"]) or khop.get(x.end("ten"))
                if n and not x["so"]:
                    dat[x.end("ten")] = n
        for m, n in tim(d):
            if any(a <= m.start() < b for a, b in trong):
                continue
            cau = re.split(r"(?<=[.!?]) ", d[:m.start()])[-1] + m[0] + re.split(r"(?<=[.!?]) ", d[m.end():])[0]
            if n not in [x for k in CTD.tim_dau_trich(_TRICH, cau) for x in CTD.mo_rong_dau(k[1])]:
                dat[m.end()] = n
        for vi_tri in sorted(dat, reverse=True):
            dong.setdefault(dat[vi_tri], nguon[dat[vi_tri]])
            d = f"{d[:vi_tri]} [{dat[vi_tri]}]{d[vi_tri:]}"
        return d

    def _mot(t: str) -> str:
        ra, tom = [], False
        for d in t.split("\n"):
            if d.startswith("#"):
                tom = d.startswith(("## TÓM TẮT", "## ABSTRACT"))
            else:
                d = CTD.NGOAC_NGUON.sub(_bo, d) if tom else _gan(d)
            ra.append(d)
        return "\n".join(ra)

    return _mot(than), _mot(sau)


def _danh_so_lai(van: str, kho: Iterable[str] = (), ten_nam: bool = True) -> Tuple[str, List[str]]:
    """PMID, DOI, tên tác giả kèm năm trong thân → số tham khảo; đánh số lại theo thứ tự xuất hiện. `kho`: dòng tài liệu
    đã xác minh của đề tài. `ten_nam=False`: chỉ đánh số lại. Trả (văn bản, tài liệu không được dẫn)."""
    van = _du_chu_pmid(van)
    dau = van.find(TIEU_DE_TLTK)
    if dau < 0:
        return van, []
    het = van.find("\n## ", dau + 5)
    het = len(van) if het < 0 else het
    than, muc, sau = van[:dau], van[dau:het], van[het:]
    dong = {}
    pmid = {}
    for x in muc.splitlines():
        m = _TLTK_DONG.match(x.strip())
        if m:
            dong[int(m[1])] = m[2]
            p = re.search(r"PMID:?\s*(\d{6,9})", m[2])
            if p:
                pmid[p[1]] = int(m[1])
    if not dong:
        return van, []
    than, sau = _doi_vao_danh_muc(than, sau, dong)
    import cap_trich_dan as CTD  # noqa: PLC0415

    kho = list(kho)
    # «(PMID 36828607, 35014147)»: nguồn thứ hai trong ngoặc cũng là nguồn bài đã nhắc
    nhac = {x for m in re.finditer(rf"{_PMID_NGOAC.pattern}|{_PMID_LE.pattern}", than + sau)
            for x in re.findall(r"\d{6,9}", m[0])}
    for d in (*kho, *CTD.CHUAN_BAO_CAO.values(), *CTD.CONG_CU_DANH_GIA.values()):
        p = re.search(r"PMID:?\s*(\d{6,9})", d)
        if p and p[1] not in pmid and p[1] in nhac:
            pmid[p[1]] = max(dong) + 1
            dong[pmid[p[1]]] = d

    def _ngoac(m: "re.Match[str]") -> str:
        ds = re.findall(r"\d{6,9}", m[0])
        co = "".join(f"[{pmid[x]}]" for x in ds if x in pmid)
        # 25/12/2026: tài liệu chưa có trong danh mục phải còn chữ PMID — bản cũ in số trơ «([3], 35014147)»
        thieu = "; ".join(f"PMID {x}" for x in ds if x not in pmid)
        return " " + " ".join(x for x in (co, f"({thieu})" if thieu else "") if x)

    def _le(m: "re.Match[str]") -> str:
        return f" [{pmid[m[1]]}]" if m[1] in pmid else m[0]

    def _doi_pmid(t: str) -> str:
        t = re.sub(r"(\[\d+\]) \(PMID:?\s*\d{6,9}, năm (\d{4})\)", r"\1 (\2)", t)
        return re.sub(r"(\[\d+\])(?:\s*\1)+", r"\1", _PMID_LE.sub(_le, _PMID_NGOAC.sub(_ngoac, t)))

    than, sau = _doi_pmid(than), _doi_pmid(sau)
    if ten_nam:
        than, sau = _ten_nam_co_so(than, sau, dong, kho)
    # tuyên bố đăng cùng lúc ở hai tạp chí (TARGET 2025: BMJ và JAMA) chỉ ghi một dòng
    khoa_bai: Dict[str, int] = {}
    cung = {n: khoa_bai.setdefault(CTD.khoa_ten_bai(d) or str(n), n) for n, d in dong.items()}
    thu_tu: List[int] = []
    for m in CTD.tim_dau_trich(_TRICH, than + sau):
        for n in CTD.mo_rong_dau(m[1]):
            if n in dong and cung[n] not in thu_tu:
                thu_tu.append(cung[n])
    if not thu_tu:
        return van, []
    vi_tri = {n: i for i, n in enumerate(thu_tu, 1)}
    moi = {n: vi_tri[g] for n, g in cung.items() if g in vi_tri}

    def _so(m: "re.Match[str]") -> str:
        if CTD.la_khoang_so(m.string[:m.start()], m[1]):   # trung vị [tứ phân vị] trong bảng, không phải trích dẫn
            return m[0]
        ds = CTD.mo_rong_dau(m[1])
        return "".join(dict.fromkeys(f"[{moi[n]}]" for n in ds)) if all(n in moi for n in ds) else m[0]

    than, sau = _TRICH.sub(_so, than), _TRICH.sub(_so, sau)
    ds = "\n".join(f"[{moi[n]}] {dong[n]}" for n in thu_tu)
    bo = [f"[{n}] {dong[n][:90]}" for n in dong if n not in moi]
    return than + f"{TIEU_DE_TLTK}\n\n{ds}\n" + sau, bo


def _bang_dau_dien_giai(out_dir: Path, study: str) -> List[str]:
    """Các dòng của bảng đầu trong `G6_DIEN_GIAI` (bảng tổng hợp ước lượng), còn nguyên cột nguồn; không có ⇒ []."""
    try:
        van = (Path(out_dir) / f"G6_DIEN_GIAI_{study}.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    khoi: List[str] = []
    for d in van.splitlines():
        if d.startswith("|"):
            khoi.append(d)
        elif khoi:
            break
    return khoi


def _bang_dien_giai(out_dir: Path, study: str) -> List[str]:
    """Bảng tổng hợp ước lượng (bảng đầu của `G6_DIEN_GIAI`), bỏ cột nguồn tệp; không có ⇒ []."""
    khoi = _bang_dau_dien_giai(out_dir, study)
    if len(khoi) < 3:
        return []
    cot = [c.strip().casefold() for c in khoi[0].strip().strip("|").split("|")]
    if not any("khoảng tin cậy" in c or "ktc" in c or "ci" in c for c in cot):
        return []
    giu = [i for i, c in enumerate(cot) if not c.startswith("nguồn")]

    def _o(d: str) -> List[str]:
        o = [c.strip() for c in d.strip().strip("|").split("|")]
        return [o[i] if i < len(o) else "" for i in giu]

    return [f"| {' | '.join(_o(khoi[0]))} |", "|" + "---|" * len(giu)] + [f"| {' | '.join(_o(d))} |" for d in khoi[2:]]


#: lý do dài sau tên «Định nghĩa thay thế: «A» thay «B»» — giữ ở dòng tiêu đề của phân tích, bỏ ở tên bảng và tên hình
_LY_DO_SAU_TEN = re.compile(r"(Định nghĩa thay thế: «[^»]*» thay «[^»]*»(?:, hiệu ứng trên mỗi [^—\n]*?)?)( — .+)")
#: «p = 1,0» là số tròn của máy (kiểm định chính xác cho đúng 1), cạnh nó mọi giá trị p khác có ba chữ số lẻ
_P_TRONG_CAU = re.compile(r"(?<!\w)(p = )(\d,\d{4,}|1,0)(?![\d%])")


def _p_ba_so(o: str) -> str:
    """Giá trị p của bản nộp: ba chữ số lẻ, dưới 0,001 ghi «< 0,001». Làm tròn mà chạm đúng mốc 0,05 thì giữ nguyên, vì
    người đọc không còn biết p nằm phía nào của ngưỡng."""
    t = o.strip()
    if re.fullmatch(r"< 0,000\d*", t):
        return "< 0,001"
    if not re.fullmatch(r"[01],\d+", t):
        return o
    v = Decimal(t.replace(",", "."))
    if v < Decimal("0.001"):
        return "< 0,001"
    tron = _lam_tron(t, 3)
    return t if v != tron == Decimal("0.05") else str(tron).replace(".", ",")


def _p_cua_ban_nop(dong: List[str]) -> List[str]:
    """Cột p của mọi bảng và «p = …» trong câu cùng một cách viết (24/12/2026: một bảng từng có «0,0068», «0,73»,
    «< 0,0001» cạnh nhau). Chữ «p = 0,50» của phần Cỡ mẫu là tỷ lệ, không phải giá trị p: câu văn chỉ rút số dài hơn ba
    chữ số lẻ, không thêm số 0."""
    ra: List[str] = []
    cot: List[int] = []
    ghep: List[int] = []  # cột «Kiểm định; p»: «Spearman; 0,0013»
    for i, d in enumerate(dong):
        if d.startswith("|"):
            o = d.strip().strip("|").split("|")
            if not (i and dong[i - 1].startswith("|")):
                cot = [j for j, x in enumerate(o) if _COT_P.match(x)]
                ghep = [j for j, x in enumerate(o) if x.rstrip().endswith("; p")]
            elif (cot or ghep) and not re.fullmatch(r"[|\s:-]+", d):
                o = [f" {_p_ba_so(x)} ".replace("  ", " ") if j in cot else
                     re.sub(r"(?<=; )[^;]+?(?=\s*$)", lambda m: _p_ba_so(m[0]), x) if j in ghep else x
                     for j, x in enumerate(o)]
                d = f"|{'|'.join(o)}|"
        else:
            d = re.sub(r"(?<!\w)p < 0,000\d+", "p < 0,001", d)
            d = _P_TRONG_CAU.sub(lambda m: ("p " if _p_ba_so(m[2]).startswith("<") else m[1]) + _p_ba_so(m[2]), d)
        ra.append(d)
    return ra


_N = r"[-−]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?"
_CI = r"(?:KTC 95%|95% ?CI):?"
#: «0,714 (giới: Nữ; KTC 95% 0,660–0,769)»: nhãn ngắn không có số đứng trước khoảng tin cậy vẫn là một bộ ba
_BO_BA = re.compile(rf"(?<![\w.,])(?P<u>{_N})(?P<g> \((?:(?:[^()\d|;]{{1,40}}; )?{_CI} )?|; {_CI} )(?P<a>{_N})"
                    rf"(?P<n>–| đến )"
                    rf"(?P<b>{_N})(?!\d|[.,]\d)")
_KTC_LE = re.compile(rf"^\s*(?P<a>{_N})(?P<n>–| đến )(?P<b>{_N})\s*$")
_TB_SD = re.compile(rf"(?<![\w.,])(?P<m>{_N}) \(SD (?P<s>{_N})\)")
_SO_LE = re.compile(rf"(?<![\w.,]){_N}(?![\d%]|,\d)")
#: số đứng sau các chữ này là mốc định trước hoặc giá trị p, không phải ước lượng: không làm tròn
_KHONG_TRON = re.compile(r"(?:α|\b[pP]\b[^.;|]{0,18}|ngưỡng[^.;|]{0,30}|mức ý nghĩa[^.;|]{0,20}|"
                         r"\bbiên\b[^.;|]{0,20})\s*[=<>≤≥]?\s*$")
_HIEU_TY_LE = re.compile(r"(?:\bRD|[Hh]iệu số (?:tỷ lệ|nguy cơ)|(?<!số )[Tt]ỷ lệ|ICC)[^=:]{0,60}[=:]?\s*$")
#: ước lượng là hiệu số hoặc hệ số trên thang của số đo; không có tỷ số nào chen giữa tên và số
_HIEU_SO_DO = re.compile(r"(?:\bMD\b|β|[Hh]iệu số trung bình|[Hh]ệ số hồi quy|[Cc]hênh lệch trung bình)"
                         r"(?:(?!\b(?:OR|RR|PR|HR|SHR|IRR)\b|[Tt]ỷ số)[^.;\n]|(?<=\d)[.]|[.](?=\d)"
                         r"|;(?= (?:KTC|95%))){0,120}$")
_COT_HIEU_SO_DO = re.compile(r"\bMD\b|β|[Hh]iệu số trung bình|[Hh]ệ số hồi quy")
_COT_P = re.compile(r"^\s*(?:giá trị )?p(?!\w)", re.I)
_BANG_MO_HINH = re.compile(r"\|\s*(?:OR|HR|RR|β|Hệ số)\b")
_COT_KTC = re.compile(rf"^\s*{_CI}")
_COT_TY_LE = re.compile(r"\bRD\b|^\s*Tỷ lệ|Hiệu số (?:tỷ lệ|nguy cơ)")
_COT_SAI_SO = re.compile(r"^\s*(?:SD|SE|Độ lệch chuẩn|Sai số chuẩn)\s*$")
#: hệ số nằm giữa −1 và 1, cả cột cùng một thang: mọi hàng cùng số chữ số lẻ. Cột OR, PR thì không, vì hàng «mỗi năm
#: tuổi» cần nhiều chữ số lẻ hơn hàng «nam so với nữ»
_COT_CHUAN_HOA = re.compile(r"^\s*(?:Tải|Trọng số|r thô|β hiệu chỉnh|HTMT)\b")
_COT_HIEU_CHUAN = re.compile(r"^\s*(?:SMD|Hiệu chuẩn hoá)\b")  # «−0,017» cạnh «−0,0075» trong cùng cột ở 12 bảng
_COT_KHAC = re.compile(r"^\s*(?:n|N|p\b.*|Bậc tự do|df|Nhóm|Nguồn|Ý nghĩa.*)\s*$")


def _so(x: str) -> Decimal:
    return Decimal(x.replace("−", "-").replace(".", "").replace(",", "."))


def _so_le(x: str) -> int:
    return len(x.partition(",")[2])


#: trị tuyệt đối của mọi số trong tệp kết quả G6 của bài đang dựng, tăng dần (kèm bản nhân 100 của số từ 0 tới 1)
_SO_GOC: List[float] = []


def _so_goc_g6(out_dir: Path) -> List[float]:
    """Mọi số thực trong các tệp tóm tắt G6 của đề tài; không đọc được tệp nào ⇒ []."""
    ra: set = set()

    def _di(x: Any) -> None:
        if isinstance(x, float) and x == x and abs(x) != float("inf"):
            ra.add(abs(x))
            if abs(x) <= 1:
                ra.add(round(abs(x) * 100, 9))
        elif isinstance(x, (dict, list)):
            for y in x.values() if isinstance(x, dict) else x:
                _di(y)

    for p in [*Path(out_dir).glob("G6*_analysis_summary.json"), Path(out_dir) / "G6_SAP_ket_qua.json"]:
        try:
            _di(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(ra)


#: các khoảng tin cậy trong tệp kết quả G6 của bài đang dựng: (các số có thể là ước lượng, cận dưới, cận trên)
_BO_GOC: List[Tuple[Tuple[float, ...], float, float]] = []


def _bo_goc_g6(out_dir: Path) -> List[Tuple[Tuple[float, ...], float, float]]:
    """Không đọc được kết quả G6 ⇒ [], làm tròn như thường; cổng G7 báo riêng là chưa so được số."""
    import khop_so_ban_thao as KS  # noqa: PLC0415 — import lười, tránh vòng import

    try:
        return [(b.uoc, x, y) for b in KS.ban_ghi_g6(Path(out_dir)) for x, y in b.khoang]
    except Exception:  # noqa: BLE001 — dựng bản gửi không được hỏng vì một tệp kết quả hỏng
        return []


@contextmanager
def _theo_so_goc(out_dir: Optional[Path]) -> Iterator[None]:
    """Trong khối này `_lam_tron` hỏi lại số gốc của tệp G6; `out_dir` None ⇒ không hỏi."""
    cu, cu_bo = list(_SO_GOC), list(_BO_GOC)
    moi, moi_bo = (_so_goc_g6(out_dir), _bo_goc_g6(out_dir)) if out_dir is not None else ([], [])
    _SO_GOC[:], _BO_GOC[:] = moi, moi_bo
    try:
        yield
    finally:
        _SO_GOC[:], _BO_GOC[:] = cu, cu_bo


def _goc_cua_bo_ba(x: str, bo: Sequence[str]) -> List[float]:
    """Trị tuyệt đối của số gốc ứng với `x` trong bộ ba `bo` (ước lượng, cận dưới, cận trên) đã in: chỉ lấy ở dòng kết
    quả mà cả ba số đều in ra đúng như `bo` (29/12/2026: «−0,155» của một dòng là −0,1546, của dòng khác là −0,1553)."""
    so = [(float(_so(k)), 0.5 * 10 ** -_so_le(k) + 1e-9) for k in bo]
    ra: List[float] = []
    for he in (1, 100):
        for uoc, a, b in _BO_GOC:
            u = [y * he for y in uoc if abs(y * he - so[0][0]) <= so[0][1]]
            if u and abs(a * he - so[1][0]) <= so[1][1] and abs(b * he - so[2][0]) <= so[2][1]:
                ra += [abs(y) for k, ds in zip(bo, (u, [a * he], [b * he])) if k == x for y in ds]
    return [y for y in ra if abs(y - abs(float(_so(x)))) > 1e-12]  # số gốc cũng đã làm tròn thì không cho biết gì


def _lam_tron(x: str, d: int, bo: Sequence[str] = ()) -> Decimal:
    """Số `x` (kiểu Việt) làm tròn còn d chữ số lẻ. Bản .md đã làm tròn một lần từ tệp G6, nên số kết thúc bằng đúng 5
    ở chỗ cắt có thể làm tròn sai hướng: 0,54348 ⇒ «0,5435» ⇒ «0,544», đúng ra là 0,543 (24/12/2026, bài một nhánh in
    54,3% ở Bàn luận và 0,544 ở Kết quả). Gặp số như vậy thì nhìn số gốc: mọi số gốc in ra thành `x` đều nhỏ hơn `x` ⇒
    làm tròn xuống; không tìm được hoặc không thống nhất ⇒ làm tròn lên như thường. `bo`: bộ ba chứa `x`, để tìm đúng
    dòng kết quả thay vì mọi số gần `x` trong tệp."""
    v, le = _so(x), _so_le(x)
    huong = ROUND_HALF_UP
    if _SO_GOC and re.fullmatch(r"50*", x.partition(",")[2][d:]):
        a, nua = abs(float(v)), 0.5 * 10 ** -le
        goc = (_goc_cua_bo_ba(x, bo) if bo else []) \
            or _SO_GOC[bisect_left(_SO_GOC, a - nua):bisect_right(_SO_GOC, a + nua)]
        # 30/12/2026: tệp G6 mới có cả số đã làm tròn (0,1835) lẫn số đầy đủ (0,18349); số bằng đúng `x` thì bỏ
        goc = [y for y in goc if abs(y - a) > 1e-12] or goc
        huong = ROUND_DOWN if goc and all(y < a for y in goc) else huong
    return v.quantize(Decimal(1).scaleb(-d), rounding=huong)


def _in_so(x: str, d: int, bo: Sequence[str] = ()) -> str:
    """Số `x` (kiểu Việt) làm tròn còn d chữ số lẻ, giữ dấu chấm ngăn nghìn và ký tự dấu trừ đang dùng. Từ 5 chữ số phần
    nguyên thì luôn có dấu ngăn nghìn (K11) — 25/12/2026: bảng chi phí từng in «649953 (542092–760654)»."""
    v = _lam_tron(x, d, bo)
    t = f"{abs(v):,.{d}f}" if "." in x or abs(v) >= 10000 else f"{abs(v):.{d}f}"
    return (x[0] if v < 0 else "") + t.replace(",", "·").replace(".", ",").replace("·", ".")


def _tu_le(v: Decimal) -> int:
    """⌈−log10 v⌉ của độ rộng khoảng tin cậy: rộng 0,65 ⇒ 1; rộng 0,016 ⇒ 2; rộng 8 ⇒ 0."""
    k = 0
    while v > 0 and v * (10 ** k) < 1 and k < 6:
        k += 1
    return k


def _chu_so_bo_ba(u: str, a: str, b: str, ty_le: bool = False, le_tu: int = 3, hieu: bool = False) -> Optional[int]:
    """Số chữ số lẻ chung cho ước lượng và hai cận; None khi không số nào dài tới `le_tu` chữ số lẻ.

    Đủ để thấy độ rộng của khoảng tin cậy, không hơn: hai chữ số lẻ (một khi ước lượng từ 10 trở lên), ba khi là hiệu số
    tỷ lệ, thêm khi khoảng tin cậy hẹp. Cận không bao giờ được làm tròn cho chạm 0 hoặc 1, vì người đọc không còn biết
    khoảng tin cậy có chứa giá trị «không khác biệt» hay không. Có số âm thì đó là hiệu số, mốc chỉ là 0 (26/12/2026:
    «−2,435 (−5,873 đến 1,003)» đứng cạnh «−2,78 (−8,49 đến 2,93)»). Hiệu số (`hieu`, hoặc có số âm) giữ hai chữ số lẻ
    tới 100: đơn vị của nó là đơn vị đo nên hai phân nhóm phải cùng độ chính xác (27/12/2026: «−6,16» cạnh «−10,6»)."""
    dai = max(map(_so_le, (u, a, b)))
    if dai < le_tu:
        return None
    x = [_so(k) for k in (u, a, b)]
    hieu = hieu or min(x) < 0
    d = max(1 if abs(x[0]) >= (100 if hieu else 10) else 2, _tu_le(x[2] - x[1]) + 1,
            3 if ty_le and max(map(abs, x)) <= 1 else 0)
    while d < dai and any(k != m == k.quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
                          for k in x[1:] for m in ((Decimal(0),) if hieu else (Decimal(0), Decimal(1)))):
        d += 1
    return min(d, dai)


def _chu_so_le(x: str) -> int:
    """Số đứng riêng: từ 10 trở lên một chữ số lẻ, từ 1 tới 10 hai, dưới 1 ba (ít nhất hai chữ số có nghĩa)."""
    v = abs(_so(x))
    return min(_so_le(x), 1 if v >= 10 else 2 if v >= 1 else max(3, _tu_le(v) + 1))


_MOI_N_DON_VI = re.compile(r"(\bmỗi [\d.]+),0(?= (?:đơn vị|người–))")


def _tron_cau(d: str, le_tu: int = 3) -> str:
    """Làm tròn số trong một câu: bộ ba ước lượng–khoảng tin cậy, trung bình (SD), rồi số đứng riêng dài từ `le_tu`
    chữ số lẻ. Giá trị p và mốc định trước giữ nguyên."""
    giu: List[str] = []
    d = _MOI_N_DON_VI.sub(r"\1", d)  # «mỗi 1000,0 đơn vị người–thời gian»

    def _cat(chu: str) -> str:
        giu.append(chu)
        return f"\x00{len(giu) - 1}\x00"

    def _ba(m: "re.Match[str]") -> str:
        k = _chu_so_bo_ba(m["u"], m["a"], m["b"], bool(_HIEU_TY_LE.search(d[:m.start()][-90:])), le_tu,
                          bool(_HIEU_SO_DO.search(d[:m.start()][-160:])))
        u, a, b = (m[x] if k is None else _in_so(m[x], k, m.group("u", "a", "b")) for x in "uab")
        return _cat(f"{u}{m['g']}{a}{m['n']}{b}")

    cap = [m for m in _TB_SD.finditer(d) if max(_so_le(m["m"]), _so_le(m["s"])) >= 3]
    k_sd = min((_chu_so_le(m["s"]) for m in cap), default=0)
    d = _BO_BA.sub(_ba, d)
    if cap:
        d = _TB_SD.sub(lambda m: _cat(f"{_in_so(m['m'], k_sd)} (SD {_in_so(m['s'], k_sd)})"), d)
    d = _SO_LE.sub(lambda m: m[0] if _so_le(m[0]) < le_tu or _KHONG_TRON.search(d[:m.start()][-60:])
                   else _in_so(m[0], _chu_so_le(m[0])), d)
    return re.sub(r"\x00(\d+)\x00", lambda m: giu[int(m[1])], d)


_TB_DLC = re.compile(rf"(?<![\w.,])(?P<m>{_N}) ± (?P<s>{_N})(?!\d|[.,]\d)")
_TV_TPV = re.compile(rf"(?<![\w.,])(?P<m>{_N}) \[(?P<a>{_N})(?P<n>–| đến )(?P<b>{_N})\]")


def _tron_mo_ta(o: List[str]) -> List[str]:
    """Trung bình ± độ lệch chuẩn và trung vị [khoảng tứ phân vị] của một hàng Bảng 1: các nhóm cùng số chữ số lẻ;
    «63,00 [52,00–74,00]» in thành «63 [52–74]»."""
    sd = [m["s"] for x in o for m in _TB_DLC.finditer(x)]
    tv = [m for x in o for m in _TV_TPV.finditer(x)]
    k1 = 1 if any(abs(_so(x)) >= 10 for x in sd) else 2
    lon = max((abs(_so(m["m"])) for m in tv), default=Decimal(0))
    nguyen = all(_so(m[c]) == _so(m[c]).to_integral_value() for m in tv for c in "mab")
    k2 = 0 if nguyen or lon >= 1000 else 1 if lon >= 10 else 2

    def _in(x: str, k: int) -> str:
        return _in_so(x, min(k, _so_le(x)))

    return [_TV_TPV.sub(lambda m: f"{_in(m['m'], k2)} [{_in(m['a'], k2)}{m['n']}{_in(m['b'], k2)}]",
                        _TB_DLC.sub(lambda m: f"{_in(m['m'], k1)} ± {_in(m['s'], k1)}", x)) for x in o]


_TV_TRONG_CAU = re.compile(rf"(?P<dau>trung vị )(?P<m>{_N})(?P<giua> \(khoảng tứ phân vị )(?P<tpv>{_N}(?:–| đến ){_N})")


def _tron_cau_mo_ta(d: str) -> str:
    """Câu mô tả một số đo cùng số chữ số lẻ với Bảng 1 (27/12/2026: câu in «47,00 (37,00–57,00)», bảng in «47
    [37–57]»)."""
    def _cau(m: "re.Match[str]") -> str:
        so = _tron_mo_ta([f"{m['m']} [{m['tpv']}]"])[0]
        return m["dau"] + so[:-1].replace(" [", m["giua"], 1)

    return _TV_TRONG_CAU.sub(_cau, d) if _TV_TRONG_CAU.search(d) else _tron_mo_ta([d])[0]


#: 25/12/2026: số nguyên từ 5 chữ số trong bảng kết quả viết có dấu ngăn nghìn (K11): bảng chi phí từng in «649953 |
#: 542092–760654» cạnh câu «3.249.763 VND». Cột mã, năm, PMID, số đăng ký, hạt giống ngẫu nhiên không phải số đếm.
_NGHIN_TRON = re.compile(r"(?<![\w.,/:])(?<!PMID )(?<!hạt giống )(?<!ngẫu nhiên )(?<!seed )(?<!mã )"
                         r"\d{5,}(?!\w|[.,/:]\d)")
_COT_MA = re.compile(r"PMID|DOI|\bmã\b|đăng ký|\bnăm\b|\bseed\b", re.I)


def _tron_bang(hang: List[str]) -> List[str]:
    """Bảng: ước lượng, sai số chuẩn và khoảng tin cậy của một dòng cùng số chữ số lẻ; cột trung bình và độ lệch chuẩn
    cùng số chữ số lẻ trong cả bảng."""
    o = [d.strip().strip("|").split("|") for d in hang]
    dau, cot_p = o[0], [j for j, x in enumerate(o[0]) if _COT_P.match(x)]
    ktc = next((j for j, x in enumerate(dau) if _COT_KTC.match(x)), None)
    sai = [j for j, x in enumerate(dau) if _COT_SAI_SO.match(x)]
    do = next((j for j, x in enumerate(dau) if x.strip() == "Thước đo"), None)
    uoc = None if ktc is None else next((j for j in range(ktc - 1, 0, -1) if j not in sai and j not in cot_p
                                         and not _COT_KHAC.match(dau[j])), None)
    tb = [j for j, x in enumerate(dau) if re.match(r"^\s*Trung bình\s*$", x)]
    la_so = re.compile(rf"^\s*{_N}\s*$")
    than = [r for r in o[1:] if not re.fullmatch(r"[\s:|-]*", "".join(r)) and len(r) == len(dau)]
    # mốc thời gian là số nguyên mà tệp máy ghi «12.0»
    moc = [j for j, x in enumerate(dau) if re.match(r"\s*Mốc(?: \([^|]*\))?\s*$", x)
           and all(re.search(r"\d,0 $", r[j]) for r in than)]
    sd = [r[j].strip() for r in than for j in sai if tb and la_so.match(r[j])]
    k_sd = min(map(_chu_so_le, sd)) if any(_so_le(x) >= 3 for x in sd) else None
    def _ca_o(x: str) -> "Optional[re.Match[str]]":
        m = _BO_BA.match(x.strip())
        return m if m and x.strip()[m.end():] == ")" else None

    chuan_hoa, hieu_chuan = {}, [j for j, x in enumerate(dau) if _COT_HIEU_CHUAN.match(x)]
    for j in range(1, len(dau)):
        ba = [m for r in than for m in [_ca_o(r[j])] if m] if _COT_CHUAN_HOA.match(dau[j]) else []
        k_ba = [k for m in ba for k in [_chu_so_bo_ba(m["u"], m["a"], m["b"])] if k is not None]
        if k_ba and len(ba) == sum(bool(r[j].strip()) for r in than) == len(k_ba):
            chuan_hoa[j] = max(k_ba)
    # 26/12/2026: bảng một trung bình mỗi người (loạt N-of-1) — mọi hàng cùng một số đo nên cùng số chữ số lẻ
    k_tb = None
    if uoc is not None and ktc is not None and dau[uoc].strip() == "Trung bình":
        k_tb = min((k for r in than for m in [_KTC_LE.match(r[ktc])] if m and la_so.match(r[uoc])
                    for k in [_chu_so_bo_ba(r[uoc].strip(), m["a"], m["b"])] if k is not None), default=None)
    for r in than:
        xong = set(cot_p)
        for j, k in chuan_hoa.items():
            m = _ca_o(r[j])
            if m:
                bo = m.group("u", "a", "b")
                r[j] = f" {_in_so(m['u'], k, bo)}{m['g']}{_in_so(m['a'], k, bo)}{m['n']}{_in_so(m['b'], k, bo)}) "
            xong.add(j)
        for j in hieu_chuan:
            if la_so.match(r[j]):
                r[j] = f" {_in_so(r[j].strip(), min(3, _so_le(r[j].strip())))} "
                xong.add(j)
        m = _KTC_LE.match(r[ktc]) if ktc is not None and uoc is not None and la_so.match(r[uoc]) else None
        if m:
            k = _chu_so_bo_ba(r[uoc].strip(), m["a"], m["b"],
                              bool(_COT_TY_LE.search(dau[uoc]) or do is not None and _COT_TY_LE.search(r[do])),
                              hieu=bool(_COT_HIEU_SO_DO.search(dau[uoc] if do is None else r[do])))
            k = k if k_tb is None else k_tb
            if k is not None:
                bo = (r[uoc].strip(), m["a"], m["b"])
                r[ktc] = f" {_in_so(m['a'], k, bo)}{m['n']}{_in_so(m['b'], k, bo)} "
                for j in [uoc, *(j for j in sai if not tb and la_so.match(r[j]))]:
                    r[j] = f" {_in_so(r[j].strip(), k, bo if j == uoc else ())} "
                    xong.add(j)
            xong |= {ktc, uoc}
        if k_sd is not None:
            for j in tb + sai:
                if j not in xong and la_so.match(r[j]):
                    r[j] = f" {_in_so(r[j].strip(), k_sd)} "
                    xong.add(j)
        for j in moc:
            r[j] = r[j].replace(",0 ", " ")
        r[1:] = _tron_mo_ta(r[1:])
        # 26/12/2026: «87,8 (SD 10,1)» cạnh «81,14 (SD 9,36)» trên cùng một hàng — các ô trung bình (SD) của một hàng
        # cùng số chữ số lẻ
        cap = [m for x in r[1:] for m in _TB_SD.finditer(x) if max(_so_le(m["m"]), _so_le(m["s"])) >= 3]
        k_o = min((_chu_so_le(m["s"]) for m in cap), default=None)
        if k_o is not None:
            r[1:] = [_TB_SD.sub(lambda m, k=k_o: f"{_in_so(m['m'], k)} (SD {_in_so(m['s'], k)})", x) for x in r[1:]]
        for j, x in enumerate(r):
            if j not in xong:
                r[j] = _tron_cau(x)
            if "KTC 95%" in dau[j]:  # tiêu đề cột đã nói KTC 95% thì ô không nói lại
                r[j] = r[j].replace("(KTC 95% ", "(")
            if not _COT_MA.search(dau[j]):
                r[j] = _NGHIN_TRON.sub(lambda m: f"{int(m[0]):,}".replace(",", "."), r[j])
    moi = iter(than)
    return [d if i == 0 or re.fullmatch(r"[|\s:-]+", d) or len(r) != len(dau) else f"|{'|'.join(next(moi))}|"
            for i, (d, r) in enumerate(zip(hang, o))]


def _tron_so(dong: List[str], bang_he_so: bool = False) -> List[str]:
    """Số của bản nộp theo cách trình bày của tạp chí y khoa: không in bốn chữ số lẻ của tệp máy.

    24/12/2026 (đọc bài như phản biện): «140,9744 (SD 18,9488)», «PR 1,3899 (1,103–1,7514)» — độ chính xác giả, và một
    dòng mà ba số ba kiểu. Bản .md vẫn giữ số gốc để đối chiếu. Phần Kết quả và Kết quả bổ sung áp trọn; phần khác
    chỉ rút số dài từ bốn chữ số lẻ, để không đụng số người viết trích từ bài khác. `bang_he_so`: bài mô hình dự báo —
    hệ số phải đủ chữ số để người khác tính lại được (TRIPOD+AI), nên giữ nguyên bảng hệ số và câu nêu phương trình."""
    ra: List[str] = []
    muc, i = "", 0
    while i < len(dong):
        d = dong[i]
        if d.startswith("## "):
            muc = d
        kq = muc.startswith(("## III.", TIEU_DE_BO_SUNG))
        if d.startswith("|"):
            j = i
            while j < len(dong) and dong[j].startswith("|"):
                j += 1
            ra += _tron_bang(dong[i:j]) if kq and not (bang_he_so and _BANG_MO_HINH.search(d)) else dong[i:j]
            i = j
            continue
        if not d.startswith(("![", "#")) and not muc.startswith((TIEU_DE_TLTK, "## PHỤ LỤC")):
            # 25/12/2026: Tóm tắt nêu lại số của phần Kết quả nên làm tròn như phần Kết quả («0,200 (0,079–0,329)» ở tóm
            # tắt, «0,20 (0,08–0,33)» ở bảng); Bàn luận còn trích số của bài khác nên giữ
            d = d if bang_he_so and "hằng số = " in d else _tron_cau(d, 3 if kq or muc.startswith("## TÓM TẮT") else 4)
            if kq and (d.startswith("Mô tả ") or _TV_TRONG_CAU.search(d)):
                d = _tron_cau_mo_ta(d)
        ra.append(d)
        i += 1
    return ra


_DOAN_CO_TRICH = re.compile(r"\[\d|PMID|và cộng sự")
_BA_O_BANG = re.compile(rf"\|\s*(?P<u>{_N})\s*\|\s*(?P<a>{_N})(?P<n>–| đến )(?P<b>{_N})\s*(?=\|)")
_SO_BA_LE = re.compile(r"(?<![\w.,])(?:0,[1-9]\d{2,}|[1-9],\d{3,})(?![\d%]|,\d)")


def _cung_so_le_voi_ket_qua(cu: Sequence[str], moi: Sequence[str]) -> List[str]:
    """Bàn luận và Kết luận nêu lại số của chính bài với đúng số chữ số lẻ ở phần Kết quả (26/12/2026: «β = 0,322» ở Bàn
    luận, «0,32» ở Tóm tắt và Bảng 8). Chỉ đổi số mà phần Kết quả của bản làm việc có, bản gửi đi đã rút còn hai chữ số
    lẻ; câu có trích dẫn là số của bài khác, và giá trị p, ngưỡng định trước thì giữ nguyên. Bộ ba ước lượng–khoảng
    tin cậy lấy đúng bộ đã in ở Kết quả, không làm tròn lại (0,0749 in «0,075» ở bản làm việc và «0,07» ở bảng)."""
    def _khoa(m: "re.Match[str]") -> Tuple[str, ...]:
        return tuple(m[k].replace("-", "−") for k in "uab")

    ba: Dict[Tuple[str, ...], Tuple[str, str, str]] = {}
    for x, y in zip(cu, moi):
        for mau in (_BO_BA, _BA_O_BANG):
            truoc, sau = list(mau.finditer(x)), list(mau.finditer(y))
            if len(truoc) == len(sau):
                ba.update({_khoa(m): (n["u"], n["a"], n["b"]) for m, n in zip(truoc, sau) if _khoa(m) != _khoa(n)})

    def _bo(m: "re.Match[str]") -> str:
        t = ba.get(_khoa(m))
        return f"{t[0]}{m['g']}{t[1]}{m['n']}{t[2]}" if t else m[0]

    def _phan(dong: Sequence[str], *dau: str) -> str:
        ra, trong = [], False
        for d in dong:
            trong = d.startswith(dau) if d.startswith("## ") else trong
            ra += [d] if trong else []
        return "\n".join(ra)

    goc = set(_SO_BA_LE.findall(_phan(cu, "## III.", TIEU_DE_BO_SUNG)))
    goc |= {_in_so(x, 3) for x in goc if _so_le(x) > 3}  # người viết chép số bốn chữ số lẻ thành ba
    nay = _phan(moi, "## III.", TIEU_DE_BO_SUNG)
    con = set(_SO_BA_LE.findall(nay))

    def _so(m: "re.Match[str]") -> str:
        ngan = _in_so(m[0], 2)
        if m[0] not in goc or m[0] in con or _KHONG_TRON.search(m.string[:m.start()][-60:]):
            return m[0]
        return ngan if re.search(rf"(?<![\d.,]){re.escape(ngan)}(?![\d,])", nay) else m[0]

    ra, trong = [], False
    for d in moi:
        trong = d.startswith(("## IV.", "## V.")) if d.startswith("## ") else trong
        ra.append(" ".join(c if _DOAN_CO_TRICH.search(c) else _SO_BA_LE.sub(_so, _BO_BA.sub(_bo, c))
                           for c in re.split(r"(?<=[.!?]) ", d)) if trong else d)
    return ra


def _ten_hinh_gon(dong: List[str]) -> List[str]:
    """Tên hình không chép lại lý do của định nghĩa thay thế. Lý do lấy đúng nguyên văn từ dòng tiêu đề của phân tích,
    nên phần tên riêng của hình phía sau («— Đường cong ROC…») còn nguyên, kể cả khi lý do có gạch ngang."""
    ly = [m[2] for d in dong for m in [_LY_DO_SAU_TEN.match(_CO_SO_NGUOI.split(d)[0].lstrip("*"))]
          if m and d.startswith("**") and _CO_SO_NGUOI.search(d)]
    ra: List[str] = []
    for d in dong:
        if d.startswith(("![Hình", "**Hình")):
            for x in ly:
                d = d.replace(x, "", 1)
        ra.append(d)
    return ra


def _bo_so_nguoi_lap(dong: List[str]) -> List[str]:
    """«Số người theo nhóm: …» đứng ngay trên bảng mà tiêu đề cột đã ghi (N = …) của từng nhóm ⇒ bỏ."""
    ra: List[str] = []
    for i, d in enumerate(dong):
        if d.startswith("Số người theo nhóm:"):
            sau = next((x for x in dong[i + 1:] if x.strip()), "")
            if sau.startswith("|") and len(re.findall(r"\(N ?= ?[\d.]+\)", sau)) >= 2:
                continue
        ra.append(d)
    return ra


#: câu chốt số người phân tích của sổ sàng lọc («104 người được đưa vào phân tích.», «97 SNP ở bước cuối (…).»)
_CAU_CHOT_LUONG = re.compile(r"^([\d.]+) ([^\d(.]+?) (?:được đưa vào phân tích|ở bước cuối(?: \([^()]*\))?)\.\s*$")
_SO_DUOC_PT = re.compile(r"^Số [^:\d]{2,24} được phân tích: ([\d.]+)\.?\s*$")
_DU_DU_LIEU = re.compile(r"^Đủ dữ liệu mọi biến (?P<pham_vi>phân tích|của phân tích chính) \(complete case\): "
                         r"(?P<so>[\d.]+/[\d.]+)(?: (?P<dv>[^\d()]+?))? (?P<pt>\([\d.,]+%\))\.?\s*$")


_THIEU_THEO_BIEN = re.compile(r"^Dữ liệu thiếu theo từng [^():]+(?:\(đếm trước khi loại[^)]*\))?: (.+)$")
_THIEU_0 = re.compile(r"^(.+) thiếu ở 0 (người|SNP|nguồn|thử nghiệm)$")


def _khong_ai_thieu(d: str) -> str:
    """«A thiếu ở 0 người · B thiếu ở 0 người; 0 người thiếu bị loại» ⇒ «không người nào thiếu A hoặc B» (24/12/2026).
    Có một biến thiếu thật thì giữ nguyên bảng kê theo từng biến."""
    m = _THIEU_THEO_BIEN.match(d.rstrip())
    if not m:
        return d
    bien, _, duoi = m[1].partition("; 0 ")
    muc = [_THIEU_0.match(x.strip()) for x in bien.split(" · ")]
    if not all(muc) or re.search(r"\d", duoi):
        return d
    ten = [x[1].strip("`") for x in muc]
    # 26/12/2026: mã của bản ghi không phải số liệu; từ ba biến thì nói gộp (bài gộp mạng lưới từng kể đủ chín tên cột)
    ten = [f"«{t}»" for t in ten if not re.match(r"Mã\b", t)] or [f"«{t}»" for t in ten]
    if len(ten) > 2:
        return f"Dữ liệu thiếu: không {muc[0][2]} nào thiếu dữ liệu ở các biến của phân tích này.  "
    noi = " hoặc ".join(ten)
    return f"Dữ liệu thiếu: không {muc[0][2]} nào thiếu {noi}.  "


def _gon_so_nguoi_phan_tich(dong: List[str], don_vi: str = "người") -> List[str]:
    """Mục Tuyển chọn từng nói một con số ba dòng liền («Đưa vào phân tích: 104 người. / 104 người được đưa vào phân
    tích. / Số người được phân tích: 104», 24/12/2026). Câu ở dòng ngay trên đã kết bằng đúng số đó ⇒ bỏ câu lặp;
    số theo từng nhóm, số khác, hoặc sổ sàng lọc trống thì giữ. 26/12/2026: câu «N người được đưa vào phân tích» đứng
    cách vài dòng cũng tính (6/59 bài); «đủ dữ liệu 578/578» ngay trước «không người nào thiếu dữ liệu trong số 578
    người» thì bỏ (19 bài)."""
    ra: List[str] = []
    for i, d in enumerate(dong):
        truoc = next((x for x in reversed(ra) if x.strip()), "")
        sau = next((x for x in dong[i + 1:] if x.strip()), "")
        m = _CAU_CHOT_LUONG.match(d)
        if m and re.search(rf": {re.escape(m[1])} {re.escape(m[2])}\.\s*$", truoc):
            continue
        m = _SO_DUOC_PT.match(d)
        if m and (re.search(rf"(?:: |^){re.escape(m[1])} [^\d]*?(?:\.|phân tích \([^()]*\)\.)\s*$", truoc)
                  or any(re.match(rf"{re.escape(m[1])} \D{{2,30}} được đưa vào phân tích\b", x) for x in ra)):
            continue
        m = _DU_DU_LIEU.match(d)
        if m and re.match(rf"Không \D{{2,30}} nào thiếu dữ liệu\b.* {re.escape(m['so'].split('/')[0])} ", sau) \
                and len(set(m["so"].split("/"))) == 1:
            continue
        ra.append(f"Đủ dữ liệu ở mọi biến {m['pham_vi']}: {m['so']} {m['dv'] or don_vi} {m['pt']}.  " if m else d)
    return ra


_DAU_MOT_NHOM = re.compile(r"^\| Biến \| (?:Nhóm )?`?([^`|]+?)`? \(N=([\d.]+)\) \| p / kiểm định \|\s*$")


def _bang_mot_nhom(dong: List[str]) -> List[str]:
    """Bảng đặc điểm nền chỉ có một nhóm: không có gì để so sánh nên bỏ cột p toàn «—» và dòng «Số người theo nhóm»
    (24/12/2026). Cột còn một ô khác «—» thì giữ nguyên bảng."""
    i = next((j for j, d in enumerate(dong) if _DAU_MOT_NHOM.match(d)), None)
    if i is None:
        return dong
    het = next((j for j in range(i, len(dong)) if not dong[j].startswith("|")), len(dong))
    than = [[o.strip() for o in d.strip().strip("|").split("|")] for d in dong[i + 2:het]]
    if any(len(o) != 3 or o[2] != "—" for o in than):
        return dong
    m = _DAU_MOT_NHOM.match(dong[i])
    dau = [d for d in dong[:i] if not re.match(r"^Số người theo nhóm[^|\n]*$", d)]
    return [*dau, f"| Biến | {m[1]} (N = {m[2]}) |", "|---|---|", *(f"| {o[0]} | {o[1]} |" for o in than), *dong[het:]]


_DAU_BANG_KIEM = re.compile(r"^(\| Biến \|.+)\| p / kiểm định \|\s*$")
_KHONG_KIEM = re.compile(r"^không kiểm định \(([^|]+)\)$")
_O_P = re.compile(r"^(?:[<>] ?)?\d[.,]\d+$")
#: lý do bộ máy ghi ở ô kiểm định → vế câu của bài báo
_LY_DO_KHONG_KIEM = (
    (re.compile(r"^RCT\b.*$"), "phân nhóm là ngẫu nhiên nên mọi khác biệt ban đầu đều do may rủi"),
    (re.compile(r"^ca và chứng ghép cặp cá thể$"),
     "ca và chứng ghép cặp cá thể, phép so sánh nằm ở mô hình có điều kiện"),
    (re.compile(r"^(các .+ của cùng một người)$"),
     r"\1 không độc lập với nhau, phép so sánh nằm ở mô hình có điều kiện"),
    (re.compile(r"^mô tả nguy cơ sai lệch do mất dấu$"),
     "bảng chỉ mô tả, đặt người thiếu lần đo cạnh người đủ hai lần đo để nhận diện sai lệch do mất dấu"),
    (re.compile(r"^mô tả theo giai đoạn tuyển$"), "bảng chỉ mô tả người tham gia theo giai đoạn tuyển"),
    (re.compile(r"^bảng mô tả, kế hoạch phân tích không định kiểm định$"), "bảng chỉ mô tả người tham gia"),
)


def _gon_cot_kiem_dinh(dong: List[str]) -> List[str]:
    """Bảng đặc điểm mà MỌI hàng cùng một câu «không kiểm định (…)»: bỏ cột cuối, nói lý do một lần dưới bảng.
    24/12/2026 (đọc bài thử nghiệm ngẫu nhiên và bài ghép cặp): cột «p / kiểm định» lặp nguyên một câu ở mười hàng.
    25/12/2026: bảng có trị số p thì cột mang tên «p» (tên phép kiểm ở dòng dưới bảng); hàng không kiểm định là «—», lý
    do nói một lần dưới bảng."""
    ra: List[str] = []
    i = 0
    while i < len(dong):
        m = _DAU_BANG_KIEM.match(dong[i])
        het = next((j for j in range(i, len(dong)) if not dong[j].startswith("|")), len(dong)) if m else i
        than = dong[i + 2:het] if m else []
        cuoi = {d.rstrip().rstrip("|").rsplit("|", 1)[-1].strip() for d in than}
        k = _KHONG_KIEM.match(next(iter(cuoi))) if len(cuoi) == 1 else None
        ly = sorted({x[1] for o in cuoi for x in [_KHONG_KIEM.match(o)] if x})
        if m and not k and all(_O_P.match(o) or _KHONG_KIEM.match(o) for o in cuoi):
            ra += [f"{m[1]}| p |", dong[i + 1],
                   *(re.sub(r"\| không kiểm định \([^|]+\) \|\s*$", "| — |", d).replace("| N/A (0 quan sát) ", "| — ")
                     for d in than)]
            ra += ["", f"*«—»: {'; '.join(ly)}, không kiểm định.*  "] if ly else []
            i = het
            continue
        if not k:
            ra.append(dong[i])
            i += 1
            continue
        ly_do = k[1]
        for mau, chu in _LY_DO_KHONG_KIEM:
            ly_do = mau.sub(chu, ly_do)
        ra += [m[1] + "|", re.sub(r"---\|\s*$", "", dong[i + 1]),
               *(f"{d.rstrip().rstrip('|').rsplit('|', 1)[0]}|" for d in than),
               "", f"Không kiểm định từng biến: {ly_do}.  "]
        i = het
    return ra


def _du_chu_pmid(van: str) -> str:
    """Mỗi mã trong dãy «PMID 1, 2, 3» đều có chữ PMID đứng trước để đổi được ra số tham khảo."""
    return _PMID_DAY.sub(lambda m: m[1] + re.sub(r"\d{6,9}", r"PMID \g<0>", m[2]), van)


#: 27/12/2026 (diễn tập): Tóm tắt chép nguyên câu mã hoá «— = 1 khi …; = 0 khi … Không thể thiếu dữ liệu (…)» của kế
#: hoạch phân tích; người đọc Tóm tắt chỉ cần điều kiện để tính là có kết cục
_MA_HOA_TOM_TAT = re.compile(r"^(\*\*Outcomes:\*\* Kết cục chính: [^\n]*?)\s*—\s*= 1 khi ([^\n]+?); = 0 khi "
                             r"[^\n]*?(;?\s*)$")
#: 27/12/2026: bài trong nước chỉ có DOI nên Tóm tắt còn nguyên «(doi:…; doi:…)»; DOI có thể mang ngoặc riêng. Dòng Đăng
#: ký giữ DOI vì đó là mã của bản đăng ký (OSF, Zenodo)
_DOI_TOM_TAT = re.compile(r"[,;]?\s*(?:\bdoi:\s*|https?://(?:dx\.)?doi\.org/)10\.(?:[^\s;(),]|\([^\s()]*\)|,(?=\S))*"
                          r"(?<![.,])", re.I)
_NGOAC_RONG = re.compile(r"\s*\([\s,;]*\)")
_DONG_DANG_KY = re.compile(r"^\*\*(?:[A-Za-z ]*registration|Đăng ký)\b", re.I)


def _bo_trich_dan_tom_tat(dong: List[str]) -> List[str]:
    """Tóm tắt của bản nộp không dẫn tài liệu (24/12/2026, đọc bài như phản biện: mọi bản thảo giả lập có «[1–3]» trong
    Tóm tắt). Cơ sở dữ liệu in Tóm tắt không kèm danh mục nên số ấy không trỏ tới đâu; hướng dẫn tác giả của
    SpringerOpen và Frontiers ghi «do not cite references in the abstract». Tài liệu vẫn dẫn ở Giới thiệu; bài chỉ được
    dẫn trong Tóm tắt hiện ở danh sách «thân bài không dẫn». Khoảng số trong ngoặc vuông («trung vị 5 [3–9]») giữ
    nguyên."""
    import cap_trich_dan as CTD  # noqa: PLC0415

    ra: List[str] = []
    for d in dong:
        d = _PMID_LE.sub("", _PMID_NGOAC.sub("", _du_chu_pmid(d)))
        d = _MA_HOA_TOM_TAT.sub(r"\1, nghĩa là \2\3", d)
        for m in reversed(CTD.tim_dau_trich(_TRICH, d)):
            d = d[:m.start()].rstrip(" ") + d[m.end():]
        ra.append(d if _DONG_DANG_KY.match(d) else _NGOAC_RONG.sub("", _DOI_TOM_TAT.sub("", d)))
    return ra


def _tach_phan(van: str) -> List[Tuple[str, List[str]]]:
    """[(tiêu đề «## …», các dòng)] — phần đầu trước «##» mang tiêu đề ''."""
    ra: List[Tuple[str, List[str]]] = [("", [])]
    for d in van.splitlines():
        if d.startswith("## "):
            ra.append((d, []))
        else:
            ra[-1][1].append(d)
    return ra


#: 24/12/2026: bài định tính không có ước lượng, khoảng tin cậy hay phép so sánh nào để đặt cạnh nhau
_DINH_TINH_PHU = ["**So sánh mô tả giữa các nhóm người tham gia:**  ",
                  "Số bản gỡ băng mang từng chủ đề theo nhóm người tham gia trình bày ở phần Kết quả bổ sung, chỉ để "
                  "mô tả sự đa dạng của mẫu.  ", ""]


_THEO_DE_CUONG = re.compile(r"theo đề cương|per[- ]protocol", re.I)
_SO_THEO_DE_CUONG = re.compile(r"^(?:Nhóm |Hiệu số |Hiệu chỉnh cụm \(.*?\): (?:RD|MD) = )")


def _khoi_theo_de_cuong(khoi: List[str], bien: Any) -> List[str]:
    """Số của phân tích theo đề cương cho phần Kết quả chính của bài không kém hơn hoặc tương đương.

    24/12/2026: khung này cần kết luận giống nhau ở phân tích theo phân bổ và phân tích theo đề cương (CONSORT mở rộng
    cho thử nghiệm không kém hơn, Piaggio 2012), nhưng bản sạch dời cả khối sang Kết quả bổ sung nên thân bài chỉ còn
    một nửa căn cứ. Bảng mô hình và hình vẫn ở phần bổ sung."""
    dau = [i for i, d in enumerate(khoi) if d.startswith("**`")]
    ra: List[str] = []
    for i, j in zip(dau, dau[1:] + [len(khoi)]):
        so = [d for d in khoi[i + 1:j] if _SO_THEO_DE_CUONG.match(d)]
        if so and _THEO_DE_CUONG.search(khoi[i].split(" — `")[0]):
            ra += [khoi[i], "", *so, ""]
    if not ra:
        return []
    b = f"; biên định trước Δ = {str(bien).replace('.', ',')}" if isinstance(bien, (int, float)) else ""
    return ["**Phân tích theo đề cương, đọc cùng phân tích chính:**  ",
            f"Kết luận theo biên chỉ vững khi hai phân tích cùng cho một kết luận{b}.  ", "", *ra]


def _dau_muc_phu(khoi: List[List[str]]) -> List[str]:
    """Tiêu đề và câu dẫn của bảng phân tích định trước, theo ĐÚNG loại phân tích bài có. 24/12/2026: 21 bài không có
    phân nhóm nào vẫn in «Phân nhóm và phân tích độ nhạy» và «ước lượng phân nhóm chỉ mang tính thăm dò»."""
    ten = [k[0] for k in khoi if k and MUC_PHU.match(k[0])]
    nhom, nhay = any("Phân nhóm" in t for t in ten), any("Phân nhóm" not in t for t in ten)
    td = "Phân nhóm và phân tích độ nhạy" if nhom and nhay else "Phân nhóm" if nhom else "Phân tích độ nhạy"
    return [f"**{td} định trước:**  ",
            "Kết quả chi tiết của từng phân tích trình bày ở phần Kết quả bổ sung"
            + ("; ước lượng phân nhóm chỉ mang tính thăm dò.  " if nhom else ".  ")]


_MA_KHOI = re.compile(r"^\*\*`((?:DN|NC)_[A-Za-z0-9_]+)`\*\*")
_TRUNG_CHINH = re.compile(r"trùng phân tích chính|bằng đúng phân tích chính")


def _phan_tich_trong_bang(out_dir: Path, study: str) -> Optional[set]:
    """Tên tệp nguồn (bỏ `G6_` và đuôi) của các phân tích định trước có dòng trong bảng tổng hợp; None khi bảng vắng
    hoặc không ghi nguồn, tức không biết. Đuôi tệp mỗi loại phân tích một kiểu (`_table4_poisson_pr`, `_ket_qua`,
    `_analysis_summary`) nên giữ cả tên, để `_co_dong_bang` so theo mã phân tích có thật."""
    bang = "\n".join(_bang_dau_dien_giai(out_dir, study))
    return set(re.findall(r"`G6_((?:DN|NC)_\w+)\.\w+`", bang)) if "`G6_" in bang else None


def _co_dong_bang(ma: str, co_dong: set, moi_ma: set) -> bool:
    """Phân tích `ma` có dòng trong bảng: tên tệp mở bằng mã đó và không thuộc mã dài hơn (`DN_a` không nhận nhầm tệp
    của `DN_a_b`)."""
    dai_hon = [x for x in moi_ma if x != ma and x.startswith(f"{ma}_")]
    return any(t.startswith(f"{ma}_") and not any(t.startswith(f"{x}_") for x in dai_hon) for t in co_dong)


#: câu thay cho khối độ nhạy tính lại đúng một phân nhóm đã in
_TRUNG_NHOM = "Cùng số người và cùng kết quả với phân nhóm tương ứng ở trên"


def _cac_phan_tich(khoi: List[List[str]]) -> List[Tuple[List[str], int, int, str, str, str]]:
    """(khối, dòng đầu, dòng sau cuối, mã, tiêu đề, chữ của phần kết quả) của từng phân tích phân nhóm hoặc độ nhạy."""
    ra = []
    for k in khoi:
        if not (k and MUC_PHU.match(k[0])):
            continue
        dau = [i for i, d in enumerate(k) if d.startswith("**`")]
        for i, j in zip(dau, dau[1:] + [len(k)]):
            m, t = _MA_KHOI.match(k[i]), _TIEU_DE_PT.match(k[i])
            if m and t:
                ra.append((k, i, j, m[1], t[2], "\n".join(d.strip() for d in k[i + 1:j] if d.strip())))
    return ra


def _cung_so(a: str, b: str) -> bool:
    """Hai phần kết quả giống hệt nhau, kể cả khi phần đứng cuối mục còn mang thêm đoạn chữ của cả mục («Theo giới tính,
    tỷ lệ…»). 30/12/2026: bài cắt ngang ghi phân nhóm nữ «không nằm trong Bảng 2» dù bảng có dòng nữ."""
    return bool(a and b) and (a == b or a.startswith(b + "\n") or b.startswith(a + "\n"))


def _gop_khoi_trung(khoi: List[List[str]]) -> List[List[str]]:
    """Kế hoạch khai cùng một phép tính ở hai chỗ (phân nhóm nam, độ nhạy theo giới — nam) thì phần bổ sung in số một
    lần; chỗ thứ hai giữ tên phân tích và nói là trùng."""
    pt = _cac_phan_tich(khoi)
    nhom = [so for _k, _i, _j, ma, _t, so in pt if ma.startswith("NC_") and re.search(r"\d", so)]
    for k, i, j, ma, _t, so in reversed(pt):  # từ cuối lên để chỉ số dòng phía trước không đổi
        if ma.startswith("DN_") and any(so == x or x.startswith(so + "\n") for x in nhom):
            k[i + 1:j] = ["", f"{_TRUNG_NHOM}.  ", ""]
    return khoi


def _cau_ngoai_bang(khoi: List[List[str]], co_dong: Optional[set], bo_qua: Tuple[str, ...] = ()) -> List[str]:
    """Câu kể các phân tích định trước không có dòng trong bảng tổng hợp. 24/12/2026: 35 trên 60 bài có định nghĩa thay
    thế, phân tích theo đề cương hoặc một phân nhóm chỉ nằm ở phần bổ sung mà phần chính không nhắc; người đọc tưởng
    bảng đã đủ. Phân tích trùng đúng phân tích chính không kể.

    25/12/2026 (đọc bài cắt ngang): kế hoạch khai «nhóm nhỏ: nam» và độ nhạy «theo giới — nam», cùng một phép tính. Bảng
    có dòng của khối đầu mà câu này vẫn kể khối sau là «không nằm trong bảng» ⇒ khối cùng kết quả với khối đã có dòng
    thì không kể."""
    if co_dong is None:
        return []
    ten: List[str] = []
    moi_ma = {m[1] for k in khoi for d in k for m in [_MA_KHOI.match(d)] if m}
    phan_tich = [(ma, tieu_de, k[i], so) for k, i, _j, ma, tieu_de, so in _cac_phan_tich(khoi)]
    co_so = [so for ma, _t, _d, so in phan_tich if so and _co_dong_bang(ma, co_dong, moi_ma)]
    for ma, tieu_de, dau_khoi, so in phan_tich:
        if _co_dong_bang(ma, co_dong, moi_ma) or any(_cung_so(so, x) for x in co_so) \
                or ma in bo_qua or _TRUNG_NHOM in so or _TRUNG_CHINH.search(f"{dau_khoi} {so}"):
            continue
        chu = _LY_DO_SAU_TEN.sub(r"\1", re.sub(r" — _[^_]+_$", "", tieu_de)).rstrip(" .;")
        chu = re.sub(r"^Nhóm nhỏ tiền định: ", "nhóm nhỏ ", chu)
        ten.append(_ha_dau(chu))
    if not ten:
        return []
    return [f"Phân tích định trước không nằm trong bảng trên, số ở phần Kết quả bổ sung: {'; '.join(ten)}.  ", ""]


def _tach_don_bien(k: List[str], dau_gop: str) -> Tuple[List[str], List[str]]:
    """(phần giữ, phần dời) của mục Kết cục phụ có bảng gộp đơn biến: chi tiết từng yếu tố đã có dòng trong bảng gộp thì
    dời sang Kết quả bổ sung. 24/12/2026: bài mười hai yếu tố có 28 bảng trong thân bài."""
    ma = {x for d in k if d.startswith(dau_gop) for x in re.findall(r"`([^`]+)`", d)}
    if not ma:
        return k, []
    giu: List[str] = []
    doi: List[str] = []
    dang_doi = False
    for d in k:
        m = re.match(r"^\*\*`([^`]+)`\*\*", d)
        if m or d.startswith("**"):
            dang_doi = bool(m and m[1] in ma)
        (doi if dang_doi else giu).append(
            "*Chi tiết từng yếu tố (số nhóm, hiệu số nguy cơ, gán đa trị) ở phần Kết quả bổ sung.*  "
            if d.startswith(dau_gop) else d)
    return giu, ["**Phân tích đơn biến, chi tiết từng yếu tố:**  ", "", *doi] if doi else []


def _rut_ket_qua(dong: List[str], bang: List[str], dinh_tinh: bool = False,
                 khung_bien: Optional[Mapping[str, Any]] = None,
                 co_dong: Optional[set] = None) -> Tuple[List[str], List[str]]:
    """(phần Kết quả gọn, phần chuyển sang Kết quả bổ sung): chi tiết phân nhóm và độ nhạy, hình từ thứ ba.

    `khung_bien`: khối diễn giải theo biên của G6 (bài không kém hơn, tương đương) — có thì giữ số theo đề cương ở phần
    chính. `co_dong`: mã phân tích đã có dòng trong bảng tổng hợp; None là không biết."""
    chinh: List[str] = []
    phu: List[str] = []
    khoi: List[List[str]] = [[]]
    for d in dong:
        if d.startswith("**") and re.match(r"^\*\*[^*`]+:?\*\*\s*$", d) and not d.startswith("**Hình"):
            # 23/12/2026 (bài PLS-SEM): tiêu đề con không có dấu hai chấm («Mô hình đo lường…») thuộc phân nhóm đang mở;
            # tách ra thì bảng của nhóm nam nằm lẫn trong phần chính mà không có tên nhóm
            if not (khoi[-1] and MUC_PHU.match(khoi[-1][0]) and not d.rstrip().endswith(":**")):
                khoi.append([])
        khoi[-1].append(d)
    khoi = _gop_khoi_trung(khoi)
    da_bang = False
    import run_g7_auto as G7  # noqa: PLC0415 — mô-đun lớn, chỉ nạp khi cần

    # 24/12/2026: độ nhạy khác phía với phân tích chính phải ở phần chính, không nằm riêng ở phần bổ sung. 25/12/2026
    # (đọc bài ngẫu nhiên theo cụm): câu đứng ở chỗ khối độ nhạy nên nằm lẫn cuối khối «Tác hại», và bộ gọn khối tác hại
    # theo cụm bỏ mất câu trái chiều ⇒ câu đi liền dưới bảng tổng hợp
    doi_chieu = [d for k in khoi if k and MUC_PHU.match(k[0]) for d in k if d.startswith(G7.DAU_DOI_CHIEU_DO_NHAY)]
    for k in khoi:
        k, chi_tiet = _tach_don_bien(k, G7.DAU_GOP_DON_BIEN)
        phu += chi_tiet
        if (bang or dinh_tinh) and k and MUC_PHU.match(k[0]):
            phu += [d for d in k if d not in doi_chieu]
            if not da_bang:
                chinh += _DINH_TINH_PHU if dinh_tinh else [
                          *_dau_muc_phu(khoi), "",
                          "*Ước lượng của kết cục chính đặt cạnh các ước lượng định trước khác*  ", "", *bang, "",
                          *_cau_ngoai_bang(khoi, co_dong, ("DN_theo_de_cuong",) if khung_bien else ())]
                chinh += [*doi_chieu, ""] if doi_chieu else []
                da_bang = True
            chinh += _khoi_theo_de_cuong(k, khung_bien.get("margin")) if khung_bien else []
            continue
        if k and any(x.startswith("![") for x in k):
            vi_tri = [i for i, x in enumerate(k) if x.startswith("![")]
            hinh = [k[i:j] for i, j in zip(vi_tri, vi_tri[1:] + [len(k)])]
            duoi: List[str] = []
            for i, x in enumerate(hinh[-1]):  # đoạn chữ sau hình cuối không thuộc hình
                if i > 1 and x.strip() and not x.startswith(("**Hình", "*")):
                    duoi, hinh[-1] = hinh[-1][i:], hinh[-1][:i]
                    break
            uu_tien = sorted(range(len(hinh)), key=lambda i: (0 if "luồng" in hinh[i][0].casefold()
                                                              or ". Sơ đồ thiết kế" in hinh[i][0] else 1, i))
            # 25/12/2026: sơ đồ thiết kế sang phần Phương pháp nên không chiếm chỗ hình của phân tích chính
            giu = set(uu_tien[:SO_HINH_CHINH + any(". Sơ đồ thiết kế" in h[0] for h in hinh)])
            chinh += k[:vi_tri[0]] + [x for i, h in enumerate(hinh) if i in giu for x in h] + duoi
            phu += [x for i, h in enumerate(hinh) if i not in giu for x in h]
            continue
        chinh += k
    return chinh, phu


def _danh_so_hinh(van: str) -> str:
    """Hình đánh số lại theo thứ tự xuất hiện (sơ đồ luồng đứng đầu); hình ở Kết quả bổ sung đánh «Hình S1…» như bảng,
    vì phần đó gửi ở tệp riêng (25/12/2026)."""
    bo_sung = van.find(f"\n{TIEU_DE_BO_SUNG}")
    thu_tu: Dict[str, str] = {}
    dem = {"": 0, "S": 0}
    for m in re.finditer(r"^!\[Hình (\d+)\.", van, re.M):
        if m[1] not in thu_tu:
            dau = "S" if 0 <= bo_sung < m.start() else ""
            dem[dau] += 1
            thu_tu[m[1]] = f"{dau}{dem[dau]}"
    return re.sub(r"\bHình (\d+)(?=[.\s,;:)])", lambda m: f"Hình {thu_tu.get(m[1], m[1])}", van) if thu_tu else van


#: tên bảng chỉ nói cách trình bày: dưới tên phân tích thì cột của bảng đã nói điều đó
_TEN_CHI_TRINH_BAY = re.compile(r"^(?:Số người và tỷ lệ từng dòng, (?:KTC 95%|95% CI) Wilson|"
                                r"So sánh đặc điểm hai nhóm)$")


def _ten_bang_pt(pt: str, ten: str) -> str:
    """«<tên phân tích> — <tên bảng>». 27/12/2026: có bảng mang tên 466 ký tự. Vế giải thích sau gạch ngang của tên phân
    tích đã ở tiêu đề mục ngay trên bảng; tên bảng chỉ nói cách trình bày thì bỏ."""
    vi = BH.dau_ngoai_ngoac(pt, " — ")
    gon = pt[:vi[0]] if vi and vi[0] >= 30 else pt
    return gon if _TEN_CHI_TRINH_BAY.match(ten) else f"{gon} — {ten}"


def ten_phan_tich_gon(mo_ta: str) -> str:
    """Tên phân tích trên hình, cùng chữ với tiêu đề của nó ở bản gửi tạp chí: rút gọn, đổi chữ của hệ, hạ chữ hoa nhấn
    mạnh."""
    import run_g7_auto as G7  # noqa: PLC0415 — mô-đun lớn, chỉ nạp khi cần

    ten = _bo_so_muc(BH.ten_gon_pt(re.sub(r"\s+", " ", mo_ta).strip()))
    for mau, chu in _DOI_CHU_HE:
        ten = mau.sub(chu, ten)
    ten = re.sub(r"\s*\((?:như|theo) [A-Za-z0-9]+_[A-Za-z0-9_]+\)", "", ten)
    ten = re.sub(r"\b(chạy lại) MT(\d)\b", r"\1 mô hình của mục tiêu \2", ten)
    ten = re.sub(r"\b([Mm]ô hình|[Bb]iến giải thích) MT(\d)\b", r"\1 của mục tiêu \2", ten)
    return CTB.hoa_dau(_HOA_NHAN_MANH.sub(_ha_nhan_manh, G7.ha_chu_nhan_manh_g7(ten)))


def _danh_so_bang(dong: List[str]) -> List[str]:
    """Mỗi bảng của phần Kết quả có số và tên («Bảng 2. …»), phần Kết quả bổ sung đánh «Bảng S1. …». Tên lấy từ dòng
    nghiêng ngay trên bảng, không có thì từ tiêu đề đậm gần nhất. Bảng của phân nhóm, độ nhạy, kết cục phụ mang thêm tên
    phân tích, vì người đọc mở bảng mà không có đoạn văn đi kèm. Bảng từ hai dòng số, cùng tên và trùng từng ô với bảng
    đã in thì chỉ dẫn về bảng ấy (27/12/2026: ba phân tích của kế hoạch cho cùng một bảng tỷ lệ có trọng số, bài in ba
    lần). Bảng một dòng của phân tích khác tình cờ trùng số sau làm tròn thì vẫn in."""
    ra: List[str] = []
    dem, tien_to, bat, tieu_de, trong_bang, pt = 0, "", False, "", False, ""
    da_in: Dict[Tuple[Any, ...], str] = {}
    bo = 0  # số dòng còn phải bỏ của bảng trùng
    for vi, d in enumerate(dong):
        if bo:
            bo -= 1
            continue
        if d.startswith("## "):
            bat = "KẾT QUẢ" in d
            dem, tien_to, pt = 0, "S" if d.startswith(TIEU_DE_BO_SUNG) else "", ""
        la_bang = d.startswith("|")
        if d.startswith("**"):
            tieu_de = re.sub(r"\*|:\s*$", "", _CO_SO_NGUOI.split(d)[0]).strip().rstrip(":").split(" — _")[0]
            if _CO_SO_NGUOI.search(d):
                pt = tieu_de = _LY_DO_SAU_TEN.sub(r"\1", tieu_de).rstrip(".")
            elif d.rstrip().endswith(":**"):
                pt = ""
        if bat and re.match(r"^\*Bảng 1\.", d):
            dem = 1
            tieu_de = "\0"  # Bảng 1 đã có tên; bảng kế tiếp là chính nó
        if bat and la_bang and not trong_bang:
            j = next((i for i in range(len(ra) - 1, -1, -1) if ra[i].strip()), None)
            than = tuple(x.strip() for x in itertools.takewhile(lambda x: x.startswith("|"), dong[vi:]))
            m = re.match(r"^\*([^*].*?):?\*\s*$", ra[j]) if j is not None else None
            khoa = (m[1] if m else "", *than)
            if m and khoa in da_in and len(than) >= 4 and sum(len(re.findall(r"\d+[.,]\d", x)) for x in than) >= 4:
                ra[j] = f"{CTB.hoa_dau(m[1])}: số liệu trùng với Bảng {da_in[khoa]}, không in lại.  "
                bo = len(than) - 1
                continue
            da_in.setdefault(khoa, f"{tien_to}{dem if tieu_de == chr(0) else dem + 1}")
            if tieu_de == "\0":
                tieu_de = ""
            else:
                dem += 1
                ten = (m[1] if m else tieu_de or "Kết quả").removeprefix("Ước lượng của phân tích độ nhạy này — ")
                ten = _ten_bang_pt(pt, ten) if pt and pt not in ten else ten
                if m:
                    ra[j] = f"*Bảng {tien_to}{dem}. {CTB.hoa_dau(ten)}*  "
                else:
                    ra += [f"*Bảng {tien_to}{dem}. {ten}*  ", ""]
        trong_bang = la_bang
        ra.append(d)
    return ra


_TY_LE_KEM_CACH = re.compile(r"^(?P<ty_le>Tỷ lệ [^\n]*?\((?:95% CI|KTC 95%) [^;()\n]+); (?P<cach>Wilson [^\n]{40,})\)"
                             r"(?P<duoi>[^()\n]*?)[ \t]*$")


def _cach_tinh_ktc_mot_lan(ds: List[str]) -> List[str]:
    """Từ ba dòng tỷ lệ liền nhau (hai dòng khi cách tính dài) cùng một cách tính khoảng tin cậy: cách tính nói một lần
    ở câu sau cùng. 27/12/2026: bài có bảy tỷ lệ in bảy lần «Wilson score trên cỡ mẫu hiệu dụng n/DE × …», mỗi lần 170
    ký tự."""
    ra, i = [], 0
    while i < len(ds):
        nhom, j = [], i
        while j < len(ds) and (m := _TY_LE_KEM_CACH.match(ds[j])) and (not nhom or m["cach"] == nhom[0]["cach"]):
            nhom.append(m)
            j += 1
        if len(nhom) < (2 if nhom and len(nhom[0]["cach"]) > 80 else 3):
            ra += ds[i:max(j, i + 1)]
        else:
            cach = nhom[0]["cach"].replace("Wilson score", "phương pháp Wilson").replace("; ", ", ")
            ra += [f"{m['ty_le']}){m['duoi']}  " for m in nhom]
            ra += [f"Khoảng tin cậy của các tỷ lệ trên: {cach}.  "]
        i = max(j, i + 1)
    return ra


def _bo_luu_y_lap(ds: List[str]) -> List[str]:
    """24/12/2026 (đọc bài liên quan di truyền): mỗi phân tích in lại cùng một câu «Lưu ý: …», sáu lần trong một bài;
    giữ lần đầu. 26/12/2026: Bàn luận đã có câu giới hạn của thiết kế thì lưu ý chung (không mang số nào của bài) là lời
    diễn giải lặp ở Kết quả, bỏ hẳn."""
    da, ra = set(), []
    co_o_ban_luan = any(d.strip(" *>").startswith(("Diễn giải thận trọng:", "Giới hạn của thiết kế")) for d in ds)
    for d in ds:
        if d.strip(" *>").startswith("Lưu ý:"):
            if d.strip() in da or (co_o_ban_luan and not re.search(r"\d,\d", d)):
                continue
            da.add(d.strip())
        ra.append(d)
    return ra


KHOI_TAC_GIA = re.compile(r"^(## TÁC GIẢ[^\n]*\n)(.*?)(?=^---|^## |\Z)", re.M | re.S)
SO_DON_VI = "¹²³⁰⁴-⁹"


#: câu mở một ý mới trong đoạn «Phân tích thống kê»
_MO_Y_THONG_KE = re.compile(
    r"(?<=[.)\]]) (?=(?:Phân tích độ nhạy(?: định trước[^:.]{0,60})?: |Phân tích phân nhóm |Dữ liệu thiếu: |"
    r"Biến định lượng trình bày |Mô hình đa biến gồm |Ngưỡng ý nghĩa thống kê: ))")
_MA_DO_NHAY = re.compile(r"(?:; |\. )(?=ĐN\d+[a-z]? — )")
#: đoạn dài hơn mức này mới tách: bài ngắn giữ một đoạn như cũ
DAI_DOAN_THONG_KE = 2500


def tach_doan_thong_ke(van: str) -> str:
    """Đoạn «Phân tích thống kê» dài thành nhiều đoạn theo ý; phân tích độ nhạy có mã (ĐN1, ĐN2…) mỗi phân tích một gạch
    đầu dòng, bỏ phần «Lý do: …» vì kế hoạch phân tích gửi kèm đã ghi. 27/12/2026: bài BTM in 9.700 ký tự, mười ba phân
    tích độ nhạy, trong một đoạn liền."""
    m = re.search(r"^\*\*Phân tích thống kê:\*\*[ \t]*\n(?P<doan>[^\n]+)", van, re.M)
    if not m or len(m["doan"]) < DAI_DOAN_THONG_KE:
        return van
    def _ly_do_thua(ly: str) -> bool:
        """Lý do bỏ được: mọi tài liệu nó dẫn còn được dẫn ở chỗ khác của bài."""
        con = van.replace(ly, "", 1)
        return all(re.search(rf"\[(?:[\d, –]*[ ,–])?{so}(?=[\],–])", con)
                   for so in re.findall(r"(?<=\[)\d+(?=[\],–])", ly))

    ra: List[str] = []
    for y in _MO_Y_THONG_KE.split(m["doan"].rstrip()):
        dau, hai, con = y.partition(": ")
        muc = _MA_DO_NHAY.split(con) if hai and y.startswith("Phân tích độ nhạy") and con.startswith("ĐN") else []
        if len(muc) < 3:
            ra += [y + "  ", ""]
            continue
        ra += [f"{dau}:  ", ""]
        for x in muc:
            ly = re.search(r"\s*\bLý do: .*$", x)
            x = (x[:ly.start()] if ly and _ly_do_thua(ly[0]) else x).rstrip(" ;.")
            ra.append(f"- {x}.  ")
        ra.append("")
    return van[:m.start("doan")] + "\n".join(ra).rstrip("\n") + van[m.end("doan"):]


def _muc_tieu_danh_so(van: str) -> str:
    """«MT1: Mô tả…; MT2: Phân tích…» của đề cương ⇒ «(1) mô tả…; (2) phân tích…», chỗ khác nhắc «MT2» ⇒ «mục tiêu 2».
    Chỉ đổi khi bài có liệt kê từ MT1 đến MT2 trên một dòng, nên tên riêng trùng chữ (thụ thể MT1) không bị động."""
    lk = re.compile(r"\bMT1\s*: .*\bMT2\s*: ")
    if not lk.search(van):
        return van
    ra = [re.sub(r"\bMT(\d)\s*: (\w+)", lambda m: f"({m[1]}) {_ha_dau(m[2])}", d) if lk.search(d) else d
          for d in van.split("\n")]
    van = re.sub(r"\b((?:[Mm]ô hình|[Bb]iến giải thích)) MT(\d)\b", r"\1 của mục tiêu \2", "\n".join(ra))
    return re.sub(r"\bMT(\d)\b", r"mục tiêu \1", van)


_TY_LE_G3 = "tỷ lệ hiện mắc ước lượng"


def _ty_le_dung_ten(van: str) -> str:
    """Bước tính cỡ mẫu gọi mọi tỷ lệ của thiết kế cắt ngang là «tỷ lệ hiện mắc ước lượng». Bài không nói tới «hiện mắc»
    ở chỗ nào khác thì tỷ lệ đó không phải của một bệnh (tỷ lệ tuân thủ, tỷ lệ đồng ý) ⇒ «tỷ lệ ước tính»."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    con = TCB.than_bai(van).replace(_TY_LE_G3, "")
    return van if re.search(r"hiện mắc|prevalence", con, re.I) else van.replace(_TY_LE_G3, "tỷ lệ ước tính")


#: nhãn mở đầu dòng, kể cả sau dấu gạch đầu dòng hoặc số thứ tự
_NHAN_DAM_DAU_DONG = re.compile(r"\s*(?:[-*•]\s+|\d+\.\s+)?\*\*[^*\n]+\*\*")


def _bo_dam_giua_cau(van: str) -> str:
    """Chữ đậm nhấn mạnh giữa câu là của kế hoạch phân tích («hồi quy **bậc thang** hai bước»); bài báo chỉ in đậm nhãn
    đầu dòng, tên bảng, tên hình."""
    ra = []
    for d in van.split("\n"):
        if "**" in d and not d.startswith(("|", "#", ">")):
            m = _NHAN_DAM_DAU_DONG.match(d)
            i = m.end() if m else 0
            d = d[:i] + re.sub(r"\*\*([^*\n]+?)\*\*", r"\1", d[i:])
        ra.append(d)
    return "\n".join(ra)


#: lời văn ngay sau nhãn đầu dòng, cùng dòng hoặc ở dòng kế; từ khoá viết thường theo lệ
_SAU_NHAN = re.compile(r"^((\*{1,2})(?!\*|Từ khoá)[^*\n]+:\2(?: +| *\n))([^\W\d_][^\n]*)", re.M)


def _hoa_sau_nhan(van: str) -> str:
    """Lời văn sau nhãn mở bằng chữ hoa. Cùng một bài viết «*Tiêu chí loại:* Đang mang thai» rồi «*Hướng thời gian:* thu
    thập tiến cứu» (27/12/2026: 17 trong 18 bài thử). Ký hiệu giữ nguyên («β = …», «eGFR»)."""
    return _SAU_NHAN.sub(lambda m: m[1] + CTB.hoa_dau(m[3]), van)


def _mot_don_vi(van: str) -> str:
    """Mọi tác giả cùng một đơn vị công tác thì khối tác giả không đánh số (25/12/2026: 59 bài in «¹Khoa Khám bệnh…» mà
    không tên nào mang số). Từ hai đơn vị thì giữ số; tên thiếu số do `the_le_tap_chi.loi_don_vi_tac_gia` báo."""
    def gon(m: "re.Match[str]") -> str:
        so = re.findall(rf"^[{SO_DON_VI}]", m[2], re.M)
        return m[1] + (re.sub(rf"[{SO_DON_VI}]+", "", m[2]) if len(so) == 1 else m[2])

    return KHOI_TAC_GIA.sub(gon, van, count=1)


def _ten_ket_cuc_chinh(tom: Any, out_dir: Path, study: str) -> str:
    """Tên kết cục của phân tích chính theo từ điển đề tài; bệnh–chứng: bệnh của nhóm ca («Nhóm (xuất huyết tiêu hoá
    trên)» ⇒ «xuất huyết tiêu hoá trên»). Không có nhãn, hay nhãn chỉ nói nhóm hoặc cửa sổ thời gian ⇒ «»."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415 — mô-đun lớn, chỉ nạp khi cần

    dt = tom.get("dac_ta_phan_tich") if isinstance(tom, dict) else None
    dt = dt if isinstance(dt, dict) else {}
    nhan = (G7.nhan_bien_g7(out_dir, study).get(str(dt.get("event") or dt.get("outcome") or "")) or {}).get("nhan")
    ten = G7._nhan_gon(nhan or "")
    m = re.fullmatch(r"Nhóm \((.+)\)", ten)
    ten = m[1] if m else ten
    return "" if re.match(r"(?:Nhóm|Cửa sổ)\b", ten) else QD.ha_chu_dau(ten)


def ban_sach(van: str, out_dir: Path, study: str, the_le: bool = True) -> Tuple[str, List[str]]:
    """(bản sạch gửi tạp chí dạng Markdown, tài liệu trong danh mục mà thân bài không dẫn). `the_le`: viết theo thể lệ
    của tạp chí đích (`the_le_tap_chi.ap_dung`); thư gửi tạp chí đọc nhãn của Tóm tắt nên lấy bản chưa rút gọn."""
    import run_g7_auto as G7  # noqa: PLC0415

    nhan = G7.nhan_bien_g7(Path(out_dir), study)
    nhom = _nhom_cua(Path(out_dir), nhan)
    bang = [x for d in _bang_dien_giai(Path(out_dir), study) for x in [_lam_sach_dong(d, nhan, nhom)] if x is not None]
    ra: List[str] = []
    bo_sung: List[str] = []
    try:
        tom = json.loads((Path(out_dir) / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        tom = {}
    rr_chinh = bool(isinstance(tom, dict) and (tom.get("poisson_pr") or {}).get("results"))
    phan = _tach_phan(PC.chu_sach(van))
    tieu_de = next((next((x.strip() for x in ds if x.strip() and x.strip() != "---" and not x.startswith(">")), "")
                    for h, ds in phan if h.startswith("## TIÊU ĐỀ")), "")
    co_tieu_de = bool(tieu_de)
    if co_tieu_de:
        ra += [f"# {tieu_de}", ""]
    for h, ds in phan:
        if (h == "" and co_tieu_de) or h.startswith("## TIÊU ĐỀ"):
            continue
        if h.startswith("## TÓM TẮT"):
            ds = _bo_trich_dan_tom_tat(ds)
        if h.startswith("## III."):
            hi = tom.get("hypothesis_interpretation") if isinstance(tom, dict) else None
            ds, phu = _rut_ket_qua(_gon_cot_kiem_dinh(_bang_mot_nhom(ds)), bang,
                                   _thiet_ke(Path(out_dir)) == "qualitative",
                                   hi if isinstance(hi, dict) else None,
                                   _phan_tich_trong_bang(Path(out_dir), study))
            bo_sung += phu
        ho = [_khong_ai_thieu(x) for d in ds for x in [_lam_sach_dong(d, nhan, nhom)] if x is not None]
        if h:
            ra.append(_lam_sach_dong(h, nhan, nhom) or h)
        ra += (_gon_so_sanh_tho(_gon_so_nguoi_phan_tich(ho, _don_vi_bai(Path(out_dir))), rr_chinh)
               if h.startswith("## III.") else ho)
    if any(x.strip() for x in bo_sung):
        them = _gon_so_sanh_tho([_khong_ai_thieu(x) for d in bo_sung for x in [_lam_sach_dong(d, nhan, nhom)]
                                 if x is not None], rr_chinh)
        vi = next((i for i, d in enumerate(ra) if d.startswith("## PHỤ LỤC")), len(ra))
        ra[vi:vi] = [TIEU_DE_BO_SUNG, "", *them, "", "---", ""]
    with _theo_so_goc(Path(out_dir)):
        dai = _p_cua_ban_nop(ra)
        ra = _cung_so_le_voi_ket_qua(dai, _tron_so(dai, _thiet_ke(Path(out_dir)).startswith("prediction")))
    ra = _cach_tinh_ktc_mot_lan(_bo_luu_y_lap(_ten_hinh_gon(_bo_so_nguoi_lap(ra))))
    moi, thua = _danh_so_lai("\n".join(_danh_so_bang(ra)), G7.tltk_da_xac_minh_g7(Path(out_dir), study).values())
    moi = _danh_so_hinh(BH.dat_hinh(BH.doi_ten_hinh(moi, Path(out_dir))))
    if G7.mat_na_g7(Path(out_dir), study)["quy_tac"]["trang_thai"] == G7.CON.CO:
        moi, _ = G7.che_o_nho_g7(moi, Path(out_dir), study)  # bảng của bản diễn giải G6 chưa qua quy tắc ô nhỏ
    moi = _ty_le_dung_ten(_bo_dam_giua_cau(_muc_tieu_danh_so(moi)))
    moi = _chuan_thuat_ngu(re.sub(r"[ \t]+([.,;:)])", r"\1", moi), _thiet_ke(Path(out_dir)),
                           _don_vi_bai(Path(out_dir)))
    # 24/12/2026: lời người viết trả lời ô chờ vào SAU bước hạ chữ hoa của bộ sinh («— CHƯA chứng minh được…»)
    moi = _HOA_NHAN_MANH.sub(_ha_nhan_manh, G7.ha_chu_nhan_manh_g7(moi))
    moi = re.sub(r"\n{3,}", "\n\n", _CO_CHE_BO.sub("", _gop_trich_dan(_dan_gon(moi)))).strip() + "\n"
    # bảng nguồn sai lệch vừa thành đoạn văn: chữ hoa nhấn mạnh trong đó giờ mới hạ được
    moi = G7.ha_chu_nhan_manh_g7(tach_doan_thong_ke(_van_xuoi_phuong_phap(_mot_don_vi(moi))))
    moi = _dan_nguon_chuan(_mot_kieu_viet(BH.hoan_thien(_dau_tru(_mot_ten_thiet_ke(_cham_cuoi_doan(moi))),
                                                        _ten_ket_cuc_chinh(tom, Path(out_dir), study))),
                           Path(out_dir))
    if the_le:
        import the_le_tap_chi as TL  # noqa: PLC0415 — hai mô-đun gọi nhau

        moi = TL.ap_dung(moi, Path(out_dir))
    # tên bài, tên tạp chí lấy từ PubMed, Crossref cũng hay mang ký tự ẩn nên làm sạch thêm lần cuối
    return PC.chu_sach(_ngoac_kep_viet(_hoa_sau_nhan(_dong_bo_chuan_bao_cao(moi, Path(out_dir))))), thua


#: chuẩn báo cáo viết trong câu «báo cáo theo chuẩn …» của bộ sinh; câu tác giả viết khác thì không khớp và giữ nguyên
_MOT_CHUAN = (r"(?:(?:CONSORT|STROBE|STREGA|STARD|TRIPOD|PRISMA|SRQR|COREQ|GRAMMS|CHEERS|RECORD|TREND|CARE|ACCORD|"
              r"TARGET|SQUIRE|StaRI|GRRAS|PRIOR|CENT|CROSS|COSMIN)(?:[+-][A-Za-z]+)?"
              r"(?: (?:\d{4}|\d\.\d|crossover|factorial|Pilot|Cluster|NI))*"
              r"|phần mở rộng CONSORT \d{4} cho [^.;\n]+?)")
_SO_SAU = r"(?:,? ?\[\d[\d, –-]*\])*"
_CAU_CHUAN = re.compile(rf"(?<=áo cáo theo chuẩn ){_MOT_CHUAN}{_SO_SAU}(?:(?:, | và | \+ ){_MOT_CHUAN}{_SO_SAU})*"
                        r"(?=\.(?:\s|$))", re.M)
#: 26/12/2026: 12/59 bài nêu lại ở mục riêng của thiết kế đúng chuẩn mà câu đầu Phương pháp vừa nêu, kèm nguồn thứ hai
_CAU_CUNG_THEO = re.compile(r"^Bài cũng theo (?P<ten>[^,\n]+), chuẩn báo cáo [^\n]* — bảng kiểm ở Phụ lục\.[ \t]*\n"
                            r"(?:[ \t]*\n)?", re.M)
_CAU_COT_CUOI = "Cột cuối của mỗi bảng ghi nơi bài báo cáo mục đó: tên chương, trong ngoặc là đoạn."
_CHUA_CO_TIEU_CHI = "Bảng kiểm của chuẩn này do tác giả điền theo bản gốc, gửi ở tệp riêng."


def _k18_ban_gui(sach: str, out_dir: Path) -> Tuple[str, str, Dict[str, Any]]:
    """(mã thiết kế, biến thể, {chuẩn: {mã: KetQua}} của K18 trên bản gửi đi); chuẩn đề tài đã khai mà K18 chưa có tiêu
    chí mang tập mục rỗng; không rõ thiết kế hoặc không chấm được ⇒ tập rỗng."""
    import gate_contract as GC  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415

    thiet_ke = GC.resolve_design_code(out_dir, default="")[0]  # không đoán «cohort» khi đề tài chưa rõ thiết kế
    if not thiet_ke:
        return "", "", {}
    bien_the = G7.bien_the_g7(out_dir)
    k18 = G7.ket_qua_k18_g7(sach, thiet_ke, bien_the)
    them = G7.chuan_khai_chua_cham_g7(out_dir, k18, thiet_ke, bien_the) if k18 else []
    return thiet_ke, bien_the, {**k18, **{c: {} for c in them}}


def _chuan_cua_bai(sach: str, out_dir: Path) -> Tuple[List[str], str, str, Dict[str, Any]]:
    """(chuẩn báo cáo áp cho bài theo thứ tự in, mã thiết kế, biến thể, K18) chấm trên CHÍNH bài đó."""
    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    thiet_ke, bien_the, k18 = _k18_ban_gui(TCB.than_bai(sach), out_dir)
    return [c for c in G7.chuan_ban_gui_g7(k18, thiet_ke, bien_the) if k18[c]] if k18 else [], thiet_ke, bien_the, k18


def _dan_nguon_chuan(sach: str, out_dir: Path) -> str:
    """Phương pháp nêu chuẩn báo cáo và công cụ đánh giá thì kèm số tham khảo: «báo cáo theo chuẩn STROBE 2007 [9] và
    RECORD 2015 [10]», «RoB 2 [5] cho từng thử nghiệm» (lần nêu đầu, không tính danh sách biến trích xuất). 26/12/2026:
    50/50 bài nêu chuẩn mà không dẫn nguồn. Tên chuẩn không có ở sổ thì để nguyên. Chuẩn đã nêu ở câu đó thì bỏ câu
    «Bài cũng theo …» ở sau."""
    import cap_trich_dan as CTD  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415

    m = re.search(r"^## II\. .*?(?=^## )", sach, re.M | re.S)
    if not m or TIEU_DE_TLTK not in sach:
        return sach

    def pmid(d: str) -> str:
        return re.sub(r"^.*\bPMID: (\d+).*$", r"(PMID \1)", d)

    ten = _chuan_cua_bai(sach, out_dir)[0]
    nguon = {G7.ten_doc_chuan_g7(c): pmid(d) for c, d in CTD.CHUAN_BAO_CAO.items()}
    van = m[0]
    if ten and _CAU_CHUAN.search(van):   # bài chưa rõ thiết kế thì chưa có chuẩn nào
        cau = G7._noi_va([" ".join(x for x in (c, nguon.get(c)) if x) for c in map(G7.ten_doc_chuan_g7, ten)])
        da_neu = {*ten, *map(G7.ten_doc_chuan_g7, ten)}
        van = _CAU_CUNG_THEO.sub(lambda x: "" if x["ten"] in da_neu else x[0],
                                 _CAU_CHUAN.sub(lambda _m: cau, van, count=1))
    dong = van.split("\n")
    for cong_cu, d in CTD.CONG_CU_DANH_GIA.items():
        mau = re.compile(rf"(?<![\w-]){re.escape(cong_cu)}(?![\w-])")
        i = next((i for i, x in enumerate(dong) if mau.search(x) and not x.startswith(("#", "|", "!"))
                  and "(từ điển dữ liệu)" not in x), None)
        if i is not None and not re.match(r" ?[\[(]", dong[i][mau.search(dong[i]).end():]):
            dong[i] = mau.sub(lambda x, d=d: f"{x[0]} {pmid(d)}", dong[i], count=1)
    moi = sach[:m.start()] + "\n".join(dong) + sach[m.end():]
    return _gop_trich_dan(_danh_so_lai(moi)[0]) if moi != sach else sach


def _dong_bo_chuan_bao_cao(sach: str, out_dir: Path) -> str:
    """Câu «báo cáo theo chuẩn …» và phụ lục bảng kiểm của bản gửi đi cùng lấy từ K18 chấm trên CHÍNH bản đó; số tham
    khảo đứng sau tên chuẩn giữ nguyên.

    25/12/2026: bản cũ chép phụ lục của bản làm việc, mà bản làm việc có dòng của máy: bài chuỗi thời gian được ☑ «số
    người ở từng giai đoạn» nhờ dòng «N = 48» (48 là số tháng), và dòng đó bị bỏ khi dọn. Câu ở Tóm tắt thì thiếu chuẩn
    áp thêm (bài kèm phân tích chi phí không nêu CHEERS) hoặc thiếu năm («STROBE + RECORD»). Không chấm được ⇒ giữ
    nguyên."""
    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    than = TCB.than_bai(sach)
    ten, thiet_ke, bien_the, k18 = _chuan_cua_bai(sach, out_dir) if len(than) < len(sach) else ([], "", "", {})
    if not k18:
        return sach
    ten = [G7.ten_doc_chuan_g7(c) for c in ten]

    def _viet(m: "re.Match[str]") -> str:
        so = {c: x[1] for c in ten for x in [re.search(rf"{re.escape(c)}({_SO_SAU})", m[0])] if x}
        return G7._noi_va([c + so.get(c, "") for c in ten])

    if ten:
        than = _CAU_CHUAN.sub(_viet, than)
    return (f"{than.rstrip()}\n\n## PHỤ LỤC — BẢNG KIỂM CHUẨN BÁO CÁO\n\n{_CAU_COT_CUOI}\n\n"
            f"{G7.bang_kiem_ban_gui_g7(k18, thiet_ke, bien_the).rstrip()}\n")


#: đoạn văn (không phải bảng, tiêu đề, danh sách, dòng hình, tên bảng hay dòng chỉ có chữ đậm) hết bằng chữ, số, ngoặc
_DOAN_THIEU_CHAM = re.compile(
    r"^(?!\s*(?:[|#>!]|[-*•]\s|\d+\.\s|\*{1,2}(?:Bảng|Hình|Biểu đồ|Từ khoá|Tác giả)\b"
    r"|\*\*[^*]+\*\*(?:\s*\([^()]*\))?\s*$))"
    r"(?P<d>.{39,}(?:[\w)»%]|\[\d[\d, –-]*\]))(?P<s>[ \t]*)$")
#: lời khai thường ngắn («Không có tài trợ bên ngoài»)
_KHAI_THIEU_CHAM = re.compile(r"^(?P<d>[^\s*#|>!\[-][^\n]{9,}(?:[\w)»%]|\[\d[\d, –-]*\]))(?P<s>[ \t]*)$")
#: phần không viết thành câu: khối tác giả, danh mục tài liệu, bảng kiểm ở phụ lục
_PHAN_KHONG_CAU = ("## TÁC GIẢ", "## TÀI LIỆU", "## PHỤ LỤC", "## CHÚ THÍCH", "## DANH MỤC")


def _cham_cuoi_doan(van: str) -> str:
    """Mỗi đoạn văn của bản nộp hết bằng dấu chấm (24/12/2026): giá trị khai một dòng («Tiêu chí nhận: Tuổi ≥ 60 …»,
    «… không đánh giá cơ chế») vào bài mà không có dấu câu, đọc như câu bỏ dở. Dòng vai trò đóng góp (CRediT) giữ
    nguyên vì là danh sách tên vai trò."""
    ra: List[str] = []
    phan = ""
    for d in van.split("\n"):
        phan = d if d.startswith("## ") else phan
        mau = _KHAI_THIEU_CHAM if phan.startswith("## KHAI BÁO") else _DOAN_THIEU_CHAM
        m = None if phan.startswith(_PHAN_KHONG_CAU) or ": Conceptualization" in d else mau.match(d)
        ra.append(f"{m['d']}.{m['s']}" if m else d)
    return "\n".join(ra)


_VS = re.compile(r"(?<![\wÀ-ỹ])vs\.?(?![\wÀ-ỹ])")


def _ngoac_kep_viet(van: str) -> str:
    """Ngoặc kép “…” và chữ «so với» như đề cương và thư nộp (luật K11, bác sĩ 20/11/2026). 26/12/2026: 47 trong 59 bài
    gửi đi còn «…», bài gộp mạng lưới còn «vs», vì K11 chỉ chạy ở lệnh kiểm tay. Danh mục tài liệu giữ chữ của nguồn;
    tóm tắt tiếng Anh giữ «vs»."""
    ra, anh = [], False
    for d in van.split("\n"):
        if d.startswith("#"):
            anh = bool(re.match(r"#+\s+(?:ABSTRACT|SUMMARY)\b", d, re.I))
        if not _TLTK_DONG.match(d):
            d = d.replace("«", "“").replace("»", "”")
            d = d if anh else _VS.sub("so với", d)
        ra.append(d)
    return "\n".join(ra)


#: gạch nối đứng làm dấu trừ của một con số; gạch trong mã, khoảng trang, đường dẫn thì có chữ hoặc số đứng trước
_GACH_LA_DAU_TRU = re.compile(r"(?<![\w–−\-/.,)\]])-(?=\d)")


def _dau_tru(van: str) -> str:
    """Dấu trừ của số in bằng «−» ở cả bài: bộ máy in gạch nối «-6,43», người viết gõ «−6,43», một bài có hai kiểu
    (24/12/2026, bài đồng thuận hai phép đo). Danh mục tài liệu và dòng hình giữ nguyên."""
    return "\n".join(d if d.startswith("![") or _TLTK_DONG.match(d) else _GACH_LA_DAU_TRU.sub("−", d)
                     for d in van.split("\n"))


#: từ nhấn mạnh viết hoa đứng giữa câu trong ô bảng (bộ hạ chữ chung bỏ qua dòng bảng); hai bên phải là chữ thường
_HOA_NHAN_MANH = re.compile(r"(?<!\w)(?P<t>\w+|—) (?P<w>KHÔNG|CHƯA|CHỈ|PHẢI|ĐẠT|CÓ)(?= (?P<s>\w+))")


def _ha_nhan_manh(m: "re.Match[str]") -> str:
    return f"{m['t']} {m['w'].lower()}" if (m["t"] == "—" or m["t"].islower()) and m["s"].islower() else m[0]


def _dao(x: str) -> str:
    """Đổi dấu một số đã in («9,420» ⇒ «-9,420»)."""
    x = x.strip()
    return x[1:] if x.startswith(("-", "−")) else x if not x.strip("0.,") else f"-{x}"


def _goi_ten_cum(d: str) -> str:
    """«Hiệu chỉnh cụm (A − B): RD = …» ⇒ «Hiệu số nguy cơ, sai số chuẩn theo cụm (A − B): RD = …»."""
    m = _UOC_LUONG_CUM.match(d)
    return d.replace("Hiệu chỉnh cụm", f"{_TEN_UOC_LUONG_CUM[m[1]]}, sai số chuẩn theo cụm", 1) if m else d


def _dong_tac_hai_cum(d: str) -> str:
    """Dòng hiệu số nguy cơ đã tính cụm của khối tác hại, viết mô tả (không p); dòng khác giữ nguyên."""
    if not _TAC_HAI_CUM.match(d):
        return d
    d = re.sub(r", p [=<>] [\d.,]+", "", d)
    return d.replace("Hiệu chỉnh cụm (", "Hiệu số nguy cơ, sai số chuẩn theo cụm (", 1)


def _gon_so_sanh_tho(dong: List[str], rr_chinh: bool) -> List[str]:
    """Khối so sánh thô của phần Kết quả viết như bài báo: một chiều duy nhất cho hiệu số trung bình (kèm KTC), bỏ tỷ số
    chênh thô khi ước lượng chính là tỷ số nguy cơ, và tác hại chỉ để số người, tỷ lệ, hiệu số nguy cơ (mô tả).
    `rr_chinh`: kết cục chính của bài dùng tỷ số nguy cơ. Phân tích khác xét theo bảng của chính nó (27/12/2026: bài có
    kết cục chính là số đo hoặc thời gian đến biến cố in OR 1,75 cạnh RR 1,36 của cùng một kết cục phụ).

    23/12/2026 (đọc như phản biện): «MD = -9,42» đứng cạnh «MD=9,420 (KTC 95% 5,673–13,167), ngược chiều MD thô ở trên»;
    bảng tác hại in «OR hiệu chỉnh» của mô hình không có hiệp biến nào trong khi phương pháp nói chỉ mô tả."""
    khoi: List[List[str]] = [[]]
    for d in dong:
        if d.startswith(("**", "## ", "![")):
            khoi.append([])
        khoi[-1].append(d)
    ra: List[str] = []
    for k in khoi:
        if k and _TAC_HAI.match(k[0]) and any(_TAC_HAI_CUM.match(d) for d in k):
            # 23/12/2026: tác hại của thử nghiệm cụm — hiệu số nguy cơ đã tính cụm, không p, không tỷ số chênh
            k = [re.sub(r" — _Phân tích thăm dò[^_]*_(?=\*\*)", "", k[0]),
                 *(_dong_tac_hai_cum(d) for d in k[1:] if _TAC_HAI_CUM.match(d) or _GIU_TAC_HAI_CUM.match(d))]
        elif k and _TAC_HAI.match(k[0]) and any(d.startswith("Hiệu số nguy cơ thô") for d in k):
            k = [re.sub(r" — _Phân tích thăm dò[^_]*_(?=\*\*)", "", k[0]),
                 *(d for d in k[1:] if not _BO_TAC_HAI.match(d))]
        elif any(_UOC_LUONG_CUM.match(d) for d in k):
            k = [_goi_ten_cum(d) for d in k if not (_DOC_LAP.search(d) and not d.startswith("[")
                                                    or rr_chinh and _OR_CUM.match(d))]
        rr = rr_chinh or any(_BANG_RR.match(d) for d in k)
        for d in k:
            if rr and _OR_THO.match(d):
                continue
            m = _PHEP_KIEM.match(d)
            j = next((i for i in range(len(ra) - 1, max(len(ra) - 4, -1), -1) if _MD_THO.match(ra[i])), None)
            if m and j is not None:
                kt, tv, md = _MD_KTC.match(m[1]), _TRUNG_VI.match(m[1]), _MD_THO.match(ra[j])
                if kt:
                    lo, hi = _dao(kt[3]), _dao(kt[2])
                    ra[j] = f"{md[1]} (KTC 95% {lo}{' đến ' if '-' in lo[:1] + hi[:1] else '–'}{hi})  "
                    continue
                if tv:
                    ra.append(f"Hiệu số trung vị thô{md[2]}: {_dao(tv[1]).replace('.', ',')}  ")
                    continue
            ra.append(d)
    return ra


def _gop_trich_dan(van: str) -> str:
    """«…ngoại trú[1][2][3]» ⇒ «…ngoại trú [1–3]»; danh mục tài liệu giữ nguyên."""
    def _gop(m: "re.Match[str]") -> str:
        khoang: List[List[int]] = []
        for x in sorted({int(x) for x in re.findall(r"\d+", m[2])}):
            if khoang and x == khoang[-1][1] + 1:
                khoang[-1][1] = x
            else:
                khoang.append([x, x])
        chu = ", ".join(str(a) if a == b else f"{a}{'–' if b - a > 1 else ', '}{b}" for a, b in khoang)
        return f"{m[1]}{' ' if m[1] and m[1] not in '([' else ''}[{chu}]"

    return "\n".join(d if _TLTK_DONG.match(d) else re.sub(r"(\S?)[ \t]*(\[\d+\](?:[ \t]*\[\d+\])*)", _gop, d)
                     for d in van.split("\n"))


def _tap_so(van: str) -> set:
    return set(_day_so(van))


def _day_so(van: str) -> List[str]:
    """Các số trong phần Tóm tắt, Kết quả, Kết luận (bỏ tên tệp, mã, số trích dẫn, PMID, số thứ tự bảng và hình, mã
    nhóm đã đổi thành tên nhóm)."""
    van = re.sub(r"\b(20\d{2})-(0[1-9]|1[0-2])\b(?!-)", lambda m: f"{int(m[2])}/{m[1]}", van)
    t = re.sub(r"`[^`]*`|\]\([^)]*\)|\[\d+\]|PMID:?\s*\d+|\bG\d+\w*|§\d+\w?|\b(?:Bảng|Hình) S?\d+|"
               r"\b[Nn]hóm \d+(?:\.0)?(?![\d.,]*\d)|\(\d+(?:\.0)? so với \d+(?:\.0)?\)", " ", van)
    return [x.strip(".,") for x in _SO.findall(t)]


def so_mat(van: str, sach: str, out_dir: Optional[Path] = None) -> List[str]:
    """Số ở Tóm tắt, Kết quả, Kết luận của bản .md không còn trong bản sạch — phải rỗng. Không tính các dòng
    `_gon_so_sanh_tho` chủ ý gộp hoặc bỏ (tỷ số chênh thô, chuỗi phép kiểm ngược chiều, mô hình của phân tích tác
    hại). `out_dir`: thư mục đề tài, để làm tròn theo số gốc đúng như `ban_sach` đã làm."""
    def _giu(ds: List[str]) -> List[str]:
        return [_khong_ai_thieu(d) for d in _gon_so_sanh_tho(ds, True) if not (_CHEP_TU.match(d) or _DONG_MAY.match(d))]

    lay = "\n".join("\n".join(_giu(ds))
                    for h, ds in _tach_phan(van) if h.startswith(("## TÓM TẮT", "## III.", "## V."))
                    for ds in [[h, *ds]])
    lay = re.sub(rf"{_TEN_CHUAN} mục {_SO_MUC}", "", lay)  # số mục của bảng kiểm không phải số liệu của bài
    con, goc = _tap_so(sach), lay.split("\n")
    with _theo_so_goc(out_dir):
        tron = _tron_so(_p_cua_ban_nop(goc))
    mat = {x for d, t in zip(goc, tron) for x, y in _cap_so(d, t) if x not in con and y not in con}
    return sorted(mat)


def _cap_so(d: str, t: str) -> List[Tuple[str, str]]:
    """[(số trong dòng của bản .md, số ấy sau khi làm tròn)] theo thứ tự; dòng đổi số lượng số thì không ghép cặp."""
    a, b = _day_so(d), _day_so(t)
    return list(zip(a, b if len(a) == len(b) else a))


#: chữ của hệ không được có trong bài gửi tạp chí: mã khâu, tên công cụ, dấu mã
_CHU_CUA_HE = re.compile(r"(?<![\w./-])G(?:10|[0-9])(?![\w%])|(?<![\w./-])G\d+_\w+|\bengine\b|"
                         r"\bSE sandwich\b|\bK18\b|\bcheckpoint\b|`|hộp «|\bphạm vi bộ máy\b|\bbộ tính\b|\bPI\b(?! \d)|"
                         r"\btệp kiểm chéo\b|⇒")


def _ma_phan_tich(out_dir: Path) -> List[str]:
    """Mã phân tích của đặc tả G6 (`DN_theo_de_cuong`…): tên trong máy, người đọc bài không hiểu."""
    try:
        cm = json.loads((Path(out_dir) / "G6_SAP_ket_qua.json").read_text(encoding="utf-8"))
        return [str(x["id"]) for x in cm.get("phan_tich") or [] if isinstance(x, dict) and "_" in str(x.get("id"))]
    except (OSError, ValueError, AttributeError):
        return []


_CAU_CUT = re.compile(r"\w…\s*[*_]*$")  # dòng bảng kết bằng «|» nên không khớp


def _ten_bien_may(out_dir: Path, study: str) -> List[str]:
    """Tên biến của đề tài chắc chắn là chữ trong máy (25/12/2026: bài giai thừa in «hiệu chỉnh … gioi, tuoi»): có gạch
    dưới, hoặc là nhãn tiếng Việt viết bỏ dấu. Tên trùng một chữ có thật của nhãn (`corticoid`) hoặc trùng chữ Việt
    không dấu (`than`, `khoa`, `theo`) không tính, để không báo nhầm."""
    import hinh_g6 as HG  # noqa: PLC0415 — nạp matplotlib, chỉ cần khi soát bản nộp

    ra = []
    for ten, v in HG._nhan_de_tai(Path(out_dir), study).items():
        nhan = unicodedata.normalize("NFC", str((v or {}).get("nhan") or "")).lower()
        tron = "".join(c for c in unicodedata.normalize("NFD", nhan.replace("đ", "d")) if c.isalpha() and ord(c) < 128)
        if "_" in ten or (re.fullmatch(r"[a-z]{4,}", ten) and ten in tron and ten not in re.findall(r"\w+", nhan)
                          and (len(ten) >= 7 or _CHU_KHONG_DAU.search(ten))):
            ra.append(ten)
    return ra


def chu_cua_he_con_lai(sach: str, ma: Sequence[str] = ()) -> List[str]:
    """Dòng của bản sạch còn chữ nội bộ của hệ, trừ danh mục tài liệu (23/12/2026: bản nộp của thử nghiệm cụm còn «G6
    hiệu chỉnh cụm… (SE sandwich theo cụm)» ở chín chỗ mà không ai báo). 24/12/2026: soi cả phụ lục bảng kiểm, vì phụ
    lục gửi kèm bài — 28 bài còn «K18»; đường dẫn tệp hình không phải chữ người đọc thấy. `ma` = mã phân tích của G6
    (bài n-của-1 in «phân tích độ nhạy định trước DN_theo_de_cuong») và tên biến trong máy (`_ten_bien_may`).
    25/12/2026: câu văn kết bằng «chữ…» là câu máy cắt giữa chừng; ô bảng thì «…» có thể là «vân vân»."""
    bt_ma = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, ma)) + r")(?!\w)") if ma else None
    ra, bo = [], False
    for d in sach.splitlines():
        if d.startswith("## "):
            bo = d.startswith(TIEU_DE_TLTK)
        chu = re.sub(r"\]\([^()\s]+\)", "]", d)
        if not bo and (_CHU_CUA_HE.search(chu) or bt_ma and bt_ma.search(chu)
                       or _CAU_CUT.search(chu)):
            ra.append(d.strip())
    return ra


def chu_cua_he_ban_nop(out_dir: Path, study: str) -> Optional[List[str]]:
    """Chữ nội bộ còn trong bản sạch dựng từ bản thảo hiện tại; None khi chưa có bản thảo hoặc dựng không được."""
    p = Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md"
    try:
        sach = ban_sach(p.read_text(encoding="utf-8"), Path(out_dir), study)[0]
        return chu_cua_he_con_lai(sach, [*_ma_phan_tich(out_dir), *_ten_bien_may(Path(out_dir), study)])
    except (OSError, ValueError, KeyError, TypeError):
        return None


_CHUA_DOC = re.compile(r"[^.;\n|]*chưa (?:được )?đọc (?:được )?toàn văn[^.;\n|]*", re.I)


def nguon_chua_doc(sach: str) -> List[str]:
    """Câu trong bản nộp tự khai tác giả CHƯA đọc toàn văn nguồn mình đang đối chiếu (24/12/2026, đọc bài hỗn hợp).

    Khai như thế là trung thực, nhưng bài gửi tạp chí mà còn câu này thì tác giả phải đọc nguồn trước. Chỉ
    nhắc, không xoá câu — xoá mà chưa đọc là giấu người đọc."""
    return list(dict.fromkeys(re.sub(r"\s+", " ", m[0]).strip(" *—-") for m in _CHUA_DOC.finditer(sach)))


def dau_ban_md(van: str) -> str:
    return "sha256:" + hashlib.sha256(van.encode("utf-8")).hexdigest()


def _dinh_danh(docx: Path) -> str:
    try:
        with zipfile.ZipFile(docx) as z:
            x = z.read("docProps/core.xml").decode("utf-8", "replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        return ""
    m = re.search(r"<dc:identifier>([^<]*)</dc:identifier>", x)
    return m[1] if m else ""


def dau_trong_word(docx: Path) -> str:
    """Dấu của bản .md mà tệp Word được dựng từ đó (thuộc tính `identifier`); không có ⇒ ''."""
    return _dinh_danh(docx).split(";")[0]


def _dau_chu(docx: Path) -> str:
    """Dấu của phần CHỮ trong thân tệp Word — Word lưu lại mà không ai sửa chữ thì dấu giữ nguyên."""
    try:
        with zipfile.ZipFile(docx) as z:
            x = z.read("word/document.xml").decode("utf-8", "replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        return ""
    return hashlib.sha256("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", x)).encode("utf-8")).hexdigest()[:16]


def dong_dau(docx: Path, dau_md: str = "") -> None:
    """Ghi vào tệp Word: dựng từ bản .md nào và phần chữ lúc máy dựng."""
    import docx as D  # noqa: PLC0415

    d = D.Document(str(docx))
    CTB.lam_sach_tai_lieu(d, giu_hoa=True)  # cửa ra Word chung; chạy lại trên bản đã sạch không đổi chữ
    d.save(str(docx))  # chuẩn hoá trước khi lấy dấu chữ
    d.core_properties.identifier = f"{dau_md};chu={_dau_chu(docx)}"
    d.save(str(docx))


def da_sua_tay(docx: Path) -> Optional[bool]:
    """Chữ trong Word có khác lúc máy dựng không; None khi tệp không mang dấu (không biết)."""
    m = re.search(r";chu=([0-9a-f]+)$", _dinh_danh(docx))
    return None if m is None else m[1] != _dau_chu(docx)


def giu_ban_sua_tay(docx: Path) -> Optional[Path]:
    """Sao tệp Word sắp bị ghi đè khi người viết đã sửa chữ trong đó, hoặc khi không biết. Trả tệp sao; None khi không
    có gì để giữ."""
    if not docx.is_file() or da_sua_tay(docx) is False:
        return None
    luu = docx.with_name(f"{docx.stem}.bak-{datetime.now():%Y%m%d-%H%M%S}.docx")
    shutil.copy2(docx, luu)
    return luu


def tep_word(out_dir: Path, study: str) -> Path:
    return Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.docx"


def tep_word_bo_sung(out_dir: Path, study: str) -> Path:
    """Phần bổ sung gửi ở tệp riêng, khi thể lệ tạp chí đích đòi như thế."""
    return Path(out_dir) / f"G7_A8_BO_SUNG_{study}.docx"


def tep_ban_tieng_anh(out_dir: Path, study: str) -> Path:
    """Bản tiếng Anh do agent hieu-dinh-song-ngu dịch từ bản gửi đi, khi tạp chí đích nhận bài tiếng Anh."""
    return Path(out_dir) / f"G7_A8_MANUSCRIPT_EN_{study}.md"


def cac_tep_word(out_dir: Path, study: str) -> List[Path]:
    """Các tệp Word đang có của bài: bài chính, phần bổ sung."""
    return [x for x in (tep_word(out_dir, study), tep_word_bo_sung(out_dir, study)) if x.is_file()]


#: hình nằm lại ở dạng chữ trong tệp Word: cú pháp ảnh chưa được dựng, hoặc dòng báo thiếu tệp của `md2docx_vn`
_HINH_THANH_CHU = re.compile(r"!\[.*\]\([^()\s]+\)|\[Thiếu tệp hình: ")


def hinh_khong_vao_word(out_dir: Path, study: str) -> List[str]:
    """Các đoạn của tệp Word (bài chính, phần bổ sung, bản tiếng Anh) mà hình còn là một dòng chữ. 27/12/2026: tên hình
    có dấu ngoặc vuông của số trích dẫn thì bộ dựng không nhận ra hình; bản Word mất hình mà cổng vẫn đạt, vì cổng chỉ
    đọc bản chữ. Tệp không đọc được ⇒ một dòng nói rõ (không coi là ổn)."""
    ra: List[str] = []
    anh = tep_ban_tieng_anh(out_dir, study).with_suffix(".docx")
    for w in [*cac_tep_word(out_dir, study), *([anh] if anh.is_file() else [])]:
        try:
            with zipfile.ZipFile(w) as z:
                x = z.read("word/document.xml").decode("utf-8", "replace")
        except (OSError, KeyError, zipfile.BadZipFile):
            ra.append(f"{w.name}: không đọc được tệp Word")
            continue
        for p in re.findall(r"<w:p[ >].*?</w:p>", x, re.S):
            chu = html.unescape("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", p)))
            if _HINH_THANH_CHU.search(chu):
                ra.append(chu.strip())
    return ra


def _dau_nguon(out_dir: Path, van: str) -> str:
    """Dấu của mọi thứ làm nên bản gửi đi: bản .md, và khi tạp chí đích đã đọc thể lệ hoặc người viết đã điền phần riêng
    của bản gửi đi thì cả tên tạp chí và phần đó (25/12/2026: đổi tóm tắt tiếng Anh thì Word cũ phải bị báo)."""
    import the_le_tap_chi as TL  # noqa: PLC0415

    them = TL.nguon_ngoai_ban_thao(Path(out_dir))
    return dau_ban_md(f"{van}\n{them}" if them else van)


def word_khop(out_dir: Path, study: str) -> Optional[bool]:
    """Word có đúng là bản máy dựng từ nguồn hiện tại không; None khi chưa có tệp Word hoặc bản .md."""
    md, w = Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md", tep_word(out_dir, study)
    if not md.is_file() or not w.is_file():
        return None
    dau, anh = _dau_nguon(out_dir, md.read_text(encoding="utf-8")), tep_ban_tieng_anh(out_dir, study)
    cap = [(x, dau) for x in cac_tep_word(out_dir, study)]
    if anh.is_file():
        cap.append((anh.with_suffix(".docx"), dau_ban_md(anh.read_text(encoding="utf-8"))))
    return all(x.is_file() and dau_trong_word(x) == d and not da_sua_tay(x) for x, d in cap)


def _dau_tep_bo_sung(chinh: str, bo_sung: str) -> str:
    """Tệp phần bổ sung đứng riêng: tên bài viết đúng như bài chính, và nói số trong ngoặc vuông là của danh mục nào.
    30/12/2026: tệp này in «TỶ LỆ KIỂM SOÁT HUYẾT ÁP Ở người tăng huyết áp…» và dẫn [7] mà không có danh mục."""
    ten = re.search(r"^# (.+)$", chinh, re.M)
    if ten:
        bo_sung = re.sub(r"^\*\*Bài:\*\* .*$", lambda _m: f"**Bài:** {ten[1].strip()}", bo_sung, count=1, flags=re.M)
    dau = re.search(r"^\*\*Bài:\*\* .*$", bo_sung, re.M)
    if not dau or not re.search(r"\[\d+(?:[,–-]\s*\d+)*\]", bo_sung) or re.search(r"TÀI LIỆU THAM KHẢO", bo_sung):
        return bo_sung
    return (bo_sung[:dau.end()] + "\n\nSố trong ngoặc vuông là số thứ tự ở danh mục tài liệu tham khảo của bài chính."
            + bo_sung[dau.end():])


def _dung_word(out_dir: Path, study: str, dich: Path, tap_chi: str = "") -> Tuple[str, str, List[str]]:
    """Dựng tệp Word của bài; thể lệ đòi phần bổ sung ở tệp riêng thì dựng thêm tệp đó cạnh `dich`."""
    import md2docx_vn as M2D  # noqa: PLC0415
    import the_le_tap_chi as TL  # noqa: PLC0415

    van = (Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md").read_text(encoding="utf-8")
    sach, thua = ban_sach(van, out_dir, study)
    ho_so = M2D.resolve_journal_profile(tap_chi) if tap_chi else None
    chinh, bo_sung = TL.tach_tep(sach, Path(out_dir))
    M2D.markdown_to_docx(chinh, dich, journal_profile=ho_so, ban_gui=True)
    if bo_sung:
        M2D.markdown_to_docx(_dau_tep_bo_sung(chinh, bo_sung),
                             dich.with_name(tep_word_bo_sung(out_dir, study).name), journal_profile=ho_so,
                             ban_gui=True)
    return van, sach, thua


def _ghi_luu_y_dinh_dang(out_dir: Path, study: str, tap_chi: str) -> str:
    """Lời nhắc hồ sơ định dạng chưa xác minh, ghi ở tệp riêng cho người nộp. 30/12/2026 (người chấm độc lập): lời
    nhắc này từng là dòng đầu tiên của chính tệp Word gửi tạp chí. Không có gì để nhắc ⇒ xoá tệp cũ."""
    import md2docx_vn as M2D  # noqa: PLC0415

    loi = M2D.loi_can_xac_minh(M2D.resolve_journal_profile(tap_chi)) if tap_chi else ""
    p = Path(out_dir) / f"G7_LUU_Y_DINH_DANG_{study}.md"
    if loi:
        p.write_text(f"# Lưu ý định dạng, không gửi tạp chí\n\n{loi}\n", encoding="utf-8", newline="\n")
    else:
        p.unlink(missing_ok=True)
    return loi


def ghi_word(out_dir: Path, study: str, tap_chi: str = "") -> Dict[str, Any]:
    """Dựng lại tệp Word từ bản .md hiện tại. Trả {tep, tltk_khong_dan, so_mat, ban_luu}."""
    p, phu = tep_word(out_dir, study), tep_word_bo_sung(out_dir, study)
    luu, luu_phu = giu_ban_sua_tay(p), giu_ban_sua_tay(phu)
    phu.unlink(missing_ok=True)  # bản người sửa đã sao ở dòng trên; tạp chí mới có thể không cần tệp này
    van, sach, thua = _dung_word(out_dir, study, p, tap_chi)
    for x in (p, phu):
        if x.is_file():
            dong_dau(x, _dau_nguon(out_dir, van))
    anh, luu_anh = tep_ban_tieng_anh(out_dir, study), None
    if anh.is_file():
        import md2docx_vn as M2D  # noqa: PLC0415

        word, chu = anh.with_suffix(".docx"), anh.read_text(encoding="utf-8")
        luu_anh = giu_ban_sua_tay(word)
        M2D.markdown_to_docx(chu, word, journal_profile=M2D.resolve_journal_profile(tap_chi) if tap_chi else None,
                             ban_gui=True)
        dong_dau(word, dau_ban_md(chu))
    return {"tep": p, "luu_y_dinh_dang": _ghi_luu_y_dinh_dang(out_dir, study, tap_chi),
            "tep_bo_sung": phu if phu.is_file() else None, "tltk_khong_dan": thua,
            "tep_tieng_anh": anh.with_suffix(".docx") if anh.is_file() else None,
            "so_mat": so_mat(van, sach, out_dir), "ban_luu": luu or luu_phu or luu_anh,
            "chu_cua_he": chu_cua_he_con_lai(sach), "nguon_chua_doc": nguon_chua_doc(sach)}


def ban_gui_di(out_dir: Path, study: str) -> str:
    """Chữ của bản gửi đi, không kèm bảng kiểm (đã có tệp riêng) — nguồn để dịch và để so bản dịch."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    van = (Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md").read_text(encoding="utf-8")
    return TCB.than_bai(ban_sach(van, out_dir, study)[0])


def _dong_word(docx: Path) -> List[str]:
    """Từng đoạn và từng hàng bảng của tệp Word, theo thứ tự."""
    import docx as D  # noqa: PLC0415
    from docx.table import Table  # noqa: PLC0415
    from docx.text.paragraph import Paragraph  # noqa: PLC0415

    d, ra = D.Document(str(docx)), []
    for x in d.element.body.iterchildren():
        if x.tag.endswith("}p"):
            ra.append(Paragraph(x, d).text.strip())
        elif x.tag.endswith("}tbl"):
            ra += [" | ".join(o.text.strip() for o in h.cells) for h in Table(x, d).rows]
    return [r for r in ra if r]


def khac_voi_ban_md(out_dir: Path, study: str) -> List[Tuple[str, str]]:
    """[(chữ máy dựng từ .md, chữ đang có trong Word)] ở từng chỗ khác nhau — để đưa phần người viết sửa vào .md."""
    with tempfile.TemporaryDirectory() as tam:
        moi = Path(tam) / tep_word(out_dir, study).name
        _dung_word(out_dir, study, moi)
        cu = cac_tep_word(out_dir, study)
        a = [d for x in cu if (moi.with_name(x.name)).is_file() for d in _dong_word(moi.with_name(x.name))]
        b = [d for x in cu for d in _dong_word(x)]
    return [("\n".join(a[i1:i2]), "\n".join(b[j1:j2]))
            for loai, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
            if loai != "equal"]


def bao_ket_qua(kq: Mapping[str, Any]) -> int:
    """In kết quả dựng Word; 1 khi bản sạch làm rơi số."""
    print(f"✓ Đã dựng {kq['tep'].name} từ bản thảo hiện tại"
          + (f", phần bổ sung ở {kq['tep_bo_sung'].name}" if kq.get("tep_bo_sung") else "")
          + (f", bản tiếng Anh ở {kq['tep_tieng_anh'].name}." if kq.get("tep_tieng_anh") else "."))
    if kq.get("luu_y_dinh_dang"):
        print(f"⚠ {kq['luu_y_dinh_dang']}")
    if kq.get("ban_luu"):
        print(f"  Tệp Word trước đó có chữ khác lúc máy dựng, hoặc không rõ — giữ lại ở {kq['ban_luu'].name}.")
    if kq["tltk_khong_dan"]:
        print(f"  {len(kq['tltk_khong_dan'])} tài liệu trong danh mục chưa được dẫn ở thân bài nên không in:")
        for x in kq["tltk_khong_dan"]:
            print(f"   - {x}")
    for x in kq.get("chu_cua_he") or []:
        print(f"⚠ Bản Word còn chữ nội bộ của hệ: {x[:160]}")
    for x in kq.get("nguon_chua_doc") or []:
        print(f"⚠ Đọc toàn văn nguồn này rồi sửa câu trước khi gửi tạp chí: «{x[:200]}»")
    if kq["so_mat"]:
        print(f"⚠ Số có ở bản thảo mà bản Word không còn: {', '.join(kq['so_mat'][:20])}")
        return 1
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Dựng bản Word sạch gửi tạp chí từ bản thảo G7 — chạy khô mặc định.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--ghi", action="store_true", help="ghi lại tệp Word từ bản .md hiện tại")
    ap.add_argument("--so-word", action="store_true", help="liệt kê chỗ đã sửa thẳng trong tệp Word")
    ap.add_argument("--md", action="store_true", help="chỉ in chữ của bản gửi đi (nguồn để dịch sang tiếng Anh)")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    if not (out_dir / f"G7_A8_MANUSCRIPT_{a.study}.md").is_file():
        print(f"✗ Không thấy bản thảo của {a.study}")
        return 2
    if a.md:
        print(ban_gui_di(out_dir, a.study))
        return 0
    if a.ghi:
        import the_le_tap_chi as TL  # noqa: PLC0415

        if bao_ket_qua(ghi_word(out_dir, a.study, TL.tap_chi_dich(out_dir))):
            return 1
    if a.so_word and tep_word(out_dir, a.study).is_file():
        for cu, moi in khac_voi_ban_md(out_dir, a.study):
            print(f"— bản .md: {cu or '(không có)'}\n+ tệp Word: {moi or '(đã xoá)'}\n")
    khop = word_khop(out_dir, a.study)
    print({True: "Word khớp bản .md.", False: "Word CHƯA khớp bản .md — chạy lại với --ghi.",
           None: "Chưa có tệp Word — chạy với --ghi."}[khop])
    print("Cần bác sĩ kiểm chứng.")
    return 0 if khop else 1


if __name__ == "__main__":
    raise SystemExit(main())
