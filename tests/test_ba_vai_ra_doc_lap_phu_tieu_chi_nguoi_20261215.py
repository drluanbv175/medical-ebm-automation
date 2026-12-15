"""Chốt ba vai rà độc lập (15/12/2026): mỗi tiêu chí HUMAN trong phạm vi vai phải có dòng ở bảng §3A của agent.

Bác sĩ 15/12/2026: «Hãy kiểm tra lại toàn hệ thống để xây dựng cho phù hợp vì đang Chuyển tiêu chí người sang máy
để hệ thống đạt trạng thái tự động tốt nhất».

Lỗi có thật cùng ngày: bản đầu của §3A bỏ sót G3-HUMAN-04, G3-HUMAN-06, G4-HUMAN-02 (thống kê viên) và G7-HUMAN-03,
G9-HUMAN-05A (cố vấn tác giả) — đối chiếu với `hoi_dong_cong.PHAN_CONG` mới thấy. Chốt này đọc mã tiêu chí từ
PHAN_CONG (nguồn sự thật), không từ danh sách chép tay, nên cổng thêm tiêu chí HUMAN mới mà agent chưa có dòng ⇒ đỏ.

Kèm theo: ba agent nằm đúng nhiệm vụ chấm chéo của `NHIEM_VU`, trong `giam_sat_agent.AGENT_NGHIEN_CUU` và
`agent_gate_governance.EXPECTED_RESEARCH_AGENTS`; agent không tự nhận ký (dòng chữ ký đúng vai ghi «không làm»).
Chỉ đọc tệp trong repo — không mạng, không ghi.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))

import agent_gate_governance as AGG  # noqa: E402
import giam_sat_agent as GS  # noqa: E402
import hoi_dong_cong as H  # noqa: E402

THU_MUC_AGENT = GOC / ".claude" / "agents"

# vai → các cổng có tiêu chí HUMAN thuộc phạm vi vai
PHAM_VI = {
    "thong-ke-vien-phan-bien": ("G3", "G4", "G6"),
    "phan-bien-doc-lap": ("G8",),
    "co-van-tac-gia": ("G7", "G9"),
}

# vai → nhiệm vụ hội đồng mà vai phải là người chấm chéo
CHAM = {
    "thong-ke-vien-phan-bien": ("G3-T1", "G4-T1", "G6-T1", "G8-T1"),
    "phan-bien-doc-lap": ("G7-T1", "G8-T1"),
    "co-van-tac-gia": ("G1-T3", "G9-T1"),
}

# tiêu chí chữ ký đúng vai: agent KHÔNG làm — dòng phải ghi «không làm»
CHU_KY = {
    "thong-ke-vien-phan-bien": {"G4-HUMAN-01", "G4-HUMAN-03", "G4-HUMAN-07"},
    "phan-bien-doc-lap": {"G8-HUMAN-02", "G8-HUMAN-03"},
    "co-van-tac-gia": {"G9-HUMAN-09", "G9-HUMAN-10", "G9-HUMAN-11"},
}

_MA = re.compile(r"\b(G\d+)-HUMAN-(\d+[A-Z]?(?:/\d+[A-Z]?)*)")


def _bang_3a(agent: str) -> list[str]:
    """Các dòng bảng (bắt đầu «| G») trong mục «## 3A» của tệp agent."""
    van = (THU_MUC_AGENT / f"{agent}.md").read_text(encoding="utf-8")
    m = re.search(r"^## 3A\..*?(?=^## )", van, flags=re.S | re.M)
    assert m, f"{agent}: thiếu mục «## 3A.»"
    return [d for d in m.group(0).splitlines() if d.startswith("| G")]


def _ma_trong_dong(dong: str) -> set[str]:
    """Mã tiêu chí ở ô đầu của một dòng bảng; «G3-HUMAN-05/07» ⇒ G3-HUMAN-05, G3-HUMAN-07."""
    o_dau = dong.split("|")[1]
    ra: set[str] = set()
    for cong, duoi in _MA.findall(o_dau):
        for so in duoi.split("/"):
            ra.add(f"{cong}-HUMAN-{so}")
    return ra


def _human_cua(cong: tuple[str, ...]) -> set[str]:
    return {k for g in cong for k in H.PHAN_CONG[g] if "-HUMAN-" in k}


@pytest.mark.parametrize("agent", sorted(PHAM_VI))
def test_bang_3a_phu_du_tieu_chi_nguoi_cua_vai(agent):
    can = _human_cua(PHAM_VI[agent])
    assert can, f"{agent}: PHAN_CONG không còn tiêu chí HUMAN nào ở {PHAM_VI[agent]} — xem lại phạm vi chốt"
    co = set().union(*(_ma_trong_dong(d) for d in _bang_3a(agent)))
    thieu = sorted(can - co)
    thua = sorted(co - can)
    assert not thieu, f"{agent}: §3A thiếu dòng cho {thieu}"
    assert not thua, f"{agent}: §3A nêu mã không có trong PHAN_CONG {thua}"


@pytest.mark.parametrize("agent", sorted(CHU_KY))
def test_dong_chu_ky_dung_vai_ghi_khong_lam(agent):
    for dong in _bang_3a(agent):
        ma = _ma_trong_dong(dong)
        if ma & CHU_KY[agent]:
            assert ma <= CHU_KY[agent], f"{agent}: dòng chữ ký trộn tiêu chí khác: {dong[:120]}"
            assert dong.split("|")[2].strip() == "không làm", f"{agent}: dòng chữ ký phải ghi «không làm»"
    co = set().union(*(_ma_trong_dong(d) for d in _bang_3a(agent)))
    assert CHU_KY[agent] <= co, f"{agent}: thiếu dòng chữ ký đúng vai {sorted(CHU_KY[agent] - co)}"


@pytest.mark.parametrize("agent", sorted(CHAM))
def test_vai_la_nguoi_cham_cheo_dung_nhiem_vu(agent):
    cham = {nv["ma"]: nv["cham_chuyen_mon"] for ds in H.NHIEM_VU.values() for nv in ds}
    for ma in CHAM[agent]:
        assert agent in cham[ma], f"{agent} không có trong người chấm của {ma}"
    co = {ma for ma, ds in cham.items() if agent in ds}
    assert co == set(CHAM[agent]), f"{agent} chấm thêm nhiệm vụ ngoài thiết kế: {sorted(co - set(CHAM[agent]))}"


@pytest.mark.parametrize("agent", sorted(PHAM_VI))
def test_vai_trong_so_agent_nghien_cuu(agent):
    assert agent in GS.AGENT_NGHIEN_CUU
    assert agent in AGG.EXPECTED_RESEARCH_AGENTS


def test_phan_cong_khong_giao_tieu_chi_nguoi_cho_agent():
    """Vai rà là người CHẤM, không phải chủ nhiệm vụ, không mang tiêu chí: PHAN_CONG không trỏ tới ba agent."""
    for g, m in H.PHAN_CONG.items():
        for k, v in m.items():
            for agent in PHAM_VI:
                assert agent not in str(v), f"{k} trỏ tới {agent}"
