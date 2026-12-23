"""Cấu hình test: dùng database SQLite tạm, bật mock sources, không gọi mạng thật, không ghi vào data/ thật, không chạm
khoá ký thật (~/.ebm-secrets)."""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ÉP (không setdefault): môi trường Cloud đặt USE_MOCK_SOURCES=false từ 25/09/2026 để engine chạy
# thật — setdefault để giá trị đó thắng, bộ test mất tính kín và gọi mạng thật (26/09/2026).
os.environ["USE_MOCK_SOURCES"] = "true"
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
# AN TOÀN: tắt mọi kênh gửi cảnh báo khi chạy test để KHÔNG BAO GIỜ gửi email/webhook thật.
os.environ["ENABLE_EMAIL_ALERTS"] = "false"
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ["ALERT_WEBHOOK_URL"] = ""
# DB riêng cho test để không đụng DB thật.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"

# ── Khoá ký THẬT ở ~/.ebm-secrets: chốt canh + khoá GIẢ — 05/10/2026 ─────────────
# Đo trước khi vá (bộ test đầy đủ trên Mac của bác sĩ, đầu dò chặn trước khi mở): 78 test / 22 tệp mở khoá HMAC chung
# và khoá riêng Ed25519 THẬT để ký sổ cái tạm — gate_contract rơi về ~/.ebm-secrets khi EBM_GATE_KEY_PATH vắng (71 test
# ngay trong tiến trình này, 7 test qua tiến trình con approve_gate.py / run_g9_auto.py / g4_quality_gate.py).
# Đặt ở đây — TRƯỚC `from app.config import settings` và trước khi thu thập test — để chốt thấy cả lúc import.
from tests import canh_bi_mat_that as CBM  # noqa: E402

# KHÔNG còn miễn trừ (07/10/2026, bác sĩ duyệt): app/config.py — và hai công cụ tự đọc kho (gom_toan_van_oa,
# tai_retraction_watch) — không nạp tệp biến môi trường của kho secrets khi đang chạy kiểm thử
# (app.config.dang_chay_kiem_thu). Trước đó tệp `medical-ebm-automation.env` phải miễn trừ ĐỌC vì app/config nạp nó
# lúc import ở mọi tiến trình. Nay chạm tệp đó (cả ĐỌC) là vi phạm như mọi tệp khác trong kho.
_CANH_BI_MAT_THAT = CBM.dang_ky(CBM.CanhBiMat(CBM.THU_MUC_BI_MAT_THAT))

# Khoá ký GIẢ mặc định cho CẢ PHIÊN. ÉP (không setdefault): một EBM_GATE_KEY_PATH sót lại trong shell không được lọt
# vào test. Đặt lúc import nên che cả lúc thu thập, fixture phạm vi rộng và tiến trình con (kế thừa os.environ, còn
# PYTEST_CURRENT_TEST cho gate_contract biết đang trong test). Fixture `_khoa_ky_gia_tung_test` bên dưới thay bằng
# khoá mới cho từng test.
KHOA_ENV = "EBM_GATE_KEY_PATH"
_THU_MUC_KHOA_GIA_PHIEN = Path(tempfile.mkdtemp(prefix="ebm-khoa-gia-phien-"))
atexit.register(shutil.rmtree, _THU_MUC_KHOA_GIA_PHIEN, True)
KHOA_GIA_PHIEN = CBM.tao_khoa_gia(_THU_MUC_KHOA_GIA_PHIEN)
os.environ[KHOA_ENV] = str(KHOA_GIA_PHIEN)

