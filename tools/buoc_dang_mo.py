#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""buoc_dang_mo.py — ĐỀ TÀI ĐANG MỞ Ở KHÂU NÀO? (CHỈ ĐỌC — 22/11/2026)

NGUYÊN TẮC TỔNG (bác sĩ 22/11/2026, nguyên văn): «Mỗi quyết định trong nghiên cứu phải dựa trên bằng chứng khoa học,
được thực hiện một cách đạo đức, được kiểm chứng khách quan, và chỉ được chuyển sang bước tiếp theo khi bước hiện tại đã
đạt chuẩn xác định trước.» Công cụ này đo vế cuối: bước nào đã đạt chuẩn và khoá, bước nào đang mở.

VÌ SAO CÓ. Chỉ thị của bác sĩ cùng ngày: «Khi phát hiện một vấn đề không đúng trong quy trình thực hiện nghiên
cứu thì hệ thống phải quay lại bước đó để sửa, kiểm tra lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho phép
chuyển sang bước tiếp theo. Chứ cứ làm hoài và mãi luôn phải chỉnh sửa hoài». Trước công cụ này không lệnh nào trả lời
gọn «khâu nào đang mở, được sửa ở đâu, cổng nào chỉ còn chờ ký» — agent sửa văn bản ở khâu sau trong khi lỗi nằm ở
khâu trước, rồi phải sửa lại mãi.

LUẬT VẬN HÀNH (doctrine `dieu-phoi-nghien-cuu`, `_HOI-DONG-CONG.md`, `dieu-phoi-g0…g10`):
  1. Lỗi thuộc khâu (cổng) nào thì sửa ở NGUỒN của khâu đó (`study_meta.json → gate_params`, bộ biến G3, SAP G4…),
     không vá tay văn bản ở khâu sau.
  2. Kiểm lại khâu đó bằng chốt của CHÍNH nó: `tools/gN_quality_gate.py --study <mã> --no-write`, chấm sống
     `cong_song.trang_thai_song`, `tools/nhat_quan_xuyen_cong.py --study <mã>`.
  3. Đạt chuẩn thì KHOÁ (cổng thường: người có vai xác nhận gắn dấu vân tay nội dung; cổng cứng: chữ ký sổ cái qua
     `approve_gate.py`). Chỉ khi đó mới sinh lại và làm khâu kế tiếp, đúng thứ tự G0→G10.
  4. Đề tài thật: hệ đưa từng khâu tới đạt chuẩn rồi trình bác sĩ MỘT danh sách khoá theo thứ tự để ký một lượt.
  5. (Chỉ thị thứ hai cùng ngày) Đầu ra nói về SẢN PHẨM — đã giao gì, đạt chuẩn nào, khâu nào đã khoá; không chia
     «phần của máy / phần của bác sĩ». Chữ ký pháp lý không giả được, nên nó xuất hiện như GÓI KÝ ĐÃ CHUẨN BỊ, không
     phải danh sách việc treo. Khoá máy-đọc (`ket_luan` của bảng trách nhiệm…) giữ nguyên, chỉ đổi lời trình bày.

CÔNG CỤ ĐO GÌ (duyệt G0→G10 theo thứ tự SỐ, chấm sống từng cổng):
  • Mức của cổng: PASS · READY · DRAFT · BLOCKED · KHONG_DO_DUOC (của `cong_song.muc_cua_trang_thai`) · CHUA_CHAY
    (chưa có checkpoint lẫn tài liệu nào của cổng — không gọi bộ chấm).
  • ĐÃ KHOÁ: cổng thường và cổng cứng = chấm sống PASS (bộ chấm cổng cứng G4/G5/G8/G9/G10 đã gồm kiểm sổ cái; cổng
    thường PASS chỉ khi xác nhận gắn đúng dấu vân tay nội dung hiện tại). RIÊNG G2 = `g7_quality_gate.g2_da_duyet`
    (chữ ký sổ cái khớp gói đạo đức hiện tại + hợp đồng chất lượng — CÙNG nghĩa «G2 đã duyệt» mà G5–G10 và
    study_readiness dùng). READY KHÔNG BAO GIỜ là khoá; «không đo được» KHÔNG BAO GIỜ là khoá.
  • (a) KHÂU ĐANG MỞ = cổng ĐẦU TIÊN chưa khoá.
  • (c) DANH SÁCH KHOÁ THEO THỨ TỰ (gói ký đã chuẩn bị): từ khâu đang mở đi tiếp, gom các cổng ĐẠT CHUẨN ĐỂ KHOÁ — chỉ
    còn chữ ký/xác nhận của vai có thẩm quyền —, dừng ở cổng đầu tiên chưa đạt (cổng đã khoá xen giữa thì bỏ qua).
    «Đạt chuẩn để khoá» = cổng cứng ở mức READY; cổng thường ở mức READY hoặc trạng thái «DRAFT_READY_…» — VÀ bảng
    trách nhiệm `hoi_dong_cong.trach_nhiem` kết luận DAT_TIEU_CHI/AGENT_XONG_CHO_NGUOI (mã 0: hệ đã hoàn thiện mọi
    tiêu chí không cần chữ ký). Vai ký của cổng cứng lấy từ `gate_contract._GATE_REQUIRED_STAKEHOLDERS`; vai chốt của
    cổng thường lấy từ các tiêu chí xác nhận trong bảng trách nhiệm.
  • KHÂU CẦN HOÀN THIỆN = cổng nơi danh sách dừng (bằng khâu đang mở khi khâu mở chưa đạt chuẩn) — CHỖ DUY NHẤT được
    sửa lúc này; kèm mục chưa đạt và cổng trước nó phụ thuộc (nếu có).
  • (b) Cổng SAU khâu cần hoàn thiện mà đã có tài liệu: «chưa được làm tiếp — sinh lại sau khi khâu mở được khoá»;
    cổng sau đã khoá từ trước (khoá ngoài thứ tự): giữ nguyên, sửa khâu trước làm đổi nguồn của nó thì dấu/chữ ký tự
    mất hiệu lực ⇒ kiểm và khoá lại theo thứ tự.

MÁY ÉP THỨ TỰ (29/11/2026 — bác sĩ: «khi một cổng chưa hoàn thiện thì hệ thống phải quay lại bước đó để sửa, kiểm tra
lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho phép chuyển sang bước tiếp theo»). Trước ngày này thứ tự chỉ là
khuyến nghị in ra. Nay `khau_truoc_chua_khoa(study, gate, out_dir)` (dùng ĐÚNG phép đo `_do_cong` + `_da_khoa` của báo
cáo này, test khớp hai bên) trả các cổng ĐỨNG TRƯỚC `gate` chưa khoá, và `approve_gate.py` gọi nó TRƯỚC mọi bước ghi:
danh sách khác rỗng ⇒ TỪ CHỐI ký (mã 1, không ghi ledger, không ghi artifact); không đo được ⇒ cũng từ chối. REJECTED
và GATE_A/GATE_B không bị chặn. Khoá ngoài thứ tự đã có từ trước vẫn giữ (không gỡ chữ ký cũ), nhưng từ nay không tạo
thêm được. Test: `tests/test_chot_thu_tu_khau_20261129.py`.

KHÂU MỞ CÓ KIỂM SOÁT (03/12/2026 — CAPA-20261203-01 của BTM). Sổ khoá (`exports/<mã>/qms/SO_KHOA.json`, công cụ
`so_khoa.py mo`) ghi cổng đang MỞ bởi một CAPA ⇒ cổng đó KHÔNG phải «đã khoá», dù chấm sống còn PASS (nội dung chưa đổi
từ lúc mở): nó là KHÂU CẦN HOÀN THIỆN — chỗ duy nhất được sửa — và chặn danh sách khoá phía sau (không trình ký cổng sau
khi khâu trước đang sửa). Trước ngày này công cụ bỏ qua sổ khoá: BTM mở G1 qua CAPA mà khâu đang mở vẫn báo G2, governor
và hòm việc báo «ĐÃ KHOÁ mà nay bị chặn» (vỡ khoá) cho chính khâu đang sửa có kiểm soát. Trạng thái chấm sống thô giữ ở
`da_khoa_song` (so_khoa.chup dùng nó để KHOÁ LẠI). Sổ có mà không đọc được ⇒ cổng chấm sống PASS thành «không đo được»
(fail-closed — không biết nó có đang mở hay không).

