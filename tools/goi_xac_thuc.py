#!/usr/bin/env python3
"""goi_xac_thuc.py — GÓI XÁC THỰC từng tiêu chí người (HUMAN) của một đề tài: máy kiểm xong, người chỉ xác thực.

VÌ SAO (bác sĩ 15/12/2026, nguyên văn):
  «Tất cả chốt duyệt,khoá SAP,khoá dữ liệu hãy tất cả vấn đề của người sẽ được máy kiểm tra và xác thực đầy đủ hết
  rồi,phần còn lại của người chỉ việc xác thực chứ không cần phải kiểm tra lại tất cả nữa»
  «Khi đưa một vấn đề tôi xác thực thì phải đảm bảo vấn đề đó đã được kiểm một cách trung thực nhất và đúng đắn nhất»

CÁCH LÀM (chỉ đọc — không ký, không ghi `gate_params`/sổ cái, không bật cờ xác nhận, không đổi loại tiêu chí):
  1. Với mỗi cổng: chấm SỐNG bằng bộ chấm thật (`hoi_dong_cong.cham_song`, write=False) và lập bảng trách nhiệm
     (`hoi_dong_cong.trach_nhiem`) — MỘT nguồn sự thật cho «phần máy của cổng đã xong chưa».
  2. Mỗi tiêu chí HUMAN của cổng (mã lấy từ `hoi_dong_cong.PHAN_CONG`) thành MỘT mục gói gồm: kết quả bộ chấm NGUYÊN
     VĂN (trạng thái + bằng chứng + hành động, không làm tròn), vai người xác thực và nhiệm vụ/agent lập hồ sơ (theo
     PHAN_CONG), agent rà độc lập, công cụ lập phần máy, và PHẦN NGƯỜI — điều máy KHÔNG kiểm được (sổ
     `config/goi_xac_thuc_tieu_chi_nguoi.json`).
  3. Ba chốt TRƯỚC KÝ của `approve_gate.py` chạy chỉ đọc (thứ tự khâu `buoc_dang_mo.khau_truoc_chua_khoa` · cửa vào
     `cua_vao_cong.kiem_thu_muc` · ba trục `nguyen_tac_cong.kiem_ba_truc` với ghi_vet=False — gồm nguyên tắc cổng, sổ
     khoá, CAPA mở, vết kiểm toán): còn lý do ⇒ không trình, vì người xác thực xong vẫn bị từ chối ký.
  3b. CHUẨN KHOÁ (27/12/2026, luật R-26 «gói ký chỉ trình khi `chuan_khoa.py kiem --truoc-ky` đạt»): chỉ đo khi mọi thứ
     khác đã sạch. Trước đó công cụ này báo G0 «sẵn sàng xác thực» trong khi chuẩn khoá nói chưa đo đủ, hai công cụ nói
     ngược nhau. G0, G1 của đề tài mới chưa chốt lần nào thì chưa có nội dung để xác thực từng mục: chủ nhiệm chốt một
     lần trên phiếu đề xuất (`de_xuat_g0_g1.py`), không trình rời.
  4. Trạng thái gói của từng mục (fail-closed):
       DA_XAC_THUC        bộ chấm báo PASS — người đã xác thực, máy đã đối chiếu (dấu vân tay nếu cổng có).
       SAN_SANG_XAC_THUC  phần máy của cổng xong (kết luận AGENT_XONG_CHO_NGUOI), hội đồng không treo, mọi nhiệm vụ
                          chỉ bảo đảm bằng đánh giá chéo đã qua, ba chốt trước ký sạch, chuẩn khoá đạt, sổ có phần
                          người ⇒ TRÌNH người xác thực.
       CHUA_SAN_SANG      còn việc máy/agent, chờ cổng trước, hội đồng treo, chất lượng chưa bảo đảm, chốt trước ký còn
                          lý do (khâu trước chưa khoá, cửa vào lỗi, CAPA/nguyên tắc/vết), chưa chốt lần đầu, chuẩn khoá
                          chưa đạt, bộ chấm chưa phát tiêu chí, hoặc sổ thiếu mã ⇒ KHÔNG trình, kèm lý do như máy đo.
       KHONG_DO_DUOC      bộ chấm/bảng trách nhiệm không chạy được — không bao giờ là «sẵn sàng».
  Chỉ mục SAN_SANG_XAC_THUC được đưa người xác thực; «không đo được» không bao giờ thành «đạt».

Dùng:
    python3 tools/goi_xac_thuc.py --study <mã>               # cả G0–G10
    python3 tools/goi_xac_thuc.py --study <mã> --gate G4     # một cổng
    python3 tools/goi_xac_thuc.py --study <mã> --json
Mã thoát: 0 đo được mọi cổng đã hỏi · 2 có cổng KHONG_DO_DUOC · 3 tham số sai/sổ phần người hỏng.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

for _luong in (sys.stdout, sys.stderr):  # Windows cp1252 làm hỏng print() tiếng Việt — ép UTF-8
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
for _p in (str(BASE / "tools"), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SCHEMA = "goi_xac_thuc/v1"
SO_PHAN_NGUOI = "config/goi_xac_thuc_tieu_chi_nguoi.json"
CONG = tuple(f"G{i}" for i in range(11))
_MA_DE_TAI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

DA_XAC_THUC = "DA_XAC_THUC"
SAN_SANG = "SAN_SANG_XAC_THUC"
CHUA_SAN_SANG = "CHUA_SAN_SANG"
KHONG_DO = "KHONG_DO_DUOC"

#: Agent rà độc lập phần máy của tiêu chí người theo cổng (15/12/2026: ba vai rà; cổng khác: hội đồng cổng).
RA_DOC_LAP = {"G3": "thong-ke-vien-phan-bien", "G4": "thong-ke-vien-phan-bien", "G6": "thong-ke-vien-phan-bien",
              "G7": "co-van-tac-gia", "G8": "phan-bien-doc-lap", "G9": "co-van-tac-gia"}
RA_MAC_DINH = "giam-khao-cong (khi bác sĩ triệu tập hội đồng cổng)"


def doc_so(goc: Path = BASE) -> Dict[str, Dict[str, Any]]:
    """Sổ phần người: {mã HUMAN: {phan_nguoi, cong_cu}}. Hỏng/khác khuôn ⇒ ValueError (không đoán)."""
    d = json.loads((Path(goc) / SO_PHAN_NGUOI).read_text(encoding="utf-8"))
    if not isinstance(d, dict) or d.get("schema") != "goi_xac_thuc_tieu_chi_nguoi/v1":
        raise ValueError("sổ phần người sai lược đồ")
    tc = d.get("tieu_chi")
    if not isinstance(tc, dict):
        raise ValueError("sổ phần người thiếu khối tieu_chi")
    return tc


def ma_human(gate: str) -> List[str]:
    """Mã tiêu chí HUMAN của cổng theo PHAN_CONG (nguồn sự thật), đúng thứ tự khai."""
    import hoi_dong_cong as H  # noqa: PLC0415
    return [k for k in H.PHAN_CONG.get(gate, {}) if "-HUMAN-" in k]


def _ly_do_chua_san_sang(tn: Dict[str, Any]) -> List[str]:
    """Lý do phần máy của cổng chưa xong — chép đúng mã/việc từ bảng trách nhiệm, tối đa 8 dòng mỗi loại."""
    ly: List[str] = [f"phần máy của cổng chưa xong: kết luận {tn.get('ket_luan')}"]
    for m in (tn.get("agent_con_viec") or [])[:8]:
        ly.append(f"agent còn việc {m.get('id')} ({m.get('agent') or '?'}): {str(m.get('viec') or '')[:160]}")
    for m in (tn.get("cho_cong_truoc") or [])[:8]:
        ly.append(f"chờ cổng trước {','.join(m.get('cong') or [])}: {m.get('id')}")
    for m in (tn.get("chua_phan_cong") or [])[:8]:
        ly.append(f"tiêu chí chưa phân công {m.get('id')}")
    if tn.get("hoi_dong_treo"):
        ly.append(f"hội đồng cổng treo: {tn['hoi_dong_treo'].get('trang_thai')}")
    for ma in (tn.get("chat_luong_chua_bao_dam") or [])[:8]:
        ly.append(f"nhiệm vụ {ma} chưa qua đánh giá chéo")
    return ly


def dong_tho(bao: Any) -> Dict[str, List[Dict[str, Any]]]:
    """MỌI dòng tiêu chí NGUYÊN VĂN của báo cáo bộ chấm theo mã — `hang_tieu_chi` cắt bằng chứng còn 300 ký tự để hiển
    thị hội đồng; gói xác thực phải giữ nguyên văn, không cắt, không làm tròn. Một mã có thể nằm ở hai khối (G5/G9/G10
    gộp HUMAN vào `automatic_criteria`) ⇒ giữ đủ mọi dòng."""
    ra: Dict[str, List[Dict[str, Any]]] = {}
    if not isinstance(bao, dict):
        return ra
    for ds in bao.values():
        if not isinstance(ds, list):
            continue
        for r in ds:
            if isinstance(r, dict) and r.get("id"):
                ra.setdefault(str(r["id"]), []).append(r)
    return ra


_THU_HANG = {"PASS": 0, "REVIEW": 1, "BLOCK": 2}


def gop_dong(hang: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Gộp dòng chuẩn hoá theo mã, trạng thái XẤU NHẤT thắng: một khối PASS + một khối REVIEW ⇒ REVIEW (fail-closed;
    không bao giờ lấy dòng tốt hơn khi hai khối lệch nhau)."""
    ra: Dict[str, Dict[str, Any]] = {}
    for r in hang:
        cu = ra.get(r["id"])
        if cu is None or _THU_HANG.get(r["status"], 1) > _THU_HANG.get(cu["status"], 1):
            ra[r["id"]] = r
    return ra


