#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SỔ KHOÁ (Locking) — khâu đã khoá là PHIÊN BẢN BẤT BIẾN; thay đổi = PHIÊN BẢN MỚI qua CAPA (30/11 · 03/12/2026).

NGUYÊN TẮC (bác sĩ, nguyên văn 03/12/2026 — P-13 của config/research_governor.json): «Một cổng đã khóa không bao giờ bị
chỉnh sửa trực tiếp; nó chỉ được thay thế bằng một phiên bản mới thông qua quy trình thay đổi có kiểm soát.»

VÌ SAO CÓ. `buoc_dang_mo.py` đo SỐNG khâu nào đang khoá (chấm cổng + chữ ký/xác nhận gắn dấu vân tay). Nhưng khi nội
dung của một khâu đã khoá bị sửa, cổng chỉ «rơi khỏi trạng thái khoá» — không ai biết đó là sửa CÓ KIỂM SOÁT (có lý
do, có CAPA, có kiểm lại) hay sửa ngoài quy trình, và các khâu sau dựa trên nó cũng không được báo phải chấm lại.
Chỉ thị bác sĩ 22/11/2026: «…quay lại bước đó để sửa, kiểm tra lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho
phép chuyển sang bước tiếp theo». Căn cứ: ICH E6(R3) 2025 (kiểm soát tài liệu, quản trị dữ liệu); ICH Q10 2008
§3.2.3 (quản lý thay đổi); 21 CFR Part 11 §11.10.

