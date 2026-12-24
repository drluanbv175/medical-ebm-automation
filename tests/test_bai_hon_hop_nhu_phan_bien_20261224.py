"""Bài báo của đề tài hỗn hợp, đọc như một phản biện (24/12/2026).

Bản thảo giả lập nói ở Phương pháp «kết quả tích hợp trình bày bằng bảng tích hợp», đề cương và SAP §17 cũng hứa, nhưng
cả bài không có bảng nào; Tóm tắt và Kết luận chỉ kể thử nghiệm, người đọc không biết có phỏng vấn. Các cổng G7, G8
không báo. Khoá: G7 dựng bảng tích hợp từ khoá `bang_tich_hop` của tệp kết quả định tính, đối chiếu từng số ở ô định
lượng với G6; thiếu hay lệch thì để ô [CẦN], không dựng thay; luật Q6 chặn bài hứa mà không có.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gia_lap_bien_the_kho as BTK  # noqa: E402
import hon_hop as HH  # noqa: E402
import quet_dien_sai_kieu as Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests.test_coreq_srqr_bat_chan_20261122 import _tv_hon_hop  # noqa: E402

TOM_G6 = {"n_total": 208, "primary_outcome": {"group_1": {"n": 104, "events": 67, "pct": 64.4},
                                              "group_0": {"n": 104, "events": 46, "pct": 44.2}},
          "poisson_pr": {"PR_adj": 1.4565, "CI_95": [1.1213, 1.8921], "p": 0.0048}}
CD_DAT, CD_KHONG = "Tin nhắn thành thói quen", "Quên thuốc khi đi làm xa"


def _de_tai(d: Path, bang=None) -> tuple[dict, dict]:
    mm = json.loads(json.dumps(BTK.kich_ban_kho()["rct_hon_hop"]["pi"]["G1"]["mixed_methods"]))
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "rct", "mixed_methods": mm}}},
                                                  ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "G6_analysis_summary.json").write_text(json.dumps(TOM_G6), encoding="utf-8", newline="\n")
    kq = {"so_moi": 12, "khong_tham_gia": {}, "so_phong_van": 9, "tong_ban": 9, "chu_de": [
        {"ten": CD_DAT, "so_ban": 5, "ban_go_bang": ["PV01"], "nhom": "Người đạt kiểm soát"},
        {"ten": CD_KHONG, "so_ban": 4, "ban_go_bang": ["PV02"], "nhom": "Người không đạt kiểm soát"}]}
    if bang is not None:
        kq["bang_tich_hop"] = bang
    (d / G7.TEP_KET_QUA_DINH_TINH_HH).parent.mkdir(parents=True, exist_ok=True)
    (d / G7.TEP_KET_QUA_DINH_TINH_HH).write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8", newline="\n")
    return G7._doc_meta_g7(d), G7._ket_qua_dinh_tinh_hon_hop(d)


def _nd(meta: dict) -> list[str]:
    return [r["chu_de"] for r in HH.chu_de_tich_hop(meta)]


def _hang(meta: dict, **doi) -> list[dict]:
    n = _nd(meta)
    return [{**{"noi_dung": n[0], "chu_de": [CD_DAT], "nhan_dinh": "Hội tụ: lời kể khớp với số",
                "dinh_luong": "Kiểm soát huyết áp tháng 6: 67/104 (64,4%) so với 46/104 (44,2%); PR 1,46 "
                              "(KTC 95% 1,12–1,89)"}, **doi},
            {"noi_dung": n[1], "chu_de": [CD_KHONG], "nhan_dinh": "Bổ sung: cho biết lý do",
             "dinh_luong": "Không đạt trong nhóm can thiệp: 37/104 (35,6%)"},
            {"noi_dung": n[2], "chu_de": [CD_KHONG, CD_DAT], "nhan_dinh": "Bất đồng: cần tìm hiểu thêm",
             "dinh_luong": "208 người được phân tích sau 6 tháng"}]


def test_bang_tich_hop_du_noi_dung_dem_ban_go_bang_va_khong_con_o_cho(tmp_path):
    meta, _ = _de_tai(tmp_path)
    meta, kq = _de_tai(tmp_path, _hang(meta))
    dong = G7.bang_tich_hop_g7(tmp_path, meta, kq)
    bang = [d for d in dong if d.startswith("|")]
    assert len(bang) == 2 + 3 and "[CẦN" not in "\n".join(dong), dong
    assert bang[2].startswith(f"| {_nd(meta)[0]} | Kiểm soát huyết áp tháng 6: 67/104 (64,4%)")
    assert f"«{CD_DAT}» (5/9 bản gỡ băng)" in bang[2] and "| Hội tụ: lời kể khớp với số |" in bang[2]
    assert f"«{CD_KHONG}» (4/9 bản gỡ băng); «{CD_DAT}» (5/9 bản gỡ băng)" in bang[4]
    assert Q._BANG_TICH_HOP.search("\n".join(dong))


@pytest.mark.parametrize("doi, o_cho", [
    ({"dinh_luong": "Kiểm soát huyết áp tháng 6: 76/104 (64,4%)"}, "đối chiếu lại số 76: không có trong kết quả G6"),
    ({"dinh_luong": "Tỷ lệ đạt 64,9% so với 44,2%"}, "đối chiếu lại số 64,9: không có trong kết quả G6"),
    ({"dinh_luong": ""}, "kết quả định lượng của nội dung này"),
    ({"chu_de": ["Chủ đề không có trong phân tích"]}, "chủ đề định tính ứng với nội dung này"),
    ({"chu_de": [CD_DAT, "Chủ đề bịa"]}, "chủ đề định tính ứng với nội dung này"),
    ({"nhan_dinh": "Rất thú vị"}, "nhận định hội tụ, bổ sung hoặc bất đồng"),
])
def test_o_sai_hoac_thieu_thi_de_o_can_khong_dung_thay(tmp_path, doi, o_cho):
    meta, _ = _de_tai(tmp_path)
    meta, kq = _de_tai(tmp_path, _hang(meta, **doi))
    dong = G7.bang_tich_hop_g7(tmp_path, meta, kq)
    hang_1 = [d for d in dong if d.startswith("|")][2]
    assert "[CẦN" in hang_1 and o_cho in hang_1, hang_1
    assert "\n".join(dong).count("[CẦN") == 1


def test_chua_ai_ghi_bang_thi_moi_noi_dung_g1_van_co_dong_cho(tmp_path):
    meta, kq = _de_tai(tmp_path)
    dong = [d for d in G7.bang_tich_hop_g7(tmp_path, meta, kq) if d.startswith("|")][2:]
    assert [d.split(" | ")[0].strip("| ") for d in dong] == _nd(meta)
    assert all(d.count("[CẦN") == 3 for d in dong)


@pytest.mark.parametrize("chu, sai", [
    ("67/104 (64,4%)", []), ("37/104 (35,6%) không đạt", []), ("PR 1,46 (KTC 95% 1,12–1,89); p = 0,005", []),
    ("đích dưới 140/90 mmHg ở tháng 6", []), ("PR 1,56", ["1,56"]), ("68 người", ["68"]), ("64,5%", ["64,5"])])
def test_so_trong_o_dinh_luong_doi_chieu_g6_dung_so_le(tmp_path, chu, sai):
    _de_tai(tmp_path)
    assert G7.so_ngoai_g6(tmp_path, chu) == sai


def test_khoi_g7_co_bang_o_ket_qua_va_dong_tom_tat(tmp_path):
    meta, _ = _de_tai(tmp_path)
    meta, _ = _de_tai(tmp_path, _hang(meta))
    kt = G7.khoi_dinh_tinh_g7(tmp_path, meta, HH.nguon_dinh_tinh(meta))
    assert "| Nội dung tích hợp | Kết quả định lượng |" in "\n".join(kt["ket_qua"])
    tt = "\n".join(kt["tom_tat"])
    assert tt.startswith("**Cấu phần định tính:** Thiết kế hỗn hợp giải thích tuần tự, báo cáo theo GRAMMS và COREQ; "
                         "9 người được phỏng vấn; "), tt
    assert f"người đạt kiểm soát nêu «{CD_DAT}»" in tt and f"người không đạt kiểm soát nêu «{CD_KHONG}»" in tt


# ───────────────────────────── luật Q6 của cổng ─────────────────────────────
BAI = """# Bài

