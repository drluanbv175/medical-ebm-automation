"""Bình duyệt độc lập ĐỀ CƯƠNG nộp Hội đồng bằng Claude API — chế độ `--de-cuong` của `tools/phan_bien_doc_lap_api.py`.

Bác sĩ 16/12/2026: «Kiểm qua Claude API và bình duyệt độc lập như đã xây dựng dùng API Claude và giải quyết các vấn đề
còn lại». Trước đó công cụ chỉ phản biện BẢN THẢO G8 (lời dặn đòi kết quả/bảng số liệu, ghi `G8_PEER_REVIEW_*`); chạy
nó trên đề cương ở khâu G2 sẽ ghi sản phẩm G8 trái thứ tự cổng.
Kiểm:
  · ghi đúng `PHAN_BIEN_DE_CUONG_NOP_<YYYYMMDD>_<mã>.md` + nguồn gốc trong `phan_bien_api_de_cuong/`, KHÔNG đụng sản
    phẩm G8 (`G8_PEER_REVIEW_*`, thư mục `phan_bien_api/` mà G9 đọc);
  · lời dặn của người phản biện và người thẩm tra là bản ĐỀ CƯƠNG;
  · vân tay «sha256 <hex>  <tên tệp>» băm TỪNG BYTE tệp đã gửi (CRLF vẫn đúng) — cảm biến bình duyệt độc lập của repo
    gốc và `goi_bao_ve_hoi_dong` đều băm `read_bytes`;
  · `goi_bao_ve_hoi_dong.tim_bao_cao` đọc được bản ra (mức 🔴/🟠, câu hỏi, băm đã đọc);
  · không ghi đè bản người viết cùng ngày; vòng sau đọc vòng trước CỦA ĐỀ CƯƠNG, không đọc nguồn gốc G8.
Không gọi mạng, không đọc khoá thật: khách API giả, sổ chi phí là tệp tạm.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO / "tools", REPO / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import api_claude_nc as API  # noqa: E402
import goi_bao_ve_hoi_dong as GBV  # noqa: E402
import nguon_goc_phan_bien as NG  # noqa: E402
import phan_bien_doc_lap_api as PB  # noqa: E402

STUDY = "S-DC"
LUC = dt.datetime(2026, 12, 16, 21, 0, 0)
TEN_BC = f"PHAN_BIEN_DE_CUONG_NOP_20261216_{STUDY}.md"
TEN_DC = f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md"

DE_CUONG = """# Đề cương: Thực trạng điều trị bảo vệ thận ở người bệnh đái tháo đường típ 2 ngoại trú

## 1. Mục tiêu
Mục tiêu 1: mô tả tỷ lệ người bệnh được xét nghiệm UACR trong 12 tháng.

## 2. Cỡ mẫu
Cỡ mẫu tính theo công thức ước lượng một tỷ lệ với p = 0,5 và sai số 5%, được n = 385.
Phần phân tích ghi cỡ mẫu là 400 người bệnh.

## 3. Đạo đức
Nghiên cứu hồi cứu dữ liệu thứ cấp, đề nghị miễn đồng thuận.

