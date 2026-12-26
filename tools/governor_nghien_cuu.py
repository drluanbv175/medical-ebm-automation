"""governor_nghien_cuu.py — RESEARCH GOVERNOR: kiểm hiến chương + lượt giám sát mọi đề tài thật (01/12/2026).

VÌ SAO CÓ. Bác sĩ 01/12/2026 (nguyên văn): «Hãy hoàn thiện dieu-phoi-nghien-cuu như một "Research Governor Agent" làm
trung tâm điều phối toàn bộ 10 cổng.Agent này sẽ thay tôi chịu trách nhiều điều phối cả hệ thống nghiên cứu.Xây dựng
một cách tốt nhất cho tôi,xây dựng từ bộ nguyên tắc (Principles), yêu cầu (Requirements) và chức năng nhiệm vụ rõ
ràng.Sau đó hoàn thiện các vấn đề được đề xuất và nâng cấp».

Đo sống trước khi xây: hệ đã có đủ công cụ từng khâu (buoc_dang_mo, so_khoa, capa, nhat_quan_xuyen_cong, hop_dong_sap,
nguyen_tac_cong, hoi_dong_cong) nhưng KHÔNG có nhịp nào tự rà mọi đề tài thật — agent chỉ chạy khi bác sĩ mở phiên và
hỏi. Ví dụ thật: hợp đồng SAP của C1a lệch bản SAP (G4-AUTO-13) chỉ lộ khi pytest toàn bộ chạy trong một PR. Công cụ
này KHÔNG viết lại phép đo nào: nó gọi đúng các công cụ sẵn có (chỉ đọc), gộp thành MỘT bảng theo đề tài, và kiểm
hiến chương `config/research_governor.json` (nguyên tắc → yêu cầu → chức năng) có truy nguyên đủ hay không.

Lệnh:
  python3 tools/governor_nghien_cuu.py hien-chuong [--json]
      0 đạt · 1 có lỗi · 2 không lỗi nhưng còn phần chưa đo được (⚪ — vd vắng repo gốc EBM) · 3 tham số sai
  ~/.ebm-venv/bin/python tools/governor_nghien_cuu.py luot [--study <mã> ...] [--ghi] [--json]
      (PHẢI là venv có `cryptography`: python3 hệ thống ⇒ lượt «không đo được», --ghi không đè lượt đã lưu)
      0 mọi khâu đã khoá, không việc nào · 1 có việc (vỡ khoá · việc hệ · chờ tới lượt · việc người · gói ký) · 2 có
      phần không đo được · 3 tham số sai. `--ghi` lưu `state/governor/luot-gan-nhat.json` (+ bản theo ngày); không cờ
      thì không ghi gì.
  python3 tools/governor_nghien_cuu.py tu-thi-cong [--ghi] [--json] | --ket-qua <khoá> --ci xanh|do
      (YC-12, bác sĩ duyệt 12/12/2026) chọn tối đa MỘT việc 🤖 của hệ để tác nhân thi công làm trong rào; việc chạm
      vùng cần duyệt hoặc CI đỏ đủ ngưỡng ⇒ chuyển 👤. 0 không còn việc · 1 đã chọn việc · 2 chưa bật/chưa đo · 3 sai.
  python3 tools/governor_nghien_cuu.py bao-cao [--tep <json>] [--toi-da-ngay N]
      In báo cáo một trang từ lượt đã lưu; lượt cũ hơn hạn ⇒ ⚪ và mã 2.

GIẢI THÍCH & TRUY VẾT (bác sĩ 01/12/2026: «…mọi quyết định phải có khả năng giải thích và truy vết.»): mỗi lệnh đo
để lại một dòng `vet` (lệnh · mã thoát · SHA-256 đầu ra · số giây) và mỗi kết luận đề tài có `ly_do_ket_luan` (luật đã
áp + nguồn của từng mục). Mỗi gói ký được kiểm BA TRỤC (`nguyen_tac_cong.py ba-truc` — khoa học · đạo đức & nguyên tắc
· chất lượng; chỉ đọc): chưa đủ ⇒ không trình như gói sẵn sàng, ghi thành việc hệ kèm lý do theo trục.

THỨ TỰ KHÂU (03/12/2026 — NGUYÊN TẮC TỔNG (a) «sửa đúng khâu rồi khoá»): việc hệ của khâu CHƯA TỚI LƯỢT (chờ cổng
tiền đề · trục nhất quán thiếu nguồn ở khâu chưa được làm tiếp · hợp đồng SAP khi G4 chưa được làm tiếp) vào nhóm
riêng `cho_toi_luot` (⏳), không vào `viec_he` (🤖 «hệ làm tiếp»). Kết luận đề tài và hòm việc chỉ tính việc hệ làm
được NGAY; nhóm ⏳ vẫn hiện đủ trong báo cáo một trang để không mất dấu. Việc của NGƯỜI cũng theo thứ tự đó: khâu cần
hoàn thiện còn chờ cổng tiền đề chưa khoá (vd. G5 chờ G2 IRB + G4 SAP) ⇒ việc người của khâu đó vào ⏳ kèm vai; trục
«cần xem» mà mọi cổng chịu trách nhiệm đều sau khâu đang mở và chưa khoá ⇒ ⏳. Lệch kết cục chính (khai
`vai_giai_quyet`) KHÔNG bao giờ hoãn — liêm chính luôn trình ngay.

AI ĐANG GIỮ VIỆC (27/12/2026): dòng 🤖 chỉ dành cho việc máy LÀM ĐƯỢC NGAY. Khâu mở theo CAPA mà phần máy đã xong, chỉ
chờ người xác nhận (hoặc còn đứng sau khâu đó) · phiếu CAPA đang khắc phục chỉ còn chờ các khâu ấy khoá lại · ô ma trận
chờ chính chữ ký của một khâu · cảnh báo của khâu chưa tới lượt ⇒ ⏳ kèm câu nói rõ đang chờ gì. Trước đó báo cáo ghi
«🤖 hệ còn 3 việc — sửa tại nguồn» cho BTM trong lúc máy không còn gì để sửa: người đọc ngồi chờ máy, máy chờ người.

BA LỚP HỆ THỐNG (03/12/2026 — bác sĩ: «Validation Framework (kiểm chứng hệ thống), Meta-Governance (giám sát Agent),
và Regulatory Layer (gắn chặt với các chuẩn quốc tế)»): mỗi lượt gọi thêm ba phép đo CẢ HỆ (không theo đề tài) —
`kiem_chung_he_thong.py kiem` (mỗi yêu cầu R có test + đột biến bị bắt, kết quả còn hiện hành), `giam_sat_agent.py
kiem` (bản kê băm agent, bản sao agent, rào ký, độc lập đánh giá, lệnh đã chạy trong rào, chuỗi sổ cái),
`lop_quy_chuan.py kiem` (cơ sở chuẩn từng cổng, sổ chuẩn, điều khoản ↔ mã, phiên bản, rà nguồn chính thức). Mục cần
sửa ⇒ MỘT dòng `viec_he_chung` mỗi lớp; mục chưa đo được ⇒ MỘT dòng `khong_do_chung` mỗi lớp (⚪ không bao giờ xanh);
mã thoát con lệch `ma_thoat` trong JSON hay kết quả tự mâu thuẫn ⇒ ⚪. Tóm tắt theo lớp ở khoá `lop_he`.
Lệnh `lop-he [--json]` (05/12/2026, việc N1) đo SỐNG riêng ba lớp này (vài giây, không cần `cryptography`) — hòm việc
ở repo gốc dùng nó thay cho phần ba lớp của lượt tuần đã lưu, để không báo số của ảnh chụp cũ.

LỚP THỨ TƯ — YÊU CẦU HOÀN THIỆN CỦA BÁC SĨ (07/12/2026): bác sĩ hỏi «Đó là tất cả vấn đề được báo là giao hoàn thiện
và báo là hoàn thiện không biết đã đúng và trung thực chưa» rồi chỉ thị «… đừng để quên sau đó xây đi xây lại hệ thống
mất thời gian». `yeu_cau_hoan_thien.py kiem` đo TỪNG yêu cầu bác sĩ từng giao bằng phép đo máy (sổ
`config/yeu_cau_hoan_thien.json`), cùng khuôn ba lớp trên, thêm trạng thái CHO_BAC_SI (phần máy đã xong, còn lời duyệt
nguyên văn) ⇒ MỘT dòng `viec_nguoi` (👤) mỗi lớp — không đổi mã thoát của lớp (không phải lỗi của hệ) và KHÔNG bao
giờ đếm là đạt. Mục đạt chỉ là mục có trạng thái DAT đúng nghĩa.

Ranh giới: công cụ CHỈ gọi các lệnh trong `LENH_DUOC_GOI` (đo, chỉ đọc) — không ký, không ghi sổ cái, không cho qua
cổng, không mở khoá, không chụp sổ khoá. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # Windows: ép UTF-8 cho tiếng Việt và ký hiệu màu

REPO = Path(__file__).resolve().parents[1]
TOOLS_DIR = Path(__file__).resolve().parent
TEP_HIEN_CHUONG = REPO / "config" / "research_governor.json"
TEP_PHAN_CONG = REPO / "config" / "phan_cong_cong_cu.json"
TEP_AGENT = REPO / ".claude" / "agents" / "dieu-phoi-nghien-cuu.md"
THU_MUC_TRANG_THAI = REPO / "state" / "governor"
TEP_LUOT_GAN_NHAT = THU_MUC_TRANG_THAI / "luot-gan-nhat.json"
SCHEMA_HIEN_CHUONG = "ebm.research_governor/1"
SCHEMA_LUOT = "ebm.governor_luot/1"
# 05/12/2026 (kiểm toán, việc N1): đo SỐNG riêng ba lớp hệ thống cho hòm việc ở repo gốc (`lop-he --json`).
SCHEMA_LOP_HE = "ebm.governor_lop_he/1"
AGENT = "dieu-phoi-nghien-cuu"
TEN_CONG_CU = "governor_nghien_cuu.py"
CONG = tuple(f"G{i}" for i in range(11))  # thứ tự cổng G0→G10 (không import engine)
_MA = {"nguyen_tac": re.compile(r"^P-\d{2}$"), "yeu_cau": re.compile(r"^R-\d{2}$"),
       "chuc_nang": re.compile(r"^F-\d{2}$")}

# Mọi lệnh lượt giám sát được phép gọi: (tệp công cụ, lệnh con hoặc None). Toàn bộ là lệnh ĐO, chỉ đọc. Thêm lệnh ghi
# (approve_gate, cho-qua, duyet, chup --ghi, so_khoa mo, capa mo…) vào đây là vượt thẩm quyền — test khoá danh sách.
LENH_DUOC_GOI: frozenset = frozenset({
    ("list_studies.py", None),
    ("buoc_dang_mo.py", None),
    ("nhat_quan_xuyen_cong.py", None),
    ("hop_dong_sap.py", "kiem"),
    ("so_khoa.py", "kiem"),
    ("capa.py", "ds"),
    ("nguyen_tac_cong.py", "thong-bao"),
    ("hoi_dong_cong.py", "trach-nhiem"),
    ("nguyen_tac_cong.py", "ba-truc"),
    ("cham_diem_nghien_cuu.py", None),
    ("quan_tri_du_lieu.py", None),
    ("phan_tich_tac_dong.py", None),
    ("tam_nguyen_tac_de_cuong.py", None),
    # 03/12/2026 — bước 2 bác sĩ duyệt (chỉ khoá khi mọi chuẩn của khâu đã đo và đều đạt): ⑧ chuẩn khoá của gói ký
    # trước khi trình (NTD-00) · ⑭ kiểm toán chuẩn khoá mọi khoá hiện có. Cả hai CHỈ ĐỌC (kiem-toan không --ghi).
    ("chuan_khoa.py", "kiem"),
    ("chuan_khoa.py", "kiem-toan"),
    # 03/12/2026 — bước 4 bác sĩ duyệt (đo biện pháp có tác dụng không): ⑮ hiệu lực biện pháp khoá. CHỈ ĐỌC vết kiểm
    # toán (phân loại hồi cứu `phan-loai-mo --ghi` KHÔNG thuộc lượt giám sát).
    ("so_khoa.py", "hieu-luc"),
    # Ba lớp hệ thống (03/12/2026) — đều CHỈ ĐỌC; `kiem_chung_he_thong.py chay --ghi` (chạy đột biến) KHÔNG nằm ở đây.
    # Bản ghi kiểm chứng được làm tươi bởi `kiem_chung_he_thong.py lam-moi-nen` — lượt NỀN do hook SessionStart của repo
    # gốc phóng tách rời (`tools/chot_hoi_quy_nen.py`, 05/12/2026 M5); governor chỉ đọc `kiem --json` (có
    # `dang_lam_moi_nen` khi lượt nền đang chạy).
    ("kiem_chung_he_thong.py", "kiem"),
    ("giam_sat_agent.py", "kiem"),
    ("lop_quy_chuan.py", "kiem"),
    # 07/12/2026 — lớp thứ tư: yêu cầu hoàn thiện của bác sĩ (CHỈ ĐỌC; sổ yêu cầu chỉ sửa bằng PR có test).
    ("yeu_cau_hoan_thien.py", "kiem"),
    # 13/12/2026 — ⑯ rút bài SAU phát hành (hướng hoàn thiện G10 của khung cổng; bác sĩ: «Nếu cổng nào chưa đạt 100% hãy
    # hoàn thiện cho đạt 100% giúp tôi»). CHỈ ĐỌC biên nhận A12; chạy lại `check_citation_retraction.py` KHÔNG ở đây.
    ("rut_bai_sau_phat_hanh.py", None),
})
# Miền quản trị dữ liệu (quan_tri_du_lieu.py) và nhóm khi CHƯA ĐẠT: D4 toàn vẹn sau khoá / D5 phả hệ G5→G6 hỏng là dữ
# liệu ĐÃ KHOÁ bị lệch ⇒ vỡ khoá; D1 khai báo / D2 quy trình / D6 sàng PII ⇒ hệ sửa tại nguồn. D3 (chất lượng cổng G5)
# chỉ tóm tắt — việc cụ thể của G5 đi qua bước ② khi G5 là khâu cần hoàn thiện (không sửa cổng sau khâu đang mở).
_QTDL_VO_KHOA = ("D4", "D5")
_QTDL_VIEC_HE = ("D1", "D2", "D6")
_CO_CAM = ("--ghi", "--ap-dung", "--write")

# Tiền tố lý do chặn thuộc VIỆC CỦA HỆ — đúng chuỗi do `nguyen_tac_cong.trinh_ky` sinh (khớp giác quan cổng chặn của
# tools/tu_de_xuat_viec.py ở repo gốc). Lý do khác ⇒ thông báo cho bác sĩ (cho qua là quyền bác sĩ).
_LY_DO_VIEC_HE = re.compile(r"^(hệ còn việc:|cổng tiền đề chưa đạt:|bộ chấm phát tiêu chí chưa gán trách nhiệm|"
                            r"nguyên tắc \S+ «.*» chưa đo được)")

# ⑫ MA TRẬN 8 NGUYÊN TẮC (03/12/2026 — CAPA-20261203-01 của BTM): ô 🔴/⚪ của ma trận đề cương trước đây không thành
# việc của ai — TN-QC-10 ⚪ của BTM (sổ rủi ro thiếu khâu phân tích và khâu sai lệch) nằm im từ 01/12 tới khi bác sĩ
# hỏi.
# Phân loại theo MÃ PHÉP ĐO, theo đúng thứ tự khâu:
#  • tiêu chí cổng «Gn-…» ⇒ khâu Gn; «NQ:…» ⇒ bỏ — bước ② (trách nhiệm cổng) và ⑤ (nhất quán xuyên cổng) đã đo đúng chỗ
#    đó, chỉ giữ ⏳ khi khâu chưa tới lượt để báo cáo không mất dấu;
#  • phép đo thuộc khâu SAU (_MT_KHAU — căn cứ ghi cạnh từng mã) ⇒ ⏳ khi khâu chưa tới lượt;
#  • «HDKH:…» (biên bản Hội đồng Khoa học máy cho ĐÚNG bản đề cương — `hoi_dong_khoa_hoc.py`, Batch API tính phí) ⇒ MỘT
#    việc người/đề tài: triệu tập là quyền bác sĩ; còn CAPA mở (đề cương đang sửa) ⇒ ⏳ — họp trên bản sắp đổi là phí;
#  • còn lại: 🔴 ⇒ việc hệ (sửa tại nguồn); ⚪ ⇒ GỘP thành MỘT việc hệ/đề tài «hệ phải đo tiếp» (bác sĩ 30/11: ô ⚪ là
#    việc hệ phải xây tiếp, không bao giờ xanh).
_MT_KHAU = {
    "DC-PHAI-SINH": "G6",  # công thức biến phái sinh tính SAU khi khoá G5, dùng ở G6 (g5_quality_gate: «calc» sau khoá)
    "TN-KQ-01": "G6",  # so kết quả với SAP — cần dữ liệu đã khoá
    "TN-QC-05": "G5",  # luật kiểm dữ liệu chạy ở G5; tham số T0 = ngày Hội đồng Y đức duyệt (có sau G2)
}
_MT_CONG = re.compile(r"^(G\d{1,2})-")
# Dòng 🟡 của `so_khoa.py kiem` cho khâu đang mở theo CAPA (phép thử khoá khuôn này trên đúng câu `so_khoa` sinh ra).
_DONG_KHAU_MO = re.compile(r"^(G\d{1,2}): đang MỞ CÓ KIỂM SOÁT bởi (CAPA-\d{8}-\d+)")
# Vị trí «chưa được làm tiếp / chưa tới lượt» của buoc_dang_mo (cùng tập `nhat_quan_xuyen_cong.VI_TRI_CHUA_TOI_LUOT`).
_VI_TRI_CHUA_TOI = frozenset({"CHUA_LAM_TIEP", "CHUA_TOI_LUOT"})

# ⑬ BA LỚP HỆ THỐNG (03/12/2026): (tệp, tên lớp, khoá danh sách mục trong JSON, lệnh mặc định khi mục không khai lệnh).
_LOP_HE = (
    ("kiem_chung_he_thong.py", "Kiểm chứng hệ thống", "yeu_cau", "python3 tools/kiem_chung_he_thong.py chay --ghi"),
    ("giam_sat_agent.py", "Giám sát agent", "phep_giam_sat", "python3 tools/giam_sat_agent.py kiem"),
    ("lop_quy_chuan.py", "Lớp quy chuẩn", "phep_do", "python3 tools/lop_quy_chuan.py kiem"),
    ("yeu_cau_hoan_thien.py", "Yêu cầu hoàn thiện của bác sĩ", "yeu_cau", "python3 tools/yeu_cau_hoan_thien.py kiem"),
)
# Trạng thái mục của ba lớp: cần sửa (việc hệ) · chưa đo được (⚪). Trạng thái lạ ⇒ ⚪ (không bao giờ tính là đạt).
_LOP_HE_VIEC = frozenset({"HONG", "THIEU_PHEP_KIEM", "LOI", "CAN_RA_SOAT"})
_LOP_HE_KHONG_DO = frozenset({"CHUA_KIEM", "CAN_KIEM_LAI", "KHONG_DO_DUOC"})
# 07/12/2026 — phần máy đã xong, chỉ còn lời duyệt nguyên văn của bác sĩ ⇒ việc 👤 (không phải đạt, không phải lỗi hệ).
_LOP_HE_NGUOI = frozenset({"CHO_BAC_SI"})
# 16/12/2026 — bản sao agent lệch TẠM vì PR cặp đang mở mang đúng byte (GS-02, `pr_cap_agent.py`) ⇒ ⏳ `viec_cho`: không
# phải đạt, không phải việc của ai (tự hết khi PR cặp gộp; mở PR cặp nữa là TRÙNG). Không đổi mã thoát `lop-he`
# (như việc người).
_LOP_HE_CHO = frozenset({"CHO_PR_CAP"})

ChayLenh = Callable[[List[str], int], Tuple[int, str, str]]


# ───────────────────────────────────────────────────────────────────────────── tiện ích chung
def goc_ebm() -> Path:
    """Gốc repo EBM (chứa sync/, tools/ của repo gốc): biến EBM_WORKSPACE_ROOT, mặc định thư mục cha của repo này."""
    bien = os.environ.get("EBM_WORKSPACE_ROOT", "").strip()
    return Path(bien) if bien else REPO.parent


def _gon(s: str) -> str:
    """Gom mọi khoảng trắng (kể cả xuống dòng) thành một dấu cách — để so nguyên văn trong tệp có ngắt dòng."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).strip()


