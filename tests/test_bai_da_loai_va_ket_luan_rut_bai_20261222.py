"""Hai chỗ đứt của G9–G10 lộ ra khi diễn tập trọn chuỗi C1a (22/12/2026).

  1. Bài chủ nhiệm đã LOẠI vẫn vào danh mục của bản thảo G7 và đề cương G10 vì hai bộ sinh lấy hạt giống thẳng từ kết
     quả tìm G0; G9 lại không đòi biên nhận A12 phủ đề cương nộp ⇒ thiếu 20 PMID chỉ lộ ra khi G9 đã ký.
  2. Một lượt kiểm rút bài hỏng mạng (HTTP 429) ghi «không biết» đè lên kết luận đã có — kể cả kết luận ĐÃ RÚT.
Mọi ca chạy trong thư mục tạm, ngoại tuyến."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

import danh_muc_trich_dan as DMT  # noqa: E402
import kiem_rut_bai_trich_dan as KRB  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g10_assemble as G10A  # noqa: E402
import toan_van_trich_dan as TV  # noqa: E402

ST = "ZZ-DA-LOAI"
LOAI, GIU, NGOAI = "11111111", "22222222", "33333333"
DOI_LOAI = "10.1000/da.loai"


def _ghi(p: Path, s) -> Path:
    p.write_text(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def _de_tai(tmp_path: Path) -> Path:
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    _ghi(out / DMT.TEP.format(study=ST), {"trich_dan": [], "loai_bo": [
        {"pmid": LOAI, "doi": DOI_LOAI, "ly_do": "không lấy được toàn văn", "ngay": "2026-12-03"}]})
    return out


# ═══════════════════ 1. Bài đã loại ═══════════════════
def test_ban_thao_g7_khong_lay_bai_da_loai_lam_hat_giong(tmp_path):
    out = _de_tai(tmp_path)
    assert G7.uu_tien_theo_sang_loc_g0(out, ST, [LOAI, GIU]) == [GIU]
    # bài đã loại nhưng G0 sàng là «trực tiếp»: quyết định loại của chủ nhiệm thắng
    _ghi(out / f"G0_TONG_HOP_BANG_CHUNG_{ST}.json", {"sang_loc": [
        {"pmid": LOAI, "lien_quan": "truc_tiep"}, {"pmid": GIU, "lien_quan": "gian_tiep"}]})
    assert G7.uu_tien_theo_sang_loc_g0(out, ST, [LOAI, GIU]) == [GIU]


def _danh_muc_g10(out: Path, monkeypatch, meta=None) -> set:
    monkeypatch.setattr(G10A, "citation_verification_ok", lambda *a, **k: (False, ""))
    van = G10A.sec_tltk({"G7": {"pmids_used_as_seed": [LOAI, GIU]}, "G0": {"pmids_used_as_seed": [GIU, NGOAI]}},
                        {**(meta or {}), "_g10": {"out_dir": str(out)}})
    return G10A._pmids_from_text(van)


DE_CUONG = f"# ĐỀ CƯƠNG\n\nCâu có trích [1].\n\n# TÀI LIỆU THAM KHẢO\n\n1. A B. Tên bài. Tạp chí. 2024. PMID: {GIU}.\n"


def test_de_cuong_lap_cuoi_bo_bai_da_loai(tmp_path, monkeypatch):
    out = _de_tai(tmp_path)
    assert _danh_muc_g10(out, monkeypatch) == {GIU, NGOAI}  # chưa có đề cương nộp: chỉ trừ bài đã loại


def test_de_cuong_lap_cuoi_theo_danh_muc_cua_de_cuong_nop_nguoi_viet(tmp_path, monkeypatch):
    import sinh_de_cuong_nop_hoi_dong as SDC

    out = _de_tai(tmp_path)
    _ghi(out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md", DE_CUONG)
    monkeypatch.setattr(SDC, "la_ban_may", lambda p: False)
    assert _danh_muc_g10(out, monkeypatch) == {GIU}
    assert _danh_muc_g10(out, monkeypatch, {"pmids": [NGOAI]}) == {GIU, NGOAI}, "PMID chủ nhiệm khai luôn giữ"
    monkeypatch.setattr(SDC, "la_ban_may", lambda p: True)
    assert _danh_muc_g10(out, monkeypatch) == {GIU, NGOAI}, "bản máy sinh không chốt danh mục"


def _a12_sach(out: Path, monkeypatch, pmids) -> None:
    import check_citation_retraction as CCR
    import gate_contract as GC

    monkeypatch.setattr(GC, "signing_key_configured", lambda *a, **k: False)
    monkeypatch.setattr(GC, "is_synthetic_test_study", lambda *a, **k: True)
    monkeypatch.setattr(G10A, "metadata_verification_ok", lambda *a, **k: (True, ""))
    _ghi(out / f"A12_CITATION_VERIFICATION_{ST}.md", "KẾT QUẢ CỔNG A12: ĐÃ XÁC MINH TOÀN BỘ TRÍCH DẪN\n")
    _ghi(out / "A12_RETRACTION_RECEIPT.json", {"all_clean": True, "pmids_checked": list(pmids),
                                              "pmids_hash": CCR.pmids_hash(list(pmids)), "results": {}})


@pytest.mark.parametrize("tep", ["G7_A8_MANUSCRIPT_{s}.md", "G6_DIEN_GIAI_{s}.md"])
@pytest.mark.parametrize("cau", [f"Theo nghiên cứu trước (PMID: {LOAI}).", f"Nguồn: doi:{DOI_LOAI}."])
def test_a12_chan_ban_thao_con_dan_bai_da_loai_tu_g7(tmp_path, monkeypatch, tep, cau):
    out = _de_tai(tmp_path)
    _a12_sach(out, monkeypatch, [LOAI, GIU])
    for x in ("G7_A8_MANUSCRIPT_{s}.md", "G6_DIEN_GIAI_{s}.md"):  # đủ cả hai tệp: tệp kia sạch không che tệp hỏng
        _ghi(out / x.format(s=ST), f"Câu trích (PMID: {GIU}).\n")
    p = out / tep.format(s=ST)
    assert G10A.citation_verification_ok(ST, out, kiem_ban_g10=False, cong="G7")[0]
    _ghi(p, cau + "\n")
    for cong in ("G7", "G8", "G9"):
        ok, ly_do = G10A.citation_verification_ok(ST, out, kiem_ban_g10=False, cong=cong)
        assert not ok and "đã LOẠI" in ly_do, (cong, ly_do)


def test_g9_doi_bien_nhan_phu_de_cuong_nop_truoc_khi_ky(tmp_path, monkeypatch):
    out = _de_tai(tmp_path)
    _ghi(out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md", DE_CUONG)
    _a12_sach(out, monkeypatch, [NGOAI])
    ok, ly_do = G10A.citation_verification_ok(ST, out, kiem_ban_g10=False, cong="G9")
    assert not ok and GIU in ly_do
    assert G10A.citation_verification_ok(ST, out, kiem_ban_g10=False, cong="G8")[0], "cổng trước không bị đòi thêm"
    _a12_sach(out, monkeypatch, [NGOAI, GIU])
    assert G10A.citation_verification_ok(ST, out, kiem_ban_g10=False, cong="G9")[0]


# ═══════════════════ 2. Lượt kiểm rút bài hỏng mạng ═══════════════════
CU = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat(timespec="seconds")
HONG = {"status": "unknown_fetch_error", "source": None, "reason": "Crossref lỗi HTTP 429", "nguon": "TLTK số 5"}


def _tep(muc, luc=CU):
    return {"schema": KRB.SCHEMA, "study": ST, "checked_at": luc, "ket_qua": muc}


@pytest.mark.parametrize("tt", KRB.CO_PHAN_QUYET)
def test_luot_hong_mang_giu_ket_luan_cu_kem_gio_cu(tt):
    moi = {"doi:10.1/a": dict(HONG)}
    assert KRB.giu_ket_luan_cu(moi, _tep({"doi:10.1/a": {"status": tt, "source": "crossref", "nguon": "TLTK số 3"}})) \
        == ["doi:10.1/a"]
    v = moi["doi:10.1/a"]
    assert (v["status"], v["kiem_luc"], v["nguon"]) == (tt, CU, "TLTK số 5") and "429" in v["luot_sau"]


@pytest.mark.parametrize("moi_tt, cu_tt", [("ok", "unknown_fetch_error"), ("unresolved", "ok"), ("retracted", "ok"),
                                           ("unknown_fetch_error", "unknown_fetch_error"),
                                           ("unknown_fetch_error", "unresolved")])
def test_ket_qua_moi_co_phan_quyet_hoac_cu_khong_co_thi_dung_ban_moi(moi_tt, cu_tt):
    moi = {"doi:10.1/a": {**HONG, "status": moi_tt}}
    assert KRB.giu_ket_luan_cu(moi, _tep({"doi:10.1/a": {"status": cu_tt}})) == []
    assert moi["doi:10.1/a"]["status"] == moi_tt
    assert KRB.giu_ket_luan_cu({"doi:10.1/a": dict(HONG)}, {}) == []


def test_gio_cu_khong_bi_lam_moi_qua_nhieu_luot_hong():
    moi = {"doi:10.1/a": dict(HONG)}
    KRB.giu_ket_luan_cu(moi, _tep({"doi:10.1/a": {"status": "ok"}}))
    lan2 = {"doi:10.1/a": dict(HONG)}
    KRB.giu_ket_luan_cu(lan2, _tep(moi, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    assert lan2["doi:10.1/a"]["kiem_luc"] == CU


def test_cong_cu_ghi_giu_tin_hieu_da_rut_khi_luot_sau_hong_mang(tmp_path, monkeypatch, capsys):
    out = _de_tai(tmp_path)
    _ghi(out / KRB.TEP.format(study=ST), _tep({"doi:10.1/a": {"status": "retracted", "source": "crossref"},
                                               "doi:10.1/b": {"status": "ok", "source": "crossref"}}))
    monkeypatch.setattr(KRB, "thu_thap", lambda *a: [{"nguon": "TLTK số 1", "pmid": None, "doi": "10.1/a"}])
    monkeypatch.setattr(KRB, "kiem", lambda muc: {"doi:10.1/a": dict(HONG), "doi:10.1/b": dict(HONG)})
    assert KRB.main(["--study", ST, "--repo-root", str(tmp_path), "--ghi"]) == 1, "vẫn báo đã rút"
    kq = KRB.doc_ket_qua(out, ST)["ket_qua"]
    assert kq["doi:10.1/a"]["status"] == "retracted" and kq["doi:10.1/b"]["status"] == "ok"
    assert f"kết luận ngày {CU[:10]}" in capsys.readouterr().out


def test_nguoi_doc_dung_gio_rieng_cua_ket_luan_giu_lai(tmp_path, monkeypatch):
    import han_bien_nhan_de_tai as HB

    out = _de_tai(tmp_path)
    xua = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat(timespec="seconds")
    nay = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _ghi(out / KRB.TEP.format(study=ST), _tep({"doi:10.1/a": {"status": "ok", "kiem_luc": xua},
                                               "doi:10.1/b": {"status": "ok"},
                                               "doi:10.1/c": {"status": "retracted", "kiem_luc": xua}}, nay))
    ngay, duong = NQ._da_kiem_rut_bai(out, ST)
    assert ngay["doi:10.1/a"] == xua[:10] and ngay["doi:10.1/b"] == nay[:10] and "doi:10.1/c" in duong
    rut = TV.so_xac_minh(out, ST)["rut"]
    assert rut["doi:10.1/a"][2] >= 89 and rut["doi:10.1/b"][2] <= 1
    monkeypatch.setattr(HB, "chan_vi_tuoi", lambda tuoi, han: tuoi > han)  # như lúc khoá đề tài
    da, xau = G10A._doi_da_kiem_rut_bai({"10.1/a", "10.1/b", "10.1/c"}, ST, out)
    assert da == {"10.1/b"} and xau == {"10.1/c": "retracted"}


# ═══════════════════ 3. DOI trong danh mục không phải định danh người bệnh ═══════════════════
@pytest.mark.parametrize("doi", ["10.1097/00005650-198601000-00007", "10.2165/00003495-198800356-00019",
                                 "10.1097/01.ede.0000181315.18836.9d"])
def test_doi_co_day_so_dai_khong_bi_bao_la_dinh_danh(doi):
    def pii(van):
        return any(x.startswith("R1") for x in G7.guardrail_g7(van)[0])

    dong = f"1. Morisky DE. Tên bài. Med Care. 1986;24(1):67-74. PMID: 3945130. doi: {doi}"
    assert not pii(dong) and not pii(dong + ".\n")
    assert pii(dong + " 079203001234"), "số đứng ngay cạnh DOI vẫn phải bị bắt"
    assert pii("Người bệnh số 198601000 vào viện"), "cùng dãy số nhưng ngoài DOI"


def test_luot_khong_tra_duoc_van_tra_ma_2_du_giu_ket_luan_cu(tmp_path, monkeypatch, capsys):
    out = _de_tai(tmp_path)
    KRB.ghi(out, ST, {f"pmid:{GIU}": {"status": "ok", "source": "pubmed", "nguon": "danh mục"}}, luc=CU)
    monkeypatch.setattr(KRB, "thu_thap", lambda *_a: [{"pmid": GIU, "doi": "", "nguon": "danh mục"}])
    monkeypatch.setattr(KRB, "kiem", lambda _m: {f"pmid:{GIU}": dict(HONG)})
    assert KRB.main(["--study", ST, "--repo-root", str(out.parent.parent), "--ghi"]) == 2
    assert "lượt này không tra được" in capsys.readouterr().out
    v = KRB.doc_ket_qua(out, ST)["ket_qua"][f"pmid:{GIU}"]
    assert (v["status"], v["kiem_luc"]) == ("ok", CU)
