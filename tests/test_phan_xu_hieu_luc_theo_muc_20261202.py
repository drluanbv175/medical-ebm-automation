"""Phân xử/nhãn kiểm máy chỉ còn hiệu lực với ĐÚNG lượt báo cáo nó nói tới (02/12/2026).

Ca thật 02/12/2026: lượt A12 của BTM và C1a chạy lại lúc 19:48/19:58 (sau khi đề cương đổi). Agent ghi phân xử cho
PHẢN BIỆN MÁY lúc 20:0x. `ghi_phan_xu` từng chỉ lưu mã băm ở CẤP TỆP và đóng lại mã băm của MỌI loại báo cáo mỗi lần
ghi ⇒ 21 phân xử A12 của lượt 01/12 (BTM 4, C1a 17, cùng khoá «A12|Cxxx|n») «sống lại» như thể đã phân xử lượt
02/12: `tinh-trang` báo «đã phân xử 4» cho BTM trong khi chưa ai đọc lượt mới. Nhãn bác sĩ (`DUYET_KIEM_MAY_*.json`)
còn không có luật hiệu lực nào — nhãn của lượt cũ áp thẳng vào lượt mới cùng khoá.

Luật mới: (1) mỗi mục phân xử mang mã băm của báo cáo nó phân xử; (2) mục cũ không có mã băm riêng được chốt mã băm cấp
tệp CŨ trước khi tệp bị đóng lại; (3) phân xử/nhãn ghi TRƯỚC giờ chạy báo cáo thì không thể nói về lượt đó ⇒ hết
hiệu lực.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import duyet_kiem_may_api as DKM  # noqa: E402


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _ghi(p: Path, d) -> None:
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _a12(luc: str, tep: Path) -> dict:
    return {"tep": tep.name, "tep_sha256": _sha(tep), "luc": luc,
            "cau": [{"id": "C001", "cau": "câu 1 [1]"}, {"id": "C002", "cau": "câu 2 [2]"}],
            "ket_qua": [{"id": "C001", "so": 1, "muc": "ho_tro_mot_phan", "co": [], "ly_do": "thiếu chi tiết"},
                        {"id": "C002", "so": 2, "muc": "khong_ho_tro", "co": [], "ly_do": "khác"}]}


def _pb(luc: str, tep: Path) -> dict:
    return {"tep": tep.name, "tep_sha256": _sha(tep), "luc": luc,
            "phat_hien": [{"dong": 10, "loai": "mau_thuan", "muc": "cao", "trich": "câu cụt"}]}


@pytest.fixture
def goc(tmp_path):
    d = tmp_path / "exports" / "S1"
    (d / "kiem_may_api").mkdir(parents=True)
    tep = d / "DE_CUONG_NOP_HOI_DONG_S1.md"
    tep.write_text("đề cương\n", encoding="utf-8", newline="\n")
    _ghi(d / "kiem_may_api" / "A12_KIEM_NOI_DUNG_S1.json", _a12("2026-12-01T10:00:00", tep))
    _ghi(d / "kiem_may_api" / "PHAN_BIEN_MAY_S1.json", _pb("2026-12-01T10:05:00", tep))
    return tmp_path


def _kiem(goc: Path) -> Path:
    return goc / "exports" / "S1" / "kiem_may_api"


def _chay_lai(goc: Path, ten: str, luc: str) -> None:
    """Máy chạy lại MỘT loại báo cáo (giờ mới ⇒ nội dung tệp, tức mã băm, đổi)."""
    tep = goc / "exports" / "S1" / "DE_CUONG_NOP_HOI_DONG_S1.md"
    p = _kiem(goc) / ten
    _ghi(p, _a12(luc, tep) if ten.startswith("A12") else _pb(luc, tep))


def _phan_xu(goc: Path, cong_cu: str, luc: str, monkeypatch) -> None:
    """Agent ghi phân xử cho mọi mục của MỘT loại báo cáo (giờ ghi cố định qua monkeypatch)."""

    class _Dt(DKM.dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return DKM.dt.datetime.fromisoformat(luc)

    monkeypatch.setattr(DKM.dt, "datetime", _Dt)
    DKM.dung_phieu("S1", goc)
    ph = json.loads(DKM.tep_phieu("S1", goc).read_text(encoding="utf-8"))["so_khoa"]
    so = [s for s, k in ph.items() if (k.startswith("A12|") if cong_cu == "A12" else k.startswith("PB|"))]
    muc = [{"so": int(s), "ket_luan": "may_sai", "hanh_dong": "khong_can_sua", "ly_do": "x", "can_cu": "«y»"}
           for s in so]
    DKM.ghi_phan_xu("S1", {"nguoi_phan_xu": "agent — đối chiếu toàn văn", "muc": muc}, ap_dung=True, goc=goc)
    monkeypatch.undo()


def _da_phan_xu(goc: Path, loai: str) -> int:
    t = DKM.tinh_trang("S1", goc)
    return next(b for b in t["bao_cao"] if b["loai"] == loai)["da_phan_xu"]


def test_ca_that_phan_xu_loai_khac_khong_lam_song_lai_phan_xu_a12_cu(goc, monkeypatch):
    """Ca 02/12: A12 phân xử lượt cũ → A12 chạy lại → ghi phân xử PHẢN BIỆN ⇒ phân xử A12 cũ KHÔNG được sống lại."""
    _phan_xu(goc, "A12", "2026-12-01T11:00:00", monkeypatch)
    assert _da_phan_xu(goc, "A12") == 2
    _chay_lai(goc, "A12_KIEM_NOI_DUNG_S1.json", "2026-12-02T19:48:40")
    assert _da_phan_xu(goc, "A12") == 0  # máy chạy lại ⇒ phân xử cũ hết hiệu lực (luật cũ đã đúng ở bước này)
    _chay_lai(goc, "PHAN_BIEN_MAY_S1.json", "2026-12-02T19:43:01")
    _phan_xu(goc, "PHAN_BIEN", "2026-12-02T20:05:00", monkeypatch)
    assert _da_phan_xu(goc, "PHAN_BIEN") == 1
    assert _da_phan_xu(goc, "A12") == 0  # LỖI CŨ: ra 2 vì mã băm cấp tệp bị đóng lại cho mọi loại


def test_tep_cu_chi_co_ma_bam_cap_tep_bi_dong_lai_van_khong_song_lai(goc, monkeypatch):
    """Dữ liệu thật sau sự cố: tệp phân xử ĐÃ bị đóng lại mã băm mới cấp tệp, mục A12 cũ không có mã băm riêng ⇒ luật
    giờ ghi (ghi trước giờ chạy báo cáo) vẫn loại chúng."""
    _chay_lai(goc, "A12_KIEM_NOI_DUNG_S1.json", "2026-12-02T19:48:40")
    bcs = DKM.doc_bao_cao("S1", goc)
    _ghi(DKM.tep_phan_xu("S1", goc), {
        "sha_bao_cao": {"A12": bcs["A12"]["sha_bao_cao"]},
        "muc": {"A12|C001|1": {"loai": "A12", "ket_luan": "may_sai", "hanh_dong": "khong_can_sua", "ly_do": "x",
                               "can_cu": "y", "luc": "2026-12-01T11:49:01", "phieu_so": 1}}})
    assert _da_phan_xu(goc, "A12") == 0
    # cùng tệp nhưng mục ghi SAU giờ chạy báo cáo ⇒ còn hiệu lực (giữ hành vi cũ cho tệp hợp lệ)
    d = json.loads(DKM.tep_phan_xu("S1", goc).read_text(encoding="utf-8"))
    d["muc"]["A12|C001|1"]["luc"] = "2026-12-02T20:00:00"
    _ghi(DKM.tep_phan_xu("S1", goc), d)
    assert _da_phan_xu(goc, "A12") == 1


def test_ghi_moi_chot_ma_bam_cu_cho_muc_chua_co_ma_bam_rieng(goc, monkeypatch):
    """Mục cũ chưa có mã băm riêng được chốt mã băm cấp tệp CŨ trước khi tệp bị đóng lại."""
    bcs = DKM.doc_bao_cao("S1", goc)
    sha_cu = bcs["A12"]["sha_bao_cao"]
    _ghi(DKM.tep_phan_xu("S1", goc), {
        "sha_bao_cao": {"A12": sha_cu},
        "muc": {"A12|C001|1": {"loai": "A12", "ket_luan": "may_sai", "hanh_dong": "khong_can_sua", "ly_do": "x",
                               "can_cu": "y", "luc": "2026-12-01T11:00:00", "phieu_so": 1}}})
    _chay_lai(goc, "PHAN_BIEN_MAY_S1.json", "2026-12-02T19:43:01")
    _phan_xu(goc, "PHAN_BIEN", "2026-12-02T20:05:00", monkeypatch)
    d = json.loads(DKM.tep_phan_xu("S1", goc).read_text(encoding="utf-8"))
    assert d["muc"]["A12|C001|1"]["sha_bao_cao"] == sha_cu
    assert all(v.get("sha_bao_cao") for v in d["muc"].values())


def test_bao_cao_khong_ghi_gio_van_dua_vao_ma_bam_rieng_tung_muc(goc, monkeypatch):
    """Báo cáo cũ không có trường «luc» ⇒ luật giờ không áp; mã băm RIÊNG của mục phải tự loại phân xử lượt cũ."""
    for ten in ("A12_KIEM_NOI_DUNG_S1.json", "PHAN_BIEN_MAY_S1.json"):
        p = _kiem(goc) / ten
        d = json.loads(p.read_text(encoding="utf-8"))
        d.pop("luc")
        _ghi(p, d)
    _phan_xu(goc, "A12", "2026-12-01T11:00:00", monkeypatch)
    p = _kiem(goc) / "A12_KIEM_NOI_DUNG_S1.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["ket_qua"][0]["ly_do"] = "lượt chạy lại"
    _ghi(p, d)
    _phan_xu(goc, "PHAN_BIEN", "2026-12-02T20:05:00", monkeypatch)
    assert _da_phan_xu(goc, "A12") == 0 and _da_phan_xu(goc, "PHAN_BIEN") == 1


def test_moi_muc_moi_mang_ma_bam_bao_cao_cua_no(goc, monkeypatch):
    _phan_xu(goc, "A12", "2026-12-01T11:00:00", monkeypatch)
    d = json.loads(DKM.tep_phan_xu("S1", goc).read_text(encoding="utf-8"))
    sha = DKM.doc_bao_cao("S1", goc)["A12"]["sha_bao_cao"]
    assert [v["sha_bao_cao"] for v in d["muc"].values()] == [sha, sha]


def test_phan_xu_cung_luot_van_con_hieu_luc_sau_khi_ghi_loai_khac(goc, monkeypatch):
    """Không chặn oan: A12 chưa chạy lại thì phân xử A12 vẫn còn sau khi ghi phân xử phản biện."""
    _phan_xu(goc, "A12", "2026-12-01T11:00:00", monkeypatch)
    _phan_xu(goc, "PHAN_BIEN", "2026-12-01T11:10:00", monkeypatch)
    assert _da_phan_xu(goc, "A12") == 2 and _da_phan_xu(goc, "PHAN_BIEN") == 1


def test_nhan_bac_si_cua_luot_cu_khong_ap_vao_luot_moi(goc):
    """Nhãn bác sĩ gắn với lượt đã đọc: lượt máy chạy lại sau giờ ghi nhãn ⇒ nhãn không còn áp (NTD — đối tượng đổi ⇒
    quyết định hết hiệu lực); nhãn ghi sau giờ chạy vẫn áp."""
    _ghi(DKM.tep_duyet("S1", goc), {"nhan": {"A12|C001|1": {"nhan": "dung", "luc": "2026-12-01T12:00:00"}},
                                    "lan_ghi": []})
    bcs = DKM.doc_bao_cao("S1", goc)
    assert DKM.nhan_hop_nhat("S1", bcs, goc)["A12|C001|1"]["nguon"] == "bac_si"
    _chay_lai(goc, "A12_KIEM_NOI_DUNG_S1.json", "2026-12-02T19:48:40")
    bcs = DKM.doc_bao_cao("S1", goc)
    assert "A12|C001|1" not in DKM.nhan_hop_nhat("S1", bcs, goc)


@pytest.mark.parametrize("luc_muc,luc_bc,con", [
    ("2026-12-02T20:00:00", "2026-12-02T19:48:40", True),
    ("2026-12-01T11:49:01", "2026-12-02T19:48:40", False),
    ("2026-12-02T19:48:40", "2026-12-02T19:48:40", True),   # cùng giây ⇒ không chặn
    ("2026-12-02T19:48:40", "2026-12-02T19:48:40.500", True),  # phần lẻ giây không làm chặn oan
    ("", "2026-12-02T19:48:40", True),                      # không đọc được giờ ⇒ chỉ còn luật mã băm
    ("2026-12-01T11:49:01", None, True),
    ("2026-12-01T11:49:01+07:00", "2026-12-02T19:48:40.123", False),
])
def test_luat_gio(luc_muc, luc_bc, con):
    assert DKM.con_hieu_luc_voi_luot(luc_muc, {"bc": {"luc": luc_bc}}) is con