def _doc_json(p: Path) -> Optional[Any]:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ghi_json_nguyen_tu(p: Path, du_lieu: Any) -> None:
    """Ghi qua tệp .tam rồi os.replace — không bao giờ để lại tệp ghi dở."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(tam, p)


# ───────────────────────────────────────────────────────────────────────────── HIẾN CHƯƠNG
def _giai_duong(duong: str, repo: Path, goc: Path) -> Tuple[Path, bool]:
    """(đường tuyệt đối, có phải repo gốc). «../x» thuộc repo gốc EBM, còn lại thuộc repo này."""
    if duong.startswith("../"):
        return goc / duong[3:], True
    return repo / duong, False


def kiem_hien_chuong(hc: Any, *, repo: Path, goc: Path, agent_md: Optional[str], phan_cong: Optional[Dict[str, Any]],
                     so_khoa_nt: Optional[Dict[str, Any]], ntd: Optional[Dict[str, Any]],
                     lich: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Kiểm truy nguyên P → R → F của hiến chương. Trả {loi, chua_do, dem}. Hàm thuần — mọi tệp do người gọi đọc.

    `so_khoa_nt`/`ntd` = None nghĩa là tệp của repo gốc VẮNG ⇒ ⚪ (chưa đối chiếu được), không bao giờ là đạt.
    `lich` = {"ky_vong": <sync/lich-nen-ky-vong.json>, "kich_hoat": <mã công cụ phóng ở repo gốc hoặc None>};
    `lich` None hoặc `ky_vong` None ⇒ ⚪ (vắng repo gốc)."""
    loi: List[str] = []
    chua_do: List[str] = []
    if not isinstance(hc, dict):
        return {"loi": ["hiến chương không đọc được (không phải đối tượng JSON)"], "chua_do": [], "dem": {}}
    if hc.get("schema") != SCHEMA_HIEN_CHUONG:
        loi.append(f"schema phải là {SCHEMA_HIEN_CHUONG}")
    if (hc.get("vai") or {}).get("agent") != AGENT:
        loi.append(f"vai.agent phải là {AGENT}")
    tang: Dict[str, List[Dict[str, Any]]] = {}
    for khoa, mau in _MA.items():
        ds = hc.get(khoa)
        if not isinstance(ds, list) or not ds:
            loi.append(f"thiếu tầng {khoa}")
            tang[khoa] = []
            continue
        gap = set()
        for x in ds:
            ma = (x or {}).get("ma", "")
            if not mau.match(str(ma)):
                loi.append(f"{khoa}: mã sai khuôn «{ma}»")
            if ma in gap:
                loi.append(f"{khoa}: mã trùng {ma}")
            gap.add(ma)
        tang[khoa] = [x for x in ds if isinstance(x, dict)]
    P = {x["ma"]: x for x in tang["nguyen_tac"] if "ma" in x}
    R = {x["ma"]: x for x in tang["yeu_cau"] if "ma" in x}
    F = {x["ma"]: x for x in tang["chuc_nang"] if "ma" in x}

    def _kiem_cong_cu(ds: Any, chu: str) -> None:
        if not isinstance(ds, list) or not ds:
            loi.append(f"{chu}: không có công cụ/phép đo nào")
            return
        for d in ds:
            p, la_goc = _giai_duong(str(d), repo, goc)
            if p.is_file():
                continue
            if la_goc and not (goc / "tools").is_dir():
                chua_do.append(f"{chu}: {d} thuộc repo gốc EBM — vắng repo gốc, chưa đo được")
            else:
                loi.append(f"{chu}: công cụ không tồn tại: {d}")

    # Tầng nguyên tắc: nguyên văn hoặc tham chiếu có thật; mỗi nguyên tắc phải có yêu cầu thực thi.
    dung_p = {p for r in R.values() for p in (r.get("tu_nguyen_tac") or [])}
    for ma, p in P.items():
        if not p.get("nguon"):
            loi.append(f"{ma}: thiếu nguồn (mã trong sổ khoá nguyên tắc)")
        nv = p.get("nguyen_van")
        if nv is None:
            tc = p.get("tham_chieu")
            if not tc or not (repo / str(tc)).is_file():
                loi.append(f"{ma}: không có nguyên văn và tham chiếu không tồn tại ({tc})")
        elif not str(nv).strip():
            loi.append(f"{ma}: nguyên văn rỗng")
        if ma not in dung_p:
            loi.append(f"{ma}: nguyên tắc không có yêu cầu nào thực thi")
    # Tầng yêu cầu: từ nguyên tắc có thật, có phép đo, có chức năng đáp ứng.
    dap_r = {r for f in F.values() for r in (f.get("dap_ung") or [])}
    for ma, r in R.items():
        tu = r.get("tu_nguyen_tac") or []
        if not tu:
            loi.append(f"{ma}: không truy về nguyên tắc nào")
        for p in tu:
            if p not in P:
                loi.append(f"{ma}: trỏ nguyên tắc không có {p}")
        if not str(r.get("noi_dung") or "").strip():
            loi.append(f"{ma}: nội dung rỗng")
        _kiem_cong_cu(r.get("do_bang"), f"{ma} (phép đo)")
        if ma not in dap_r:
            loi.append(f"{ma}: yêu cầu không có chức năng nào đáp ứng")
    # Tầng chức năng: đáp ứng yêu cầu có thật, có công cụ thật.
    for ma, f in F.items():
        du = f.get("dap_ung") or []
        if not du:
            loi.append(f"{ma}: không đáp ứng yêu cầu nào")
        for r in du:
            if r not in R:
                loi.append(f"{ma}: trỏ yêu cầu không có {r}")
        _kiem_cong_cu(f.get("cong_cu"), f"{ma} (công cụ)")
    # Thẩm quyền + nhịp.
    tq = hc.get("tham_quyen") or {}
    if not tq.get("duoc") or not tq.get("khong"):
        loi.append("tham_quyen phải khai cả «duoc» lẫn «khong»")
    ttc = (hc.get("nhip") or {}).get("tu_thi_cong")
    if ttc is not None:
        # YC-12 (bác sĩ duyệt 12/12/2026): đã khai vòng tự thi công thì phải đủ rào — một việc/lượt, ngưỡng CI đỏ,
        # cửa sổ thử nghiệm đọc được, và vết lời duyệt nguyên văn.
        if not isinstance(ttc, dict) or "tu-thi-cong" not in str(ttc.get("lenh") or ""):
            loi.append("nhip.tu_thi_cong phải chạy lệnh «tu-thi-cong»")
        else:
            if ttc.get("toi_da_moi_luot") != 1:
                loi.append("nhip.tu_thi_cong.toi_da_moi_luot phải là 1")
            if not isinstance(ttc.get("dung_khi_ci_do_lien_tiep"), int) or ttc["dung_khi_ci_do_lien_tiep"] < 1:
                loi.append("nhip.tu_thi_cong.dung_khi_ci_do_lien_tiep phải là số nguyên ≥ 1")
            tn = ttc.get("thu_nghiem") or {}
            if not (_la_ngay(tn.get("tu")) and _la_ngay(tn.get("den"))
                    and che_do_tu_thi_cong(ttc, dt.date.fromisoformat(str(tn["tu"]))) is not None):
                loi.append("nhip.tu_thi_cong.thu_nghiem phải có ngày «tu»/«den» đọc được")
            if ttc.get("kich_hoat") != "bac_si_xac_thuc":
                loi.append("nhip.tu_thi_cong.kich_hoat phải là «bac_si_xac_thuc» — không tự chạy theo lịch")
            if not str(((ttc.get("duyet") or {}).get("loi_bac_si")) or "").strip():
                loi.append("nhip.tu_thi_cong thiếu lời duyệt nguyên văn của bác sĩ")
    _kiem_khi_co_van_de((hc.get("nhip") or {}).get("khi_co_van_de") or {}, lich, loi, chua_do)
    # Agent phải mang hiến chương: mọi mã, mọi nguyên văn, tên công cụ và tệp hiến chương.
    if agent_md is None:
        loi.append(f"không đọc được agent {AGENT}.md")
    else:
        gon_md = _gon(agent_md)
        for ma in list(P) + list(R) + list(F):
            if not re.search(rf"(?<![\w-]){re.escape(ma)}(?![\w])", agent_md):
                loi.append(f"agent không nhắc {ma}")
        for ma, p in P.items():
            if p.get("nguyen_van") and _gon(str(p["nguyen_van"])) not in gon_md:
                loi.append(f"agent không chứa NGUYÊN VĂN {ma} ({p.get('nguon')})")
        for can in (TEN_CONG_CU, "research_governor.json"):
            if can not in agent_md:
                loi.append(f"agent không nhắc {can}")
    # Nguyên văn phải khớp sổ khoá nguyên tắc của bác sĩ (repo gốc).
    knt = {m.get("ma"): m for b in ((so_khoa_nt or {}).get("bo") or []) for m in (b.get("muc") or [])
           if isinstance(m, dict)}
    co_knt = any(str(p.get("nguon", "")).startswith("KNT-01.") for p in P.values())
    if co_knt and so_khoa_nt is None:
        chua_do.append("sổ khoá nguyên tắc (sync/khoa-nguyen-tac.json) chưa có ở repo gốc — chưa đối chiếu nguyên văn"
                       " KNT")
    for ma, p in P.items():
        ng = str(p.get("nguon", ""))
        if ng.startswith("KNT-01.") and so_khoa_nt is not None:
            m = knt.get(ng)
            if m is None:
                loi.append(f"{ma}: không có {ng} trong sổ khoá nguyên tắc")
            elif _gon(str(m.get("nguyen_van", ""))) != _gon(str(p.get("nguyen_van", ""))):
                loi.append(f"{ma}: nguyên văn LỆCH {ng} của sổ khoá — chỉ bác sĩ được đổi nguyên tắc")
        if ng.startswith("NTD-"):
            if ntd is None:
                chua_do.append(f"{ma}: sync/nguyen-tac-duyet.json vắng — chưa đối chiếu {ng}")
                continue
            m = next((x for x in (ntd.get("nguyen_tac") or []) if isinstance(x, dict) and x.get("ma") == ng), None)
            if m is None:
                loi.append(f"{ma}: không có {ng} trong nguyên tắc duyệt")
            elif _gon(str(m.get("nguyen_van_bac_si", ""))) != _gon(str(p.get("nguyen_van", ""))):
                loi.append(f"{ma}: nguyên văn LỆCH {ng} — chỉ bác sĩ được đổi nguyên tắc")
    # Công cụ của governor phải có đúng chủ trong sổ phân công.
    muc = ((phan_cong or {}).get("cong_cu") or {}).get(TEN_CONG_CU)
    if phan_cong is None:
        loi.append("không đọc được config/phan_cong_cong_cu.json")
    elif not isinstance(muc, dict) or muc.get("chu") != AGENT:
        loi.append(f"sổ phân công: {TEN_CONG_CU} phải có chủ {AGENT}")
    return {"loi": loi, "chua_do": chua_do,
            "dem": {"nguyen_tac": len(P), "yeu_cau": len(R), "chuc_nang": len(F)}}


def _la_ngay(x: Any) -> bool:
    try:
        dt.date.fromisoformat(str(x))
        return True
    except ValueError:
        return False


LENH_LUOT = "governor_nghien_cuu.py luot --ghi"
# Bác sĩ 23/12/2026: có vấn đề thì xác thực trước, khuyến nghị sau, rồi bác sĩ xác thực — thứ tự này không được đảo.
QUY_TRINH_KHI_CO_VAN_DE = ["xac_thuc", "khuyen_nghi", "bac_si_xac_thuc"]


def _kiem_khi_co_van_de(kcv: Dict[str, Any], lich: Optional[Dict[str, Any]], loi: List[str],
                        chua_do: List[str]) -> None:
    """R-31: lượt rà chạy theo DẤU HIỆU. Khai đủ lệnh, hạn, thứ tự ba bước, lời bác sĩ; tác vụ lịch đã bỏ không được
    quay lại sổ lịch nền; công cụ phóng ở repo gốc phải có, chạy đúng lệnh rà và không gọi vòng tự thi công."""
    if LENH_LUOT not in str(kcv.get("lenh") or ""):
        loi.append(f"nhip.khi_co_van_de.lenh phải chạy «{LENH_LUOT}»")
    tdn = kcv.get("toi_da_ngay")
    if not isinstance(tdn, int) or isinstance(tdn, bool) or not 1 <= tdn <= 14:
        loi.append("nhip.khi_co_van_de.toi_da_ngay phải là số nguyên 1–14")
    if kcv.get("quy_trinh") != QUY_TRINH_KHI_CO_VAN_DE:
        loi.append("nhip.khi_co_van_de.quy_trinh phải đúng thứ tự: " + " → ".join(QUY_TRINH_KHI_CO_VAN_DE))
    if not str((kcv.get("duyet") or {}).get("loi_bac_si") or "").strip():
        loi.append("nhip.khi_co_van_de thiếu lời duyệt nguyên văn của bác sĩ")
    ky_vong = (lich or {}).get("ky_vong")
    if ky_vong is None:
        chua_do.append("sổ lịch nền (sync/lich-nen-ky-vong.json) vắng ở repo gốc — chưa đối chiếu cách kích hoạt")
        return
    ds = (ky_vong.get("tac_vu") or []) if isinstance(ky_vong, dict) else []
    con = {str(t.get("id")) for t in ds if isinstance(t, dict)}
    for tv in kcv.get("tac_vu_lich_da_bo") or []:
        if tv in con:
            loi.append(f"tác vụ lịch «{tv}» đã bỏ mà sổ lịch nền còn khai")
    ma = (lich or {}).get("kich_hoat")
    if ma is None:
        loi.append(f"không có công cụ phóng {kcv.get('kich_hoat')} — có vấn đề mà không ai rà")
        return
    if '"governor_nghien_cuu.py"' not in ma or '"luot", "--ghi"' not in ma:
        loi.append(f"{kcv.get('kich_hoat')} không chạy «{LENH_LUOT}»")
    if '"tu-thi-cong"' in ma:
        loi.append(f"{kcv.get('kich_hoat')} tự gọi vòng tự thi công — phải chờ bác sĩ xác thực khuyến nghị")


def kiem_hien_chuong_tep(repo: Path = REPO, goc: Optional[Path] = None) -> Dict[str, Any]:
    """Đọc các tệp thật rồi gọi kiem_hien_chuong."""
    goc = goc or goc_ebm()
    tep_agent = repo / ".claude" / "agents" / f"{AGENT}.md"
    try:
        md = tep_agent.read_text(encoding="utf-8")
    except OSError:
        md = None
    hc = _doc_json(repo / "config" / "research_governor.json")
    kcv = ((hc.get("nhip") or {}).get("khi_co_van_de") or {}) if isinstance(hc, dict) else {}
    try:
        kich_hoat = _giai_duong(str(kcv.get("kich_hoat") or ""), repo, goc)[0].read_text(encoding="utf-8")
    except OSError:
        kich_hoat = None
    return kiem_hien_chuong(hc, repo=repo, goc=goc, agent_md=md,
                            phan_cong=_doc_json(repo / "config" / "phan_cong_cong_cu.json"),
                            so_khoa_nt=_doc_json(goc / "sync" / "khoa-nguyen-tac.json"),
                            ntd=_doc_json(goc / "sync" / "nguyen-tac-duyet.json"),
                            lich={"ky_vong": _doc_json(goc / "sync" / "lich-nen-ky-vong.json"), "kich_hoat": kich_hoat})


# ───────────────────────────────────────────────────────────────────────────── LƯỢT GIÁM SÁT
# 03/12/2026 — lượt chạy bằng `python3` hệ thống (thiếu `cryptography`) KHÔNG kiểm được chữ ký sổ cái
# ⇒ mọi số đo cổng của các công cụ con (cùng `sys.executable`) đều lệch: đo thật C1a bảng điểm 74,7
# thay vì 83,3, 2 «cổng chặn» giả, 28 ô ⚪ thay vì 17 — mà tổng vẫn ghi «chưa đo được 0», và `--ghi`
# đè lên lượt đúng đã lưu. Không đo nửa vời: thiếu thư viện ⇒ cả lượt là «không đo được» (mã 2), và
# `--ghi` giữ nguyên lượt đã lưu (nhật ký repo gốc: audit/nhat-ky/2026-12-03-governor-thieu-cryptography.md).
def co_cryptography() -> bool:
    """True khi trình thông dịch đang chạy nạp được phần Ed25519 của `cryptography` — cùng phép thử với
    `gate_contract.thu_vien_ed25519_san_co` (không import engine). Thiếu/hỏng thư viện (pyo3 `PanicException` là
    BaseException) đều = không kiểm được; luôn ném lại KeyboardInterrupt/SystemExit."""
    try:
        from cryptography.hazmat.primitives.asymmetric import ed25519  # noqa: F401
        from cryptography.hazmat.primitives.serialization import load_pem_public_key  # noqa: F401
        return True
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException:  # noqa: BLE001
        return False