def _noi(ds: List[Dict[str, Any]], *khoa: str) -> str:
    """Nối nguyên văn các giá trị khác nhau của một trường qua mọi dòng cùng mã (không cắt)."""
    gt: List[str] = []
    for r in ds:
        v = next((str(r[k]) for k in khoa if r.get(k)), "")
        if v and v not in gt:
            gt.append(v)
    return "\n".join(gt)


def phan_may_xong(tn: Dict[str, Any]) -> bool:
    """Phần máy của cổng xong khi và chỉ khi: kết luận AGENT_XONG_CHO_NGUOI, hội đồng không treo, không nhiệm vụ nào
    chỉ bảo đảm bằng đánh giá chéo mà chưa qua."""
    return (tn.get("ket_luan") == "AGENT_XONG_CHO_NGUOI" and not tn.get("hoi_dong_treo")
            and not tn.get("chat_luong_chua_bao_dam"))


def chot_truoc_ky(study: str, gate: str, out_dir: Path) -> List[str]:
    """Ba chốt trước ký của approve_gate, CHỈ ĐỌC. Rỗng ⇒ ký được về thủ tục.

    Không đo được ⇒ một lý do (fail-closed)."""
    ly: List[str] = []
    try:
        import buoc_dang_mo as BDM  # noqa: PLC0415

        for x in BDM.khau_truoc_chua_khoa(study, gate, Path(out_dir)):
            ly.append(f"khâu trước chưa khoá {x.get('gate')} [{x.get('muc')}]: {str(x.get('ly_do') or '')[:160]}")
    except Exception as exc:  # noqa: BLE001
        ly.append(f"không đo được thứ tự khâu: {type(exc).__name__}: {str(exc)[:120]}")
    try:
        import cua_vao_cong as CV  # noqa: PLC0415

        for x in CV.kiem_thu_muc(Path(out_dir), gate):
            if x.muc == CV.LOI:
                ly.append(f"cửa vào gate_params lỗi: {x.dong()[:160]}")
    except Exception as exc:  # noqa: BLE001
        ly.append(f"không đo được cửa vào: {type(exc).__name__}: {str(exc)[:120]}")
    try:
        import nguyen_tac_cong as NTC  # noqa: PLC0415

        kq = NTC.kiem_ba_truc(study, gate, Path(out_dir), ghi_vet=False)
        if not kq.get("cho_ky"):
            for truc, ds in (kq.get("theo_truc") or {}).items():
                for x in ds:
                    ly.append(f"ba trục [{truc}]: {str(x)[:160]}")
            if not any((kq.get("theo_truc") or {}).values()):
                ly.append(f"ba trục chưa cho ký: {kq.get('trang_thai')}")
    except Exception as exc:  # noqa: BLE001
        ly.append(f"không đo được ba trục: {type(exc).__name__}: {str(exc)[:120]}")
    return ly


