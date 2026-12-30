#!/usr/bin/env python3
"""chay_xuyen_suot.py — MỘT lệnh nối trọn chuỗi G0→G10 cho đề tài THẬT, dừng ở đúng MỘT việc kế tiếp (22/12/2026).

VÌ SAO CÓ CÔNG CỤ NÀY
---------------------
Mỗi khâu đã có công cụ riêng, nhưng `run_pipeline.py` chỉ gọi `run_gN_auto.py`: nó không tiếp nhận/làm sạch dữ liệu,
không chạy đặc tả SAP, không tái chạy tất định, không kiểm bản diễn giải, không ước chi phản biện API. Thứ tự đúng của
các bước đó trước đây chỉ nằm trong bộ giả lập (`gia_lap_tron_vong.py`) và trong văn bản hướng dẫn agent. Công cụ này
đưa thứ tự ấy vào một lệnh dùng cho đề tài thật.

  xem   chỉ đọc: chuỗi đang ở đâu, việc kế tiếp là gì, của ai.
  chay  tự làm liên tiếp mọi bước MÁY làm được, dừng khi gặp việc không phải của máy, in đúng một việc kế tiếp:
          👤 người   nộp Hội đồng, ký, xác nhận, đưa dữ liệu, giải quyết truy vấn (mã 10)
          🤖 agent   viết/sửa nội dung bằng agent chuyên trách rồi chạy lại lệnh này (mã 11)
          💰 chi phí gọi Claude API có tính phí — in ước tính rồi dừng; chỉ gọi khi lệnh mang lời duyệt chi (mã 12)
        Chuỗi đã xong ⇒ mã 0; một bước hỏng hoặc không đo được ⇒ mã 1.

GIỚI HẠN CỐ Ý (có test canh): công cụ KHÔNG ký (`approve_gate.py`), KHÔNG khoá dữ liệu thay người (không truyền cờ
`--confirm-*`), KHÔNG ghi duyệt đặc tả, KHÔNG điền `study_meta.json`, KHÔNG dùng cờ bỏ qua `--i-know-*`.
`--goi-api` chỉ được truyền cho ĐÚNG MỘT công cụ (phản biện độc lập G8) và chỉ khi lệnh mang `--duyet-chi "<nguyên văn
lời bác sĩ, có mức USD>"`; tổng ước chi theo cùng một lời duyệt không vượt mức đó, mỗi lượt ghi sổ TRƯỚC khi gọi.
Cổng đã khoá không bao giờ được sinh lại. Dữ liệu chỉ được nhận khi mọi cổng G0–G4 đã khoá; phép chặn của
`import_real_dataset.py` vẫn là lớp thứ hai. Biên nhận ở `state/xuyen_suot/<mã>.json` chỉ có mã bước, mã thoát,
SHA-256 và sổ chi API (lời duyệt, mức, ước chi từng lượt) — không có giá trị dữ liệu.

Dùng:
  python tools/chay_xuyen_suot.py xem  --study <mã>
  python tools/chay_xuyen_suot.py chay --study <mã> [--topic "<chủ đề>"]
  python tools/chay_xuyen_suot.py chay --study <mã> --du-lieu lan1.xlsx --du-lieu-lan-2 lan2.xlsx
  python tools/chay_xuyen_suot.py chay --study <mã> --duyet-chi "Duyệt chi phản biện G8 tối đa <số> USD"

Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

CAN_KIEM = "Cần bác sĩ kiểm chứng."
MAY, NGUOI, AGENT, CHI_PHI, LOI, XONG = "may", "nguoi", "agent", "chi_phi", "loi", "xong"
MA_THOAT = {XONG: 0, LOI: 1, NGUOI: 10, AGENT: 11, CHI_PHI: 12}
BIEU_TUONG = {MAY: "⚙", NGUOI: "👤", AGENT: "🤖", CHI_PHI: "💰", LOI: "🔴", XONG: "✅"}
CONG_GIAY = ("G0", "G1", "G2", "G3", "G4")  # sinh được trước khi có dữ liệu
TRAN_BUOC = 60  # chặn vòng lặp vô hạn nếu một phép đo không bao giờ đổi
CO_CAM = ("--goi-api", "--ap-dung-duyet", "--i-know", "--confirm-", "--no-validate")
CONG_CU_CAM = ("approve_gate.py", "lock_analysis_dataset.py", "trinh_ky_cong.py")
CONG_CU_TINH_PHI = "phan_bien_doc_lap_api.py"  # công cụ tính phí duy nhất chuỗi được gọi — khi có lời duyệt chi
#: mức tiền trong lời duyệt: «2,5 USD», «$3», «3 đô»
_MUC_CHI_RE = re.compile(r"\$\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*(?:USD|\$|đô)", re.IGNORECASE)

#: Agent soạn/sửa nội dung của từng cổng (điều phối cổng giao tiếp cho agent chuyên trách).
AGENT_CONG = {g: f"dieu-phoi-{g.lower()}" for g in (f"G{i}" for i in range(11))}

#: Các điều người khoá dữ liệu tự kiểm — cờ tương ứng của lock_analysis_dataset.py do NGƯỜI thêm, máy không thêm.
XAC_NHAN_KHOA = (
    ("--confirm-deidentified", "dữ liệu đã khử định danh"),
    ("--confirm-clean-copy", "đang khoá bản đã làm sạch, bản gốc còn nguyên"),
    ("--confirm-no-open-query", "không còn truy vấn mở"),
    ("--confirm-sap-locked", "kế hoạch phân tích đã khoá trước khi xem dữ liệu"),
    ("--confirm-dictionary-crf-aligned", "từ điển biến khớp phiếu thu thập"),
    ("--confirm-access-control-reviewed", "đã rà quyền truy cập dữ liệu"),
    ("--confirm-backup-restore-tested", "đã thử khôi phục từ bản sao lưu"),
    ("--confirm-retention-plan", "đã có kế hoạch lưu trữ"),
    ("--confirm-protocol-deviations-reconciled", "đã đối chiếu các sai lệch đề cương"),
    ("--confirm-audit-trail-reviewed", "đã rà nhật ký thay đổi"),
)

#: Chuẩn RECORD đòi hai điều này cho dữ liệu trích từ hồ sơ thường quy (mục 12.1 và 6.2) — chỉ người có mặt mới biết.
KHAI_RECORD = (("routine_database_access", "ai được truy cập cơ sở dữ liệu bệnh viện, mức nào"),
               ("routine_code_validation", "mã bệnh/mã thuốc đã được kiểm định bằng cách nào"))


@dataclass
class Buoc:
    """Một bước của chuỗi. `lenh` là danh sách đối số (tên công cụ + tham số), chỉ thi hành khi loại là MAY."""

    ma: str
    cong: str
    loai: str
    viec: str
    lenh: List[str] = field(default_factory=list)
    chi_tiet: List[str] = field(default_factory=list)
    dau_vao: List[Path] = field(default_factory=list)
    dau_ra: List[Path] = field(default_factory=list)
    khai: Dict[str, str] = field(default_factory=dict)  # dấu phần khai trong study_meta.json mà bước này dùng
    uoc_usd: Optional[float] = None  # bước tính phí: ước chi của lượt gọi
    nhac: List[str] = field(default_factory=list)  # điều nên biết, không phải việc phải làm để đi tiếp

    def xuat(self) -> Dict[str, Any]:
        return {"ma": self.ma, "cong": self.cong, "loai": self.loai, "viec": self.viec,
                "lenh": dong_lenh(self.lenh) if self.lenh else None, "chi_tiet": self.chi_tiet, "nhac": self.nhac}


# ───────────────────────────────────────────────────────────────────────────── tiện ích
def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def bam(p: Path) -> Optional[str]:
    """SHA-256 của tệp; không đọc được ⇒ None (không bao giờ coi là «không đổi»). study_meta.json: bỏ khối đích công
    bố, không bước nào của chuỗi dùng nó."""
    h = hashlib.sha256()
    try:
        if Path(p).name == "study_meta.json":
            import gate_contract as GC  # noqa: PLC0415

            return hashlib.sha256(GC.bam_ho_so(p)).hexdigest()
        with Path(p).open("rb") as fh:
            for khoi in iter(lambda: fh.read(1 << 20), b""):
                h.update(khoi)
    except OSError:
        return None
    return h.hexdigest()


def dong_lenh(lenh: Sequence[str], python: Optional[str] = None) -> str:
    """Dòng lệnh dán thẳng được vào Terminal (kèm cd đường dẫn đầy đủ)."""
    dau = [python or sys.executable, f"tools/{lenh[0]}", *lenh[1:]]
    # ô «<…>» do người thay: giữ nguyên để nhìn thấy, vẫn nằm trong nháy đơn nên shell không hiểu nhầm là chuyển hướng
    return f"cd {shlex.quote(str(BASE))} && " + " ".join(shlex.quote(str(x)) for x in dau)


@dataclass(frozen=True)
class DuyetChi:
    """Lời duyệt chi NGUYÊN VĂN của bác sĩ và mức USD đọc từ chính lời đó (nêu nhiều số ⇒ lấy số nhỏ nhất)."""

    loi: str
    tran_usd: float

    @classmethod
    def doc(cls, loi: Optional[str]) -> Optional["DuyetChi"]:
        if loi is None:
            return None
        so = [float((a or b).replace(",", ".")) for a, b in _MUC_CHI_RE.findall(loi)]
        if not so or min(so) <= 0:
            raise ValueError("--duyet-chi phải là nguyên văn lời duyệt của bác sĩ và có mức tiền, vd «tối đa 3 USD»")
        return cls(loi.strip(), min(so))


def kiem_lenh_duoc_phep(lenh: Sequence[str], duyet_chi: Optional[DuyetChi] = None) -> None:
    """Rào cuối trước khi thi hành: công cụ ký/khoá/duyệt và cờ xác nhận/bỏ qua/tính phí không bao giờ được máy gọi.
    Ngoại lệ duy nhất: phản biện độc lập G8 với `--goi-api` khi có lời duyệt chi — đúng khuôn tham số, không thêm gì."""
    if not lenh or lenh[0] in CONG_CU_CAM:
        raise PermissionError(f"công cụ dành cho người: {lenh[0] if lenh else '(trống)'}")
    if len(lenh) > 1 and lenh[1] in ("duyet", "chot"):
        raise PermissionError(f"lệnh duyệt dành cho người: {lenh[0]} {lenh[1]}")
    if lenh[0] == "so_khoa.py" and list(lenh[1:2]) != ["ghi-can-cu"]:  # đo lại chuẩn khoá; không mở, không khoá
        raise PermissionError(f"sổ khoá: chuỗi chỉ được đo lại chuẩn khoá, không {' '.join(map(str, lenh[1:2]))}")
    xau = [x for x in lenh[1:] if str(x).startswith(CO_CAM)]
    if duyet_chi and lenh[0] == CONG_CU_TINH_PHI and lenh[1:2] == ["--study"] and list(lenh[3:]) in (
            ["--goi-api"], ["--tham-tra-lai", "--goi-api"]):
        return
    if xau:
        raise PermissionError(f"cờ dành cho người: {', '.join(xau)}")


def chay_that(lenh: Sequence[str], timeout: int = 7200, duyet_chi: Optional[DuyetChi] = None) -> Tuple[int, str]:
    """Chạy một công cụ của kho; trả (mã thoát, đầu ra gộp). Hết giờ ⇒ 124."""
    kiem_lenh_duoc_phep(lenh, duyet_chi)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run([sys.executable, str(TOOLS / lenh[0]), *map(str, lenh[1:])], cwd=str(BASE), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f"quá {timeout} giây"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


BIEN_NHAN_A12 = ("A12_RETRACTION_RECEIPT.json", "A12_METADATA_RECEIPT.json")
RUT_BAI_XAU = ("retracted", "expression_of_concern", "unresolved")
GOC_XAU = ("unresolved",)
#: Lượt kiểm rút bài không lấy được bản ghi thì sau ngần này giờ mới tra lại (đủ thưa để không lắp lại gói mỗi lượt gọi)
THU_LAI_RUT_BAI_GIO = 12


class SoBienNhan:
    """Sổ biên nhận bước máy: mã thoát + SHA-256 đầu vào/đầu ra. Không chứa nội dung tệp."""

    def __init__(self, duong_dan: Path):
        self.p = Path(duong_dan)
        self.d = _doc_json(self.p)

    def ghi(self, b: Buoc, ma: int) -> None:
        self.d[b.ma] = {"ma_thoat": ma, "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
                        "dau_vao": {**{p.name: bam(p) for p in b.dau_vao}, **b.khai},
                        "dau_ra": {p.name: bam(p) for p in b.dau_ra}}
        self._luu()

    def da_chi(self, duyet: "DuyetChi") -> float:
        """Tổng ước chi của mọi lượt gọi API đã ghi theo ĐÚNG lời duyệt này."""
        return sum(float(x.get("uoc_usd") or 0) for x in self.d.get("chi_api") or [] if x.get("loi_duyet") == duyet.loi)

    def ghi_chi(self, ma_buoc: str, duyet: "DuyetChi", uoc_usd: float) -> None:
        """Ghi lượt chi TRƯỚC khi gọi: lượt gọi hỏng giữa chừng vẫn tính vào mức đã duyệt, không chi lặp."""
        self.d.setdefault("chi_api", []).append({
            "buoc": ma_buoc, "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
            "loi_duyet": duyet.loi, "tran_usd": duyet.tran_usd, "uoc_usd": round(uoc_usd, 3)})
        self._luu()

    def _luu(self) -> None:
        self.p.parent.mkdir(parents=True, exist_ok=True)
        tam = self.p.with_suffix(".tmp")
        tam.write_text(json.dumps(self.d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(tam, self.p)

    def dau_ra_nguyen(self, ma: str, p: Path) -> bool:
        """Tệp đầu ra còn đúng nội dung máy đã ghi (chưa ai biên tập)."""
        cu = ((self.d.get(ma) or {}).get("dau_ra") or {}).get(Path(p).name)
        return cu is not None and cu == bam(p)

    def cu(self, ma: str, dau_vao: Sequence[Path], khai: Optional[Dict[str, str]] = None) -> Optional[bool]:
        """True = đầu vào đã đổi sau lượt chạy; False = chưa đổi; None = chưa có biên nhận của bước này."""
        r = self.d.get(ma)
        if not isinstance(r, dict):
            return None
        nay = {**{p.name: bam(p) for p in dau_vao}, **(khai or {})}
        return any(v is None for v in nay.values()) or nay != r.get("dau_vao")


# ───────────────────────────────────────────────────────────────────────────── bối cảnh + các phép đo
CA_HO_SO = "+ho_so"  # đuôi khoá của dấu khai tính cả các khoá cấp cao của study_meta


class NguCanh:
    """Mọi phép đo của một lượt. Test thay từng hàm; mặc định là bộ đo thật của kho."""

    def __init__(self, study: str, *, exports: Optional[Path] = None, topic: Optional[str] = None,
                 du_lieu: Optional[Path] = None, du_lieu_2: Optional[Path] = None,
                 giai_truy_van: Optional[Path] = None, so: Optional[SoBienNhan] = None,
                 chay: Callable[..., Tuple[int, str]] = chay_that, duyet_chi: Optional[DuyetChi] = None,
                 tep_kem: Sequence[Path] = ()):
        if not re.fullmatch(r"[A-Za-z0-9._-]+", study) or study in (".", ".."):
            raise ValueError("--study chỉ nhận chữ không dấu, số và ._-")
        self.study = study
        self.a12_truoc: Dict[str, bytes] = {}
        self.da_dung_giay = False
        self.da_do_khoa: Dict[str, List[str]] = {}  # cổng khoá đã đo lại trong lượt này → lý do nếu chưa ghi được mốc
        self.exports = Path(exports) if exports else BASE / "exports"
        self.out = self.exports / study
        self.topic = topic
        self.du_lieu, self.du_lieu_2, self.giai_truy_van = du_lieu, du_lieu_2, giai_truy_van
        self.so = so or SoBienNhan(BASE / "state" / "xuyen_suot" / f"{study}.json")
        self.chay = chay
        self.duyet_chi = duyet_chi
        self.tep_kem = list(tep_kem)

    def tep(self, ten: str) -> Path:
        return self.out / ten.format(study=self.study)

    def meta(self) -> Dict[str, Any]:
        return _doc_json(self.out / "study_meta.json")

    def tham_so(self, gate: str, khoa: str) -> Any:
        return ((self.meta().get("gate_params") or {}).get(gate) or {}).get(khoa)

    def dau_khai(self, *cong: str, ca_ho_so: bool = False) -> Dict[str, str]:
        """Dấu của phần người khai cho các cổng này (gate_params + tên đề tài) — đổi thì tài liệu cổng phải sinh lại.
        `ca_ho_so`: tính cả mọi khoá cấp cao của study_meta (đề cương lắp cuối đọc chúng)."""
        m = self.meta()
        gp = m.get("gate_params") or {}
        lay = {"gate_params": {g: gp.get(g) for g in cong}, "title": m.get("title"), "query_en": m.get("query_en")}
        if ca_ho_so:
            lay["ho_so"] = {k: v for k, v in m.items() if k != "gate_params"}
        van = json.dumps(lay, ensure_ascii=False, sort_keys=True)
        return {f"khai:{'-'.join(cong)}{CA_HO_SO if ca_ho_so else ''}": hashlib.sha256(van.encode("utf-8")).hexdigest()}

    def sinh_truoc_khoa(self, gate: str) -> bool:
        """Tài liệu cổng được dựng TRƯỚC khi khoá dữ liệu (khung dựng sớm) — so ngày ghi trong tệp, trùng ngày thì so
        giờ tệp."""
        cp_p, man_p = self.out / f"{gate}_checkpoint.json", self.out / "DATA_LOCK_manifest.json"
        cp = _doc_json(cp_p)
        a = str(cp.get("generated_at") or cp.get("run_date") or "")[:10]
        b = str(_doc_json(man_p).get("locked_at") or "")[:10]
        if a and b and a != b:
            return a < b
        try:
            return cp_p.stat().st_mtime < man_p.stat().st_mtime
        except OSError:
            return True

    def chuoi(self) -> Dict[str, Any]:
        import buoc_dang_mo as BDM  # noqa: PLC0415 — nạp muộn (mô-đun lớn)

        return BDM.phan_tich(self.study, self.out)

    def cong_cu_ky(self) -> Dict[str, str]:
        """{cổng: lý do} của cổng có checkpoint sinh TRƯỚC thượng nguồn — cùng phép đo mà tiêu chí độ tươi của G10 dùng
        để chặn gói phát hành, nên phải sạch từ trước khi mời người ký."""
        import pipeline_freshness as PF  # noqa: PLC0415

        return {str(i["gate"]): str(i["reason"]) for i in PF.find_stale_gates(self.out) if i.get("kind") == "stale"}

    def dang_khoa_so(self, gate: str) -> bool:
        """Cổng đang KHOÁ trong sổ khoá của đề tài ⇒ không sinh lại tại chỗ được, chỉ đo lại chuẩn khoá."""
        import so_khoa as SK  # noqa: PLC0415

        return SK.chan_ghi_cong_khoa(self.out, gate) is not None

    def canh_bao_khoa(self, gate: str) -> List[str]:
        """Cảnh báo của sổ khoá về đúng cổng này (chờ chấm sống lại, căn cứ đổi sau khoá, khoá bị phá…)."""
        import so_khoa as SK  # noqa: PLC0415

        kq = SK.kiem(self.out / "qms", self.out)
        return [x for x in (*kq["do"], *kq["vang"]) if x.startswith((f"{gate}:", f"{gate} v"))]

    def lenh_cong(self, gate: str) -> Optional[List[str]]:
        """Lệnh sinh một cổng, kèm tham số khôi phục từ hồ sơ — đúng bộ dựng lệnh của run_pipeline."""
        import run_pipeline as RP  # noqa: PLC0415

        cmd = RP._build_cmd(gate, self.study, self.out, self.topic, RP._load_meta(self.out))
        return None if cmd is None else [Path(cmd[1]).name, *cmd[2:]]

    def bi_chan(self, gate: str) -> Optional[str]:
        import gate_contract as GC  # noqa: PLC0415

        return GC.blocked_detail(_doc_json(self.out / f"{gate}_checkpoint.json"))

    def du_lieu_khoa(self) -> Tuple[Optional[Path], str]:
        """(tệp dữ liệu đã khoá, "") hoặc (None, lý do) — kiểm bằng đúng hàm của cổng, gồm khớp SHA-256."""
        import cau_noi_spss as SP  # noqa: PLC0415

        try:
            return SP.tim_du_lieu_khoa(self.study)[0], ""
        except (SP.KhongDoDuoc, SP.TuChoi) as exc:
            return None, str(exc)

    def con_thieu_truoc_khoa(self) -> List[str]:
        """Hồ sơ vận hành G5 và kế hoạch quản lý dữ liệu còn thiếu gì để khoá được — đúng hàm lệnh khoá sẽ dùng."""
        import g5_quality_gate as G5Q  # noqa: PLC0415

        vh = G5Q.evaluate_operational_readiness(self.out / G5Q.OPERATIONAL_READINESS_JSON)
        ra = [f"hồ sơ vận hành: {x}" for x in vh.get("issues") or []]
        if not vh.get("valid") and not ra:
            ra.append("hồ sơ vận hành chưa đạt")
        ra += self.thieu_thoi_gian_thu_thap()
        try:
            dmp = self.tep("G5_A6_DATA_MGMT_{study}.md").read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ra + ["không đọc được kế hoạch quản lý dữ liệu"]
        return ra + [f"kế hoạch quản lý dữ liệu: {x}" for x in G5Q.dmp_chua_hoan_tat_khi_khoa(dmp)]

    def thieu_thoi_gian_thu_thap(self) -> List[str]:
        """Ngày bắt đầu/kết thúc thu thập THẬT — bản thảo G7 dùng cho mục Phương pháp; G5 khoá rồi mới khai thì muộn."""
        khai = self.tham_so("G5", "thoi_gian_thu_thap")
        try:
            tu, den = (date.fromisoformat(str((khai or {}).get(k))) for k in ("tu", "den"))
            if tu <= den:
                return self._thoi_gian_thu_thap_sai_thu_tu(tu, den)
        except (AttributeError, ValueError):
            pass
        return ['ngày bắt đầu và kết thúc thu thập thật: study_meta.json → gate_params.G5.thoi_gian_thu_thap = '
                '{"tu": "<YYYY-MM-DD>", "den": "<YYYY-MM-DD>"}; thử nghiệm và nghiên cứu có theo dõi thêm "tuyen_den" '
                '(ngày tuyển người cuối cùng) — bản thảo dùng ở mục Phương pháp']

    def _thoi_gian_thu_thap_sai_thu_tu(self, tu: date, den: date) -> List[str]:
        """Kỳ thu thập đã khai có nằm sau ngày Hội đồng Đạo đức chấp thuận và không quá hôm nay không (24/12/2026) —
        cùng phép so mà cổng G7 dùng, báo trước khi khoá dữ liệu."""
        import g2_quality_gate as G2Q  # noqa: PLC0415

        g2 = _doc_json(self.out / "G2_checkpoint.json")
        duyet = G2Q._parse_iso_date(g2.get("g2_approval_date")) if g2.get("g2_status") == "LOCKED" else None
        g2_khai = (_doc_json(self.out / "study_meta.json").get("gate_params") or {}).get("G2") or {}
        ra = []
        if den > date.today():
            ra.append(f"ngày kết thúc thu thập {den:%d/%m/%Y} còn ở tương lai: chưa thu thập xong thì chưa khoá "
                      "dữ liệu")
        if G2Q.tuyen_truoc_chap_thuan(tu, duyet, g2_khai):
            ra.append(f"thu thập từ {tu:%d/%m/%Y}, trước ngày Hội đồng Đạo đức chấp thuận {duyet:%d/%m/%Y} (đề cương "
                      "được chấp thuận lại sau sửa đổi: khai gate_params.G2.ngay_chap_thuan_lan_dau; "
                      f"{G2Q.GOI_Y_NGAY_TRICH})")
        return ra

    def so_dong_mau(self) -> int:
        """Số hàng có kiểm tra nhập của mẫu Excel: đủ cỡ mẫu G3 cộng một nửa (người từ chối, phiếu hỏng), tròn trăm.
        Thiết kế tự đối chứng (ca bắt chéo): cỡ mẫu là số người, mỗi người một hàng cho mỗi cửa sổ."""
        g3 = _doc_json(self.out / "G3_checkpoint.json")
        gh = g3.get("ghep_ca_the") if isinstance(g3.get("ghep_ca_the"), dict) else {}
        m = gh.get("so_chung_moi_ca")
        hang = 1 + m if gh.get("tu_doi_chung") and isinstance(m, int) and not isinstance(m, bool) else 1
        n = max([1000.0] + [float(g3[k]) * 1.5 * hang for k in ("confirmed_n", "n_adjusted", "n_total")
                            if isinstance(g3.get(k), (int, float)) and not isinstance(g3.get(k), bool)])
        return min(20000, int(-(-n // 100) * 100))

    def mau_khop(self, p: Path) -> Optional[bool]:
        """Mẫu nhập liệu sinh từ đúng từ điển hiện tại? None = không đọc được dấu."""
        import nhap_lieu_excel as NLE  # noqa: PLC0415

        try:
            return NLE.mau_khop_tu_dien(self.study, p)
        except Exception:  # noqa: BLE001 — không đo được ≠ khớp
            return None

    def lenh_duyet(self, cong_cu: str) -> str:
        return dong_lenh([cong_cu, "duyet", "--study", self.study, "--vai", "PI", "--tham-chieu", "<MÃ_THAM_CHIẾU>",
                          "--ap-dung"])

    def cong_thuc_phai_sinh(self) -> Tuple[List[str], int]:
        """(lỗi công thức biến phái sinh, số công thức chưa có chữ duyệt còn hiệu lực)."""
        import bien_phai_sinh as BPS  # noqa: PLC0415

        if not (self.out / BPS.TEP_DAC_TA).is_file():
            return [], 0
        try:
            bien = BPS.doc_dac_ta(self.out)
            kq = BPS.kiem_dac_ta(bien, BPS.doc_danh_muc_tu_dien(self.out, self.study))
        except Exception as exc:  # noqa: BLE001 — đọc không được là việc phải sửa, không phải «không có công thức»
            return [f"công thức biến phái sinh: {str(exc)[:240]}"], 0
        return ([f"công thức biến {t}: {v}" for t, v in list(kq.loi.items())[:6]],
                len({b.goc for b in bien if kq.trang_thai[b.ten] in ("CHUA_DUYET", "HET_HIEU_LUC", "SAI_DANG")}))

    def thieu_tep_kem(self) -> List[str]:
        """Tệp số liệu đi kèm mà đặc tả phân tích đọc thêm nhưng chưa có hoặc chưa đạt (kèm cột cần có)."""
        import so_lieu_kem as SLK  # noqa: PLC0415

        return SLK.mo_ta_can(self.out)

    def khuon_kem_thieu(self) -> List[Path]:
        """Khuôn tệp số tổng hợp đi kèm mà máy dựng được nhưng chưa dựng."""
        import so_lieu_kem as SLK  # noqa: PLC0415

        try:
            return list(SLK.khuon_thieu(self.out))
        except ValueError:  # bản khai nguồn sơ đồ luồng hỏng: `thieu_tep_kem` nói rõ lỗi
            return []

    def kiem_truoc_du_lieu(self) -> Tuple[List[str], List[str]]:
        """Điều gì sẽ chặn phân tích sau khi có dữ liệu — đo NGAY từ bây giờ, không để lộ ra khi dữ liệu đã khoá.
        Trả (lỗi agent phải sửa, việc người còn phải làm). Chỉ đọc."""
        import chay_sap_g6 as CS6  # noqa: PLC0415
        import nhap_lieu_excel as NLE  # noqa: PLC0415

        loi: List[str] = []
        nguoi: List[str] = []
        try:
            k = CS6.kiem_dac_ta(self.out, CS6.doc_dac_ta(self.out))
            loi += [f"đặc tả phân tích: {x}" for x in k["loi"][:6]]
            if k["duyet"] != "DA_DUYET":
                nguoi.append("thống kê viên hoặc chủ nhiệm duyệt đặc tả phân tích: "
                             + self.lenh_duyet("chay_sap_g6.py"))
        except Exception as exc:  # noqa: BLE001 — thiếu/hỏng đặc tả là việc phải sửa trước khi có dữ liệu
            loi.append(f"đặc tả phân tích: {str(exc)[:240]}")
        loi_ct, cho = self.cong_thuc_phai_sinh()
        loi += loi_ct
        if cho:
            nguoi.append(f"duyệt {cho} công thức biến phái sinh: " + self.lenh_duyet("bien_phai_sinh.py"))
        try:
            import doi_chieu_bien_de_cuong as DCB  # noqa: PLC0415

            kq_bien = DCB.doi_chieu(self.out, self.study)
            loi += ([f"bộ biến: chưa đối chiếu được với đề cương — {kq_bien.khong_do_duoc}"] if kq_bien.khong_do_duoc
                    else [f"bộ biến lệch đề cương — {x.bien}: {x.chi_tiet}" for x in kq_bien.lech(DCB.PV_NHAP)][:6])
        except Exception as exc:  # noqa: BLE001 — không đối chiếu được thì chưa được coi là đồng bộ
            loi.append(f"bộ biến: không đối chiếu được với đề cương — {str(exc)[:200]}")
        ma, ra = self.chay(["neo_xuyen_cong.py", "kiem", "--study", self.study])
        if ma != 0:
            loi += [f"đồng bộ G3–G4–G6: {x}" for x in _duoi(ra, 8) if CAN_KIEM not in x][:4]
        g1 = (_doc_json(self.out / "G1_checkpoint.json").get("design") or {})
        chuan = [*(g1.get("reporting_extensions") or []),
                 _doc_json(self.out / "G4_checkpoint.json").get("reporting_standard")]
        if any("RECORD" in str(x).upper() for x in chuan):
            m = self.meta()
            nguoi += [f"khai {nghia}: study_meta.json → {khoa}" for khoa, nghia in KHAI_RECORD if not m.get(khoa)]
        luat = self.out / "_luat-dq.csv"
        # luật cần ngày Hội đồng phê duyệt: trước khi khoá G2 chưa có là đúng, không nhắc
        if luat.is_file() and _doc_json(self.out / "G2_checkpoint.json").get("g2_status") == "LOCKED":
            nguoi += sorted({f"luật kiểm dữ liệu chưa chạy được: {r['khong_ho']}" for r in NLE.doc_luat_dq(luat)
                             if r.get("khong_ho")})[:4]
        return loi, nguoi

    def phan_bien_api(self) -> Optional[Dict[str, Any]]:
        """Trạng thái lượt phản biện Claude API của bản nhận xét hiện hành; None khi bản nhận xét do người viết.

        `can_goi_lai`: bản thảo đã đổi sau lượt phản biện, hoặc nguồn gốc không dùng được (thiếu, hỏng, bản nhận xét bị
        sửa tay) — nhận xét cũ không nói về bản thảo hiện tại."""
        import nguon_goc_phan_bien as NG  # noqa: PLC0415

        def _doc(p: Path) -> str:
            try:
                return p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                return ""

        bc = _doc(self.tep("G8_PEER_REVIEW_REPORT_{study}.md"))
        if not NG.la_ban_api(bc):
            return None
        ng = NG.doc_nguon_goc(self.out, self.study) or {}
        th = ng.get("tong_hop") if isinstance(ng.get("tong_hop"), dict) else {}
        tt = ng.get("tham_tra") if isinstance(ng.get("tham_tra"), dict) else {}
        loi = NG.kiem_nguon_goc(bc, _doc(self.tep("G7_A8_MANUSCRIPT_{study}.md")), ng or None)
        chi_tham_tra = bool(tt.get("loi")) and len(loi) == 1
        nang = (ng.get("phat_hien") or {}).get("nghiem_trong") if isinstance(ng.get("phat_hien"), dict) else []
        return {"vong": int(ng.get("vong") or 1), "san_sang": th.get("san_sang_nop") is True,
                "so_nghiem_trong": th.get("so_nghiem_trong"), "so_nho": th.get("so_nho"),
                "can_goi_lai": bool(loi) and not chi_tham_tra, "tham_tra_loi": chi_tham_tra,
                "nghiem_trong": [f"dòng {x.get('dong')}: {x.get('van_de')}" for x in nang or [] if isinstance(x, dict)]}

    def so_he_da_dem(self) -> Dict[str, Any]:
        """Số người theo mã kết quả mà G6 đã đếm từ dữ liệu khoá — để đối chiếu các hộp chưa khai nguồn."""
        ra: Dict[str, Any] = {}
        for p in sorted(self.out.glob("G6_*_analysis_summary.json")):
            so = (_doc_json(p).get("bo_sung") or {}).get("so_theo_ma_ket_qua")
            if isinstance(so, dict):
                ra.update(so)
        return ra

    def sai_nhap_lieu(self) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """(ngưỡng sai số nhập liệu đã khai, số đo nhập kép mới nhất) — đúng hai hàm cổng G5 dùng để chấm."""
        import g5_quality_gate as G5Q  # noqa: PLC0415

        sdv = _doc_json(self.out / G5Q.OPERATIONAL_READINESS_JSON).get("source_data_verification") or {}
        if G5Q.tieu_chi_sai_nhap_lieu(self.out, self.meta(), sdv, False).get("status") == "PASS":
            return {"loi": ""}, None  # đã khai không có bước chép tay (người tham gia tự nhập điện tử)
        return G5Q.nguong_sai_nhap_lieu(self.meta()), G5Q.so_do_sai_nhap_lieu(self.out, sdv)

    def pmid_can_kiem(self) -> List[str]:
        """Mọi PMID đề tài đang dẫn: tệp cổng G9 đòi (`tep_phu_a12` là nguồn duy nhất, đã gồm đề cương nộp Hội đồng)
        + đề cương bản lắp + nguồn các cổng trích + DOI quy về PMID."""
        import danh_muc_trich_dan as DMT  # noqa: PLC0415
        import g0_tong_hop as GT  # noqa: PLC0415
        import run_g10_assemble as G10A  # noqa: PLC0415

        tep = [*G10A.tep_phu_a12(self.study, self.out, "G9"), self.tep("DE_CUONG_THONG_NHAT_{study}.md"),
               self.tep(GT.TEP_DIEM_CHUNG)]  # G10 in nguồn của điểm đồng thuận/khác nhau vào đề cương lắp cuối
        van = [t.read_text(encoding="utf-8") for t in tep if t.is_file()]
        co = {x for v in van for x in G10A._pmids_from_text(v)}
        co |= set(DMT.pmid_cua_van_ban(*van, *DMT.van_ban_nguon_cong(self.out, self.study, self.meta())))
        return sorted(co)

    def ket_qua_trich_dan(self) -> Dict[str, str]:
        """PMID → «sach» · «xau» (đã rút, có quan ngại, không có thật) · «khong_biet», theo hai biên nhận A12.
        Không tra được là KHÔNG BIẾT: không phải sạch, cũng không phải xấu."""
        rut = _doc_json(self.out / BIEN_NHAN_A12[0])
        goc = _doc_json(self.out / BIEN_NHAN_A12[1]).get("metadata") or {}
        kq: Dict[str, str] = {}
        for x in rut.get("pmids_checked") or []:
            t1 = str(((rut.get("results") or {}).get(x) or {}).get("status") or "unknown")
            t2 = str((goc.get(x) or {}).get("status") or "unknown")
            if t1 == "ok" and t2 == "resolved":
                kq[str(x)] = "sach"
            elif t1 in RUT_BAI_XAU or t2 in GOC_XAU:
                kq[str(x)] = "xau"
            else:
                kq[str(x)] = "khong_biet"
        return kq

    def viec_diem_chung(self) -> List[str]:
        """Điều còn thiếu để đề cương nêu được điểm đồng thuận và khác nhau của y văn (rỗng = đủ: chủ nhiệm đã khai,
        hoặc tệp agent soạn đã đạt kiểm)."""
        import g0_tong_hop as GT  # noqa: PLC0415
        import quyet_dinh_da_chot as QD  # noqa: PLC0415

        spec, _ = QD.lop_phu(self.meta(), self.out, self.study)
        lit = spec.get("literature") if isinstance(spec.get("literature"), dict) else {}
        if QD.co_noi_dung(spec.get("literature_consensus") or lit.get("consensus")) and QD.co_noi_dung(
                spec.get("literature_disagreements") or spec.get("conflicting_evidence") or lit.get("disagreements")):
            return []
        return GT.diem_chung(self.out, self.study)[1] or ["y văn: điểm đồng thuận hoặc khác nhau còn trống"]

    def rut_bai_theo_ma(self) -> Tuple[List[str], List[str], List[str]]:
        """(chưa kiểm, đã rút hoặc có quan ngại, đã tra mà chưa kết luận được) của mọi định danh đề tài đang dẫn — gồm
        nguồn chỉ có DOI, thứ mà biên nhận A12 (chỉ nhận PMID) không phủ."""
        import kiem_rut_bai_trich_dan as KRB  # noqa: PLC0415

        tep = KRB.doc_ket_qua(self.out, self.study)
        so, a12 = tep.get("ket_qua") or {}, self.ket_qua_trich_dan()
        try:
            luc = datetime.fromisoformat(str(tep.get("checked_at")))
            gio = (datetime.now().astimezone() - luc).total_seconds() / 3600
        except (TypeError, ValueError):
            gio = None
        thu_lai = gio is None or not 0 <= gio < THU_LAI_RUT_BAI_GIO
        chua: List[str] = []
        xau: List[str] = []
        khong_ro: List[str] = []
        for m in KRB.thu_thap(self.out, self.study):
            ma = f"pmid:{m['pmid']}" if m["pmid"] else f"doi:{m['doi']}"
            tt = str((so.get(ma) or {}).get("status") or "")
            if tt in KRB.DUONG_TINH:
                # luận cứ của một cổng có thể nêu bài đã rút để giải thích vì sao loại — trục trích dẫn của cổng xét
                if not str(m["nguon"]).startswith("luận cứ"):
                    xau.append(ma)
            elif tt in KRB.CO_PHAN_QUYET or a12.get(str(m["pmid"])) == "sach":
                continue
            else:  # «unknown…» = lúc đó không lấy được bản ghi (mất mạng) ⇒ lượt sau tra lại; «unresolved» thì không
                (chua if not tt or (tt.startswith("unknown") and thu_lai) else khong_ro).append(ma)
        return chua, xau, khong_ro

    def cong_chua_ghi_so(self) -> List[str]:
        """Cổng đã ký mà sổ trạng thái chưa có khối. Không đọc được sổ ⇒ ghi «?» để bước máy chạy và nêu đúng lỗi."""
        import clinical_checkpoint as CC  # noqa: PLC0415

        try:
            return CC.cong_da_ky_chua_ghi(self.out, self.study)
        except (CC.CheckpointFormatError, OSError, UnicodeDecodeError):
            return ["?"]

    def vai_ky(self, gate: str) -> List[str]:
        import gate_contract as GC  # noqa: PLC0415

        return list(GC._GATE_REQUIRED_STAKEHOLDERS.get(gate) or ())

    def chan_ky(self, gate: str) -> List[str]:
        """Lý do lệnh ký sẽ TỪ CHỐI lúc này — đúng phép đo ba trục của `approve_gate.py`, không ghi vết. Đo trước khi
        mời ký: người không phải gõ lệnh rồi mới biết còn CAPA hay sổ khoá chưa xong (diễn tập C1a 22/12/2026: khắc
        phục ở khâu G10 của một CAPA còn dở). Không đo được ⇒ cũng là lý do (lệnh ký fail-closed y như vậy)."""
        import nguyen_tac_cong as NTC  # noqa: PLC0415

        try:
            kq = NTC.kiem_ba_truc(self.study, gate, self.out)
        except Exception as exc:  # noqa: BLE001 — không đo được thì lệnh ký cũng từ chối
            return [f"không kiểm được ba trục: {type(exc).__name__}: {str(exc)[:160]}"]
        if kq["cho_ky"]:
            return []
        return [x for t in NTC.TRUC for x in kq["theo_truc"][t]] or [f"trạng thái {kq['trang_thai']}"]

    def a9_lech(self) -> bool:
        """Hồ sơ trước nộp (A9) không ràng buộc đúng bản thảo hay bản nhận xét ĐANG có. Chữ ký G8 băm A9, nên A9 lệch
        thì phải dựng lại trước khi trình — kể cả khi A9 không do chuỗi này dựng (không có biên nhận)."""
        import cong_song as CS  # noqa: PLC0415

        try:
            bam_a9 = CS.trich_bam_a9(self.tep("G8_A9_PRESUBMISSION_{study}.md").read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            return True
        nay = {"ban_thao": CS.bam_van_ban_tep(self.tep("G7_A8_MANUSCRIPT_{study}.md")),
               "bao_cao_phan_bien": CS.bam_van_ban_tep(self.tep("G8_PEER_REVIEW_REPORT_{study}.md"))}
        return any(v and v != bam_a9.get(k) for k, v in nay.items())

    def lenh_ky(self, gate: str) -> List[str]:
        """Lệnh NGƯỜI ký tự chạy (chỉ in ra)."""
        import dung_goi_ky as DGK  # noqa: PLC0415

        if gate in ("G2", "G8"):
            return [dong_lenh(["trinh_ky_cong.py", "--study", self.study, "--gate", gate])]
        vai_ky = self.vai_ky(gate)  # một người là đủ: chủ nhiệm ký được thì chỉ in lệnh của chủ nhiệm
        return [dong_lenh(["approve_gate.py", "--study", self.study, "--gate", gate, "--artifact",
                           f"exports/{self.study}/{DGK._artifact_ky(gate, self.study)}", "--reviewer-role", vai,
                           "--reviewer-ref", "<MÃ_THAM_CHIẾU>"]) for vai in (["PI"] if "PI" in vai_ky else vai_ky)]


# ───────────────────────────────────────────────────────────────────────────── kế hoạch: bước kế tiếp
def _hang(chuoi: Dict[str, Any], gate: str) -> Dict[str, Any]:
    return next((r for r in chuoi.get("cong") or [] if r.get("gate") == gate), {})


def _da_khoa(chuoi: Dict[str, Any], gate: str) -> bool:
    return _hang(chuoi, gate).get("da_khoa") is True


def _chua_chay(chuoi: Dict[str, Any], gate: str) -> bool:
    return _hang(chuoi, gate).get("muc") == "CHUA_CHAY"


def viec_cua_cong(ctx: NguCanh, chuoi: Dict[str, Any], gate: str) -> Buoc:
    """Tài liệu của cổng đã có mà cổng chưa khoá: việc kế tiếp là của agent hay của người (theo bảng trách nhiệm)."""
    r = _hang(chuoi, gate)
    ht = r.get("hoan_thien") or {}
    ket = ht.get("ket_luan")
    ghi_chu = [str(r["ghi_chu"])] if r.get("ghi_chu") else []
    if r.get("khong_do") or not r:
        return Buoc(f"{gate}.do", gate, LOI, f"không đo được trạng thái {gate} — đo lại trước khi làm tiếp",
                    chi_tiet=ghi_chu + [str(r.get("ly_do_cham") or "")])
    if r.get("mo_boi_capa") or r.get("phai_mo_lai_capa") or r.get("tu_choi_khoa"):
        return Buoc(f"{gate}.capa", gate, AGENT, f"{gate} đang mở có kiểm soát — agent {AGENT_CONG[gate]} hoàn thiện "
                    "theo CAPA rồi khoá phiên bản mới", chi_tiet=ghi_chu)
    if r.get("vi_tri") == "CHO_KY" or ket in ("AGENT_XONG_CHO_NGUOI", "DAT_CHUAN"):
        thieu = [f"{m.get('id')}: {m.get('label')}" for m in ht.get("muc_du_kien") or []
                 if "(chỉ dấu)" not in str(m.get("label") or "")]  # mục chỉ dấu không chặn khoá cổng
        if thieu:
            return Buoc(f"{gate}.du_kien", gate, NGUOI, f"cung cấp {len(thieu)} dữ kiện thật cho {gate} rồi chạy lại",
                        chi_tiet=thieu)
        if ctx.vai_ky(gate) and r.get("vi_tri") != "CHO_KY":
            # còn mục chỉ người xác nhận được (vd tạp chí đích, lời khai tác giả): lệnh ký lúc này sẽ bị từ chối
            return Buoc(f"{gate}.xac_nhan", gate, NGUOI, f"cho biết và xác nhận các mục còn mở của {gate}, sau đó mới "
                        "ký được; agent ghi hộ đúng lời bác sĩ", chi_tiet=[
                            f"mục còn mở: {', '.join(ht.get('muc_ky_nguoi') or []) or 'xem gói xác thực'}",
                            dong_lenh(["goi_xac_thuc.py", "--study", ctx.study, "--gate", gate])])
        chan = ctx.chan_ky(gate) if ctx.vai_ky(gate) else []
        if chan:
            return Buoc(f"{gate}.ba_truc", gate, AGENT, f"{gate} chưa trình ký được, lệnh ký sẽ từ chối — agent "
                        f"{AGENT_CONG[gate]} xử từng lý do tại nguồn rồi chạy lại (CAPA: làm xong khắc phục còn dở ở "
                        "khâu này và ghi căn cứ bằng tools/capa.py cap-nhat)", chi_tiet=[*chan[:12], dong_lenh([
                            "nguyen_tac_cong.py", "ba-truc", "--study", ctx.study, "--cong", gate])])
        if ctx.vai_ky(gate):
            nguoi = "chủ nhiệm" if "PI" in ctx.vai_ky(gate) else "người phản biện độc lập"
            viec = {"G2": "nộp hồ sơ cho Hội đồng Đạo đức; có quyết định chấp thuận thì nhập và xác nhận bằng lệnh dưới"
                    }.get(gate, f"đọc và xác nhận {gate} ({nguoi})")
            muc = ht.get("muc_ky_nguoi") or []
            return Buoc(f"{gate}.ky", gate, NGUOI, viec,
                        chi_tiet=([f"mục cần xác nhận: {', '.join(muc)}"] if muc else []) + ctx.lenh_ky(gate))
        return Buoc(f"{gate}.xac_nhan", gate, NGUOI, f"đọc và xác nhận nội dung {gate}",
                    chi_tiet=[f"mục cần xác nhận: {', '.join(ht.get('muc_ky') or []) or 'xem gói xác thực'}",
                              dong_lenh(["goi_xac_thuc.py", "--study", ctx.study, "--gate", gate])])
    return Buoc(f"{gate}.noi_dung", gate, AGENT, f"{gate} chưa đạt chuẩn — agent {AGENT_CONG[gate]} hoàn thiện tại "
                "nguồn của tiêu chí hỏng rồi chạy lại", chi_tiet=[
                *(ht.get("viec_he_lam_tiep") or ghi_chu),
                *[f"{m['id']} (nguồn ở {', '.join(m['cong'])}): {m['viec']}" for m in ht.get("muc_cho_cong") or []],
                ][:12])


def _sinh_cong(ctx: NguCanh, gate: str, dau_vao: Sequence[Path] = (), dau_ra: Sequence[Path] = ()) -> Buoc:
    lenh = ctx.lenh_cong(gate)
    if lenh is None:
        return Buoc(f"{gate}.lenh", gate, LOI, f"không dựng được lệnh sinh {gate}")
    tap_chi = ctx.tham_so("G7", "target_journal")
    if gate in ("G8", "G9") and tap_chi and "--target-journal" not in lenh:
        lenh = [*lenh, "--target-journal", str(tap_chi)]  # tạp chí đã khai ở G7 đi tiếp sang G8, G9
    return Buoc(f"{gate}.sinh", gate, MAY, f"sinh tài liệu {gate}", lenh, dau_vao=list(dau_vao),
                dau_ra=[ctx.out / f"{gate}_checkpoint.json", *dau_ra], khai=ctx.dau_khai(gate))


def _can_sinh(ctx: NguCanh, chuoi: Dict[str, Any], gate: str, dau_vao: Sequence[Path]) -> bool:
    """Tài liệu cổng (G6–G10) cần dựng hay dựng lại: chưa có; đầu vào/lời khai đổi từ lượt máy dựng; hoặc là khung dựng
    sớm trước khi khoá dữ liệu. Đã có mà không rõ gốc và dựng sau khi khoá ⇒ giữ nguyên."""
    if _chua_chay(chuoi, gate):
        return True
    cu = ctx.so.cu(f"{gate}.sinh", dau_vao, ctx.dau_khai(gate))
    return ctx.sinh_truoc_khoa(gate) if cu is None else cu


def buoc_giay(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G0–G4: `run_pipeline.py` dựng đủ tài liệu (nó đã tự đồng bộ cỡ mẫu và giữ cổng đã ký), rồi tới việc của cổng mở
    đầu tiên. Đề tài đã có đủ tài liệu G0–G4 từ trước thì KHÔNG dựng lại gì."""
    mo = [g for g in CONG_GIAY if not _da_khoa(chuoi, g)]
    if not mo:
        return None
    khai = ctx.dau_khai(*CONG_GIAY)
    cu = ctx.so.cu("GIAY.sinh", [], khai)
    # Còn cổng chưa dựng ⇒ mỗi lượt gọi thử lại MỘT lần: nguồn agent vừa soạn hoặc mạng vừa có lại đều cần dựng tiếp.
    if (any(_chua_chay(chuoi, g) for g in mo) and not ctx.da_dung_giay) or cu is True:
        if _chua_chay(chuoi, "G0") and not (ctx.topic or ctx.meta().get("title")):
            return Buoc("G0.chu_de", "G0", NGUOI, "nêu chủ đề nghiên cứu rồi chạy lại", chi_tiet=[dong_lenh(
                ["chay_xuyen_suot.py", "chay", "--study", ctx.study, "--topic", "<CHỦ ĐỀ>"])])
        return _buoc_sinh_giay(ctx, khai)
    g = mo[0]
    if _chua_chay(chuoi, g) or ctx.bi_chan(g):
        dx = buoc_de_xuat(ctx, g) if g in ("G0", "G1") else None
        if dx:
            return dx
        return Buoc(f"{g}.dau_vao", g, NGUOI, f"{g} thiếu dữ kiện đầu vào — bổ sung rồi chạy lại",
                    chi_tiet=[ctx.bi_chan(g) or "xem báo cáo của run_pipeline.py"])
    if g == "G3":  # G3 chỉ nhận nguồn tham số đã kiểm có thật và chưa rút (G3-AUTO-05) — việc của máy, làm trước
        rut = _kiem_nguon_g3(ctx)
        if rut:
            return rut
    b = viec_cua_cong(ctx, chuoi, g)
    cho = [f"{x} ({_hang(chuoi, x).get('muc')})" for x in mo[1:] if _hang(chuoi, x).get("muc") not in ("READY", "PASS")]
    if b.loai == NGUOI and cho:
        b.chi_tiet.append(f"trong lúc chờ, agent hoàn thiện được: {', '.join(cho)}")
    elif b.loai == NGUOI and b.ma in ("G2.ky", "G4.ky"):
        # mọi cổng giấy đã xong phần máy ⇒ người chỉ được mời ký khi tài liệu còn tươi và gói ký đã dựng đúng nội dung
        # hiện tại
        tuoi = buoc_tuoi(ctx, chuoi, sinh_lai=[x for x in CONG_GIAY if x in mo])
        if tuoi:
            return tuoi
        rut = _rut_bai_theo_ma(ctx, g)  # nguồn chỉ có DOI: Hội đồng không được nhận đề cương dẫn bài đã rút
        if rut:
            return rut
        goi = goi_ky(ctx)
        if goi.loai == MAY:
            return goi
        loi, nguoi = ctx.kiem_truoc_du_lieu()
        docx = goi.dau_ra[0].with_suffix(".docx")
        b.chi_tiet = [f"gói ký đã dựng: {docx if docx.is_file() else goi.dau_ra[0]}", *b.chi_tiet,
                      *[f"agent phan-tich-thong-ke sửa trước khi có dữ liệu — {x}" for x in loi],
                      *[f"làm được luôn, không chờ dữ liệu — {x}" for x in nguoi]]
        if ctx.viec_diem_chung():
            b.chi_tiet.append("trong lúc chờ, agent tong-quan-y-van soạn được: điểm đồng thuận và khác nhau của y văn "
                              "(chuỗi sẽ đòi trước khi viết bản thảo)")
        _nhac_rut_bai(ctx, b)
    return b


