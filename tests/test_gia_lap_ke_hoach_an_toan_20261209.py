"""Giả lập trọn vòng: kế hoạch an toàn 5 mục (G2-AUTO-07) của mọi kịch bản thử nghiệm — 09/12/2026.

Lỗi đo được: 11 kịch bản RCT của giả lập không khai mục an toàn nào. Ô khung «[CẦN — chủ nhiệm điền]» của
`G2_SAFETY_PLAN_<mã>.md` lấy nhãn từ chính nội dung ô («chu nhiem dien») ⇒ khớp mẫu «chu nhiem» của TRA_LOI_CHUNG ⇒ bước
điền chung ghi TÊN chủ nhiệm («BS. Nguyễn Văn A») vào cả 5 mục (định nghĩa biến cố, báo cáo, quy tắc dừng, DSMB, phiếu
biến cố) và G2 vẫn PASS vì G2-AUTO-07 chỉ soát mục có chữ.

Sửa tại nguồn, ba lớp:
1. `phan_loai_o`: ô chỉ ghi VAI người điền lấy nhãn từ TIÊU ĐỀ MỤC, không so nội dung ô với mẫu câu trả lời.
2. `TronVong._dien_ke_hoach_an_toan`: tệp còn ô khung sau khi chép hồ sơ ⇒ DỪNG (ValueError ⇒ «bước sập»), không để bước
   điền chung lấp «chưa có thông tin».
3. Hồ sơ: mọi kịch bản thử nghiệm khai đủ 5 mục, khớp SAP của chính nó (biến cố của «kết cục an toàn», không phân tích
   giữa kỳ, không lập DMC) và đặc thù thiết kế (cụm, bậc thang, bắt chéo).

Không gọi mạng, không chạy giả lập trọn vòng (chạy bằng CI `gia-lap-16.yml`).
"""
from __future__ import annotations

import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g2_quality_gate as G2Q  # noqa: E402
import gia_lap_dinh_ky as GLD  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402

KHUNG_O = "[CẦN — chủ nhiệm điền]"
SO_MUC = [so for so, _ in G2Q.MUC_KE_HOACH_AN_TOAN]


def _tat_ca() -> dict:
    return {**GLD.KICH_BAN, **TV._kich_ban_kho()}


def _doi_ke_hoach(kb: dict) -> bool:
    """Kịch bản mà G2 đòi kế hoạch an toàn: RCT (luôn là thử nghiệm) hoặc PI đã xác nhận kế hoạch an toàn."""
    hs = kb.get("ho_so_tron_vong") or {}
    return kb.get("thiet_ke") == "rct" or (hs.get("G2") or {}).get("safety_plan_confirmed") is True


_DOI = sorted(m for m, kb in _tat_ca().items() if _doi_ke_hoach(kb))
_RCT = sorted(m for m, kb in _tat_ca().items() if kb.get("thiet_ke") == "rct")


def _tra_loi_g4(kb: dict) -> list:
    """Câu trả lời G4 theo ĐÚNG thứ tự TronVong.g4 dùng: hồ sơ kịch bản → TRA_LOI_G4_RCT (chỉ RCT) → TRA_LOI_CHUNG."""
    hs = kb.get("ho_so_tron_vong") or {}
    rct = list(TV.TRA_LOI_G4_RCT) if kb.get("thiet_ke") == "rct" else []
    return list(hs.get("tra_loi_G4", [])) + rct + list(TV.TRA_LOI_CHUNG)


def _tra_loi_dau(tra_loi: list, nhan: str) -> str:
    return next((v for mau, v in tra_loi if re.search(mau, nhan)), "")


def test_glat_moi_kich_ban_doi_ke_hoach_an_toan_deu_khai_du_5_muc():
    """Chủ nhiệm chỉ xác nhận (safety_plan_confirmed) khi đã viết đủ 5 mục — mọi RCT và mọi thử nghiệm khác."""
    assert len(_RCT) >= 11 and set(_RCT) <= set(_DOI), (_RCT, _DOI)
    loi = {}
    for ma in _DOI:
        kh = (_tat_ca()[ma].get("ho_so_tron_vong") or {}).get("ke_hoach_an_toan") or {}
        van_de = []
        if sorted(kh) != SO_MUC:
            van_de.append(f"khoá {sorted(kh)}")
        for so, v in kh.items():
            if not str(v).strip() or "[CẦN" in str(v) or TV.TEN_CHU_NHIEM in str(v) or len(str(v).split()) < 15:
                van_de.append(f"mục {so} trống/ô [CẦN]/tên người/quá ngắn")
        if van_de:
            loi[ma] = van_de
    assert not loi, loi


