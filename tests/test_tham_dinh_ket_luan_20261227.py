# -*- coding: utf-8 -*-
"""Phiếu thẩm định bảy bước của điều phối tổng (bác sĩ 27/12/2026): thiếu bước nào thì phiếu không qua, và chỉ được
khuyến nghị sau khi đã so phương án. Mỗi phép thử sửa ĐÚNG MỘT chỗ của một phiếu đạt."""
import copy
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
import tham_dinh_ket_luan as T  # noqa: E402

LOI = ("Điều phối tổng khi đưa ra bất kỳ kết luận hoặc khuyến nghị nào, phải thực hiện quy trình thẩm định độc lập "
       "gồm: xác định vấn đề, kiểm chứng dữ liệu, đánh giá chất lượng bằng chứng, phản biện giả thuyết, phân tích các "
       "phương án thay thế, nhận diện rủi ro và kiểm tra tính nhất quán của lập luận. Chỉ đề xuất giải pháp sau khi đã "
       "so sánh các phương án theo tiêu chí khách quan, phù hợp với mục tiêu và điều kiện thực tế.")


def _cham(**doi):
    return {k: {"muc": doi.get(k, "dat"), "vi_sao": "đã xét theo số đo ở bước hai"} for k in T.TIEU_CHI}


def _phieu():
    return {
        "schema": T.SCHEMA, "muc": "day_du", "nguoi_soan": "dieu-phoi-nghien-cuu",
        "doi_tuong": {"loai": "viec_giao", "ma": "a1b2c3d4e5f6"},
        "van_de": {"cau_hoi": "Cổng G1 đã đủ để trình chủ nhiệm chưa?", "cho_ai": "chủ nhiệm đề tài",
                   "dat_khi": ["bảng trách nhiệm G1 không còn việc của agent"]},
        "du_lieu": [{"noi_dung": "Bảng trách nhiệm G1 ra mã 0", "pham_vi": "cả cổng G1, bản đang có",
                     "luc": "2026-12-27T08:00+07:00",  # kèm múi giờ và đã qua ở mọi nơi: máy CI chạy giờ UTC
                     "can_cu": [{"loai": "lenh", "gia_tri": "trach-nhiem --gate G1", "ket_qua": "mã 0"}]}],
        "bang_chung": [{"noi_dung": "phép chấm sống của cổng", "muc": "phep_do", "vi_sao": "chạy lại ra cùng kết quả"}],
        "phan_bien": [{"sai_neu": "đề cương đổi sau lần chấm", "da_tim": "so mã băm đề cương với bản chấm",
                       "ket_qua": "không thấy đổi"}],
        "phuong_an": [{"ten": "Trình ngay", "kieu": "lam", "cham": _cham(chi_phi="mot_phan")},
                      {"ten": "Hoãn một tuần", "kieu": "hoan", "cham": _cham(muc_tieu="mot_phan")}],
        "rui_ro": [{"rui_ro": "chủ nhiệm xác thực bản còn sót lỗi", "ai_chiu": "chủ nhiệm", "dao_nguoc": True,
                    "giam_thieu": "mở lại bằng CAPA"}],
        "nhat_quan": {"da_doi_chieu": ["nhat_quan_xuyen_cong.py, không còn lệch ở G1"], "mau_thuan": [],
                      "khong_manh_hon_can_cu": "chỉ kết luận phần của agent, không nói cổng đã qua"},
        "ket_luan": "Phần việc của agent ở G1 đã xong.",
        "khuyen_nghi": {"phuong_an": "Trình ngay", "ly_do": "đủ điều kiện và đúng mục tiêu hơn phương án hoãn"},
        "chac_chan": "cao", "chua_lam_duoc": [],
        "kiem_doc_lap": {"agent": "tham-dinh-dau-ra", "da_kiem": ["đọc lại đề cương cạnh bảng tiêu chí"],
                         "ket": "dong_y", "y_kien": []}}


def _loi(tmp_path, sua=None):
    p = _phieu()
    if sua:
        sua(p)
    return T.kiem(p, tmp_path)


def test_phieu_du_thi_dat(tmp_path):
    assert _loi(tmp_path) == []