def _buoc_sinh_giay(ctx: NguCanh, khai: Dict[str, str]) -> Buoc:
    return Buoc("GIAY.sinh", "G0–G4", MAY, "dựng và đồng bộ câu hỏi, đề cương, hồ sơ đạo đức, cỡ mẫu, SAP",
                ["run_pipeline.py", "--study", ctx.study] + (["--topic", ctx.topic] if ctx.topic else []), khai=khai)


def buoc_tuoi(ctx: NguCanh, chuoi: Dict[str, Any], sinh_lai: Sequence[str] = ()) -> Optional[Buoc]:
    """Cổng G0–G4 sinh TRƯỚC thượng nguồn của nó: cổng chưa ký (`sinh_lai`) ⇒ dựng lại; cổng đang khoá ⇒ đo lại chuẩn
    khoá. Làm TRƯỚC khi mời ký — để tới G10 mới lộ thì gói phát hành bị chặn khi mọi chữ ký đã có (diễn tập trọn chuỗi
    BTM 22/12/2026). None khi mọi cổng còn tươi."""
    cu = {g: ly for g, ly in ctx.cong_cu_ky().items() if g in CONG_GIAY}
    khoa = [g for g in CONG_GIAY if g in cu and ctx.dang_khoa_so(g)]
    if any(g in sinh_lai and g not in khoa for g in cu) and not ctx.da_dung_giay:
        return _buoc_sinh_giay(ctx, ctx.dau_khai(*CONG_GIAY))
    for g in khoa:
        if g not in ctx.da_do_khoa:
            return Buoc(f"{g}.do_lai_khoa", g, MAY, f"đo lại chuẩn khoá {g} trên thượng nguồn mới (không mở khoá)",
                        ["so_khoa.py", "ghi-can-cu", "--study", ctx.study, "--cong", g, "--ghi", "--vai", "he_thong",
                         "--ma", "so_khoa"])
    con = [g for g in CONG_GIAY if g in cu and (g in khoa or g in sinh_lai)]
    if not con:
        return None  # cổng đã ký mà cũ: chỉ người quyết sửa đổi đề cương — bảng trách nhiệm G10 nêu
    return Buoc(f"{con[0]}.do_tuoi", con[0], AGENT, f"{', '.join(con)} còn cũ so với cổng phía trước — agent "
                f"{AGENT_CONG[con[0]]} sửa tại nguồn (cổng đang khoá: mở phiên bản mới qua CAPA) rồi chạy lại",
                chi_tiet=[x for g in con for x in (cu[g], *ctx.da_do_khoa.get(g, []),
                                                   *(ctx.canh_bao_khoa(g) if g in khoa else []))])