@pytest.mark.parametrize("ma", _DOI)
def test_glat_bien_co_ke_hoach_khop_ket_cuc_an_toan_sap(ma):
    """Mục 1 (định nghĩa biến cố) kể đủ các biến cố mà «kết cục an toàn» SAP của CHÍNH kịch bản liệt kê trong ngoặc."""
    kb = _tat_ca()[ma]
    sap = _tra_loi_dau(_tra_loi_g4(kb), "ket cuc an toan")
    m = re.search(r"\(([^)]*)\)", sap)
    assert m, f"{ma}: «kết cục an toàn» của SAP không liệt kê biến cố trong ngoặc: {sap!r}"
    bien_co = [x.strip() for x in m.group(1).split(",") if x.strip()]
    muc1 = kb["ho_so_tron_vong"]["ke_hoach_an_toan"]["1"]
    assert bien_co and not [x for x in bien_co if x not in muc1], (bien_co, muc1)


@pytest.mark.parametrize("ma", _RCT)
def test_glat_ke_hoach_khop_sap_khong_giua_ky_khong_dmc(ma):
    """Mục 3 (quy tắc dừng) và mục 4 (DSMB) nói ĐÚNG điều SAP của RCT đã chốt: không phân tích giữa kỳ, không
    lập DMC."""
    kb = _tat_ca()[ma]
    tl = _tra_loi_g4(kb)
    kh = kb["ho_so_tron_vong"]["ke_hoach_an_toan"]
    assert _tra_loi_dau(tl, "co phan tich giua ky khong") == "Không"
    assert "không có phân tích giữa kỳ" in kh["3"] and "Hội đồng Đạo đức yêu cầu" in kh["3"], kh["3"]
    assert _tra_loi_dau(tl, "co dmc khong") == "Không"
    assert kh["4"].startswith("Không lập DSMB/DMC:"), kh["4"]


def test_glat_ke_hoach_dac_thu_thiet_ke_cum_bac_thang_bat_cheo():
    """Thiết kế theo cụm nêu quy tắc dừng theo cụm; bậc thang phân tích theo giai đoạn; bắt chéo quy biến cố về điều
    kiện và giai đoạn (CONSORT mở rộng cho cụm / bậc thang / bắt chéo)."""
    tat = _tat_ca()
    cum = [m for m in _RCT if {"cum", "buoc_thang"} & set(tat[m].get("bien_the") or {})]
    assert sorted(cum) == ["rct_buoc_thang", "rct_cum"], cum
    for m in cum:
        assert "Từng cụm: " in tat[m]["ho_so_tron_vong"]["ke_hoach_an_toan"]["3"], m
    bt = tat["rct_buoc_thang"]["ho_so_tron_vong"]["ke_hoach_an_toan"]["3"]
    assert "giai đoạn của phòng khám theo lịch bậc thang" in bt and "đúng bước đã ngẫu nhiên hoá" in bt, bt
    bc = tat["rct_bat_cheo"]["ho_so_tron_vong"]["ke_hoach_an_toan"]
    assert "trình tự được phân bổ" in bc["3"] and "điều kiện đang nhận và giai đoạn xảy ra" in bc["5"], bc
    assert "thời gian rửa thải" in bc["1"] and "hết giai đoạn thứ hai" in bc["1"], bc["1"]
    kk = tat["rct_khong_kem"]["ho_so_tron_vong"]["ke_hoach_an_toan"]
    assert "chuyển sang tái khám trực tiếp" in kk["3"] and "hình thức tái khám" in kk["5"], kk


def test_glat_tieu_de_muc_truoc():
    s = "# Tệp\n\n## 3. Quy tắc dừng (từng người)\n\nchữ\n[CẦN — chủ nhiệm điền]\n"
    assert TV.tieu_de_muc_truoc(s, s.index("[CẦN")) == "Quy tắc dừng (từng người)"
    assert TV.tieu_de_muc_truoc(s, s.index("## 3")) == "Tệp"
    assert TV.tieu_de_muc_truoc("[CẦN — chủ nhiệm điền]", 0) == ""