## TÓM TẮT

**Kết luận:** {kl_tt}

## II. PHƯƠNG PHÁP

Thiết kế hỗn hợp định lượng – định tính giải thích tuần tự; kết quả tích hợp trình bày bằng bảng tích hợp.

## III. KẾT QUẢ

{bang}

## IV. BÀN LUẬN

x.

## V. KẾT LUẬN

{kl}

## LỜI CẢM ƠN
"""
BANG = "| Nội dung tích hợp | Kết quả định lượng |\n|---|---|\n| a | b |"
DU = "Tin nhắn làm tăng tỷ lệ kiểm soát. Người không đạt kiểm soát nêu ba lý do."
THIEU = "Tin nhắn làm tăng tỷ lệ kiểm soát huyết áp."


@pytest.mark.parametrize("kl_tt, bang, kl, mau", [
    (DU, BANG, DU, []),
    (DU, "x.", DU, ["không có bảng tích hợp nào"]),
    (THIEU, BANG, DU, ["Kết luận của Tóm tắt không nói gì về cấu phần định tính"]),
    (DU, BANG, THIEU, ["mục Kết luận không nói gì về cấu phần định tính"]),
    ("[CẦN KẾT QUẢ THẬT]", BANG, "[CẦN KẾT QUẢ THẬT]", []),
])
def test_q6_bai_hon_hop(kl_tt, bang, kl, mau):
    loi = [c for _so, c in Q._q6_hon_hop(BAI.format(kl_tt=kl_tt, bang=bang, kl=kl))]
    assert len(loi) == len(mau) and all(any(m in x for x in loi) for m in mau), loi


def test_q6_khong_bao_oan_bai_khong_hon_hop():
    van = BAI.format(kl_tt=THIEU, bang="x.", kl=THIEU).replace(
        "Thiết kế hỗn hợp định lượng – định tính giải thích tuần tự; kết quả tích hợp trình bày bằng bảng tích hợp.",
        "Thử nghiệm ngẫu nhiên song song.")
    assert Q._q6_hon_hop(van) == []


def test_q6_duoc_cong_goi_tren_ban_thao():
    van = BAI.format(kl_tt=DU, bang="x.", kl=DU)
    assert any("không có bảng tích hợp nào" in c for _so, c in Q._q6(van))


# ───────────────────────────── đồ gá giả lập lấy số từ G6 của chính lượt đó ─────────────────────────────
def test_do_ga_giai_thich_dung_so_g6(tmp_path):
    tv = _tv_hon_hop(tmp_path)
    (tv.out / "G6_analysis_summary.json").write_text(json.dumps(TOM_G6), encoding="utf-8", newline="\n")
    at = {"primary_outcome": {"group_1": {"n": 104, "events": 7}, "group_0": {"n": 104, "events": 5}}}
    (tv.out / "G6_TH_bien_co_bat_loi_analysis_summary.json").write_text(json.dumps(at), encoding="utf-8", newline="\n")
    tv._cau_phan_dinh_tinh_hon_hop()
    meta = G7._doc_meta_g7(tv.out)
    dong = G7.bang_tich_hop_g7(tv.out, meta, G7._ket_qua_dinh_tinh_hon_hop(tv.out))
    assert "[CẦN" not in "\n".join(dong) and "67/104 (64,4%)" in dong[6], dong
