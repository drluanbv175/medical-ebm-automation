"""Nguyên tắc theo LOẠI VẤN ĐỀ (VD-01…12) + nguyên tắc PHẦN MỀM THỐNG KÊ (PM-01…12) + gắn loại vào CAPA (01/12/2026).

Bác sĩ 01/12/2026: «xây dựng nguyên tắc chuẩn mực cho từng cổng, từng Agent và từng vấn đề»; sáu vấn đề nêu nguyên văn
(sai thiết kế, sai cỡ mẫu, thiên lệch, xung đột lợi ích, dữ liệu bất thường, kết quả không phù hợp); «kết nối Rstudio,
Spss và Smartpls đã xây dựng nguyên tắc chuẩn và hoàn thiện chưa». Chốt ở đây:
  - danh mục và bộ phần mềm THẬT của repo không đỏ; phủ đủ sáu vấn đề bác sĩ nêu, mỗi vấn đề đúng một loại;
  - tham chiếu gãy (agent/công cụ/chốt test không tồn tại) ⇒ ĐỎ; nguyên tắc chưa có chốt ⇒ ⚪, không phải đạt;
  - CAPA đề tài không có loại hợp lệ ⇒ không MỞ được; loại an toàn ⇒ phải khoanh vùng NGAY khi mở; khâu mở lại lệch
    khâu gốc của loại ⇒ phải có lý do."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import nguyen_tac_van_de as N  # noqa: E402


@pytest.fixture(autouse=True)
def _tac_dong_dat(monkeypatch):
    """03/12/2026 (bước 3): CAPA đề tài phải kèm danh sách khâu bị ảnh hưởng do máy tính (`capa.py tac-dong`). Tệp này
    không kiểm luật đó (có tệp riêng `test_capa_tac_dong_khau_20261203.py`) ⇒ coi danh sách là đạt."""
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])


ST = "de-tai-thu-20261201"


def _goc(tmp_path: Path) -> Path:
    """Bản chép tối thiểu: hai tệp cấu hình + mọi agent/công cụ/test mà chúng trỏ tới (rỗng)."""
    g = tmp_path / "goc"
    (g / "config").mkdir(parents=True)
    for t in (N.TEP_VAN_DE, N.TEP_PHAN_MEM):
        shutil.copy(ROOT / t, g / t)
    vd = N.nap_van_de(ROOT)
    for x in vd["loai"]:
        for ag in [x["agent_chu"]] + x["agent_kiem"]:
            p = g / ".claude" / "agents" / f"{ag}.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x\n", encoding="utf-8", newline="\n")
        for t in x["phat_hien"] + [t for lenh in x["danh_gia_lai"] for t in N._TOOL.findall(lenh)]:
            (g / t).parent.mkdir(parents=True, exist_ok=True)
            (g / t).write_text("x = 1\n", encoding="utf-8", newline="\n")
    for x in N.nap_phan_mem(ROOT)["nguyen_tac"]:
        for c in x["chot"]:
            tep, ham = c.split("::")
            p = g / tep
            p.parent.mkdir(parents=True, exist_ok=True)
            cu = p.read_text(encoding="utf-8") if p.is_file() else ""
            p.write_text(cu + f"def {ham}():\n    pass\n", encoding="utf-8", newline="\n")
    return g


def _sua(g: Path, tep: Path, ham) -> None:
    d = json.loads((g / tep).read_text(encoding="utf-8"))
    ham(d)
    (g / tep).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _do(kq):
    return [x for x in kq if x[0] == N.DO]


# ───────────────────────────── repo thật
def test_danh_muc_va_bo_phan_mem_that_khong_do():
    assert not _do(N.kiem_van_de(ROOT)), _do(N.kiem_van_de(ROOT))
    assert not N.kiem_phan_mem(ROOT), N.kiem_phan_mem(ROOT)  # không đỏ, không ⚪: mọi nguyên tắc có chốt thật


def test_phu_du_sau_van_de_bac_si_moi_van_de_mot_loai():
    ten = [x.get("ten_bac_si") for x in N.nap_van_de(ROOT)["loai"]]
    for vd in N.VAN_DE_BAC_SI:
        assert ten.count(vd) == 1, vd


def test_muc_do_va_cong_khop_capa():
    assert N.MUC_DO == C.MUC_DO
    assert set(N.CONG) == set(C.Q.CONG)


def test_moi_phan_mem_bac_si_hoi_deu_co_nguyen_tac():
    pm = {p for x in N.nap_phan_mem(ROOT)["nguyen_tac"] for p in x["phan_mem"]}
    assert {"r", "rstudio", "spss", "pls_sem"} <= pm  # RStudio · SPSS · SmartPLS (qua PLS-SEM) — câu hỏi 01/12


def test_cli_that_ma_0_va_tep_hong_ma_2(tmp_path, capsys):
    assert N.main(["tat-ca"]) == 0
    g = tmp_path / "hong"
    (g / "config").mkdir(parents=True)
    (g / N.TEP_VAN_DE).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert N.main(["--goc", str(g), "van-de", "kiem"]) == 2
    assert "KHÔNG ĐO ĐƯỢC" in capsys.readouterr().out


# ───────────────────────────── bản chép: tham chiếu gãy ⇒ đỏ
def test_ban_chep_toi_thieu_sach(tmp_path):
    g = _goc(tmp_path)
    assert not _do(N.kiem_van_de(g)) and not N.kiem_phan_mem(g)


@pytest.mark.parametrize("sua, chu", [
    (lambda d: d["loai"][0].update(agent_chu="agent-khong-co"), "agent agent-khong-co"),
    (lambda d: d["loai"][1].update(phat_hien=["tools/khong_co.py"]), "không tồn tại"),
    (lambda d: d["loai"][1].update(danh_gia_lai=["python3 tools/khong_co.py --study {study}"]), "không tồn tại"),
    (lambda d: d["loai"][2].update(ten_bac_si=None), "thiên lệch"),
    (lambda d: d["loai"][7].update(gq=[1, 3]), "nguyên tắc 2"),  # VD-08 an toàn thiếu nguyên tắc 2
    (lambda d: d["loai"][0].update(khau_goc=["G11"]), "khau_goc"),
    (lambda d: d["loai"][0].update(nguyen_tac_rieng=["một"]), "nguyen_tac_rieng"),
    (lambda d: d["loai"][3].update(ma="VD-01"), "trùng"),
    (lambda d: d.update(nguyen_tac_giai_quyet=d["nguyen_tac_giai_quyet"][:9]), "10 nguyên tắc"),
])
def test_danh_muc_hong_la_do(tmp_path, sua, chu):
    g = _goc(tmp_path)
    _sua(g, N.TEP_VAN_DE, sua)
    do = _do(N.kiem_van_de(g))
    assert do and any(chu in x[2] for x in do), do
    assert N.main(["--goc", str(g), "van-de", "kiem"]) == 1


def test_chot_phan_mem_gay_la_do_va_rong_la_chua_do(tmp_path):
    g = _goc(tmp_path)
    _sua(g, N.TEP_PHAN_MEM, lambda d: d["nguyen_tac"][0].update(chot=["tests/test_x.py::test_khong_co"]))
    assert any("không tồn tại" in x[2] for x in _do(N.kiem_phan_mem(g)))
    g2 = _goc(tmp_path / "b")
    _sua(g2, N.TEP_PHAN_MEM, lambda d: d["nguyen_tac"][0].update(chot=[]))
    kq = N.kiem_phan_mem(g2)
    assert not _do(kq) and [x[0] for x in kq] == [N.CHUA_DO]  # ⚪ — không đỏ, KHÔNG xanh
    assert N.main(["--goc", str(g2), "phan-mem", "kiem"]) == 0


def test_chot_phai_la_ham_cap_mo_dun(tmp_path):
    g = _goc(tmp_path)
    c = N.nap_phan_mem(g)["nguyen_tac"][0]["chot"][0]
    tep, ham = c.split("::")
    (g / tep).write_text(f"class K:\n    def {ham}(self):\n        pass\n", encoding="utf-8", newline="\n")
    assert any(c in x[2] for x in _do(N.kiem_phan_mem(g)))


def test_phan_mem_khong_con_nguyen_tac_nao_la_do(tmp_path):
    g = _goc(tmp_path)
    _sua(g, N.TEP_PHAN_MEM, lambda d: d.update(nguyen_tac=[x for x in d["nguyen_tac"] if "spss" not in x["phan_mem"]]))
    assert any("spss" in x[2] for x in _do(N.kiem_phan_mem(g)))


# ───────────────────────────── gợi ý + khung CAPA
def test_goi_y_xep_dung_loai_va_khong_tu_quyet():
    ds = N.goi_y("effect size không có nguồn nên cỡ mẫu tính sai")
    assert ds and ds[0]["ma"] == "VD-02"
    assert N.goi_y("hôm nay trời đẹp") == []


def test_mau_capa_theo_loai_chua_dien_thi_capa_tu_choi():
    m = N.mau_capa("VD-08", ST)
    assert m["loai_van_de"] == "VD-08" and m["muc_do"] == "nghiem_trong" and "NGAY" in m["hieu_chinh_tuc_thi"]
    assert all(ST in lenh for lenh in m["_huong_dan"]["danh_gia_lai"])
    nhap = {k: v for k, v in m.items() if not k.startswith("_")}
    assert C.thieu_de_dat(nhap, "MO")  # ô [CẦN ĐIỀN] cố ý không qua được bước MỞ
    with pytest.raises(ValueError):
        N.mau_capa("VD-99", ST)


# ───────────────────────────── CAPA mang loại vấn đề
def _capa(**sua):
    c = {"muc_do": "chinh", "loai_van_de": "VD-02",
         "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "G3-AUTO-01"},
         "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G3"]},
         "van_de": {"mo_ta": "effect size không có nguồn", "can_cu": [{"loai": "tieu_chi", "gia_tri": "G3-AUTO-01"}]}}
    c.update(sua)
    return c


def test_capa_de_tai_phai_co_loai_hop_le():
    assert not C.thieu_de_dat(_capa(), "MO")
    assert any("loai_van_de" in x for x in C.thieu_de_dat(_capa(loai_van_de=None), "MO"))
    assert any("loai_van_de" in x for x in C.thieu_de_dat(_capa(loai_van_de="VD-99"), "MO"))
    # CAPA HỆ THỐNG (lỗi công cụ/agent) không thuộc danh mục vấn đề nghiên cứu
    he = _capa(loai_van_de=None, pham_vi={"loai": "he_thong", "cong_cu": ["tools/x.py"]})
    assert not C.thieu_de_dat(he, "MO")


def test_loai_an_toan_phai_khoanh_vung_ngay_khi_mo():
    loi = C.thieu_de_dat(_capa(loai_van_de="VD-08", muc_do="nghiem_trong"), "MO")
    assert any("an toàn người tham gia" in x for x in loi)
    assert not C.thieu_de_dat(_capa(loai_van_de="VD-08", muc_do="nghiem_trong",
                                    hieu_chinh_tuc_thi="ngừng tuyển, báo hội đồng đạo đức"), "MO")


def test_khau_mo_lai_lech_khau_goc_phai_co_ly_do():
    pt = {"nguyen_nhan_goc": {"phuong_phap": "5_tai_sao", "chuoi": ["a", "b", "c"], "ket_luan": "giả định sai"},
          "anh_huong": {"nguoi_tham_gia": False, "du_lieu": False, "ket_qua": True, "khau_phai_mo_lai": ["G5"]},
          "hieu_chinh_tuc_thi": "dừng tuyển thêm"}
    loi = C.thieu_de_dat(_capa(**pt), "DA_PHAN_TICH")
    assert any("khâu gốc ['G3']" in x for x in loi), loi
    assert not C.thieu_de_dat(_capa(**pt, ly_do_khac_khau_goc="nguyên nhân gốc nằm ở khoá dữ liệu G5"),
                              "DA_PHAN_TICH")
    pt["anh_huong"] = dict(pt["anh_huong"], khau_phai_mo_lai=["G3", "G4"])
    assert not C.thieu_de_dat(_capa(**pt), "DA_PHAN_TICH")


def test_danh_muc_hong_thi_capa_de_tai_khong_mo_duoc(monkeypatch):
    def _hong(_ma):
        raise N.KhongDocDuoc("hỏng")

    monkeypatch.setattr(C.NVD, "tra_loai", _hong)
    assert any("không đọc được danh mục" in x for x in C.thieu_de_dat(_capa(), "MO"))


def test_loai_van_de_sua_duoc_qua_cap_nhat():
    assert {"loai_van_de", "ly_do_khac_khau_goc"} <= set(C.TRUONG_SUA_DUOC)


# ───────────────────────────── khoá băm nội dung đã duyệt (bác sĩ 02/12/2026, TQ-11)
def test_hai_bo_that_da_duyet_va_khoa_bam():
    """Repo thật: hai bộ ở trạng thái da_duyet, khối duyệt mang đúng lời bác sĩ, băm nội dung trùng BAM_DA_DUYET."""
    assert N.kiem_khoa(ROOT) == [], N.kiem_khoa(ROOT)
    for d in (N.nap_van_de(ROOT), N.nap_phan_mem(ROOT)):
        assert d["duyet"]["loi_bac_si"] == "Duyệt nguyên văn cả hai nhóm (Recommended)"
        assert d["duyet"]["ngay"] == "2026-12-02"


@pytest.mark.parametrize("tep, sua, chu", [
    (N.TEP_VAN_DE, lambda d: d["loai"][0]["nguyen_tac_rieng"].append("nguyên tắc chèn thêm chưa duyệt"), "ĐÃ ĐỔI"),
    (N.TEP_PHAN_MEM, lambda d: d["nguyen_tac"][0].update(nguyen_tac="chữ khác"), "ĐÃ ĐỔI"),
    (N.TEP_VAN_DE, lambda d: d.update(trang_thai="du_thao"), "da_duyet"),
    (N.TEP_PHAN_MEM, lambda d: d["duyet"].update(loi_bac_si="Duyệt"), "lời bác sĩ"),
    (N.TEP_PHAN_MEM, lambda d: d.pop("duyet"), "lời bác sĩ"),
])
def test_sua_noi_dung_da_duyet_la_do(tmp_path, tep, sua, chu):
    g = _goc(tmp_path)
    assert N.kiem_khoa(g) == []  # bản chép chưa sửa: sạch
    _sua(g, tep, sua)
    do = _do(N.kiem_khoa(g))
    assert do and any(chu in x[2] for x in do), do
    assert N.main(["--goc", str(g), "tat-ca"]) == 1


def test_sua_mo_ta_khong_pha_khoa(tmp_path):
    """Lời mô tả tệp không thuộc nội dung nguyên tắc ⇒ sửa mo_ta không đòi duyệt lại."""
    g = _goc(tmp_path)
    _sua(g, N.TEP_VAN_DE, lambda d: d.update(mo_ta=d["mo_ta"] + " (ghi chú)"))
    assert N.kiem_khoa(g) == []
