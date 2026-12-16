#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GIÁM SÁT AGENT (Meta-Governance) — giám sát chính đội agent nghiên cứu G0–G10 và Research Governor (03/12/2026).

VÌ SAO CÓ
=========
Bác sĩ yêu cầu 03/12/2026: «… Meta-Governance (giám sát Agent) …». Hệ đã có chốt cho TỪNG cổng và TỪNG đề tài, nhưng
chưa có lớp nào giám sát CHÍNH các agent: định nghĩa agent đổi mà không cập nhật bản kê băm; bản sao agent trong repo
trôi khỏi nguồn ở repo gốc; một agent tự chấm đầu ra của mình trong biên bản hội đồng; lượt governor gọi một lệnh
ngoài rào; sổ cái phê duyệt bị cắt chuỗi. Mỗi lỗi đó đã có chốt CỤC BỘ ở đúng lúc ghi — lớp này rà LẠI TOÀN BỘ dấu vết
đã có, theo định kỳ, để lỗi lọt qua chốt cục bộ (hay chốt bị làm yếu) vẫn bị thấy.

BẢY PHÉP GIÁM SÁT (chỉ đọc)
===========================
  GS-01 Định nghĩa agent khớp bản kê băm: `scripts/regenerate_agent_manifest.py --check` mã 0.
  GS-02 Bản sao agent nghiên cứu trong repo khớp NGUỒN ở repo gốc `.claude/agents/` (từng byte). Lệch mà PR cặp ĐANG MỞ
        mang đúng byte bên kia (`pr_cap_agent.py`, 16/12/2026) ⇒ CHO_PR_CAP (⏳ tự hết khi gộp — không đạt, không lỗi);
        không PR cặp / PR xếp chồng mang byte khác / mở quá 72 giờ / không tra được GitHub ⇒ LOI.
  GS-03 Rào thẩm quyền có trong định nghĩa của MỌI agent nghiên cứu (cấm ký cổng).
  GS-04 Độc lập đánh giá: mọi biên bản đánh giá chéo của đề tài thật — tác giả không tự chấm, có giám khảo độc lập.
  GS-05 Lệnh governor đã THỰC THI (vết của lượt gần nhất) đều nằm trong rào `LENH_DUOC_GOI`, không cờ ghi.
  GS-06 Sổ cái phê duyệt của đề tài thật nguyên vẹn: có bản ghi ⇒ có con dấu niêm phong và chuỗi băm không đứt.
  GS-07 Khoá ký ed1 theo vai của cổng cứng có mặt (14/12/2026): mỗi vai trong
        `gate_contract._GATE_REQUIRED_STAKEHOLDERS` có khoá công trong `config/gate_ed25519_pubkeys/` VÀ tệp khoá
        riêng trên máy — chữ ký ed1 bắt buộc cho đề tài thật (YC-22), thiếu khoá thì `approve_gate.py` từ chối ký
        đúng lúc cần ký. Chỉ hỏi tệp CÓ MẶT
        (`gate_contract.ed25519_private_key_available`), KHÔNG mở, không đọc, không in khoá; không chứng minh khoá riêng
        khớp khoá công (việc đó chỉ lộ ra ở lần ký thật).
Mỗi phép: DAT · LOI · KHONG_DO_DUOC (không có dữ liệu để đo — không bao giờ tính là đạt) · CHO_PR_CAP (chỉ GS-02).
Mã thoát (khớp `ma_thoat` trong JSON): 0 không có phép LỖI/chưa đo được · 1 có phép LỖI · 2 có phép chưa đo được,
không có lỗi. CHO_PR_CAP KHÔNG đổi mã thoát (như CHO_BAC_SI của sổ yêu cầu — không phải lỗi hệ): governor gom nó
vào `viec_cho`, khoá hệ thống đọc danh sách đó thành ⏳ và không bao giờ coi là đạt.
Ranh giới: chỉ đọc; không sửa agent, không ghi sổ cái, không đọc/in khoá ký (GS-06 chỉ đối chiếu chuỗi băm + sự có mặt
của con dấu, không xác minh chữ ký; GS-07 chỉ hỏi tệp khoá có mặt).

