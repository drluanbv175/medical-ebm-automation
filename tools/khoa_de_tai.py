#!/usr/bin/env python3
"""KHOÁ ĐỀ TÀI (Study Lock) — đề tài chỉ khoá khi MỌI cổng đã khoá đạt chuẩn và qua kiểm tra cuối năm trục (10/12/2026).

VÌ SAO (bác sĩ 09/12/2026, nguyên văn): «Một cổng được khóa khi đạt chuẩn của cổng đó; một nghiên cứu được khóa khi
toàn bộ các cổng đã được khóa và vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng
tái lập.Sau đó sẽ là Khóa hệ thống nghiên cứu (Study Lock / Research Lock)». Trước công cụ này hệ chỉ có tầng khoá CỔNG
(`chuan_khoa.py` + `so_khoa.py`); không có tầng khoá ĐỀ TÀI, nên một đề tài có thể bị gọi «đã khoá» chỉ vì G10 có chữ
ký. CAPA-20261209-01 (BTM, phòng ngừa #1) đòi đúng chốt máy này: một khoá lệch chuẩn hiện hành ⇒ đề tài không khoá được
và hiện việc CAPA.

ĐIỀU KIỆN (fail-closed — đủ cả năm mới DAT):
  (a) CỔNG: MỌI cổng G0–G10 (`qms_chung.CONG`; hệ không có cổng nào được miễn theo thiết kế — `buoc_dang_mo.CONG`
      cũng đòi cả 11) nằm trong sổ khoá và `so_khoa.kiem` xanh cho cổng đó; sổ có bất kỳ dòng đỏ/vàng nào (vết kiểm
      toán hỏng, khoá bị phá, đang mở có kiểm soát, bị từ chối khoá, cần chấm lại) ⇒ 🔴.
  (b) CHUẨN KHOÁ HIỆN HÀNH: `chuan_khoa.kiem_toan_de_tai` — mọi khoá phải `KHOA_DAT`. Khoá lệch chuẩn hiện hành
      (`KHOA_KHONG_DAT`) ⇒ 🔴 kèm việc CAPA VD-07; khoá còn ô chưa đo (`KHOA_CON_CHUA_DO`) hoặc lỗi đo ⇒ ⚪; khoá đang
      do CAPA quản (`LOAI_THEO_CAPA`), đang mở, bị từ chối, khoá sống chưa vào sổ ⇒ 🔴 (chưa phải khoá đạt chuẩn).
  (c) CAPA: không còn CAPA nào của đề tài ở trạng thái khác DONG/HUY (kể cả CHO_DANH_GIA_HIEU_LUC — chưa đóng là chưa
      xong); tệp CAPA hỏng hoặc `capa.kiem_so` có dòng đỏ ⇒ 🔴.
  (d) NĂM TRỤC kiểm cuối — mỗi trục gộp các phép đo ĐÃ CÓ của hệ (không viết lại phép đo nào):
        khoa_hoc   ma trận 8 nguyên tắc cột khoa học · hợp lệ-tin cậy · khách quan; trục tổng «câu hỏi có giá trị»,
                   «phương pháp phù hợp», «khả thi»; trục nhất quán của chuẩn khoá ở MỌI khâu
        dao_duc    cột đạo đức · tôn trọng đối tượng; trục tổng «đạo đức»; G2 và G9 đã khoá xanh trong sổ
        chat_luong cột kiểm soát chất lượng liên tục; trục ba trục của chuẩn khoá ở MỌI khâu; sổ CAPA sạch
                   (`capa.kiem_so`); hiệu lực biện pháp khoá (`so_khoa.hieu_luc`)
        truy_vet   cột trung thực-minh bạch; sổ khoá + vết kiểm toán nguyên vẹn; trục trích dẫn của chuẩn khoá ở MỌI
                   khâu; sổ cái phê duyệt: chuỗi băm + dấu niêm phong
        tai_lap    cột tái lập; trục tổng «kết quả kiểm chứng được»; kiểm chéo G6 bằng phần mềm thứ hai
      Mỗi trục còn đòi trục CÙNG TÊN ở kiểm cuối năm trục của MỌI cổng (`chuan_khoa` trục nam_truc, 10/12/2026).
      Gộp: có phép đo 🔴 ⇒ 🔴 · còn phép đo ⚪ (kể cả khi phần khác xanh) ⇒ ⚪ · trục không có phép đo nào áp dụng ⇒ ⚪.
      Phép đo hỏng/lỗi ⇒ ⚪ «chưa đo được» — KHÔNG BAO GIỜ xanh. Khâu chưa khoá ⇒ trục chuẩn khoá của khâu đó ⚪.
  (e) KHOÁ PHÂN TÍCH đo SỐNG lúc khoá đề tài (11/12/2026): nội dung khoá của một cổng chỉ là tệp `GN_*` + gate_params
      (`so_khoa.noi_dung_khoa`), nên `DATA_LOCK_manifest.json` và bộ dữ liệu `05_clean_locked/…` NẰM NGOÀI mọi dấu khoá
      cổng, và `so_khoa.kiem` không chạy lại bộ chấm — đổi bộ dữ liệu khoá (kèm sửa sha256 trong manifest) sau khi G5/G6
      đã khoá không làm đỏ được điều kiện (a)–(d). Điều kiện này gọi ĐÚNG hai hàm đã có, không viết lại phép đo:
        `gate_contract.locked_analysis_dataset_blockers` trên tệp khoá do manifest chỉ định (LOCKED_FOR_ANALYSIS,
          analysis_allowed, bản ghi gỡ mù khi có làm mù, tệp còn, sha256 đo lại = manifest);
        `g6_quality_gate._cham_nguon_goc_du_lieu` (G6-AUTO-14): sha256 đo lúc chạy ở MỌI tóm tắt kết quả G6 = manifest
          hiện hành = tệp khoá đo lại.
      Có lý do chặn hoặc G6-AUTO-14 lệch ⇒ 🔴; G6-AUTO-14 chưa đo được ⇒ ⚪; phép đo hỏng ⇒ ⚪. Biên bản ghi sha256
      bộ dữ liệu khoá; sha256 hiện hành khác bản đã ghi ⇒ biên bản LỖI THỜI.

HẠN BIÊN NHẬN (bác sĩ 14/12/2026 — «Áp hạn khi tới giai đoạn khoá đề tài thì sẽ có ý nghĩa hơn,lúc đó sẽ kiểm tra toàn
diện lại tát cả từ cổng G0-G10 và tất cả vấn đề của nghiên cứu»): trong thời gian thực hiện đề tài, biên nhận kiểm rút
bài / xác minh PMID quá hạn KHÔNG chặn cổng (chỉ ghi chú); `danh_gia` chạy MỌI phép đo (a)–(e) trong
`han_bien_nhan_de_tai.giai_doan_khoa_de_tai()` nên tại đây hạn áp đầy đủ cho mọi khâu G0–G10: biên nhận quá hạn ⇒ ⚪
(chạy lại `tools/kiem_rut_bai_trich_dan.py --study <mã> --ghi` rồi khoá). Tín hiệu đã rút luôn chặn ở mọi lúc.

KẾT LUẬN: có 🔴 ⇒ CHUA_DAT (mã 1) · không 🔴 mà còn ⚪ ⇒ CHUA_DO (mã 2) · còn lại DAT (mã 0) · tham số sai ⇒ mã 3.

BIÊN BẢN KHOÁ ĐỀ TÀI `exports/<mã>/qms/KHOA_DE_TAI.json` (chỉ khi `--ghi` VÀ kết luận DAT): mỗi lần khoá nối MỘT phiên
bản (số thứ tự, lúc khoá, tác nhân, băm sổ khoá, phiên bản + băm nội dung từng cổng, kết quả năm trục, băm đánh giá) và
MỘT sự kiện `KHOA_DE_TAI` vào vết kiểm toán (băm cả biên bản). Kiểm lại mỗi lượt: biên bản khác băm ở vết kiểm toán ⇒ 🔴
SỬA TAY; một cổng đổi phiên bản/băm sau lúc khoá đề tài ⇒ biên bản LỖI THỜI (đổi có kiểm soát qua sổ khoá) — đạt lại
chuẩn thì `--ghi` nối phiên bản mới, phiên bản cũ giữ nguyên trong biên bản.

RANH GIỚI: chỉ đọc khi chạy khô (mặc định). KHÔNG ký sổ cái, KHÔNG đổi `gate_params`, KHÔNG thay chữ ký PI hay chữ ký
cổng — chữ ký người đã nằm trong khoá của từng cổng (G2, G4, G5, G8, G9, G10); biên bản chỉ ghi kết quả kiểm của máy.

Lệnh:
  python3 tools/khoa_de_tai.py --study <mã> [--json]          # chạy khô: in điều kiện + năm trục + việc thiếu
  python3 tools/khoa_de_tai.py --study <mã> --ghi [--vai he_thong --ma khoa_de_tai]   # khoá khi DAT
  python3 tools/khoa_de_tai.py --tat-ca [--json]              # mọi đề tài thật, chỉ đọc
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import han_bien_nhan_de_tai as HB  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
SCHEMA = "khoa_de_tai/v1"
TEN_TEP = "KHOA_DE_TAI.json"
LOAI_SU_KIEN = "KHOA_DE_TAI"

DAT, CHUA_DAT, CHUA_DO = "DAT", "CHUA_DAT", "CHUA_DO"
XANH, DO, CHUA_DO_TT, KAD = "xanh", "do", "chua_do", "khong_ap_dung"
BIEU_TUONG = {XANH: "🟢", DO: "🔴", CHUA_DO_TT: "⚪", KAD: "▫️", DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪"}
MA_THOAT = {DAT: 0, CHUA_DAT: 1, CHUA_DO: 2}
CAPA_XONG = ("DONG", "HUY")

TRUC: Tuple[Tuple[str, str], ...] = (
    ("khoa_hoc", "Tính khoa học"),
    ("dao_duc", "Đạo đức"),
    ("chat_luong", "Chất lượng"),
    ("truy_vet", "Truy vết"),
    ("tai_lap", "Khả năng tái lập"),
)
# Cột ma trận 8 nguyên tắc (`tam_nguyen_tac_de_cuong.NT`) và trục tổng (`TRUC_TONG`) gắn vào từng trục — mỗi cột chỉ gắn
# vào trục mà định nghĩa vận hành của nó đo (xem docstring).
COT_MA_TRAN: Dict[str, Tuple[str, ...]] = {
    "khoa_hoc": ("khoa_hoc", "hop_le_tin_cay", "khach_quan"),
    "dao_duc": ("dao_duc", "ton_trong"),
    "chat_luong": ("kiem_soat_cl",),
    "truy_vet": ("trung_thuc",),
    "tai_lap": ("tai_lap",),
}
TRUC_TONG_MA_TRAN: Dict[str, Tuple[str, ...]] = {
    "khoa_hoc": ("gia_tri", "phuong_phap", "kha_thi"),
    "dao_duc": ("dao_duc",),
    "chat_luong": (),
    "truy_vet": (),
    "tai_lap": ("kiem_chung",),
}
# Trục của chuẩn khoá (`chuan_khoa.TRUC`) gom qua MỌI khâu — trục «ma_tran» đã đo qua cột ma trận ở trên.
TRUC_CHUAN_KHOA: Dict[str, Tuple[str, ...]] = {
    "khoa_hoc": ("nhat_quan",),
    "dao_duc": (),
    "chat_luong": ("ba_truc",),
    "truy_vet": ("trich_dan",),
    "tai_lap": (),
}
CONG_DAO_DUC = ("G2", "G9")
Nguon = Dict[str, Callable[..., Any]]


# ═════════════════════════════════ nguồn đo thật (tiêm được để kiểm thử) ═══════════════════════
def _so_that(qd: Path) -> Dict[str, Any]:
    import so_khoa as K  # noqa: PLC0415

    return K.doc_so(qd)


def _so_khoa_kiem_that(qd: Path, out_dir: Path, meta: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    import so_khoa as K  # noqa: PLC0415

    return K.kiem(qd, out_dir, meta)


def _kiem_toan_that(study: str, goc: Path) -> Dict[str, Any]:
    import chuan_khoa as CK  # noqa: PLC0415

    return CK.kiem_toan_de_tai(study, goc)


def _capa_ds_that(qd: Path) -> List[Dict[str, Any]]:
    import capa as C  # noqa: PLC0415

    return C.ds_capa(qd)


def _capa_kiem_that(qd: Path) -> Dict[str, Any]:
    import capa as C  # noqa: PLC0415

    return C.kiem_so(qd)


def _ma_tran_that(out_dir: Path, study: str) -> Dict[str, Any]:
    import tam_nguyen_tac_de_cuong as TN  # noqa: PLC0415

    return TN.tinh(out_dir, study)


def _hieu_luc_that(goc: Path, study: str) -> Dict[str, Any]:
    import so_khoa as K  # noqa: PLC0415

    return K.hieu_luc(Path(goc) / "exports", study)


def _kiem_cheo_that(out_dir: Path) -> Dict[str, Any]:
    import kiem_cheo_g6 as KC  # noqa: PLC0415

    kq = KC.trang_thai(out_dir)
    tt = kq.get("trang_thai")
    if tt in (KC.KHOP, KC.LECH_NHO):
        muc = XANH
    elif tt in (KC.LECH, KC.LOI, KC.TU_CHOI):
        muc = DO
    else:  # chưa chạy · cũ · không đo được · chưa có kết quả G6 — tái lập chưa được chứng minh
        muc = CHUA_DO_TT
    return {"tt": muc, "chi_tiet": [f"{kq.get('nhan') or tt}: {kq.get('ly_do') or ''}".strip()]}


def _so_cai_that(study: str, goc: Path) -> Dict[str, Any]:
    """Sổ cái phê duyệt: chuỗi băm + dấu niêm phong. Máy không có khoá để xác minh dấu ⇒ ⚪ (không xanh giả)."""
    import gate_contract as GC  # noqa: PLC0415

    p = Path(goc) / "exports" / study / "approval_ledger.json"
    if not p.is_file():
        return {"tt": DO, "chi_tiet": ["chưa có sổ cái phê duyệt — đề tài khoá trọn phải có chữ ký các cổng cứng"]}
    try:
        records = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"tt": DO, "chi_tiet": [f"sổ cái phê duyệt đọc hỏng: {type(exc).__name__}"]}
    ok_chuoi, ly_chuoi = GC.verify_ledger_chain(records)
    if not ok_chuoi:
        return {"tt": DO, "chi_tiet": [f"chuỗi băm sổ cái đứt: {ly_chuoi}"]}
    if not GC.any_signing_key_available():
        return {"tt": CHUA_DO_TT, "chi_tiet": ["chuỗi băm nguyên vẹn; máy này không có khoá để xác minh dấu niêm phong "
                                               "— chạy trên máy có khoá"]}
    ok_dau, ly_dau = GC.verify_ledger_seal(study, records, repo_root=Path(goc))
    if not ok_dau:
        return {"tt": DO, "chi_tiet": [f"dấu niêm phong sổ cái: {ly_dau}"]}
    n = len(records) if isinstance(records, list) else 0
    return {"tt": XANH, "chi_tiet": [f"{n} bản ghi — chuỗi băm và dấu niêm phong khớp"]}


def _khoa_phan_tich_that(study: str, goc: Path) -> Dict[str, Any]:
    """(e) Khoá dữ liệu phân tích đo SỐNG: chốt dùng chung của cổng + G6-AUTO-14. Không ghi gì."""
    import g6_quality_gate as G6Q  # noqa: PLC0415
    import gate_contract as GC  # noqa: PLC0415

    goc = Path(goc)
    out_dir = goc / "exports" / study
    _, man = GC.locked_analysis_dataset_blockers(study, "", repo_root=goc)  # chỉ để đọc tệp khoá manifest chỉ định
    rel = str((man or {}).get("locked_dataset_path") or "")
    tep_khoa = (out_dir / rel) if rel else None
    chan, man = GC.locked_analysis_dataset_blockers(study, str(tep_khoa) if tep_khoa else "", repo_root=goc)
    if not tep_khoa:
        chan = [x for x in chan if x != "provided_data_is_not_locked_dataset"]  # «.» không phải tệp nào cả
    g6: List[Dict[str, Any]] = []
    G6Q._cham_nguon_goc_du_lieu(out_dir, lambda ma, dat, ct, *_a, **_k: g6.append(
        {"ma": ma, "dat": dat, "chi_tiet": ct}), "khoa_de_tai")
    return {"chan": list(chan), "sha256": (man or {}).get("sha256"),
            "tep_khoa": rel or None, "g6": g6}


def nguon_that() -> Nguon:
    return {"so": _so_that, "so_khoa_kiem": _so_khoa_kiem_that, "kiem_toan": _kiem_toan_that,
            "capa_ds": _capa_ds_that, "capa_kiem": _capa_kiem_that, "ma_tran": _ma_tran_that,
            "hieu_luc": _hieu_luc_that, "kiem_cheo": _kiem_cheo_that, "so_cai": _so_cai_that,
            "khoa_phan_tich": _khoa_phan_tich_that}


# ═════════════════════════════════ hàm thuần ═════════════════════════════════════════════════
def _do(nguon: str, tt: str, chi_tiet: List[str]) -> Dict[str, Any]:
    return {"nguon": nguon, "tt": tt, "chi_tiet": [str(x) for x in chi_tiet]}


def _loi(nguon: str, exc: BaseException) -> Dict[str, Any]:
    if isinstance(exc, (KeyboardInterrupt, SystemExit)):
        raise exc
    return _do(nguon, CHUA_DO_TT, [f"phép đo hỏng — {type(exc).__name__}: {str(exc)[:200]}"])


def gop(ds: List[Dict[str, Any]]) -> str:
    """🔴 nếu có phép đo đỏ; ⚪ nếu còn phép đo chưa đo hoặc KHÔNG có phép đo nào áp dụng; còn lại 🟢."""
    co = [x for x in ds if x["tt"] != KAD]
    if any(x["tt"] == DO for x in co):
        return DO
    if not co or any(x["tt"] != XANH for x in co):
        return CHUA_DO_TT
    return XANH


def dieu_kien_cong(so: Dict[str, Any], kiem: Dict[str, Any]) -> Dict[str, Any]:
    """(a) mọi cổng G0–G10 khoá xanh trong sổ khoá; sổ không có dòng đỏ/vàng."""
    xanh = set(kiem.get("xanh") or [])
    cong_so = so.get("cong") if isinstance(so.get("cong"), dict) else {}
    chua = [g for g in Q.CONG if g not in xanh]
    ct: List[str] = [f"sổ khoá: {x}" for x in (kiem.get("do") or [])]
    ct += [f"sổ khoá: {x}" for x in (kiem.get("vang") or [])]
    if kiem.get("chua_chup"):
        ct.insert(0, "đề tài chưa có sổ khoá — chưa cổng nào được khoá")
    for g in chua:
        e = cong_so.get(g)
        ct.append(f"{g}: " + ("có trong sổ nhưng chưa xanh (xem dòng sổ khoá)" if e else "CHƯA khoá"))
    tt = DO if (chua or kiem.get("do") or kiem.get("vang") or kiem.get("chua_chup")) else XANH
    khoa = {g: {"phien_ban": (cong_so.get(g) or {}).get("phien_ban_hien_hanh"),
                "bam": (cong_so.get(g) or {}).get("bam")} for g in Q.CONG if g in xanh}
    return {"tt": tt, "chua_khoa": chua, "da_khoa": sorted(xanh, key=Q.CONG.index), "khoa": khoa, "chi_tiet": ct}


LOAI_DO_CHUAN = ("KHOA_KHONG_DAT", "DANG_MO_CO_KIEM_SOAT", "TU_CHOI_KHOA", "KHOA_SONG_CHUA_VAO_SO",
                 "CHO_KHAU_TRUOC_CAPA", "PHAI_MO_LAI_THEO_CAPA", "CHO_DONG_CAPA")


def dieu_kien_chuan(kt: Dict[str, Any], study: str) -> Dict[str, Any]:
    """(b) mọi khoá hiện có đạt chuẩn khoá HIỆN HÀNH; khoá lệch chuẩn ⇒ việc CAPA VD-07."""
    ct: List[str] = []
    co_do = co_chua_do = False
    for x in kt.get("khau") or []:
        g, loai = x.get("gate"), x.get("loai")
        if loai == "KHOA_DAT":
            continue
        ly = "; ".join(str(v)[:140] for v in (list(x.get("do") or []) + list(x.get("chua_do") or []))[:3])
        if loai == "KHOA_KHONG_DAT":
            co_do = True
            ct.append(f"{g}: khoá LỆCH CHUẨN hiện hành — mở CAPA VD-07 (`capa.py mo` phạm vi đề tài {study}, cổng {g}) "
                      f"rồi mở phiên bản mới theo P-13: {ly}")
        elif loai in LOAI_DO_CHUAN:
            co_do = True
            ghi = (x.get("theo_capa") or {}).get("ghi_chu") if isinstance(x.get("theo_capa"), dict) else None
            ct.append(f"{g}: {loai} — {ghi or ly or 'chưa phải khoá đạt chuẩn'}")
        else:  # KHOA_CON_CHUA_DO hoặc loại lạ ⇒ không tuyên đạt
            co_chua_do = True
            ct.append(f"{g}: {loai} — {ly or 'còn ô chưa đo'}")
    for v in kt.get("loi") or []:
        co_chua_do = True
        ct.append(f"lỗi đo: {v}")
    if not (kt.get("khau") or []) and not kt.get("loi"):
        co_do = True
        ct.append("chưa có khoá nào để chấm chuẩn")
    tt = DO if co_do else (CHUA_DO_TT if co_chua_do else XANH)
    return {"tt": tt, "chi_tiet": ct}


def dieu_kien_capa(ds: List[Dict[str, Any]], kiem: Dict[str, Any]) -> Dict[str, Any]:
    """(c) không còn CAPA nào chưa đóng; sổ CAPA không có dòng đỏ."""
    ct: List[str] = []
    mo = []
    for c in ds:
        if c.get("_hong"):
            ct.append(f"{c.get('ma')}: tệp CAPA hỏng")
            mo.append(c.get("ma"))
        elif c.get("trang_thai") not in CAPA_XONG:
            mo.append(c.get("ma"))
            ct.append(f"{c.get('ma')} ({c.get('trang_thai')}, {c.get('muc_do')}): CAPA chưa đóng")
    ct += [f"sổ CAPA: {x}" for x in (kiem.get("do") or [])]
    tt = DO if (mo or kiem.get("do")) else XANH
    return {"tt": tt, "capa_mo": mo, "chi_tiet": ct}


GIAI_THICH_CHAN = {
    "missing_DATA_LOCK_manifest": "chưa có DATA_LOCK_manifest.json — chưa khoá bằng tools/lock_analysis_dataset.py",
    "analysis_allowed_false": "manifest khoá không cho phân tích (analysis_allowed ≠ true)",
    "locked_dataset_path_missing": "manifest khoá không chỉ tệp dữ liệu khoá",
    "locked_dataset_missing": "tệp dữ liệu khoá không còn ở đường dẫn manifest chỉ định",
    "locked_dataset_checksum_missing": "manifest khoá không ghi sha256",
    "locked_dataset_checksum_mismatch": "sha256 tệp dữ liệu khoá đo lại KHÁC manifest — dữ liệu đổi sau khi khoá",
}


def dieu_kien_phan_tich(kp: Dict[str, Any]) -> Dict[str, Any]:
    """(e) dữ liệu phân tích còn đúng bản khoá và mọi kết quả G6 xuất phát từ bản khoá đó (đo sống)."""
    ct: List[str] = []
    chan = [str(x) for x in (kp.get("chan") or [])]
    for x in chan:
        ct.append(f"chốt khoá dữ liệu: {GIAI_THICH_CHAN.get(x, x)}")
    g6 = [x for x in (kp.get("g6") or []) if isinstance(x, dict)]
    lech_g6 = [x for x in g6 if x.get("dat") is False]
    chua_g6 = [x for x in g6 if x.get("dat") is not True and x.get("dat") is not False]
    for x in lech_g6 + chua_g6:
        dau = "🔴" if x.get("dat") is False else "⚪"
        ct.append(f"{x.get('ma') or 'G6-AUTO-14'} {dau} {str(x.get('chi_tiet') or '')[:220]}")
    if chan or lech_g6:
        tt = DO
    elif chua_g6 or not g6:
        tt = CHUA_DO_TT
        if not g6:
            ct.append("G6-AUTO-14 không trả kết quả — chưa đo được nguồn gốc dữ liệu của kết quả")
    else:
        tt = XANH
        sha = str(kp.get("sha256") or "")
        ct.append(f"bộ dữ liệu khoá {kp.get('tep_khoa') or '?'} khớp manifest (sha256 {sha[:12]}…); "
                  "mọi kết quả G6 xuất phát từ bản khoá này")
    return {"tt": tt, "sha256": kp.get("sha256") if tt == XANH else None, "chi_tiet": ct}


def do_cot_ma_tran(mt: Dict[str, Any], cot: str) -> Dict[str, Any]:
    """Một cột ma trận 8 nguyên tắc qua mọi phần đề cương: 🔴 nếu có ô đỏ; ⚪ nếu có ô chưa đo; KAD nếu mọi ô KAD."""
    o = mt.get("o") or {}
    tts = [(p, (o[p].get(cot) or {}).get("trang_thai")) for p in o if isinstance(o[p], dict)]
    nhan = f"ma trận 8 nguyên tắc — cột {cot}"
    if not tts:
        return _do(nhan, CHUA_DO_TT, ["ma trận không có ô nào (chưa có đề cương?)"])
    dem = {t: sum(1 for _, x in tts if x == t) for t in (XANH, DO, CHUA_DO_TT, KAD)}
    la = [p for p, x in tts if x not in (XANH, DO, CHUA_DO_TT, KAD)]
    ct = [f"{len(tts)} phần: 🟢 {dem[XANH]} · 🔴 {dem[DO]} · ⚪ {dem[CHUA_DO_TT]} · không áp dụng {dem[KAD]}"]
    ct += [f"🔴 phần {p}" for p, x in tts if x == DO][:4]
    ct += [f"⚪ phần {p}" for p, x in tts if x == CHUA_DO_TT][:4]
    if dem[DO]:
        tt = DO
    elif dem[CHUA_DO_TT] or la:
        tt = CHUA_DO_TT
    elif dem[XANH]:
        tt = XANH
    else:
        tt = KAD
    return _do(nhan, tt, ct)


def do_truc_tong(mt: Dict[str, Any], khoa: str) -> Dict[str, Any]:
    nhan = f"trục tổng đề cương — {khoa}"
    for t in mt.get("truc_tong") or []:
        if t.get("khoa") == khoa:
            tt = t.get("trang_thai")
            ct = [f"{x.get('nguon')}: {BIEU_TUONG.get(x.get('trang_thai'), '?')}" for x in t.get("thanh_phan") or []
                  if x.get("trang_thai") != XANH][:5]
            return _do(nhan, tt if tt in (XANH, DO, CHUA_DO_TT) else CHUA_DO_TT, ct or ["mọi thành phần 🟢"])
    return _do(nhan, CHUA_DO_TT, ["trục tổng không có trong kết quả ma trận"])


def do_truc_chuan_khoa(kt: Dict[str, Any], truc: str) -> Dict[str, Any]:
    """Một trục của chuẩn khoá gom qua MỌI khâu G0–G10; khâu chưa khoá (chưa chấm) ⇒ ⚪."""
    nhan = f"chuẩn khoá trục {truc} — mọi khâu"
    theo = {x.get("gate"): x for x in kt.get("khau") or []}
    ct: List[str] = []
    co_do = co_chua = False
    for g in Q.CONG:
        x = theo.get(g)
        if x is None:
            co_chua = True
            ct.append(f"{g}: chưa khoá — trục chưa chấm")
            continue
        r = (x.get("truc") or {}).get(truc) or {}
        if r.get("do"):
            co_do = True
            ct.append(f"{g}: " + "; ".join(str(v)[:120] for v in r["do"][:2]))
        elif r.get("chua_do") or not r:
            co_chua = True
            ly = "; ".join(str(v)[:120] for v in (r.get("chua_do") or [])[:2])
            ct.append(f"{g}: ⚪ " + (ly or "không có kết quả"))
    tt = DO if co_do else (CHUA_DO_TT if co_chua else XANH)
    return _do(nhan, tt, ct or ["mọi khâu 🟢"])


def do_nam_truc_khau(kt: Dict[str, Any], truc: str) -> Dict[str, Any]:
    """Trục `truc` của KIỂM CUỐI NĂM TRỤC từng cổng (`chuan_khoa` trục nam_truc — 10/12/2026) qua MỌI khâu G0–G10:
    cổng nào 🔴 trục đó ⇒ 🔴; khâu chưa khoá / chưa có kết quả năm trục ⇒ ⚪."""
    nhan = f"kiểm cuối năm trục của từng cổng — {truc}"
    theo = {x.get("gate"): x for x in kt.get("khau") or []}
    ct: List[str] = []
    co_do = co_chua = False
    for g in Q.CONG:
        r = ((((theo.get(g) or {}).get("truc") or {}).get("nam_truc") or {}).get("nam") or {}).get(truc) or {}
        k = r.get("ket")
        if k == "CHUA_DAT":
            co_do = True
            ct.append(f"{g}: 🔴 " + "; ".join(x.get("nguon", "") for x in r.get("phep_do") or []
                                              if x.get("tt") == "do")[:140])
        elif k != "DAT":
            co_chua = True
            ct.append(f"{g}: ⚪ " + ("chưa khoá — chưa có kết quả năm trục" if not r else "còn phép đo chưa đo được"))
    tt = DO if co_do else (CHUA_DO_TT if co_chua else XANH)
    return _do(nhan, tt, ct or ["mọi cổng 🟢 ở trục này"])


def do_cong_dao_duc(cong: Dict[str, Any]) -> Dict[str, Any]:
    thieu = [g for g in CONG_DAO_DUC if g not in (cong.get("da_khoa") or [])]
    return _do("G2 (đạo đức · đăng ký) và G9 (liêm chính tác giả) đã khoá xanh", DO if thieu else XANH,
               [f"{g} chưa khoá" for g in thieu] or ["G2, G9 khoá xanh trong sổ"])


def do_so_capa(kiem: Dict[str, Any]) -> Dict[str, Any]:
    do = list(kiem.get("do") or [])
    vang = list(kiem.get("vang") or [])
    chua = [v for v in vang if "chưa đo được" in str(v)]
    van = [v for v in vang if v not in chua]
    tt = DO if (do or van) else (CHUA_DO_TT if chua else XANH)
    return _do("sổ CAPA sạch (`capa.kiem_so`)", tt, (do + van + chua)[:6] or [f"{kiem.get('tong', 0)} CAPA, không lỗi"])


def do_hieu_luc(hl: Dict[str, Any]) -> Dict[str, Any]:
    ket = hl.get("ket")
    tt = {"DAT": XANH, "KHONG_DAT": DO}.get(str(ket), CHUA_DO_TT)
    ct = list(hl.get("do") or []) + [f"lỗi đo: {x}" for x in hl.get("loi") or []]
    return _do("hiệu lực biện pháp khoá (`so_khoa.hieu_luc`)", tt, ct[:5] or [f"{ket}: {hl.get('chi_tieu')}"])


def do_so_khoa_nguyen_ven(kiem: Dict[str, Any]) -> Dict[str, Any]:
    do = list(kiem.get("do") or [])
    if kiem.get("chua_chup"):
        return _do("sổ khoá + vết kiểm toán nguyên vẹn", DO, do + ["chưa có sổ khoá"])
    return _do("sổ khoá + vết kiểm toán nguyên vẹn", DO if do else XANH, do[:5] or ["không sửa tay, không khoá bị phá"])


def _goi_nguon(nhan: str, fn: Callable[..., Any], *args: Any) -> Tuple[Optional[Any], Optional[Dict[str, Any]]]:
    try:
        return fn(*args), None
    except BaseException as exc:  # noqa: BLE001 — lỗi đo ⇒ ⚪, không bao giờ xanh; ngắt/thoát vẫn ném lại
        return None, _loi(nhan, exc)


def danh_gia(study: str, goc: Path = BASE, *, nguon: Optional[Nguon] = None) -> Dict[str, Any]:
    """Đánh giá khoá đề tài (CHỈ ĐỌC). Trả {study, ket, dieu_kien{cong,chuan,capa,truc,phan_tich}, truc, bien_ban}.

    Mọi phép đo chạy trong `han_bien_nhan_de_tai.giai_doan_khoa_de_tai()` (bác sĩ 14/12/2026): đây là lúc DUY NHẤT hạn
    biên nhận kiểm rút bài / xác minh PMID áp đầy đủ — kiểm lại toàn diện G0–G10, biên nhận quá hạn ⇒ ⚪ cho tới khi
    chạy lại kiểm rút bài."""
    with HB.giai_doan_khoa_de_tai():
        return _danh_gia(study, goc, nguon=nguon)


def _danh_gia(study: str, goc: Path, *, nguon: Optional[Nguon]) -> Dict[str, Any]:
    ng = {**nguon_that(), **(nguon or {})}
    goc = Path(goc)
    out_dir = goc / "exports" / study
    qd = Q.thu_muc_qms(study, goc)
    try:
        meta = Q.doc_json(out_dir / "study_meta.json")
    except (OSError, ValueError):
        meta = None

    so, e_so = _goi_nguon("sổ khoá", ng["so"], qd)
    kiem_so, e_kiem = _goi_nguon("sổ khoá kiểm", ng["so_khoa_kiem"], qd, out_dir, meta)
    if e_so or e_kiem:
        cong = {"tt": CHUA_DO_TT, "chua_khoa": list(Q.CONG), "da_khoa": [], "khoa": {},
                "chi_tiet": (e_so or e_kiem)["chi_tiet"]}
        so = so if isinstance(so, dict) else {}
    else:
        cong = dieu_kien_cong(so, kiem_so)

    kt, e_kt = _goi_nguon("chuẩn khoá", ng["kiem_toan"], study, goc)
    chuan = ({"tt": CHUA_DO_TT, "chi_tiet": e_kt["chi_tiet"]} if e_kt else dieu_kien_chuan(kt, study))
    kt = kt if isinstance(kt, dict) else {"khau": [], "loi": ["không đo được"]}

    ds, e_ds = _goi_nguon("CAPA", ng["capa_ds"], qd)
    ck, e_ck = _goi_nguon("sổ CAPA", ng["capa_kiem"], qd)
    if e_ds or e_ck:
        capa = {"tt": CHUA_DO_TT, "capa_mo": [], "chi_tiet": (e_ds or e_ck)["chi_tiet"]}
    else:
        capa = dieu_kien_capa(ds, ck)

    mt, e_mt = _goi_nguon("ma trận 8 nguyên tắc", ng["ma_tran"], out_dir, study)
    hl, e_hl = _goi_nguon("hiệu lực biện pháp khoá", ng["hieu_luc"], goc, study)
    kc, e_kc = _goi_nguon("kiểm chéo G6", ng["kiem_cheo"], out_dir)
    sc, e_sc = _goi_nguon("sổ cái phê duyệt", ng["so_cai"], study, goc)
    kp, e_kp = _goi_nguon("khoá phân tích", ng["khoa_phan_tich"], study, goc)
    phan_tich = ({"tt": CHUA_DO_TT, "sha256": None, "chi_tiet": e_kp["chi_tiet"]} if e_kp
                 else dieu_kien_phan_tich(kp if isinstance(kp, dict) else {}))

    truc: Dict[str, Dict[str, Any]] = {}
    for khoa, ten in TRUC:
        pd: List[Dict[str, Any]] = []
        for cot in COT_MA_TRAN[khoa]:
            pd.append(e_mt or do_cot_ma_tran(mt, cot))
        for tk in TRUC_TONG_MA_TRAN[khoa]:
            pd.append(e_mt or do_truc_tong(mt, tk))
        for tck in TRUC_CHUAN_KHOA[khoa]:
            pd.append(e_kt or do_truc_chuan_khoa(kt, tck))
        pd.append(e_kt or do_nam_truc_khau(kt, khoa))  # trục cùng tên ở kiểm cuối năm trục của MỌI cổng
        if khoa == "dao_duc":
            pd.append(do_cong_dao_duc(cong))
        if khoa == "chat_luong":
            pd.append(e_ck or do_so_capa(ck))
            pd.append(e_hl or do_hieu_luc(hl))
        if khoa == "truy_vet":
            pd.append(e_kiem or do_so_khoa_nguyen_ven(kiem_so))
            pd.append(e_sc or _do("sổ cái phê duyệt: chuỗi băm + dấu niêm phong", sc["tt"], sc["chi_tiet"]))
        if khoa == "tai_lap":
            pd.append(e_kc or _do("kiểm chéo G6 bằng phần mềm thứ hai", kc["tt"], kc["chi_tiet"]))
        truc[khoa] = {"ten": ten, "tt": gop(pd), "phep_do": pd}
    tt_truc = gop([{"tt": t["tt"]} for t in truc.values()])

    bb = kiem_bien_ban(qd, so if isinstance(so, dict) else {}, cong, phan_tich)
    dk = {"cong": cong, "chuan": chuan, "capa": capa, "truc": {"tt": tt_truc}, "phan_tich": phan_tich}
    tts = [cong["tt"], chuan["tt"], capa["tt"], tt_truc, phan_tich["tt"]] + ([DO] if bb["tt"] == DO else [])
    ket = CHUA_DAT if DO in tts else (CHUA_DO if CHUA_DO_TT in tts else DAT)
    kq = {"schema": SCHEMA, "study": study, "luc": Q.bay_gio(), "ket": ket, "dieu_kien": dk, "truc": truc,
          "bien_ban": bb,
          "luu_y": "Chỉ đọc — không ký, không đổi gate_params, không thay chữ ký PI. Cần bác sĩ kiểm chứng."}
    kq["bam"] = Q.bam({k: v for k, v in kq.items() if k not in ("luc", "bam")})
    return kq


# ═════════════════════════════════ biên bản khoá đề tài ═══════════════════════════════════════
def tep_bien_ban(qd: Path) -> Path:
    return Path(qd) / TEN_TEP


def _bam_bien_ban_ghi_cuoi(qd: Path) -> Optional[str]:
    sk = [s for s in V.su_kien_cua(qd, TEN_TEP) if s.get("loai") == LOAI_SU_KIEN]
    return (sk[-1].get("chi_tiet") or {}).get("bam_bien_ban") if sk else None


def kiem_bien_ban(qd: Path, so: Dict[str, Any], cong: Dict[str, Any],
                  phan_tich: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Biên bản hiện có: CHƯA CÓ · CÒN HIỆU LỰC · LỖI THỜI (cổng/bộ dữ liệu khoá đổi sau lúc khoá) · 🔴 SỬA TAY/HỎNG.

    Biên bản ghi sha256 bộ dữ liệu khoá (từ 11/12/2026): sha256 hiện hành khác ⇒ LỖI THỜI. Biên bản cũ không có trường
    này ⇒ chỉ so cổng như trước (điều kiện (e) vẫn đo sống mỗi lượt)."""
    p = tep_bien_ban(qd)
    if not p.is_file():
        return {"trang_thai": "CHUA_CO", "tt": KAD, "chi_tiet": ["đề tài chưa có biên bản khoá đề tài"]}
    try:
        bb = Q.doc_json(p)
    except (OSError, ValueError) as exc:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": [f"biên bản đọc hỏng: {type(exc).__name__}"]}
    ok, loi, _ = V.kiem_chuoi(qd)
    if not ok:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": [f"vết kiểm toán hỏng: {loi[0] if loi else '?'}"]}
    ghi = _bam_bien_ban_ghi_cuoi(qd)
    if ghi is None or ghi != Q.bam(bb):
        return {"trang_thai": "SUA_TAY", "tt": DO,
                "chi_tiet": ["biên bản khoá đề tài khác băm ghi ở vết kiểm toán — tạo/sửa ngoài công cụ"]}
    pbs = bb.get("phien_ban") or []
    if not pbs:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": ["biên bản không có phiên bản nào"]}
    cuoi = pbs[-1]
    cong_so = so.get("cong") if isinstance(so.get("cong"), dict) else {}
    doi = [g for g in Q.CONG if (cuoi.get("cong") or {}).get(g, {}).get("bam") != (cong_so.get(g) or {}).get("bam")]
    du_lieu_ghi = (cuoi.get("du_lieu_khoa") or {}).get("sha256") if isinstance(cuoi.get("du_lieu_khoa"), dict) else None
    if du_lieu_ghi and du_lieu_ghi != (phan_tich or {}).get("sha256"):
        return {"trang_thai": "LOI_THOI", "tt": KAD, "so": cuoi.get("so"), "doi": ["DU_LIEU_KHOA"],
                "chi_tiet": [f"khoá đề tài v{cuoi.get('so')} ({cuoi.get('khoa_luc')}) LỖI THỜI — bộ dữ liệu khoá không "
                             f"còn là bản sha256 {str(du_lieu_ghi)[:12]}… đã ghi lúc khoá; khoá lại dữ liệu có "
                             "kiểm soát rồi đạt lại đủ điều kiện mới `--ghi` phiên bản mới"]}
    if doi:
        return {"trang_thai": "LOI_THOI", "tt": KAD, "so": cuoi.get("so"), "doi": doi,
                "chi_tiet": [f"khoá đề tài v{cuoi.get('so')} ({cuoi.get('khoa_luc')}) LỖI THỜI — cổng đổi sau lúc "
                             f"khoá: {', '.join(doi)}; đạt lại đủ điều kiện thì `--ghi` nối phiên bản mới"]}
    return {"trang_thai": "CON_HIEU_LUC", "tt": KAD, "so": cuoi.get("so"),
            "chi_tiet": [f"khoá đề tài v{cuoi.get('so')} còn hiệu lực (khoá lúc {cuoi.get('khoa_luc')})"]}


