"""Khâu kiểm bằng máy chạy Opus 5.6, suy luận kỹ, trần token đủ rộng (22/12/2026).

Mặc định cũ (Sonnet 5.5, effort low) cho lượt kiểm tổng quan G0 ra ~1.000 token mỗi lượt và bắt 10/23 lỗi nhãn đã biết.
Đổi model mà giữ trần token cũ thì câu trả lời bị CẮT CỤT (suy nghĩ tính chung vào max_tokens); giữ ước cũ thì báo giá
trước khi duyệt chi thấp hơn thật; để người thẩm tra trùng model người phản biện thì mất độc lập."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import api_claude_nc as API  # noqa: E402
import engine_khoang_trong as KT  # noqa: E402
import hoi_dong_cong_batch as HDC  # noqa: E402
import kiem_noi_dung_trich_dan as KND  # noqa: E402
import kiem_tong_quan_g0_api as G0  # noqa: E402
import kiem_trich_dan_toan_van as KTV  # noqa: E402
import phan_bien_doc_lap_api as PBDL  # noqa: E402
import phan_bien_may_de_cuong as PBM  # noqa: E402

KHAU_KIEM = ("kiem_tong_quan_g0_api", "kiem_noi_dung_trich_dan", "kiem_trich_dan_toan_van", "engine_khoang_trong",
             "phan_bien_may_de_cuong")


class KhachGhi:
    """Khách giả: ghi tham số từng lượt, trả JSON cố định; nhận cả đường stream lẫn đường thường."""

    def __init__(self, tra: dict) -> None:
        self.goi: list = []
        self._tra = json.dumps(tra, ensure_ascii=False)
        self.beta = SimpleNamespace(messages=self)
        self.messages = self

    def _dap(self, kw: dict) -> SimpleNamespace:
        self.goi.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(text=self._tra)], stop_reason="end_turn", stop_details=None,
                               model=kw["model"], id="msg_gia", usage=SimpleNamespace(input_tokens=10, output_tokens=5))

    def create(self, **kw):
        return self._dap(kw)

    def stream(self, **kw):
        dap = self._dap(kw)

        class _Luong:
            def __enter__(self):
                return SimpleNamespace(get_final_message=lambda: dap)

            def __exit__(self, *_a):
                return False

        return _Luong()


@pytest.fixture(autouse=True)
def _so_tam(tmp_path, monkeypatch):
    for ten, tep in (("SO_CHI_PHI", "cp.json"), ("CO_HET_TIN_DUNG", "het.json"), ("NHAT_KY_API", "nk.json")):
        monkeypatch.setattr(API, ten, str(tmp_path / tep))
    for bien in ("EBM_NC_API_MODEL", "EBM_NC_API_MODEL_THAM_TRA"):
        monkeypatch.delenv(bien, raising=False)


def _kiem_mot_luot(kw: dict) -> None:
    assert kw["model"] == "claude-opus-5-6"
    assert kw["output_config"] == {"effort": "high"}
    assert kw["max_tokens"] >= 21000, "suy nghĩ tính chung vào trần — trần hẹp là cắt cụt câu trả lời"
    assert "thinking" not in kw, "gửi thinking=disabled cho Opus 5.6 là lỗi 400"


def test_model_moi_khai_du_gia_nguong_va_tham_so() -> None:
    for m, vao, ra in (("claude-opus-5-6", 4.0, 20.0), ("claude-sonnet-5-6", 2.0, 10.0)):
        assert m in API.MODEL_HIEN_HANH, "thiếu ⇒ effort và dự phòng khi từ chối bị bỏ im lặng"
        assert API.GIA_USD_TRIEU_TOKEN[m]["vao"] == vao and API.GIA_USD_TRIEU_TOKEN[m]["ra"] == ra
        assert API.he_so_doc_cache(m) == pytest.approx(0.05)
        assert API.NGUONG_CACHE_TOKEN[m] == 512
    assert API.chon_model(None) == "claude-opus-5-6"


def test_luot_kiem_g0_gui_dung_model_va_muc_suy_luan() -> None:
    kh = KhachGhi({"ket_qua": []})
    G0._goi_json("lời nhắn", "hệ thống", API.chon_model(None), kh, {})
    _kiem_mot_luot(kh.goi[0])


def test_a12_abstract_hai_duong_cung_tham_so() -> None:
    cau = KND.Cau(id="K01", vi_tri="dòng 1", cau="Câu khẳng định [1].", doan="Câu khẳng định [1].", so=[1])
    tai_lieu = {1: {"title": "T", "abstract": "A", "pmid": "1"}}
    lo = KND.tham_so_lo([cau], tai_lieu, model=API.chon_model(None))
    kh = KhachGhi({"ket_qua": []})
    KND.chay([cau], tai_lieu, model=API.chon_model(None), client=kh)
    _kiem_mot_luot(lo)
    _kiem_mot_luot(kh.goi[0])


def test_a12_toan_van_hai_duong_cung_tham_so() -> None:
    cap = [{"id": "K01", "so": 1, "cau": "Câu.", "muc": "khong_ho_tro", "ly_do": ""}]
    kh = KhachGhi({"ket_qua": []})
    KTV.kiem_tai_lieu(1, cap, "đoạn toàn văn", API.chon_model(None), kh)
    _kiem_mot_luot(kh.goi[0])
    _kiem_mot_luot(KTV.tham_so_tai_lieu(1, cap, "đoạn toàn văn", API.chon_model(None)))


def test_khau_kiem_khong_tu_go_muc_suy_luan_thap() -> None:
    """Không khâu kiểm nào tự gõ mức low/medium — mức nằm ở MỘT hằng `EFFORT_KIEM`."""
    for ten in KHAU_KIEM:
        ma = (REPO / "tools" / f"{ten}.py").read_text(encoding="utf-8")
        assert not re.findall(r"effort=\"(?:low|medium)\"", ma), ten
    assert API.EFFORT_KIEM == "high"
    assert KT.MAX_TOKENS_AI >= 21000 and HDC.MAX_TOKENS >= 21000


def test_tran_khau_kiem_van_di_duong_thuong() -> None:
    """Vượt ngưỡng stream thì mọi lô nhỏ phải mở luồng dài — không cần cho câu trả lời vài nghìn token."""
    assert 21000 <= API.MAX_TOKENS_KIEM <= API.NGUONG_STREAM


def test_uoc_token_ra_tinh_ca_phan_suy_nghi() -> None:
    assert API.uoc_token_ra(1000, 10) == 1000 + 10 * API.TOKEN_SUY_NGHI_UOC["high"]
    assert API.uoc_token_ra(1000, 10, "low") < API.uoc_token_ra(1000, 10, "medium") < API.uoc_token_ra(1000, 10)
    with pytest.raises(API.LoiCucBo):
        API.uoc_token_ra(1, 1, "adaptive")


def _de_cuong(goc: Path) -> None:
    d = goc / "exports" / "S1"
    d.mkdir(parents=True)
    (d / "DE_CUONG_NOP_HOI_DONG_S1.md").write_text("# Đề cương\n\nCỡ mẫu 100 người.\n", encoding="utf-8", newline="\n")


def test_nguoi_tham_tra_luon_khac_nguoi_phan_bien(tmp_path: Path, capsys) -> None:
    _de_cuong(tmp_path)
    assert PBM.MODEL_THAM_TRA_MAC_DINH != API.MODEL_MAC_DINH
    assert PBM.main(["--study", "S1", "--json"], goc=tmp_path) == 0
    kh = json.loads(capsys.readouterr().out)
    assert "claude-opus-5-6" in kh["uoc_tinh"] and kh["model_tham_tra"] == PBM.MODEL_THAM_TRA_MAC_DINH
    khach = KhachGhi({"phat_hien": []})
    doi = ["--study", "S1", "--goi-api", "--model-tham-tra", API.MODEL_MAC_DINH]
    assert PBM.main(doi, client=khach, goc=tmp_path) == 3
    assert khach.goi == [], "trùng model thì dừng TRƯỚC khi tốn tiền"
    assert PBM.main(["--study", "S1", "--model-tham-tra", API.MODEL_MAC_DINH, "--khong-tham-tra"], goc=tmp_path) == 0


def test_phan_bien_may_doc_tron_de_cuong_voi_tran_rong(tmp_path: Path) -> None:
    _de_cuong(tmp_path)
    khach = KhachGhi({"phat_hien": []})
    assert PBM.main(["--study", "S1", "--goi-api"], client=khach, goc=tmp_path) == 0
    _kiem_mot_luot(khach.goi[0])
    assert khach.goi[0]["max_tokens"] >= 64000


def test_hai_nguoi_phan_bien_doc_lap_van_khac_model() -> None:
    assert PBDL.MODEL_A_MAC_DINH != PBDL.MODEL_B_MAC_DINH
    for m in (PBDL.MODEL_A_MAC_DINH, PBDL.MODEL_B_MAC_DINH, PBDL.MODEL_THAM_TRA_MAC_DINH):
        assert m in API.GIA_USD_TRIEU_TOKEN and m in API.MODEL_HIEN_HANH