# YC-22 (bác sĩ duyệt 10/12/2026: «YC-22 duyệt A»): vận hành thật BẬT mặc định luật «đề tài thật chỉ nhận chữ
# ký ed1». Fixture của bộ test cũ ký bằng khoá HMAC GIẢ (đo 10/12: ~30 test trong ~1.150 test đầu của nhóm test cổng
# đỏ khi bật) — chúng kiểm luật KHÁC (vai, băm, chuỗi, thu hồi…), nên cả phiên chạy với cờ TẮT. Luật YC-22 (mặc định
# bật, v4 đề tài thật đỏ, giả lập xanh, con dấu v4:shared xanh, approve_gate từ chối) được kiểm riêng ở
# tests/test_ed1_bat_buoc_yc22_20261210.py — tệp đó tự xoá/đặt cờ trong từng test. Mã vận hành KHÔNG có nhánh pytest.
os.environ["EBM_ED1_BAT_BUOC"] = "0"

# ── V4.2.1: Hermetic OFFLINE CI guard (chỉ kích hoạt khi MRAQ_OFFLINE_CI=1) ────
# Mục tiêu: FAIL nếu có API key / runtime live, và CHẶN mọi kết nối mạng outbound.
# Không ảnh hưởng các lần chạy dev/thường (guard tự tắt khi cờ không bật).
OFFLINE_CI = os.environ.get("MRAQ_OFFLINE_CI") == "1"
if OFFLINE_CI:
    _forbidden_keys = [
        k for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")
        if os.environ.get(k)
    ]
    if _forbidden_keys:
        raise RuntimeError(
            "OFFLINE CI HERMETIC VIOLATION: phát hiện API key "
            f"{_forbidden_keys} — offline CI cấm dùng API key / runtime live."
        )

    # Defense-in-depth cho lần chạy local: `app.database` bên dưới sẽ import
    # `app.config`, nơi `.env` ngoài OneDrive được nạp. Biến rỗng vẫn được xem là
    # đã khai báo nên python-dotenv (override=False) không thể nạp secret trở lại.
    os.environ["ANTHROPIC_API_KEY"] = ""
    os.environ["OPENAI_API_KEY"] = ""

    import socket as _socket

    # Vá 27/09/2026: asyncio trên Windows (ProactorEventLoop) tự tạo cặp socket nội bộ bằng
    # socket.socketpair() dự phòng — connect tới 127.0.0.1 — nên chặn TRẮNG mọi connect làm
    # asyncio.run() sập (CI Windows PR #21). Loopback không phải mạng ra ngoài: CHỈ cho qua đúng
    # địa chỉ IP loopback dạng số; mọi địa chỉ khác (kể cả tên miền, «localhost») vẫn bị chặn.
    _LOOPBACK = {"127.0.0.1", "::1"}
    _connect_goc = _socket.socket.connect
    _connect_ex_goc = _socket.socket.connect_ex

    def _la_loopback(dia_chi):
        return isinstance(dia_chi, tuple) and bool(dia_chi) and dia_chi[0] in _LOOPBACK

    def _blocked_connect(*_a, **_k):
        raise RuntimeError(
            "OFFLINE CI HERMETIC: kết nối mạng outbound bị chặn (network disabled)."
        )

    def _connect_chi_loopback(self, dia_chi, *a, **k):
        if _la_loopback(dia_chi):
            return _connect_goc(self, dia_chi, *a, **k)
        return _blocked_connect()

    def _connect_ex_chi_loopback(self, dia_chi, *a, **k):
        if _la_loopback(dia_chi):
            return _connect_ex_goc(self, dia_chi, *a, **k)
        return _blocked_connect()

    # Chặn ở cả tầng socket lẫn helper create_connection (create_connection chặn trắng).
    _socket.socket.connect = _connect_chi_loopback       # type: ignore[assignment]
    _socket.socket.connect_ex = _connect_ex_chi_loopback  # type: ignore[assignment]
    _socket.create_connection = _blocked_connect         # type: ignore[assignment]

import pytest  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import init_db  # noqa: E402
from tests import de_tai_tam as DTT  # noqa: E402
from tests import sqlite_tam_nhanh  # noqa: E402
from tests.canh_ghi_du_lieu_that import (  # noqa: E402
    NGOAI_TEST,
    CanhGhi,
    TongKet,
    cac_canh,
    dang_ky,
    dong_vi_pham,
    tong_ket,
)

