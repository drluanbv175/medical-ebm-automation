#!/usr/bin/env python3
"""xac_nhan_lai_cong.py — GÓI KÝ để PI/thống kê viên XÁC NHẬN LẠI một cổng sau khi nội dung đã chốt bị sửa (04/12/2026).

VÌ SAO: bốn cổng G0 · G1 · G3 · G4 gắn xác nhận của người vào DẤU VÂN TAY của nội dung được chốt
(`gate_params.GN.dau_van_tay_chot` + `reviewed_at`; VÁ 04/10/2026, QĐ-7). Nội dung sửa sau khi xác nhận, chẳng hạn qua
một CAPA, thì dấu đổi, xác nhận cũ hết hiệu lực và tiêu chí về REVIEW. Đó là thiết kế đúng. Nhưng để xác nhận lại,
người có thẩm quyền phải tự mở `study_meta.json` gõ tay một chuỗi hex 16 ký tự cùng giờ ISO-8601: dễ sai, và không có
bản ghi «xác nhận lại vì sao, từ dấu nào sang dấu nào». Ca thật: CAPA-20261203-01 (BTM, G1) bổ sung R10–R13 vào sổ rủi
ro (#491); G1-HUMAN-08 về REVIEW, dấu bf5ea4ffe3612398 → 01bae922182beffc, governor chỉ ghi «👤 chờ người [PI]».

CÔNG CỤ LÀM BA VIỆC:
  1. `xem` (mặc định, agent chạy được): chấm SỐNG cổng bằng chính bộ chấm của cổng, in gói ký gồm tiêu chí, lý do
     REVIEW, dấu cũ → dấu hiện tại, tài liệu phải đọc lại kèm SHA-256, và DỰ KIẾN sau khi xác nhận (chấm thử trên bản
     sao tạm). Dự kiến không PASS nghĩa là còn điều kiện khác chưa đạt (vai trò, cờ xác nhận lần đầu…) ⇒ không phải
     việc «xác nhận lại»; công cụ nói rõ thiếu gì và không mời ký.
  2. `--xac-nhan` (CHỈ NGƯỜI CÓ THẨM QUYỀN TỰ CHẠY ở terminal): in lại gói, đòi gõ đúng «DONG-Y», rồi ghi ĐÚNG HAI
     trường `reviewed_at` (giờ máy, ISO-8601 có múi giờ) và `dau_van_tay_chot` (dấu do bộ chấm tính). Ghi xong thì
     chấm lại trên tệp thật: tiêu chí không PASS thì hoàn nguyên nguyên byte tệp cũ.
  3. PASS thì ghi lại báo cáo chất lượng của cổng và nối một dòng biên nhận vào `exports/<mã>/XAC_NHAN_LAI_CONG.jsonl`.

RANH GIỚI CỨNG:
  - Không ký sổ cái, không bật cờ xác nhận lần đầu (`*_confirmed`), không đổi `reviewed_by_role`, không đổi nội dung.
  - Rào máy: stdin không phải terminal (agent/pipe điều khiển) ⇒ từ chối `--xac-nhan` (mã 3), giống `trinh_ky_cong.py`.
  - Không tự tính dấu bằng công thức riêng: dấu lấy từ bộ chấm của cổng (`dau_van_tay_hien_tai` hoặc hành động của tiêu
    chí). Hai nguồn lệch nhau ⇒ không đo được (mã 2), không ghi.

Dùng:
    python3 tools/xac_nhan_lai_cong.py --study <mã> --gate G1             # xem gói (chạy khô)
    python3 tools/xac_nhan_lai_cong.py --study <mã> --gate G1 --json
    python3 tools/xac_nhan_lai_cong.py --study <mã> --gate G1 --xac-nhan  # người có thẩm quyền tự chạy
Mã thoát: 0 gói sẵn sàng (hoặc đã xác nhận xong / tiêu chí đã PASS) · 1 chưa xác nhận lại được hoặc người không gõ
DONG-Y · 2 không đo được · 3 tham số sai hoặc không có terminal.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

for _luong in (sys.stdout, sys.stderr):  # Windows cp1252 làm hỏng print() tiếng Việt — ép UTF-8
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import cong_song as CS  # noqa: E402

# Cổng → (mô-đun bộ chấm, mã tiêu chí xác nhận gắn dấu, vai được ghi trong gói). Thêm cổng mới chỉ khi bộ chấm của nó
# dùng `cong_song.xac_nhan_gan_noi_dung` trên gate_params.GN.{reviewed_at, dau_van_tay_chot}.
CONG_HO_TRO: Dict[str, Tuple[str, str, str]] = {
    "G0": ("g0_quality_gate", "G0-HUMAN-07", "PI/chủ nhiệm/nhà phương pháp"),
    "G1": ("g1_quality_gate", "G1-HUMAN-08", "PI/chủ nhiệm"),
    "G3": ("g3_quality_gate", "G3-HUMAN-06", "thống kê viên hoặc PI"),
    "G4": ("g4_quality_gate", "G4-HUMAN-08", "thống kê viên hoặc PI"),
}
TIEU_CHI_XAC_NHAN_LAI = frozenset(v[1] for v in CONG_HO_TRO.values())
CAU_DONG_Y = "DONG-Y"
TEP_BIEN_NHAN = "XAC_NHAN_LAI_CONG.jsonl"
_DAU_TRONG_HANH_DONG = re.compile(r'dau_van_tay_chot="([0-9a-f]{8,64})"')
# Bản sao tạm để chấm thử chỉ cần tệp văn bản; bỏ tệp nhị phân lớn (toàn văn PDF, Word…) cho nhanh.
_BO_QUA_KHI_CHEP = shutil.ignore_patterns("*.pdf", "*.docx", "*.xlsx", "*.pptx", "*.zip", "*.sav", "*.png", "*.jpg")


class KhongDoDuoc(RuntimeError):
    """Không đo được trạng thái cổng/tiêu chí — KHÔNG phải «chưa đạt», càng không phải «đạt»."""


def lenh_xem(study: str, gate: str) -> str:
    """Lệnh in gói ký — governor và hòm việc dùng chung để chỉ đúng một lối."""
    return f"python3 tools/xac_nhan_lai_cong.py --study {study} --gate {gate}"


def _nap_bo_cham(gate: str) -> Any:
    return importlib.import_module(CONG_HO_TRO[gate][0])


def cham(gate: str, study: str, out_dir: Path, repo_root: Path, *, ghi: bool = False,
         nap: Optional[Callable[[str], Any]] = None) -> Dict[str, Any]:
    """Chấm cổng bằng `evaluate_study` của chính bộ chấm (ghi=False: chỉ đọc)."""
    mod = (nap or _nap_bo_cham)(gate)
    kw: Dict[str, Any] = {"write": ghi}
    if gate == "G4":
        kw["repo_root"] = repo_root
    rep = mod.evaluate_study(study, Path(out_dir), **kw)
    if not isinstance(rep, dict):
        raise KhongDoDuoc(f"bộ chấm {gate} không trả báo cáo dạng dict")
    return rep


def tim_tieu_chi(report: Dict[str, Any], ma: str) -> Optional[Dict[str, Any]]:
    """Tìm tiêu chí theo mã trong mọi danh sách tiêu chí của báo cáo (human_criteria, approval…)."""
    for v in report.values():
        if isinstance(v, list):
            for row in v:
                if isinstance(row, dict) and row.get("id") == ma:
                    return row
    return None


def dau_hien_tai(report: Dict[str, Any], tieu_chi: Dict[str, Any]) -> str:
    """Dấu vân tay nội dung HIỆN TẠI do bộ chấm tính. Hai nguồn trong báo cáo phải khớp nhau."""
    tu_bao_cao = str(report.get("dau_van_tay_hien_tai") or "").strip().lower()
    m = _DAU_TRONG_HANH_DONG.search(str(tieu_chi.get("action") or ""))
    tu_hanh_dong = m.group(1).lower() if m else ""
    if tu_bao_cao and tu_hanh_dong and tu_bao_cao != tu_hanh_dong:
        raise KhongDoDuoc(f"hai nguồn dấu lệch nhau: báo cáo {tu_bao_cao} ≠ hành động tiêu chí {tu_hanh_dong}")
    dau = tu_bao_cao or tu_hanh_dong
    if not re.fullmatch(r"[0-9a-f]{8,64}", dau):
        raise KhongDoDuoc("bộ chấm không nêu dấu vân tay hiện tại")
    return dau


def _gate_params(meta: Dict[str, Any], gate: str) -> Dict[str, Any]:
    gp = meta.get("gate_params")
    g = gp.get(gate) if isinstance(gp, dict) else None
    return g if isinstance(g, dict) else {}


def _doc_meta(out_dir: Path) -> Tuple[bytes, Dict[str, Any]]:
    p = Path(out_dir) / "study_meta.json"
    try:
        goc = p.read_bytes()
        meta = json.loads(goc.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise KhongDoDuoc(f"không đọc được study_meta.json: {type(e).__name__}") from e
    if not isinstance(meta, dict):
        raise KhongDoDuoc("study_meta.json không phải đối tượng JSON")
    return goc, meta


def ghi_xac_nhan(out_dir: Path, gate: str, dau: str, thoi_diem: str) -> bytes:
    """Ghi ĐÚNG hai trường vào gate_params.<gate>; trả byte gốc để hoàn nguyên. Giữ thứ tự khoá và thụt lề 2."""
    goc, meta = _doc_meta(out_dir)
    gp = meta.setdefault("gate_params", {})
    if not isinstance(gp, dict):
        raise KhongDoDuoc("gate_params không phải đối tượng JSON")
    g = gp.setdefault(gate, {})
    if not isinstance(g, dict):
        raise KhongDoDuoc(f"gate_params.{gate} không phải đối tượng JSON")
    g["reviewed_at"] = thoi_diem
    g["dau_van_tay_chot"] = dau
    van_ban = json.dumps(meta, ensure_ascii=False, indent=2)
    if goc.endswith(b"\n"):
        van_ban += "\n"
    (Path(out_dir) / "study_meta.json").write_text(van_ban, encoding="utf-8", newline="\n")
    return goc


def _thoi_diem_bay_gio() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _chep_tam(out_dir: Path, study: str, tmp: Path) -> Path:
    dich = tmp / "exports" / study
    shutil.copytree(out_dir, dich, ignore=_BO_QUA_KHI_CHEP)
    return dich


def dung_goi(study: str, gate: str, repo_root: Path = REPO, *,
             nap: Optional[Callable[[str], Any]] = None) -> Dict[str, Any]:
    """Gói ký xác nhận lại (chỉ đọc). Ném KhongDoDuoc khi không đo được."""
    out_dir = Path(repo_root) / "exports" / study
    if not out_dir.is_dir():
        raise KhongDoDuoc(f"không có thư mục đề tài exports/{study}")
    ma = CONG_HO_TRO[gate][1]
    rep = cham(gate, study, out_dir, repo_root, nap=nap)
    tc = tim_tieu_chi(rep, ma)
    if tc is None:
        raise KhongDoDuoc(f"bộ chấm {gate} không phát tiêu chí {ma} (có thể dừng sớm vì cổng tiền đề)")
    _, meta = _doc_meta(out_dir)
    g = _gate_params(meta, gate)
    goi: Dict[str, Any] = {
        "schema": "xac_nhan_lai_cong/v1", "study": study, "gate": gate, "tieu_chi": ma,
        "nhan": tc.get("label"), "vai": CONG_HO_TRO[gate][2],
        "trang_thai": tc.get("status"), "ly_do": tc.get("evidence"),
        "trang_thai_cong": rep.get("status"),
        "reviewed_by_role": g.get("reviewed_by_role"), "reviewed_at_cu": g.get("reviewed_at"),
        "dau_cu": g.get("dau_van_tay_chot"),
        "tai_lieu": [{"ten": k, "path": v.get("path"), "sha256": v.get("sha256")}
                     for k, v in sorted((rep.get("artifact_manifest") or {}).items()) if isinstance(v, dict)],
    }
    if tc.get("status") == "PASS":
        goi.update(dau_moi=goi["dau_cu"], du_kien="PASS", san_sang=False,
                   ket_luan="tiêu chí đã PASS — xác nhận hiện có gắn đúng nội dung, không cần xác nhận lại")
        return goi
    dau = dau_hien_tai(rep, tc)
    goi["dau_moi"] = dau
    # Chấm thử trên bản sao tạm: nếu ghi hai trường mà tiêu chí vẫn chưa PASS thì đây không phải việc «xác nhận lại».
    with tempfile.TemporaryDirectory(prefix="xac-nhan-lai-") as t:
        tmp_root = Path(t)
        tmp_out = _chep_tam(out_dir, study, tmp_root)
        ghi_xac_nhan(tmp_out, gate, dau, _thoi_diem_bay_gio())
        tc_sau = tim_tieu_chi(cham(gate, study, tmp_out, tmp_root, nap=nap), ma) or {}
    goi["du_kien"] = tc_sau.get("status")
    goi["du_kien_ly_do"] = tc_sau.get("evidence")
    goi["san_sang"] = tc_sau.get("status") == "PASS"
    goi["ket_luan"] = (
        f"sẵn sàng: {goi['vai']} đọc lại các tài liệu nêu trên rồi tự chạy "
        f"`{lenh_xem(study, gate)} --xac-nhan` và gõ {CAU_DONG_Y}"
        if goi["san_sang"] else
        "CHƯA phải việc xác nhận lại: ghi dấu mới mà tiêu chí vẫn chưa PASS — còn điều kiện khác (xem «dự kiến»); "
        "hoàn thiện điều kiện đó trước, không mời ký"
    )
    return goi


def in_goi(goi: Dict[str, Any]) -> None:
    print(f"GÓI XÁC NHẬN LẠI {goi['gate']} — {goi['study']} · tiêu chí {goi['tieu_chi']}: {goi.get('nhan')}")
    print(f"- Người có thẩm quyền: {goi['vai']} · vai đã ghi: {goi.get('reviewed_by_role') or 'thiếu'}")
    print(f"- Hiện tại: {goi.get('trang_thai')} — {goi.get('ly_do')}")
    print(f"- Dấu vân tay: lúc xác nhận cũ {goi.get('dau_cu') or 'chưa có'} ({goi.get('reviewed_at_cu') or 'chưa có'})"
          f" → nội dung hiện tại {goi.get('dau_moi')}")
    if goi.get("tai_lieu"):
        print("- Tài liệu phải đọc lại trước khi xác nhận (SHA-256 lúc chấm):")
        for x in goi["tai_lieu"]:
            print(f"    {x['ten']}: {x.get('path')} · {str(x.get('sha256') or '')[:16]}…")
    if goi.get("du_kien_ly_do"):
        print(f"- Dự kiến sau khi xác nhận: {goi.get('du_kien')} — {goi.get('du_kien_ly_do')}")
    print(f"⇒ {goi['ket_luan']}")
    print("Không ký sổ cái, không đổi nội dung, không bật cờ xác nhận lần đầu. Cần bác sĩ kiểm chứng.")


def xac_nhan(study: str, gate: str, repo_root: Path = REPO, *, nhap: Callable[[str], str] = input,
             nap: Optional[Callable[[str], Any]] = None) -> int:
    """Luồng người có thẩm quyền tự chạy: gói → gõ DONG-Y → ghi hai trường → chấm lại → hoàn nguyên nếu chưa PASS."""
    goi = dung_goi(study, gate, repo_root, nap=nap)
    in_goi(goi)
    if goi.get("trang_thai") == "PASS":
        return 0
    if not goi.get("san_sang"):
        return 1
    tra_loi = nhap(f"\nĐã đọc lại các tài liệu trên và xác nhận nội dung hiện tại? Gõ {CAU_DONG_Y} để ghi: ")
    if str(tra_loi).strip() != CAU_DONG_Y:
        print("Không gõ đúng câu xác nhận ⇒ KHÔNG ghi gì.")
        return 1
    out_dir = Path(repo_root) / "exports" / study
    thoi_diem = _thoi_diem_bay_gio()
    goc = ghi_xac_nhan(out_dir, gate, goi["dau_moi"], thoi_diem)
    try:
        tc = tim_tieu_chi(cham(gate, study, out_dir, repo_root, nap=nap), goi["tieu_chi"]) or {}
    except Exception:
        (out_dir / "study_meta.json").write_bytes(goc)
        raise
    if tc.get("status") != "PASS":
        (out_dir / "study_meta.json").write_bytes(goc)
        print(f"Chấm lại trên tệp thật: {tc.get('status')} — {tc.get('evidence')} ⇒ ĐÃ HOÀN NGUYÊN study_meta.json.")
        return 1
    cham(gate, study, out_dir, repo_root, ghi=True, nap=nap)  # cập nhật báo cáo chất lượng + checkpoint của cổng
    bien_nhan = {"thoi_diem": thoi_diem, "gate": gate, "tieu_chi": goi["tieu_chi"],
                 "reviewed_by_role": goi.get("reviewed_by_role"), "dau_cu": goi.get("dau_cu"),
                 "dau_moi": goi["dau_moi"], "ly_do_truoc": goi.get("ly_do"),
                 "cong_cu": "tools/xac_nhan_lai_cong.py"}
    with (out_dir / TEP_BIEN_NHAN).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(bien_nhan, ensure_ascii=False) + "\n")
    print(f"✅ Đã xác nhận lại {goi['tieu_chi']} lúc {thoi_diem} (dấu {goi['dau_moi']}); biên nhận: "
          f"exports/{study}/{TEP_BIEN_NHAN}. Bước kế: `python3 tools/so_khoa.py kiem --study {study}`.")
    # Cổng sau chấm theo cổng này: báo cáo đã lưu của chúng chụp lúc cổng này còn mở ⇒ ghi lại ngay (23/12/2026).
    for x in CS.lam_tuoi_bao_cao(study, out_dir, repo_root, sau_cong=gate):
        print(f"  · báo cáo {x['gate']}: {x['lech']} ⇒ {x['ket']}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Gói ký xác nhận lại cổng (G0/G1/G3/G4) khi nội dung đã chốt bị sửa.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--gate", required=True, type=str.upper, choices=sorted(CONG_HO_TRO))
    ap.add_argument("--xac-nhan", action="store_true", help="người có thẩm quyền tự chạy ở terminal: gõ DONG-Y để ghi")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--goc", type=Path, default=REPO, help="thư mục chứa exports/ (mặc định: repo này)")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    try:
        if a.xac_nhan:
            if not sys.stdin.isatty():
                print("Từ chối: --xac-nhan chỉ chạy ở terminal có người gõ (stdin không phải terminal — agent/pipe "
                      "không được xác nhận thay). Chạy không có --xac-nhan để xem gói.", file=sys.stderr)
                return 3
            return xac_nhan(a.study, a.gate, a.goc)
        goi = dung_goi(a.study, a.gate, a.goc)
    except KhongDoDuoc as e:
        print(f"⚪ KHÔNG ĐO ĐƯỢC: {e}. «Không đo được» không phải «đạt». Cần bác sĩ kiểm chứng.", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(goi, ensure_ascii=False, indent=2))
    else:
        in_goi(goi)
    return 0 if (goi.get("san_sang") or goi.get("trang_thai") == "PASS") else 1


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