def ghi_bien_ban(kq: Dict[str, Any], goc: Path, tac_nhan: Dict[str, str]) -> Dict[str, Any]:
    """Nối MỘT phiên bản khoá đề tài + MỘT sự kiện KHOA_DE_TAI. Từ chối khi kết luận không DAT (fail-closed)."""
    if kq.get("ket") != DAT:
        raise ValueError(f"kết luận {kq.get('ket')} — chỉ khoá đề tài khi DAT")
    loi = Q.kiem_tac_nhan(tac_nhan)
    if loi:
        raise ValueError("; ".join(loi))
    bbk = kq.get("bien_ban") or {}
    if bbk.get("trang_thai") == "CON_HIEU_LUC":
        return {"ghi": False, "ly_do": f"đã khoá v{bbk.get('so')} và không cổng nào đổi — không ghi thêm"}
    if bbk.get("tt") == DO:
        raise ValueError("biên bản hiện có hỏng/sửa tay — xử lý bằng CAPA trước, không ghi đè")
    study = kq["study"]
    qd = Q.thu_muc_qms(study, Path(goc))
    p = tep_bien_ban(qd)
    bb = Q.doc_json(p) if p.is_file() else {"schema": SCHEMA, "study": study, "phien_ban": []}
    so_pb = len(bb.get("phien_ban") or []) + 1
    pb = {"so": so_pb, "khoa_luc": Q.bay_gio(), "tac_nhan": {"vai": tac_nhan["vai"], "ma": tac_nhan["ma"]},
          "cong": kq["dieu_kien"]["cong"]["khoa"], "truc": {k: v["tt"] for k, v in kq["truc"].items()},
          "du_lieu_khoa": {"sha256": (kq["dieu_kien"].get("phan_tich") or {}).get("sha256")},
          "bam_danh_gia": kq["bam"], "thay_the": (so_pb - 1) if so_pb > 1 else None}
    bb["phien_ban"] = list(bb.get("phien_ban") or []) + [pb]
    qd.mkdir(parents=True, exist_ok=True)
    Q.ghi_json(p, bb)
    V.ghi_su_kien(qd, LOAI_SU_KIEN, TEN_TEP, tac_nhan,
                  f"khoá đề tài v{so_pb}: mọi cổng G0–G10 khoá đạt chuẩn hiện hành, 0 CAPA mở, năm trục 🟢, "
                  "dữ liệu khoá khớp manifest",
                  {"bam_bien_ban": Q.bam(bb), "phien_ban": so_pb, "bam_danh_gia": kq["bam"]})
    return {"ghi": True, "phien_ban": so_pb, "tep": p.as_posix()}


