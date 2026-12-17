"""Trần token ra + đường stream + dùng lại lượt đã trả tiền của `tools/phan_bien_doc_lap_api.py` (17/12/2026).

Lượt bình duyệt đề cương bằng API thật đầu tiên (bác sĩ duyệt chi: «Kiểm qua Claude API và bình duyệt độc lập như đã xây
dựng dùng API Claude và giải quyết các vấn đề còn lại»): đề cương C1a 1.628 dòng / BTM 1.210 dòng, effort high ⇒ người
phản biện chạm trần 16.000 token ra ⇒ CẮT CỤT; người phản biện A của BTM đã trả lời trọn (0,76 USD) nhưng bị vứt vì B
hỏng sau đó ⇒ ≈2,02 USD không ra bản nhận xét. Kiểm:
  · `api_claude_nc.goi` trên `NGUONG_STREAM` đi đường STREAM (SDK chặn gọi thường > 21.333 token), dưới ngưỡng giữ
    `create`; kết quả stream vẫn qua kiểm stop_reason và vẫn ghi sổ chi phí;
  · người phản biện được gọi với trần `MAX_TOKENS_PHAN_BIEN` rộng (> 21.333 ⇒ stream);
  · người phản biện trả lời hợp lệ được lưu NGAY; lượt sau cùng khoá dùng lại thay vì trả tiền gọi lại, ghi
    `dung_lai_tu_luc` trong nguồn gốc; đề cương đổi ⇒ gọi mới; bản nhận xét đã ghi ⇒ xoá lượt chờ;
  · chạy khô ước theo số đo `TOKEN_RA_UOC_PHAN_BIEN` và báo 0 USD cho người phản biện dùng lại.
Không gọi mạng, không đọc khoá thật: khách API giả, sổ chi phí là tệp tạm.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO / "tools", REPO / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import api_claude_nc as API  # noqa: E402
import phan_bien_doc_lap_api as PB  # noqa: E402
import test_phan_bien_de_cuong_api_20261216 as T  # noqa: E402

LUC_2 = dt.datetime(2026, 12, 16, 22, 0, 0)


def _resp(text, model, id_, stop="end_turn"):
    return SimpleNamespace(content=[SimpleNamespace(text=text)], stop_reason=stop, model=model, id=id_,
                           usage=SimpleNamespace(input_tokens=1000, output_tokens=200), stop_details=None)


class KhachSdk:
    """Khách giả bám luật SDK: `create` với max_tokens > 21.333 ⇒ ValueError; `stream` trả thông điệp cuối.
    `cat_b=True` ⇒ người phản biện B bị cắt cụt (stop_reason max_tokens)."""

    def __init__(self, cat_b=False):
        self.goi = []
        self.cat_b = cat_b
        self.messages = SimpleNamespace(create=self._create, stream=self._stream)
        self.beta = SimpleNamespace(messages=self.messages)

    def _tra(self, kw):
        if "THẨM TRA" in str(kw.get("system")):
            n = str(kw["messages"][0]["content"]).count('"id":')
            return _resp(json.dumps({"phan_quyet": [{"id": i, "ket_luan": "giu", "muc_moi": None, "trung_voi": None,
                                                     "ly_do": "có thật"} for i in range(1, n + 1)]}),
                         kw["model"], "msg_tt")
        if kw["model"] == PB.MODEL_A_MAC_DINH:
            return _resp(T._tra_loi(), kw["model"], "msg_A")
        return _resp(T._tra_loi()[:40], kw["model"], "msg_B", "max_tokens") if self.cat_b else \
            _resp(T._tra_loi(), kw["model"], "msg_B")

    def _create(self, **kw):
        if kw.get("max_tokens", 0) > 21_333:
            raise ValueError("Streaming is required for operations that may take longer than 10 minutes.")
        self.goi.append(dict(kw, _stream=False))
        return self._tra(kw)

    def _stream(self, **kw):
        self.goi.append(dict(kw, _stream=True))
        kq = self._tra(kw)
        return contextlib.nullcontext(SimpleNamespace(get_final_message=lambda: kq))

    def so_lan(self, model):
        return sum(1 for g in self.goi if g["model"] == model and "THẨM TRA" not in str(g.get("system")))


@pytest.fixture
def so(tmp_path, monkeypatch):
    monkeypatch.setattr(API, "SO_CHI_PHI", str(tmp_path / "so-chi-phi.json"))
    monkeypatch.setattr(API, "NHAT_KY_API", str(tmp_path / "nhat-ky.json"))
    monkeypatch.delenv("EBM_API_CLAUDE_TRAN_USD_THANG", raising=False)
    return tmp_path


def _cho(out):
    return out / PB.THU_MUC_VONG_DE_CUONG / PB.TEN_THU_MUC_CHO


# ── api_claude_nc.goi: stream trên ngưỡng ───────────────────────────────────────────────────────────────────────────
def test_tran_lon_di_duong_stream_va_van_ghi_so(so):
    kh = KhachSdk()
    kq = API.goi("Xin chào", he_thong="hệ", model="claude-opus-5-5", max_tokens=64000, client=kh, nguon="thu")
    assert kq.van_ban and kh.goi[-1]["_stream"] is True and kh.goi[-1]["max_tokens"] == 64000
    so_cp = json.loads(Path(API.SO_CHI_PHI).read_text(encoding="utf-8"))
    assert so_cp["luot"] and so_cp["luot"][-1]["nguon"] == "thu"


def test_tran_nho_giu_create(so):
    kh = KhachSdk()
    API.goi("Xin chào", he_thong="hệ", model="claude-opus-5-5", max_tokens=API.NGUONG_STREAM, client=kh, nguon="thu")
    assert kh.goi[-1]["_stream"] is False


def test_stream_cat_cut_van_la_ket_qua_hong_va_tinh_phi(so):
    kh = KhachSdk(cat_b=True)
    with pytest.raises(API.KetQuaHong):
        API.goi("x", he_thong="hệ", model=PB.MODEL_B_MAC_DINH, max_tokens=64000, client=kh, nguon="thu_b")
    so_cp = json.loads(Path(API.SO_CHI_PHI).read_text(encoding="utf-8"))
    assert so_cp["luot"][-1]["nguon"] == "thu_b"


# ── phan_bien_doc_lap_api: trần rộng + dùng lại lượt đã trả tiền ─────────────────────────────────────────────────────
def test_nguoi_phan_bien_goi_voi_tran_rong_qua_stream(tmp_path, so):
    goc, out = T._goc(tmp_path)
    kh = KhachSdk()
    T._chay(goc, kh)
    pb = [g for g in kh.goi if "THẨM TRA" not in str(g.get("system"))]
    assert len(pb) == 2 and all(g["max_tokens"] == PB.MAX_TOKENS_PHAN_BIEN for g in pb)
    assert PB.MAX_TOKENS_PHAN_BIEN > 21_333 and all(g["_stream"] for g in pb)


def test_b_cat_cut_thi_luu_a_va_luot_sau_khong_goi_lai_a(tmp_path, so):
    goc, out = T._goc(tmp_path)
    kh1 = KhachSdk(cat_b=True)
    assert T._chay(goc, kh1) == 2
    assert (_cho(out) / "A.json").is_file() and not (_cho(out) / "B.json").exists()
    assert not (out / T.TEN_BC).exists()
    kh2 = KhachSdk()
    assert T._chay(goc, kh2, luc=LUC_2) in (0, 1)
    assert kh2.so_lan(PB.MODEL_A_MAC_DINH) == 0 and kh2.so_lan(PB.MODEL_B_MAC_DINH) == 1
    ng = T._nguon_goc(out)
    a = next(x for x in ng["phan_bien"] if x["vai"] == "A")
    b = next(x for x in ng["phan_bien"] if x["vai"] == "B")
    assert a["dung_lai_tu_luc"] == T.LUC.isoformat(timespec="seconds") and a["id_phan_hoi"] == "msg_A"
    assert "dung_lai_tu_luc" not in b
    assert not _cho(out).exists()  # bản nhận xét đã ghi ⇒ xoá lượt chờ


def test_de_cuong_doi_thi_khong_dung_lai(tmp_path, so):
    goc, out = T._goc(tmp_path)
    assert T._chay(goc, KhachSdk(cat_b=True)) == 2
    (out / T.TEN_DC).write_text(T.DE_CUONG + "\n## 5. Bổ sung\nThêm một dòng.\n", encoding="utf-8", newline="\n")
    kh2 = KhachSdk()
    T._chay(goc, kh2, luc=LUC_2)
    assert kh2.so_lan(PB.MODEL_A_MAC_DINH) == 1
    a = next(x for x in T._nguon_goc(out)["phan_bien"] if x["vai"] == "A")
    assert "dung_lai_tu_luc" not in a


def test_chay_kho_uoc_theo_so_do_va_bao_dung_lai(tmp_path, so, capsys):
    goc, out = T._goc(tmp_path)
    assert PB.main(["--study", T.STUDY, "--de-cuong", "--json"], client=KhachSdk(), goc=goc, luc=T.LUC) == 0
    kh = json.loads(capsys.readouterr().out)
    assert kh["uoc_usd"]["A"] == API.uoc_chi_phi(kh["token_vao_uoc"], PB.TOKEN_RA_UOC_PHAN_BIEN, PB.MODEL_A_MAC_DINH)
    assert kh["dung_lai"] == {}
    assert T._chay(goc, KhachSdk(cat_b=True)) == 2
    capsys.readouterr()
    assert PB.main(["--study", T.STUDY, "--de-cuong", "--json"], client=KhachSdk(), goc=goc, luc=LUC_2) == 0
    kh = json.loads(capsys.readouterr().out)
    assert kh["uoc_usd"]["A"] == 0 and kh["uoc_usd"]["B"] > 0 and kh["dung_lai"]["A"]["id_phan_hoi"] == "msg_A"
