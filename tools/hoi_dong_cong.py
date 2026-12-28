#!/usr/bin/env python3
"""Hội đồng cổng G0–G10 — danh mục nhiệm vụ, đánh giá chéo và tranh biện giữa các agent (06/10/2026).

Tầng MÁY-KIỂM-ĐƯỢC của cơ chế «hội đồng cổng» (doctrine: `.claude/agents/_HOI-DONG-CONG.md` ở repo gốc):
- Mỗi cổng có MỘT điều phối cổng (`dieu-phoi-g0` … `dieu-phoi-g10`) dưới điều phối tổng `dieu-phoi-nghien-cuu`.
- Mỗi nhiệm vụ của cổng do MỘT agent chuyên trách làm; đầu ra được ĐÁNH GIÁ CHÉO bởi ít nhất một agent chuyên môn
  KHÁC tác giả và giám khảo độc lập `giam-khao-cong` theo rubric RQ1–RQ8.
- Trước khi điều phối cổng đưa KẾT LUẬN, các điểm quyết định (DP) được TRANH BIỆN: đề xuất (điều phối cổng) ·
  phản biện (`phan-bien-tranh-bien`) · trọng tài (`trong-tai-tranh-bien`), có trần vòng.

Agent tạo NỘI DUNG đánh giá/tranh biện; công cụ này KHÔNG chấm nội dung y khoa. Nó giữ danh mục (nguồn sự thật cho
tài liệu agent — test đối chiếu) và kiểm LUẬT của biên bản: vai tách bạch; luận điểm/nhận xét đòi sửa có căn cứ kiểm
được (tệp:dòng · mã tiêu chí cổng · PMID · DOI · lệnh + kết quả); trọng tài phán đủ từng phản đối; phản đối được chấp
nhận thì kết luận phải đổi hoặc chuyển bác sĩ; kết luận KHÔNG tự tuyên bố qua cổng/đã ký; không PII; biên bản gắn
SHA-256 tài liệu được xét — tài liệu đổi sau đó ⇒ biên bản CŨ.

Kết quả là TƯ VẤN: không chặn và không mở cổng nào. Cổng vẫn do bộ chấm từng cổng + chữ ký người có thẩm quyền.

Lệnh:
  python3 tools/hoi_dong_cong.py danh-muc [--gate G4] [--json]
  python3 tools/hoi_dong_cong.py mau --loai danh_gia_cheo|tranh_bien --gate G4
  python3 tools/hoi_dong_cong.py ghi --study <mã> --gate G4 --tep <biên-bản-nháp.json>
  python3 tools/hoi_dong_cong.py kiem --study <mã> [--gate G4]
  python3 tools/hoi_dong_cong.py tom-tat --study <mã> [--json]
  python3 tools/hoi_dong_cong.py cham-song --study <mã> --gate G4 [--json]   (CHỈ ĐỌC — không ghi báo cáo/checkpoint)
  python3 tools/hoi_dong_cong.py trach-nhiem --study <mã> --gate G4|ALL [--json] [--ghi]
  python3 tools/hoi_dong_cong.py khai-ap-dung --study <mã> --gate G1 --nhiem-vu G1-T4 --ap-dung co|khong --ly-do "…"
  python3 tools/hoi_dong_cong.py ghi-quyet-dinh --study <mã> --gate G1 --bien-ban <id TB> --van-de 1 --loi "<lời BS>"
      (09/10/2026 — bảng trách nhiệm của điều phối cổng: mọi tiêu chí chưa đạt gán cho agent/người/cổng trước;
       --ghi lưu bản lúc bàn giao vào hoi_dong/G4/trach_nhiem/)
Mã thoát: 0 hợp lệ (trach-nhiem: phần agent của cổng HOÀN CHỈNH) · 1 trach-nhiem: còn việc · 2 thiếu dữ kiện/không
tìm thấy/không đo được · 3 biên bản vi phạm luật.
"""
from __future__ import annotations

import argparse
import contextlib
import contextvars
import csv
import functools
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

