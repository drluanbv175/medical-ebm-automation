"""Cách tính SAP định trước ở G6 (23/12/2026) — phần ĐỌC SAP và ĐỐI CHIẾU: chữ SAP → hợp đồng v7 → đặc tả G6 → cổng
G6-AUTO-09 và gói ký G4. Không nạp bộ máy thống kê, nên mỗi đột biến của phần này chạy nhanh. Phần tính số ở
`test_cach_tinh_sap_g6_20261223.py`, hình ở `test_cach_tinh_sap_hinh_20261223.py`, dòng lệnh ở
`test_cach_tinh_sap_g6_cli_20261223.py`."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CS  # noqa: E402
import dung_goi_ky as DGK  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402

from tests.test_hop_dong_sap_20261123 import MA, _sap, _thu_muc  # noqa: E402

KHONG = {"trung_thoi_diem": None, "cox_nhieu_nhanh": None, "cach_gop": None}
COX = {"time": "t", "event": "e", "group": "g"}
GOP = {"loai_dac_thu": "gop", "nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1",
       "su_kien_chung": "c", "n_chung": "n0"}


def _pt(ts: dict, vai: str = "chinh", ma: str = "PT") -> dict:
    return {"id": ma, "vai": vai, "tham_so": ts}


def _sap_ct(chinh: dict | None = None, do_nhay: dict | None = None, mo_ho: list | None = None) -> dict:
    return {"noi_dung": {"cach_tinh": {"chinh": {**KHONG, **(chinh or {})}, "do_nhay": do_nhay or {},
                                       "mo_ho": mo_ho or []}}}


# ───────────────────────────────── bộ đọc SAP ─────────────────────────────────
@pytest.mark.parametrize("cau, khoa, gia", [
    ("Hồi quy Cox, trùng thời điểm theo Breslow", "trung_thoi_diem", "breslow"),
    ("coxph(Surv(t, e) ~ g, ties = \"breslow\")", "trung_thoi_diem", "breslow"),
    ("Xử lý biến cố trùng kiểu Breslow thay cho Efron", "trung_thoi_diem", "breslow"),
    ("Hồi quy Cox với xấp xỉ Efron", "trung_thoi_diem", "efron"),
    ("Một mô hình Cox chung cho cả ba nhóm, báo HR từng cặp", "cox_nhieu_nhanh", "chung"),
    ("A single Cox model with treatment arm as a three-level factor", "cox_nhieu_nhanh", "chung"),
    ("Gộp RR với trọng số Mantel–Haenszel kiểu RevMan", "cach_gop", "mantel_haenszel"),
    ("Mantel-Haenszel cho hiệu ứng cố định, nghịch đảo phương sai cho ngẫu nhiên", "cach_gop", "mantel_haenszel"),
    ("Gộp nghịch đảo phương sai (DerSimonian–Laird)", "cach_gop", "nghich_dao"),
])
def test_doc_cach_tinh_sap_nhan_loi_khai(cau, khoa, gia):
    ct = HD.cach_tinh_sap(cau)
    assert ct == {"chinh": {**KHONG, khoa: gia}, "do_nhay": {k: [] for k in KHONG}, "mo_ho": []}


@pytest.mark.parametrize("cau", [
    "Kiểm đồng nhất OR giữa các tầng bằng Breslow–Day",
    "So đường sống còn bằng kiểm định Gehan–Breslow; độ dày Breslow là hiệp biến",
    "Kiểm đồng nhất OR giữa các tầng theo phương pháp Breslow–Day",
    "Hồi quy Cox, trùng thời điểm theo mặc định của phần mềm, độ dày Breslow là hiệp biến",
    "KTC bootstrap Efron–Tibshirani, 2000 lần",
    "Hồi quy Cox (Breslow 1974)",
    "Hồi quy Cox, không dùng xấp xỉ Breslow cho trùng thời điểm",
    "Mô hình Cox chung frailty cho tái phát",
    "Hồi quy Cox [CẦN THỐNG KÊ VIÊN: trùng thời điểm theo Breslow hay Efron]",
    "Hồi quy Cox; hazard ratio",
])
def test_doc_cach_tinh_sap_khong_nhan_nham(cau):
    assert HD.cach_tinh_sap(cau)["chinh"] == KHONG and HD.cach_tinh_sap(cau)["mo_ho"] == []


def test_doc_cach_tinh_sap_do_nhay_va_mo_ho():
    dn = HD.cach_tinh_sap("Cox, trùng thời điểm theo Efron", "", "- Trùng thời điểm theo Breslow")
    assert dn["chinh"]["trung_thoi_diem"] == "efron" and dn["do_nhay"]["trung_thoi_diem"] == ["breslow"]
    assert HD.cach_tinh_sap("Cox theo Efron. Độ nhạy: trùng thời điểm theo Breslow") == {
        "chinh": {**KHONG, "trung_thoi_diem": "efron"}, "mo_ho": [],
        "do_nhay": {"trung_thoi_diem": ["breslow"], "cox_nhieu_nhanh": [], "cach_gop": []}}
    mo_ho = HD.cach_tinh_sap("Trùng thời điểm theo Efron", "Trùng thời điểm theo Breslow")
    assert mo_ho["mo_ho"] == ["trung_thoi_diem"] and mo_ho["chinh"]["trung_thoi_diem"] is None


def test_hop_dong_v7_mang_cach_tinh_va_v6_van_hop_le(tmp_path):
    assert HD.SCHEMA == "ebm.g4_sap_contract/7" and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V6] == HD.KHOA_V6
    nd = HD.rut_noi_dung(_sap(pp4="Hồi quy Cox, trùng thời điểm theo Breslow; một mô hình Cox chung cho cả ba nhóm"))
    assert nd["cach_tinh"]["chinh"] == {**KHONG, "trung_thoi_diem": "breslow", "cox_nhieu_nhanh": "chung"}
    assert HD.rut_noi_dung(_sap())["cach_tinh"]["chinh"] == KHONG  # SAP cũ không khai ⇒ mặc định của bộ máy
    assert "cach_tinh" not in HD.KHOA_V6


# ───────────────────────────────── đặc tả G6 ↔ SAP, hai chiều ─────────────────────────────────
def test_dac_ta_hai_chieu_voi_sap():
    br = _sap_ct({"trung_thoi_diem": "breslow"})
    loi = CS.kiem_cach_tinh_sap([_pt(COX)], br)
    assert len(loi) == 1 and "SAP §4 định trước trung_thoi_diem = breslow" in loi[0]
    assert CS.kiem_cach_tinh_sap([_pt({**COX, "trung_thoi_diem": "breslow"})], br) == []
    # SAP không khai ⇒ không được tự chọn sau khi thấy số
    loi = CS.kiem_cach_tinh_sap([_pt({**COX, "trung_thoi_diem": "breslow"})], _sap_ct())
    assert len(loi) == 1 and "SAP không định trước" in loi[0]
    assert CS.kiem_cach_tinh_sap([_pt(COX), _pt(GOP)], _sap_ct()) == []
    # phân tích phụ, nhóm con cũng phải đúng cách của SAP
    assert CS.kiem_cach_tinh_sap([_pt(COX, "nhom_con")], br)
    mh = _sap_ct({"cach_gop": "mantel_haenszel"})
    assert "cach_gop = mantel_haenszel" in CS.kiem_cach_tinh_sap([_pt(GOP)], mh)[0]
    assert CS.kiem_cach_tinh_sap([_pt({**GOP, "cach_gop": "mantel_haenszel"})], mh) == []
    # «Mantel–Haenszel» trong SAP của thử nghiệm (kiểm định phân tầng) không đụng tới phân tích không phải gộp
    assert CS.kiem_cach_tinh_sap([_pt(COX), _pt({"outcome": "y", "group": "g"})], mh) == []


def test_dac_ta_do_nhay_mo_ho_va_khoa_thua():
    sap = _sap_ct({"trung_thoi_diem": "efron"}, {"trung_thoi_diem": ["breslow"]})
    assert "không phân tích độ nhạy nào" in CS.kiem_cach_tinh_sap([_pt(COX)], sap)[0]
    dn = _pt({**COX, "trung_thoi_diem": "breslow"}, "do_nhay", "DN")
    assert CS.kiem_cach_tinh_sap([_pt(COX), dn], sap) == []
    assert CS.kiem_cach_tinh_sap([_pt(COX), dn], _sap_ct())  # độ nhạy cũng phải do SAP khai
    assert "hai cách trái nhau" in CS.kiem_cach_tinh_sap([_pt(COX)], _sap_ct(mo_ho=["trung_thoi_diem"]))[0]
    thua = CS.kiem_cach_tinh_sap([_pt({"outcome": "y", "group": "g", "trung_thoi_diem": "breslow"})], _sap_ct())
    assert len(thua) == 1 and "không dùng tới" in thua[0]
    loi = CS.kiem_cach_tinh_sap([_pt({**COX, "cox_nhieu_nhanh": "chung", "don_vi_phoi_nhiem": 5})],
                                _sap_ct({"cox_nhieu_nhanh": "chung"}))
    assert len(loi) == 1 and "don_vi_phoi_nhiem" in loi[0]


def test_dac_ta_gia_tri_co_va_truyen_xuong_dong_lenh(tmp_path):
    for khoa, sai in (("trung_thoi_diem", "exact"), ("cox_nhieu_nhanh", True), ("cach_gop", "peto")):
        assert CS._kiem_gia_tri(khoa, CS.THAM_SO[khoa][1], sai) and "phải thuộc" in CS._kiem_gia_tri(
            khoa, CS.THAM_SO[khoa][1], sai)[0]
        for dung in HD.CACH_TINH[khoa]:
            assert CS._kiem_gia_tri(khoa, CS.THAM_SO[khoa][1], dung) == []
    lenh = CS.doi_so_run_stats(_pt({**COX, "trung_thoi_diem": "breslow", "cox_nhieu_nhanh": "chung"}))
    assert lenh[lenh.index("--trung-thoi-diem") + 1] == "breslow"
    assert lenh[lenh.index("--cox-nhieu-nhanh") + 1] == "chung"
    lenh = CS.doi_so_run_stats(_pt({**GOP, "cach_gop": "mantel_haenszel"}))
    assert lenh[lenh.index("--cach-gop") + 1] == "mantel_haenszel"
    # qua đúng hàm `kiem` của đặc tả, SAP là tệp thật
    d = _thu_muc(tmp_path, _sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow"))
    dt = {"nguon_sap": HD.ten_sap(MA), "sha256_sap": CS.sha256_tep(d / HD.ten_sap(MA)),
          "phan_tich": [{**_pt(COX), "sap_muc": "§4", "mo_ta": "Cox"}]}
    assert [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "SAP §4 định trước trung_thoi_diem = breslow" in x]


# ───────────────────────────────── cổng G6, hình, gói ký ─────────────────────────────────
def test_cong_g6_auto_09_doi_chieu_cach_da_chay():
    br = _sap_ct({"trung_thoi_diem": "breslow"})["noi_dung"]
    cox = {"time": "t", "event": "e", "group": "g", "so_muc_nhom": 2}
    loi = G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": {**cox, "trung_thoi_diem": "efron"}})
    assert len(loi) == 1 and "SAP định trước trung_thoi_diem = breslow" in loi[0]
    assert G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": {**cox, "trung_thoi_diem": "breslow"}}) == []
    assert G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": cox})  # tóm tắt không ghi ⇒ đã chạy mặc định
    trong = _sap_ct()["noi_dung"]
    assert G6Q.loi_cach_tinh_da_chay(trong, {"dac_ta_phan_tich": cox}) == []
    assert G6Q.loi_cach_tinh_da_chay(trong, {"dac_ta_phan_tich": {**GOP, "cach_gop": "mantel_haenszel"}})
    assert G6Q.loi_cach_tinh_da_chay(_sap_ct(mo_ho=["trung_thoi_diem"])["noi_dung"], {"dac_ta_phan_tich": cox})
    # nối vào đúng phép đối chiếu của G6-AUTO-09
    hd = {"phan_tich_chinh": {"ho_mo_hinh": ["cox"]}, **br}
    tom = {"survival": {"adjusted": {"HR": 2.0, "CI_95": [1.1, 3.0]}}, "dac_ta_phan_tich": cox}
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay(hd, tom)
    assert dat is False and "breslow" in ct
    tom["dac_ta_phan_tich"] = {**cox, "trung_thoi_diem": "breslow"}
    assert G6Q.doi_chieu_hop_dong_da_chay(hd, tom)[0] is True


def test_hinh_g6_truyen_cach_tinh_tu_dac_ta():
    """Hai chỗ nối ở hinh_g6: cách trùng thời điểm vào hình KM, «DL-MH» vào hình gộp (khớp DÒNG THI HÀNH)."""
    dong = [d.split("#")[0] for d in (ROOT / "tools" / "hinh_g6.py").read_text(encoding="utf-8").splitlines()]
    ma = "\n".join(dong)
    assert re.search(r'SC\.ve_km\(t, e, nhom,[^)]*\),[^)]*trung_thoi_diem=ts\.get\("trung_thoi_diem"\)', ma)
    assert 'CACH_GOP_HINH[ts.get("cach_gop") or "nghich_dao"]' in ma


def test_goi_ky_g4_neu_cach_tinh_va_sap_mo_ho(tmp_path):
    d = tmp_path / "a"
    d.mkdir()
    (d / f"G4_A5_SAP_FINAL_{MA}.md").write_text(_sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow"),
                                                encoding="utf-8", newline="\n")
    x = DGK.g6_chay_duoc_sap(d, MA)
    assert x["ket"] == "CHAY_DUOC" and x["cach_tinh"] == ["trùng thời điểm theo Breslow"]
    assert any("Cách tính SAP định trước: trùng thời điểm theo Breslow" in m for m in DGK._dong_g6_chay_duoc(x))
    (d / f"G4_A5_SAP_FINAL_{MA}.md").write_text(
        _sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow; trùng thời điểm theo Efron"), encoding="utf-8",
        newline="\n")
    x = DGK.g6_chay_duoc_sap(d, MA)
    assert x["ket"] == "SAP_MO_HO" and x["cach_tinh_mo_ho"]
    md = DGK._dong_g6_chay_duoc(x)
    assert "`SAP_MO_HO`" in md[0] and "sửa trước khi khoá" in "\n".join(md)