# ═════════════════════════════════ in báo cáo ════════════════════════════════════════════════
_TEN_DK = (("cong", "(a) Mọi cổng G0–G10 đã khoá trong sổ khoá"),
           ("chuan", "(b) Mọi khoá đạt chuẩn khoá HIỆN HÀNH"),
           ("capa", "(c) Không còn CAPA mở"),
           ("phan_tich", "(e) Khoá phân tích: dữ liệu khoá khớp manifest + mọi kết quả G6 từ bản khoá (đo sống)"))


def in_bao_cao(kq: Dict[str, Any], toi_da: int = 8) -> str:
    d = [f"KHOÁ ĐỀ TÀI · {kq['study']} — {BIEU_TUONG[kq['ket']]} {kq['ket']}"]
    for k, ten in _TEN_DK:
        x = kq["dieu_kien"][k]
        d.append(f"{BIEU_TUONG[x['tt']]} {ten}")
        if k == "cong" and x.get("da_khoa"):
            d.append(f"    đã khoá xanh: {', '.join(x['da_khoa'])}")
        for c in (x.get("chi_tiet") or [])[:toi_da]:
            d.append(f"    • {c}")
        n = len(x.get("chi_tiet") or [])
        if n > toi_da:
            d.append(f"    … +{n - toi_da} dòng (--json để xem đủ)")
    d.append(f"{BIEU_TUONG[kq['dieu_kien']['truc']['tt']]} (d) Năm trục kiểm cuối")
    for khoa, t in kq["truc"].items():
        d.append(f"    {BIEU_TUONG[t['tt']]} {t['ten']}")
        for p in t["phep_do"]:
            if p["tt"] == XANH:
                continue
            d.append(f"        {BIEU_TUONG.get(p['tt'], '?')} {p['nguon']}: "
                     + "; ".join(str(c)[:110] for c in p["chi_tiet"][:2]))
    bb = kq["bien_ban"]
    d.append(f"Biên bản khoá đề tài: {bb['trang_thai']} — {'; '.join(bb['chi_tiet'])}")
    if kq["ket"] != DAT:
        d.append(f"Khâu đang mở và việc kế tiếp: `python3 tools/buoc_dang_mo.py --study {kq['study']}`")
    d.append("⚪ không bao giờ là đạt. Chỉ đọc — không ký, không đổi gate_params, không thay chữ ký PI. "
             "Cần bác sĩ kiểm chứng.")
    return "\n".join(d)


