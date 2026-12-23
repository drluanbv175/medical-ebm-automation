#!/usr/bin/env python3
"""Bảo vệ TÍNH TƯƠI (freshness) của chuỗi checkpoint G0-G10.

Sửa LỚP BUG "stale-checkpoint" đã gây nhiễm G7 seed của đề tài KKB (G0 chạy lại
SAU G7 → G7 dùng seed từ G0 CŨ, chứa PMID đề tài khác). Trước đây pipeline không
có cơ chế phát hiện downstream cũ hơn upstream — chỉ R4 tình cờ bắt được.

Nguyên tắc: mỗi cổng ĐỌC checkpoint của các cổng thượng nguồn. Nếu checkpoint
của 1 cổng được sinh TRƯỚC checkpoint thượng nguồn nó phụ thuộc → nó ĐÃ CŨ
(stale) → phải chạy lại. Cũng phát hiện downstream MỒ CÔI (tồn tại trong khi
upstream còn thiếu).

Dùng:
  - import: find_stale_gates(out_dir) / stale_report(out_dir)
  - CLI:   python3 tools/pipeline_freshness.py --study <MÃ> [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import time
from pathlib import Path
from typing import Dict, List, Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]

# Thứ tự cổng trong chuỗi.
GATE_ORDER = [f"G{i}" for i in range(11)]  # G0..G10

# Cổng -> các cổng THƯỢNG NGUỒN mà nó đọc checkpoint (trực tiếp là đủ; tính bắc
# cầu qua thứ tự xử lý). Khớp thực tế load_cp(...) trong các run_g*_auto.py.
#
# SỬA vòng 26 (2026-09-05, audit đa-agent): bảng này lạc hậu so với những gì
# các run_g*_auto.py THỰC SỰ đọc — đối chiếu bằng grep trực tiếp trên code
# sống, không suy đoán từ tài liệu:
#   - G3 gọi GC.resolve_design_code(out_dir) (run_g3_auto.py dòng ~959), hàm
#     này đọc CẢ G1_checkpoint.json LẪN G2_checkpoint.json — thiếu G2.
#   - G4 đọc trực tiếp G0/G1/G3 (run_g4_auto.py dòng 496-498) + gọi
#     resolve_design_code() đọc thêm G1/G2 (dòng 505) — thiếu CẢ G0, G1, G2.
#   - G5 đọc trực tiếp G0/G1/G2/G3 (run_g5_auto.py dòng 2287-2290) — thiếu G2.
#   - G6 đọc trực tiếp G0/G1/G3/G4 (run_g6_auto.py dòng 3109-3112) + gọi
#     resolve_design_code() đọc thêm G1/G2 (dòng 3125) — thiếu G0, G1, G2, G3, G4.
# Hậu quả của bảng thiếu: g10_quality_gate.py dùng đúng stale_report() làm
# tiêu chí BLOCK cứng (G10-AUTO-03) — thiếu deps thật nghĩa là một đề tài mà
# bác sĩ SỬA thiết kế ở G2 (vd cohort → RCT) SAU KHI đã chạy G3/G4/G5/G6 sẽ
# đi qua tiêu chí này mà KHÔNG bị chặn, dù chuẩn báo cáo/SAP/script phân
# tích đang dựa trên thiết kế CŨ — đúng lớp lỗi "G7 seed nhiễm PMID đề tài
# khác" mà chính module này (xem docstring đầu file) sinh ra để ngăn, nay
# tái diễn ở trục design_code.
# Lưu ý: G2<->G3 nay là 2 CHIỀU có chủ ý (G2 nhúng N từ G3, G3 đọc
# design_code từ G2) — đây KHÔNG phải chu trình lỗi, chỉ là 2 lý do stale
# ĐỘC LẬP theo 2 hướng khác nhau; find_stale_gates() so sánh mtime từng cặp
# trực tiếp (không dựng đồ thị/topo sort) nên vòng này không gây vòng lặp.
GATE_DEPS: Dict[str, List[str]] = {
    "G0": [],
    "G1": ["G0"],
    "G2": ["G0", "G1", "G3"],   # + G3: G2 (đạo đức/ICF) nhúng cỡ mẫu N từ G3
    "G3": ["G0", "G1", "G2"],
    "G4": ["G0", "G1", "G2", "G3"],
    "G5": ["G0", "G1", "G2", "G3"],
    "G6": ["G0", "G1", "G2", "G3", "G4", "G5"],
    "G7": ["G0", "G1", "G2", "G3", "G4", "G5", "G6"],
    "G8": ["G7"],
    "G9": ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"],
    "G10": ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9"],
}

# Dung sai thời gian (giây): coi hai checkpoint sinh cách nhau < ngưỡng này là
# "cùng đợt" để tránh báo stale giả do thứ tự ghi file trong CÙNG một lần chạy
# chuỗi (upstream luôn ghi trước downstream vài giây).
SAME_RUN_TOLERANCE_S = 120.0


def checkpoint_path(out_dir: Path, gate: str) -> Path:
    return out_dir / f"{gate}_checkpoint.json"


def ghi_checkpoint_giu_moc_sinh(path: Path, noi_dung: str) -> None:
    """Ghi lại checkpoint mà GIỮ mốc sinh (mtime) — CHỈ dành cho bộ chấm chất lượng (đánh giá lại, KHÔNG sinh lại cổng).

    Tính tươi (`checkpoint_mtime`) đo bằng mtime tệp checkpoint. Bộ chấm chất lượng ghi kết quả chấm vào checkpoint ⇒
    mtime nhảy lên «bây giờ» ⇒ một cổng CŨ (sinh trước thượng nguồn) trông như vừa sinh ⇒ run_pipeline bỏ qua, không
    chạy lại. Vá 27/09/2026 sau ca C1a: chạy g2_quality_gate làm G2 hết «stale» trong khi bản nháp đăng ký vẫn là bản
    31/07. Bộ SINH cổng (run_gN_auto) vẫn ghi bình thường ⇒ mtime mới = sinh lại thật. Tệp chưa có ⇒ ghi như thường.
    """
    path = Path(path)
    cu = path.stat().st_mtime if path.exists() else None
    path.write_text(noi_dung, encoding="utf-8", newline="\n")
    if cu is not None:
        os.utime(path, (time.time(), cu))


def ghi_checkpoint_moc_doc_dau_vao(path: Path, noi_dung: str, moc_doc: float) -> None:
    """Bộ SINH cổng ghi checkpoint với mốc sinh (mtime) = lúc nó BẮT ĐẦU đọc thượng nguồn (`moc_doc`, epoch giây).

    Vì sao (05/12/2026, CI kịch bản trọn vòng chuỗi thời gian ngắt quãng): luật độ tươi coi mtime checkpoint là lúc cổng
    «đọc» thượng nguồn, ngầm giả định bộ sinh chạy tức thì. G3 của ITS mô phỏng REML-AR(1) cho N chính + 9 ô bảng độ
    nhạy ≈ 90 s trên Mac, ≈ 200 s trên máy CI, rồi mới ghi checkpoint ⇒ G3 «mới hơn» G2 quá `SAME_RUN_TOLERANCE_S` ⇒
    G2 (nhúng N của G3 — phụ thuộc HAI CHIỀU) bị báo cũ dù G3 đọc G2 SAU khi G2 ký xong ⇒ G10-AUTO-03 chặn. Mốc cuối
    lượt còn sai theo chiều nguy hiểm: thượng nguồn đổi TRONG lúc bộ sinh đang chạy sẽ trông như đã được đọc. Mốc đầu
    lượt sửa cả hai: thượng nguồn ghi sau `moc_doc` (dù bộ sinh đã đọc trước hay sau đó) ⇒ cổng bị báo cũ (bảo thủ).
    `moc_doc` ở tương lai (đồng hồ lệch) ⇒ giữ mtime lúc ghi — không bao giờ đặt mốc sinh muộn hơn lúc ghi thật.
    """
    path = Path(path)
    path.write_text(noi_dung, encoding="utf-8", newline="\n")
    bay_gio = time.time()
    if moc_doc < bay_gio:
        os.utime(path, (bay_gio, moc_doc))


def checkpoint_mtime(out_dir: Path, gate: str) -> Optional[float]:
    """Thời điểm sinh checkpoint (epoch giây), None nếu thiếu.

    DÙNG mtime FILE làm chính — đây là tín hiệu ĐỘ PHÂN GIẢI ĐẦY ĐỦ và nhất quán
    trong 1 phiên. KHÔNG dùng trường nội dung làm chính vì một nửa số cổng ghi
    'run_date' DẠNG NGÀY (2026-07-03, phân giải về 00:00:00) trong khi nửa kia
    ghi 'generated_at' đầy đủ giờ — trộn hai loại làm cổng ngày-đơn LUÔN bị coi
    'cũ hơn' cổng cùng ngày có giờ (dương tính giả). Nếu mtime không đọc được
    (hiếm) mới rơi về nội dung.
    """
    p = checkpoint_path(out_dir, gate)
    if not p.exists():
        return None
    try:
        return p.stat().st_mtime
    except OSError:
        pass
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        stamp = data.get("generated_at") or data.get("run_date")
        if stamp:
            return _parse_stamp(str(stamp))
    except (json.JSONDecodeError, OSError):
        pass
    return None


def _parse_stamp(s: str) -> Optional[float]:
    """Chuyển 'YYYY-MM-DDTHH:MM:SS...' hoặc 'YYYY-MM-DD' -> epoch giây.

    Dùng datetime.fromisoformat; không dùng Date.now(). Trả None nếu không phân
    giải được (để rơi về mtime file).
    """
    from datetime import datetime
    s = s.strip()
    for fmt in (None,):  # thử isoformat trước
        try:
            # cắt phần lẻ giây/timezone lạ nếu có
            core = s.replace("Z", "").split("+")[0].strip()
            dt = datetime.fromisoformat(core)
            return dt.timestamp()
        except ValueError:
            pass
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).timestamp()
        except ValueError:
            continue
    return None


def _moi_truong_kho_rieng(out_dir: Path) -> Optional[Dict[str, str]]:
    """Biến môi trường để git hỏi kho riêng cho hồ sơ đề tài thật; None ⇒ hỏi repo chứa thư mục như cũ."""
    try:
        import ho_so_rieng  # noqa: PLC0415
    except ImportError:  # gói tái lập/bản sao chỉ mang vài công cụ
        return None
    return ho_so_rieng.moi_truong_git(Path(out_dir))


class _NhanChungGit:
    """Đọc lịch sử git của thư mục đề tài — CHỈ để GỠ cảnh báo «cũ» GIẢ do git ghi lại tệp (pull, checkout, trả tệp).

    Vì sao (18/11/2026, đo sống): độ tươi đo bằng mtime, mà `git pull` / `git checkout -- <tệp>` đặt mtime tệp thành
    «bây giờ» dù nội dung không đổi ⇒ mọi cổng phía sau bị báo «cũ» (C1a: trả hai checkpoint G0/G2 về đúng bản git làm
    G1/G3/G4 «cũ» và G10-AUTO-03 CHẶN). Mọi lỗi (không có git, ngoài repo, lệnh hỏng, quá giờ) ⇒ không có bằng chứng ⇒
    giữ nguyên kết luận theo mtime — không bao giờ biến «không chứng minh được» thành «tươi».
    """

    def __init__(self, out_dir: Path) -> None:
        self.goc: Optional[Path] = None
        self._mt = _moi_truong_kho_rieng(out_dir)  # hồ sơ đề tài thật ở kho riêng (23/12/2026) ⇒ hỏi kho riêng
        ra = self._git(["rev-parse", "--show-toplevel"], Path(out_dir))
        if isinstance(ra, str) and ra.strip():
            try:
                self.goc = Path(ra.strip()).resolve()
            except OSError:
                self.goc = None
        self._sach: Dict[str, bool] = {}
        self._commit: Dict[str, Optional[tuple]] = {}

    def _git(self, args: List[str], cwd: Path, *, ma_thoat: bool = False):
        try:
            kq = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=20, env=self._mt)
        except (OSError, subprocess.SubprocessError):
            return None
        if ma_thoat:
            return kq.returncode
        return kq.stdout if kq.returncode == 0 else None

    def _rel(self, p: Path) -> Optional[str]:
        if self.goc is None:
            return None
        try:
            return Path(p).resolve().relative_to(self.goc).as_posix()
        except (OSError, ValueError):
            return None

    def sach(self, p: Path) -> bool:
        """Tệp được git theo dõi VÀ nội dung trùng HEAD (không sửa, không stage)."""
        rel = self._rel(p)
        if rel is None or self.goc is None:
            return False
        if rel not in self._sach:
            theo_doi = self._git(["ls-files", "--error-unmatch", "--", rel], self.goc, ma_thoat=True) == 0
            self._sach[rel] = theo_doi and self._git(["diff", "--quiet", "HEAD", "--", rel], self.goc,
                                                     ma_thoat=True) == 0
        return self._sach[rel]

    def commit_cuoi(self, p: Path) -> Optional[tuple]:
        """(mã commit, giờ commit epoch giây) của commit CUỐI đổi tệp; None nếu không đo được."""
        rel = self._rel(p)
        if rel is None or self.goc is None:
            return None
        if rel not in self._commit:
            phan = str(self._git(["log", "-1", "--format=%H %ct", "--", rel], self.goc) or "").split()
            self._commit[rel] = (phan[0], float(phan[1])) if len(phan) == 2 and phan[1].isdigit() else None
        return self._commit[rel]

    def khong_doi_tu(self, sha: str, p: Path) -> bool:
        """Tệp ở HEAD trùng TỪNG BYTE với tệp ở commit `sha` (tệp chưa có ở `sha` ⇒ False)."""
        rel = self._rel(p)
        if rel is None or self.goc is None:
            return False
        return self._git(["diff", "--quiet", sha, "HEAD", "--", rel], self.goc, ma_thoat=True) == 0


def ly_do_cuu_theo_git(out_dir: Path, gate: str, dep: str, git: Optional["_NhanChungGit"]) -> Optional[str]:
    """Lý do GỠ cảnh báo «`gate` cũ hơn `dep`» khi git CHỨNG MINH được mtime của `dep` mới hơn chỉ vì git ghi lại tệp.

    Đủ CẢ BA điều kiện mới gỡ (thiếu một ⇒ None ⇒ giữ «cũ»):
      1. checkpoint `gate` và `dep` đều được git theo dõi và trùng HEAD (cổng sau sinh lại tại chỗ chưa commit, hay
         thượng nguồn đang sửa dở ⇒ không gỡ);
      2. mtime `dep` MUỘN HƠN giờ commit cuối của chính `dep` ⇒ mtime do git ghi lại tệp sau khi commit (pull/checkout).
         Tệp sửa/sinh rồi mới commit có mtime SỚM HƠN giờ commit ⇒ mtime đó là thật ⇒ không gỡ — chặn đường «commit
         cổng sau đã cũ cùng lúc với thượng nguồn vừa sửa» làm mất cảnh báo;
      3. nội dung `dep` ở HEAD trùng từng byte với `dep` ở commit cuối của `gate` ⇒ thượng nguồn KHÔNG đổi kể từ lượt
         cổng sau được ghi vào git. Thượng nguồn đổi thật (vd đổi tên đề tài ở G0) ⇒ không gỡ — cảnh báo «cũ» là thật.
    """
    if git is None or git.goc is None:
        return None
    p_gate, p_dep = checkpoint_path(out_dir, gate), checkpoint_path(out_dir, dep)
    if not (git.sach(p_gate) and git.sach(p_dep)):
        return None
    c_gate, c_dep = git.commit_cuoi(p_gate), git.commit_cuoi(p_dep)
    if c_gate is None or c_dep is None:
        return None
    try:
        mtime_dep = p_dep.stat().st_mtime
    except OSError:
        return None
    if mtime_dep <= c_dep[1]:
        return None
    if not git.khong_doi_tu(c_gate[0], p_dep):
        return None
    return (f"mtime {dep} mới hơn chỉ vì git ghi lại tệp sau commit {c_dep[0][:8]}; nội dung {dep} không đổi kể từ "
            f"commit {c_gate[0][:8]} của {gate} ⇒ không tính {gate} là cũ")


class _NhanChungSoKhoa:
    """Đọc sổ khoá `qms/SO_KHOA.json` — CHỈ để GỠ cảnh báo «cũ» của cổng ĐANG KHOÁ đã được đo lại sau thượng nguồn.

    Vì sao (22/12/2026, diễn tập trọn chuỗi BTM/C1a): hai luật cãi nhau — cổng đã khoá không bao giờ được sinh lại tại
    chỗ (P-13), còn độ tươi đòi sinh lại khi thượng nguồn mới hơn ⇒ G0/G1 khoá phiên bản mới là G3 đang khoá «cũ» vĩnh
    viễn và G10-AUTO-03 chặn gói phát hành, không đường nào gỡ được. Phép đo đúng cho cổng khoá không phải «sinh lại»
    mà «đo lại CHUẨN KHOÁ trên thượng nguồn hiện tại» (`so_khoa.py ghi-can-cu`): đạt ⇒ nội dung khoá vẫn đứng vững với
    thượng nguồn mới. Mọi thứ không đo được (sổ hỏng, chưa có căn cứ, sổ bị sửa tay) ⇒ giữ «cũ»."""

    def __init__(self, out_dir: Path) -> None:
        self.xanh: Dict[str, Dict[str, object]] = {}
        qms = Path(out_dir) / "qms"
        if not (qms / "SO_KHOA.json").is_file():
            return
        try:
            import so_khoa as SK  # noqa: PLC0415 — import lười: so_khoa kéo theo bộ vết kiểm toán
            kq = SK.kiem(qms, Path(out_dir))
            if kq.get("do"):
                return  # sổ/khoá có vi phạm 🔴 ⇒ sổ không làm nhân chứng được
            so = SK.doc_so(qms)
            for gate in kq.get("xanh") or []:
                cur = SK._phien_ban_hien_hanh((so.get("cong") or {}).get(gate) or {}) or {}
                cc = cur.get("can_cu")
                if isinstance(cc, dict) and not SK.kiem_can_cu(Path(out_dir), gate, so["cong"][gate])[0]:
                    self.xanh[gate] = {"so": cur.get("so"), "luc": cc.get("luc"),
                                       "ket": (cc.get("chuan") or {}).get("ket")}
        except Exception:  # noqa: BLE001 — không đọc được sổ ≠ cổng tươi
            self.xanh = {}


def ly_do_cuu_theo_so_khoa(out_dir: Path, gate: str, dep: str,
                           so_khoa: Optional["_NhanChungSoKhoa"]) -> Optional[str]:
    """Lý do GỠ cảnh báo «`gate` cũ hơn `dep`» khi `gate` đang khoá và chuẩn khoá của nó ĐÃ ĐO LẠI ĐẠT sau khi `dep`
    đổi. Đủ cả ba: khoá nguyên vẹn (so_khoa.kiem xanh, sổ khớp vết kiểm toán) · căn cứ đo ra DAT · mốc đo muộn hơn (hoặc
    cùng giây) mtime checkpoint `dep`. Thiếu một ⇒ None ⇒ giữ «cũ»."""
    muc = so_khoa.xanh.get(gate) if so_khoa is not None else None
    if not muc or muc.get("ket") != "DAT":
        return None
    luc, dm = _moc_utc(muc.get("luc")), checkpoint_mtime(out_dir, dep)
    if luc is None or dm is None or dm > luc + 1.0:  # mốc đo ghi tới giây
        return None
    return (f"{gate} v{muc.get('so')} đang KHOÁ và chuẩn khoá đã đo lại ĐẠT lúc {muc.get('luc')}, sau khi {dep} đổi ⇒ "
            f"nội dung khoá vẫn đứng vững, không tính {gate} là cũ")


def _moc_utc(s: object) -> Optional[float]:
    """«YYYY-MM-DDTHH:MM:SSZ» (giờ UTC của sổ khoá) → epoch giây; khác khuôn ⇒ None."""
    from datetime import datetime, timezone
    try:
        return datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def find_stale_gates(out_dir: Path, *, dung_git: bool = True,
                     ghi_cuu: Optional[List[Dict[str, object]]] = None) -> List[Dict[str, object]]:
    """Tìm các cổng CŨ (stale) hoặc downstream MỒ CÔI.

    Trả list dict{gate, kind, reason, offending_upstream}. kind ∈
    {'stale', 'orphan_downstream'}.

    `dung_git` (18/11/2026): cặp bị mtime báo «cũ» được đối chiếu lịch sử git (`ly_do_cuu_theo_git`) — chỉ GỠ khi có
    bằng chứng mtime mới hơn là do git ghi lại tệp và nội dung thượng nguồn không đổi; không bao giờ THÊM «tươi» cho cặp
    mtime chưa báo cũ. Cặp được gỡ ghi vào `ghi_cuu` (nếu truyền) để báo cáo nói rõ. Cặp còn lại đối chiếu sổ khoá
    (22/12/2026, `ly_do_cuu_theo_so_khoa`): cổng ĐANG KHOÁ không sinh lại được nên tính theo lần đo lại chuẩn khoá.
    """
    out: List[Dict[str, object]] = []
    mtimes = {g: checkpoint_mtime(out_dir, g) for g in GATE_ORDER}
    git: Optional[_NhanChungGit] = None  # chỉ dựng khi có cặp «cũ» cần đối chiếu
    so_khoa: Optional[_NhanChungSoKhoa] = None  # như trên — cổng đang khoá đã đo lại chuẩn khoá

    for gate in GATE_ORDER:
        gm = mtimes[gate]
        if gm is None:
            continue  # cổng chưa chạy — không phải stale, chỉ là chưa có
        deps = GATE_DEPS.get(gate, [])
        present_deps = [(d, mtimes[d]) for d in deps if mtimes[d] is not None]
        missing_deps = [d for d in deps if mtimes[d] is None]

        # Downstream mồ côi: cổng này có checkpoint nhưng thượng nguồn còn thiếu.
        if missing_deps:
            out.append({
                "gate": gate, "kind": "orphan_downstream",
                "reason": f"{gate} có checkpoint nhưng thượng nguồn còn THIẾU: "
                          f"{', '.join(missing_deps)}",
                "offending_upstream": missing_deps,
            })
            continue

        # Stale: cổng này sinh TRƯỚC một thượng nguồn (quá dung sai cùng-đợt).
        newer = [
            d for d, dm in present_deps
            if dm is not None and dm - gm > SAME_RUN_TOLERANCE_S
        ]
        if newer and dung_git:
            if git is None:
                git = _NhanChungGit(out_dir)
            con_cu: List[str] = []
            for d in newer:
                ly_do = ly_do_cuu_theo_git(out_dir, gate, d, git)
                if ly_do is None:
                    con_cu.append(d)
                elif ghi_cuu is not None:
                    ghi_cuu.append({"gate": gate, "upstream": d, "reason": ly_do})
            newer = con_cu
        if newer:
            if so_khoa is None:
                so_khoa = _NhanChungSoKhoa(out_dir)
            con_cu = []
            for d in newer:
                ly_do = ly_do_cuu_theo_so_khoa(out_dir, gate, d, so_khoa)
                if ly_do is None:
                    con_cu.append(d)
                elif ghi_cuu is not None:
                    ghi_cuu.append({"gate": gate, "upstream": d, "reason": ly_do, "nhan_chung": "so_khoa"})
            newer = con_cu
        if newer:
            out.append({
                "gate": gate, "kind": "stale",
                "reason": f"{gate} sinh TRƯỚC thượng nguồn {', '.join(newer)} "
                          f"(> {SAME_RUN_TOLERANCE_S:.0f}s) → cần chạy lại để "
                          "đồng bộ dữ liệu mới nhất",
                "offending_upstream": newer,
            })
    return out


# Ngưỡng nhận ra mtime bị DÀN PHẲNG: các checkpoint cùng mtime (≤ dung sai cùng-đợt) trong khi dấu thời gian GHI TRONG
# nội dung trải hơn một ngày.
NGUONG_DAN_PHANG_NOI_DUNG_S = 86_400.0


def mtime_khong_tin_duoc(out_dir: Path) -> Optional[str]:
    """Lý do nếu mtime checkpoint KHÔNG còn tin được để đo độ tươi; None nếu tin được.

    VÁ 04/10/2026 (điều phối thống nhất G0–G10): độ tươi đo bằng mtime tệp. Bản clone mới (phiên Cloud, máy mới,
    giải nén bản sao lưu) gán CÙNG một mtime cho mọi checkpoint ⇒ find_stale_gates thấy «cùng đợt» ⇒ báo TƯƠI dù một
    cổng sau đang dựa trên thượng nguồn cũ — và G10-AUTO-03 dùng đúng phép đo này làm tiêu chí CHẶN. Dấu hiệu nhận
    ra: ≥ 3 checkpoint, mtime trải ≤ SAME_RUN_TOLERANCE_S, nhưng dấu thời gian trong nội dung
    (generated_at/run_date) trải > NGUONG_DAN_PHANG_NOI_DUNG_S. Khi đó KHÔNG kết luận được (không phải «tươi»)."""
    mtimes, tem = [], []
    for g in GATE_ORDER:
        p = checkpoint_path(out_dir, g)
        if not p.exists():
            continue
        try:
            mtimes.append(p.stat().st_mtime)
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        stamp = (data.get("generated_at") or data.get("run_date")) if isinstance(data, dict) else None
        t = _parse_stamp(str(stamp)) if stamp else None
        if t is not None:
            tem.append(t)
    if len(mtimes) < 3 or len(tem) < 3:
        return None
    if max(mtimes) - min(mtimes) <= SAME_RUN_TOLERANCE_S and max(tem) - min(tem) > NGUONG_DAN_PHANG_NOI_DUNG_S:
        return (f"{len(mtimes)} checkpoint cùng mtime (trải {max(mtimes) - min(mtimes):.0f}s) nhưng nội dung sinh "
                f"cách nhau {(max(tem) - min(tem)) / 86400:.1f} ngày — mtime đã bị dàn phẳng (bản clone/sao chép); "
                "KHÔNG đo được độ tươi. "
                "Đo trên cây gốc của đề tài, hoặc chạy lại chuỗi run_pipeline.py --from <cổng sớm nhất đã đổi>.")
    return None


def stale_report(out_dir: Path) -> Dict[str, object]:
    """Báo cáo tổng hợp freshness cho 1 study.

    mtime bị dàn phẳng ⇒ fresh=False kèm `mtime_khong_tin_duoc` (không phải tươi).
    `cuu_theo_git`: các cặp mtime báo «cũ» được gỡ có bằng chứng — git chứng minh chỉ là tệp bị ghi lại
    (`ly_do_cuu_theo_git`), hoặc cổng đang khoá đã đo lại chuẩn khoá sau thượng nguồn (`nhan_chung: so_khoa`)."""
    cuu: List[Dict[str, object]] = []
    issues = find_stale_gates(out_dir, ghi_cuu=cuu)
    dan_phang = mtime_khong_tin_duoc(out_dir)
    if dan_phang:
        issues = issues + [{"gate": "*", "kind": "mtime_khong_tin_duoc", "reason": dan_phang, "offending_upstream": []}]
    present = [g for g in GATE_ORDER if checkpoint_mtime(out_dir, g) is not None]
    return {
        "checkpoints_present": present,
        "n_present": len(present),
        "issues": issues,
        "n_issues": len(issues),
        "fresh": len(issues) == 0,
        "stale_gates": [i["gate"] for i in issues if i["kind"] == "stale"],
        "orphan_gates": [i["gate"] for i in issues if i["kind"] == "orphan_downstream"],
        "mtime_khong_tin_duoc": dan_phang,
        "cuu_theo_git": cuu,
    }


def print_report(report: Dict[str, object]) -> None:
    status = "✅ TƯƠI (nhất quán)" if report["fresh"] else "⚠ CÓ CỔNG CŨ/MỒ CÔI"
    print(f"  Freshness chuỗi checkpoint: {status}")
    for muc in report.get("cuu_theo_git") or []:
        print(f"    ℹ [{muc.get('nhan_chung') or 'git'}] {muc['gate']} ← {muc['upstream']}: {muc['reason']}")
    print(f"    - checkpoint có: {', '.join(report['checkpoints_present']) or '(chưa có)'}")
    for issue in report["issues"]:
        print(f"    ⚠ [{issue['kind']}] {issue['reason']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Kiểm tính tươi chuỗi checkpoint G0-G10.")
    ap.add_argument("--study", required=True, help="Mã đề tài")
    ap.add_argument("--json", action="store_true", help="In JSON thay vì văn bản")
    args = ap.parse_args()

    out_dir = BASE / "exports" / args.study
    if not out_dir.exists():
        print(f"❌ Không thấy thư mục {out_dir}")
        return 2
    report = stale_report(out_dir)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0 if report["fresh"] else 1


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
