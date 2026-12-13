"""Test đầu vào BẢNG LỌC BẢN TIN cho hàng chờ cập nhật knowledge pack (bác sĩ 12/12/2026).

Chốt: công tắc mặc định TẮT; chỉ nhận phần A/B; cổng kiểm (mã, định danh, PMID/DOI sai, trùng bài, PII);
nhãn [CẦN KIỂM CHỨNG] giữ nguyên + mã lý do; PMID engine cho mục chỉ có DOI KHÔNG thay định danh khai;
mục khớp-gói trùng định danh bị thay có ghi dấu; review-only (không auto_apply).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from app.services import ban_tin_loc as BTL
from app.services.knowledge_pack_surveillance import build_knowledge_pack_update_queue

# Định danh GIẢ dựng lúc chạy (repo công khai): không để chuỗi giống email/số điện thoại thật nằm nguyên trong mã.
EMAIL_GIA = "bs" + "@" + "example.com"
SO_DT_GIA = "09" + "0" * 8

MUC_MAU = [
    {"ma": "mhra-progestogen", "phan": "A", "tieu_de": "MHRA DSU: progestogen và u màng não",
     "chu_de": "An toàn thuốc", "dinh_danh_khac": "gov.uk DSU vol 20 issue 5", "kiem_chung": "Đã đọc trang",
     "an_toan_thuoc": True},
    {"ma": "acc-aha-du-phong", "phan": "A", "tieu_de": "ACC/AHA 2026 dự phòng tiên phát", "chu_de": "Tim mạch",
     "doi": "10.1161/CIR.0000000000001498", "kiem_chung": "[CẦN KIỂM CHỨNG] PMID"},
    {"ma": "cap-cts-2026", "phan": "B", "tieu_de": "CTS 2026 viêm phổi cộng đồng", "chu_de": "Hô hấp",
     "pmid": ["43144860", "43144858"], "kiem_chung": "PubMed"},
]


def _tep(tmp_path: Path, muc: list[dict], duoi: str = ".yaml", ban_tin: str = "EBM Alert 12/12/2026") -> Path:
    duong = tmp_path / f"bang-loc{duoi}"
    du_lieu = {"ban_tin": ban_tin, "muc": muc}
    if duoi == ".json":
        duong.write_text(json.dumps(du_lieu, ensure_ascii=False), encoding="utf-8", newline="\n")
    else:
        import yaml

        duong.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8", newline="\n")
    return duong


def test_cong_tac_mac_dinh_tat_khong_doc_tep(monkeypatch, tmp_path):
    monkeypatch.delenv(BTL.CO_TINH_NANG, raising=False)
    assert BTL.muc_tu_ban_tin_loc(tmp_path / "khong-ton-tai.yaml") == []
    monkeypatch.setenv(BTL.CO_TINH_NANG, "true")      # chỉ đúng «1» mới bật
    assert BTL.bat_ban_tin_loc() is False


def test_bat_tao_muc_review_only_giu_nhan(monkeypatch, tmp_path):
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    muc = {m["queue_id"]: m for m in BTL.muc_tu_ban_tin_loc(_tep(tmp_path, MUC_MAU))}
    assert set(muc) == {"KPQ-ban_tin-mhra-progestogen", "KPQ-ban_tin-acc-aha-du-phong", "KPQ-ban_tin-cap-cts-2026"}
    for m in muc.values():
        assert m["auto_apply"] is False and m["human_required"] is True
        assert m["review_status"] == "pending_physician_review" and m["source"] == "ban_tin_loc"
    mhra = muc["KPQ-ban_tin-mhra-progestogen"]
    assert mhra["priority"] == "high" and "an_toan_thuoc" in mhra["reason_codes"]
    assert mhra["source_refs"] == ["gov.uk DSU vol 20 issue 5"]
    acc = muc["KPQ-ban_tin-acc-aha-du-phong"]
    assert acc["priority"] == "medium" and "can_kiem_chung" in acc["reason_codes"]
    assert "[CẦN KIỂM CHỨNG]" in acc["kiem_chung"] and "[CẦN KIỂM CHỨNG]" in acc["next_action"]
    assert acc["source_refs"] == ["DOI:10.1161/cir.0000000000001498"]
    cap = muc["KPQ-ban_tin-cap-cts-2026"]
    assert cap["priority"] == "low" and "phan_b_theo_doi" in cap["reason_codes"]
    assert "can_kiem_chung" not in cap["reason_codes"] and cap["chu_de"] == "Hô hấp"
    assert cap["source_refs"] == ["PMID:43144860", "PMID:43144858"]


def test_engine_chi_gan_id_khong_thay_dinh_danh(monkeypatch, tmp_path):
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")

    def tra(pmids, dois):
        if dois:
            return [{"id": 7, "pmid": "43165698", "doi": dois[0]}]
        return []

    muc = {m["queue_id"]: m for m in BTL.muc_tu_ban_tin_loc(_tep(tmp_path, MUC_MAU), tra)}
    acc = muc["KPQ-ban_tin-acc-aha-du-phong"]
    assert acc["evidence_id"] == 7 and acc["pmid_engine_chua_xac_minh"] == ["43165698"]
    assert "engine_co_pmid_chua_xac_minh" in acc["reason_codes"] and "can_kiem_chung" in acc["reason_codes"]
    assert acc["source_refs"] == ["DOI:10.1161/cir.0000000000001498"]     # không thêm PMID engine vào định danh
    assert "khong_co_ban_ghi_engine" in muc["KPQ-ban_tin-cap-cts-2026"]["reason_codes"]
    assert "khong_co_ban_ghi_engine" not in muc["KPQ-ban_tin-mhra-progestogen"]["reason_codes"]  # không có PMID/DOI


@pytest.mark.parametrize("muc, mau_loi", [
    ([{**MUC_MAU[0], "phan": "C"}], "chỉ nhận phần A hoặc B"),
    ([{**MUC_MAU[0], "phan": "D"}], "chỉ nhận phần A hoặc B"),
    ([{**MUC_MAU[0], "ma": "Sai Ma"}], "«ma» phải"),
    ([MUC_MAU[0], MUC_MAU[0]], "trùng mã"),
    ([{"ma": "x1", "phan": "A", "tieu_de": "t", "chu_de": "c"}], "không có định danh"),
    ([{**MUC_MAU[2], "pmid": "PMID43144860"}], "PMID không hợp lệ"),
    ([{**MUC_MAU[1], "doi": "doi:10.1/abc"}], "DOI không hợp lệ"),
    ([{**MUC_MAU[0], "url": "http://gov.uk/x"}], "https"),
    ([MUC_MAU[2], {**MUC_MAU[2], "ma": "cap-lan-hai", "pmid": "43144860"}], "một lần"),
    ([MUC_MAU[1], {**MUC_MAU[1], "ma": "acc-hoa", "doi": "10.1161/cir.0000000000001498"}], "một lần"),
    ([{**MUC_MAU[0], "chu_de": ""}], "thiếu «tieu_de» hoặc «chu_de»"),
    ([{**MUC_MAU[0], "kiem_chung": "liên hệ " + EMAIL_GIA}], "định danh"),
    ([{**MUC_MAU[0], "kiem_chung": "gọi " + SO_DT_GIA}], "định danh"),
    ([], "rỗng"),
])
def test_cong_kiem_tu_choi_tep_sai(monkeypatch, tmp_path, muc, mau_loi):
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    with pytest.raises(BTL.BanTinLocLoi, match=mau_loi):
        BTL.muc_tu_ban_tin_loc(_tep(tmp_path, muc, ".json"))


def test_thieu_ten_ban_tin_va_tep_hong(monkeypatch, tmp_path):
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    with pytest.raises(BTL.BanTinLocLoi, match="ban_tin"):
        BTL.muc_tu_ban_tin_loc(_tep(tmp_path, MUC_MAU, ".json", ban_tin=""))
    hong = tmp_path / "hong.json"
    hong.write_text("{không phải json", encoding="utf-8", newline="\n")
    with pytest.raises(BTL.BanTinLocLoi, match="không đọc được"):
        BTL.muc_tu_ban_tin_loc(hong)


def test_thay_muc_goi_trung_dinh_danh_co_ghi_dau(monkeypatch, tmp_path):
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    bt = BTL.muc_tu_ban_tin_loc(_tep(tmp_path, MUC_MAU))
    goi = [{"queue_id": "KPQ-hypertension_adult_outpatient-1", "source_refs": ["PMID:43144860", "DOI:10.3760/x"]},
           {"queue_id": "KPQ-copd_adult_outpatient-2", "source_refs": ["PMID:1"]}]
    giu = BTL.thay_muc_trung(goi, bt)
    assert [g["queue_id"] for g in giu] == ["KPQ-copd_adult_outpatient-2"]
    cap = next(m for m in bt if m["queue_id"] == "KPQ-ban_tin-cap-cts-2026")
    assert cap["thay_muc_hang_cho"] == ["KPQ-hypertension_adult_outpatient-1"]


def test_hang_cho_tat_giu_khuon_cu_bat_them_muc(monkeypatch, tmp_path):
    tep = _tep(tmp_path, MUC_MAU)
    monkeypatch.delenv(BTL.CO_TINH_NANG, raising=False)
    khong_truyen = build_knowledge_pack_update_queue(days=1, limit_per_pack=1)
    assert "ban_tin_loc" not in khong_truyen
    tat = build_knowledge_pack_update_queue(days=1, limit_per_pack=1, ban_tin_loc=tep)
    assert tat["ban_tin_loc"]["trang_thai"] == "tat" and tat["ban_tin_loc"]["so_muc"] == 0
    assert not [i for i in tat["items"] if i.get("source") == "ban_tin_loc"]
    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    bat = build_knowledge_pack_update_queue(days=1, limit_per_pack=1, ban_tin_loc=tep)
    bt = [i for i in bat["items"] if i.get("source") == "ban_tin_loc"]
    assert bat["ban_tin_loc"]["trang_thai"] == "bat" and len(bt) == len(MUC_MAU) == bat["ban_tin_loc"]["so_muc"]
    assert bat["total_items"] == len(bat["items"]) and bat["review_policy"] == "review_only_no_auto_apply"


def test_cli_tep_sai_tra_ma_2(monkeypatch, tmp_path, capsys):
    from tools import build_knowledge_pack_update_queue as CLI

    monkeypatch.setenv(BTL.CO_TINH_NANG, "1")
    sai = _tep(tmp_path, [{**MUC_MAU[0], "phan": "C"}], ".json")
    monkeypatch.setattr(sys, "argv", ["x", "--preview", "--days", "1", "--ban-tin-loc", str(sai)])
    assert CLI.main() == 2
    assert "bảng lọc bản tin không qua cổng" in capsys.readouterr().err


def test_cli_tat_bao_ro(monkeypatch, tmp_path, capsys):
    from tools import build_knowledge_pack_update_queue as CLI

    monkeypatch.delenv(BTL.CO_TINH_NANG, raising=False)
    monkeypatch.setattr(sys, "argv", ["x", "--preview", "--days", "1", "--ban-tin-loc", str(_tep(tmp_path, MUC_MAU))])
    assert CLI.main() == 0
    out = capsys.readouterr().out
    assert "TẮT" in out and "Bản tin phần" not in out
