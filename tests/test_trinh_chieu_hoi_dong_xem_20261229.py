"""Trang chiếu bảo vệ đề cương phải xem được: chữ không tràn khỏi chân trang, nhãn phụ không đứng một mình cuối
trang, kết cục chính có mặt, chân trang không mang tên tệp hay số dòng của máy (29/12/2026).

Lỗi có thật: mở tệp trình chiếu bằng PowerPoint thì một mục danh sách chín câu đè lên chân trang và chạy ra ngoài trang,
hai nhãn phụ nằm lẻ ở cuối trang, trang biến số chỉ có kết cục phụ. Phép tự kiểm vẫn báo ĐẠT vì so chữ với khung chữ, mà
khung thì cao theo đúng chữ. Fixture tự soạn, ngoại tuyến.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (REPO_ROOT, REPO_ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import goi_bao_ve_hoi_dong as G  # noqa: E402

pytest.importorskip("pptx")
CAU = "Phòng khám mẫu số {} nhận người bệnh theo hẹn vào mọi buổi sáng trong tuần, trừ ngày nghỉ lễ theo lịch chung."
MUC_DAI = "Nơi làm: Trạm mẫu ở phường giả định. " + " ".join(CAU.format(k) for k in range(1, 30))
CHINH = ("Kết cục chính: điểm mẫu ở lần khám cuối, " + "tính theo thang giả định gồm nhiều mục con và " * 8
         + "ghi vào phiếu.")
DE_CUONG = f"""# ĐỀ CƯƠNG

## Đề tài mẫu để thử trang chiếu

# 1. ĐẶT VẤN ĐỀ

Vấn đề mẫu gặp ở nhiều nơi.

# 2. TỔNG QUAN

## 2.1. Khoảng trống nghiên cứu

Các bài còn lại chỉ xét một khâu. Khoảng trống của đề tài nằm ở cách đo. Phần này viết đủ để đọc riêng.

# 3. PHƯƠNG PHÁP

## 3.1. Thiết kế nghiên cứu

{CAU.format(41)}

## 3.2. Địa điểm và thời gian nghiên cứu

- {MUC_DAI}
- Thời gian: từ tháng 01 đến tháng 06.

## 3.3. Biến số nghiên cứu