def buoc_de_xuat(ctx: NguCanh, g: str) -> Optional[Buoc]:
    """G0–G1 chưa có nội dung: agent soạn ĐỦ ở tệp đề xuất → máy chấm thử, in phiếu → bác sĩ đọc và chốt MỘT lần.
    None khi nền bằng chứng G0 chưa dựng được (vd PubMed không tra được): đề xuất trên nền rỗng là đoán."""
    import de_xuat_g0_g1 as DX  # noqa: PLC0415
    import gate_contract as GC  # noqa: PLC0415

    cp = _doc_json(ctx.out / "G0_checkpoint.json")
    chan = cp.get("needs_input") or {}
    if not cp or (GC.blocked_detail(cp) and chan.get("reason_code") != GC.REASON_MISSING_PICO):
        return None
    s, tep, phieu = ctx.study, ctx.tep(DX.TEP), ctx.tep(DX.PHIEU)
    if not tep.is_file():
        return Buoc("G0.de_xuat", g, AGENT, "agent dieu-phoi-g0 và dieu-phoi-g1 soạn đủ đề xuất câu hỏi, tính khả thi, "
                    "thiết kế và đề cương lõi từ nền bằng chứng đã tra; không ghi vào gate_params", chi_tiet=[
                        "tổng hợp bằng chứng và khoảng trống trước (khuôn ở đầu tools/g0_tong_hop.py): "
                        f"{DX.GT.TEP_TONG_HOP.format(study=s)}, {DX.GT.TEP_KHOANG_TRONG.format(study=s)}; cùng lúc "
                        f"soạn điểm đồng thuận và khác nhau của y văn: {DX.GT.TEP_DIEM_CHUNG.format(study=s)}",
                        "khuôn tệp đề xuất: " + dong_lenh(["de_xuat_g0_g1.py", "mau", "--study", s]), f"ghi vào: {tep}",
                        "tự kiểm trước khi chạy lại: " + dong_lenh(["de_xuat_g0_g1.py", "kiem", "--study", s])])
    if not phieu.is_file() or f"`{DX.dau_de_xuat(ctx.out, s)}`" not in phieu.read_text(encoding="utf-8"):
        return Buoc("G0.phieu", g, MAY, "chấm thử đề xuất G0–G1 và in phiếu chốt",
                    ["de_xuat_g0_g1.py", "phieu", "--study", s],
                    dau_vao=[p for p in DX.tep_nen(ctx.out, s) if p.is_file()], dau_ra=[phieu])
    docx = phieu.with_suffix(".docx")
    return Buoc("G0.chot", g, NGUOI, "đọc phiếu rồi chốt câu hỏi, thiết kế và đề cương lõi (một lệnh cho cả G0 và G1)",
                chi_tiet=[f"phiếu: {docx if docx.is_file() else phieu}", f"tự chạy ở Terminal: {DX.lenh_chot(s)}"])


