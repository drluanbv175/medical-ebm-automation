"""Sơ đồ luồng của CHUỖI THỜI GIAN NGẮT QUÃNG đếm điểm thời gian, tách trước/sau mốc can thiệp (05/12/2026).

Vì sao có tệp này: kịch bản trọn vòng `thuan_tap_its` (PR #510, khoảng hở 10) cho ITS dùng CHUNG khuôn sơ đồ luồng
của thuần tập (`ve_bieu_do.MAU_SO_DO_LUONG["its"] = …["cohort"]`). Sổ `SO_DO_LUONG_<mã>.csv`, hình G6 và bản thảo G7
§1 vì vậy ghi «Hồ sơ trong khung chọn mẫu… / Đối tượng tiềm năng được tiếp cận» cho 48 THÁNG của một chuỗi tổng hợp;
khung đề cương còn chia «nhóm phơi nhiễm / không phơi nhiễm» không có thật. Đơn vị của ITS là điểm thời gian; chuỗi
trước và sau can thiệp là hai đoạn của mô hình hồi quy phân đoạn (Bernal 2017, PMID 27283160); điểm bị loại mang lý
do lọc theo chất lượng/độ sẵn có của dữ liệu thường quy (RECORD 2015 mục 13.1).

Khoá ở đây (mỗi chỗ nối một nhóm test):
* khuôn `ve_bieu_do.MAU_SO_DO_LUONG["its"]` (tiến cứu và hồi cứu) — trục chung + hai nhánh `NHANH_ITS`;
* G6 tự tạo đúng khuôn đó khi đề tài khai biến thể ITS (`hinh_g6.sinh` đọc `bien_the_thiet_ke.thiet_ke_hinh`), và sổ
  đã điền qua ĐÚNG bộ kiểm số học `bieu_do_bao_cao.kiem_so_hoc_luong`, n cuối = tổng hai giai đoạn;
* khung đề cương (`khung_bieu_bang._so_do`) lấy đúng khuôn của biến thể, không «nhóm phơi nhiễm»;
* G7 §1 (`khoi_tuyen_chon_g7` + `don_vi_tuyen_chon_g7`) nói «giai đoạn», đếm «điểm thời gian»;
* bộ giả lập (`TronVong._dem_giai_doan_its`) đếm điểm của từng giai đoạn và điểm thiếu kết cục từ dữ liệu ĐÃ KHOÁ;
* đề cương nộp (`so_do_chon`): bước thứ i của các nhánh gộp thành một bước, đúng thứ tự.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import bieu_do_bao_cao as BB  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hinh_g6 as HG6  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_its"]
_CU = ("hồ sơ", "đối tượng", "người", "tham gia", "phơi nhiễm")


def _meta_its() -> dict:
    return {"gate_params": {"G1": {BTTK.KHOA_G1: KB["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _so_da_dien(loai_truoc: int = 2) -> list:
    """Sổ ITS đã điền: 24 + 24 tháng phân tích; `loai_truoc` tháng trước can thiệp thiếu dữ liệu nguồn."""
    so = {"Điểm thời gian trong khung thời gian của chuỗi": 48 + loai_truoc}
    dong = []
    for r in VB.mau_so_do_luong("its", True):
        nh = r["nhanh"]
        if r["loai"] == "loai":
            k = loai_truoc if nh == VB.NHANH_ITS[0] else 0
            ly = "; ".join(f"{x.split(':')[0].strip()}: {k if i == 0 else 0}"
                           for i, x in enumerate(r["ly_do"].split(";")) if x.strip())
            dong.append({**r, "n": str(k), "ly_do": ly})
        elif r["buoc"] in so:
            dong.append({**r, "n": str(so[r["buoc"]])})
        else:
            dau = r["buoc"].startswith("Điểm thời gian trước") or r["buoc"].startswith("Điểm thời gian sau")
            dong.append({**r, "n": str(24 + (loai_truoc if dau and nh == VB.NHANH_ITS[0] else 0))})
    return dong


# ── khuôn
def test_khuon_its_dem_diem_thoi_gian_tach_truoc_sau_can_thiep():
    for hc in (False, True):
        mau = VB.mau_so_do_luong("its", hc)
        assert mau != VB.mau_so_do_luong("cohort", hc)
        assert [r["nhanh"] for r in mau if r["nhanh"]] == [VB.NHANH_ITS[0]] * 3 + [VB.NHANH_ITS[1]] * 3
        assert all(r["buoc"].startswith("Điểm thời gian") for r in mau), mau
        assert not [r for r in mau if any(x in (r["buoc"] + r["ly_do"]).casefold() for x in _CU)], mau
        assert mau[0] == {"buoc": "Điểm thời gian trong khung thời gian của chuỗi", "n": "", "loai": "chinh",
                          "nhanh": "", "ly_do": ""}
        dau = [next(r for r in mau if r["nhanh"] == nh) for nh in VB.NHANH_ITS]
        # hộp đầu nhánh tự nêu giai đoạn (khung đề cương in nhánh thành cột không tên)
        assert [d["buoc"] for d in dau] == ["Điểm thời gian trước can thiệp", "Điểm thời gian sau can thiệp"]
        loai = [r for r in mau if r["loai"] == "loai"]
        assert len(loai) == 2 and all(r["ly_do"] == VB.LY_DO_LOAI_ITS for r in loai)
        assert [x.split(":")[0].strip() for x in VB.LY_DO_LOAI_ITS.split(";") if x.strip()] == [
            "Thiếu dữ liệu nguồn", "Đổi định nghĩa đo lường", "Sự kiện đồng thời ảnh hưởng chuỗi", "Lý do khác"]
        assert mau[-1]["buoc"] == "Điểm thời gian đưa vào phân tích" and mau[-1]["loai"] == "chinh"


# ── G6: tạo mẫu theo biến thể, kiểm số học, n cuối
def test_g6_tao_mau_its_khi_de_tai_khai_bien_the(tmp_path):
    d = tmp_path / "ZZTEST-ITS"
    d.mkdir()
    (d / "study_meta.json").write_text(json.dumps(_meta_its(), ensure_ascii=False), encoding="utf-8", newline="\n")
    kq = HG6.sinh("ZZTEST-ITS", d, [], {}, "cohort")
    luong = next(h for h in kq["hinh"] if h.get("loai") == "so-do-luong")
    assert luong["trang_thai"] == "CHUA_DU_SO", luong
    with (d / HG6.TEP_LUONG.format(study="ZZTEST-ITS")).open(encoding="utf-8", newline="") as f:
        dong = list(csv.DictReader(f))
    assert [r["buoc"] for r in dong] == [r["buoc"] for r in VB.mau_so_do_luong("its")]
    # đề tài không khai biến thể vẫn nhận khuôn thuần tập
    d2 = tmp_path / "ZZTEST-COHORT"
    d2.mkdir()
    (d2 / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    HG6.sinh("ZZTEST-COHORT", d2, [], {}, "cohort")
    with (d2 / HG6.TEP_LUONG.format(study="ZZTEST-COHORT")).open(encoding="utf-8", newline="") as f:
        assert next(csv.DictReader(f))["buoc"] == "Đối tượng tiềm năng được tiếp cận"


def test_so_its_qua_kiem_so_hoc_va_n_cuoi_la_tong_hai_giai_doan():
    k = BB.kiem_so_hoc_luong(_so_da_dien())
    assert k["loi"] == [], k["loi"]
    assert set(k["nhanh"]) == {"", *VB.NHANH_ITS}
    assert HG6._n_cuoi_luong(k["nhanh"]) == 48
    sai = _so_da_dien()
    sai[0]["n"] = "49"  # trục chung không khớp tổng đầu hai giai đoạn
    assert any("tổng n đầu các nhánh" in x for x in BB.kiem_so_hoc_luong(sai)["loi"])


# ── khung đề cương
def test_khung_de_cuong_its_lay_khuon_bien_the_khong_chia_nhom_phoi_nhiem():
    for hc in (False, True):
        nc = KBB.NguCanh("cohort", [], {}, [], [], hoi_cuu=hc, bien_the="interrupted_time_series")
        k = KBB._so_do(nc)
        chu = json.dumps(k.dac_ta, ensure_ascii=False)
        assert k.ten == "Sơ đồ chọn điểm thời gian của chuỗi trước và sau can thiệp (theo STROBE/RECORD)"
        assert "Điểm thời gian trước can thiệp" in chu and "Điểm thời gian sau can thiệp" in chu, chu
        assert not any(x in chu.casefold() for x in ("phơi nhiễm", "hồ sơ", "đối tượng")), chu
        assert len(k.dac_ta["tach"]) == 2
        ghi = " ".join(k.ghi_chu)
        assert "thiếu dữ liệu nguồn" in ghi and "sự kiện đồng thời ảnh hưởng chuỗi" in ghi, ghi
    # sổ ITS còn là mẫu chung ⇒ khung coi là mẫu (không phải sổ riêng của đề tài)
    assert KBB._la_mau_chung_luong(VB.mau_so_do_luong("its", True), "its")
    # thuần tập không khai biến thể giữ khung cũ
    k = KBB._so_do(KBB.NguCanh("cohort", [], {}, [], [], hoi_cuu=True))
    assert "phơi nhiễm" in json.dumps(k.dac_ta, ensure_ascii=False)


# ── G7 §1
def test_g7_tuyen_chon_its_noi_giai_doan_dem_diem_thoi_gian():
    k = BB.kiem_so_hoc_luong(_so_da_dien())
    g3 = {"bien_the_co_mau": {"ma": "interrupted_time_series", "don_vi": "diem_thoi_gian", "n": 40}}
    assert G7.don_vi_tuyen_chon_g7(g3) == ("điểm thời gian", "giai đoạn")
    assert G7.don_vi_tuyen_chon_g7({}) == (None, "nhóm")
    van = " ".join(G7.khoi_tuyen_chon_g7(k, "cohort", *G7.don_vi_tuyen_chon_g7(g3)))
    assert "*Giai đoạn trước can thiệp:*" in van and "*Giai đoạn sau can thiệp:*" in van, van
    assert ("48 điểm thời gian được đưa vào phân tích (24 điểm thời gian ở giai đoạn trước can thiệp, 24 điểm thời "
            "gian ở giai đoạn sau can thiệp)") in van, van
    assert "Điểm thời gian bị loại: 2 điểm thời gian, vì thiếu dữ liệu nguồn (2)." in van, van
    assert "Điểm thời gian bị loại: không có điểm thời gian nào." in van, van
    assert "Nhóm" not in van and " người" not in van, van


def test_g7_tuyen_chon_thiet_ke_khac_giu_nhom_va_nguoi():
    k = {"nhanh": {"": [{"buoc": "Phân bổ ngẫu nhiên", "n": 20, "loai": "chinh", "ly_do": []}],
                   "Can thiệp": [{"buoc": "Được phân bổ nhóm can thiệp", "n": 10, "loai": "chinh", "ly_do": []},
                                 {"buoc": "Mất theo dõi", "n": 0, "loai": "loai", "ly_do": []},
                                 {"buoc": "Đưa vào phân tích", "n": 10, "loai": "chinh", "ly_do": []}],
                   "Chứng": [{"buoc": "Được phân bổ nhóm chứng", "n": 10, "loai": "chinh", "ly_do": []},
                             {"buoc": "Đưa vào phân tích", "n": 10, "loai": "chinh", "ly_do": []}]}}
    van = " ".join(G7.khoi_tuyen_chon_g7(k, "rct", *G7.don_vi_tuyen_chon_g7({})))
    assert "*Nhóm can thiệp:*" in van and "Mất theo dõi: không có người nào." in van, van
    assert "20 người được đưa vào phân tích (10 người ở nhóm can thiệp, 10 người ở nhóm chứng)" in van, van


# ── bộ giả lập: đếm từ dữ liệu đã khoá
def _tv(tmp_path, thieu_truoc=(), thieu_sau=(), n_total=None):
    tv = TV.TronVong("thuan_tap_its", tmp_path / "repo")
    tv.out.mkdir(parents=True)
    VB.ghi_mau_so_do_luong("its", tv.out / HG6.TEP_LUONG.format(study=tv.study), True)
    (tv.out / "05_clean_locked").mkdir()
    with (tv.out / "05_clean_locked" / "df_clean.abc.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_id", "thang_thu", "sau_can_thiep", "ty_le_kiem_soat"])
        for t in range(1, 49):
            sau = int(t > 24)
            thieu = t in (thieu_sau if sau else thieu_truoc)
            w.writerow([f"R{t:04d}", t, sau, "" if thieu else 50.0])
    n = 48 - len(thieu_truoc) - len(thieu_sau)
    tv.du_lieu = {"n": 48}
    (tv.out / "G6_SAP_ket_qua.json").write_text(json.dumps(
        {"phan_tich": [{"vai": "chinh", "uoc_luong": {"n_total": n if n_total is None else n_total}}]}),
        encoding="utf-8", newline="\n")
    return tv


DT_ITS = {"phan_tich": [{"vai": "chinh", "tham_so": {"loai_dac_thu": "chuoi_thoi_gian", "outcome": "ty_le_kiem_soat",
                                                     "thoi_diem": "thang_thu", "sau_can_thiep": "sau_can_thiep"}}]}


def _doc(tv) -> list:
    with (tv.out / HG6.TEP_LUONG.format(study=tv.study)).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_gia_lap_dem_giai_doan_its_tu_du_lieu_khoa(tmp_path):
    # 3 tháng trước + 1 tháng sau thiếu kết cục: 21 + 23 (chia đều 44 sẽ ra 22 + 22 — phân biệt được hai cách)
    tv = _tv(tmp_path, thieu_truoc=(3, 7, 9), thieu_sau=(30,))
    assert tv._dem_giai_doan_its(list(VB.NHANH_ITS), 44, DT_ITS) == {
        VB.NHANH_ITS[0]: (21, 3), VB.NHANH_ITS[1]: (23, 1)}
    assert tv._dien_so_do_luong(DT_ITS) is True
    dong = _doc(tv)
    k = BB.kiem_so_hoc_luong(dong)
    assert k["loi"] == [], k["loi"]
    assert HG6._n_cuoi_luong(k["nhanh"]) == 44
    n = {(r["nhanh"], r["buoc"]): r for r in dong}
    assert n[("", "Điểm thời gian trong khung thời gian của chuỗi")]["n"] == "48"
    assert n[(VB.NHANH_ITS[0], "Điểm thời gian trước can thiệp")]["n"] == "24"
    assert n[(VB.NHANH_ITS[0], "Điểm thời gian bị loại")]["ly_do"].startswith("Thiếu dữ liệu nguồn: 3;")
    assert n[(VB.NHANH_ITS[0], "Điểm thời gian đưa vào phân tích")]["n"] == "21"
    assert n[(VB.NHANH_ITS[1], "Điểm thời gian bị loại")]["n"] == "1"
    assert n[(VB.NHANH_ITS[1], "Điểm thời gian đưa vào phân tích")]["n"] == "23"


def test_gia_lap_its_khong_thieu_thi_khong_loai_va_lui_khi_lech_n(tmp_path):
    tv = _tv(tmp_path)
    assert tv._dien_so_do_luong(DT_ITS) is True
    n = {(r["nhanh"], r["buoc"]): r["n"] for r in _doc(tv)}
    assert n[(VB.NHANH_ITS[0], "Điểm thời gian bị loại")] == "0"
    assert n[("", "Điểm thời gian trong khung thời gian của chuỗi")] == "48"
    # N phân tích chính G6 khác số điểm có kết cục trong dữ liệu khoá ⇒ không đếm theo dữ liệu (lùi về cách chia chung)
    assert _tv(tmp_path / "b", n_total=47)._dem_giai_doan_its(list(VB.NHANH_ITS), 47, DT_ITS) == {}
    # sổ không phải khuôn ITS ⇒ không đếm theo giai đoạn
    assert tv._dem_giai_doan_its(["Can thiệp", "Chứng"], 48, DT_ITS) == {}


# ── đề cương nộp: thứ tự bước của sổ có nhánh
def test_so_do_chon_de_cuong_nop_gop_buoc_cung_vi_tri_cua_cac_nhanh(tmp_path):
    out = tmp_path / "ZZTEST-ITS"
    out.mkdir()
    n = type("N", (), {"out": out, "study": "ZZTEST-ITS", "meta": _meta_its(), "thiet_ke": "cohort"})()
    chinh, ly_do = SDC.so_do_chon(n)
    assert chinh == ["Điểm thời gian trong khung thời gian của chuỗi",
                     "Điểm thời gian trước can thiệp / điểm thời gian sau can thiệp",
                     "Điểm thời gian đưa vào phân tích"], chinh
    assert ly_do[:2] == ["Thiếu dữ liệu nguồn", "Đổi định nghĩa đo lường"], ly_do


def test_record_13_1_de_cuong_nop_its_dem_diem_thoi_gian(tmp_path):
    from types import SimpleNamespace  # noqa: PLC0415

    src = {("data_collection", "source"): ["hồ sơ bệnh án điện tử"]}
    n = SimpleNamespace(thiet_ke="cohort", g1={"exclusion_criteria": []}, out=tmp_path, study="X", meta=_meta_its(),
                        s=lambda *k: src.get(k))
    ra = SDC.chon_quan_the_thuong_quy(n, "Số liệu trích từ hồ sơ bệnh án điện tử.")
    assert "thiếu dữ liệu nguồn" in ra[0], ra
    assert ra[1].startswith("- Sơ đồ chọn ghi số điểm thời gian ở từng bước (điểm thời gian trong khung thời gian của "
                            "chuỗi → điểm thời gian trước can thiệp / điểm thời gian sau can thiệp → điểm thời gian "
                            "đưa vào phân tích)"), ra
    n.meta = {}
    assert SDC.chon_quan_the_thuong_quy(n, "Số liệu trích từ hồ sơ bệnh án điện tử.")[1].startswith(
        "- Sơ đồ chọn ghi số người ở từng bước")
