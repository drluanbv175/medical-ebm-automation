"""Hợp đồng SAP nguồn «suy từ bản ký» phải có SỔ CÁI chứng minh — cả khi ĐỌC, không chỉ khi lập (02/12/2026).

Đo được 02/12/2026: `exports/btm-dtd2-ngoai-tru-BVQY175/G4_SAP_CONTRACT_…json` mang `"nguon": "suy_tu_ban_ky"` (lập
23/11, trước luật drluanbv175/EBM-drluanbv175#544), BTM không có `approval_ledger.json` ở đâu cả (chưa ký cổng nào),
vậy mà `hop_dong_sap.py kiem` vẫn in «✓ hợp đồng hợp lệ (suy_tu_ban_ky)» và `chay_sap_g6 kiem` coi hợp đồng là hợp lệ.
Luật #544 chỉ chặn lúc `ghi --suy-tu-ban-ky`; `kiem`/`doc` không soi lại nhãn nguồn. Nay: không chứng minh được ⇒ lỗi
«CHƯA ĐO ĐƯỢC», nơi tiêu thụ CHẶN; xoá tệp hợp đồng (rơi về suy tại chỗ) cũng không thành đường vòng.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hop_dong_sap as HD  # noqa: E402
from test_hop_dong_sap_20261123 import MA, _sap, _so_cai_g4, _thu_muc  # noqa: E402

THAT = "btm-dtd2-ngoai-tru-BVQY175"  # nằm trong danh sách đề tài thật của gate_contract


def _lap_tep_suy(d: Path, ma: str = MA) -> dict:
    """Ghi thẳng tệp hợp đồng «suy từ bản ký» như các bản lập TRƯỚC luật #544 (không qua kiểm sổ cái của `ghi`)."""
    hd = HD.lap((d / HD.ten_sap(ma)).read_text(encoding="utf-8"), ma, d, HD.NGUON_SUY)
    HD.luu(d, ma, hd)
    return hd


def _chua_do(loi: list) -> bool:
    return len(loi) == 1 and "CHƯA ĐO ĐƯỢC" in loi[0] and "suy từ bản ký" in loi[0]


# (a) suy từ bản ký + KHÔNG có sổ cái ⇒ chưa đo được (không bao giờ xanh)
def test_tep_suy_tu_ban_ky_khong_so_cai_la_chua_do_duoc(tmp_path):
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    hd, loi = HD.doc(d, MA)
    assert hd is not None and hd["nguon"] == HD.NGUON_SUY
    assert HD.kiem(d, MA, hd) == []  # khớp văn bản SAP — lỗi duy nhất là thiếu chứng minh
    assert _chua_do(loi) and "không có sổ cái" in loi[0], loi
    assert HD.doc_hop_le(d, MA) is None


def test_so_cai_khong_co_g4_trung_noi_dung_la_chua_do_duoc(tmp_path):
    """Sổ cái có nhưng phê duyệt G4 là của bản SAP KHÁC (SAP sửa sau khi ký) ⇒ chưa đo được, nêu đúng lý do."""
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    sap_p = d / HD.ten_sap(MA)
    _so_cai_g4(d, sap_p)
    sap_p.write_text(_sap(cl6="Multiple Imputation (MI, m=50, method=pmm)"), encoding="utf-8", newline="\n")
    _lap_tep_suy(d)
    loi = HD.doc(d, MA)[1]
    assert _chua_do(loi) and "không có phê duyệt G4 trùng nội dung" in loi[0], loi


def test_xoa_tep_hop_dong_khong_thanh_duong_vong(tmp_path):
    """Không có tệp ⇒ suy tại chỗ (`tep_vang`) — cùng luật chứng minh, không trả về hợp lệ."""
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    hd, loi = HD.doc(d, MA)
    assert hd is not None and hd.get("tep_vang") and _chua_do(loi), loi


# (b) suy từ bản ký + sổ cái có G4 trùng nội dung ⇒ hợp lệ
def test_so_cai_co_g4_trung_noi_dung_la_hop_le(tmp_path):
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    _so_cai_g4(d, d / HD.ten_sap(MA))
    _lap_tep_suy(d)
    hd, loi = HD.doc(d, MA)
    assert loi == [] and hd["nguon"] == HD.NGUON_SUY and not hd.get("tep_vang")
    assert HD.doc_hop_le(d, MA) is not None