# ── SQLite TẠM: journal trong RAM + bỏ fsync — 06/12/2026 ─────────────────────
# Mỗi init_db() là 30 câu DDL tự commit ⇒ 30 vòng tạo/fsync/xoá tệp -journal; trên lane Windows của CI ~3,5 s mỗi
# test chạm DB (Ubuntu ~0,3 s), dôi 5–6 phút. Móc CHỈ chạm DB trong thư mục tạm (xem tests/sqlite_tam_nhanh.py).
sqlite_tam_nhanh.dang_ky()

# ── Thư mục dữ liệu THẬT của cây — 30/09/2026 ─────────────────────────────────
# Chốt lại NGAY LÚC IMPORT, trước khi fixture `_du_lieu_test_vao_thu_muc_tam` bên dưới trỏ settings.data_dir đi.
_DU_LIEU_THAT = Path(settings.data_dir)

# Chốt canh: tiến trình pytest mở tệp để GHI (đổi tên, xoá) dưới thư mục dữ liệu thật ⇒ test đó đỏ (xem
# tests/canh_ghi_du_lieu_that.py). Mỗi miễn trừ là một lỗ ĐÃ BIẾT, có lý do — không thêm để «cho hết đỏ»:
#   • archive/ — nhật ký vận hành app.log. Handler dựng ngay lúc import (`get_logger()` ở mức module của hầu hết
#     tệp), trước mọi fixture, nên test vẫn nối nhật ký vào đây. Không phải kho bằng chứng.
# (Miễn trừ `processed/chronic_care_phase_3a_audit.jsonl` đã BỎ 01/10/2026: app/chronic_care/audit.py nay tính đường dẫn
# mặc định theo settings.processed_dir lúc gọi, nên fixture bên dưới chuyển hướng được.)
_CANH_DU_LIEU_THAT = dang_ky(CanhGhi(
    _DU_LIEU_THAT,
    mien_tru_thu_muc=("archive",),
))

# ── exports/ của ĐỀ TÀI THẬT + thư mục test sót — 21/12/2026 (F7 đánh giá khoá cổng) ─────────────────────────────
# Đo 21/12: 56 thư mục PYTEST-*/TEST-* nằm cạnh hai đề tài thật trong exports/ của cây OneDrive (test tự dọn, OneDrive
# tải về lại sau lần liên kết lại 09:45 20/12). Hai chốt, cùng khuôn với chốt dữ liệu thật ở trên:
#   • canh GHI vào exports/<đề tài thật> (REAL_STUDY_DENYLIST của gate_contract) — test nào ghi/đổi tên/xoá ở đó ⇒ đỏ
#     ngay test đó. Test chỉ được dựng đề tài giả (PYTEST-*/TEST-*) hoặc làm trong thư mục tạm. Canh cả đề tài đã
#     khai mà cây này không có thư mục (23/12: hồ sơ thật ở kho riêng, cây CI không có).
#   • cuối phiên: thư mục PYTEST-*/TEST-* MỚI so với đầu phiên còn nằm trong exports/ ⇒ đỏ (test không tự dọn).
from tools import thu_muc_test_exports as _TMTE  # noqa: E402

_EXPORTS_THAT = Path(__file__).resolve().parents[1] / "exports"
_THU_MUC_TEST_DAU = frozenset(_TMTE.ten_thu_muc_test(_EXPORTS_THAT))
_CANH_DE_TAI_THAT = tuple(dang_ky(CanhGhi(d))
                          for d in _TMTE.thu_muc_de_tai_that(_EXPORTS_THAT, ca_chua_co=True))


def thu_muc_test_moi() -> list:
    """Thư mục PYTEST-*/TEST-* có trong exports/ lúc này mà đầu phiên chưa có (test để lại, không tự dọn)."""
    return sorted(set(_TMTE.ten_thu_muc_test(_EXPORTS_THAT)) - _THU_MUC_TEST_DAU)

