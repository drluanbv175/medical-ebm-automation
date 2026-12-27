# -*- coding: utf-8 -*-
"""Mỗi cổng một agent (bác sĩ 27/12/2026): gộp người không được rơi nghề. Đo TỆP agent thật, không đo hàm sinh."""
import json
import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
import hoi_dong_cong as HD  # noqa: E402
import sinh_tai_lieu_trach_nhiem as S  # noqa: E402

AGENTS = GOC / ".claude" / "agents"
SO = json.loads((GOC / "config" / "phan_cong_cong_cu.json").read_text(encoding="utf-8"))["cong_cu"]
NT = json.loads((GOC / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))["cong"]


def _tep(g):
    return (AGENTS / f"{HD.dieu_phoi_cong(g)}.md").read_text(encoding="utf-8")


def _khoi(g):
    van = _tep(g)
    return van[van.index("<!-- BO-NGHE-CONG:BAT-DAU"):van.index("<!-- BO-NGHE-CONG:KET-THUC -->")]


@pytest.mark.parametrize("g", HD.CONG)
def test_agent_cong_mang_du_nghe_da_gop(g):
    khoi = _khoi(g)
    thieu = [t for t, m in SO.items() if m.get("pham_vi") == "nghien_cuu" and g in (m.get("cong") or [])
             and f"`tools/{t}`" not in khoi]
    assert not thieu, f"{g}: agent cổng chưa biết công cụ {thieu}"
    for nv in HD.NHIEM_VU[g]:
        dong = next(d for d in khoi.splitlines() if d.startswith(f"- **{nv['ma']}**"))
        if nv["agent"] != HD.dieu_phoi_cong(g):
            assert f"`.claude/agents/{nv['agent']}.md`" in dong and (AGENTS / f"{nv['agent']}.md").is_file()
        assert all(f"`{a}`" in dong for a in nv["cham_chuyen_mon"]), nv["ma"]
        cua_nv = [tc for tc, sp in HD.PHAN_CONG[g].items() if nv["ma"] in re.findall(r"G\d+-T\d+", sp)]
        assert all(re.search(rf"{tc}(?![0-9a-z])", dong) for tc in cua_nv), nv["ma"]


@pytest.mark.parametrize("g", HD.CONG)
def test_agent_cong_giu_du_nguyen_tac_da_duyet(g):
    van = _tep(g)
    assert [x["ma"] for x in NT[g] if x["ma"] not in van] == []
    assert "TỰ LÀM trọn từng nhiệm vụ" in van and "BẢN KÊ NGHỀ" in van


LOI_QUA_TONG = "Các cổng không gặp trực tiếp chủ nhiệm đề tài"  # bác sĩ 27/12/2026


@pytest.mark.parametrize("g", HD.CONG)
def test_cong_khong_gap_chu_nhiem(g):
    van = _tep(g)
    dau = van[:van.index("\n---", 4)]
    assert "chỉ nhận việc và báo cáo qua dieu-phoi-nghien-cuu, không gặp chủ nhiệm" in dau
    assert LOI_QUA_TONG in van and "GỬI ĐIỀU PHỐI TỔNG" in van and "nêu NGAY cho bác sĩ" not in van
    thang = [d[:120] for d in van.splitlines() if re.search(r"(⇒|—|,) (báo|hỏi|trình) (bác sĩ|PI|chủ nhiệm)\b", d)]
    assert thang == [], f"{g}: còn lời dặn nói thẳng với chủ nhiệm"


def test_dieu_phoi_tong_xu_ly_va_chiu_trach_nhiem():
    tong = (AGENTS / f"{S.DIEU_PHOI_TONG}.md").read_text(encoding="utf-8")
    khoi = tong[tong.index("Mọi việc qua bạn"):tong.index("**Triệu tập = hỏi bác sĩ trước**")]
    assert LOI_QUA_TONG in " ".join(khoi.split())
    for chu in ("*Nhận việc:*", "*Xử lý:*", "*Thông qua:*", "*Trình:*", "không tin lời báo", "nhận trách nhiệm"):
        assert chu in khoi, chu
    hoi_dong = (AGENTS / "_HOI-DONG-CONG.md").read_text(encoding="utf-8")
    assert "nêu NGAY cho bác sĩ" in tong and "nghĩa là chuyển QUA điều phối tổng" in hoi_dong


def test_cong_cu_khong_co_chu_o_cong_van_hien_o_dung_chung(monkeypatch):
    monkeypatch.setattr(S, "_cong_cu_cua_cong", lambda _g: {
        "la.py": {"chu": "agent-la", "viec": "x " * 200},
        "khai.py": {"chu": "agent-la", "nhiem_vu": ["G1-T2"], "viec": "y"}})
    khoi = S.khoi_bo_nghe("G1")
    chung = khoi[khoi.index("Dùng chung"):]
    assert "`tools/la.py`" in chung and "sổ tay `agent-la`" in chung and "`tools/khai.py`" not in chung
    assert max(map(len, khoi.splitlines())) < 1200


def test_chen_lan_dau_va_thay_lan_sau_ra_mot_khoi():
    goc = "## 3. a\n\n## 4. b\n"
    mot = S.ap_dung_bo_nghe(goc, "G8")
    assert mot.index("## 3b.") < mot.index("## 4. b") and S.ap_dung_bo_nghe(mot, "G8") == mot
    with pytest.raises(ValueError):
        S.ap_dung_bo_nghe("## 3. a\n", "G8")
