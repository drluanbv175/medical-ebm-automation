"""PI duyệt bảng bộ biến G3 bằng một lệnh ở terminal — `tools/bang_bien_g3.py duyet` (26/12/2026).

Trước đây PI phải mở `study_meta.json` gõ tay chuỗi hex 16 ký tự cùng giờ ISO-8601. Bộ test giữ: (1) gói chỉ đọc, nêu
đúng việc phải làm trước — còn công thức chưa duyệt thì chưa mời duyệt bảng, kèm lệnh chạy được ngay; (2) chỗ khác bản
đã duyệt nêu theo từng biến, từng ô; (3) chỉ người gõ đúng DONG-Y ở terminal mới ghi, ghi đúng một khoá, dừng giữa
chừng thì mọi tệp trở lại từng byte; (4) không đụng bảng người soạn, bảng bị sửa tay khi bộ biến cũng đổi, bảng đã
duyệt chưa có bản lưu, hay G3 đang khoá; (5) duyệt xong thì G3 khoá được: điểm đối chiếu biến còn vướng là việc của
agent trước khi mời PI, số của định nghĩa nằm ngoài công thức (V5) được nêu đích danh trong bảng và PI duyệt thì mới
khép. Dữ liệu giả, không PII.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bang_bien_g3 as BB  # noqa: E402
import bien_phai_sinh as BPS  # noqa: E402
import doi_chieu_bien_de_cuong as DC  # noqa: E402
import xac_nhan_lai_cong as XNL  # noqa: E402
from test_bang_bien_g3_ke_thua_20261212 import STUDY, _de_tai, _so_khoa  # noqa: E402

COT = "ten_bien,nhan,kieu,dinh_nghia,bien_nguon,quy_tac_ma_thieu,dung_o,nguon,cong_thuc,lap_k,nguoi_duyet"


def _viet(p: Path, chu: str) -> None:
    p.write_text(chu, encoding="utf-8", newline="\n")


def _doi(p: Path, cu: str, moi: str) -> None:
    chu = p.read_text(encoding="utf-8")
    assert cu in chu
    _viet(p, chu.replace(cu, moi, 1))


def _phai_sinh(d: Path, *, duyet=("tuoi_65", "tuoi_80")) -> None:
    """Hai biến phái sinh giả; tên nằm trong `duyet` thì công thức mang chữ ký còn hiệu lực."""
    dong = [COT]
    for tuoi in ("65", "80"):
        ten, ct = f"tuoi_{tuoi}", f"tuoi >= {tuoi}"
        ky = f"PI:PI-GIA-01:2026-12-01:{BPS.dau_cong_thuc(ten, ct, '')}" if ten in duyet else ""
        dong.append(f"{ten},Tuổi từ {tuoi},nhi_phan,tuổi ≥ {tuoi},tuoi,thiếu ⇒ thiếu,MT2,giả,{ct},,{ky}")
    _viet(d / "_bien-phai-sinh.csv", "\n".join(dong) + "\n")


@pytest.fixture
def d(tmp_path) -> Path:
    """Đề tài giả: G3 bản 1 đã khoá có bản lưu, đang mở bởi CAPA; bảng máy soạn đã ở trên đĩa, chưa duyệt."""
    ra = _de_tai(tmp_path)
    meta = {"title": "Đề tài giả", "gate_params": {
        "G1": {"x": 1}, "G3": {"reviewed_at": "2026-12-01T08:00:00+07:00", "prevalence": 0.5}, "G4": {"y": 2}}}
    _viet(ra / "study_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    _phai_sinh(ra)
    (ra / BB.ten_tep(STUDY)).unlink(missing_ok=True)
    assert BB.ghi(ra, STUDY)[2] == 0
    return ra


def _meta(d: Path) -> dict:
    return json.loads((d / "study_meta.json").read_text(encoding="utf-8"))


def _anh(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}


def _khong_hoi(_):
    raise AssertionError("không được hỏi PI ở trạng thái này")


# ───────────────────────── gói chỉ đọc, đúng thứ tự việc ─────────────────────────
def test_goi_san_sang_va_khong_ghi_gi(d, capsys):
    truoc = _anh(d)
    goi = BB.goi_duyet(d, STUDY)
    BB.in_goi_duyet(goi)
    ra = capsys.readouterr().out
    assert goi["chan"] is None and goi["xong"] is None and goi["bang_moi"] is None
    assert goi["dau"] == BB.trang_thai(d, STUDY)["dau_hien_tai"] and goi["dau"] in ra
    assert f"python3 tools/bang_bien_g3.py duyet --study {STUDY} --xac-nhan" in ra
    assert _anh(d) == truoc


def test_con_cong_thuc_chua_duyet_thi_chua_moi_duyet_bang(d):
    """Duyệt công thức làm cột ký duyệt trong bảng đổi ⇒ duyệt bảng trước là phải duyệt lại lần nữa."""
    _phai_sinh(d, duyet=("tuoi_65",))
    chan = BB.goi_duyet(d, STUDY)["chan"]
    assert "còn 1 công thức" in chan
    assert (f"python3 tools/bien_phai_sinh.py duyet --study {STUDY} --vai PI --tham-chieu PI-GIA-01 --bien tuoi_80 "
            "--ap-dung") in chan
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1


def test_chu_ky_cong_thuc_het_hieu_luc_cung_tinh_la_chua_duyet(d):
    _doi(d / "_bien-phai-sinh.csv", "tuoi >= 80", "tuoi >= 85")
    assert BB.cong_thuc_chua_duyet(d) == (["tuoi_80"], "PI:PI-GIA-01")
    _phai_sinh(d, duyet=())
    assert BB.cong_thuc_chua_duyet(d) == (["tuoi_65", "tuoi_80"], "")
    assert "--vai PI --tham-chieu <mã người duyệt> --bien tuoi_65,tuoi_80" in BB.goi_duyet(d, STUDY)["chan"]


def test_cong_thuc_o_mo_dun_khac_khong_can_chu_ky(d):
    tep = d / "_bien-phai-sinh.csv"
    _viet(tep, tep.read_text(encoding="utf-8") + "diem,Điểm,lien_tuc,x,tuoi,,MT2,giả,@tool:x.y,,\n")
    assert BB.cong_thuc_chua_duyet(d)[0] == []


def test_chua_co_bang_la_khong_do_duoc(d):
    (d / BB.ten_tep(STUDY)).unlink()
    goi = BB.goi_duyet(d, STUDY)
    assert goi["khong_do"] and "soan --study" in goi["chan"] and BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 2
    (d / BB.ten_tep(STUDY)).write_bytes(b"\xff\xfe\x00bang")
    assert BB.goi_duyet(d, STUDY)["khong_do"] and BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 2


def test_g3_dang_khoa_hoac_so_khoa_hong(d):
    tep = d / "qms" / "SO_KHOA.json"
    so = json.loads(tep.read_text(encoding="utf-8"))
    so["cong"]["G3"]["mo_boi_capa"] = None
    _viet(tep, json.dumps(so))
    assert "G3 đang KHOÁ" in BB.goi_duyet(d, STUDY)["chan"] and BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1
    _viet(tep, "{hỏng")
    goi = BB.goi_duyet(d, STUDY)
    assert goi["khong_do"] and "sổ khoá không đọc được" in goi["chan"]
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 2
    tep.unlink()
    assert BB.goi_duyet(d, STUDY)["chan"] is None, "đề tài chưa từng khoá thì duyệt được"


# ───────────────────────── chỗ khác bản đã duyệt ─────────────────────────
BANG = ("# x\n\n## 2. Bảng bộ biến (trường nhập)\n\n| Tên biến | Nhãn | Giá trị hợp lệ |\n|---|---|---|\n"
        "| `a` | Nhãn A | 0 – 9 |\n| `b` | {b} | 1, Có; 0, Không |\n{them}\n"
        "## 3. Biến phái sinh (tính ở bước phân tích)\n\n"
        "| Tên | Nhãn | Định nghĩa / công thức | Người duyệt công thức |\n|---|---|---|---|\n"
        "| `p` | Nhãn P | a >= 5 | {ky} |\n\n## 4. Ma trận\n\n| Tên | Nhãn |\n|---|---|\n| `khong_doc` | x |\n")


def test_khac_ban_da_duyet_theo_tung_bien_tung_o():
    cu = BANG.format(b="Nhãn B", them="| `c` | Nhãn C | — |\n", ky="PI:X:2026-01-01:aaaaaaaaaaaa")
    moi = BANG.format(b="Nhãn B mới", them="| `d` | Nhãn D | 0 – 3 |\n", ky="chưa duyệt")
    k = BB.khac_ban_da_duyet(cu, moi)
    assert k["truong"]["doi"] == {"b": [("Nhãn", "Nhãn B", "Nhãn B mới")]} and k["truong"]["bo"] == ["c"]
    assert k["truong"]["them"] == {"d": {"Nhãn": "Nhãn D", "Giá trị hợp lệ": "0 – 3"}}
    assert k["phai_sinh"] == {"them": {}, "bo": [], "doi": {}}, "chữ ký công thức không phải định nghĩa biến"


def test_goi_neu_cho_khac_so_voi_ban_luu(d, capsys):
    BB.in_goi_duyet(BB.goi_duyet(d, STUDY))
    ra = capsys.readouterr().out
    assert "So với bản v1 đã duyệt" in ra and "+ creat_ngay: Creatinin: ngày" in ra
    assert "+ tuoi_65: Tuổi từ 65 — tuổi ≥ 65" in ra
    assert "so_lan_creat · Nhãn\n        cũ : Số kết quả\n        mới: Số kết quả creatinin" in ra
    assert "điểm máy nhờ PI xem tay" in ra


def test_chua_tung_khoa_thi_doc_toan_bang(d, capsys):
    (d / "qms" / "SO_KHOA.json").unlink()
    goi = BB.goi_duyet(d, STUDY)
    BB.in_goi_duyet(goi)
    assert goi["khac"] is None and "PI đọc toàn bảng" in capsys.readouterr().out


def test_doan_khac_giu_it_chu_hai_ben():
    a, b = BB._doan_khac("x" * 100 + "cũ" + "y" * 100, "x" * 100 + "mới hơn" + "y" * 100, le=5)
    assert (a, b) == ("…xxxxxcũyyyyy…", "…xxxxxmới hơnyyyyy…")
    assert BB._doan_khac("—", "ghi cả hai") == ("—", "ghi cả hai") and BB._doan_khac("aa", "aaa") == ("aa", "aaa")


# ───────────────────────── chỉ PI gõ DONG-Y mới ghi ─────────────────────────
def test_go_dong_y_ghi_dung_mot_khoa_kem_bien_nhan(d, capsys):
    truoc, bang = _meta(d), (d / BB.ten_tep(STUDY)).read_bytes()
    dau = BB.goi_duyet(d, STUDY)["dau"]
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: " DONG-Y ") == 0
    sau = _meta(d)
    xn = sau["gate_params"]["G3"].pop(BB.KHOA_DUYET)
    assert xn["dau_van_tay"] == dau and BB.CS.iso_khong_tuong_lai(xn["reviewed_at"])
    assert sau == truoc and list(sau["gate_params"]) == ["G1", "G3", "G4"]
    assert (d / BB.ten_tep(STUDY)).read_bytes() == bang
    assert (d / "study_meta.json").read_text(encoding="utf-8").endswith("}\n")
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.DA_DUYET
    dong = (d / XNL.TEP_BIEN_NHAN).read_text(encoding="utf-8").splitlines()
    bn = json.loads(dong[0])
    assert len(dong) == 1 and bn["thoi_diem"] == xn["reviewed_at"]
    assert (bn["gate"], bn["tieu_chi"], bn["dau_cu"], bn["dau_moi"]) == ("G3", BB.KHOA_DUYET, None, dau)
    capsys.readouterr()
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 0 and "không cần duyệt lại" in capsys.readouterr().out


@pytest.mark.parametrize("tra_loi", ["", "dong-y", "DONG Y", "ĐỒNG Ý", "DONG-Y nhưng"])
def test_khong_go_dung_thi_khong_ghi(d, tra_loi):
    truoc = _anh(d)
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: tra_loi) == 1 and _anh(d) == truoc


def _bang_cu(d: Path) -> None:
    """Bảng còn ghi «chưa duyệt» trong khi công thức đã được ký sau đó."""
    _phai_sinh(d, duyet=())
    assert BB.ghi(d, STUDY)[2] == 0 and "chưa duyệt" in (d / BB.ten_tep(STUDY)).read_text(encoding="utf-8")
    _phai_sinh(d)


def test_bang_cu_hon_bo_bien_thi_soan_lai_roi_moi_hoi(d):
    _bang_cu(d)
    truoc = _anh(d)
    goi = BB.goi_duyet(d, STUDY)
    assert goi["bang_moi"] and goi["chan"] is None and _anh(d) == truoc
    thay = {}

    def hoi(_):
        thay["bang"] = (d / BB.ten_tep(STUDY)).read_text(encoding="utf-8")
        return "DONG-Y"
    assert BB.duyet_bang(d, STUDY, nhap=hoi) == 0
    assert "chưa duyệt" not in thay["bang"] and "PI:PI-GIA-01" in thay["bang"], "PI đọc được bản sẽ duyệt trước khi gõ"
    assert _meta(d)["gate_params"]["G3"][BB.KHOA_DUYET]["dau_van_tay"] == goi["dau"] == BB.dau_bang(thay["bang"])


def test_dung_giua_chung_thi_bang_soan_lai_cung_tra_ve_nhu_cu(d):
    _bang_cu(d)
    truoc = _anh(d)
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "để xem lại") == 1 and _anh(d) == truoc

    def ctrl_c(_):
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        BB.duyet_bang(d, STUDY, nhap=ctrl_c)
    assert _anh(d) == truoc


def test_bang_pi_sua_tay_duoc_giu_nguyen_khi_bo_bien_khong_doi(d):
    tep = d / BB.ten_tep(STUDY)
    _doi(tep, "Tuổi (năm)", "Tuổi tròn năm")
    sua = tep.read_bytes()
    assert BB.goi_duyet(d, STUDY)["bang_moi"] is None
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0 and tep.read_bytes() == sua
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.DA_DUYET


def test_sua_tay_ma_bo_bien_cung_doi_thi_chan(d):
    _doi(d / BB.ten_tep(STUDY), "Tuổi (năm)", "Tuổi tròn năm")
    _doi(d / "_bo-bien-rieng.csv", "Mã giả danh bác sĩ", "Mã bác sĩ")
    truoc = _anh(d)
    assert "sửa tay" in BB.goi_duyet(d, STUDY)["chan"]
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1 and _anh(d) == truoc


def test_bang_dat_ngoai_vung_tinh_dau_khong_moi_duyet(d):
    _doi(d / BB.ten_tep(STUDY), BB.MOC_TT_KT, "| lén | x |\n" + BB.MOC_TT_KT)
    assert "NGOÀI vùng tính dấu" in BB.goi_duyet(d, STUDY)["chan"]
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1


def test_da_duyet_ma_chua_co_ban_luu_thi_khong_thay_bang(d):
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0
    _doi(d / "_bo-bien-rieng.csv", "Mã giả danh bác sĩ", "Mã bác sĩ")
    truoc = _anh(d)
    assert "sửa bộ biến máy theo bảng" in BB.goi_duyet(d, STUDY)["chan"]
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1 and _anh(d) == truoc
    assert BB.ghi(d, STUDY, ghi_de=True)[2] == 1 and _anh(d) == truoc


def test_da_duyet_da_luu_roi_mo_capa_thi_duyet_ban_moi_bang_cung_mot_lenh(d):
    """Vòng đời thật: bảng v2 đã duyệt và khoá, mở CAPA, bộ biến đổi ⇒ PI không phải gỡ xác nhận cũ bằng tay."""
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0
    tep, dau_cu = d / BB.ten_tep(STUDY), BB.trang_thai(d, STUDY)["dau_hien_tai"]
    ban_luu = d / "qms" / "luu_tru" / "G3" / "v2" / tep.name
    ban_luu.parent.mkdir(parents=True)
    ban_luu.write_bytes(tep.read_bytes())
    _so_khoa(d, ban_luu, so=2)
    _doi(d / "_bo-bien-rieng.csv", "Mã giả danh bác sĩ", "Mã bác sĩ")
    truoc = _anh(d)
    goi = BB.goi_duyet(d, STUDY)
    assert goi["chan"] is None and goi["bang_moi"] and goi["dau"] != dau_cu and goi["so_cu"] == 2
    doi = {"ma_bs": [("Nhãn", "Mã giả danh bác sĩ", "Mã bác sĩ")]}
    assert goi["khac"]["truong"] == {"them": {}, "bo": [], "doi": doi}
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "không") == 1 and _anh(d) == truoc
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.DA_DUYET
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0
    st, bn = BB.trang_thai(d, STUDY), (d / XNL.TEP_BIEN_NHAN).read_text(encoding="utf-8").splitlines()
    assert st["trang_thai"] == BB.DA_DUYET and st["nguon_doi"] is False and st["dau_hien_tai"] == goi["dau"]
    assert json.loads(bn[-1])["dau_cu"] == dau_cu and len(bn) == 2


def test_bang_nguoi_soan_khong_can_lenh_nay(d):
    _viet(d / BB.ten_tep(STUDY), "# Bảng người soạn\n\n| Tên biến | Nhãn |\n|---|---|\n| `a` | A |\n")
    assert BB.goi_duyet(d, STUDY)["xong"] and BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 0


def test_ghi_xong_do_lai_khong_dat_thi_hoan_nguyen(d, monkeypatch, capsys):
    goc, that = (d / "study_meta.json").read_bytes(), BB.trang_thai

    def gia(out, study, meta=None):
        st = that(out, study, meta)
        return {**st, "trang_thai": BB.XAC_NHAN_LECH, "ly_do": "giả"} if st["trang_thai"] == BB.DA_DUYET else st
    monkeypatch.setattr(BB, "trang_thai", gia)
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 1 and "HOÀN NGUYÊN" in capsys.readouterr().out
    assert (d / "study_meta.json").read_bytes() == goc and not (d / XNL.TEP_BIEN_NHAN).exists()


def test_meta_hong_giua_chung_thi_khong_ghi(d):
    def hoi(_):
        _viet(d / "study_meta.json", "{hỏng")
        return "DONG-Y"
    assert BB.duyet_bang(d, STUDY, nhap=hoi) == 2
    assert (d / "study_meta.json").read_text(encoding="utf-8") == "{hỏng"


# ───────────────────────── duyệt xong thì G3 khoá được (đối chiếu biến) ─────────────────────────
CAU_780 = "`cao_tuoi`: định nghĩa nhắc số không có trong công thức máy (780)"


def _cao_tuoi(d: Path, ct: str = "tuoi >= 65") -> None:
    """Biến mà định nghĩa nhắc cùng ngưỡng ở đơn vị khác: 780 tháng không nằm trong công thức tính theo năm."""
    _phai_sinh(d)
    tep, ky = d / "_bien-phai-sinh.csv", f"PI:PI-GIA-01:2026-12-01:{BPS.dau_cong_thuc('cao_tuoi', ct, '')}"
    dn = "tuổi ≥ 65 (hoặc ≥ 780 tháng)"
    _viet(tep, tep.read_text(encoding="utf-8") + f"cao_tuoi,Cao tuổi,nhi_phan,{dn},tuoi,,MT2,giả,{ct},,{ky}\n")


def test_so_ngoai_cong_thuc_neu_dich_danh_va_pi_duyet_thi_khep(d):
    _cao_tuoi(d)
    goi = BB.goi_duyet(d, STUDY)
    assert goi["chan"] is None and [x for x in goi["xem"] if x.startswith(CAU_780)]
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0
    kq = DC.doi_chieu(d, STUDY)
    assert kq.trang_thai == "DONG_BO" and not kq.khong_do_duoc
    o = next(x for x in kq.dat_canh if x["bien"] == "cao_tuoi")
    assert o["so_khong_thay_trong_cong_thuc"] == [780.0] and "PI đã xem hai ô" in o["nguon_so"][-1]


def test_bang_khong_neu_dich_danh_thi_van_can_xem(d, capsys):
    _cao_tuoi(d)
    assert BB.ghi(d, STUDY)[2] == 0
    tep = d / BB.ten_tep(STUDY)
    dong = next(x for x in tep.read_text(encoding="utf-8").splitlines() if CAU_780 in x)
    _doi(tep, dong + "\n", "")
    goi = BB.goi_duyet(d, STUDY)
    assert goi["chan"] is None and len(goi["lech"]) == 1 and "V5 `cao_tuoi`" in goi["lech"][0]
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0 and "G3 mới khoá được" in capsys.readouterr().out
    assert DC.doi_chieu(d, STUDY).trang_thai == "CAN_XEM"


def test_cong_thuc_doi_sau_khi_duyet_thi_loi_xem_cu_het_hieu_luc(d):
    _cao_tuoi(d)
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == 0
    _cao_tuoi(d, ct="tuoi > 65")
    kq = DC.doi_chieu(d, STUDY)
    assert [(p.luat, p.bien) for p in kq.phat_hien] == [("V5", "cao_tuoi")]


@pytest.mark.parametrize("dn,trang_thai", [("tuổi ≥ 65 (hoặc ≥ 780 tháng)", "DONG_BO"),
                                           ("tuổi ≥ 65 (hoặc ≥ 780 tuần)", "CAN_XEM")])
def test_de_cuong_nop_chi_khep_khi_ghi_dung_dinh_nghia_pi_da_xem(d, dn, trang_thai):
    _cao_tuoi(d)
    _viet(d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md",
          "# Bảng biến số\n\n| Mã biến | Nội dung | Loại biến | Mã hóa / đơn vị | Nguồn |\n|---|---|---|---|---|\n"
          f"| cao_tuoi | Cao tuổi | Nhị phân (tính toán) | {dn} | Tính toán |\n")
    assert BB.duyet_bang(d, STUDY, nhap=lambda _: "DONG-Y") == (0 if trang_thai == "DONG_BO" else 1)
    assert DC.doi_chieu(d, STUDY, bang_sap_duyet=BB.soan(d, STUDY)[0]).trang_thai == trang_thai


def test_bang_may_soan_con_lech_thi_agent_sua_truoc_khi_moi_pi(d):
    """Lệch là việc của agent nên đứng trước cả việc duyệt công thức: sửa xong công thức có khi đã khác."""
    bo = (d / "_bo-bien-rieng.csv").read_text(encoding="utf-8")
    _viet(d / f"G5_REDCap_dictionary_{STUDY}.csv", bo.replace("Mã giả danh bác sĩ", "Mã bác sĩ"))
    _phai_sinh(d, duyet=())
    goi = BB.goi_duyet(d, STUDY)
    assert "G3 vẫn không khoá được" in goi["chan"] and "V7 `ma_bs`" in goi["chan"] and goi["khong_do"] is False
    assert BB.duyet_bang(d, STUDY, nhap=_khong_hoi) == 1


# ───────────────────────── dòng lệnh ─────────────────────────
def test_khong_co_terminal_thi_tu_choi(d, monkeypatch, capsys):
    monkeypatch.setattr(BB, "BASE", d.parents[1])
    monkeypatch.setattr(sys, "stdin", io.StringIO("DONG-Y\n"))
    truoc = _anh(d)
    assert BB.main(["duyet", "--study", STUDY, "--xac-nhan"]) == 3
    assert "không được duyệt thay PI" in capsys.readouterr().err
    assert _anh(d) == truoc and BB.main(["duyet", "--study", STUDY]) == 0
    _phai_sinh(d, duyet=())
    assert BB.main(["duyet", "--study", STUDY]) == 1
    (d / BB.ten_tep(STUDY)).unlink()
    assert BB.main(["duyet", "--study", STUDY]) == 2


def test_co_terminal_thi_vao_dung_luong_pi(d, monkeypatch):
    class Tty(io.StringIO):
        def isatty(self):
            return True
    monkeypatch.setattr(BB, "BASE", d.parents[1])
    monkeypatch.setattr(sys, "stdin", Tty("DONG-Y\n"))
    assert BB.main(["duyet", "--study", STUDY, "--xac-nhan"]) == 0
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.DA_DUYET


def test_moi_loi_nhac_pi_deu_chi_lenh_khong_bao_sua_tep_tay(d):
    """Lý do CHUA_DUYET và khung trạng thái trong bảng là hai chỗ PI đọc để biết phải làm gì."""
    lenh = f"python3 tools/bang_bien_g3.py duyet --study {STUDY} --xac-nhan"
    st = BB.trang_thai(d, STUDY)
    chu = (d / BB.ten_tep(STUDY)).read_text(encoding="utf-8")
    assert lenh in st["ly_do"] and st["dau_hien_tai"] in st["ly_do"] and lenh in BB._khung_trang_thai(chu)
    assert '"reviewed_at"' not in st["ly_do"] + BB._khung_trang_thai(chu)