@pytest.mark.parametrize("buoc,khoa", sorted(T.O_CUA_BUOC.items()))
def test_thieu_buoc_nao_thi_khong_qua(tmp_path, buoc, khoa):
    loi = _loi(tmp_path, lambda p: p.pop(khoa))
    assert any(f"bước {buoc}" in x for x in loi), loi


@pytest.mark.parametrize("sua,mau", [
    (lambda p: p["van_de"].update(cau_hoi="Trình cổng G1 cho chủ nhiệm"), "thành một câu hỏi"),
    (lambda p: p["du_lieu"][0].update(luc=(datetime.now() + timedelta(days=2)).isoformat()), "tương lai"),
    (lambda p: p["du_lieu"][0].update(luc="2026-12-27"), "giờ đo thật"),
    (lambda p: p["du_lieu"][0].update(luc="2026-12-27T00:00:00+07:00"), "giờ đo thật"),
    (lambda p: p["du_lieu"][0].update(can_cu=[]), "thiếu căn cứ"),
    (lambda p: p["du_lieu"][0].update(can_cu=[{"loai": "tep", "gia_tri": "khong_co_that.md:3"}]), "không tồn tại"),
    (lambda p: p["du_lieu"][0].update(can_cu=[{"loai": "lenh", "gia_tri": "do.py"}]), "đoạn kết quả"),
    (lambda p: p["bang_chung"][0].update(muc="tốt"), "bước 3, căn cứ 1: mức"),
    (lambda p: p["phan_bien"][0].update(da_tim="…"), "da_tim"),
    (lambda p: p["phuong_an"].pop(), "ít nhất hai phương án"),
    (lambda p: p["phuong_an"][1].update(kieu="lam"), "«hoãn» hoặc «không làm»"),
    (lambda p: p["phuong_an"][1]["cham"].pop("kha_thi"), "chưa chấm kèm lý do ở kha_thi"),
    (lambda p: p["phuong_an"][0]["cham"]["chi_phi"].update(vi_sao="<vì sao>"), "chưa chấm kèm lý do ở chi_phi"),
    (lambda p: p["khuyen_nghi"].update(phuong_an="Trình một nửa"), "gọi đúng tên"),
    (lambda p: p["phuong_an"][0]["cham"]["an_toan"].update(muc="khong_dat"), "không đạt an toàn"),
    (lambda p: p["phuong_an"][1]["cham"]["muc_tieu"].update(muc="dat"), "thua hẳn «Hoãn một tuần»"),
    (lambda p: p["rui_ro"][0].update(dao_nguoc="được"), "đảo ngược được không"),
    (lambda p: p["nhat_quan"].update(mau_thuan=[{"noi_dung": "đề cương ghi N khác G3"}]), "mâu thuẫn 1"),
    (lambda p: p.pop("kiem_doc_lap"), "người kiểm độc lập"),
    (lambda p: p["kiem_doc_lap"].update(agent="dieu-phoi-g1"), "người kiểm độc lập"),
    (lambda p: p.update(nguoi_soan="tham-dinh-dau-ra"), "không phải người soạn"),
    (lambda p: p["kiem_doc_lap"].update(ket="co_y_kien"), "không ghi ý kiến nào"),
    (lambda p: p["kiem_doc_lap"].update(ket="co_y_kien", y_kien=[{"noi_dung": "bảng 2 thiếu đơn vị"}]),
     "ý kiến độc lập 1"),
    (lambda p: p.update(chac_chan="chắc"), "mức chắc chắn"),
    (lambda p: p.update(ket_luan="…"), "chưa có câu kết luận"),
    (lambda p: p["van_de"].update(cho_ai="chủ nhiệm, số điện thoại 09" + "12345678"), "định danh"),
])
def test_mot_cho_sai_la_bi_bat(tmp_path, sua, mau):
    loi = _loi(tmp_path, sua)
    assert any(mau in x for x in loi), loi


@pytest.mark.parametrize("buoc", [3, 4, 6])
def test_khai_buoc_chua_lam_duoc_thi_ha_muc_chac_chan(tmp_path, buoc):
    bo = [{"buoc": buoc, "vi_sao": "chưa có toàn văn để làm bước này"}]

    def sua(p, muc):
        p.pop(T.O_CUA_BUOC[buoc])
        p.update(chua_lam_duoc=bo, chac_chan=muc)

    assert any("chắc chắn cao" in x for x in _loi(tmp_path, lambda p: sua(p, "cao")))
    assert _loi(tmp_path, lambda p: sua(p, "vua")) == []


