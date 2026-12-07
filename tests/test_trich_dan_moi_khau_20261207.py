"""TRÍCH DẪN MỌI KHÂU + LÀN CÒN THIẾU (07/12/2026) — chặn vòng «sửa đi sửa lại» một vấn đề trích dẫn.

Bác sĩ 07/12/2026 (nguyên văn): «Đã xây dựng và hoàn thiện nguyên tắc sao lại để một vấn đề trích dẫn sửa đi sửa lại
nhiều lần,hãy thực hiện đúng với nguên tắc hệ thống». Đo nguyên nhân gốc trên C1a: `chuan_khoa kiem` chỉ chấm khâu đang
khoá và báo «chưa có — còn làn chưa thử» mà không nói làn nào ⇒ mỗi lượt sửa chỉ lộ MỘT việc mới (7 định danh luận cứ G0
kẹt 03/12→07/12 vì làn gom không gửi chúng; không ai biết làn nào còn thiếu). Chốt dưới đây giữ ba hành vi:
(1) mục «còn làn chưa thử» nêu đúng làn thiếu + lệnh; (2) `trich-dan` liệt kê đủ việc của G0…G10 một lượt; (3) `kiem GN`
nhắc khi khâu khác còn việc. Fixture tự dựng, ngoại tuyến — không đọc/ghi exports thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import chuan_khoa as CK  # noqa: E402
import toan_van_trich_dan as TV  # noqa: E402

ST = "de-tai-chuan-khoa"


def _de_tai(goc: Path, gate_params: dict, bien_nhan: list | None = None) -> Path:
    out = goc / "exports" / ST
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text(json.dumps({"gate_params": gate_params}, ensure_ascii=False),
                                         encoding="utf-8", newline="\n")
    if bien_nhan is not None:
        (out / TV.TEP_BIEN_NHAN.format(study=ST)).write_text(
            json.dumps({"schema": TV.SCHEMA, "muc": bien_nhan}, ensure_ascii=False), encoding="utf-8", newline="\n")
    return out


def _lan(ten: str) -> dict:
    return {"lan": ten, "ngay": "2026-12-07", "ket_qua": "không có bản truy cập mở hợp lệ"}


def test_lan_con_thieu_va_ket_luan_cung_mot_phep_tinh():
    """`ket_luan_muc` và `lan_con_thieu` dùng CÙNG phép đếm: còn làn ⇒ «chua_thu_het»; đủ làn ⇒ «khong_lay_duoc»."""
    mot = {"toan_van": False, "lan_da_thu": [_lan("truy_cap_mo")]}
    assert TV.lan_con_thieu(mot) == ["trinh_duyet"] and TV.ket_luan_muc(mot) == "chua_thu_het"
    rong = {"toan_van": False, "lan_da_thu": []}
    assert TV.lan_con_thieu(rong) == list(TV.LAN_BAT_BUOC) and TV.ket_luan_muc(rong) == "chua_thu_het"
    du = {"toan_van": False, "lan_da_thu": [_lan("truy_cap_mo"), _lan("trinh_duyet")]}
    assert TV.lan_con_thieu(du) == [] and TV.ket_luan_muc(du) == "khong_lay_duoc"
    khong_ngay = {"toan_van": False, "lan_da_thu": [{"lan": "truy_cap_mo"}, {"lan": "trinh_duyet"}]}
    assert TV.lan_con_thieu(khong_ngay) == list(TV.LAN_BAT_BUOC)  # lượt không ngày không tính là đã thử


def test_muc_con_lan_chua_thu_neu_dung_lan_thieu_va_lenh(tmp_path):
    """Ca thật C1a 07/12: luận cứ G0 đã qua làn truy cập mở, chỉ thiếu làn trình duyệt ⇒ mục phải nói ĐÚNG làn đó +
    lệnh, không nhắc lại làn đã chạy."""
    out = _de_tai(tmp_path, {"G0": {"pico": "Theo PMID 16162387"}},
                  [{"so": -1, "tai_lieu": "LUAN_CU_G0", "khoa": ["pmid:16162387"], "toan_van": False,
                    "lan_da_thu": [_lan("truy_cap_mo")]}])
    kq = CK.truc_trich_dan(out, ST, "G0")
    muc = next(x for x in kq["chua_do"] if x.startswith("16162387: toàn văn"))
    assert "làn còn thiếu" in muc and TV.TEN_LAN["trinh_duyet"] in muc
    assert "doc_toan_van_co_nguoi.py --khong-truy-cap 16162387" in muc and f"exports/{ST}/toan_van_tltk/" in muc
    assert "--gom-toan-van" not in muc  # làn truy cập mở đã chạy — không nhắc lại


def test_muc_chua_do_neu_lenh_do(tmp_path):
    """Biên nhận có mà định danh chưa từng được đo ⇒ «chưa đo» kèm lệnh đo (làn gom ghi biên nhận)."""
    out = _de_tai(tmp_path, {"G0": {"pico": "Theo PMID 22548036"}},
                  [{"so": 1, "tai_lieu": "DE_CUONG_NOP_HOI_DONG_x.md", "khoa": ["pmid:1"], "toan_van": True}])
    muc = next(x for x in CK.truc_trich_dan(out, ST, "G0")["chua_do"] if x.startswith("22548036: toàn văn"))
    assert f"đo: (repo gốc) python3 tools/nap_endnote_de_tai.py --study {ST} --gom-toan-van" in muc


def test_trich_dan_moi_khau_liet_ke_du_moi_khau(tmp_path):
    """Việc của khâu SAU (G3) phải hiện ngay khi đang làm khâu đầu (G0) — không chờ G0 khoá xong mới lộ."""
    out = _de_tai(tmp_path, {"G0": {"pico": "PICO không trích dẫn"}, "G3": {"icc_source": "doi:10.1000/x.1"}})
    kq = CK.trich_dan_moi_khau(out, ST)
    assert list(kq["khau"]) == list(CK.Q.CONG)
    assert kq["ket"] == CK.CHUA_DO and set(kq["con_mo"]) == {"G3"} and kq["con_mo"]["G3"] >= 1
    assert kq["khau"]["G0"]["ket"] == CK.DAT


def test_trich_dan_moi_khau_do_hong_la_chua_do_khong_xanh(tmp_path):
    out = _de_tai(tmp_path, {})

    def truc(o, s, g, m):
        if g == "G5":
            raise RuntimeError("hỏng")
        return CK._truc()

    kq = CK.trich_dan_moi_khau(out, ST, truc=truc)
    assert kq["khau"]["G5"]["ket"] == CK.CHUA_DO and "không đo được" in kq["khau"]["G5"]["chua_do"][0]
    assert kq["ket"] == CK.CHUA_DO and set(kq["con_mo"]) == {"G5"}


def test_trich_dan_moi_khau_sach_la_dat(tmp_path):
    out = _de_tai(tmp_path, {"G0": {"pico": "không trích dẫn"}})
    kq = CK.trich_dan_moi_khau(out, ST)
    assert kq["ket"] == CK.DAT and kq["con_mo"] == {}


def test_goi_y_khau_khac_chi_neu_khau_khac():
    dong = CK.goi_y_khau_khac({"study": ST, "con_mo": {"G0": 3, "G10": 2, "G3": 1}}, "G0")
    assert dong and "G3 1 mục · G10 2 mục" in dong and "G0 3" not in dong
    assert f"chuan_khoa.py trich-dan --study {ST}" in dong
    assert CK.goi_y_khau_khac({"study": ST, "con_mo": {"G0": 3}}, "G0") is None


def test_cli_trich_dan_ma_thoat_va_json(tmp_path, capsys):
    _de_tai(tmp_path, {"G3": {"icc_source": "doi:10.1000/x.1"}})
    assert CK.main(["trich-dan", "--study", ST, "--goc", str(tmp_path)]) == 2
    out = capsys.readouterr().out
    assert "trích dẫn MỌI khâu" in out and "còn việc ở G3" in out
    assert CK.main(["trich-dan", "--study", ST, "--goc", str(tmp_path), "--json"]) == 2
    assert set(json.loads(capsys.readouterr().out)["con_mo"]) == {"G3"}
    assert CK.main(["trich-dan", "--study", "../x", "--goc", str(tmp_path)]) == 3
