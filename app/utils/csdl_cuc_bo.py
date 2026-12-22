"""Cho lượt quét trực tuyến ghi CSDL trên ĐĨA MÁY thay vì ghi thẳng vào tệp nằm trong OneDrive (22/12/2026).

Vì sao có. `data/medical_ebm.db` (~147 MB) nằm trong cây OneDrive để dùng được ở cả Mac lẫn Windows. Lượt quét
kéo dài 10–25 phút và ghi rải rác suốt lượt; ngày 21/12/2026 một lượt ngã giữa chừng ở câu `INSERT INTO source_log`
với lỗi `attempt to write a readonly database` trong khi siêu dữ liệu tệp đổi hai phút sau lúc bắt đầu (nhật ký repo gốc
`audit/nhat-ky/2026-12-21-db-engine-chi-doc-giua-luot-tuan.md`; nguyên nhân gốc CHƯA chứng minh, nghi OneDrive).

Cách làm — «lấy ra, làm xong thì trả lại»:
  1. `lay`   chụp CSDL trong OneDrive sang `~/.ebm-csdl/` (SQLite backup API, đọc) và nhớ dấu băm của bản gốc;
  2. lượt quét ghi trên bản cục bộ;
  3. `tra`   ghi bản cục bộ về OneDrive trong MỘT giao dịch ngắn, thử lại nhiều lần bằng kết nối mới, rồi đọc lại để so.
Tệp trong OneDrive vẫn là bản CHÍNH: đổi máy không phải làm gì thêm, mọi công cụ đọc `data/medical_ebm.db` giữ nguyên.

Bất biến (đều có test):
  • Bản gốc đổi trong lúc lượt chạy (máy khác/dashboard vừa ghi) ⇒ KHÔNG ghi đè; giữ bản cục bộ ở `giu-…` và báo lỗi.
  • Trả không được ⇒ bản gốc còn nguyên, bản cục bộ được giữ và lượt sau DÙNG TIẾP nó (mốc quét nằm trong
    CSDL nên không sót).
  • Bản cục bộ hỏng (`quick_check`) ⇒ không trả, không dùng.
  • CSDL không phải SQLite, không nằm trong OneDrive, chưa tồn tại, hoặc `EBM_CSDL_CUC_BO=0` ⇒ không can thiệp.
  • Hai lượt cùng lúc trên một máy ⇒ lượt sau bị từ chối (khoá do hệ điều hành giữ, tiến trình chết thì tự nhả).
Chỉ dùng thư viện chuẩn; chạy trên cả macOS lẫn Windows.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterator, Optional, Sequence

TIEN_TO = "sqlite:///"
CHO_THU_LAI: Sequence[float] = (0, 2, 5, 15, 30)   # nghỉ (giây) TRƯỚC mỗi lần thử đọc/ghi bản trong OneDrive


class LoiCsdlCucBo(RuntimeError):
    """Không lấy/không trả được CSDL. Thông điệp luôn nói bản nào còn nguyên và nằm ở đâu."""


def thu_muc_cuc_bo() -> Path:
    """Thư mục làm việc trên đĩa máy (ngoài OneDrive)."""
    return Path(os.environ.get("EBM_CSDL_CUC_BO_DIR") or Path.home() / ".ebm-csdl")


def trong_onedrive(p: Path) -> bool:
    """Đường dẫn nằm trong cây đồng bộ (macOS `Library/CloudStorage/…`, Windows `OneDrive…`)."""
    return any(x == "CloudStorage" or x.lower().startswith("onedrive") for x in p.parts)


def tep_can_lay_ra(url: str) -> Optional[Path]:
    """Đường dẫn CSDL cần lấy ra; None nếu không phải trường hợp này (chạy thẳng như cũ)."""
    if os.environ.get("EBM_CSDL_CUC_BO", "1").strip() == "0" or not url.startswith(TIEN_TO):
        return None
    p = Path(url[len(TIEN_TO):])
    return p if p.is_absolute() and p.is_file() and trong_onedrive(p) else None


def dau_van(p: Path) -> str:
    """SHA-256 NỘI DUNG tệp. OneDrive đổi thuộc tính không làm đổi dấu này."""
    h = hashlib.sha256()
    with p.open("rb") as f:
        while khoi := f.read(1 << 20):
            h.update(khoi)
    return h.hexdigest()


def _mo_doc(p: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True, timeout=60)


def _nguyen_ven(p: Path) -> bool:
    try:
        with closing(_mo_doc(p)) as c:
            return c.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
    except sqlite3.Error:
        return False


def _so_dong(p: Path) -> dict[str, int]:
    """Số dòng từng bảng — dùng để so bản vừa ghi với bản nguồn."""
    with closing(_mo_doc(p)) as c:
        ten = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")
               if not r[0].startswith("sqlite_")]
        return {t: c.execute('SELECT count(*) FROM "%s"' % t.replace('"', '""')).fetchone()[0] for t in ten}


def _chep_csdl(nguon: Path, dich: Path) -> None:
    """Chép nguyên CSDL bằng SQLite backup: một ảnh chụp nhất quán, một giao dịch ghi ở đích."""
    with closing(_mo_doc(nguon)) as a, closing(sqlite3.connect(str(dich), timeout=60)) as b:
        a.backup(b)


def _thu_lai(viec: Callable[[], None], ngu: Callable[[float], None]) -> None:
    loi: Exception | None = None
    for cho in CHO_THU_LAI:
        if cho:
            ngu(cho)
        try:
            viec()
            return
        except (sqlite3.Error, OSError) as e:
            loi = e
    raise LoiCsdlCucBo(f"đã thử {len(CHO_THU_LAI)} lần, lỗi cuối: {type(loi).__name__}: {loi}")


class BanCucBo:
    """Bản làm việc của MỘT tệp CSDL. Dùng qua `phien_ghi_cuc_bo`."""

    def __init__(self, goc: Path, thu_muc: Optional[Path] = None, ngu: Callable[[float], None] = time.sleep):
        self.goc = goc
        self.dir = thu_muc or thu_muc_cuc_bo()
        ma = hashlib.sha256(str(goc).encode("utf-8")).hexdigest()[:10]
        self.tep = self.dir / f"{goc.stem}-{ma}.db"
        self.so = self.dir / f"{goc.stem}-{ma}.json"
        self._tep_khoa = self.dir / f"{goc.stem}-{ma}.khoa"
        self._khoa: Optional[sqlite3.Connection] = None
        self._ngu = ngu

    # --- khoá một lượt -------------------------------------------------------------------------------------------
    def khoa(self) -> None:
        """Khoá bằng giao dịch độc quyền của một tệp SQLite rỗng: hệ điều hành tự nhả khi tiến trình chết."""
        self.dir.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(str(self._tep_khoa), timeout=0, isolation_level=None)
        try:
            c.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as e:
            c.close()
            raise LoiCsdlCucBo("một lượt quét khác trên máy này đang dùng bản cục bộ — không chạy chồng") from e
        self._khoa = c

    def nha_khoa(self) -> None:
        if self._khoa is not None:
            self._khoa.close()
            self._khoa = None

    # --- sổ ------------------------------------------------------------------------------------------------------
    def _doc_so(self) -> dict:
        try:
            d = json.loads(self.so.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _ghi_so(self, d: dict) -> None:
        tam = self.so.with_name(self.so.name + f".tmp{os.getpid()}")
        tam.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tam, self.so)

    def _giu_lai(self, vi_sao: str) -> Path:
        """Dời bản cục bộ chưa trả sang tên riêng để không bị lượt sau ghi đè."""
        dich = self.dir / f"giu-{datetime.now():%Y%m%d-%H%M%S}-{vi_sao}-{self.tep.name}"
        shutil.move(str(self.tep), str(dich))
        return dich

    def _da_tra_xong(self, so: dict) -> bool:
        """Lần trả trước ghi xong nhưng tiến trình chết trước khi kịp sửa sổ."""
        return bool(so.get("dang_ghi")) and _nguyen_ven(self.goc) and _nguyen_ven(self.tep) \
            and _so_dong(self.goc) == _so_dong(self.tep)

    # --- lấy / trả -----------------------------------------------------------------------------------------------
    def lay(self) -> str:
        """Chuẩn bị bản cục bộ. Trả câu mô tả đã làm gì."""
        so = self._doc_so()
        ghi_chu = ""
        if so.get("cho_tra") and self.tep.is_file() and not self._da_tra_xong(so):
            dau_nay = dau_van(self.goc)
            # `dang_ghi` + bản gốc hỏng = chính lần trả trước bị cắt ngang ⇒ bản cục bộ là bản đúng, trả lại được.
            khop = dau_nay == so.get("dau_goc") or (so.get("dang_ghi") and not _nguyen_ven(self.goc))
            if khop and _nguyen_ven(self.tep):
                self._ghi_so({**so, "dau_goc": dau_nay})
                return f"dùng tiếp bản cục bộ chưa trả của lượt {so.get('lay_luc', '?')}"
            giu = self._giu_lai("goc-da-doi-hoac-hong")
            ghi_chu = f" (bản chưa trả của lượt trước giữ ở {giu})"
        dau = ""

        def chup() -> None:
            nonlocal dau
            truoc = dau_van(self.goc)
            self.tep.unlink(missing_ok=True)
            _chep_csdl(self.goc, self.tep)
            if dau_van(self.goc) != truoc:
                raise OSError("bản gốc đổi trong lúc chụp")
            if not _nguyen_ven(self.tep):
                raise OSError("bản vừa chụp không qua quick_check")
            dau = truoc

        try:
            _thu_lai(chup, self._ngu)
        except LoiCsdlCucBo as e:
            raise LoiCsdlCucBo(f"không lấy được CSDL ra khỏi OneDrive ({e}); bản gốc không bị đụng: {self.goc}") from e
        self._ghi_so({"goc": str(self.goc), "dau_goc": dau, "cho_tra": True,
                      "lay_luc": datetime.now().isoformat(timespec="seconds")})
        return f"đã chụp CSDL sang {self.tep}{ghi_chu}"

    def tra(self) -> str:
        """Ghi bản cục bộ về OneDrive. Ném `LoiCsdlCucBo` nếu không trả được; khi đó bản cục bộ LUÔN còn."""
        so = self._doc_so()
        if not _nguyen_ven(self.tep):
            raise LoiCsdlCucBo(f"bản cục bộ không qua quick_check — KHÔNG trả; bản gốc còn nguyên: {self.goc}")
        if dau_van(self.goc) != so.get("dau_goc"):
            giu = self._giu_lai("xung-dot")
            self._ghi_so({**so, "cho_tra": False, "xung_dot": str(giu)})
            raise LoiCsdlCucBo("CSDL trong OneDrive đã đổi trong lúc lượt chạy — KHÔNG ghi đè. "
                               f"Bản của lượt này giữ ở {giu}; lượt sau quét lại từ mốc cũ nên không sót")
        if _nguyen_ven(self.goc):   # bản gốc đang dở (lần trả trước bị cắt) thì giữ nguyên bản «truoc» tốt đã có
            shutil.copyfile(self.goc, self.dir / f"truoc-{self.tep.name}")
        can = _so_dong(self.tep)
        so = {**so, "dang_ghi": True}
        self._ghi_so(so)

        def ghi() -> None:
            _chep_csdl(self.tep, self.goc)
            if not _nguyen_ven(self.goc) or _so_dong(self.goc) != can:
                raise OSError("đọc lại bản vừa ghi không khớp")

        try:
            _thu_lai(ghi, self._ngu)
        except LoiCsdlCucBo as e:
            # Giao dịch hỏng thì SQLite hoàn lại bản gốc; sổ còn `cho_tra` + `dang_ghi` nên lượt sau trả tiếp được.
            raise LoiCsdlCucBo(f"chưa trả được CSDL về OneDrive ({e}); bản mới nhất ở {self.tep}, "
                               "lượt sau tự dùng tiếp") from e
        self._ghi_so({**so, "cho_tra": False, "dang_ghi": False,
                      "tra_luc": datetime.now().isoformat(timespec="seconds")})
        return f"đã trả CSDL về {self.goc}"


@contextmanager
def phien_ghi_cuc_bo(settings, bao: Callable[[str], None] = print,
                     ngu: Callable[[float], None] = time.sleep) -> Iterator[Optional[Path]]:
    """Trong khối `with`, `settings.database_url` trỏ sang bản cục bộ; ra khỏi khối thì trả về OneDrive.

    Khối ném lỗi vẫn trả: CSDL nhất quán theo giao dịch và nhật ký nguồn của lượt hỏng cần được giữ, như khi ghi thẳng.
    """
    from app import database

    goc = tep_can_lay_ra(settings.resolved_database_url())
    if goc is None:
        yield None
        return
    ban = BanCucBo(goc, ngu=ngu)
    ban.khoa()
    try:
        bao(f"CSDL cục bộ: {ban.lay()}")
        cu = settings.database_url
        database.dat_lai_engine()
        settings.database_url = f"{TIEN_TO}{ban.tep.as_posix()}"
        try:
            yield ban.tep
        finally:
            database.dat_lai_engine()
            settings.database_url = cu
            bao(f"CSDL cục bộ: {ban.tra()}")
    finally:
        ban.nha_khoa()
