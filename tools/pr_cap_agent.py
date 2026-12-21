#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PR CẶP AGENT — phân biệt bản sao agent lệch TẠM (PR cặp đang mở mang đúng byte) với lệch THẬT (16/12/2026).

VÌ SAO CÓ
=========
`.claude/agents/*.md` của repo gốc là nguồn DUY NHẤT; repo y khoa giữ bản sao trùng từng byte. Dạy agent luôn đi bằng
CẶP PR (gốc + y khoa) gộp ĐỘC LẬP — hai repo không gộp nguyên tử được, nên luôn có một khoảng lệch giữa hai lần gộp.
Đo 16/12/2026 (yk af4f4a1b, gốc cf9a2493): gốc đã gộp #787/#788, PR cặp y khoa #669/#670 còn chờ CI ⇒ `khoa_he_thong.py
kiem` báo 🔴 CHUA_DAT ở (1) GS-02, (6) 10 agent lệch byte và (9) phản chiếu — cùng màu đỏ với một bản sao bị bỏ quên
thật, nên người đọc không phân biệt được «chờ gộp» với «quên đồng bộ», và mẫu đỏ này lặp lại ở MỌI lần dạy agent.

LÀM GÌ (chỉ đọc)
=================
Với mỗi tệp agent lệch byte giữa repo gốc (nguồn) và repo y khoa (bản sao), tra PR ĐANG MỞ của cả hai repo (một truy vấn
GraphQL mỗi repo, lấy băm blob của đúng tệp ở đầu nhánh PR) rồi xếp:
  • CHỜ PR CẶP (tạm) — một trong ba chiều, so bằng băm blob git (từng byte):
      goc_truoc    PR y khoa mở mang ĐÚNG byte của nguồn gốc (gốc đã gộp, chờ y khoa gộp);
      y_khoa_truoc PR gốc mở mang ĐÚNG byte của bản sao y khoa (y khoa đã gộp, chờ gốc gộp);
      hoi_tu       một PR y khoa và một PR gốc cùng mở, mang CÙNG byte (hai bên cùng tiến tới một bản mới).
    PR cặp phải THỰC SỰ ĐỔI tệp (có trong danh sách tệp đổi của PR, 21/12/2026): nhánh rẽ trước lần dạy agent mang
    byte cũ mà không chạm tệp thì gộp nó không làm hai bên trùng nhau; danh sách tệp không rõ ⇒ không tính.
    PR cặp mở quá `TRAN_GIO_CHO` giờ ⇒ KHÔNG còn là tạm ⇒ lệch thật (không để trạng thái chờ thành nơi trú vĩnh viễn).
  • LỆCH THẬT — không PR mở nào mang đúng byte (kể cả khi có PR chạm tệp nhưng mang byte khác: PR xếp chồng chưa gộp
    nền, gộp xong vẫn lệch hoặc xung đột ⇒ PR gộp sau phải chép byte gốc) · không tra được GitHub (gh/mạng/phiên
    Cloud) ⇒ fail-closed: vẫn là lệch thật, kèm lý do «không tra được PR cặp».
Kết quả CHỜ PR CẶP KHÔNG BAO GIỜ là đạt: khoá hệ thống chỉ ghi khi mọi bản sao trùng byte (bản khoá gắn byte của
commit).

VÌ SAO KHÔNG CHỌN «GỘP NGUYÊN TỬ»
==================================
(a) Hai repo GitHub không gộp nguyên tử được — chốt «PR gốc chỉ gộp khi PR cặp y khoa xanh» chỉ thu hẹp khoảng lệch,
không xoá được; (b) chốt đó phải là check BẮT BUỘC của nhánh được bảo vệ ⇒ đổi cài đặt GitHub (thẩm quyền bác sĩ,
§0.5) và cần token đọc chéo repo trong CI; (c) sinh bản sao y khoa từ gốc trong cùng lượt bắt repo y khoa phụ thuộc
repo gốc lúc chạy (CI y khoa không có repo gốc). Trạng thái có tên đo được bằng dữ liệu GitHub thật, không đổi điều kiện
đạt của khoá.

Tiền lệ cùng ý ở repo gốc: `tools/tu_de_xuat_viec.py::giac_quan_agent_lech` (vá 29/11/2026, dòng «PR cặp đã mở — chờ
gộp»). Công cụ này là bản dùng cho khoá hệ thống + GS-02: thêm chiều hội tụ và trần thời gian chờ.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

THU_MUC_AGENT = ".claude/agents"
CHO_PR_CAP = "CHO_PR_CAP"
TRAN_GIO_CHO = 72  # PR cặp mở quá 72 giờ ⇒ lệch không còn là tạm
TRAN_PR = 100  # số PR mở tối đa đọc mỗi repo (GraphQL first:100)
TRAN_TEP_PR = 100  # số tệp đổi tối đa đọc mỗi PR; PR đổi nhiều hơn ⇒ «không rõ» ⇒ không tính là PR cặp
CHIEU = {"goc_truoc": "gốc đã gộp, chờ PR y khoa", "y_khoa_truoc": "y khoa đã gộp, chờ PR gốc",
         "hoi_tu": "cả hai chờ gộp, cùng byte"}
# tra_pr(goc_repo, [đường dẫn]) -> [{"so", "nhap", "tao_luc", "url", "blob": {đường dẫn: oid|None},
#                                     "cham": [đường dẫn PR THỰC SỰ đổi] | None (không đọc được đủ danh sách)}];
# ném lỗi = không tra được.
TraPr = Callable[[Path, List[str]], List[Dict[str, Any]]]


def blob_sha(du_lieu: bytes) -> str:
    """Băm blob git của nội dung (giống `git hash-object`) — so với `oid` GitHub trả về mà không tải tệp."""
    return hashlib.sha1(b"blob %d\0" % len(du_lieu) + du_lieu).hexdigest()  # noqa: S324 — định danh git, không bảo mật


def slug_tu_url(url: str) -> Optional[str]:
    """`owner/name` từ URL remote GitHub (https hoặc ssh); không phải GitHub ⇒ None."""
    if "github.com" not in url:
        return None
    s = url.strip().split("github.com")[-1].lstrip(":/").removesuffix(".git").strip("/")
    return s if s.count("/") == 1 else None


def _truy_van(duong_ds: List[str]) -> str:
    """Truy vấn GraphQL: PR mở + băm blob của từng tệp ở đầu nhánh (bí danh f0, f1… theo thứ tự `duong_ds`)."""
    tep = " ".join(f"f{i}: file(path: {json.dumps(d)}) {{ oid }}" for i, d in enumerate(duong_ds))
    return ("query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { "
            f"pullRequests(states: OPEN, first: {TRAN_PR}) {{ totalCount nodes {{ number isDraft createdAt url "
            f"files(first: {TRAN_TEP_PR}) {{ totalCount nodes {{ path }} }} "
            f"headRef {{ target {{ ... on Commit {{ {tep} }} }} }} }} }} }} }}")


def doc_ket_qua(du_lieu: Any, duong_ds: List[str]) -> List[Dict[str, Any]]:
    """Đọc JSON GraphQL thành danh sách PR. Khuôn lạ hoặc quá `TRAN_PR` PR mở (có PR không được đọc) ⇒ ném lỗi."""
    prs = (((du_lieu or {}).get("data") or {}).get("repository") or {}).get("pullRequests")
    if not isinstance(prs, dict) or not isinstance(prs.get("nodes"), list):
        raise RuntimeError("GraphQL trả khuôn lạ (thiếu pullRequests.nodes)")
    if int(prs.get("totalCount") or 0) > len(prs["nodes"]):
        raise RuntimeError(f"có {prs.get('totalCount')} PR mở, chỉ đọc được {len(prs['nodes'])}")
    ra = []
    for n in prs["nodes"]:
        dich = ((n.get("headRef") or {}).get("target") or {})
        blob = {d: ((dich.get(f"f{i}") or {}).get("oid") or None) for i, d in enumerate(duong_ds)}
        ra.append({"so": int(n["number"]), "nhap": bool(n.get("isDraft")), "tao_luc": str(n.get("createdAt") or ""),
                   "url": str(n.get("url") or ""), "blob": blob, "cham": _tep_doi(n.get("files"))})
    return ra


def _tep_doi(files: Any) -> Optional[List[str]]:
    """Danh sách tệp PR THỰC SỰ đổi (so với điểm rẽ nhánh); thiếu khối `files` hoặc PR đổi nhiều hơn số đọc được ⇒
    None («không rõ»). Không rõ thì KHÔNG được coi là chạm tệp — fail-closed về phía lệch thật."""
    if not isinstance(files, dict) or not isinstance(files.get("nodes"), list):
        return None
    if int(files.get("totalCount") or 0) > len(files["nodes"]):
        return None
    return sorted(str((x or {}).get("path") or "") for x in files["nodes"])


def tra_pr_that(goc: Path, duong_ds: List[str], chay: Callable[..., Any] = subprocess.run) -> List[Dict[str, Any]]:
    """PR mở của repo `goc` (qua remote origin) kèm băm blob các tệp — MỘT lệnh `gh api graphql`. Lỗi ⇒ ném."""
    r = chay(["git", "-C", str(goc), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=30)
    slug = slug_tu_url(r.stdout or "") if r.returncode == 0 else None
    if not slug:
        raise RuntimeError(f"không đọc được remote GitHub của {goc}")
    chu, ten = slug.split("/")
    r = chay(["gh", "api", "graphql", "-F", f"owner={chu}", "-F", f"name={ten}", "-f", f"query={_truy_van(duong_ds)}"],
             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"gh api graphql {slug}: mã {r.returncode} — {(r.stderr or '').strip()[:160]}")
    return doc_ket_qua(json.loads(r.stdout or "{}"), duong_ds)


def _tuoi_gio(tao_luc: str, bay_gio: dt.datetime) -> Optional[float]:
    try:
        t = dt.datetime.fromisoformat(tao_luc.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return (bay_gio - t).total_seconds() / 3600


def _cham(pr: Dict[str, Any], duong: str) -> bool:
    """PR có THỰC SỰ đổi tệp này không (21/12/2026). Đo 21/12: PR gốc #850 (Obsidian, không chạm agent) rẽ nhánh trước
    lần dạy agent #847 nên đầu nhánh còn byte cũ — trùng byte bản sao y khoa ⇒ bị xếp «y khoa đã gộp, chờ PR gốc»,
    hạ một lệch THẬT (không PR nào mang byte nguồn gốc) thành ⏳ tạm ở khoá hệ thống (1)(6). Byte trùng mà PR không đổi
    tệp thì gộp PR đó cũng không làm hai bên trùng nhau ⇒ không phải PR cặp. Danh sách tệp không rõ ⇒ False."""
    ds = pr.get("cham")
    return ds is not None and duong in ds


def _nhan(ben: str, pr: Dict[str, Any]) -> str:
    return f"{ben} #{pr['so']}" + (" nháp" if pr.get("nhap") else "")


def phan_loai(lech: List[str], blob_goc: Dict[str, str], blob_yk: Dict[str, str], pr_yk: List[Dict[str, Any]],
              pr_goc: List[Dict[str, Any]], *, bay_gio: dt.datetime, tran_gio: float = TRAN_GIO_CHO
              ) -> Dict[str, List[Dict[str, Any]]]:
    """Hàm thuần: xếp từng tệp lệch vào `cho` (chờ PR cặp) hoặc `that` (lệch thật). Băm blob so từng byte.

    PR thiếu mốc tạo hoặc mở quá `tran_gio` giờ không được tính là PR cặp hợp lệ (ghi lý do vào `that`)."""
    cho: List[Dict[str, Any]] = []
    that: List[Dict[str, Any]] = []
    for ten in lech:
        d = f"{THU_MUC_AGENT}/{ten}"
        bg, by = blob_goc.get(ten), blob_yk.get(ten)
        ung: List[tuple] = []  # (chiều, [PR có mặt], [nhãn])
        yk_cham = [p for p in pr_yk if _cham(p, d)]  # chỉ PR THỰC SỰ đổi tệp mới có thể là PR cặp
        goc_cham = [q for q in pr_goc if _cham(q, d)]
        for p in yk_cham:
            if bg and p["blob"].get(d) == bg:
                ung.append(("goc_truoc", [p], [_nhan("y khoa", p)]))
        for q in goc_cham:
            if by and q["blob"].get(d) == by:
                ung.append(("y_khoa_truoc", [q], [_nhan("gốc", q)]))
        for p in yk_cham:
            for q in goc_cham:
                b = p["blob"].get(d)
                if b and b == q["blob"].get(d) and b not in (bg, by):
                    ung.append(("hoi_tu", [p, q], [_nhan("y khoa", p), _nhan("gốc", q)]))
        hop_le, qua_han = [], []
        for chieu, prs, nhan in ung:
            tuoi = [_tuoi_gio(p["tao_luc"], bay_gio) for p in prs]
            if any(t is None for t in tuoi):
                qua_han.append(f"{' + '.join(nhan)} (không đọc được mốc tạo PR)")
            elif max(tuoi) > tran_gio:
                qua_han.append(f"{' + '.join(nhan)} mở {max(tuoi):.0f} giờ > {tran_gio:g} giờ")
            else:
                hop_le.append({"tep": ten, "chieu": chieu, "pr": nhan, "tuoi_gio": round(max(tuoi), 1)})
        if hop_le:
            cho.append(min(hop_le, key=lambda x: x["tuoi_gio"]))
            continue
        cham = [_nhan("y khoa", p) for p in yk_cham if p["blob"].get(d) not in (None, by)]
        cham += [_nhan("gốc", q) for q in goc_cham if q["blob"].get(d) not in (None, bg)]
        khong_ro = [_nhan("y khoa", p) for p in pr_yk if p.get("cham") is None and bg and p["blob"].get(d) == bg]
        khong_ro += [_nhan("gốc", q) for q in pr_goc if q.get("cham") is None and by and q["blob"].get(d) == by]
        if qua_han:
            ly = "PR cặp quá hạn chờ: " + "; ".join(qua_han)
        elif cham:
            ly = (f"PR mở chạm tệp ({', '.join(cham)}) nhưng không PR nào mang đúng byte bên kia — PR xếp chồng: PR "
                  "gộp sau phải chép byte nguồn gốc")
        else:
            ly = "không có PR cặp mở nào — đồng bộ: python3 ../tools/dong_bo_agent_y_khoa.py --ap-dung --mo-pr"
        if khong_ro:
            ly += (f" · {', '.join(khong_ro)} mang đúng byte bên kia nhưng không đọc được danh sách tệp đổi "
                   f"(> {TRAN_TEP_PR} tệp) — không tính là PR cặp")
        that.append({"tep": ten, "ly_do": ly})
    return {"cho": cho, "that": that}


def phan_loai_song(lech: List[str], goc_yk: Path, goc_goc: Path, *, tra_pr: Optional[TraPr] = None,
                   bay_gio: Optional[dt.datetime] = None) -> Dict[str, Any]:
    """Đo SỐNG: băm blob từ cây hai repo + PR mở trên GitHub. Không tra được ⇒ mọi tệp là lệch thật (fail-closed)."""
    if not lech:
        return {"cho": [], "that": [], "khong_tra_duoc": None}
    bay_gio = bay_gio or dt.datetime.now(dt.timezone.utc)
    tra = tra_pr or tra_pr_that

    def _blob(goc: Path) -> Dict[str, str]:
        ra = {}
        for t in lech:
            p = Path(goc) / THU_MUC_AGENT / t
            if p.is_file():
                ra[t] = blob_sha(p.read_bytes())
        return ra

    duong = [f"{THU_MUC_AGENT}/{t}" for t in lech]
    try:
        pr_yk, pr_goc = tra(Path(goc_yk), duong), tra(Path(goc_goc), duong)
    except Exception as exc:  # noqa: BLE001 — mọi lỗi tra cứu ⇒ không biết ⇒ giữ đỏ, không bao giờ «chờ»
        ly = f"không tra được PR cặp ({type(exc).__name__}: {str(exc)[:120]}) — giữ là lệch thật"
        return {"cho": [], "that": [{"tep": t, "ly_do": ly} for t in lech], "khong_tra_duoc": ly}
    kq = phan_loai(lech, _blob(goc_goc), _blob(goc_yk), pr_yk, pr_goc, bay_gio=bay_gio)
    kq["khong_tra_duoc"] = None
    return kq


def dong_cho(x: Dict[str, Any]) -> str:
    """Một dòng người đọc cho tệp đang chờ PR cặp."""
    return f"⏳ {x['tep']}: {CHIEU.get(x['chieu'], x['chieu'])} — {', '.join(x['pr'])} (mở {x['tuoi_gio']:g} giờ)"