def test_glat_o_chi_ghi_vai_lay_nhan_tieu_de_khong_dien_ten():
    """Ô khung kế hoạch an toàn: nhãn = tiêu đề mục, không ai khai ⇒ «chưa có hồ sơ» — KHÔNG điền tên chủ nhiệm.
    Ô có nhãn trường thật «Chủ nhiệm đề tài:» vẫn nhận tên chủ nhiệm (phép sửa chỉ chạm ô chỉ ghi vai)."""
    tra = list(TV.TRA_LOI_G2_CHUNG) + list(TV.TRA_LOI_CHUNG)
    o = TV.phan_loai_o(G2Q.khung_ke_hoach_an_toan("ZZ-GLAT"), "G2", "G2_SAFETY_PLAN_ZZ-GLAT.md", {}, {}, "rct",
                       tra, {})
    assert [x["nhan"] for x in o] == [re.sub(r"^\d+\.\s*", "", t) for _, t in G2Q.MUC_KE_HOACH_AN_TOAN]
    assert {x["loai"] for x in o} == {"chua_co_ho_so"} and TV.TEN_CHU_NHIEM not in {x["dien"] for x in o}, o
    khong_tieu_de = TV.phan_loai_o(f"{KHUNG_O}\n", "G2", "x.md", {}, {}, "rct", tra, {})
    assert [x["loai"] for x in khong_tieu_de] == ["chua_co_ho_so"], khong_tieu_de
    co_nhan = TV.phan_loai_o("Chủ nhiệm đề tài: [CẦN]\n", "G2", "x.md", {}, {}, "rct", tra, {})
    assert [x["dien"] for x in co_nhan] == [TV.TEN_CHU_NHIEM], co_nhan


def _stub(tmp_path: Path, ma: str = "rct_nhi_phan", study: str = "ZZ-GLAT") -> types.SimpleNamespace:
    return types.SimpleNamespace(out=tmp_path, study=study, ma=ma)


def test_glat_dien_ke_hoach_dung_khi_ho_so_thieu_muc(tmp_path):
    """Tệp kế hoạch an toàn còn ô khung sau khi chép ⇒ giả lập DỪNG (ValueError nêu đúng mục thiếu); G2 không đòi kế
    hoạch an toàn (không có tệp) ⇒ không làm gì."""
    st = _stub(tmp_path)
    assert TV.TronVong._dien_ke_hoach_an_toan(st, None) is None  # chưa có tệp
    tep = tmp_path / G2Q.ten_ke_hoach_an_toan(st.study)
    tep.write_text(G2Q.khung_ke_hoach_an_toan(st.study), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match=r"rct_nhi_phan: .*mục 1, 2, 3, 4, 5"):
        TV.TronVong._dien_ke_hoach_an_toan(st, None)
    kh = {so: f"Nội dung mục {so} do chủ nhiệm khai đầy đủ." for so in SO_MUC if so != "3"}
    with pytest.raises(ValueError, match=r"chưa khai mục 3 "):
        TV.TronVong._dien_ke_hoach_an_toan(st, kh)
    assert "Nội dung mục 1" in tep.read_text(encoding="utf-8")  # mục đã khai vẫn được chép trước khi dừng


@pytest.mark.parametrize("ma", _RCT)
def test_glat_ke_hoach_rct_chep_vao_tep_qua_g2_auto_07(ma, tmp_path):
    """Chép hồ sơ 5 mục của từng RCT vào khung do run_g2_auto dựng ⇒ không còn ô, không có tên chủ nhiệm, G2-AUTO-07
    PASS khi chủ nhiệm đã xác nhận."""
    hs = _tat_ca()[ma]["ho_so_tron_vong"]
    st = _stub(tmp_path, ma=ma)
    tep = tmp_path / G2Q.ten_ke_hoach_an_toan(st.study)
    tep.write_text(G2Q.khung_ke_hoach_an_toan(st.study), encoding="utf-8", newline="\n")
    TV.TronVong._dien_ke_hoach_an_toan(st, hs["ke_hoach_an_toan"])
    text = tep.read_text(encoding="utf-8")
    assert "[CẦN" not in text and TV.TEN_CHU_NHIEM not in text
    meta = {"gate_params": {"G2": {"safety_plan_confirmed": hs["G2"]["safety_plan_confirmed"]}}}
    tt, bc = G2Q.kiem_ke_hoach_an_toan(tmp_path, st.study, "rct", meta)
    assert tt == "PASS", bc