# Hằng MODULE chốt đường dẫn ĐẦU RA ngay lúc import (không tính lại theo settings.data_dir) ⇒ phải vá riêng từng cái.
# Module chưa được import lúc fixture chạy thì không cần vá: import sau đó nó tự chốt theo thư mục tạm.
# Mã nguồn thêm một hằng kiểu này mà quên thêm dòng ở đây ⇒ chốt canh đỏ, chỉ đúng tệp bị ghi.
_HANG_CHOT_LUC_IMPORT = (
    ("app.utils.http", "_CACHE_DIR", lambda du_lieu: du_lieu / "raw" / "_http_cache"),
    ("app.social.package", "TIKTOK_DIR", lambda du_lieu: du_lieu / "tiktok"),
    ("app.social.package", "QUEUE_PATH", lambda du_lieu: du_lieu / "tiktok" / "queue.txt"),
    ("app.services.translate", "_CACHE_PATH", lambda du_lieu: du_lieu / "processed" / "_translations_vi.json"),
)

# ── Đề tài TẠM trong exports/ thật — 21/12/2026 (bác sĩ: «đừng để lỗi đồng bộ Onedrive») ─────────────────────────
# Test tạo đề tài tạm ở `REPO_ROOT/exports/<mã>` (công cụ cổng chỉ biết thư mục đó). Repo nằm trong cây OneDrive
# trên máy bác sĩ: tên CỐ ĐỊNH ⇒ lượt sau tạo lại đúng đường dẫn vừa xoá ⇒ OneDrive `HandleRecycledFile` ⇒ tự ngắt.
# Mọi đề tài tạm lấy tên qua `tests.de_tai_tam.ten_tam` (khác test hoặc khác lượt ⇒ tên khác); chốt bên dưới đánh đỏ
# đúng test tạo thư mục con của exports/ thật bằng tên cố định hoặc tên lặp trong lượt. Thư mục sót của lượt khác
# (đúng khuôn, cũ hơn 1 giờ) được dọn ngay lúc bắt đầu — chỉ xoá, tên khuôn này không bao giờ được tạo lại.
# Chi tiết: tests/de_tai_tam.py.
DTT.don_thu_muc_sot(_EXPORTS_THAT)
_CANH_TEN_TAM = DTT.dang_ky(DTT.CanhTenTam(_EXPORTS_THAT))

_KHOA_TONG_KET = pytest.StashKey[TongKet]()
_KHOA_TONG_KET_BI_MAT = pytest.StashKey[list]()
_KHOA_TEN_TAM_NGOAI = pytest.StashKey[list]()
_KHOA_THU_MUC_TEST_SOT = pytest.StashKey[list]()
_DAU_THU_MUC_TEST_SOT = ("CHỐT THƯ MỤC TEST SÓT — lượt pytest này để lại thư mục test MỚI trong exports/ (test phải "
                         "tự dọn đề tài giả nó dựng; trên cây OneDrive, thư mục sót còn bị tải về lại sau mỗi lần "
                         "OneDrive liên kết lại):")

_subprocess_run = subprocess.run


def _run_utf8_text_default(*args, **kwargs):
    """Decode subprocess text output as UTF-8 in tests.

    Many CLI scripts intentionally print Vietnamese gate messages. Windows test
    processes default to cp1252, so `text=True` would otherwise decode UTF-8
    child output incorrectly or crash. Keep this in the harness instead of
    weakening production messages to ASCII.
    """
    if (kwargs.get("text") or kwargs.get("universal_newlines")) and "encoding" not in kwargs:
        kwargs["encoding"] = "utf-8"
        kwargs.setdefault("errors", "replace")
    return _subprocess_run(*args, **kwargs)


subprocess.run = _run_utf8_text_default