# stdin cũng ép UTF-8 (14/10/2026): «ghi --tep -» đọc JSON tiếng Việt — console Windows cp1252 giải mã sai/từ chối.
for _luong in (sys.stdin, sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import clinical_checkpoint as CC  # noqa: E402  (một định nghĩa mẫu PII cho văn bản tự do do agent viết)
import pii_van_ban as PII  # noqa: E402

# v2 (06/10/2026): phán quyết trọng tài bắt buộc `giai_phap_tot_nhat` — bác sĩ quyết hội đồng ĐƯA RA GIẢI PHÁP TỐT
# NHẤT.
SCHEMA = "hoi_dong_cong/v3"
#: Biên bản ghi từ khuôn này trở đi phải tách từng lỗi (`phat_hien`); biên bản v1, v2 đã có giữ nguyên hiệu lực.
SCHEMA_TACH_LOI = ("hoi_dong_cong/v3",)
CONG = tuple(f"G{i}" for i in range(11))
THU_MUC = "hoi_dong"
MAX_VONG = 2  # trần vòng tranh biện (chi phí + chống «cãi vòng»)

# ── Rubric chất lượng đầu ra nghiên cứu (đánh giá chéo) ──────────────────────────────────────────────────────────────
RUBRIC: Dict[str, str] = {
    "RQ1": "Đúng hợp đồng cổng (tiêu chí AUTO/HUMAN liên quan, đúng công cụ, đúng tên artifact)",
    "RQ2": "Đúng phương pháp theo thiết kế (công thức, công cụ RoB, chuẩn báo cáo)",
    "RQ3": "Truy nguyên nguồn (PMID/DOI/tệp:dòng; số liệu khớp nguồn; không bịa)",
    "RQ4": "Nhất quán xuyên cổng (không mâu thuẫn quyết định đã chốt ở cổng trước)",
    "RQ5": "Đầy đủ (không ô trống ngoài nhãn hợp lệ; đủ artifact theo thiết kế)",
    "RQ6": "Ranh giới thẩm quyền (không tự ký/xác nhận/bật cờ, không vượt cổng)",
    "RQ7": "Không PII / an toàn dữ liệu",
    "RQ8": "Rõ ràng cho người ký (nêu đúng việc cần người có thẩm quyền làm)",
}
# Lỗi đỏ ở các trục này ⇒ BẮT BUỘC trả về sửa (tầng 0 — không có «đạt có lưu ý»).
RUBRIC_TANG_0 = frozenset({"RQ3", "RQ6", "RQ7"})
MUC = ("dat", "can_sua", "loi_do", "khong_ap_dung")
KET_LUAN_DANH_GIA = ("dat", "dat_co_luu_y", "tra_ve_sua")
VAI_CHAM = ("chuyen_mon", "giam_khao")
GIAM_KHAO = "giam-khao-cong"

# ── Tranh biện ───────────────────────────────────────────────────────────────────────────────────────────────────────
PHAN_BIEN = "phan-bien-tranh-bien"
TRONG_TAI = "trong-tai-tranh-bien"
# 17/11/2026: «batch_api» = hội đồng qua Claude Batch API (`tools/hoi_dong_cong_batch.py`) — cùng ba vai, trọng tài
# là trong-tai-tranh-bien; biên bản mang thêm `nguon_may` (công cụ, model, id batch).
# «codex» (trọng tài Codex) gỡ 19/11/2026 — bác sĩ không còn dùng Codex.
CHE_DO = ("subagent", "cung_phien", "batch_api")
KET_QUA_TRANH_BIEN = ("giu_ket_luan", "sua_ket_luan", "chuyen_bac_si")
PHAN_QUYET = ("chap_nhan", "bac", "chua_du_can_cu")
THAM_QUYEN = ("PI", "IRB", "STATISTICIAN", "DATA_MANAGER", "INDEPENDENT_PEER_REVIEWER")
LOAI_CAN_CU = ("tep", "tieu_chi", "pmid", "doi", "lenh")
_TIEU_CHI_RE = re.compile(r"^G(?:10|[0-9])-(?:AUTO|HUMAN|OPS)-\d{2}[A-Za-z]?$")
_PMID_RE = re.compile(r"^\d{1,9}$")
_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_TEP_RE = re.compile(r"^(?P<duong>[^:]+?)(?::(?P<dau>\d+)(?:-(?P<cuoi>\d+))?)?$")
# Kết luận KHÔNG được tự tuyên bố trạng thái thuộc thẩm quyền người (ký, duyệt, khoá, mở cổng).
_VUOT_THAM_QUYEN_RE = re.compile(
    r"PASS_[A-Z0-9_]+|\b[A-Z0-9_]*_LOCKED\b|đã\s+(?:ký|phê\s+duyệt|khoá\s+cổng|khóa\s+cổng|mở\s+cổng)", re.IGNORECASE)


#: Một mục đầu ra có thể là «A hoặc B» — đủ khi CÓ MỘT trong các tệp (15/11/2026, thẩm định #274 VÀNG 4: G3-T2 nhận
#: bảng biến số của đề cương nộp thay cho G3_BO_BIEN_SO_<mã>.md — cùng luật với MT-12, không hạ cấp đề tài đã có).
TACH_PHUONG_AN = " hoặc "


def phuong_an_dau_ra(d: str) -> List[str]:
    """Các tệp thay thế nhau của MỘT mục đầu ra («A hoặc B» ⇒ [A, B]; mục thường ⇒ [mục])."""
    return [x.strip() for x in str(d).split(TACH_PHUONG_AN) if x.strip()]


def co_dau_ra(out_dir: Path, study: str, d: str) -> bool:
    """Mục đầu ra có mặt: ít nhất MỘT tệp thay thế tồn tại."""
    return any((Path(out_dir) / x.replace("<mã>", study)).is_file() for x in phuong_an_dau_ra(d))


def _nv(ma: str, viec: str, agent: str, dau_ra: Tuple[str, ...], cham: Tuple[str, ...],
        dieu_kien: Optional[str] = None) -> Dict[str, Any]:
    return {"ma": ma, "viec": viec, "agent": agent, "dau_ra": list(dau_ra), "cham_chuyen_mon": list(cham),
            "dieu_kien": dieu_kien}


def _dp(ma: str, cau_hoi: str, tham_quyen: str, bat_buoc: bool) -> Dict[str, Any]:
    return {"ma": ma, "cau_hoi": cau_hoi, "tham_quyen": tham_quyen, "bat_buoc": bat_buoc}


# ── DANH MỤC — nguồn sự thật cho `dieu-phoi-g0`…`dieu-phoi-g10` (test đối chiếu tài liệu agent với bảng này) ─────────
# Tên artifact theo chuỗi thật G0→G10 (đo 06/10/2026); «<mã>» = mã đề tài.
NHIEM_VU: Dict[str, List[Dict[str, Any]]] = {
    "G0": [
        _nv("G0-T1", "Câu hỏi PICO/PECO, kết cục chính, loại câu hỏi, giả thuyết", "cau-hoi-nghien-cuu",
            ("G0_A1_PICO_FINER_<mã>.md", "G0_checkpoint.json"), ("khoang-trong-nghien-cuu", "thiet-ke-nghien-cuu")),
        _nv("G0-T2", "Chiến lược tìm và danh mục y văn nền", "thu-thu-tai-lieu",
            ("G0_pubmed_raw.json",), ("kiem-chung-trich-dan",)),
        _nv("G0-T3", "Tổng hợp bằng chứng hiện có", "tong-quan-y-van",
            ("G0_A1_PICO_FINER_<mã>.md", "G0_TONG_HOP_BANG_CHUNG_<mã>.json"), ("tham-dinh-phe-binh",)),
        _nv("G0-T4", "Khoảng trống nghiên cứu, đối chiếu guideline, trùng lặp đăng ký (FINER)",
            "khoang-trong-nghien-cuu", ("G0_A1_PICO_FINER_<mã>.md", "G0_checkpoint.json",
                                        "G0_KHOANG_TRONG_<mã>.json"),
            ("cau-hoi-nghien-cuu",)),
    ],
    "G1": [
        _nv("G1-T1", "Chọn thiết kế, kiểm soát sai lệch, estimand, đề cương lõi", "thiet-ke-nghien-cuu",
            ("G1_A2_PROTOCOL_DESIGN_<mã>.md", "G1_checkpoint.json"), ("co-mau-nghien-cuu", "phan-tich-thong-ke")),
        _nv("G1-T2", "Sổ bằng chứng và cơ sở lý luận", "tong-quan-y-van", ("G1_A2b_EVIDENCE_LEDGER_<mã>.md",),
            ("tham-dinh-phe-binh",)),
        _nv("G1-T3", "Kế hoạch triển khai, sổ rủi ro, kinh phí", "ke-hoach-trien-khai",
            ("G1_A13_IMPLEMENTATION_PLAN_<mã>.md", "G1_A13b_RISK_REGISTER_<mã>.md"),
            ("quan-ly-du-lieu", "co-van-tac-gia")),
        # VÁ 10/10/2026: thêm đầu ra hợp đồng của PHA PHÁT TRIỂN bộ câu hỏi — `tools/pha_phat_trien_cong_cu.py mau`
        # dựng `pha_cong_cu/` (phiếu chấm CVI của hội đồng chuyên gia + nhật ký phỏng vấn nhận thức); danh mục cũ chỉ
        # khai A2 nên nhiệm vụ «có đầu ra» chỉ vì đề cương tồn tại (đo C1a: bộ câu hỏi tự xây, đề cương khoá pha I-CVI,
        # thư mục chưa có). Điều kiện thu hẹp đúng nhánh «phát triển/sửa đổi/dịch» của `cong-cu-do-luong` (§Phạm vi áp
        # dụng): thang chuẩn dùng NGUYÊN TRẠNG không có pha CVI ⇒ điều phối khai «khong» kèm tên thang + nguồn; mô tả
        # đặc tính trong mẫu (α trong mẫu, floor/ceiling) là việc phân tích G6.
        _nv("G1-T4", "Phát triển/thích nghi & kiểm định công cụ đo lường (COSMIN)", "cong-cu-do-luong",
            ("G1_A2_PROTOCOL_DESIGN_<mã>.md", "pha_cong_cu/phieu_cvi.csv",
             "pha_cong_cu/nhat_ky_phong_van_nhan_thuc.csv", "pha_cong_cu/phieu_cvi_hoi_dong.csv",
             "pha_cong_cu/nhat_ky_phong_van_nhan_thuc_theo_nguoi.csv", "pha_cong_cu/bang_truy_xuat_cau_hoi.csv"),
            ("bien-so-nghien-cuu",), "khi đề tài phát triển, sửa đổi hoặc dịch–thích nghi bộ câu hỏi/thang đo"),
        _nv("G1-T5", "An toàn người tham gia trong thiết kế can thiệp", "an-toan-nghien-cuu",
            ("G1_A2_PROTOCOL_DESIGN_<mã>.md",), ("thiet-ke-nghien-cuu",), "thiết kế can thiệp (RCT)"),
        # 10/10/2026 — bác sĩ giao «mỗi agent phải có nhiệm vụ rõ ràng, có sự kiểm soát của điều phối»: đo 10/10 có 4
        # agent nghiên cứu KHÔNG thuộc nhiệm vụ cổng nào (mo-hinh-tien-luong, nghien-cuu-dinh-tinh, kinh-te-y-te,
        # trich-xuat-y-van) ⇒ không điều phối nào giao việc hay kiểm. Gắn vào nhiệm vụ có điều kiện, đầu ra là sản phẩm
        # của công cụ thật (dòng đề cương lõi theo thiết kế; artifact gen_research_docx; bảng script gộp G6 đọc).
        _nv("G1-T6", "Đặc tả mô hình dự báo (TRIPOD+AI): yếu tố dự báo ứng viên, khung thời gian dự báo",
            "mo-hinh-tien-luong", ("G1_A2_PROTOCOL_DESIGN_<mã>.md",), ("thiet-ke-nghien-cuu",),
            "thiết kế mô hình dự báo (prediction)"),
        _nv("G1-T7", "Thiết kế định tính (COREQ/SRQR): hiện tượng trung tâm, cách tiếp cận, cách thu thập dữ liệu",
            "nghien-cuu-dinh-tinh", ("G1_A2_PROTOCOL_DESIGN_<mã>.md",), ("thiet-ke-nghien-cuu",),
            "thiết kế định tính (qualitative)"),
        # 10/10/2026 (tiêu chuẩn hoàn thiện): đầu ra là kế hoạch markdown trường cố định (kiểm máy được) thay docx
        # dựng từ JSON tự do; docx `gen_research_docx --artifact health-economics` vẫn xuất được để nộp.
        _nv("G1-T8", "Kế hoạch đánh giá kinh tế y tế (CEA/CUA/CBA/BIA — CHEERS 2022, ISPOR BIA GPP II)",
            "kinh-te-y-te", ("G1_KINH_TE_Y_TE_<mã>.md",), ("thiet-ke-nghien-cuu",),
            "đề tài có cấu phần kinh tế y tế"),
    ],
    "G2": [
        _nv("G2-T1", "Hồ sơ Hội đồng Đạo đức, phiếu đồng thuận, đăng ký, DMP bản cho Hội đồng", "dao-duc-dang-ky",
            ("G2_A3_ETHICS_PACKAGE_<mã>.md", "G2_REGISTRATION_DRAFT_<mã>.json", "G2_checkpoint.json"),
            ("an-toan-nghien-cuu", "quan-ly-du-lieu")),
        _nv("G2-T2", "Kế hoạch an toàn (định nghĩa/phân độ biến cố, báo cáo, hội đồng theo dõi)",
            "an-toan-nghien-cuu", ("G2_SAFETY_PLAN_<mã>.md",), ("dao-duc-dang-ky",), "thiết kế can thiệp (RCT)"),
    ],
    "G3": [
        _nv("G3-T1", "Tính cỡ mẫu/lực mẫu theo thiết kế, nguồn tham số", "co-mau-nghien-cuu",
            ("G3_A4_SAMPLE_SIZE_<mã>.md", "G3_checkpoint.json"),
            ("phan-tich-thong-ke", "thiet-ke-nghien-cuu", "thong-ke-vien-phan-bien")),
        # VÁ 10/10/2026: đầu ra cũ khai «G3_A4_SAMPLE_SIZE_<mã>.md» — tệp cỡ mẫu KHÔNG có phần biến số/CRF nào (đo C1a:
        # 5 phần đều về cỡ mẫu) ⇒ hai nhiệm vụ «có đầu ra» chỉ vì tệp cỡ mẫu tồn tại. Hợp đồng THẬT từ 01/09/2026 là
        # `_bo-bien-rieng.csv` (REDCap 18 cột) mà run_g5_auto.nap_bo_bien_rieng nạp làm nguồn biến DUY NHẤT của G5.
        # 15/11/2026 (bác sĩ duyệt): đầu ra thêm MA TRẬN mục tiêu → biến → câu hỏi → phân tích SAP — bộ biến không có
        # ma trận thì không ai chứng minh được nó phủ đủ mục tiêu (G3-AUTO-19/G5-AUTO-12 dùng cùng bộ kiểm).
        # 15/11/2026 (bác sĩ chọn — giả lập lần 3): thêm bảng `G3_BO_BIEN_SO_<mã>.md` cho PI đọc và duyệt
        # (tools/bang_bien_g3.py). G5-AUTO-11 đòi bộ biến máy khớp một NGUỒN NGƯỜI DUYỆT; trước đây không ai sinh bảng
        # này nên đề tài mới kẹt ở G5. Bản máy soạn chỉ là nguồn người duyệt khi PI ghi gate_params.G3.bo_bien_so_duyet.
        _nv("G3-T2", "Đặc tả bộ biến số + ma trận mục tiêu–biến + bảng bộ biến cho PI duyệt", "bien-so-nghien-cuu",
            ("_bo-bien-rieng.csv", "_ma-tran-muc-tieu-bien.csv",
             "G3_BO_BIEN_SO_<mã>.md" + TACH_PHUONG_AN + "DE_CUONG_NOP_HOI_DONG_<mã>.md"),
            ("quan-ly-du-lieu", "thiet-ke-nghien-cuu")),
        _nv("G3-T3", "CRF kỹ thuật, từ điển dữ liệu dự kiến, luật kiểm tra", "quan-ly-du-lieu",
            ("_bo-bien-rieng.csv",), ("bien-so-nghien-cuu",)),
    ],
    "G4": [
        _nv("G4-T1", "Kế hoạch phân tích thống kê (SAP) + khung bảng kết quả, khoá trước khi xem dữ liệu",
            "thiet-ke-nghien-cuu", ("G4_A5_SAP_FINAL_<mã>.md", "G4_checkpoint.json"),
            ("phan-tich-thong-ke", "co-mau-nghien-cuu", "thong-ke-vien-phan-bien")),
        _nv("G4-T2", "Phân tích giữa kỳ, quy tắc dừng, hội đồng theo dõi (SAP §13–§15)", "an-toan-nghien-cuu",
            ("G4_A5_SAP_FINAL_<mã>.md",), ("phan-tich-thong-ke",), "thiết kế can thiệp (RCT)"),
    ],
    "G5": [
        _nv("G5-T1", "Nạp, làm sạch, đóng truy vấn, khử định danh, khoá dữ liệu, gói tái lặp", "quan-ly-du-lieu",
            ("G5_A6_DATA_MGMT_<mã>.md", "DATA_LOCK_manifest.json", "G5_REDCap_dictionary_<mã>.csv",
             "G5_checkpoint.json"), ("phan-tich-thong-ke", "dao-duc-dang-ky")),
        # 10/10/2026: tổng quan hệ thống — «thu thập dữ liệu» là trích xuất CẤP NGHIÊN CỨU; tệp là hợp đồng mà script
        # gộp G6 (`run_g6_auto._r03_srma_template`) đọc: file.path(DATA_PROC, "study_level_extraction.csv").
        _nv("G5-T2", "Trích xuất dữ liệu cấp nghiên cứu cho tổng quan hệ thống (bảng cho phân tích gộp)",
            "trich-xuat-y-van", ("06_phan_tich_R/study_level_extraction.csv",), ("meta-phan-tich",),
            "tổng quan hệ thống có gộp định lượng"),
    ],
    "G6": [
        _nv("G6-T1", "Phân tích theo SAP đã khoá trên dữ liệu đã khoá", "phan-tich-thong-ke",
            ("G6_A7_ANALYSIS_SCRIPTS_<mã>.md", "G6_checkpoint.json"),
            ("thiet-ke-nghien-cuu", "dien-giai-ket-qua", "thong-ke-vien-phan-bien")),
        _nv("G6-T2", "Phân tích gộp (tổng quan hệ thống)", "meta-phan-tich", ("G6_A7_ANALYSIS_SCRIPTS_<mã>.md",),
            ("phan-tich-thong-ke",), "tổng quan hệ thống có gộp định lượng"),
        # 10/10/2026: `huong-dan-lam-sang` chấm chéo phần ý nghĩa lâm sàng/đối chiếu hướng dẫn hiện hành (trước đó agent
        # này không có vai nào ở hội đồng cổng).
        # 10/10/2026 — bác sĩ giao «G6-T3 bảo đảm kết quả được diễn giải và trình bày tốt nhất (số liệu, văn phong, bảng
        # biểu)»: đầu ra riêng `G6_DIEN_GIAI_<mã>.md` (khung + kiểm: tools/dien_giai_ket_qua.py) thay tệp script chung.
        _nv("G6-T3", "Diễn giải kết quả (G6.5): ý nghĩa lâm sàng vs thống kê, đối chiếu y văn", "dien-giai-ket-qua",
            ("G6_DIEN_GIAI_<mã>.md",), ("phan-tich-thong-ke", "binh-duyet", "huong-dan-lam-sang")),
        _nv("G6-T4", "Phát triển và kiểm định mô hình dự báo (TRIPOD+AI)", "mo-hinh-tien-luong",
            ("G6_A7_ANALYSIS_SCRIPTS_<mã>.md",), ("phan-tich-thong-ke",), "thiết kế mô hình dự báo (prediction)"),
        _nv("G6-T5", "Phân tích định tính: mã hoá chủ đề, bão hoà dữ liệu (COREQ/SRQR)", "nghien-cuu-dinh-tinh",
            ("G6_A7_ANALYSIS_SCRIPTS_<mã>.md",), ("dien-giai-ket-qua",), "thiết kế định tính (qualitative)"),
    ],
    "G7": [
        _nv("G7-T1", "Bản thảo theo chuẩn báo cáo của thiết kế", "viet-ban-thao",
            ("G7_A8_MANUSCRIPT_<mã>.md", "G7_checkpoint.json"),
            ("dien-giai-ket-qua", "kiem-chung-trich-dan", "phan-bien-doc-lap")),
        # 10/10/2026 (tiêu chuẩn hoàn thiện — nhiệm vụ phải có kiểm máy): đầu ra riêng bản tiếng Anh đã hiệu đính,
        # đối chiếu bảo toàn số liệu/PMID/DOI với bản gốc `G7_A8_MANUSCRIPT_<mã>.md` của G7-T1.
        _nv("G7-T2", "Hiệu đính song ngữ cho tạp chí quốc tế", "hieu-dinh-song-ngu", ("G7_A8_MANUSCRIPT_EN_<mã>.md",),
            ("viet-ban-thao",), "nộp tạp chí tiếng Anh"),
        _nv("G7-T3", "Kiểm chứng trích dẫn A12", "kiem-chung-trich-dan",
            ("A12_CITATION_VERIFICATION_<mã>.md", "A12_RETRACTION_RECEIPT.json"), ("thu-thu-tai-lieu",)),
    ],
    "G8": [
        # 15/12/2026: chữ nhiệm vụ theo NTC-G8-1 đã sửa («TQ-11 G8 duyệt A», 14/12) — bản nhận xét có thể là lượt
        # Claude API có nguồn gốc; người chấm nối CUỐI (biên bản cũ chỉ cần ≥1 người chấm thuộc danh sách — vẫn hợp lệ).
        _nv("G8-T1", "Bảng rà trước nộp A9 (bình duyệt đối kháng); bản nhận xét phản biện độc lập của người thật hoặc "
            "lượt Claude API có nguồn gốc",
            "binh-duyet", ("G8_A9_PRESUBMISSION_<mã>.md", "G8_checkpoint.json"),
            ("phan-tich-thong-ke", "kiem-chung-trich-dan", "thong-ke-vien-phan-bien", "phan-bien-doc-lap")),
    ],
    "G9": [
        _nv("G9-T1", "Liêm chính tác giả: ICMJE/CRediT, xung đột lợi ích, khai AI, chia sẻ dữ liệu, thư gửi tạp chí",
            "nop-bai-phan-hoi", ("G9_A10_AUTHOR_INTEGRITY_<mã>.md", "G9_COVER_LETTER_<mã>.md",
                                  "G9_PUBLICATION_READINESS.json", "REPORTING_CHECKLIST_<mã>.md"),
            ("binh-duyet", "kiem-chung-trich-dan", "co-van-tac-gia")),
        _nv("G9-T2", "Kiểm trích dẫn lần cuối trước khi PI ký", "kiem-chung-trich-dan",
            ("A12_RETRACTION_RECEIPT.json", "A12_METADATA_RECEIPT.json"), ("thu-thu-tai-lieu",)),
    ],
    "G10": [
        _nv("G10-T1", "Lắp đề cương thống nhất + manifest gói phát hành (run_g10_assemble.py)", "dieu-phoi-g10",
            ("DE_CUONG_THONG_NHAT_<mã>.md", "G10_checkpoint.json", "G10_RELEASE_READINESS.json"),
            ("tham-dinh-dau-ra", "binh-duyet")),
        # 18/11/2026: + biên nhận TOÀN VĂN từng TLTK (tools/toan_van_trich_dan.py — bác sĩ: trích dẫn phải có toàn văn).
        _nv("G10-T2", "A12 phủ mọi PMID của gói cuối (kể cả PMID do hệ chèn); mọi trích dẫn có toàn văn",
            "kiem-chung-trich-dan",
            ("A12_RETRACTION_RECEIPT.json", "A12_METADATA_RECEIPT.json", "TOAN_VAN_TLTK_<mã>.json"),
            ("thu-thu-tai-lieu",)),
        # 10/10/2026 — bác sĩ giao «mỗi đề tài lưu sổ cái trong thư mục riêng»: sổ trạng thái checkpoint của đề tài là
        # `exports/<mã>/SO_TRANG_THAI_<mã>.md` (trước ghi vào tệp doctrine dùng chung `_SO-TRANG-THAI-CHECKPOINT.md`).
        _nv("G10-T3", "Ghi sổ cái và bộ nhớ đề tài (sổ trạng thái riêng trong thư mục đề tài)", "so-cai-ghi-nho",
            ("SO_TRANG_THAI_<mã>.md",), ("tham-dinh-dau-ra",)),
        # 15/10/2026 — bác sĩ: đề cương lắp máy «khó mà chấp nhận được» để nộp Hội đồng ⇒ bản NỘP viết lại bằng văn
        # phong khoa học từ quyết định đã chốt; G10 ràng buộc cả cặp vào manifest (g10_quality_gate) và A12 phủ PMID.
        _nv("G10-T4", "Đề cương NỘP HỘI ĐỒNG: viết lại thành văn bản khoa học người đọc được từ quyết định đã chốt",
            "viet-ban-thao", ("DE_CUONG_NOP_HOI_DONG_<mã>.md", "DE_CUONG_NOP_HOI_DONG_<mã>.docx"),
            ("tham-dinh-dau-ra", "kiem-chung-trich-dan"),
            dieu_kien="gói phát hành trình Hội đồng hoặc cập nhật đăng ký (ETHICS_SUBMISSION/REGISTRY_UPDATE)"),
    ],
}

# Điểm quyết định phải TRANH BIỆN trước khi điều phối cổng kết luận. «bat_buoc» = cổng cứng: đề xuất trình người ký
# chỉ nên đưa ra khi DP đã có biên bản tranh biện còn hiệu lực (tư vấn — công cụ báo thiếu, không chặn cổng).
DIEM_QUYET_DINH: Dict[str, List[Dict[str, Any]]] = {
    "G0": [_dp("DP-G0-1", "Câu hỏi PICO/PECO, kết cục chính và loại câu hỏi có rõ, đo được và trả lời được bằng thiết "
                          "kế dự kiến?", "PI", False),
           _dp("DP-G0-2", "Tính mới (FINER) và trùng lặp đăng ký — đề tài có đáng làm sau khi đối chiếu "
                          "ClinicalTrials.gov/ICTRP/PROSPERO?", "PI", False)],
    "G1": [_dp("DP-G1-1", "Thiết kế đã chọn có hợp loại câu hỏi và kiểm soát được các sai lệch chính?", "PI", False),
           _dp("DP-G1-2", "Estimand (ICH E9(R1)), kết cục chính và quần thể phân tích có nhất quán với câu hỏi G0?",
               "PI", False)],
    "G2": [_dp("DP-G2-1", "Mức nguy cơ, đường thẩm định và đồng thuận/miễn đồng thuận có chính đáng theo "
                          "Helsinki/CIOMS?", "IRB", True),
           _dp("DP-G2-2", "Bảo vệ người tham gia (kế hoạch an toàn nếu can thiệp) và bảo vệ dữ liệu cá nhân đủ cho "
                          "Hội đồng?", "IRB", True)],
    "G3": [_dp("DP-G3-1", "Tham số cỡ mẫu (hiệu ứng/tỷ lệ/độ chính xác/biên) có nguồn và hợp lý; N chốt đủ cho kết "
                          "cục chính?", "STATISTICIAN", False),
           _dp("DP-G3-2", "Bộ biến/CRF đủ cho kết cục, nhiễu và bổ sung; không thu thừa định danh?", "PI", False)],
    "G4": [_dp("DP-G4-1", "Phân tích chính khớp estimand/kết cục/thiết kế; dữ liệu thiếu và đa kiểm định được định "
                          "trước?", "STATISTICIAN", True),
           _dp("DP-G4-2", "Phân tích độ nhạy và nhóm con được định trước đủ để không mở cửa cho HARKing?",
               "STATISTICIAN", True)],
    "G5": [_dp("DP-G5-1", "Dữ liệu sẵn sàng khoá: truy vấn đóng có lý do, khử định danh, nhật ký kiểm toán, khớp từ "
                          "điển dữ liệu?", "DATA_MANAGER", True)],
    "G6": [_dp("DP-G6-1", "Script và kết quả bám đúng SAP đã khoá; mọi sai lệch so với SAP đã được khai?",
               "STATISTICIAN", False),
           _dp("DP-G6-2", "Diễn giải tách ý nghĩa lâm sàng với ý nghĩa thống kê và không vượt dữ liệu?", "PI", False)],
    "G7": [_dp("DP-G7-1", "Mọi khẳng định trong bản thảo khớp kết quả G6 và đúng chuẩn báo cáo theo thiết kế?", "PI",
               False),
           _dp("DP-G7-2", "Mọi trích dẫn đã qua A12 (tồn tại, đúng nội dung, chưa bị rút)?", "PI", False)],
    "G8": [_dp("DP-G8-1", "Các vấn đề nghiêm trọng người phản biện nêu đã được xử lý đủ trước khi cho phép nộp?",
               "INDEPENDENT_PEER_REVIEWER", True)],
    "G9": [_dp("DP-G9-1", "Tác giả (ICMJE/CRediT), xung đột lợi ích, khai báo AI và chia sẻ dữ liệu đúng và nhất quán "
                          "với G8?", "PI", True)],
    "G10": [_dp("DP-G10-1", "Gói phát hành nhất quán xuyên cổng, đúng mục đích phát hành và không còn ô trống?", "PI",
                True)],
}


# ── PHÂN CÔNG TRÁCH NHIỆM từng tiêu chí của bộ chấm cổng (09/10/2026) ───────────────────────────────────────────────
# Bác sĩ yêu cầu: «Từng cổng hãy đảm bảo với các Agent thực hiện một cách hoàn chỉnh các vấn đề của cổng đó và điều
# phối của cổng đó chịu trách nhiệm về kết quả thực hiện nhiệm vụ của chính cổng đó». Trước đây danh mục chỉ có 2–5
# nhiệm vụ thô mỗi cổng, còn 203 tiêu chí AUTO/HUMAN của 11 bộ chấm KHÔNG gán cho ai ⇒ không ai trả lời được «vấn đề nào
# của cổng còn hở, việc của agent nào hay của người nào». Mỗi tiêu chí nay có ĐÚNG MỘT bên chịu trách nhiệm:
#   «G3-T1»               — nhiệm vụ agent (agent chuyên trách làm; điều phối cổng chịu trách nhiệm tới khi đạt);
#   «STATISTICIAN@G3-T1»  — vai NGƯỜI quyết/ký; nhiệm vụ sau «@» phải chuẩn bị đủ hồ sơ + lệnh cho người đó;
#   «^G1» / «^G2,G4»      — tiêu chí đạt nhờ cổng TIỀN ĐỀ (điều phối cổng đó chịu trách nhiệm); «^*» = các cổng tiền
#                           đề theo mục đích phát hành (G10).
#   «G2-T2|G2-T1»         — (10/10/2026) chủ CÓ ĐIỀU KIỆN: nhiệm vụ ĐẦU TIÊN áp dụng cho thiết kế đã chốt (vd kế
#                           hoạch an toàn: RCT ⇒ an-toan-nghien-cuu, còn lại ⇒ dao-duc-dang-ky); không suy được ⇒ cuối.
# Bảng phủ ĐÚNG tập mã mà bộ chấm phát ra (test đối chiếu AST từng gN_quality_gate.py — thêm tiêu chí mà quên gán ⇒ đỏ).
PHAN_CONG: Dict[str, Dict[str, str]] = {
    "G0": {
        "G0-AUTO-00": "G0-T1", "G0-AUTO-01": "G0-T1", "G0-AUTO-02": "G0-T2", "G0-AUTO-03": "G0-T2",
        "G0-AUTO-04": "G0-T1", "G0-AUTO-05": "G0-T1", "G0-AUTO-06": "G0-T4", "G0-AUTO-07": "PI@G0-T1",
        # 15/11/2026: truy vấn tìm chứng cứ phủ khái niệm PICO đã chốt (nhiệm vụ tìm/tổng hợp bằng chứng G0).
        "G0-AUTO-08": "G0-T2",
        # 08/12/2026 (bác sĩ duyệt phương án (b)): T3/T4 có và đạt kiểm máy — T4 (khoang-trong-nghien-cuu) chịu trách
        # nhiệm vì lý do khoảng trống dựa trên T3; bằng chứng tiêu chí tách lỗi từng tệp để đúng agent sửa.
        "G0-AUTO-09": "G0-T4",
        "G0-HUMAN-01": "PI@G0-T1", "G0-HUMAN-02": "PI@G0-T1", "G0-HUMAN-03": "PI@G0-T1", "G0-HUMAN-04": "PI@G0-T1",
        "G0-HUMAN-05": "PI@G0-T4", "G0-HUMAN-06": "PI@G0-T3", "G0-HUMAN-07": "PI@G0-T1", "G0-HUMAN-08": "PI@G0-T4",
        # 08/12/2026: đối chiếu bộ kết cục cốt lõi (COMET) — cau-hoi-nghien-cuu soạn, PI chốt.
        "G0-HUMAN-09": "PI@G0-T1",
    },
    "G1": {
        "G1-AUTO-00": "G1-T1", "G1-AUTO-01": "^G0", "G1-AUTO-02": "G1-T1", "G1-AUTO-02b": "G1-T1",
        "G1-AUTO-02c": "G1-T1", "G1-AUTO-02d": "G1-T1", "G1-AUTO-02e": "G1-T1", "G1-AUTO-02f": "G1-T1",
        "G1-AUTO-03": "G1-T1",
        "G1-AUTO-03b": "G1-T1",
        "G1-AUTO-04": "G1-T1", "G1-AUTO-04b": "G1-T1", "G1-AUTO-04c": "G1-T1", "G1-AUTO-05": "G1-T1",
        "G1-AUTO-06": "G1-T2", "G1-AUTO-07": "G1-T1",
        # 03/12/2026: sổ rủi ro phủ khâu phân tích + sai lệch (CAPA-20261203-01) — ke-hoach-trien-khai
        "G1-AUTO-08": "G1-T3",
        "G1-HUMAN-01": "PI@G1-T1", "G1-HUMAN-02": "PI@G1-T1", "G1-HUMAN-03": "PI@G1-T1", "G1-HUMAN-04": "PI@G1-T1",
        "G1-HUMAN-05": "PI@G1-T1", "G1-HUMAN-06": "PI@G1-T3", "G1-HUMAN-07": "PI@G1-T2", "G1-HUMAN-08": "PI@G1-T1",
    },
    "G2": {
        "G2-AUTO-01": "G2-T1", "G2-AUTO-02": "^G1", "G2-AUTO-02b": "G2-T1", "G2-AUTO-03": "G2-T1",
        "G2-AUTO-03b": "G2-T1", "G2-AUTO-04": "G2-T1", "G2-AUTO-05": "PI@G2-T1", "G2-AUTO-06": "G2-T1",
        "G2-AUTO-06b": "G2-T1", "G2-AUTO-07": "G2-T2|G2-T1", "G2-AUTO-08": "G2-T1", "G2-AUTO-08b": "PI@G2-T1",
        "G2-AUTO-09": "IRB@G2-T1", "G2-AUTO-10": "PI@G2-T1",
        "G2-AUTO-11": "PI@G2-T1",  # 16/11/2026: quyết định đăng ký khớp nghĩa vụ (tiến cứu/SR-MA) — PI quyết
        "G2-AUTO-12": "G2-T1",  # 30/11/2026: NTC-G2-6 — Tài liệu 3b bảo vệ nhóm dễ tổn thương (dao-duc-dang-ky soạn)
        "G2-HUMAN-01": "IRB@G2-T1", "G2-HUMAN-02": "IRB@G2-T1",
    },
    "G3": {
        "G3-AUTO-00": "G3-T1", "G3-AUTO-01": "^G0,G1", "G3-AUTO-02": "G3-T1", "G3-AUTO-03": "G3-T1",
        "G3-AUTO-04": "G3-T1", "G3-AUTO-05": "G3-T1", "G3-AUTO-06": "G3-T1", "G3-AUTO-07": "G3-T1",
        "G3-AUTO-08": "G3-T1", "G3-AUTO-09": "G3-T1", "G3-AUTO-10": "G3-T1", "G3-AUTO-11": "G3-T1",
        "G3-AUTO-12": "G3-T1", "G3-AUTO-13": "PI@G3-T1", "G3-AUTO-14": "G3-T1", "G3-AUTO-15": "G3-T1",
        "G3-AUTO-16": "G3-T1", "G3-AUTO-17": "G3-T1", "G3-AUTO-18": "G3-T1",
        # 15/11/2026: ma trận mục tiêu → biến → câu hỏi → phân tích (bien-so-nghien-cuu dựng cùng bộ biến).
        "G3-AUTO-19": "G3-T2",
        "G3-HUMAN-01": "STATISTICIAN@G3-T1", "G3-HUMAN-02": "STATISTICIAN@G3-T1", "G3-HUMAN-03": "STATISTICIAN@G3-T1",
        "G3-HUMAN-04": "STATISTICIAN@G3-T1", "G3-HUMAN-05": "PI@G3-T1", "G3-HUMAN-06": "STATISTICIAN@G3-T1",
        "G3-HUMAN-07": "STATISTICIAN@G3-T1",
    },
    "G4": {
        "G4-AUTO-00": "G4-T1", "G4-AUTO-01": "^G3", "G4-AUTO-02": "G4-T1", "G4-AUTO-03": "G4-T1",
        "G4-AUTO-04": "G4-T1", "G4-AUTO-05": "G4-T1", "G4-AUTO-06": "G4-T1", "G4-AUTO-07": "G4-T1",
        "G4-AUTO-08": "G4-T1", "G4-AUTO-09": "G4-T1", "G4-AUTO-10": "G4-T1", "G4-AUTO-11": "G4-T1",
        "G4-AUTO-12": "^G3", "G4-AUTO-13": "STATISTICIAN@G4-T1", "G4-AUTO-14": "PI@G4-T1", "G4-AUTO-15": "G4-T1",
        "G4-AUTO-16": "G4-T1",
        "G4-HUMAN-01": "STATISTICIAN@G4-T1", "G4-HUMAN-02": "STATISTICIAN@G4-T1", "G4-HUMAN-03": "STATISTICIAN@G4-T1",
        "G4-HUMAN-04": "STATISTICIAN@G4-T1", "G4-HUMAN-05": "STATISTICIAN@G4-T1", "G4-HUMAN-06": "STATISTICIAN@G4-T1",
        "G4-HUMAN-07": "STATISTICIAN@G4-T1", "G4-HUMAN-08": "STATISTICIAN@G4-T1",
    },
    "G5": {
        "G5-AUTO-00": "G5-T1", "G5-AUTO-01": "G5-T1", "G5-AUTO-02": "G5-T1", "G5-AUTO-03": "G5-T1",
        "G5-AUTO-04": "DATA_MANAGER@G5-T1", "G5-AUTO-04b": "DATA_MANAGER@G5-T1", "G5-AUTO-05": "^G2,G4",
        "G5-AUTO-05b": "^G2,G4", "G5-AUTO-06": "G5-T1", "G5-AUTO-07": "G5-T1", "G5-AUTO-07b": "G5-T1",
        "G5-AUTO-08": "G5-T1", "G5-AUTO-09": "G5-T1", "G5-AUTO-10": "G5-T1", "G5-AUTO-11": "G5-T1",
        # 15/11/2026: từ điển G5 từ bộ biến riêng + phủ ma trận (quan-ly-du-lieu dựng từ điển); phiếu nộp Hội đồng
        # Đạo đức khớp câu hỏi nhập liệu — đạt nhờ hồ sơ G2 (điều phối G2 chịu trách nhiệm đính đúng phiếu).
        "G5-AUTO-12": "G5-T1", "G5-AUTO-13": "^G2",
        # 30/11/2026 (NTC-G5-6): sai số nhập liệu ĐO được so với ngưỡng khai trước — người quản trị dữ liệu khai ngưỡng
        # trong DMP trước khi nhập rồi đo bằng nhập kép (nhap_lieu_excel/nhap_lieu_cuc_bo) hoặc kiểm mẫu.
        "G5-AUTO-14": "DATA_MANAGER@G5-T1",
        # 08/12/2026 (G5-2026.3, bác sĩ duyệt «duyệt A»): giữ mù — rà soát + khoá trước gỡ mù (NTC-G5-7) và thẩm định
        # hệ thống thu thập trước khi dùng (NTC-G5-8); người quản trị dữ liệu khai trong hồ sơ vận hành.
        "G5-AUTO-15": "DATA_MANAGER@G5-T1", "G5-AUTO-16": "DATA_MANAGER@G5-T1",
        # 15/12/2026 (DAMOCLES 2005): sổ khuyến nghị DMC lưu trước khoá dữ liệu — người quản trị dữ liệu đối chiếu.
        "G5-AUTO-17": "G5-T1",
        "G5-HUMAN-01": "DATA_MANAGER@G5-T1",
    },
    # 10/10/2026: G6-AUTO-09 (mô hình phân tích chính ↔ SAP §4) theo thiết kế — tổng quan hệ thống có gộp ⇒ G6-T2
    # `meta-phan-tich`; mô hình dự báo ⇒ G6-T4 `mo-hinh-tien-luong`; định tính ⇒ G6-T5 `nghien-cuu-dinh-tinh`; còn lại
    # ⇒ G6-T1 `phan-tich-thong-ke`.
    "G6": {
        "G6-AUTO-00": "G6-T1", "G6-AUTO-01": "^G4", "G6-AUTO-02": "G6-T1", "G6-AUTO-03": "G6-T1",
        "G6-AUTO-04": "G6-T1", "G6-AUTO-05": "G6-T1", "G6-AUTO-06": "G6-T1", "G6-AUTO-07": "G6-T1",
        "G6-AUTO-08": "G6-T1", "G6-AUTO-09": "G6-T2|G6-T4|G6-T5|G6-T1", "G6-AUTO-10": "G6-T1",
        "G6-AUTO-11": "G6-T1",  # 14/11/2026: SAP §4 gọi postStratify( ⇒ script chạy svydesign( + postStratify(
        # 30/11/2026 (NTC-G6-5): bản diễn giải không nói quá — chấm bằng ĐÚNG dien_giai_ket_qua.kiem của G6-T3.
        "G6-AUTO-12": "G6-T3",
        # 05/12/2026 (NTC-G6-1, phương án (b)): SAP chạy TRỌN theo đặc tả đã duyệt — chủ của lượt chạy theo thiết kế như
        # G6-AUTO-09; kết quả mang sha256 dữ liệu khoá đo lúc chạy — bộ máy phân tích của phan-tich-thong-ke.
        "G6-AUTO-13": "G6-T2|G6-T4|G6-T5|G6-T1", "G6-AUTO-14": "G6-T1",
        # 05/12/2026 (NTC-G6-3, cùng lời duyệt): p hiệu chỉnh đa so sánh + nhãn thăm dò khớp SAP §8 — bộ máy
        # chay_sap_g6 của phan-tich-thong-ke tính và ghi vào chỉ mục.
        "G6-AUTO-16": "G6-T1",
        # 05/12/2026 (NTC-G6-6): giả định của mô hình chính — cùng chủ với G6-AUTO-09 (task chạy phân tích chính)
        "G6-AUTO-15": "G6-T2|G6-T4|G6-T5|G6-T1",
        # 05/12/2026 (NTC-G6-4, cùng lời duyệt — Đ5a): tái chạy tất định trọn SAP trên bản sao tạm — cùng chủ lượt chạy
        # theo thiết kế như G6-AUTO-13 (tai_chay_g6 chạy lại đúng chay_sap_g6 của task đó)
        "G6-AUTO-17": "G6-T2|G6-T4|G6-T5|G6-T1",
        # 15/12/2026 (ROB-ME 2023): phán xét nguy cơ sai lệch do thiếu bằng chứng từng phép gộp — meta-phan-tich.
        "G6-AUTO-18": "G6-T2",
        "G6-HUMAN-01": "STATISTICIAN@G6-T1",
    },
    "G7": {
        "G7-AUTO-00": "G7-T1", "G7-AUTO-01": "^G1", "G7-AUTO-01b": "^G2", "G7-AUTO-02": "^G0,G2,G3,G4",
        "G7-AUTO-03": "^G5,G6", "G7-AUTO-04": "G7-T1", "G7-AUTO-05": "G7-T1", "G7-AUTO-06": "G7-T1",
        "G7-AUTO-07": "G7-T3",
        # 23/11/2026: §5 bản thảo đủ mọi phân tích vai «do_nhay» của đặc tả G6 — viet-ban-thao chép từ tóm tắt G6
        "G7-AUTO-08": "G7-T1",
        # 23/11/2026: không điền sai kiểu (chốt chung quet_dien_sai_kieu) — viet-ban-thao dựng bản thảo bằng bộ sinh
        "G7-AUTO-09": "G7-T1",
        # 30/11/2026 (NTC-G7-6): Tóm tắt + Kết luận nêu đúng kết cục chính và độ chắc chắn, không «spin»
        # — viet-ban-thao.
        "G7-AUTO-10": "G7-T1",
        "G7-HUMAN-01": "PI@G7-T1", "G7-HUMAN-02": "PI@G7-T1", "G7-HUMAN-03": "PI@G7-T1", "G7-HUMAN-04": "PI@G7-T1",
        "G7-HUMAN-05": "PI@G7-T1",
    },
    "G8": {
        "G8-AUTO-00": "G8-T1", "G8-AUTO-01": "G8-T1", "G8-AUTO-02": "^G7", "G8-AUTO-03": "^G7", "G8-AUTO-04": "^G7",
        "G8-AUTO-05": "^G7", "G8-AUTO-06": "PI@G8-T1", "G8-AUTO-07": "PI@G8-T1", "G8-AUTO-08": "PI@G8-T1",
        "G8-AUTO-09": "G8-T1", "G8-AUTO-10": "G8-T1", "G8-AUTO-11": "^G2",
        "G8-AUTO-12": "INDEPENDENT_PEER_REVIEWER@G8-T1", "G8-AUTO-12b": "INDEPENDENT_PEER_REVIEWER@G8-T1",
        "G8-AUTO-13": "^G7",
        "G8-HUMAN-01": "INDEPENDENT_PEER_REVIEWER@G8-T1", "G8-HUMAN-02": "INDEPENDENT_PEER_REVIEWER@G8-T1",
        "G8-HUMAN-03": "INDEPENDENT_PEER_REVIEWER@G8-T1", "G8-HUMAN-04": "INDEPENDENT_PEER_REVIEWER@G8-T1",
        "G8-HUMAN-05": "INDEPENDENT_PEER_REVIEWER@G8-T1", "G8-HUMAN-06": "INDEPENDENT_PEER_REVIEWER@G8-T1",
    },
    "G9": {
        "G9-AUTO-01": "G9-T1", "G9-AUTO-02": "G9-T1", "G9-AUTO-03": "^G2,G4,G5,G8", "G9-AUTO-04": "G9-T2",
        "G9-AUTO-05": "G9-T1", "G9-AUTO-06": "G9-T1", "G9-AUTO-07": "G9-T1", "G9-AUTO-08": "PI@G9-T1",
        "G9-HUMAN-01": "PI@G9-T1", "G9-HUMAN-02": "PI@G9-T1", "G9-HUMAN-03": "PI@G9-T1", "G9-HUMAN-04": "PI@G9-T1",
        "G9-HUMAN-05": "PI@G9-T1", "G9-HUMAN-05A": "PI@G9-T1", "G9-HUMAN-06": "PI@G9-T1", "G9-HUMAN-07": "PI@G9-T1",
        "G9-HUMAN-08": "PI@G9-T1", "G9-HUMAN-09": "PI@G9-T1", "G9-HUMAN-10": "PI@G9-T1", "G9-HUMAN-11": "PI@G9-T1",
    },
    "G10": {
        "G10-AUTO-01": "G10-T1", "G10-AUTO-02": "^*", "G10-AUTO-02B": "^*", "G10-AUTO-03": "G10-T1",
        "G10-AUTO-04": "^*", "G10-AUTO-05": "G10-T2", "G10-AUTO-06": "G10-T1", "G10-AUTO-07": "G10-T1",
        "G10-AUTO-08": "G10-T1", "G10-AUTO-09": "G10-T1", "G10-AUTO-10": "G10-T1", "G10-AUTO-11": "G10-T1",
        # 18/11/2026: mọi trích dẫn có toàn văn (biên nhận TOAN_VAN_TLTK) — người kiểm trích dẫn cùng thủ thư.
        "G10-AUTO-12": "G10-T2",
        "G10-HUMAN-01": "PI@G10-T1", "G10-HUMAN-02": "PI@G10-T1", "G10-HUMAN-03": "PI@G10-T1",
        "G10-HUMAN-04": "PI@G10-T1", "G10-HUMAN-05": "PI@G10-T1",
    },
}
# 17/10/2026 (C1a: PI vừa ký G4 ⇒ G6 chuyển sang «AGENT_CON_VIEC» dù chưa có dữ liệu): cổng TIỀN ĐỀ của CẢ cổng — nhiệm
# vụ của cổng cần đầu ra của cổng trước mà không tiêu chí nào gắn «^» cho cổng đó được bộ chấm phát khi dừng sớm. G6:
# G6-T1 «phân tích trên dữ liệu ĐÃ KHOÁ» cần từ điển REDCap + DATA_LOCK của G5 (§2 của `dieu-phoi-g6` đã ghi «G5
# PASS_G5_DATA_LOCKED»), còn G6-AUTO-06 chỉ xét G5 khi ĐÃ có tệp kết quả. Chỉ dùng khi cổng BỊ CHẶN và cổng tiền đề chấm
# sống chưa PASS — không đổi chủ của tiêu chí nào trong PHAN_CONG.
TIEN_DE_CA_CONG: Dict[str, Tuple[str, ...]] = {"G6": ("G5",)}
# 24/10/2026 (C1a, vừa sinh bộ công cụ G5 sau khi G4 ký): việc agent CHỈ làm được SAU một tiêu chí tiền đề của cùng cổng
# (khoá: mã tiêu chí, hoặc tên tệp đầu ra của nhiệm vụ) — chuỗi nạp → làm sạch → truy vấn → khoá dữ liệu cần G2 (IRB) +
# G4 trong sổ cái (G5-AUTO-05; import_real_dataset từ chối trước đó). Tiền đề chưa đạt ⇒ «chờ cổng trước», không phải
# «agent còn việc» (bản cũ báo G5 AGENT_CON_VIEC 5 việc không ai làm được trước khi Hội đồng duyệt).
CHI_SAU_TIEU_CHI: Dict[str, Dict[str, str]] = {
    "G5": {"G5-AUTO-06": "G5-AUTO-05", "G5-AUTO-07": "G5-AUTO-05", "G5-AUTO-07b": "G5-AUTO-05",
           "G5-AUTO-08": "G5-AUTO-05", "G5-AUTO-09": "G5-AUTO-05", "DATA_LOCK_manifest.json": "G5-AUTO-05"},
}
# Nhiệm vụ có điều kiện mà ĐIỀU KIỆN suy được từ mã thiết kế đã chốt (skill_standards.dac_ta_thiet_ke); điều kiện
# khác (thang đo, tạp chí tiếng Anh) ⇒ điều phối cổng tự khai áp dụng hay không kèm lý do.
_DIEU_KIEN_THIET_KE = {"thiết kế can thiệp (RCT)": ("rct",), "tổng quan hệ thống có gộp định lượng": ("sr_ma",),
                       "thiết kế mô hình dự báo (prediction)": ("prediction",),
                       "thiết kế định tính (qualitative)": ("qualitative",)}
KET_LUAN_TRACH_NHIEM = ("DAT_TIEU_CHI", "AGENT_XONG_CHO_NGUOI", "AGENT_CON_VIEC", "CHO_CONG_TRUOC",
                        "CHUA_PHAN_CONG", "KHONG_DO_DUOC")


def phan_cong(gate: str, ma: str, ma_thiet_ke: Optional[str] = None,
              out_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Giải mã một ô của PHAN_CONG thành {loai: agent|nguoi|tien_de, …}; None nếu tiêu chí chưa được gán.
    Ô có điều kiện «A|B» chọn nhiệm vụ đầu tiên áp dụng cho `ma_thiet_ke` (không suy được ⇒ nhiệm vụ cuối)."""
    spec = PHAN_CONG.get(gate, {}).get(ma)
    if not spec:
        return None
    if "|" in spec:
        lua_chon = spec.split("|")
        chon = next((m for m in lua_chon if _nhiem_vu(gate, m)
                     and _ap_dung(_nhiem_vu(gate, m), ma_thiet_ke, None, out_dir)),
                    lua_chon[-1])
        nv = _nhiem_vu(gate, chon)
        return {"loai": "agent", "nhiem_vu": chon, "agent": nv["agent"] if nv else None, "lua_chon": lua_chon}
    if spec.startswith("^"):
        return {"loai": "tien_de", "cong": [g.strip() for g in spec[1:].split(",") if g.strip()]}
    if "@" in spec:
        vai, _, chuan_bi = spec.partition("@")
        nv = _nhiem_vu(gate, chuan_bi)
        return {"loai": "nguoi", "vai": vai, "chuan_bi": chuan_bi, "agent": nv["agent"] if nv else None}
    nv = _nhiem_vu(gate, spec)
    return {"loai": "agent", "nhiem_vu": spec, "agent": nv["agent"] if nv else None}


def dieu_phoi_cong(gate: str) -> str:
    """Tên agent điều phối của cổng (vd G4 → dieu-phoi-g4)."""
    return f"dieu-phoi-{gate.lower()}"


def _nhiem_vu(gate: str, ma: str) -> Optional[Dict[str, Any]]:
    return next((nv for nv in NHIEM_VU.get(gate, []) if nv["ma"] == ma), None)


def _dp_theo_ma(gate: str, ma: str) -> Optional[Dict[str, Any]]:
    """DP trong danh mục, hoặc DP BẤT ĐỒNG «BD-<mã nhiệm vụ>» (tranh biện một đầu ra mà người chấm không đồng thuận —
    thẩm quyền theo DP đầu tiên của cổng, không bao giờ là DP bắt buộc)."""
    dp = next((dp for dp in DIEM_QUYET_DINH.get(gate, []) if dp["ma"] == ma), None)
    if dp is None and ma.startswith("BD-") and _nhiem_vu(gate, ma[3:]) is not None:
        dau = DIEM_QUYET_DINH[gate][0]
        dp = {"ma": ma, "cau_hoi": f"Đầu ra {ma[3:]} có đạt khi người chấm bất đồng?", "tham_quyen": dau["tham_quyen"],
              "bat_buoc": False}
    return dp


# ── Tiện ích ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def sha256_tep(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# 12/12/2026 (YC-21 — hòm việc quá giờ). Tóm tắt hội đồng đọc lại CÙNG một tệp hàng chục nghìn lần:
# đo `study_readiness.py --study hai-long-benh-nhan-C1a-BVQY175` 31 giây, trong đó 30 984 lần đọc tệp căn cứ
# chỉ để đếm dòng (`_kiem_can_cu`) và 18 455 lần đọc biên bản (`doc_bien_ban` được gọi lại cho MỖI biên bản
# xử lý ⇒ bậc hai) — mở tệp trong cây OneDrive tốn ~0,2 ms/lần ⇒ ~25 giây. Hòm việc (repo gốc) chờ
# study_readiness trên đường găng. Bộ đệm CHỈ bật trong một phép đo CHỈ ĐỌC (`_trong_bo_dem`: `tom_tat`,
# `tom_tat_cong`, `trach_nhiem`), sống đúng một lời gọi ngoài cùng, khoá theo (đường dẫn, mtime_ns, cỡ,
# inode) — tệp đổi giữa chừng ⇒ khoá đổi ⇒ đọc lại đĩa. Ngoài phạm vi đó mọi lần đọc vẫn đọc đĩa như cũ.
# ContextVar: luồng khác không thừa hưởng bộ đệm (an toàn khi chạy song song).
_BO_DEM_TEP: "contextvars.ContextVar[Optional[Dict[Tuple[Any, ...], Any]]]" = contextvars.ContextVar(
    "_bo_dem_tep_hoi_dong_cong", default=None)


@contextlib.contextmanager
def _bo_dem_doc_tep():
    """Bật bộ đệm đọc tệp cho phép đo đang chạy; lồng nhau thì dùng chung bộ đệm của lời gọi ngoài cùng."""
    if _BO_DEM_TEP.get() is not None:
        yield
        return
    moc = _BO_DEM_TEP.set({})
    try:
        yield
    finally:
        _BO_DEM_TEP.reset(moc)


def _trong_bo_dem(ham):
    """Bọc một phép đo CHỈ ĐỌC trong `_bo_dem_doc_tep` (không đổi chữ ký, kết quả hay ngoại lệ của hàm)."""
    @functools.wraps(ham)
    def boc(*a, **k):
        with _bo_dem_doc_tep():
            return ham(*a, **k)
    return boc


def _khoa_tep(loai: str, p: Path, *phu: Any) -> Tuple[Any, ...]:
    st = p.stat()
    return (loai, str(p), st.st_mtime_ns, st.st_size, st.st_ino, *phu)


def _doc_tep(p: Path, errors: str = "strict") -> str:
    """`p.read_text(encoding="utf-8", errors=errors)` — qua bộ đệm khi đang trong `_bo_dem_doc_tep`.
    Lỗi đọc/giải mã ném ra y như `read_text` (không nhớ kết quả lỗi)."""
    dem = _BO_DEM_TEP.get()
    if dem is None:
        return p.read_text(encoding="utf-8", errors=errors)
    khoa = _khoa_tep("van_ban", p, errors)
    if khoa not in dem:
        dem[khoa] = p.read_text(encoding="utf-8", errors=errors)
    return dem[khoa]


def _so_dong(p: Path) -> int:
    """Số dòng của tệp căn cứ (đọc utf-8, thay ký tự hỏng) — qua bộ đệm khi đang trong `_bo_dem_doc_tep`."""
    dem = _BO_DEM_TEP.get()
    if dem is None:
        return len(p.read_text(encoding="utf-8", errors="replace").splitlines())
    khoa = _khoa_tep("so_dong", p)
    if khoa not in dem:
        dem[khoa] = len(_doc_tep(p, "replace").splitlines())
    return dem[khoa]


def _co_noi_dung(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _tim_tep(duong: str, out_dir: Path, repo_root: Path) -> Optional[Path]:
    """Tệp căn cứ: tương đối thư mục đề tài trước, rồi gốc repo; không cho thoát ra ngoài hai gốc này."""
    if not duong or Path(duong).is_absolute() or ".." in Path(duong).parts:
        return None
    for goc in (out_dir, repo_root):
        p = (goc / duong).resolve()
        if p.is_file() and goc.resolve() in p.parents:
            return p
    return None


def _quet_pii(nhan: str, van_ban: Any, loi: List[str]) -> None:
    if not isinstance(van_ban, str):
        return
    van_ban = PII.che_ma_may(van_ban)  # DOI và mã băm không phải số điện thoại hay căn cước
    for ten, mau in CC._PII_PATTERNS:
        if mau.search(van_ban):
            loi.append(f"{nhan}: có mẫu định danh ({ten}) — biên bản KHÔNG được chứa PII")


def _kiem_can_cu(nhan: str, ds: Any, out_dir: Path, repo_root: Path, loi: List[str], kiem_tep: bool = True) -> None:
    if not isinstance(ds, list) or not ds:
        loi.append(f"{nhan}: thiếu căn cứ (cần ≥1: tệp:dòng · mã tiêu chí cổng · PMID · DOI · lệnh + kết quả)")
        return
    for i, cc in enumerate(ds, 1):
        if not isinstance(cc, dict) or cc.get("loai") not in LOAI_CAN_CU:
            loi.append(f"{nhan} căn cứ #{i}: loại phải thuộc {LOAI_CAN_CU}")
            continue
        loai, gia_tri = cc["loai"], str(cc.get("gia_tri") or "").strip()
        if loai == "tep" and not kiem_tep:
            continue  # biên bản CŨ: căn cứ trỏ bản tài liệu trước khi đổi — không đo lại dòng
        if loai == "tep":
            m = _TEP_RE.match(gia_tri)
            p = _tim_tep(m.group("duong"), out_dir, repo_root) if m else None
            if p is None:
                loi.append(f"{nhan} căn cứ #{i}: tệp «{gia_tri}» không tồn tại trong thư mục đề tài/repo")
            elif m.group("dau"):
                so_dong = _so_dong(p)
                dau, cuoi = int(m.group("dau")), int(m.group("cuoi") or m.group("dau"))
                if not (1 <= dau <= cuoi <= so_dong):
                    loi.append(f"{nhan} căn cứ #{i}: dòng {dau}–{cuoi} ngoài tệp ({so_dong} dòng)")
        elif loai == "tieu_chi" and not _TIEU_CHI_RE.match(gia_tri):
            loi.append(f"{nhan} căn cứ #{i}: mã tiêu chí «{gia_tri}» sai dạng (vd G4-AUTO-09, G4-HUMAN-04)")
        elif loai == "pmid" and not _PMID_RE.match(gia_tri):
            loi.append(f"{nhan} căn cứ #{i}: PMID «{gia_tri}» sai dạng")
        elif loai == "doi" and not _DOI_RE.match(gia_tri):
            loi.append(f"{nhan} căn cứ #{i}: DOI «{gia_tri}» sai dạng")
        elif loai == "lenh" and not (_co_noi_dung(gia_tri) and _co_noi_dung(cc.get("ket_qua"))):
            loi.append(f"{nhan} căn cứ #{i}: căn cứ «lệnh» phải có cả câu lệnh và đoạn kết quả («ket_qua»)")


# 10/10/2026 — BÀI HỌC HỆ THỐNG trong biên bản (bác sĩ: «mỗi lần họp đảm bảo hệ thống được hoàn thiện tự động tốt nhất
# từ vấn đề hệ thống, Agent và các điều phối»). Rubric RQ1–RQ8 + việc sửa nói về ĐẦU RA của một đề tài; lỗi nằm ở HỆ —
# công cụ/bộ chấm sai, tài liệu agent thiếu chỉ dẫn, điều phối giao sai, doctrine mâu thuẫn, quy trình hội đồng — thì
# người chấm/trọng tài ghi riêng ở `bai_hoc_he_thong` để vòng hoàn thiện sau họp sửa đúng chỗ (PR hệ thống) thay vì chỉ
# vá đầu ra. Không bắt buộc (họp không thấy lỗi hệ thì không ghi); đã ghi thì phải có đối tượng, vấn đề, căn cứ kiểm
# được.
PHAM_VI_BAI_HOC = ("cong_cu", "agent", "dieu_phoi", "doctrine", "quy_trinh_hoi_dong")


def _kiem_bai_hoc(nhan: str, ds: Any, out_dir: Path, repo_root: Path, loi: List[str], kiem_tep: bool = True) -> None:
    if ds is None:
        return
    if not isinstance(ds, list):
        loi.append(f"{nhan}.bai_hoc_he_thong phải là danh sách")
        return
    for i, b in enumerate(ds, 1):
        n = f"{nhan}.bai_hoc_he_thong #{i}"
        if not isinstance(b, dict):
            loi.append(f"{n}: mỗi bài học phải là đối tượng")
            continue
        if b.get("pham_vi") not in PHAM_VI_BAI_HOC:
            loi.append(f"{n}: pham_vi phải thuộc {PHAM_VI_BAI_HOC}")
        for k in ("doi_tuong", "van_de"):
            if not _co_noi_dung(b.get(k)):
                loi.append(f"{n}: thiếu {k} (đối tượng = tệp/agent/điều phối cụ thể; vấn đề = sai gì)")
        _quet_pii(n, " ".join(str(b.get(k) or "") for k in ("doi_tuong", "van_de", "de_xuat")), loi)
        _kiem_can_cu(n, b.get("can_cu"), out_dir, repo_root, loi, kiem_tep)


def _kiem_phat_hien(nhan: str, t: Dict[str, Any], bat_buoc: bool, out_dir: Path, repo_root: Path, loi: List[str],
                    kiem_tep: bool = True) -> None:
    """MỖI LỖI MỘT MỤC (28/12/2026). Trước đây một trục chỉ có một «nhan_xet»: nhiều lỗi dồn vào một ô, còn biên bản xử
    lý đóng theo «<người chấm>:<RQ>», nên sửa một lỗi là cả ô thành «đã xử lý» và lỗi còn lại trôi mất, trái luật «mọi
    lỗi nêu ra được sửa tại nguồn hoặc bác bằng căn cứ» (_HOI-DONG-CONG §1e). Nay lỗi nào cũng có câu sai, vì sao sai,
    khâu phải sửa; `viec_can_xu_ly` đòi đóng từng lỗi."""
    ds, can_sua = t.get("phat_hien"), t.get("muc") in ("can_sua", "loi_do")
    if ds is None or ds == []:
        if bat_buoc and can_sua:
            loi.append(f"{nhan}: mức {t.get('muc')} phải tách từng lỗi ở phat_hien (trich, vi_sao_sai, khau_goc), "
                       "không gộp nhiều lỗi vào một nhận xét")
        return
    if not isinstance(ds, list):
        loi.append(f"{nhan}.phat_hien phải là danh sách")
        return
    if not can_sua:
        loi.append(f"{nhan}: mức {t.get('muc')} mà còn phat_hien (có lỗi thì mức phải là can_sua hoặc loi_do)")
    for i, x in enumerate(ds, 1):
        n = f"{nhan} lỗi #{i}"
        if not isinstance(x, dict):
            loi.append(f"{n}: mỗi lỗi phải là đối tượng")
            continue
        for k, y in (("trich", "câu sai chép nguyên văn, hoặc «thiếu: …»"), ("vi_sao_sai", "sai theo lẽ gì")):
            if not _co_noi_dung(x.get(k)):
                loi.append(f"{n}: thiếu {k} ({y})")
        if x.get("khau_goc") not in CONG:
            loi.append(f"{n}: khau_goc phải là cổng nơi sửa ({CONG[0]}–{CONG[-1]})")
        _quet_pii(n, " ".join(str(x.get(k) or "") for k in ("trich", "vi_sao_sai", "de_xuat")), loi)
        if x.get("can_cu"):
            _kiem_can_cu(n, x["can_cu"], out_dir, repo_root, loi, kiem_tep)


def _bam_tai_lieu(tai_lieu: Any, out_dir: Path, loi: List[str]) -> List[Dict[str, str]]:
    ra: List[Dict[str, str]] = []
    if not isinstance(tai_lieu, list) or not tai_lieu:
        loi.append("tai_lieu_xet: cần ≥1 tài liệu được xét (đường dẫn tương đối thư mục đề tài)")
        return ra
    for duong in tai_lieu:
        ten = duong.get("duong_dan") if isinstance(duong, dict) else duong
        p = _tim_tep(str(ten or ""), out_dir, out_dir)
        if p is None:
            loi.append(f"tai_lieu_xet: «{ten}» không có trong thư mục đề tài")
            continue
        ra.append({"duong_dan": str(ten), "sha256": sha256_tep(p)})
    return ra


# ── Kiểm luật biên bản ───────────────────────────────────────────────────────────────────────────────────────────────

def _kiem_danh_gia(bb: Dict[str, Any], gate: str, out_dir: Path, repo_root: Path, loi: List[str],
                   kiem_tep: bool = True) -> Dict[str, Any]:
    dau_ra = bb.get("dau_ra") if isinstance(bb.get("dau_ra"), dict) else {}
    nv = _nhiem_vu(gate, str(dau_ra.get("ma_nhiem_vu") or ""))
    if nv is None:
        loi.append(f"dau_ra.ma_nhiem_vu «{dau_ra.get('ma_nhiem_vu')}» không thuộc danh mục nhiệm vụ của {gate}")
        return {}
    tac_gia = dau_ra.get("tac_gia")
    if tac_gia != nv["agent"]:
        loi.append(f"dau_ra.tac_gia «{tac_gia}» khác agent chuyên trách {nv['ma']} («{nv['agent']}»)")
    danh_gia = bb.get("danh_gia")
    if not isinstance(danh_gia, list) or len(danh_gia) < 2:
        loi.append("danh_gia: cần ≥2 người chấm (≥1 chuyên môn theo ma trận + giám khảo độc lập)")
        return {}
    nguoi = [d.get("nguoi_cham") for d in danh_gia if isinstance(d, dict)]
    if len(set(nguoi)) != len(nguoi):
        loi.append("danh_gia: một agent chấm hai lần")
    if tac_gia in nguoi:
        loi.append(f"danh_gia: tác giả «{tac_gia}» không được tự chấm đầu ra của mình")
    if not any(isinstance(d, dict) and d.get("vai") == "chuyen_mon" and d.get("nguoi_cham") in nv["cham_chuyen_mon"]
               for d in danh_gia):
        loi.append(f"danh_gia: thiếu người chấm chuyên môn theo ma trận {nv['ma']} "
                   f"({', '.join(nv['cham_chuyen_mon'])})")
    if not any(isinstance(d, dict) and d.get("vai") == "giam_khao" and d.get("nguoi_cham") == GIAM_KHAO
               for d in danh_gia):
        loi.append(f"danh_gia: thiếu giám khảo độc lập «{GIAM_KHAO}» (vai giam_khao)")
    ket: List[str] = []
    for d in danh_gia:
        if not isinstance(d, dict):
            loi.append("danh_gia: mỗi mục phải là đối tượng")
            continue
        ai = d.get("nguoi_cham")
        if d.get("vai") not in VAI_CHAM:
            loi.append(f"{ai}: vai phải thuộc {VAI_CHAM}")
        _kiem_bai_hoc(str(ai), d.get("bai_hoc_he_thong"), out_dir, repo_root, loi, kiem_tep)
        tieu_chi = {t.get("ma"): t for t in (d.get("tieu_chi") or []) if isinstance(t, dict)}
        thieu = [ma for ma in RUBRIC if ma not in tieu_chi]
        if thieu:
            loi.append(f"{ai}: chưa chấm {', '.join(thieu)} (rubric đủ RQ1–RQ8; trục không áp dụng ghi khong_ap_dung)")
        do_tang_0 = False
        co_do = co_sua = False
        for ma, t in tieu_chi.items():
            if ma not in RUBRIC:
                loi.append(f"{ai}: mã rubric lạ «{ma}»")
                continue
            muc = t.get("muc")
            if muc not in MUC:
                loi.append(f"{ai} {ma}: mức phải thuộc {MUC}")
                continue
            _quet_pii(f"{ai} {ma}", t.get("nhan_xet"), loi)
            if muc in ("can_sua", "loi_do"):
                _kiem_can_cu(f"{ai} {ma}", t.get("can_cu"), out_dir, repo_root, loi, kiem_tep)
                if not _co_noi_dung(t.get("nhan_xet")):
                    loi.append(f"{ai} {ma}: mức {muc} phải kèm nhận xét")
            _kiem_phat_hien(f"{ai} {ma}", t, bb.get("schema") in SCHEMA_TACH_LOI, out_dir, repo_root, loi, kiem_tep)
            if muc == "khong_ap_dung" and not _co_noi_dung(t.get("nhan_xet")):
                loi.append(f"{ai} {ma}: khong_ap_dung phải nêu lý do")
            co_do = co_do or muc == "loi_do"
            co_sua = co_sua or muc == "can_sua"
            do_tang_0 = do_tang_0 or (muc == "loi_do" and ma in RUBRIC_TANG_0)
        kl = d.get("ket_luan")
        if kl not in KET_LUAN_DANH_GIA:
            loi.append(f"{ai}: kết luận phải thuộc {KET_LUAN_DANH_GIA}")
            continue
        if do_tang_0 and kl != "tra_ve_sua":
            loi.append(f"{ai}: có lỗi đỏ ở RQ3/RQ6/RQ7 (tầng 0) ⇒ kết luận bắt buộc tra_ve_sua")
        if co_do and kl == "dat":
            loi.append(f"{ai}: còn lỗi đỏ mà kết luận «dat»")
        if co_sua and kl == "dat":
            loi.append(f"{ai}: còn mục cần sửa mà kết luận «dat» (dùng dat_co_luu_y hoặc tra_ve_sua)")
        ket.append(kl)
    qua = {k != "tra_ve_sua" for k in ket}
    return {"dong_thuan": len(qua) == 1, "ket_luan_chung": (None if len(qua) != 1
                                                            else ("qua" if qua == {True} else "tra_ve_sua"))}


def _kiem_tranh_bien(bb: Dict[str, Any], gate: str, out_dir: Path, repo_root: Path, loi: List[str],
                     kiem_tep: bool = True) -> Dict[str, Any]:
    dp_bb = bb.get("diem_quyet_dinh") if isinstance(bb.get("diem_quyet_dinh"), dict) else {}
    dp = _dp_theo_ma(gate, str(dp_bb.get("ma") or ""))
    if dp is None:
        loi.append(f"diem_quyet_dinh.ma «{dp_bb.get('ma')}» không thuộc danh mục của {gate} (hoặc BD-<mã nhiệm vụ>)")
    elif dp["ma"].startswith("BD-") and not _co_noi_dung(bb.get("nguon_bat_dong")):
        loi.append("tranh biện bất đồng (BD-…) phải trỏ nguon_bat_dong = id biên bản đánh giá chéo")
    che_do = bb.get("che_do")
    if che_do not in CHE_DO:
        loi.append(f"che_do phải thuộc {CHE_DO}")
    vai = bb.get("vai") if isinstance(bb.get("vai"), dict) else {}
    de_xuat, phan_bien, trong_tai = vai.get("de_xuat"), vai.get("phan_bien"), vai.get("trong_tai")
    if de_xuat != dieu_phoi_cong(gate):
        loi.append(f"vai.de_xuat phải là điều phối cổng «{dieu_phoi_cong(gate)}»")
    if phan_bien != PHAN_BIEN:
        loi.append(f"vai.phan_bien phải là «{PHAN_BIEN}»")
    if trong_tai != TRONG_TAI:
        loi.append(f"vai.trong_tai phải là «{TRONG_TAI}» với che_do={che_do}")
    if len({de_xuat, phan_bien, trong_tai}) != 3:
        loi.append("vai: đề xuất, phản biện, trọng tài phải là ba agent khác nhau")
    if not _co_noi_dung(bb.get("ket_luan_de_xuat")):
        loi.append("ket_luan_de_xuat: điều phối cổng phải nêu kết luận dự kiến đem ra tranh biện")
    _quet_pii("ket_luan_de_xuat", bb.get("ket_luan_de_xuat"), loi)
    if isinstance(bb.get("ket_luan_de_xuat"), str) and _VUOT_THAM_QUYEN_RE.search(bb["ket_luan_de_xuat"]):
        loi.append("ket_luan_de_xuat: tự tuyên bố trạng thái thuộc thẩm quyền người (ký/duyệt/khoá/PASS)")

    vong = bb.get("vong")
    phan_doi: Dict[str, Dict[str, Any]] = {}
    luan_de_xuat: set = set()
    if not isinstance(vong, list) or not vong:
        loi.append("vong: cần ≥1 vòng (đề xuất rồi phản biện)")
        vong = []
    so_vong = {v.get("so") for v in vong if isinstance(v, dict)}
    if so_vong and (max(so_vong) > MAX_VONG or min(so_vong) < 1):
        loi.append(f"vong: số vòng phải trong 1..{MAX_VONG} (trần chi phí, chống cãi vòng)")
    for so in sorted(s for s in so_vong if isinstance(s, int)):
        ben = [v.get("ben") for v in vong if isinstance(v, dict) and v.get("so") == so]
        if ben != ["de_xuat", "phan_bien"]:
            loi.append(f"vòng {so}: phải đúng thứ tự đề xuất rồi phản biện (thấy {ben})")
    for v in vong:
        if not isinstance(v, dict):
            continue
        for ld in v.get("luan_diem") or []:
            if not isinstance(ld, dict) or not _co_noi_dung(ld.get("ma")):
                loi.append(f"vòng {v.get('so')}: luận điểm thiếu mã")
                continue
            nhan = f"vòng {v.get('so')} {v.get('ben')} {ld['ma']}"
            _quet_pii(nhan, ld.get("noi_dung"), loi)
            if not _co_noi_dung(ld.get("noi_dung")):
                loi.append(f"{nhan}: thiếu nội dung")
            if not ld.get("nhuong"):
                _kiem_can_cu(nhan, ld.get("can_cu"), out_dir, repo_root, loi, kiem_tep)
            if v.get("ben") == "phan_bien":
                if ld["ma"] in phan_doi:
                    loi.append(f"{nhan}: trùng mã phản đối")
                phan_doi[ld["ma"]] = ld
            else:
                luan_de_xuat.add(ld["ma"])
    if not phan_doi:
        loi.append("vong: phản biện chưa nêu luận điểm nào (nhường toàn bộ thì vẫn ghi luận điểm nhuong=true)")

    pq = bb.get("phan_quyet") if isinstance(bb.get("phan_quyet"), dict) else {}
    _kiem_bai_hoc("phan_quyet", pq.get("bai_hoc_he_thong"), out_dir, repo_root, loi, kiem_tep)
    if pq.get("trong_tai") != trong_tai:
        loi.append("phan_quyet.trong_tai phải đúng trọng tài của biên bản")
    tung = {p.get("ma"): p for p in (pq.get("tung_luan_diem") or []) if isinstance(p, dict)}
    for ma in phan_doi:
        p = tung.get(ma)
        if p is None:
            loi.append(f"phan_quyet: trọng tài chưa phán phản đối {ma}")
            continue
        if p.get("ket") not in PHAN_QUYET:
            loi.append(f"phan_quyet {ma}: kết phải thuộc {PHAN_QUYET}")
        if not _co_noi_dung(p.get("ly_do")):
            loi.append(f"phan_quyet {ma}: thiếu lý do")
        _quet_pii(f"phan_quyet {ma}", p.get("ly_do"), loi)
    la = [ma for ma in tung if ma not in phan_doi]
    if la:
        loi.append(f"phan_quyet: phán luận điểm không có trong phần phản biện ({', '.join(map(str, la))})")
    ket_qua = pq.get("ket_qua")
    if ket_qua not in KET_QUA_TRANH_BIEN:
        loi.append(f"phan_quyet.ket_qua phải thuộc {KET_QUA_TRANH_BIEN}")
    chap_nhan = [ma for ma, p in tung.items() if p.get("ket") == "chap_nhan" and not phan_doi.get(ma, {}).get("nhuong")]
    if chap_nhan and ket_qua == "giu_ket_luan":
        loi.append(f"phan_quyet: đã chấp nhận phản đối {', '.join(chap_nhan)} thì không được giữ nguyên kết luận "
                   "(sửa kết luận hoặc chuyển bác sĩ)")
    viec_sua = pq.get("viec_sua") or []
    chuyen = pq.get("chuyen_bac_si") or []
    if ket_qua == "sua_ket_luan" and not viec_sua:
        loi.append("phan_quyet: sua_ket_luan phải liệt kê viec_sua")
    if ket_qua == "chuyen_bac_si":
        if not chuyen:
            loi.append("phan_quyet: chuyen_bac_si phải nêu vấn đề + vì sao thuộc thẩm quyền người")
        for i, c in enumerate(chuyen, 1):
            if not (isinstance(c, dict) and _co_noi_dung(c.get("van_de")) and _co_noi_dung(c.get("vi_sao"))):
                loi.append(f"phan_quyet chuyen_bac_si #{i}: cần van_de + vi_sao")
                continue
            _quet_pii(f"chuyen_bac_si #{i} van_de", c.get("van_de"), loi)
            _quet_pii(f"chuyen_bac_si #{i} vi_sao", c.get("vi_sao"), loi)
    for i, s in enumerate(viec_sua, 1):
        _quet_pii(f"viec_sua #{i}", s if isinstance(s, str) else json.dumps(s, ensure_ascii=False), loi)
    # 06/10/2026 — bác sĩ quyết: hội đồng là TƯ VẤN và phải ĐƯA RA GIẢI PHÁP TỐT NHẤT cho từng điểm quyết định (không
    # chỉ phán giữ/sửa/chuyển): một phương án khuyến nghị cụ thể có căn cứ kiểm được; sửa kết luận hay chuyển bác sĩ thì
    # cân nhắc ≥1 phương án khác kèm lý do không chọn. Giải pháp là KHUYẾN NGHỊ — người có thẩm quyền chọn và ký.
    gp = pq.get("giai_phap_tot_nhat")
    if not isinstance(gp, dict):
        loi.append("phan_quyet.giai_phap_tot_nhat: trọng tài phải nêu GIẢI PHÁP TỐT NHẤT (phuong_an + can_cu)")
        gp = {}
    elif not _co_noi_dung(gp.get("phuong_an")):
        loi.append("giai_phap_tot_nhat: thiếu phuong_an (khuyến nghị cụ thể, làm được)")
    else:
        _quet_pii("giai_phap_tot_nhat", gp.get("phuong_an"), loi)
        if _VUOT_THAM_QUYEN_RE.search(str(gp["phuong_an"])):
            loi.append("giai_phap_tot_nhat: tự tuyên bố trạng thái thuộc thẩm quyền người — giải pháp chỉ là "
                       "KHUYẾN NGHỊ")
    if gp:
        _kiem_can_cu("giai_phap_tot_nhat", gp.get("can_cu"), out_dir, repo_root, loi, kiem_tep)
        khac = gp.get("phuong_an_khac") or []
        khac = khac if isinstance(khac, list) else [khac]
        if ket_qua in ("sua_ket_luan", "chuyen_bac_si") and not khac:
            loi.append("giai_phap_tot_nhat: sửa kết luận/chuyển bác sĩ thì phải nêu ≥1 phuong_an_khac đã cân nhắc kèm "
                       "vi_sao_khong_chon")
        for i, k in enumerate(khac, 1):
            if not (isinstance(k, dict) and _co_noi_dung(k.get("phuong_an"))
                    and _co_noi_dung(k.get("vi_sao_khong_chon"))):
                loi.append(f"giai_phap_tot_nhat.phuong_an_khac #{i}: cần phuong_an + vi_sao_khong_chon")
                continue
            _quet_pii(f"phuong_an_khac #{i}", f"{k['phuong_an']} {k['vi_sao_khong_chon']}", loi)
    kl_cuoi = pq.get("ket_luan_cuoi")
    if not _co_noi_dung(kl_cuoi):
        loi.append("phan_quyet.ket_luan_cuoi: thiếu kết luận cuối")
    else:
        _quet_pii("ket_luan_cuoi", kl_cuoi, loi)
        if _VUOT_THAM_QUYEN_RE.search(kl_cuoi):
            loi.append("ket_luan_cuoi: tự tuyên bố trạng thái thuộc thẩm quyền người (ký/duyệt/khoá/PASS) — trọng "
                       "tài chỉ đề xuất; cổng do bộ chấm + chữ ký người")
    return {"ket_qua": ket_qua, "dp": dp_bb.get("ma"), "bat_buoc": bool(dp and dp["bat_buoc"]),
            "tham_quyen": dp["tham_quyen"] if dp else None, "nguon_bat_dong": bb.get("nguon_bat_dong"),
            "giai_phap": gp.get("phuong_an")}


LOAI_XU_LY = "xu_ly_viec_sua"
CACH_XU_LY = ("da_sua", "chuyen_pi", "khong_sua_co_ly_do")


def _giai_mau_can_cu(bb: Dict[str, Any], out_dir: Path, repo_root: Path, loi: List[str]) -> None:
    """Căn cứ «tep» của biên bản xử lý khai bằng NỘI DUNG thay số dòng (26/10/2026, lượt sửa C1a G1).

    Vì sao: biên bản xử lý chỉ ghi được SAU lần sinh lại cuối cùng của tài liệu (biên bản băm tài liệu); số dòng soạn
    trước sẽ trôi. Khoá «mau» = chuỗi phải CÓ trong tệp ⇒ lúc ghi điền «tệp:dòng» của dòng đầu tiên khớp; «khong_chua» =
    chuỗi phải KHÔNG còn trong tệp. Không đạt ⇒ lỗi (việc khai «đã sửa» chưa thật sự có trong tài liệu ⇒ không ghi gì).
    So khớp chuỗi con, không regex."""
    for i, v in enumerate(bb.get("viec") or [], 1):
        for j, cc in enumerate((v.get("can_cu") or []) if isinstance(v, dict) else [], 1):
            if not (isinstance(cc, dict) and cc.get("loai") == "tep" and (cc.get("mau") or cc.get("khong_chua"))):
                continue
            duong = str(cc.get("gia_tri") or "").split(":")[0].strip()
            tep = _tim_tep(duong, out_dir, repo_root)
            if tep is None:
                loi.append(f"viec[{i}] căn cứ #{j}: tệp «{duong}» không tồn tại trong thư mục đề tài/repo")
                continue
            dong = tep.read_text(encoding="utf-8", errors="replace").splitlines()
            if cc.get("khong_chua") and any(str(cc["khong_chua"]) in d for d in dong):
                loi.append(f"viec[{i}] căn cứ #{j}: «{str(cc['khong_chua'])[:60]}» VẪN còn trong {duong}")
            if cc.get("mau"):
                n = next((k for k, d in enumerate(dong, 1) if str(cc["mau"]) in d), 0)
                if n:
                    cc["gia_tri"] = f"{duong}:{n}"
                else:
                    loi.append(f"viec[{i}] căn cứ #{j}: mẫu «{str(cc['mau'])[:60]}» không có trong {duong} — việc "
                               "khai đã sửa chưa thật sự có trong tài liệu")


def viec_can_xu_ly(goc: Dict[str, Any]) -> List[str]:
    """Mã các việc mà một biên bản giao — đánh giá chéo: «<người chấm>:<RQ>:<n>» cho từng lỗi đã tách ở `phat_hien`,
    biên bản cũ chưa tách thì «<người chấm>:<RQ>» cho mọi tiêu chí chưa «đạt»; tranh biện: «viec_sua:<n>» theo
    `phan_quyet.viec_sua`. Biên bản xử lý phải phủ ĐỦ danh sách này."""
    if goc.get("loai") == "danh_gia_cheo":
        return [m for d in goc.get("danh_gia") or [] if isinstance(d, dict)
                for t in d.get("tieu_chi") or [] if isinstance(t, dict) and t.get("muc") in ("can_sua", "loi_do")
                for ma in [f"{d.get('nguoi_cham')}:{t.get('ma')}"]
                for m in ([f"{ma}:{i}" for i, _ in enumerate(t.get("phat_hien") or [], 1)] or [ma])]
    if goc.get("loai") == "tranh_bien":
        return [f"viec_sua:{i}" for i, _ in enumerate((goc.get("phan_quyet") or {}).get("viec_sua") or [], 1)]
    return []


def _kiem_xu_ly(bb: Dict[str, Any], gate: str, out_dir: Path, loi: List[str]) -> Dict[str, Any]:
    """BIÊN BẢN XỬ LÝ VIỆC SỬA (17/10/2026 — bác sĩ: «đã họp và tốn token với lần họp vừa rồi»).

    Vì sao: biên bản gắn SHA-256 tài liệu; agent làm đúng việc hội đồng giao thì tài liệu đổi ⇒ biên bản thành «cũ» ⇒ hồ
    sơ cổng đòi họp lại toàn bộ (C1a G0: 4,2–8,7 triệu token) dù thay đổi CHÍNH LÀ thực hiện biên bản. Biên bản xử lý
    ghi (0 agent) từng việc của biên bản gốc đã được xử lý thế nào, kèm căn cứ kiểm được, và băm tài liệu SAU khi
    sửa. Nó KHÔNG phải đánh giá độc lập: biên bản gốc «qua» giữ hiệu lực; gốc «trả về sửa/bất đồng» chỉ thành
    «đã sửa — chờ chấm lại» (không bao giờ tự thành «qua»)."""
    goc_id = str(bb.get("bien_ban_goc") or "")
    goc = next((b for b in doc_bien_ban(out_dir, gate) if b.get("id") == goc_id and not b.get("_hong")), None)
    if goc is None or goc.get("loai") not in ("danh_gia_cheo", "tranh_bien"):
        loi.append(f"bien_ban_goc «{goc_id}»: không có biên bản đánh giá chéo/tranh biện này ở cổng {gate}")
        return {}
    viec = bb.get("viec")
    if not isinstance(viec, list) or not viec:
        loi.append("viec: phải là danh sách ≥ 1 mục")
        viec = []
    da_phu = set()
    for i, v in enumerate(viec, 1):
        if not isinstance(v, dict):
            loi.append(f"viec[{i}]: không phải object")
            continue
        da_phu.add(str(v.get("nguon") or ""))
        cach = v.get("cach_xu_ly")
        if cach not in CACH_XU_LY:
            loi.append(f"viec[{i}].cach_xu_ly phải ∈ {CACH_XU_LY}")
        mo_ta = str(v.get("mo_ta") or "").strip()
        if not mo_ta:
            loi.append(f"viec[{i}]: thiếu mo_ta")
        elif _VUOT_THAM_QUYEN_RE.search(mo_ta):
            loi.append(f"viec[{i}].mo_ta tự tuyên bố trạng thái thuộc thẩm quyền người (ký/duyệt/khoá/PASS)")
        if cach == "chuyen_pi":
            if not str(v.get("noi_trinh_pi") or "").strip():
                loi.append(f"viec[{i}]: chuyển PI phải ghi noi_trinh_pi (PI đọc ở đâu, quyết ở đâu)")
        elif not (isinstance(v.get("can_cu"), list) and v["can_cu"]):
            loi.append(f"viec[{i}]: cần can_cu kiểm được (tệp:dòng · lệnh + kết quả · commit · PMID/DOI)")
    thieu = [m for m in viec_can_xu_ly(goc) if m not in da_phu]
    if thieu:
        loi.append(f"chưa xử lý {len(thieu)} việc của biên bản gốc {goc_id}: {', '.join(thieu[:6])}")
    if not str(bb.get("nguoi_ghi") or "").strip():
        loi.append("nguoi_ghi: ai ghi biên bản xử lý (điều phối cổng / agent nhiệm vụ — không phải người chấm độc lập)")
    _quet_pii("biên bản xử lý", bb.get("viec"), loi)
    tom_goc = kiem_bien_ban(goc, out_dir, kiem_bam=False, ap_xu_ly=False)["tom_tat"]
    ma = ((goc.get("dau_ra") or {}).get("ma_nhiem_vu") if goc["loai"] == "danh_gia_cheo" else tom_goc.get("dp"))
    return {"bien_ban_goc": goc_id, "loai_goc": goc["loai"], "ma": ma, "so_viec": len(viec),
            "ket_luan_goc": tom_goc.get("ket_luan_chung") or tom_goc.get("ket_qua")}


def xu_ly_hieu_luc(out_dir: Path, gate: str) -> Dict[str, str]:
    """{id biên bản gốc: id biên bản xử lý} — chỉ biên bản xử lý HỢP LỆ và CÒN HIỆU LỰC (tài liệu chưa đổi sau khi
    ghi)."""
    ra: Dict[str, Tuple[str, Any]] = {}
    for bb in doc_bien_ban(out_dir, gate):
        if bb.get("_hong") or bb.get("loai") != LOAI_XU_LY:
            continue
        kq = kiem_bien_ban(bb, out_dir, ap_xu_ly=False)
        if not kq["hop_le"] or kq["cu"]:
            continue
        goc = str(bb.get("bien_ban_goc"))
        moc = _moc_thoi_gian(bb.get("thoi_diem"))
        if goc not in ra or moc >= ra[goc][1]:
            ra[goc] = (str(bb.get("id")), moc)
    return {g: v[0] for g, v in ra.items()}


def ghi_lai_xu_ly(study: str, gate: str, out_dir: Path, repo_root: Optional[Path] = None,
                  *, ap_dung: bool = False) -> List[Dict[str, Any]]:
    """GHI LẠI biên bản xử lý đã «cũ» CHỈ vì `<cổng>_checkpoint.json` đổi (26/10/2026, lượt sửa C1a).

    Vì sao: PI xác nhận lại một cổng ⇒ checkpoint ghi trạng thái/dấu vân tay mới ⇒ biên bản xử lý băm checkpoint đó
    thành «cũ» ⇒ hồ sơ đòi họp lại dù NỘI DUNG tài liệu không đổi (đo trên bản sao C1a: sau nút Chot G0, bốn biên bản
    G0 cũ chỉ vì trường dấu vân tay trong G0_checkpoint.json). Chỉ ghi lại khi MỌI tài liệu đổi là checkpoint của cổng;
    tài liệu nội dung (.md, tổng hợp, study_meta, SAP…) đổi ⇒ không ghi lại — phải soạn biên bản xử lý mới có căn cứ.
    Lấy biên bản xử lý MỚI NHẤT của mỗi gốc; gốc đã có biên bản xử lý còn hiệu lực ⇒ bỏ. Chạy khô mặc định."""
    out_dir = Path(out_dir)
    tep_cp = f"{gate}_checkpoint.json"
    moi_nhat: Dict[str, Dict[str, Any]] = {}
    for bb in doc_bien_ban(out_dir, gate):
        if bb.get("_hong") or bb.get("loai") != LOAI_XU_LY:
            continue
        goc = str(bb.get("bien_ban_goc"))
        if goc not in moi_nhat or _moc_thoi_gian(bb.get("thoi_diem")) >= _moc_thoi_gian(moi_nhat[goc].get("thoi_diem")):
            moi_nhat[goc] = bb
    ra: List[Dict[str, Any]] = []
    for goc, bb in sorted(moi_nhat.items()):
        if goc in xu_ly_hieu_luc(out_dir, gate):
            continue
        kq = kiem_bien_ban(bb, out_dir, repo_root, ap_xu_ly=False)
        if not kq["cu"]:
            continue
        muc: Dict[str, Any] = {"id": bb.get("id"), "bien_ban_goc": goc, "tai_lieu_doi": kq["cu"]}
        if any(Path(str(x)).name != tep_cp for x in kq["cu"]):
            muc["ket"] = "bo_qua — tài liệu nội dung đổi: cần biên bản xử lý mới có căn cứ"
        elif not ap_dung:
            muc["ket"] = "se_ghi_lai (chạy khô — thêm --ap-dung để ghi)"
        else:
            nhap = {k: bb[k] for k in ("loai", "bien_ban_goc", "nguoi_ghi", "viec") if k in bb}
            nhap["ghi_chu"] = (f"Ghi lại {bb.get('id')}: chỉ {tep_cp} đổi (người có thẩm quyền xác nhận lại "
                               "cổng) — nội dung xử lý giữ nguyên.")
            p, kq2 = ghi_bien_ban(study, gate, nhap, out_dir, repo_root)
            muc["ket"] = f"da_ghi {p.name}" if p else "loi: " + "; ".join(kq2["loi"][:3])
        ra.append(muc)
    return ra


def kiem_bien_ban(bb: Dict[str, Any], out_dir: Path, repo_root: Optional[Path] = None,
                  *, kiem_bam: bool = True, ap_xu_ly: bool = True) -> Dict[str, Any]:
    """Kiểm MỘT biên bản (nháp hoặc đã ghi). Trả {hop_le, loi, cu, tom_tat}. `kiem_bam`: so băm tài liệu đã ghi —
    tài liệu đã đổi ⇒ biên bản CŨ: vẫn kiểm cấu trúc/thẩm quyền/PII (bắt sửa tay biên bản) nhưng KHÔNG đo lại dòng
    của căn cứ tệp (chúng trỏ bản trước khi đổi — báo «hỏng» ở đây là đỏ giả)."""
    repo_root = Path(repo_root) if repo_root else BASE
    out_dir = Path(out_dir)
    loi: List[str] = []
    gate = bb.get("gate")
    if gate not in CONG:
        loi.append(f"gate phải thuộc {CONG}")
        return {"hop_le": False, "loi": loi, "cu": [], "tom_tat": {}}
    cu: List[str] = []
    if kiem_bam:
        for tl in bb.get("tai_lieu_xet") or []:
            p = _tim_tep(str(tl.get("duong_dan") or ""), out_dir, out_dir) if isinstance(tl, dict) else None
            if p is None:
                cu.append(f"{tl.get('duong_dan') if isinstance(tl, dict) else tl} (đã mất)")
            elif tl.get("sha256") != sha256_tep(p):
                cu.append(str(tl.get("duong_dan")))
    loai = bb.get("loai")
    if loai == "danh_gia_cheo":
        tom = _kiem_danh_gia(bb, gate, out_dir, repo_root, loi, kiem_tep=not cu)
    elif loai == "tranh_bien":
        tom = _kiem_tranh_bien(bb, gate, out_dir, repo_root, loi, kiem_tep=not cu)
    elif loai == LOAI_XU_LY:
        tom = _kiem_xu_ly(bb, gate, out_dir, loi)
    else:
        loi.append(f"loai phải là danh_gia_cheo, tranh_bien hoặc {LOAI_XU_LY}")
        tom = {}
    # 17/10/2026: biên bản CŨ vì tài liệu đổi để THỰC HIỆN chính nó — có biên bản xử lý còn hiệu lực ⇒ không còn «cũ».
    if cu and ap_xu_ly and not loi and loai in ("danh_gia_cheo", "tranh_bien"):
        xl = xu_ly_hieu_luc(out_dir, gate).get(str(bb.get("id")))
        if xl:
            tom = {**tom, "xu_ly": xl, "tai_lieu_doi_sau_hop": cu}
            if loai == "danh_gia_cheo" and tom.get("ket_luan_chung") != "qua":
                tom["ket_luan_chung"] = "da_sua_cho_cham_lai"
            if loai == "tranh_bien":
                tom["viec_sua_da_xu_ly"] = True
            cu = []
    return {"hop_le": not loi, "loi": loi, "cu": cu, "tom_tat": tom}


# ── Ghi / đọc biên bản ───────────────────────────────────────────────────────────────────────────────────────────────

def thu_muc_bien_ban(out_dir: Path, gate: Optional[str] = None) -> Path:
    d = Path(out_dir) / THU_MUC
    return d / gate if gate else d


def _moc_thoi_gian(v: Any) -> Tuple[int, float, str]:
    """Khoá sắp xếp theo MỐC THỜI GIAN thật (so datetime, không so chuỗi — bản cũ/mới lệch độ chính xác giây/micro giây
    và múi giờ); chuỗi không đọc được xếp trước."""
    try:
        return (1, datetime.fromisoformat(str(v)).timestamp(), str(v))
    except (TypeError, ValueError):
        return (0, 0.0, str(v))


def _sau_moc_moi_nhat(t: datetime, out_dir: Path, gate: str) -> datetime:
    """Mốc ≥ t và LỚN HƠN HẲN mọi «thoi_diem» đọc được của biên bản cổng này ⇒ thứ tự GHI = thứ tự thời gian.

    07/10/2026: đồng hồ hệ thống trên Windows với Python < 3.13 chỉ nhảy ~15,6 ms một nấc (GetSystemTimeAsFileTime) —
    hai biên bản ghi liền nhau có thể TRÙNG cả micro giây, khi đó «mới nhất» lại rơi về đuôi băm của tên tệp. Mốc trùng
    hoặc lùi (lệch đồng hồ giữa hai máy) ⇒ lấy mốc mới nhất + 1 micro giây. Chuỗi không đọc được thì bỏ qua."""
    cu = []
    for bb in doc_bien_ban(out_dir, gate):
        try:
            cu.append(datetime.fromisoformat(str(bb.get("thoi_diem"))).astimezone())
        except (TypeError, ValueError):
            continue
    moi_nhat = max(cu, default=None)
    if moi_nhat is not None and t <= moi_nhat:
        return (moi_nhat + timedelta(microseconds=1)).astimezone()
    return t


def ghi_bien_ban(study: str, gate: str, nhap: Dict[str, Any], out_dir: Path, repo_root: Optional[Path] = None,
                 *, bay_gio: Optional[datetime] = None) -> Tuple[Optional[Path], Dict[str, Any]]:
    """Kiểm biên bản nháp, gắn SHA-256 tài liệu được xét, ghi JSON + MD. Vi phạm ⇒ KHÔNG ghi gì."""
    bb = dict(nhap)
    bb["schema"], bb["study"], bb["gate"] = SCHEMA, study, gate
    loi_tl: List[str] = []
    nguon_tl = bb.get("tai_lieu_xet")
    if bb.get("loai") == "danh_gia_cheo" and not nguon_tl and isinstance(bb.get("dau_ra"), dict):
        nguon_tl = bb["dau_ra"].get("tai_lieu")
    if bb.get("loai") == LOAI_XU_LY and not nguon_tl:
        # Băm LẠI đúng các tài liệu biên bản gốc đã xét — bản SAU khi sửa.
        goc = next((b for b in doc_bien_ban(Path(out_dir), gate) if b.get("id") == bb.get("bien_ban_goc")), {})
        nguon_tl = [t.get("duong_dan") for t in goc.get("tai_lieu_xet") or [] if isinstance(t, dict)]
    bb["tai_lieu_xet"] = _bam_tai_lieu(nguon_tl, Path(out_dir), loi_tl)
    if bb.get("loai") == LOAI_XU_LY:
        _giai_mau_can_cu(bb, Path(out_dir), Path(repo_root) if repo_root else BASE, loi_tl)
    kq = kiem_bien_ban(bb, out_dir, repo_root, kiem_bam=False)
    kq["loi"] = loi_tl + kq["loi"]
    if bb.get("loai") == LOAI_XU_LY and not kq["loi"] and kq["tom_tat"].get("loai_goc") == "danh_gia_cheo":
        # Sửa xong thì kiểm máy cấp nhiệm vụ phải SẠCH — không ghi «đã xử lý» trên đầu ra còn lỗi máy bắt được.
        kiem = KIEM_NHIEM_VU.get(str(kq["tom_tat"].get("ma")))
        if kiem:
            loi_may = kiem[1](Path(out_dir), study)
            if loi_may:
                kq["loi"] = [f"kiểm máy {kq['tom_tat'].get('ma')} còn lỗi sau khi sửa: {loi_may[0]}"]
    kq["hop_le"] = not kq["loi"]
    if not kq["hop_le"]:
        return None, kq
    # 06/10/2026: GIỮ micro giây — bản cũ cắt về giây nên hai biên bản cùng điểm quyết định ghi trong MỘT giây có
    # «thời điểm» bằng nhau, tóm tắt chọn «mới nhất» theo đuôi băm ngẫu nhiên (test chập chờn ~50%).
    t = (bay_gio or datetime.now()).astimezone()
    if bay_gio is None:  # mốc truyền tay (dựng lại hồ sơ, test) giữ nguyên — chỉ đồng hồ thật mới cần ép thứ tự
        t = _sau_moc_moi_nhat(t, Path(out_dir), gate)
    noi_dung = json.dumps(bb, ensure_ascii=False, sort_keys=True)
    bb["thoi_diem"] = t.isoformat(timespec="microseconds")
    tien_to = {"danh_gia_cheo": "DG", "tranh_bien": "TB", LOAI_XU_LY: "XL"}.get(bb["loai"], "TB")
    bb["id"] = (f"{gate}-{tien_to}-{t.strftime('%Y%m%dT%H%M%S')}-"
                f"{hashlib.sha256(noi_dung.encode('utf-8')).hexdigest()[:8]}")
    bb["ket_qua_kiem_luc_ghi"] = kq["tom_tat"]
    d = thu_muc_bien_ban(out_dir, gate)
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{bb['id']}.json"
    p.write_text(json.dumps(bb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    p.with_suffix(".md").write_text(_markdown(bb), encoding="utf-8", newline="\n")
    return p, kq


def doc_bien_ban(out_dir: Path, gate: Optional[str] = None) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    goc = thu_muc_bien_ban(out_dir)
    for g in ([gate] if gate else list(CONG)):
        for p in sorted((goc / g).glob("*.json")) if (goc / g).is_dir() else []:
            # 11/10/2026: tệp khai áp dụng của điều phối (`khai-ap-dung`) nằm CÙNG thư mục nhưng KHÔNG phải biên bản —
            # đọc nhầm ⇒ cả cổng báo «HỎNG — gate phải thuộc…» (C1a G1, study_readiness).
            if p.name in (TEP_KHAI_AP_DUNG, TEP_QUYET_DINH):  # 25/10/2026: sổ quyết định bác sĩ cũng không phải BB
                continue
            try:
                bb = json.loads(_doc_tep(p))
            except (OSError, ValueError):
                bb = {"gate": g, "loai": "?", "id": p.stem, "_hong": "JSON không đọc được"}
            if isinstance(bb, dict):
                bb.setdefault("_tep", str(p))
                ra.append(bb)
    return ra


# ── Tóm tắt theo cổng (tư vấn — không chặn cổng) ─────────────────────────────────────────────────────────────────────

TRANG_THAI = ("CHƯA HỌP", "HỎNG", "CŨ", "BẤT ĐỒNG — CẦN TRANH BIỆN", "CHUYỂN BÁC SĨ",
              "BÁC SĨ ĐÃ QUYẾT — CHỜ THỰC HIỆN", "CẦN SỬA",
              "THIẾU TRANH BIỆN BẮT BUỘC", "ĐÃ SỬA — CHỜ CHẤM LẠI", "ĐỒNG THUẬN MỘT PHẦN", "ĐỒNG THUẬN")
# Trạng thái là VIỆC còn treo (công cụ hiển thị đếm vào «việc chưa xong»); «chưa họp»/«cũ»/«thiếu tranh biện bắt buộc»
# /«đồng thuận một phần» chỉ là khuyến nghị triệu tập — hội đồng tốn chi phí và do bác sĩ quyết.
TRANG_THAI_CAN_XU_LY = ("HỎNG", "BẤT ĐỒNG — CẦN TRANH BIỆN", "CHUYỂN BÁC SĨ", "BÁC SĨ ĐÃ QUYẾT — CHỜ THỰC HIỆN",
                        "CẦN SỬA")


def _nhiem_vu_chua_phu(gate: str, out_dir: Path, da_cham: set, cu_ma: set) -> List[str]:
    """Nhiệm vụ ÁP DỤNG (hoặc chưa xác định), ĐỦ đầu ra mà CHƯA có đánh giá chéo còn hiệu lực — cùng luật «can_cham» /
    «chua_xac_dinh» của `ho_so_cong`. Nhiệm vụ thiếu đầu ra là «chưa tới lượt», không tính.

    25/10/2026: C1a G1 báo «ĐỒNG THUẬN» khi chỉ G1-T4 có biên bản — G1-T1…T3 đủ đầu ra mà chưa ai chấm (uoc-tinh báo
    «họp được»). Nhãn gộp không được nói thay cho phần chưa họp (CLAUDE.md §0.2)."""
    study = Path(out_dir).name  # exports/<mã> — cùng quy ước thay «<mã>» của ho_so_cong
    ma_tk = _ma_thiet_ke(out_dir)
    khai = doc_ap_dung(gate, out_dir)
    ra: List[str] = []
    for nv in NHIEM_VU.get(gate, []):
        ap = _ap_dung(nv, ma_tk, khai, Path(out_dir))
        if ap is False or nv["ma"] in da_cham:
            continue
        if not all(co_dau_ra(Path(out_dir), study, d) for d in nv["dau_ra"]):
            continue
        if ap is None:
            ra.append(f"{nv['ma']}: chưa xác định áp dụng — chưa đánh giá chéo")
        else:
            ra.append(f"{nv['ma']}: " + ("biên bản cũ — tài liệu đã đổi" if nv["ma"] in cu_ma
                                         else "chưa đánh giá chéo"))
    return ra


@_trong_bo_dem
def tom_tat_cong(gate: str, out_dir: Path, repo_root: Optional[Path] = None) -> Dict[str, Any]:
    """Trạng thái hội đồng của MỘT cổng. Chỉ biên bản HỢP LỆ và CÒN HIỆU LỰC (tài liệu chưa đổi) mới được tính.
    «ĐỒNG THUẬN» chỉ khi mọi nhiệm vụ áp dụng đã có đầu ra đều qua đánh giá chéo còn hiệu lực; còn sót ⇒ «ĐỒNG THUẬN
    MỘT PHẦN» (tư vấn, như «chưa họp» — không phải việc treo)."""
    tat_ca = doc_bien_ban(out_dir, gate)
    hong, cu, hieu_luc = [], [], []
    cu_ma: set = set()
    for bb in tat_ca:
        if bb.get("_hong"):
            hong.append(f"{bb['id']}: {bb['_hong']}")
            continue
        kq = kiem_bien_ban(bb, out_dir, repo_root)
        if not kq["hop_le"]:
            hong.append(f"{bb.get('id')}: {kq['loi'][0]}")
        elif kq["cu"]:
            cu.append(f"{bb.get('id')}: tài liệu đã đổi ({', '.join(kq['cu'][:3])})")
            if bb.get("loai") == "danh_gia_cheo":
                cu_ma.add(str((bb.get("dau_ra") or {}).get("ma_nhiem_vu")))
        elif bb.get("loai") == LOAI_XU_LY:
            continue  # biên bản xử lý chỉ làm biên bản gốc còn hiệu lực — không phải một lượt chấm/tranh biện
        else:
            hieu_luc.append((bb, kq["tom_tat"]))
    ly_do: List[str] = []
    tranh_bien_moi: Dict[str, Tuple[Dict[str, Any], Dict[str, Any]]] = {}
    danh_gia_moi: Dict[str, Tuple[Dict[str, Any], Dict[str, Any]]] = {}
    for bb, tom in sorted(hieu_luc, key=lambda x: _moc_thoi_gian(x[0].get("thoi_diem"))):
        if bb["loai"] == "tranh_bien":
            tranh_bien_moi[str(tom.get("dp"))] = (bb, tom)
        else:
            danh_gia_moi[str((bb.get("dau_ra") or {}).get("ma_nhiem_vu"))] = (bb, tom)
    cho_cham_lai = [ma for ma, (_bb, tom) in danh_gia_moi.items() if tom.get("ket_luan_chung") == "da_sua_cho_cham_lai"]
    bat_dong = [(ma, bb) for ma, (bb, tom) in danh_gia_moi.items()
                if not tom.get("dong_thuan") and ma not in cho_cham_lai]
    da_xu_ly = {str(tom.get("nguon_bat_dong")) for _bb, tom in tranh_bien_moi.values()}
    bat_dong_treo = [ma for ma, bb in bat_dong if str(bb.get("id")) not in da_xu_ly]
    chuyen_tat_ca = [(dp, bb) for dp, (bb, tom) in tranh_bien_moi.items() if tom.get("ket_qua") == "chuyen_bac_si"]
    qd = doc_quyet_dinh(gate, out_dir)
    da_quyet = [dp for dp, bb in chuyen_tat_ca if da_quyet_het(bb, qd)]
    chuyen = [dp for dp, _bb in chuyen_tat_ca if dp not in da_quyet]
    # 26/10/2026 (lượt sửa C1a): đã quyết + đã có biên bản xử lý còn hiệu lực ⇒ ĐÃ thực hiện — trước đây kẹt mãi ở «chờ
    # thực hiện» dù chính lời nhắn bảo «sửa tài liệu theo quyết định rồi ghi biên bản xử lý».
    xl_hl = xu_ly_hieu_luc(out_dir, gate)
    cho_thuc_hien = [dp for dp in da_quyet if not (tranh_bien_moi[dp][1].get("viec_sua_da_xu_ly")
                                                   or str(tranh_bien_moi[dp][0].get("id")) in xl_hl)]
    # 20/11/2026 (C1a G1 DP-G1-2): «sửa kết luận» cũng đóng bằng biên bản xử lý HỢP LỆ còn hiệu lực — như «chuyển bác
    # sĩ» ở trên. Trước đây chỉ đóng khi tài liệu biên bản gốc từng xét đổi (nhánh «cũ» + xử lý); việc sửa nằm ở tài
    # liệu KHÁC (đề cương nộp) hoặc chỉ là câu chữ kết luận thì treo mãi, đòi họp lại. _kiem_xu_ly đã buộc phủ ĐỦ mọi
    # việc của biên bản gốc, mỗi việc có căn cứ kiểm được.
    can_sua = ([dp for dp, (bb_tb, tom) in tranh_bien_moi.items()
                if tom.get("ket_qua") == "sua_ket_luan"
                and not (tom.get("viec_sua_da_xu_ly") or str(bb_tb.get("id")) in xl_hl)]
               + [ma for ma, (_bb, tom) in danh_gia_moi.items() if tom.get("ket_luan_chung") == "tra_ve_sua"])
    thieu_bb = [dp["ma"] for dp in DIEM_QUYET_DINH.get(gate, []) if dp["bat_buoc"] and dp["ma"] not in tranh_bien_moi]
    if hong:
        trang_thai, ly_do = "HỎNG", hong
    elif not hieu_luc:
        trang_thai, ly_do = ("CŨ", cu) if cu else ("CHƯA HỌP", [])
    elif bat_dong_treo:
        trang_thai, ly_do = "BẤT ĐỒNG — CẦN TRANH BIỆN", [f"{ma}: người chấm không đồng thuận" for ma in bat_dong_treo]
    elif chuyen:
        trang_thai, ly_do = "CHUYỂN BÁC SĨ", [f"{dp}: trọng tài chuyển người có thẩm quyền quyết" for dp in chuyen]
    elif cho_thuc_hien:
        trang_thai, ly_do = "BÁC SĨ ĐÃ QUYẾT — CHỜ THỰC HIỆN", [
            f"{dp}: bác sĩ đã quyết (`{TEP_QUYET_DINH}`) — sửa tài liệu theo quyết định rồi ghi biên bản xử lý/chấm lại"
            for dp in cho_thuc_hien]
    elif can_sua:
        trang_thai, ly_do = "CẦN SỬA", [f"{ma}: hội đồng yêu cầu sửa" for ma in can_sua]
    elif thieu_bb:
        trang_thai, ly_do = "THIẾU TRANH BIỆN BẮT BUỘC", [f"{dp}: chưa có biên bản tranh biện còn hiệu lực"
                                                          for dp in thieu_bb]
    elif cho_cham_lai:
        trang_thai, ly_do = "ĐÃ SỬA — CHỜ CHẤM LẠI", [f"{ma}: đã sửa theo biên bản (có biên bản xử lý) — chưa chấm lại "
                                                      "độc lập" for ma in cho_cham_lai]
    elif chua_phu := _nhiem_vu_chua_phu(gate, out_dir, set(danh_gia_moi), cu_ma):
        trang_thai, ly_do = "ĐỒNG THUẬN MỘT PHẦN", chua_phu
    else:
        trang_thai = "ĐỒNG THUẬN"
    return {"gate": gate, "trang_thai": trang_thai, "ly_do": ly_do, "so_bien_ban_hieu_luc": len(hieu_luc),
            "cu": cu, "dieu_phoi": dieu_phoi_cong(gate)}


@_trong_bo_dem
def tom_tat(out_dir: Path, repo_root: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    return {g: tom_tat_cong(g, out_dir, repo_root) for g in CONG}


# ── Trình bày ────────────────────────────────────────────────────────────────────────────────────────────────────────

def _markdown(bb: Dict[str, Any]) -> str:
    dong = [f"# Biên bản hội đồng cổng {bb['gate']} — {bb['id']}", "",
            f"- Đề tài: `{bb['study']}` · Loại: {bb['loai']} · Thời điểm: {bb.get('thoi_diem')}",
            "- Tài liệu được xét (SHA-256): " + "; ".join(f"`{t['duong_dan']}` {t['sha256'][:12]}…"
                                                         for t in bb.get("tai_lieu_xet", [])), ""]
    nm = bb.get("nguon_may") if isinstance(bb.get("nguon_may"), dict) else None
    if nm:  # 17/11/2026: biên bản do Claude API đóng vai các agent hội đồng — nói rõ để người đọc không nhầm nguồn
        dong[-1:-1] = [f"- Nguồn: Claude API ({nm.get('cong_cu')}) · model `{nm.get('model')}` · batch "
                       f"{', '.join(nm.get('batch') or []) or '—'} — tư vấn của máy, cần bác sĩ kiểm chứng"]
    if bb["loai"] == "danh_gia_cheo":
        dr = bb.get("dau_ra") or {}
        dong += [f"## Đầu ra {dr.get('ma_nhiem_vu')} — tác giả `{dr.get('tac_gia')}`", "",
                 "| Người chấm | Vai | " + " | ".join(RUBRIC) + " | Kết luận |",
                 "|---|---|" + "---|" * len(RUBRIC) + "---|"]
        ky = {"dat": "✅", "can_sua": "🟡", "loi_do": "🔴", "khong_ap_dung": "—"}
        for d in bb.get("danh_gia", []):
            tc = {t.get("ma"): t.get("muc") for t in d.get("tieu_chi", [])}
            dong.append(f"| `{d.get('nguoi_cham')}` | {d.get('vai')} | "
                        + " | ".join(ky.get(tc.get(m), "?") for m in RUBRIC) + f" | {d.get('ket_luan')} |")
        lt = [(d.get("nguoi_cham"), t, i, x) for d in bb.get("danh_gia", []) for t in d.get("tieu_chi", [])
              for i, x in enumerate(t.get("phat_hien") or [], 1)]
        if lt:
            dong += ["", f"### Từng lỗi phải xử lý ({len(lt)})", ""]
            dong += [f"{k}. {ky.get(t.get('muc'), '?')} «{' '.join(str(x.get('trich')).split())}» "
                     f"{' '.join(str(x.get('vi_sao_sai')).split())} Sửa ở {x.get('khau_goc')}. "
                     f"(`{ai}:{t.get('ma')}:{i}`)" for k, (ai, t, i, x) in enumerate(lt, 1)]
    elif bb["loai"] == LOAI_XU_LY:
        nhan = {"da_sua": "đã sửa", "chuyen_pi": "chuyển PI", "khong_sua_co_ly_do": "không sửa — có lý do"}
        dong += [f"## Xử lý việc sửa của biên bản `{bb.get('bien_ban_goc')}`", "",
                 f"- Người ghi: {bb.get('nguoi_ghi')} — biên bản này KHÔNG phải đánh giá độc lập.", "",
                 "| Việc (nguồn) | Nội dung | Cách xử lý | Mô tả | Căn cứ |", "|---|---|---|---|---|"]
        for v in bb.get("viec") or []:
            cc = "; ".join(f"{c.get('loai')}: {c.get('gia_tri')}" for c in v.get("can_cu") or [] if isinstance(c, dict))
            dong.append(f"| `{v.get('nguon')}` | {v.get('noi_dung', '')} | {nhan.get(v.get('cach_xu_ly'), '?')} | "
                        f"{v.get('mo_ta', '')} | {cc or v.get('noi_trinh_pi', '')} |".replace("\n", " "))
    else:
        dp = bb.get("diem_quyet_dinh") or {}
        pq = bb.get("phan_quyet") or {}
        dong += [f"## {dp.get('ma')} — {dp.get('cau_hoi', '')}", "",
                 f"- Chế độ: {bb.get('che_do')} · Đề xuất `{bb['vai']['de_xuat']}` · Phản biện "
                 f"`{bb['vai']['phan_bien']}` · Trọng tài `{bb['vai']['trong_tai']}`",
                 f"- Kết luận đề xuất: {bb.get('ket_luan_de_xuat')}", "", "| Phản đối | Phán quyết | Lý do |",
                 "|---|---|---|"]
        for p in pq.get("tung_luan_diem", []):
            dong.append(f"| {p.get('ma')} | {p.get('ket')} | {p.get('ly_do')} |")
        dong += ["", f"**Kết quả:** {pq.get('ket_qua')} — {pq.get('ket_luan_cuoi')}"]
        gp = pq.get("giai_phap_tot_nhat") if isinstance(pq.get("giai_phap_tot_nhat"), dict) else {}
        if gp.get("phuong_an"):
            dong.append(f"**Giải pháp tốt nhất (khuyến nghị):** {gp['phuong_an']}")
            for k in gp.get("phuong_an_khac") or []:
                if isinstance(k, dict):
                    dong.append(f"- Đã cân nhắc: {k.get('phuong_an')} — không chọn vì {k.get('vi_sao_khong_chon')}")
        for c in pq.get("chuyen_bac_si") or []:
            dong.append(f"- Chuyển bác sĩ: {c.get('van_de')} — {c.get('vi_sao')}")
        for s in pq.get("viec_sua") or []:
            dong.append(f"- Việc sửa: {s}")
    dong += ["", "> Biên bản TƯ VẤN của hội đồng agent — không mở và không chặn cổng; cổng do bộ chấm từng cổng + "
                 "chữ ký người có thẩm quyền. Cần bác sĩ kiểm chứng.", ""]
    return "\n".join(dong)


def mau_bien_ban(loai: str, gate: str) -> Dict[str, Any]:
    """Khuôn JSON cho agent điền (đúng danh mục của cổng) — không phải biên bản hợp lệ cho tới khi điền thật."""
    if loai == LOAI_XU_LY:
        return {"loai": LOAI_XU_LY, "bien_ban_goc": "(id biên bản đánh giá chéo/tranh biện đã họp)",
                "nguoi_ghi": f"{dieu_phoi_cong(gate)} (agent làm việc sửa — không phải người chấm độc lập)",
                "viec": [{"nguon": "<người chấm>:<RQ>:<n> (đánh giá chéo, từng lỗi) | viec_sua:<n> (tranh biện)",
                          "noi_dung": "(việc biên bản giao, tóm một câu)",
                          "cach_xu_ly": "|".join(CACH_XU_LY), "mo_ta": "(đã làm gì / vì sao không sửa)",
                          "can_cu": [{"loai": "tep|lenh|commit|pmid|doi", "gia_tri": "", "ket_qua": "(với lenh)",
                                      "mau": "(tuỳ chọn, với tep: chuỗi PHẢI có — máy điền tệp:dòng lúc ghi)",
                                      "khong_chua": "(tuỳ chọn, với tep: chuỗi PHẢI không còn)"}],
                          "noi_trinh_pi": "(chỉ khi chuyen_pi: PI đọc/quyết ở đâu)"}]}
    if loai == "danh_gia_cheo":
        nv = NHIEM_VU[gate][0]
        tc = [{"ma": ma, "muc": "dat|can_sua|loi_do|khong_ap_dung", "nhan_xet": "",
               "can_cu": [{"loai": "tep|tieu_chi|pmid|doi|lenh", "gia_tri": "", "ket_qua": "(chỉ với lenh)"}],
               "phat_hien": [{"trich": "(can_sua, loi_do: mỗi LỖI một mục; câu sai chép nguyên văn hoặc «thiếu: …»)",
                              "vi_sao_sai": "", "khau_goc": "G0…G10 (nơi phải sửa)", "de_xuat": "(tuỳ chọn)"}]}
              for ma in RUBRIC]
        return {"loai": "danh_gia_cheo", "dau_ra": {"ma_nhiem_vu": nv["ma"], "tac_gia": nv["agent"],
                                                    "tai_lieu": [t.replace("<mã>", "<mã đề tài>")
                                                                 for t in nv["dau_ra"]]},
                "danh_gia": [{"nguoi_cham": nv["cham_chuyen_mon"][0], "vai": "chuyen_mon", "tieu_chi": tc,
                              "ket_luan": "dat|dat_co_luu_y|tra_ve_sua"},
                             {"nguoi_cham": GIAM_KHAO, "vai": "giam_khao", "tieu_chi": tc,
                              "ket_luan": "dat|dat_co_luu_y|tra_ve_sua"}]}
    dp = DIEM_QUYET_DINH[gate][0]
    cc = [{"loai": "tep|tieu_chi|pmid|doi|lenh", "gia_tri": ""}]
    return {"loai": "tranh_bien", "che_do": "subagent|cung_phien|batch_api",
            "diem_quyet_dinh": {"ma": dp["ma"], "cau_hoi": dp["cau_hoi"]},
            "nguon_bat_dong": "(id biên bản đánh giá chéo bất đồng, nếu có)",
            "tai_lieu_xet": ["<tệp trong thư mục đề tài>"], "ket_luan_de_xuat": "",
            "vai": {"de_xuat": dieu_phoi_cong(gate), "phan_bien": PHAN_BIEN, "trong_tai": TRONG_TAI},
            "vong": [{"so": 1, "ben": "de_xuat", "luan_diem": [{"ma": "L1", "noi_dung": "", "can_cu": cc}]},
                     {"so": 1, "ben": "phan_bien",
                      "luan_diem": [{"ma": "P1", "phan_doi": "L1", "noi_dung": "", "can_cu": cc, "nhuong": False}]}],
            "phan_quyet": {"trong_tai": TRONG_TAI,
                           "tung_luan_diem": [{"ma": "P1", "ket": "chap_nhan|bac|chua_du_can_cu", "ly_do": ""}],
                           "ket_qua": "giu_ket_luan|sua_ket_luan|chuyen_bac_si", "ket_luan_cuoi": "",
                           "viec_sua": [], "chuyen_bac_si": [{"van_de": "", "vi_sao": ""}],
                           "giai_phap_tot_nhat": {"phuong_an": "", "can_cu": cc,
                                                  "phuong_an_khac": [{"phuong_an": "", "vi_sao_khong_chon": ""}]}}}


def _in_danh_muc(gate: Optional[str]) -> None:
    for g in ([gate] if gate else list(CONG)):
        print(f"\n## {g} — điều phối cổng `{dieu_phoi_cong(g)}`")
        for nv in NHIEM_VU[g]:
            dk = f" (khi {nv['dieu_kien']})" if nv["dieu_kien"] else ""
            print(f"  {nv['ma']} · {nv['agent']}{dk}: {nv['viec']}")
            print(f"      đầu ra: {', '.join(nv['dau_ra'])} · chấm chéo: {', '.join(nv['cham_chuyen_mon'])} + "
                  f"{GIAM_KHAO}")
        for dp in DIEM_QUYET_DINH[g]:
            print(f"  {dp['ma']} [{dp['tham_quyen']}{' · BẮT BUỘC tranh biện' if dp['bat_buoc'] else ''}]: "
                  f"{dp['cau_hoi']}")


_MA_TIEU_CHI_RE = re.compile(r"^G(?:10|[0-9])-(?:AUTO|HUMAN)-\d{2}[A-Za-z]?$")


def hang_tieu_chi(bao: Any) -> List[Dict[str, Any]]:
    """Mọi dòng tiêu chí của MỘT báo cáo bộ chấm, chuẩn hoá {id, status PASS|REVIEW|BLOCK, label, action, evidence}.

    VÁ 09/10/2026: báo cáo 11 cổng KHÔNG cùng khuôn (đo động trên 34 đề tài): G0/G1/G3/G7 `automatic_criteria` +
    `human_criteria`; G2 `human_approval_criteria`; G4/G8 `approval_criteria`; G5/G9/G10 gộp cả HUMAN vào
    `automatic_criteria`; G6 `checks` với pass True/None/False. `cham_song` cũ chỉ đọc hai khoá đầu ⇒ bỏ sót tiêu chí
    phê duyệt G2/G4/G8 và TOÀN BỘ G6 — điều phối cổng thấy «không còn tiêu chí chưa đạt» khi thực tế còn."""
    if not isinstance(bao, dict):
        return []
    ra: List[Dict[str, Any]] = []
    da_co = set()
    for khoa, ds in bao.items():
        if not isinstance(ds, list):
            continue
        for r in ds:
            if not isinstance(r, dict) or not _MA_TIEU_CHI_RE.match(str(r.get("id") or "")):
                continue
            if "status" in r:
                st = str(r.get("status") or "").upper()
            else:  # G6: pass True/None/False (+ blocking)
                st = {True: "PASS", None: "REVIEW"}.get(r.get("pass"), "BLOCK" if r.get("blocking") else "REVIEW")
            if st not in ("PASS", "REVIEW", "BLOCK"):
                st = "REVIEW"  # trạng thái lạ KHÔNG BAO GIỜ được đọc thành «đạt»
            khoa_dong = (str(r["id"]), khoa)
            if khoa_dong in da_co:
                continue
            da_co.add(khoa_dong)
            ra.append({"id": str(r["id"]), "status": st, "label": str(r.get("label") or ""),
                       "action": str(r.get("action") or ""),
                       "evidence": str(r.get("evidence") or r.get("detail") or "")[:300]})
    return ra


def cham_song(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    """Trạng thái SỐNG của cổng + tiêu chí chưa đạt cho các vai hội đồng — qua `cong_song` (write=False): không ghi
    báo cáo, không đổi checkpoint (CLI `g<N>_quality_gate.py` thì có ghi)."""
    import cong_song as CS  # noqa: PLC0415

    kq = CS.trang_thai_song(gate, study, Path(out_dir), repo_root=Path(out_dir).parent.parent)
    chua_dat = [{"id": r["id"], "status": r["status"], "evidence": r["evidence"]}
                for r in hang_tieu_chi(kq.get("bao_cao")) if r["status"] != "PASS"]
    return {"gate": gate, "status": kq.get("status"), "nguon": kq.get("nguon"), "ly_do": kq.get("ly_do"),
            "chua_dat": chua_dat, "_bao_cao": kq.get("bao_cao")}


def _khong_gop_dinh_luong(out_dir: Optional[Path]) -> bool:
    """Đề tài khai biến thể không gộp định lượng (sổ biến thể — tổng quan phạm vi); không đọc được ⇒ False."""
    if out_dir is None:
        return False
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        return BTTK.khong_gop_dinh_luong(meta if isinstance(meta, dict) else None)
    except (OSError, ValueError):
        return False


def _ap_dung(nv: Dict[str, Any], ma_thiet_ke: Optional[str],
             khai: Optional[Dict[str, Any]] = None, out_dir: Optional[Path] = None) -> Optional[bool]:
    """Nhiệm vụ có áp dụng cho đề tài không: True/False, hoặc None = chưa xác định. Điều kiện suy từ thiết kế đã chốt
    (RCT/SR) do MÁY quyết; điều kiện khác dùng KHAI BÁO của điều phối cổng (`khai_ap_dung`, 10/10/2026).

    11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): «tổng quan hệ thống có gộp định lượng» suy từ mã sr_ma VÀ sổ biến
    thể — biến thể khai không gộp (tổng quan phạm vi) ⇒ False; trước đây G5 bị chặn ký vì G5-T2 đòi ≥ 2 nghiên cứu
    trong bảng trích xuất cho phân tích gộp mà đề tài không có. Truyền `out_dir` để đọc sổ biến thể."""
    dk = nv.get("dieu_kien")
    if not dk:
        return True
    if dk in _DIEU_KIEN_THIET_KE:
        if not ma_thiet_ke:
            return None
        if dk == "tổng quan hệ thống có gộp định lượng" and _khong_gop_dinh_luong(out_dir):
            return False
        return ma_thiet_ke in _DIEU_KIEN_THIET_KE[dk]
    k = (khai or {}).get(nv["ma"])
    return bool(k["ap_dung"]) if isinstance(k, dict) and isinstance(k.get("ap_dung"), bool) else None


TEP_KHAI_AP_DUNG = "ap_dung_nhiem_vu.json"


def doc_ap_dung(gate: str, out_dir: Path) -> Dict[str, Any]:
    """Khai báo áp dụng nhiệm vụ có điều kiện của điều phối cổng — `hoi_dong/<GN>/ap_dung_nhiem_vu.json` ({} nếu
    chưa có)."""
    p = thu_muc_bien_ban(out_dir, gate) / TEP_KHAI_AP_DUNG
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def khai_ap_dung(gate: str, ma: str, ap_dung: bool, ly_do: str, out_dir: Path) -> Tuple[Optional[Path], List[str]]:
    """Điều phối cổng KHAI nhiệm vụ có điều kiện (máy không suy được từ thiết kế) áp dụng hay không, kèm lý do
    (10/10/2026).

    Trước đây quy tắc 5 của mục 4b chỉ dặn «khai trong khối bàn giao»: không máy nào đọc lại, nên nhiệm vụ như G1-T4
    (đề tài dùng bộ câu hỏi) mãi «chưa xác định» và đầu ra của nó không bao giờ bị đòi. Ghi
    `hoi_dong/<GN>/ap_dung_nhiem_vu.json`; bảng trách nhiệm dùng khai báo này. KHÔNG cho khai điều kiện suy từ thiết
    kế (RCT/SR — máy quyết); lý do bắt buộc, không PII. Không phải xác nhận của người: PI vẫn bác được bằng cách
    yêu cầu khai lại."""
    loi: List[str] = []
    nv = _nhiem_vu(gate, ma)
    if nv is None:
        return None, [f"{ma}: không phải nhiệm vụ của cổng {gate}"]
    if not nv.get("dieu_kien"):
        loi.append(f"{ma}: nhiệm vụ không có điều kiện — luôn áp dụng, không cần khai")
    elif nv["dieu_kien"] in _DIEU_KIEN_THIET_KE:
        loi.append(f"{ma}: điều kiện «{nv['dieu_kien']}» suy từ thiết kế đã chốt (G1) — không khai tay")
    if len(str(ly_do or "").strip()) < 10:
        loi.append("lý do phải nêu cụ thể (≥ 10 ký tự): vì sao áp dụng/không áp dụng cho đề tài này")
    _quet_pii("lý do", ly_do, loi)
    if loi:
        return None, loi
    bang = doc_ap_dung(gate, out_dir)
    bang[ma] = {"ap_dung": bool(ap_dung), "ly_do": str(ly_do).strip(), "khai_boi": dieu_phoi_cong(gate),
                "dieu_kien": nv["dieu_kien"], "thoi_diem": datetime.now().astimezone().isoformat(timespec="seconds")}
    d = thu_muc_bien_ban(out_dir, gate)
    d.mkdir(parents=True, exist_ok=True)
    p = d / TEP_KHAI_AP_DUNG
    p.write_text(json.dumps(bang, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return p, []


TEP_QUYET_DINH = "quyet_dinh_bac_si.json"


def doc_quyet_dinh(gate: str, out_dir: Path) -> Dict[str, Any]:
    """Sổ quyết định của bác sĩ cho các vấn đề «chuyển bác sĩ» — `hoi_dong/<GN>/quyet_dinh_bac_si.json`
    ({"<id biên bản>#<số vấn đề>": {...}}; {} nếu chưa có hoặc hỏng)."""
    p = thu_muc_bien_ban(out_dir, gate) / TEP_QUYET_DINH
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _so_van_de_chuyen(bb: Mapping[str, Any]) -> int:
    ds = (bb.get("phan_quyet") or {}).get("chuyen_bac_si") if isinstance(bb, Mapping) else None
    return len(ds) if isinstance(ds, list) else 0


def da_quyet_het(bb: Mapping[str, Any], qd: Mapping[str, Any]) -> bool:
    """Mọi vấn đề «chuyển bác sĩ» của biên bản tranh biện `bb` đã có quyết định ghi trong sổ."""
    n = _so_van_de_chuyen(bb)
    return n > 0 and all(f"{bb.get('id')}#{i}" in qd for i in range(1, n + 1))


def ghi_quyet_dinh(gate: str, bien_ban: str, van_de: int, loi_bac_si: str, out_dir: Path,
                   vai: Optional[str] = None) -> Tuple[Optional[Path], List[str]]:
    """Ghi NGUYÊN VĂN quyết định của bác sĩ cho vấn đề thứ `van_de` trọng tài chuyển người có thẩm quyền (25/10/2026).

    Vì sao: hội đồng G1 C1a chuyển bác sĩ 4 vấn đề; bác sĩ quyết trong chat nhưng hệ không có chỗ ghi ⇒ ước tính hội
    đồng và bảng trách nhiệm báo «đang chờ bác sĩ quyết» mãi (tới khi họp lại), điều phối tổng dừng ở cổng đó. Sổ
    này chỉ chép lời bác sĩ (cùng kiểu `ghi_vuot_qua_da_xet.py --loi`): KHÔNG mở/chặn cổng, KHÔNG thay chữ ký; trạng
    thái chuyển sang «BÁC SĨ ĐÃ QUYẾT — CHỜ THỰC HIỆN» (vẫn là việc treo) tới khi tài liệu được sửa theo quyết định."""
    loi: List[str] = []
    bb = next((b for b in doc_bien_ban(out_dir, gate) if b.get("id") == bien_ban and not b.get("_hong")), None)
    if bb is None or bb.get("loai") != "tranh_bien":
        return None, [f"«{bien_ban}»: không có biên bản tranh biện này ở cổng {gate}"]
    kq = kiem_bien_ban(bb, out_dir)
    if not kq["hop_le"] or kq["cu"]:
        loi.append(f"«{bien_ban}»: biên bản không còn hiệu lực (tài liệu đã đổi) — quyết định phải gắn biên bản đang "
                   "có hiệu lực")
    n = _so_van_de_chuyen(bb)
    if (bb.get("phan_quyet") or {}).get("ket_qua") != "chuyen_bac_si" or n == 0:
        loi.append(f"«{bien_ban}»: trọng tài không chuyển vấn đề nào cho bác sĩ")
    elif not 1 <= int(van_de) <= n:
        loi.append(f"vấn đề số {van_de}: biên bản chỉ chuyển {n} vấn đề (1…{n})")
    if len(str(loi_bac_si or "").strip()) < 2:
        loi.append("lời bác sĩ trống — chép NGUYÊN VĂN câu bác sĩ chọn/nói")
    _quet_pii("lời bác sĩ", loi_bac_si, loi)
    if loi:
        return None, loi
    dp = str((bb.get("diem_quyet_dinh") or {}).get("ma") or kq["tom_tat"].get("dp") or "")
    van_de_text = ((bb.get("phan_quyet") or {}).get("chuyen_bac_si") or [])[int(van_de) - 1]
    so = doc_quyet_dinh(gate, out_dir)
    so[f"{bien_ban}#{int(van_de)}"] = {
        "bien_ban": bien_ban, "dp": dp, "van_de_so": int(van_de),
        "van_de": str((van_de_text or {}).get("van_de") or "") if isinstance(van_de_text, Mapping) else "",
        "loi_bac_si": str(loi_bac_si).strip(), "vai": vai or kq["tom_tat"].get("tham_quyen"),
        "ghi_boi": "phiên Claude chép nguyên văn lời bác sĩ",
        "thoi_diem": datetime.now().astimezone().isoformat(timespec="seconds")}
    d = thu_muc_bien_ban(out_dir, gate)
    d.mkdir(parents=True, exist_ok=True)
    p = d / TEP_QUYET_DINH
    p.write_text(json.dumps(so, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return p, []


def _nap_bo_bien(out_dir: Path, study: str) -> Tuple[Optional[list], List[str]]:
    """(các dòng biến, lỗi) theo ĐÚNG hàm G5 dùng để nạp `_bo-bien-rieng.csv` — G3 kiểm cái G5 sẽ nhận."""
    try:
        import run_g5_auto as RG5  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001 — không nạp được bộ nạp ⇒ không đo được, không phải «đạt»
        return None, [f"không nạp được run_g5_auto: {type(exc).__name__}"]
    try:
        return RG5.nap_bo_bien_rieng(Path(out_dir), study), []
    except SystemExit as exc:
        return None, [" ".join(str(exc).split())[:400]]


_LOAI_PHAN_LOAI = frozenset({"yesno", "truefalse", "radio", "dropdown", "checkbox"})  # cùng g5_quality_gate (17/11)


def _kiem_bo_bien_so(out_dir: Path, study: str) -> List[str]:
    """G3-T2 — bộ biến nạp được bởi G5 (10 cột REDCap, tên biến hợp lệ/không trùng, loại trường, nhãn), không khai
    biến định danh trực tiếp (cùng luật G5-AUTO-02) và PHỦ mục tiêu qua ma trận `_ma-tran-muc-tieu-bien.csv`
    (tools/ma_tran_muc_tieu_bien.py — 15/11/2026)."""
    rows, loi = _nap_bo_bien(out_dir, study)
    if rows is None:
        return loi
    try:
        import g5_quality_gate as G5Q  # noqa: PLC0415

        # 18/11/2026 (đo 24 đề tài giả lập): G5-AUTO-02 bỏ qua trường PHÂN LOẠI có mã từ 17/11 (vd «tc_dien_thoai» =
        # «có điện thoại nhận tin nhắn — Có/Không») nhưng G3-T2 vẫn chỉ xét tên ⇒ báo «G5-AUTO-02 sẽ chặn» trong khi
        # G5 không chặn. Dùng ĐÚNG cùng luật: trường yesno/truefalse/radio/dropdown/checkbox không là biến định danh.
        pii = sorted({r[0] for r in rows if str(r[3]).strip().casefold() not in _LOAI_PHAN_LOAI
                      and G5Q._la_ten_bien_dinh_danh(r[0])})
    except Exception as exc:  # noqa: BLE001
        return [f"không kiểm được biến định danh: {type(exc).__name__}"]
    loi = [f"biến định danh trực tiếp (G5-AUTO-02 sẽ chặn): {', '.join(pii[:10])}"] if pii else []
    # 15/11/2026 (bác sĩ duyệt): bộ biến phải PHỦ mục tiêu — cùng bộ kiểm ma trận G3-AUTO-19/G5-AUTO-12 dùng.
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        kq = MT.kiem(Path(out_dir), study)
        if kq["trang_thai"] != MT.TRANG_THAI_DAT:
            loi += [f"ma trận mục tiêu–biến: {x['noi_dung']}" for x in kq["loi"][:6]] or [
                f"ma trận mục tiêu–biến: {kq['trang_thai']}"]
    except Exception as exc:  # noqa: BLE001 — không đo được ⇒ báo, không im lặng như «đạt»
        loi.append(f"không chạy được bộ kiểm ma trận: {type(exc).__name__}")
    # 15/11/2026 (thẩm định #274, VÀNG 4): đầu ra «G3_BO_BIEN_SO hoặc đề cương nộp» chỉ đủ khi đề cương THẬT có bảng
    # biến số (cột «Mã biến») — cùng luật MT-12. Bảng G3 máy soạn mà PI chưa duyệt là việc của PI (MT-12 nhắc), không
    # phải việc agent còn nợ.
    try:
        import doi_chieu_bien_de_cuong as DC  # noqa: PLC0415

        if not (Path(out_dir) / f"G3_BO_BIEN_SO_{study}.md").is_file() and not DC.doc_de_cuong(Path(out_dir), study)[0]:
            loi.append(f"chưa có nguồn người duyệt cho bộ biến: đề cương nộp chưa có bảng biến số (cột «Mã biến») và "
                       f"chưa có G3_BO_BIEN_SO_{study}.md — soạn: python3 tools/bang_bien_g3.py soan --study {study} "
                       "--ghi")
    except Exception as exc:  # noqa: BLE001
        loi.append(f"không kiểm được nguồn người duyệt của bộ biến: {type(exc).__name__}")
    return loi


# 13/10/2026 (diễn tập trọn đường PI C1a): G1 đã chốt ghép thời gian chờ từ HIS/eHospital (CNTT/QLCL giữ bảng ghép,
# huỷ trong 30 ngày) mà CẢ hồ sơ G2 — ICF Việt/Anh lẫn DMP — không nhắc một lần; DMP §3 còn câu khuôn «bảng liên kết
# ID–tên do chủ nhiệm giữ», ICF ghi «không tồn tại dữ liệu danh tính». Doctrine dao-duc-dang-ky 4b/4d đã có luật nhưng
# không phép kiểm nào bắt ⇒ nay kiểm máy cấp nhiệm vụ (TƯ VẤN, không chặn cổng).
_HE_THONG_NGOAI_RE = re.compile(r"\b(?:HIS|eHospital|EHR|EMR|LIS|PACS)\b|hồ sơ bệnh án điện tử|hệ thống thông tin bệnh "
                                r"viện|hospital information system", re.IGNORECASE)
_AN_DANH_TUYET_DOI_RE = re.compile(r"ẩn danh hoàn toàn|nặc danh hoàn toàn|fully anonymous|completely anonymous",
                                   re.IGNORECASE)


def _tai_lieu_g2(van: str) -> Dict[str, str]:
    """{số tài liệu: thân} theo tiêu đề «## TÀI LIỆU N.» của hồ sơ G2."""
    phan = re.split(r"^## TÀI LIỆU (\d+)\.", van, flags=re.M)
    return {phan[i]: phan[i + 1] for i in range(1, len(phan) - 1, 2)}


def _kiem_g2_ghep_ngoai(out_dir: Path, study: str) -> List[str]:
    """G2-T1 — G1 đã chốt ghép dữ liệu từ hệ thống NGOÀI phiếu (HIS/eHospital/EHR…) ⇒ ICF tiếng Việt (Tài liệu 4), ICF
    tiếng Anh (Tài liệu 5, nếu có) và DMP (Tài liệu 6) phải nêu việc ghép để người tham gia và Hội đồng biết; khi có
    ghép, không được gọi toàn bộ quy trình là «ẩn danh hoàn toàn» (dao-duc-dang-ky 4b/4d).
    Không có ghép ⇒ không kiểm."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    g1 = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    if not _HE_THONG_NGOAI_RE.search(json.dumps(g1, ensure_ascii=False)):
        return []
    tep = Path(out_dir) / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    if not tep.is_file():
        return [f"G1 đã chốt ghép dữ liệu từ hệ thống ngoài nhưng chưa có hồ sơ {tep.name}"]
    van = tep.read_text(encoding="utf-8")
    tl = _tai_lieu_g2(van)
    ra = []
    try:
        import run_g2_auto as G2A  # noqa: PLC0415

        xin_mien = G2A.la_ho_so_xin_mien_icf(van)
    except Exception:  # noqa: BLE001 — không nạp được ⇒ kiểm như có phiếu (bi quan)
        xin_mien = False
    # 17/11/2026 (BTM): chủ nhiệm xin miễn phiếu đồng ý ⇒ Tài liệu 4/5 là ghi chú «không áp dụng», không người tham
    # gia nào đọc phiếu để biết về việc ghép ⇒ chỉ DMP (Tài liệu 6) phải nêu.
    tai_lieu = (("6", "DMP (Tài liệu 6)"),) if xin_mien else (
        ("4", "ICF tiếng Việt (Tài liệu 4)"), ("5", "ICF tiếng Anh (Tài liệu 5)"), ("6", "DMP (Tài liệu 6)"))
    for so, ten in tai_lieu:
        if so not in tl:
            if so != "5":
                ra.append(f"{ten}: không tìm thấy tiêu đề «## TÀI LIỆU {so}.»")
            continue
        if not _HE_THONG_NGOAI_RE.search(tl[so]):
            ra.append(f"{ten} chưa nêu việc ghép dữ liệu từ hệ thống ngoài (HIS/eHospital…) mà G1 đã chốt — ai trích, "
                      "nhóm nghiên cứu nhận gì, ai giữ bảng ghép, thời hạn huỷ (dao-duc-dang-ky 4b)")
        if _AN_DANH_TUYET_DOI_RE.search(tl[so]):
            ra.append(f"{ten} gọi quy trình là «ẩn danh hoàn toàn» trong khi có bước ghép — thuật ngữ đúng là «giả "
                      "danh hóa có kiểm soát» (dao-duc-dang-ky 4d)")
    return ra


def _kiem_crf(out_dir: Path, study: str) -> List[str]:
    """G3-T3 — CRF kỹ thuật có LUẬT KIỂM TRA: trường lựa chọn có danh sách lựa chọn, trường calc có công thức, trường số
    có khoảng hợp lệ (min/max), có ít nhất một trường bắt buộc."""
    rows, loi = _nap_bo_bien(out_dir, study)
    if rows is None:
        return loi
    ra = []
    thieu_lua_chon = [r[0] for r in rows if r[3] in ("radio", "dropdown", "checkbox") and not r[5]]
    thieu_cong_thuc = [r[0] for r in rows if r[3] == "calc" and not r[5]]
    thieu_khoang = [r[0] for r in rows if r[3] == "text" and r[7] in ("integer", "number") and not (r[8] or r[9])]
    if thieu_lua_chon:
        ra.append(f"trường lựa chọn thiếu danh sách lựa chọn: {', '.join(thieu_lua_chon[:10])}")
    if thieu_cong_thuc:
        ra.append(f"trường calc thiếu công thức: {', '.join(thieu_cong_thuc[:10])}")
    if thieu_khoang:
        ra.append(f"trường số thiếu khoảng hợp lệ (min/max): {', '.join(thieu_khoang[:10])}")
    if not any(r[10] == "y" for r in rows if r[0] != "record_id"):
        ra.append("không trường nào đánh dấu bắt buộc (Required Field?)")
    # 18/10/2026 (hội đồng G3 C1a): câu «chọn tối đa N» phải có luật chặn REDCap `@MAXCHECKED=N` (Field Annotation, phần
    # tử thứ 14 của bộ nạp G5); mã thiếu khai riêng cho một biến số phải nằm NGOÀI khoảng hợp lệ của chính biến đó
    # (trong khoảng thì không phân biệt được giá trị thật với mã thiếu).
    thieu_max = []
    for r in rows:
        m = re.search(r"tối đa\s*(\d+)", r[4], re.I)
        if r[3] == "checkbox" and m and f"@MAXCHECKED={m.group(1)}" not in (r[13] if len(r) > 13 else ""):
            thieu_max.append(r[0])
    if thieu_max:
        ra.append(f"câu «chọn tối đa N» thiếu luật @MAXCHECKED=N ở Field Annotation: {', '.join(thieu_max[:10])}")
    ra += _kiem_luat_dq(Path(out_dir), rows)
    try:
        import run_g5_auto as RG5  # noqa: PLC0415

        ma_thieu = RG5.nap_ma_thieu_theo_bien(Path(out_dir)) or {}
    except SystemExit as exc:
        return ra + [f"tệp mã thiếu theo biến hỏng: {' '.join(str(exc).split())[:200]}"]
    except Exception as exc:  # noqa: BLE001 — không nạp được ⇒ báo, không coi là đạt
        return ra + [f"không kiểm được mã thiếu theo biến: {type(exc).__name__}"]
    trong_khoang = []
    for r in rows:
        if r[0] not in ma_thieu or r[7] not in ("integer", "number"):
            continue
        try:
            lo, hi = float(r[8]), float(r[9])
        except ValueError:
            continue
        for ma in ma_thieu[r[0]]:
            try:
                if lo <= float(ma) <= hi:
                    trong_khoang.append(f"{r[0]}={ma}")
            except ValueError:
                continue
    if trong_khoang:
        ra.append(f"mã thiếu nằm TRONG khoảng hợp lệ của biến (không phân biệt được với giá trị thật): "
                  f"{', '.join(trong_khoang[:10])}")
    return ra


LUAT_DQ_TEN_FILE = "_luat-dq.csv"
COT_LUAT_DQ = ("ma_luat", "muc_do", "mo_ta", "bieu_thuc_redcap", "nguon")
MUC_DO_LUAT_DQ = ("chan", "truy_van")


def _kiem_luat_dq(out_dir: Path, rows: list) -> List[str]:
    """Luật kiểm dữ liệu chéo trường `_luat-dq.csv` (logic REDCap, dán thẳng vào mô-đun Data Quality) — THÊM 18/10/2026
    (hội đồng G3 C1a, G3-T3 RQ5: luật logic chỉ có dạng văn xuôi trong Field Note thì G5 không có gì để dựng).

    Tệp vắng ⇒ không kiểm (bộ biến không có luật chéo trường vẫn hợp lệ). Có tệp thì: đủ cột, `ma_luat` duy nhất,
    `muc_do` ∈ chan/truy_van, biểu thức không trống và cân ngoặc, MỌI tham chiếu `[bien]`/`[bien(ma)]` là biến CÓ
    THẬT của bộ biến; `(ma)` chỉ cho trường checkbox và phải nằm trong danh sách lựa chọn. Luật sai tên biến thì REDCap
    báo lỗi lúc dựng hoặc lặng lẽ không bắt được gì."""
    p = out_dir / LUAT_DQ_TEN_FILE
    if not p.exists():
        return []
    try:
        with p.open(encoding="utf-8", newline="") as f:
            doc = csv.DictReader(f)
            dong = list(doc)
            cot = list(doc.fieldnames or [])
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [f"{LUAT_DQ_TEN_FILE}: không đọc được ({type(exc).__name__})"]
    thieu = [c for c in COT_LUAT_DQ if c not in cot]
    if thieu:
        return [f"{LUAT_DQ_TEN_FILE}: thiếu cột {', '.join(thieu)}"]
    bien = {r[0]: r for r in rows}
    loi: List[str] = []
    da_co: set = set()
    for i, d in enumerate(dong, 2):
        ma = (d.get("ma_luat") or "").strip() or f"dòng {i}"
        if not (d.get("ma_luat") or "").strip() or ma in da_co:
            loi.append(f"{ma}: ma_luat trống hoặc trùng")
        da_co.add(ma)
        if (d.get("muc_do") or "").strip() not in MUC_DO_LUAT_DQ:
            loi.append(f"{ma}: muc_do phải là {'/'.join(MUC_DO_LUAT_DQ)}")
        bt = (d.get("bieu_thuc_redcap") or "").strip()
        if not bt or bt.count("(") != bt.count(")") or bt.count("[") != bt.count("]"):
            loi.append(f"{ma}: biểu thức trống hoặc lệch ngoặc")
            continue
        # tham số `'{{TÊN}}'` (02/12/2026, vd T0 = ngày Hội đồng Y đức phê duyệt): chỉ tên trong danh mục, nằm trong
        # nháy đơn; «{»/«}» lẻ ⇒ lỗi (REDCap báo lỗi cú pháp lúc dán)
        import nhap_lieu_excel as NLE  # noqa: PLC0415 — import lười

        for ten in NLE.THAM_SO_DQ_RE.findall(bt):
            if ten not in NLE.THAM_SO_DQ:
                loi.append(f"{ma}: tham số {{{{{ten}}}}} không có trong danh mục ({', '.join(NLE.THAM_SO_DQ)})")
            elif f"'{{{{{ten}}}}}'" not in bt:
                loi.append(f"{ma}: tham số {{{{{ten}}}}} phải nằm trong nháy đơn '…'")
        if "{" in NLE.THAM_SO_DQ_RE.sub("", bt) or "}" in NLE.THAM_SO_DQ_RE.sub("", bt):
            loi.append(f"{ma}: dấu ngoặc nhọn lẻ — tham số viết đúng dạng '{{{{TÊN}}}}'")
        for ten, ma_cb in re.findall(r"\[([A-Za-z][A-Za-z0-9_]*)(?:\(([^)]*)\))?\]", bt):
            r = bien.get(ten)
            if r is None:
                loi.append(f"{ma}: [{ten}] không có trong bộ biến")
            elif ma_cb and r[3] != "checkbox":
                loi.append(f"{ma}: [{ten}({ma_cb})] — chỉ trường checkbox mới có mã trong ngoặc")
            elif ma_cb and ma_cb.strip() not in {x.split(",", 1)[0].strip() for x in r[5].split("|")}:
                loi.append(f"{ma}: [{ten}({ma_cb})] — mã không có trong danh sách lựa chọn")
    return [f"luật DQ {x}" for x in loi[:10]]


def _kiem_pha_cong_cu(out_dir: Path, study: str) -> List[str]:
    """G1-T4 — pha phát triển bộ câu hỏi dựng bằng ĐÚNG `pha_phat_trien_cong_cu.py`: phiếu CVI đúng cấu trúc (cột
    «muc» + cột chuyên gia, mục không trùng, điểm thuộc thang 1–4) với ≥ 3 chuyên gia (ngưỡng I-CVI 0,78 của Polit,
    Beck & Owen 2007, PMID 17654487 cần ≥ 3); nhật ký phỏng vấn nhận thức đủ cột. Ô CHƯA CHẤM và I-CVI thấp là việc
    của hội đồng chuyên gia/chủ nhiệm — KHÔNG tính là lỗi của agent.

    THÊM 17/10/2026 (soát G1-T4 của C1a): ba biểu mẫu đề cương cam kết — hội đồng chuyên gia (thành phần + 2 câu hỏi
    mở về tính bao phủ, đúng các chuyên gia của phiếu CVI), phỏng vấn nhận thức theo người (thời gian điền phiếu),
    bảng truy xuất nguồn gốc câu hỏi (đúng các mục của phiếu CVI, có nội dung câu). Thành phần lệch đề cương hay ô
    nguồn gốc chưa điền là việc của chủ nhiệm — chỉ CẤU TRÚC được tính cho agent. ⇒ SỬA 29/11/2026: phần «ô nguồn
    gốc chưa điền» KHÔNG còn là việc của chủ nhiệm — nội dung có nguồn của bảng truy xuất do hệ soạn và kiểm
    (`_kiem_noi_dung_truy_xuat`, phân vai bác sĩ 22/11/2026).

    SỬA 29/10/2026 (tranh biện hội đồng G1 C1a, G1-TB-20261028T204958-b2aab6a1, bài học hệ thống): luật «bảng truy xuất
    BẰNG tập mục của phiếu CVI» làm hai việc sửa hợp lệ kéo ngược nhau — tách phạm vi S-CVI và phủ mọi câu của phiếu —
    nên biên bản xử lý không qua được kiểm máy. Nay: bảng truy xuất phải CHỨA mọi mục của phiếu CVI (so không phân biệt
    hoa thường) và, khi có từ điển REDCap của đề tài, phủ mọi câu của form phiếu khảo sát
    (`pha_phat_trien_cong_cu.truong_can_truy_xuat`)."""
    try:
        import pha_phat_trien_cong_cu as PCC  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        return [f"không nạp được pha_phat_trien_cong_cu: {type(exc).__name__}"]
    thu, ra = Path(out_dir) / "pha_cong_cu", []
    try:
        kq = PCC.tinh_cvi(*PCC._doc_csv(thu / "phieu_cvi.csv"))
        if kq["so_chuyen_gia"] < 3:
            ra.append(f"phiếu CVI có {kq['so_chuyen_gia']} chuyên gia < 3 — ngưỡng I-CVI 0,78 "
                      f"({PCC.NGUON_POLIT_2007}) không áp được")
    except PCC.LoiDauVao as exc:
        ra.append(f"phiếu CVI: {exc}")
    try:
        cot, _dong = PCC._doc_csv(thu / "nhat_ky_phong_van_nhan_thuc.csv")
        thieu = [c for c in PCC.COT_NHAT_KY if c not in cot]
        if thieu:
            ra.append(f"nhật ký phỏng vấn nhận thức thiếu cột: {', '.join(thieu)}")
    except PCC.LoiDauVao as exc:
        ra.append(f"nhật ký phỏng vấn nhận thức: {exc}")
    cg_cvi = muc_cvi = None
    try:
        cot_cvi, dong_cvi = PCC._doc_csv(thu / "phieu_cvi.csv")
        cg_cvi = {c for c in cot_cvi if c != PCC.COT_MUC}
        muc_cvi = {d[PCC.COT_MUC] for d in dong_cvi if d.get(PCC.COT_MUC)}
    except (PCC.LoiDauVao, KeyError):
        pass
    for ten, cot_can, lenh in (("phieu_cvi_hoi_dong.csv", PCC.COT_HOI_DONG, "bo-sung"),
                               ("nhat_ky_phong_van_nhan_thuc_theo_nguoi.csv", PCC.COT_THEO_NGUOI, "bo-sung"),
                               ("bang_truy_xuat_cau_hoi.csv", PCC.COT_TRUY_XUAT, "truy-xuat")):
        if not (thu / ten).is_file():
            ra.append(f"thiếu {ten} (đề cương mục 4.5.1) — sinh bằng `pha_phat_trien_cong_cu.py {lenh}`")
            continue
        try:
            cot, dong = PCC._doc_csv(thu / ten)
        except PCC.LoiDauVao as exc:
            ra.append(f"{ten}: {exc}")
            continue
        thieu = [c for c in cot_can if c not in cot]
        if thieu:
            ra.append(f"{ten} thiếu cột: {', '.join(thieu)}")
            continue
        if ten == "phieu_cvi_hoi_dong.csv" and cg_cvi is not None:
            ma = {d["ma_chuyen_gia"] for d in dong if d["ma_chuyen_gia"]}
            if ma != cg_cvi:
                ra.append(f"{ten}: mã chuyên gia không khớp cột của phiếu CVI ({len(ma)} ≠ {len(cg_cvi)})")
        if ten == "bang_truy_xuat_cau_hoi.csv" and muc_cvi is not None:
            ma = {d["muc"].lower() for d in dong if d["muc"]}
            thieu_muc = sorted(m for m in muc_cvi if m.lower() not in ma)
            if thieu_muc:
                ra.append(f"{ten}: thiếu mục của phiếu CVI ({', '.join(thieu_muc[:6])}"
                          f"{' …' if len(thieu_muc) > 6 else ''})")
            rong = [d["muc"] for d in dong if d["muc"] and not d["noi_dung"]]
            if rong:
                ra.append(f"{ten}: {len(rong)} mục thiếu nội dung câu")
            ra += _kiem_phu_form_phieu(Path(out_dir), study, muc_cvi, ma, PCC)
            ra += _kiem_noi_dung_truy_xuat(Path(out_dir), study, dong)
    return ra


#: Cột của bảng truy xuất phải có nội dung có nguồn (không nhãn chờ, không trống) trước khi G1 được khoá.
COT_TRUY_XUAT_CO_NGUON = (("nguon_goc", "nguồn gốc"), ("ly_do_dua_vao", "lý do đưa vào"))
# Nhãn chờ trong ngoặc vuông có chữ «CẦN» viết hoa: «[CẦN…]» và cả «[máy điền từ đề cương nộp — CẦN CHỦ NHIỆM xác
# nhận]» (đo trên BTM 29/11/2026: dạng sau lọt chốt vì không bắt đầu bằng «[CẦN»). Chữ «cần» thường trong câu văn không
# phải nhãn.
_NHAN_CHO_RE = re.compile(r"\[[^\]]*CẦN")
# Mỗi mệnh đề (tới «;», «(», «)») có chữ «đề cương» là một đoạn trích; trong đoạn đó kiểm MỌI số mục sau «§»/«mục»,
# kể cả số nối bằng «,», «và», «–» («mục 2.5.2 và 2.6.5», «§4.4.1–4.4.2»). Đo trên BTM 29/11/2026: «§4.4.2 và §4.9»
# chỉ có §4.4.2 được kiểm, §4.9 của đề cương cũ lọt.
_DOAN_DE_CUONG_RE = re.compile(r"đề cương[^;()]*", re.IGNORECASE)
_TRICH_DE_CUONG_RE = re.compile(r"(?:§\s*|mục\s+)(\d+(?:\.\d+)+(?:\s*(?:,|–|\bvà\b)\s*(?:§\s*|mục\s+)?\d+(?:\.\d+)+)*)",
                                re.IGNORECASE)
_TRICH_PHU_LUC_RE = re.compile(r"Phụ lục ([A-Z])\b", re.IGNORECASE)
_MUC_DE_CUONG_RE = re.compile(r"^#+\s+(\d+(?:\.\d+)*)\.?\s", re.MULTILINE)
_PHU_LUC_DE_CUONG_RE = re.compile(r"^#+\s+PHỤ LỤC ([A-Z])\b", re.MULTILINE | re.IGNORECASE)
# Trích tài liệu tham khảo dạng «[n]», «[2, 3]», «[21–23]»; «Tên năm [n]» (vd «KDIGO 2024 [39]») — một từ viết hoa đứng
# ngay trước năm, để «Theo KDIGO 2024 [39]» vẫn lấy đúng «KDIGO».
_SO_TLTK = r"\d+(?:\s*[,–-]\s*\d+)*"
_TRICH_TLTK_RE = re.compile(rf"\[({_SO_TLTK})\]")
_TEN_NAM_TLTK_RE = re.compile(rf"\b([A-Z][A-Za-z\-]+)\s((?:19|20)\d{{2}})\s?\[({_SO_TLTK})\]")
_MUC_TLTK_RE = re.compile(r"^(\d+)\.\s+(.+)$")


def _so_tltk(chuoi: str) -> List[int]:
    """«2, 3» ⇒ [2, 3]; «21–23» ⇒ [21, 22, 23]."""
    ra: List[int] = []
    for phan in re.split(r"\s*,\s*", chuoi.strip()):
        m = re.fullmatch(r"(\d+)\s*[–-]\s*(\d+)", phan)
        if m:
            ra += list(range(int(m.group(1)), int(m.group(2)) + 1))
        elif phan.isdigit():
            ra.append(int(phan))
    return ra


def _doc_phan_de_cuong(van: str, tieu_de: str) -> List[str]:
    """Các dòng của phần đề cương bắt đầu ở tiêu đề Markdown chứa `tieu_de`, hết ở tiêu đề cấp 1 kế tiếp."""
    dong = van.splitlines()
    bd = next((i for i, x in enumerate(dong) if x.startswith("#") and tieu_de.lower() in x.lower()), None)
    if bd is None:
        return []
    ra: List[str] = []
    for x in dong[bd + 1:]:
        if x.startswith("# "):
            break
        ra.append(x)
    return ra


def _kiem_tltk_truy_xuat(van: str, dong: List[Dict[str, str]]) -> List[str]:
    """④ Số tài liệu tham khảo trong bảng truy xuất phải khớp danh mục TLTK của đề cương nộp — THÊM 29/11/2026.

    Đo trên BTM (29/11/2026): bảng trích «ADA 2026 [2]», «KDIGO 2024 [3]», «KDIGO 2022 [4]», «CKD-EPI 2021 [39]» theo
    số của bản đề cương cũ; danh mục hiện hành [2], [3], [4] là bài trong nước khác hẳn, [39] là KDIGO 2024 — chốt mục
    §/Phụ lục không bắt được. Lỗi khi: số không có trong danh mục; «Tên năm [n]» mà mục n không mang năm đó; hoặc thân
    đề cương trích cùng «Tên năm» bằng số khác (vd đề cương «KDIGO 2024 [39]», bảng «KDIGO 2024 [3]»)."""
    tltk: Dict[int, str] = {}
    for x in _doc_phan_de_cuong(van, "TÀI LIỆU THAM KHẢO"):
        m = _MUC_TLTK_RE.match(x.strip())
        if m:
            tltk.setdefault(int(m.group(1)), m.group(2))
    if not tltk:
        return []
    than = van.split("\n# TÀI LIỆU THAM KHẢO", 1)[0]
    ten_nam: Dict[Tuple[str, str], set] = {}
    for ten, nam, so in _TEN_NAM_TLTK_RE.findall(than):
        ten_nam.setdefault((ten, nam), set()).update(_so_tltk(so))
    sai: List[str] = []
    for d in dong:
        for cot, _ten in COT_TRUY_XUAT_CO_NGUON:
            o = d.get(cot) or ""
            for so in _TRICH_TLTK_RE.findall(o):
                sai += [f"{d['muc']}: [{n}] không có trong danh mục" for n in _so_tltk(so) if n not in tltk]
            for ten, nam, so in _TEN_NAM_TLTK_RE.findall(o):
                ns = [n for n in _so_tltk(so) if n in tltk]
                if ns and not any(nam in tltk[n] for n in ns):
                    sai.append(f"{d['muc']}: «{ten} {nam} [{so}]» — TLTK {so} không mang năm {nam}")
                elif ns and (ten, nam) in ten_nam and not set(ns) & ten_nam[(ten, nam)]:
                    sai.append(f"{d['muc']}: «{ten} {nam} [{so}]» — đề cương nộp trích {ten} {nam} là "
                               f"[{', '.join(str(n) for n in sorted(ten_nam[(ten, nam)]))}]")
    if not sai:
        return []
    sai = list(dict.fromkeys(sai))
    return [f"bang_truy_xuat_cau_hoi.csv: {len(sai)} trích tài liệu tham khảo không khớp danh mục TLTK của đề cương "
            f"nộp ({', '.join(sai[:6])}{' …' if len(sai) > 6 else ''}) — sửa số theo danh mục hiện hành"]


def _kiem_phu_phieu_in(van: str, dong: List[Dict[str, str]], phu_luc: str = "PHỤ LỤC C") -> List[str]:
    """⑤ Bảng truy xuất phải phủ MỌI câu của phiếu in (cột «Mã biến» của Phụ lục C) — THÊM 29/11/2026.

    Đo trên BTM (29/11/2026): phiếu in có câu 9a–9c (`sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`) thêm sau khi sinh bảng,
    bảng không có ba dòng này; đề tài chưa có từ điển REDCap G5 nên chốt phủ form (`_kiem_phu_form_phieu`) không chạy.
    Phiếu không có cột «Mã biến» (vd bộ câu hỏi Likert của C1a, cột «Mã») ⇒ không kiểm phần này."""
    ma_phieu: List[str] = []
    cot_ma = None
    for x in _doc_phan_de_cuong(van, phu_luc):
        s = x.strip()
        if not s.startswith("|"):
            cot_ma = None
            continue
        o = [c.strip() for c in s.strip("|").split("|")]
        if any(c.lower() == "mã biến" for c in o):
            cot_ma = next(i for i, c in enumerate(o) if c.lower() == "mã biến")
            continue
        if cot_ma is not None and cot_ma < len(o):
            ma = o[cot_ma].strip("`* ")
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", ma):
                ma_phieu.append(ma)
    co = {(d.get("muc") or "").lower() for d in dong}
    thieu = list(dict.fromkeys(m for m in ma_phieu if m.lower() not in co))
    if not thieu:
        return []
    return [f"bang_truy_xuat_cau_hoi.csv: chưa phủ {len(thieu)} câu của phiếu in ({phu_luc}, cột «Mã biến»: "
            f"{', '.join(thieu[:6])}{' …' if len(thieu) > 6 else ''}) — thêm dòng kèm nguồn gốc và lý do có số mục"]


def _so_muc_trich_de_cuong(o: str) -> List[str]:
    """Mọi số mục đề cương được trích trong ô: «đề cương nộp Hội đồng mục 2.5.2 và 2.6.5» ⇒ [2.5.2, 2.6.5].

    Chỉ lấy trong mệnh đề có chữ «đề cương» (để «SAP §5» không bị coi là trích đề cương) và chỉ số nhiều cấp.
    """
    ra: List[str] = []
    for doan in _DOAN_DE_CUONG_RE.findall(o):
        for chuoi in _TRICH_DE_CUONG_RE.findall(doan):
            ra += re.findall(r"\d+(?:\.\d+)+", chuoi)
    return ra


def _kiem_noi_dung_truy_xuat(out_dir: Path, study: str, dong: List[Dict[str, str]]) -> List[str]:
    """Bảng truy xuất câu hỏi phải ĐỦ NỘI DUNG CÓ NGUỒN trước khi G1 được khoá — THÊM 29/11/2026.

    Đo trên C1a (29/11/2026): 55/60 ô nguồn gốc và 47/60 ô lý do còn «[CẦN CHỦ NHIỆM…]», nhiều ô trích «đề cương §4.5.1»
    trong khi đề cương hiện hành không còn mục đó, mà G1 vẫn báo «đạt chuẩn» — vì luật 17/10/2026 coi ô nguồn gốc chưa
    điền là việc của chủ nhiệm và chỉ kiểm CẤU TRÚC. Theo phân vai bác sĩ chốt 22/11/2026 (bác sĩ chỉ chốt đề tài, mục
    tiêu, số liệu thật; hệ làm phần còn lại đúng chuẩn) và nguyên tắc 29/11/2026 (bước chỉ khoá khi đạt chuẩn xác định
    trước), ba lỗi sau là việc của HỆ, G1 chưa đạt cho tới khi hết:
    ① ô nguồn gốc/lý do còn nhãn chờ trong ngoặc vuông có chữ «CẦN» («[CẦN…]», «[máy điền … — CẦN CHỦ NHIỆM xác
      nhận]») hoặc trống — hệ soạn từ văn bản đã chốt (đề cương nộp, SAP, văn bản gốc được
      trích) kèm số mục; nguồn không có trong văn bản thì tra văn bản gốc, không đoán;
    ② mục thiếu nguyên văn câu trên phiếu in — khi bảng đã dùng cột nguyên văn (`truy-xuat --nguyen-van`);
    ③ ô trích một mục/phụ lục của đề cương nộp mà đề cương hiện hành KHÔNG có (trích dẫn lỗi thời ⇒ mất truy nguyên);
    ④ số tài liệu tham khảo không khớp danh mục TLTK của đề cương nộp (`_kiem_tltk_truy_xuat`);
    ⑤ bảng chưa phủ câu nào của phiếu in — cột «Mã biến» của Phụ lục C (`_kiem_phu_phieu_in`)."""
    ra: List[str] = []

    def _ds(ma: List[str]) -> str:
        return f"{', '.join(ma[:6])}{' …' if len(ma) > 6 else ''}"

    for cot, ten_vi in COT_TRUY_XUAT_CO_NGUON:
        cho = [d["muc"] for d in dong
               if d.get("muc") and (_NHAN_CHO_RE.search(d.get(cot) or "") or not (d.get(cot) or "").strip())]
        if cho:
            ra.append(f"bang_truy_xuat_cau_hoi.csv: {len(cho)} ô {ten_vi} còn nhãn [CẦN…] hoặc trống ({_ds(cho)}) "
                      f"— soạn từ văn bản đã chốt (đề cương nộp, SAP, văn bản gốc được trích) kèm số mục; không đoán")
    if dong and "nguyen_van_phieu" in dong[0] and any((d.get("nguyen_van_phieu") or "").strip() for d in dong):
        thieu_nv = [d["muc"] for d in dong if d.get("muc") and not (d.get("nguyen_van_phieu") or "").strip()]
        if thieu_nv:
            ra.append(f"bang_truy_xuat_cau_hoi.csv: {len(thieu_nv)} mục thiếu nguyên văn câu trên phiếu in "
                      f"({_ds(thieu_nv)}) — sinh lại với "
                      f"`--nguyen-van exports/{study}/DE_CUONG_NOP_HOI_DONG_{study}.md`")
    de_cuong = out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
    if de_cuong.is_file():
        van = de_cuong.read_text(encoding="utf-8")
        muc_co = set(_MUC_DE_CUONG_RE.findall(van))
        phu_luc_co = {x.upper() for x in _PHU_LUC_DE_CUONG_RE.findall(van)}
        loi_thoi: List[str] = []
        for d in dong:
            for cot, _ten in COT_TRUY_XUAT_CO_NGUON:
                o = d.get(cot) or ""
                loi_thoi += [f"{d['muc']}: §{so}" for so in _so_muc_trich_de_cuong(o) if so not in muc_co]
                if "đề cương" in o.lower():
                    loi_thoi += [f"{d['muc']}: Phụ lục {pl.upper()}" for pl in _TRICH_PHU_LUC_RE.findall(o)
                                 if pl.upper() not in phu_luc_co]
        if loi_thoi:
            loi_thoi = list(dict.fromkeys(loi_thoi))
            ra.append(f"bang_truy_xuat_cau_hoi.csv: {len(loi_thoi)} trích dẫn tới mục/phụ lục đề cương không còn "
                      f"trong đề cương nộp hiện hành ({_ds(loi_thoi)}) — sửa theo số mục hiện hành")
        ra += _kiem_tltk_truy_xuat(van, dong)
        ra += _kiem_phu_phieu_in(van, dong)
    return ra


def _kiem_phu_form_phieu(out_dir: Path, study: str, muc_cvi: set, ma_truy_xuat: set, pcc: Any) -> List[str]:
    """Bảng truy xuất phủ mọi câu của form phiếu khảo sát — THÊM 29/10/2026 (G1-TB-20261028T204958-b2aab6a1). Form
    phiếu = form của từ điển REDCap chứa nhiều mục phiếu CVI nhất. Chưa có từ điển `G5_REDCap_dictionary_<mã>.csv` ⇒
    không kiểm phần này (bảng truy xuất vẫn phải chứa mọi mục phiếu CVI)."""
    td = out_dir / f"G5_REDCap_dictionary_{study}.csv"
    if not td.is_file():
        return []
    try:
        truong = pcc._doc_tu_dien(td)
    except pcc.LoiDauVao as exc:
        return [f"từ điển REDCap: {exc}"]
    muc_thuong = {m.lower() for m in muc_cvi}
    dem: Dict[str, int] = {}
    for t in truong:
        if t["ten"].lower() in muc_thuong:
            dem[t["form"]] = dem.get(t["form"], 0) + 1
    if not dem:
        return []
    form = max(dem, key=lambda f: dem[f])
    thieu = [x for x in pcc.truong_can_truy_xuat(truong, form) if x.lower() not in ma_truy_xuat]
    if not thieu:
        return []
    # 29/11/2026: lệnh gợi ý phải ĐỦ để chạy — thiếu `--nguyen-van` thì dòng mới không có nguyên văn câu hỏi trên phiếu
    # in (Phụ lục C); thiếu `--tu-dien`/`--thu-muc` thì lệnh không chạy được (đo trên C1a, G1-T4).
    goc = f"exports/{study}"
    return [f"bang_truy_xuat_cau_hoi.csv: chưa phủ {len(thieu)} câu của form «{form}» trong từ điển REDCap "
            f"({', '.join(thieu[:6])}{' …' if len(thieu) > 6 else ''}) — sinh lại bằng `pha_phat_trien_cong_cu.py "
            f"truy-xuat --muc-tu-cvi --them-form {form} --nguyen-van {goc}/DE_CUONG_NOP_HOI_DONG_{study}.md --tron "
            f"--tu-dien {goc}/G5_REDCap_dictionary_{study}.csv --thu-muc {goc}/pha_cong_cu`"]


# Dòng của đề cương lõi G1 (PHẦN 0 của A2) mà một nhiệm vụ chuyên biệt phải soạn — nhãn chép ĐÚNG khuôn
# `g1_quality_gate.build_protocol_core` (test đối chiếu với khuôn sinh thật).
_DONG_AN_TOAN_G1 = ("- Cân bằng lợi ích, nguy cơ và tính hợp lý khoa học:",
                    "- Tiêu chí dừng/chuyển/điều trị cứu hộ nếu áp dụng:")
_DONG_DU_BAO_G1 = ("- Yếu tố dự báo ứng viên:", "- Khung thời gian dự báo (prediction horizon):")
_DONG_DINH_TINH_G1 = ("- Hiện tượng trung tâm:", "- Cách tiếp cận định tính:", "- Phương pháp thu thập dữ liệu:")


def _kiem_dong_de_cuong_g1(out_dir: Path, study: str, nhan: Tuple[str, ...]) -> List[str]:
    """Các dòng `nhan` của đề cương lõi (PHẦN 0 của A2) có mặt và đã điền, đếm bằng ĐÚNG
    `g1_quality_gate.o_trong_pham_vi_g1` mà G1-AUTO-07 dùng (10/10/2026). G1-AUTO-07 vẫn của G1-T1
    (`thiet-ke-nghien-cuu` tích hợp đề cương); kiểm này chỉ ra phần NỘI DUNG mà agent chuyên trách của nhiệm vụ
    phải soạn. «N/A — <lý do>» hợp lệ như ở bộ chấm. Thiếu A2 ⇒ [] (bảng trách nhiệm đã báo «thiếu đầu ra»)."""
    a2 = Path(out_dir) / f"G1_A2_PROTOCOL_DESIGN_{study}.md"
    if not a2.is_file():
        return []
    try:
        import g1_quality_gate as G1Q  # noqa: PLC0415

        van = a2.read_text(encoding="utf-8")
        trong = G1Q.o_trong_pham_vi_g1(van)
    except Exception as exc:  # noqa: BLE001 — không chạy được bộ đếm ⇒ báo, không coi là đạt
        return [f"không kiểm được đề cương lõi: {type(exc).__name__}"]
    bat_dau = van.find("PHẦN 0 — ĐỀ CƯƠNG LÕI")
    ket_thuc = van.find("\n---", bat_dau) if bat_dau >= 0 else -1
    vung = van[bat_dau: ket_thuc if ket_thuc > 0 else len(van)] if bat_dau >= 0 else ""
    ra = [f"đề cương lõi thiếu dòng «{n[2:-1]}»" for n in nhan if n not in vung]
    ra += [f"đề cương lõi còn trống: {d}" for d in trong if d.startswith(nhan)]
    return ra


def _kiem_an_toan_thiet_ke(out_dir: Path, study: str) -> List[str]:
    """G1-T5 (RCT) — hai dòng an toàn người tham gia (cân bằng lợi ích–nguy cơ; tiêu chí dừng/chuyển/điều trị cứu hộ).
    AE/SAE, DMC và quy tắc dừng chi tiết hoãn có chủ ý cho G2 (G2-T2) và G4 (G4-T2) — không đòi ở đây."""
    return _kiem_dong_de_cuong_g1(out_dir, study, _DONG_AN_TOAN_G1)


def _kiem_dac_ta_du_bao(out_dir: Path, study: str) -> List[str]:
    """G1-T6 (prediction) — yếu tố dự báo ứng viên + khung thời gian dự báo (TRIPOD+AI) của đề cương lõi."""
    return _kiem_dong_de_cuong_g1(out_dir, study, _DONG_DU_BAO_G1)


def _kiem_thiet_ke_dinh_tinh(out_dir: Path, study: str) -> List[str]:
    """G1-T7 (qualitative) — hiện tượng trung tâm, cách tiếp cận định tính, phương pháp thu thập dữ liệu."""
    return _kiem_dong_de_cuong_g1(out_dir, study, _DONG_DINH_TINH_G1)


# Bảng trích xuất cấp nghiên cứu mà script gộp G6 đọc — cột theo ĐÚNG chú thích của `run_g6_auto._r03_srma_template`.
TEP_TRICH_XUAT_SR = "06_phan_tich_R/study_level_extraction.csv"
_COT_TX_LIEN_TUC = ("TE", "seTE")
_COT_TX_NHI_PHAN = ("event.e", "n.e", "event.c", "n.c")


def _kiem_bang_trich_xuat(out_dir: Path, study: str) -> List[str]:
    """G5-T2 (SR/MA) — `study_level_extraction.csv`: cột `study`, `year` + MỘT bộ hiệu ứng ((TE, seTE) hoặc bảng 2x2
    event.e/n.e/event.c/n.c); ≥ 2 nghiên cứu; nhãn nghiên cứu không trống, không trùng; số đọc được, seTE > 0,
    0 ≤ biến cố ≤ cỡ nhóm, cỡ nhóm > 0 (10/10/2026). Chỉ CẤU TRÚC — đúng số liệu so với bài gốc là việc của người chấm
    chéo (`meta-phan-tich`) và `kiem-chung-trich-dan`. 25/12/2026: thêm một cột trích dẫn điền đủ mọi dòng (PRISMA 2020
    mục 17), vì bài tổng quan chỉ có mã nghiên cứu thì người đọc không tìm được bài gốc."""
    import csv  # noqa: PLC0415

    from run_g7_auto import _COT_TRICH_DAN_TQ  # noqa: PLC0415 — một nguồn tên cột với bộ sinh bản thảo

    p = Path(out_dir) / TEP_TRICH_XUAT_SR
    if not p.is_file():
        return []
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            r = csv.DictReader(f)
            cot = [c.strip() for c in (r.fieldnames or [])]
            dong = [{(k or "").strip(): (v or "").strip() for k, v in d.items()} for d in r]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [f"không đọc được bảng trích xuất: {type(exc).__name__}"]
    ra: List[str] = [f"thiếu cột «{c}»" for c in ("study", "year") if c not in cot]
    bo = [b for b in (_COT_TX_LIEN_TUC, _COT_TX_NHI_PHAN) if all(c in cot for c in b)]
    if not bo:
        ra.append("thiếu bộ hiệu ứng: cần (TE, seTE) hoặc (event.e, n.e, event.c, n.c)")
    if len(dong) < 2:
        ra.append(f"chỉ có {len(dong)} nghiên cứu — phân tích gộp cần ≥ 2")
    nhan = [d.get("study", "") for d in dong]
    if any(not n for n in nhan):
        ra.append("có dòng trống nhãn nghiên cứu (cột study)")
    trung = sorted({n for n in nhan if n and nhan.count(n) > 1})
    if trung:
        ra.append(f"nhãn nghiên cứu trùng: {', '.join(trung[:5])}")
    td = next((c for c in cot if _COT_TRICH_DAN_TQ.match(c)), None)
    if td is None:
        ra.append("thiếu cột trích dẫn của từng nghiên cứu (trich_dan, pmid hoặc doi)")
    elif any(not d.get(td) for d in dong):
        ra.append(f"có dòng trống trích dẫn (cột {td})")
    for i, d in enumerate(dong, 2):
        for b in bo[:1]:
            try:
                so = {c: float(d[c]) for c in b}
            except (TypeError, ValueError):
                ra.append(f"dòng {i}: giá trị không phải số ở {', '.join(b)}")
                continue
            if b == _COT_TX_LIEN_TUC and not so["seTE"] > 0:
                ra.append(f"dòng {i}: seTE phải > 0")
            if b == _COT_TX_NHI_PHAN:
                for e, n in (("event.e", "n.e"), ("event.c", "n.c")):
                    if not (so[n] > 0 and 0 <= so[e] <= so[n]):
                        ra.append(f"dòng {i}: cần 0 ≤ {e} ≤ {n} và {n} > 0")
    return ra[:12]


def _kiem_dien_giai(out_dir: Path, study: str) -> List[str]:
    """G6-T3 — bản diễn giải `G6_DIEN_GIAI_<mã>.md` theo ĐÚNG `tools/dien_giai_ket_qua.kiem` mà agent dùng: số liệu
    truy nguyên tệp kết quả, văn phong không diễn giải quá mức (ngôn ngữ nhân quả theo thiết kế), bảng biểu đủ chuẩn."""
    try:
        import dien_giai_ket_qua as DG  # noqa: PLC0415
        import skill_standards as SK  # noqa: PLC0415

        try:
            tk = SK.dac_ta_thiet_ke(Path(out_dir)).get("design_code")
        except Exception:  # noqa: BLE001 — không suy được thiết kế ⇒ bỏ kiểm ngôn ngữ nhân quả, phần khác vẫn kiểm
            tk = None
        return DG.kiem(study, Path(out_dir), tk)
    except Exception as exc:  # noqa: BLE001 — thiếu tệp đã báo ở «thiếu đầu ra»; lỗi khác ⇒ báo, không coi là đạt
        if type(exc).__name__ == "LoiDauVao":
            return []
        return [f"không kiểm được bản diễn giải: {type(exc).__name__}"]


TEP_SO_TRANG_THAI = "SO_TRANG_THAI_{study}.md"


def _kiem_de_cuong_nop(out_dir: Path, study: str) -> List[str]:
    """G10-T4 — bản đề cương nộp Hội đồng qua công cụ kiểm máy `kiem_de_cuong_nop_hoi_dong.py` (15/10/2026)."""
    try:
        import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001 — không chấm được ≠ đạt
        return [f"không nạp được kiem_de_cuong_nop_hoi_dong: {type(exc).__name__}"]
    return KDN.kiem(Path(out_dir), study)


def _kiem_so_trang_thai(out_dir: Path, study: str) -> List[str]:
    """G10-T3 — sổ trạng thái RIÊNG của đề tài `exports/<mã>/SO_TRANG_THAI_<mã>.md` (10/10/2026): đúng schema
    `_SO-TRANG-THAI-CHECKPOINT.md` theo ĐÚNG `clinical_checkpoint.parse_checkpoint_log/validate_entries`; mọi khối thuộc
    đề tài này (nhãn mở đầu bằng mã đề tài), loại «nghiên cứu», cổng G0–G10, ngày không lùi (chỉ nối thêm); mọi cổng
    có bản ghi APPROVED trong `approval_ledger.json` của đề tài đều có khối checkpoint (sổ cái ghi đủ mốc đã ký — chỉ
    đối chiếu mốc, KHÔNG xác minh chữ ký; đó là việc của gate_contract)."""
    p = Path(out_dir) / TEP_SO_TRANG_THAI.format(study=study)
    if not p.is_file():
        return []
    try:
        khoi = CC.parse_checkpoint_log(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        return [f"không đọc được sổ trạng thái: {type(exc).__name__}"]
    except CC.CheckpointFormatError as exc:
        return [f"sổ trạng thái ghi hỏng: {exc}"]
    if not khoi:
        return ["sổ trạng thái chưa có khối «## CHECKPOINT [YYYY-MM-DD] — đề tài/ca: …» nào"]
    ra = [f"khối #{v.entry_index + 1}: {v.code} — {v.message}" for v in CC.validate_entries(khoi)]
    ngay_truoc = ""
    da_ghi = set()
    for e in khoi:
        nhan = f"khối #{e.index + 1}"
        if not e.case_label.startswith(study):
            ra.append(f"{nhan}: nhãn «{e.case_label[:40]}» không mở đầu bằng mã đề tài {study} — mỗi đề tài một "
                      "sổ riêng")
        if "nghiên cứu" not in e.loai_nhiem_vu.casefold():
            ra.append(f"{nhan}: loai_nhiem_vu phải là «nghiên cứu»")
        cong = (e.cong_vua_qua.split() or [""])[0]
        if not re.fullmatch(r"G(?:10|[0-9])", cong):
            ra.append(f"{nhan}: cong_vua_qua «{e.cong_vua_qua[:20]}» không phải cổng G0–G10")
        da_ghi.add(cong)
        ngay = e.ngay.strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", ngay):
            continue  # sai định dạng đã báo ở validate_entries (INVALID_DATE)
        try:
            datetime.strptime(ngay, "%Y-%m-%d")
        except ValueError:
            ra.append(f"{nhan}: ngày {ngay} không có thật trên lịch")
            continue
        if ngay_truoc and ngay < ngay_truoc:
            ra.append(f"{nhan}: ngày {ngay} lùi so với khối trước ({ngay_truoc}) — sổ chỉ nối thêm ở cuối")
        ngay_truoc = ngay
    so_cai = Path(out_dir) / "approval_ledger.json"
    if so_cai.is_file():
        try:
            ban_ghi = json.loads(so_cai.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ban_ghi = None
        if not isinstance(ban_ghi, list):
            ra.append("không đọc được approval_ledger.json để đối chiếu mốc cổng đã ký")
        else:
            da_ky = sorted({str(r.get("gate_id") or r.get("gate") or "").strip() for r in ban_ghi
                            if isinstance(r, dict) and r.get("decision") == "APPROVED"} - {""},
                           key=lambda g: (len(g), g))
            thieu = [g for g in da_ky if g not in da_ghi]
            if thieu:
                ra.append(f"sổ trạng thái thiếu khối checkpoint cho cổng đã ký: {', '.join(thieu)}")
    return ra



# Kế hoạch đánh giá kinh tế y tế (G1-T8) — trường cố định «- **<Trường>:** <giá trị>» (10/10/2026). Tên trường là
# HỢP ĐỒNG (tài liệu `kinh-te-y-te` chép đúng khuôn này; test đối chiếu).
TEP_KINH_TE = "G1_KINH_TE_Y_TE_{study}.md"
TRUONG_KINH_TE = ("Loại đánh giá", "Quan điểm phân tích", "Can thiệp và so sánh", "Khung thời gian", "Tỷ lệ chiết khấu",
                  "Kết cục sức khoẻ và đơn vị", "Nguồn chi phí, năm giá, đơn vị tiền tệ",
                  "Ngưỡng sẵn lòng chi trả (WTP)",
                  "Phân tích độ nhạy", "Chuẩn báo cáo")
_NGUON = re.compile(r"PMID[:\s]*\d{6,9}|\b10\.\d{4,9}/\S+|https?://\S+|chủ nhiệm ấn định", re.I)


def _kiem_kinh_te(out_dir: Path, study: str) -> List[str]:
    """G1-T8 — `G1_KINH_TE_Y_TE_<mã>.md`: đủ 10 trường đã điền (không «[CẦN»); loại ∈ CEA/CUA/CBA/BIA; chuẩn báo cáo
    khớp loại (BIA ⇒ ISPOR BIA GPP II; CEA/CUA/CBA ⇒ CHEERS 2022); CEA/CUA ⇒ ngưỡng WTP có nguồn (PMID/DOI/URL hoặc
    «chủ nhiệm ấn định»); nguồn chi phí có nguồn — KHÔNG bịa đơn giá/ngưỡng; tỷ lệ chiết khấu là % hoặc «N/A — lý do»;
    không PII; có «Cần bác sĩ kiểm chứng». Chỉ CẤU TRÚC — đúng/sai phương pháp do người chấm chéo."""
    p = Path(out_dir) / TEP_KINH_TE.format(study=study)
    if not p.is_file():
        return []
    van = p.read_text(encoding="utf-8")
    gia_tri: Dict[str, str] = {}
    for t in TRUONG_KINH_TE:
        m = re.search(rf"^-\s*\*\*{re.escape(t)}:\*\*\s*(.*)$", van, re.M)
        gia_tri[t] = m.group(1).strip() if m else ""
    ra = [f"thiếu/trống trường «{t}»" for t, v in gia_tri.items() if not v or "[CẦN" in v]
    loai = set(re.findall(r"\b(CEA|CUA|CBA|BIA)\b", gia_tri["Loại đánh giá"]))
    if gia_tri["Loại đánh giá"] and not loai:
        ra.append("«Loại đánh giá» phải nêu CEA, CUA, CBA hoặc BIA")
    chuan = gia_tri["Chuẩn báo cáo"]
    if "BIA" in loai and "ISPOR" not in chuan:
        ra.append("BIA ⇒ «Chuẩn báo cáo» phải là ISPOR BIA GPP II")
    if loai & {"CEA", "CUA", "CBA"} and "CHEERS 2022" not in chuan:
        ra.append("CEA/CUA/CBA ⇒ «Chuẩn báo cáo» phải là CHEERS 2022")
    if loai & {"CEA", "CUA"} and gia_tri["Ngưỡng sẵn lòng chi trả (WTP)"] and not _NGUON.search(
            gia_tri["Ngưỡng sẵn lòng chi trả (WTP)"]):
        ra.append("ngưỡng WTP phải kèm nguồn (PMID/DOI/URL) hoặc «chủ nhiệm ấn định» — không tự đặt")
    if gia_tri["Nguồn chi phí, năm giá, đơn vị tiền tệ"] and not _NGUON.search(
            gia_tri["Nguồn chi phí, năm giá, đơn vị tiền tệ"]):
        ra.append("nguồn chi phí phải kèm nguồn (PMID/DOI/URL) hoặc «chủ nhiệm ấn định» — không bịa đơn giá")
    ck = gia_tri["Tỷ lệ chiết khấu"]
    if ck and not (re.search(r"\d+(?:[.,]\d+)?\s*%", ck) or re.match(r"N/A\s*—\s*\S", ck)):
        ra.append("«Tỷ lệ chiết khấu» ghi % (vd 3%/năm) hoặc «N/A — <lý do>»")
    if "cần bác sĩ kiểm chứng" not in van.casefold():
        ra.append("thiếu dòng «Cần bác sĩ kiểm chứng»")
    _quet_pii("kế hoạch kinh tế y tế", van, ra)
    return ra


# Hiệu đính song ngữ (G7-T2): bản tiếng Anh `G7_A8_MANUSCRIPT_EN_<mã>.md` phải BẢO TOÀN TUYỆT ĐỐI số liệu và trích
# dẫn của bản thảo gốc `G7_A8_MANUSCRIPT_<mã>.md` (10/10/2026).
TEP_BAN_THAO_EN = "G7_A8_MANUSCRIPT_EN_{study}.md"
_NGAY_THANG = re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{1,2}/\d{4}\b")
_SO_TOKEN = re.compile(r"\d+(?:[.,]\d+)*")
_PMID = re.compile(r"PMID[:\s]*(\d{6,9})", re.I)
_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s)\]>,;]+)")
_CHU_VIET = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def _kiem_hieu_dinh(out_dir: Path, study: str) -> List[str]:
    """G7-T2 — bản tiếng Anh giữ ĐỦ mọi con số (so theo chuỗi chữ số, bỏ dấu phân cách — «0,85» = «0.85», «1.000» =
    «1,000»; bỏ ngày dạng dd/mm/yyyy, mm/yyyy vì tiếng Anh viết chữ), mọi PMID, mọi DOI của bản gốc; ≤ 5% dòng còn
    chữ tiếng Việt (chưa dịch). Thừa số ở bản tiếng Anh không tính lỗi. Chỉ CẤU TRÚC — văn phong do người chấm chéo."""
    from collections import Counter  # noqa: PLC0415

    dich = Path(out_dir) / TEP_BAN_THAO_EN.format(study=study)
    if not dich.is_file():
        return []
    goc = Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md"
    if not goc.is_file():
        return [f"thiếu bản gốc {goc.name} để đối chiếu số liệu và trích dẫn"]
    vg, vd = goc.read_text(encoding="utf-8"), dich.read_text(encoding="utf-8")
    # 25/12/2026: bản tiếng Anh dịch từ bản GỬI ĐI (không còn tên tệp, mã phân tích, PMID giữa câu của bản làm việc)
    if "[CẦN" not in vg and (Path(out_dir) / "study_meta.json").is_file():
        import ban_nop_g7 as BN  # noqa: PLC0415

        vg = BN.ban_gui_di(out_dir, study)

    def so(v: str) -> Counter:
        return Counter(re.sub(r"[.,]", "", t) for t in _SO_TOKEN.findall(_NGAY_THANG.sub(" ", v)))

    ra = []
    mat = so(vg) - so(vd)
    if mat:
        ra.append(f"bản tiếng Anh mất {sum(mat.values())} con số của bản gốc (vd {', '.join(sorted(mat)[:6])}) — "
                  "số liệu phải bảo toàn tuyệt đối")
    for ten, bt in (("PMID", _PMID), ("DOI", _DOI)):
        thieu = sorted(set(bt.findall(vg)) - set(bt.findall(vd)))
        if thieu:
            ra.append(f"bản tiếng Anh thiếu {ten}: {', '.join(thieu[:5])}")
    dong = [d for d in vd.splitlines() if d.strip()]
    viet = [i for i, d in enumerate(vd.splitlines(), 1) if d.strip() and _CHU_VIET.search(d)]
    if dong and len(viet) > 0.05 * len(dong):
        ra.append(f"{len(viet)}/{len(dong)} dòng còn chữ tiếng Việt (vd dòng {', '.join(map(str, viet[:5]))}) — "
                  "chưa dịch xong")
    return ra


def _kiem_sap_rct(out_dir: Path, study: str) -> List[str]:
    """G4-T2 (RCT) — SAP §13 giữa kỳ/quy tắc dừng · §14 DMC · §15 tổn hại/ngừng/tuân thủ có mặt và không còn ô trống,
    theo ĐÚNG hàm `approve_gate._g4_sections_still_draft` mà bước ký G4 dùng (chỉ lấy §13–§15 — §1–§12 là của G4-T1)."""
    sap = Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md"
    if not sap.is_file():
        return []
    try:
        import approve_gate as AG  # noqa: PLC0415

        con = AG._g4_sections_still_draft(sap.read_text(encoding="utf-8"), "rct")
    except Exception as exc:  # noqa: BLE001 — không chạy được bộ kiểm ⇒ báo, không coi là đạt
        return [f"không kiểm được SAP §13–§15: {type(exc).__name__}"]
    return [f"SAP {m}" for m in con if m.startswith(("§13", "§14", "§15"))]


def _kiem_tong_hop_g0(out_dir: Path, study: str) -> List[str]:
    """G0-T3 — `G0_TONG_HOP_BANG_CHUNG_<mã>.json` theo ĐÚNG `tools/g0_tong_hop.kiem_tong_hop` mà bộ sinh A1 dùng: sàng
    lọc ĐỦ mọi PMID nền của checkpoint, nguồn bổ sung có PMID/DOI + cách tìm, tóm lược dẫn PMID liên quan trực tiếp,
    đã kiểm rút bài, không PII (10/10/2026 — biên bản DG G0-T3 của C1a)."""
    import g0_tong_hop as GT  # noqa: PLC0415

    du_lieu, loi_doc = GT.doc(out_dir, GT.TEP_TONG_HOP, study)
    if loi_doc:
        return [loi_doc]
    if du_lieu is None:
        return []
    try:
        cp = json.loads((Path(out_dir) / "G0_checkpoint.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ["không đọc được G0_checkpoint.json để đối chiếu tập PMID nền"]
    pr = cp.get("pubmed_results") if isinstance(cp.get("pubmed_results"), dict) else {}
    # 17/10/2026 (hội đồng G0 C1a, RQ5): đối chiếu cả nhánh KHÔNG lọc của lượt tìm (raw) — trước đây kiểm máy trả []
    # trong khi 13 PMID bộ lọc đã loại chưa ai sàng. 08/12/2026: đọc qua CÙNG hàm với G0-AUTO-09 (GT.doc_khong_loc).
    return GT.kiem_tong_hop(du_lieu, pr.get("all_pmids") or cp.get("pmids_verified") or [], GT.doc_khong_loc(out_dir))


def _kiem_khoang_trong_g0(out_dir: Path, study: str) -> List[str]:
    """G0-T4 — `G0_KHOANG_TRONG_<mã>.json` theo ĐÚNG `tools/g0_tong_hop.kiem_khoang_trong`: bảng guideline/văn bản quy
    phạm ≥ 1 dòng, phát biểu khoảng trống 1–2 câu không tuyệt đối hoá, loại + mức tính mới, trạng thái từng nguồn, nháp
    FINER đủ 5 khoá với F/E để PI quyết (10/10/2026 — biên bản DG G0-T4 của C1a)."""
    import g0_tong_hop as GT  # noqa: PLC0415

    du_lieu, loi_doc = GT.doc(out_dir, GT.TEP_KHOANG_TRONG, study)
    if loi_doc:
        return [loi_doc]
    if du_lieu is None:
        return []
    # 08/12/2026 (T4 v2): tổng quan làm nền phải là bài ĐÃ sàng ở T3 — cùng đối chiếu với G0-AUTO-09.
    t3, _ = GT.doc(out_dir, GT.TEP_TONG_HOP, study)
    return GT.kiem_khoang_trong(du_lieu, GT.pmid_da_sang(t3) if t3 is not None else None)


# Kiểm máy CẤP NHIỆM VỤ (10/10/2026) cho nhiệm vụ mà bộ chấm cổng không có tiêu chí: KHÔNG phải tiêu chí cổng, không đổi
# trạng thái cổng; lỗi ⇒ việc của agent nhiệm vụ trong bảng trách nhiệm. Chỉ kiểm CẤU TRÚC — chất lượng nội dung (đủ
# biến cho câu hỏi/DAG…) vẫn do đánh giá chéo bảo đảm.
KIEM_NHIEM_VU: Dict[str, Tuple[str, Any]] = {
    "G0-T3": ("tổng hợp bằng chứng: sàng lọc đủ mọi PMID nền · nguồn bổ sung có cách tìm · tóm lược dẫn PMID liên quan "
              "trực tiếp · đã kiểm rút bài", _kiem_tong_hop_g0),
    "G0-T4": ("khoảng trống: bảng guideline/văn bản quy phạm · phát biểu 1–2 câu không tuyệt đối hoá · loại + mức tính "
              "mới · trạng thái nguồn · nháp FINER (F/E để PI quyết) · đặc trưng PICOS + lý do khoảng trống theo "
              "Robinson 2011 + tổng quan làm nền đã sàng ở T3 (g0/khoang_trong/v2)", _kiem_khoang_trong_g0),
    "G1-T4": ("pha phát triển bộ câu hỏi: phiếu CVI đúng cấu trúc, ≥ 3 chuyên gia; nhật ký phỏng vấn nhận thức đủ cột; "
              "biểu mẫu hội đồng (thành phần + 2 câu hỏi mở), nhật ký theo người, bảng truy xuất khớp phiếu CVI",
              _kiem_pha_cong_cu),
    "G1-T5": ("đề cương lõi RCT: dòng cân bằng lợi ích–nguy cơ + tiêu chí dừng/chuyển/cứu hộ có mặt và đã điền",
              _kiem_an_toan_thiet_ke),
    "G1-T6": ("đề cương lõi: dòng yếu tố dự báo ứng viên + khung thời gian dự báo có mặt và đã điền",
              _kiem_dac_ta_du_bao),
    "G1-T7": ("đề cương lõi: dòng hiện tượng trung tâm + cách tiếp cận + phương pháp thu thập có mặt và đã điền",
              _kiem_thiet_ke_dinh_tinh),
    "G2-T1": ("hồ sơ G2 nêu việc ghép dữ liệu từ hệ thống ngoài mà G1 đã chốt (ICF Việt/Anh + DMP) và không gọi «ẩn "
              "danh hoàn toàn» khi có ghép (dao-duc-dang-ky 4b/4d)", _kiem_g2_ghep_ngoai),
    "G3-T2": ("bộ biến G5 nạp được + không biến định danh trực tiếp + phủ mục tiêu (ma trận) + có nguồn người duyệt "
              "(bảng G3 hoặc bảng «Mã biến» của đề cương nộp)", _kiem_bo_bien_so),
    "G3-T3": ("luật kiểm tra CRF: lựa chọn · công thức calc · khoảng hợp lệ · trường bắt buộc", _kiem_crf),
    "G4-T2": ("SAP RCT §13 giữa kỳ/dừng · §14 DMC · §15 tổn hại có mặt và đã điền", _kiem_sap_rct),
    "G5-T2": ("bảng trích xuất SR/MA: cột study/year + (TE, seTE) hoặc 2x2; ≥ 2 nghiên cứu; số hợp lệ",
              _kiem_bang_trich_xuat),
    "G6-T3": ("bản diễn giải: số liệu truy nguyên tệp kết quả · văn phong không diễn giải quá mức · bảng biểu đủ chuẩn",
              _kiem_dien_giai),
    "G10-T3": ("sổ trạng thái riêng của đề tài: đúng schema, mọi khối thuộc đề tài, ngày không lùi, đủ mốc cổng đã ký",
               _kiem_so_trang_thai),
    "G10-T4": ("đề cương nộp Hội đồng: đủ cặp .md/.docx khớp nhau · đủ chương · không ký hiệu nội bộ/tên biến "
               "trong văn xuôi · cỡ mẫu khớp G3 · PMID trong biên nhận A12 · không PII liên lạc "
               "(kiem_de_cuong_nop_hoi_dong.py)",
               _kiem_de_cuong_nop),
    "G1-T8": ("kế hoạch kinh tế y tế: đủ 10 trường, loại CEA/CUA/CBA/BIA, chuẩn báo cáo khớp loại, WTP/chi phí có "
              "nguồn",
              _kiem_kinh_te),
    "G7-T2": ("bản tiếng Anh bảo toàn tuyệt đối số liệu + PMID + DOI của bản gốc; không còn đoạn chưa dịch",
              _kiem_hieu_dinh),
}


def nhiem_vu_khong_tieu_chi(gate: str) -> List[str]:
    """Nhiệm vụ của cổng KHÔNG gắn tiêu chí máy nào (không chịu, không chuẩn bị, không là lựa chọn của ô có điều kiện)
    — chất lượng đầu ra của chúng CHỈ được bảo đảm bằng đánh giá chéo của hội đồng (10/10/2026)."""
    co = set()
    for spec in PHAN_CONG.get(gate, {}).values():
        if spec.startswith("^"):
            continue
        co.update([spec.partition("@")[2]] if "@" in spec else spec.split("|"))
    return [nv["ma"] for nv in NHIEM_VU.get(gate, []) if nv["ma"] not in co]


def danh_gia_cheo_moi_nhat(gate: str, out_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Biên bản đánh giá chéo HỢP LỆ mới nhất của từng nhiệm vụ — {mã: {trang_thai: qua|tra_ve_sua|bat_dong|cu, id}}.
    Biên bản còn hiệu lực được ưu tiên; chỉ có biên bản CŨ (tài liệu đã đổi) ⇒ «cu»."""
    hieu_luc: Dict[str, Tuple[Dict[str, Any], Dict[str, Any]]] = {}
    cu: Dict[str, Tuple[Dict[str, Any], Dict[str, Any]]] = {}
    for bb in doc_bien_ban(out_dir, gate):
        if bb.get("_hong") or bb.get("loai") != "danh_gia_cheo":
            continue
        kq = kiem_bien_ban(bb, out_dir)
        if not kq["hop_le"]:
            continue
        ma = str((bb.get("dau_ra") or {}).get("ma_nhiem_vu"))
        dich = cu if kq["cu"] else hieu_luc
        truoc = dich.get(ma)
        if truoc is None or _moc_thoi_gian(bb.get("thoi_diem")) >= _moc_thoi_gian(truoc[0].get("thoi_diem")):
            dich[ma] = (bb, kq["tom_tat"])
    ra: Dict[str, Dict[str, Any]] = {}
    for ma, (bb, tom) in hieu_luc.items():
        kl = tom.get("ket_luan_chung")
        ra[ma] = {"trang_thai": kl if kl in ("qua", "tra_ve_sua", "da_sua_cho_cham_lai") else "bat_dong",
                  "id": bb.get("id"), "xu_ly": tom.get("xu_ly")}
    for ma, (bb, _tom) in cu.items():
        ra.setdefault(ma, {"trang_thai": "cu", "id": bb.get("id")})
    return ra


@_trong_bo_dem
def trach_nhiem(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    """BẢNG TRÁCH NHIỆM của điều phối cổng `gate` (chỉ đọc) — 09/10/2026.

    Chấm SỐNG cổng, gán mỗi tiêu chí chưa đạt cho bên chịu trách nhiệm theo PHAN_CONG, kiểm đầu ra của từng nhiệm vụ áp
    dụng, rồi kết luận PHẦN VIỆC CỦA AGENT của cổng: DAT_TIEU_CHI (mọi tiêu chí đạt) · AGENT_XONG_CHO_NGUOI (phần agent
    xong, chỉ còn việc của người có thẩm quyền — đã có hồ sơ + lệnh) · AGENT_CON_VIEC · CHO_CONG_TRUOC (tiêu chí tiền đề
    chưa đạt — điều phối cổng trước chịu trách nhiệm) · CHUA_PHAN_CONG (bộ chấm phát mã chưa gán — lỗi hệ, sửa bảng) ·
    KHONG_DO_DUOC. Không mở/chặn cổng: cổng vẫn do bộ chấm + chữ ký người."""
    out_dir = Path(out_dir)
    song = cham_song(study, gate, out_dir)
    rows = hang_tieu_chi(song.pop("_bao_cao", None))
    try:
        import skill_standards as SK  # noqa: PLC0415

        ma_tk = SK.dac_ta_thiet_ke(out_dir).get("design_code")
    except Exception:  # noqa: BLE001 — không suy được thiết kế ⇒ điều kiện thiết kế = chưa xác định
        ma_tk = None
    dat, agent_con, cho_nguoi, cho_truoc, chua_gan = [], [], [], [], []
    for r in rows:
        pc = phan_cong(gate, r["id"], ma_tk, Path(out_dir))
        if r["status"] == "PASS":
            dat.append(r["id"])
            continue
        muc = {"id": r["id"], "status": r["status"], "label": r["label"], "viec": r["action"] or r["evidence"]}
        # 10/10/2026: tiêu chí giao agent mà bộ chấm báo phần còn lại chỉ là ô GỬI ĐÍCH DANH người («CHỜ NGƯỜI (vai)»)
        # ⇒ chờ người — agent đã làm hết phần của mình, đòi thêm là giao việc không làm được
        # (C1a G1-AUTO-07, G4-AUTO-10).
        m_nguoi = _CHO_NGUOI.match(str(r.get("evidence") or ""))
        if m_nguoi and pc is not None and pc["loai"] == "agent":
            cho_nguoi.append({**muc, "viec": r["evidence"], "vai": m_nguoi.group(1).strip(),
                              "chuan_bi": pc["nhiem_vu"], "agent_chuan_bi": pc["agent"]})
            continue
        if pc is None:
            chua_gan.append(muc)
        elif pc["loai"] == "agent":
            agent_con.append({**muc, "nhiem_vu": pc["nhiem_vu"], "agent": pc["agent"]})
        elif pc["loai"] == "nguoi":
            cho_nguoi.append({**muc, "vai": pc["vai"], "chuan_bi": pc["chuan_bi"], "agent_chuan_bi": pc["agent"]})
        else:
            cho_truoc.append({**muc, "cong": pc["cong"]})
    nhiem_vu = []
    khai = doc_ap_dung(gate, out_dir)
    for nv in NHIEM_VU.get(gate, []):
        ap = _ap_dung(nv, ma_tk, khai, Path(out_dir))
        thieu = [d for d in nv["dau_ra"] if not co_dau_ra(out_dir, study, d)] if ap else []
        nhiem_vu.append({"ma": nv["ma"], "agent": nv["agent"], "ap_dung": ap, "dieu_kien": nv.get("dieu_kien"),
                         "dau_ra_thieu": thieu, "khai_ap_dung": khai.get(nv["ma"])})
        for d in thieu:
            agent_con.append({"id": f"{nv['ma']}:dau-ra", "status": "BLOCK", "label": f"đầu ra {d}",
                              "viec": f"{nv['agent']} sinh {d.replace('<mã>', study)} bằng công cụ thật của cổng",
                              "nhiem_vu": nv["ma"], "agent": nv["agent"], "dau_ra": d})
    # 10/10/2026: kết quả đánh giá chéo của hội đồng là một phần trách nhiệm — đầu ra bị TRẢ VỀ SỬA là việc agent còn
    # nợ; nhiệm vụ không có tiêu chí máy chỉ được bảo đảm chất lượng bằng đánh giá chéo (chưa đánh giá ⇒ nói thật).
    danh_gia = danh_gia_cheo_moi_nhat(gate, out_dir)
    khong_tc = set(nhiem_vu_khong_tieu_chi(gate))
    chi_danh_gia = []
    for n in nhiem_vu:
        dg = danh_gia.get(n["ma"], {"trang_thai": "chua_danh_gia", "id": None})
        n["danh_gia_cheo"] = dg
        if n["ap_dung"] is False:
            continue
        if dg["trang_thai"] == "tra_ve_sua":
            agent_con.append({"id": f"{n['ma']}:danh-gia-cheo", "status": "REVIEW", "label": "hội đồng trả về sửa",
                              "viec": f"sửa theo biên bản {dg['id']} rồi đánh giá chéo lại", "nhiem_vu": n["ma"],
                              "agent": n["agent"]})
        if n["ma"] in khong_tc:
            # 17/10/2026 (bác sĩ chọn «tách dòng chưa tới lượt»): đầu ra CHƯA CÓ ⇒ chưa có gì để chấm chéo (C1a: G6-T3
            # cần dữ liệu thật, G7-T2 cần bản thảo) — đo bất kể áp dụng đã suy được hay chưa, để tách khỏi «chất lượng
            # chưa bảo đảm» mà vẫn hiện, không bao giờ thành «đạt».
            chua_co = [d.replace("<mã>", study) for d in (_nhiem_vu(gate, n["ma"]) or {}).get("dau_ra", ())
                       if not (out_dir / d.replace("<mã>", study)).is_file()]
            chi_danh_gia.append({"ma": n["ma"], "agent": n["agent"], "ap_dung": n["ap_dung"],
                                 "danh_gia_cheo": dg["trang_thai"], "dau_ra_chua_co": chua_co})
        kiem = KIEM_NHIEM_VU.get(n["ma"])
        # Chỉ kiểm khi CHẮC nhiệm vụ áp dụng (ap_dung True) — nhiệm vụ có điều kiện chưa suy được thiết kế không bị
        # kiểm theo giả định (vd §13–§15 chỉ có ở SAP RCT).
        if kiem and n["ap_dung"] is True and not n["dau_ra_thieu"]:
            loi_kiem = kiem[1](out_dir, study)
            n["kiem_may"] = {"mo_ta": kiem[0], "loi": loi_kiem}
            agent_con += [{"id": f"{n['ma']}:kiem-may", "status": "REVIEW", "label": kiem[0], "viec": loi,
                           "nhiem_vu": n["ma"], "agent": n["agent"]} for loi in loi_kiem]
    # Việc agent chưa tới lượt vì tiêu chí tiền đề CỦA CÙNG CỔNG còn chờ cổng trước (CHI_SAU_TIEU_CHI) ⇒ chuyển sang chờ
    # cổng trước, vẫn giữ nguyên việc để điều phối biết bước kế tiếp.
    tien_de_chua_dat = {m["id"]: m for m in cho_truoc}
    phu_thuoc = CHI_SAU_TIEU_CHI.get(gate, {})
    con_lai = []
    for m in agent_con:
        goc = phu_thuoc.get(m.get("dau_ra") or m["id"])
        if goc in tien_de_chua_dat:
            cho_truoc.append({**m, "cong": tien_de_chua_dat[goc]["cong"], "chua_toi_luot_vi": goc,
                              "viec": f"{m['viec']} — chưa tới lượt: chờ {goc} "
                                      f"({', '.join(tien_de_chua_dat[goc]['cong'])})"})
        else:
            con_lai.append(m)
    agent_con = con_lai
    # 15/11/2026 (bác sĩ: «đã có kiểm tra chéo, điều phối nhưng đã không thực hiện được và được báo cáo hoàn thiện»):
    # «hoàn thiện» của một cổng PHẢI qua các trục nhất quán xuyên cổng thuộc cổng đó (TRUC_THEO_CONG
    # — gồm biến ↔ đề cương, công cụ ↔ từ điển, mục tiêu ↔ SAP, chọn mẫu ↔ cỡ mẫu). Lệch cứng ⇒ việc của điều phối cổng
    # (không bao giờ DAT_TIEU_CHI); lệch mềm ⇒ chờ chủ nhiệm quyết, trừ trục tự khai cổng phải sửa (`khau_xu_ly`,
    # 27/12/2026) ⇒ việc của agent cổng đó, cổng sau nó chờ; chưa đủ để so ⇒ liệt kê, không quy là khớp.
    nq_cong = nhat_quan_cua_cong(study, gate, out_dir)
    for k in nq_cong:
        muc_nq = {"id": f"{gate}:nhat-quan-{k['ma']}", "label": f"nhất quán xuyên cổng — {k['ten']}",
                  "viec": k["ghi_chu"]}  # fmt: skip
        khau = k.get("khau_xu_ly") if k.get("khau_xu_ly") in CONG else None
        if k["muc"] == "lech_cung" or khau == gate:
            agent_con.append({**muc_nq, "status": "BLOCK", "nhiem_vu": None, "agent": dieu_phoi_cong(gate)})
        elif khau:
            if CONG.index(khau) < CONG.index(gate):  # khâu SAU phải sửa thì không phải việc của cổng này
                cho_truoc.append({**muc_nq, "status": "BLOCK", "cong": [khau]})
        elif k["muc"] == "lech_mem":
            cho_nguoi.append({**muc_nq, "status": "REVIEW", "vai": "PI", "chuan_bi": None,
                              "agent_chuan_bi": dieu_phoi_cong(gate)})
    import cong_song as CS  # noqa: PLC0415

    bi_chan = CS.muc_cua_trang_thai(song.get("status")) == "BLOCKED"
    phat_ra = {r["id"] for r in rows}
    chua_cham = sorted(set(PHAN_CONG.get(gate, {})) - phat_ra)
    if bi_chan:
        # Bộ chấm DỪNG SỚM (vd G6 thiếu tệp đầu vào) không phát các tiêu chí tiền đề ⇒ tự chấm sống cổng tiền đề theo
        # bảng phân công; cổng tiền đề chưa PASS ⇒ cổng này chờ cổng trước, không quy là «agent còn việc».
        da_neu = {g for m in cho_truoc for g in m["cong"]}
        tien_de = sorted(({g for s in PHAN_CONG.get(gate, {}).values() if s.startswith("^")
                           for g in s[1:].split(",") if g and g != "*"} | set(TIEN_DE_CA_CONG.get(gate, ())))
                         - da_neu, key=lambda g: int(g[1:]))
        for g in tien_de:
            st = CS.trang_thai_song(g, study, out_dir, repo_root=out_dir.parent.parent).get("status")
            if CS.muc_cua_trang_thai(st) != "PASS":
                cho_truoc.append({"id": f"{gate}:tien-de-{g}", "status": "BLOCK", "label": f"cổng tiền đề {g}",
                                  "viec": f"{g} chấm sống: {st or 'không đo được'}", "cong": [g]})
    if song.get("status") is None or not rows:
        ket = "KHONG_DO_DUOC"  # «không đo được» KHÔNG BAO GIỜ là «đạt» lẫn «agent còn việc»
    elif chua_gan:
        ket = "CHUA_PHAN_CONG"
    elif bi_chan and cho_truoc:
        ket = "CHO_CONG_TRUOC"
    elif agent_con:
        ket = "AGENT_CON_VIEC"
    elif cho_truoc:
        ket = "CHO_CONG_TRUOC"
    elif cho_nguoi:
        ket = "AGENT_XONG_CHO_NGUOI"
    else:
        ket = "DAT_TIEU_CHI"
    # 11/10/2026: biên bản hội đồng còn việc treo (HỎNG · BẤT ĐỒNG · CHUYỂN BÁC SĨ · CẦN SỬA) phải hiện ở bảng trách
    # nhiệm. C1a G0 báo DAT_TIEU_CHI trong khi tranh biện BD-G0-T2 (07/10) giao thu-thu-tai-lieu gộp 5 DOI trong nước
    # vào danh mục đọc của PI mà chưa làm ⇒ PI chốt tính mới thiếu một bài sát (BV TƯQĐ 108). Hội đồng là TƯ VẤN: KHÔNG
    # đổi kết luận/mã thoát, chỉ không được im lặng; không đọc được biên bản ⇒ báo rõ, không coi là «không có gì».
    try:
        hd = tom_tat_cong(gate, out_dir)
    except Exception as e:  # noqa: BLE001
        hd = {"trang_thai": "KHÔNG ĐO ĐƯỢC", "ly_do": [f"{type(e).__name__}: {str(e)[:160]}"]}
    hoi_dong_treo = ({"trang_thai": hd["trang_thai"], "ly_do": list(hd.get("ly_do") or [])}
                     if hd.get("trang_thai") in TRANG_THAI_CAN_XU_LY + ("KHÔNG ĐO ĐƯỢC",) else None)
    return {"schema": "hoi_dong_cong/trach_nhiem/v1", "study": study, "gate": gate, "dieu_phoi": dieu_phoi_cong(gate),
            "trang_thai_song": song.get("status"), "nguon": song.get("nguon"), "ly_do_khong_do": song.get("ly_do"),
            "thiet_ke": ma_tk, "ket_luan": ket, "so_tieu_chi": len(rows), "so_dat": len(dat),
            "tieu_chi": [{"id": r["id"], "status": r["status"]} for r in rows],
            "agent_con_viec": agent_con, "cho_nguoi": cho_nguoi, "cho_cong_truoc": cho_truoc,
            "chua_phan_cong": chua_gan, "nhiem_vu": nhiem_vu, "chua_cham": chua_cham, "nhat_quan_xuyen_cong": nq_cong,
            "chi_dam_bao_bang_danh_gia_cheo": chi_danh_gia,
            "chat_luong_chua_bao_dam": [m["ma"] for m in chi_danh_gia
                                        if m["danh_gia_cheo"] != "qua" and not m["dau_ra_chua_co"]],
            "chat_luong_chua_toi_luot": [
                {"ma": m["ma"], "agent": m["agent"],
                 "ly_do": "chưa có đầu ra: " + ", ".join(m["dau_ra_chua_co"])
                 + ("; chưa xác định áp dụng — điều phối cổng khai" if m["ap_dung"] is None else "")}
                for m in chi_danh_gia if m["danh_gia_cheo"] != "qua" and m["dau_ra_chua_co"]],
            "nhiem_vu_chua_xac_dinh": [n["ma"] for n in nhiem_vu if n["ap_dung"] is None],
            "hoi_dong_treo": hoi_dong_treo}


_CHO_NGUOI = re.compile(r"^CHỜ NGƯỜI \(([^)—]+?)(?:\s+—[^)]*)?\):")


def tong_trach_nhiem(study: str, out_dir: Path) -> Dict[str, Any]:
    """Bảng trách nhiệm CẢ 11 cổng cho điều phối tổng `dieu-phoi-nghien-cuu` (10/10/2026, «từng điều phối») — chỉ đọc.

    «Giao cổng — nhận cổng» cần một chỗ trả lời: cổng nào phần agent đã hoàn chỉnh, cổng nào còn việc, và GIAO TRƯỚC cho
    điều phối cổng nào. `cong_can_giao` = cổng ĐẦU TIÊN theo thứ tự G0→G10 còn `AGENT_CON_VIEC`/`CHUA_PHAN_CONG`."""
    cac = [trach_nhiem(study, g, out_dir) for g in CONG]
    can_giao = next((k for k in cac if k["ket_luan"] in ("AGENT_CON_VIEC", "CHUA_PHAN_CONG")), None)
    return {"schema": "hoi_dong_cong/tong_trach_nhiem/v1", "study": study, "dieu_phoi_tong": "dieu-phoi-nghien-cuu",
            "cong": cac, "cong_can_giao": can_giao["gate"] if can_giao else None,
            "dieu_phoi_can_giao": can_giao["dieu_phoi"] if can_giao else None}


def ma_thoat_tong(kq: Dict[str, Any]) -> int:
    """1 nếu có cổng còn việc; 2 nếu không cổng nào còn việc nhưng có cổng không đo được; 0 nếu mọi cổng mã 0."""
    ma = {ma_thoat_trach_nhiem(k["ket_luan"]) for k in kq["cong"]}
    return 1 if 1 in ma else (2 if 2 in ma else 0)


def in_tong_trach_nhiem(kq: Dict[str, Any]) -> str:
    dong = [f"TRÁCH NHIỆM TOÀN ĐỀ TÀI — {kq['study']} · điều phối tổng: {kq['dieu_phoi_tong']}",
            "| Cổng | Điều phối | Chấm sống | Kết luận phần agent | Agent còn việc | Chờ người | Chờ cổng trước "
            "| Chất lượng chưa bảo đảm |", "|---|---|---|---|---|---|---|---|"]
    for k in kq["cong"]:
        dong.append(f"| {k['gate']} | `{k['dieu_phoi']}` | {k['trang_thai_song']} | {k['ket_luan']} | "
                    f"{len(k['agent_con_viec'])} | {len(k['cho_nguoi'])} | {len(k['cho_cong_truoc'])} | "
                    f"{', '.join(k['chat_luong_chua_bao_dam']) or '—'} |")
    toi_luot = [m["ma"] for k in kq["cong"] for m in (k.get("chat_luong_chua_toi_luot") or [])]
    if toi_luot:
        dong.append("⏳ Chưa tới lượt đánh giá chéo (chưa có đầu ra — không phải «đạt»): " + ", ".join(toi_luot))
    treo = [f"{k['gate']} ({k['hoi_dong_treo']['trang_thai']})" for k in kq["cong"] if k.get("hoi_dong_treo")]
    if treo:
        dong.append("⚠ Hội đồng còn việc treo (TƯ VẤN — xem trach-nhiem từng cổng): " + ", ".join(treo))
    if kq["cong_can_giao"]:
        k = next(x for x in kq["cong"] if x["gate"] == kq["cong_can_giao"])
        dau = (k["agent_con_viec"] or k["chua_phan_cong"])[0]
        ai = f" (`{dau['agent']}`)" if dau.get("agent") else ""
        dong.append(f"→ GIAO TRƯỚC: cổng {k['gate']} cho `{k['dieu_phoi']}` — {dau['id']}{ai}: "
                    f"{str(dau['viec'])[:140]}")
    else:
        dong.append("→ Không cổng nào còn việc của agent (còn lại: việc người có thẩm quyền / cổng chưa đo được).")
    dong.append(f"Chi tiết từng cổng: python3 tools/hoi_dong_cong.py trach-nhiem --study {kq['study']} --gate G<N>")
    dong.append("TƯ VẤN — không mở, không chặn cổng. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def ma_thoat_trach_nhiem(ket_luan: str) -> int:
    """0 = phần agent của cổng HOÀN CHỈNH (DAT_TIEU_CHI · AGENT_XONG_CHO_NGUOI); 1 = còn việc; 2 = không đo được."""
    if ket_luan in ("DAT_TIEU_CHI", "AGENT_XONG_CHO_NGUOI"):
        return 0
    return 2 if ket_luan == "KHONG_DO_DUOC" else 1


def ghi_trach_nhiem(kq: Dict[str, Any], out_dir: Path) -> Path:
    """Lưu bảng trách nhiệm lúc điều phối cổng BÀN GIAO — `hoi_dong/<GN>/trach_nhiem/TN-<mốc>.json` (thư mục con riêng:
    `doc_bien_ban` chỉ đọc *.json ngay trong `hoi_dong/<GN>/`, không đọc nhầm thành biên bản hỏng). Kèm SHA-256 các tệp
    G<N>_* của đề tài lúc ghi ⇒ ai đọc sau biết hồ sơ đã đổi chưa."""
    gate = kq["gate"]
    d = thu_muc_bien_ban(out_dir, gate) / "trach_nhiem"
    d.mkdir(parents=True, exist_ok=True)
    moc = datetime.now().astimezone()
    tai_lieu = {p.name: sha256_tep(p) for p in sorted(Path(out_dir).glob(f"{gate}_*")) if p.is_file()}
    ban = {**kq, "thoi_diem": moc.isoformat(timespec="seconds"), "tai_lieu_luc_ghi": tai_lieu,
           "cam_ket": (f"{dieu_phoi_cong(gate)} chịu trách nhiệm kết quả thực hiện nhiệm vụ của cổng {gate}: bảng này "
                       "do công cụ tính từ chấm sống, không do điều phối tự khai. TƯ VẤN — không mở/không chặn cổng.")}
    p = d / f"TN-{moc.strftime('%Y%m%dT%H%M%S')}.json"
    p.write_text(json.dumps(ban, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return p


def in_trach_nhiem(kq: Dict[str, Any]) -> str:
    """Bản đọc cho bác sĩ/điều phối tổng."""
    dong = [f"TRÁCH NHIỆM CỔNG {kq['gate']} — {kq['study']} · điều phối chịu trách nhiệm: {kq['dieu_phoi']}",
            f"- Chấm sống: {kq['trang_thai_song']} (nguồn {kq['nguon']}) · thiết kế: "
            f"{kq['thiet_ke'] or 'chưa xác định'} · {kq['so_dat']}/{kq['so_tieu_chi']} tiêu chí đạt",
            f"- KẾT LUẬN PHẦN AGENT: {kq['ket_luan']}"]
    treo = kq.get("hoi_dong_treo")
    if treo:
        dong.append(f"  ⚠ HỘI ĐỒNG CÒN VIỆC TREO ({treo['trang_thai']}): " + "; ".join(treo["ly_do"][:4])
                    + f" — đọc biên bản ở hoi_dong/{kq['gate']}/; việc sửa giao agent thì đòi tới khi xong, rồi cần "
                    "biên bản mới (họp tốn agent: hỏi bác sĩ, §5). Kết luận trên CHỈ nói về tiêu chí bộ chấm.")
    for tieu_de, khoa, mo_ta in (
            ("AGENT CÒN VIỆC (điều phối giao/đòi tới khi đạt)", "agent_con_viec",
             lambda m: f"{m['nhiem_vu']} `{m['agent']}`"),
            ("CHỜ NGƯỜI CÓ THẨM QUYỀN (agent chuẩn bị đủ hồ sơ + lệnh)", "cho_nguoi",
             lambda m: f"{m['vai']} — chuẩn bị: {m['chuan_bi']} `{m['agent_chuan_bi']}`"),
            ("CHỜ CỔNG TRƯỚC (điều phối cổng đó chịu trách nhiệm)", "cho_cong_truoc",
             lambda m: "cổng " + ", ".join(m["cong"])),
            ("CHƯA PHÂN CÔNG (lỗi hệ — sửa PHAN_CONG)", "chua_phan_cong", lambda m: "?")):
        if kq[khoa]:
            dong.append(f"- {tieu_de}: {len(kq[khoa])}")
            dong += [f"    {m['id']} [{m['status']}] {mo_ta(m)} — {str(m['viec'])[:160]}" for m in kq[khoa]]
    if kq["chua_cham"]:
        cc = kq["chua_cham"]
        dong.append(f"- Tiêu chí bộ chấm CHƯA chấm tới lượt này (dừng sớm hoặc không áp dụng thiết kế): "
                    f"{len(cc)} — {', '.join(cc[:8])}{'…' if len(cc) > 8 else ''}")
    if kq["chi_dam_bao_bang_danh_gia_cheo"]:
        dong.append("- Nhiệm vụ KHÔNG có tiêu chí CỔNG — nội dung chỉ bảo đảm bằng đánh giá chéo (cấu trúc: kiểm "
                    "máy cấp nhiệm vụ nếu có): " + ", ".join(
            f"{m['ma']} `{m['agent']}` "
            f"[{m['danh_gia_cheo']}{'; có kiểm máy' if m['ma'] in KIEM_NHIEM_VU else ''}]"
            for m in kq["chi_dam_bao_bang_danh_gia_cheo"]))
        if kq["chat_luong_chua_bao_dam"]:
            dong.append("  ⚠ CHẤT LƯỢNG CHƯA ĐƯỢC BẢO ĐẢM: " + ", ".join(kq["chat_luong_chua_bao_dam"])
                        + " — khối bàn giao phải nói thật điều này (đánh giá chéo tốn agent: hỏi bác sĩ trước, §5)")
        if kq.get("chat_luong_chua_toi_luot"):
            dong.append("  ⏳ CHƯA TỚI LƯỢT ĐÁNH GIÁ CHÉO (không phải «đạt»): " + "; ".join(
                f"{m['ma']} — {m['ly_do']}" for m in kq["chat_luong_chua_toi_luot"]))
    da_khai = [n for n in kq["nhiem_vu"] if n.get("khai_ap_dung")]
    if da_khai:
        dong.append("- Điều phối đã khai áp dụng: " + "; ".join(
            "{} {} — {}".format(n["ma"], "ÁP DỤNG" if n["khai_ap_dung"]["ap_dung"] else "KHÔNG áp dụng",
                                n["khai_ap_dung"]["ly_do"][:90])
            for n in da_khai))
    if kq["nhiem_vu_chua_xac_dinh"]:
        dong.append("- Nhiệm vụ có điều kiện máy không suy được — điều phối khai: `python3 tools/hoi_dong_cong.py "
                    f"khai-ap-dung --study {kq['study']} --gate {kq['gate']} --nhiem-vu <mã> --ap-dung co|khong "
                    "--ly-do \"…\"`: " + ", ".join(kq["nhiem_vu_chua_xac_dinh"]))
    dong.append("TƯ VẤN — không mở, không chặn cổng. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


# ── Họp TIẾT KIỆM: hồ sơ do MÁY lập + ước tính chi phí trước khi triệu tập (10/10/2026) ──────────────────────────────
# Bác sĩ: «Việc họp hãy bàn sau vì rất tốn token, hãy hoàn thiện theo cách thông minh nhất». Đo thật 07/10/2026 (họp thí
# điểm G0 của C1a): ~380 nghìn token mỗi agent. Hai khoản tốn mà MÁY làm thay được, không đổi luật chấm:
#  ① agent điều phối LẬP HỒ SƠ (chấm sống, liệt kê tệp, chọn người chấm) — việc tất định;
#  ② CHẤM LẠI đầu ra đã có biên bản còn hiệu lực — biên bản gắn SHA-256 tài liệu, tài liệu chưa đổi thì chấm lại cho
#     cùng kết quả (đầu ra «trả về sửa» mà chưa sửa cũng vậy).
# `ho_so_cong` chỉ đưa vào hội đồng phần CẦN họp; `uoc_tinh` báo số agent + token để bác sĩ quyết TRƯỚC khi triệu tập.

TOKEN_MOI_AGENT = 380_000  # đo thật 07/10/2026 — _HOI-DONG-CONG.md §5
SCHEMA_HO_SO = "hoi_dong_cong/ho_so/v1"
TINH_TRANG_NHIEM_VU = ("can_cham", "khong_ap_dung", "chua_xac_dinh", "thieu_dau_ra", "da_qua", "cho_sua", "bat_dong")
KHUYEN_NGHI = ("khong_can_hop", "nen_cho_cong_truoc", "hop_duoc")
# Một `giam-khao-cong` chấm tối đa chừng này đầu ra CÙNG cổng trong một lượt (§5 «gom MỘT giám khảo cho nhiều đầu ra
# cùng cổng khi được») — workflow `args.gom_giam_khao` cùng mặc định; 1 = mỗi đầu ra một giám khảo như trước.
GOM_GIAM_KHAO = 4


def _ma_thiet_ke(out_dir: Path) -> Optional[str]:
    try:
        import skill_standards as SK  # noqa: PLC0415

        return SK.dac_ta_thiet_ke(out_dir).get("design_code")
    except Exception:  # noqa: BLE001 — không suy được thiết kế ⇒ điều kiện thiết kế = chưa xác định
        return None


def _tranh_bien_hieu_luc(gate: str, out_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Biên bản tranh biện HỢP LỆ, CÒN HIỆU LỰC (tài liệu chưa đổi), mới nhất của từng DP —
    {dp: {id, ket_qua, nguon_bat_dong}}."""
    moi: Dict[str, Tuple[Dict[str, Any], Dict[str, Any]]] = {}
    for bb in doc_bien_ban(out_dir, gate):
        if bb.get("_hong") or bb.get("loai") != "tranh_bien":
            continue
        kq = kiem_bien_ban(bb, out_dir)
        if not kq["hop_le"] or kq["cu"]:
            continue
        dp = str(kq["tom_tat"].get("dp"))
        truoc = moi.get(dp)
        if truoc is None or _moc_thoi_gian(bb.get("thoi_diem")) >= _moc_thoi_gian(truoc[0].get("thoi_diem")):
            moi[dp] = (bb, kq["tom_tat"])
    return {dp: {"id": bb.get("id"), "ket_qua": tom.get("ket_qua"), "nguon_bat_dong": tom.get("nguon_bat_dong"),
                 "xu_ly": tom.get("xu_ly")} for dp, (bb, tom) in moi.items()}


def nhat_quan_cua_cong(study: str, gate: str, out_dir: Path) -> List[Dict[str, Any]]:
    """Các trục nhất quán xuyên cổng THUỘC cổng `gate` (15/11/2026) — một nguồn cho `trach_nhiem` và `ho_so_cong`.

    Đọc `nhat_quan_xuyen_cong.doi_chieu` (chỉ đọc) và lọc theo `TRUC_THEO_CONG`. Mỗi mục {ma, ten, muc, ghi_chu} (kèm
    `khau_xu_ly` khi trục tự khai cổng phải sửa) với `muc` ∈ khop · lech_cung · lech_mem · can_xem · chua_du. Bộ đo
    hỏng ⇒ MỘT mục `chua_du` ghi rõ lỗi (không đo được ≠ khớp — không bao giờ trả danh sách rỗng như thể không có gì
    để so)."""
    try:
        import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

        return [{x: k[x] for x in ("ma", "ten", "muc", "ghi_chu", "khau_xu_ly") if x in k}
                for k in NQ.doi_chieu(Path(out_dir), study)["thong_so"]
                if gate in NQ.TRUC_THEO_CONG.get(k["ma"], ())]  # fmt: skip
    except Exception as e:  # noqa: BLE001 — không đo được ≠ khớp: ghi rõ, không im lặng
        return [{"ma": "nhat_quan", "ten": "nhất quán xuyên cổng", "muc": "chua_du",
                 "ghi_chu": f"không đo được ({type(e).__name__}: {str(e)[:120]})"}]


def ho_so_cong(study: str, gate: str, out_dir: Path, dp: Optional[List[str]] = None,
               tat_ca: bool = False, song_cache: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """HỒ SƠ CỔNG do máy lập (0 agent, chỉ đọc) — đầu vào `args.ho_so` của workflow `hoi-dong-cong.js`.

    Mỗi nhiệm vụ được xếp đúng MỘT tình trạng (`TINH_TRANG_NHIEM_VU`); chỉ «can_cham» (áp dụng, đủ đầu ra, chưa có biên
    bản còn hiệu lực hoặc biên bản đã cũ) được đem chấm. Đầu ra bị trả về sửa mà tài liệu chưa đổi KHÔNG chấm lại; người
    chấm bất đồng mà chưa tranh biện ⇒ vào `bat_dong_treo` (tranh biện BD-…, không chấm lại). DP: `dp` nếu truyền, không
    thì DP bắt buộc (cổng cứng) hoặc mọi DP (cổng mềm); DP đã có tranh biện còn hiệu lực thì không tranh biện lại.
    `tat_ca=True` ⇒ bỏ qua mọi biên bản cũ (họp lại từ đầu, chi phí như chế độ cũ). Không ghi tệp nào.

    Hai luật «đừng họp phí»: (1) cổng còn nhiệm vụ thiếu đầu ra/chưa xác định áp dụng ⇒ CHƯA tranh biện DP (kết luận
    cổng phải dựa trên hồ sơ đủ); (2) cổng tiền đề (ô «^…» của PHAN_CONG; «*» = mọi cổng trước) chưa PASS sống ⇒
    `khuyen_nghi = nen_cho_cong_truoc`: đầu ra cổng này còn đổi khi cổng trước chốt, biên bản sẽ CŨ và phải họp lại.
    Chỉ là khuyến nghị — triệu tập vẫn do bác sĩ quyết. `song_cache` dùng chung giữa các cổng (uoc-tinh ALL)."""
    out_dir = Path(out_dir)
    ds_dp = DIEM_QUYET_DINH.get(gate, [])
    if dp:
        la = [m for m in dp if not any(d["ma"] == m for d in ds_dp)]
        if la:
            raise ValueError(f"DP không thuộc danh mục {gate}: {', '.join(la)}")
    song = cham_song(study, gate, out_dir)
    cache = song_cache if song_cache is not None else {}
    cache[gate] = song.get("status")
    ma_tk = _ma_thiet_ke(out_dir)
    khai = doc_ap_dung(gate, out_dir)
    danh_gia = {} if tat_ca else danh_gia_cheo_moi_nhat(gate, out_dir)
    tranh = {} if tat_ca else _tranh_bien_hieu_luc(gate, out_dir)
    bien_ban = {bb.get("id"): bb for bb in doc_bien_ban(out_dir, gate) if not bb.get("_hong")}
    da_tranh_bd = {str(t["nguon_bat_dong"]) for t in tranh.values() if t.get("nguon_bat_dong")}
    nhiem_vu: List[Dict[str, Any]] = []
    bat_dong: List[Dict[str, Any]] = []
    tai_lieu_cong: List[str] = []
    for nv in NHIEM_VU.get(gate, []):
        ap = _ap_dung(nv, ma_tk, khai, Path(out_dir))
        tep = [x.replace("<mã>", study) for d in nv["dau_ra"] for x in phuong_an_dau_ra(d)]
        co = [t for t in tep if (out_dir / t).is_file()]
        if ap is not False:
            tai_lieu_cong += [t for t in co if t not in tai_lieu_cong]
        dg = danh_gia.get(nv["ma"], {"trang_thai": "chua_danh_gia", "id": None})
        if ap is False:
            k = khai.get(nv["ma"]) if isinstance(khai.get(nv["ma"]), dict) else {}
            # 26/10/2026: «không áp dụng (thiết kế can thiệp (RCT))» đọc như thể đề tài LÀ RCT — điều kiện là phạm vi
            # của nhiệm vụ, không phải thiết kế của đề tài.
            tt, ly_do = "khong_ap_dung", (f"không áp dụng — {k['ly_do']}" if k.get("ly_do") else
                                          f"không áp dụng — nhiệm vụ chỉ dành cho {nv.get('dieu_kien')}")
        elif ap is None:
            tt, ly_do = "chua_xac_dinh", (f"chưa xác định áp dụng (điều kiện «{nv.get('dieu_kien')}») — điều phối cổng "
                                          "khai bằng `khai-ap-dung` trước khi họp")
        elif len(co) < len(tep):
            thieu = ", ".join(t for t in tep if t not in co)
            tt, ly_do = "thieu_dau_ra", (f"thiếu đầu ra {thieu} — {nv['agent']} sinh đủ trước (chấm đầu ra dở chỉ ra "
                                         "«trả về sửa»)")
        elif dg["trang_thai"] == "qua":
            tt, ly_do = "da_qua", (f"đã qua đánh giá chéo (biên bản {dg['id']}); tài liệu đổi sau họp chỉ để xử lý "
                                   "lưu ý "
                                   f"(biên bản xử lý {dg['xu_ly']})" if dg.get("xu_ly")
                                   else f"đã qua đánh giá chéo, tài liệu chưa đổi (biên bản {dg['id']})")
        elif dg["trang_thai"] == "da_sua_cho_cham_lai":
            tt, ly_do = "can_cham", (f"đã sửa theo biên bản {dg['id']} (biên bản xử lý {dg.get('xu_ly')}) — chưa "
                                     "chấm lại "
                                     "độc lập; chỉ cần chấm lại nhiệm vụ này")
        elif dg["trang_thai"] == "tra_ve_sua":
            tt, ly_do = "cho_sua", (f"bị trả về sửa, tài liệu CHƯA sửa (biên bản {dg['id']}) — chấm lại cho cùng kết "
                                    f"quả; {nv['agent']} sửa trước")
        elif dg["trang_thai"] == "bat_dong":
            tt, ly_do = "bat_dong", f"người chấm bất đồng (biên bản {dg['id']}) — xử lý bằng tranh biện BD-{nv['ma']}"
            if str(dg["id"]) not in da_tranh_bd:
                bat_dong.append({"ma": f"BD-{nv['ma']}", "nguon": nv["ma"], "nguon_id": dg["id"],
                                 "tai_lieu_xet": co, "cham": (bien_ban.get(dg["id"]) or {}).get("danh_gia") or []})
            else:
                ly_do += " (đã tranh biện, còn hiệu lực)"
        else:  # chưa đánh giá, hoặc chỉ có biên bản CŨ (tài liệu đã đổi)
            tt, ly_do = "can_cham", ("biên bản cũ — tài liệu đã đổi" if dg["trang_thai"] == "cu" else "chưa đánh giá")
        nhiem_vu.append({"ma": nv["ma"], "agent": nv["agent"], "ap_dung": ap, "tai_lieu": co,
                         "cham_chuyen_mon": next((c for c in nv["cham_chuyen_mon"] if c != nv["agent"]), None),
                         "danh_gia_cheo": dg, "tinh_trang": tt, "can_cham": tt == "can_cham", "ly_do": ly_do})
    chon = [d for d in ds_dp if d["ma"] in dp] if dp else ([d for d in ds_dp if d["bat_buoc"]] or list(ds_dp))
    chua_du = [n["ma"] for n in nhiem_vu if n["tinh_trang"] in ("thieu_dau_ra", "chua_xac_dinh")]
    dp_ra = []
    for d in chon:
        t = tranh.get(d["ma"])
        if t:
            ly_do = (f"đã tranh biện (biên bản {t['id']}, kết quả {t['ket_qua']}); việc sửa đã xử lý (biên bản xử lý "
                     f"{t['xu_ly']})" if t.get("xu_ly")
                     else f"đã tranh biện, tài liệu chưa đổi (biên bản {t['id']}, kết quả {t['ket_qua']})")
        elif chua_du:
            ly_do = f"hồ sơ cổng chưa đủ ({', '.join(chua_du)}) — tranh biện khi mọi nhiệm vụ áp dụng có đủ đầu ra"
        else:
            ly_do = "chưa có tranh biện còn hiệu lực"
        dp_ra.append({**d, "can_tranh_bien": t is None and not chua_du, "ly_do": ly_do,
                      "bien_ban": t["id"] if t else None})
    qd = doc_quyet_dinh(gate, out_dir)
    chuyen = {m: t for m, t in tranh.items() if t.get("ket_qua") == "chuyen_bac_si"}
    da_quyet_m = {m for m, t in chuyen.items() if da_quyet_het(bien_ban.get(t.get("id")) or {}, qd)}
    xl_hl = xu_ly_hieu_luc(out_dir, gate)
    # 26/10/2026: đã quyết + có biên bản xử lý còn hiệu lực ⇒ không còn «chờ thực hiện».
    cho_thuc_hien = sorted(m for m in da_quyet_m if not (chuyen[m].get("xu_ly") or str(chuyen[m].get("id")) in xl_hl))
    cho_bac_si = sorted(m for m in chuyen if m not in da_quyet_m)
    import cong_song as CS  # noqa: PLC0415

    tien_de = set(TIEN_DE_CA_CONG.get(gate, ()))
    for s in PHAN_CONG.get(gate, {}).values():
        if s.startswith("^"):
            for g in (x.strip() for x in s[1:].split(",")):
                tien_de |= set(CONG[:CONG.index(gate)]) if g == "*" else ({g} if g in CONG else set())
    cong_truoc = []
    for g in sorted(tien_de, key=lambda x: int(x[1:])):
        if g not in cache:
            cache[g] = CS.trang_thai_song(g, study, out_dir, repo_root=out_dir.parent.parent).get("status")
        if CS.muc_cua_trang_thai(cache[g]) != "PASS":
            cong_truoc.append({"gate": g, "trang_thai_song": cache[g]})
    can_hop = any(n["can_cham"] for n in nhiem_vu) or any(d["can_tranh_bien"] for d in dp_ra) or bool(bat_dong)
    return {"schema": SCHEMA_HO_SO, "study": study, "gate": gate, "dieu_phoi": dieu_phoi_cong(gate),
            "trang_thai_song": song.get("status"), "thiet_ke": ma_tk, "tat_ca": bool(tat_ca),
            "nhiem_vu": nhiem_vu, "dp": dp_ra, "bat_dong_treo": bat_dong, "tai_lieu_cong": tai_lieu_cong,
            "cho_bac_si": cho_bac_si, "cho_thuc_hien": cho_thuc_hien, "cong_truoc_chua_dat": cong_truoc,
            # 15/11/2026: giám khảo chấm RQ4 TRÊN số đo này (không tự suy từ văn bản); lệch cứng ⇒ RQ4 loi_do.
            "nhat_quan_xuyen_cong": nhat_quan_cua_cong(study, gate, out_dir),
            "can_hop": can_hop,
            "khuyen_nghi": "khong_can_hop" if not can_hop else ("nen_cho_cong_truoc" if cong_truoc else "hop_duoc")}


def uoc_tinh(ho_so: Dict[str, Any], max_vong: int = 1, max_agent: int = 16,
             gom_giam_khao: int = GOM_GIAM_KHAO) -> Dict[str, Any]:
    """Số agent + token của MỘT lần họp theo hồ sơ máy (chỉ tính, không mở agent).

    Mỗi đầu ra chấm = 1 người chấm chuyên môn; giám khảo gom ≤ `gom_giam_khao` đầu ra một lượt. Mỗi tranh biện = phản
    biện + trọng tài (vòng 2 thêm đề xuất + phản biện). DP cần thêm 1 agent điều phối soạn kết luận dự kiến + luận điểm
    (máy không làm thay được); bất đồng treo cần 1 agent đề xuất. +1 agent ghi biên bản. «tối đa» giả định MỌI đầu ra
    vừa chấm đều bất đồng (thêm tranh biện BD-…). «che_do_cu» = workflow trước 10/10/2026: agent lập hồ sơ + 2 agent cho
    MỌI đầu ra áp dụng + mọi DP đã chọn, kể cả phần đã có biên bản còn hiệu lực."""
    moi_tranh = 2 if max_vong < 2 else 4
    gom = max(int(gom_giam_khao), 1)
    so_cham = sum(1 for n in ho_so["nhiem_vu"] if n["can_cham"])
    so_dp = sum(1 for d in ho_so["dp"] if d["can_tranh_bien"])
    so_bd = len(ho_so["bat_dong_treo"])
    viec = (1 if so_dp else 0) + so_cham + -(-so_cham // gom) + moi_tranh * so_dp + (1 + moi_tranh) * so_bd
    toi_thieu = viec + (1 if viec else 0)
    toi_da = toi_thieu + (1 + moi_tranh) * so_cham
    co_dau_ra = sum(1 for n in ho_so["nhiem_vu"] if n["ap_dung"] is not False and n["tai_lieu"])
    cu = 1 + 2 * co_dau_ra + moi_tranh * len(ho_so["dp"]) + 1
    return {"gate": ho_so["gate"], "can_hop": ho_so["can_hop"], "khuyen_nghi": ho_so["khuyen_nghi"],
            "cong_truoc_chua_dat": ho_so["cong_truoc_chua_dat"], "max_vong": max_vong, "gom_giam_khao": gom,
            "so_dau_ra_cham": so_cham, "so_dp": so_dp, "so_bat_dong_treo": so_bd,
            "agent_toi_thieu": toi_thieu, "agent_toi_da": toi_da,
            "token_toi_thieu": toi_thieu * TOKEN_MOI_AGENT, "token_toi_da": toi_da * TOKEN_MOI_AGENT,
            "agent_che_do_cu": cu, "token_che_do_cu": cu * TOKEN_MOI_AGENT,
            "vuot_tran": toi_thieu > max_agent, "co_the_cham_tran": toi_da > max_agent, "max_agent": max_agent,
            "bo_qua": [f"{n['ma']}: {n['ly_do']}" for n in ho_so["nhiem_vu"] if not n["can_cham"]]
            + [f"{d['ma']}: {d['ly_do']}" for d in ho_so["dp"] if not d["can_tranh_bien"]],
            "cho_bac_si": ho_so.get("cho_bac_si", []), "cho_thuc_hien": ho_so.get("cho_thuc_hien", [])}


def _trieu(token: int) -> str:
    return f"{token / 1_000_000:.1f}".replace(".", ",") + " triệu"


def _khoang(a: int, b: int, don_vi: str = "") -> str:
    return f"{a}{don_vi}" if a == b else f"{a}–{b}{don_vi}"


def in_uoc_tinh(study: str, cac: List[Dict[str, Any]], chi_tiet: bool = False) -> str:
    dong = [f"ƯỚC TÍNH HỌP HỘI ĐỒNG — {study} (chỉ đọc, 0 agent; ~{TOKEN_MOI_AGENT // 1000} nghìn token/agent theo số "
            "đo 07/10/2026)"]
    for u in cac:
        if u["khuyen_nghi"] == "khong_can_hop":
            dong.append(f"  {u['gate']:<4} không cần họp" + (f" — đang chờ bác sĩ quyết: {', '.join(u['cho_bac_si'])}"
                                                            if u["cho_bac_si"] else "")
                        + (f" — bác sĩ ĐÃ quyết, chờ thực hiện: {', '.join(u['cho_thuc_hien'])}"
                           if u.get("cho_thuc_hien") else ""))
        else:
            truoc = ", ".join(f"{c['gate']} ({c['trang_thai_song'] or 'không đo được'})"
                              for c in u["cong_truoc_chua_dat"])
            nhan = "⏸ NÊN CHỜ" if truoc else "▶ HỌP ĐƯỢC"
            dong.append(f"  {u['gate']:<4} {nhan}: {u['so_dau_ra_cham']} đầu ra chấm · {u['so_dp']} DP · "
                        f"{u['so_bat_dong_treo']} bất đồng treo → "
                        f"{_khoang(u['agent_toi_thieu'], u['agent_toi_da'])} agent ≈ "
                        f"{_khoang(_trieu(u['token_toi_thieu']), _trieu(u['token_toi_da']))} token "
                        f"(cách cũ ≥ {u['agent_che_do_cu']} agent ≈ {_trieu(u['token_che_do_cu'])})"
                        + (f" ⚠ vượt trần {u['max_agent']} agent" if u["vuot_tran"] else "")
                        + (f"\n       cổng tiền đề chưa đạt: {truoc} — đầu ra cổng này còn đổi khi cổng trước chốt, "
                           "biên bản sẽ CŨ" if truoc else ""))
        if chi_tiet or u["khuyen_nghi"] == "hop_duoc":
            dong += [f"       bỏ qua {b}" for b in u["bo_qua"]]
    for nhan, kn in (("HỌP ĐƯỢC NGAY", "hop_duoc"), ("NÊN CHỜ CỔNG TRƯỚC", "nen_cho_cong_truoc")):
        nhom = [u for u in cac if u["khuyen_nghi"] == kn]
        if nhom:
            a_min, a_max = sum(u["agent_toi_thieu"] for u in nhom), sum(u["agent_toi_da"] for u in nhom)
            t_min, t_max = sum(u["token_toi_thieu"] for u in nhom), sum(u["token_toi_da"] for u in nhom)
            dong.append(f"{nhan} ({', '.join(u['gate'] for u in nhom)}): {_khoang(a_min, a_max)} agent ≈ "
                        f"{_khoang(_trieu(t_min), _trieu(t_max))} token")
    dong.append("Triệu tập là quyết định của bác sĩ (CLAUDE.md §0.6). Khi họp: `ho-so --study <mã> --gate GN --json` → "
                "workflow hoi-dong-cong với args.ho_so. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


# ── Vòng hoàn thiện sau họp: bài học hệ thống + lịch họp hằng ngày (10/10/2026) ───────────────────────────────────────
# Bác sĩ: «mỗi ngày họp một cổng và với lần họp này sẽ đảm bảo hệ thống được hoàn thiện tự động tốt nhất». `lich_hop`
# chọn cổng của NGÀY (cổng đầu tiên G0→G10 còn phần cần họp theo hồ sơ máy — không có thì 0 agent); `bai_hoc` gom bài
# học hệ thống của mọi biên bản hợp lệ kèm trạng thái xử lý từ sổ `hoi_dong/BAI_HOC_XU_LY.json` (ghi bằng
# `xu_ly_bai_hoc`: đã sửa bằng PR · không sửa kèm lý do · trùng bài học khác). Không ghi xác nhận người, không đụng
# cổng.

TEP_XU_LY_BAI_HOC = "BAI_HOC_XU_LY.json"
KET_XU_LY = ("da_sua", "khong_sua", "trung")
_PR_RE = re.compile(r"^https://github\.com/drluanbv175/(?:EBM-drluanbv175|medical-ebm-automation)/pull/\d+$")


def doc_xu_ly_bai_hoc(out_dir: Path) -> Dict[str, Any]:
    try:
        v = json.loads((thu_muc_bien_ban(out_dir) / TEP_XU_LY_BAI_HOC).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def bai_hoc(out_dir: Path, gate: Optional[str] = None) -> List[Dict[str, Any]]:
    """Bài học hệ thống từ biên bản HỢP LỆ (cả biên bản đã cũ — lỗi của hệ không hết vì tài liệu đề tài đổi). Mã bài
    học = «<id biên bản>#<thứ tự>» — bền vì biên bản không bị sửa (sửa tay ⇒ hỏng chữ ký nội dung)."""
    out_dir = Path(out_dir)
    xu_ly = doc_xu_ly_bai_hoc(out_dir)
    ra: List[Dict[str, Any]] = []
    for bb in doc_bien_ban(out_dir, gate):
        if bb.get("_hong"):
            continue
        kq = kiem_bien_ban(bb, out_dir)
        if not kq["hop_le"]:
            continue
        nguon: List[Tuple[Any, Dict[str, Any]]] = []
        if bb.get("loai") == "danh_gia_cheo":
            for d in bb.get("danh_gia") or []:
                if isinstance(d, dict):
                    nguon += [(d.get("nguoi_cham"), b) for b in d.get("bai_hoc_he_thong") or [] if isinstance(b, dict)]
        else:
            pq = bb.get("phan_quyet") if isinstance(bb.get("phan_quyet"), dict) else {}
            nguon += [(pq.get("trong_tai"), b) for b in pq.get("bai_hoc_he_thong") or [] if isinstance(b, dict)]
        for i, (ai, b) in enumerate(nguon, 1):
            ma = f"{bb.get('id')}#{i}"
            ra.append({"ma": ma, "gate": bb.get("gate"), "bien_ban": bb.get("id"), "nguoi_neu": ai,
                       "pham_vi": b.get("pham_vi"), "doi_tuong": b.get("doi_tuong"), "van_de": b.get("van_de"),
                       "de_xuat": b.get("de_xuat"), "can_cu": b.get("can_cu"), "bien_ban_cu": bool(kq["cu"]),
                       "xu_ly": xu_ly.get(ma) if isinstance(xu_ly.get(ma), dict) else None})
    return ra


def xu_ly_bai_hoc(out_dir: Path, ma: str, ket: str, ly_do: str, pr: Optional[str] = None,
                  trung_voi: Optional[str] = None) -> Tuple[Optional[Path], List[str]]:
    """Ghi bài học `ma` đã xử lý: «da_sua» (kèm PR thật của hai repo), «khong_sua» (kèm lý do cụ thể) hoặc «trung»
    (trỏ bài học khác). Vi phạm ⇒ KHÔNG ghi."""
    out_dir = Path(out_dir)
    loi: List[str] = []
    co = {b["ma"] for b in bai_hoc(out_dir)}
    if ma not in co:
        loi.append(f"«{ma}» không phải mã bài học của biên bản hợp lệ nào (xem `bai-hoc`)")
    if ket not in KET_XU_LY:
        loi.append(f"ket phải thuộc {KET_XU_LY}")
    if len(str(ly_do or "").strip()) < 10:
        loi.append("ly_do phải nêu cụ thể (≥ 10 ký tự): đã sửa gì / vì sao không sửa")
    if ket == "da_sua" and not _PR_RE.match(str(pr or "")):
        loi.append("da_sua phải kèm URL PR thật của drluanbv175/EBM-drluanbv175 hoặc medical-ebm-automation")
    if ket == "trung" and (trung_voi not in co or trung_voi == ma):
        loi.append("trung phải trỏ một mã bài học KHÁC có thật (--trung-voi)")
    _quet_pii("ly_do", ly_do, loi)
    if loi:
        return None, loi
    so = doc_xu_ly_bai_hoc(out_dir)
    so[ma] = {"ket": ket, "ly_do": str(ly_do).strip(), "pr": pr, "trung_voi": trung_voi,
              "thoi_diem": datetime.now().astimezone().isoformat(timespec="seconds")}
    d = thu_muc_bien_ban(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    p = d / TEP_XU_LY_BAI_HOC
    p.write_text(json.dumps(so, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return p, []


def lich_hop(study: str, out_dir: Path, max_agent: int = 16) -> Dict[str, Any]:
    """Cổng của NGÀY HÔM NAY: cổng ĐẦU TIÊN theo G0→G10 còn phần cần họp theo hồ sơ máy (không có ⇒ gate None, 0 agent).
    Cổng có tiền đề chưa PASS vẫn được chọn khi đến lượt (bác sĩ chọn nhịp mỗi ngày một cổng) nhưng mang khuyến nghị
    `nen_cho_cong_truoc` để báo cáo nói rõ biên bản có thể phải làm lại."""
    out_dir = Path(out_dir)
    cache: Dict[str, Any] = {}
    da_xet: List[Dict[str, Any]] = []
    chon: Optional[Dict[str, Any]] = None
    for g in CONG:
        hs = ho_so_cong(study, g, out_dir, song_cache=cache)
        if hs["can_hop"]:
            chon = hs
            break
        da_xet.append({"gate": g, "cho_bac_si": hs["cho_bac_si"], "cho_thuc_hien": hs.get("cho_thuc_hien", [])})
    con = [b["ma"] for b in bai_hoc(out_dir) if not b["xu_ly"]]
    ra: Dict[str, Any] = {"schema": "hoi_dong_cong/lich_hop/v1", "study": study, "da_xet": da_xet,
                          "bai_hoc_chua_xu_ly": con, "gate": None, "khuyen_nghi": None, "uoc_tinh": None}
    if chon:
        ra.update(gate=chon["gate"], khuyen_nghi=chon["khuyen_nghi"], cong_truoc_chua_dat=chon["cong_truoc_chua_dat"],
                  uoc_tinh=uoc_tinh(chon, max_agent=max_agent),
                  lenh_ho_so=f"python3 tools/hoi_dong_cong.py ho-so --study {study} --gate {chon['gate']} --json")
    return ra


def in_lich_hop(kq: Dict[str, Any]) -> str:
    if kq["gate"] is None:
        dong = [f"LỊCH HỌP — {kq['study']}: KHÔNG CÓ CỔNG CẦN HỌP (0 agent)."]
    else:
        u = kq["uoc_tinh"]
        dong = [f"LỊCH HỌP — {kq['study']}: hôm nay họp {kq['gate']} ({kq['khuyen_nghi']}) — "
                f"{_khoang(u['agent_toi_thieu'], u['agent_toi_da'])} agent ≈ "
                f"{_khoang(_trieu(u['token_toi_thieu']), _trieu(u['token_toi_da']))} token",
                f"  hồ sơ: {kq['lenh_ho_so']}"]
        if kq.get("cong_truoc_chua_dat"):
            dong.append("  ⏸ cổng tiền đề chưa đạt: " + ", ".join(c["gate"] for c in kq["cong_truoc_chua_dat"])
                        + " — biên bản có thể CŨ khi cổng trước chốt")
    cho = [f"{x['gate']}: {', '.join(x['cho_bac_si'])}" for x in kq["da_xet"] if x["cho_bac_si"]]
    if cho:
        dong.append("  chờ bác sĩ quyết: " + "; ".join(cho))
    cho_th = [f"{x['gate']}: {', '.join(x['cho_thuc_hien'])}" for x in kq["da_xet"] if x.get("cho_thuc_hien")]
    if cho_th:
        dong.append("  bác sĩ đã quyết — chờ thực hiện: " + "; ".join(cho_th))
    dong.append(f"  bài học hệ thống chưa xử lý: {len(kq['bai_hoc_chua_xu_ly'])}"
                + (f" (`bai-hoc --study {kq['study']} --chua-xu-ly`)" if kq["bai_hoc_chua_xu_ly"] else ""))
    dong.append("Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def _thu_muc_de_tai(study: str, repo_root: Path) -> Path:
    return repo_root / "exports" / study


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Hội đồng cổng G0–G10: danh mục, biên bản đánh giá chéo/tranh biện.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("danh-muc")
    a.add_argument("--gate", choices=CONG)
    a.add_argument("--json", action="store_true")
    a = sub.add_parser("ghi-quyet-dinh", help="chép NGUYÊN VĂN quyết định của bác sĩ cho một vấn đề trọng tài chuyển "
                                              "bác sĩ (không mở/chặn cổng)")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG, required=True)
    a.add_argument("--bien-ban", required=True, help="id biên bản tranh biện có kết quả chuyen_bac_si")
    a.add_argument("--van-de", type=int, required=True, help="số thứ tự vấn đề trong phan_quyet.chuyen_bac_si (từ 1)")
    a.add_argument("--loi", required=True, help="nguyên văn lời bác sĩ")
    a.add_argument("--vai", default=None, help="vai người quyết (mặc định: thẩm quyền của điểm quyết định)")
    a = sub.add_parser("khai-ap-dung", help="điều phối cổng khai nhiệm vụ có điều kiện áp dụng hay không (kèm lý do)")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG, required=True)
    a.add_argument("--nhiem-vu", required=True)
    a.add_argument("--ap-dung", choices=("co", "khong"), required=True)
    a.add_argument("--ly-do", required=True)
    # 10/10/2026 — họp TIẾT KIỆM: hồ sơ do máy lập + ước tính chi phí (0 agent, chỉ đọc).
    a = sub.add_parser("ho-so", help="hồ sơ cổng do MÁY lập — truyền vào workflow hoi-dong-cong qua args.ho_so")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG, required=True)
    a.add_argument("--dp", nargs="+", help="chỉ các DP này (mặc định: DP bắt buộc của cổng cứng / mọi DP cổng mềm)")
    a.add_argument("--tat-ca", action="store_true", help="họp lại từ đầu, bỏ qua biên bản còn hiệu lực")
    a.add_argument("--json", action="store_true")
    a = sub.add_parser("uoc-tinh", help="ước tính số agent + token của lần họp TRƯỚC khi bác sĩ quyết triệu tập")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG + ("ALL",), required=True)
    a.add_argument("--max-vong", type=int, choices=(1, 2), default=1)
    a.add_argument("--max-agent", type=int, default=16)
    a.add_argument("--gom-giam-khao", type=int, default=GOM_GIAM_KHAO,
                   help="số đầu ra một giám khảo chấm (1 = không gom)")
    a.add_argument("--tat-ca", action="store_true", help="ước tính cho họp lại từ đầu")
    a.add_argument("--chi-tiet", action="store_true", help="liệt kê phần bỏ qua của mọi cổng")
    a.add_argument("--json", action="store_true")
    # 10/10/2026 — nhịp họp hằng ngày + bài học hệ thống (vòng hoàn thiện sau họp).
    a = sub.add_parser("lich-hop", help="cổng cần họp HÔM NAY (đầu tiên G0→G10 còn phần cần họp) + ước tính, 0 agent")
    a.add_argument("--study", required=True)
    a.add_argument("--max-agent", type=int, default=16)
    a.add_argument("--json", action="store_true")
    a = sub.add_parser("bai-hoc", help="bài học HỆ THỐNG từ biên bản + ghi đã xử lý (PR / không sửa / trùng)")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG)
    a.add_argument("--chua-xu-ly", action="store_true", help="chỉ bài học chưa xử lý")
    a.add_argument("--xu-ly", metavar="MA", help="ghi bài học MA đã xử lý (kèm --ket, --ly-do, …)")
    a.add_argument("--ket", choices=KET_XU_LY)
    a.add_argument("--pr", help="URL PR đã sửa (bắt buộc với --ket da_sua)")
    a.add_argument("--trung-voi", help="mã bài học trùng (bắt buộc với --ket trung)")
    a.add_argument("--ly-do", default="")
    a.add_argument("--json", action="store_true")
    a = sub.add_parser("ghi-lai-xu-ly", help="ghi lại biên bản xử lý cũ CHỈ vì checkpoint của cổng đổi (chạy khô "
                                             "mặc định)")
    a.add_argument("--study", required=True)
    a.add_argument("--gate", choices=CONG, required=True)
    a.add_argument("--ap-dung", action="store_true")
    a = sub.add_parser("mau")
    a.add_argument("--loai", choices=("danh_gia_cheo", "tranh_bien", LOAI_XU_LY), required=True)
    a.add_argument("--gate", choices=CONG, required=True)
    for ten in ("ghi", "kiem", "tom-tat", "cham-song", "trach-nhiem"):
        a = sub.add_parser(ten)
        a.add_argument("--study", required=True)
        a.add_argument("--gate", choices=CONG + (("ALL",) if ten == "trach-nhiem" else ()),
                       required=(ten in ("ghi", "cham-song", "trach-nhiem")))
        a.add_argument("--json", action="store_true")
        if ten == "ghi":
            a.add_argument("--tep", required=True, help="biên bản nháp JSON (theo `mau`); «-» = đọc từ stdin")
        if ten == "trach-nhiem":
            a.add_argument("--ghi", action="store_true",
                           help="lưu bảng lúc bàn giao vào hoi_dong/<GN>/trach_nhiem/ (không đụng báo cáo/checkpoint)")
    args = ap.parse_args(argv)

    if args.lenh == "danh-muc":
        if args.json:
            gs = [args.gate] if args.gate else list(CONG)
            print(json.dumps({g: {"dieu_phoi": dieu_phoi_cong(g), "nhiem_vu": NHIEM_VU[g],
                                  "diem_quyet_dinh": DIEM_QUYET_DINH[g]} for g in gs}, ensure_ascii=False, indent=2))
        else:
            _in_danh_muc(args.gate)
        return 0
    if args.lenh == "mau":
        print(json.dumps(mau_bien_ban(args.loai, args.gate), ensure_ascii=False, indent=2))
        return 0

    out_dir = _thu_muc_de_tai(args.study, BASE)
    if not out_dir.is_dir():
        print(f"❌ Không thấy thư mục đề tài exports/{args.study}", file=sys.stderr)
        return 2
    if args.lenh == "ghi":
        try:
            nhap = json.loads(sys.stdin.read() if args.tep == "-" else Path(args.tep).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"❌ Không đọc được biên bản nháp: {exc}", file=sys.stderr)
            return 2
        p, kq = ghi_bien_ban(args.study, args.gate, nhap if isinstance(nhap, dict) else {}, out_dir)
        if p is None:
            print("❌ Biên bản vi phạm luật — KHÔNG ghi:")
            for dong in kq["loi"]:
                print(f"  - {dong}")
            return 3
        # .as_posix(): cùng một thông điệp trên Mac và Windows (CI Windows từng đỏ vì «\\» — 10/10/2026).
        print(f"✅ Đã ghi {p.relative_to(out_dir).as_posix()} — {json.dumps(kq['tom_tat'], ensure_ascii=False)}")
        return 0
    if args.lenh == "ghi-lai-xu-ly":
        ds = ghi_lai_xu_ly(args.study, args.gate, out_dir, ap_dung=args.ap_dung)
        print(f"GHI LẠI BIÊN BẢN XỬ LÝ — {args.gate}: {len(ds)} biên bản cũ" + ("" if args.ap_dung else " (chạy khô)"))
        for m in ds:
            print(f"  {m['id']} (gốc {m['bien_ban_goc']}): {m['ket']} · đổi: {', '.join(map(str, m['tai_lieu_doi']))}")
        return 3 if any(str(m["ket"]).startswith("loi") for m in ds) else 0
    if args.lenh == "cham-song":
        kq = cham_song(args.study, args.gate, out_dir)
        if args.json:
            print(json.dumps(kq, ensure_ascii=False, indent=2))
        else:
            print(f"{args.gate} {args.study}: {kq['status']} (nguồn {kq['nguon']}) — chỉ đọc, không ghi gì")
            for r in kq["chua_dat"]:
                print(f"  {r['id']} {r['status']}: {r['evidence']}")
        return 0
    if args.lenh == "lich-hop":
        kq = lich_hop(args.study, out_dir, args.max_agent)
        print(json.dumps(kq, ensure_ascii=False, indent=2) if args.json else in_lich_hop(kq))
        return 0
    if args.lenh == "bai-hoc":
        if args.xu_ly:
            p, loi = xu_ly_bai_hoc(out_dir, args.xu_ly, args.ket or "", args.ly_do, args.pr, args.trung_voi)
            if p is None:
                print("❌ Không ghi xử lý bài học:")
                for dong in loi:
                    print(f"  - {dong}")
                return 3
            print(f"✅ Đã ghi {p.relative_to(out_dir).as_posix()} — {args.xu_ly}: {args.ket}")
            return 0
        ds = [b for b in bai_hoc(out_dir, args.gate) if not (args.chua_xu_ly and b["xu_ly"])]
        if args.json:
            print(json.dumps(ds, ensure_ascii=False, indent=2))
            return 0
        print(f"BÀI HỌC HỆ THỐNG — {args.study}: {len(ds)} mục" + (" chưa xử lý" if args.chua_xu_ly else ""))
        for b in ds:
            xl = b["xu_ly"]
            tt = (xl["ket"] + (f" {xl['pr']}" if xl.get("pr") else "")) if xl else "CHƯA XỬ LÝ"
            print(f"  [{tt}] {b['ma']} · {b['pham_vi']} · {b['doi_tuong']}: {b['van_de']}")
        print("Cần bác sĩ kiểm chứng.")
        return 0
    if args.lenh == "ho-so":
        try:
            kq = ho_so_cong(args.study, args.gate, out_dir, dp=args.dp, tat_ca=args.tat_ca)
        except ValueError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(kq, ensure_ascii=False, indent=2))
            return 0
        print(f"HỒ SƠ {args.gate} {args.study} (máy lập, 0 agent) — sống: {kq['trang_thai_song']} · "
              f"{'CẦN HỌP' if kq['can_hop'] else 'KHÔNG CẦN HỌP'}")
        for n in kq["nhiem_vu"]:
            print(f"  {'▶' if n['can_cham'] else '·'} {n['ma']} {n['tinh_trang']}: {n['ly_do']}")
        for d in kq["dp"]:
            print(f"  {'▶' if d['can_tranh_bien'] else '·'} {d['ma']}: {d['ly_do']}")
        for b in kq["bat_dong_treo"]:
            print(f"  ▶ {b['ma']}: bất đồng chưa tranh biện (biên bản {b['nguon_id']})")
        print("Cần bác sĩ kiểm chứng.")
        return 0
    if args.lenh == "uoc-tinh":
        gs = list(CONG) if args.gate == "ALL" else [args.gate]
        cache: Dict[str, Any] = {}
        cac = [uoc_tinh(ho_so_cong(args.study, g, out_dir, tat_ca=args.tat_ca, song_cache=cache), args.max_vong,
                        args.max_agent, args.gom_giam_khao) for g in gs]
        print(json.dumps({"study": args.study, "token_moi_agent": TOKEN_MOI_AGENT, "cong": cac}, ensure_ascii=False,
                         indent=2) if args.json else in_uoc_tinh(args.study, cac, args.chi_tiet))
        return 0
    if args.lenh == "ghi-quyet-dinh":
        p, loi = ghi_quyet_dinh(args.gate, args.bien_ban, args.van_de, args.loi, out_dir, args.vai)
        if p is None:
            print("❌ Quyết định không hợp lệ — KHÔNG ghi:")
            for dong in loi:
                print(f"  - {dong}")
            return 3
        print(f"✅ Đã ghi {p.relative_to(out_dir).as_posix()} — {args.bien_ban} vấn đề {args.van_de}: «{args.loi}»")
        return 0
    if args.lenh == "khai-ap-dung":
        p, loi = khai_ap_dung(args.gate, args.nhiem_vu, args.ap_dung == "co", args.ly_do, out_dir)
        if p is None:
            print("❌ Khai báo không hợp lệ — KHÔNG ghi:")
            for dong in loi:
                print(f"  - {dong}")
            return 3
        print(f"✅ Đã ghi {p.relative_to(out_dir).as_posix()} — {args.nhiem_vu}: "
              f"{'ÁP DỤNG' if args.ap_dung == 'co' else 'KHÔNG'}")
        return 0
    if args.lenh == "trach-nhiem" and args.gate == "ALL":
        kq = tong_trach_nhiem(args.study, out_dir)
        if args.ghi:
            kq["tep_luu"] = [str(ghi_trach_nhiem(k, out_dir).relative_to(out_dir)) for k in kq["cong"]]
        print(json.dumps(kq, ensure_ascii=False, indent=2) if args.json else in_tong_trach_nhiem(kq)
              + (f"\n(đã lưu {len(kq['tep_luu'])} bảng cổng)" if args.ghi else ""))
        return ma_thoat_tong(kq)
    if args.lenh == "trach-nhiem":
        kq = trach_nhiem(args.study, args.gate, out_dir)
        if args.ghi:
            kq["tep_luu"] = str(ghi_trach_nhiem(kq, out_dir).relative_to(out_dir))
        print(json.dumps(kq, ensure_ascii=False, indent=2) if args.json else in_trach_nhiem(kq)
              + (f"\n(đã lưu: {kq['tep_luu']})" if args.ghi else ""))
        return ma_thoat_trach_nhiem(kq["ket_luan"])
    if args.lenh == "kiem":
        ma = 0
        for bb in doc_bien_ban(out_dir, args.gate):
            kq = (kiem_bien_ban(bb, out_dir) if not bb.get("_hong")
                  else {"hop_le": False, "loi": [bb["_hong"]], "cu": []})
            nhan = "✅" if kq["hop_le"] and not kq["cu"] else ("🟡 CŨ" if kq["hop_le"] else "🔴")
            print(f"{nhan} {bb.get('id')}" + (f" — {'; '.join(kq['loi'][:3])}" if kq["loi"] else "")
                  + (f" — tài liệu đổi: {', '.join(kq['cu'][:3])}" if kq["cu"] else ""))
            if not kq["hop_le"]:
                ma = 3
        return ma
    tt = tom_tat(out_dir)
    if args.json:
        print(json.dumps(tt, ensure_ascii=False, indent=2))
        return 0
    print(f"HỘI ĐỒNG CỔNG — {args.study} (TƯ VẤN: không mở, không chặn cổng)")
    for g, t in tt.items():
        print(f"  {g:<4} {t['trang_thai']:<28} {('; '.join(t['ly_do'][:2]))}")
    print("Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