def goi_ky(ctx: NguCanh) -> Buoc:
    """Gói ký G0–G4: MAY khi cần dựng (chưa có, hoặc tài liệu/lời khai đổi sau lượt dựng), XONG khi còn tươi."""
    vao = sorted(p for p in ctx.out.glob("G[0-4]_*.md") if p.is_file()) + [
        p for p in (ctx.tep("DE_CUONG_NOP_HOI_DONG_{study}.md"), ctx.out / "study_meta.json") if p.is_file()]
    ra = [ctx.out / "goi_ky" / f"GOI_KY_{ctx.study}.md"]
    can = not ra[0].is_file() or ctx.so.cu("GIAY.goi_ky", vao) is not False
    return Buoc("GIAY.goi_ky", "G2–G4", MAY if can else XONG, "dựng gói ký: hồ sơ Hội đồng, đề cương nộp, SAP, lệnh ký "
                "đúng thứ tự", ["dung_goi_ky.py", "--study", ctx.study, "--ghi"], dau_vao=vao, dau_ra=ra)


def _goi_ky_hong(ctx: NguCanh, b: Buoc, ma: int, ra: str) -> Buoc:
    """Gói ký chưa dựng được: khâu chưa đạt chuẩn là việc của agent; không đo được là lỗi phải gỡ, không phải «đạt»."""
    khau = (_doc_json(ctx.out / "goi_ky" / f"DUNG_GOI_KY_{ctx.study}.json").get("khau") or [{}])[-1]
    chi = [f"{khau.get('ten')}: {khau.get('tom_tat')}", *[str(x) for x in khau.get("chi_tiet") or []][:8]] \
        if khau else _duoi(ra, 8)
    if ma == 1 and khau:
        return Buoc(b.ma, b.cong, AGENT, "gói ký chưa dựng được vì một khâu chưa đạt chuẩn — agent "
                    "dieu-phoi-nghien-cuu sửa tại nguồn của khâu đó rồi chạy lại", chi_tiet=chi)
    return Buoc(b.ma, b.cong, LOI, "gói ký: có khâu không đo được (biểu mẫu Word trong OneDrive chưa tải về máy thì mở "
                "thư mục biểu mẫu một lần rồi chạy lại)", b.lenh, chi)