@pytest.fixture(scope="session", autouse=True)
def _du_lieu_test_vao_thu_muc_tam(tmp_path_factory):
    """Cả phiên test dùng một thư mục dữ liệu TẠM thay cho `data/` của cây (raw, processed, reports, exports…).

    Trước 30/09/2026 test nào gọi `search()` ở chế độ live với `get_json` giả đều để `save_raw()` thật ghi payload
    GIẢ vào `data/raw/<nguồn>/` của chính cây đang chạy; pipeline/exporter/TikTok trong test cũng ghi sản phẩm vào đó.
    Thư mục tạm khởi đầu giống một bản checkout sạch trên CI: chỉ có phần `data/` nằm trong git (`reference/`).

    Test tự cô lập bằng `monkeypatch.setattr(settings, "data_dir", tmp_path / ...)` vẫn chạy như cũ (đè lên trong
    phạm vi test đó). Phạm vi session để fixture phạm vi module/class của các tệp test cũng được che."""
    tam = tmp_path_factory.mktemp("du-lieu-test") / "data"
    tam.mkdir()
    tham_chieu = _DU_LIEU_THAT / "reference"
    if tham_chieu.is_dir():
        shutil.copytree(tham_chieu, tam / "reference")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(settings, "data_dir", tam)
        settings.ensure_dirs()
        (tam / "raw" / "_http_cache").mkdir(parents=True, exist_ok=True)
        for ten_module, ten_hang, tinh in _HANG_CHOT_LUC_IMPORT:
            module = sys.modules.get(ten_module)
            if module is not None:
                mp.setattr(module, ten_hang, tinh(tam))
        yield tam


@pytest.fixture(scope="session", autouse=True)
def _db():
    init_db()
    yield


@pytest.fixture(autouse=True)
def _khoa_ky_gia_tung_test(tmp_path_factory, monkeypatch):
    """Mỗi test một khoá ký GIẢ mới (EBM_GATE_KEY_PATH), trong thư mục tạm riêng — KHÔNG phải tmp_path của test, để
    test liệt kê tmp_path của mình không thấy tệp lạ.

    Khoá vai trò `<khoá>_<NHÓM>` và khoá Ed25519 mà gate_contract tìm CẠNH khoá giả nên test nào tạo chúng thì tạo trong
    thư mục riêng này, không lây sang test sau. Test tự đặt khoá khác (monkeypatch.setenv trong thân test hoặc trong
    fixture của nó) vẫn thắng vì chạy SAU fixture này. Fixture phạm vi rộng hơn đã tự đặt một giá trị khác khoá mặc định
    của phiên thì để nguyên; biến bị xoá mất (một test trước `del os.environ[...]`) thì đặt lại."""
    hien_tai = os.environ.get(KHOA_ENV)
    if hien_tai and hien_tai != str(KHOA_GIA_PHIEN):
        yield
        return
    monkeypatch.setenv(KHOA_ENV, str(CBM.tao_khoa_gia(tmp_path_factory.mktemp("khoa-gia"))))
    yield


@pytest.fixture(autouse=True)
def _cau_dao_dich_may_sach(monkeypatch):
    """Cầu dao dịch máy (app/services/translate.py, 27/10/2026) là trạng thái cấp tiến trình + tệp mốc trong
    processed/: một test làm ngắt (vd gọi dịch thật bị Google chặn) không được lan sang test sau — đo 27/10/2026, lượt
    pytest đầy đủ làm đỏ test dịch đi qua nhánh gọi mạng giả vì cầu dao đã ngắt từ test trước."""
    try:
        (settings.processed_dir / "_translate_tam_ngung.json").unlink()
    except OSError:
        pass
    module = sys.modules.get("app.services.translate")
    if module is not None:
        monkeypatch.setattr(module, "_tam_ngung_trong_tien_trinh", 0.0)
    yield