def test_worktree_goc_so_cai_chi_doc_so_cai_cay_chinh(tmp_path):
    """Ở worktree sổ cái không có cạnh SAP: không --goc-so-cai ⇒ chưa đo được; có ⇒ đọc sổ cái cây chính (chỉ đọc)."""
    chinh, wt = tmp_path / "chinh", tmp_path / "wt"
    sap_chinh = _thu_muc(chinh, _sap(), tong_hop=False) / HD.ten_sap(MA)
    so_cai = _so_cai_g4(sap_chinh.parent, sap_chinh)
    truoc = so_cai.read_bytes()
    d = _thu_muc(wt, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    assert _chua_do(HD.doc(d, MA)[1])
    hd, loi = HD.doc(d, MA, goc_so_cai=chinh)
    assert loi == [] and hd["nguon"] == HD.NGUON_SUY
    assert HD.doc_hop_le(d, MA, goc_so_cai=chinh) is not None
    assert so_cai.read_bytes() == truoc and not (d / "approval_ledger.json").exists()


# (c) nguồn «sinh khi dựng» không đổi hành vi
def test_nguon_sinh_khi_dung_khong_doi_hanh_vi(tmp_path):
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    sap_p = d / HD.ten_sap(MA)
    moi, hd = HD.gan_vao_sap(sap_p.read_text(encoding="utf-8"), MA, d)
    sap_p.write_text(moi, encoding="utf-8", newline="\n")
    HD.luu(d, MA, hd)
    hd2, loi = HD.doc(d, MA)  # không có sổ cái — nguồn sinh khi dựng không cần chứng minh chữ ký
    assert loi == [] and hd2["nguon"] == HD.NGUON_SINH
    assert HD.kiem_cho_khoa(d, MA) == []


# ngoại lệ duy nhất: đề tài tổng hợp không thuộc danh sách đề tài thật
def test_de_tai_tong_hop_duoc_mien_chung_minh(tmp_path):
    d = _thu_muc(tmp_path, _sap(), tong_hop=True)
    _lap_tep_suy(d)
    assert HD.doc(d, MA)[1] == []
    assert HD.doc(d, MA)[0] is not None


def test_de_tai_that_tu_danh_dau_tong_hop_van_phai_chung_minh(tmp_path):
    """Đề tài THẬT (danh sách chặn của gate_contract) tự khai study_kind = synthetic_test vẫn phải có sổ cái."""
    d = tmp_path / "exports" / THAT
    d.mkdir(parents=True)
    (d / HD.ten_sap(THAT)).write_text(_sap(), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(json.dumps({"study_kind": "synthetic_test"}), encoding="utf-8", newline="\n")
    _lap_tep_suy(d, THAT)
    assert _chua_do(HD.doc(d, THAT)[1])
    _so_cai_g4(d, d / HD.ten_sap(THAT))
    assert HD.doc(d, THAT)[1] == []


# nơi tiêu thụ: CLI `kiem` và chay_sap_g6 không báo xanh
def test_cli_kiem_bao_chua_do_duoc_va_ma_1(tmp_path, monkeypatch, capsys):
    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    monkeypatch.setattr(HD, "BASE", tmp_path)
    assert HD.main(["kiem", "--study", MA]) == 1
    ra = capsys.readouterr().out
    assert "CHƯA ĐO ĐƯỢC" in ra and "✓ hợp đồng hợp lệ" not in ra
    assert HD.main(["kiem", "--study", MA, "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["hop_le"] is False
    _so_cai_g4(d, d / HD.ten_sap(MA))
    assert HD.main(["kiem", "--study", MA]) == 0
    assert "✓ hợp đồng hợp lệ (suy_tu_ban_ky)" in capsys.readouterr().out


def test_cli_kiem_goc_so_cai(tmp_path, monkeypatch, capsys):
    chinh, wt = tmp_path / "chinh", tmp_path / "wt"
    sap_chinh = _thu_muc(chinh, _sap(), tong_hop=False) / HD.ten_sap(MA)
    _so_cai_g4(sap_chinh.parent, sap_chinh)
    d = _thu_muc(wt, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    monkeypatch.setattr(HD, "BASE", wt)
    assert HD.main(["kiem", "--study", MA]) == 1
    capsys.readouterr()
    assert HD.main(["kiem", "--study", MA, "--goc-so-cai", str(chinh)]) == 0


def test_chay_sap_g6_kiem_chan_hop_dong_suy_khong_chung_minh(tmp_path):
    """`chay_sap_g6.kiem_dac_ta` đọc hợp đồng qua `HD.doc` ⇒ lỗi «hợp đồng SAP: … CHƯA ĐO ĐƯỢC»."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = _thu_muc(tmp_path, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    dt = {"nguon_sap": HD.ten_sap(MA), "phan_tich": []}
    k = CS6.kiem_dac_ta(d, dt)
    assert any(x.startswith("hợp đồng SAP:") and "CHƯA ĐO ĐƯỢC" in x for x in k["loi"]), k["loi"]
    _so_cai_g4(d, d / HD.ten_sap(MA))
    k2 = CS6.kiem_dac_ta(d, dt)
    assert not any(x.startswith("hợp đồng SAP:") for x in k2["loi"]), k2["loi"]


def test_chay_sap_g6_kiem_goc_so_cai_o_worktree(tmp_path):
    """`kiem_dac_ta(..., goc_so_cai)` truyền gốc cây chính xuống `HD.doc` — ở worktree đọc được sổ cái thật (chỉ
    đọc)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    chinh, wt = tmp_path / "chinh", tmp_path / "wt"
    sap_chinh = _thu_muc(chinh, _sap(), tong_hop=False) / HD.ten_sap(MA)
    _so_cai_g4(sap_chinh.parent, sap_chinh)
    d = _thu_muc(wt, _sap(), tong_hop=False)
    _lap_tep_suy(d)
    dt = {"nguon_sap": HD.ten_sap(MA), "phan_tich": []}
    assert any(x.startswith("hợp đồng SAP:") for x in CS6.kiem_dac_ta(d, dt)["loi"])
    assert not any(x.startswith("hợp đồng SAP:") for x in CS6.kiem_dac_ta(d, dt, chinh)["loi"])