THIẾT KẾ.
  • NỘI DUNG KHOÁ của cổng GN = các tệp `GN_*` ở thư mục đề tài (đuôi .md/.json/.csv/.R/.py/.txt/.yaml), TRỪ tệp do
    bộ chấm tự ghi lại (`*QUALITY_REPORT*`, `GN_checkpoint.json`), bản sao lưu `.bak*` và bản dựng .docx/.xlsx (sinh
    từ .md) — CỘNG `study_meta.json → gate_params.GN`. Dấu vân tay = `cong_song.dau_van_tay`.
  • `chup`: với mỗi cổng chấm sống ĐANG KHOÁ — chưa có trong sổ ⇒ ghi KHOA; có, cùng dấu ⇒ giữ; khác dấu mà cổng ĐANG
    MỞ BỞI CAPA ⇒ khoá lại với dấu mới (sửa có kiểm soát) và đánh dấu các khâu SAU đã khoá «cần chấm lại»; khác dấu
    mà KHÔNG có CAPA ⇒ KHÔNG nhận dấu mới, ghi sự kiện KHOA_BI_PHA.
  • `kiem` (rẻ, không chạy bộ chấm): tính lại dấu từng cổng trong sổ — khớp 🟢 · khác + mở bởi CAPA 🟡 · khác không
    CAPA 🔴 KHOÁ BỊ PHÁ · sổ bị sửa tay (băm sổ ≠ băm ghi ở vết kiểm toán) 🔴.
  • `mo`: mở khoá MỘT cổng cần CAPA chưa đóng của cùng phạm vi, có cổng đó trong `anh_huong.khau_phai_mo_lai` hoặc
    `pham_vi.cong`. CAPA không đóng được khi khâu nó mở chưa khoá lại.
  • CHẶN TRƯỚC (02/12/2026): `dung_neu_cong_khoa(out_dir, gate)` ở đầu main() của MỌI công cụ ghi tài liệu cổng
    (run_g0…g9_auto, run_g10_assemble) — cổng đang KHOÁ trong sổ mà không mở bởi CAPA ⇒ dừng mã 2, không ghi đè;
    sổ có mà không đọc được ⇒ dừng (fail-closed). Lý do đo được: CAPA-20261202-01 của C1a — G1 khoá 00:07Z, lúc
    04:20Z `run_g1_auto.py --khong-tra-pubmed` sinh lại A1b/A2/A2b mà không mở CAPA; sổ chỉ PHÁT HIỆN sau, không chặn.
  • NGUỒN BỊ BỎ KHỎI TLTK (03/12/2026, CAPA-20261203-01): `du-bao` còn báo 🔴 khi thay đổi BỎ một định danh khỏi
    TLTK đề cương nộp mà khâu đang KHOÁ (không mở bởi CAPA) còn dẫn trong văn bản luận cứ (`van_ban_luan_cu`:
    gate_params.GN + tệp VAN_BAN_CONG_TRICH của khâu + G0 `tong_hop`) — kể cả khi thay đổi không chạm tệp GN_* nào
    (PR #490 thay 11 TLTK C1a khi G1/G3 đang khoá còn dẫn Thach 2023, Campbell 2005; `du-bao` từng báo 🟢).
  • DỰ BÁO PHÁ KHOÁ (02/12/2026): sổ khoá chỉ có ở CÂY CHÍNH (`qms/` bị gitignore) nên phiên sửa trên worktree không
    thấy khoá, và chốt chặn ghi ở trên chỉ gắn vào run_gN_auto — sửa tay study_meta.gate_params.GN / tệp GN_* lọt
    qua tới PR (CAPA-20261202-01 của BTM: PR #471 đổi tên hội đồng trong gate_params G0/G1 + G3 §8, chỉ phát hiện
    khi mô phỏng gộp). `du-bao` đọc sổ của cây chính (`git config ebm.cayChinh`) và báo cổng nào thay đổi đang xét
    (commit sắp ghi — `--staged`, gắn vào pre-commit; hoặc cả nhánh so với một ref — `--so-voi`) sẽ PHÁ khoá: cổng bị
    CHẠM (tệp GN_* đổi, hoặc gate_params.GN khác trước/sau) VÀ đang khoá không mở bởi CAPA VÀ nội dung sau thay đổi
    khác dấu khoá. Điều kiện cuối tránh báo giả khi commit merge mang về đúng nội dung cây chính đã khoá.
  • PHIÊN BẢN BẤT BIẾN (03/12/2026, P-13): mỗi lần khoá ghi một PHIÊN BẢN `vN` của cổng và chép nội dung khoá
    (tệp GN_* + `gate_params.GN`) vào bản lưu `qms/luu_tru/GN/vN/` kèm MANIFEST băm SHA-256 — bản lưu không bao giờ
    ghi lại (đã có ⇒ từ chối), tệp đặt chỉ-đọc. `mo` = MỞ PHIÊN BẢN MỚI `v(N+1)` (bản nháp) theo CAPA — trước khi mở,
    phiên bản đang khoá phải có bản lưu (chưa có thì lưu ngay; nội dung đã lệch dấu khoá thì tìm đúng bản trong lịch
    sử git; không tìm được ⇒ từ chối mở). `chup` khoá lại với nội dung khác ⇒ ghi `v(N+1)` HIEN_HANH, `vN`
    DA_BI_THAY_THE (giữ nguyên bản lưu); nội dung không đổi ⇒ đóng bản nháp, không sinh phiên bản. `kiem` dựng lại
    dấu vân tay TỪ bản lưu của mọi phiên bản: lệch/mất ⇒ 🔴 (phiên bản đã khoá bị sửa); mục sổ cũ chưa có bản lưu ⇒
    🟡 (`luu-tru --ghi` chuyển sổ). Lý do đo được: bốn CAPA 02–03/12/2026 (C1a, BTM) đều sửa thẳng nội dung khâu đã
    khoá rồi «khoá lại» đè dấu — phiên bản cũ chỉ còn trong git, không có bản đối chiếu bất biến.
  • NGUYÊN NHÂN MỞ KHOÁ · HIỆU LỰC BIỆN PHÁP (03/12/2026, bước 4 bác sĩ duyệt): `mo` bắt buộc `--nguyen-nhan`
    quyet_dinh_bac_si (kèm NGUYÊN VĂN lời bác sĩ) | loi_he_thong (kèm cơ chế hỏng LH-xx + hệ hỏng ở đâu); ghi vào
    bản nháp và sự kiện MO_KHOA. `hieu-luc` (chỉ đọc) đếm mọi lần mở khoá theo nguyên nhân trên MỌI đề tài thật, trước/
    sau mốc biện pháp: sau mốc mà mở do lỗi hệ thống (TÁI DIỄN nếu cùng cơ chế đã gặp ở CAPA khác) hoặc không ghi
    nguyên nhân ⇒ 🔴 (Research Governor ⑮). Lần mở trước luật: `phan-loai-mo` phân loại hồi cứu MỘT lần.
  • TOÀN VẸN BỘ MÁY · CĂN CỨ ĐO (21/12/2026 — P0, phát hiện F3/F5 của đánh giá khoá cổng 21/12): mọi lệnh GHI của
    main() đi qua `toan_ven_bo_may.dung_neu_bo_may_lech` (sync_safety không 🔴 + vùng khoá = HEAD = origin; lệch ⇒ mã
    2, không ghi) — OneDrive từng để mã 05–17/12 trên đĩa khi HEAD là 20/12. Mỗi phiên bản khoá ghi `can_cu` (commit
    bộ máy, băm cấu hình chuẩn, băm tệp căn cứ `TEP_CAN_CU`, dấu kết quả chuẩn khoá); `kiem` báo 🟡 «căn cứ đổi sau
    khoá» (commit 4824ab9b sửa bản ghi nguồn G0 sau khi G0 khoá mà `kiem` vẫn 🟢) và ⚪ cho phiên bản khoá trước khi có
    căn cứ; `ghi-can-cu` đo lại chuẩn khoá trên căn cứ hiện tại, DAT mới ghi mốc.
Sổ: `exports/<mã>/qms/SO_KHOA.json`. Không ký, không đổi cờ cổng, không sửa tài liệu cổng.

Lệnh:
  python3 tools/so_khoa.py kiem --study <mã>                              # mã 1 khi 🔴
  python3 tools/so_khoa.py chup --study <mã> [--ghi] --vai he_thong --ma so_khoa   # chạy bộ chấm sống (chậm)
  python3 tools/so_khoa.py mo   --study <mã> --cong G4 --capa CAPA-YYYYMMDD-NN --ly-do "…" --vai agent \
        --ma dieu-phoi-g4 --nguyen-nhan quyet_dinh_bac_si --loi-bac-si "<nguyên văn>"
        # hoặc --nguyen-nhan loi_he_thong --ma-loi LH-0x --mo-ta-loi "<hệ hỏng ở đâu>"
        # + BẮT BUỘC --nhom-mo chuan_doi|loi_noi_dung|sua_sau_khoa|khac (16/12/2026); chuan_doi ⇒ thêm --dot DC-…:
        #   chỉ mở khi phép đo của đợt trên bản lưu phiên bản đang khoá ra KHÔNG ĐẠT (khoá đạt chuẩn mới / chưa đo
        #   được / khâu không thuộc đợt ⇒ GIỮ khoá — gốc: 6/29 lần mở «chuẩn đổi» không đo tác động, 4 lần mở thừa)
        # = mo-phien-ban: mở phiên bản mới v(N+1), vN giữ nguyên
  python3 tools/so_khoa.py hieu-luc [--study <mã>] [--json]   # hiệu lực biện pháp khoá: mã 1 khi 🔴, 2 khi ⚪
  python3 tools/so_khoa.py phan-loai-mo --study <mã> --stt N --nguyen-nhan … [--ghi]   # hồi cứu lần mở trước luật
  python3 tools/so_khoa.py gan-co-che --study <mã> --stt N --ma-loi LH-0x --chot <test> --bang-chung pr:#… [--ghi]
      # ↑ đóng vòng lần mở LH-04 bằng cơ chế đã có biện pháp
  python3 tools/so_khoa.py luu-tru  --study <mã> [--ghi]   # chuyển sổ cũ: lưu bản bất biến cho phiên bản đang khoá
  python3 tools/so_khoa.py phien-ban --study <mã>          # lịch sử phiên bản từng cổng + tình trạng bản lưu
  python3 tools/so_khoa.py ghi-can-cu --study <mã> [--cong G0] [--ghi]   # đo lại chuẩn khoá ⇒ DAT thì ghi mốc căn cứ
  python3 tools/so_khoa.py du-bao --staged                 # pre-commit: mã 1 khi commit sẽ phá khoá
  python3 tools/so_khoa.py du-bao --so-voi origin/<nhánh>  # cả nhánh, trước khi gộp PR đề tài
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

SCHEMA = "so_khoa/v2"  # v2 (03/12/2026): thêm phien_ban/phien_ban_hien_hanh/ban_nhap; đọc được sổ v1
TEN_TEP = "SO_KHOA.json"
THU_MUC_LUU_TRU = "luu_tru"
SCHEMA_BAN_LUU = "so_khoa_ban_luu/v1"
TEP_MANIFEST = "MANIFEST.json"
TEP_GATE_PARAMS = "gate_params.json"
HIEN_HANH = "HIEN_HANH"
DA_BI_THAY_THE = "DA_BI_THAY_THE"
DUOI_NOI_DUNG = (".md", ".json", ".csv", ".r", ".py", ".txt", ".yaml", ".yml")
_LOAI_TRU = re.compile(r"QUALITY_REPORT|\.bak|~\$")
CAPA_MO_DUOC = ("MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC")
MA_THOAT_CONG_KHOA = 2  # trùng gate_contract.EXIT_BLOCKED — cổng bị chặn, không phải lỗi công cụ
# CĂN CỨ ĐO của phiên bản khoá (21/12/2026 — P0, phát hiện F5 của DANH-GIA-KHOA-CONG-KHOA-HE-THONG_20261221): dấu
# vân tay khoá chỉ gồm tệp GN_* + gate_params.GN; tệp mà chuẩn khoá ĐỌC để chấm khâu nằm ngoài dấu ⇒ commit
# 4824ab9b (20/12) sửa bản ghi nguồn G0 của cả hai đề tài sau khi G0 khoá mà `kiem` vẫn 🟢. Mỗi phiên bản khoá nay
# ghi `can_cu`: commit bộ máy (từ chốt toàn vẹn), băm cấu hình chuẩn, băm TỆP CĂN CỨ dưới đây, băm kết quả chuẩn
# khoá. `kiem` báo 🟡 khi tệp căn cứ đổi sau khoá. Cấu hình chuẩn chỉ GHI để tái lập — thay đổi chuẩn đã có quy
# trình đợt chuẩn (`mo --nhom-mo chuan_doi --dot`, đo trên bản lưu), báo lại ở đây là trùng.
SCHEMA_CAN_CU = "so_khoa_can_cu/v1"
TEP_CAN_CU: Dict[str, Tuple[str, ...]] = {
    "*": ("DANH_MUC_TRICH_DAN_*.json",),           # danh mục trích dẫn mà trục trích dẫn của mọi khâu đối chiếu
    "G0": ("nguon_g0/BAN_GHI_NGUON_G0_*",),         # bản ghi nguồn có câu neo — `doi_chieu_nguon_g0` chấm G0 theo nó
}
CAU_HINH_CHUAN: Tuple[str, ...] = ("config/dot_chuan_cong.json", "config/nam_truc_khoa.json",
                                   "config/nguyen_tac_cong.json")
# Lệnh của main() chỉ ĐỌC (mọi lệnh khác — và chup/luu-tru/phan-loai-mo/gan-co-che/ghi-can-cu khi có --ghi — là lệnh
# GHI, phải qua chốt toàn vẹn bộ máy `toan_ven_bo_may` trước khi ghi).
LENH_CHI_DOC = ("kiem", "phien-ban", "du-bao", "hieu-luc", "tan-suat")


def tep_so(qms_dir: Path) -> Path:
    return Path(qms_dir) / TEN_TEP


def doc_so(qms_dir: Path) -> Dict[str, Any]:
    p = tep_so(qms_dir)
    if not p.is_file():
        return {"schema": SCHEMA, "cong": {}}
    return Q.doc_json(p)


def tep_noi_dung(out_dir: Path, gate: str) -> List[Path]:
    """Tệp nội dung của cổng (tên bắt đầu «GN_» — «G1_» không khớp «G10_» vì ký tự sau là «0»)."""
    ra = []
    for p in sorted(Path(out_dir).iterdir()) if Path(out_dir).is_dir() else []:
        if not p.is_file() or not p.name.startswith(f"{gate}_"):
            continue
        if p.name == f"{gate}_checkpoint.json" or _LOAI_TRU.search(p.name):
            continue
        if p.suffix.lower() in DUOI_NOI_DUNG:
            ra.append(p)
    return ra


def noi_dung_khoa(out_dir: Path, gate: str, meta: Optional[Dict[str, Any]] = None,
                  phu: Sequence[Path] = ()) -> Tuple[str, List[str]]:
    """(dấu vân tay, danh sách tên tệp) của nội dung khoá cổng `gate`.

    `phu` (05/12/2026): tệp nội dung lấy từ NƠI KHÁC (bản ở cây chính của tệp ngoài git — xem `phu_ngoai_git`), xếp
    chung theo tên với tệp của `out_dir` — đúng thứ tự `tep_noi_dung` dùng khi chụp khoá ở cây chính."""
    import cong_song as CS  # noqa: PLC0415

    if meta is None:
        try:
            meta = Q.doc_json(Path(out_dir) / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
    gp = ((meta or {}).get("gate_params") or {}).get(gate)
    tep = sorted([*tep_noi_dung(out_dir, gate), *phu], key=lambda p: p.name) if phu else tep_noi_dung(out_dir, gate)
    return CS.dau_van_tay(gate, gp, [p.name for p in tep], CS.dau_van_tay_tep(*tep)), [p.name for p in tep]


def _luu_so(qms_dir: Path, so: Dict[str, Any], loai: str, doi_tuong: str, tac_nhan: Dict[str, str], ly_do: str,
            chi_tiet: Dict[str, Any]) -> None:
    ok, loi, _ = V.kiem_chuoi(qms_dir)
    if not ok:
        raise ValueError(f"vết kiểm toán đang hỏng ({loi[0]}) — dừng, không ghi sổ khoá")
    Q.ghi_json(tep_so(qms_dir), so)
    ct = dict(chi_tiet)
    ct["bam_so"] = Q.bam(so)
    V.ghi_su_kien(qms_dir, loai, doi_tuong, tac_nhan, ly_do, ct)


def _bam_so_ghi_cuoi(qms_dir: Path) -> Optional[str]:
    for s in reversed(V.doc(qms_dir)):
        if "bam_so" in (s.get("chi_tiet") or {}):
            return s["chi_tiet"]["bam_so"]
    return None


# ── PHIÊN BẢN BẤT BIẾN (03/12/2026 — P-13) ─────────────────────────────────────────────────────────────────────
def _sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def thu_muc_ban_luu(qms_dir: Path, gate: str, so_pb: int) -> Path:
    return Path(qms_dir) / THU_MUC_LUU_TRU / gate / f"v{int(so_pb)}"


def _gp_van_ban(gp: Any) -> str:
    return json.dumps(gp, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def bam_ban_luu(thu_muc: Path, gate: str) -> Tuple[Optional[str], List[str]]:
    """(dấu vân tay dựng lại TỪ bản lưu, lỗi). Dấu tính đúng như `noi_dung_khoa` — khớp dấu khoá ⇒ bản lưu tái lập
    được đúng nội dung đã khoá."""
    import cong_song as CS  # noqa: PLC0415

    loi: List[str] = []
    try:
        man = Q.doc_json(Path(thu_muc) / TEP_MANIFEST)
    except (OSError, ValueError):
        return None, ["thiếu hoặc hỏng MANIFEST.json"]
    tep = man.get("tep") if isinstance(man, dict) else None
    if not isinstance(tep, dict):
        return None, ["MANIFEST.json sai cấu trúc (thiếu «tep»)"]
    for ten, bam in sorted(tep.items()):
        f = Path(thu_muc) / ten
        if not f.is_file():
            loi.append(f"mất tệp {ten}")
        elif _sha256(f.read_bytes()) != bam:
            loi.append(f"tệp {ten} bị sửa (SHA-256 khác MANIFEST)")
    thua = sorted(x.name for x in Path(thu_muc).iterdir()
                  if x.name not in tep and x.name not in (TEP_MANIFEST, TEP_GATE_PARAMS))
    if thua:
        loi.append(f"có tệp lạ không thuộc phiên bản: {', '.join(thua)}")
    gp_tep = Path(thu_muc) / TEP_GATE_PARAMS
    if not gp_tep.is_file() or _sha256(gp_tep.read_bytes()) != man.get("gate_params_sha256"):
        loi.append("gate_params.json mất hoặc bị sửa")
    if loi:
        return None, loi
    gp = json.loads(gp_tep.read_text(encoding="utf-8"))
    ten = sorted(tep)
    return CS.dau_van_tay(gate, gp, ten, CS.dau_van_tay_tep(*[Path(thu_muc) / t for t in ten])), []


def luu_ban_bat_bien(qms_dir: Path, nguon_dir: Path, gate: str, so_pb: int, bam_khoa: str,
                     meta: Optional[Dict[str, Any]] = None, nguon: str = "tep_lam_viec") -> Dict[str, Any]:
    """Chép nội dung khoá của `gate` ở `nguon_dir` thành bản lưu bất biến v`so_pb`. KHÔNG BAO GIỜ ghi đè: bản lưu đã
    có ⇒ ValueError. Nội dung nguồn phải khớp `bam_khoa` (không lưu nhầm một nội dung chưa từng được khoá)."""
    dich = thu_muc_ban_luu(qms_dir, gate, so_pb)
    if dich.exists():
        raise ValueError(f"bản lưu {gate} v{so_pb} đã có — phiên bản đã khoá không bao giờ được ghi lại")
    if meta is None:
        try:
            meta = Q.doc_json(Path(nguon_dir) / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
    bam_nay, _ = noi_dung_khoa(nguon_dir, gate, meta)
    if bam_nay != bam_khoa:
        raise ValueError(f"{gate}: nội dung nguồn ({nguon}) có dấu {bam_nay} ≠ dấu khoá {bam_khoa} — không lưu "
                         "nội dung chưa từng được khoá")
    gp = ((meta or {}).get("gate_params") or {}).get(gate)
    tam = dich.with_name(dich.name + ".dang-ghi")
    if tam.exists():
        shutil.rmtree(tam)
    tam.mkdir(parents=True)
    tep_bam: Dict[str, str] = {}
    for f in tep_noi_dung(nguon_dir, gate):
        b = f.read_bytes()
        (tam / f.name).write_bytes(b)
        tep_bam[f.name] = _sha256(b)
    gp_txt = _gp_van_ban(gp)
    (tam / TEP_GATE_PARAMS).write_text(gp_txt, encoding="utf-8", newline="\n")
    man = {"schema": SCHEMA_BAN_LUU, "cong": gate, "phien_ban": int(so_pb), "bam": bam_khoa, "tep": tep_bam,
           "gate_params_sha256": _sha256(gp_txt.encode("utf-8")), "luc": Q.bay_gio(), "nguon": nguon}
    Q.ghi_json(tam / TEP_MANIFEST, man)
    dung, loi = bam_ban_luu(tam, gate)
    if loi or dung != bam_khoa:
        shutil.rmtree(tam)
        raise ValueError(f"{gate} v{so_pb}: bản lưu dựng lại không ra đúng dấu khoá ({'; '.join(loi) or dung})")
    tam.rename(dich)
    for f in dich.iterdir():
        try:
            os.chmod(f, 0o444)  # chỉ-đọc: rào vật lý chống sửa tay
        except OSError:
            pass
    return {"luu_tru": f"{THU_MUC_LUU_TRU}/{gate}/v{int(so_pb)}", "tep_sha256": tep_bam,
            "gate_params_sha256": man["gate_params_sha256"], "nguon": nguon}


def _cac_kho_git(repo: Path, study: str) -> List[Optional[Dict[str, str]]]:
    """Môi trường git lần lượt cần hỏi để có lịch sử hồ sơ một đề tài: kho hồ sơ riêng (đề tài thật, từ 23/12/2026) rồi
    kho đang đứng (None). Mã commit hai kho khác nhau nên nơi dùng phải hỏi cả hai."""
    try:
        import ho_so_rieng as HSR  # noqa: PLC0415
    except ImportError:  # bản sao chỉ mang vài công cụ
        return [None]
    mt = HSR.moi_truong_git(Path(repo) / "exports" / study)
    return [None] if mt is None else [mt, None]


def _git_bytes(repo: Path, *args: str, env: Optional[Dict[str, str]] = None) -> Optional[bytes]:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=120, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _la_tep_noi_dung(ten: str, gate: str) -> bool:
    return (ten.startswith(f"{gate}_") and ten != f"{gate}_checkpoint.json" and not _LOAI_TRU.search(ten)
            and Path(ten).suffix.lower() in DUOI_NOI_DUNG)


def _dung_ban_git(repo: Path, commit: str, study: str, gate: str, dich: Path) -> bool:
    """Dựng thư mục đề tài thu gọn (study_meta + tệp GN_*) ở `commit` vào `dich`; False khi không có đề tài ở đó."""
    goc = f"exports/{study}/"
    for mt in _cac_kho_git(repo, study):
        ds = _git(repo, "ls-tree", "--name-only", commit, "--", goc, env=mt)
        meta = _git_bytes(repo, "show", f"{commit}:{goc}study_meta.json", env=mt)
        if ds is not None and meta is not None:
            break
    else:
        return False
    dich.mkdir(parents=True, exist_ok=True)
    (dich / "study_meta.json").write_bytes(meta)
    for dong in ds.splitlines():
        ten = dong.strip().rsplit("/", 1)[-1]
        if _la_tep_noi_dung(ten, gate):
            b = _git_bytes(repo, "show", f"{commit}:{goc}{ten}", env=mt)
            if b is not None:
                (dich / ten).write_bytes(b)
    return True


def tim_ban_khoa_trong_git(out_dir: Path, gate: str, bam_khoa: str, toi_da: int = 300) -> Optional[str]:
    """Commit (mới → cũ) mà nội dung `gate` của đề tài cho đúng `bam_khoa`; None khi không tìm được."""
    repo, study = Path(out_dir).resolve().parents[1], Path(out_dir).name
    lenh = ("log", "--format=%H", "-n", str(toi_da), "--", f"exports/{study}")
    ds = [c for mt in _cac_kho_git(repo, study) for c in (_git(repo, *lenh, env=mt) or "").split()]
    for c in ds:
        with tempfile.TemporaryDirectory() as td:
            if _dung_ban_git(repo, c, study, gate, Path(td) / study):
                if noi_dung_khoa(Path(td) / study, gate)[0] == bam_khoa:
                    return c
    return None


def nguon_git(ct: str) -> str:
    """Chuỗi «nguồn» của bản lưu dựng từ lịch sử git: TRỌN mã băm commit (40 ký tự).

    Không cắt 12 ký tự đầu: tiền tố 12 ký tự tình cờ toàn chữ số (xác suất ≈ 0,625¹² mỗi commit) khớp đúng mẫu «số
    căn cước» 12 số của chốt PII sổ khoá ⇒ sổ TỪ CHỐI ghi sự kiện lưu trữ (CI PR #613, 11/12/2026: «58********23»).
    Mã băm trọn vẹn có chữ a–f thì bị che thành «<băm>» trước khi dò; nếu toàn chữ số thì 40 chữ số liền nhau không
    khớp mẫu 12 số (cần ranh giới không phải chữ số hai bên)."""
    return f"git:{ct}"


def _luu_phien_ban_dang_khoa(qms_dir: Path, out_dir: Path, gate: str, e: Dict[str, Any], *, ghi: bool,
                             meta: Optional[Dict[str, Any]] = None) -> Tuple[Optional[Dict[str, Any]], str]:
    """Mục sổ cũ (chưa có `phien_ban`): lập bản ghi v1 cho phiên bản đang khoá + (khi `ghi`) lưu bản bất biến — từ tệp
    làm việc nếu còn đúng dấu khoá, không thì từ lịch sử git. Trả (bản ghi | None, nguồn/lý do)."""
    bam = e.get("bam")
    if not bam:
        return None, "mục sổ không có dấu khoá"
    if noi_dung_khoa(out_dir, gate, meta)[0] == bam:
        nguon, ct = "tep_lam_viec", None
    else:
        ct = tim_ban_khoa_trong_git(out_dir, gate, bam)
        if ct is None:
            return None, ("nội dung hiện tại đã khác dấu khoá và không tìm được bản khớp trong lịch sử git — không "
                          "lưu được phiên bản đang khoá")
        nguon = nguon_git(ct)
    rec = {"so": 1, "bam": bam, "khoa_luc": e.get("khoa_luc"), "capa": None, "thay_the": None,
           "trang_thai": HIEN_HANH, "bi_thay_the_boi": None, "bi_thay_the_luc": None, "luu_tru": None, "nguon": nguon}
    if ghi:
        if ct is None:
            rec.update(luu_ban_bat_bien(qms_dir, out_dir, gate, 1, bam, meta, nguon))
        else:
            with tempfile.TemporaryDirectory() as td:
                study = Path(out_dir).name
                _dung_ban_git(Path(out_dir).resolve().parents[1], ct, study, gate, Path(td) / study)
                rec.update(luu_ban_bat_bien(qms_dir, Path(td) / study, gate, 1, bam, None, nguon))
    return rec, nguon


def _phien_ban_hien_hanh(e: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    n = e.get("phien_ban_hien_hanh")
    return next((r for r in e.get("phien_ban") or [] if isinstance(r, dict) and r.get("so") == n), None)


# ── CĂN CỨ ĐO của phiên bản khoá (21/12/2026 — P0) ──────────────────────────────────────────────────────────────
def tep_can_cu(out_dir: Path, gate: str) -> Dict[str, str]:
    """{đường dẫn tương đối trong thư mục đề tài: SHA-256} của tệp căn cứ ngoài nội dung khoá (`TEP_CAN_CU`)."""
    ra: Dict[str, str] = {}
    goc = Path(out_dir)
    for mau in (*TEP_CAN_CU.get("*", ()), *TEP_CAN_CU.get(gate, ())):
        for p in goc.glob(mau):
            if p.is_file() and not _LOAI_TRU.search(p.name):
                ra[p.relative_to(goc).as_posix()] = _sha256(p.read_bytes())
    return dict(sorted(ra.items()))


def bam_cau_hinh_chuan(goc: Optional[Path] = None) -> Dict[str, Optional[str]]:
    """{tệp cấu hình chuẩn: SHA-256 | None khi thiếu} — chuẩn khoá đã đo theo đúng các tệp này."""
    g = Path(goc) if goc is not None else Path(Q.BASE)
    return {t: (_sha256((g / t).read_bytes()) if (g / t).is_file() else None) for t in CAU_HINH_CHUAN}


def can_cu_khoa(out_dir: Path, gate: str, *, chuan: Optional[Dict[str, Any]] = None,
                bo_may: Optional[Dict[str, Any]] = None, bo_sung: bool = False) -> Dict[str, Any]:
    """Căn cứ đo của MỘT lần khoá/đo lại: bộ máy (commit · nhánh · sync_safety — None khi chốt toàn vẹn không áp, vd thư
    mục tạm của kiểm thử), cấu hình chuẩn, tệp căn cứ, kết quả chuẩn khoá. `bo_sung` ⇒ ghi SAU lần khoá (`ghi-can-cu`)
    — không phủ thay đổi căn cứ trước mốc này."""
    return {"schema": SCHEMA_CAN_CU, "luc": Q.bay_gio(), "bo_sung": bool(bo_sung),
            "bo_may": dict(bo_may) if bo_may else None, "cau_hinh": bam_cau_hinh_chuan(),
            "tep": tep_can_cu(out_dir, gate),
            "chuan": {"ket": chuan.get("ket"), "bam": chuan.get("bam")} if isinstance(chuan, dict) else None}


def _dat_can_cu(rec: Dict[str, Any], moi: Dict[str, Any]) -> None:
    """Gắn căn cứ mới cho bản ghi phiên bản; căn cứ cũ chuyển vào `can_cu_truoc` (không mất lịch sử)."""
    cu = rec.get("can_cu")
    if isinstance(cu, dict):
        rec.setdefault("can_cu_truoc", []).append(cu)
    rec["can_cu"] = moi


def kiem_can_cu(out_dir: Path, gate: str, e: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """(vàng, chưa đo) về căn cứ của phiên bản HIỆN HÀNH: tệp căn cứ đổi/thêm/mất sau khoá ⇒ 🟡; phiên bản khoá trước
    khi có căn cứ ⇒ ⚪ (không đo được — không bao giờ coi là xanh)."""
    cur = _phien_ban_hien_hanh(e)
    if cur is None:
        return [], []
    cc = cur.get("can_cu")
    if not isinstance(cc, dict):
        return [], [f"{gate} v{cur.get('so')}: khoá trước khi có căn cứ đo (21/12/2026) — chưa đo được căn cứ đổi sau "
                    f"khoá; `so_khoa.py ghi-can-cu --study <mã> --cong {gate} --ghi` đo lại chuẩn khoá rồi ghi mốc"]
    cu = cc.get("tep") if isinstance(cc.get("tep"), dict) else {}
    nay = tep_can_cu(out_dir, gate)
    doi = sorted(k for k in set(cu) | set(nay) if cu.get(k) != nay.get(k))
    if not doi:
        return [], []
    mo_ta = [f"{k} ({'thêm' if k not in cu else 'mất' if k not in nay else 'đổi'})" for k in doi]
    return [f"{gate} v{cur.get('so')}: CĂN CỨ ĐỔI SAU KHOÁ — {', '.join(mo_ta[:6])}{' …' if len(mo_ta) > 6 else ''}; "
            "nội dung khoá không đổi nhưng chuẩn khoá đã đo trên căn cứ cũ — đo lại: `so_khoa.py ghi-can-cu --study "
            f"<mã> --cong {gate}` (đạt ⇒ thêm --ghi để ghi mốc mới; không đạt ⇒ mở CAPA, sửa tại nguồn)"], []


def kiem_phien_ban(qms_dir: Path, gate: str, e: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """(đỏ, vàng) về phiên bản + bản lưu bất biến của một mục sổ."""
    ds = e.get("phien_ban")
    if not ds:
        return [], [f"{gate}: phiên bản đang khoá chưa có bản lưu bất biến (sổ cũ) — `so_khoa.py luu-tru --study <mã> "
                    "--ghi`"]
    do: List[str] = []
    hh = [r for r in ds if isinstance(r, dict) and r.get("trang_thai") == HIEN_HANH]
    cur = _phien_ban_hien_hanh(e)
    if len(hh) != 1 or cur is None or cur.get("trang_thai") != HIEN_HANH:
        do.append(f"{gate}: sổ phiên bản sai — phải có đúng MỘT phiên bản HIEN_HANH trùng phien_ban_hien_hanh")
    elif cur.get("bam") != e.get("bam"):
        do.append(f"{gate}: dấu khoá của sổ ≠ dấu phiên bản hiện hành v{cur.get('so')}")
    for r in ds:
        if not isinstance(r, dict):
            do.append(f"{gate}: bản ghi phiên bản sai cấu trúc")
            continue
        if not r.get("luu_tru"):
            do.append(f"{gate} v{r.get('so')}: không có bản lưu bất biến — không chứng minh được phiên bản đã khoá còn "
                      "nguyên")
            continue
        tm = Path(qms_dir) / str(r["luu_tru"])
        if not tm.is_dir():
            do.append(f"{gate} v{r.get('so')}: MẤT bản lưu {r['luu_tru']} — phiên bản đã khoá không bao giờ được xoá")
            continue
        dung, loi = bam_ban_luu(tm, gate)
        if loi:
            do.append(f"{gate} v{r.get('so')}: bản lưu bị SỬA ({'; '.join(loi)}) — phiên bản đã khoá không bao giờ "
                      "được sửa trực tiếp")
        elif dung != r.get("bam"):
            do.append(f"{gate} v{r.get('so')}: bản lưu dựng lại ra dấu {dung} ≠ dấu khoá {r.get('bam')}")
    return do, []


def kiem(qms_dir: Path, out_dir: Path, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Kiểm RẺ — không chạy bộ chấm. Trả {do, vang, xanh, chua_do, chua_chup}; `chua_do` = phiên bản chưa có căn cứ đo
    (⚪, không đổi mã thoát — tính nguyên vẹn của khoá vẫn đo được)."""
    so = doc_so(qms_dir)
    do: List[str] = []
    vang: List[str] = []
    xanh: List[str] = []
    chua_do: List[str] = []
    ok, loi, n = V.kiem_chuoi(qms_dir)
    if not ok:
        do.append(f"vết kiểm toán hỏng: {loi[0]}")
    if tep_so(qms_dir).is_file() and ok:
        ghi = _bam_so_ghi_cuoi(qms_dir)
        if ghi is None:
            do.append("sổ khoá có mà vết kiểm toán không có sự kiện nào của nó — sổ tạo ngoài công cụ")
        elif ghi != Q.bam(so):
            do.append("sổ khoá khác băm ghi ở vết kiểm toán — sổ bị SỬA TAY ngoài công cụ")
    if not (so.get("cong") or {}):
        return {"do": do, "vang": vang, "xanh": xanh, "chua_do": chua_do, "chua_chup": True}
    import capa as C  # noqa: PLC0415

    for gate in Q.CONG:
        e = (so.get("cong") or {}).get(gate)
        if not e:
            continue
        d_pb, v_pb = kiem_phien_ban(qms_dir, gate, e)
        do += d_pb
        vang += v_pb
        bam_nay, _ = noi_dung_khoa(out_dir, gate, meta)
        mo_boi = e.get("mo_boi_capa")
        if mo_boi:
            try:
                tt = C.doc_capa(qms_dir, mo_boi).get("trang_thai")
            except ValueError:
                tt = None
            if tt not in CAPA_MO_DUOC + ("CHO_DANH_GIA_HIEU_LUC",):
                do.append(f"{gate}: đang mở bởi {mo_boi} nhưng CAPA đó {tt or 'không tồn tại'} — mở khoá mồ côi")
            else:
                bn = (e.get("ban_nhap") or {}).get("so")
                vang.append(f"{gate}: đang MỞ CÓ KIỂM SOÁT bởi {mo_boi}"
                            + (f" — bản nháp phiên bản v{bn}" if bn else "")
                            + " — sửa tại nguồn, kiểm lại, rồi khoá phiên bản mới")
            continue
        if bam_nay != e.get("bam"):
            do.append(f"{gate}: KHOÁ BỊ PHÁ — nội dung đổi sau khi khoá mà không có CAPA mở phiên bản mới (cổng đã "
                      "khoá không bao giờ bị sửa trực tiếp)")
            continue
        v_cc, x_cc = kiem_can_cu(out_dir, gate, e)
        vang += v_cc
        chua_do += x_cc
        if e.get("can_cham_lai_vi"):
            vang.append(f"{gate}: khâu trước ({e['can_cham_lai_vi']}) đã sửa có kiểm soát — cần chấm sống lại {gate}")
        else:
            xanh.append(gate)
    for gate, tc in sorted((so.get("tu_choi") or {}).items(), key=lambda kv: Q.CONG.index(kv[0])
                           if kv[0] in Q.CONG else 99):
        if isinstance(tc, dict):
            vang.append(f"{gate}: chuẩn khoá TỪ CHỐI khoá lúc {tc.get('luc')} ({tc.get('ket')}) — khâu CHƯA khoá; hệ "
                        f"làm cho đạt mọi chuẩn rồi chạy lại `so_khoa.py chup --ghi`: "
                        + "; ".join(str(x)[:120] for x in (tc.get("ly_do") or [])[:3]))
    return {"do": do, "vang": vang, "xanh": xanh, "chua_do": chua_do, "chua_chup": False}


TrangThaiKhoa = Callable[[str, Path], Dict[str, bool]]
ChuanKhoa = Callable[..., Dict[str, Any]]


def chuan_khoa_that(study: str, gate: str, out_dir: Path, *, capa_mo: Optional[str] = None,
                    meta: Optional[Dict[str, Any]] = None, dem: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Chuẩn khoá năm trục (bốn trục đo + kiểm cuối năm trục) của MỘT khâu (`tools/chuan_khoa.py`). `dem` giữ bộ đệm
    đo chung trong một lượt `chup`."""
    import chuan_khoa as CK  # noqa: PLC0415

    bd = (dem if dem is not None else {}).setdefault("bo_dem", CK.BoDem())
    return CK.danh_gia(study, gate, out_dir, capa_mo=capa_mo, meta=meta, bo_dem=bd)


def _tom_chuan(kq: Dict[str, Any], toi_da: int = 4) -> str:
    ds = list(kq.get("do") or []) + list(kq.get("chua_do") or [])
    return "; ".join(str(x)[:140] for x in ds[:toi_da]) + (f" (+{len(ds) - toi_da})" if len(ds) > toi_da else "")


def trang_thai_khoa_that(study: str, out_dir: Path) -> Dict[str, bool]:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    kq = BDM.phan_tich(study, out_dir)
    # Chấm sống THÔ (`da_khoa_song`): `da_khoa` coi cổng đang mở bởi CAPA là chưa khoá (03/12/2026) — dùng nó ở đây thì
    # `chup` không bao giờ khoá lại được cổng vừa sửa có kiểm soát.
    return {r["gate"]: r.get("da_khoa_song", r["da_khoa"]) is True for r in kq["cong"]}


def chup(qms_dir: Path, out_dir: Path, study: str, tac_nhan: Dict[str, str], *, ghi: bool = False,
         trang_thai: TrangThaiKhoa = trang_thai_khoa_that, meta: Optional[Dict[str, Any]] = None,
         chuan: Optional[ChuanKhoa] = None, bo_may: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Đồng bộ sổ với trạng thái khoá SỐNG. `ghi=False` ⇒ chỉ báo kế hoạch.

    CHUẨN KHOÁ (03/12/2026 — bước 2 bác sĩ duyệt): MỌI lần ghi khoá — khoá mới v1, khoá lại không đổi nội dung, phiên
    bản mới v(N+1), xác nhận lại khâu «cần chấm lại» — chỉ khi `chuan` (mặc định `chuan_khoa_that`) trả DAT. Còn 🔴 hay
    ⚪ ⇒ KHÔNG khoá, ghi `so["tu_choi"][GN]` + sự kiện TU_CHOI_KHOA (một lần cho mỗi cặp dấu nội dung × dấu chuẩn).
    Trước đây lần khoá chỉ CHÉP trạng thái «chấm sống đang khoá» ⇒ khâu khoá khi ô ⚪ còn đó (BTM G1 02/12, TN-QC-10),
    rồi mỗi lỗi lộ ra là một lần mở khoá (4 CAPA, 8 lần mở khoá 02–03/12).

    CĂN CỨ ĐO (21/12/2026 — P0): mỗi lần chuẩn khoá DAT dẫn tới ghi khoá (v1 · v(N+1) · khoá lại không đổi nội dung ·
    xác nhận lại khâu «cần chấm lại») gắn `can_cu` vào phiên bản: `bo_may` (số đo của chốt toàn vẹn — main() truyền
    vào; None khi chốt không áp), băm cấu hình chuẩn, băm tệp căn cứ (`TEP_CAN_CU`), dấu kết quả chuẩn khoá."""
    khoa = trang_thai(study, out_dir)
    so = copy.deepcopy(doc_so(qms_dir))
    so.setdefault("schema", SCHEMA)
    so["study"] = study
    cong = so.setdefault("cong", {})
    viec: List[Tuple[str, str, str, Dict[str, Any]]] = []  # (loại, cổng, lý do, chi tiết)
    luu: List[Tuple[str, Dict[str, Any], Any]] = []  # (cổng, bản ghi phiên bản cần bản lưu, cách lưu)
    cham = chuan if chuan is not None else chuan_khoa_that
    dem: Dict[str, Any] = {}
    tu_choi: List[Tuple[str, str]] = []  # (cổng, tóm tắt) — kể cả lần từ chối đã ghi trước (không ghi lặp)
    ket_chuan: Dict[str, Dict[str, Any]] = {}  # cổng → kết quả chuẩn khoá DAT của lượt này (vào căn cứ phiên bản)

    def _dat(gate: str, bam_nay: str, capa: Optional[str]) -> bool:
        """Chấm chuẩn khoá; không DAT ⇒ ghi từ chối (một lần cho mỗi cặp dấu), trả False. Phép đo hỏng ⇒ không khoá.

        Thứ tự khâu (NGUYÊN TẮC TỔNG — «chỉ được chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn»): khâu
        trước còn MỞ CÓ KIỂM SOÁT hoặc vừa bị chuẩn khoá TỪ CHỐI trong lượt này ⇒ khâu sau không khoá (kể cả khi cùng
        một CAPA — lý do «CAPA … còn mở» của chính CAPA bị bỏ ở trục ba_truc nên trục đó không thấy)."""
        truoc = [g for g in Q.CONG[: Q.CONG.index(gate)]
                 if (cong.get(g) or {}).get("mo_boi_capa") or any(t == g for t, _ in tu_choi)]
        try:
            if truoc:
                ly_tt = (f"[thu_tu] khâu trước {', '.join(truoc)} chưa khoá lại (đang mở có kiểm soát hoặc chuẩn khoá "
                         "từ chối) — khoá theo thứ tự G0→G10")
                kq = {"ket": "CHUA_DAT", "do": [ly_tt], "chua_do": [], "bam": Q.bam({"gate": gate, "do": [ly_tt]})}
            else:
                kq = cham(study, gate, out_dir, capa_mo=capa, meta=meta, dem=dem)
            ket = kq.get("ket")
        except Exception as exc:  # noqa: BLE001 — không đo được chuẩn khoá ≠ đạt
            kq = {"ket": "CHUA_DO", "do": [], "chua_do": [f"không đo được chuẩn khoá: {type(exc).__name__}: "
                                                            f"{str(exc)[:160]}"], "bam": None}
            ket = "CHUA_DO"
        if ket == "DAT":
            (so.get("tu_choi") or {}).pop(gate, None)
            ket_chuan[gate] = kq
            return True
        tom = _tom_chuan(kq)
        if not any(g == gate for g, _ in tu_choi):
            tu_choi.append((gate, f"{ket}: {tom}"))
        cu = (so.get("tu_choi") or {}).get(gate) or {}
        if cu.get("bam_chuan") == kq.get("bam") and cu.get("bam_noi_dung") == bam_nay:
            return False
        so.setdefault("tu_choi", {})[gate] = {"luc": Q.bay_gio(), "ket": ket, "bam_chuan": kq.get("bam"),
                                              "bam_noi_dung": bam_nay, "capa": capa,
                                              "ly_do": [str(x)[:300] for x in (list(kq.get("do") or [])
                                                                               + list(kq.get("chua_do") or []))[:12]]}
        viec.append(("TU_CHOI_KHOA", gate, f"{gate}: TỪ CHỐI khoá — chuẩn khoá {ket} (chỉ khoá khi mọi chuẩn của khâu "
                     f"đã đo và đều đạt): {tom}"[:1800],
                     {"ket": ket, "bam_chuan": kq.get("bam"), "bam_noi_dung": bam_nay, "capa": capa}))
        return False

    for i, gate in enumerate(Q.CONG):
        e = cong.get(gate)
        if e and e.get("can_cham_lai_vi") and khoa.get(gate):
            if _dat(gate, noi_dung_khoa(out_dir, gate, meta)[0], e.get("mo_boi_capa")):
                e.pop("can_cham_lai_vi", None)
                cur_cl = _phien_ban_hien_hanh(e)
                if cur_cl is not None:
                    _dat_can_cu(cur_cl, can_cu_khoa(out_dir, gate, chuan=ket_chuan.get(gate), bo_may=bo_may))
                viec.append(("KHOA", gate, f"{gate}: chấm sống lại đã khoá sau khi khâu trước sửa có kiểm soát", {}))
        if not khoa.get(gate):
            # khâu không còn ở trạng thái khoá sống ⇒ lần từ chối cũ hết đối tượng (ghi cùng lần ghi sổ kế tiếp)
            (so.get("tu_choi") or {}).pop(gate, None)
            continue
        bam_nay, tep = noi_dung_khoa(out_dir, gate, meta)
        if not e:
            if not _dat(gate, bam_nay, None):
                continue
            rec = {"so": 1, "bam": bam_nay, "khoa_luc": Q.bay_gio(), "capa": None, "thay_the": None,
                   "trang_thai": HIEN_HANH, "bi_thay_the_boi": None, "bi_thay_the_luc": None, "luu_tru": None,
                   "can_cu": can_cu_khoa(out_dir, gate, chuan=ket_chuan.get(gate), bo_may=bo_may)}
            cong[gate] = {"bam": bam_nay, "tep": tep, "khoa_luc": rec["khoa_luc"], "mo_boi_capa": None,
                          "phien_ban_hien_hanh": 1, "ban_nhap": None, "phien_ban": [rec]}
            viec.append(("KHOA", gate, f"{gate}: ghi khoá phiên bản v1 (chấm sống đang khoá)",
                         {"bam": bam_nay, "phien_ban": 1}))
            luu.append((gate, rec, "tep_lam_viec"))
            continue
        if not e.get("phien_ban"):
            # sổ cũ: lập v1 cho phiên bản đang khoá TRƯỚC mọi thay đổi (nội dung lệch ⇒ tìm trong git)
            rec1, nguon = _luu_phien_ban_dang_khoa(qms_dir, out_dir, gate, e, ghi=False, meta=meta)
            if rec1 is not None:
                e.update({"phien_ban_hien_hanh": 1, "phien_ban": [rec1]})
                e.setdefault("ban_nhap", None)
                viec.append(("LUU_TRU_PHIEN_BAN", gate, f"{gate}: lưu bản bất biến v1 của phiên bản đang khoá "
                             f"(chuyển sổ sang phiên bản; nguồn {nguon})", {"phien_ban": 1, "nguon": nguon}))
                luu.append((gate, rec1, "chuyen_so"))
        if bam_nay == e.get("bam"):
            if e.get("mo_boi_capa"):
                ma = e["mo_boi_capa"]
                if not _dat(gate, bam_nay, ma):
                    continue
                e.update({"mo_boi_capa": None, "khoa_luc": Q.bay_gio(), "ban_nhap": None})
                cur_kl = _phien_ban_hien_hanh(e)
                if cur_kl is not None:
                    _dat_can_cu(cur_kl, can_cu_khoa(out_dir, gate, chuan=ket_chuan.get(gate), bo_may=bo_may))
                viec.append(("KHOA", gate, f"{gate}: khoá lại không đổi nội dung — đóng bản nháp của {ma}, phiên bản "
                             f"v{e.get('phien_ban_hien_hanh') or 1} giữ nguyên", {"capa": ma}))
            continue
        if e.get("mo_boi_capa"):
            ma = e["mo_boi_capa"]
            if not _dat(gate, bam_nay, ma):
                continue
            bam_cu = e.get("bam")
            cu = _phien_ban_hien_hanh(e)
            n_cu = int(e.get("phien_ban_hien_hanh") or 1)
            n_moi = n_cu + 1
            luc = Q.bay_gio()
            if cu is not None:
                cu.update({"trang_thai": DA_BI_THAY_THE, "bi_thay_the_boi": n_moi, "bi_thay_the_luc": luc})
            rec = {"so": n_moi, "bam": bam_nay, "khoa_luc": luc, "capa": ma, "thay_the": n_cu,
                   "trang_thai": HIEN_HANH, "bi_thay_the_boi": None, "bi_thay_the_luc": None, "luu_tru": None,
                   "can_cu": can_cu_khoa(out_dir, gate, chuan=ket_chuan.get(gate), bo_may=bo_may)}
            e.setdefault("phien_ban", []).append(rec)
            e.update({"bam": bam_nay, "tep": tep, "khoa_luc": luc, "mo_boi_capa": None, "ban_nhap": None,
                      "phien_ban_hien_hanh": n_moi})
            viec.append(("KHOA", gate, f"{gate}: khoá phiên bản v{n_moi} THAY THẾ v{n_cu} sau thay đổi có kiểm soát "
                         f"({ma}) — v{n_cu} giữ nguyên trong bản lưu",
                         {"capa": ma, "bam_cu": bam_cu, "bam_moi": bam_nay, "phien_ban": n_moi, "thay_the": n_cu}))
            luu.append((gate, rec, "tep_lam_viec"))
            for sau in Q.CONG[i + 1:]:
                if sau in cong and not cong[sau].get("mo_boi_capa"):
                    cong[sau]["can_cham_lai_vi"] = gate
            continue
        da_bao = any(s.get("loai") == "KHOA_BI_PHA" and s.get("doi_tuong") == gate
                     and (s.get("chi_tiet") or {}).get("bam_moi") == bam_nay for s in V.doc(qms_dir))
        if not da_bao:
            viec.append(("KHOA_BI_PHA", gate, f"{gate}: nội dung đổi sau khi khoá mà KHÔNG có CAPA mở khoá — giữ dấu "
                         "cũ; mở CAPA, đánh giá ảnh hưởng", {"bam_khoa": e.get("bam"), "bam_moi": bam_nay}))
    if ghi:
        # bản lưu bất biến TRƯỚC khi sổ ghi nhận phiên bản (lưu hỏng ⇒ dừng, sổ không đổi)
        for gate, rec, cach in luu:
            if cach == "chuyen_so":
                da, _ = _luu_phien_ban_dang_khoa(qms_dir, out_dir, gate, {"bam": rec["bam"],
                                                 "khoa_luc": rec.get("khoa_luc")}, ghi=True, meta=meta)
                rec.update({k: v for k, v in (da or {}).items() if k in ("luu_tru", "tep_sha256",
                                                                          "gate_params_sha256", "nguon")})
            else:
                rec.update(luu_ban_bat_bien(qms_dir, out_dir, gate, rec["so"], rec["bam"], meta))
        for loai, gate, ly_do, ct in viec:
            _luu_so(qms_dir, so, loai, gate, tac_nhan, ly_do, ct)
        if not viec and not tep_so(qms_dir).is_file():
            pass  # chưa khâu nào khoá — không tạo sổ rỗng
    return {"viec": [(lo, g, ly) for lo, g, ly, _ in viec], "khoa_song": khoa, "da_ghi": ghi, "tu_choi": tu_choi}


def chan_ghi_cong_khoa(out_dir: Path, gate: str) -> Optional[str]:
    """Lý do CHẶN ghi tài liệu cổng `gate` của đề tài ở `out_dir`; None khi được ghi.

    Được ghi khi: chưa có sổ khoá, cổng chưa vào sổ, hoặc cổng đang MỞ bởi CAPA (sửa có kiểm soát). Chặn khi cổng
    đang KHOÁ trong sổ. Sổ có mà không đọc được / sai cấu trúc ⇒ chặn (fail-closed — không đoán là «chưa khoá»).
    """
    p = tep_so(Path(out_dir) / "qms")
    if not p.is_file():
        return None
    try:
        so = Q.doc_json(p)
    except (OSError, ValueError) as exc:
        return (f"sổ khoá {p.name} không đọc được ({exc.__class__.__name__}) — dừng, không ghi tài liệu {gate} "
                "(fail-closed)")
    cong = so.get("cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict):
        return f"sổ khoá {p.name} sai cấu trúc (thiếu «cong») — dừng, không ghi tài liệu {gate} (fail-closed)"
    e = cong.get(gate)
    if e is None:
        return None
    if not isinstance(e, dict):
        return f"sổ khoá {p.name}: mục {gate} sai cấu trúc — dừng, không ghi tài liệu {gate} (fail-closed)"
    if e.get("mo_boi_capa"):
        return None
    return (f"{gate} đang KHOÁ trong sổ khoá (phiên bản v{e.get('phien_ban_hien_hanh') or 1}, khoá lúc "
            f"{e.get('khoa_luc') or '?'}) — cổng đã khoá không bao giờ bị sửa trực tiếp; công cụ không ghi đè. Muốn "
            f"thay đổi: mở CAPA (`capa.py mo`), rồi mở PHIÊN BẢN MỚI `so_khoa.py mo --study <mã> --cong {gate} "
            f"--capa <mã CAPA> --ly-do … --nguyen-nhan … --nhom-mo …`; sửa xong khoá phiên bản mới bằng "
            "`so_khoa.py chup --study <mã> --ghi`.")


def dung_neu_cong_khoa(out_dir: Path, gate: str) -> None:
    """Gọi ở đầu main() của công cụ ghi tài liệu cổng, TRƯỚC mọi thao tác ghi: bị chặn ⇒ in lý do ra stderr và thoát
    mã MA_THOAT_CONG_KHOA."""
    ly_do = chan_ghi_cong_khoa(out_dir, gate)
    if ly_do:
        print(f"⛔ {ly_do}", file=sys.stderr)
        raise SystemExit(MA_THOAT_CONG_KHOA)


# ── DỰ BÁO PHÁ KHOÁ trước khi thay đổi vào cây chính (02/12/2026) ───────────────────────────────────────────────
_RE_CONG_TEP = re.compile(r"^(G(?:10|[0-9]))_")
_RE_TEP_DE_TAI = re.compile(r"^exports/([^/]+)/([^/]+)$")


def cong_cua_tep(ten: str) -> Optional[str]:
    """Cổng mà tệp tên `ten` thuộc NỘI DUNG KHOÁ — cùng luật với `tep_noi_dung`; None khi không thuộc."""
    m = _RE_CONG_TEP.match(ten)
    if not m:
        return None
    gate = m.group(1)
    if ten == f"{gate}_checkpoint.json" or _LOAI_TRU.search(ten) or Path(ten).suffix.lower() not in DUOI_NOI_DUNG:
        return None
    return gate


def cong_bi_cham(ten_tep_doi: Iterable[str], meta_truoc: Optional[Dict[str, Any]],
                 meta_sau: Optional[Dict[str, Any]]) -> Set[str]:
    """Cổng bị thay đổi CHẠM: có tệp GN_* (tên trơn) đổi, hoặc `gate_params.GN` khác giữa trước/sau.
    Hai meta None (study_meta.json không đổi) ⇒ chỉ xét tệp."""
    cham = {g for g in (cong_cua_tep(t) for t in ten_tep_doi) if g}
    gp_t = (meta_truoc or {}).get("gate_params") or {}
    gp_s = (meta_sau or {}).get("gate_params") or {}
    cham |= {g for g in Q.CONG if gp_t.get(g) != gp_s.get(g)}
    return cham


def du_bao(so: Any, out_dir: Path, cham: Set[str], meta: Optional[Dict[str, Any]] = None, *,
           cay_chinh_out: Optional[Path] = None, ngoai_git: Optional[Set[str]] = None) -> Dict[str, List[str]]:
    """Cổng nào trong `cham` sẽ PHÁ khoá của sổ `so` (sổ cây chính) nếu nội dung ở `out_dir` vào cây chính.

    🔴 khi cổng đang KHOÁ, không mở bởi CAPA, và dấu nội dung ở `out_dir` ≠ dấu khoá. 🟡 khi đang mở bởi CAPA
    (sửa có kiểm soát). Sổ/mục sổ sai cấu trúc ⇒ 🔴 (fail-closed, như `chan_ghi_cong_khoa`).
    `cay_chinh_out` + `ngoai_git` (05/12/2026): tệp nội dung cổng có ở cây chính nhưng git KHÔNG theo dõi — thay đổi đi
    qua git không đổi được chúng ⇒ dấu dự báo dùng chính bản ở cây chính (`phu_ngoai_git`)."""
    cong = so.get("cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict):
        return {"do": ["sổ khoá cây chính sai cấu trúc (thiếu «cong») — không dự báo được (fail-closed)"], "vang": []}
    do: List[str] = []
    vang: List[str] = []
    for gate in Q.CONG:
        if gate not in cham or gate not in cong:
            continue
        e = cong[gate]
        if not isinstance(e, dict):
            do.append(f"{gate}: mục sổ khoá cây chính sai cấu trúc (fail-closed)")
            continue
        if e.get("mo_boi_capa"):
            vang.append(f"{gate}: đang MỞ CÓ KIỂM SOÁT bởi {e['mo_boi_capa']} — sửa được; xong thì khoá lại")
            continue
        bam_nay, _ = noi_dung_khoa(out_dir, gate, meta, phu=phu_ngoai_git(out_dir, cay_chinh_out, gate, ngoai_git))
        if bam_nay != e.get("bam"):
            do.append(f"{gate}: đang KHOÁ ở cây chính (phiên bản v{e.get('phien_ban_hien_hanh') or 1}, lúc "
                      f"{e.get('khoa_luc') or '?'}) — thay đổi này sẽ PHÁ KHOÁ (sửa trực tiếp cổng đã khoá) khi vào "
                      f"cây chính. Mở CAPA trên CÂY CHÍNH trước: `capa.py mo --study <mã> …` rồi mở phiên bản mới "
                      f"`so_khoa.py mo --study <mã> --cong {gate} --capa <mã CAPA> --ly-do … --nguyen-nhan … "
                      "--nhom-mo …`")
    return {"do": do, "vang": vang}


def _git(repo: Path, *args: str, env: Optional[Dict[str, str]] = None) -> Optional[str]:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _meta_o(repo: Path, ref: str, study: str) -> Optional[Dict[str, Any]]:
    """study_meta.json của đề tài ở `ref` (":" = chỉ mục); None khi không có ở đó hoặc không đọc được."""
    txt = _git(repo, "show", f"{ref}:exports/{study}/study_meta.json")
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def de_tai_roi_kho(repo: Path, sau: str, duong: Iterable[str]) -> Set[str]:
    """Đề tài THẬT mà bản `sau` (":" rỗng = chỉ mục) không còn theo dõi tệp nào: hồ sơ chuyển sang kho riêng
    (`ho_so_rieng.py`, 23/12/2026). Tệp trên đĩa cây chính ở lại nên khoá không bị phá. Còn dù chỉ MỘT tệp, hoặc
    không phải đề tài thật đã khai ⇒ không thuộc diện này, vẫn chấm như mọi thay đổi."""
    import gate_contract as GC  # noqa: PLC0415

    ra: Set[str] = set()
    for study in {m.group(1) for d in duong if (m := _RE_TEP_DE_TAI.match(d))}:
        if not GC.is_real_study_denylisted(study):
            continue
        goc = f"exports/{study}/"
        con = (_git(repo, "ls-tree", "-r", "--name-only", sau, "--", goc) if sau else
               _git(repo, "ls-files", "--", goc))
        if con is not None and not con.strip():
            ra.add(study)
    return ra


def thay_doi(repo: Path, so_voi: Optional[str]) -> Optional[Dict[str, Set[str]]]:
    """{mã đề tài: cổng bị chạm} của thay đổi đang xét; None khi không đo được (git lỗi).

    `so_voi` None ⇒ commit sắp ghi (chỉ mục so với HEAD); có ⇒ cả nhánh HEAD so với merge-base với `so_voi`."""
    if so_voi is None:
        truoc, sau = "HEAD", ""
        ds = _git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
    else:
        mb = _git(repo, "merge-base", so_voi, "HEAD")
        if not mb:
            return None
        truoc, sau = mb.strip(), "HEAD"
        ds = _git(repo, "diff", "--name-only", "--no-renames", "-z", truoc, "HEAD")
    if ds is None:
        return None
    theo_de_tai: Dict[str, List[str]] = {}
    roi = de_tai_roi_kho(repo, sau, ds.split("\0"))
    for duong in (x for x in ds.split("\0") if x):
        m = _RE_TEP_DE_TAI.match(duong)
        if m and m.group(1) not in roi:
            theo_de_tai.setdefault(m.group(1), []).append(m.group(2))
    ra: Dict[str, Set[str]] = {}
    for study, ten in theo_de_tai.items():
        mt = ms = None
        if "study_meta.json" in ten:
            mt, ms = _meta_o(repo, truoc, study), _meta_o(repo, sau, study)
        cham = cong_bi_cham(ten, mt, ms)
        if cham:
            ra[study] = cham
    return ra


# ── NGUỒN BỊ BỎ KHỎI TLTK mà khâu đang KHOÁ còn dẫn (03/12/2026, CAPA-20261203-01 phòng ngừa) ───────────────────
# Lỗi có thật: PR y khoa #490 thay 11 TLTK của đề cương nộp C1a (khâu SAU) trong khi G1 (A2 dẫn Thach 2023) và G3
# (`icc_source` dẫn Campbell 2005) đang KHOÁ — `du-bao` chỉ soi tệp GN_* / gate_params.GN bị chạm nên báo 🟢, khâu
# nguồn bị bỏ lại với trích dẫn không còn trong TLTK, phải mở CAPA lần nữa để sửa ngược. NGUYÊN TẮC TỔNG: lỗi ở khâu
# nào sửa tại NGUỒN khâu đó trước, rồi mới sinh lại khâu sau — nay thay đổi bỏ một định danh khỏi TLTK đề cương nộp
# mà khâu đang KHOÁ (không mở bởi CAPA) còn dẫn trong văn bản luận cứ ⇒ 🔴 trước khi vào cây chính.
TEP_DE_CUONG_NOP = "DE_CUONG_NOP_HOI_DONG_{s}.md"


def _chuoi_trong(o: Any) -> Iterable[str]:
    if isinstance(o, dict):
        for v in o.values():
            yield from _chuoi_trong(v)
    elif isinstance(o, list):
        for v in o:
            yield from _chuoi_trong(v)
    elif isinstance(o, str):
        yield o


def van_ban_luan_cu(out_dir: Path, study: str, gate: str, meta: Optional[Dict[str, Any]] = None) -> str:
    """Văn bản LUẬN CỨ của cổng `gate` — nơi khâu đó DẪN nguồn: chuỗi `gate_params.GN` + tệp của cổng trong
    `danh_muc_trich_dan.VAN_BAN_CONG_TRICH` (cùng danh sách với trục trich_dan_tong_quan) + riêng G0 là trường
    `tong_hop` của tổng hợp bằng chứng. KHÔNG gồm bảng sàng lọc / kết quả tìm kiếm (vết tìm, không phải căn cứ)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    out_dir = Path(out_dir)
    if meta is None:
        try:
            meta = Q.doc_json(out_dir / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
    phan: List[str] = list(_chuoi_trong(((meta or {}).get("gate_params") or {}).get(gate)))
    for g, mau, _nhan in DMT.VAN_BAN_CONG_TRICH:
        if g == gate:
            try:
                phan.append((out_dir / mau.format(s=study)).read_text(encoding="utf-8"))
            except OSError:
                pass
    if gate == "G0":
        try:
            th = Q.doc_json(out_dir / f"G0_TONG_HOP_BANG_CHUNG_{study}.json")
        except (OSError, ValueError):
            th = {}
        if isinstance(th, dict) and isinstance(th.get("tong_hop"), str):
            phan.append(th["tong_hop"])
    return "\n".join(phan)


def dinh_danh_tltk(van_ban_de_cuong: Optional[str]) -> Set[str]:
    """Định danh («pmid:…»/«doi:…») của danh mục TLTK một đề cương nộp; văn bản None/không tách được ⇒ rỗng."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    tach = DMT.tach_tltk(van_ban_de_cuong) if van_ban_de_cuong else None
    if not tach:
        return set()
    return set().union(set(), *(DMT.dinh_danh(v) for v in tach[0].values()))


def nguon_bo_khoi_tltk(repo: Path, so_voi: Optional[str]) -> Optional[Dict[str, Set[str]]]:
    """{mã đề tài: định danh BỊ BỎ khỏi TLTK đề cương nộp} của thay đổi đang xét (chỉ đề tài có đề cương nộp đổi);
    None khi git lỗi. Cùng hai chế độ với `thay_doi`: chỉ mục so với HEAD, hoặc HEAD so với merge-base."""
    if so_voi is None:
        truoc, sau = "HEAD", ""
        ds = _git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
    else:
        mb = _git(repo, "merge-base", so_voi, "HEAD")
        if not mb:
            return None
        truoc, sau = mb.strip(), "HEAD"
        ds = _git(repo, "diff", "--name-only", "--no-renames", "-z", truoc, "HEAD")
    if ds is None:
        return None
    ra: Dict[str, Set[str]] = {}
    roi = de_tai_roi_kho(repo, sau, ds.split("\0"))
    for duong in (x for x in ds.split("\0") if x):
        m = _RE_TEP_DE_TAI.match(duong)
        if not m or m.group(1) in roi or m.group(2) != TEP_DE_CUONG_NOP.format(s=m.group(1)):
            continue
        bo = (dinh_danh_tltk(_git(repo, "show", f"{truoc}:{duong}"))
              - dinh_danh_tltk(_git(repo, "show", f"{sau}:{duong}")))
        if bo:
            ra[m.group(1)] = bo
    return ra


def du_bao_nguon_bo(so: Any, out_dir: Path, study: str, bo: Set[str],
                    meta: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
    """Khâu đang KHOÁ (không mở bởi CAPA) còn dẫn định danh trong `bo` ⇒ 🔴; đang mở bởi CAPA ⇒ 🟡 nhắc sửa tại nguồn
    trước khi khoá lại. Sổ sai cấu trúc ⇒ 🔴 (fail-closed)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    cong = so.get("cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict):
        return {"do": ["sổ khoá cây chính sai cấu trúc (thiếu «cong») — không dự báo được (fail-closed)"], "vang": []}
    do: List[str] = []
    vang: List[str] = []
    for gate in Q.CONG:
        e = cong.get(gate)
        if e is None:
            continue
        if not isinstance(e, dict):
            do.append(f"{gate}: mục sổ khoá cây chính sai cấu trúc (fail-closed)")
            continue
        con_dan = sorted(DMT.dinh_danh(van_ban_luan_cu(out_dir, study, gate, meta)) & set(bo))
        if not con_dan:
            continue
        ma = ", ".join(k.split(":", 1)[1] for k in con_dan)
        if e.get("mo_boi_capa"):
            vang.append(f"{gate}: đang MỞ bởi {e['mo_boi_capa']} và còn dẫn {ma} — nguồn vừa bỏ khỏi TLTK đề cương "
                        "nộp; sửa tại nguồn khâu này trước khi khoá lại")
            continue
        do.append(f"{gate}: đang KHOÁ ở cây chính và còn dẫn {ma} trong văn bản luận cứ — thay đổi này bỏ các nguồn "
                  f"đó khỏi TLTK đề cương nộp, để lại khâu nguồn với trích dẫn ngoài danh mục. Sửa tại NGUỒN {gate} "
                  "trước (NGUYÊN TẮC TỔNG): mở CAPA trên CÂY CHÍNH, `so_khoa.py mo --study <mã> --cong "
                  f"{gate} --capa <mã CAPA> --ly-do … --nguyen-nhan … --nhom-mo …`, sửa và khoá lại, rồi mới đổi "
                  "đề cương nộp")
    return {"do": do, "vang": vang}


def thu_muc_cay_chinh(repo: Path) -> Tuple[Path, str]:
    """(gốc cây chính, ghi chú). Sổ khoá chỉ có ở cây chính — `git config ebm.cayChinh`; không cấu hình ⇒ chính repo
    đang đứng (ghi chú nói rõ để người đọc biết đang so với sổ nào)."""
    cay = (_git(repo, "config", "--get", "ebm.cayChinh") or "").strip()
    if cay:
        return Path(cay), ""
    return Path(repo), "không có `git config ebm.cayChinh` — dùng sổ khoá của chính repo này"


def tep_ngoai_git(cay_chinh: Path, study: str) -> Optional[Set[str]]:
    """Tên tệp trong `exports/<study>/` ở CÂY CHÍNH mà git KHÔNG theo dõi (bị .gitignore, chưa từng add) — 05/12/2026.

    Sự cố đo 05/12/2026: hai tệp nội dung G1 của BTM (G1_KINH_TE_Y_TE_…, G1_DE_XUAT_MT4_…, ngày 19/11) nằm dưới luật
    `/exports/` của .gitignore, chưa từng vào git — nhưng nằm trong dấu khoá G1 chụp ở cây chính. Mọi worktree đều vắng
    chúng ⇒ mọi thay đổi chạm G1 (kể cả commit merge mang về ĐÚNG nội dung cây chính) bị `du-bao` báo «phá khoá» giả và
    pre-commit chặn. Thay đổi đi qua git không thể đổi tệp ngoài git khi vào cây chính ⇒ dự báo dùng bản ở cây chính.
    None khi git không trả lời — khi đó KHÔNG phủ, giữ phép so cũ (fail-closed: báo thừa, không bỏ sót)."""
    cc_out = Path(cay_chinh) / "exports" / study
    if not cc_out.is_dir():
        return set()
    goc = f"exports/{study}/"
    ds = _git(Path(cay_chinh), "ls-files", "-z", "--", goc)
    if ds is None:
        return None
    theo_doi = {x[len(goc):] for x in ds.split("\0") if x.startswith(goc)}
    return {p.name for p in cc_out.iterdir() if p.is_file() and p.name not in theo_doi}


def phu_ngoai_git(out_dir: Path, cay_chinh_out: Optional[Path], gate: str,
                  ngoai_git: Optional[Set[str]]) -> List[Path]:
    """Bản ở cây chính của tệp nội dung cổng `gate` mà git không theo dõi và `out_dir` không có (chỉ phủ chỗ VẮNG —
    tệp có mặt ở `out_dir` luôn dùng bản của thay đổi đang xét). Không có cây chính/danh sách ⇒ không phủ."""
    if not cay_chinh_out or not ngoai_git or Path(cay_chinh_out).resolve() == Path(out_dir).resolve():
        return []
    return [p for p in tep_noi_dung(cay_chinh_out, gate)
            if p.name in ngoai_git and not (Path(out_dir) / p.name).exists()]


def du_bao_repo(repo: Path, so_voi: Optional[str] = None,
                cay_chinh: Optional[Path] = None) -> Dict[str, Any]:
    """Dự báo cho thay đổi đang xét ở `repo`. Trả {do, vang, xam, ghi_chu}; `xam` = không đo được."""
    ghi_chu: List[str] = []
    if cay_chinh is None:
        cay_chinh, gc = thu_muc_cay_chinh(repo)
        if gc:
            ghi_chu.append(gc)
    tt = thay_doi(repo, so_voi)
    bo = nguon_bo_khoi_tltk(repo, so_voi)
    if tt is None or bo is None:
        return {"do": [], "vang": [], "xam": ["git không trả được danh sách thay đổi — không dự báo được"],
                "ghi_chu": ghi_chu}
    do: List[str] = []
    vang: List[str] = []
    xam: List[str] = []
    # đề tài chỉ đổi đề cương nộp (không chạm tệp GN_*) vẫn phải xét — đúng ca PR #490 (03/12/2026)
    for study in sorted(set(tt) | set(bo)):
        cc_out = Path(cay_chinh) / "exports" / study
        if not cc_out.is_dir():
            ghi_chu.append(f"{study}: cây chính chưa có đề tài — chưa có khoá để phá")
            continue
        p = tep_so(cc_out / "qms")
        if not p.is_file():
            continue  # chưa khâu nào khoá
        try:
            so = Q.doc_json(p)
        except (OSError, ValueError) as exc:
            do.append(f"{study}: sổ khoá cây chính không đọc được ({exc.__class__.__name__}) — fail-closed")
            continue
        out = Path(repo) / "exports" / study
        ngoai = tep_ngoai_git(Path(cay_chinh), study)
        if ngoai is None:
            ghi_chu.append(f"{study}: git cây chính không liệt kê được tệp theo dõi — dự báo không phủ tệp ngoài git "
                           "(có thể báo thừa)")
        kq = du_bao(so, out, tt.get(study, set()), cay_chinh_out=cc_out, ngoai_git=ngoai)
        do += [f"{study} · {x}" for x in kq["do"]]
        vang += [f"{study} · {x}" for x in kq["vang"]]
        if bo.get(study):
            kb = du_bao_nguon_bo(so, out, study, bo[study])
            do += [f"{study} · {x}" for x in kb["do"]]
            vang += [f"{study} · {x}" for x in kb["vang"]]
    return {"do": do, "vang": vang, "xam": xam, "ghi_chu": ghi_chu}


def _kiem_mo_chuan_doi(so: Dict[str, Any], e: Dict[str, Any], gate: str, out_dir: Path, nhom_mo: Optional[str],
                       dot: Optional[str], do_dot: Optional[Callable[..., Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
    """Chốt MỞ VÌ CHUẨN ĐỔI (16/12/2026 — gốc: 6/29 lần mở cổng nhóm «chuẩn đổi» không có bước đo tác động, 4 lần là
    khâu hạ nguồn mở thừa). Không phải chuẩn đổi ⇒ None (không có `dot`). Chuẩn đổi ⇒ phải nêu đợt và phép đo của đợt
    trên bản lưu phiên bản ĐANG KHOÁ phải ra KHONG_DAT; còn lại ⇒ ValueError (giữ khoá). Trả bản ghi đo để ghi vào
    vết."""
    if nhom_mo != "chuan_doi":
        if dot:
            raise ValueError("--dot chỉ dùng với --nhom-mo chuan_doi (đợt chuẩn là căn cứ của lần mở vì chuẩn đổi)")
        return None
    if not dot:
        raise ValueError(f"không mở khoá {gate}: mở vì CHUẨN ĐỔI phải nêu đợt chuẩn (--dot DC-…, sổ "
                         "config/dot_chuan_cong.json) để đo khoá đang có theo chuẩn mới trước khi mở")
    if not e.get("phien_ban"):
        raise ValueError(f"không mở khoá {gate}: sổ chưa có bản lưu bất biến của phiên bản đang khoá — chạy "
                         "`so_khoa.py luu-tru --ghi` trước để đo tác động của đợt chuẩn trên nội dung đã khoá")
    import dot_chuan as DC  # noqa: PLC0415

    kq = DC.kiem_mo_chuan_doi(dot, str(so.get("study") or Path(out_dir).name), gate, Path(out_dir),
                              int(e.get("phien_ban_hien_hanh") or 1), ham_do=do_dot)
    if not kq["cho_mo"]:
        raise ValueError(f"không mở khoá {gate} vì chuẩn đổi: {kq['ly_do']}"
                         + (f" — {'; '.join(kq['chi_tiet'][:3])}" if kq["chi_tiet"] else ""))
    return {"ma": dot, "ket": kq["ket"], "ban_luu": kq["ban_luu"], "chi_tiet": kq["chi_tiet"][:6]}


def mo(qms_dir: Path, gate: str, ma_capa: str, tac_nhan: Dict[str, str], ly_do: str,
       out_dir: Optional[Path] = None, *, tinh_tac_dong: Optional[Callable[..., Dict[str, Any]]] = None,
       nguyen_nhan: Optional[Dict[str, Any]] = None, nhom_mo: Optional[str] = None, dot: Optional[str] = None,
       do_dot: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    """MỞ PHIÊN BẢN MỚI v(N+1) của cổng đã khoá theo CAPA — phiên bản vN KHÔNG bị sửa: nó đã (hoặc được) lưu bất biến
    trước khi bản nháp mở. `out_dir` mặc định = thư mục cha của `qms_dir`. `nguyen_nhan` BẮT BUỘC (bước 4, 03/12/2026):
    {"loai": "quyet_dinh_bac_si", "loi_bac_si": nguyên văn} hoặc
    {"loai": "loi_he_thong", "ma_loi": "LH-0x" (cơ chế hỏng), "mo_ta": hệ hỏng ở đâu}.
    `nhom_mo` (tuỳ chọn, 16/12/2026): nhóm NGUYÊN NHÂN GỐC theo `config/nhom_nguyen_nhan_mo_khoa.json` — ghi kèm sự kiện
    để `tan-suat` phân nhóm không cần hồi cứu; nhóm lạ ⇒ từ chối.
    `nhom_mo="chuan_doi"` (16/12/2026) BẮT BUỘC `dot` = mã đợt chuẩn trong `config/dot_chuan_cong.json`, và chỉ mở được
    khi `dot_chuan.kiem_mo_chuan_doi` cho mở: đợt đã hiệu lực, cổng thuộc đợt, phép đo của đợt trên bản lưu phiên bản
    đang khoá ra KHONG_DAT (khoá đạt chuẩn mới hoặc chưa đo được ⇒ GIỮ khoá). `do_dot` thay phép đo (chỉ cho test)."""
    import capa as C  # noqa: PLC0415

    if nhom_mo is not None and nhom_mo not in doc_nhom_mo()["nhom"]:
        raise ValueError(f"nhóm nguyên nhân mở khoá lạ {nhom_mo!r} — xem config/nhom_nguyen_nhan_mo_khoa.json")
    if out_dir is None:
        out_dir = Path(qms_dir).parent

    if gate not in Q.CONG:
        raise ValueError(f"cổng lạ {gate!r}")
    if not Q.co_noi_dung(ly_do):
        raise ValueError("mở khoá cần lý do")
    so = copy.deepcopy(doc_so(qms_dir))
    e = (so.get("cong") or {}).get(gate)
    if not e:
        raise ValueError(f"{gate} chưa có trong sổ khoá — chưa khoá thì không cần mở")
    if e.get("mo_boi_capa"):
        raise ValueError(f"{gate} đang mở bởi {e['mo_boi_capa']}")
    capa = C.doc_capa(qms_dir, ma_capa)
    if capa.get("trang_thai") not in CAPA_MO_DUOC:
        raise ValueError(f"{ma_capa} đang {capa.get('trang_thai')} — chỉ mở khoá khi CAPA ở {CAPA_MO_DUOC}")
    pham = set((capa.get("anh_huong") or {}).get("khau_phai_mo_lai") or []) | set(
        (capa.get("pham_vi") or {}).get("cong") or [])
    if gate not in pham:
        raise ValueError(f"{ma_capa} không nêu {gate} trong anh_huong.khau_phai_mo_lai/pham_vi.cong — cập nhật CAPA "
                         "(đánh giá ảnh hưởng) trước khi mở")
    # Bước 3 bác sĩ duyệt 03/12/2026: quyết định chạm khâu đã khoá ⇒ gói phải kèm ĐỦ danh sách khâu bị ảnh hưởng do máy
    # tính (phan_tich_tac_dong.py), còn mới, phủ mọi khâu đã khoá bị kéo theo — thiếu ⇒ CHẶN mở khoá. Đóng luôn lỗ cũ:
    # CAPA vừa MỞ (chưa phân tích) từng mở khoá được từng khâu một.
    loi_td = C.loi_tac_dong(capa) or C.kiem_tac_dong_moi(capa, qms_dir, tinh_tac_dong)
    if loi_td:
        raise ValueError(f"{ma_capa} chưa kèm đủ danh sách khâu bị ảnh hưởng — không mở khoá {gate}: "
                         + "; ".join(loi_td))
    nn, loi_nn = chuan_nguyen_nhan(nguyen_nhan, capa)
    if loi_nn:
        raise ValueError(f"không mở khoá {gate}: " + "; ".join(loi_nn))
    do_chuan = _kiem_mo_chuan_doi(so, e, gate, out_dir, nhom_mo, dot, do_dot)
    if not e.get("phien_ban"):
        # phiên bản đang khoá phải có bản lưu bất biến TRƯỚC khi mở bản nháp phiên bản mới
        if out_dir is None:
            raise ValueError(f"{gate}: sổ cũ chưa có bản lưu phiên bản đang khoá — cần thư mục đề tài để lưu trước khi "
                             "mở phiên bản mới")
        rec1, nguon = _luu_phien_ban_dang_khoa(qms_dir, out_dir, gate, e, ghi=True)
        if rec1 is None:
            raise ValueError(f"{gate}: {nguon} — không mở phiên bản mới khi chưa giữ được phiên bản cũ")
        e.update({"phien_ban_hien_hanh": 1, "phien_ban": [rec1]})
        _luu_so(qms_dir, so, "LUU_TRU_PHIEN_BAN", gate, tac_nhan,
                f"{gate}: lưu bản bất biến v1 của phiên bản đang khoá trước khi mở phiên bản mới (nguồn {nguon})",
                {"phien_ban": 1, "nguon": nguon})
    n = int(e.get("phien_ban_hien_hanh") or 1)
    e["mo_boi_capa"] = ma_capa
    e["mo_luc"] = Q.bay_gio()
    e["ban_nhap"] = {"so": n + 1, "capa": ma_capa, "mo_luc": e["mo_luc"], "ly_do": ly_do, "nguyen_nhan": nn}
    sau = [g for g in Q.CONG[Q.CONG.index(gate) + 1:] if g in so["cong"]]
    _luu_so(qms_dir, so, "MO_KHOA", gate, tac_nhan,
            f"mở phiên bản mới v{n + 1} của {gate} theo {ma_capa} (v{n} đã khoá giữ nguyên trong bản lưu) — nguyên "
            f"nhân: {NGUYEN_NHAN_MO[nn['loai']]}" + (f" {nn['ma_loi']}" if nn.get("ma_loi") else "")
            + f" (CAPA {nn['loai_van_de']}): {ly_do}",
            {"capa": ma_capa, "khau_sau_da_khoa": sau, "ban_nhap": n + 1, "phien_ban_khoa": n, "nguyen_nhan": nn,
             **({"nhom_mo": nhom_mo} if nhom_mo else {}), **({"dot_chuan": do_chuan} if do_chuan else {})})
    return {"gate": gate, "capa": ma_capa, "khau_sau_da_khoa": sau, "ban_nhap": n + 1, "phien_ban_khoa": n,
            "nguyen_nhan": nn}


# ── NGUYÊN NHÂN MỞ KHOÁ · HIỆU LỰC BIỆN PHÁP (03/12/2026 — bước 4 bác sĩ duyệt) ─────────────────────────────────
# Nguyên văn: «Đo xem biện pháp có tác dụng không: mỗi lần mở khoá phải ghi rõ nguyên nhân là quyết định mới của bác sĩ
# hay lỗi hệ thống. Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ tiêu: không còn lần mở
# khoá nào do lỗi hệ thống.»
#  • «Lỗi hệ thống» = mở khoá để sửa điều hệ lẽ ra phải bắt TRƯỚC khi khoá (khoá khi chưa đạt chuẩn, công cụ ghi đè,
#    phân tích tác động thiếu khâu…) — kể cả khi bác sĩ là người duyệt bản sửa. «Quyết định mới của bác sĩ» = bác sĩ
#    đổi ý hoặc có thông tin mới mà lúc khoá chưa có ⇒ phải kèm NGUYÊN VĂN lời bác sĩ.
#  • «Cùng loại» = cùng CƠ CHẾ HỎNG của hệ (LOI_HE_THONG dưới đây — mỗi mã gắn với biện pháp lẽ ra phải chặn nó),
#    KHÔNG phải loại vấn đề nghiên cứu VD của CAPA: đo đường nền 03/12 cho thấy C1a (VD-09, trích dẫn) và BTM (VD-03,
#    sổ rủi ro) cùng hỏng MỘT cơ chế — khoá khi chuẩn của khâu chưa đạt — mà xếp theo VD thì thành hai loại khác nhau,
#    bỏ lọt đúng kiểu lặp bác sĩ đã thấy. VD của CAPA vẫn ghi kèm để tra. Đếm theo CAPA (một CAPA mở nhiều khâu là MỘT
#    lần lỗi), trên MỌI đề tài thật.
#  • Mốc biện pháp: sau lần mở khoá cuối trước khi bác sĩ duyệt bốn bước (C1a 03/12 12:12:56Z). Trước mốc là ĐƯỜNG NỀN
#    (đo để so, không tính chỉ tiêu); sau mốc: mỗi lần mở do lỗi hệ thống là chỉ tiêu KHÔNG đạt; mở không ghi nguyên
#    nhân (sửa tay sổ/vết) cũng KHÔNG đạt — không đo được thì không bao giờ là đạt.
NGUYEN_NHAN_MO = {"quyet_dinh_bac_si": "quyết định mới của bác sĩ", "loi_he_thong": "lỗi hệ thống"}
# mã cơ chế hỏng → (mô tả, biện pháp lẽ ra phải chặn). Lặp lại ⇒ biện pháp đó CHƯA hiệu lực.
LOI_HE_THONG = {
    "LH-01": ("khoá khi chuẩn của khâu chưa đạt hoặc chưa đo",
              "chuẩn khoá — bước 1+2 (chuan_khoa.py kiem/kiem-toan, so_khoa.py chup chỉ khoá khi DAT); tăng cường "
              "CAPA-20261214-02: chuẩn khoá đọc sổ phân xử kiểm máy — mục «máy đúng, nội dung chưa sửa» chặn khoá "
              "(duyet_kiem_may_api.muc_chua_sua); tăng cường lần 2 (16/12, CAPA-20261214-02 C1a): G0-AUTO-09 đo tất "
              "định lý do loại «không liên quan» chỉ nêu nơi chốn/quần thể (g0_tong_hop.ly_do_chi_noi_chon); "
              "tăng cường lần 3 (16/12, CAPA-20261216-01): chốt NỘI DUNG G0 doi_chieu_nguon_g0 — bảng G0 đối chiếu bản "
              "ghi nguồn có câu neo (#677); tăng cường lần 4 (20/12, CAPA-20261216-01 lần mở 13:15Z): luật N5 — nhãn "
              "«trực tiếp» dựa vào quần thể phải có câu neo là tiêu chuẩn chọn/loại trừ (doi_chieu_nguon_g0.kiem_n5)"),
    "LH-02": ("nội dung đã khoá bị ghi đè ngoài quy trình (công cụ/phiên sửa thẳng)",
              "P-13 — chặn ghi cổng đang khoá (dung_neu_cong_khoa) + dự báo phá khoá ở pre-commit (so_khoa.py du-bao)"),
    "LH-03": ("thay đổi không kéo theo đủ khâu bị ảnh hưởng (sửa khâu sau trước khâu nguồn, danh sách tác động thiếu)",
              "bước 3 — CAPA kèm danh sách khâu bị ảnh hưởng do máy tính (capa.py tac-dong, phan_tich_tac_dong.py); "
              "tăng cường (20/12, CAPA-20261219-01): chốt lan quyết định — sổ config/quyet_dinh_moi_de_tai.json + "
              "lan_quyet_dinh.py quét nội dung khoá mọi khâu, chuan_khoa từ chối khoá còn câu trái quyết định áp mọi "
              "đề tài (lan_quyet_dinh.muc_chan)"),
    "LH-04": ("cơ chế khác — chưa có biện pháp", "chưa có ⇒ phải dựng biện pháp mới (mô tả ở --mo-ta-loi)"),
    "LH-05": ("soạn/kiểm một khâu chỉ dựa TÓM TẮT trong khi kho đề tài đã có toàn văn "
              "(mô tả bài lệch phương pháp thật)",
              "CAPA-20261214-01 — kiểm tổng quan G0 đọc đoạn phương pháp TOÀN VĂN (kiem_tong_quan_g0_api) + miễn trừ "
              "«không liên quan G0» phải khai trong ô dung_lam_phuong_phap (nhat_quan_xuyen_cong) "
              "+ dạy tong-quan-y-van"),
}
MOC_BIEN_PHAP = "2026-12-03T13:00:00Z"
MA_THOAT_HIEU_LUC = {"DAT": 0, "KHONG_DAT": 1, "KHONG_DO": 2}
# ── ĐÓNG VÒNG THEO CƠ CHẾ (14/12/2026 — dự thảo chờ bác sĩ duyệt, gói TQ-11) ─────────────────────────────────────────
# Mốc biện pháp CÓ HIỆU LỰC của từng cơ chế (ISO 9001:2015 §10.2.1 d — xem lại hiệu lực hành động khắc phục): một lần
# mở do lỗi hệ thống «đóng vòng» khi cơ chế của nó có biện pháp (hoặc biện pháp TĂNG CƯỜNG) có hiệu lực SAU lần mở đó
# — NGOẠI LỆ lọt khoá (bác sĩ duyệt 20/12/2026, TQ-11, nguyên văn «Duyệt A»): cơ chế trong LOI_LOT_KHOA so với lần KHOÁ
# lọt lỗi thay vì lần mở (`gio_loi`); xảy ra khi biện pháp của cơ chế đã có hiệu lực ⇒ biện pháp hỏng ⇒ 🔴 tới khi
# THÊM mốc tăng cường (không sửa mốc cũ).
# LH-04 là mã hứng, không có biện pháp ⇒ lần mở LH-04 chỉ đóng vòng khi được GẮN sang cơ chế có biện pháp
# (`so_khoa.py gan-co-che`, sự kiện GAN_CO_CHE nối đuôi — vết gốc không sửa). Mốc LH-05 = commit biện pháp b4360717.
# Mốc tăng cường LH-01 = commit e2d99a0d (CAPA-20261214-02: G0/G1 khoá khi kiểm máy còn mục «máy đúng, chưa sửa» —
# TÁI DIỄN LH-01 lúc 14:11Z; biện pháp: chuan_khoa đọc sổ phân xử 179727e2 + chốt đọc sổ thô e2d99a0d).
# Mốc tăng cường lần 2 LH-01 = commit 71cee3b1 (CAPA-20261214-02 C1a: G0 v5 khoá khi lý do loại chỉ theo nơi chốn lọt
# qua vì một lượt kiểm máy API không đo hết nhãn — TÁI DIỄN LH-01 lúc 23:10:47Z 14/12; biện pháp: G0-AUTO-09 đo tất
# định lý do loại «không liên quan» chỉ nêu nơi chốn/quần thể, g0_tong_hop.ly_do_chi_noi_chon).
# Mốc tăng cường lần 3 LH-01 = giờ GỘP #677 (d0a07b80, 2026-12-16T08:56:12Z — chốt nội dung G0 doi_chieu_nguon_g0; sáu
# lần mở 06:57Z 16/12 do chính chốt này phát hiện). Commit 742a76fe của #677 có mốc này nhưng mốc RƠI khi giải xung đột
# với mốc lần 2 ⇒ ghi lại 20/12 (thêm, không sửa mốc cũ).
# Mốc tăng cường lần 4 LH-01 + mốc tăng cường LH-03 = commit biện pháp 019bd181 (2026-12-20T00:28:56Z): TÁI DIỄN LH-01
# lúc 13:15Z 16/12 (C1a G0/G1 — bản ghi nguồn neo quần thể vào câu mục tiêu, chốt #677 không kiểm câu neo là câu gì) ⇒
# luật N5 của doi_chieu_nguon_g0; LH-03 lúc 02:30Z 19/12 (BTM G3 — quyết định 23/11 không tới bộ biến) ⇒ lan_quyet_dinh
# gộp vào chuan_khoa. Hiệu lực trên nhánh vận hành khi PR gộp; phát lại bản lưu thật trong
# tests/test_lh01_lh03_chot_truoc_khoa_20261220.py.
BIEN_PHAP_TU = {"LH-01": [MOC_BIEN_PHAP, "2026-12-14T14:26:53Z", "2026-12-15T21:52:52Z",
                          "2026-12-16T08:56:12Z", "2026-12-20T00:28:56Z"],
                "LH-02": [MOC_BIEN_PHAP], "LH-03": [MOC_BIEN_PHAP, "2026-12-20T00:28:56Z"],
                "LH-05": ["2026-12-14T11:32:59Z"]}
MA_HUNG = "LH-04"
CHI_TIEU_GOC = "0 lần mở khoá do lỗi hệ thống sau mốc (nguyên văn bác sĩ 03/12/2026)"
# ── GIỜ LỖI CỦA LẦN MỞ «LỌT KHOÁ» (20/12/2026) ────────────────────────────────────────────────────────────────────────
# Đóng vòng so mốc biện pháp với THỜI ĐIỂM LỖI, không phải lúc phát hiện. Chỉ thị 03/12 định nghĩa lỗi hệ thống là
# «điều hệ lẽ ra phải bắt TRƯỚC khi khoá»: với LH-01 (khoá khi chuẩn chưa đạt/chưa đo) lỗi xảy ra đúng lúc hệ GHI KHOÁ
# nội dung bị mở — lần ghi khoá cuối của khâu trong vết, vì khoá lại không đổi nội dung và chấm sống lại cũng qua chuẩn
# khoá; giờ khoá đầu của phiên bản (`phien_ban[].khoa_luc` trong sổ) sớm hơn các lần đó nên không dùng. Trước đây công
# cụ lấy giờ MỞ: một biện pháp phát hiện ra lỗi của khoá CŨ (vd luật N5 mốc 2026-12-20T00:28:56Z với bảng G0 C1a v8 khoá
# 16/12 13:21Z) bị coi là «đã hiệu lực mà vẫn xảy ra» ⇒ 🔴 giả, đòi một mốc tăng cường không có thật.
# Mã KHÔNG vào tập: LH-02 (ghi đè SAU khoá) · LH-03 (thay đổi/quyết định đến SAU lần khoá không kéo theo khâu đã khoá) ·
# LH-05 (kho có toàn văn SAU lần khoá) — lỗi có thể xảy ra sau lần khoá, dùng giờ khoá có thể cho xanh giả ⇒ giữ giờ mở;
# LH-04 là mã hứng. Không đọc được lần khoá, nội dung bị ghi đè sau khoá (KHOA_BI_PHA xen giữa), hay giờ khoá không
# trước giờ mở ⇒ lùi về giờ mở (luôn chặt hơn: giờ khoá ≤ giờ mở). Mốc trùng giây với lần khoá = ĐÃ hiệu lực lúc khoá.
# Đếm thô của chỉ tiêu gốc và ranh giới trước/sau mốc 03/12 vẫn theo giờ MỞ — không đổi.
# Đổi luật Q1-D (14/12) cho riêng LH-01: bác sĩ duyệt 20/12/2026 nguyên văn «Duyệt A» (gói TQ-11
# GOI-QUYET-DINH-GIO-LOI-LOT-KHOA-LH01_20261220, chat phiên điều phối) — phương án A: lần ghi khoá cuối của khâu trong
# vết, lùi về giờ mở khi không đọc được; LH-02/03/04/05 giữ luật cũ.
LOI_LOT_KHOA = frozenset({"LH-01"})


def chuan_nguyen_nhan(nn: Any, capa: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Chuẩn hoá nguyên nhân mở khoá; trả (bản chuẩn, lỗi). Người mở khai nguyên nhân (+ cơ chế hỏng LH-xx nếu là
    lỗi hệ thống); loại vấn đề (VD) lấy từ CAPA để truy vết — người mở không tự chọn VD."""
    if not isinstance(nn, dict) or nn.get("loai") not in NGUYEN_NHAN_MO:
        return None, ["phải ghi NGUYÊN NHÂN mở khoá: " + " | ".join(f"{k} ({v})" for k, v in NGUYEN_NHAN_MO.items())
                      + " — bước 4 bác sĩ duyệt 03/12/2026"]
    loai = nn["loai"]
    truong = "loi_bac_si" if loai == "quyet_dinh_bac_si" else "mo_ta"
    if not Q.co_noi_dung(nn.get(truong)):
        return None, ["quyết định mới của bác sĩ phải kèm NGUYÊN VĂN lời bác sĩ (--loi-bac-si)"
                      if loai == "quyet_dinh_bac_si" else "lỗi hệ thống phải nêu hệ đã hỏng ở đâu (--mo-ta-loi)"]
    ma_loi = None
    if loai == "loi_he_thong":
        ma_loi = str(nn.get("ma_loi") or "").strip()
        if ma_loi not in LOI_HE_THONG:
            return None, ["lỗi hệ thống phải nêu CƠ CHẾ HỎNG (--ma-loi): "
                          + " | ".join(f"{k} {v[0]}" for k, v in LOI_HE_THONG.items())]
    pii = Q.quet_pii(nn.get(truong))
    if pii:
        return None, [f"nguyên nhân mở khoá nghi chứa định danh người bệnh: {'; '.join(pii[:2])}"]
    vd = str(capa.get("loai_van_de") or "").strip()
    if not vd:
        return None, [f"{capa.get('ma')} thiếu loai_van_de — không truy được lần mở khoá về loại vấn đề"]
    ra = {"loai": loai, truong: str(nn[truong]).strip(), "loai_van_de": vd, "capa": str(capa.get("ma"))}
    if ma_loi:
        ra["ma_loi"] = ma_loi
    return ra, []


def _sau_moc(luc: Any, moc: Optional[str] = None) -> Optional[bool]:
    """True/False = sau/trước mốc; None = không đọc được (kể cả thiếu múi giờ — không đoán) ⇒ «không đo được»."""
    try:
        t = dt.datetime.fromisoformat(str(luc).replace("Z", "+00:00"))
        m = dt.datetime.fromisoformat(str(moc or MOC_BIEN_PHAP).replace("Z", "+00:00"))
        return t >= m
    except (ValueError, TypeError):
        return None


def _nguyen_nhan_hop_le(nn: Any) -> bool:
    """Nguyên nhân ghi trong vết có đủ dạng để đếm (sửa tay sai dạng ⇒ coi như KHÔNG ghi — không đếm bừa)."""
    if not isinstance(nn, dict) or nn.get("loai") not in NGUYEN_NHAN_MO:
        return False
    if nn["loai"] == "loi_he_thong":
        return nn.get("ma_loi") in LOI_HE_THONG and Q.co_noi_dung(nn.get("mo_ta"))
    return Q.co_noi_dung(nn.get("loi_bac_si"))


def _khoa_truoc(sk: List[Dict[str, Any]], mo: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Lần GHI KHOÁ cuối của cùng khâu TRƯỚC sự kiện mở `mo` trong vết (theo stt): khoá mới, khoá phiên bản mới, khoá
    lại không đổi nội dung, chấm sống lại — mọi lần hệ cho nội dung này qua chuẩn khoá. Có KHOA_BI_PHA của khâu xen giữa
    (nội dung đổi sau khoá ngoài quy trình) hoặc không có lần khoá nào ⇒ None (không biết lỗi vào lúc nào)."""
    stt = mo.get("stt")
    if not isinstance(stt, int):
        return None
    khoa: Optional[Dict[str, Any]] = None
    for s in sorted((x for x in sk if isinstance(x.get("stt"), int)), key=lambda x: x["stt"]):
        if s["stt"] >= stt or s.get("doi_tuong") != mo.get("doi_tuong"):
            continue
        if s.get("loai") == "KHOA":
            khoa = s
        elif s.get("loai") == "KHOA_BI_PHA" and khoa is not None:
            khoa = None
    if khoa is None:
        return None
    return {"stt": khoa["stt"], "luc": khoa.get("luc"), "phien_ban": (khoa.get("chi_tiet") or {}).get("phien_ban")}


def lan_mo_khoa(qms_dir: Path) -> List[Dict[str, Any]]:
    """Mọi lần MỞ KHOÁ của một đề tài theo vết kiểm toán (chỉ đọc), kèm nguyên nhân: ghi lúc mở, hoặc phân loại hồi
    cứu (PHAN_LOAI_MO_KHOA — chỉ cho lần mở TRƯỚC khi có luật). Vết hỏng ⇒ ném lỗi (không đo được)."""
    ok, loi, _ = V.kiem_chuoi(qms_dir)
    if not ok:
        raise ValueError(f"vết kiểm toán hỏng: {loi[0]}")
    sk = V.doc(qms_dir)
    hoi_cuu = {int((s.get("chi_tiet") or {}).get("stt_mo")): (s.get("chi_tiet") or {}).get("nguyen_nhan")
               for s in sk if s.get("loai") == "PHAN_LOAI_MO_KHOA"
               and isinstance((s.get("chi_tiet") or {}).get("stt_mo"), int)}
    ra = []
    for s in sk:
        if s.get("loai") != "MO_KHOA":
            continue
        ct = s.get("chi_tiet") or {}
        sau = _sau_moc(s.get("luc"))
        nn = ct.get("nguyen_nhan")
        nguon = "luc_mo" if nn else None
        if not nn and sau is False and s.get("stt") in hoi_cuu:  # hồi cứu chỉ có hiệu lực cho lần mở TRƯỚC mốc
            nn, nguon = hoi_cuu[s["stt"]], "hoi_cuu"
        if nn and not _nguyen_nhan_hop_le(nn):
            nn, nguon = None, "sai_dang"
        ra.append({"stt": s.get("stt"), "luc": s.get("luc"), "gate": s.get("doi_tuong"), "capa": ct.get("capa"),
                   "nguyen_nhan": nn, "nguon_phan_loai": nguon, "sau_moc": sau, "khoa_truoc": _khoa_truoc(sk, s)})
    for x in ra:  # GẮN CƠ CHẾ (nối đuôi): chỉ nhận bản ghi hợp lệ, bản đầu tiên — sửa tay sai dạng ⇒ coi như chưa gắn
        x["gan_co_che"] = next((g for g in (_gan_hop_le(s, x) for s in sk if s.get("loai") == "GAN_CO_CHE") if g),
                               None)
    return ra


def _sau_hon(a: Any, b: Any) -> Optional[bool]:
    """a sau hẳn b? None = giờ không đọc được (không đoán)."""
    try:
        return (dt.datetime.fromisoformat(str(a).replace("Z", "+00:00"))
                > dt.datetime.fromisoformat(str(b).replace("Z", "+00:00")))
    except (ValueError, TypeError):
        return None


def _gan_hop_le(s: Dict[str, Any], lan: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Bản ghi GAN_CO_CHE `s` áp được cho lần mở `lan` không: đúng stt · lần mở sau mốc do lỗi hệ thống mã hứng LH-04 ·
    cơ chế đích có mốc biện pháp đúng sổ và SAU lần mở · có chốt máy + bằng chứng."""
    ct = s.get("chi_tiet") or {}
    nn = lan.get("nguyen_nhan") or {}
    ma, moc = ct.get("ma_loi"), ct.get("bien_phap_tu")
    if (ct.get("stt_mo") != lan.get("stt") or not lan.get("sau_moc") or nn.get("loai") != "loi_he_thong"
            or nn.get("ma_loi") != MA_HUNG or ma == MA_HUNG or moc not in BIEN_PHAP_TU.get(str(ma), [])
            or _sau_hon(moc, lan.get("luc")) is not True
            or not (isinstance(ct.get("chot"), list) and ct["chot"] and all(Q.co_noi_dung(c) for c in ct["chot"]))
            or not (isinstance(ct.get("bang_chung"), list) and ct["bang_chung"]
                    and all(Q.co_noi_dung(c) for c in ct["bang_chung"]))):
        return None
    return {"ma_loi": ma, "bien_phap_tu": moc, "stt_gan": s.get("stt"), "chot": ct["chot"],
            "bang_chung": ct["bang_chung"]}


def co_che_hieu_luc(lan: Dict[str, Any]) -> Optional[str]:
    """Cơ chế dùng để đánh giá một lần mở do lỗi hệ thống: mã đã gắn (nếu có) hoặc mã ghi lúc mở."""
    nn = lan.get("nguyen_nhan") or {}
    if nn.get("loai") != "loi_he_thong":
        return None
    return str((lan.get("gan_co_che") or {}).get("ma_loi") or nn.get("ma_loi"))


def gio_loi(lan: Dict[str, Any]) -> Tuple[Any, str]:
    """Thời điểm LỖI của một lần mở do lỗi hệ thống, để so với mốc biện pháp: cơ chế lọt khoá (LOI_LOT_KHOA) ⇒ giờ lần
    ghi khoá cuối của khâu trước lần mở (`khoa_truoc`, nguồn «khoa_truoc») khi đọc được và không sau giờ mở; còn lại ⇒
    giờ mở (nguồn «luc_mo»)."""
    kt = lan.get("khoa_truoc") or {}
    if co_che_hieu_luc(lan) in LOI_LOT_KHOA and _sau_hon(kt.get("luc"), lan.get("luc")) is False:
        return kt["luc"], "khoa_truoc"
    return lan.get("luc"), "luc_mo"


def danh_gia_dong_vong(lan: Dict[str, Any]) -> Dict[str, Any]:
    """Một lần mở do lỗi hệ thống sau mốc: biện pháp nào đã hiệu lực lúc LỖI xảy ra (⇒ biện pháp hỏng) và có biện pháp
    nào hiệu lực SAU lúc lỗi (⇒ đóng vòng). Lúc lỗi = `gio_loi` (lọt khoá: lần khoá cuối; còn lại: lần mở). Giờ không
    đọc được ⇒ `loi` (không bao giờ coi là đóng vòng)."""
    ma = co_che_hieu_luc(lan)
    moc_loi, nguon = gio_loi(lan)
    truoc, sau, loi = [], [], False
    for m in BIEN_PHAP_TU.get(str(ma), []):
        h = _sau_hon(m, moc_loi)
        if h is None:
            loi = True
        elif h:
            sau.append(m)
        else:
            truoc.append(m)
    return {"ma_loi": ma, "bien_phap_truoc": truoc, "bien_phap_sau": sau, "loi": loi, "gio_loi": moc_loi,
            "nguon_gio_loi": nguon,
            "dong_vong": bool(sau) and not loi}


def gan_co_che(qms_dir: Path, stt: int, ma_loi: str, chot: List[str], bang_chung: List[str],
               tac_nhan: Dict[str, str], *, goc: Optional[Path] = None, ghi: bool = False) -> Dict[str, Any]:
    """Gắn một lần mở do lỗi hệ thống mã hứng LH-04 (sau mốc) sang cơ chế ĐÃ có biện pháp dựng SAU lần mở — nối sự kiện
    GAN_CO_CHE, vết gốc giữ nguyên. Chốt máy phải là tệp có thật trong repo (biện pháp đã vào nhánh đang chạy)."""
    goc = Path(goc or Path(__file__).resolve().parents[1])
    lan = next((x for x in lan_mo_khoa(qms_dir) if x["stt"] == stt), None)
    if lan is None:
        raise ValueError(f"không có sự kiện MO_KHOA số {stt}")
    nn = lan["nguyen_nhan"] or {}
    if not lan["sau_moc"] or nn.get("loai") != "loi_he_thong" or nn.get("ma_loi") != MA_HUNG:
        raise ValueError(f"lần mở khoá số {stt} không phải lỗi hệ thống {MA_HUNG} sau mốc — chỉ mã hứng mới được gắn "
                         "cơ chế (mã đã có biện pháp: tăng cường bằng mốc mới trong BIEN_PHAP_TU)")
    if lan["gan_co_che"]:
        raise ValueError(f"lần mở khoá số {stt} đã gắn {lan['gan_co_che']['ma_loi']} — không gắn lại")
    moc_sau = [m for m in BIEN_PHAP_TU.get(ma_loi, []) if _sau_hon(m, lan["luc"]) is True]
    if ma_loi == MA_HUNG or not moc_sau:
        raise ValueError(f"{ma_loi} chưa có biện pháp hiệu lực SAU lần mở ({lan['luc']}) — dựng biện pháp, thêm mốc "
                         "vào BIEN_PHAP_TU qua PR có kiểm đột biến rồi mới gắn")
    chot = [str(c).strip() for c in chot if Q.co_noi_dung(c)]
    bang_chung = [str(b).strip() for b in bang_chung if Q.co_noi_dung(b)]
    thieu = [c for c in chot if not (goc / c).is_file()]
    if not chot or thieu:
        raise ValueError("chốt máy của biện pháp phải là tệp có thật trong repo"
                         + (f" — thiếu: {', '.join(thieu)}" if thieu else " (--chot)"))
    if not bang_chung:
        raise ValueError("thiếu bằng chứng biện pháp (--bang-chung pr:#… / commit:… / lenh:…)")
    ct = {"stt_mo": stt, "ma_loi_cu": MA_HUNG, "ma_loi": ma_loi, "bien_phap_tu": moc_sau[-1], "chot": chot,
          "bang_chung": bang_chung}
    if ghi:
        V.ghi_su_kien(qms_dir, "GAN_CO_CHE", str(lan["gate"]), tac_nhan,
                      f"gắn lần mở khoá số {stt} ({lan['gate']}, {lan['capa']}) từ {MA_HUNG} sang {ma_loi} — biện pháp "
                      f"hiệu lực từ {moc_sau[-1]}, sau lần mở {lan['luc']}", ct)
    return dict(ct, gate=lan["gate"], capa=lan["capa"], da_ghi=ghi)


def phan_loai_mo(qms_dir: Path, stt: int, nguyen_nhan: Dict[str, Any], tac_nhan: Dict[str, str], *,
                 ghi: bool = False) -> Dict[str, Any]:
    """Phân loại HỒI CỨU nguyên nhân một lần mở khoá cũ (trước luật bước 4) — chỉ khi lần đó chưa có nguyên nhân, chưa
    phân loại, và TRƯỚC mốc biện pháp (sau mốc mà thiếu nguyên nhân là lỗ phải báo, không được vá bằng hồi cứu)."""
    import capa as C  # noqa: PLC0415

    lan = next((x for x in lan_mo_khoa(qms_dir) if x["stt"] == stt), None)
    if lan is None:
        raise ValueError(f"không có sự kiện MO_KHOA số {stt}")
    if lan["nguyen_nhan"]:
        raise ValueError(f"lần mở khoá số {stt} đã có nguyên nhân ({lan['nguon_phan_loai']}) — không phân loại lại")
    if lan["sau_moc"] is not False:
        raise ValueError(f"lần mở khoá số {stt} không trước mốc biện pháp {MOC_BIEN_PHAP} — không phân loại hồi cứu")
    nn, loi = chuan_nguyen_nhan(nguyen_nhan, C.doc_capa(qms_dir, str(lan["capa"])))
    if loi:
        raise ValueError("; ".join(loi))
    if ghi:
        V.ghi_su_kien(qms_dir, "PHAN_LOAI_MO_KHOA", str(lan["gate"]), tac_nhan,
                      f"phân loại hồi cứu lần mở khoá số {stt} ({lan['gate']}, {lan['capa']}): "
                      f"{NGUYEN_NHAN_MO[nn['loai']]}" + (f" {nn['ma_loi']}" if nn.get("ma_loi") else "")
                      + f" (CAPA {nn['loai_van_de']})", {"stt_mo": stt, "nguyen_nhan": nn})
    return {"stt": stt, "gate": lan["gate"], "capa": lan["capa"], "nguyen_nhan": nn, "da_ghi": ghi}


def _de_tai_that(exports: Path) -> List[str]:
    """Đề tài THẬT có sổ/vết QMS (bỏ đề tài tự đánh dấu synthetic_test)."""
    ra = []
    for d in sorted(Path(exports).iterdir()) if Path(exports).is_dir() else []:
        if not (d / Q.THU_MUC_QMS / V.TEN_TEP).is_file():
            continue
        try:
            meta = Q.doc_json(d / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
        if str((meta or {}).get("study_kind", "")).strip().casefold() == "synthetic_test":
            continue
        ra.append(d.name)
    return ra


def hieu_luc(exports: Path, study: Optional[str] = None) -> Dict[str, Any]:
    """Hiệu lực biện pháp khoá (bước 4): đếm mọi lần mở khoá theo nguyên nhân, trước/sau mốc, trên MỌI đề tài thật
    (lỗi cùng loại tái diễn có thể ở đề tài khác). `study` chỉ lọc phần kết luận. Chỉ đọc."""
    lan: List[Dict[str, Any]] = []
    loi: List[str] = []
    for st in _de_tai_that(exports):
        try:
            lan += [dict(x, study=st) for x in lan_mo_khoa(Path(exports) / st / Q.THU_MUC_QMS)]
        except (OSError, ValueError) as exc:
            loi.append(f"{st}: {exc}")
    # «cùng loại» = cùng cơ chế hỏng (mã đã gắn nếu có), đếm theo CAPA trên mọi đề tài: {mã LH: {(đề tài, CAPA)}}
    theo_loai: Dict[str, Set[Tuple[str, str]]] = {}
    for x in lan:
        ma = co_che_hieu_luc(x)
        if ma:
            theo_loai.setdefault(ma, set()).add((x["study"], str(x["capa"])))
    xet = [x for x in lan if study is None or x["study"] == study]
    if study is not None and study not in _de_tai_that(exports):
        loi.append(f"{study}: không có vết kiểm toán QMS của đề tài thật")
    do: List[str] = []
    viec: List[str] = []
    dong_vong: List[str] = []
    for x in xet:
        nn = x["nguyen_nhan"] or {}
        nhan = f"{x['study']} {x['gate']} ({x['capa']}, {x['luc']})"
        if x["sau_moc"] is None:
            loi.append(f"{nhan}: thời điểm mở khoá không đọc được")
        elif x["sau_moc"] and not nn:
            hl = " hợp lệ" if x["nguon_phan_loai"] == "sai_dang" else ""
            do.append(f"{nhan}: mở khoá KHÔNG ghi nguyên nhân{hl} sau mốc biện pháp — không đo được hiệu lực "
                      "(fail-closed)")
        elif x["sau_moc"] and nn.get("loai") == "loi_he_thong":
            dv = danh_gia_dong_vong(x)
            ml = str(dv["ma_loi"])
            bp = LOI_HE_THONG.get(ml, ("?", "?"))
            # mã hứng LH-04 không phải MỘT cơ chế ⇒ hai lần LH-04 không phải «cùng loại»
            khac = [] if ml == MA_HUNG else sorted(c for c in theo_loai.get(ml, set())
                                                     if c != (x["study"], x["capa"]))
            lot = dv["nguon_gio_loi"] == "khoa_truoc"
            mo_dau = (f"{nhan}: mở khoá do LỖI HỆ THỐNG {MA_HUNG + '→' if x.get('gan_co_che') else ''}{ml} "
                      f"«{bp[0]}» — {nn.get('mo_ta')}"
                      + (f" · lỗi LỌT KHOÁ lúc {dv['gio_loi']} (lần khoá #{x['khoa_truoc']['stt']})" if lot else ""))
            tai = f" · TÁI DIỄN cùng loại (đã gặp: {', '.join(f'{a} {b}' for a, b in khac)})" if khac else ""
            moc_loi = "lần khoá lọt lỗi" if lot else "lần mở"
            if dv["loi"]:
                loi.append(f"{nhan}: mốc biện pháp của {ml} không đọc được")
            elif dv["dong_vong"]:
                dong_vong.append(mo_dau + tai + f" · ĐÃ ĐÓNG VÒNG: biện pháp «{bp[1]}» hiệu lực từ "
                                 f"{dv['bien_phap_sau'][0]} (sau {moc_loi}"
                                 + (f"; mốc tăng cường sau đó: {', '.join(dv['bien_phap_sau'])}" if lot else "") + ")"
                                 + (f"; {moc_loi} xảy ra khi biện pháp từ {dv['bien_phap_truoc'][-1]} đã hiệu lực ⇒ "
                                    "biện pháp đã được TĂNG CƯỜNG" if dv["bien_phap_truoc"] else ""))
            elif dv["bien_phap_truoc"]:
                do.append(mo_dau + tai + f" ⇒ biện pháp «{bp[1]}» đã hiệu lực từ {dv['bien_phap_truoc'][-1]} mà vẫn "
                          f"xảy ra ({moc_loi} {dv['gio_loi']}): CHƯA hiệu lực — tăng cường biện pháp (thêm mốc mới vào "
                          "BIEN_PHAP_TU qua PR có kiểm đột biến)")
            else:
                do.append(mo_dau + tai + f" ⇒ chưa có biện pháp hiệu lực sau {moc_loi} — dựng biện pháp (chốt máy + "
                          "kiểm đột biến), khai cơ chế + mốc ở LOI_HE_THONG/BIEN_PHAP_TU rồi "
                          f"`so_khoa.py gan-co-che --study {x['study']} --stt {x['stt']} …`")
        elif not x["sau_moc"] and not nn:
            viec.append(f"{nhan}: lần mở khoá trước mốc chưa phân loại nguyên nhân"
                        + (" (nguyên nhân ghi sai dạng)" if x["nguon_phan_loai"] == "sai_dang" else "")
                        + f" — `so_khoa.py phan-loai-mo --study {x['study']} --stt {x['stt']} …`")
    def _dem(ds: List[Dict[str, Any]]) -> Dict[str, int]:
        d = {k: 0 for k in (*NGUYEN_NHAN_MO, "chua_phan_loai")}
        for x in ds:
            d[(x["nguyen_nhan"] or {}).get("loai") or "chua_phan_loai"] += 1
        return d
    truoc = [x for x in xet if x["sau_moc"] is False]
    sau = [x for x in xet if x["sau_moc"]]
    ket = "KHONG_DO" if loi else ("KHONG_DAT" if do else "DAT")
    dem_sau = _dem(sau)
    return {"moc": MOC_BIEN_PHAP, "study": study, "ket": ket,
            "chi_tieu": ("mọi lần mở khoá do lỗi hệ thống sau mốc phải ĐÓNG VÒNG (cơ chế có biện pháp hiệu lực SAU lần "
                         "mở); xảy ra khi biện pháp đã hiệu lực ⇒ 🔴 tới khi tăng cường; "
                         "mở không ghi nguyên nhân ⇒ 🔴"),
            # chỉ tiêu nguyên văn của bác sĩ LUÔN in kèm số thật — đóng vòng không xoá được lần lỗi đã xảy ra
            "chi_tieu_goc": {"mo_ta": CHI_TIEU_GOC, "thuc_te": dem_sau["loi_he_thong"],
                             "dat": dem_sau["loi_he_thong"] == 0 and dem_sau["chua_phan_loai"] == 0},
            "da_dong_vong": dong_vong,
            "truoc_moc": _dem(truoc), "sau_moc": dem_sau,
            "theo_co_che": {k: sorted(f"{a} {b}" for a, b in v) for k, v in sorted(theo_loai.items())},
            "lap_lai_cung_loai": {k: sorted(f"{a} {b}" for a, b in v) for k, v in sorted(theo_loai.items())
                                  if len(v) > 1 and k != MA_HUNG},
            "do": do, "viec_he": viec, "loi": loi, "lan": xet}


# ── TẦN SUẤT & NGUYÊN NHÂN GỐC MỞ KHOÁ (16/12/2026) ──────────────────────────────────────────────────────────────
# Vấn đề bác sĩ giao 16/12/2026: «khoá cổng chưa ổn định — cổng bị khoá rồi mở lại liên tục». `hieu-luc` đo ĐÓNG VÒNG
# theo cơ chế LH (ai quyết, biện pháp nào); phép đo này trả lời câu khác: mỗi lần mở do NHÓM NGUYÊN NHÂN GỐC nào (chuẩn
# đổi · lỗi nội dung lọt khoá · sửa sau khoá · khác), ở cổng nào, khoá được bao lâu thì bị mở, sửa mất bao lâu, và cổng
# nào bị mở lặp. Chỉ đọc vết kiểm toán + CAPA + sổ phân nhóm `config/nhom_nguyen_nhan_mo_khoa.json`; không ghi gì.
TEP_NHOM_MO = Q.BASE / "config" / "nhom_nguyen_nhan_mo_khoa.json"
SCHEMA_NHOM_MO = "nhom_nguyen_nhan_mo_khoa/v1"
CHUA_PHAN_LOAI = "chua_phan_loai"
CUA_SO_MO_LAP_GIO = 7 * 24  # cùng cổng bị mở lại trong 7 ngày sau lần khoá trước ⇒ «mở lặp»
MA_THOAT_TAN_SUAT = {"DO_DU": 0, "THIEU": 2}


def doc_nhom_mo(tep: Path = TEP_NHOM_MO) -> Dict[str, Any]:
    """Sổ phân nhóm nguyên nhân mở khoá; sai lược đồ/nhóm lạ ⇒ ValueError (không đo bừa)."""
    du = json.loads(Path(tep).read_text(encoding="utf-8"))
    if not isinstance(du, dict) or du.get("schema") != SCHEMA_NHOM_MO:
        raise ValueError(f"{Path(tep).name}: lược đồ phải là {SCHEMA_NHOM_MO}")
    nhom = du.get("nhom")
    if not isinstance(nhom, dict) or not nhom:
        raise ValueError(f"{Path(tep).name}: thiếu danh mục «nhom»")
    for ma, n in (du.get("theo_ma_loi") or {}).items():
        if n not in nhom or ma not in LOI_HE_THONG:
            raise ValueError(f"{Path(tep).name}: theo_ma_loi {ma} → {n} không hợp lệ")
    for i, h in enumerate(du.get("hoi_cuu") or [], 1):
        if not isinstance(h, dict) or h.get("nhom") not in nhom or not all(
                Q.co_noi_dung(h.get(k)) for k in ("study", "capa", "truong", "can_cu")):
            raise ValueError(f"{Path(tep).name}: hoi_cuu[{i}] thiếu study/capa/truong/can_cu hoặc nhóm lạ")
    return du


def _van_ban_truong(capa: Dict[str, Any], truong: str) -> str:
    """Mọi chuỗi trong trường `truong` của CAPA (đệ quy), gộp khoảng trắng — để khớp nguyên văn căn cứ."""
    return re.sub(r"\s+", " ", " ".join(_chuoi_trong(capa.get(truong))))


def phan_nhom(lan: Dict[str, Any], study: str, so_nhom: Dict[str, Any],
              doc_capa_fn: Callable[[str], Dict[str, Any]]) -> Dict[str, Any]:
    """Nhóm nguyên nhân gốc của MỘT lần mở (xem thứ tự ưu tiên ở sổ). Trả {nhom, nguon, ghi_chu}."""
    nhom_hop_le = so_nhom["nhom"]
    khai = lan.get("nhom_mo")
    if khai in nhom_hop_le:
        return {"nhom": khai, "nguon": "khai_luc_mo", "ghi_chu": ""}
    for h in so_nhom.get("hoi_cuu") or []:
        if h["study"] != study or h["capa"] != lan.get("capa"):
            continue
        try:
            vb = _van_ban_truong(doc_capa_fn(str(lan.get("capa"))), str(h["truong"]))
        except (OSError, ValueError) as exc:
            return {"nhom": CHUA_PHAN_LOAI, "nguon": "hoi_cuu_khong_doc_duoc",
                    "ghi_chu": f"không đọc được {lan.get('capa')}: {exc}"}
        if re.sub(r"\s+", " ", str(h["can_cu"]).strip()) in vb:
            return {"nhom": h["nhom"], "nguon": "hoi_cuu", "ghi_chu": str(h.get("ghi_chu") or "")}
        return {"nhom": CHUA_PHAN_LOAI, "nguon": "hoi_cuu_lech_can_cu",
                "ghi_chu": f"căn cứ hồi cứu không có nguyên văn trong {lan.get('capa')}.{h['truong']}"}
    ma = co_che_hieu_luc(lan)
    n = (so_nhom.get("theo_ma_loi") or {}).get(str(ma)) if ma else None
    if n:
        return {"nhom": n, "nguon": f"ma_loi:{ma}", "ghi_chu": ""}
    return {"nhom": CHUA_PHAN_LOAI, "nguon": None,
            "ghi_chu": "chưa có nhóm: khai `--nhom-mo` lúc mở hoặc thêm mục hồi cứu có căn cứ nguyên văn"}


def _gio_giua(a: Any, b: Any) -> Optional[float]:
    """Số giờ từ a đến b (None khi giờ không đọc được — không đoán)."""
    try:
        ta = dt.datetime.fromisoformat(str(a).replace("Z", "+00:00"))
        tb = dt.datetime.fromisoformat(str(b).replace("Z", "+00:00"))
        return round((tb - ta).total_seconds() / 3600, 1)
    except (ValueError, TypeError):
        return None


def _trung_vi(ds: Sequence[float]) -> Optional[float]:
    s = sorted(ds)
    if not s:
        return None
    m = len(s) // 2
    return round(s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2, 1)


def doi_noi_dung_sau_mo(e_cong: Any, capa: Any, luc_mo: str) -> Optional[bool]:
    """Lần mở cổng theo `capa` lúc `luc_mo` có SINH phiên bản mới không (16/12/2026 — đo «mở thừa»).

    True  — sổ có phiên bản gắn đúng CAPA đó; hoặc (sổ cũ, phiên bản lưu hồi cứu không gắn CAPA) phiên bản ĐẦU TIÊN khoá
            sau lần mở không gắn CAPA nào — coi là có đổi (đếm thận trọng: không bao giờ gán «thừa» khi chưa chắc).
    False — cổng đã KHOÁ LẠI sau lần mở mà không có phiên bản nào của lần mở đó ⇒ nội dung không đổi ⇒ MỞ THỪA (đo
            16/12/2026: 4/29 lần, đều là G1/G3 mở «kéo theo» chuẩn G0 đổi ở CAPA-20261209-01, và buộc bác sĩ «cho qua»
            3 lần lúc khoá lại).
    None  — đang mở theo chính lần đó, hoặc sổ không đủ để kết luận («không đo được» không bao giờ là «không thừa»)."""
    if not isinstance(e_cong, dict):
        return None
    if e_cong.get("mo_boi_capa") == capa and str(e_cong.get("mo_luc") or "") >= str(luc_mo):
        return None
    pb = [v for v in e_cong.get("phien_ban") or [] if isinstance(v, dict)]
    if any(v.get("capa") == capa for v in pb):
        return True
    # khoá SAU lần mở = khoa_luc > luc_mo (chặt): phiên bản khoá cùng giây với lần mở là phiên bản ĐANG KHOÁ bị mở
    sau = sorted((v for v in pb if str(v.get("khoa_luc") or "") > str(luc_mo)), key=lambda v: str(v["khoa_luc"]))
    if sau:
        return sau[0].get("capa") is None
    kl = str(e_cong.get("khoa_luc") or "")
    if kl and kl > str(luc_mo) and not e_cong.get("mo_boi_capa"):
        return False
    return None


def tan_suat_de_tai(qms_dir: Path, study: str, so_nhom: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Mỗi lần mở khoá của một đề tài kèm nhóm nguyên nhân gốc + khoảng cách khoá→mở + thời gian sửa (chỉ đọc)."""
    import capa as C  # noqa: PLC0415

    sk = V.doc(qms_dir)
    lan = lan_mo_khoa(qms_dir)  # vết hỏng ⇒ ValueError
    nhom_khai = {s.get("stt"): (s.get("chi_tiet") or {}).get("nhom_mo") for s in sk if s.get("loai") == "MO_KHOA"}
    try:
        cong_so = (doc_so(qms_dir).get("cong") or {}) if tep_so(qms_dir).is_file() else {}
    except (OSError, ValueError):
        cong_so = {}  # sổ hỏng ⇒ «mở thừa» không đo được (None), không bao giờ là «không thừa»
    ra = []
    for x in lan:
        x = dict(x, nhom_mo=nhom_khai.get(x["stt"]))
        pn = phan_nhom(x, study, so_nhom, lambda ma: C.doc_capa(qms_dir, ma))
        khoa_truoc = [s for s in sk if s.get("loai") == "KHOA" and s.get("doi_tuong") == x["gate"]
                      and isinstance(s.get("stt"), int) and s["stt"] < int(x["stt"])]
        khoa_sau = [s for s in sk if s.get("loai") == "KHOA" and s.get("doi_tuong") == x["gate"]
                    and isinstance(s.get("stt"), int) and s["stt"] > int(x["stt"])]
        kt = khoa_truoc[-1] if khoa_truoc else None
        ks = khoa_sau[0] if khoa_sau else None
        ra.append({"study": study, "stt": x["stt"], "luc": x["luc"], "gate": x["gate"], "capa": x["capa"],
                   "ai_quyet": (x.get("nguyen_nhan") or {}).get("loai"),
                   "ma_loi": co_che_hieu_luc(x), **pn,
                   "khoa_truoc_luc": kt.get("luc") if kt else None,
                   "gio_khoa_den_mo": _gio_giua(kt.get("luc"), x["luc"]) if kt else None,
                   "khoa_lai_luc": ks.get("luc") if ks else None,
                   "gio_sua": _gio_giua(x["luc"], ks.get("luc")) if ks else None,
                   "doi_noi_dung": doi_noi_dung_sau_mo(cong_so.get(x["gate"]), x["capa"], x["luc"])})
    return ra


def tan_suat(exports: Path, study: Optional[str] = None, tep_nhom: Path = TEP_NHOM_MO) -> Dict[str, Any]:
    """Tần suất và nguyên nhân gốc mở khoá trên mọi đề tài thật (hoặc một đề tài). Chỉ đọc.

    `ket`: DO_DU khi mọi lần mở đã có nhóm và khoảng cách khoá→mở; THIEU khi còn lần mở chưa phân nhóm, không tìm được
    lần khoá trước, hay vết/sổ không đọc được — «không đo được» không bao giờ là «đã đo đủ»."""
    loi: List[str] = []
    try:
        so_nhom = doc_nhom_mo(tep_nhom)
    except (OSError, ValueError) as exc:
        return {"ket": "THIEU", "loi": [f"sổ phân nhóm: {exc}"], "lan": [], "study": study}
    de_tai = [s for s in _de_tai_that(exports) if study is None or s == study]
    if study is not None and not de_tai:
        loi.append(f"{study}: không có vết kiểm toán QMS của đề tài thật")
    lan: List[Dict[str, Any]] = []
    for st in de_tai:
        try:
            lan += tan_suat_de_tai(Path(exports) / st / Q.THU_MUC_QMS, st, so_nhom)
        except (OSError, ValueError) as exc:
            loi.append(f"{st}: {exc}")
    theo_nhom: Dict[str, Dict[str, Any]] = {}
    for n in [*so_nhom["nhom"], CHUA_PHAN_LOAI]:
        ds = [x for x in lan if x["nhom"] == n]
        if not ds and n == CHUA_PHAN_LOAI:
            continue
        kc = [x["gio_khoa_den_mo"] for x in ds if x["gio_khoa_den_mo"] is not None]
        sua = [x["gio_sua"] for x in ds if x["gio_sua"] is not None]
        theo_nhom[n] = {"so_lan": len(ds), "ty_le": round(100 * len(ds) / len(lan), 1) if lan else 0.0,
                        "so_capa": len({(x["study"], x["capa"]) for x in ds}),
                        "cong": sorted({str(x["gate"]) for x in ds},
                                       key=lambda g: int(g[1:]) if g[1:].isdigit() else 99),
                        "gio_khoa_den_mo": {"trung_vi": _trung_vi(kc), "nho_nhat": min(kc) if kc else None,
                                            "lon_nhat": max(kc) if kc else None},
                        "gio_sua_trung_vi": _trung_vi(sua)}
    theo_cong: Dict[str, Dict[str, int]] = {}
    for x in lan:
        theo_cong.setdefault(str(x["gate"]), {}).setdefault(x["nhom"], 0)
        theo_cong[str(x["gate"])][x["nhom"]] += 1
    mo_lap = [f"{x['study']} {x['gate']} mở lúc {x['luc']} chỉ {x['gio_khoa_den_mo']} giờ sau lần khoá trước "
              f"({x['khoa_truoc_luc']}) — {x['capa']}, nhóm {x['nhom']}"
              for x in lan if x["gio_khoa_den_mo"] is not None and x["gio_khoa_den_mo"] <= CUA_SO_MO_LAP_GIO]
    # «đợt mở» = cùng đề tài + cùng CAPA (một quyết định mở nhiều cổng cùng lúc là MỘT sự kiện gốc)
    dot: Dict[Tuple[str, str], List[str]] = {}
    for x in lan:
        dot.setdefault((x["study"], str(x["capa"])), []).append(str(x["gate"]))
    # cùng mã CAPA ở nhiều đề tài CHỈ là một nguyên nhân gốc chung khi cùng nhóm (mã CAPA đánh theo ngày, trùng tình cờ)
    lien_de_tai: Dict[str, Set[str]] = {}
    nhom_dot = {(x["study"], str(x["capa"])): x["nhom"] for x in lan}
    for (st, ma), _ in dot.items():
        lien_de_tai.setdefault(f"{ma} · {nhom_dot[(st, ma)]}", set()).add(st)
    mo_thua = [f"{x['study']} {x['gate']} mở lúc {x['luc']} theo {x['capa']} (nhóm {x['nhom']}) — khoá lại KHÔNG sinh "
               "phiên bản mới: nội dung không đổi"
               for x in lan if x.get("doi_noi_dung") is False]
    thieu = [f"{x['study']} {x['gate']} (stt {x['stt']}, {x['capa']}): {x['ghi_chu'] or 'chưa phân nhóm'}"
             for x in lan if x["nhom"] == CHUA_PHAN_LOAI]
    thieu += [f"{x['study']} {x['gate']} (stt {x['stt']}, {x['capa']}): không tìm được lần KHOA trước lần mở"
              for x in lan if x["gio_khoa_den_mo"] is None]
    ket = "THIEU" if (loi or thieu) else "DO_DU"
    return {"study": study, "ket": ket, "tong_lan_mo": len(lan), "so_dot_mo": len(dot),
            "theo_nhom": theo_nhom, "theo_cong": theo_cong,
            "capa_lien_de_tai": {ma: sorted(v) for ma, v in sorted(lien_de_tai.items()) if len(v) > 1},
            "mo_lap": mo_lap, "cua_so_mo_lap_gio": CUA_SO_MO_LAP_GIO, "mo_thua": mo_thua,
            "thieu": thieu, "loi": loi, "lan": lan,
            "nhom_mo_ta": so_nhom["nhom"]}


def _in_tan_suat(kq: Dict[str, Any]) -> None:
    nhan = {"DO_DU": "🟢 ĐO ĐỦ", "THIEU": "⚪ CHƯA ĐO ĐỦ"}[kq["ket"]]
    print(f"{nhan} — tần suất & nguyên nhân gốc mở khoá" + (f" · đề tài {kq['study']}" if kq.get("study") else "")
          + f": {kq.get('tong_lan_mo', 0)} lần mở cổng trong {kq.get('so_dot_mo', 0)} đợt (đề tài × CAPA)")
    mt = kq.get("nhom_mo_ta") or {}
    for n, v in (kq.get("theo_nhom") or {}).items():
        kc = v["gio_khoa_den_mo"]
        print(f"  · {n} ({mt.get(n, 'chưa phân nhóm')}): {v['so_lan']} lần ({v['ty_le']}%) · {v['so_capa']} CAPA · "
              f"cổng {', '.join(v['cong']) or '—'} · khoá→mở trung vị {kc['trung_vi']} giờ "
              f"(ngắn nhất {kc['nho_nhat']}, dài nhất {kc['lon_nhat']}) · sửa trung vị {v['gio_sua_trung_vi']} giờ")
    for g, d in sorted((kq.get("theo_cong") or {}).items(), key=lambda t: int(t[0][1:]) if t[0][1:].isdigit() else 99):
        print(f"  {g}: " + ", ".join(f"{n} {c}" for n, c in sorted(d.items())))
    for ma, ds in (kq.get("capa_lien_de_tai") or {}).items():
        print(f"  ⇄ {ma}: cùng mã CAPA, cùng nhóm ở {len(ds)} đề tài: {', '.join(ds)}")
    print(f"  Mở lặp (≤ {kq.get('cua_so_mo_lap_gio')} giờ sau lần khoá trước): {len(kq.get('mo_lap') or [])} lần")
    for x in kq.get("mo_lap") or []:
        print(f"    ↻ {x}")
    print(f"  Mở thừa (khoá lại không sinh phiên bản mới — nội dung không đổi): {len(kq.get('mo_thua') or [])} lần")
    for x in kq.get("mo_thua") or []:
        print(f"    ∅ {x}")
    for x in kq.get("thieu") or []:
        print(f"  ⚪ {x}")
    for x in kq.get("loi") or []:
        print(f"  ⚪ {x}")


def luu_tru(qms_dir: Path, out_dir: Path, tac_nhan: Dict[str, str], *, ghi: bool = False) -> Dict[str, Any]:
    """Chuyển sổ cũ: mục chưa có `phien_ban` ⇒ lập v1 + bản lưu bất biến (tệp làm việc nếu còn đúng dấu khoá, không
    thì lịch sử git). Trả {viec, khong_duoc}."""
    so = copy.deepcopy(doc_so(qms_dir))
    viec: List[str] = []
    khong: List[str] = []
    for gate in Q.CONG:
        e = (so.get("cong") or {}).get(gate)
        if not isinstance(e, dict) or e.get("phien_ban"):
            continue
        rec, nguon = _luu_phien_ban_dang_khoa(qms_dir, out_dir, gate, e, ghi=ghi)
        if rec is None:
            khong.append(f"{gate}: {nguon}")
            continue
        viec.append(f"{gate}: lưu bản bất biến v1 (nguồn {nguon})")
        if ghi:
            e.update({"phien_ban_hien_hanh": 1, "phien_ban": [rec]})
            e.setdefault("ban_nhap", ({"so": 2, "capa": e["mo_boi_capa"], "mo_luc": e.get("mo_luc"), "ly_do": None}
                                      if e.get("mo_boi_capa") else None))
            so["schema"] = SCHEMA
            _luu_so(qms_dir, so, "LUU_TRU_PHIEN_BAN", gate, tac_nhan,
                    f"{gate}: chuyển sổ sang phiên bản — lưu bản bất biến v1 của phiên bản đang khoá (nguồn {nguon})",
                    {"phien_ban": 1, "nguon": nguon})
    return {"viec": viec, "khong_duoc": khong, "da_ghi": ghi}


def thuong_nguon_moi_hon(out_dir: Path, gate: str, luc: Any) -> List[str]:
    """Cổng thượng nguồn (`pipeline_freshness.GATE_DEPS`) có checkpoint sinh SAU mốc đo căn cứ `luc` của `gate` — chuẩn
    khoá đã đo trên thượng nguồn cũ. Mốc không đọc được ⇒ mọi thượng nguồn đang có (đo lại, không đoán là còn hợp)."""
    import pipeline_freshness as PF  # noqa: PLC0415 — PF import lười so_khoa; tránh vòng import lúc nạp mô-đun

    moc = PF._moc_utc(luc)
    ra = []
    for d in PF.GATE_DEPS.get(gate, []):
        m = PF.checkpoint_mtime(Path(out_dir), d)
        if m is not None and (moc is None or m > moc + 1.0):
            ra.append(d)
    return ra


def ghi_can_cu(qms_dir: Path, out_dir: Path, study: str, tac_nhan: Dict[str, str], *, cong: Sequence[str] = (),
               ghi: bool = False, bo_may: Optional[Dict[str, Any]] = None, meta: Optional[Dict[str, Any]] = None,
               chuan: Optional[ChuanKhoa] = None) -> Dict[str, Any]:
    """Ghi MỐC căn cứ cho phiên bản ĐANG KHOÁ chưa có căn cứ (khoá trước 21/12/2026), có căn cứ đã đổi sau khoá, hoặc có
    cổng thượng nguồn sinh lại sau lần đo (22/12/2026 — cổng khoá không sinh lại được, độ tươi tính theo lần đo lại).

    Chỉ ghi khi đo lại chuẩn khoá trên căn cứ HIỆN TẠI ra DAT — mốc là «căn cứ này đã được đo và đạt», không phải chép
    trạng thái. Không ghi khi: khâu đang mở bởi CAPA (căn cứ ghi khi khoá phiên bản mới), nội dung lệch dấu khoá (khoá
    đã bị phá — xử lý bằng CAPA), chuẩn khoá không DAT (mở CAPA, sửa tại nguồn). Mốc bổ sung mang `bo_sung: true` —
    không phủ thay đổi căn cứ trước mốc. Không đổi nội dung khoá, không mở khoá. Trả {viec, bo_qua, da_ghi}."""
    so = copy.deepcopy(doc_so(qms_dir))
    cham = chuan if chuan is not None else chuan_khoa_that
    dem: Dict[str, Any] = {}
    viec: List[Tuple[str, Any, Dict[str, Any], str]] = []
    bo_qua: List[str] = []
    for gate in Q.CONG:
        e = (so.get("cong") or {}).get(gate)
        if (cong and gate not in cong) or not isinstance(e, dict):
            continue
        cur = _phien_ban_hien_hanh(e)
        if cur is None:
            bo_qua.append(f"{gate}: mục sổ chưa có phiên bản (sổ cũ) — chạy `luu-tru --ghi` trước")
            continue
        if e.get("mo_boi_capa"):
            bo_qua.append(f"{gate}: đang mở bởi {e['mo_boi_capa']} — căn cứ ghi khi khoá phiên bản mới")
            continue
        if noi_dung_khoa(out_dir, gate, meta)[0] != e.get("bam"):
            bo_qua.append(f"{gate}: nội dung lệch dấu khoá (khoá bị phá) — không ghi căn cứ; xử lý bằng CAPA")
            continue
        cc = cur.get("can_cu")
        moi_hon = thuong_nguon_moi_hon(out_dir, gate, cc.get("luc")) if isinstance(cc, dict) else []
        if isinstance(cc, dict) and (cc.get("tep") or {}) == tep_can_cu(out_dir, gate) and not moi_hon:
            continue
        try:
            kq = cham(study, gate, out_dir, capa_mo=None, meta=meta, dem=dem)
        except Exception as exc:  # noqa: BLE001 — không đo được chuẩn khoá ≠ đạt
            kq = {"ket": "CHUA_DO", "do": [], "chua_do": [f"không đo được chuẩn khoá: {type(exc).__name__}: "
                                                            f"{str(exc)[:160]}"]}
        if kq.get("ket") != "DAT":
            bo_qua.append(f"{gate} v{cur.get('so')}: chuẩn khoá trên căn cứ hiện tại {kq.get('ket')} — KHÔNG ghi mốc; "
                          f"mở CAPA, sửa tại nguồn: {_tom_chuan(kq)}")
            continue
        kieu = ("bổ sung cho phiên bản khoá trước 21/12/2026" if not isinstance(cc, dict) else
                f"đo lại sau khi thượng nguồn sinh lại ({', '.join(moi_hon)})" if moi_hon else
                "đo lại sau khi căn cứ đổi")
        moi = can_cu_khoa(out_dir, gate, chuan=kq, bo_may=bo_may, bo_sung=True)
        _dat_can_cu(cur, moi)
        viec.append((gate, cur.get("so"), moi, kieu))
    if ghi:
        for gate, so_pb, moi, kieu in viec:
            _luu_so(qms_dir, so, "GHI_CAN_CU_KHOA", gate, tac_nhan,
                    f"{gate} v{so_pb}: ghi mốc căn cứ đo ({kieu}) — chuẩn khoá đo lại trên căn cứ hiện tại DAT; mốc "
                    "không phủ thay đổi căn cứ trước thời điểm này",
                    {"phien_ban": so_pb, "kieu": kieu, "tep": moi["tep"], "bam_chuan": (moi.get("chuan") or {}).get(
                        "bam"), "bo_may": moi.get("bo_may")})
    return {"viec": [(g, n, k) for g, n, _, k in viec], "bo_qua": bo_qua, "da_ghi": ghi}


def _them_nguyen_nhan(p: argparse.ArgumentParser) -> None:
    p.add_argument("--nguyen-nhan", required=True, choices=list(NGUYEN_NHAN_MO),
                   help="quyet_dinh_bac_si (kèm --loi-bac-si nguyên văn) | loi_he_thong (kèm --mo-ta-loi)")
    p.add_argument("--loi-bac-si", default=None, help="NGUYÊN VĂN lời bác sĩ (khi nguyên nhân là quyết định bác sĩ)")
    p.add_argument("--ma-loi", default=None, choices=list(LOI_HE_THONG),
                   help="cơ chế hỏng (khi nguyên nhân là lỗi hệ thống): "
                   + "; ".join(f"{k} {v[0]}" for k, v in LOI_HE_THONG.items()))
    p.add_argument("--mo-ta-loi", default=None, help="hệ đã hỏng ở đâu (khi nguyên nhân là lỗi hệ thống)")


def _nguyen_nhan_cli(a: argparse.Namespace) -> Dict[str, Any]:
    return {"loai": a.nguyen_nhan, "loi_bac_si": a.loi_bac_si, "mo_ta": a.mo_ta_loi, "ma_loi": a.ma_loi}


def _in_hieu_luc(kq: Dict[str, Any]) -> None:
    nhan = {"DAT": "🟢 ĐẠT", "KHONG_DAT": "🔴 KHÔNG ĐẠT", "KHONG_DO": "⚪ KHÔNG ĐO ĐƯỢC"}[kq["ket"]]
    t, s = kq["truoc_moc"], kq["sau_moc"]
    print(f"{nhan} — chỉ tiêu: {kq['chi_tieu']} (mốc {kq['moc']})"
          + (f" · đề tài {kq['study']}" if kq["study"] else ""))
    print(f"  Sau mốc : {s['loi_he_thong']} lỗi hệ thống · {s['quyet_dinh_bac_si']} quyết định bác sĩ · "
          f"{s['chua_phan_loai']} không ghi nguyên nhân")
    print(f"  Trước mốc (đường nền): {t['loi_he_thong']} lỗi hệ thống · {t['quyet_dinh_bac_si']} quyết định bác sĩ · "
          f"{t['chua_phan_loai']} chưa phân loại")
    g = kq["chi_tieu_goc"]
    print(f"  Chỉ tiêu gốc «{g['mo_ta']}»: thực tế {g['thuc_te']} lần — {'đạt' if g['dat'] else 'KHÔNG đạt'} "
          "(in để minh bạch; đóng vòng không xoá lần lỗi đã xảy ra)")
    for k, v in kq["theo_co_che"].items():
        mo_ta, bp = LOI_HE_THONG.get(k, ("?", "?"))
        print(f"  {'↻' if len(v) > 1 else '·'} {k} «{mo_ta}»: {len(v)} CAPA ({', '.join(v)}) — biện pháp: {bp}")
    for x in kq["da_dong_vong"]:
        print(f"  ✅ {x}")
    for x in kq["do"]:
        print(f"  🔴 {x}")
    for x in kq["viec_he"]:
        print(f"  🤖 {x}")
    for x in kq["loi"]:
        print(f"  ⚪ {x}")


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Sổ khoá khâu nghiên cứu (Locking).")
    sub = ap.add_subparsers(dest="viec", required=True)
    p = sub.add_parser("kiem")
    p.add_argument("--study", required=True)
    p = sub.add_parser("chup")
    p.add_argument("--study", required=True)
    p.add_argument("--ghi", action="store_true")
    p.add_argument("--vai", default="he_thong", choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", default="so_khoa")
    p = sub.add_parser("mo", aliases=["mo-phien-ban"], help="mở PHIÊN BẢN MỚI v(N+1) theo CAPA; vN giữ nguyên")
    p.add_argument("--study", required=True)
    p.add_argument("--cong", required=True)
    p.add_argument("--capa", required=True)
    p.add_argument("--ly-do", required=True)
    p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", required=True)
    _them_nguyen_nhan(p)
    p.add_argument("--nhom-mo", required=True,
                   help="nhóm nguyên nhân GỐC (chuan_doi | loi_noi_dung | sua_sau_khoa | khac) — bắt buộc từ "
                        "16/12/2026: không khai thì chốt «mở vì chuẩn đổi» bị vòng qua và tan-suat phải hồi cứu")
    p.add_argument("--dot", default=None,
                   help="mã đợt chuẩn (config/dot_chuan_cong.json) — BẮT BUỘC khi --nhom-mo chuan_doi; chỉ mở khi "
                        "phép đo của đợt trên bản lưu phiên bản đang khoá ra KHÔNG ĐẠT")
    p = sub.add_parser("phan-loai-mo", help="phân loại HỒI CỨU nguyên nhân một lần mở khoá cũ (trước luật bước 4)")
    p.add_argument("--study", required=True)
    p.add_argument("--stt", type=int, required=True, help="số thứ tự sự kiện MO_KHOA trong vết kiểm toán")
    p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", required=True)
    p.add_argument("--ghi", action="store_true")
    _them_nguyen_nhan(p)
    p = sub.add_parser("gan-co-che", help="gắn lần mở LH-04 (sau mốc) sang cơ chế đã có biện pháp dựng sau lần mở")
    p.add_argument("--study", required=True)
    p.add_argument("--stt", type=int, required=True, help="số thứ tự sự kiện MO_KHOA trong vết kiểm toán")
    p.add_argument("--ma-loi", required=True, choices=[k for k in BIEN_PHAP_TU if k != MA_HUNG])
    p.add_argument("--chot", action="append", default=[], help="tệp chốt máy của biện pháp (lặp được)")
    p.add_argument("--bang-chung", action="append", default=[], help="pr:#… / commit:… / lenh:… (lặp được)")
    p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", required=True)
    p.add_argument("--ghi", action="store_true")
    p = sub.add_parser("hieu-luc", help="hiệu lực biện pháp khoá: mở khoá theo nguyên nhân, trước/sau mốc (chỉ đọc)")
    p.add_argument("--study", default=None, help="chỉ kết luận cho đề tài này (vẫn đếm tái diễn trên mọi đề tài)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("tan-suat", help="tần suất + nhóm nguyên nhân gốc mở khoá, khoảng cách khoá→mở (chỉ đọc)")
    p.add_argument("--study", default=None, help="chỉ một đề tài (mặc định: mọi đề tài thật)")
    p.add_argument("--exports", default=None, help="thư mục exports có QMS (mặc định: exports của repo này)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("luu-tru", help="chuyển sổ cũ: lưu bản bất biến cho phiên bản đang khoá")
    p.add_argument("--study", required=True)
    p.add_argument("--ghi", action="store_true")
    p.add_argument("--vai", default="he_thong", choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", default="so_khoa")
    p = sub.add_parser("phien-ban", help="lịch sử phiên bản từng cổng + tình trạng bản lưu")
    p.add_argument("--study", required=True)
    p = sub.add_parser("ghi-can-cu", help="đo lại chuẩn khoá trên căn cứ hiện tại rồi ghi MỐC căn cứ cho phiên bản "
                                          "đang khoá (khoá trước 21/12/2026 hoặc căn cứ đã đổi sau khoá)")
    p.add_argument("--study", required=True)
    p.add_argument("--cong", action="append", default=[], help="chỉ cổng này (lặp được; mặc định: mọi cổng trong sổ)")
    p.add_argument("--ghi", action="store_true")
    p.add_argument("--vai", default="he_thong", choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", default="so_khoa")
    p = sub.add_parser("du-bao", help="thay đổi đang xét có PHÁ khoá ở cây chính không")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true", help="commit sắp ghi (chỉ mục so với HEAD) — dùng ở pre-commit")
    g.add_argument("--so-voi", metavar="REF", help="cả nhánh HEAD so với merge-base với REF (vd origin/<nhánh>)")
    p.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]),
                   help="repo đang xét (mặc định: repo này)")
    p.add_argument("--cay-chinh", default=None, help="gốc cây chính chứa sổ khoá (mặc định: git config ebm.cayChinh)")
    a = ap.parse_args(argv)
    if a.viec == "du-bao":
        kq = du_bao_repo(Path(a.repo), None if a.staged else a.so_voi,
                         Path(a.cay_chinh) if a.cay_chinh else None)
        for x in kq["ghi_chu"]:
            print(f"  ⚪ {x}")
        for x in kq["xam"]:
            print(f"⚪ dự báo phá khoá: KHÔNG ĐO ĐƯỢC — {x}")
        for x in kq["vang"]:
            print(f"🟡 {x}")
        for x in kq["do"]:
            print(f"🔴 {x}", file=sys.stderr)
        if kq["do"]:
            return 1
        if kq["xam"]:
            return 2
        if not kq["vang"]:
            print("🟢 dự báo phá khoá: thay đổi không chạm cổng nào đang khoá ở cây chính")
        return 0
    if a.viec == "hieu-luc":
        kq = hieu_luc(Path(Q.BASE) / "exports", a.study)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            _in_hieu_luc(kq)
        return MA_THOAT_HIEU_LUC[kq["ket"]]
    if a.viec == "tan-suat":
        kq = tan_suat(Path(a.exports) if a.exports else Path(Q.BASE) / "exports", a.study)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            _in_tan_suat(kq)
        return MA_THOAT_TAN_SUAT[kq["ket"]]
    out = Q.thu_muc_de_tai(a.study)
    if not out.is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 2
    qd = Q.thu_muc_qms(a.study)
    bo_may: Optional[Dict[str, Any]] = None
    if a.viec not in LENH_CHI_DOC and getattr(a, "ghi", True):
        # CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — P0, F3): mã trên đĩa = HEAD = origin ở vùng khoá + sync_safety không 🔴,
        # TRƯỚC mọi lệnh ghi sổ khoá; số đo vào căn cứ phiên bản khoá. Bị chặn ⇒ thoát mã 2, không ghi gì.
        import toan_ven_bo_may as TVBM  # noqa: PLC0415 — nạp muộn: khoa_he_thong (TVBM dùng lại) nặng, lệnh đọc không cần

        bo_may = TVBM.dung_neu_bo_may_lech(qd, f"so_khoa {a.viec} --study {a.study}")
    try:
        if a.viec == "kiem":
            kq = kiem(qd, out)
            if kq["chua_chup"] and not kq["do"]:
                print(f"⚪ {a.study}: chưa có sổ khoá — chạy `so_khoa.py chup --study {a.study} --ghi`")
                return 0
            nhan = "🔴" if kq["do"] else ("🟡" if kq["vang"] else "🟢")
            print(f"{nhan} sổ khoá {a.study}: nguyên vẹn {len(kq['xanh'])} cổng ({', '.join(kq['xanh']) or '—'})"
                  + (f" · căn cứ đo ⚪ chưa đo được ở {len(kq['chua_do'])} phiên bản" if kq.get("chua_do") else ""))
            for x in kq["do"]:
                print(f"  🔴 {x}")
            for x in kq["vang"]:
                print(f"  🟡 {x}")
            for x in kq.get("chua_do") or []:
                print(f"  ⚪ {x}")
            # F2 (21/12/2026): đối chiếu NEO BĂM đã commit (git, ngoài OneDrive) — sổ cái/vết/sổ khoá/bản lưu chỉ được
            # nối thêm; neo bị mâu thuẫn ⇒ 🔴 dù dấu niêm phong HMAC vẫn hợp lệ.
            import neo_bam as NB  # noqa: PLC0415

            neo = NB.kiem(Path(out).parent.parent, a.study, out)
            for x in neo["do"]:
                print(f"  🔴 neo băm: {x}")
            for x in neo["vang"]:
                print(f"  🟡 neo băm: {x} — `neo_bam.py chup --study {a.study} --ghi` rồi commit qua PR")
            for x in neo["chua_do"]:
                print(f"  ⚪ neo băm: {x}")
            return 1 if (kq["do"] or neo["do"]) else 0
        if a.viec == "ghi-can-cu":
            kq = ghi_can_cu(qd, out, a.study, {"vai": a.vai, "ma": a.ma}, cong=a.cong, ghi=a.ghi, bo_may=bo_may)
            for g, n, kieu in kq["viec"]:
                print(f"  {'✍️ đã ghi' if kq['da_ghi'] else '•'} {g} v{n}: mốc căn cứ ({kieu}) — chuẩn khoá DAT")
            for x in kq["bo_qua"]:
                print(f"  ⛔ {x}")
            if not kq["viec"] and not kq["bo_qua"]:
                print("  (mọi phiên bản đang khoá đã có căn cứ trùng hiện tại — không có gì ghi)")
            elif kq["viec"] and not a.ghi:
                print("  (chạy thử — thêm --ghi để ghi mốc căn cứ + vết kiểm toán)")
            return MA_THOAT_CONG_KHOA if any("KHÔNG ghi mốc" in x for x in kq["bo_qua"]) else 0
        if a.viec == "chup":
            kq = chup(qd, out, a.study, {"vai": a.vai, "ma": a.ma}, ghi=a.ghi, bo_may=bo_may)
            dang = [g for g, k in kq["khoa_song"].items() if k]
            print(f"Chấm sống: đang khoá {', '.join(dang) or '—'}")
            for lo, g, ly in kq["viec"]:
                print(f"  {'🔴' if lo == 'KHOA_BI_PHA' else '⛔' if lo == 'TU_CHOI_KHOA' else '•'} {ly}")
            da_in = {g for lo, g, _ in kq["viec"] if lo == "TU_CHOI_KHOA"}
            for g, tom in kq.get("tu_choi") or []:
                if g not in da_in:
                    print(f"  ⛔ {g}: vẫn TỪ CHỐI khoá (đã ghi trước, không đổi) — chuẩn khoá {tom}")
            if not kq["viec"] and not kq.get("tu_choi"):
                print("  (sổ đã khớp — không có gì ghi)")
            elif kq["viec"] and not a.ghi:
                print("  (chạy thử — thêm --ghi để ghi sổ + vết kiểm toán)")
            if any(lo == "KHOA_BI_PHA" for lo, _, _ in kq["viec"]):
                return 1
            return MA_THOAT_CONG_KHOA if kq.get("tu_choi") else 0
        if a.viec == "luu-tru":
            kq = luu_tru(qd, out, {"vai": a.vai, "ma": a.ma}, ghi=a.ghi)
            for x in kq["viec"]:
                print(f"  • {x}")
            for x in kq["khong_duoc"]:
                print(f"  🔴 {x}")
            if not kq["viec"] and not kq["khong_duoc"]:
                print("  (mọi cổng trong sổ đã có phiên bản + bản lưu)")
            elif kq["viec"] and not a.ghi:
                print("  (chạy thử — thêm --ghi để lưu bản bất biến + ghi sổ)")
            return 1 if kq["khong_duoc"] else 0
        if a.viec == "phien-ban":
            so = doc_so(qd)
            for g in Q.CONG:
                e = (so.get("cong") or {}).get(g)
                if not isinstance(e, dict):
                    continue
                d_pb, v_pb = kiem_phien_ban(qd, g, e)
                bn = e.get("ban_nhap") or {}
                print(f"{g}: hiện hành v{e.get('phien_ban_hien_hanh') or '?'}"
                      + (f" · bản nháp v{bn.get('so')} ({bn.get('capa')})" if bn else ""))
                for r in e.get("phien_ban") or []:
                    print(f"  v{r.get('so')} {r.get('trang_thai')} · khoá {r.get('khoa_luc') or '?'}"
                          + f" · dấu {r.get('bam')}"
                          + (f" · thay v{r['thay_the']} ({r.get('capa')})" if r.get("thay_the") else "")
                          + (f" · bị thay bởi v{r['bi_thay_the_boi']}" if r.get("bi_thay_the_boi") else "")
                          + f" · bản lưu {r.get('luu_tru') or '—'}")
                for x in d_pb:
                    print(f"  🔴 {x}")
                for x in v_pb:
                    print(f"  🟡 {x}")
            return 0
        if a.viec == "gan-co-che":
            kq = gan_co_che(qd, a.stt, a.ma_loi, a.chot, a.bang_chung, {"vai": a.vai, "ma": a.ma}, ghi=a.ghi)
            print(f"{'✅ đã ghi' if kq['da_ghi'] else '🔎 chạy khô'}: lần mở số {kq['stt_mo']} ({kq['gate']}, "
                  f"{kq['capa']}) {kq['ma_loi_cu']} → {kq['ma_loi']} · biện pháp từ {kq['bien_phap_tu']}")
            return 0
        if a.viec == "phan-loai-mo":
            kq = phan_loai_mo(qd, a.stt, _nguyen_nhan_cli(a), {"vai": a.vai, "ma": a.ma}, ghi=a.ghi)
            nn = kq["nguyen_nhan"]
            print(f"{'✅ đã ghi' if kq['da_ghi'] else '(chạy thử)'} lần mở khoá số {kq['stt']} ({kq['gate']}, "
                  f"{kq['capa']}): {NGUYEN_NHAN_MO[nn['loai']]}" + (f" {nn['ma_loi']}" if nn.get("ma_loi") else "")
                  + f" · CAPA {nn['loai_van_de']}"
                  + ("" if kq["da_ghi"] else " — thêm --ghi để ghi vết kiểm toán"))
            return 0
        kq = mo(qd, a.cong, a.capa, {"vai": a.vai, "ma": a.ma}, a.ly_do, out_dir=out,
                nguyen_nhan=_nguyen_nhan_cli(a), nhom_mo=a.nhom_mo, dot=a.dot)
        print(f"✅ đã mở phiên bản mới v{kq['ban_nhap']} của {kq['gate']} theo {kq['capa']} — v{kq['phien_ban_khoa']} "
              "đã khoá giữ nguyên trong bản lưu"
              + (f"; khâu sau đã khoá sẽ phải chấm lại khi {kq['gate']} khoá phiên bản mới: "
                 f"{', '.join(kq['khau_sau_da_khoa'])}" if kq["khau_sau_da_khoa"] else ""))
        return 0
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