def buoc_g5(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G5: bộ công cụ → mẫu nhập → so nhập kép → tiếp nhận → làm sạch → (người) khoá → (người) xác nhận."""
    if _da_khoa(chuoi, "G5"):
        return None
    s, td = ctx.study, ctx.tep("G5_REDCap_dictionary_{study}.csv")
    g4 = [ctx.out / "G4_checkpoint.json"]
    if (_chua_chay(chuoi, "G5") or not td.is_file() or ctx.bi_chan("G5")) and ctx.so.cu("G5.sinh", g4) is not False:
        return _sinh_cong(ctx, "G5", g4, [td])
    if not td.is_file():
        return Buoc("G5.dau_vao", "G5", NGUOI, "chưa dựng được từ điển biến", chi_tiet=[ctx.bi_chan("G5") or ""])
    khoa, ly = ctx.du_lieu_khoa()
    if khoa:
        if ctx.du_lieu:
            return Buoc("G5.da_khoa", "G5", NGUOI, "dữ liệu đã khoá: công cụ này không thay dữ liệu đã khoá",
                        chi_tiet=["bỏ --du-lieu để đi tiếp; muốn sửa dữ liệu đã khoá phải mở phiên bản mới qua CAPA"])
        return viec_cua_cong(ctx, chuoi, "G5")
    if "KHÔNG khớp" in ly:
        return Buoc("G5.lech_bam", "G5", LOI, "dữ liệu đã đổi sau khi khoá — dừng mọi phân tích", chi_tiet=[ly])

    tiep = ctx.meta().get("real_data_intake") or {}
    nguong, do = ctx.sai_nhap_lieu()
    nhac: List[str] = []
    if not tiep.get("raw_readonly_path"):
        # đặc tả phải khớp SAP TRƯỚC khi ai thấy dữ liệu: sửa sau khi khoá vừa muộn vừa mất tính định trước
        loi, nguoi = ctx.kiem_truoc_du_lieu()
        if loi:
            return Buoc("G5.dac_ta", "G5", AGENT, "phân tích chưa sẵn sàng cho dữ liệu — agent phan-tich-thong-ke sửa "
                        "đặc tả cho khớp SAP đã khoá trước khi nhận dữ liệu", chi_tiet=loi[:10])
        nhac = [f"làm được luôn, không chờ dữ liệu — {x}" for x in nguoi]
    if do is None and nguong.get("loi") and (ctx.du_lieu or not tiep.get("raw_readonly_path")):
        # khai sau khi đã thấy số đo thì cổng G5 chặn (không phải ngưỡng định trước) ⇒ phải hỏi TRƯỚC tệp dữ liệu đầu
        return Buoc("G5.nguong", "G5", NGUOI, "cho biết tỷ lệ ô nhập sai tối đa chấp nhận được, trước khi đưa dữ liệu",
                    chi_tiet=[str(nguong["loi"]), "phải khai trước lần so nhập kép đầu tiên; tối đa 5% (0.05)",
                              "agent quan-ly-du-lieu ghi hộ con số bác sĩ chọn vào study_meta.json → "
                              "gate_params.G5.nguong_sai_nhap_lieu {ty_le_toi_da, khai_luc, can_cu}",
                              "nếu người tham gia tự nhập điện tử, không có bước chép tay: ghi lý do vào "
                              "G5_OPERATIONAL_READINESS.json → source_data_verification.not_applicable_reason",
                              *nhac])
    if ctx.du_lieu:
        vao = [ctx.du_lieu] + ([ctx.du_lieu_2] if ctx.du_lieu_2 else [])
        thieu = [str(p) for p in vao if not Path(p).is_file()]
        if thieu:
            return Buoc("G5.tep", "G5", NGUOI, "không thấy tệp dữ liệu", chi_tiet=thieu)
        dat = bool(do and do.get("ty_le") is not None and nguong.get("ty_le") is not None
                   and do["ty_le"] <= nguong["ty_le"])
        if ctx.du_lieu_2 and dat and ctx.so.cu("G5.so_sanh", vao) is not False:
            return Buoc("G5.da_do", "G5", NGUOI, "sai số nhập kép đã đo và trong ngưỡng: chạy lại chỉ với --du-lieu là "
                        "bản đã sửa theo phiếu gốc", chi_tiet=[
                            f"số đo giữ lại: {do['so_sai']}/{do['so_o']} ô" if do else "",
                            "không so lại hai bản đã sửa: trùng khớp hiển nhiên sẽ che mất sai số thật"])
        if ctx.du_lieu_2 and ctx.so.cu("G5.so_sanh", vao) is not False:
            return Buoc("G5.so_sanh", "G5", MAY, "so hai lần nhập từng ô",
                        ["nhap_lieu_excel.py", "so-sanh", "--study", s, "--excel1", str(vao[0]), "--excel2",
                         str(vao[1])], dau_vao=vao)
        if ctx.so.cu("G5.nhan", [ctx.du_lieu]) is not False:
            bang = ctx.du_lieu.suffix.lower() != ".csv"
            lenh = (["nhap_lieu_excel.py", "nhap", "--study", s, "--excel", str(ctx.du_lieu), "--tiep-nhan"] if bang
                    else ["import_real_dataset.py", "--study", s, "--data", str(ctx.du_lieu), "--dictionary", str(td)])
            return Buoc("G5.nhan", "G5", MAY, "kiểm và tiếp nhận dữ liệu", lenh, dau_vao=[ctx.du_lieu],
                        dau_ra=[ctx.out / "DATA_INTAKE_manifest.json"])
        tiep = ctx.meta().get("real_data_intake") or {}
    for p in ctx.tep_kem:
        if not Path(p).is_file():
            return Buoc("G5.tep", "G5", NGUOI, "không thấy tệp dữ liệu", chi_tiet=[str(p)])
        ma = f"G5.nhan_kem:{Path(p).name}"
        if ctx.so.cu(ma, [p]) is not False:
            return Buoc(ma, "G5", MAY, "kiểm và nhận tệp số liệu đi kèm",
                        ["so_lieu_kem.py", "nhan", "--study", s, "--tep", str(p)], dau_vao=[p])
    tho = Path(str(tiep.get("raw_readonly_path") or ""))
    tho = tho if tho.is_absolute() else ctx.out / tho
    if not tiep.get("raw_readonly_path") or not tho.is_file():
        mau = ctx.out / "nhap_lieu" / f"MAU_NHAP_LIEU_{s}.xlsx"
        dung_duoc = mau.is_file() and ctx.mau_khop(mau) is True
        # lượt trước hỏng với đúng từ điển này thì không thử lại mãi; lượt trước xong mà tệp mất/cũ thì dựng lại
        if not dung_duoc and not (ctx.so.cu("G5.mau", [td]) is False and ctx.so.d["G5.mau"].get("ma_thoat")):
            return Buoc("G5.mau", "G5", MAY, "dựng mẫu Excel nhập liệu từ từ điển biến hiện tại",
                        ["nhap_lieu_excel.py", "mau", "--study", s, "--so-dong", str(ctx.so_dong_mau()),
                         "--thay-mau-cu"], dau_vao=[td], dau_ra=[mau])
        khuon = _dung_khuon_kem(ctx)
        if khuon:
            return khuon
        sav = mau.with_suffix(".sav")
        if sav.is_file() and ctx.mau_khop(sav) is not True:
            dung_lai = ["nhap_lieu_excel.py", "mau", "--study", s, "--dang", "sav", "--thay-mau-cu"]
            nhac.append("mẫu SPSS (.sav) sinh từ từ điển cũ, đừng gõ vào; muốn nhập trong SPSS thì dựng lại: "
                        + dong_lenh(dung_lai))
        return Buoc("G5.du_lieu", "G5", NGUOI, "đưa dữ liệu thật đã khử định danh vào hệ thống",
                    chi_tiet=[f"mẫu nhập liệu: {mau}" if dung_duoc else
                              "chưa dựng được mẫu Excel khớp từ điển hiện tại — dùng tệp CSV",
                              "một tệp (Excel, SPSS hoặc CSV): " + dong_lenh(
                                  ["chay_xuyen_suot.py", "chay", "--study", s, "--du-lieu", "<TỆP>"]),
                              "nhập kép: thêm --du-lieu-lan-2 '<TỆP LẦN 2>' để so từng ô trước khi nhận",
                              *(f"cần thêm tệp (điền khuôn có sẵn trong {ctx.out}, hoặc đưa tệp bằng --tep-kem "
                                f"'<TỆP>'), trước khi khoá: {x}"
                                for x in ctx.thieu_tep_kem()), *nhac])

    bc = _doc_json(ctx.out / "DATA_CLEANING_report.json")
    if not bc or bc.get("source_sha256") != bam(tho) or bc.get("dictionary_sha256") != bam(td) or (
            ctx.giai_truy_van and ctx.so.cu("G5.lam_sach", [tho, td, ctx.giai_truy_van]) is not False):
        vao = [tho, td] + ([ctx.giai_truy_van] if ctx.giai_truy_van else [])
        return Buoc("G5.lam_sach", "G5", MAY, "làm sạch dữ liệu theo từ điển",
                    ["clean_research_dataset.py", "--study", s, "--data", str(tho), "--dictionary", str(td)]
                    + (["--query-resolutions", str(ctx.giai_truy_van)] if ctx.giai_truy_van else []),
                    dau_vao=vao, dau_ra=[ctx.out / "DATA_CLEANING_report.json"])
    if not bc.get("ready_for_lock"):
        return Buoc("G5.truy_van", "G5", NGUOI,
                    f"giải quyết {bc.get('open_query_count', '?')} truy vấn dữ liệu bằng cách đối chiếu phiếu gốc",
                    chi_tiet=[f"danh sách: {ctx.out / str(bc.get('query_log') or '')}",
                              f"trạng thái làm sạch: {bc.get('status')}",
                              "sửa ở tệp nguồn rồi đưa lại bằng --du-lieu, hoặc ghi quyết định từng truy vấn vào tệp "
                              "và thêm --giai-truy-van '<TỆP>'"])
    khuon = _dung_khuon_kem(ctx)
    if khuon:
        return khuon
    kem = ctx.thieu_tep_kem()
    if kem:
        return Buoc("G5.tep_kem", "G5", NGUOI, f"điền khuôn có sẵn trong {ctx.out} hoặc đưa thêm tệp số liệu mà kế "
                    "hoạch phân tích cần — phải khoá cùng dữ liệu, đưa vào sau khi khoá thì không được dùng",
                    chi_tiet=[*kem, dong_lenh(
                        ["chay_xuyen_suot.py", "chay", "--study", s, "--tep-kem", "<TỆP>"])])
    thieu = ctx.con_thieu_truoc_khoa()
    if thieu:
        return Buoc("G5.van_hanh", "G5", NGUOI, "bổ sung dữ kiện vận hành thật (sao lưu, quyền truy cập, nhật ký…) để "
                    "khoá được dữ liệu; agent quan-ly-du-lieu ghi hộ theo lời bác sĩ",
                    chi_tiet=[f"tệp: {ctx.out / 'G5_OPERATIONAL_READINESS.json'}"] + thieu[:14])
    lenh = ["lock_analysis_dataset.py", "--study", s, "--clean-data",
            str(ctx.out / str(bc.get("clean_dataset_path") or "")), "--dictionary", str(td), "--cleaning-report",
            str(ctx.out / "DATA_CLEANING_report.json"), "--operational-readiness",
            str(ctx.out / "G5_OPERATIONAL_READINESS.json"), "--lock-date", f"{datetime.now():%Y-%m-%d}",
            "--reviewer-role", "PI", "--reviewer-ref", "<MÃ_THAM_CHIẾU>", "--sap-version", "<PHIÊN_BẢN_SAP>"]
    if bc.get("query_log"):
        lenh += ["--query-log", str(ctx.out / str(bc["query_log"]))]
    return Buoc("G5.khoa", "G5", NGUOI, "kiểm từng điều dưới đây rồi khoá dữ liệu (điều nào đã kiểm thì thêm cờ đó)",
                chi_tiet=[dong_lenh(lenh)] + [f"{co}: {nghia}" for co, nghia in XAC_NHAN_KHOA])


def _dung_khuon_kem(ctx: NguCanh) -> Optional[Buoc]:
    """Khuôn tệp số tổng hợp đi kèm còn thiếu: máy dựng sẵn tiêu đề cột và tên chỉ số, người chỉ điền số."""
    khuon = ctx.khuon_kem_thieu()
    return Buoc("G5.mau_kem", "G5", MAY, "dựng khuôn các tệp số tổng hợp đi kèm để người điền",
                ["so_lieu_kem.py", "mau", "--study", ctx.study], dau_ra=khuon) if khuon else None


def buoc_g6(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G6: sinh script → kiểm đặc tả SAP → chạy trọn SAP + kiểm chéo → sơ đồ luồng → tái chạy → (người) xác nhận."""
    s = ctx.study
    khoa, ly = ctx.du_lieu_khoa()
    if not khoa:
        return Buoc("G6.du_lieu", "G6", LOI, "không có bộ dữ liệu khoá hợp lệ để phân tích", chi_tiet=[ly])
    if _da_khoa(chuoi, "G6"):
        return None
    vao = [ctx.out / "DATA_LOCK_manifest.json"]
    if ctx.so.cu("G6.sinh", vao) is not False and _can_sinh(ctx, chuoi, "G6", vao):
        return _sinh_cong(ctx, "G6", vao)
    ma, ra = ctx.chay(["chay_sap_g6.py", "kiem", "--study", s, "--json"])
    try:
        kiem = json.loads(ra[ra.index("{"):ra.rindex("}") + 1])
    except ValueError:
        return Buoc("G6.dac_ta", "G6", AGENT, "chưa có đặc tả phân tích máy đọc được — agent phan-tich-thong-ke lập "
                    "G6_DAC_TA_SAP.json đúng theo SAP đã khoá", chi_tiet=_duoi(ra, 4))
    loi_ct, cho = ctx.cong_thuc_phai_sinh()
    if kiem.get("loi") or loi_ct:
        return Buoc("G6.dac_ta", "G6", AGENT, "đặc tả phân tích chưa khớp SAP đã khoá — agent phan-tich-thong-ke sửa "
                    "đặc tả, không sửa SAP", chi_tiet=[str(x) for x in [*(kiem.get("loi") or []), *loi_ct]][:8])
    # chưa duyệt không nằm trong `loi` của công cụ kiểm: nó chỉ là cảnh báo, mã thoát vẫn 0
    dau = ([f"{cho} công thức biến phái sinh: " + ctx.lenh_duyet("bien_phai_sinh.py")] if cho else [])
    if kiem.get("duyet") != "DA_DUYET":
        dau.append(f"đặc tả {len(kiem.get('phan_tich') or [])} phân tích, dấu {kiem.get('dau')}: "
                   + ctx.lenh_duyet("chay_sap_g6.py"))
    if dau:
        return Buoc("G6.duyet_dac_ta", "G6", NGUOI, "thống kê viên hoặc chủ nhiệm đọc và duyệt đặc tả phân tích",
                    chi_tiet=dau)
    kq_p, dt_p = ctx.out / "G6_SAP_ket_qua.json", ctx.out / "G6_DAC_TA_SAP.json"
    luong = ctx.tep("SO_DO_LUONG_{study}.csv")
    kq = _doc_json(kq_p)
    dung_du_lieu = (kq.get("du_lieu_khoa") or {}).get("sha256") == bam(khoa)
    dung_dac_ta = (kq.get("dac_ta") or {}).get("dau") == kiem.get("dau")
    # sơ đồ luồng được bước chạy tự tạo mẫu nên không thể là đầu vào bắt buộc của lượt đầu
    vao = [khoa, dt_p] + ([luong] if luong.is_file() else [])
    if not (dung_du_lieu and dung_dac_ta):
        return Buoc("G6.chay", "G6", MAY, "chạy trọn SAP trên dữ liệu đã khoá, kiểm chéo SPSS/R nếu máy có",
                    ["chay_sap_g6.py", "chay", "--study", s, "--kiem-cheo"], dau_vao=vao, dau_ra=[kq_p])
    dem = kq.get("dem") or {}
    if dem.get("LOI") or dem.get("THIEU_BANG_CHUNG") or dem.get("CHUA_TU_DONG"):
        return Buoc("G6.phan_tich_loi", "G6", AGENT, "còn phân tích lỗi hoặc chưa tự động — agent phan-tich-thong-ke "
                    "xử lý từng mục, không bỏ mục nào của SAP",
                    chi_tiet=[f"{x.get('id')}: {x.get('trang_thai')} {str(x.get('ly_do') or '')[:160]}"
                              for x in kq.get("phan_tich") or []
                              if x.get("trang_thai") not in ("DA_CHAY", "DA_KIEM", "KHONG_CHAY_THEO_SAP")])
    hinh = ctx.out / "G6_bieu_do.json"
    if luong.is_file() and ctx.so.cu("G6.luong", [luong]) is True:
        # chỉ số người ở sơ đồ luồng đổi: vẽ lại và đối chiếu với kết quả đã có, không chạy lại cả SAP
        return Buoc("G6.ve_luong", "G6", MAY, "vẽ sơ đồ luồng, đối chiếu số người với kết quả phân tích",
                    ["hinh_g6.py", "--study", s], dau_vao=[luong, kq_p], dau_ra=[hinh])
    thieu = [x for x in _doc_json(hinh).get("hinh") or [] if x.get("trang_thai") == "CHUA_DU_SO"]
    if thieu:
        dem_he = ctx.so_he_da_dem()
        return Buoc("G6.so_do", "G6", NGUOI, "điền số người thật ở từng bước tuyển chọn vào sơ đồ luồng",
                    chi_tiet=[f"tệp: {luong}"] + [str(x.get("ly_do")) for x in thieu]
                    + (["hệ đếm được từ dữ liệu khoá, để đối chiếu với sổ sàng lọc: "
                        + ", ".join(f"{k} = {v}" for k, v in dem_he.items())] if dem_he else []))
    lech = [x for x in _doc_json(hinh).get("hinh") or [] if x.get("loai") == "so-do-luong"
            and x.get("trang_thai") == "LOI"]
    if lech:
        return Buoc("G6.so_do_lech", "G6", NGUOI, "số người trong sơ đồ luồng mâu thuẫn — đối chiếu sổ gốc rồi sửa, "
                    "không sửa số cho khớp", chi_tiet=[f"tệp: {luong}"] + [str(x.get("ly_do")) for x in lech])
    ma, ra = ctx.chay(["tai_chay_g6.py", "kiem", "--study", s])
    if ma != 0:
        return Buoc("G6.tai_chay", "G6", MAY, "tái chạy phân tích trên bản sao để chứng minh cho cùng kết quả",
                    ["tai_chay_g6.py", "chay", "--study", s], dau_vao=[khoa, kq_p],
                    dau_ra=[ctx.out / "G6_tai_chay_tat_dinh.json"])
    # bản diễn giải (G6.5) là sản phẩm cổng G6 đòi: phải có trước khi trình xác nhận G6
    return _dien_giai(ctx, kq_p) or viec_cua_cong(ctx, chuoi, "G6")


def _dien_giai(ctx: NguCanh, kq: Path) -> Optional[Buoc]:
    """G6.5: dựng khung → agent viết → máy đối chiếu từng số với tệp kết quả."""
    s, dg = ctx.study, ctx.tep("G6_DIEN_GIAI_{study}.md")
    if not dg.is_file():
        return Buoc("G6_5.khung", "G6.5", MAY, "dựng khung bản diễn giải kết quả",
                    ["dien_giai_ket_qua.py", "mau", "--study", s], dau_vao=[kq], dau_ra=[dg])
    ma, ra = ctx.chay(["dien_giai_ket_qua.py", "kiem", "--study", s])
    if ma != 0:
        return Buoc("G6_5.viet", "G6.5", AGENT if ma == 1 else LOI, "agent dien-giai-ket-qua viết bản diễn giải từ số "
                    "của G6 rồi chạy lại", chi_tiet=[f"tệp: {dg}"] + _duoi(ra, 8))
    return None


def _duoi(van: str, n: int) -> List[str]:
    return [x.strip()[:240] for x in van.splitlines() if x.strip()][-n:]


_DONG_DU_LIEU = ("🔴", "🟠", "⚪", "⛔", "✓", "Nhập kép:", "Báo cáo:", "Chi tiết", "Bằng chứng", "DATA_INTAKE",
                 "BLOCKED", "rows=", "PII_", "status")


def tom_dau_ra_du_lieu(van: str) -> List[str]:
    """Tóm đầu ra của công cụ chạm dữ liệu người tham gia: chỉ dòng tổng hợp và đường dẫn báo cáo. Bỏ mọi dòng chi tiết
    (mã nghiên cứu, giá trị từng ô) — lệnh này hay được agent AI chạy, giá trị cá thể không được đi vào ngữ cảnh AI."""
    ra = []
    for x in (d.strip() for d in van.splitlines()):
        if x.startswith(_DONG_DU_LIEU):
            x = re.sub(r"(mã chỉ có ở lần [12]):.*$", r"\1", x)
            ra.append(x[:240])
    return ra[-12:] or ["xem báo cáo của công cụ (chi tiết từng ô không in ở đây)"]


def buoc_g7(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G7 bản thảo: dựng khung → agent viết → gỡ khung → kiểm trích dẫn → (người) xác nhận."""
    if _da_khoa(chuoi, "G7"):
        return None
    s = ctx.study
    thieu = ctx.viec_diem_chung()  # trước bản thảo: Bàn luận dùng, và trích dẫn thêm phải kiểm trước khi G9 chốt gói
    if thieu:
        return _viec_diem_chung(ctx, "G7", thieu)
    dg, a8, kq = ctx.tep("G6_DIEN_GIAI_{study}.md"), ctx.tep("G7_A8_MANUSCRIPT_{study}.md"), \
        ctx.out / "G6_SAP_ket_qua.json"
    vao = [kq, dg]
    # khai thêm ở study_meta chỉ làm dựng lại khi khung chưa ai viết vào; bản thảo đã viết không bao giờ bị đè
    cu = ctx.so.cu("G7.sinh", vao)
    if not a8.is_file() or (cu is None and ctx.sinh_truoc_khoa("G7")) or (
            (cu is True or ctx.so.cu("G7.khai", [], ctx.dau_khai("G7"))) and ctx.so.dau_ra_nguyen("G7.sinh", a8)):
        b = _sinh_cong(ctx, "G7", vao, [a8])
        b.khai = {}
        return b
    if cu is True:
        # không bao giờ sinh đè bản thảo đã viết khi số liệu đổi
        return Buoc("G7.cap_nhat", "G7", AGENT, "kết quả G6 hoặc bản diễn giải đã đổi sau khi viết — agent "
                    "viet-ban-thao cập nhật số trong bản thảo", chi_tiet=[
                        f"tệp: {a8}", "đối chiếu xong ghi nhận bằng: " + dong_lenh(
                            ["chay_xuyen_suot.py", "da-cap-nhat", "--study", s])])
    ma, ra = ctx.chay(["go_khung_ban_thao_g7.py", "--study", s])
    if ma != 0:
        return Buoc("G7.viet", "G7", AGENT if ma == 1 else LOI, "agent viet-ban-thao viết các phần còn trống của bản "
                    "thảo rồi chạy lại", chi_tiet=[f"tệp: {a8}"] + _duoi(ra, 8))
    m = re.search(r"Sẽ gỡ (\d+) dòng[\s\S]*?Sẽ chấm lại (\d+) dòng", ra)
    if m and (int(m[1]) or int(m[2])):
        return Buoc("G7.go_khung", "G7", MAY, "gỡ khung bản nháp, chấm lại bảng kiểm chuẩn báo cáo",
                    ["go_khung_ban_thao_g7.py", "--study", s, "--ap-dung"], dau_vao=[kq, dg], dau_ra=[a8])
    b = _trich_dan(ctx, "G7")
    if b is None:
        import ban_nop_g7 as BN  # noqa: PLC0415

        w = next((x for x in BN.cac_tep_word(ctx.out, s) if BN.da_sua_tay(x)), None)
        if w:  # người viết sửa thẳng trong Word: đưa vào .md trước, không dựng đè
            return Buoc("G7.word_sua_tay", "G7", AGENT, "tệp Word có chỗ người viết sửa thẳng — agent viet-ban-thao "
                        "đưa các chỗ đó vào bản thảo .md rồi dựng lại Word", chi_tiet=[
                            f"tệp: {w}", "xem chỗ sửa: " + dong_lenh(["ban_nop_g7.py", "--study", s, "--so-word"]),
                            "đưa xong thì dựng lại: " + dong_lenh(["ban_nop_g7.py", "--study", s, "--ghi"])])
        if BN.word_khop(ctx.out, s) is not True:  # sau khi trích dẫn đã kiểm: Word lấy tên tác giả từ biên nhận A12
            return Buoc("G7.word", "G7", MAY, "dựng tệp Word gửi tạp chí từ bản thảo hiện tại",
                        ["ban_nop_g7.py", "--study", s, "--ghi"], dau_vao=[a8, kq, dg],
                        dau_ra=[BN.tep_word(ctx.out, s)])
        import the_le_tap_chi as TL  # noqa: PLC0415

        loi = TL.loi_ban_gui(ctx.out, s)
        if loi:  # tên bài, tóm tắt tiếng Anh, từ khoá, chỗ vượt giới hạn: người viết làm trước khi phản biện đọc bài
            return Buoc("G7.the_le", "G7", AGENT, "agent viet-ban-thao và hieu-dinh-song-ngu viết phần riêng của bản "
                        f"gửi đi ({TL.KHOA_BAN_NOP}) và viết gọn chỗ vượt giới hạn của tạp chí đích", chi_tiet=[
                            *loi[:8], "khuôn: " + dong_lenh(["the_le_tap_chi.py", "--study", s, "--mau"])])
    return b or viec_cua_cong(ctx, chuoi, "G7")


def _trich_dan(ctx: NguCanh, gate: str) -> Optional[Buoc]:
    """Kiểm PMID mới (metadata + rút bài). Phạm vi chỉ tăng, không bỏ PMID đã kiểm."""
    can, kq = ctx.pmid_can_kiem(), ctx.ket_qua_trich_dan()
    xau = [x for x in can if kq.get(x) == "xau"]
    if xau:
        return Buoc(f"{gate}.trich_dan_xau", gate, AGENT, "có trích dẫn đã bị rút, có quan ngại hoặc không có thật — "
                    "agent kiem-chung-trich-dan xử lý từng mục", chi_tiet=[f"PMID {x}" for x in xau])
    moi = [x for x in can if kq.get(x) != "sach"]
    if not moi:
        return None
    ctx.a12_truoc = {t: (ctx.out / t).read_bytes() for t in BIEN_NHAN_A12 if (ctx.out / t).is_file()}
    return Buoc(f"{gate}.trich_dan", gate, MAY, f"kiểm {len(moi)} trích dẫn chưa kiểm (có thật, chưa bị rút)",
                ["check_citations.py", "--pmids", ",".join(sorted(set(can) | set(kq))), "--study", ctx.study],
                dau_ra=[ctx.out / t for t in BIEN_NHAN_A12])


def _xet_trich_dan(ctx: NguCanh, b: Buoc, ra: str) -> Optional[Buoc]:
    """Lượt kiểm trích dẫn không sạch hết: có mục xấu ⇒ vòng sau trình agent; chỉ là không tra được ⇒ trả lại biên
    nhận trước đó (nếu nó biết nhiều hơn) để một lượt mất mạng không xoá kết quả kiểm đã có."""
    kq = ctx.ket_qua_trich_dan()
    if "xau" in kq.values():
        return None
    sach = sum(v == "sach" for v in kq.values())
    moi = {t: (ctx.out / t).read_bytes() for t in BIEN_NHAN_A12 if (ctx.out / t).is_file()}
    if len(ctx.a12_truoc) == len(BIEN_NHAN_A12):
        for t, d in ctx.a12_truoc.items():
            (ctx.out / t).write_bytes(d)
        if sum(v == "sach" for v in ctx.ket_qua_trich_dan().values()) <= sach:
            for t, d in moi.items():
                (ctx.out / t).write_bytes(d)
    return Buoc(b.ma, b.cong, LOI, "chưa tra được trích dẫn (mạng hoặc cấu hình nguồn) — chạy lại nơi có mạng, chưa "
                "được coi là sạch", b.lenh, _duoi(ra, 4))


def _viec_diem_chung(ctx: NguCanh, gate: str, thieu: Sequence[str]) -> Buoc:
    import g0_tong_hop as GT  # noqa: PLC0415

    return Buoc(f"{gate}.diem_chung", gate, AGENT, "agent tong-quan-y-van soạn điểm đồng thuận và khác nhau của y văn "
                "từ các bài đã sàng ở G0, rồi chạy lại", chi_tiet=[
                    f"ghi vào: {ctx.tep(GT.TEP_DIEM_CHUNG)}", f"khuôn: {GT.KHUON_DIEM_CHUNG}", *list(thieu)[:12]])


def _kiem_nguon_g3(ctx: NguCanh) -> Optional[Buoc]:
    """Nguồn tham số G3 chưa có biên nhận theo từng mã. Hỏi đúng phép đọc của G3-AUTO-05 (không dùng A12: cổng đọc biên
    nhận theo mã), nên máy và cổng không thể nói khác nhau. Mã bộ thu thập không đọc ra thì không giao việc cho máy."""
    import g3_quality_gate as G3Q  # noqa: PLC0415
    import kiem_rut_bai_trich_dan as KRB  # noqa: PLC0415

    g3 = (ctx.meta().get("gate_params") or {}).get("G3")
    thieu = G3Q.kiem_nguon_co_that(ctx.study, ctx.out, g3)["ma_chua_kiem"] if isinstance(g3, dict) else []
    co = {f"{loai}:{m[loai]}" for m in (KRB.thu_thap(ctx.out, ctx.study) if thieu else []) for loai in ("pmid", "doi")
          if m[loai]}
    thieu = [ma for ma in thieu if ma in co]
    if not thieu:
        return None
    return Buoc("G3.rut_bai_theo_ma", "G3", MAY, f"kiểm {len(thieu)} nguồn tham số cỡ mẫu có thật và chưa bị rút",
                ["kiem_rut_bai_trich_dan.py", "--study", ctx.study, "--ghi"], dau_vao=[ctx.out / "study_meta.json"],
                dau_ra=[ctx.tep("KIEM_RUT_BAI_TRICH_DAN_{study}.json")])


def _rut_bai_theo_ma(ctx: NguCanh, gate: str) -> Optional[Buoc]:
    """Kiểm rút bài cho định danh chưa có kết luận nào (nhất là nguồn chỉ có DOI). Đã tra mà nguồn không trả lời được
    thì KHÔNG lặp lại, cũng không coi là sạch: nêu ra ở chỗ người ký."""
    chua, da_rut, _ = ctx.rut_bai_theo_ma()
    if da_rut:
        return Buoc(f"{gate}.trich_dan_xau", gate, AGENT, "có trích dẫn đã bị rút hoặc có quan ngại — agent "
                    "kiem-chung-trich-dan xử lý từng mục", chi_tiet=da_rut)
    if not chua:
        return None
    ra = ctx.tep("KIEM_RUT_BAI_TRICH_DAN_{study}.json")
    vao = [p for p in (ctx.tep("DE_CUONG_NOP_HOI_DONG_{study}.md"), ctx.tep("DE_CUONG_THONG_NHAT_{study}.md"),
                       ctx.tep("A12_CITATION_VERIFICATION_{study}.md")) if p.is_file()]
    return Buoc(f"{gate}.rut_bai_theo_ma", gate, MAY, f"kiểm rút bài {len(chua)} nguồn chưa kiểm, gồm nguồn chỉ có "
                "DOI", ["kiem_rut_bai_trich_dan.py", "--study", ctx.study, "--ghi"], dau_vao=vao, dau_ra=[ra])


def _so_trang_thai(ctx: NguCanh) -> Optional[Buoc]:
    """Sổ trạng thái của đề tài chép đủ mốc các cổng đã ký — máy chép từ sổ phê duyệt, không nhờ agent gõ tay."""
    thieu = ctx.cong_chua_ghi_so()
    if not thieu:
        return None
    import clinical_checkpoint as CC  # noqa: PLC0415

    return Buoc("G10.so_trang_thai", "G10", MAY, f"ghi sổ trạng thái cho cổng đã ký: {', '.join(thieu)}",
                ["clinical_checkpoint.py", "--noi-cong-da-ky", "--study", ctx.study],
                dau_vao=[ctx.out / "approval_ledger.json"], dau_ra=[ctx.tep(CC.TEP_SO_DE_TAI)])


def _nhac_rut_bai(ctx: NguCanh, b: Buoc) -> Buoc:
    """Trước khi người ký: nói rõ nguồn nào đã tra mà chưa kết luận được — «không biết» không phải «chưa bị rút».
    Việc của agent cũng phải thấy: G10-AUTO-11 mở vì nguồn tra không trả lời thì sửa tài liệu không khép được."""
    ro = ctx.rut_bai_theo_ma()[2]
    if ro and b.loai == NGUOI:
        b.chi_tiet.append(f"{len(ro)} nguồn đã tra mà chưa kết luận được rút bài hay chưa (tra tay nếu còn dẫn): "
                          + ", ".join(ro[:8]))
    elif ro and b.loai == AGENT:
        b.chi_tiet.append(f"{len(ro)} nguồn chưa có kết luận rút bài ({', '.join(ro[:8])}) — tra lại trước khi sửa tài "
                          "liệu: " + dong_lenh(["kiem_rut_bai_trich_dan.py", "--study", ctx.study, "--ghi"]))
    return b


def _goi_phan_bien(ctx: NguCanh, vong: int, chi_tham_tra: bool = False) -> Buoc:
    """Một vòng phản biện độc lập bằng Claude API. Luôn chạy khô ước chi trước; có lời duyệt chi còn đủ mức ⇒ bước MÁY,
    không thì dừng xin duyệt đúng một số tiền."""
    lenh = [CONG_CU_TINH_PHI, "--study", ctx.study] + (["--tham-tra-lai"] if chi_tham_tra else [])
    ma, ra = ctx.chay([*lenh] if chi_tham_tra else [*lenh, "--json"])
    try:
        uoc = (float(re.search(r"Ước ≈ (\d+(?:\.\d+)?) USD", ra).group(1)) if chi_tham_tra  # type: ignore[union-attr]
               else float(json.loads(ra[ra.index("{"):ra.rindex("}") + 1])["uoc_usd_tong"]))
    except (AttributeError, KeyError, TypeError, ValueError):
        ma, uoc = ma or 1, 0.0
    if ma != 0:
        return Buoc("G8.uoc_tinh", "G8", LOI, "không ước được chi phí phản biện API", chi_tiet=_duoi(ra, 5))
    ten = f"phản biện bằng Claude API, vòng {vong}" + (" (chỉ lớp thẩm tra)" if chi_tham_tra else "")
    da_chi = ctx.so.da_chi(ctx.duyet_chi) if ctx.duyet_chi else 0.0
    if ctx.duyet_chi and da_chi + uoc <= ctx.duyet_chi.tran_usd:
        return Buoc("G8.goi_api", "G8", MAY, f"{ten} — ước {uoc:.2f} USD trong mức đã duyệt", [*lenh, "--goi-api"],
                    dau_vao=[ctx.tep("G7_A8_MANUSCRIPT_{study}.md")],
                    dau_ra=[ctx.tep("G8_PEER_REVIEW_REPORT_{study}.md")], uoc_usd=uoc)
    het = [f"lời duyệt đang có không đủ: mức {ctx.duyet_chi.tran_usd:.2f} USD, đã dùng {da_chi:.2f} USD, vòng này ước "
           f"{uoc:.2f} USD"] if ctx.duyet_chi else []
    return Buoc("G8.phan_bien", "G8", CHI_PHI, f"duyệt chi {ten}, ước {uoc:.2f} USD", chi_tiet=[
        *het, "bác sĩ duyệt mức chi trong chat, rồi chạy (nguyên văn lời duyệt trong ngoặc): " + dong_lenh(
            ["chay_xuyen_suot.py", "chay", "--study", ctx.study, "--duyet-chi", "<LỜI DUYỆT CÓ MỨC USD>"]),
        "hoặc nhờ một người phản biện ngoài, không tốn chi phí API"])


def buoc_g8(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G8: phản biện độc lập bằng Claude API (tự gọi trong mức bác sĩ đã duyệt) hoặc người phản biện ngoài → bản nhận
    xét đòi sửa thì agent sửa bản thảo, bản thảo đổi thì phản biện vòng sau → hồ sơ trước nộp → (người) xác nhận."""
    if _da_khoa(chuoi, "G8"):
        return None
    bc, a8 = ctx.tep("G8_PEER_REVIEW_REPORT_{study}.md"), ctx.tep("G7_A8_MANUSCRIPT_{study}.md")
    if not bc.is_file():
        return _goi_phan_bien(ctx, 1)
    pb = ctx.phan_bien_api()
    if pb and (pb["can_goi_lai"] or pb["tham_tra_loi"]):
        return _goi_phan_bien(ctx, pb["vong"] + (1 if pb["can_goi_lai"] else 0), chi_tham_tra=not pb["can_goi_lai"])
    if pb and not pb["san_sang"]:
        return Buoc("G8.sua_ban_thao", "G8", AGENT, f"bản nhận xét vòng {pb['vong']} đòi sửa: "
                    f"{pb['so_nghiem_trong']} lỗi nghiêm trọng, {pb['so_nho']} góp ý — agent viet-ban-thao sửa bản "
                    "thảo và trả lời từng điểm; chạy lại thì chuỗi tự xin phản biện vòng sau",
                    chi_tiet=[f"bản nhận xét: {bc}", *pb["nghiem_trong"][:8]])
    if _can_sinh(ctx, chuoi, "G8", [bc, a8]) or ctx.a9_lech():
        return _sinh_cong(ctx, "G8", [bc, a8])
    return _trich_dan(ctx, "G8") or viec_cua_cong(ctx, chuoi, "G8")


def buoc_g9(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G9: dựng bộ khai báo tác giả; tác giả tự khai → sinh lại gói theo lời khai → (chủ nhiệm) xác nhận."""
    if _da_khoa(chuoi, "G9"):
        return None
    a9, khai = ctx.tep("G8_A9_PRESUBMISSION_{study}.md"), ctx.out / "G9_PUBLICATION_READINESS.json"
    vao = [a9, khai] if khai.is_file() else [a9]
    if _chua_chay(chuoi, "G9") and not khai.is_file():
        thieu = [m for m, co in (
            ("số tác giả: gate_params.G9.n_authors", ctx.tham_so("G9", "n_authors")),
            ("tạp chí đích: gate_params.G7.target_journal",
             ctx.tham_so("G9", "target_journal") or ctx.tham_so("G7", "target_journal"))) if not co]
        if thieu:  # bộ sinh tự lấy mặc định MỘT tác giả ⇒ phải hỏi trước khi dựng phiếu khai của từng tác giả
            return Buoc("G9.khai_dau", "G9", NGUOI, "cho biết số tác giả và tạp chí định nộp để dựng phiếu khai báo; "
                        "agent ghi hộ vào study_meta.json", chi_tiet=thieu)
    # G8 ký lại sau khi sửa bản thảo ⇒ bộ khai báo cũ hơn G8, dù do agent dựng (không có biên nhận của chuỗi); dựng lại
    # giữ nguyên lời khai của tác giả ở G9_PUBLICATION_READINESS.json
    if _chua_chay(chuoi, "G9") or _can_sinh(ctx, chuoi, "G9", vao) or "G9" in ctx.cong_cu_ky():
        return _sinh_cong(ctx, "G9", vao)
    return _trich_dan(ctx, "G9") or viec_cua_cong(ctx, chuoi, "G9")


#: Tài liệu và mã mà bộ lắp gói phát hành đọc ngoài các checkpoint: đổi một trong số này thì gói phải được lắp lại.
NGUON_G10 = ("KIEM_RUT_BAI_TRICH_DAN_{study}.json", "DIEM_CHUNG_Y_VAN_{study}.json", "DE_CUONG_NOP_HOI_DONG_{study}.md")
BO_LAP_G10 = ("run_g10_assemble.py", "quyet_dinh_da_chot.py", "research_study_spec.py")


def buoc_g10(ctx: NguCanh, chuoi: Dict[str, Any]) -> Optional[Buoc]:
    """G10: lắp gói phát hành → (chủ nhiệm) xác nhận."""
    if _da_khoa(chuoi, "G10"):
        return None
    tuoi = buoc_tuoi(ctx, chuoi)  # cổng khoá lên phiên bản mới SAU khi đã ký ⇒ đo lại trước khi lắp gói
    if tuoi:
        return tuoi
    thieu = ctx.viec_diem_chung()
    if thieu:
        return _viec_diem_chung(ctx, "G10", thieu)
    rut = _rut_bai_theo_ma(ctx, "G10")
    if rut:
        return rut
    so = _so_trang_thai(ctx)  # gói phát hành phải thấy đủ mốc các cổng đã ký
    if so:
        return so
    # mọi nguồn mà bộ lắp đọc, gồm cả chính bộ lắp: agent hay bác sĩ sửa ở nguồn rồi chạy lại thì gói phải được lắp lại
    vao = [ctx.out / "G9_checkpoint.json", *[p for p in (
        ctx.out / "G10_RELEASE_READINESS.json", *(ctx.tep(k) for k in NGUON_G10), *(TOOLS / k for k in BO_LAP_G10))
        if p.is_file()]]
    khai = ctx.dau_khai("G10", ca_ho_so=True)
    if _chua_chay(chuoi, "G10") or ctx.so.cu("G10.sinh", vao, khai) is not False:
        return Buoc("G10.sinh", "G10", MAY, "lắp gói phát hành", ["run_g10_assemble.py", "--study", ctx.study],
                    dau_vao=vao, dau_ra=[ctx.out / "G10_checkpoint.json"], khai=khai)
    return _nhac_rut_bai(ctx, viec_cua_cong(ctx, chuoi, "G10"))


KHAU = (buoc_giay, buoc_g5, buoc_g6, buoc_g7, buoc_g8, buoc_g9, buoc_g10)


def ke_tiep(ctx: NguCanh, chuoi: Dict[str, Any]) -> Buoc:
    """Bước kế tiếp DUY NHẤT của chuỗi. Khâu sau chỉ được xét khi khâu trước không còn việc."""
    if ctx.du_lieu and any(not _da_khoa(chuoi, g) for g in CONG_GIAY):
        mo = [g for g in CONG_GIAY if not _da_khoa(chuoi, g)]
        return Buoc("G5.chua_duoc_nhan", "G5", NGUOI, f"chưa nhận dữ liệu thật: {', '.join(mo)} chưa khoá",
                    chi_tiet=["bỏ --du-lieu và chạy lại để xem việc của cổng đang mở"])
    for khau in KHAU:
        b = khau(ctx, chuoi)
        if b is not None:
            return b
    so = _so_trang_thai(ctx)  # mốc G10 chỉ có sau chữ ký cuối
    if so:
        return so
    return Buoc("XONG", "G10", XONG, "mọi cổng G0–G10 đã khoá",
                chi_tiet=["kiểm khoá đề tài: " + dong_lenh(["khoa_de_tai.py", "--study", ctx.study])])


# ───────────────────────────────────────────────────────────────────────────── vòng chạy
#: Bước máy trả mã ≠ 0 vì chờ người (không phải hỏng): thông điệp cho người.
CHO_NGUOI_KHI_LOI = {
    "G5.so_sanh": "hai lần nhập có ô lệch — đối chiếu phiếu gốc",
    "G5.nhan": "dữ liệu chưa qua cổng tiếp nhận — sửa các ô/mục được báo ở tệp nguồn rồi chạy lại",
}


def sau_khi_chay(ctx: NguCanh, b: Buoc, ma: int, ra: str) -> Optional[Buoc]:
    """Xét kết quả một bước máy. None ⇒ đi tiếp; ngược lại là việc phải dừng để báo."""
    if b.ma == "GIAY.sinh":
        ctx.da_dung_giay = True
    if b.ma.endswith(".do_lai_khoa"):
        ctx.da_do_khoa[b.cong] = _duoi(ra, 4) if ma else []
        return None  # đo ra không đạt thì độ tươi vẫn «cũ»: vòng sau trình đúng cổng cho agent
    if ma == 0:
        thieu = [p.name for p in b.dau_ra if not p.is_file()]
        if thieu:
            return Buoc(b.ma, b.cong, LOI, f"{b.viec}: báo xong nhưng không có tệp {', '.join(thieu)}",
                        b.lenh, _duoi(ra, 6))
        return None
    if b.ma == "G0.phieu" and ma == 1:
        return Buoc("G0.de_xuat", b.cong, AGENT, "đề xuất G0–G1 chấm thử chưa đạt — agent dieu-phoi-g0, dieu-phoi-g1 "
                    "sửa tệp đề xuất theo từng mục dưới đây rồi chạy lại", chi_tiet=_duoi(ra, 25))
    if b.ma == "G8.goi_api":
        if ma == 1 and b.dau_ra[0].is_file():
            return None  # mã 1 = bản nhận xét «cần sửa thêm»: vòng sau đọc bản đó và giao agent sửa bản thảo
        return Buoc(b.ma, b.cong, LOI, "lượt phản biện Claude API không xong — đọc lý do trước khi gọi lại (lượt này "
                    "đã tính vào mức chi đã duyệt)", chi_tiet=_duoi(ra, 8))
    if b.ma == "GIAY.goi_ky":
        return _goi_ky_hong(ctx, b, ma, ra)
    if b.ma.startswith("G5.nhan_kem"):
        return Buoc(b.ma, b.cong, NGUOI, "tệp số liệu đi kèm chưa nhận được: sửa theo lý do rồi đưa lại",
                    chi_tiet=_duoi(ra, 8))
    if b.ma == "G5.so_sanh":
        nguong, do = ctx.sai_nhap_lieu()
        if do and do.get("ty_le") is not None and nguong.get("ty_le") is not None:
            trong = do["ty_le"] <= nguong["ty_le"]
            viec = ("sai số trong ngưỡng: sửa các ô lệch của bản lần 1 theo phiếu gốc, rồi chạy lại chỉ với --du-lieu"
                    if trong else "sai số VƯỢT ngưỡng đã khai: nhập lại toàn bộ hai lần từ phiếu gốc rồi so lại")
            return Buoc(b.ma, b.cong, NGUOI, viec, chi_tiet=tom_dau_ra_du_lieu(ra)
                        + [f"đo được {do['ty_le']:.4%}, ngưỡng {nguong['ty_le']:.4%}"])
    if b.ma in CHO_NGUOI_KHI_LOI and ma == 3:  # công cụ từ chối cả tệp: chưa so/kiểm ô nào, đừng nói «có ô lệch»
        return Buoc(b.ma, b.cong, NGUOI, "tệp dữ liệu bị từ chối, chưa kiểm ô nào — xem lý do rồi chạy lại",
                    chi_tiet=tom_dau_ra_du_lieu(ra))
    if b.ma in CHO_NGUOI_KHI_LOI:
        return Buoc(b.ma, b.cong, NGUOI, CHO_NGUOI_KHI_LOI[b.ma], chi_tiet=tom_dau_ra_du_lieu(ra))
    if b.ma == "G5.lam_sach" and (ctx.out / "DATA_CLEANING_report.json").is_file():
        return None  # mã 2 = còn truy vấn: vòng sau đọc báo cáo và trình đúng việc
    if b.ma == "GIAY.sinh" and ma == 1:
        return None  # mã 1 = còn cổng chờ dữ kiện/chưa hội tụ: vòng sau đọc từng cổng và trình đúng việc
    if b.ma == "G5.mau":
        return None  # không dựng được mẫu Excel: đường CSV vẫn mở, vòng sau nói rõ
    if b.ma == "G6.chay" and (ctx.out / "G6_SAP_ket_qua.json").is_file():
        return None  # phân tích lỗi đã ghi trong sổ kết quả: vòng sau trình đúng từng mục
    if b.ma.endswith(".trich_dan"):
        return _xet_trich_dan(ctx, b, ra)
    if b.ma.endswith(".rut_bai_theo_ma") and ma in (1, 2) and not ctx.rut_bai_theo_ma()[0]:
        return None  # 1 = có bài bị rút (vòng sau giao agent) · 2 = còn nguồn chưa kết luận được (nêu ở chỗ người ký)
    if b.ma in ("G7.sinh", "G9.sinh", "G10.sinh") and ma == 2 and b.dau_ra and all(p.is_file() for p in b.dau_ra):
        return None  # tài liệu đã dựng, còn chỗ trống hoặc lời khai: vòng sau đọc bảng trách nhiệm và trình đúng người
    if b.ma == "G6.tai_chay" and ma == 1:
        return Buoc(b.ma, b.cong, AGENT, "tái chạy cho kết quả KHÁC — agent phan-tich-thong-ke tìm nguyên nhân trước "
                    "khi viết bất cứ gì", chi_tiet=_duoi(ra, 10))
    if ma == 2 and b.ma.endswith(".sinh"):
        chan = ctx.bi_chan(b.cong)
        return Buoc(f"{b.cong}.dau_vao", b.cong, NGUOI, f"{b.cong} thiếu dữ kiện đầu vào",
                    chi_tiet=[chan] if chan else _duoi(ra, 8))
    return Buoc(b.ma, b.cong, LOI, f"{b.viec}: công cụ trả mã {ma}", b.lenh,
                tom_dau_ra_du_lieu(ra) if b.cong == "G5" else _duoi(ra, 10))


def chay_chuoi(ctx: NguCanh, bao: Callable[[str], None] = print) -> Tuple[Buoc, List[Dict[str, Any]]]:
    """Làm liên tiếp mọi bước máy. Trả (việc dừng lại, danh sách bước đã làm)."""
    da_lam: List[Dict[str, Any]] = []
    da_thu: Dict[str, Tuple[Optional[str], ...]] = {}
    for _ in range(TRAN_BUOC):
        lam_tuoi_bao_cao(ctx, bao)
        b = ke_tiep(ctx, ctx.chuoi())
        if b.loai != MAY:
            return b, da_lam
        kiem_lenh_duoc_phep(b.lenh, ctx.duyet_chi)
        dau = tuple(bam(p) for p in b.dau_vao) + tuple(b.lenh) + tuple(b.khai.values())
        if da_thu.get(b.ma) == dau:  # vừa chạy xong mà phép đo vẫn đòi đúng bước đó ⇒ không lặp vô hạn
            return Buoc(b.ma, b.cong, LOI, f"{b.viec}: đã chạy nhưng khâu vẫn chưa đạt", b.lenh), da_lam
        da_thu[b.ma] = dau
        bao(f"⚙ {b.cong} · {b.viec} …")
        if b.uoc_usd is not None:
            ctx.so.ghi_chi(b.ma, ctx.duyet_chi, b.uoc_usd)
            ma, ra = ctx.chay(b.lenh, duyet_chi=ctx.duyet_chi)
        else:
            ma, ra = ctx.chay(b.lenh)
        dung = sau_khi_chay(ctx, b, ma, ra)
        da_lam.append({"ma": b.ma, "cong": b.cong, "viec": b.viec, "ma_thoat": ma})
        if dung is not None:
            return dung, da_lam
        if b.khai:  # bộ sinh có thể tự ghi vào study_meta ⇒ lấy dấu SAU lượt chạy, không thì lượt sau tưởng người đổi
            nhan = next(iter(b.khai)).split(":", 1)[1]
            b.khai = ctx.dau_khai(*nhan.removesuffix(CA_HO_SO).split("-"), ca_ho_so=nhan.endswith(CA_HO_SO))
        ctx.so.ghi(b, ma)
        ghi_kem(ctx, b)
    return Buoc("TRAN", "?", LOI, f"quá {TRAN_BUOC} bước trong một lượt — dừng để người xem"), da_lam


def lam_tuoi_bao_cao(ctx: NguCanh, bao: Callable[[str], None] = print) -> None:
    """Cổng trước vừa đổi trạng thái thì báo cáo đã lưu của cổng sau phải nói theo — TRƯỚC khi chọn bước kế và dựng gói
    ký (gói ký đọc GN_QUALITY_REPORT). Chỉ ghi khi lệch với lượt chấm sống."""
    import cong_song as CS  # noqa: PLC0415

    for x in CS.lam_tuoi_bao_cao(ctx.study, ctx.out, ctx.out.parent.parent):
        bao(f"⚙ {x['gate']} · báo cáo đã lưu: {x['lech']} ⇒ {x['ket']}")


def ghi_kem(ctx: NguCanh, b: Buoc) -> None:
    """Dấu của tệp do CHÍNH bước đó sinh/cập nhật và người sẽ điền sau: đổi so với dấu này ⇒ phải chạy lại."""
    if b.ma == "G7.sinh":
        ctx.so.ghi(Buoc("G7.khai", "G7", MAY, "", khai=ctx.dau_khai("G7")), 0)
    if b.ma in ("G6.chay", "G6.ve_luong"):
        ctx.so.ghi(Buoc("G6.luong", "G6", MAY, "", dau_vao=[ctx.tep("SO_DO_LUONG_{study}.csv")]), 0)


def nhac_cong_bo(ctx: NguCanh, b: Buoc) -> Buoc:
    """Bước chọn tạp chí và lộ trình công bố đi cùng mọi cổng (30/12/2026, bác sĩ: «Nối vào các cổng»). Trước đó bộ
    kiểm chỉ chạy khi có người nhớ gọi. Chỉ thêm chữ nhắc: loại việc, mã thoát và cổng giữ nguyên; không đo được thì
    nói là chưa đo, không làm dừng chuỗi."""
    m = re.match(r"G(?:10|\d)(?!\d)", b.cong)  # «G6.5» theo G6, «G2–G4» theo G2
    if b.loai in (MAY, LOI) or not m:
        return b
    # Một phiếu chốt cả G0 lẫn G1 ⇒ việc của G1 (tạp chí, yếu tố gây nhiễu) phải nêu trước khi chốt phiếu đó
    chung = b.ma in ("G0.de_xuat", "G0.chot")
    cong, ra = "G1" if chung else m[0], []

    def lo_trinh() -> List[str]:
        import lo_trinh_cong_bo as LT  # noqa: PLC0415

        return LT.loi_nhac(ctx.study, ctx.out, cong, lenh=dong_lenh)

    def vong() -> List[str]:
        import vong_tap_chi as VT  # noqa: PLC0415

        hoc = [] if b.loai == XONG else VT.nhac_bai_hoc(ctx.out.parent, ctx.study, ("G0", "G1") if chung else (cong,))
        # Cổng khoá hết chưa phải là xong: bài còn phải nộp, trả lời phản biện, rồi trả bài học về đề tài sau
        con = b.loai == XONG or VT.doc_so(ctx.out, ctx.study)[1] != "chua"  # kể cả sổ mất, sổ hỏng
        return hoc + (VT.nhac_vong(ctx.study, ctx.out, lenh=dong_lenh) if con else [])

    for ten, phan in (("Vòng tạp chí", vong), ("Lộ trình công bố", lo_trinh)):
        if phan is lo_trinh and b.loai == XONG:
            continue
        try:  # hai phần tách nhau: phần này hỏng không được làm mất phần kia, càng không làm mất việc kế tiếp
            ra += phan()
        except Exception as exc:
            ra.append(f"{ten} chưa đo được ({type(exc).__name__})")
    # một dòng một ý: chữ lấy từ hồ sơ không được giả thành dòng khác hay làm hỏng lệnh in
    b.nhac = [" ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", x.encode("utf-8", "replace").decode("utf-8")).split())
              for x in ra]
    return b


def in_viec(b: Buoc) -> None:
    print(f"\n{BIEU_TUONG[b.loai]} VIỆC KẾ TIẾP — {b.cong}: {b.viec}")
    if b.lenh:
        print(f"   lệnh: {dong_lenh(b.lenh)}")
    for x in b.chi_tiet:
        if x:
            print(f"   - {x}")
    if b.nhac:
        print("\n📌 NHẮC KÈM — nói với bác sĩ cùng việc trên; không giữ cổng nào")
        for x in b.nhac:
            print(f"   - {x}")


def chu_goi_g10(ctx: NguCanh) -> str:
    """Chữ kèm G10 của gói TRƯỚC dữ liệu — «G10 READY» lúc G5–G9 chưa chạy từng đọc như đề tài đã xong."""
    from g10_quality_gate import MUC_DICH_TRUOC_DU_LIEU  # noqa: PLC0415

    ho_so = _doc_json(ctx.out / "G10_RELEASE_READINESS.json").get("release")
    muc_dich = ho_so.get("purpose") if isinstance(ho_so, dict) else None
    if muc_dich not in MUC_DICH_TRUOC_DU_LIEU:
        return ""
    ten = "gói nộp Hội đồng Đạo đức" if muc_dich == "ETHICS_SUBMISSION" else "gói cập nhật đăng ký"
    return f" ({ten} — chưa phải gói phát hành kết quả)"


def in_chuoi(chuoi: Dict[str, Any], ctx: NguCanh) -> None:
    dau = {True: "🔒", False: "·", None: "⚪"}
    print("  ".join(f"{dau.get(r.get('da_khoa'), '⚪')}{r['gate']} {r.get('muc')}"
                    + (chu_goi_g10(ctx) if r["gate"] == "G10" else "") for r in chuoi.get("cong") or []))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0] + " " + CAN_KIEM)
    sub = ap.add_subparsers(dest="lenh", required=True)
    for ten, mo_ta in (("xem", "chỉ đọc: việc kế tiếp"), ("chay", "làm liên tiếp mọi bước máy rồi dừng ở việc kế tiếp"),
                       ("da-cap-nhat", "ghi nhận bản thảo đã được cập nhật theo kết quả G6 mới nhất")):
        p = sub.add_parser(ten, help=mo_ta)
        p.add_argument("--study", required=True)
        p.add_argument("--json", action="store_true")
        p.add_argument("--topic", help="chủ đề — chỉ cần cho đề tài mới")
        if ten == "chay":
            p.add_argument("--du-lieu", type=Path, help="dữ liệu đã khử định danh (.xlsx/.sav/.csv)")
            p.add_argument("--du-lieu-lan-2", type=Path, help="bản nhập lần 2 (nhập kép) để so từng ô")
            p.add_argument("--tep-kem", type=Path, action="append", default=[],
                           help="tệp số liệu đi kèm mà SAP cần (sổ khung mẫu, bản trích lại…); lặp lại cho từng tệp")
            p.add_argument("--giai-truy-van", type=Path, help="tệp quyết định từng truy vấn dữ liệu")
            p.add_argument("--duyet-chi", metavar="LỜI",
                           help="nguyên văn lời bác sĩ duyệt chi phản biện G8 bằng Claude API, có mức USD")
    a = ap.parse_args(argv)
    if getattr(a, "du_lieu_lan_2", None) and not a.du_lieu:
        ap.error("--du-lieu-lan-2 cần đi cùng --du-lieu")
    try:
        tep = {k: (Path(v).expanduser().resolve() if v else None) for k, v in (
            ("du_lieu", getattr(a, "du_lieu", None)), ("du_lieu_2", getattr(a, "du_lieu_lan_2", None)),
            ("giai_truy_van", getattr(a, "giai_truy_van", None)))}
        kem = [Path(p).expanduser().resolve() for p in getattr(a, "tep_kem", None) or []]
        ctx = NguCanh(a.study, topic=a.topic, tep_kem=kem,
                      duyet_chi=DuyetChi.doc(getattr(a, "duyet_chi", None)), **tep)
    except ValueError as exc:
        ap.error(str(exc))
    if a.lenh != "chay" and not ctx.out.is_dir():
        print(f"🔴 không thấy đề tài {ctx.out}")
        return MA_THOAT[LOI]
    if a.lenh == "da-cap-nhat":
        vao = [ctx.out / "G6_SAP_ket_qua.json", ctx.tep("G6_DIEN_GIAI_{study}.md")]
        ctx.so.ghi(Buoc("G7.sinh", "G7", MAY, "", dau_vao=vao), 0)
        print("✅ đã ghi nhận; chạy lại «chay» để đi tiếp")
        return 0
    da_lam: List[Dict[str, Any]] = []
    if a.lenh == "xem":
        b = ke_tiep(ctx, ctx.chuoi())
    else:
        b, da_lam = chay_chuoi(ctx, bao=(lambda _x: None) if a.json else (lambda x: print(x, flush=True)))
    nhac_cong_bo(ctx, b)
    if a.json:
        print(json.dumps({"study": a.study, "da_lam": da_lam, "ke_tiep": b.xuat(), "disclaimer": CAN_KIEM},
                         ensure_ascii=False, indent=1))
    else:
        in_chuoi(ctx.chuoi(), ctx)
        in_viec(b)
        print(CAN_KIEM)
    return MA_THOAT.get(b.loai, 0)


if __name__ == "__main__":
    import moi_truong_venv as _MV  # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