@pytest.mark.parametrize("buoc", T.KHONG_DUOC_BO)
def test_ba_buoc_khong_duoc_bo(tmp_path, buoc):
    bo = [{"buoc": buoc, "vi_sao": "không có thời gian làm"}]
    loi = _loi(tmp_path, lambda p: p.update(chua_lam_duoc=bo, chac_chan="vua"))
    assert any("không bỏ được bước" in x for x in loi)


def test_chua_so_phuong_an_thi_khong_duoc_khuyen_nghi(tmp_path):
    bo = [{"buoc": 5, "vi_sao": "chưa có dữ kiện để so phương án"}]

    def sua(p):
        p.pop("phuong_an")
        p.update(chua_lam_duoc=bo, chac_chan="vua")

    assert any("không được khuyến nghị" in x for x in _loi(tmp_path, sua))
    assert _loi(tmp_path, lambda p: (sua(p), p.pop("khuyen_nghi"))) == []


def test_dan_y_van_thi_phai_noi_da_kiem_rut_bai(tmp_path):
    def sua(p):
        p["du_lieu"][0]["can_cu"].append({"loai": "pmid", "gia_tri": "30715078"})

    assert any("rút bài" in x for x in _loi(tmp_path, sua))
    assert any("chắc chắn cao" in x for x in _loi(tmp_path, lambda p: (sua(p), p.update(rut_bai="chưa kiểm rút bài"))))
    assert _loi(tmp_path, lambda p: (sua(p), p.update(rut_bai="check_citation_retraction.py, 27/12/2026"))) == []


def test_muc_gon_chi_cho_viec_nho(tmp_path):
    def gon(p):
        p.update(muc="gon")
        for k in ("kiem_doc_lap", "phuong_an", "khuyen_nghi"):
            p.pop(k)

    assert _loi(tmp_path, gon) == []
    assert any("luôn đầy đủ" in x for x in _loi(tmp_path, lambda p: (gon(p), p["doi_tuong"].update(
        loai="goi_xac_thuc", dau="a" * 16))))
    assert any("ít nhất hai phương án" in x for x in _loi(tmp_path, lambda p: (gon(p), p.update(
        khuyen_nghi={"phuong_an": "Trình ngay", "ly_do": "đủ điều kiện để trình"}))))
    assert any("không đảo ngược được" in x for x in _loi(tmp_path, lambda p: (
        p.update(muc="gon"), p["rui_ro"][0].update(dao_nguoc=False))))


def test_cat_roi_doc_lai_dung_doi_tuong_va_dau(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "noi_cat", lambda s: tmp_path / s / "tham_dinh")
    p = _phieu()
    p["doi_tuong"] = {"loai": "goi_xac_thuc", "ma": "thu", "dau": "a" * 16}
    tep, loi = T.ghi(p, "thu")
    assert loi == [] and tep.is_file()
    con, ly = T.hieu_luc("thu", "goi_xac_thuc", dau="a" * 16)
    assert con and ly == [] and con["luc_cat"]
    assert T.hieu_luc("thu", "viec_giao")[1] == ["chưa có phiếu thẩm định bảy bước"]
    assert T.hieu_luc("thu", "goi_xac_thuc", dau="b" * 16) == (None, ["nội dung đã đổi sau lần thẩm định gần nhất, "
                                                                      "phải thẩm định lại"])
    tep.write_text(tep.read_text(encoding="utf-8").replace("đã xong", "đã rất xong"), encoding="utf-8",
                   newline="\n")
    assert T.hieu_luc("thu", "goi_xac_thuc", dau="a" * 16) == (None, ["phiếu bị sửa sau khi cất"])


@pytest.mark.parametrize("so", ["0123" + "45678901", "123456789", "0912" + "345678"])
def test_dau_bam_co_day_so_van_cat_duoc_phieu(tmp_path, monkeypatch, so):
    """Khoảng 15% dấu băm có dãy số giống căn cước; phiếu của gói ấy phải cất được, còn số định danh thật thì không."""
    monkeypatch.setattr(T, "noi_cat", lambda study: tmp_path / "tham_dinh")
    p = _phieu()
    p["doi_tuong"] = {"loai": "goi_xac_thuc", "ma": "thu", "dau": ("a" + so + "bc1" * 20)[:64]}
    assert T.ghi(p, "thu")[1] == []
    p["ket_luan"] = f"Đã xong phần của người số {so}."
    tep, loi = T.ghi(p, "thu")
    assert tep is None and any("mẫu định danh" in x for x in loi)