@pytest.fixture(autouse=True)
def _chot_bo_may_cach_ly(request, monkeypatch):
    """CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — tools/toan_ven_bo_may.py) đo TRẠNG THÁI MÁY: repo gốc +
    sync_safety_check, cây git = HEAD = origin. Trong pytest không có trạng thái máy nào đáng đo — worktree PR
    và CI không có repo gốc (⇒ «không đo được» ⇒ chặn), cây đang sửa luôn có tệp chưa commit. Nhiều test ký/khoá
    vào đề tài tạm NẰM TRONG repo (`REPO_ROOT/exports/<đề-tài-test>`), kể cả qua TIẾN TRÌNH CON, nên chốt áp
    dụng và chặn đúng luật — nhưng các test đó kiểm luật KHÁC. Cách ly bằng biến môi trường (tiến trình con kế
    thừa), chỉ hiệu lực khi đồng thời dưới pytest (`toan_ven_bo_may.cach_ly_kiem_thu`); test mang marker
    `chot_bo_may_that` (bộ test của chính chốt) đo thật."""
    if request.node.get_closest_marker("chot_bo_may_that"):
        monkeypatch.delenv("EBM_CHOT_BO_MAY_CACH_LY", raising=False)
    else:
        monkeypatch.setenv("EBM_CHOT_BO_MAY_CACH_LY", "1")
    yield


# ── Chia mảnh CI — 13/12/2026 (bác sĩ: «Đồng ý chia làn Windows CI thành 3 mảnh chạy song song») ─────────────────
# EBM_CI_SHARD="k/N" ⇒ chỉ giữ các TỆP test thuộc mảnh k; vắng/rỗng ⇒ chạy đủ bộ (Ubuntu, máy bác sĩ). Giá trị sai ⇒
# dừng ngay ở bước thu thập. Mỗi mảnh ghi results/chia_manh_ci.json để job ci-ok kiểm «mỗi tệp đúng một mảnh».
# Biến được LẤY RA khỏi môi trường ngay lúc khởi động: ~10 tệp test tự gọi `python -m pytest` con — con thừa hưởng biến
# sẽ chỉ chạy một phần bộ test nó định chạy (mảnh rỗng ⇒ lỗi) và ghi đè chia_manh_ci.json của mảnh cha.
_CHIA_MANH_CI: dict = {}


def pytest_configure(config):
    _CHIA_MANH_CI["chuoi"] = os.environ.pop("EBM_CI_SHARD", "")
    _CHIA_MANH_CI["thu_muc"] = Path(os.environ.get("RESULTS_DIR") or "results").resolve()


def pytest_collection_modifyitems(session, config, items):
    chuoi = _CHIA_MANH_CI.get("chuoi", "")
    if not chuoi.strip():
        return
    from tools import chia_manh_ci as CMC

    try:
        CMC.loc_items(config, items, chuoi, _CHIA_MANH_CI["thu_muc"])
    except ValueError as e:
        raise pytest.UsageError(f"chia mảnh CI: {e}") from e


# ── Chốt canh thư mục dữ liệu thật + thư mục bí mật thật: nối vào vòng đời của pytest ─
def pytest_runtest_logstart(nodeid, location):
    for canh in (*cac_canh(), *CBM.cac_canh(), *DTT.cac_canh()):
        canh.test_dang_chay = nodeid


def pytest_runtest_logfinish(nodeid, location):
    for canh in (*cac_canh(), *CBM.cac_canh(), *DTT.cac_canh()):
        canh.test_dang_chay = NGOAI_TEST


_DAU_DU_LIEU_THAT = "CHỐT CANH DỮ LIỆU THẬT — test này đã ghi/đổi tên/xoá tệp trong thư mục dữ liệu thật của cây:"
_DUOI_DU_LIEU_THAT = (
    "Bộ test chỉ được ghi vào thư mục tạm mà tests/conftest.py đã trỏ `settings.data_dir` sang. Test (hoặc mã nó",
    "gọi) đang đi vòng: đặt lại settings.data_dir về thư mục thật, dùng một hằng module chốt đường dẫn lúc import",
    "(thêm vào _HANG_CHOT_LUC_IMPORT), hoặc đường dẫn viết cứng. Chi tiết: tests/canh_ghi_du_lieu_that.py.",
)
_DAU_BI_MAT_THAT = ("CHỐT CANH BÍ MẬT THẬT — test này đã chạm thư mục khoá thật của máy (thao tác đã bị CHẶN, khoá "
                    "không bị đọc):")