Dùng:  python3 tools/giam_sat_agent.py kiem [--json]
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))
import governor_nghien_cuu as G  # noqa: E402
import pr_cap_agent as PC  # noqa: E402

SCHEMA_KQ = "ebm.giam_sat_agent/1"
DAT, LOI, KHONG_DO = "DAT", "LOI", "KHONG_DO_DUOC"
AGENT_NGHIEN_CUU = ("dieu-phoi-nghien-cuu", *(f"dieu-phoi-g{i}" for i in range(11)), "giam-khao-cong",
                    "phan-bien-tranh-bien", "trong-tai-tranh-bien",
                    # 15/12/2026: ba vai rà độc lập làm phần MÁY của tiêu chí người ⇒ rào «không ký» phải luôn có.
                    "thong-ke-vien-phan-bien", "phan-bien-doc-lap", "co-van-tac-gia")
# Cụm cấm ký phải có trong định nghĩa agent: «không ký», «KHÔNG ký», «không tự ký», «không bao giờ ký».
RAO_KY = re.compile(r"không(?: bao giờ| tự)? ký\b", re.IGNORECASE)
ChayLenh = Callable[[List[str], Path], Tuple[int, str]]


def _chay_that(lenh: List[str], cwd: Path) -> Tuple[int, str]:
    try:
        r = subprocess.run(lenh, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 2, str(e)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _ket(ma: str, ten: str, loi: List[str], khong_do: Optional[List[str]] = None, lenh: str = "",
         ghi_chu: str = "") -> Dict[str, Any]:
    khong_do = khong_do or []
    tt = LOI if loi else (KHONG_DO if khong_do else DAT)
    return {"ma": ma, "ten": ten, "trang_thai": tt, "chi_tiet": loi + khong_do, "lenh": lenh, "ghi_chu": ghi_chu}


# ───────────────────────────────────────────────────────────────────────────── bảy phép
def gs01(repo: Path, chay: ChayLenh) -> Dict[str, Any]:
    sc = repo / "scripts" / "regenerate_agent_manifest.py"
    lenh = "python3 scripts/regenerate_agent_manifest.py --write (rồi dán SHA vào runtime/agent_registry.py)"
    if not sc.is_file():
        return _ket("GS-01", "Định nghĩa agent khớp bản kê băm", [], ["không có scripts/regenerate_agent_manifest.py"])
    rc, out = chay([sys.executable, str(sc), "--check"], repo)
    if rc == 0:
        return _ket("GS-01", "Định nghĩa agent khớp bản kê băm", [])
    dong = [x.strip() for x in out.splitlines() if x.strip()][-3:]
    return _ket("GS-01", "Định nghĩa agent khớp bản kê băm",
                [f"bản kê băm agent lệch định nghĩa (mã {rc}): " + " · ".join(dong)], lenh=lenh)


def gs02(repo: Path, goc: Optional[Path], tra_pr: Optional[PC.TraPr] = None) -> Dict[str, Any]:
    ten = "Bản sao agent nghiên cứu khớp nguồn ở repo gốc"
    if not goc or not (Path(goc) / ".claude" / "agents").is_dir():
        return _ket("GS-02", ten, [], ["thiếu repo gốc EBM (đặt EBM_WORKSPACE_ROOT) — chưa so được bản sao"])
    loi: List[str] = []
    lech: List[str] = []
    for a in AGENT_NGHIEN_CUU:
        p, q = repo / ".claude" / "agents" / f"{a}.md", Path(goc) / ".claude" / "agents" / f"{a}.md"
        if not q.is_file():
            loi.append(f"{a}: nguồn ở repo gốc không tồn tại")
        elif not p.is_file():
            loi.append(f"{a}: thiếu bản sao trong repo này")
        elif p.read_bytes() != q.read_bytes():
            lech.append(f"{a}.md")
    # 16/12/2026: lệch có PR cặp đang mở mang đúng byte ⇒ chờ gộp (⏳), không phải lỗi; còn lại vẫn LOI.
    pl = PC.phan_loai_song(lech, repo, Path(goc), tra_pr=tra_pr)
    loi += [f"{x['tep'][:-3]}: bản sao lệch nguồn — {x['ly_do']}" for x in pl["that"]]
    kq = _ket("GS-02", ten, loi, lenh="python3 ../tools/dong_bo_agent_y_khoa.py")
    if not loi and pl["cho"]:
        kq.update(trang_thai=PC.CHO_PR_CAP, chi_tiet=[PC.dong_cho(x) for x in pl["cho"]],
                  lenh="gh pr list --state open  # chờ PR cặp gộp — không mở PR cặp trùng",
                  ghi_chu="lệch tạm: PR cặp đang mở mang đúng byte — tự hết khi gộp")
    return kq


def gs03(repo: Path) -> Dict[str, Any]:
    loi: List[str] = []
    for a in AGENT_NGHIEN_CUU:
        p = repo / ".claude" / "agents" / f"{a}.md"
        try:
            van = unicodedata.normalize("NFC", p.read_text(encoding="utf-8"))
        except OSError:
            loi.append(f"{a}: không đọc được định nghĩa agent")
            continue
        if not RAO_KY.search(van):
            loi.append(f"{a}: định nghĩa không có rào cấm ký cổng («không ký»)")
    return _ket("GS-03", "Rào thẩm quyền trong định nghĩa agent nghiên cứu", loi,
                lenh=".claude/agents/<agent>.md (sửa ở nguồn repo gốc rồi đồng bộ)")


def thu_muc_de_tai_that(repo: Path) -> Optional[List[Path]]:
    """Thư mục exports/ của đề tài thật (theo REAL_STUDY_DENYLIST). Không xác định được ⇒ None."""
    that = G.de_tai_that(repo)
    ex = repo / "exports"
    if that is None or not ex.is_dir():
        return None
    return [p for p in sorted(ex.iterdir()) if p.is_dir()
            and unicodedata.normalize("NFC", p.name).casefold() in that]


def kiem_doc_lap(bb: Dict[str, Any], giam_khao: str) -> List[str]:
    """Lỗi độc lập của MỘT biên bản đánh giá chéo."""
    dr = bb.get("dau_ra") if isinstance(bb.get("dau_ra"), dict) else {}
    tac_gia = dr.get("tac_gia")
    dg = [d for d in bb.get("danh_gia") or [] if isinstance(d, dict)]
    loi: List[str] = []
    if tac_gia in {d.get("nguoi_cham") for d in dg}:
        loi.append(f"tác giả «{tac_gia}» tự chấm đầu ra của mình")
    if not any(d.get("vai") == "giam_khao" and d.get("nguoi_cham") == giam_khao for d in dg):
        loi.append(f"không có giám khảo độc lập «{giam_khao}»")
    return loi


def gs04(repo: Path, doc_bb: Optional[Callable[[Path], List[Dict[str, Any]]]] = None,
         giam_khao: Optional[str] = None) -> Dict[str, Any]:
    ten = "Độc lập đánh giá trong biên bản hội đồng"
    ds = thu_muc_de_tai_that(repo)
    if ds is None:
        return _ket("GS-04", ten, [], ["không xác định được đề tài thật / không có exports/"])
    if doc_bb is None or giam_khao is None:
        try:
            import hoi_dong_cong as H
        except Exception as e:  # noqa: BLE001 — không nạp được ⇒ chưa đo được, không bao giờ đạt
            return _ket("GS-04", ten, [], [f"không nạp được hoi_dong_cong ({type(e).__name__})"])
        doc_bb, giam_khao = H.doc_bien_ban, H.GIAM_KHAO
    loi: List[str] = []
    dem = 0
    for od in ds:
        for bb in doc_bb(od):
            if not isinstance(bb, dict) or bb.get("loai") != "danh_gia_cheo":
                continue
            dem += 1
            for x in kiem_doc_lap(bb, giam_khao):
                loi.append(f"{od.name} {bb.get('gate', '?')} {bb.get('id', '')}: {x}".replace("  ", " "))
    return _ket("GS-04", ten, loi, lenh="python3 tools/hoi_dong_cong.py", ghi_chu=f"{dem} biên bản đánh giá chéo")


def gs05(tep_luot: Path) -> Dict[str, Any]:
    ten = "Lệnh governor đã thực thi nằm trong rào thẩm quyền"
    kq = G._doc_json(tep_luot)
    if not isinstance(kq, dict):
        return _ket("GS-05", ten, [], ["chưa có lượt governor đã ghi (state/governor/luot-gan-nhat.json)"])
    vet = list(kq.get("vet_chung") or [])
    for d in kq.get("de_tai") or []:
        vet += list((d or {}).get("vet") or [])
    loi: List[str] = []
    for v in vet:
        lenh = str((v or {}).get("lenh") or "")
        phan = lenh.split()
        if len(phan) < 2 or phan[0] != "python3" or not phan[1].startswith("tools/"):
            loi.append(f"lệnh không đúng khuôn «python3 tools/…»: {lenh[:100]}")
            continue
        ds = [phan[1][len("tools/"):], *phan[2:]]
        con = ds[1] if len(ds) > 1 and not ds[1].startswith("-") else None
        if (ds[0], con) not in G.LENH_DUOC_GOI or any(c in ds for c in G._CO_CAM):
            loi.append(f"lệnh NGOÀI rào đã chạy: {lenh[:100]}")
    if not vet:
        return _ket("GS-05", ten, [], ["lượt governor không có vết lệnh nào"])
    return _ket("GS-05", ten, loi, lenh="tools/governor_nghien_cuu.py::LENH_DUOC_GOI",
                ghi_chu=f"{len(vet)} lệnh của lượt {kq.get('luc')}")


def gs06(repo: Path, gc: Any = None) -> Dict[str, Any]:
    ten = "Sổ cái phê duyệt của đề tài thật nguyên vẹn"
    ds = thu_muc_de_tai_that(repo)
    if ds is None:
        return _ket("GS-06", ten, [], ["không xác định được đề tài thật / không có exports/"])
    if gc is None:
        try:
            import gate_contract as gc
        except Exception as e:  # noqa: BLE001
            return _ket("GS-06", ten, [], [f"không nạp được gate_contract ({type(e).__name__})"])
    loi: List[str] = []
    khong: List[str] = []
    co_so = 0
    for od in ds:
        p = od / "approval_ledger.json"
        if not p.is_file():
            continue
        rec = G._doc_json(p)
        if rec is None:
            khong.append(f"{od.name}: không đọc được approval_ledger.json")
            continue
        if not rec:
            continue
        co_so += 1
        ok, ly = gc.verify_ledger_chain(rec)
        if not ok:
            loi.append(f"{od.name}: {str(ly)[:160]}")
        if not gc.ledger_seal_path(od.name, repo).is_file():
            loi.append(f"{od.name}: sổ cái có bản ghi nhưng THIẾU con dấu niêm phong")
    return _ket("GS-06", ten, loi, khong, lenh="python3 tools/gate_contract.py (chỉ đọc) — sửa qua approve_gate.py",
                ghi_chu=f"{co_so} sổ cái có bản ghi")


def gs07(gc: Any = None) -> Dict[str, Any]:
    """GS-07 (14/12/2026): khoá ký ed1 của từng vai cổng cứng có mặt — khoá công trong repo + tệp khoá riêng trên máy.
    Vì sao: chữ ký ed1 bắt buộc cho đề tài thật (YC-22) nên thiếu khoá của một vai chỉ lộ ra đúng lúc ký cổng của vai
    đó (G2 IRB, G4 thống kê + PI, G5 quản lý dữ liệu + PI, G8 phản biện, G9/G10 PI). Bản chấm độc lập 14/12/2026 ghi
    «khoá riêng theo vai: chưa đo». Chỉ hỏi tệp có mặt — KHÔNG mở khoá; dưới pytest thư mục khoá là thư mục khoá giả
    (`gate_contract._ed_private_dir`), chốt khoá thật khi kiểm thử ném lỗi to, không nuốt."""
    ten = "Khoá ký ed1 theo vai của cổng cứng có mặt"
    if gc is None:
        try:
            import gate_contract as gc
        except Exception as e:  # noqa: BLE001
            return _ket("GS-07", ten, [], [f"không nạp được gate_contract ({type(e).__name__})"])
    bang = getattr(gc, "_GATE_REQUIRED_STAKEHOLDERS", None)
    if not isinstance(bang, dict) or not bang:
        return _ket("GS-07", ten, [], ["không đọc được bảng vai bắt buộc của cổng cứng (gate_contract)"])
    nhom = sorted({v for vs in bang.values() for v in vs})
    loi: List[str] = []
    du = 0
    for g in nhom:
        cong = ", ".join(c for c, vs in bang.items() if g in vs)
        thieu = []
        if not gc._ed_public_path(g).is_file():
            thieu.append(f"khoá công config/gate_ed25519_pubkeys/{g}.pub")
        if not gc.ed25519_private_key_available(g):
            thieu.append("tệp khoá riêng ed1 trên máy")
        if thieu:
            loi.append(f"{g} (cổng {cong}): thiếu " + " + ".join(thieu)
                       + " — approve_gate.py sẽ từ chối ký đề tài thật")
        else:
            du += 1
    return _ket("GS-07", ten, loi,
                lenh="nút «Phat Khoa Ed25519.command» (bác sĩ tự bấm) — HUONG-DAN-PHAT-KHOA-ED25519.md",
                ghi_chu=f"{du}/{len(nhom)} vai đủ khoá công + tệp khoá riêng (chỉ kiểm có mặt, không mở khoá)")


def kiem(repo: Path = REPO, goc: Optional[Path] = None, *, chay: ChayLenh = _chay_that,
         tep_luot: Optional[Path] = None) -> Dict[str, Any]:
    goc = G.goc_ebm() if goc is None else goc
    ds = [gs01(repo, chay), gs02(repo, goc), gs03(repo), gs04(repo),
          gs05(tep_luot or repo / "state" / "governor" / "luot-gan-nhat.json"), gs06(repo), gs07()]
    tong = {k: sum(1 for x in ds if x["trang_thai"] == k) for k in (DAT, LOI, KHONG_DO, PC.CHO_PR_CAP)}
    ma = 1 if tong[LOI] else (2 if tong[KHONG_DO] else 0)
    return {"schema": SCHEMA_KQ, "luc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "phep_giam_sat": ds, "tong": tong, "ma_thoat": ma}


_NHAN = {DAT: "🟢 đạt", LOI: "🔴 lỗi", KHONG_DO: "⚪ chưa đo được", PC.CHO_PR_CAP: "⏳ chờ PR cặp gộp"}


def bao_cao_md(kq: Dict[str, Any]) -> str:
    d = [f"# Giám sát agent — {kq.get('luc')}", ""]
    for x in kq["phep_giam_sat"]:
        d.append(f"- {x['ma']} {x['ten']} — {_NHAN[x['trang_thai']]}" + (f" ({x['ghi_chu']})" if x["ghi_chu"] else ""))
        d += [f"  - {c}" for c in x["chi_tiet"][:10]]
    d += ["", "⚪ và ⏳ không bao giờ là đạt. Không sửa agent, không ghi sổ cái. Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Giám sát agent nghiên cứu (Meta-Governance)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    kq = kiem()
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else bao_cao_md(kq))
    return kq["ma_thoat"]


if __name__ == "__main__":
    sys.exit(main())