def test_phieu_hong_thi_khong_cat(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "noi_cat", lambda s: tmp_path / s / "tham_dinh")
    p = _phieu()
    p.pop("phan_bien")
    assert T.ghi(p, "thu")[0] is None and not (tmp_path / "thu").exists()


def test_chu_nhiem_doc_duoc_du_bay_buoc(tmp_path):
    p = _phieu()
    p["nhat_quan"]["mau_thuan"] = [{"noi_dung": "N ở tóm tắt khác N ở G3", "xu_ly": "đã sửa tóm tắt theo G3"}]
    p["kiem_doc_lap"].update(ket="co_y_kien",
                             y_kien=[{"noi_dung": "thiếu đơn vị ở bảng 2", "xu_ly": "đã thêm đơn vị"}])
    p["rui_ro"][0]["dao_nguoc"] = False
    assert T.kiem(p, tmp_path) == []
    van = "\n".join(T.cho_nguoi(p))
    for chu in ("Phần việc của agent ở G1 đã xong", "mức chắc chắn cao", "Cổng G1 đã đủ", "Bảng trách nhiệm G1 ra mã 0",
                "phép đo lặp lại được", "đề cương đổi sau lần chấm", "Phương án «Trình ngay»",
                "Phương án «Hoãn một tuần»", "KHÔNG đảo ngược được", "N ở tóm tắt khác N ở G3",
                "tham-dinh-dau-ra: có ý kiến", "thiếu đơn vị ở bảng 2", "đo lúc 08:00 27/12/2026"):
        assert chu in van, chu
    p.update(chua_lam_duoc=[{"buoc": 3, "vi_sao": "chưa có toàn văn"}], chac_chan="vua")
    assert "CHƯA LÀM ĐƯỢC bước 3" in "\n".join(T.cho_nguoi(p))


def test_khuon_in_ra_chua_phai_phieu_dat_va_du_o(tmp_path):
    k = T.khuon()
    assert len(T.kiem(copy.deepcopy(k), tmp_path)) >= 10
    assert set(_phieu()) - {"khuyen_nghi"} <= set(k) and set(k["phuong_an"][0]["cham"]) == set(T.TIEU_CHI)


def test_loi_bac_si_va_lenh_nam_o_vai_dieu_phoi_tong():
    van = (GOC / ".claude" / "agents" / "dieu-phoi-nghien-cuu.md").read_text(encoding="utf-8")
    phang = re.sub(r"\s+", " ", van)
    assert LOI in phang and "tools/tham_dinh_ket_luan.py" in van
    assert LOI in re.sub(r"\s+", " ", T.__doc__)


def test_dong_lenh(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(T, "noi_cat", lambda s: tmp_path / (s or "he") / "tham_dinh")
    monkeypatch.setattr(T, "REPO", tmp_path)
    nhap = tmp_path / "nhap.json"
    nhap.write_text(json.dumps(_phieu(), ensure_ascii=False), encoding="utf-8", newline="\n")
    assert T.main(["kiem", "--tep", str(nhap)]) == 0 and not (tmp_path / "he").exists()
    assert T.main(["xem", "--loai", "viec_giao", "--ma", "a1b2c3d4e5f6", "--json"]) == 1
    assert T.main(["ghi", "--tep", str(nhap)]) == 0
    capsys.readouterr()
    assert T.main(["xem", "--loai", "viec_giao", "--ma", "a1b2c3d4e5f6", "--json"]) == 0
    k = json.loads(capsys.readouterr().out)
    assert k["dat"] is True and k["nguoi_kiem"] == "tham-dinh-dau-ra" and len(k["doc"]) >= 9
    # bản đồ 3D cần mức và giờ cất để so với lượt làm
    assert k["muc"] == "day_du" and datetime.fromisoformat(k["luc_cat"]).tzinfo
    assert T.main(["ghi", "--tep", str(tmp_path / "khong-co.json")]) == 2
    assert T.main(["ghi", "--tep", str(nhap), "--study", "khong-co-de-tai"]) == 3