## 4. Kế hoạch phân tích
Tỷ lệ được báo cáo kèm khoảng tin cậy 95%.
"""

LOI_NGHIEM = {"lang_kinh": "thong_ke", "dong": 8, "trich": "Phần phân tích ghi cỡ mẫu là 400 người bệnh.",
              "van_de": "Cỡ mẫu 400 mâu thuẫn với n = 385 ở mục cỡ mẫu.", "de_xuat": "Thống nhất một cỡ mẫu."}
GOP_Y = {"dong": 11, "trich": "Nghiên cứu hồi cứu dữ liệu thứ cấp, đề nghị miễn đồng thuận.",
         "gop_y": "Nêu lý do miễn đồng thuận theo tiêu chí của Hội đồng."}


def _tra_loi(kn="sua_lon", nghiem=(LOI_NGHIEM,), nho=(GOP_Y,)):
    return json.dumps({
        "khuyen_nghi": kn, "ly_do": "Còn mâu thuẫn cỡ mẫu.",
        "lang_kinh": {"phuong_phap": "dat", "thong_ke": "loi_nghiem_trong" if nghiem else "dat",
                      "liem_chinh": "loi_nho"},
        "loi_nghiem_trong": list(nghiem), "gop_y_nho": list(nho), "cau_hoi": ["Nguồn dữ liệu được trích ra sao?"],
        "checklist": {"chuan": "STROBE", "dat": 18, "tong": 22, "muc_thieu": ["nguồn dữ liệu"]},
        "trich_dan_nghi_van": [], "vong_truoc": []}, ensure_ascii=False)


def _resp(text, model, id_="msg_test"):
    return SimpleNamespace(content=[SimpleNamespace(text=text)], stop_reason="end_turn", model=model, id=id_,
                           usage=SimpleNamespace(input_tokens=1000, output_tokens=200), stop_details=None)


class Khach:
    """Khách API giả: người thẩm tra nhận diện qua «THẨM TRA» trong lời dặn; A/B theo model."""

    def __init__(self, a=None, b=None):
        self.goi = []
        self.a = a if a is not None else _tra_loi()
        self.b = b if b is not None else _tra_loi()
        self.messages = SimpleNamespace(create=self._tao_thuong, stream=self._luong)
        self.beta = SimpleNamespace(messages=self.messages)

    def _tao_thuong(self, **kw):
        # Như SDK thật (17/12/2026): gọi KHÔNG stream với max_tokens > 21.333 bị từ chối.
        if kw.get("max_tokens", 0) > 21_333:
            raise ValueError("Streaming is required for operations that may take longer than 10 minutes.")
        return self._tao(**kw)

    def _luong(self, **kw):
        kq = self._tao(**kw)
        self.goi[-1]["_stream"] = True
        return contextlib.nullcontext(SimpleNamespace(get_final_message=lambda: kq))

    def _tao(self, **kw):
        self.goi.append(kw)
        if "THẨM TRA" in str(kw.get("system")):
            n = str(kw["messages"][0]["content"]).count('"id":')
            return _resp(json.dumps({"phan_quyet": [{"id": i, "ket_luan": "giu", "muc_moi": None, "trung_voi": None,
                                                     "ly_do": "có thật"} for i in range(1, n + 1)]}),
                         kw["model"], "msg_tt")
        tra = self.a if kw["model"] == PB.MODEL_A_MAC_DINH else self.b
        return _resp(tra, kw["model"], f"msg_{kw['model']}")


def _he_thong(kw) -> str:
    s = kw.get("system")
    if isinstance(s, list):
        return "".join(str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in s)
    return str(s)


def _noi_dung(kw) -> str:
    c = kw["messages"][0]["content"]
    if isinstance(c, list):
        return "".join(str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in c)
    return str(c)


@pytest.fixture
def so(tmp_path, monkeypatch):
    monkeypatch.setattr(API, "SO_CHI_PHI", str(tmp_path / "so-chi-phi.json"))
    monkeypatch.setattr(API, "NHAT_KY_API", str(tmp_path / "nhat-ky.json"))
    monkeypatch.delenv("EBM_API_CLAUDE_TRAN_USD_THANG", raising=False)
    return tmp_path


def _goc(tmp_path, van=DE_CUONG, crlf=False):
    goc = tmp_path / "goc"
    out = goc / "exports" / STUDY
    out.mkdir(parents=True)
    (out / TEN_DC).write_text(van, encoding="utf-8", newline="\r\n" if crlf else "\n")
    return goc, out


def _chay(goc, khach, *them, luc=LUC):
    return PB.main(["--study", STUDY, "--de-cuong", "--goi-api", *them], client=khach, goc=goc, luc=luc)


def _nguon_goc(out):
    return json.loads((out / PB.THU_MUC_VONG_DE_CUONG / f"PHAN_BIEN_DE_CUONG_NGUON_GOC_{STUDY}.json")
                      .read_text(encoding="utf-8"))


# ── Ranh giới ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_chay_kho_khong_goi_khong_ghi(tmp_path, so, capsys):
    goc, out = _goc(tmp_path)
    kh = Khach()
    assert PB.main(["--study", STUDY, "--de-cuong"], client=kh, goc=goc, luc=LUC) == 0
    ra = capsys.readouterr().out
    assert kh.goi == [] and not (out / TEN_BC).exists()
    assert "CHẠY KHÔ" in ra and "đề cương" in ra and TEN_BC in ra


def test_thieu_de_cuong_thi_ma_3(tmp_path, so):
    goc = tmp_path / "goc"
    (goc / "exports" / STUDY).mkdir(parents=True)
    kh = Khach()
    assert _chay(goc, kh) == 3 and kh.goi == []


def test_khong_ghi_de_ban_nguoi_viet_cung_ngay(tmp_path, so):
    goc, out = _goc(tmp_path)
    nguoi = out / TEN_BC
    nguoi.write_text("# Bình duyệt của agent binh-duyet\n", encoding="utf-8", newline="\n")
    kh = Khach()
    assert _chay(goc, kh) == 3
    assert kh.goi == [] and nguoi.read_text(encoding="utf-8").startswith("# Bình duyệt của agent")


# ── Một vòng ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_mot_vong_ghi_dung_cho_va_khong_dung_san_pham_g8(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach()
    assert _chay(goc, kh) == 1  # còn lỗi nghiêm trọng ⇒ «cần sửa thêm»
    assert (out / TEN_BC).is_file()
    assert not (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").exists()
    assert not (out / NG.ten_nguon_goc(STUDY)).exists()
    assert not (out / NG.THU_MUC_VONG).exists()
    assert NG.da_dung_phan_bien_api(out, STUDY) is False  # G9 không thấy lượt phản biện bản thảo nào
    ng = _nguon_goc(out)
    assert ng["doi_tuong"] == "de_cuong_nop_hoi_dong" and "reviewer_ref" not in ng
    assert ng["quyet_dinh_chu_nhiem"] == PB.QUYET_DINH_DE_CUONG
    assert ng["ban_nhan_xet"]["tep"] == TEN_BC
    vong = list((out / PB.THU_MUC_VONG_DE_CUONG).glob("VONG_1_*"))
    assert len(vong) == 1 and (vong[0] / TEN_BC).is_file() and (vong[0] / "tra_loi_tho_A.txt").is_file()


def test_loi_dan_la_ban_de_cuong(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach()
    _chay(goc, kh)
    pb = [k for k in kh.goi if "THẨM TRA" not in _he_thong(k)]
    tt = [k for k in kh.goi if "THẨM TRA" in _he_thong(k)]
    assert len(pb) == 2 and tt
    for k in pb:
        assert "ĐỀ CƯƠNG nghiên cứu y khoa sắp nộp Hội đồng" in _he_thong(k)
        assert "nộp tạp chí" not in _he_thong(k)
        assert _noi_dung(k).startswith("ĐỀ CƯƠNG (đánh số dòng):")
    for k in tt:
        assert _he_thong(k) == f"{PB.HE_THONG_THAM_TRA_DE_CUONG}\n\n{API.RAO_TAI_LIEU}"
    assert PB.HE_THONG_THAM_TRA_DE_CUONG != PB.HE_THONG_THAM_TRA
    assert [x["loi_dan_sha256"] for x in _nguon_goc(out)["phan_bien"]] == [
        NG.bam(PB.HE_THONG_PHAN_BIEN_DE_CUONG.replace("{chuan}", PB.chuan_bao_cao(out)))] * 2


@pytest.mark.parametrize("crlf", [False, True])
def test_van_tay_bam_tung_byte_tep_da_gui(tmp_path, so, crlf):
    goc, out = _goc(tmp_path, crlf=crlf)
    _chay(goc, Khach())
    h = hashlib.sha256((out / TEN_DC).read_bytes()).hexdigest()
    bc = (out / TEN_BC).read_text(encoding="utf-8").splitlines()
    dong = [d for d in bc[:40] if re.fullmatch(r"sha256 [0-9a-f]{64}  " + re.escape(TEN_DC), d)]
    assert dong == [f"sha256 {h}  {TEN_DC}"]
    if crlf:  # băm văn bản đã đổi CRLF ⇒ LF sẽ KHÁC tệp trên đĩa — vân tay phải là băm từng byte
        assert h != NG.bam((out / TEN_DC).read_text(encoding="utf-8"))
    assert _nguon_goc(out)["van_tay_goi"] == {TEN_DC: h}
    # khuôn tên mà cảm biến bình duyệt độc lập của repo gốc nhận (tu_de_xuat_viec._mau_ban_binh_duyet)
    assert re.fullmatch(rf"PHAN_BIEN_(?:[A-Z]+_)*(?:(\d{{8}})_)?{re.escape(STUDY)}\.md", TEN_BC).group(1) == "20261216"


def test_goi_bao_ve_hoi_dong_doc_duoc_ban_ra(tmp_path, so):
    goc, out = _goc(tmp_path)
    _chay(goc, Khach())
    bc = GBV.tim_bao_cao(out, STUDY)
    assert bc is not None and bc.tep.name == TEN_BC
    assert bc.sha_doc == hashlib.sha256((out / TEN_DC).read_bytes()).hexdigest()
    muc = [p.muc_do for p in bc.phat_hien]
    assert muc.count("🔴") == 2 and muc.count("🟠") == 2  # A và B cùng nêu; thẩm tra không đánh dấu trùng
    assert any("385" in p.van_de for p in bc.phat_hien if p.muc_do == "🔴")
    assert [c for c, _ in bc.cau_hoi] == ["Nguồn dữ liệu được trích ra sao?"]


def test_khong_loi_nghiem_trong_thi_san_sang(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach(a=_tra_loi(kn="sua_nho", nghiem=()), b=_tra_loi(kn="chap_nhan", nghiem=()))
    assert _chay(goc, kh) == 0
    van = (out / TEN_BC).read_text(encoding="utf-8")
    assert "Kết luận tổng thể: sẵn sàng nộp Hội đồng" in van
    assert "Không có lỗi nghiêm trọng sau thẩm tra." in van


# ── Vòng sau ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_vong_sau_doc_vong_truoc_cua_de_cuong_khong_doc_g8(tmp_path, so):
    goc, out = _goc(tmp_path)
    # Nguồn gốc G8 (bản thảo) có sẵn — chế độ đề cương không được coi đó là vòng trước của mình.
    (out / NG.ten_nguon_goc(STUDY)).write_text(json.dumps({
        "schema": NG.SCHEMA, "vong": 3,
        "phat_hien": {"nghiem_trong": [{"van_de": "lỗi của bản thảo G8", "muc": "nghiem_trong"}], "nho": []}},
        ensure_ascii=False), encoding="utf-8", newline="\n")
    kh1 = Khach()
    _chay(goc, kh1)
    assert _nguon_goc(out)["vong"] == 1
    assert all("VÒNG TRƯỚC" not in _noi_dung(k) for k in kh1.goi if "THẨM TRA" not in _he_thong(k))
    kh2 = Khach()
    _chay(goc, kh2, luc=LUC + dt.timedelta(days=1))
    ng2 = _nguon_goc(out)
    assert ng2["vong"] == 2
    nd = [_noi_dung(k) for k in kh2.goi if "THẨM TRA" not in _he_thong(k)]
    assert nd and all("VÒNG TRƯỚC" in x and "đề cương CŨ" in x and "lỗi của bản thảo G8" not in x for x in nd)
    assert (out / f"PHAN_BIEN_DE_CUONG_NOP_20261217_{STUDY}.md").is_file() and (out / TEN_BC).is_file()
