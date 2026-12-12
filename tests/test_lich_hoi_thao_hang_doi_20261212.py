"""Test đầu vào LỊCH HỘI THẢO cho hàng chờ cập nhật knowledge pack (bác sĩ 12/12/2026).

Chốt: công tắc mặc định TẮT; cổng kiểm tệp lịch (thiếu mã, trùng mã, trạng thái lạ, ngày sai, PII);
trạng thái có/nối tiếp/chưa có do MÁY ĐO trên kho dashboard; hạn mặc định = buổi − 2 ngày;
mục «không làm trùng» không bao giờ được giao dựng; review-only (không auto_apply).
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest

from app.services import lich_hoi_thao as LHT
from app.services.knowledge_pack_surveillance import build_knowledge_pack_update_queue

# Định danh GIẢ dựng lúc chạy (repo công khai): không để chuỗi giống email/số điện thoại thật nằm nguyên trong mã.
EMAIL_GIA = "bs" + "@" + "example.com"
SO_DT_GIA = "09" + "0" * 8

HOM_NAY = date(2026, 12, 12)
TIEN = LHT.TIEN_TO_DASHBOARD


def _kho(tmp_path: Path) -> Path:
    kho = tmp_path / "EBM-Dashboards"
    (kho / "_archive").mkdir(parents=True, exist_ok=True)
    for ten in (
        "NgungThoKhiNgu_OSA_NgoaiTru_20261112",
        "BenhMachVanh_TongHop_20261113",
        "BenhMachVanh_TongHop_20261207",
        "Than_20261113",
        "Than_Man_20261201",
    ):
        (kho / f"{TIEN}{ten}.html").write_text("<html></html>", encoding="utf-8", newline="\n")
    # bản sao lưu trong thư mục con KHÔNG phải bản hiện hành
    (kho / "_archive" / f"{TIEN}ChamSocMat_20261201.html").write_text("x", encoding="utf-8", newline="\n")
    return kho


def _lich(tmp_path: Path, muc: list[dict], duoi: str = ".yaml") -> Path:
    p = tmp_path / f"lich{duoi}"
    du_lieu = {"lich": muc}
    if duoi == ".json":
        p.write_text(json.dumps(du_lieu, ensure_ascii=False), encoding="utf-8", newline="\n")
    else:
        import yaml

        p.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8", newline="\n")
    return p


MUC_MAU = [
    {"ma": "osa", "chu_de": "OSA/CPAP", "ngay_buoi": "2026-12-13", "han": "2026-12-19",
     "trang_thai_khai": "chua_co", "lat_cat_dashboard": ["NgungThoKhiNgu_OSA_NgoaiTru"]},
    {"ma": "mat", "chu_de": "Chăm sóc mắt ban đầu", "ngay_buoi": "2026-12-16",
     "trang_thai_khai": "chua_co", "lat_cat_dashboard": ["ChamSocMat"]},
    {"ma": "vanh", "chu_de": "HC mạch vành mạn", "ngay_buoi": "2026-12-17", "ngay_buoi_can_kiem": True,
     "trang_thai_khai": "chua_co", "lat_cat_dashboard": ["BenhMachVanh_TongHop"]},
    {"ma": "insulin", "chu_de": "ĐTĐ2 insulin hỗn hợp", "ngay_buoi": "2026-12-15",
     "trang_thai_khai": "noi_tiep", "lat_cat_dashboard": [], "khong_lam_trung": True},
    {"ma": "no", "chu_de": "Nitric oxide trong bệnh tim mạch", "trang_thai_khai": "chua_co"},
]


def test_cong_tac_mac_dinh_tat_khong_doc_tep(monkeypatch, tmp_path):
    monkeypatch.delenv(LHT.CO_TINH_NANG, raising=False)
    assert LHT.bat_lich_hoi_thao() is False
    # tệp không tồn tại: tắt thì không được đọc (không ném lỗi)
    assert LHT.muc_tu_lich_hoi_thao(tmp_path / "khong-co.yaml", tmp_path) == []
    monkeypatch.setenv(LHT.CO_TINH_NANG, "true")      # chỉ đúng «1» mới bật
    assert LHT.bat_lich_hoi_thao() is False


def test_bat_do_trang_thai_va_han(monkeypatch, tmp_path):
    monkeypatch.setenv(LHT.CO_TINH_NANG, "1")
    muc = LHT.muc_tu_lich_hoi_thao(_lich(tmp_path, MUC_MAU), _kho(tmp_path), HOM_NAY)
    theo_ma = {m["queue_id"].removeprefix("KPQ-hoi_thao-"): m for m in muc}
    assert set(theo_ma) == {"osa", "mat", "vanh", "insulin", "no"}
    for m in muc:
        assert m["auto_apply"] is False and m["human_required"] is True
        assert m["review_status"] == "pending_physician_review"
    osa = theo_ma["osa"]
    assert osa["trang_thai_do"] == "noi_tiep"
    assert osa["dashboard_hien_hanh"] == [f"{TIEN}NgungThoKhiNgu_OSA_NgoaiTru_20261112.html"]
    assert "trang_thai_khai_lech_do" in osa["reason_codes"]          # khai «chưa có» nhưng kho đã có
    assert osa["han"] == "2026-12-19"                                 # hạn khai tay được giữ
    mat = theo_ma["mat"]
    assert mat["trang_thai_do"] == "chua_co"                          # bản trong _archive không tính
    assert mat["han"] == "2026-12-14"                                 # mặc định buổi − 2 ngày
    assert "trang_thai_khai_lech_do" not in mat["reason_codes"]
    vanh = theo_ma["vanh"]
    assert vanh["dashboard_hien_hanh"] == [f"{TIEN}BenhMachVanh_TongHop_20261207.html"]   # bản mới nhất
    assert "ngay_buoi_can_kiem" in vanh["reason_codes"]
    ins = theo_ma["insulin"]
    assert "khong_lam_trung" in ins["reason_codes"]
    assert "KHÔNG dựng trùng" in ins["next_action"]
    no = theo_ma["no"]
    assert no["han"] is None and "chua_ro_ngay_buoi" in no["reason_codes"]
    assert muc[-1] is no                                              # chưa rõ ngày xếp cuối
    assert [m["han"] for m in muc[:-1]] == sorted(m["han"] for m in muc[:-1])


def test_uu_tien_theo_han(monkeypatch, tmp_path):
    monkeypatch.setenv(LHT.CO_TINH_NANG, "1")
    muc = LHT.muc_tu_lich_hoi_thao(_lich(tmp_path, MUC_MAU), _kho(tmp_path), HOM_NAY)
    theo_ma = {m["queue_id"].removeprefix("KPQ-hoi_thao-"): m for m in muc}
    assert theo_ma["mat"]["priority"] == "high"        # hạn 14/12, còn 2 ngày
    assert theo_ma["vanh"]["priority"] == "medium"     # hạn 15/12, còn 3 ngày
    assert theo_ma["osa"]["priority"] == "medium"      # hạn 19/12, còn 7 ngày
    qua = LHT.muc_tu_lich_hoi_thao(_lich(tmp_path, MUC_MAU[:2]), _kho(tmp_path), date(2026, 12, 15))
    assert "qua_han" in {m["queue_id"]: m for m in qua}["KPQ-hoi_thao-mat"]["reason_codes"]


def test_dashboard_moi_nhat_khop_dung_lat_cat(tmp_path):
    kho = _kho(tmp_path)
    assert LHT.dashboard_moi_nhat(kho, "Than").name == f"{TIEN}Than_20261113.html"
    assert LHT.dashboard_moi_nhat(kho, "Than_Man").name == f"{TIEN}Than_Man_20261201.html"
    assert LHT.dashboard_moi_nhat(kho, "ChamSocMat") is None
    assert LHT.dashboard_moi_nhat(tmp_path / "khong-co", "Than") is None


@pytest.mark.parametrize("muc, mau_loi", [
    ([], "rỗng"),
    ([{"chu_de": "x", "trang_thai_khai": "co"}], "thiếu «ma»"),
    ([{"ma": "a", "chu_de": "x", "trang_thai_khai": "co"},
      {"ma": "a", "chu_de": "y", "trang_thai_khai": "co"}], "trùng"),
    ([{"ma": "a", "chu_de": "x", "trang_thai_khai": "da_xong"}], "trang_thai_khai"),
    ([{"ma": "a", "chu_de": "", "trang_thai_khai": "co"}], "chu_de"),
    ([{"ma": "a", "chu_de": "x", "trang_thai_khai": "co", "ngay_buoi": "13/12/2026"}], "YYYY-MM-DD"),
    ([{"ma": "a", "chu_de": "x", "trang_thai_khai": "co", "lat_cat_dashboard": [3]}], "lat_cat_dashboard"),
    ([{"ma": "a", "chu_de": "liên hệ " + EMAIL_GIA, "trang_thai_khai": "co"}], "định danh"),
    ([{"ma": "a", "chu_de": "gọi " + SO_DT_GIA, "trang_thai_khai": "co"}], "định danh"),
])
def test_cong_kiem_tu_choi_tep_sai(monkeypatch, tmp_path, muc, mau_loi):
    monkeypatch.setenv(LHT.CO_TINH_NANG, "1")
    with pytest.raises(LHT.LichHoiThaoLoi, match=mau_loi):
        LHT.muc_tu_lich_hoi_thao(_lich(tmp_path, muc, ".json"), _kho(tmp_path), HOM_NAY)


def test_hang_cho_tat_giu_khuon_cu_bat_them_muc(monkeypatch, tmp_path):
    lich = _lich(tmp_path, MUC_MAU)
    kho = _kho(tmp_path)
    monkeypatch.delenv(LHT.CO_TINH_NANG, raising=False)
    khong_truyen = build_knowledge_pack_update_queue(days=1, limit_per_pack=1)
    assert "lich_hoi_thao" not in khong_truyen
    tat = build_knowledge_pack_update_queue(days=1, limit_per_pack=1, lich_hoi_thao=lich, kho_dashboard=kho)
    assert tat["lich_hoi_thao"]["trang_thai"] == "tat" and tat["lich_hoi_thao"]["so_muc"] == 0
    assert not [i for i in tat["items"] if i.get("source") == "lich_hoi_thao"]
    monkeypatch.setenv(LHT.CO_TINH_NANG, "1")
    bat = build_knowledge_pack_update_queue(days=1, limit_per_pack=1, lich_hoi_thao=lich, kho_dashboard=kho)
    ht = [i for i in bat["items"] if i.get("source") == "lich_hoi_thao"]
    assert bat["lich_hoi_thao"]["trang_thai"] == "bat" and len(ht) == len(MUC_MAU) == bat["lich_hoi_thao"]["so_muc"]
    assert bat["total_items"] == len(bat["items"])
    assert bat["review_policy"] == "review_only_no_auto_apply"


def test_cli_tep_sai_tra_ma_2(monkeypatch, tmp_path, capsys):
    from tools import build_knowledge_pack_update_queue as CLI

    monkeypatch.setenv(LHT.CO_TINH_NANG, "1")
    sai = _lich(tmp_path, [{"ma": "a", "chu_de": "x", "trang_thai_khai": "khac"}], ".json")
    monkeypatch.setattr(sys, "argv", ["x", "--preview", "--days", "1", "--lich-hoi-thao", str(sai),
                                      "--kho-dashboard", str(_kho(tmp_path))])
    assert CLI.main() == 2
    assert "không qua cổng" in capsys.readouterr().err


def test_cli_tat_bao_ro(monkeypatch, tmp_path, capsys):
    from tools import build_knowledge_pack_update_queue as CLI

    monkeypatch.delenv(LHT.CO_TINH_NANG, raising=False)
    monkeypatch.setattr(sys, "argv", ["x", "--preview", "--days", "1", "--lich-hoi-thao",
                                      str(_lich(tmp_path, MUC_MAU)), "--kho-dashboard", str(_kho(tmp_path))])
    assert CLI.main() == 0
    out = capsys.readouterr().out
    assert "TẮT" in out and "Hội thảo" not in out
