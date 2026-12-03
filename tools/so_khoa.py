#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SỔ KHOÁ (Locking) — khâu đã khoá thì nội dung đứng yên; muốn sửa phải MỞ KHOÁ CÓ KIỂM SOÁT qua CAPA (30/11/2026).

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
Sổ: `exports/<mã>/qms/SO_KHOA.json`. Không ký, không đổi cờ cổng, không sửa tài liệu cổng.

Lệnh:
  python3 tools/so_khoa.py kiem --study <mã>                              # mã 1 khi 🔴
  python3 tools/so_khoa.py chup --study <mã> [--ghi] --vai he_thong --ma so_khoa   # chạy bộ chấm sống (chậm)
  python3 tools/so_khoa.py mo   --study <mã> --cong G4 --capa CAPA-YYYYMMDD-NN --ly-do "…" --vai agent --ma dieu-phoi-g4
  python3 tools/so_khoa.py du-bao --staged                 # pre-commit: mã 1 khi commit sẽ phá khoá
  python3 tools/so_khoa.py du-bao --so-voi origin/<nhánh>  # cả nhánh, trước khi gộp PR đề tài
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

SCHEMA = "so_khoa/v1"
TEN_TEP = "SO_KHOA.json"
DUOI_NOI_DUNG = (".md", ".json", ".csv", ".r", ".py", ".txt", ".yaml", ".yml")
_LOAI_TRU = re.compile(r"QUALITY_REPORT|\.bak|~\$")
CAPA_MO_DUOC = ("MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC")
MA_THOAT_CONG_KHOA = 2  # trùng gate_contract.EXIT_BLOCKED — cổng bị chặn, không phải lỗi công cụ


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