def chot_chuan_khoa(study: str, gate: str, out_dir: Path) -> List[str]:
    """Xác thực xong có khoá được không: chuẩn khoá như một gói sắp trình (R-26), hoặc cổng còn chưa chốt lần đầu.

    Rỗng ⇒ khoá được. Không đo được ⇒ một lý do (fail-closed)."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
        gp = ((meta.get("gate_params") or {}).get(gate) or {})
        if gate in ("G0", "G1") and not gp.get("dau_van_tay_chot"):
            return ["chưa chốt lần đầu: chủ nhiệm chốt câu hỏi và đề cương lõi một lần trên phiếu đề xuất "
                    "(de_xuat_g0_g1.py), không xác thực rời từng mục"]
        import chuan_khoa as CK  # noqa: PLC0415
        import so_khoa as SK  # noqa: PLC0415

        muc_so = (SK.doc_so(Path(out_dir) / "qms").get("cong") or {}).get(gate) or {}
        kq = CK.danh_gia(study, gate, Path(out_dir), capa_mo=muc_so.get("mo_boi_capa"), truoc_ky=True)
        if kq["ket"] == CK.DAT:
            return []
        return [f"chuẩn khoá {kq['ket']}: {str(x)[:200]}" for x in (kq["do"] + kq["chua_do"])[:8]]
    except Exception as exc:  # noqa: BLE001
        return [f"không đo được chuẩn khoá: {type(exc).__name__}: {str(exc)[:120]}"]


def lap_goi_cong(study: str, gate: str, out_dir: Path, so: Dict[str, Dict[str, Any]], *,
                 cham: Optional[Any] = None, trach: Optional[Any] = None,
                 chot: Optional[Any] = None, chuan: Optional[Any] = None) -> Dict[str, Any]:
    """Gói xác thực MỘT cổng. `cham`/`trach`/`chot`/`chuan` thay được trong test (mặc định: bộ chấm, bảng trách nhiệm,
    ba chốt trước ký và chuẩn khoá thật)."""
    import hoi_dong_cong as H  # noqa: PLC0415

    cham = cham or H.cham_song
    trach = trach or H.trach_nhiem
    chot = chot or chot_truoc_ky
    try:
        song = cham(study, gate, out_dir)
        rows = gop_dong(H.hang_tieu_chi(song.get("_bao_cao")))
        tho = dong_tho(song.get("_bao_cao"))
        tn = trach(study, gate, out_dir)
    except Exception as exc:  # noqa: BLE001 — không đo được ⇒ nói thật, không đoán
        return {"gate": gate, "trang_thai": KHONG_DO, "ly_do": [f"{type(exc).__name__}: {str(exc)[:200]}"],
                "muc": []}
    if tn.get("ket_luan") == "KHONG_DO_DUOC" or song.get("status") is None:
        return {"gate": gate, "trang_thai": KHONG_DO, "trang_thai_song": song.get("status"),
                "ly_do": [str(tn.get("ly_do_khong_do") or song.get("ly_do") or "bộ chấm không trả trạng thái")],
                "muc": []}
    ly_chot = list(chot(study, gate, out_dir))
    xong = phan_may_xong(tn)
    if xong and not ly_chot and any((rows.get(m) or {}).get("status") != "PASS" for m in ma_human(gate)):
        ly_chot = list((chuan or chot_chuan_khoa)(study, gate, out_dir))  # phép đo nặng: chỉ chạy khi sắp báo sẵn sàng
    ly_do_cong = ([] if xong else _ly_do_chua_san_sang(tn)) + [f"chốt trước ký: {x}" for x in ly_chot]
    muc: List[Dict[str, Any]] = []
    for ma in ma_human(gate):
        r = rows.get(ma)
        pc = H.phan_cong(gate, ma, tn.get("thiet_ke"), out_dir) or {}
        dong_so = so.get(ma) or {}
        m: Dict[str, Any] = {
            "id": ma, "vai": pc.get("vai"), "nhiem_vu_lap_ho_so": pc.get("chuan_bi"),
            "agent_lap_ho_so": pc.get("agent"),
            "agent_ra_doc_lap": RA_DOC_LAP.get(gate, RA_MAC_DINH),
            "phan_nguoi": dong_so.get("phan_nguoi"), "cong_cu": list(dong_so.get("cong_cu") or []),
            "status": r.get("status") if r else None, "label": r.get("label") if r else None,
            "status_tho": [x.get("status", x.get("pass")) for x in tho.get(ma, [])] if r else None,
            "evidence": _noi(tho.get(ma, []), "evidence", "detail") if r else None,
            "action": _noi(tho.get(ma, []), "action") if r else None,
        }
        if not str(dong_so.get("phan_nguoi") or "").strip():
            m["trang_thai_goi"], m["ly_do"] = CHUA_SAN_SANG, [f"sổ {SO_PHAN_NGUOI} thiếu phần người của {ma}"]
        elif r is None:
            m["trang_thai_goi"] = CHUA_SAN_SANG
            m["ly_do"] = ["bộ chấm chưa phát tiêu chí này (cổng dừng sớm hoặc chưa tới lượt)"] + ly_do_cong
        elif r.get("status") == "PASS":
            m["trang_thai_goi"], m["ly_do"] = DA_XAC_THUC, []
        elif xong and not ly_chot:
            m["trang_thai_goi"], m["ly_do"] = SAN_SANG, []
        else:
            m["trang_thai_goi"], m["ly_do"] = CHUA_SAN_SANG, list(ly_do_cong)
        muc.append(m)
    dem: Dict[str, int] = {}
    for m in muc:
        dem[m["trang_thai_goi"]] = dem.get(m["trang_thai_goi"], 0) + 1
    return {"gate": gate, "trang_thai": "DO_DUOC", "trang_thai_song": song.get("status"),
            "ket_luan_trach_nhiem": tn.get("ket_luan"), "phan_may_xong": xong, "chot_truoc_ky": ly_chot,
            "dem": dem, "muc": muc}


def lap_goi(study: str, gates: List[str], out_dir: Path, goc: Path = BASE, **kw: Any) -> Dict[str, Any]:
    so = doc_so(goc)
    cong = [lap_goi_cong(study, g, out_dir, so, **kw) for g in gates]
    trinh = [{"gate": c["gate"], **{k: m[k] for k in ("id", "vai", "phan_nguoi")}}
             for c in cong for m in c["muc"] if m["trang_thai_goi"] == SAN_SANG]
    return {"schema": SCHEMA, "study": study, "cong": cong, "trinh_nguoi_xac_thuc": trinh,
            "khong_do_duoc": [c["gate"] for c in cong if c["trang_thai"] == KHONG_DO],
            "luu_y": ("Chỉ đọc — không ký, không ghi gate_params/sổ cái, không đổi loại tiêu chí. "
                      "Cần bác sĩ kiểm chứng.")}


def in_bao_cao(kq: Dict[str, Any]) -> str:
    d = [f"GÓI XÁC THỰC TIÊU CHÍ NGƯỜI — {kq['study']}"]
    for c in kq["cong"]:
        if c["trang_thai"] == KHONG_DO:
            d.append(f"⚪ {c['gate']}: KHÔNG ĐO ĐƯỢC — {'; '.join(c.get('ly_do') or [])}")
            continue
        dem = ", ".join(f"{k} {v}" for k, v in sorted(c["dem"].items())) or "không có tiêu chí người"
        d.append(f"■ {c['gate']} · chấm sống {c['trang_thai_song']} · trách nhiệm {c['ket_luan_trach_nhiem']} · {dem}")
        for m in c["muc"]:
            d.append(f"  [{m['trang_thai_goi']}] {m['id']} · {m['label'] or '—'}")
            d.append(f"      bộ chấm: {m['status']} — {str(m['evidence'] or '—')[:300]}")
            d.append(f"      người xác thực: {m['vai'] or '—'} · phần người: {m['phan_nguoi'] or '—'}")
            d.append(f"      hồ sơ: {m['nhiem_vu_lap_ho_so'] or '—'} ({m['agent_lap_ho_so'] or '—'}) · rà độc lập: "
                     f"{m['agent_ra_doc_lap']} · công cụ: {', '.join(m['cong_cu']) or '—'}")
            for ly in m["ly_do"][:6]:
                d.append(f"      ↳ {ly}")
    d.append(f"TRÌNH NGƯỜI XÁC THỰC: {len(kq['trinh_nguoi_xac_thuc'])} mục (chỉ mục SAN_SANG_XAC_THUC)")
    for t in kq["trinh_nguoi_xac_thuc"]:
        d.append(f"  • {t['gate']} {t['id']} — {t['vai']}: {t['phan_nguoi']}")
    d.append(kq["luu_y"])
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Gói xác thực tiêu chí người — chỉ đọc")
    ap.add_argument("--study", required=True)
    ap.add_argument("--gate", action="append", default=[], help="G0…G10, lặp được; bỏ trống = cả 11 cổng")
    ap.add_argument("--exports-dir", default=str(BASE / "exports"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not _MA_DE_TAI.match(a.study):
        print(f"mã đề tài không hợp lệ: {a.study!r}", file=sys.stderr)
        return 3
    gates = [g.upper() for g in a.gate] or list(CONG)
    sai = [g for g in gates if g not in CONG]
    if sai:
        print(f"cổng không hợp lệ: {sai}", file=sys.stderr)
        return 3
    out_dir = Path(a.exports_dir) / a.study
    if not out_dir.is_dir():
        print(f"không thấy thư mục đề tài: {out_dir.as_posix()}", file=sys.stderr)
        return 3
    try:
        kq = lap_goi(a.study, gates, out_dir)
    except (OSError, ValueError) as exc:
        print(f"sổ phần người hỏng: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_bao_cao(kq))
    return 2 if kq["khong_do_duoc"] else 0


if __name__ == "__main__":
    sys.exit(main())