def ly_do_thieu_cryptography() -> str:
    return (f"Python đang chạy ({sys.executable}) THIẾU thư viện cryptography — chữ ký sổ cái không kiểm được "
            "nên số đo cổng, khâu và bảng điểm của lượt này không tin được; chạy lại bằng ~/.ebm-venv/bin/python "
            "(Windows: ~/.ebm-venv/Scripts/python.exe)")


def _chay_that(lenh: List[str], giay: int) -> Tuple[int, str, str]:
    """Chạy một công cụ của repo này bằng chính trình thông dịch đang chạy (Mac lẫn Windows)."""
    try:
        r = subprocess.run([sys.executable, "-B", str(REPO / "tools" / lenh[0]), *lenh[1:]], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=giay)
    except subprocess.TimeoutExpired:
        return -9, "", f"quá {giay} giây"
    except (OSError, subprocess.SubprocessError) as exc:
        return -8, "", f"không chạy được: {exc}"
    return r.returncode, r.stdout or "", r.stderr or ""


def _goi(chay: ChayLenh, lenh: List[str], giay: int,
         vet: Optional[List[Dict[str, Any]]] = None) -> Tuple[int, str, str]:
    """Rào thẩm quyền: chỉ cho chạy lệnh đo nằm trong LENH_DUOC_GOI, không cờ ghi. `vet` ⇒ nối MỘT dòng truy vết
    (lệnh · mã thoát · SHA-256 stdout · giây) để mọi kết luận lần ngược được tới đúng đầu ra đã đọc."""
    con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
    if (lenh[0], con) not in LENH_DUOC_GOI or any(c in lenh for c in _CO_CAM):
        raise PermissionError(f"governor không được gọi: {' '.join(lenh)}")
    t0 = time.monotonic()
    rc, out, err = chay(lenh, giay)
    if vet is not None:
        vet.append({"lenh": "python3 tools/" + " ".join(lenh), "ma": rc,
                    "sha256_ra": hashlib.sha256((out or "").encode("utf-8")).hexdigest(),
                    "giay": round(time.monotonic() - t0, 2)})
    return rc, out, err


def _json_cuoi(van_ban: str) -> Optional[Any]:
    """Đọc JSON: cả đầu ra, hoặc dòng cuối cùng bắt đầu bằng [ hay { (công cụ có in dòng chữ trước JSON)."""
    try:
        return json.loads(van_ban)
    except ValueError:
        pass
    for dong in reversed(van_ban.splitlines()):
        if dong.strip().startswith(("[", "{")):
            try:
                return json.loads(dong)
            except ValueError:
                return None
    return None