def noi_dung_khoa(out_dir: Path, gate: str, meta: Optional[Dict[str, Any]] = None) -> Tuple[str, List[str]]:
    """(dấu vân tay, danh sách tên tệp) của nội dung khoá cổng `gate`."""
    import cong_song as CS  # noqa: PLC0415

    if meta is None:
        try:
            meta = Q.doc_json(Path(out_dir) / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
    gp = ((meta or {}).get("gate_params") or {}).get(gate)
    tep = tep_noi_dung(out_dir, gate)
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


def kiem(qms_dir: Path, out_dir: Path, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Kiểm RẺ — không chạy bộ chấm. Trả {do, vang, xanh, chua_chup}."""
    so = doc_so(qms_dir)
    do: List[str] = []
    vang: List[str] = []
    xanh: List[str] = []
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
        return {"do": do, "vang": vang, "xanh": xanh, "chua_chup": True}
    import capa as C  # noqa: PLC0415

    for gate in Q.CONG:
        e = (so.get("cong") or {}).get(gate)
        if not e:
            continue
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
                vang.append(f"{gate}: đang MỞ CÓ KIỂM SOÁT bởi {mo_boi} — sửa tại nguồn, kiểm lại, rồi khoá lại")
            continue
        if bam_nay != e.get("bam"):
            do.append(f"{gate}: KHOÁ BỊ PHÁ — nội dung đổi sau khi khoá mà không có CAPA mở khoá")
        elif e.get("can_cham_lai_vi"):
            vang.append(f"{gate}: khâu trước ({e['can_cham_lai_vi']}) đã sửa có kiểm soát — cần chấm sống lại {gate}")
        else:
            xanh.append(gate)
    return {"do": do, "vang": vang, "xanh": xanh, "chua_chup": False}


TrangThaiKhoa = Callable[[str, Path], Dict[str, bool]]


def trang_thai_khoa_that(study: str, out_dir: Path) -> Dict[str, bool]:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    kq = BDM.phan_tich(study, out_dir)
    # Chấm sống THÔ (`da_khoa_song`): `da_khoa` coi cổng đang mở bởi CAPA là chưa khoá (03/12/2026) — dùng nó ở đây thì
    # `chup` không bao giờ khoá lại được cổng vừa sửa có kiểm soát.
    return {r["gate"]: r.get("da_khoa_song", r["da_khoa"]) is True for r in kq["cong"]}


def chup(qms_dir: Path, out_dir: Path, study: str, tac_nhan: Dict[str, str], *, ghi: bool = False,
         trang_thai: TrangThaiKhoa = trang_thai_khoa_that, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Đồng bộ sổ với trạng thái khoá SỐNG. `ghi=False` ⇒ chỉ báo kế hoạch."""
    khoa = trang_thai(study, out_dir)
    so = copy.deepcopy(doc_so(qms_dir))
    so.setdefault("schema", SCHEMA)
    so["study"] = study
    cong = so.setdefault("cong", {})
    viec: List[Tuple[str, str, str, Dict[str, Any]]] = []  # (loại, cổng, lý do, chi tiết)
    for i, gate in enumerate(Q.CONG):
        e = cong.get(gate)
        if e and e.get("can_cham_lai_vi") and khoa.get(gate):
            e.pop("can_cham_lai_vi", None)
            viec.append(("KHOA", gate, f"{gate}: chấm sống lại đã khoá sau khi khâu trước sửa có kiểm soát", {}))
        if not khoa.get(gate):
            continue
        bam_nay, tep = noi_dung_khoa(out_dir, gate, meta)
        if not e:
            cong[gate] = {"bam": bam_nay, "tep": tep, "khoa_luc": Q.bay_gio(), "mo_boi_capa": None}
            viec.append(("KHOA", gate, f"{gate}: ghi khoá (chấm sống đang khoá)", {"bam": bam_nay}))
            continue
        if bam_nay == e.get("bam"):
            if e.get("mo_boi_capa"):
                ma = e["mo_boi_capa"]
                e.update({"mo_boi_capa": None, "khoa_luc": Q.bay_gio()})
                viec.append(("KHOA", gate, f"{gate}: khoá lại không đổi nội dung (đóng phần mở của {ma})",
                             {"capa": ma}))
            continue
        if e.get("mo_boi_capa"):
            ma = e["mo_boi_capa"]
            bam_cu = e.get("bam")
            e.update({"bam": bam_nay, "tep": tep, "khoa_luc": Q.bay_gio(), "mo_boi_capa": None})
            viec.append(("KHOA", gate, f"{gate}: khoá lại sau sửa có kiểm soát ({ma})",
                         {"capa": ma, "bam_cu": bam_cu, "bam_moi": bam_nay}))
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
        for loai, gate, ly_do, ct in viec:
            _luu_so(qms_dir, so, loai, gate, tac_nhan, ly_do, ct)
        if not viec and not tep_so(qms_dir).is_file():
            pass  # chưa khâu nào khoá — không tạo sổ rỗng
    return {"viec": [(lo, g, ly) for lo, g, ly, _ in viec], "khoa_song": khoa, "da_ghi": ghi}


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
    return (f"{gate} đang KHOÁ trong sổ khoá (khoá lúc {e.get('khoa_luc') or '?'}) — công cụ không ghi đè tài liệu "
            f"của cổng đã khoá. Muốn sửa: mở CAPA (`capa.py mo`), rồi `so_khoa.py mo --study <mã> --cong {gate} "
            f"--capa <mã CAPA> --ly-do …`; sửa xong khoá lại bằng `so_khoa.py chup --study <mã> --ghi`.")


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


def du_bao(so: Any, out_dir: Path, cham: Set[str], meta: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
    """Cổng nào trong `cham` sẽ PHÁ khoá của sổ `so` (sổ cây chính) nếu nội dung ở `out_dir` vào cây chính.

    🔴 khi cổng đang KHOÁ, không mở bởi CAPA, và dấu nội dung ở `out_dir` ≠ dấu khoá. 🟡 khi đang mở bởi CAPA
    (sửa có kiểm soát). Sổ/mục sổ sai cấu trúc ⇒ 🔴 (fail-closed, như `chan_ghi_cong_khoa`)."""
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
        bam_nay, _ = noi_dung_khoa(out_dir, gate, meta)
        if bam_nay != e.get("bam"):
            do.append(f"{gate}: đang KHOÁ ở cây chính (lúc {e.get('khoa_luc') or '?'}) — thay đổi này sẽ PHÁ KHOÁ "
                      f"khi vào cây chính. Mở CAPA trên CÂY CHÍNH trước: `capa.py mo --study <mã> …` rồi "
                      f"`so_khoa.py mo --study <mã> --cong {gate} --capa <mã CAPA> --ly-do …`")
    return {"do": do, "vang": vang}


def _git(repo: Path, *args: str) -> Optional[str]:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120)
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
    for duong in (x for x in ds.split("\0") if x):
        m = _RE_TEP_DE_TAI.match(duong)
        if m:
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
    for duong in (x for x in ds.split("\0") if x):
        m = _RE_TEP_DE_TAI.match(duong)
        if not m or m.group(2) != TEP_DE_CUONG_NOP.format(s=m.group(1)):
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
                  f"{gate} --capa <mã CAPA> --ly-do …`, sửa và khoá lại, rồi mới đổi đề cương nộp")
    return {"do": do, "vang": vang}


def thu_muc_cay_chinh(repo: Path) -> Tuple[Path, str]:
    """(gốc cây chính, ghi chú). Sổ khoá chỉ có ở cây chính — `git config ebm.cayChinh`; không cấu hình ⇒ chính repo
    đang đứng (ghi chú nói rõ để người đọc biết đang so với sổ nào)."""
    cay = (_git(repo, "config", "--get", "ebm.cayChinh") or "").strip()
    if cay:
        return Path(cay), ""
    return Path(repo), "không có `git config ebm.cayChinh` — dùng sổ khoá của chính repo này"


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
        kq = du_bao(so, out, tt.get(study, set()))
        do += [f"{study} · {x}" for x in kq["do"]]
        vang += [f"{study} · {x}" for x in kq["vang"]]
        if bo.get(study):
            kb = du_bao_nguon_bo(so, out, study, bo[study])
            do += [f"{study} · {x}" for x in kb["do"]]
            vang += [f"{study} · {x}" for x in kb["vang"]]
    return {"do": do, "vang": vang, "xam": xam, "ghi_chu": ghi_chu}


def mo(qms_dir: Path, gate: str, ma_capa: str, tac_nhan: Dict[str, str], ly_do: str) -> Dict[str, Any]:
    import capa as C  # noqa: PLC0415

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
    e["mo_boi_capa"] = ma_capa
    e["mo_luc"] = Q.bay_gio()
    sau = [g for g in Q.CONG[Q.CONG.index(gate) + 1:] if g in so["cong"]]
    _luu_so(qms_dir, so, "MO_KHOA", gate, tac_nhan, f"mở khoá {gate} theo {ma_capa}: {ly_do}",
            {"capa": ma_capa, "khau_sau_da_khoa": sau})
    return {"gate": gate, "capa": ma_capa, "khau_sau_da_khoa": sau}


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
    p = sub.add_parser("mo")
    p.add_argument("--study", required=True)
    p.add_argument("--cong", required=True)
    p.add_argument("--capa", required=True)
    p.add_argument("--ly-do", required=True)
    p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", required=True)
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
    out = Q.thu_muc_de_tai(a.study)
    if not out.is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 2
    qd = Q.thu_muc_qms(a.study)
    try:
        if a.viec == "kiem":
            kq = kiem(qd, out)
            if kq["chua_chup"] and not kq["do"]:
                print(f"⚪ {a.study}: chưa có sổ khoá — chạy `so_khoa.py chup --study {a.study} --ghi`")
                return 0
            nhan = "🔴" if kq["do"] else ("🟡" if kq["vang"] else "🟢")
            print(f"{nhan} sổ khoá {a.study}: nguyên vẹn {len(kq['xanh'])} cổng ({', '.join(kq['xanh']) or '—'})")
            for x in kq["do"]:
                print(f"  🔴 {x}")
            for x in kq["vang"]:
                print(f"  🟡 {x}")
            return 1 if kq["do"] else 0
        if a.viec == "chup":
            kq = chup(qd, out, a.study, {"vai": a.vai, "ma": a.ma}, ghi=a.ghi)
            dang = [g for g, k in kq["khoa_song"].items() if k]
            print(f"Chấm sống: đang khoá {', '.join(dang) or '—'}")
            for lo, g, ly in kq["viec"]:
                print(f"  {'🔴' if lo == 'KHOA_BI_PHA' else '•'} {ly}")
            if not kq["viec"]:
                print("  (sổ đã khớp — không có gì ghi)")
            elif not a.ghi:
                print("  (chạy thử — thêm --ghi để ghi sổ + vết kiểm toán)")
            return 1 if any(lo == "KHOA_BI_PHA" for lo, _, _ in kq["viec"]) else 0
        kq = mo(qd, a.cong, a.capa, {"vai": a.vai, "ma": a.ma}, a.ly_do)
        print(f"✅ đã mở khoá {kq['gate']} theo {kq['capa']}"
              + (f" — khâu sau đã khoá sẽ phải chấm lại khi {kq['gate']} khoá lại: {', '.join(kq['khau_sau_da_khoa'])}"
                 if kq["khau_sau_da_khoa"] else ""))
        return 0
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