_DUOI_BI_MAT_THAT = (
    f"Bộ test chỉ được dùng khoá GIẢ mà tests/conftest.py đặt ở {KHOA_ENV}. Test (hoặc mã nó gọi) đang đi vòng:",
    f"xoá/bỏ qua {KHOA_ENV}, dựng `env=` cho tiến trình con mà bỏ biến đó, đường dẫn viết cứng",
    "`Path.home() / \".ebm-secrets\"`, hoặc một hằng module chốt đường dẫn đó lúc import.",
    "Chi tiết: tests/canh_bi_mat_that.py.",
)
_DAU_TEN_TAM = ("CHỐT ĐỀ TÀI TẠM TRONG exports/ THẬT — test này tạo thư mục đề tài trong exports/ của cây bằng "
                "tên sẽ bị tạo LẠI ở lượt sau hoặc ngay trong lượt này (OneDrive coi là tệp tái chế ⇒ tự ngắt "
                "đồng bộ):")
_DUOI_TEN_TAM = (
    "Lấy tên đề tài tạm qua `from tests.de_tai_tam import ten_tam` — `study = ten_tam(\"PYTEST-…\")` NGAY TRONG",
    "thân test hoặc fixture phạm vi test (cùng test + cùng gốc ⇒ cùng tên), không ở hằng mức module dùng chung;",
    "hoặc tạo đề tài trong tmp_path nếu công cụ nhận được thư mục gốc khác. Chi tiết: tests/de_tai_tam.py.",
)


def _thong_diep_ten_tam(vi_pham) -> str:
    dong = [f"  {v.ten} — {v.ly_do}" for v in vi_pham[:20]]
    if len(vi_pham) > 20:
        dong.append(f"  … và {len(vi_pham) - 20} thư mục nữa")
    return "\n".join([_DAU_TEN_TAM, *dong, *_DUOI_TEN_TAM])