- {CHINH}
- Phụ một: số lần khám.
- Phụ hai: số ngày nghỉ.
- Phụ ba: số thuốc.
- Phụ bốn: số xét nghiệm.
"""


@pytest.fixture()
def dc(tmp_path: Path):
    dong = DE_CUONG.splitlines()
    slides, ten = G.dung_slide(dong, tmp_path)
    return dong, slides, ten, tmp_path


def _slide(slides, khoa):
    return next(s for s in slides if s.khoa == khoa)


def _cau(s, nhan=None):
    return [c.van for n, ds in s.khoi for c in ds if nhan is None or n == nhan]


def test_muc_dai_chi_lay_cac_cau_dau_nguyen_van_va_ghi_chu_tro_phan_con_lai(dc) -> None:
    dong, slides, _ten, _out = dc
    s = _slide(slides, "thiet_ke")
    van = _cau(s, "Địa điểm và thời gian")[0]
    assert van.startswith("Nơi làm: Trạm mẫu") and van.endswith("lịch chung.") and MUC_DAI.startswith(van)
    assert 1 < len(G.tach_cau(van)) < 30 and len(van) <= G.DAI_UU_TIEN
    so = next(i for i, d in enumerate(dong, 1) if d.startswith("- Nơi làm"))
    assert f"mục dài ở dòng {so} chỉ đưa các câu đầu, phần còn lại đọc tại dòng đó" in s.nguon
    assert not any("mục dài" in x for x in _slide(slides, "khoang_trong").nguon)


def test_mot_cau_dai_khong_bi_cat_giua_va_doan_van_xuoi_de_nguyen() -> None:
    dai = "Một câu " + "rất dài " * 60 + "hết."
    for c in (G.Cau(dai, 5, la_muc_ds=True), G.Cau("Ngắn. Hai câu.", 6, la_muc_ds=True), G.Cau(MUC_DAI, 7)):
        assert G.gon_muc_dai(c) is c
    hai = G.gon_muc_dai(G.Cau(dai + " Câu sau.", 8, la_muc_ds=True))
    assert hai.van == dai and hai.rut is True


def test_ket_cuc_chinh_luon_co_o_trang_bien_so_va_cau_noi_mat_ve_truoc_lay_sau_cung(dc) -> None:
    _dong, slides, _ten, _out = dc
    assert _cau(_slide(slides, "bien_so"), "Biến số") == [CHINH, "Phụ một: số lần khám.", "Phụ hai: số ngày nghỉ."]
    truoc, uu, sau, khac = ("Các bài còn lại chỉ xét một khâu.", "Khoảng trống của đề tài nằm ở cách đo.",
                            "Hai điểm này viết ở mục sau.", "Câu ở đoạn khác.")
    ds = [G.Cau(truoc, 5), G.Cau(uu, 5), G.Cau(sau, 5), G.Cau(khac, 7)]

    def _chon(so):
        return [c.van for c in G.chon_cau(ds, "dau", so, G._UU_TIEN_KHOANG_TRONG)]

    assert _chon(2) == [uu, sau], "câu nối đứng sau câu ưu tiên thì vẫn đủ ý"
    assert _chon(3) == [uu, sau, khac] and _chon(4) == [truoc, uu, sau, khac]


def test_nhan_phu_khong_dung_mot_minh_cuoi_trang() -> None:
    rong, doan = G.KHUNG_THAN[2], (CAU.format(7), False, True)
    khoi = [("chu", [("Nhãn A", True, False), doan, doan]), ("chu", [("Nhãn B", True, False), doan])]
    cao = sum(G._cao_khoi(("chu", [d]), 20, rong) for d in [*khoi[0][1], khoi[1][1][0]]) + 0.02
    trang = G._chia_trang(khoi, 20, cao, rong)
    assert [[d[0] for k in t for d in k[1]] for t in trang] == [["Nhãn A", CAU.format(7), CAU.format(7)],
                                                               ["Nhãn B", CAU.format(7)]]
    chat = G._chia_trang([("chu", [("Nhãn B", True, False), doan])], 20, 0.5, rong)
    assert [[d[0] for k in t for d in k[1]] for t in chat] == [["Nhãn B", CAU.format(7)]], "không có trang chỉ có nhãn"


def test_chan_trang_khong_mang_ten_tep_va_so_dong_con_ghi_chu_thi_co(dc) -> None:
    dong, slides, ten, out = dc
    (out / "h.png").write_bytes(b"x")
    dong = [*dong, "", "![H](h.png)", "", "**Hình 3.1. Sơ đồ mẫu**"]
    trang, _cb = G.dung_trang_pptx(slides, ten, dong, out, "DE_CUONG_X.md")
    assert not [t.chan for t in trang if ".md" in t.chan or "dòng" in t.chan or "mục dài" in t.chan]
    assert trang[0].chan == "Đề cương nộp Hội đồng" and "DE_CUONG_X.md" in trang[0].ghi
    (hinh,) = [t for t in trang if t.loai == "hinh"]
    assert hinh.chan == "Đề cương nộp: Hình 3.1" and f"Hình 3.1 ở dòng {len(dong)}" in hinh.ghi
    assert G._muc_ngan(["mục CHƯƠNG 3 «Dự kiến», dòng 5–9", "mục PHỤ LỤC A «Bảng», dòng 12–15",
                        "mục 2.1 «X», dòng 1–2"]) == "Chương 3; Phụ lục A; mục 2.1"


def test_tep_that_dat_va_phep_kiem_bat_duoc_trang_tran_hay_nhan_treo(dc) -> None:
    dong, slides, ten, out = dc
    trang, _cb = G.dung_trang_pptx(slides, ten, dong, out, "DE_CUONG_X.md")
    assert G.kiem_pptx(G.ghi_pptx(trang, out / "dat.pptx"), trang, dong) == []
    t = next(x for x in trang if x.tieu_de.startswith("5. "))
    goc = t.khoi
    t.khoi = [("chu", [(MUC_DAI, False, True)])]
    loi = G.kiem_pptx(G.ghi_pptx(trang, out / "tran.pptx"), trang, dong)
    assert [x for x in loi if x.endswith("chữ thân tràn xuống chân trang")] and len(loi) == 1
    t.khoi = [("chu", [*goc[0][1], ("Nhãn lẻ", True, False)])]
    loi = G.kiem_pptx(G.ghi_pptx(trang, out / "treo.pptx"), trang, dong)
    assert [x for x in loi if "nhãn phụ «Nhãn lẻ» đứng một mình cuối trang" in x] and len(loi) == 1