def de_tai_that(repo: Path = REPO) -> Optional[frozenset]:
    """`REAL_STUDY_DENYLIST` của gate_contract (đọc bằng ast, không import engine); không đọc được ⇒ None."""
    try:
        cay = ast.parse((repo / "tools" / "gate_contract.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return None
    for nut in cay.body:
        dich = nut.targets if isinstance(nut, ast.Assign) else ([nut.target] if isinstance(nut, ast.AnnAssign) else [])
        if not any(isinstance(t, ast.Name) and t.id == "REAL_STUDY_DENYLIST" for t in dich):
            continue
        gt = nut.value
        if isinstance(gt, ast.Call) and getattr(gt.func, "id", "") == "frozenset" and len(gt.args) == 1:
            gt = gt.args[0]
        try:
            ds = ast.literal_eval(gt)
        except (ValueError, TypeError, SyntaxError):
            return None
        return frozenset(unicodedata.normalize("NFC", str(x)).casefold() for x in ds) or None
    return None


def _viec(nguon: str, mo_ta: str, lenh: str = "", **them: Any) -> Dict[str, Any]:
    d = {"nguon": nguon, "mo_ta": mo_ta, "lenh": lenh}
    d.update({k: v for k, v in them.items() if v is not None})
    return d


def _lenh_cho_nguoi(study: str, khau: str, x: Dict[str, Any], mac_dinh: str) -> str:
    """Lệnh gói ký cho một việc 👤 ở khâu cần hoàn thiện.

    04/12/2026: tiêu chí «xác nhận gắn dấu vân tay» (G0-HUMAN-07 · G1-HUMAN-08 · G3-HUMAN-06 · G4-HUMAN-08) về REVIEW
    sau khi nội dung được sửa (vd. qua CAPA) ⇒ trỏ thẳng tới gói ký `xac_nhan_lai_cong.py`. Trước đây lệnh chỉ là bảng
    trách nhiệm, người ký phải tự gõ tay chuỗi hex vào study_meta.json. Việc khác giữ lệnh mặc định."""
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import xac_nhan_lai_cong as XNL  # noqa: PLC0415 — chỉ thư viện chuẩn lúc nạp; bộ chấm cổng nạp lười

    if x.get("id") in XNL.TIEU_CHI_XAC_NHAN_LAI and XNL.CONG_HO_TRO.get(khau, ("", ""))[1] == x.get("id"):
        return XNL.lenh_xem(study, khau)
    return mac_dinh


def _so_cong(g: Any) -> Optional[int]:
    """«G4» ⇒ 4; không đúng dạng ⇒ None."""
    m = re.fullmatch(r"G(\d{1,2})", str(g or ""))
    return int(m.group(1)) if m else None


def _nguon_thieu_chua_toi_luot(x: Dict[str, Any], kq: Dict[str, Any]) -> List[str]:
    """Trục nhất quán «chưa đủ để so» (03/12/2026): các cổng chịu trách nhiệm (`cong_trach_nhiem` do NQ kèm trong JSON)
    còn THIẾU nguồn mà TẤT CẢ đều chưa tới lượt — thuộc «chưa được làm tiếp», hoặc chưa có tài liệu và nằm SAU khâu đang
    mở — ⇒ danh sách các cổng đó (việc hệ nhưng «chưa tới lượt», nguyên tắc tổng (a)). Có một cổng thiếu đã tới lượt (đã
    khoá, đang mở, hoặc có tài liệu mà không ở diện chưa làm tiếp) ⇒ [] — việc hệ làm ngay. Thiếu trường (NQ cũ)
    ⇒ []."""
    ky_vong = [g for g in x.get("cong_trach_nhiem") or [] if isinstance(g, str)]
    # Nguồn có GIÁ TRỊ mới tính là «có» — vài trục của NQ giữ cả nguồn rỗng (gia_tri None/"") trong danh sách.
    co = {str(n.get("cong")) for n in x.get("nguon") or []
          if isinstance(n, dict) and n.get("gia_tri") not in (None, "", [], {})}
    thieu = [g for g in ky_vong if g not in co]
    so_mo = _so_cong(kq.get("khau_can_hoan_thien") or kq.get("khau_dang_mo"))

    def _chua_toi(g: str) -> bool:
        if g in kq.get("da_khoa", []):
            return False
        if g in kq.get("chua_lam_tiep", []):
            return True
        so = _so_cong(g)
        return g not in kq.get("co_tai_lieu", []) and so is not None and so_mo is not None and so > so_mo

    return thieu if thieu and all(_chua_toi(g) for g in thieu) else []


def cong_tien_de_chua_khoa(tn: Dict[str, Any], kq: Dict[str, Any]) -> List[str]:
    """Cổng tiền đề CHƯA KHOÁ mà khâu cần hoàn thiện đang chờ (03/12/2026). Đọc `cho_cong_truoc[*].cong` của bảng trách
    nhiệm (`hoi_dong_cong.py trach-nhiem` — cùng nguồn `buoc_dang_mo` dùng để kết luận CHO_CONG_TRUOC); bỏ cổng đã khoá
    (dữ liệu mâu thuẫn ⇒ không hoãn việc người). Rỗng ⇒ khâu không chờ ai, việc của người là việc HIỆN HÀNH."""
    da = set(kq.get("da_khoa") or [])
    ra: List[str] = []
    for x in tn.get("cho_cong_truoc") or []:
        for g in (x.get("cong") or []) if isinstance(x, dict) else []:
            if isinstance(g, str) and _so_cong(g) is not None and g not in da and g not in ra:
                ra.append(g)
    return sorted(ra, key=lambda g: _so_cong(g) or 0)


def khau_mo_dang_cho(c: Dict[str, Any], khau_truoc: Optional[str]) -> Optional[str]:
    """Khâu đang MỞ theo CAPA (một dòng `cong` của buoc_dang_mo) mà máy KHÔNG còn việc làm ngay ⇒ câu nói rõ đang chờ
    gì; còn lại ⇒ None (việc hệ như cũ).

    • Khâu cần hoàn thiện: bảng trách nhiệm kết luận AGENT_XONG_CHO_NGUOI, đếm được đúng 0 việc hệ và có mục chờ người ⇒
      chờ người đó, rồi khoá phiên bản mới. Người đã xác nhận xong (DAT_TIEU_CHI) thì khoá lại là việc hệ ⇒ None.
    • Khâu còn đứng sau khâu cần hoàn thiện ⇒ chờ khâu trước khoá (NGUYÊN TẮC TỔNG (a)).
    Thiếu trường hay không đo được ⇒ None: thà ghi việc hệ còn hơn giấu việc."""
    if c.get("vi_tri") in _VI_TRI_CHUA_TOI:
        return f"chưa tới lượt: khoá lại sau khi {khau_truoc} khoá" if khau_truoc else None
    ht = c.get("hoan_thien")
    if c.get("vi_tri") != "KHAU_CAN_HOAN_THIEN" or not isinstance(ht, dict):
        return None
    so = ht.get("so_viec_he_lam_tiep")
    if ht.get("ket_luan") != "AGENT_XONG_CHO_NGUOI" or isinstance(so, bool) or so != 0 or not ht.get("muc_ky"):
        return None
    vai = "/".join(str(v) for v in ht.get("vai") or []) or "người có vai"
    return f"phần máy đã xong; chờ {vai} xác nhận {', '.join(str(m) for m in ht['muc_ky'])} rồi khoá phiên bản mới"


def cong_xem_chua_toi_luot(x: Dict[str, Any], kq: Dict[str, Any]) -> List[str]:
    """Trục «cần xem» của NQ mà MỌI cổng chịu trách nhiệm (`cong_trach_nhiem`) đều chưa tới lượt người xem (03/12/2026):
    chưa khoá và không phải khâu hiện hành — khâu đang mở, hoặc khâu cần hoàn thiện khi khâu đó không chờ cổng tiền đề.
    Ví dụ C1a: «SAP ↔ đặc tả phân tích G6» (G4, G6, G10) khi khâu đang mở là G2 — đặc tả G6 dựng từ SAP G4 CHƯA KÝ
    (thống kê viên còn có thể yêu cầu sửa SAP khi ký) ⇒ duyệt đặc tả lúc này là làm khâu sau trước khâu trước. Có một
    cổng đã khoá hoặc hiện hành ⇒ [] — người xem ngay. Thiếu `cong_trach_nhiem` (NQ cũ) hoặc không thấy khâu đang
    mở ⇒ [].

    27/12/2026: trục gộp nhiều khâu (ma trận mục tiêu G1–G10) kèm `cong_canh_bao` = khâu giữ TỪNG cảnh báo còn lại ⇒ xét
    theo khâu đó. BTM mở G1 mà cảnh báo thuộc G3, G6 vẫn mời người xem ngay vì trục có G1 trong danh sách chung."""
    ky_vong = [g for g in x.get("cong_canh_bao") or x.get("cong_trach_nhiem") or []
               if isinstance(g, str) and _so_cong(g) is not None]
    mo = kq.get("khau_dang_mo")
    if not ky_vong or not mo:
        return []
    hien_hanh = {mo}
    if kq.get("khau_can_hoan_thien") and not kq.get("khau_ht_cho_cong_truoc"):
        hien_hanh.add(kq["khau_can_hoan_thien"])
    da = set(kq.get("da_khoa") or [])
    if any(g in da or g in hien_hanh for g in ky_vong):
        return []
    so_mo = _so_cong(mo) or 0
    return ky_vong if all((_so_cong(g) or 0) > so_mo for g in ky_vong) else []


def do_mot_de_tai(st: str, chay: ChayLenh, cong_chan: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Đo một đề tài bằng các công cụ sẵn có; phân loại mọi phát hiện vào đúng nhóm. Không ghi gì."""
    kq: Dict[str, Any] = {"study": st, "khau_dang_mo": None, "khau_can_hoan_thien": None, "da_khoa": [],
                          "co_tai_lieu": [],
                          "chua_lam_tiep": [], "khoa_ngoai_thu_tu": [], "khau_ht_cho_cong_truoc": [], "vi_tri": {},
                          "vo_khoa": [], "viec_he": [],
                          "cho_toi_luot": [], "cho_nguoi": [], "goi_ky": [], "cong_chan_bao": [], "khong_do": [],
                          "khau_mo_capa": {}, "vet": []}
    vet = kq["vet"]
    # ① Khâu đang mở / cần hoàn thiện / đã khoá / gói ký.
    rc, out, err = _goi(chay, ["buoc_dang_mo.py", "--study", st, "--json"], 240, vet)
    # Hợp đồng mã thoát của buoc_dang_mo: 0 khoá hết · 1 có khâu đang mở · 2 CÓ CHỖ KHÔNG ĐO ĐƯỢC trên đường quyết định
    # (JSON vẫn đủ ⇒ vẫn đọc khâu, đồng thời ghi ⚪) · 3 hỏng. Mã phải khớp `ma_thoat` trong JSON; lệch ⇒ ⚪
    # (02/12/2026: trước đây chỉ nhận 0/1 nên mã 2 làm mất cả thông tin khâu).
    bdm = _json_cuoi(out) if rc in (0, 1, 2) else None
    if not isinstance(bdm, dict) or bdm.get("ma_thoat") != rc:
        kq["khong_do"].append(_viec("buoc_dang_mo", f"không đo được khâu đang mở (mã {rc}) {err.strip()[:120]}"))
    else:
        if rc == 2:
            kq["khong_do"].append(_viec("buoc_dang_mo", "có chỗ không đo được trên đường quyết định (mã 2) — «không "
                                        "đo được» không phải «đã khoá»", f"python3 tools/buoc_dang_mo.py --study {st}"))
        kq["khau_dang_mo"] = bdm.get("khau_dang_mo")
        kq["khau_can_hoan_thien"] = bdm.get("khau_can_hoan_thien")
        kq["da_khoa"] = [c.get("gate") for c in bdm.get("cong") or [] if c.get("da_khoa") is True]
        kq["co_tai_lieu"] = [c.get("gate") for c in bdm.get("cong") or [] if c.get("co_tai_lieu") is True]
        kq["chua_lam_tiep"] = list(bdm.get("chua_lam_tiep") or [])
        kq["khoa_ngoai_thu_tu"] = list(bdm.get("khoa_ngoai_thu_tu") or [])
        kq["vi_tri"] = {str(c.get("gate")): str(c.get("vi_tri")) for c in bdm.get("cong") or []
                        if isinstance(c, dict) and c.get("gate") and c.get("vi_tri")}
        kq["khau_mo_capa"] = {str(c["gate"]): {"capa": str(c["mo_boi_capa"]),
                                               "cho": khau_mo_dang_cho(c, kq["khau_can_hoan_thien"])}
                              for c in bdm.get("cong") or []
                              if isinstance(c, dict) and c.get("gate") and c.get("mo_boi_capa")}
        kq["goi_ky"] = [{"thu_tu": x.get("thu_tu"), "gate": x.get("gate"), "vai": x.get("vai"),
                         "status": x.get("status")} for x in bdm.get("danh_sach_khoa") or []]
        if rc == 1 and kq["khau_dang_mo"] is None:
            kq["khong_do"].append(_viec("buoc_dang_mo", "mã 1 mà không nêu khâu đang mở"))
    # ② Trách nhiệm ở khâu cần hoàn thiện: agent còn việc ⇒ việc hệ; chờ người ⇒ việc người (kèm vai).
    khau = kq["khau_can_hoan_thien"]
    if khau:
        rc, out, err = _goi(chay, ["hoi_dong_cong.py", "trach-nhiem", "--study", st, "--gate", khau, "--json"], 240,
                            vet)
        tn = _json_cuoi(out) if rc in (0, 1) else None  # 0 phần agent xong · 1 còn việc · 2 không đo được
        if not isinstance(tn, dict):
            kq["khong_do"].append(_viec("hoi_dong_cong", f"không đo được trách nhiệm {khau} (mã {rc})"))
        else:
            lenh = f"python3 tools/hoi_dong_cong.py trach-nhiem --study {st} --gate {khau}"
            for x in tn.get("agent_con_viec") or []:
                mo_ta = f"{khau} {x.get('id', '?')}: {x.get('viec') or x.get('label')}"
                kq["viec_he"].append(_viec("hoi_dong_cong", mo_ta,
                                           lenh, agent=x.get("agent_chuan_bi") or x.get("agent")))
            tien_de = cong_tien_de_chua_khoa(tn, kq)
            kq["khau_ht_cho_cong_truoc"] = tien_de
            for x in tn.get("cho_nguoi") or []:
                mo_ta = f"{khau} {x.get('id', '?')}: {x.get('label')}"
                if tien_de:
                    # 03/12/2026 — NGUYÊN TẮC TỔNG (a): khâu này còn CHỜ CỔNG TIỀN ĐỀ chưa khoá (vd. C1a G5 chờ G2 IRB +
                    # G4 SAP) ⇒ việc của người ở khâu này CHƯA TỚI LƯỢT. Trình người quản trị dữ liệu xác nhận vận
                    # hành/SDV/sai số nhập liệu khi chưa có phê duyệt đạo đức là trình việc của khâu SAU trước khâu
                    # trước — trước đây governor ghi 👤 «chờ người [DATA_MANAGER]» còn hòm việc đổi thành 🤖.
                    kq["cho_toi_luot"].append(_viec(
                        "hoi_dong_cong", f"{mo_ta} [{x.get('vai') or '?'}] — chưa tới lượt: {khau} chờ "
                        f"{', '.join(tien_de)} khoá trước (gói ký theo thứ tự); trình người sau khi các cổng đó khoá",
                        lenh, vai=x.get("vai")))
                else:
                    kq["cho_nguoi"].append(_viec("hoi_dong_cong", mo_ta, _lenh_cho_nguoi(st, khau, x, lenh),
                                                 vai=x.get("vai")))
            for x in tn.get("chua_phan_cong") or []:
                kq["viec_he"].append(_viec("hoi_dong_cong", f"{khau}: tiêu chí chưa gán trách nhiệm {x}", lenh))
            # Việc của khâu này nhưng đang chờ cổng tiền đề (điều phối cổng TRƯỚC chịu trách nhiệm) ⇒ ⏳ chờ tới lượt,
            # không phải «hệ làm tiếp» (03/12/2026 — NGUYÊN TẮC TỔNG (a)).
            for x in tn.get("cho_cong_truoc") or []:
                kq["cho_toi_luot"].append(_viec("hoi_dong_cong", f"{khau} chờ cổng tiền đề {x.get('id', '?')}: "
                                                f"{x.get('viec') or x.get('label')}", lenh))
    # ③ Sổ khoá: khâu đã khoá bị đổi ngoài CAPA ⇒ VỠ KHOÁ; chưa khởi tạo mà đã có khâu khoá ⇒ việc hệ.
    rc, out, err = _goi(chay, ["so_khoa.py", "kiem", "--study", st], 60, vet)
    if rc == 1:
        dong = [d.strip() for d in out.splitlines() if d.strip().startswith("🔴")] or [out.strip()[:200]]
        for d in dong:
            kq["vo_khoa"].append(_viec("so_khoa", d.lstrip("🔴 ").strip(),
                                       f"python3 tools/so_khoa.py kiem --study {st}"))
    elif rc == 0 and "chưa có sổ khoá" in out:
        if kq["da_khoa"]:
            kq["viec_he"].append(_viec("so_khoa", f"chưa khởi tạo sổ khoá dù đã khoá {', '.join(kq['da_khoa'])}",
                                       f"python3 tools/so_khoa.py chup --study {st} --ghi"))
    elif rc == 0:
        for d in out.splitlines():
            # Dòng tổng «🟡 sổ khoá <mã>: nguyên vẹn N cổng» chỉ là nhãn — việc là các dòng 🟡 thụt lề bên dưới
            # (03/12/2026: governor từng ghi «việc hệ: sổ khoá … nguyên vẹn 2 cổng»).
            if d.strip().startswith("🟡") and not d.strip().startswith("🟡 sổ khoá "):
                mo_ta = d.strip().lstrip("🟡 ").strip()
                m = _DONG_KHAU_MO.match(mo_ta)
                cho = (kq["khau_mo_capa"].get(m.group(1)) or {}).get("cho") if m else None
                if cho:  # máy không còn việc làm ngay ở khâu này ⇒ nói đang chờ gì, không chép «sửa tại nguồn»
                    mo_ta = f"{mo_ta.split(' — sửa tại nguồn')[0]} — {cho}"
                kq["cho_toi_luot" if cho else "viec_he"].append(
                    _viec("so_khoa", mo_ta, f"python3 tools/so_khoa.py kiem --study {st}"))
    else:
        kq["khong_do"].append(_viec("so_khoa", f"không đo được sổ khoá (mã {rc}) {err.strip()[:120]}"))
    # ④ CAPA đang mở = vấn đề chưa đóng ⇒ việc hệ (đóng cần đủ vòng đời; xác nhận PI là của PI). 27/12/2026: phiếu ĐANG
    # KHẮC PHỤC mà mọi khâu nó mở đều chờ người/chưa tới lượt (③) ⇒ ⏳: đóng phiếu là bước sau khi các khâu đó khoá lại.
    # Phiếu còn ở MO/DA_PHAN_TICH (chưa phân tích, chưa chuyển bước) hay chờ đánh giá hiệu lực vẫn là việc hệ.
    rc, out, err = _goi(chay, ["capa.py", "ds", "--study", st, "--mo"], 60, vet)
    if rc == 0:
        for d in out.splitlines():
            if d.strip():
                ma, tt = (*d.split()[:2], "")[:2]
                khau_mo = {g: x["cho"] for g, x in kq["khau_mo_capa"].items() if x["capa"] == ma}
                cho = tt == "DANG_KHAC_PHUC" and khau_mo and all(khau_mo.values())
                kq["cho_toi_luot" if cho else "viec_he"].append(_viec(
                    "capa", f"CAPA đang mở: {d.strip()[:160]}"
                    + (f" — chưa tới lượt đóng: chờ {', '.join(khau_mo)} khoá lại" if cho else ""),
                    f"python3 tools/capa.py xem {ma} --study {st}"))
    else:
        kq["khong_do"].append(_viec("capa", f"không đọc được CAPA (mã {rc}) {err.strip()[:120]}"))
    # ⑤ Nhất quán xuyên cổng: lệch cứng ⇒ vỡ chuỗi; lệch mềm/chưa đủ ⇒ việc hệ; cần xem ⇒ người xem.
    # 05/12/2026: truyền vị trí khâu ① đã đo để NQ gắn `cho_khau_mo` mà không chạy lại buoc_dang_mo (① hỏng ⇒ vi_tri
    # rỗng ⇒ NQ không hoãn trục nào — báo thừa, không giấu lệch).
    km = json.dumps({"vi_tri": kq["vi_tri"], "khau_dang_mo": kq["khau_dang_mo"],
                     "khau_can_hoan_thien": kq["khau_can_hoan_thien"]}, ensure_ascii=False)
    rc, out, err = _goi(chay, ["nhat_quan_xuyen_cong.py", "--study", st, "--json", "--khau-mo-json", km], 120, vet)
    # Hợp đồng mã thoát của nhat_quan_xuyen_cong: 0 PASS · 1 REVIEW (lệch mềm/chưa đủ) · 2 BLOCK = có LỆCH CỨNG (JSON
    # vẫn đủ — là KẾT QUẢ ĐO, không phải «không đo được») · 3 hỏng. Mã phải khớp `trang_thai_g10` trong JSON; lệch ⇒ ⚪.
    # 02/12/2026: trước đây chỉ nhận 0/1 ⇒ lệch cứng thật của đề tài bị báo thành ⚪ «không đo được».
    nq = _json_cuoi(out) if rc in (0, 1, 2) else None
    ma_dung = {"PASS": 0, "REVIEW": 1, "BLOCK": 2}.get(nq.get("trang_thai_g10")) if isinstance(nq, dict) else None
    if not isinstance(nq, dict) or not isinstance(nq.get("thong_so"), list) or ma_dung != rc:
        kq["khong_do"].append(_viec("nhat_quan_xuyen_cong", f"không đo được nhất quán (mã {rc}) {err.strip()[:120]}"))
    else:
        lenh = f"python3 tools/nhat_quan_xuyen_cong.py --study {st}"
        sap_do_o_6 = "G4" in kq.get("co_tai_lieu", []) or "G4" in kq["da_khoa"]
        for x in nq["thong_so"]:
            muc, ten = x.get("muc"), f"{x.get('ten') or x.get('ma')}: {x.get('ghi_chu') or ''}".strip()
            if x.get("ma") == "hop_dong_sap":
                # R-14 nguyên văn: «hợp đồng SAP lệch SAP ⇒ việc hệ» (vỡ khoá chỉ khi G4 đã khoá — đo trực tiếp ở ⑥).
                # ⑥ chạy ⇒ không ghi trùng; ⑥ không chạy (chưa có tài liệu G4) ⇒ ghi là việc hệ / cần xem.
                if sap_do_o_6:
                    continue
                if muc in ("lech_cung", "lech_mem", "chua_du"):
                    kq["viec_he"].append(_viec("nhat_quan_xuyen_cong", f"{muc}: {ten}", lenh))
                elif muc == "can_xem":
                    kq["cho_nguoi"].append(_viec("nhat_quan_xuyen_cong", f"cần xem: {ten}", lenh))
                continue
            cho_km = x.get("cho_khau_mo") if isinstance(x.get("cho_khau_mo"), dict) else None
            if cho_km and muc in ("lech_cung", "lech_mem", "can_xem"):
                # 05/12/2026 — NGUYÊN TẮC TỔNG (a): MỌI cổng nguồn của trục đều chưa tới lượt (sau khâu đang mở, chưa
                # khoá) ⇒ không phải «vỡ khoá» (không khâu nào đã khoá bị đụng) và chưa phải việc làm ngay: sửa khi khâu
                # mở khoá và các khâu đó được sinh lại. Trước đây lệch cứng loại này rơi thẳng vào vo_khoa.
                kq["cho_toi_luot"].append(_viec(
                    "nhat_quan_xuyen_cong",
                    f"{muc}: {ten} — chưa tới lượt: nguồn ở {', '.join(cho_km.get('cong') or [])}"
                    f" (chưa khoá, sau khâu mở {cho_km.get('khau')}); sửa khi {cho_km.get('khau')} khoá và các khâu đó "
                    "được sinh lại", lenh))
                continue
            if muc == "lech_cung":
                kq["vo_khoa"].append(_viec("nhat_quan_xuyen_cong", f"LỆCH CỨNG {ten}", lenh))
            elif muc == "lech_mem" and x.get("vai_giai_quyet"):
                # 03/12/2026: NQ khai lối ra DUY NHẤT là lời của người (kết cục chính lệch: chủ nhiệm xác nhận «cùng
                # kết cục» hoặc khai sửa đổi đề cương) ⇒ 👤 đúng vai. Trước đây rơi vào «việc hệ» ⇒ hòm việc ghi «🤖
                # hệ còn 1 việc» mà máy không có đường nào làm — việc nằm mãi dưới tên máy, không tới tay người.
                kq["cho_nguoi"].append(_viec("nhat_quan_xuyen_cong", f"{muc}: {ten}", lenh,
                                             vai=str(x["vai_giai_quyet"])))
            elif muc in ("lech_mem", "chua_du"):
                mo_ta = f"{muc}: {ten}"
                cho = _nguon_thieu_chua_toi_luot(x, kq) if muc == "chua_du" else []
                if cho:
                    mo = kq.get("khau_can_hoan_thien") or kq.get("khau_dang_mo") or "khâu đang mở"
                    mo_ta += (f" — chưa tới lượt: nguồn còn thiếu ở {', '.join(cho)} (khâu chưa được làm "
                              f"tiếp/chưa tới); so được khi các khâu đó được làm sau khi {mo} khoá")
                kq["cho_toi_luot" if cho else "viec_he"].append(_viec("nhat_quan_xuyen_cong", mo_ta, lenh))
            elif muc == "can_xem":
                cho = cong_xem_chua_toi_luot(x, kq)
                if cho:
                    # 03/12/2026 — NGUYÊN TẮC TỔNG (a): người xem khi các khâu chịu trách nhiệm tới lượt, theo thứ tự.
                    kq["cho_toi_luot"].append(_viec(
                        "nhat_quan_xuyen_cong", f"cần xem: {ten} — chưa tới lượt: thuộc {', '.join(cho)} (chưa khoá, "
                        f"sau khâu đang mở {kq['khau_dang_mo']}); trình người khi các khâu đó tới lượt, sau khi "
                        f"{kq['khau_dang_mo']} khoá", lenh))
                else:
                    kq["cho_nguoi"].append(_viec("nhat_quan_xuyen_cong", f"cần xem: {ten}", lenh))
    # ⑥ Hợp đồng SAP ↔ SAP hiện tại — chỉ khi đề tài đã có tài liệu G4 (trước G4 chưa có SAP để đối chiếu).
    if "G4" in kq.get("co_tai_lieu", []) or "G4" in kq["da_khoa"]:
        rc, out, err = _goi(chay, ["hop_dong_sap.py", "kiem", "--study", st, "--json"], 60, vet)
        hd = _json_cuoi(out)
        if not isinstance(hd, dict):
            kq["khong_do"].append(_viec("hop_dong_sap", f"không đo được hợp đồng SAP (mã {rc})"))
        elif not hd.get("hop_le"):
            mo_ta = ("; ".join(str(x) for x in hd.get("loi") or []) or "hợp đồng SAP không hợp lệ")[:300]
            nhom = "vo_khoa" if "G4" in kq["da_khoa"] else "viec_he"
            if nhom == "viec_he" and "G4" in kq["chua_lam_tiep"]:
                # Nguyên tắc tổng (a) «sửa đúng khâu rồi khoá»: G4 thuộc diện CHƯA ĐƯỢC LÀM TIẾP (khâu trước còn mở) ⇒
                # lập lại hợp đồng SAP lúc này là sửa khâu SAU — vẫn là việc hệ (R-14) nhưng CHƯA TỚI LƯỢT; làm khi khâu
                # đang mở đã khoá và G4 được sinh lại (03/12/2026: BTM đang mở G2 mà governor ghi «hệ làm tiếp: chạy lại
                # hop_dong_sap.py ghi»).
                mo = kq.get("khau_can_hoan_thien") or kq.get("khau_dang_mo") or "khâu đang mở"
                mo_ta = (f"{mo_ta} — chưa tới lượt: G4 chưa được làm tiếp; lập lại hợp đồng SAP sau khi {mo} khoá và "
                         "G4 được sinh lại (không sửa khâu sau trước)")
                nhom = "cho_toi_luot"
            kq[nhom].append(_viec("hop_dong_sap", mo_ta, f"python3 tools/hop_dong_sap.py kiem --study {st}"))
    # ⑦ Cổng đang chặn (đo một lần cho mọi đề tài): đã khoá mà bị chặn ⇒ vỡ khoá; lý do thuộc hệ ⇒ việc hệ; còn lại
    # ⇒ THÔNG BÁO cho bác sĩ (mở/cho qua cổng là quyền bác sĩ — P-08).
    if cong_chan is None:
        kq["khong_do"].append(_viec("nguyen_tac_cong", "không đo được cổng đang chặn"))
    for x in cong_chan or []:
        if x.get("study") != st:
            continue
        g, ly = x.get("gate", "?"), [str(v) for v in x.get("ly_do_chan") or []]
        lenh = f"python3 tools/nguyen_tac_cong.py trinh-ky --study {st} --cong {g}"
        mo_ta = f"cổng {g} đang chặn: {ly[0][:160] if ly else 'không rõ lý do'}" + (f" (+{len(ly) - 1})" if len(ly) > 1
                                                                                    else "")
        if x.get("da_khoa"):
            kq["vo_khoa"].append(_viec("nguyen_tac_cong", f"ĐÃ KHOÁ mà nay bị chặn — {mo_ta}", lenh))
        elif ly and all(_LY_DO_VIEC_HE.search(v.strip()) for v in ly):
            if not any(v.startswith("cổng tiền đề chưa đạt:") for v in ly):
                kq["viec_he"].append(_viec("nguyen_tac_cong", mo_ta, lenh))
        else:
            kq["cong_chan_bao"].append(_viec("nguyen_tac_cong", mo_ta, lenh))
    # ⑧ BA TRỤC cho từng gói ký (bác sĩ 01/12/2026): chỉ trình gói đủ khoa học · đạo đức & nguyên tắc · chất lượng.
    da_bao = {x.get("gate") for x in cong_chan or [] if x.get("study") == st}
    for g in kq["goi_ky"]:
        gate = str(g.get("gate") or "")
        rc, out, err = _goi(chay, ["nguyen_tac_cong.py", "ba-truc", "--study", st, "--cong", gate, "--json"], 300, vet)
        bt = _json_cuoi(out) if rc in (0, 2, 3) else None
        lenh = f"python3 tools/nguyen_tac_cong.py ba-truc --study {st} --cong {gate}"
        if not isinstance(bt, dict) or not isinstance(bt.get("theo_truc"), dict) or bool(bt.get("cho_ky")) != (rc == 0):
            g["ba_truc"] = {"ket": "KHONG_DO"}
            kq["khong_do"].append(_viec("nguyen_tac_cong", f"không kiểm được ba trục gói ký {gate} (mã {rc})", lenh))
            continue
        theo = {t: [str(v) for v in bt["theo_truc"].get(t) or []] for t in ("khoa_hoc", "nguyen_tac", "chat_luong")}
        g["ba_truc"] = {"ket": "DAT" if rc == 0 else "CHUA_DAT", "trang_thai": bt.get("trang_thai"),
                        "bam_ly_do": bt.get("bam_ly_do"), "dem": {t: len(v) for t, v in theo.items()}}
        if rc != 0 and gate not in da_bao:
            ly = [f"[{t}] {v}" for t, ds in theo.items() for v in ds]
            kq["viec_he"].append(_viec("nguyen_tac_cong", f"gói ký {gate} CHƯA đủ ba trục — hoàn thiện trước khi "
                                       "trình: " + "; ".join(ly)[:300], lenh))
        _do_chuan_goi_ky(kq, st, g, chay, vet)
    _do_diem(kq, st, chay, da_bao)
    _do_du_lieu(kq, st, chay)
    _do_tac_dong(kq, st, chay)
    _do_ma_tran(kq, st, chay)
    _do_kiem_toan_khoa(kq, st, chay, vet)
    _do_hieu_luc_khoa(kq, st, chay, vet)
    _do_rut_bai_sau_phat_hanh(kq, st, chay, vet)
    kq["ket_luan"] = ket_luan(kq)
    kq["ly_do_ket_luan"] = giai_thich(kq)
    return kq


def _do_chuan_goi_ky(kq: Dict[str, Any], st: str, g: Dict[str, Any], chay: ChayLenh, vet: Any) -> None:
    """⑧b CHUẨN KHOÁ của gói ký TRƯỚC khi trình (03/12/2026 — bước 2; NTD-00 «hệ quyết trước và hoàn thiện cả bốn trụ
    trước khi trình»): chữ ký chỉ chuyển trạng thái thành khoá khi chuẩn khoá DAT, nên trình một gói còn 🔴/⚪ là bắt
    người ký một khâu sẽ bị từ chối khoá. Chưa DAT ⇒ việc hệ; gói không đi hòm việc (`chuan_khoa.ket` ≠ DAT)."""
    gate = str(g.get("gate") or "")
    lenh = f"python3 tools/chuan_khoa.py kiem --study {st} --cong {gate} --truoc-ky"
    rc, out, err = _goi(chay, ["chuan_khoa.py", "kiem", "--study", st, "--cong", gate, "--truoc-ky", "--json"], 300,
                        vet)
    ck = _json_cuoi(out) if rc in (0, 1, 2) else None
    ma_dung = {"DAT": 0, "CHUA_DAT": 1, "CHUA_DO": 2}.get(ck.get("ket")) if isinstance(ck, dict) else None
    if ma_dung is None or ma_dung != rc:
        g["chuan_khoa"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("chuan_khoa", f"không kiểm được chuẩn khoá gói ký {gate} (mã {rc}) "
                                    f"{err.strip()[:120]}", lenh))
        return
    g["chuan_khoa"] = {"ket": ck["ket"], "bam": ck.get("bam"), "do": len(ck.get("do") or []),
                       "chua_do": len(ck.get("chua_do") or [])}
    if ck["ket"] != "DAT":
        ly = [f"🔴 {v}" for v in ck.get("do") or []] + [f"⚪ {v}" for v in ck.get("chua_do") or []]
        kq["viec_he"].append(_viec("chuan_khoa", f"gói ký {gate} CHƯA đạt chuẩn khoá ({ck['ket']}) — hoàn thiện trước "
                                   "khi trình: " + "; ".join(ly)[:300], lenh))


# ⑭ KIỂM TOÁN CHUẨN KHOÁ mọi khoá hiện có (03/12/2026 — bước 1+2 bác sĩ duyệt): nhãn của `chuan_khoa.py kiem-toan` →
# nhóm governor. Khoá hiện có KHÔNG đạt ⇒ vỡ khoá (mở lại là quyền bác sĩ — P-13: chỉ thay bằng phiên bản mới qua CAPA);
# còn ⚪ / chưa vào sổ ⇒ việc hệ; đang mở có kiểm soát / bị từ chối khoá đã có dòng ở ③ (sổ khoá) và ④ (CAPA).
# 08/12/2026: khoá chỉ hỏng vì CAPA CHƯA ĐÓNG có liệt kê khâu (`chuan_khoa.LOAI_THEO_CAPA`) KHÔNG phải vỡ khoá — CAPA đã
# quản đúng việc đó (dòng ở ④); «phải mở lại theo CAPA» là việc hệ (`so_khoa.py mo` theo CAPA), hai loại «chờ» (khâu
# trước khoá lại / đóng CAPA) không sinh dòng mới. CAPA đã đóng mà khâu vẫn hỏng ⇒ chuan_khoa trả lại KHOA_KHONG_DAT.
_KIEM_TOAN_NHOM = {"KHOA_KHONG_DAT": "vo_khoa", "KHOA_CON_CHUA_DO": "viec_he", "KHOA_SONG_CHUA_VAO_SO": "viec_he",
                   "PHAI_MO_LAI_THEO_CAPA": "viec_he"}
_NHAN_VIEC_HE_KIEM_TOAN = {
    "KHOA_CON_CHUA_DO": "khoá hiện có còn phần chưa đo — hệ đo cho được",
    "KHOA_SONG_CHUA_VAO_SO": "chấm sống đang khoá nhưng chưa vào sổ khoá — `so_khoa.py chup --ghi` (chuẩn khoá quyết "
                             "định)",
    "PHAI_MO_LAI_THEO_CAPA": "CAPA đang mở khai khâu này PHẢI MỞ LẠI mà chưa mở — `so_khoa.py mo` theo CAPA đó, sửa "
                             "tại nguồn rồi khoá phiên bản mới (không mở CAPA mới)",
}


def _do_kiem_toan_khoa(kq: Dict[str, Any], st: str, chay: ChayLenh, vet: Any) -> None:
    lenh = f"python3 tools/chuan_khoa.py kiem-toan --study {st}"
    rc, out, err = _goi(chay, ["chuan_khoa.py", "kiem-toan", "--study", st, "--json"], 600, vet)
    kt = _json_cuoi(out) if rc in (0, 1, 2) else None
    if not isinstance(kt, dict) or not isinstance(kt.get("khau"), list):
        kq["khong_do"].append(_viec("chuan_khoa", f"không kiểm toán được chuẩn khoá (mã {rc}) {err.strip()[:120]}",
                                    lenh))
        return
    kq["kiem_toan_khoa"] = {"ket_luan": kt.get("ket_luan"), "dem": kt.get("dem")}
    for x in kt.get("loi") or []:
        kq["khong_do"].append(_viec("chuan_khoa", f"kiểm toán khoá: {str(x)[:200]}", lenh))
    for x in kt["khau"]:
        nhom = _KIEM_TOAN_NHOM.get(str(x.get("loai")))
        if not nhom:
            continue
        ly = [f"🔴 {v}" for v in x.get("do") or []] + [f"⚪ {v}" for v in x.get("chua_do") or []]
        nhan = ("khoá hiện có KHÔNG đạt chuẩn khoá — mở CAPA, thay bằng phiên bản mới (P-13)" if nhom == "vo_khoa"
                else _NHAN_VIEC_HE_KIEM_TOAN[str(x.get("loai"))])
        kq[nhom].append(_viec("chuan_khoa", f"{x.get('gate')}: {nhan}" + (": " + "; ".join(ly) if ly else "")[:300],
                              lenh))


# ⑮ HIỆU LỰC BIỆN PHÁP KHOÁ (03/12/2026 — bước 4 bác sĩ duyệt). Nguyên văn: «mỗi lần mở khoá phải ghi rõ nguyên nhân là
# quyết định mới của bác sĩ hay lỗi hệ thống. Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ
# tiêu: không còn lần mở khoá nào do lỗi hệ thống.» `so_khoa.py hieu-luc` đọc vết kiểm toán của MỌI đề tài thật (tái
# diễn có thể ở đề tài khác), kết luận cho đề tài đang đo:
#  • sau mốc biện pháp: mở khoá do lỗi hệ thống (kèm «TÁI DIỄN» nếu cùng cơ chế LH-xx đã gặp ở CAPA khác) hoặc mở khoá
#    không ghi nguyên nhân ⇒ 🔴 nhóm vo_khoa, nguồn `so_khoa_hieu_luc` (hòm việc ghi «biện pháp khoá chưa hiệu lực»,
#    không phải «mở lại khâu»: việc phải làm là sửa BIỆN PHÁP của cơ chế đó, không phải mở thêm khoá);
#  • lần mở trước mốc chưa phân loại ⇒ việc hệ (phân loại hồi cứu một lần, theo nguyên nhân gốc của CAPA);
#  • vết hỏng / giờ không đọc được / mã thoát lệch kết luận ⇒ ⚪ — không bao giờ in như đạt.
_MA_HIEU_LUC = {"DAT": 0, "KHONG_DAT": 1, "KHONG_DO": 2}


def _do_hieu_luc_khoa(kq: Dict[str, Any], st: str, chay: ChayLenh, vet: Any) -> None:
    lenh = f"python3 tools/so_khoa.py hieu-luc --study {st}"
    rc, out, err = _goi(chay, ["so_khoa.py", "hieu-luc", "--study", st, "--json"], 120, vet)
    hl = _json_cuoi(out) if rc in (0, 1, 2) else None
    if (not isinstance(hl, dict) or _MA_HIEU_LUC.get(hl.get("ket")) != rc
            or not all(isinstance(hl.get(k), list) for k in ("do", "viec_he", "loi"))):
        kq["hieu_luc_khoa"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("so_khoa_hieu_luc", f"không đo được hiệu lực biện pháp khoá (mã {rc}) "
                                    f"{err.strip()[:120]}", lenh))
        return
    kq["hieu_luc_khoa"] = {"ket": hl["ket"], "moc": hl.get("moc"), "truoc_moc": hl.get("truoc_moc"),
                           "sau_moc": hl.get("sau_moc"), "lap_lai_cung_loai": hl.get("lap_lai_cung_loai") or {},
                           "chi_tieu_goc": hl.get("chi_tieu_goc")}
    for x in hl["do"]:
        kq["vo_khoa"].append(_viec("so_khoa_hieu_luc", f"BIỆN PHÁP KHOÁ CHƯA HIỆU LỰC — {str(x)[:300]}", lenh))
    for x in hl["viec_he"]:
        kq["viec_he"].append(_viec("so_khoa_hieu_luc", str(x)[:300], lenh))
    for x in hl["loi"]:
        kq["khong_do"].append(_viec("so_khoa_hieu_luc", f"hiệu lực biện pháp khoá: {str(x)[:200]}", lenh))


# Mã thoát của rut_bai_sau_phat_hanh.py theo kết quả — lệch ⇒ không đo được (công cụ in một đằng, mã một nẻo).
_MA_RUT_BAI = {"CON_HAN": 0, "KHONG_AP_DUNG": 0, "QUA_HAN": 1, "CO_BAI_RUT": 1, "KHONG_DO": 2}


def _do_rut_bai_sau_phat_hanh(kq: Dict[str, Any], st: str, chay: ChayLenh, vet: Any) -> None:
    """⑯ RÚT BÀI SAU PHÁT HÀNH (13/12/2026): G10 đã khoá ⇒ đọc lại biên nhận rút bài A12 mỗi lượt. Trước phát hành do
    G10-AUTO-05 lo; sau phát hành không lượt định kỳ nào nhìn vào — bài bị rút sau khi phát hành nằm im mãi.
    Quá hạn / PMID chưa kiểm được ⇒ việc hệ (máy chạy lại kiểm rút bài, nguồn miễn phí); có PMID bị rút hoặc bày tỏ quan
    ngại ⇒ việc người (vai PI: đính chính/thông báo — máy không sửa gói đã khoá); không đo được ⇒ ⚪, không bao giờ
    xanh.
    G10 chưa khoá ⇒ không gọi."""
    if "G10" not in (kq.get("da_khoa") or []):
        return
    lenh = f"python3 tools/rut_bai_sau_phat_hanh.py --study {st}"
    rc, out, err = _goi(chay, ["rut_bai_sau_phat_hanh.py", "--study", st, "--g10-da-khoa", "--json"], 60, vet)
    rb = _json_cuoi(out) if rc in (0, 1, 2) else None
    if not isinstance(rb, dict) or _MA_RUT_BAI.get(rb.get("ket")) != rc:
        kq["rut_bai_sau_phat_hanh"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("rut_bai_sau_phat_hanh", f"không đo được rút bài sau phát hành (mã {rc}) "
                                    f"{err.strip()[:120]}", lenh))
        return
    ket = rb["ket"]
    kq["rut_bai_sau_phat_hanh"] = {"ket": ket, "moc_kiem": rb.get("moc_kiem"), "tuoi_ngay": rb.get("tuoi_ngay"),
                                   "han_ngay": rb.get("han_ngay"), "bai_rut": rb.get("bai_rut") or [],
                                   "chua_kiem_duoc": rb.get("chua_kiem_duoc") or []}
    ly_do = str(rb.get("ly_do") or "")[:300]
    if ket == "CO_BAI_RUT":
        kq["cho_nguoi"].append(_viec("rut_bai_sau_phat_hanh", f"gói G10 ĐÃ PHÁT HÀNH có trích dẫn bị rút/bày tỏ quan "
                                     f"ngại — {ly_do}", lenh, vai="PI"))
    elif ket == "QUA_HAN":
        kq["viec_he"].append(_viec("rut_bai_sau_phat_hanh", f"kiểm lại rút bài sau phát hành — {ly_do}",
                                   str(rb.get("lenh") or lenh)))
    elif ket == "KHONG_DO":
        kq["khong_do"].append(_viec("rut_bai_sau_phat_hanh", f"rút bài sau phát hành: {ly_do}",
                                    str(rb.get("lenh") or lenh)))


def _do_diem(kq: Dict[str, Any], st: str, chay: ChayLenh, da_bao: set) -> None:
    """⑨ BẢNG ĐIỂM chất lượng (cham_diem_nghien_cuu — thang NỘI BỘ 0–100, không phải chuẩn quốc tế). Là thước đo tổng
    hợp: không sinh việc trùng với ②–⑧; riêng khâu ĐÃ KHOÁ mà bảng điểm CHƯA ĐẠT và chưa bị ⑦ báo ⇒ vỡ khoá (bước đã
    khoá nay không còn đạt chuẩn — P-12). Không chấm được / mã lệch nội dung ⇒ ⚪, không bao giờ xanh."""
    lenh = f"python3 tools/cham_diem_nghien_cuu.py --study {st}"
    rc, out, err = _goi(chay, ["cham_diem_nghien_cuu.py", "--study", st, "--json"], 600, kq["vet"])
    cd = _json_cuoi(out) if rc in (0, 1, 2) else None
    dem = cd.get("dem") if isinstance(cd, dict) else None
    ma_dung = (1 if dem.get("CHUA_DAT") else 2 if dem.get("CHUA_DO_DU") else 0) if isinstance(dem, dict) else None
    if not isinstance(cd, dict) or not isinstance(cd.get("cong"), list) or ma_dung != rc:
        kq["diem"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("cham_diem", f"không chấm được bảng điểm (mã {rc}) {err.strip()[:120]}", lenh))
        return
    cong = [{"gate": r.get("gate"), "trang_thai": r.get("trang_thai"), "diem": r.get("diem")} for r in cd["cong"]
            if isinstance(r, dict)]
    kq["diem"] = {"ket": "DO_DUOC", "diem_de_tai": cd.get("diem_de_tai"), "do_phu_cong": cd.get("do_phu_cong"),
                  "dem": dem, "ly_do": cd.get("ly_do_diem_de_tai"), "cong": cong}
    for r in cong:
        if r["trang_thai"] == "CHUA_DAT" and r["gate"] in kq["da_khoa"] and r["gate"] not in da_bao:
            kq["vo_khoa"].append(_viec("cham_diem", f"{r['gate']} ĐÃ KHOÁ mà bảng điểm CHƯA ĐẠT ba trục", lenh))


def _do_du_lieu(kq: Dict[str, Any], st: str, chay: ChayLenh) -> None:
    """⑩ QUẢN TRỊ DỮ LIỆU (quan_tri_du_lieu — D1 khai báo · D2 quy trình · D3 cổng G5 · D4 toàn vẹn sau khoá · D5 phả
    hệ G5→G6 · D6 sàng PII). Phân nhóm theo _QTDL_VO_KHOA / _QTDL_VIEC_HE; CHƯA ĐO (trừ D3) ⇒ ⚪."""
    lenh = f"python3 tools/quan_tri_du_lieu.py --study {st}"
    rc, out, err = _goi(chay, ["quan_tri_du_lieu.py", "--study", st, "--json"], 300, kq["vet"])
    qt = _json_cuoi(out) if rc in (0, 1, 2) else None
    muc = qt.get("muc") if isinstance(qt, dict) else None
    ma_dung = {"CHUA_DAT": 1, "CHUA_DO_DU": 2}.get(qt.get("ket_luan"), 0) if isinstance(qt, dict) else None
    if not isinstance(muc, list) or not all(isinstance(m, dict) and m.get("ma") for m in muc) or ma_dung != rc:
        kq["du_lieu"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("quan_tri_du_lieu", f"không kiểm được quản trị dữ liệu (mã {rc}) "
                                    f"{err.strip()[:120]}", lenh))
        return
    kq["du_lieu"] = {"ket": "DO_DUOC", "ket_luan": qt.get("ket_luan"),
                     "muc": {str(m["ma"]): m.get("trang_thai") for m in muc}}
    for m in muc:
        ma, tt = str(m["ma"]), m.get("trang_thai")
        mo_ta = f"{ma} {m.get('ten', '')}: " + "; ".join(str(x) for x in m.get("chi_tiet") or [])[:240]
        if tt == "CHUA_DAT" and ma in _QTDL_VO_KHOA:
            kq["vo_khoa"].append(_viec("quan_tri_du_lieu", mo_ta, lenh))
        elif tt in ("CHUA_DAT", "CAN_XEM") and ma in _QTDL_VIEC_HE:
            kq["viec_he"].append(_viec("quan_tri_du_lieu", mo_ta, lenh))
        elif tt == "CHUA_DO" and ma != "D3":
            kq["khong_do"].append(_viec("quan_tri_du_lieu", f"chưa đo được — {mo_ta}", lenh))


def _khau_chua_toi_luot(g: Optional[str], kq: Dict[str, Any]) -> bool:
    """Khâu `g` chưa tới lượt: chưa khoá và đứng SAU khâu đang mở (không thấy khâu đang mở ⇒ False — không hoãn khi
    không đo được thứ tự)."""
    so, so_mo = _so_cong(g), _so_cong(kq.get("khau_dang_mo"))
    return bool(g) and g not in (kq.get("da_khoa") or []) and so is not None and so_mo is not None and so > so_mo


def _khau_cho_chinh_chu_ky(pd: Dict[str, Any]) -> Optional[str]:
    """Khâu mà ô ⚪ `pd` đang chờ CHÍNH chữ ký; không phải loại đó ⇒ None. Một luật duy nhất: `chuan_khoa`."""
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import chuan_khoa as CK  # noqa: PLC0415 — nạp nhẹ (qms_chung); bộ chấm cổng nạp lười bên trong

    khau = CK.KHAU_PHEP_DO.get(str(pd.get("ma")))
    return khau if khau and CK.cho_chinh_chu_ky(pd, khau) else None


def _do_ma_tran(kq: Dict[str, Any], st: str, chay: ChayLenh) -> None:
    """⑫ MA TRẬN 8 NGUYÊN TẮC (`tam_nguyen_tac_de_cuong`): ô 🔴/⚪ thành việc đúng nhóm theo thứ tự khâu (luật ở khối
    _MT_KHAU). Mã thoát phải khớp tổng của JSON (0 không đỏ không ⚪ · 1 có đỏ · 2 có ⚪); lệch/không đọc được ⇒ ⚪."""
    lenh = f"python3 tools/tam_nguyen_tac_de_cuong.py --study {st}"
    rc, out, err = _goi(chay, ["tam_nguyen_tac_de_cuong.py", "--study", st, "--json"], 600, kq["vet"])
    mt = _json_cuoi(out) if rc in (0, 1, 2) else None
    tong = mt.get("tong") if isinstance(mt, dict) else None
    o = mt.get("o") if isinstance(mt, dict) else None
    ma_dung = (1 if tong.get("do") else 2 if tong.get("chua_do") else 0) if isinstance(tong, dict) else None
    if not isinstance(o, dict) or ma_dung != rc:
        kq["ma_tran"] = {"ket": "KHONG_DO"}
        kq["khong_do"].append(_viec("ma_tran_8nt", f"không đọc được ma trận 8 nguyên tắc (mã {rc}) "
                                    f"{err.strip()[:120]}", lenh))
        return
    kq["ma_tran"] = {"ket": "DO_DUOC", "tong": tong}
    # Gộp theo mã phép đo (một mã có thể nằm ở nhiều ô) — giữ trạng thái nặng nhất và chi tiết đầu tiên.
    theo_ma: Dict[str, Dict[str, Any]] = {}
    for phan, hang in o.items():
        for nt, o_ in (hang or {}).items() if isinstance(hang, dict) else []:
            for pd in (o_ or {}).get("phep_do") or [] if isinstance(o_, dict) else []:
                tt = pd.get("trang_thai") if isinstance(pd, dict) else None
                if tt not in ("do", "chua_do") or not pd.get("ma"):
                    continue
                m = theo_ma.setdefault(str(pd["ma"]), {"trang_thai": tt, "o": [], "chi_tiet": "",
                                                       "cho_ky": _khau_cho_chinh_chu_ky(pd)})
                if tt == "do":
                    m["trang_thai"] = "do"
                m["o"].append(f"{phan}×{nt}")
                if not m["chi_tiet"]:
                    m["chi_tiet"] = "; ".join(str(x) for x in pd.get("chi_tiet") or [])[:200]
    hdkh: List[str] = []
    con_lai: List[str] = []
    capa_mo = any(x.get("nguon") == "capa" for nhom in ("viec_he", "cho_toi_luot") for x in kq.get(nhom) or [])
    mo = kq.get("khau_dang_mo") or "khâu đang mở"
    for ma, m in sorted(theo_ma.items()):
        mo_ta = f"{ma} ({len(m['o'])} ô, {'🔴' if m['trang_thai'] == 'do' else '⚪'}): {m['chi_tiet']}"
        mc = _MT_CONG.match(ma)
        khau = mc.group(1) if mc else _MT_KHAU.get(ma)
        if khau and _khau_chua_toi_luot(khau, kq):
            kq["cho_toi_luot"].append(_viec("ma_tran_8nt", f"{mo_ta} — chưa tới lượt: thuộc {khau} (chưa khoá, sau "
                                            f"{mo}); làm khi {khau} tới lượt", lenh))
        elif mc or ma.startswith("NQ:"):
            continue  # ② / ⑤ đã đo đúng tiêu chí/trục này ở khâu hiện hành — không ghi trùng
        elif ma.startswith("HDKH:"):
            hdkh.append(ma)
        elif m["trang_thai"] == "do":
            kq["viec_he"].append(_viec("ma_tran_8nt", f"ô ĐỎ — sửa tại nguồn: {mo_ta}", lenh))
        elif m["cho_ky"]:
            # 27/12/2026 — cùng luật với chuẩn khoá: ô khép bằng CHÍNH chữ ký của khâu (TN-DD-04 ↔ Hội đồng Y đức G2)
            # không phải phép đo máy còn nợ; chữ ký đã nằm ở gói ký nên không mời người thêm lần nữa.
            kq["cho_toi_luot"].append(_viec("ma_tran_8nt", f"{mo_ta} — tự khép khi {m['cho_ky']} được ký", lenh))
        else:
            con_lai.append(mo_ta)
    if hdkh:
        mo_ta = (f"{len(hdkh)} mục phiếu Hội đồng Khoa học ⚪ ({', '.join(hdkh)}): chưa có biên bản Hội đồng Khoa học "
                 "còn hiệu lực cho ĐÚNG bản đề cương hiện hành — triệu tập Hội đồng Khoa học máy (Batch API, tính phí) "
                 "là quyết định của bác sĩ; ước chi trước bằng `hoi_dong_khoa_hoc.py uoc-tinh`")
        lenh_hd = f"python3 tools/hoi_dong_khoa_hoc.py uoc-tinh --study {st}"
        if capa_mo:
            kq["cho_toi_luot"].append(_viec("ma_tran_8nt", f"{mo_ta} — chưa tới lượt: đề tài còn CAPA mở (đề cương "
                                            "đang sửa); triệu tập trên bản đã khoá lại", lenh_hd))
        else:
            kq["cho_nguoi"].append(_viec("ma_tran_8nt", mo_ta, lenh_hd, vai="PI"))
    if con_lai:
        kq["viec_he"].append(_viec("ma_tran_8nt", f"ma trận 8 nguyên tắc còn {len(con_lai)} phép đo ⚪ hệ phải đo "
                                   "tiếp: " + " · ".join(con_lai)[:600], lenh))


def goc_tac_dong(kq: Dict[str, Any]) -> List[str]:
    """Khâu phải đo tác động: khâu đang mở và khâu cần hoàn thiện (bỏ trùng) mà SAU nó đã có khâu khoá — hoàn thiện
    khâu đó sẽ lan tới khâu đã khoá (khoá ngoài thứ tự). Không có khâu khoá phía sau ⇒ không đo (không có gì để lan)."""
    ra: List[str] = []
    for g in (kq.get("khau_dang_mo"), kq.get("khau_can_hoan_thien")):
        if g in CONG and g not in ra and any(k in CONG and CONG.index(k) > CONG.index(g) for k in kq["da_khoa"]):
            ra.append(g)
    return ra


def _do_tac_dong(kq: Dict[str, Any], st: str, chay: ChayLenh) -> None:
    """⑪ TÁC ĐỘNG (phan_tich_tac_dong — NTD-00 «xem xét tác động»): với mỗi khâu ở goc_tac_dong, đo phạm vi lan tới khâu
    đã khoá/chữ ký phải làm lại + trình tự khoá lại. Chỉ tóm tắt (việc cụ thể đã có ở ②–⑩); không đo được hoặc mức
    KHONG_DO_DUOC ⇒ ⚪."""
    kq["tac_dong"] = []
    for khau in goc_tac_dong(kq):
        lenh = f"python3 tools/phan_tich_tac_dong.py --study {st} --cong {khau}"
        rc, out, err = _goi(chay, ["phan_tich_tac_dong.py", "--study", st, "--cong", khau, "--json"], 300, kq["vet"])
        td = _json_cuoi(out) if rc in (0, 1, 2) else None
        md = td.get("muc_do") if isinstance(td, dict) else None
        ma_dung = {"THAP": 0, "TRUNG_BINH": 1, "CAO": 1}.get(md, 2) if isinstance(td, dict) else None
        if not isinstance(td, dict) or not isinstance(td.get("anh_huong"), list) or ma_dung != rc:
            kq["tac_dong"].append({"ket": "KHONG_DO", "cong_goc": khau})
            kq["khong_do"].append(_viec("phan_tich_tac_dong", f"không đo được tác động khi sửa {khau} (mã {rc})", lenh))
            continue
        anh = [{"gate": a.get("gate"), "da_khoa": a.get("da_khoa"), "chu_ky": a.get("chu_ky")}
               for a in td["anh_huong"] if isinstance(a, dict)]
        kq["tac_dong"].append({"ket": "DO_DUOC", "cong_goc": khau, "muc_do": md, "anh_huong": anh,
                               "trinh_tu": [str(x) for x in td.get("trinh_tu") or []]})
        if md == "KHONG_DO_DUOC":
            kq["khong_do"].append(_viec("phan_tich_tac_dong", f"tác động khi sửa {khau} chưa đo đủ", lenh))


def ket_luan(kq: Dict[str, Any]) -> str:
    """Kết luận một đề tài — ưu tiên điều nghiêm trọng nhất. ⚪ không bao giờ thành «đã khoá hết»."""
    if kq["vo_khoa"]:
        return "VO_KHOA"
    if kq["viec_he"]:
        return "CO_VIEC_HE"
    if kq["cho_nguoi"] or kq["goi_ky"] or kq["cong_chan_bao"]:
        return "CHO_NGUOI"
    if kq["khong_do"]:
        return "KHONG_DO_DUOC"
    # ⏳ còn việc hệ chờ tới lượt mà không thấy khâu đang mở ⇒ dữ liệu mâu thuẫn — không bao giờ «đã khoá hết».
    if kq["khau_dang_mo"] is None and kq["da_khoa"] and not kq.get("cho_toi_luot"):
        return "DA_KHOA_HET"
    return "KHONG_DO_DUOC"


_LUAT = {"VO_KHOA": "có mục vỡ khoá (khâu đã khoá bị đổi/chặn, hoặc biện pháp khoá chưa hiệu lực) — ưu tiên cao nhất",
         "CO_VIEC_HE": "không vỡ khoá nhưng hệ còn việc phải làm trước khi trình người",
         "CHO_NGUOI": "phần của hệ đã xong; còn việc/gói ký thuộc người có thẩm quyền hoặc cổng chặn cần bác sĩ quyết",
         "KHONG_DO_DUOC": "có phần không đo được — ⚪ không bao giờ tính là xanh",
         "DA_KHOA_HET": "mọi khâu đã khoá, không còn việc nào"}


def _chi_tieu_goc_khoa(g: Any) -> str:
    """Chỉ tiêu nguyên văn của bác sĩ (03/12: «không còn lần mở khoá nào do lỗi hệ thống») kèm SỐ THẬT. Tách khỏi chỉ
    tiêu đóng vòng (14/12): đóng vòng không xoá được lần lỗi đã xảy ra. 27/12/2026: dòng tóm tắt từng gắn 🟢 của đóng
    vòng vào câu «0 lần mở khoá do lỗi hệ thống» trong khi chính nó in «sau mốc 10 lỗi hệ thống»."""
    n, dat = (g.get("thuc_te"), g.get("dat")) if isinstance(g, dict) else (None, None)
    if isinstance(n, bool) or not isinstance(n, int) or not isinstance(dat, bool):
        return "chỉ tiêu gốc «0 lần mở khoá do lỗi hệ thống»: ⚪ chưa đo được"
    return f"chỉ tiêu gốc «0 lần mở khoá do lỗi hệ thống»: {'đạt' if dat else 'KHÔNG đạt'}, thực tế {n} lần"


def _tom_tat_os(kq: Dict[str, Any]) -> List[str]:
    """Các dòng tóm tắt lớp «Research OS» (bảng điểm · quản trị dữ liệu · ma trận 8 nguyên tắc · tác động) — dùng chung
    cho lý do kết luận và báo cáo một trang. Phần không đo được hiện ⚪, không bao giờ in như đạt."""
    ra: List[str] = []
    dm = kq.get("diem")
    if isinstance(dm, dict):
        if dm.get("ket") != "DO_DUOC":
            ra.append("bảng điểm: ⚪ chưa chấm được")
        else:
            d = dm.get("diem_de_tai")
            tung = ", ".join(f"{r['gate']} {r['trang_thai']}" + (f" {r['diem']}" if r.get("diem") is not None else "")
                             for r in dm.get("cong") or [] if r.get("trang_thai") != "CHUA_TOI")
            ra.append(f"bảng điểm (thang nội bộ, không phải chuẩn quốc tế): "
                      f"{'⚪ chưa đủ để chấm đề tài' if d is None else f'{d}/100'} — {tung or 'chưa cổng nào bắt đầu'}")
    dl = kq.get("du_lieu")
    if isinstance(dl, dict):
        if dl.get("ket") != "DO_DUOC":
            ra.append("quản trị dữ liệu: ⚪ chưa kiểm được")
        else:
            ra.append(f"quản trị dữ liệu: {dl.get('ket_luan')} — "
                      + ", ".join(f"{k} {v}" for k, v in (dl.get("muc") or {}).items()))
    mt = kq.get("ma_tran")
    if isinstance(mt, dict):
        if mt.get("ket") != "DO_DUOC":
            ra.append("ma trận 8 nguyên tắc đề cương: ⚪ chưa đọc được")
        else:
            t = mt.get("tong") or {}
            ra.append(f"ma trận 8 nguyên tắc đề cương: {t.get('xanh', 0)} ✅ · {t.get('do', 0)} 🔴 · "
                      f"{t.get('chua_do', 0)} ⚪ (⚪ là việc hệ phải đo tiếp, không bao giờ xanh)")
    for td in kq.get("tac_dong") or []:
        if not isinstance(td, dict):
            continue
        if td.get("ket") != "DO_DUOC":
            ra.append(f"tác động khi sửa {td.get('cong_goc')}: ⚪ chưa đo được")
        else:
            lan = [f"{a['gate']}" + (" (đã khoá)" if a.get("da_khoa") else "")
                   + (f" (chữ ký {'/'.join(sorted({str(v) for v in a['chu_ky']}))})" if a.get("chu_ky") else "")
                   for a in td.get("anh_huong") or [] if a.get("da_khoa") or a.get("chu_ky")]
            ra.append(f"tác động khi sửa {td.get('cong_goc')}: mức {td.get('muc_do')}"
                      + (f" — lan tới {', '.join(lan)}" if lan else ""))
    hl = kq.get("hieu_luc_khoa")
    if isinstance(hl, dict):
        if hl.get("ket") not in ("DAT", "KHONG_DAT"):
            ra.append("hiệu lực biện pháp khoá: ⚪ chưa đo được")
        else:
            s, t = hl.get("sau_moc") or {}, hl.get("truoc_moc") or {}
            ll = hl.get("lap_lai_cung_loai") or {}
            ra.append(f"hiệu lực biện pháp khoá sau mốc {hl.get('moc')}: "
                      + ("🟢 đạt đóng vòng (cơ chế của mọi lần mở do lỗi hệ thống đã có biện pháp hiệu lực)"
                         if hl["ket"] == "DAT" else "🔴 KHÔNG đạt đóng vòng (còn lần mở chưa có biện pháp hiệu lực)")
                      + f"; {_chi_tieu_goc_khoa(hl.get('chi_tieu_goc'))} — sau mốc {s.get('loi_he_thong', 0)} lỗi "
                      f"hệ thống · {s.get('quyet_dinh_bac_si', 0)} quyết định bác sĩ · {s.get('chua_phan_loai', 0)} "
                      f"không ghi nguyên nhân; đường nền {t.get('loi_he_thong', 0)} lỗi hệ thống · "
                      f"{t.get('quyet_dinh_bac_si', 0)} quyết định bác sĩ · {t.get('chua_phan_loai', 0)} chưa phân loại"
                      + (f"; cơ chế đã lặp: {', '.join(ll)}" if ll else ""))
    return ra


def nhan_chuan_khoa(g: Dict[str, Any]) -> str:
    """Nhãn chuẩn khoá của MỘT gói ký (N4, 21/12/2026): ba trục 🟢 chưa phải «được trình» — NTD-00 chỉ trình gói đạt
    chuẩn khoá (⑧b). Báo cáo từng in «ba trục 🟢 đạt» cạnh một gói chuẩn khoá ⚪ nên hai thước đo nói hai màu."""
    ket = (g.get("chuan_khoa") or {}).get("ket")
    return {"DAT": "chuẩn khoá 🟢 đạt — được trình",
            "CHUA_DAT": "chuẩn khoá 🔴 CHƯA đạt — chưa trình",
            "CHUA_DO": "chuẩn khoá ⚪ chưa đo xong — chưa trình",
            "KHONG_DO": "chuẩn khoá ⚪ không đo được — chưa trình"}.get(ket, "chuẩn khoá ⚪ chưa kiểm — chưa trình")


def giai_thich(kq: Dict[str, Any]) -> List[str]:
    """Giải thích kết luận: luật đã áp + số mục của từng nhóm + nguồn (công cụ đo) — đọc ngược được qua `vet`."""
    kl = kq.get("ket_luan") or ket_luan(kq)
    ra = [f"{kl}: {_LUAT.get(kl, 'kết luận lạ')}"]
    for nhom in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "cong_chan_bao", "khong_do"):
        ds = kq.get(nhom) or []
        if ds:
            nguon = sorted({str(x.get("nguon")) for x in ds})
            ra.append(f"{nhom}: {len(ds)} mục — nguồn {', '.join(nguon)}")
    if kq.get("goi_ky"):
        ra.append("gói ký: " + ", ".join(f"{g.get('gate')}={(g.get('ba_truc') or {}).get('ket', '?')}"
                                         f"/chuẩn khoá {(g.get('chuan_khoa') or {}).get('ket', '?')}"
                                         for g in kq["goi_ky"]))
    ra.append(f"truy vết: {len(kq.get('vet') or [])} lệnh đo (lệnh · mã · sha256 đầu ra · giây)")
    return ra


def luot(studies: Optional[List[str]] = None, chay: ChayLenh = _chay_that, *, repo: Path = REPO,
         bay_gio: Optional[dt.datetime] = None, co_crypto: Optional[Callable[[], bool]] = None) -> Dict[str, Any]:
    """Một lượt governor: chọn đề tài thật (hoặc --study), đo từng đề tài, tổng hợp. Không ghi gì.
    Trình thông dịch thiếu `cryptography` ⇒ KHÔNG đo (số đo con sẽ lệch): lượt «không đo được» mã 2,
    cờ `thieu_cryptography` để `--ghi` không đè lượt đã lưu."""
    luc = (bay_gio or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    if not (co_crypto or co_cryptography)():
        tong0 = {k: 0 for k in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "goi_ky", "cong_chan_bao")}
        return {"schema": SCHEMA_LUOT, "luc": luc.isoformat(timespec="seconds"), "de_tai": [],
                "khong_do_chung": [_viec("cryptography", ly_do_thieu_cryptography(),
                                         "~/.ebm-venv/bin/python tools/governor_nghien_cuu.py luot --ghi")],
                "viec_he_chung": [], "vet_chung": [], "tong": {**tong0, "khong_do": 1}, "ma_thoat": 2,
                "thieu_cryptography": True}
    chung: List[Dict[str, Any]] = []
    viec_he_chung: List[Dict[str, Any]] = []
    vet: List[Dict[str, Any]] = []
    if not studies:
        rc, out, _ = _goi(chay, ["list_studies.py", "--json"], 120, vet)
        ds = _json_cuoi(out) if rc == 0 else None
        that = de_tai_that(repo)
        if not isinstance(ds, list):
            chung.append(_viec("list_studies", f"không liệt kê được đề tài (mã {rc})"))
            ds = []
        if that is None:
            chung.append(_viec("gate_contract", "không đọc được REAL_STUDY_DENYLIST — không xác định được đề tài thật"))
        studies = []
        for x in ds:
            if not (isinstance(x, dict) and x.get("recognized") and not x.get("system")) or that is None:
                continue
            st = str(x["study"])
            if unicodedata.normalize("NFC", st).casefold() in that:
                studies.append(st)
            elif not la_gia_lap(st, repo):
                # Đề tài có hồ sơ thật mà thiếu ở REAL_STUDY_DENYLIST ⇒ rào chống «ký giả lập» không che nó: vẫn
                # giám sát, và ghi việc hệ (thêm vào danh sách + test canh) — không đoán thay bác sĩ đề tài nào là thật.
                studies.append(st)
                viec_he_chung.append(_viec("gate_contract", f"đề tài {st} chưa có trong REAL_STUDY_DENYLIST và không "
                                           "đánh dấu synthetic_test — thêm vào danh sách đề tài thật",
                                           "tools/gate_contract.py::REAL_STUDY_DENYLIST"))
        if not studies and not chung:
            chung.append(_viec("list_studies", "không tìm thấy đề tài thật nào trong exports/"))
    rc, out, _ = _goi(chay, ["nguyen_tac_cong.py", "thong-bao", "--json"], 300, vet)
    cong_chan = _json_cuoi(out) if rc in (0, 3) else None
    if not isinstance(cong_chan, list) or (rc == 3) != bool(cong_chan):
        cong_chan = None
    lop_he = do_lop_he(chay, vet)
    chung += lop_he["khong_do"]
    viec_he_chung += lop_he["viec_he"]
    viec_nguoi_chung: List[Dict[str, Any]] = list(lop_he["viec_nguoi"])
    viec_cho_chung: List[Dict[str, Any]] = list(lop_he["viec_cho"])
    de_tai = [do_mot_de_tai(st, chay, cong_chan) for st in studies]
    tong = {k: sum(len(d[k]) for d in de_tai) for k in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "goi_ky",
                                                          "cong_chan_bao", "khong_do")}
    tong["khong_do"] += len(chung)
    tong["viec_he"] += len(viec_he_chung)
    tong["cho_nguoi"] += len(viec_nguoi_chung)
    # 16/12/2026: chờ PR cặp gộp tính như «chờ tới lượt» — còn việc đang dở (mã 1), không phải lỗi; trước đây GS-02 lệch
    # vào `viec_he` cũng cho mã 1 ⇒ mã thoát của lượt không đổi. Không thêm khoá vào `tong` (khuôn đã có người đọc).
    if tong["khong_do"]:
        ma = 2
    elif viec_cho_chung or any(tong[k] for k in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "goi_ky",
                                                 "cong_chan_bao")):
        ma = 1
    else:
        ma = 0
    return {"schema": SCHEMA_LUOT, "luc": luc.isoformat(timespec="seconds"), "de_tai": de_tai,
            "khong_do_chung": chung, "viec_he_chung": viec_he_chung, "viec_nguoi_chung": viec_nguoi_chung,
            "viec_cho_chung": viec_cho_chung,
            "vet_chung": vet, "lop_he": lop_he["tom_tat"], "tong": tong, "ma_thoat": ma}


def _gop_muc(ten: str, ds: List[Dict[str, Any]], loai: str) -> str:
    """Một dòng gộp cho cả lớp: số mục · mã · chi tiết của mục đầu (hòm việc giữ ≤ 12 dòng)."""
    ma = [str(x.get("ma")) for x in ds]
    ct = ds[0].get("chi_tiet") or ds[0].get("ly_do") or []
    dau = "; ".join(str(c) for c in (ct if isinstance(ct, list) else [ct])[:2])
    return (f"{ten}: {len(ds)} mục {loai} ({', '.join(ma[:8])}{' …' if len(ma) > 8 else ''})"
            + (f" — {ma[0]}: {_gon(dau)[:160]}" if dau else ""))


def _nhom_theo_tham_quyen(ds: List[Dict[str, Any]]) -> List[Tuple[Tuple[str, ...], List[Dict[str, Any]]]]:
    """Gom mục 👤 theo bộ mã thẩm quyền (khoá `tham_quyen` của lớp — danh sách TQ-xx), giữ thứ tự xuất hiện đầu.

    Mục không khai (vắng khoá, rỗng, sai khuôn) gom chung một nhóm bộ rỗng ⇒ dòng không mang `tham_quyen`, hòm việc
    dò chữ như cũ (NTD-01 báo «ngoài danh mục» — sổ nguồn phải khai thẩm quyền)."""
    nhom: Dict[Tuple[str, ...], List[Dict[str, Any]]] = {}
    for x in ds:
        tq = x.get("tham_quyen")
        khoa = tuple(str(m) for m in tq) if isinstance(tq, list) and all(isinstance(m, str) for m in tq) else ()
        nhom.setdefault(khoa, []).append(x)
    return list(nhom.items())


def do_lop_he(chay: ChayLenh, vet: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """⑬ Đo các lớp hệ thống (kiểm chứng · giám sát agent · quy chuẩn · yêu cầu hoàn thiện của bác sĩ) — chỉ đọc.
    Trả {khong_do, viec_he, viec_nguoi, viec_cho, tom_tat}."""
    khong_do: List[Dict[str, Any]] = []
    viec_he: List[Dict[str, Any]] = []
    viec_nguoi: List[Dict[str, Any]] = []
    viec_cho: List[Dict[str, Any]] = []
    tom_tat: Dict[str, Any] = {}
    for tep, ten, khoa, lenh_md in _LOP_HE:
        nguon = tep[:-3]
        rc, out, err = _goi(chay, [tep, "kiem", "--json"], 600, vet)
        kq = _json_cuoi(out) if rc in (0, 1, 2) else None
        muc = kq.get(khoa) if isinstance(kq, dict) else None
        if not isinstance(muc, list) or kq.get("ma_thoat") != rc:
            ly = (f"không đọc được kết quả (mã {rc})" if not isinstance(kq, dict)
                  else f"JSON thiếu danh sách «{khoa}»" if not isinstance(muc, list)
                  else f"mã {rc} lệch ma_thoat {kq.get('ma_thoat')!r} trong JSON")
            khong_do.append(_viec(nguon, f"{ten}: {ly}" + (f" — {_gon(err)[:120]}" if err and not kq else ""),
                                  f"python3 tools/{tep} kiem"))
            tom_tat[nguon] = {"ten": ten, "ma_thoat": rc, "doc_duoc": False}
            continue
        hong = [x for x in muc if isinstance(x, dict) and x.get("trang_thai") in _LOP_HE_VIEC]
        chua = [x for x in muc if isinstance(x, dict) and x.get("trang_thai") in _LOP_HE_KHONG_DO]
        nguoi = [x for x in muc if isinstance(x, dict) and x.get("trang_thai") in _LOP_HE_NGUOI]
        cho = [x for x in muc if isinstance(x, dict) and x.get("trang_thai") in _LOP_HE_CHO]
        chua += [{"ma": str(x.get("ma") if isinstance(x, dict) else "?"),
                  "chi_tiet": [f"trạng thái lạ {x.get('trang_thai') if isinstance(x, dict) else x!r}"]}
                 for x in muc if not (isinstance(x, dict) and x.get("trang_thai")
                                      in _LOP_HE_VIEC | _LOP_HE_KHONG_DO | _LOP_HE_NGUOI | _LOP_HE_CHO | {"DAT"})]
        loi_chung = [str(x) for x in kq.get("loi_chung") or []]
        # Đạt = đúng trạng thái DAT (07/12/2026: trước đây «còn lại» — mục chờ bác sĩ sẽ bị đếm nhầm là đạt).
        dat = sum(1 for x in muc if isinstance(x, dict) and x.get("trang_thai") == "DAT")
        ky_vong = 1 if (hong or loi_chung) else (2 if (chua or not muc) else 0)
        if ky_vong != rc:
            # Mã thoát nói một đằng, danh sách mục nói một nẻo ⇒ không tin cả hai (fail-closed, không đoán chiều).
            khong_do.append(_viec(nguon, f"{ten}: kết quả tự mâu thuẫn (mã {rc}, mục suy ra {ky_vong})",
                                  f"python3 tools/{tep} kiem"))
            tom_tat[nguon] = {"ten": ten, "ma_thoat": rc, "doc_duoc": False}
            continue
        for x in loi_chung:
            viec_he.append(_viec(nguon, f"{ten}: {_gon(x)[:200]}", f"python3 tools/{tep} kiem"))
        if hong:
            viec_he.append(_viec(nguon, _gop_muc(ten, hong, "cần sửa"), str(hong[0].get("lenh") or lenh_md)))
        if chua:
            # 05/12/2026 (M5): lượt nền đang đo lại (khoá máy của `lam-moi-nen`) ⇒ nói rõ, không để ⚪ trơn như hỏng.
            nen = kq.get("dang_lam_moi_nen")
            khong_do.append(_viec(nguon, _gop_muc(ten, chua, "chưa đo được")
                                  + (f" — đang đo lại ở nền từ {str(nen)[11:16]} UTC" if isinstance(nen, str) else ""),
                                  str(chua[0].get("lenh") or lenh_md)))
        for tq, nhom in _nhom_theo_tham_quyen(nguoi):
            # 12/12/2026: mỗi nhóm cùng thẩm quyền một dòng, mang `tham_quyen` để hòm việc xếp đúng loại NTD-01
            # (trước đó dòng gộp không có mã TQ nên bị đẩy thành «ngoài danh mục thẩm quyền — hệ làm»).
            du_thao: List[str] = []  # dự thảo của cả nhóm (không trùng) — gói trình NTD-00 trỏ tới đúng tệp
            for x in nhom:
                for t in x["du_thao"] if isinstance(x.get("du_thao"), list) else []:
                    if str(t) not in du_thao:
                        du_thao.append(str(t))
            viec_nguoi.append(_viec(nguon, _gop_muc(ten, nhom, "chờ bác sĩ duyệt"),
                                    str(nhom[0].get("lenh") or lenh_md), tham_quyen=list(tq) or None,
                                    du_thao=du_thao or None))
        if cho:
            viec_cho.append(_viec(nguon, _gop_muc(ten, cho, "chờ PR cặp gộp"),
                                  str(cho[0].get("lenh") or lenh_md)))
        if not muc:
            khong_do.append(_viec(nguon, f"{ten}: không có mục nào để đo", f"python3 tools/{tep} kiem"))
        tom_tat[nguon] = {"ten": ten, "ma_thoat": rc, "doc_duoc": True, "dat": dat, "can_sua": len(hong),
                          "chua_do": len(chua), "cho_bac_si": len(nguoi), "loi_chung": len(loi_chung),
                          **({"cho_pr_cap": len(cho)} if cho else {})}
    return {"khong_do": khong_do, "viec_he": viec_he, "viec_nguoi": viec_nguoi, "viec_cho": viec_cho,
            "tom_tat": tom_tat}


def lop_he_song(chay: Optional[ChayLenh] = None, *, bay_gio: Optional[dt.datetime] = None) -> Dict[str, Any]:
    """Đo SỐNG riêng ba lớp hệ thống (`lop-he`) — cùng `do_lop_he` của lượt tuần, không đo đề tài, không ghi gì.

    05/12/2026 (kiểm toán, việc N1): hòm việc ở repo gốc chép `khong_do_chung`/`viec_he_chung` của LƯỢT TUẦN đã lưu
    (04/12 08:54: «Kiểm chứng hệ thống: 16 mục chưa đo được») trong khi `kiem_chung_he_thong.py kiem --json` sống chỉ
    còn 4 mục chờ đo lại — lượt nền `lam-moi-nen` (M5) đã làm tươi nhưng ảnh chụp tuần không biết. Ba lớp này đo
    trong vài giây và không cần `cryptography` (không kiểm chữ ký sổ cái) ⇒ hòm việc gọi lệnh này mỗi lần làm mới
    thay cho phần tương ứng của ảnh chụp tuần. Phân loại DUY NHẤT ở `do_lop_he` — không chép logic sang repo gốc.
    Mã thoát: 2 còn mục chưa đo được · 1 còn việc hệ · 0 còn lại. `viec_nguoi` (👤 chờ bác sĩ duyệt, 07/12/2026) KHÔNG
    đổi mã thoát — hòm việc ở repo gốc kiểm mã thoát theo `khong_do`/`viec_he` và đọc `viec_nguoi` riêng. `viec_cho`
    (bản sao agent chờ PR cặp gộp, 16/12/2026) cũng không đổi mã thoát; khoá hệ thống đọc nó thành ⏳, không bao giờ
    đạt."""
    luc = (bay_gio or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    vet: List[Dict[str, Any]] = []
    lh = do_lop_he(chay or _chay_that, vet)
    ma = 2 if lh["khong_do"] else (1 if lh["viec_he"] else 0)
    return {"schema": SCHEMA_LOP_HE, "luc": luc.isoformat(timespec="seconds"), "khong_do": lh["khong_do"],
            "viec_he": lh["viec_he"], "viec_nguoi": lh["viec_nguoi"], "viec_cho": lh["viec_cho"],
            "tom_tat": lh["tom_tat"], "vet": vet,
            "ma_thoat": ma}


def la_gia_lap(st: str, repo: Path = REPO) -> bool:
    """Đề tài đã TỰ TAY đánh dấu study_kind == "synthetic_test" (đọc study_meta.json, không import engine)."""
    meta = _doc_json(repo / "exports" / st / "study_meta.json")
    return isinstance(meta, dict) and str(meta.get("study_kind", "")).strip().casefold() == "synthetic_test"


def ghi_luot(kq: Dict[str, Any], thu_muc: Path = THU_MUC_TRANG_THAI) -> Path:
    """Lưu lượt (bản gần nhất + bản theo ngày) vào state/governor/ — thư mục bị git bỏ qua."""
    ngay = str(kq.get("luc", ""))[:10].replace("-", "") or dt.date.today().strftime("%Y%m%d")
    _ghi_json_nguyen_tu(thu_muc / f"luot-{ngay}.json", kq)
    _ghi_json_nguyen_tu(thu_muc / "luot-gan-nhat.json", kq)
    return thu_muc / "luot-gan-nhat.json"


def tuoi_ngay(kq: Dict[str, Any], bay_gio: Optional[dt.datetime] = None) -> Optional[float]:
    """Số ngày kể từ lượt; không đọc được mốc ⇒ None."""
    try:
        luc = dt.datetime.fromisoformat(str(kq.get("luc")))
    except (TypeError, ValueError):
        return None
    if luc.tzinfo is None:
        luc = luc.replace(tzinfo=dt.timezone.utc)
    return ((bay_gio or dt.datetime.now(dt.timezone.utc)) - luc).total_seconds() / 86400


_NHAN = {"VO_KHOA": "🔴 vỡ khoá", "CO_VIEC_HE": "🤖 hệ còn việc", "CHO_NGUOI": "👤 chờ người có thẩm quyền",
         "KHONG_DO_DUOC": "⚪ chưa đo được", "DA_KHOA_HET": "🟢 mọi khâu đã khoá"}


def bao_cao_md(kq: Dict[str, Any], toi_da_ngay: Optional[int] = None,
               bay_gio: Optional[dt.datetime] = None) -> str:
    """Báo cáo MỘT TRANG: mỗi đề tài — đã khoá · đang mở · vỡ khoá · việc hệ · việc người · gói ký · chưa đo được."""
    d = [f"# Research Governor — lượt {kq.get('luc', '?')}", ""]
    t = tuoi_ngay(kq, bay_gio)
    if toi_da_ngay is not None and (t is None or t > toi_da_ngay):
        d += [f"⚪ Lượt này cũ {'?' if t is None else f'{t:.1f}'} ngày (hạn {toi_da_ngay}) — "
              "chưa đo lại.", ""]
    for x in kq.get("khong_do_chung") or []:
        d.append(f"⚪ {x['mo_ta']}")
    for x in kq.get("viec_he_chung") or []:
        d.append(f"🤖 {x['mo_ta']} — `{x['lenh']}`")
    for x in kq.get("viec_nguoi_chung") or []:
        d.append(f"👤 {x['mo_ta']} — `{x['lenh']}`")
    for x in kq.get("viec_cho_chung") or []:
        d.append(f"⏳ {x['mo_ta']}")
    lh = kq.get("lop_he")
    if isinstance(lh, dict) and lh:
        d += ["", "## Các lớp hệ thống (kiểm chứng · giám sát agent · quy chuẩn · yêu cầu hoàn thiện của bác sĩ)"]
        for x in lh.values():
            if not x.get("doc_duoc"):
                d.append(f"- {x.get('ten')}: ⚪ chưa đọc được kết quả (mã {x.get('ma_thoat')})")
            else:
                d.append(f"- {x.get('ten')}: 🟢 {x.get('dat', 0)} đạt · 🤖 {x.get('can_sua', 0)} cần sửa · "
                         + (f"👤 {x['cho_bac_si']} chờ bác sĩ duyệt · " if x.get("cho_bac_si") else "")
                         + (f"⏳ {x['cho_pr_cap']} chờ PR cặp gộp · " if x.get("cho_pr_cap") else "")
                         + f"⚪ {x.get('chua_do', 0)} chưa đo được")
        d.append("")
    for st in kq.get("de_tai") or []:
        d += [f"## {st['study']} — {_NHAN.get(st.get('ket_luan'), st.get('ket_luan'))}",
              f"- Đã khoá: {', '.join(st['da_khoa']) or '—'} · khâu đang mở: {st['khau_dang_mo'] or '—'} · "
              f"khâu cần hoàn thiện: {st['khau_can_hoan_thien'] or '—'}"]
        if st.get("khoa_ngoai_thu_tu"):
            d.append("- Khoá ngoài thứ tự (xác nhận lại sau khi khâu trước khoá): "
                     + ", ".join(st["khoa_ngoai_thu_tu"]))
        for nhom, nhan in (("vo_khoa", "🔴 Vỡ khoá"), ("viec_he", "🤖 Hệ làm tiếp"),
                           ("cho_toi_luot", "⏳ Chờ tới lượt (sau khâu đang mở hoặc sau chữ ký)"),
                           ("cong_chan_bao", "🔔 Cổng chặn"), ("cho_nguoi", "👤 Chờ người"),
                           ("khong_do", "⚪ Chưa đo được")):
            for v in st.get(nhom) or []:
                vai = f" [{v['vai']}]" if v.get("vai") else ""
                d.append(f"- {nhan}{vai}: {v['mo_ta']}" + (f" — `{v['lenh']}`" if v.get("lenh") else ""))
        for g in sorted(st.get("goi_ky") or [], key=lambda z: z.get("thu_tu") or 0):
            vai = "/".join(g.get("vai") or []) if isinstance(g.get("vai"), list) else str(g.get("vai"))
            bt = g.get("ba_truc") or {}
            nhan_bt = {"DAT": "ba trục 🟢 đạt", "CHUA_DAT": "ba trục 🔴 CHƯA đạt — chưa trình",
                       "KHONG_DO": "ba trục ⚪ chưa đo được — chưa trình"}.get(bt.get("ket"), "ba trục ⚪ chưa kiểm")
            dau = f", dấu {str(bt['bam_ly_do'])[:12]}" if bt.get("bam_ly_do") else ""
            d.append(f"- ✍️ Gói ký {g.get('thu_tu')}: {g.get('gate')} — {vai} ({g.get('status')}) · {nhan_bt}{dau}"
                     f" · {nhan_chuan_khoa(g)}")
        for dong in _tom_tat_os(st):
            d.append(f"- 📊 {dong}")
        for ly in st.get("ly_do_ket_luan") or []:
            d.append(f"  - vì: {ly}")
        d.append("")
    tg = kq.get("tong") or {}
    d += [f"Tổng: vỡ khoá {tg.get('vo_khoa', 0)} · việc hệ {tg.get('viec_he', 0)} · chờ tới lượt "
          f"{tg.get('cho_toi_luot', 0)} · chờ người {tg.get('cho_nguoi', 0)}"
          f" · gói ký {tg.get('goi_ky', 0)} · cổng chặn {tg.get('cong_chan_bao', 0)} · chưa đo được "
          f"{tg.get('khong_do', 0)}",
          "Không ký, không ghi sổ cái, không cho qua cổng — cho qua cổng là quyền bác sĩ. Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


# ───────────────────────────────────────────────────────────────────────────── CLI
# ───────────────────────────────────────────────────────────────────────────── VÒNG TỰ THI CÔNG (YC-12)
# 12/12/2026 — bác sĩ duyệt «Duyệt cả ba» gói GOI-QUYET-DINH-VONG-TU-THI-CONG-GOVERNOR_20261212, lựa chọn A: mỗi lượt
# Governor tự thi công TỐI ĐA MỘT việc 🤖 của HỆ (không bao giờ việc 👤, không bao giờ việc của một đề tài), thử 4 tuần
# chỉ mở PR nháp (không tự gộp), sau đó theo luật gộp PR hiện hành; CI đỏ 2 lần liên tiếp cho cùng việc ⇒ chuyển 👤.
# Phần TẤT ĐỊNH ở đây: chọn việc, rào vùng cấm, chế độ thử nghiệm, đếm CI đỏ, ghi phiếu việc + vết. Lệnh KHÔNG sửa mã,
# KHÔNG đẩy, KHÔNG gộp: tác nhân thi công (phiên agent theo lịch trên máy bác sĩ) đọc phiếu việc và làm đúng trong rào.
TEP_TU_THI_CONG = THU_MUC_TRANG_THAI / "tu-thi-cong-gan-nhat.json"
TEP_CI_TU_THI_CONG = THU_MUC_TRANG_THAI / "tu-thi-cong-ci.json"
TEP_VET_TU_THI_CONG = THU_MUC_TRANG_THAI / "tu-thi-cong-vet.jsonl"
SCHEMA_TU_THI_CONG = "ebm.governor_tu_thi_cong/1"
# Vùng cần bác sĩ duyệt hoặc chạm dữ liệu thật — việc nhắc tới bất kỳ mẫu nào ⇒ không tự thi công (chuyển 👤).
VUNG_CAM_TU_THI_CONG = (
    "approval_ledger", ".seal.json", "study_meta", "gate_params", "nguoi_duyet", "approve_gate",
    "exports/", "data/", ".env", "khoa_rieng", "private_key", "--no-verify",
    "config/nguyen_tac_cong.json", "config/research_governor.json", "khoa-nguyen-tac", "nguyen-tac-duyet",
    "config/yeu_cau_hoan_thien.json", "app/core/feature_flags", "config/khoa_he_thong",
    "nguyen_tac_cong.py cho-qua", "capa.py xac-nhan-pi", "chay_sap_g6.py duyet",
    # 16/12/2026: hook được bảo vệ (CLAUDE.md §0.5) — SKILL tự thi công đã cấm từ 12/12, nay bộ chọn cũng biết.
    ".claude/hooks/",
)
# 16/12/2026 — việc mà LỆNH chạy công cụ ở REPO GỐC («../tools/…», «../.claude/…») thì phần sửa nằm ngoài
# repo y khoa. SKILL tự thi công (bước 4) chỉ sửa medical-ebm-automation ⇒ trước đây bộ chọn vẫn CHỌN việc đó,
# tác nhân từ chối ở bước 4, và vì «mỗi lượt tối đa một việc» nên mọi việc xếp sau nó bị «để lượt sau» MÃI
# (đo 16/12: việc hệ DUY NHẤT là GS-02 «python3 ../tools/dong_bo_agent_y_khoa.py» ⇒ mỗi tuần chọn rồi bỏ).
# Nay tách riêng «ngoai_vong»: không chọn, không 👤 (đó vẫn là việc 🤖 của hệ, phiên có người hoặc công cụ gốc
# lo), không chiếm suất một-việc-mỗi-lượt.
MAU_NGOAI_VONG = re.compile(r"""(?:^|[\s=("'`])\.\./""")
RAO_TU_THI_CONG = (
    "Tối đa MỘT việc mỗi lượt, trên nhánh riêng claude/tu-thi-cong-<ngày>, không bao giờ trên nhánh mặc định.",
    "Mỗi thay đổi có test và đột biến bị bắt; không giảm độ khó test, không bỏ kiểm tra để đạt xanh.",
    "Chỉ mở PR; ở chế độ pr_nhap thì PR là nháp và không tự gộp.",
    "Không chạm vùng cấm (VUNG_CAM_TU_THI_CONG) và mọi việc trong tham_quyen.khong của hiến chương.",
    "Không bật cờ rủi ro cao V7, không đọc .env hay dữ liệu thật, không --no-verify, không force-push.",
    "CI đỏ thì ghi `tu-thi-cong --ket-qua <khoá> --ci do`; đỏ đủ ngưỡng ⇒ việc chuyển 👤 kèm gói 8 thành phần.",
)


def khoa_viec(v: Dict[str, Any]) -> str:
    """Khoá ổn định của một việc hệ (nguồn + lệnh): mô tả có thể đổi số đếm giữa các lượt nên không dùng."""
    return f"{v.get('nguon', '')}|{v.get('lenh', '')}"


def _cham_vung_cam(v: Dict[str, Any]) -> List[str]:
    van = f"{v.get('mo_ta', '')} {v.get('lenh', '')}"
    return [m for m in VUNG_CAM_TU_THI_CONG if m in van]


def _ngoai_vong(v: Dict[str, Any]) -> bool:
    """True khi lệnh của việc chạy công cụ ở repo gốc (đường dẫn tương đối bắt đầu bằng «../») — ngoài phạm vi vòng."""
    return bool(MAU_NGOAI_VONG.search(str(v.get("lenh") or "")))


def che_do_tu_thi_cong(cau_hinh: Dict[str, Any], hom_nay: dt.date) -> Optional[str]:
    """«pr_nhap» trong cửa sổ thử nghiệm; «theo_luat_gop» sau đó; None nếu cấu hình hỏng (⇒ không thi công)."""
    tn = cau_hinh.get("thu_nghiem") or {}
    try:
        tu = dt.date.fromisoformat(str(tn.get("tu")))
        den = dt.date.fromisoformat(str(tn.get("den")))
    except ValueError:
        return None
    if hom_nay < tu:
        return None
    return str(tn.get("che_do") or "pr_nhap") if hom_nay <= den else "theo_luat_gop"


def chon_viec_tu_thi_cong(viec_he: List[Dict[str, Any]], cau_hinh: Optional[Dict[str, Any]],
                          lich_su_ci: Dict[str, Any], hom_nay: dt.date) -> Dict[str, Any]:
    """Hàm THUẦN: chọn tối đa một việc 🤖 của hệ. Trả {chon, che_do, bo_qua, chuyen_nguoi, ngoai_vong, loi}.

    Thứ tự xét mỗi việc: vùng cấm (⇒ 👤) → ngoài vòng/repo gốc (⇒ «ngoai_vong», không chọn, không 👤) → CI đỏ đủ ngưỡng
    (⇒ 👤) → chọn (tối đa một) → để lượt sau."""
    kq: Dict[str, Any] = {"chon": None, "che_do": None, "bo_qua": [], "chuyen_nguoi": [], "ngoai_vong": [], "loi": []}
    if not isinstance(cau_hinh, dict) or not cau_hinh:
        kq["loi"].append("hiến chương chưa khai nhip.tu_thi_cong — vòng tự thi công chưa bật")
        return kq
    che_do = che_do_tu_thi_cong(cau_hinh, hom_nay)
    if che_do is None:
        kq["loi"].append("nhip.tu_thi_cong.thu_nghiem thiếu/sai ngày hoặc chưa tới ngày bắt đầu — không thi công")
        return kq
    kq["che_do"] = che_do
    try:
        nguong = int(cau_hinh.get("dung_khi_ci_do_lien_tiep"))
    except (TypeError, ValueError):
        nguong = 0
    if nguong < 1 or cau_hinh.get("toi_da_moi_luot") != 1:
        kq["loi"].append("nhip.tu_thi_cong phải có toi_da_moi_luot = 1 và dung_khi_ci_do_lien_tiep ≥ 1")
        return kq
    for v in viec_he:
        if not isinstance(v, dict):
            continue
        k = khoa_viec(v)
        cam = _cham_vung_cam(v)
        do = int(((lich_su_ci or {}).get(k) or {}).get("do_lien_tiep") or 0)
        if cam:
            kq["chuyen_nguoi"].append({**v, "khoa": k, "ly_do": "chạm vùng cần bác sĩ duyệt: " + ", ".join(cam)})
        elif _ngoai_vong(v):
            kq["ngoai_vong"].append({**v, "khoa": k, "ly_do": "lệnh chạy công cụ ở repo gốc — vòng tự thi công chỉ sửa "
                                                            "medical-ebm-automation; phiên có người làm"})
        elif do >= nguong:
            kq["chuyen_nguoi"].append({**v, "khoa": k, "ly_do": f"CI đỏ {do} lần liên tiếp (ngưỡng {nguong})"})
        elif kq["chon"] is None:
            kq["chon"] = {**v, "khoa": k}
        else:
            kq["bo_qua"].append({**v, "khoa": k, "ly_do": "mỗi lượt tối đa một việc — để lượt sau"})
    return kq


def ghi_ket_qua_ci(lich_su: Dict[str, Any], khoa: str, ci: str) -> Dict[str, Any]:
    """Cập nhật bộ đếm CI đỏ liên tiếp của một việc (xanh ⇒ về 0). Trả bản mới, không sửa bản cũ."""
    moi = {k: dict(v) for k, v in (lich_su or {}).items() if isinstance(v, dict)}
    cu = int((moi.get(khoa) or {}).get("do_lien_tiep") or 0)
    moi[khoa] = {"do_lien_tiep": cu + 1 if ci == "do" else 0}
    return moi


def _ghi_vet_tu_thi_cong(dong: Dict[str, Any], tep: Path = TEP_VET_TU_THI_CONG) -> None:
    """Một dòng vết/lượt, nối chuỗi băm với dòng trước (sửa một dòng cũ ⇒ đứt chuỗi)."""
    truoc = "0" * 64
    try:
        cu = [x for x in tep.read_text(encoding="utf-8").splitlines() if x.strip()]
        if cu:
            truoc = hashlib.sha256(cu[-1].encode("utf-8")).hexdigest()
    except OSError:
        pass
    tep.parent.mkdir(parents=True, exist_ok=True)
    with tep.open("a", encoding="utf-8") as f:
        f.write(json.dumps({**dong, "truoc": truoc}, ensure_ascii=False, sort_keys=True) + "\n")


def tu_thi_cong(chay: Optional[ChayLenh] = None, *, hien_chuong: Any = None, thu_muc: Path = THU_MUC_TRANG_THAI,
                bay_gio: Optional[dt.datetime] = None, ghi: bool = False) -> Dict[str, Any]:
    """Một lượt tự thi công: đo sống việc hệ (lop_he_song), chọn tối đa một việc, ra phiếu việc. `ghi` ⇒ lưu phiếu
    `state/governor/tu-thi-cong-gan-nhat.json` + một dòng vết. Mã: 0 không còn việc 🤖 làm được · 1 đã chọn một việc ·
    2 chưa bật / chưa đo được."""
    luc = (bay_gio or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    hc = hien_chuong if hien_chuong is not None else _doc_json(TEP_HIEN_CHUONG)
    cau_hinh = ((hc or {}).get("nhip") or {}).get("tu_thi_cong") if isinstance(hc, dict) else None
    lich_su = _doc_json(thu_muc / TEP_CI_TU_THI_CONG.name) or {}
    viec: List[Dict[str, Any]] = []
    khong_do: List[Dict[str, Any]] = []
    if isinstance(cau_hinh, dict) and cau_hinh:
        lh = lop_he_song(chay, bay_gio=luc)
        viec, khong_do = list(lh["viec_he"]), list(lh["khong_do"])
    kq = chon_viec_tu_thi_cong(viec, cau_hinh, lich_su if isinstance(lich_su, dict) else {}, luc.date())
    ma = 2 if kq["loi"] else (1 if kq["chon"] else 0)
    phieu = {"schema": SCHEMA_TU_THI_CONG, "luc": luc.isoformat(timespec="seconds"), **kq,
             "rao": list(RAO_TU_THI_CONG), "khong_do": khong_do, "ma_thoat": ma}
    if ghi and not kq["loi"]:
        _ghi_json_nguyen_tu(thu_muc / TEP_TU_THI_CONG.name, phieu)
        _ghi_vet_tu_thi_cong({"luc": phieu["luc"], "che_do": kq["che_do"],
                              "chon": (kq["chon"] or {}).get("khoa"),
                              "chuyen_nguoi": [x["khoa"] for x in kq["chuyen_nguoi"]],
                              "ngoai_vong": [x["khoa"] for x in kq["ngoai_vong"]]},
                             thu_muc / TEP_VET_TU_THI_CONG.name)
    return phieu


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Research Governor — hiến chương + lượt giám sát đề tài (chỉ đo).")
    sub = ap.add_subparsers(dest="lenh")
    p = sub.add_parser("hien-chuong", help="kiểm truy nguyên nguyên tắc → yêu cầu → chức năng")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("luot", help="một lượt giám sát mọi đề tài thật")
    p.add_argument("--study", action="append")
    p.add_argument("--ghi", action="store_true", help="lưu state/governor/luot-gan-nhat.json")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("lop-he", help="đo SỐNG riêng ba lớp hệ thống (kiểm chứng · giám sát agent · quy chuẩn)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("tu-thi-cong", help="chọn tối đa MỘT việc 🤖 của hệ để tự thi công (YC-12; không sửa mã)")
    p.add_argument("--ghi", action="store_true", help="lưu phiếu việc + một dòng vết vào state/governor/")
    p.add_argument("--ket-qua", metavar="KHOA", help="ghi kết quả CI của việc có khoá này (cùng --ci)")
    p.add_argument("--ci", choices=("xanh", "do"))
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("bao-cao", help="báo cáo một trang từ lượt đã lưu")
    p.add_argument("--tep", type=Path, default=TEP_LUOT_GAN_NHAT)
    p.add_argument("--toi-da-ngay", type=int, default=None)
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if a.lenh is None:
        ap.print_help()
        return 3
    if a.lenh == "hien-chuong":
        kq = kiem_hien_chuong_tep()
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            dm = kq["dem"]
            print(f"HIẾN CHƯƠNG RESEARCH GOVERNOR — {dm.get('nguyen_tac', 0)} nguyên tắc · "
                  f"{dm.get('yeu_cau', 0)} yêu cầu"
                  f" · {dm.get('chuc_nang', 0)} chức năng")
            for x in kq["loi"]:
                print(f"  🔴 {x}")
            for x in kq["chua_do"]:
                print(f"  ⚪ {x}")
            if not kq["loi"] and not kq["chua_do"]:
                print("  🟢 truy nguyên đủ P → R → F; nguyên văn khớp sổ khoá; agent mang đủ hiến chương")
            print("Cần bác sĩ kiểm chứng.")
        return 1 if kq["loi"] else (2 if kq["chua_do"] else 0)
    if a.lenh == "lop-he":
        kq = lop_he_song()
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            print(f"# Ba lớp hệ thống — đo sống {kq['luc']}")
            for x in kq["tom_tat"].values():
                print(f"- {x.get('ten')}: " + (f"⚪ chưa đọc được kết quả (mã {x.get('ma_thoat')})"
                                                if not x.get("doc_duoc") else
                                                f"🟢 {x.get('dat', 0)} đạt · 🤖 {x.get('can_sua', 0)} cần sửa · "
                                                f"⚪ {x.get('chua_do', 0)} chưa đo được"))
            for x in kq["viec_he"]:
                print(f"🤖 {x['mo_ta']} — `{x['lenh']}`")
            for x in kq["khong_do"]:
                print(f"⚪ {x['mo_ta']}")
            print("Cần bác sĩ kiểm chứng.")
        return int(kq["ma_thoat"])
    if a.lenh == "tu-thi-cong":
        if bool(a.ket_qua) != bool(a.ci):
            print("--ket-qua và --ci phải đi cùng nhau", file=sys.stderr)
            return 3
        if a.ket_qua:
            moi = ghi_ket_qua_ci(_doc_json(TEP_CI_TU_THI_CONG) or {}, a.ket_qua, a.ci)
            _ghi_json_nguyen_tu(TEP_CI_TU_THI_CONG, moi)
            print(f"đã ghi CI {a.ci} cho «{a.ket_qua}»: đỏ liên tiếp {moi[a.ket_qua]['do_lien_tiep']}")
            return 0
        kq = tu_thi_cong(ghi=a.ghi)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            for x in kq["loi"]:
                print(f"⚪ {x}")
            if kq["chon"]:
                print(f"🤖 chọn ({kq['che_do']}): {kq['chon']['mo_ta']} — `{kq['chon']['lenh']}`")
            elif not kq["loi"]:
                print("🟢 không còn việc 🤖 nào hệ tự thi công được")
            for x in kq["chuyen_nguoi"]:
                print(f"👤 chuyển người: {x['mo_ta']} — {x['ly_do']}")
            for x in kq["ngoai_vong"]:
                print(f"🤖 ngoài vòng (repo gốc): {x['mo_ta']} — `{x['lenh']}`")
            for x in kq["bo_qua"]:
                print(f"⏳ để lượt sau: {x['mo_ta']}")
            print("Cần bác sĩ kiểm chứng.")
        ma_ttc = int(kq["ma_thoat"])
        return ma_ttc
    if a.lenh == "luot":
        kq = luot(a.study)
        if a.ghi and kq.get("thieu_cryptography"):
            print("⚪ KHÔNG ghi lượt — lượt này không đo được (thiếu cryptography); giữ nguyên lượt đã lưu",
                  file=sys.stderr)
        elif a.ghi:
            ghi_luot(kq)
        print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else bao_cao_md(kq))
        return int(kq["ma_thoat"])
    kq = _doc_json(a.tep)
    if not isinstance(kq, dict) or kq.get("schema") != SCHEMA_LUOT:
        print(f"⚪ chưa có lượt governor đọc được ở {a.tep} — chạy "
              "`~/.ebm-venv/bin/python tools/governor_nghien_cuu.py luot --ghi`")
        return 2
    toi_da = a.toi_da_ngay
    if toi_da is None:
        toi_da = (((_doc_json(TEP_HIEN_CHUONG) or {}).get("nhip") or {}).get("khi_co_van_de") or {}).get("toi_da_ngay")
    print(bao_cao_md(kq, toi_da))
    t = tuoi_ngay(kq)
    if toi_da is not None and (t is None or t > toi_da):
        return 2
    return int(kq.get("ma_thoat", 2))


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