KHÂU PHẢI MỞ LẠI THEO CAPA (05/12/2026 — kiểm toán hệ nghiên cứu, việc N2). CAPA ở trạng thái DANG_KHAC_PHUC trở đi
(`capa.KHAU_PHAI_DA_MO`) khai khâu nào PHẢI mở lại (`anh_huong.khau_phai_mo_lai` — máy thêm, chỉ người bớt kèm
`ly_do_khong_mo`). Khâu nằm trong danh sách đó, đã có trong sổ khoá, mà vết kiểm toán CHƯA có sự kiện MO_KHOA của chính
CAPA ấy (`capa.khau_chua_mo_theo_capa` — đúng phép đo `capa kiem` và chốt chuyển trạng thái của CAPA dùng) thì KHÔNG
phải «đã khoá»: phiên bản đang khoá là bản CAPA đã kết luận phải làm lại. Nó là KHÂU CẦN HOÀN THIỆN (việc HỆ: mở phiên
bản mới qua `so_khoa.py mo` theo P-13 → sửa tại nguồn → kiểm → khoá vN+1) và chặn danh sách khoá phía sau. Trước ngày
này ba công cụ kể ba chuyện khác nhau về BTM: `capa kiem` 🟡 đòi mở G0, G3 theo CAPA-20261203-01, còn công cụ này
báo G0 ✅ đã khoá và khâu đang mở G2 (`approve_gate` vì thế cho ký G2 trên G0 mà CAPA đã kết luận phải làm lại). Bản
ghi CAPA hỏng hoặc vết kiểm toán hỏng ⇒ cổng chấm sống PASS thành «không đo được» (fail-closed). Trạng thái thô vẫn ở
`da_khoa_song` (`so_khoa.chup` không đổi). Test: `tests/test_buoc_dang_mo_doc_capa_mo_lai_20261205.py`.
GÓI KÝ CHỜ DỮ KIỆN (16/12/2026 — G2 BTM). Khâu cần hoàn thiện ở mức DRAFT mà bảng trách nhiệm kết luận
AGENT_XONG_CHO_NGUOI và còn mục TỰ ĐỘNG chỉ chờ dữ kiện thật của người có vai (vd G2-AUTO-05: PI tự tra đăng ký trong
nước) thì sản phẩm cổng đã hoàn thiện mọi thứ khác — trước ngày này công cụ in «GÓI KÝ: chưa có», người đọc không biết
phải điền ô nào, ở đâu, rồi ký gì. Nay khoá `goi_ky_cho_du_kien` (danh_sach_khoa KHÔNG đổi nghĩa, mã thoát KHÔNG đổi)
nêu đúng thứ tự: (1) dữ kiện cần điền — mục + vai + ô «[CẦN» ở `study_meta.json → gate_params.<cổng>` (bỏ ô chỉ điền
được SAU phê duyệt/sau nghiên cứu theo phân loại của CHÍNH bộ chấm cổng; bộ chấm không phân loại ⇒ không đoán ô); (2)
lệnh sinh lại + kiểm; (3) chữ ký (vai, mục ký, cách khoá).
Test: `tests/test_buoc_dang_mo_goi_ky_cho_du_kien_20261216.py`.
MÃ THOÁT: 0 mọi khâu đã khoá · 1 có khâu mở · 2 không đo được (trên đường quyết định có cổng/chữ ký/bảng trách nhiệm
không đo được) · 3 tham số sai (thiếu/sai mã đề tài, thư mục không có).

Chỉ đọc: không ghi tệp, không ký, không đổi cờ, không xác nhận thay. Cần bác sĩ kiểm chứng.

Dùng:
    python tools/buoc_dang_mo.py --study hai-long-benh-nhan-C1a-BVQY175
    python tools/buoc_dang_mo.py --study btm-dtd2-ngoai-tru-BVQY175 --json
    python tools/buoc_dang_mo.py --study <mã> --goc <thư mục chứa exports/>   # đo một bản chép chỉ đọc
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):  # Windows cp1252 làm hỏng print() tiếng Việt — ép UTF-8 (BH55/R4)
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
for _p in (str(BASE / "tools"), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import gate_contract as GC  # noqa: E402

SCHEMA = "buoc_dang_mo/v1"
# Thứ tự SỐ G0→G10 — tuyệt đối không sắp theo chữ (sắp chữ đặt G10 trước G2).
CONG: Tuple[str, ...] = tuple(f"G{i}" for i in range(11))
CHUA_CHAY = "CHUA_CHAY"
_MUC_HOP_LE = ("PASS", "READY", "DRAFT", "BLOCKED", CS.KHONG_DO_DUOC, CHUA_CHAY)
# Kết luận của hoi_dong_cong.trach_nhiem có mã 0 (mọi tiêu chí không cần chữ ký đã đạt) — khoá máy-đọc, giữ nguyên.
_HOAN_THIEN_MA_0 = ("DAT_TIEU_CHI", "AGENT_XONG_CHO_NGUOI")
_MA_DE_TAI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_MUC_TU_DONG = re.compile(r"-AUTO-", re.I)   # mã tiêu chí tự động của bộ chấm (G2-AUTO-05…), khác -HUMAN-
_CAN = re.compile(r"\[\s*C[ẦA]N", re.I)

# Vị trí của một cổng trong chuỗi khoá.
DA_KHOA = "DA_KHOA"                          # đã khoá, nằm trước khâu đang mở
CHO_KY = "CHO_KY"                            # đạt chuẩn để khoá — gói ký đã chuẩn bị (thuộc danh sách khoá)
KHAU_CAN_HOAN_THIEN = "KHAU_CAN_HOAN_THIEN"  # cổng đầu tiên chưa đạt — chỗ duy nhất được sửa lúc này
KHOA_NGOAI_THU_TU = "KHOA_NGOAI_THU_TU"      # đã khoá nhưng nằm sau khâu đang mở
CHUA_LAM_TIEP = "CHUA_LAM_TIEP"              # sau khâu cần hoàn thiện, đã có tài liệu, chưa khoá
CHUA_TOI_LUOT = "CHUA_TOI_LUOT"              # sau khâu cần hoàn thiện, chưa có tài liệu
GHI_CHU_CHUA_LAM_TIEP = "chưa được làm tiếp — sinh lại sau khi khâu mở được khoá"
GHI_CHU_KHOA_NGOAI_THU_TU = ("đã khoá trước khi khâu trước nó được khoá — giữ nguyên; sửa khâu trước làm đổi nguồn của "
                             "cổng này thì dấu/chữ ký tự mất hiệu lực ⇒ kiểm và khoá lại theo thứ tự")

Cham = Callable[[str, str, Path], Dict[str, Any]]
KhoaG2 = Callable[[str, Path], Tuple[bool, str]]
TrachNhiem = Callable[[str, str, Path], Dict[str, Any]]
MoKhoa = Callable[[str, Path], Dict[str, str]]  # {cổng: mã CAPA đang mở khoá cổng đó}


def cong_cung() -> Tuple[str, ...]:
    """Cổng cứng theo NGUỒN SỰ THẬT DUY NHẤT gate_contract._GATE_REQUIRED_STAKEHOLDERS, đúng thứ tự G0→G10."""
    return tuple(g for g in CONG if g in GC._GATE_REQUIRED_STAKEHOLDERS)


def co_tai_lieu(out_dir: Path, gate: str) -> bool:
    """Cổng đã có checkpoint hoặc ít nhất một tệp `<GN>_…` trong thư mục đề tài («G1_*» không khớp «G10_…»)."""
    if (out_dir / f"{gate}_checkpoint.json").is_file():
        return True
    return any(p.is_file() for mau in (f"{gate}_*", f"{gate.lower()}_*") for p in out_dir.glob(mau))


# ───────────────────────────────────────────────────────────────────────────── bộ đo mặc định (thật)
def _cham_that(gate: str, study: str, out_dir: Path) -> Dict[str, Any]:
    # repo_root suy từ <gốc>/exports/<mã> — cùng quy ước cong_song/hoi_dong_cong (đệm chấm sống dùng chung).
    return CS.trang_thai_song(gate, study, out_dir, repo_root=out_dir.parent.parent)


def _khoa_g2_that(study: str, out_dir: Path) -> Tuple[bool, str]:
    import g7_quality_gate as G7Q  # noqa: PLC0415 — import lười

    return G7Q.g2_da_duyet(study, out_dir, repo_root=out_dir.parent.parent)


def _mo_khoa_that(study: str, out_dir: Path) -> Dict[str, str]:
    """{cổng: mã CAPA} các cổng sổ khoá ghi đang MỞ CÓ KIỂM SOÁT (`mo_boi_capa`). Chưa có sổ ⇒ {}. Sổ có mà hỏng/sai
    dạng ⇒ ném lỗi (người gọi coi là không đo được)."""
    tep = Path(out_dir) / "qms" / "SO_KHOA.json"
    if not tep.is_file():
        return {}
    so = json.loads(tep.read_text(encoding="utf-8"))
    cong = so.get("cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict):
        raise ValueError("sổ khoá sai dạng (thiếu «cong»)")
    return {str(g): str(e["mo_boi_capa"]) for g, e in cong.items() if isinstance(e, dict) and e.get("mo_boi_capa")}


def _tu_choi_that(study: str, out_dir: Path) -> Dict[str, str]:
    """{cổng: tóm tắt} các cổng `so_khoa.py chup` đã TỪ CHỐI khoá vì chuẩn khoá chưa DAT (`so["tu_choi"]`, 03/12/2026
    — bước 2 bác sĩ duyệt). Chưa có sổ ⇒ {}. Sổ sai dạng ⇒ ném lỗi (người gọi coi là không đo được)."""
    tep = Path(out_dir) / "qms" / "SO_KHOA.json"
    if not tep.is_file():
        return {}
    so = json.loads(tep.read_text(encoding="utf-8"))
    tc = so.get("tu_choi") if isinstance(so, dict) else None
    if tc is None:
        return {}
    if not isinstance(tc, dict):
        raise ValueError("sổ khoá sai dạng («tu_choi» không phải bảng)")
    return {str(g): (f"{e.get('ket')} lúc {e.get('luc')}: "
                     + "; ".join(str(x)[:120] for x in (e.get("ly_do") or [])[:3]))
            for g, e in tc.items() if isinstance(e, dict)}


def _phai_mo_lai_that(study: str, out_dir: Path) -> Dict[str, str]:
    """{cổng: mã CAPA} các khâu CAPA khai PHẢI mở lại mà chưa mở phiên bản mới theo chính CAPA đó (05/12/2026, N2).

    Chỉ xét CAPA ở `capa.KHAU_PHAI_DA_MO` (cùng tập `capa kiem` dùng); khâu đếm bằng `capa.khau_chua_mo_theo_capa`
    (trong `khau_phai_mo_lai`, có trong sổ khoá, vết chưa có MO_KHOA của CAPA này). Chưa có CAPA ⇒ {}. Bản ghi CAPA hỏng
    hoặc vết kiểm toán hỏng ⇒ ném lỗi (người gọi coi là không đo được — không biết khâu nào phải mở lại)."""
    import capa as CP  # noqa: PLC0415 — import lười (kéo theo so_khoa, vet_kiem_toan)
    import vet_kiem_toan as V  # noqa: PLC0415

    qms = Path(out_dir) / "qms"
    ds = CP.ds_capa(qms)
    hong = [str(c.get("ma")) for c in ds if c.get("_hong")]
    if hong:
        raise ValueError(f"bản ghi CAPA hỏng ({', '.join(hong)}) — không biết khâu nào phải mở lại")
    can = [c for c in ds if c.get("trang_thai") in CP.KHAU_PHAI_DA_MO
           and (c.get("anh_huong") or {}).get("khau_phai_mo_lai")]
    if not can:
        return {}
    ok, loi, _ = V.kiem_chuoi(qms)
    if not ok:
        raise ValueError(f"vết kiểm toán hỏng ({loi[0] if loi else '?'}) — không đo được khâu đã mở theo CAPA")
    su_kien = V.doc(qms)
    ra: Dict[str, List[str]] = {}
    for c in can:
        for g in CP.khau_chua_mo_theo_capa(qms, c, su_kien):
            ra.setdefault(g, []).append(str(c.get("ma")))
    return {g: ", ".join(ma) for g, ma in ra.items()}


def _doc_mo_khoa(mo_khoa: MoKhoa, study: str, out_dir: Path) -> Tuple[Dict[str, str], Optional[str]]:
    """(bản đồ cổng→CAPA — hoặc cổng→tóm tắt từ chối khi gọi với `_tu_choi_that`, lỗi đọc hoặc None)."""
    try:
        kq = mo_khoa(study, out_dir) or {}
    except Exception as exc:  # noqa: BLE001 — không đọc được sổ ≠ không có khâu nào đang mở
        return {}, f"{type(exc).__name__}: {str(exc)[:120]}"
    return {str(k): str(v) for k, v in kq.items() if v}, None


def _ap_so_khoa(gate: str, khoa: Optional[bool], ly: str, mo: Dict[str, str],
                loi_so: Optional[str], tu_choi: Optional[Dict[str, str]] = None,
                phai_mo: Optional[Dict[str, str]] = None) -> Tuple[Optional[bool], str]:
    """Chấm sống đã khoá nhưng sổ khoá ghi cổng đang MỞ bởi CAPA ⇒ chưa khoá; CAPA khai cổng PHẢI mở lại mà chưa mở
    phiên bản mới ⇒ chưa khoá; sổ khoá TỪ CHỐI khoá vì chuẩn khoá chưa DAT ⇒ chưa khoá; sổ/CAPA không đọc được ⇒ không
    đo được."""
    if khoa is not True:
        return khoa, ly
    if loi_so:
        return None, (f"không đọc được sổ khoá/CAPA ({loi_so}) — không biết {gate} có đang mở hay phải mở lại "
                      "theo CAPA hay không")
    if gate in mo:
        return False, (f"đang MỞ CÓ KIỂM SOÁT bởi {mo[gate]} (sổ khoá) — chấm sống: {ly}; chưa khoá lại thì không "
                       "phải khoá")
    if phai_mo and gate in phai_mo:
        return False, (f"PHẢI MỞ LẠI theo {phai_mo[gate]} (anh_huong.khau_phai_mo_lai) nhưng chưa mở phiên bản mới — "
                       f"chấm sống: {ly}; phiên bản đang khoá là bản CAPA đã kết luận phải làm lại")
    if tu_choi and gate in tu_choi:
        return False, (f"chuẩn khoá TỪ CHỐI khoá ({tu_choi[gate]}) — chấm sống: {ly}; chỉ khoá khi mọi chuẩn của khâu "
                       "đã đo và đều đạt")
    return khoa, ly


def ghi_chu_tu_choi_khoa(study: str, gate: str, ly: str) -> str:
    """Việc tại khâu bị chuẩn khoá từ chối: hệ làm cho đạt mọi chuẩn (ô 🔴 sửa tại nguồn, ô ⚪ đo cho được) → chup."""
    return (f"chuẩn khoá TỪ CHỐI khoá ({ly}) — việc HỆ: sửa ô 🔴 tại nguồn, đo cho được ô ⚪ "
            f"(`python3 tools/chuan_khoa.py kiem --study {study} --gate {gate}`), rồi khoá: `python3 tools/so_khoa.py "
            f"chup --study {study} --ghi --vai he_thong --ma so_khoa`; cổng sau chỉ trình ký khi khâu này đã khoá")


def ghi_chu_phai_mo_lai(study: str, gate: str, ma_capa: str, muc: str) -> str:
    """Việc tại khâu CAPA khai phải mở lại mà chưa mở (P-13: khâu đã khoá chỉ thay bằng phiên bản mới qua CAPA). Việc
    HỆ: mở phiên bản mới theo đúng CAPA → sửa tại nguồn → kiểm → khoá vN+1. Khâu thật sự không phải làm lại thì người
    bỏ nó khỏi `khau_phai_mo_lai` kèm `ly_do_khong_mo[GN]` (máy thêm, chỉ người bớt) — máy không tự bớt."""
    ma = ma_capa.split(",")[0].strip()
    return (f"PHẢI MỞ LẠI theo {ma_capa} nhưng chưa mở phiên bản mới (chấm sống hiện: {muc}) — việc HỆ: mở phiên bản "
            f"mới `python3 tools/so_khoa.py mo --study {study} --cong {gate} --capa {ma} --ly-do \"<vì sao>\" "
            "--nguyen-nhan <quyet_dinh_bac_si|loi_he_thong> … --nhom-mo <nhóm gốc> [--dot DC-… khi chuẩn đổi]` → "
            "sửa tại nguồn theo hành động khắc phục → kiểm bằng "
            f"chốt của {gate} → khoá vN+1 (`so_khoa.py chup --ghi`); khâu không phải làm lại thì người bỏ khỏi "
            f"anh_huong.khau_phai_mo_lai kèm ly_do_khong_mo[{gate}]; cổng sau chỉ trình ký khi khâu này đã khoá lại")


def ghi_chu_mo_khoa(study: str, gate: str, ma_capa: str, muc: str) -> str:
    """Việc tại khâu đang mở có kiểm soát — trình tự: sửa tại nguồn theo CAPA → kiểm bằng chốt của chính khâu → người
    có vai xác nhận lại tiêu chí người mà bộ chấm đòi (dấu vân tay nội dung mới) → khoá lại bằng sổ khoá → đóng CAPA.
    Khâu này không vào danh sách ký cùng cổng sau: cổng sau ký được chỉ khi khâu này đã khoá lại (chốt thứ tự)."""
    return (f"đang MỞ CÓ KIỂM SOÁT bởi {ma_capa} (chấm sống hiện: {muc}) — trình tự: sửa tại nguồn theo hành động "
            f"khắc phục của CAPA → kiểm lại bằng chốt của {gate} → người có vai xác nhận lại tiêu chí người trên nội "
            f"dung mới (nếu bộ chấm đòi) → khoá lại: `python3 tools/so_khoa.py chup --study {study} --ghi --vai "
            "he_thong --ma so_khoa` → đánh giá hiệu lực, đóng CAPA; cổng sau chỉ trình ký khi khâu này đã khoá lại")


def _trach_nhiem_that(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    import hoi_dong_cong as HD  # noqa: PLC0415 — import lười (mô-đun lớn)

    return HD.trach_nhiem(study, gate, out_dir)


# ───────────────────────────────────────────────────────────────────────────── phân tích
def _muc_chuan(song: Dict[str, Any]) -> str:
    muc = str(song.get("muc") or CS.KHONG_DO_DUOC)
    return muc if muc in _MUC_HOP_LE else CS.KHONG_DO_DUOC


def _da_khoa(gate: str, muc: str, study: str, out_dir: Path, khoa_g2: KhoaG2) -> Tuple[Optional[bool], str]:
    """(đã khoá? — None = không đo được, lý do). READY không bao giờ là khoá; không đo được không bao giờ là khoá."""
    if muc == CHUA_CHAY:
        return False, "chưa chạy — chưa có tài liệu của cổng"
    if gate == "G2":
        try:
            ok, ly = khoa_g2(study, out_dir)
        except Exception as exc:  # noqa: BLE001 — không đo được ≠ đã khoá
            return None, f"không đo được chữ ký G2: {type(exc).__name__}: {str(exc)[:120]}"
        return ok is True, f"g2_da_duyet: {ly}"
    if muc == CS.KHONG_DO_DUOC:
        return None, "không đo được — KHÔNG BAO GIỜ là đã khoá"
    if muc == "PASS":
        if gate in cong_cung():
            return True, "chấm sống PASS (bộ chấm cổng cứng đã gồm chữ ký sổ cái)"
        return True, "chấm sống PASS (xác nhận gắn dấu vân tay nội dung hiện tại)"
    if muc == "READY" and gate in cong_cung():
        return False, "READY — đạt chuẩn để ký nhưng CHƯA ký (READY không phải khoá)"
    return False, f"chấm sống {muc}"


def _do_cong(gate: str, study: str, out_dir: Path, cham: Cham) -> Tuple[bool, Dict[str, Any], str]:
    """Chấm sống MỘT cổng: (có tài liệu?, kết quả chấm, mức chuẩn hoá). Không có tài liệu ⇒ CHUA_CHAY, không gọi bộ
    chấm; bộ chấm hỏng ⇒ KHONG_DO_DUOC (không bao giờ là khoá)."""
    co = co_tai_lieu(out_dir, gate)
    if not co:
        return False, {"muc": CHUA_CHAY, "status": CHUA_CHAY, "nguon": None,
                       "ly_do": "chưa có checkpoint lẫn tài liệu của cổng"}, CHUA_CHAY
    try:
        song = cham(gate, study, out_dir) or {}
    except Exception as exc:  # noqa: BLE001
        song = {"muc": CS.KHONG_DO_DUOC, "status": CS.KHONG_DO_DUOC, "nguon": CS.NGUON_LOI,
                "ly_do": f"chấm sống hỏng: {type(exc).__name__}: {str(exc)[:120]}"}
    return True, song, _muc_chuan(song)


def khau_truoc_chua_khoa(study: str, gate: str, out_dir: Path, *, cham: Optional[Cham] = None,
                         khoa_g2: Optional[KhoaG2] = None, mo_khoa: Optional[MoKhoa] = None,
                         tu_choi_khoa: Optional[MoKhoa] = None,
                         phai_mo_lai: Optional[MoKhoa] = None) -> List[Dict[str, Any]]:
    """CHỐT THỨ TỰ KHÂU (bác sĩ 22/11 và 29/11/2026): các cổng ĐỨNG TRƯỚC `gate` (thứ tự số G0→G10) CHƯA khoá.

    Danh sách rỗng ⇒ mọi khâu trước đã khoá, được phép khoá `gate`. «Không đo được» tính là CHƯA khoá (fail-closed);
    cổng trước chưa có tài liệu cũng là chưa khoá. Dùng chung cho mọi nơi khoá một cổng (approve_gate…) để không nơi
    nào cho khoá cổng sau khi khâu trước còn mở. Cổng sổ khoá ghi đang MỞ bởi CAPA là CHƯA khoá; cổng CAPA khai PHẢI
    mở lại mà chưa mở phiên bản mới cũng CHƯA khoá (05/12/2026). Chỉ đọc."""
    if gate not in CONG:
        raise ValueError(f"cổng không hợp lệ: {gate!r} (chỉ G0…G10)")
    cham = cham or _cham_that
    khoa_g2 = khoa_g2 or _khoa_g2_that
    out_dir = Path(out_dir)
    mo, loi_so = _doc_mo_khoa(mo_khoa or _mo_khoa_that, study, out_dir)
    tc, loi_tc = _doc_mo_khoa(tu_choi_khoa or _tu_choi_that, study, out_dir)
    pm, loi_pm = _doc_mo_khoa(phai_mo_lai or _phai_mo_lai_that, study, out_dir)
    loi_so = loi_so or loi_tc or (f"CAPA: {loi_pm}" if loi_pm else None)
    chua: List[Dict[str, Any]] = []
    for g in CONG[: CONG.index(gate)]:
        _co, song, muc = _do_cong(g, study, out_dir, cham)
        khoa, ly = _ap_so_khoa(g, *_da_khoa(g, muc, study, out_dir, khoa_g2), mo, loi_so, tc, pm)
        if khoa is not True:
            chua.append({"gate": g, "muc": muc, "status": str(song.get("status") or muc), "da_khoa": khoa,
                         "ly_do": ly})
    return chua


def _muc_cho_phep_khoa(gate: str, muc: str, status: str) -> Tuple[bool, str]:
    """Mức chấm sống đã tới bước khoá (ký/chốt) chưa — chưa xét bảng trách nhiệm."""
    if gate in cong_cung():
        if muc == "READY":
            return True, "cổng cứng READY"
        return False, f"cổng cứng ở mức {muc} — chưa READY để ký"
    if muc == "READY" or status.upper().startswith("DRAFT_READY_"):
        return True, "cổng thường ở bước chốt"
    return False, f"cổng thường ở mức {muc} ({status}) — chưa tới bước chốt"


def _tom_hoan_thien(phan: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Rút gọn bảng trách nhiệm thành độ hoàn thiện của SẢN PHẨM cổng: kết luận · mục ký/xác nhận (kèm vai) · việc hệ
    còn phải làm · cổng trước phụ thuộc. Không chép cả bảng."""
    if phan is None:
        return None
    vai: List[str] = []
    for m in phan.get("cho_nguoi") or []:
        v = str(m.get("vai") or "").strip()
        if v and v not in vai:
            vai.append(v)
    cong_truoc: List[str] = []
    for m in phan.get("cho_cong_truoc") or []:
        for g in m.get("cong") or []:
            if g not in cong_truoc:
                cong_truoc.append(str(g))
    cho_nguoi = phan.get("cho_nguoi") or []
    return {
        "ket_luan": phan.get("ket_luan") or CS.KHONG_DO_DUOC,
        "vai": vai,
        "muc_ky": [str(m.get("id")) for m in cho_nguoi][:12],
        # tiêu chí TỰ ĐỘNG chỉ còn chờ dữ kiện thật của vai (khác mục ký HUMAN) — nền của gói ký chờ dữ kiện
        "muc_du_kien": [{"id": str(m.get("id")), "vai": str(m.get("vai") or ""), "label": str(m.get("label") or "")}
                        for m in cho_nguoi if _MUC_TU_DONG.search(str(m.get("id") or ""))][:12],
        "muc_ky_nguoi": [str(m.get("id")) for m in cho_nguoi if not _MUC_TU_DONG.search(str(m.get("id") or ""))][:12],
        "viec_he_lam_tiep": [f"{m.get('id')}: {str(m.get('viec') or '')[:140]}"
                             for m in phan.get("agent_con_viec") or []][:8],
        "so_viec_he_lam_tiep": len(phan.get("agent_con_viec") or []),
        "cho_cong": cong_truoc,
        # tiêu chí nào chờ cổng nào: chỉ nêu «chờ G7» thì người sửa không biết phải sửa gì (diễn tập BTM 22/12/2026)
        "muc_cho_cong": [{"id": str(m.get("id")), "cong": [str(g) for g in m.get("cong") or []],
                          "viec": str(m.get("viec") or "")[:200]} for m in phan.get("cho_cong_truoc") or []][:8],
        "ly_do": phan.get("ly_do_khong_do") if phan.get("ket_luan") == "KHONG_DO_DUOC" else None,
    }


def cho_khoa_truoc_khi_sinh(gate: str, muc: str, cho_ky: Sequence[str]) -> List[str]:
    """Cổng đang chờ chữ ký phải KHOÁ TRƯỚC khi khâu này sinh được sản phẩm đầu tiên; rỗng = sinh được ngay.

    22/12/2026 (chuỗi tự lái BTM): `run_g5_auto.py` từ chối khi G4 chưa ký (chống viết SAP sau khi thấy dữ liệu), còn
    lệnh này lại bảo «sinh bằng run_g5_auto.py» và `dung_goi_ky.py` không dựng gói ký G2–G4 vì G5 chưa có sản phẩm —
    khoá chéo: chờ chữ ký để sinh, chờ sản phẩm để trình ký. Từ G5 trở đi, khâu CHƯA có sản phẩm khi còn cổng trước
    chờ ký là «chưa tới lượt sinh», không phải việc dở của hệ."""
    if muc != CHUA_CHAY or gate in ("G0", "G1", "G2", "G3", "G4"):
        return []
    return [g for g in cho_ky if g != gate]


def viec_tai_khau(gate: str, muc: str, tom: Optional[Dict[str, Any]], cho_ky: Sequence[str] = ()) -> str:
    """Một câu về SẢN PHẨM của khâu cần hoàn thiện: chưa đạt chuẩn ở đâu và hoàn thiện thế nào (không chia phần)."""
    if muc == CHUA_CHAY:
        lenh = "run_g10_assemble.py" if gate == "G10" else f"run_{gate.lower()}_auto.py"
        truoc = cho_khoa_truoc_khi_sinh(gate, muc, cho_ky)
        if truoc:
            return (f"chưa có sản phẩm — sinh bằng tools/{lenh} NGAY SAU KHI khoá {', '.join(truoc)} theo gói ký "
                    "(chưa sinh trước được)")
        return f"chưa có sản phẩm — sinh bằng tools/{lenh} (các khâu trước đã khoá hoặc đã có gói ký)"
    if muc == CS.KHONG_DO_DUOC or tom is None:
        return "KHÔNG ĐO ĐƯỢC — đo lại trước khi sửa bất cứ gì"
    ket = tom["ket_luan"]
    if ket == "CHO_CONG_TRUOC":
        cho = tom.get("cho_cong_chua_khoa") or tom["cho_cong"]
        return (f"phụ thuộc cổng trước chưa khoá ({', '.join(cho) or '?'}) — khoá cổng đó theo gói ký trước, rồi "
                "hoàn thiện khâu này")
    if ket == "AGENT_XONG_CHO_NGUOI":
        nguon = f" (nguồn dữ kiện: {', '.join(tom['vai'])})" if tom["vai"] else ""
        return (f"chưa đạt chuẩn: mục {', '.join(tom['muc_ky']) or '?'} còn thiếu dữ kiện thật{nguon} — điền ở NGUỒN "
                f"của {gate} rồi kiểm lại; không sửa tài liệu của khâu sau")
    if ket == "KHONG_DO_DUOC":
        return "KHÔNG ĐO ĐƯỢC bảng trách nhiệm — đo lại trước khi sửa"
    return (f"chưa đạt chuẩn ({ket}, {tom['so_viec_he_lam_tiep']} việc) — hoàn thiện tại NGUỒN của {gate}; chỗ DUY "
            "NHẤT được sửa lúc này")


def _goi_trach_nhiem(trach_nhiem: TrachNhiem, study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    try:
        kq = trach_nhiem(study, gate, out_dir)
    except Exception as exc:  # noqa: BLE001 — không đo được bảng trách nhiệm ⇒ không bao giờ «đạt chuẩn để khoá»
        return {"ket_luan": CS.KHONG_DO_DUOC, "cho_nguoi": [], "agent_con_viec": [], "cho_cong_truoc": [],
                "ly_do_khong_do": f"{type(exc).__name__}: {str(exc)[:120]}"}
    return kq if isinstance(kq, dict) else {"ket_luan": CS.KHONG_DO_DUOC, "ly_do_khong_do": "không trả bảng"}


def _muc_khoa(gate: str, r: Dict[str, Any], tom: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Một dòng của gói ký: cổng · loại (ký/chốt) · vai · mục ký · cách khoá."""
    muc_ky = (tom or {}).get("muc_ky", [])
    if gate in cong_cung():
        nhom = list(GC._GATE_REQUIRED_STAKEHOLDERS[gate])
        goi_y = GC.required_reviewer_role_hint(gate)
        return {"gate": gate, "loai": "ky", "vai": nhom, "goi_y_vai": goi_y, "status": r["status"], "muc_ky": muc_ky,
                "cach_khoa": (f"chữ ký pháp lý của vai {'/'.join(nhom)} qua tools/approve_gate.py — không giả được; "
                              "agent không ký")}
    vai = (tom or {}).get("vai") or ["vai có thẩm quyền chốt (xem báo cáo cổng)"]
    return {"gate": gate, "loai": "chot", "vai": vai, "goi_y_vai": " / ".join(vai), "status": r["status"],
            "muc_ky": muc_ky,
            "cach_khoa": (f"xác nhận của vai {'/'.join(vai)} ở study_meta.json → gate_params.{gate} gắn dau_van_tay "
                          "nội dung hiện tại — agent không xác nhận thay")}


def _chuan_dong(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().strip("\"'>«» ").strip()


def o_can_dien(out_dir: Path, gate: str, bao_cao: Optional[Dict[str, Any]]) -> Optional[List[Dict[str, str]]]:
    """Ô «[CẦN» của `study_meta.json → gate_params.<gate>` phải điền TRƯỚC khi nộp/ký.

    Chỉ dựa vào phân loại của CHÍNH bộ chấm cổng (`pre_submission_placeholders` / `post_approval_placeholders` /
    `post_study_placeholders` trong báo cáo chấm sống): dòng «[CẦN» nằm trong một dòng sau phê duyệt/sau nghiên cứu thì
    bỏ (số IRB, ngày phê duyệt… điền khi có quyết định). Bộ chấm không phân loại hoặc study_meta không đọc được ⇒ None
    (không đoán). Có ô trước nộp mà không ô gate_params nào khớp ⇒ trả nguyên các dòng bộ chấm báo (ô nằm trong tài liệu
    cổng), không giấu."""
    if not isinstance(bao_cao, dict) or "pre_submission_placeholders" not in bao_cao:
        return None
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    sau = [_chuan_dong(x) for k in ("post_approval_placeholders", "post_study_placeholders")
           for x in bao_cao.get(k) or [] if _chuan_dong(x)]
    ra: List[Dict[str, str]] = []

    def _di(o: Any, duong: str) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                _di(v, f"{duong}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                _di(v, f"{duong}[{i}]")
        elif isinstance(o, str) and _CAN.search(o):
            dong_can = [_chuan_dong(d) for d in o.splitlines() if _CAN.search(d)]
            con = [d for d in dong_can if not any(len(d) >= 12 and (d in s or s in d) for s in sau)]
            if con:
                m = _CAN.search(con[0])
                a = m.start() if m else 0
                ra.append({"duong_dan": duong, "trich": ("…" if a > 90 else "") + con[0][max(0, a - 90):a + 70]})

    gp = (meta.get("gate_params") or {}).get(gate) if isinstance(meta, dict) else None
    _di(gp, f"gate_params.{gate}")
    if not ra:
        ra = [{"duong_dan": "", "trich": _chuan_dong(x)[:160]}
              for x in bao_cao.get("pre_submission_placeholders") or []]
    return ra


def _cho_du_kien(r: Dict[str, Any], tom: Optional[Dict[str, Any]]) -> bool:
    """Khâu cần hoàn thiện CHỈ còn dữ kiện thật của vai có thẩm quyền rồi tới chữ ký (mọi tiêu chí khác đã đạt)."""
    return (r["muc"] == "DRAFT" and tom is not None and tom.get("ket_luan") == "AGENT_XONG_CHO_NGUOI"
            and bool(tom.get("muc_du_kien")))


def _goi_cho_du_kien(study: str, out_dir: Path, r: Dict[str, Any], tom: Dict[str, Any],
                     bao_cao: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Gói ký của khâu chờ dữ kiện: dữ kiện cần điền → lệnh sinh lại + kiểm → chữ ký (đúng thứ tự)."""
    g = r["gate"]
    sinh = "run_g10_assemble.py" if g == "G10" else f"run_{g.lower()}_auto.py"
    khoa = _muc_khoa(g, r, tom)
    khoa["muc_ky"] = list(tom.get("muc_ky_nguoi") or [])
    return {**khoa, "du_kien": list(tom.get("muc_du_kien") or []), "o_can_dien": o_can_dien(out_dir, g, bao_cao),
            "lenh_kiem": [f"python tools/{sinh} --study {study}",
                          f"python tools/{g.lower()}_quality_gate.py --study {study} --no-write"],
            "muc_can_dat": "READY" if g in cong_cung() else "READY / DRAFT_READY_…"}


def phan_tich(study: str, out_dir: Path, *, cham: Optional[Cham] = None, khoa_g2: Optional[KhoaG2] = None,
              trach_nhiem: Optional[TrachNhiem] = None, mo_khoa: Optional[MoKhoa] = None,
              tu_choi_khoa: Optional[MoKhoa] = None, phai_mo_lai: Optional[MoKhoa] = None) -> Dict[str, Any]:
    """Phân tích chuỗi khoá G0→G10 của một đề tài (chỉ đọc). Các bộ đo tiêm được để kiểm thử; mặc định là bộ đo thật."""
    cham = cham or _cham_that
    khoa_g2 = khoa_g2 or _khoa_g2_that
    trach_nhiem = trach_nhiem or _trach_nhiem_that
    out_dir = Path(out_dir)
    mo, loi_so = _doc_mo_khoa(mo_khoa or _mo_khoa_that, study, out_dir)
    tc, loi_tc = _doc_mo_khoa(tu_choi_khoa or _tu_choi_that, study, out_dir)
    pm, loi_pm = _doc_mo_khoa(phai_mo_lai or _phai_mo_lai_that, study, out_dir)
    loi_so = loi_so or loi_tc or (f"CAPA: {loi_pm}" if loi_pm else None)
    hang: List[Dict[str, Any]] = []
    bao_cao: Dict[str, Any] = {}  # báo cáo chấm sống từng cổng — chỉ để phân loại ô cần điền, không đưa ra JSON
    for gate in CONG:  # thứ tự SỐ — mọi kết luận phía dưới dựa vào thứ tự này
        co, song, muc = _do_cong(gate, study, out_dir, cham)
        bao_cao[gate] = song.get("bao_cao")
        khoa_song, ly_song = _da_khoa(gate, muc, study, out_dir, khoa_g2)
        khoa, ly_khoa = _ap_so_khoa(gate, khoa_song, ly_song, mo, loi_so, tc, pm)
        hang.append({"gate": gate, "cung": gate in cong_cung(), "muc": muc,
                     "status": str(song.get("status") or muc), "nguon": song.get("nguon"),
                     "ly_do_cham": song.get("ly_do"), "co_tai_lieu": co, "da_khoa": khoa, "ly_do_khoa": ly_khoa,
                     "da_khoa_song": khoa_song, "mo_boi_capa": mo.get(gate),
                     "phai_mo_lai_capa": pm.get(gate) if gate not in mo else None,
                     "tu_choi_khoa": (tc.get(gate) if khoa_song is True and gate not in mo and gate not in pm
                                      else None),
                     "khong_do": muc == CS.KHONG_DO_DUOC or khoa is None, "vi_tri": None, "ghi_chu": None,
                     "hoan_thien": None})

    i_mo = next((i for i, r in enumerate(hang) if r["da_khoa"] is not True), None)
    for r in hang[: i_mo if i_mo is not None else len(hang)]:
        r["vi_tri"] = DA_KHOA
    danh_sach: List[Dict[str, Any]] = []
    goi_cho: Optional[Dict[str, Any]] = None
    i_chan: Optional[int] = None
    if i_mo is not None:
        for i in range(i_mo, len(hang)):
            r = hang[i]
            if r["da_khoa"] is True:
                r["vi_tri"] = KHOA_NGOAI_THU_TU
                r["ghi_chu"] = GHI_CHU_KHOA_NGOAI_THU_TU
                continue
            dat_muc, ly_muc = _muc_cho_phep_khoa(r["gate"], r["muc"], r["status"])
            tom = None
            if r["muc"] not in (CHUA_CHAY, CS.KHONG_DO_DUOC):
                tom = _tom_hoan_thien(_goi_trach_nhiem(trach_nhiem, study, r["gate"], out_dir))
                r["hoan_thien"] = tom
            if dat_muc and tom is not None and tom["ket_luan"] == CS.KHONG_DO_DUOC:
                r["khong_do"] = True  # đúng mức để khoá mà không đo được bảng trách nhiệm ⇒ không tuyên «đạt chuẩn»
            if r["mo_boi_capa"]:
                # Khâu đang MỞ CÓ KIỂM SOÁT: không bao giờ «đạt chuẩn để khoá» qua chữ ký — khoá lại là việc của sổ khoá
                # sau khi sửa tại nguồn và kiểm lại; danh sách khoá dừng ở đây.
                i_chan = i
                r["vi_tri"] = KHAU_CAN_HOAN_THIEN
                r["ghi_chu"] = ghi_chu_mo_khoa(study, r["gate"], r["mo_boi_capa"], r["muc"])
                break
            if r["phai_mo_lai_capa"]:
                # CAPA khai khâu này PHẢI mở lại mà chưa mở phiên bản mới (05/12/2026): việc HỆ là mở theo P-13 rồi sửa
                # tại nguồn — không trình ký cổng sau trên phiên bản CAPA đã kết luận phải làm lại.
                i_chan = i
                r["vi_tri"] = KHAU_CAN_HOAN_THIEN
                r["ghi_chu"] = ghi_chu_phai_mo_lai(study, r["gate"], r["phai_mo_lai_capa"], r["muc"])
                break
            if r["tu_choi_khoa"]:
                # Khâu đã ký/chốt mà chuẩn khoá TỪ CHỐI khoá: việc của hệ (đạt chuẩn rồi chup), không phải chữ ký mới.
                i_chan = i
                r["vi_tri"] = KHAU_CAN_HOAN_THIEN
                r["ghi_chu"] = ghi_chu_tu_choi_khoa(study, r["gate"], r["tu_choi_khoa"])
                break
            if dat_muc and tom is not None and tom["ket_luan"] in _HOAN_THIEN_MA_0:
                r["vi_tri"] = CHO_KY
                r["ghi_chu"] = f"đạt chuẩn để khoá ({ly_muc}; {tom['ket_luan']}) — gói ký đã chuẩn bị"
                danh_sach.append({"thu_tu": len(danh_sach) + 1, **_muc_khoa(r["gate"], r, tom)})
                continue
            i_chan = i
            r["vi_tri"] = KHAU_CAN_HOAN_THIEN
            if tom is not None:
                tom["cho_cong_chua_khoa"] = [g for g in tom["cho_cong"]
                                             if not any(x["gate"] == g and x["da_khoa"] is True for x in hang)]
            cho_ky = [str(m["gate"]) for m in danh_sach]
            r["cho_khoa_truoc"] = cho_khoa_truoc_khi_sinh(r["gate"], r["muc"], cho_ky)
            r["ghi_chu"] = f"{ly_muc} — {viec_tai_khau(r['gate'], r['muc'], tom, cho_ky)}"
            if _cho_du_kien(r, tom):
                goi_cho = _goi_cho_du_kien(study, out_dir, r, tom, bao_cao.get(r["gate"]))  # type: ignore[arg-type]
            break
    if i_chan is not None:
        for r in hang[i_chan + 1:]:
            if r["da_khoa"] is True:
                r["vi_tri"] = KHOA_NGOAI_THU_TU
                r["ghi_chu"] = GHI_CHU_KHOA_NGOAI_THU_TU
            elif r["co_tai_lieu"]:
                r["vi_tri"] = CHUA_LAM_TIEP
                r["ghi_chu"] = GHI_CHU_CHUA_LAM_TIEP
            else:
                r["vi_tri"] = CHUA_TOI_LUOT
                r["ghi_chu"] = "chưa tới lượt — chưa có tài liệu"

    cuoi = i_chan if i_chan is not None else (len(hang) - 1)
    duong_quyet_dinh = hang[: cuoi + 1] if i_mo is not None else []
    if i_mo is None:
        ma = 0
    elif any(r["khong_do"] for r in duong_quyet_dinh):
        ma = 2
    else:
        ma = 1
    khau_mo = hang[i_mo]["gate"] if i_mo is not None else None
    khau_ht = hang[i_chan] if i_chan is not None else None
    return {
        "schema": SCHEMA, "study": study, "thu_muc": str(out_dir),
        "khau_dang_mo": khau_mo,
        "khau_can_hoan_thien": khau_ht["gate"] if khau_ht else None,
        "danh_sach_khoa": danh_sach,
        "goi_ky_cho_du_kien": goi_cho,
        "khoa_ngoai_thu_tu": [r["gate"] for r in hang if r["vi_tri"] == KHOA_NGOAI_THU_TU],
        "chua_lam_tiep": [r["gate"] for r in hang if r["vi_tri"] == CHUA_LAM_TIEP],
        "cong_cung": list(cong_cung()),
        "cong": hang,
        "ma_thoat": ma,
        "ket_luan": _ket_luan(ma, khau_mo, khau_ht, danh_sach, goi_cho),
        "luu_y": "Chỉ đọc — không ghi tệp, không ký, không đổi cờ. Cần bác sĩ kiểm chứng.",
    }


def _ket_luan(ma: int, khau_mo: Optional[str], khau_ht: Optional[Dict[str, Any]],
              danh_sach: List[Dict[str, Any]], goi_cho: Optional[Dict[str, Any]] = None) -> str:
    if ma == 0:
        return "Mọi khâu G0→G10 đã khoá."
    phan = []
    if khau_mo:
        phan.append(f"Khâu đang mở: {khau_mo}.")
    if danh_sach:
        phan.append("Gói ký — khoá theo thứ tự: " + " → ".join(m["gate"] for m in danh_sach) + ".")
    if goi_cho:
        phan.append(f"Gói ký chờ dữ kiện: {goi_cho['gate']} — điền {len(goi_cho['du_kien'])} mục dữ kiện thật rồi "
                    f"ký ({', '.join(goi_cho['muc_ky']) or 'xem báo cáo cổng'}).")
    if khau_ht:
        phan.append(f"Khâu cần hoàn thiện (chỗ duy nhất được sửa): {khau_ht['gate']} ({khau_ht['status']}).")
    if ma == 2:
        phan.append("CÓ chỗ KHÔNG ĐO ĐƯỢC trên đường quyết định — không phải «đã khoá».")
    return " ".join(phan)


# ───────────────────────────────────────────────────────────────────────────── trình bày
_NHAN_VI_TRI = {
    DA_KHOA: "✅ đã khoá",
    CHO_KY: "🟢 đạt chuẩn — gói ký đã chuẩn bị",
    KHAU_CAN_HOAN_THIEN: "🛠 KHÂU CẦN HOÀN THIỆN",
    KHOA_NGOAI_THU_TU: "🔒 đã khoá ngoài thứ tự",
    CHUA_LAM_TIEP: f"⏸ {GHI_CHU_CHUA_LAM_TIEP}",
    CHUA_TOI_LUOT: "· chưa tới lượt (chưa có tài liệu)",
}


def _in_goi_cho_du_kien(goi: Dict[str, Any], study: str, *, sau: bool) -> List[str]:
    """Bản người đọc của gói ký chờ dữ kiện — ba bước đúng thứ tự: dữ kiện → sinh lại + kiểm → ký/chốt."""
    g = goi["gate"]
    dau = "TIẾP THEO DANH SÁCH TRÊN — " if sau else ""
    dong = [f"{dau}GÓI KÝ ĐÃ CHUẨN BỊ — CHỜ DỮ KIỆN THẬT ({g}: mọi tiêu chí khác đã đạt; làm đúng thứ tự):"]
    for m in goi["du_kien"]:
        nguon = f" · nguồn dữ kiện: {m['vai']}" if m.get("vai") else ""
        dong.append(f"  1. Điền dữ kiện thật tại NGUỒN — mục {m['id']} ({m.get('label') or '—'}){nguon}:")
    o = goi.get("o_can_dien")
    if o is None:
        dong.append(f"       · ô cụ thể: xem python tools/{g.lower()}_quality_gate.py --study {study} --no-write "
                    "(bộ chấm không phân loại ô trước/sau phê duyệt — không đoán)")
    for x in o or []:
        noi = f"study_meta.json → {x['duong_dan']}" if x.get("duong_dan") else "tài liệu cổng"
        dong.append(f"       · {noi}: «{x['trich']}»")
    dong.append(f"  2. Sinh lại và kiểm: {' · '.join(goi['lenh_kiem'])} ⇒ phải đạt {goi['muc_can_dat']}")
    loai = "KÝ" if goi["loai"] == "ky" else "CHỐT"
    muc = f" · mục ký: {', '.join(goi['muc_ky'])}" if goi["muc_ky"] else ""
    dong.append(f"  3. {loai} {g} · vai: {goi['goi_y_vai']}{muc}")
    dong.append(f"     cách khoá: {goi['cach_khoa']}")
    return dong


def in_bao_cao(kq: Dict[str, Any]) -> str:
    """Bản người đọc (tiếng Việt)."""
    study = kq["study"]
    dong = [f"KHÂU ĐANG MỞ — {study}", "(chỉ đọc · chấm sống G0→G10 bằng cong_song.trang_thai_song · không ghi, "
            "không ký, không đổi cờ)", ""]
    for r in kq["cong"]:
        nhan = _NHAN_VI_TRI.get(r["vi_tri"], "?")
        if r["gate"] == kq["khau_dang_mo"]:
            nhan = f"🔓 KHÂU ĐANG MỞ · {nhan}"
        cung = " [cứng]" if r["cung"] else ""
        them = f" — {r['ghi_chu']}" if r["ghi_chu"] and r["vi_tri"] in (CHO_KY, KHAU_CAN_HOAN_THIEN) else ""
        if r["khong_do"]:
            them += f" — ⚪ KHÔNG ĐO ĐƯỢC: {r['ly_do_khoa'] if r['da_khoa'] is None else r['ly_do_cham']}"
        dong.append(f"  {r['gate']:<4}{cung:<8} {nhan} · {r['status']}{them}")
    dong.append("")
    if kq["ma_thoat"] == 0:
        dong.append("Mọi khâu đã khoá.")
    else:
        dong.append(f"KHÂU ĐANG MỞ: {kq['khau_dang_mo']}")
        if kq["danh_sach_khoa"]:
            dong.append("GÓI KÝ ĐÃ CHUẨN BỊ — DANH SÁCH KHOÁ THEO THỨ TỰ (ký/chốt một lượt, đúng thứ tự):")
            for m in kq["danh_sach_khoa"]:
                loai = "KÝ" if m["loai"] == "ky" else "CHỐT"
                muc = f" · mục ký: {', '.join(m['muc_ky'])}" if m["muc_ky"] else ""
                dong.append(f"  {m['thu_tu']}. {m['gate']} — {loai} · vai: {m['goi_y_vai']} · {m['status']}{muc}")
                dong.append(f"     cách khoá: {m['cach_khoa']}")
        elif not kq.get("goi_ky_cho_du_kien"):
            dong.append("GÓI KÝ: chưa có — chưa cổng nào ở khâu mở đạt chuẩn để khoá; hoàn thiện khâu dưới đây trước.")
        if kq.get("goi_ky_cho_du_kien"):
            dong += _in_goi_cho_du_kien(kq["goi_ky_cho_du_kien"], study, sau=bool(kq["danh_sach_khoa"]))
        ht = next((r for r in kq["cong"] if r["vi_tri"] == KHAU_CAN_HOAN_THIEN), None)
        if ht:
            g = ht["gate"]
            pa = ht.get("hoan_thien")
            # Khâu chặn vì sổ khoá/CAPA (đang mở · phải mở lại · chuẩn khoá từ chối): việc nằm ở ghi chú của dòng đó —
            # «chưa đạt chuẩn (DAT_TIEU_CHI, 0 việc)» của viec_tai_khau là sai nghĩa cho các khâu này.
            vi_so = bool(ht.get("mo_boi_capa") or ht.get("phai_mo_lai_capa") or ht.get("tu_choi_khoa"))
            viec = ht["ghi_chu"] if vi_so and ht.get("ghi_chu") else viec_tai_khau(
                g, ht["muc"], pa, [str(m["gate"]) for m in kq["danh_sach_khoa"]])
            dong.append(f"KHÂU CẦN HOÀN THIỆN: {g} ({ht['status']}) — {viec}.")
            if pa:
                cho = pa.get("cho_cong_chua_khoa", pa["cho_cong"])
                dong.append(f"  độ hoàn thiện: {pa['ket_luan']}"
                            + (f" · phụ thuộc cổng chưa khoá: {', '.join(cho)}" if cho else ""))
                for v in pa["viec_he_lam_tiep"][:5]:
                    dong.append(f"    · {v}")
            if ht.get("phai_mo_lai_capa"):
                pass  # P-13: chưa mở phiên bản mới thì KHÔNG sửa thẳng nguồn — lệnh mở đã nằm trong ghi chú trên
            elif not pa or pa["ket_luan"] != "CHO_CONG_TRUOC":
                dong.append(f"  sửa/điền tại NGUỒN của {g} → kiểm: python tools/{g.lower()}_quality_gate.py --study "
                            f"{study} --no-write · python tools/nhat_quan_xuyen_cong.py --study {study} → khoá → mới "
                            "làm khâu sau.")
        if kq["chua_lam_tiep"]:
            dong.append(f"CHƯA ĐƯỢC LÀM TIẾP: {', '.join(kq['chua_lam_tiep'])} — {GHI_CHU_CHUA_LAM_TIEP}.")
        if kq["khoa_ngoai_thu_tu"]:
            dong.append(f"ĐÃ KHOÁ NGOÀI THỨ TỰ: {', '.join(kq['khoa_ngoai_thu_tu'])} — giữ nguyên; sửa khâu trước "
                        "làm đổi nguồn thì phải kiểm và khoá lại.")
        if kq["ma_thoat"] == 2:
            dong.append("⚪ CÓ CHỖ KHÔNG ĐO ĐƯỢC trên đường quyết định — «không đo được» KHÔNG phải «đã khoá».")
    dong += ["", "Nguyên tắc: chỉ chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn xác định trước — lỗi ở "
             "khâu nào sửa ở NGUỒN của khâu đó → kiểm bằng chốt của chính nó → khoá → mới sinh lại khâu sau.",
             "Cần bác sĩ kiểm chứng."]
    return "\n".join(dong)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Khâu nào của đề tài đang mở (chỉ đọc) — chuỗi khoá G0→G10.")
    ap.add_argument("--study", required=True, help="mã đề tài (thư mục exports/<mã>)")
    ap.add_argument("--json", action="store_true", help="in JSON máy đọc")
    ap.add_argument("--goc", default=None, help="thư mục chứa exports/ (mặc định: gốc repo này)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 3
    if not _MA_DE_TAI.match(args.study or ""):
        print(f"❌ mã đề tài không hợp lệ: {args.study!r}", file=sys.stderr)
        return 3
    goc = Path(args.goc).expanduser().resolve() if args.goc else BASE
    out_dir = goc / "exports" / args.study
    if not out_dir.is_dir():
        print(f"❌ không thấy thư mục đề tài: {out_dir}", file=sys.stderr)
        return 3
    kq = phan_tich(args.study, out_dir)
    if args.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2, default=str))
    else:
        print(in_bao_cao(kq))
    return int(kq["ma_thoat"])


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
