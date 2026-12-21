"""Sổ cái Cổng B (EBM_MASTER/AUDIT_LOG.jsonl): chuỗi băm + con dấu + mốc chuyển tiếp — sửa tay ⇒ 🔴, chưa đo ⇒ ⚪ (F9).

Hub giả trong tmp_path; khoá ký GIẢ do conftest đặt (EBM_GATE_KEY_PATH) — không đụng hub thật hay khoá thật.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import so_cong_b as SB  # noqa: E402

DONG_CU = [
    {"log_id": "AL-2026-000001", "timestamp_utc": "2026-06-28T00:00:00Z", "event_type": "SYSTEM_INITIALIZATION",
     "actor": "khởi tạo", "description": "dòng cũ 1"},
    {"log_id": "AL-2026-000002", "timestamp_utc": "2026-07-06T01:00:00Z", "event_type": "DASHBOARD_INGEST",
     "actor": "ingest_dashboard.py", "description": "nạp 3 thẻ"},
    {"log_id": "AL-2026-000003", "timestamp_utc": "2026-07-07T01:00:00Z", "event_type": "LEDGER_DROP_BATCH",
     "actor": "manage_ledger.py drop-nhieu", "description": "loại 1 thẻ"},
]


def _hub(tmp_path: Path, crlf: bool = False) -> Path:
    hub = tmp_path / "EBM_MASTER"
    hub.mkdir()
    nl = "\r\n" if crlf else "\n"
    (hub / SB.TEN_SO).write_bytes("".join(json.dumps(d, ensure_ascii=False) + nl for d in DONG_CU).encode("utf-8"))
    return hub


def _su_kien(n: int) -> dict:
    return {"log_id": "AL-2026-%06d" % (100 + n), "timestamp_utc": "2026-12-21T0%d:00:00Z" % n,
            "event_type": "CONG_B_QUYET_DINH", "actor": "manage_ledger.py apply",
            "description": "EVID-%03d: decision consider → apply" % n}


def _hub_co_chuoi(tmp_path: Path, so_ban_ghi: int = 3) -> Path:
    hub = _hub(tmp_path)
    assert SB.dung_moc(hub, ap_dung=True)["ok"]
    for i in range(1, so_ban_ghi + 1):
        kq = SB.noi_them(hub, _su_kien(i))
        assert kq["chuoi"] and kq["niem_phong"], kq
    return hub


def _dong(hub: Path) -> list[bytes]:
    return (hub / SB.TEN_SO).read_bytes().split(b"\n")


def _ghi_dong(hub: Path, dong: list[bytes]) -> None:
    (hub / SB.TEN_SO).write_bytes(b"\n".join(dong))


def _sua_json(hub: Path, chi_so: int, ham) -> None:
    dong = _dong(hub)
    obj = json.loads(dong[chi_so])
    ham(obj)
    dong[chi_so] = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    _ghi_dong(hub, dong)


# ───────────── chưa đo được ⇒ ⚪, không bao giờ xanh ─────────────

def test_khong_thay_so_la_chua_do(tmp_path):
    kq = SB.kiem(tmp_path / "khong-co")
    assert kq["muc"] == SB.CHUA_DO and kq["ma"] == ["KHONG_THAY_SO"]


def test_so_cu_chua_co_moc_la_chua_do(tmp_path):
    kq = SB.kiem(_hub(tmp_path))
    assert kq["muc"] == SB.CHUA_DO and kq["ma"] == ["CHUA_CO_MOC"]


def test_khong_co_khoa_la_chua_do_khong_xanh(tmp_path, monkeypatch):
    hub = _hub_co_chuoi(tmp_path)
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(tmp_path / "khong-co-khoa"))
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.CHUA_DO and kq["ma"] == ["KHONG_CO_KHOA"]


def test_cli_ma_thoat(tmp_path, capsys):
    hub = _hub(tmp_path)
    assert SB.main(["kiem", "--hub", str(hub)]) == 2
    assert SB.main(["moc-chuyen-tiep", "--hub", str(hub)]) == 0          # chạy khô
    assert SB.kiem(hub)["ma"] == ["CHUA_CO_MOC"]                          # chạy khô không ghi gì
    assert SB.main(["moc-chuyen-tiep", "--hub", str(hub), "--ap-dung"]) == 0
    assert SB.main(["kiem", "--hub", str(hub)]) == 0
    _sua_json(hub, 3, lambda o: o.update(description="sửa tay"))
    assert SB.main(["kiem", "--hub", str(hub)]) == 1
    capsys.readouterr()
    assert SB.main(["kiem", "--hub", str(hub), "--json"]) == 1
    kq = json.loads(capsys.readouterr().out)
    assert kq["muc"] == SB.DO and "NOI_DUNG_LECH" in kq["ma"] and "_chuoi" not in kq
    assert SB.main(["khong-co-lenh"]) == 3


# ───────────── mốc chuyển tiếp + ghi có chuỗi ⇒ xanh ─────────────

def test_moc_khong_sua_dong_cu_va_xanh(tmp_path):
    hub = _hub(tmp_path, crlf=True)
    cu = (hub / SB.TEN_SO).read_bytes()
    kq = SB.dung_moc(hub, ap_dung=True)
    assert kq["ok"], kq
    moc = kq["ban_ghi"]
    assert moc["event_type"] == SB.SU_KIEN_MOC and moc["so_dong_cu"] == 3
    assert moc["bam_phan_cu"] == hashlib.sha256(cu).hexdigest()
    assert moc["prev_hash"] == "GENESIS" and moc["log_id"].endswith("-000004")
    assert (hub / SB.TEN_SO).read_bytes().startswith(cu)                 # dòng cũ nguyên byte
    assert SB.duong_dan_dau(hub).is_file()
    for i in (1, 2):
        SB.noi_them(hub, _su_kien(i))
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.XANH and kq["so_ban_ghi_chuoi"] == 3 and kq["dau_phu"] == 3, kq
    assert (hub / SB.TEN_SO).read_bytes().startswith(cu)


def test_moc_tu_choi_lan_hai_va_khi_khong_co_khoa(tmp_path, monkeypatch):
    hub = _hub(tmp_path)
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(tmp_path / "khong-co-khoa"))
    kq = SB.dung_moc(hub, ap_dung=True)
    assert not kq["ok"] and not kq["ghi"] and "khoá" in kq["ly_do"]
    monkeypatch.undo()
    (tmp_path / "b").mkdir()
    hub2 = _hub_co_chuoi(tmp_path / "b", 1)
    kq = SB.dung_moc(hub2, ap_dung=True)
    assert not kq["ok"] and not kq["ghi"] and "đã có mốc" in kq["ly_do"]


def test_noi_them_truoc_moc_ghi_khong_chuoi(tmp_path):
    hub = _hub(tmp_path)
    kq = SB.noi_them(hub, _su_kien(1))
    assert kq["ghi"] and not kq["chuoi"]
    assert SB.kiem(hub)["ma"] == ["CHUA_CO_MOC"]
    assert SB.dung_moc(hub, ap_dung=True)["ok"]                            # mốc phủ cả dòng vừa nối
    assert SB.kiem(hub)["muc"] == SB.XANH


def test_duoi_chua_niem_phong_roi_niem_phong_lai(tmp_path, monkeypatch):
    hub = _hub_co_chuoi(tmp_path, 1)
    khoa = os.environ["EBM_GATE_KEY_PATH"]
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(tmp_path / "khong-co-khoa"))
    kq = SB.noi_them(hub, _su_kien(2))
    assert kq["chuoi"] and not kq["niem_phong"]
    monkeypatch.setenv("EBM_GATE_KEY_PATH", khoa)
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.CHUA_DO and kq["ma"] == ["DUOI_CHUA_NIEM_PHONG"]
    assert SB.noi_them(hub, _su_kien(3))["niem_phong"]
    assert SB.kiem(hub)["muc"] == SB.XANH


# ───────────── sửa tay sổ ⇒ 🔴 đúng chỗ ─────────────

def test_sua_noi_dung_ban_ghi_chuoi_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    _sua_json(hub, 5, lambda o: o.update(description="EVID-002: decision consider → notyet"))
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and "NOI_DUNG_LECH" in kq["ma"], kq
    assert any("dòng 6" in x for x in kq["ly_do"])


def test_sua_roi_tinh_lai_bam_toan_bo_van_do_vi_con_dau(tmp_path):
    """Kẻ biết công thức: sửa bản ghi giữa sổ rồi tính lại evidence_hash + prev_hash cho MỌI dòng sau ⇒ chuỗi liền
    nhưng vân tay đuôi đổi ⇒ con dấu không khớp."""
    hub = _hub_co_chuoi(tmp_path)
    dong = _dong(hub)
    chuoi = [json.loads(d) for d in dong[3:] if d.strip()]
    chuoi[2]["description"] = "EVID-002: decision consider → notyet"
    moi, truoc = [], None
    for rec in chuoi:
        rec = SB.gan_chuoi(rec, truoc)
        moi.append(json.dumps(rec, ensure_ascii=False).encode("utf-8"))
        truoc = rec
    _ghi_dong(hub, dong[:3] + moi + [b""])
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["DAU_KHONG_KHOP"], kq


def test_xoa_dong_giua_la_dut_xich(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    dong = _dong(hub)
    del dong[5]
    _ghi_dong(hub, dong)
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and "DUT_XICH" in kq["ma"], kq


def test_cat_duoi_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    dong = [d for d in _dong(hub) if d.strip()]
    _ghi_dong(hub, dong[:-1] + [b""])
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["CAT_DUOI"], kq


def test_xoa_con_dau_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    SB.duong_dan_dau(hub).unlink()
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["THIEU_DAU"], kq


def test_con_dau_hong_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    SB.duong_dan_dau(hub).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert SB.kiem(hub)["ma"] == ["DAU_HONG"]


def test_con_dau_ky_bang_khoa_khac_la_do(tmp_path, monkeypatch):
    hub = _hub_co_chuoi(tmp_path)
    khoa_khac = tmp_path / "khoa-khac"
    khoa_khac.write_text("f" * 64, encoding="utf-8", newline="\n")
    khoa_goc = os.environ["EBM_GATE_KEY_PATH"]
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(khoa_khac))
    pt = SB._phan_tich(hub)
    assert SB.GC.write_ledger_seal(SB.STUDY, pt["_chuoi"], repo_root=hub / SB.THU_MUC_DAU)
    monkeypatch.setenv("EBM_GATE_KEY_PATH", khoa_goc)
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["DAU_KHONG_KHOP"], kq


def test_sua_mot_byte_phan_cu_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    raw = (hub / SB.TEN_SO).read_bytes()
    (hub / SB.TEN_SO).write_bytes(raw.replace("nạp 3 thẻ".encode(), "nạp 4 thẻ".encode(), 1))
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["PHAN_CU_LECH"], kq


def test_xoa_dong_cu_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    dong = _dong(hub)
    del dong[1]
    _ghi_dong(hub, dong)
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and set(kq["ma"]) == {"PHAN_CU_LECH"}, kq


def test_them_dong_tay_khong_chuoi_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    with open(hub / SB.TEN_SO, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(_su_kien(9), ensure_ascii=False) + "\n")
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["THIEU_CHUOI"], kq


def test_dong_rac_sau_moc_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    with open(hub / SB.TEN_SO, "ab") as f:
        f.write(b"{khong-phai-json\n")
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["KHONG_PHAI_JSON"], kq


def test_hai_moc_va_mat_moc_la_do(tmp_path):
    hub = _hub_co_chuoi(tmp_path, 1)
    dong = _dong(hub)
    _ghi_dong(hub, dong[:4] + [dong[3]] + dong[4:])
    assert SB.kiem(hub)["ma"] == ["NHIEU_MOC"]
    (tmp_path / "b").mkdir()
    hub2 = _hub_co_chuoi(tmp_path / "b", 1)
    dong = _dong(hub2)
    del dong[3]
    _ghi_dong(hub2, dong)
    kq = SB.kiem(hub2)
    assert kq["muc"] == SB.DO and kq["ma"] == ["MAT_MOC"], kq
    assert not SB.dung_moc(hub2, ap_dung=True)["ok"]                      # không dựng mốc đè lên sổ bị sửa


def test_noi_them_tren_so_do_khong_niem_phong_lai(tmp_path):
    hub = _hub_co_chuoi(tmp_path)
    _sua_json(hub, 4, lambda o: o.update(actor="ai đó"))
    dau_truoc = SB.duong_dan_dau(hub).read_bytes()
    kq = SB.noi_them(hub, _su_kien(4))
    assert kq["ghi"] and kq["chuoi"] and not kq["niem_phong"] and "KHÔNG niêm phong" in kq["canh_bao"]
    assert SB.duong_dan_dau(hub).read_bytes() == dau_truoc                # con dấu giữ dấu vết
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and "NOI_DUNG_LECH" in kq["ma"], kq


@pytest.mark.parametrize("study_khac", ["hai-long-benh-nhan-C1a-BVQY175"])
def test_con_dau_cong_b_khong_dung_lai_cho_de_tai(tmp_path, study_khac):
    """Con dấu ký trên tên «CONG-B-LAM-SANG»: đem chép làm con dấu của một đề tài thì xác minh trượt."""
    hub = _hub_co_chuoi(tmp_path, 1)
    chuoi = SB._phan_tich(hub)["_chuoi"]
    dich = SB.GC.ledger_seal_path(study_khac, tmp_path / "goc")
    dich.parent.mkdir(parents=True)
    dich.write_bytes(SB.duong_dan_dau(hub).read_bytes())
    ok, _ly_do = SB.GC.verify_ledger_seal(study_khac, chuoi, repo_root=tmp_path / "goc")
    assert not ok


def test_va_prev_hash_dong_ke_van_do(tmp_path):
    """Sửa bản ghi giữa sổ, tính lại evidence_hash của CHÍNH nó rồi chỉ chép prev_hash mới vào dòng kế (dòng cuối) ⇒
    vẫn 🔴: prev_hash nằm trong evidence_hash nên dòng kế lệch nội dung (nếu prev_hash nằm ngoài, đuôi không đổi và
    con dấu vẫn khớp — sửa tay lọt)."""
    hub = _hub_co_chuoi(tmp_path, 2)
    dong = _dong(hub)
    giua = json.loads(dong[4])
    giua["description"] = "EVID-001: decision consider → notyet"
    giua["evidence_hash"] = SB.bam_noi_dung(giua)
    cuoi = json.loads(dong[5])
    cuoi["prev_hash"] = SB.GC.chain_prev_hash(giua)
    dong[4] = json.dumps(giua, ensure_ascii=False).encode("utf-8")
    dong[5] = json.dumps(cuoi, ensure_ascii=False).encode("utf-8")
    _ghi_dong(hub, dong)
    kq = SB.kiem(hub)
    assert kq["muc"] == SB.DO and kq["ma"] == ["NOI_DUNG_LECH"], kq


def test_moc_tu_choi_khi_con_con_dau(tmp_path):
    """Gỡ mốc + mọi dòng chuỗi cho sổ «trở về đời cũ» rồi dựng mốc mới ⇒ từ chối vì con dấu cũ còn đó."""
    hub = _hub_co_chuoi(tmp_path, 1)
    _ghi_dong(hub, _dong(hub)[:3] + [b""])
    assert SB.kiem(hub)["ma"] == ["CHUA_CO_MOC"]
    kq = SB.dung_moc(hub, ap_dung=True)
    assert not kq["ok"] and not kq["ghi"] and "con dấu" in kq["ly_do"], kq
