"""Hồi quy CAPA-20261212-01: email «[EBM Alert]» đi 5 lần trong một buổi sáng 12/12/2026.

NGUYÊN NHÂN GỐC (phía bản tin): lưới tự phóng chạy lại lượt tuần nhiều lần; mỗi lượt live PASS
gọi `notify_high_priority_new()` và hàm này KHÔNG nhớ đã gửi gì ⇒ cùng một bản tin đi lại mỗi
lần. Hướng khắc phục bác sĩ đề xuất (nguyên văn): «Thêm sổ đã gửi (ngày + băm danh sách id mục)
và bỏ gửi khi trùng, trừ force=True; có test.»

BẢN VÁ: sổ `alert_da_gui.jsonl` dưới `settings.processed_dir`; khoá = ngày địa phương + cửa sổ
ngày + băm tập id mục ưu tiên cao. Trùng khoá ⇒ status «da_gui_hom_nay», không gửi. Chỉ ghi sổ
khi đã gửi thành công. Không đọc được sổ ⇒ CHẶN (fail-closed). Lỗi ghi sổ hiện trong kết quả.

Kiểm đột biến: mảnh `config/dot_bien/capa-ban-tin-da-gui-20261212.json` (mã CBT-*).
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pytest  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import session_scope  # noqa: E402
from app.models import EvidenceItem, PipelineRun  # noqa: E402
from app.services import notify as notify_mod  # noqa: E402


@pytest.fixture()
def db_tam(monkeypatch, tmp_path):
    """DB SQLite + thư mục dữ liệu tạm RIÊNG cho từng test (sổ đã gửi cũng riêng)."""
    import app.database as db_mod
    from app.database import init_db

    monkeypatch.setattr(db_mod, "_engine", None, raising=False)
    monkeypatch.setattr(db_mod, "_SessionLocal", None, raising=False)
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{tmp_path / 'alert.db'}")
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    settings.ensure_dirs()
    init_db()
    yield
    monkeypatch.setattr(db_mod, "_engine", None, raising=False)
    monkeypatch.setattr(db_mod, "_SessionLocal", None, raising=False)


@pytest.fixture()
def bat_gui(monkeypatch):
    """Thay send_email/send_webhook bằng hàm ghi lại (không gửi thật); trả 'sent'."""
    da_gui: list = []

    def _email(subject, body_md, body_html=None, attachments=None):
        da_gui.append(("email", subject))
        return {"status": "sent"}

    def _webhook(text, payload_extra=None):
        da_gui.append(("webhook", text[:40]))
        return {"status": "sent"}

    monkeypatch.setattr(notify_mod, "send_email", _email)
    monkeypatch.setattr(notify_mod, "send_webhook", _webhook)
    return da_gui


def _chen_luot_live_pass() -> int:
    moc = datetime.now(timezone.utc) - timedelta(minutes=1)
    with session_scope() as s:
        run = PipelineRun(mode="live", status="ok", started_at=moc, finished_at=moc,
                          stats={"source_health": {"status": "PASS"}})
        s.add(run)
        s.flush()
        return run.id


def _chen_guideline(run_id: int, title: str) -> int:
    with session_scope() as s:
        it = EvidenceItem(source="feed_test", source_type="guideline", title=title,
                          study_type="guideline", is_primary_record=True, is_mock=False,
                          first_seen_run_id=run_id, last_run_id=run_id,
                          classification="need_full_text", reliability_tier="B")
        s.add(it)
        s.flush()
        return it.id


def _so_email(bat_gui) -> int:
    return sum(1 for kenh, _ in bat_gui if kenh == "email")


def _doc_so() -> list:
    so = notify_mod.duong_dan_so_da_gui()
    if not so.exists():
        return []
    return [json.loads(d) for d in so.read_text(encoding="utf-8").splitlines() if d.strip()]


# ---------------------------------------------------------------------------
# ★ Kịch bản sự cố: gọi lại nhiều lần cùng ngày, cùng nội dung ⇒ chỉ gửi MỘT lần
# ---------------------------------------------------------------------------

def test_goi_nhieu_lan_cung_ngay_chi_gui_mot_lan(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới ưu tiên cao")

    lan_dau = notify_mod.notify_high_priority_new(days=7)
    assert lan_dau["status"] == "sent", lan_dau
    for _ in range(4):  # 12/12: thêm 4 lượt tự phóng cùng nội dung ⇒ 4 email thừa
        lai = notify_mod.notify_high_priority_new(days=7)
        assert lai["status"] == "da_gui_hom_nay", lai
        assert lai["email"]["status"] == "skipped" and lai["webhook"]["status"] == "skipped"
    assert _so_email(bat_gui) == 1, bat_gui
    assert len(_doc_so()) == 1


def test_force_van_gui_lai_va_ghi_so(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "sent"
    lai = notify_mod.notify_high_priority_new(days=7, force=True)
    assert lai["status"] == "sent", lai
    assert _so_email(bat_gui) == 2
    so = _doc_so()
    assert [b["force"] for b in so] == [False, True]


def test_co_muc_moi_thi_gui_lai(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline thứ nhất")
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "sent"
    _chen_guideline(run, "Guideline thứ hai vừa xuất hiện")
    lai = notify_mod.notify_high_priority_new(days=7)
    assert lai["status"] == "sent", lai
    assert _so_email(bat_gui) == 2


def test_ngay_moi_thi_gui_lai(db_tam, bat_gui, monkeypatch):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    monkeypatch.setattr(notify_mod, "_hom_nay", lambda: date(2026, 12, 12))
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "sent"
    monkeypatch.setattr(notify_mod, "_hom_nay", lambda: date(2026, 12, 13))
    lai = notify_mod.notify_high_priority_new(days=7)
    assert lai["status"] == "sent", lai
    assert _so_email(bat_gui) == 2


def test_cua_so_khac_thi_gui_lai(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "sent"
    lai = notify_mod.notify_high_priority_new(days=30)
    assert lai["status"] == "sent", lai


def test_gui_hong_khong_ghi_so_lan_sau_thu_lai(db_tam, monkeypatch):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    lan_thu: list = []

    def _hong(*a, **k):
        lan_thu.append(1)
        return {"status": "error", "error": "smtp tạm hỏng"}

    monkeypatch.setattr(notify_mod, "send_email", _hong)
    monkeypatch.setattr(notify_mod, "send_webhook", lambda *a, **k: {"status": "skipped"})
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "not_delivered"
    assert _doc_so() == []
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "not_delivered"
    assert len(lan_thu) == 2, "gửi hỏng thì lượt sau phải được thử lại"


# ---------------------------------------------------------------------------
# Khoá bản tin và sổ
# ---------------------------------------------------------------------------

def test_khoa_khong_phu_thuoc_thu_tu_va_trung_lap(monkeypatch):
    monkeypatch.setattr(notify_mod, "_hom_nay", lambda: date(2026, 12, 12))
    a = notify_mod.khoa_ban_tin(7, [{"id": 3}, {"id": 1}, {"id": 2}])
    b = notify_mod.khoa_ban_tin(7, [{"id": 2}, {"id": 3}, {"id": 1}, {"id": 3}])
    assert a == b and a["so_muc"] == 3 and a["ngay"] == "2026-12-12"
    assert notify_mod.khoa_ban_tin(7, [{"id": 1}, {"id": 2}])["bam"] != a["bam"]


def test_so_nam_duoi_processed_dir(db_tam):
    assert notify_mod.duong_dan_so_da_gui().parent == Path(settings.processed_dir)


def test_dong_hong_trong_so_khong_chan_gui(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    so = notify_mod.duong_dan_so_da_gui()
    so.parent.mkdir(parents=True, exist_ok=True)
    so.write_text("{dong hong\n" + json.dumps({"ngay": "2020-01-01", "days": 7, "bam": "x"})
                  + "\n", encoding="utf-8", newline="\n")
    assert notify_mod.notify_high_priority_new(days=7)["status"] == "sent"


def test_khong_doc_duoc_so_thi_chan(db_tam, bat_gui):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    so = notify_mod.duong_dan_so_da_gui()
    so.mkdir(parents=True)  # sổ là THƯ MỤC ⇒ mở để đọc ném OSError
    res = notify_mod.notify_high_priority_new(days=7)
    assert res["status"] == "blocked", res
    assert res["reason"].startswith("khong_doc_duoc_so_da_gui")
    assert bat_gui == []


def test_loi_ghi_so_hien_trong_ket_qua(db_tam, bat_gui, monkeypatch, tmp_path):
    run = _chen_luot_live_pass()
    _chen_guideline(run, "Guideline mới")
    vat_can = tmp_path / "vat-can"
    vat_can.write_text("không phải thư mục", encoding="utf-8", newline="\n")
    monkeypatch.setattr(notify_mod, "duong_dan_so_da_gui",
                        lambda: vat_can / "alert_da_gui.jsonl")
    res = notify_mod.notify_high_priority_new(days=7)
    assert res["status"] == "sent"
    assert res["so_da_gui"]["status"] == "error", res