def _de_tai_that(goc: Path) -> List[str]:
    import so_khoa as K  # noqa: PLC0415

    return K._de_tai_that(Path(goc) / "exports")


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Khoá đề tài (Study Lock) — mọi cổng khoá đạt chuẩn + năm trục kiểm cuối.")
    nhom = ap.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--study", help="mã đề tài trong exports/")
    nhom.add_argument("--tat-ca", action="store_true", help="mọi đề tài thật (chỉ đọc)")
    ap.add_argument("--goc", default=str(BASE), help="thư mục repo chứa exports/ (mặc định repo này)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ghi", action="store_true", help="ghi biên bản khoá đề tài — CHỈ khi kết luận DAT")
    ap.add_argument("--vai", default="he_thong")
    ap.add_argument("--ma", default="khoa_de_tai")
    a = ap.parse_args(argv)
    goc = Path(a.goc)
    if a.tat_ca and a.ghi:
        print("--ghi chỉ dùng với MỘT --study", file=sys.stderr)
        return 3
    if a.study and not Q.ma_de_tai_hop_le(a.study):
        print(f"mã đề tài không hợp lệ: {a.study!r}", file=sys.stderr)
        return 3
    ds = [a.study] if a.study else _de_tai_that(goc)
    if a.study and not (goc / "exports" / a.study).is_dir():
        print(f"không có thư mục đề tài exports/{a.study}", file=sys.stderr)
        return 3
    if not ds:
        print("⚪ không có đề tài thật nào để đo — không phải kết quả đạt", file=sys.stderr)
        return 2
    if a.ghi:
        # CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — P0, F3): đo bằng mã cũ thì «DAT» là của luật cũ ⇒ chặn TRƯỚC khi đo.
        import toan_ven_bo_may as TVBM  # noqa: PLC0415

        TVBM.dung_neu_bo_may_lech(goc / "exports" / a.study, f"khoa_de_tai --ghi --study {a.study}")
    kqs = [danh_gia(s, goc) for s in ds]
    ghi_kq: Optional[Dict[str, Any]] = None
    if a.ghi:
        try:
            ghi_kq = ghi_bien_ban(kqs[0], goc, {"vai": a.vai, "ma": a.ma})
        except ValueError as exc:
            ghi_kq = {"ghi": False, "ly_do": str(exc)}
    if a.json:
        print(json.dumps(kqs[0] if a.study else kqs, ensure_ascii=False, indent=1, default=str))
    else:
        print("\n\n".join(in_bao_cao(k) for k in kqs))
    if ghi_kq is not None:
        print(("✍️ đã ghi biên bản khoá đề tài v{phien_ban}: {tep}".format(**ghi_kq) if ghi_kq.get("ghi")
               else f"không ghi biên bản — {ghi_kq.get('ly_do')}"), file=sys.stderr if a.json else sys.stdout)
    ma = [MA_THOAT[k["ket"]] for k in kqs]
    return 1 if 1 in ma else (2 if 2 in ma else 0)


if __name__ == "__main__":
    sys.exit(main())
