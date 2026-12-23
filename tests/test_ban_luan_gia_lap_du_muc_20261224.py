"""24/12/2026 — 27 kịch bản giả lập đỏ cùng lúc trên GitHub vì lời bàn luận mẫu thiếu mục chuẩn báo cáo.

Lời diễn giải của mỗi kịch bản viết tay trong `ho_so_tron_vong`; K18 chỉ chấm nó khi giả lập chạy tới G7, tức sau 7–20
phút mỗi kịch bản ở CI. Sửa một câu cho hay hơn có thể làm mất một mục mà không ai biết cho tới lúc đó. Phép thử này
ghép phần Bàn luận và Kết luận của MỌI kịch bản từ hồ sơ tĩnh rồi chấm bằng chính bộ tiêu chí của cổng, chỉ xét mục đặt
trọn ở hai phần ấy. Mã biến thể phải đi kèm: bỏ nó thì chuẩn riêng của thiết kế (CONSORT Pilot, SQUIRE, TREND…) không
được chấm và kết quả xanh giả.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_chan_thuc as CT  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as T  # noqa: E402

HAI_PHAN = {"ban_luan", "ket_luan"}
#: mẫu ô bản thảo của `tra_loi_G7` nằm ở phần Bàn luận (mục 3 «giải thích» và các mục TREND 20, 22)
O_BAN_LUAN = ("giai thich sinh hoc", "dien giai xet ky vong", "thanh cong, rao can", "boi canh chung cu va ly thuyet")
#: câu cân đối lợi ích–tác hại của RCT do bộ máy sinh từ kết quả G6 (`_muc_dien_giai`), không có trong hồ sơ tĩnh
CAU_TON_HAI = " Về tác hại, tỷ lệ người có biến cố bất lợi là 9%; lợi ích cần được cân nhắc cùng các tác hại này."


def moi_kich_ban() -> dict:
    return {**GL.KICH_BAN, **KHO.kich_ban_kho(), **CT.kich_ban_chan_thuc()}


def _dien(x: object) -> str:
    """Thay mọi ô số `{…}` bằng một con số: phép thử này chấm lời, không chấm số."""
    return re.sub(r"\{[^{}]*\}", "1,23", str(x or ""))


def ma_bien_the(x: object) -> str | None:
    if isinstance(x, dict):
        k = x.get("bien_the_thiet_ke")
        if isinstance(k, dict) and k.get("ma"):
            return str(k["ma"])
        x = list(x.values())
    if isinstance(x, (list, tuple)):
        return next((r for v in x if (r := ma_bien_the(v))), None)
    return None


def hai_phan_cuoi(kb: dict, bt: str | None) -> str:
    """Bản thảo rút gọn: Bàn luận và Kết luận ghép đúng thứ tự mục mà G7 in."""
    hs = kb.get("ho_so_tron_vong") or {}
    dg, tl = hs.get("dien_giai") or {}, hs.get("tra_loi_G7") or []
    muc_4 = _dien(dg.get("muc_4"))
    m = G7._HAN_CHE_RE.search(muc_4)
    manh, han_che = (muc_4[:m.start()], muc_4[m.start():]) if m else (muc_4, "")
    khai = (hs.get("tac_gia_G7") or {}).get("bien_the_bao_cao") or {}
    rieng = [f"{nhan}: {_dien(khai[k])}" for k, nhan, chuong in (BTTK.BIEN_THE.get(bt or "") or {})
             .get("bao_cao_tac_gia", ()) if k in khai and "ban_luan" in chuong]
    giai = [_dien(v) for mau, v in tl if any(o in mau for o in O_BAN_LUAN)]
    ket = [_dien(v) for mau, v in tl if mau.startswith("^conclusion")]
    muc_2 = _dien(dg.get("muc_2")) + (CAU_TON_HAI if kb["thiet_ke"] == "rct" else "")
    return "\n\n".join([
        "# Đề tài giả lập", "## II. PHƯƠNG PHÁP", "Xem đề cương.", "## IV. BÀN LUẬN",
        f"**§1 Tóm tắt phát hiện chính:**  \n{muc_2}",
        f"**§2 Đối chiếu với y văn (Literature context):**  \n{_dien(dg.get('muc_3'))}",
        "**§3 Giải thích cơ chế:**  \n" + "\n\n".join(giai), f"**§4 Điểm mạnh (Strengths):**  \n{manh}",
        f"**§5 Hạn chế (Limitations):**  \n{han_che}",
        f"**§6 Ý nghĩa lâm sàng và chính sách (Implications):**  \n{_dien(dg.get('muc_5'))}", *rieng,
        "## V. KẾT LUẬN", *ket]) + "\n"


def muc_thieu(kb: dict) -> list[str]:
    bt, tk = ma_bien_the(kb), kb.get("ma_thiet_ke") or kb["thiet_ke"]
    k = T.doi_chieu_ban_thao(hai_phan_cuoi(kb, bt), tk, True, bt)
    phan = {(c, m.ma): set(m.phan) for c, _l in k["chuan"] for m in T.danh_sach_muc_ban_thao(c, tk, bt) or []}
    return [f"{r.chuan} {r.ma}: {'; '.join(r.thieu)}" for r in k["ket_qua"]
            if r.trang_thai == "thieu" and (p := phan.get((r.chuan, r.ma))) and p <= HAI_PHAN]


def test_moi_kich_ban_du_muc_chuan_o_ban_luan_va_ket_luan():
    bo = moi_kich_ban()
    assert len(bo) >= 60
    assert {ma: t for ma, kb in bo.items() if (t := muc_thieu(kb))} == {}


@pytest.mark.parametrize("ma,chuan", [("rct_thi_diem", "CONSORT Pilot"), ("thuan_tap_cai_tien_cl", "SQUIRE"),
                                      ("thuan_tap_truoc_sau", "TREND"), ("cat_ngang_mr", "STROBE-MR")])
def test_chuan_rieng_cua_bien_the_cung_duoc_cham(ma, chuan):
    """Bỏ mã biến thể thì chuẩn riêng biến mất khỏi danh sách và phép thử trên xanh giả."""
    kb = moi_kich_ban()[ma]
    bt = ma_bien_the(kb)
    ten = [c for c, _l in T.doi_chieu_ban_thao(hai_phan_cuoi(kb, bt), kb.get("ma_thiet_ke") or kb["thiet_ke"],
                                              True, bt)["chuan"]]
    assert any(chuan.lower() in c.lower() for c in ten), ten


def test_bo_mot_y_thi_phep_quet_bao_dung_muc():
    kb = moi_kich_ban()["rct_thi_diem"]
    hs = kb["ho_so_tron_vong"]
    xau = {**kb, "ho_so_tron_vong": {**hs, "dien_giai": {k: re.sub(r"(?i)áp dụng lại được[^.]*\.", "", str(v))
                                                         for k, v in hs["dien_giai"].items()}}}
    assert muc_thieu(kb) == []
    assert [x.split(":")[0].split()[-1] for x in muc_thieu(xau)] == ["21"]