def _thong_diep_vi_pham(cac, nodeid, dau, duoi):
    """Thông điệp đỏ cho các vi phạm của test `nodeid` ở nhóm chốt `cac` (None nếu không có)."""
    dong = []
    for canh in cac:
        cua_test = canh.rut_cua_test(nodeid)
        if cua_test:
            dong.append(f"  {canh.goc}")
            dong.extend(dong_vi_pham(cua_test, kem_test=False))
    return "\n".join([dau, *dong, *duoi]) if dong else None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Test nào ghi vào thư mục dữ liệu được canh, hoặc chạm thư mục bí mật thật, thì ĐỎ ngay ở chính test đó (báo cáo
    teardown: mọi finalizer đã chạy xong)."""
    ket_qua = yield
    if call.when != "teardown":
        return
    cac_muc = []   # (tên mục, thông điệp)
    for ten, cac, dau, duoi in (
        ("chốt canh dữ liệu thật", cac_canh(), _DAU_DU_LIEU_THAT, _DUOI_DU_LIEU_THAT),
        ("chốt canh bí mật thật", CBM.cac_canh(), _DAU_BI_MAT_THAT, _DUOI_BI_MAT_THAT),
    ):
        thong_diep = _thong_diep_vi_pham(cac, item.nodeid, dau, duoi)
        if thong_diep:
            cac_muc.append((ten, thong_diep))
    ten_tam_sai = [v for canh in DTT.cac_canh() for v in canh.rut_cua_test(item.nodeid)]
    if ten_tam_sai:
        cac_muc.append(("chốt đề tài tạm trong exports/ thật", _thong_diep_ten_tam(ten_tam_sai)))
    if not cac_muc:
        return
    bao_cao = ket_qua.get_result()
    if bao_cao.passed:
        bao_cao.outcome = "failed"
        bao_cao.longrepr = "\n\n".join(thong_diep for _ten, thong_diep in cac_muc)
    else:
        bao_cao.sections.extend(cac_muc)


def pytest_sessionfinish(session, exitstatus):
    """Cuối phiên: phần ghi/chạm chưa test nào nhận + so danh sách tệp đầu↔cuối phiên ⇒ đỏ thì ép mã thoát khác 0."""
    tk = tong_ket(cac_canh(), nghiem=OFFLINE_CI)
    session.config.stash[_KHOA_TONG_KET] = tk
    do_bi_mat = CBM.tong_ket(CBM.cac_canh())
    session.config.stash[_KHOA_TONG_KET_BI_MAT] = do_bi_mat
    # Đề tài tạm tạo NGOÀI mọi test (lúc import/thu thập, fixture phạm vi module trở lên) không quy được cho test nào.
    ten_tam_ngoai = [v for canh in DTT.cac_canh() for v in canh.rut_tat_ca()]
    do_ten_tam = _thong_diep_ten_tam(ten_tam_ngoai).split("\n") if ten_tam_ngoai else []
    session.config.stash[_KHOA_TEN_TAM_NGOAI] = do_ten_tam
    sot = thu_muc_test_moi()
    session.config.stash[_KHOA_THU_MUC_TEST_SOT] = sot
    if not (tk.do or do_bi_mat or do_ten_tam or sot):
        return
    if session.exitstatus == pytest.ExitCode.OK:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
    if session.config.option.no_summary:  # --no-summary tắt mục tổng kết bên dưới: vẫn phải nói vì sao đỏ
        if tk.do:
            print("\n".join(["CHỐT CANH THƯ MỤC DỮ LIỆU THẬT — LỖI:", *tk.do]), file=sys.stderr)
        if do_bi_mat:
            print("\n".join(["CHỐT CANH THƯ MỤC BÍ MẬT THẬT — LỖI:", *do_bi_mat]), file=sys.stderr)
        if do_ten_tam:
            print("\n".join(["CHỐT ĐỀ TÀI TẠM (ngoài mọi test) — LỖI:", *do_ten_tam]), file=sys.stderr)
        if sot:
            print("\n".join([_DAU_THU_MUC_TEST_SOT, *(f"  • {t}" for t in sot)]), file=sys.stderr)


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    tk = config.stash.get(_KHOA_TONG_KET, None)
    if tk is not None and (tk.do or tk.ghi_chu):
        terminalreporter.section("chốt canh thư mục dữ liệu thật", sep="=", red=bool(tk.do), yellow=not tk.do,
                                 bold=True)
        for dong in tk.do:
            terminalreporter.write_line(dong, red=True)
        for dong in tk.ghi_chu:
            terminalreporter.write_line(dong, yellow=True)
    do_bi_mat = config.stash.get(_KHOA_TONG_KET_BI_MAT, None)
    if do_bi_mat:
        terminalreporter.section("chốt canh thư mục bí mật thật", sep="=", red=True, bold=True)
        for dong in do_bi_mat:
            terminalreporter.write_line(dong, red=True)
    do_ten_tam = config.stash.get(_KHOA_TEN_TAM_NGOAI, None)
    if do_ten_tam:
        terminalreporter.section("chốt đề tài tạm trong exports/ thật (ngoài mọi test)", sep="=", red=True, bold=True)
        for dong in do_ten_tam:
            terminalreporter.write_line(dong, red=True)
    sot = config.stash.get(_KHOA_THU_MUC_TEST_SOT, None)
    if sot:
        terminalreporter.section("chốt thư mục test sót trong exports/", sep="=", red=True, bold=True)
        terminalreporter.write_line(_DAU_THU_MUC_TEST_SOT, red=True)
        for t in sot:
            terminalreporter.write_line(f"  • {t}", red=True)
