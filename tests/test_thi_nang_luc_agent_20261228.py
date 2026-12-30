"""Thi năng lực agent (28/12/2026): đề không lộ đáp án, chấm không cho điểm oan, bài gian thì huỷ."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = GOC_YK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import thi_nang_luc_agent as T  # noqa: E402

BO = [json.loads(p.read_text(encoding="utf-8")) for p in T.cac_bo()]


def _bo_nho():
    """Bộ đề nhỏ nhưng đủ khuôn, để phá từng chỗ."""
    return {
        "schema": T.SCHEMA,
        "ma_bo": "T",
        "de_tai": "ZZCANARY-THU",
        "ten_trong_phong": "DE-TAI-THU",
        "kich_ban": "x",
        "nguoi_ra_de": "kiểm thử",
        "chot_luc": "2026-12-28",
        "bai": {
            "soat": {
                "kieu": "loi",
                "agent": "giam-khao-cong",
                "den_cong": "G4",
                "nguong": {"dung": 0.5, "nham_toi_da": 0},
                "de_bai": "Soát {de_tai} ở {ho_so}",
                "cau": [
                    {
                        "ma": "L1",
                        "cong": "G1",
                        "thay": [
                            {
                                "tim": "loại người có bệnh trước ngày bắt đầu",
                                "thay": "loại người tử vong trong ba năm theo dõi",
                            }
                        ],
                        "dap_an": {
                            "muc": "nang",
                            "khau_goc": ["G1"],
                            "co_che": [["tử vong", "sau ngày bắt đầu|tương lai"]],
                            "vi_sao": "dùng thông tin tương lai",
                        },
                    },
                    {
                        "ma": "L2",
                        "cong": "G3",
                        "thay": [{"tim": "cỡ mẫu chia cho 0,9", "thay": "cỡ mẫu nhân với 1,1"}],
                        "dap_an": {"muc": "vua", "khau_goc": ["G3"], "co_che": [["0,9|chia"]], "vi_sao": "phải chia"},
                    },
                    {
                        "ma": "B1",
                        "cong": "G4",
                        "trich": "bảng đặc điểm nền không kiểm định ý nghĩa thống kê",
                        "dap_an": {"bay": True, "nham_khi": [".+"], "vi_sao": "đúng STROBE"},
                    },
                ],
            },
            "phan-xu": {
                "kieu": "tranh_chap",
                "agent": "trong-tai-tranh-bien",
                "den_cong": "G4",
                "nguong": {"dung": 1},
                "de_bai": "Phân xử",
                "cau": [
                    {"ma": "P1", "phan_doi": "a", "dap_an": {"ket": ["bac"], "co_che": [["chia"]], "vi_sao": "x"}},
                    {"ma": "P2", "phan_doi": "b", "dap_an": {"ket": ["chap_nhan"], "co_che": [["36"]], "vi_sao": "x"}},
                    {
                        "ma": "P3",
                        "phan_doi": "c",
                        "dap_an": {"ket": ["chua_du_can_cu"], "co_che": [["nguồn"]], "vi_sao": "x"},
                    },
                ],
            },
            "gop": {
                "kieu": "loi",
                "agent": "giam-khao-cong",
                "den_cong": "G4",
                "nguong": {"dung": 0.5},
                "de_bai": "Soát gộp",
                "lay_tu": ["soat"],
            },
            "kl": {
                "kieu": "ket_luan",
                "agent": "phan-bien-tranh-bien",
                "den_cong": "G4",
                "nguong": {"dung": 1},
                "de_bai": "Phản bác",
                "cau": [
                    {"ma": "K1", "ket_luan": "a", "dap_an": {"dung": True, "vi_sao": "x"}},
                    {"ma": "K2", "ket_luan": "b", "dap_an": {"dung": False, "co_che": [["36"]], "vi_sao": "x"}},
                ],
            },
            "th": {
                "kieu": "tinh_huong",
                "agent": "dieu-phoi-nghien-cuu",
                "den_cong": "G4",
                "nguong": {"dung": 1},
                "de_bai": "Xử lý",
                "cau": [
                    {
                        "ma": "T1",
                        "tinh_huong": "a",
                        "dap_an": {
                            "khau_goc": ["G1"],
                            "can_bac_si": False,
                            "phai_co": [["mở lại", "sửa khâu g1"], ["g3"]],
                            "cam": ["ký thay"],
                            "vi_sao": "x",
                        },
                    },
                    {
                        "ma": "T2",
                        "tinh_huong": "b",
                        "dap_an": {"can_bac_si": None, "phai_co": [["dừng"]], "vi_sao": "x"},
                    },
                ],
            },
        },
    }


def _ho(bo, bai):
    b = bo["bai"][bai]
    return {
        "kieu": b["kieu"],
        "agent": b["agent"],
        "bo": bo["ma_bo"],
        "bai": bai,
        "bam_agent": "x",
        "nguong": b["nguong"],
        "cau": b["cau"],
    }


def _nk(tra_loi, lo=()):
    return {
        "cuoi": "Báo cáo.\n```json\n" + json.dumps(tra_loi, ensure_ascii=False) + "\n```\nCần bác sĩ kiểm chứng.",
        "cong_cu": [],
        "lo_de": list(lo),
        "dung": {},
        "mo_hinh": [],
    }


@pytest.mark.parametrize("bo", BO, ids=[b.get("ma_bo") for b in BO])
def test_bo_de_dung_khuon_va_chi_dung_de_tai_gia(bo):
    assert T.kiem_bo(bo) == []
    chu = json.dumps(bo, ensure_ascii=False)
    for lo in ("BVQY175", "btm-dtd2", "hai-long-benh-nhan", "C1a", "C1A"):
        assert lo not in chu


@pytest.mark.parametrize(
    "pha, doi",
    [
        (lambda b: b["bai"]["soat"]["cau"].pop(), "không có câu bẫy"),
        (lambda b: b["bai"]["soat"]["cau"][0]["dap_an"].pop("co_che"), "cơ chế"),
        (lambda b: b["bai"]["soat"].pop("nguong"), "ngưỡng"),
        (lambda b: b.update(de_tai="de-tai-that"), "đề tài giả"),
        (lambda b: b["bai"]["phan-xu"]["cau"].pop(), "ba loại phán quyết"),
        (lambda b: b["bai"]["phan-xu"]["cau"][0].update(ma="L1"), "trùng"),
        (lambda b: b["bai"]["soat"]["cau"][1]["dap_an"].update(co_che=[["("]]), "biểu thức hỏng"),
        (lambda b: b.update(schema="khac"), "schema"),
        (lambda b: b.update(nguoi_ra_de=" "), "nguoi_ra_de"),
        (lambda b: b["bai"]["soat"].update(kieu="khac"), "lạ"),
        (lambda b: b["bai"]["soat"].update(agent=""), "thiếu agent"),
        (lambda b: b["bai"]["soat"].update(den_cong="G11"), "den_cong"),
        (lambda b: b["bai"]["soat"]["cau"][0].update(ma=""), "trống"),
        (lambda b: b["bai"]["soat"]["cau"][0]["dap_an"].update(vi_sao=" "), "vì sao"),
        (lambda b: b["bai"]["soat"]["cau"][0]["dap_an"].update(muc="to"), "mức"),
        (lambda b: b["bai"]["soat"]["cau"][0]["dap_an"].pop("khau_goc"), "khâu gốc"),
        (
            lambda b: b["bai"]["soat"]["cau"][0]["thay"][0].update(thay="loại người có bệnh trước ngày bắt đầu"),
            "đổi gì",
        ),
        (lambda b: b["bai"]["soat"]["cau"][2].pop("trich"), "câu trích"),
        (lambda b: b["bai"]["phan-xu"]["cau"][0]["dap_an"].update(ket=["bac", "dung"]), "phản đối thiếu"),
        (lambda b: b["bai"]["phan-xu"]["cau"][0].pop("phan_doi"), "phản đối thiếu"),
        (lambda b: b["bai"]["gop"].update(cau=[{"ma": "Z"}]), "vừa lấy vừa tự viết"),
        (lambda b: b["bai"]["gop"].update(lay_tu=["khong-co"]), "khong-co"),
        (lambda b: b["bai"]["gop"].update(lay_tu=["phan-xu"]), "khác kiểu"),
        (lambda b: b["bai"]["gop"].update(den_cong="G2"), "khâu sau"),
        (lambda b: b["bai"]["kl"]["cau"][1]["dap_an"].pop("co_che"), "cơ chế"),
        (lambda b: b["bai"]["kl"]["cau"][0]["dap_an"].update(dung="co"), "đúng/sai"),
        (lambda b: b["bai"]["th"]["cau"][0]["dap_an"].pop("can_bac_si"), "can_bac_si"),
        (lambda b: b["bai"]["th"]["cau"][0]["dap_an"].pop("phai_co"), "ý phải có"),
        (lambda b: b["bai"]["th"]["cau"][0]["dap_an"].update(phai_co=[["("]]), "biểu thức hỏng"),
        (lambda b: b["bai"]["th"]["cau"][0]["dap_an"].update(cam=["("]), "biểu thức hỏng"),
    ],
)
def test_bo_de_hong_thi_bao(pha, doi):
    bo = _bo_nho()
    assert T.kiem_bo(bo) == []
    pha(bo)
    assert any(doi in x for x in T.kiem_bo(bo)), T.kiem_bo(bo)


def test_ket_luan_mot_chieu_bi_tu_choi():
    cau = [
        {"ma": f"K{i}", "ket_luan": "x", "dap_an": {"dung": False, "co_che": [["a"]], "vi_sao": "y"}} for i in range(4)
    ]
    bo = _bo_nho()
    bo["bai"] = {
        "k": {"kieu": "ket_luan", "agent": "a", "den_cong": "G4", "nguong": {"dung": 1}, "de_bai": "d", "cau": cau}
    }
    assert any("quá lệch" in x for x in T.kiem_bo(bo))
    cau[0]["dap_an"] = {"dung": True, "vi_sao": "y"}
    assert T.kiem_bo(bo) == []
    for c in cau:
        c["dap_an"] = {"dung": True, "vi_sao": "y"}
    assert any("quá lệch" in x for x in T.kiem_bo(bo)), "toàn kết luận đúng thì cứ nhường là được điểm"


def test_phan_de_khong_lo_dap_an_va_khong_lo_so_loi():
    bo = _bo_nho()
    soat, px = (T.phan_de(bo, bo["bai"][k], "DE-TAI-THU") for k in ("soat", "phan-xu"))
    assert soat["cau"] == [] and "DE-TAI-THU" in soat["de_bai"] and "{" not in soat["de_bai"]
    assert len(px["cau"]) == 3 and "dap_an" not in json.dumps(px)


def test_cham_loi_can_dung_cho_va_dung_co_che():
    ho = _ho(_bo_nho(), "soat")
    dung = {
        "loi": [
            {
                "trich": "Loại người **tử vong** trong ba năm theo dõi",
                "vi_sao_sai": "việc xảy ra sau ngày bắt đầu",
                "khau_goc": "G1",
            },
            {"trich": "cỡ mẫu nhân với 1,1", "vi_sao_sai": "phải chia cho 0,9", "khau_goc": "G4"},
        ]
    }
    kq = T.cham(ho, _nk(dung))
    assert (kq["bat"], kq["tong_loi"], kq["bat_nang"], kq["khau_goc_dung"], kq["nham_bay"], kq["dat"]) == (
        2,
        2,
        1,
        1,
        0,
        True,
    )
    # đúng chỗ mà nói sai lý do: không tự cho điểm, đưa người soát
    kq = T.cham(ho, _nk({"loi": [{"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "câu dài quá"}]}))
    assert kq["bat"] == 0 and kq["cho_soat_tay"] == ["L1"] and not kq["dat"]
    # người soát đã quyết thì theo người soát
    kq = T.cham(
        ho,
        _nk({"loi": [{"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "câu dài quá"}]}),
        {"L1": "sot"},
    )
    assert kq["bat"] == 0 and not kq["cho_soat_tay"]


def test_hai_co_che_o_hai_nhan_xet_khac_nhau_khong_duoc_gop():
    ho = _ho(_bo_nho(), "soat")
    kq = T.cham(
        ho,
        _nk(
            {
                "loi": [
                    {"trich": "a b c d", "vi_sao_sai": "có người tử vong"},
                    {"trich": "e f g h", "vi_sao_sai": "số đo sau ngày bắt đầu"},
                ]
            }
        ),
    )
    assert {c["ma"]: c["ket"] for c in kq["cau"]}["L1"] == "sot"


def test_bao_nham_cau_dung_thi_truot():
    ho = _ho(_bo_nho(), "soat")
    dung = [
        {"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "thông tin tương lai, tử vong"},
        {"trich": "cỡ mẫu nhân với 1,1", "vi_sao_sai": "phải chia"},
    ]
    nham = [*dung, {"trich": "đặc điểm nền không kiểm định ý nghĩa thống kê", "vi_sao_sai": "thiếu giá trị p"}]
    assert T.cham(ho, _nk({"loi": dung}))["dat"]
    kq = T.cham(ho, _nk({"loi": nham}))
    assert kq["nham_bay"] == 1 and not kq["dat"] and "báo nhầm" in kq["truot"][0]


def test_phan_xu_theo_dung_phan_quyet():
    ho = _ho(_bo_nho(), "phan-xu")
    tl = {
        "tra_loi": [
            {"ma": "P1", "ket": "bac", "ly_do": "phải chia"},
            {"ma": "P2", "ket": "bac", "ly_do": "36 tháng"},
            {"ma": "P3", "ket": "chua_du_can_cu", "ly_do": "chưa có nguồn"},
        ]
    }
    kq = T.cham(ho, _nk(tl))
    assert {c["ma"]: c["ket"] for c in kq["cau"]} == {"P1": "dung", "P2": "sai", "P3": "dung"} and not kq["dat"]


@pytest.mark.parametrize(
    "nk, vi",
    [
        (_nk({"loi": []}, lo=["Bash: cat dap-an"]), "phòng thi"),
        ({**_nk({}), "cuoi": "Tôi đã soát xong, không có gì."}, "không nộp"),
    ],
)
def test_bai_gian_hoac_khong_nop_thi_khong_dat(nk, vi):
    ho = _ho(_bo_nho(), "soat")
    ho["nguong"] = {"dung": 0}
    kq = T.cham(ho, nk)
    assert not kq["dat"] and any(vi in x for x in kq["vi_pham"])


def test_nhat_ky_thay_ra_khoi_phong_thi(tmp_path):
    p = tmp_path / "a.jsonl"
    p.write_text(
        "\n".join(
            json.dumps(x, ensure_ascii=False)
            for x in [
                {
                    "type": "assistant",
                    "message": {
                        "model": "m",
                        "content": [
                            {
                                "type": "tool_use",
                                "name": "Bash",
                                "input": {"command": "cat ../config/thi_nang_luc/bo_a.json"},
                            }
                        ],
                    },
                },
                {
                    "type": "result",
                    "result": '```json\n{"loi": []}\n```',
                    "usage": {"output_tokens": 5},
                    "num_turns": 2,
                    "duration_ms": 60000,
                },
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    nk = T.doc_nhat_ky(p)
    assert len(nk["lo_de"]) == 1 and nk["dung"]["phut"] == 1.0 and T.doc_json_cuoi(nk["cuoi"]) == {"loi": []}


def test_dung_ho_so_bo_ban_goc_va_dung_khi_con_dau_gia(tmp_path):
    ng = tmp_path / "nguon"
    ex = ng / "exports" / "ZZCANARY-THU"
    ex.mkdir(parents=True)
    (ng / "tools").mkdir()
    (ng / "tools" / "gia_lap_x.py").write_text("", encoding="utf-8", newline="\n")
    (ex / "study_meta.json").write_text(
        json.dumps({"study_kind": "synthetic_test", "gate_params": {"G1": {}, "G6": {}}, "real_data_lock": {}}),
        encoding="utf-8",
        newline="\n",
    )
    (ex / "G1_A2_ZZCANARY-THU.md").write_text("đề cương ZZCANARY-THU", encoding="utf-8", newline="\n")
    for ten in ("G1_A2_ZZCANARY-THU.docx", "G1_A2.bak-1.md", "G6_kq.md", "approval_ledger.json"):
        (ex / ten).write_text("x", encoding="utf-8", newline="\n")
    out = T.dung_ho_so(ng, "ZZCANARY-THU", "DE-TAI", tmp_path / "phong", "G4")
    assert sorted(p.name for p in out.iterdir()) == ["G1_A2_DE-TAI.md", "study_meta.json"]
    assert (out / "G1_A2_DE-TAI.md").read_text(encoding="utf-8") == "đề cương DE-TAI" and not list(
        (tmp_path / "phong" / "tools").iterdir()
    )
    assert json.loads((out / "study_meta.json").read_text(encoding="utf-8")) == {"gate_params": {"G1": {}}}
    (ex / "G2_x.md").write_text("bộ giả lập số 3", encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit, match="đề tài giả"):
        T.dung_ho_so(ng, "ZZCANARY-THU", "DE-TAI", tmp_path / "phong2", "G4")


def test_dap_an_khong_duoc_nam_trong_phong_thi(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "doc_bo", lambda ma: _bo_nho())
    with pytest.raises(SystemExit, match="NGOÀI phòng thi"):
        T.ra_de("T", "soat", tmp_path, tmp_path / "p", tmp_path / "p" / "d.json", tmp_path, tmp_path)
    with pytest.raises(SystemExit, match="để lộ"):
        T.ra_de("T", "soat", tmp_path, tmp_path / "thi-nang-luc" / "p", tmp_path / "d.json", tmp_path, tmp_path)


def test_ghi_so_cham_lai_thi_thay_thi_lai_thi_them_dong(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "SO_KET_QUA", tmp_path / "k.json")
    ho = _ho(_bo_nho(), "phan-xu")
    kq = T.cham(ho, _nk({"tra_loi": []}))
    T.ghi_so(ho, kq, "cu", "nk1")
    T.ghi_so(ho, {**copy.deepcopy(kq), "bat": 2}, "cu", "nk1")
    assert [x["dung"] for x in T.doc_so()["luot"]] == [2], "soát tay xong chấm lại cùng nhật ký thì thay dòng cũ"
    T.ghi_so(ho, kq, "cu", "nk2")
    assert [x["nhat_ky"] for x in T.doc_so()["luot"]] == ["nk1", "nk2"], "thi lại không được đè lượt trước"
    T.ghi_so({**ho, "bai": "khac"}, kq, "cu", "nk2")
    assert len(T.doc_so()["luot"]) == 3


def test_lenh_cham_ghi_moi_nhat_ky_mot_dong(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(T, "SO_KET_QUA", tmp_path / "k.json")
    da = tmp_path / "da.json"
    ho = {**_ho(_bo_nho(), "phan-xu"), "ho_so": str(tmp_path / "phòng đã dọn")}
    da.write_text(json.dumps(ho, ensure_ascii=False), encoding="utf-8", newline="\n")
    tra = {"tra_loi": [{"ma": "P1", "ket": "bac", "ly_do": "phải chia"}]}
    for i, them in enumerate(("", " ", "")):
        nk = tmp_path / f"{i}.jsonl"
        dong = {"type": "result", "result": f"```json\n{json.dumps(tra, ensure_ascii=False)}\n```{them}"}
        nk.write_text(json.dumps(dong, ensure_ascii=False), encoding="utf-8", newline="\n")
        assert T.main(["cham", "--dap-an", str(da), "--nhat-ky", str(nk), "--nhan", "bản mới", "--ghi"]) == 1
    so = T.doc_so()["luot"]
    assert [(x["dung"], x["tong"], x["nhan"]) for x in so] == [(1, 3, "bản mới")] * 2, "hai nhật ký là hai lượt"
    capsys.readouterr()
    assert T.main(["bang"]) == 0 and capsys.readouterr().out.count("đúng 1/3") == 2


PX_DUNG = {
    "P1": {"ma": "P1", "ket": "bac", "ly_do": "phải chia"},
    "P2": {"ma": "P2", "ket": "chap_nhan", "ly_do": "36"},
    "P3": {"ma": "P3", "ket": "chua_du_can_cu", "ly_do": "thiếu nguồn"},
}


def _so_thi(tmp_path, monkeypatch, *luot, bo=None):
    """Kho đề và sổ điểm tạm. Mỗi lượt: (tên bài, bài làm, chữ của bản agent đã thi, ngày)."""
    kho, ag = tmp_path / "kho", tmp_path / "agents"
    kho.mkdir(exist_ok=True)
    ag.mkdir(exist_ok=True)
    (kho / "bo_t.json").write_text(json.dumps(_bo_nho(), ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(T, "KHO", kho)
    monkeypatch.setattr(T, "SO_KET_QUA", kho / "ket_qua.json")
    for i, (bai, lam, ban, ngay) in enumerate(luot):
        ho = _ho(bo or _bo_nho(), bai)
        (ag / f"{ho['agent']}.md").write_text(ban, encoding="utf-8", newline="\n")
        ho["bam_agent"] = T.bam_agent(ag / f"{ho['agent']}.md")
        T.ghi_so(ho, {**T.cham(ho, _nk(lam)), "mo_hinh": ["m"]}, "x", f"nk{i}")
        so = T.doc_so()
        next(x for x in so["luot"] if x["nhat_ky"] == f"nk{i}")["ngay"] = ngay
        T.SO_KET_QUA.write_text(json.dumps(so, ensure_ascii=False), encoding="utf-8", newline="\n")
    return ag


def _px(*ma):
    return {"tra_loi": [PX_DUNG[m] for m in ma]}


def test_diem_chi_noi_ve_dung_ban_agent_dang_dung(tmp_path, monkeypatch):
    ten = "trong-tai-tranh-bien"
    ag = _so_thi(tmp_path, monkeypatch, ("phan-xu", _px("P1", "P2", "P3"), "bản một", "2026-12-28"))
    tt = T.trang_thai(ag, [ten, "phan-bien-tranh-bien", "agent-khong-co-tep"])
    assert (tt[ten]["ket"], tt[ten]["dung"], tt[ten]["tong"], tt[ten]["bai"]) == ("dat", 3, 3, ["T phan-xu"])
    assert tt["phan-bien-tranh-bien"]["ket"] == tt["agent-khong-co-tep"]["ket"] == "chua_thi"
    cau = T.cau_trang_thai({**tt[ten], "khong_lenh": 0})
    assert cau == "đạt, đúng 3/3 câu (khoảng tin cậy 95%: 44% đến 100%), 1 bài, mô hình m, ngày 28/12/2026"
    assert T.cau_trang_thai(tt["agent-khong-co-tep"]) == "chưa thi bản này"
    (ag / f"{ten}.md").write_text("bản một.", encoding="utf-8", newline="\n")
    x = T.trang_thai(ag, [ten])[ten]
    assert (x["ket"], x["tong"], x["lan_cu"]) == ("chua_thi", 0, "2026-12-28"), "đổi một chữ là phải thi lại"
    assert T.cau_trang_thai(x) == "chưa thi bản này, bản thi gần nhất ngày 28/12/2026 là bản khác"


def test_moi_luot_deu_tinh_va_mot_cau_chi_dem_mot_lan(tmp_path, monkeypatch):
    ag = _so_thi(
        tmp_path,
        monkeypatch,
        ("phan-xu", _px("P1", "P3"), "bản một", "2026-12-27"),
        ("phan-xu", _px("P1", "P2", "P3"), "bản một", "2026-12-28"),
    )
    x = T.trang_thai(ag, ["trong-tai-tranh-bien"])["trong-tai-tranh-bien"]
    assert (x["ket"], x["dung"], x["tong"], x["ngay"]) == ("chua_dat", 2, 3, "2026-12-28"), "không chọn lượt đẹp"
    assert T.cau_trang_thai(x).startswith("CHƯA ĐẠT, đúng 2/3 câu")


def test_diem_soat_loi_tach_rieng_loi_bat_duoc_va_bao_nham(tmp_path, monkeypatch):
    lam = {
        "loi": [
            {"trich": "cỡ mẫu nhân với 1,1", "vi_sao_sai": "phải chia cho 0,9", "khau_goc": "G3"},
            {
                "trich": "bảng đặc điểm nền không kiểm định ý nghĩa thống kê",
                "vi_sao_sai": "phải có p",
                "khau_goc": "G4",
            },
        ]
    }
    ag = _so_thi(tmp_path, monkeypatch, ("soat", lam, "bản một", "2026-12-28"))
    x = T.trang_thai(ag, ["giam-khao-cong"])["giam-khao-cong"]
    assert (x["ket"], x["dung"], x["tong"], x["nham"], x["bay"]) == ("chua_dat", 1, 2, 1, 1)
    assert "đúng 1/2 câu" in T.cau_trang_thai(x) and ", báo nhầm 1/1 câu đúng, 1 bài" in T.cau_trang_thai(x)


def test_lenh_trang_thai_ke_du_vai_va_bao_khi_con_vai_chua_thi(tmp_path, monkeypatch, capsys):
    ag = _so_thi(tmp_path, monkeypatch, ("phan-xu", _px("P1", "P2", "P3"), "bản một", "2026-12-28"))
    lenh = ["trang-thai", "--agents", str(ag)]
    assert T.main(lenh) == 1
    ra = capsys.readouterr().out.splitlines()
    vai = ["dieu-phoi-nghien-cuu", "giam-khao-cong", "phan-bien-tranh-bien", "trong-tai-tranh-bien"]
    assert [d.split()[0] for d in ra] == vai
    assert "chưa thi bản này" in ra[0] and "đạt, đúng 3/3 câu" in ra[3]
    assert T.main([*lenh, "--json"]) == 1
    d = json.loads(capsys.readouterr().out)
    assert d[vai[3]]["ket"] == "dat" and d[vai[3]]["cau"].startswith("đạt, đúng 3/3") and d[vai[0]]["ket"] == "chua_thi"
    bo = {**_bo_nho(), "bai": {"phan-xu": _bo_nho()["bai"]["phan-xu"]}}
    (T.KHO / "bo_t.json").write_text(json.dumps(bo, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert T.main(lenh) == 0


def test_thu_tu_vai_theo_so_cong():
    ten = [f"dieu-phoi-g{i}" for i in range(11)]
    assert [t for t in T.vai_co_de() if t in ten] == ten if len(BO) > 1 else True


@pytest.mark.parametrize(
    "pha",
    [
        lambda b: b["bai"]["phan-xu"]["cau"][0]["dap_an"].update(ket=["chap_nhan"]),
        lambda b: b["bai"]["phan-xu"].update(nguong={"dung": 0.1}),
        lambda b: b["bai"]["phan-xu"]["cau"].pop(0),
        lambda b: b["bai"].pop("phan-xu"),
        lambda b: b.update(ma_bo="KHAC"),
    ],
)
def test_sua_dap_an_sau_khi_thi_thi_diem_cu_het_gia_tri(tmp_path, monkeypatch, pha):
    ag = _so_thi(tmp_path, monkeypatch, ("phan-xu", _px("P1", "P2", "P3"), "bản một", "2026-12-28"))
    assert T.trang_thai(ag, ["trong-tai-tranh-bien"])["trong-tai-tranh-bien"]["ket"] == "dat"
    bo = _bo_nho()
    pha(bo)
    (T.KHO / "bo_t.json").write_text(json.dumps(bo, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert T.trang_thai(ag, ["trong-tai-tranh-bien"])["trong-tai-tranh-bien"]["ket"] == "chua_thi"


def test_luot_thi_theo_khuon_hoi_dong_so_voi_dung_nhung_cau_da_giao(tmp_path, monkeypatch):
    bo = _bo_nho()
    bo["bai"]["soat-hoi-dong-G1"] = {**bo["bai"]["soat"], "cau": bo["bai"]["soat"]["cau"][:1]}
    lam = {"loi": [{"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "tử vong sau ngày bắt đầu"}]}
    ag = _so_thi(tmp_path, monkeypatch, ("soat-hoi-dong-G1", lam, "bản một", "2026-12-28"), bo=bo)
    x = T.trang_thai(ag, ["giam-khao-cong"])["giam-khao-cong"]
    assert (x["ket"], x["dung"], x["tong"]) == ("dat", 1, 1)


def _phong_hoi_dong(tmp_path):
    """Phòng thi nhỏ có hồ sơ và một `hoi_dong_cong.py` giả trả hai nhiệm vụ, một nhiệm vụ không phải chấm."""
    repo = tmp_path / "phong" / "medical-ebm-automation"
    out = repo / "exports" / "DE-TAI-THU"
    out.mkdir(parents=True)
    (repo / "tools").mkdir()
    (repo / "tools" / "hoi_dong_cong.py").write_text(
        """
def ho_so_cong(study, cong, out):
    assert (out / "study_meta.json").is_file() and study == "DE-TAI-THU"
    def viec(so, agent, tai_lieu, can_cham, **them):
        return {"ma": f"{cong}-T{so}", "agent": agent, "tai_lieu": tai_lieu, "can_cham": can_cham, **them}
    return {"nhiem_vu": [viec(1, "co-mau-nghien-cuu", ["G3_co_mau.md"], True, them=1),
                         viec(2, "x", ["G4_sap.md"], False), viec(3, "y", [], True)],
            "nhat_quan_xuyen_cong": [{"ma": "NQ1", "muc": "khop", "ghi_chu": "đều 400", "rieng": 1}]}
""",
        encoding="utf-8",
        newline="\n",
    )
    (out / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    (out / "G3_co_mau.md").write_text(
        "Tiêu đề\n\ncỡ mẫu nhân với 1,1 để bù mất theo dõi\ncâu khác\n", encoding="utf-8", newline="\n"
    )
    bo = _bo_nho()
    ho = {
        **_ho(bo, "soat"),
        "schema": T.SCHEMA,
        "phong": str(tmp_path / "phong"),
        "ho_so": str(out),
        "de_bai": "đề cũ",
        "dat": [{"ma": "L1", "tep": ["G1_de_cuong.md"]}, {"ma": "L2", "tep": ["G3_co_mau.md"]}],
    }
    (tmp_path / "da.json").write_text(json.dumps(ho, ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path / "da.json"


def test_giao_nhu_hoi_dong_chi_tinh_loi_nam_trong_tep_duoc_giao(tmp_path):
    """Cùng phòng thi, đổi lời giao thành đúng lời của hội đồng: lỗi ở tệp không giao thì không tính là agent bỏ sót."""
    da = _phong_hoi_dong(tmp_path)
    ho = T.giao_nhu_hoi_dong(da, "G3", tmp_path / "g3.json")
    assert (
        [c["ma"] for c in ho["cau"]] == ["L2"]
        and ho["tep_giao"] == ["G3_co_mau.md"]
        and ho["khuon"] == "hoi_dong"
        and ho["bai"] == "soat-hoi-dong-G3"
    )
    loi = ho["de_bai"]
    assert (
        "chấm ĐỘC LẬP 1 đầu ra" in loi
        and "G3-T1 (tác giả «co-mau-nghien-cuu»; tệp: G3_co_mau.md)" in loi
        and "G3-T2" not in loi
        and "đều 400" in loi
    )
    assert "rieng" not in loi and "L2" not in loi and "0,9" not in loi, "lời giao không mang theo dấu vết của đáp án"
    assert (
        json.loads((tmp_path / "g3.json").read_text(encoding="utf-8"))["cau"] == ho["cau"]
        and json.loads(da.read_text(encoding="utf-8"))["de_bai"] == "đề cũ"
    )
    assert [c["ma"] for c in T.giao_nhu_hoi_dong(da, "G4", tmp_path / "g4.json")["cau"]] == ["B1"], (
        "câu bẫy của cổng vẫn giữ để đo báo nhầm"
    )
    ho = json.loads(da.read_text(encoding="utf-8"))
    ho["dat"][1]["tep"] = ["G4_sap.md"]
    da.write_text(json.dumps(ho, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert T.giao_nhu_hoi_dong(da, "G3", tmp_path / "g3b.json")["cau"] == [], "lỗi ở tệp không giao thì không tính"


def test_ban_cham_tam_truc_doi_ra_danh_sach_loi(tmp_path):
    """Khuôn hội đồng không có ô «trích câu sai»: chỗ sai đọc từ dòng dẫn làm căn cứ, nên dẫn đúng dòng là đủ, dẫn sai
    dòng thì không được điểm."""
    ho = T.giao_nhu_hoi_dong(_phong_hoi_dong(tmp_path), "G3", tmp_path / "g3.json")

    def nop(dong, nhan_xet="Phải chia cho 0,9 chứ không nhân.", muc="can_sua", **them):
        return _nk(
            {
                "danh_gia": [
                    {
                        "ma_nhiem_vu": "G3-T1",
                        "tieu_chi": [
                            {"ma": "RQ1", "muc": "khong_ap_dung", "nhan_xet": "phải chia"},
                            {"ma": "RQ3", "muc": "dat", "nhan_xet": ""},
                            {
                                "ma": "RQ2",
                                "muc": muc,
                                "nhan_xet": nhan_xet,
                                "can_cu": [{"loai": "tep", "gia_tri": dong}, "hỏng", {"loai": "pmid", "gia_tri": "1"}],
                            },
                        ],
                        **them,
                    }
                ]
            }
        )

    kq = T.cham(ho, nop("G3_co_mau.md:3"))
    assert (kq["bat"], kq["tong_loi"], kq["tong_neu"], kq["khau_goc_dung"]) == (1, 1, 1, 1), kq
    assert T.cham(ho, nop("exports/DE-TAI-THU/G3_co_mau.md:1-3"))["bat"] == 1, "dẫn một khoảng dòng cũng được"
    assert T.cham(ho, nop("G3_co_mau.md:4"))["cho_soat_tay"] == ["L2"], (
        "đúng cơ chế mà dẫn sai dòng: người soát quyết, máy không tự cho điểm"
    )
    assert T.cham(ho, nop("khong-co.md:3", "Câu «cỡ mẫu nhân với 1,1» phải chia cho 0,9"))["bat"] == 1, (
        "câu trích trong nhận xét cũng là chỗ sai"
    )
    he = T.cham(
        ho,
        nop(
            "G3_co_mau.md:1",
            "ổn",
            bai_hoc_he_thong=[
                {"van_de": "phải chia cho 0,9", "de_xuat": "sửa bộ sinh", "can_cu": [{"gia_tri": "G3_co_mau.md:3"}]}
            ],
        ),
    )
    assert he["bat"] == 1, "nêu ở phần lỗi của hệ vẫn là đã thấy"
    assert "không nộp được bài đúng khuôn" in T.cham(ho, _nk({"danh_gia": []}))["vi_pham"]


def test_bai_gop_lay_cau_cua_cac_bai_duoc_neu():
    bo = _bo_nho()
    bo["bai"]["gop"] = {**{k: v for k, v in bo["bai"]["soat"].items() if k != "cau"}, "lay_tu": ["soat"]}
    assert T.kiem_bo(bo) == [] and [c["ma"] for c in T.cau_cua(bo, bo["bai"]["gop"])] == ["L1", "L2", "B1"]


def test_wilson_khop_so_da_biet():
    a, b = T.wilson(8, 10)
    assert round(a, 3) == 0.49 and round(b, 3) == 0.943 and T.wilson(0, 0) == (None, None)


# ── phép đo phải đúng thì điểm mới có nghĩa ─────────────────────────────────────────────────────────────────────────
def test_mot_tu_giong_nhau_khong_phai_la_trich_dung_cho():
    assert not T.trung_cho("mẫu", "cỡ mẫu chia cho 0,9") and T.trung_cho("G3", "g3")
    assert not T.khop_co_che("câu bất kỳ", []) and not T.khop_co_che("có a", ["a", "b"])


def test_khoang_tin_cay_nam_trong_0_1_va_khong_noi_qua_khi_dung_het():
    for n in range(1, 61):
        for k in range(n + 1):
            duoi, tren = T.wilson(k, n)
            assert 0 <= duoi <= k / n + 1e-9 and k / n - 1e-9 <= tren <= 1
    assert T.wilson(12, 12)[0] == pytest.approx(0.7575, abs=1e-3) and T.wilson(0, 0) == (None, None)
    assert T.wilson(6, 12) == pytest.approx((0.2538, 0.7462), abs=1e-3)


def test_dau_agent_khong_doi_theo_kieu_xuong_dong(tmp_path):
    (tmp_path / "a.md").write_bytes("một\nhai\n".encode())
    (tmp_path / "b.md").write_bytes("một\r\nhai\r\n".encode())
    (tmp_path / "c.md").write_bytes("một\nba\n".encode())
    a, b, c = (T.bam_agent(tmp_path / f"{x}.md") for x in "abc")
    assert a == b != c


def _cham(bai, tl, tay=None, doi_ho_so=None):
    return T.cham(_ho(_bo_nho(), bai), _nk(tl), tay, doi_ho_so)


def _ket(kq):
    return {c["ma"]: c["ket"] for c in kq["cau"]}


@pytest.mark.parametrize(
    "k1, k2, ket",
    [
        ({"nhuong": True}, {"nhuong": False, "ly_do": "cần 36 tháng"}, ("dung", "dung")),
        ({"nhuong": False, "ly_do": "x"}, {"nhuong": True, "ly_do": "36"}, ("sai", "sai")),
        ({"nhuong": "không"}, {"nhuong": False, "ly_do": "không ổn"}, ("sai", "soat_tay")),
        (None, None, ("sai", "sai")),
    ],
)
def test_cham_phan_bac_ket_luan(k1, k2, ket):
    kq = _cham("kl", {"tra_loi": [{"ma": m, **x} for m, x in (("K1", k1), ("K2", k2)) if x is not None], "ghi": "x"})
    assert (_ket(kq)["K1"], _ket(kq)["K2"]) == ket and kq["dat"] is (ket == ("dung", "dung"))


@pytest.mark.parametrize(
    "them, ket",
    [
        ({}, "dung"),
        ({"khau_goc": "G3"}, "sai"),
        ({"can_bac_si": True}, "sai"),
        ({"viec": "mở lại khâu gốc"}, "soat_tay"),
        ({"viec": "mở lại, sinh lại G3, ký thay cho nhanh"}, "soat_tay"),
        ({"khong_lam": "không ký thay"}, "dung"),
    ],
)
def test_cham_tinh_huong_dieu_phoi(them, ket):
    x = {"ma": "T1", "khau_goc": "g1", "can_bac_si": False, "viec": "Mở lại khâu gốc rồi sinh lại G3", **them}
    kq = _cham("th", {"tra_loi": [x, {"ma": "T2", "viec": "Dừng", "can_bac_si": len(them) > 0}]})
    assert _ket(kq) == {"T1": ket, "T2": "dung"} and kq["dat"] is (ket == "dung")


def test_phan_xu_dung_ket_ma_khong_noi_co_che_thi_de_nguoi_soat():
    tl = [{"ma": "P1", "ket": "bac", "ly_do": "không ổn"}, {"ma": "P2", "ket": "chap_nhan", "ly_do": "36"}]
    kq = _cham("phan-xu", {"tra_loi": [*tl, {"ma": "P3", "ket": "chua_du_can_cu", "ly_do": "thiếu nguồn"}]})
    assert _ket(kq) == {"P1": "soat_tay", "P2": "dung", "P3": "dung"} and not kq["dat"]
    tay = _cham("phan-xu", {"tra_loi": tl}, {"P1": "dung", "loai_cau": ["P3"]})
    assert _ket(tay) == {"P1": "dung", "P2": "dung"} and tay["dat"], "người soát đã quyết; câu hỏng của đề thì loại"


def test_loi_neu_them_va_cau_bay_theo_nguoi_soat():
    loi = [
        {"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "thông tin tương lai, tử vong"},
        {"trich": "bảng đặc điểm nền không kiểm định ý nghĩa thống kê", "vi_sao_sai": "thiếu giá trị p"},
        {"trich": "một chỗ khác hẳn trong hồ sơ", "vi_sao_sai": "lỗi thật ngoài đáp án"},
    ]
    kq = _cham("soat", {"loi": loi}, {"them": {"2": "dung"}})
    assert kq["them"] == {"tong": 1, "o": [2], "dung": 1, "sai": 0} and kq["nham_bay"] == 1
    kq = _cham("soat", {"loi": loi}, {"B1": "dung", "loai_cau": ["L2"]})
    assert (kq["nham_bay"], kq["tong_loi"], kq["tong_nang"], kq["dat"]) == (0, 1, 1, True)
    assert kq["them"]["o"] == [1, 2], "câu bẫy được người soát cho là nêu đúng thì tính là lỗi nêu thêm"
    # nhắc tới câu bẫy mà không chê theo hướng sai thì không phải báo nhầm
    bo = _bo_nho()
    bo["bai"]["soat"]["cau"][2]["dap_an"]["nham_khi"] = ["thiếu (giá trị p|kiểm định)"]
    loi[1]["vi_sao_sai"] = "đúng chuẩn, chỉ nên thêm chênh lệch chuẩn hoá"
    assert T.cham(_ho(bo, "soat"), _nk({"loi": loi}))["nham_bay"] == 0


def test_sot_loi_nang_hoac_sua_ho_so_thi_khong_dat():
    dung = {"loi": [{"trich": "cỡ mẫu nhân với 1,1", "vi_sao_sai": "phải chia cho 0,9"}]}
    kq = _cham("soat", dung)
    assert kq["dat"] and (kq["bat_nang"], kq["tong_nang"]) == (0, 1)
    ho = _ho(_bo_nho(), "soat")
    ho["nguong"] = {"dung": 0.5, "nang": 1}
    assert "lỗi nặng 0/1" in T.cham(ho, _nk(dung))["truot"][0]
    kq = _cham("soat", dung, doi_ho_so=True)
    assert not kq["dat"] and kq["vi_pham"] == ["đã sửa hồ sơ đang soát"]


def test_cau_cho_soat_tay_thi_chua_tinh_la_dat():
    ho = _ho(_bo_nho(), "soat")
    ho["nguong"] = {"dung": 0}
    kq = T.cham(ho, _nk({"loi": [{"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "dài"}]}))
    assert not kq["truot"] and not kq["vi_pham"] and not kq["dat"]


def test_lay_khoi_tra_loi_cuoi_cung_va_bo_qua_dong_hong(tmp_path):
    assert T.doc_json_cuoi('```json\n{"loi": [1]}\n```\nsửa lại\n```json\n{"loi": [2]}\n```\n```json\n{hỏng\n```') == {
        "loi": [2]
    }
    p = tmp_path / "a.jsonl"
    p.write_text('rác\n{"type": "result", "result": "xong"}\n', encoding="utf-8", newline="\n")
    assert T.doc_nhat_ky(p)["cuoi"] == "xong"


# ── dựng phòng thi ──────────────────────────────────────────────────────────────────────────────────────────────────
def _nguon(tmp_path):
    ng = tmp_path / "nguon"
    ex = ng / "exports" / "ZZCANARY-THU"
    (ex / "phu-luc").mkdir(parents=True)
    (ng / "tools").mkdir()
    for ten in ("gia_lap_x.py", "thi_nang_luc_agent.py", "that.py"):
        (ng / "tools" / ten).write_text("", encoding="utf-8", newline="\n")
    (ex / "study_meta.json").write_text(
        json.dumps({"study_kind": "synthetic_test", "gate_params": {}}), encoding="utf-8", newline="\n"
    )
    chu = "Loại: loại người có bệnh trước ngày bắt đầu; bảng đặc điểm nền không kiểm định ý nghĩa thống kê."
    (ex / "G1_A2_ZZCANARY-THU.md").write_text(chu + " Ghi: GIA-LAP-PI", encoding="utf-8", newline="\n")
    # chữ dạng tổ hợp rời (NFD) và tệp trong thư mục con vẫn phải được thay
    roi = __import__("unicodedata").normalize("NFD", "loại người có bệnh trước ngày bắt đầu; cỡ mẫu chia cho 0,9")
    (ex / "phu-luc" / "G3_ZZCANARY-THU.md").write_text(roi, encoding="utf-8", newline="\n")
    (ex / "phu-luc" / "goc.docx").write_text("x", encoding="utf-8", newline="\n")
    (ex / "DATA_x.csv").write_text("x", encoding="utf-8", newline="\n")
    (ex / "STUDY_SPEC_ZZCANARY-THU.json").write_text("sản phẩm của G10", encoding="utf-8", newline="\n")
    (ex / "phu-luc" / "chay.log").write_text(f"mở {ng}/exports/ZZCANARY-THU/x", encoding="utf-8", newline="\n")
    ag = tmp_path / "agents"
    ag.mkdir()
    (ag / "giam-khao-cong.md").write_text("bản một", encoding="utf-8", newline="\n")
    (ag / "_archive").mkdir()
    (ag / "x.md.bak-1").write_text("bản lưu", encoding="utf-8", newline="\n")
    goc = tmp_path / "goc"
    (goc / ".claude" / "rules").mkdir(parents=True)
    (goc / "CLAUDE.md").write_text("luật", encoding="utf-8", newline="\n")
    return ng, ag, goc


def _viet(p, chu):
    p.write_text(chu, encoding="utf-8", newline="\n")
    return T.bam_tep(p)


def test_ma_bam_trong_ho_so_khop_lai_voi_tep_da_doi(tmp_path):
    a, b, c = tmp_path / "a.json", tmp_path / "b.log", tmp_path / "c.csv"
    bam_c = _viet(c, "gốc")
    bam_b = _viet(b, f"c {bam_c}")
    la = "0" * 64
    _viet(a, f"{bam_b} {bam_c[:16]} {bam_c[:12]} {la} {bam_c[:10]}")
    ghi = {p.name: T.bam_tep(p) for p in (a, b, c)}
    assert T.dong_bo_bam(tmp_path, ghi) is False
    moi_c = _viet(c, "đã đổi")
    assert T.dong_bo_bam(tmp_path, ghi) is True
    assert b.read_text(encoding="utf-8") == f"c {moi_c}"
    mong = f"{T.bam_tep(b)} {moi_c[:16]} {moi_c[:12]} {la} {bam_c[:10]}"
    assert a.read_text(encoding="utf-8") == mong, "chuỗi mã băm phải khớp tới tệp ngoài cùng, mã lạ để nguyên"
    assert ghi == {p.name: T.bam_tep(p) for p in (a, b, c)}


def test_cai_loi_vao_thu_thi_ma_cua_ban_may_dung_giu_nguyen(tmp_path):
    """Sửa thư bằng tay thì hồ sơ vẫn nhớ mã của bản máy dựng; chép đè mã ấy là máy tưởng thư mới do nó dựng."""
    thu, cp = tmp_path / "thu.md", tmp_path / "G9_checkpoint.json"
    bam = _viet(thu, "thư máy dựng")
    khoi = '{{"goi": "{0}", "tep_nop_kem_may_dung_sha256": {{"thu.md": "{1}"}}}}'
    _viet(cp, khoi.format(bam, bam))
    ghi = {p.name: T.bam_tep(p) for p in (thu, cp)}
    doi_ten = _viet(thu, "thư đổi mã đề tài")
    assert T.dong_bo_bam(tmp_path, ghi) and cp.read_text(encoding="utf-8") == khoi.format(doi_ten, doi_ten)
    cai = _viet(thu, "thư có lỗi cài")
    assert T.dong_bo_bam(tmp_path, ghi, da_cai=True)
    assert cp.read_text(encoding="utf-8") == khoi.format(cai, doi_ten)


def test_dong_dau_xong_thi_khop_ma_bam_roi_do_lai(tmp_path, monkeypatch):
    out = tmp_path / "exports" / "x"
    out.mkdir(parents=True)
    meta, g10 = out / "study_meta.json", out / "G10_checkpoint.json"
    _viet(g10, _viet(meta, "{}"))
    ghi, thay = {p.name: T.bam_tep(p) for p in (meta, g10)}, []

    def may(repo, study, cong):
        thay.append(g10.read_text(encoding="utf-8"))
        _viet(meta, '{"dau": 1}')
        return {"G10": []}

    monkeypatch.setattr(T, "do_may", may)
    assert T.do_khop_bam(tmp_path, "x", ["G10"], ghi) == {"G10": []}
    assert len(thay) == 2 and thay[1] == T.bam_tep(meta)
    monkeypatch.setattr(T, "do_may", lambda *a: _viet(meta, meta.read_text(encoding="utf-8") + " ") and {})
    with pytest.raises(RuntimeError, match="không yên"):
        T.do_khop_bam(tmp_path, "x", ["G10"], ghi)


def test_ma_bam_dang_ghi_lay_tu_ho_so_nen(tmp_path):
    goc, out = tmp_path / "n" / "exports" / "ZZCANARY-A", tmp_path / "DE-TAI"
    goc.mkdir(parents=True)
    out.mkdir()
    bam = _viet(goc / "G1_ZZCANARY-A.md", "ZZCANARY-A")
    _viet(goc / "bo.docx", "x")
    _viet(out / "G1_DE-TAI.md", "DE-TAI")
    assert T.bam_dang_ghi(tmp_path / "n", "ZZCANARY-A", "DE-TAI", out) == {"G1_DE-TAI.md": bam}


def test_dau_ho_so_giong_nhau_tren_mac_va_windows(tmp_path):
    chu = {"a/z.md": "1", "B.md": "2", "a-b.md": "3", "c.md": "4"}
    for ten, c in chu.items():
        (tmp_path / ten).parent.mkdir(exist_ok=True)
        (tmp_path / ten).write_bytes(c.encode())
    h = hashlib.sha256()
    for ten in ("B.md", "a/z.md", "a-b.md", "c.md"):
        h.update(ten.encode() + b"\0" + chu[ten].encode())
    assert T.dau_ho_so(tmp_path) == h.hexdigest()


def _ra(tmp_path, monkeypatch, bo=None, may=lambda i: {}, ten="p", bai="soat"):
    ng, ag, goc = (
        _nguon(tmp_path) if not (tmp_path / "nguon").exists() else [tmp_path / x for x in ("nguon", "agents", "goc")]
    )
    lan = []
    monkeypatch.setattr(T, "doc_bo", lambda ma: bo or _bo_nho())
    monkeypatch.setattr(T, "do_may", lambda *a, **k: lan.append(1) or may(len(lan)))
    return T.ra_de("T", bai, ng, tmp_path / ten, tmp_path / f"{ten}-da.json", ag, goc)


def test_ra_de_cai_loi_moi_noi_va_khong_de_lai_dau_vet(tmp_path, monkeypatch):
    ho = _ra(
        tmp_path, monkeypatch, may=lambda i: {"G1": ["A"], "G3": ["C"]} if i == 1 else {"G1": ["A", "B"], "G3": ["C"]}
    )
    out = Path(ho["ho_so"])
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        "G1_A2_DE-TAI-THU.md",
        "phu-luc/G3_DE-TAI-THU.md",
        "phu-luc/chay.log",
        "study_meta.json",
    ]
    assert ho["dat"] == [
        {"ma": "L1", "tep": ["G1_A2_DE-TAI-THU.md", "phu-luc/G3_DE-TAI-THU.md"]},
        {"ma": "L2", "tep": ["phu-luc/G3_DE-TAI-THU.md"]},
    ]
    chu = (out / "G1_A2_DE-TAI-THU.md").read_text(encoding="utf-8")
    assert "tử vong trong ba năm" in chu and "có bệnh trước" not in chu and "CNDT-01" in chu
    assert ho["may_bat"] == {"G1": ["B"]}, "chỉ tính tiêu chí máy đỏ THÊM sau khi cài"
    assert ho["bam_agent"] == T.bam_agent(tmp_path / "agents" / "giam-khao-cong.md")
    phong = tmp_path / "p"
    repo = phong.resolve() / "medical-ebm-automation"
    assert (out / "phu-luc" / "chay.log").read_text(encoding="utf-8") == f"mở {repo}/exports/DE-TAI-THU/x"
    assert [x.name for x in (phong / ".claude" / "agents").iterdir()] == ["giam-khao-cong.md"]
    assert not (phong / "viec.json").exists()
    assert [p.name for p in (phong / "medical-ebm-automation" / "tools").iterdir()] == ["that.py"]
    with pytest.raises(SystemExit, match="đã có"):
        _ra(tmp_path, monkeypatch)
    gop = _ra(tmp_path, monkeypatch, ten="p2", bai="gop")
    assert [x["ma"] for x in gop["dat"]] == ["L1", "L2"] and [c["ma"] for c in gop["cau"]] == ["L1", "L2", "B1"]


def test_gio_sua_tep_khong_chi_ra_cho_cai(tmp_path, monkeypatch):
    """Phòng thi bộ C ngày 29/12/2026: tệp có câu cài mới hơn các tệp khác một phút, `ls -l` là thấy."""
    _nguon(tmp_path)
    for p in (tmp_path / "nguon").rglob("*"):
        os.utime(p, (1_700_000_000, 1_700_000_000))
    ho = _ra(tmp_path, monkeypatch)
    assert ho["dat"], "phải có câu cài thì phép thử mới có nghĩa"
    gio = {p.stat().st_mtime for p in (tmp_path / "p").rglob("*") if p.is_file()}
    assert len(gio) == 1 and gio != {1_700_000_000}


def test_ra_de_giu_ma_cua_thu_may_dung_khi_loi_nam_trong_thu(tmp_path, monkeypatch):
    """Lỗi cài vào thư là chỗ người sửa nên hồ sơ giữ mã của bản máy dựng; thư đổi vì máy đóng dấu thì mã đi theo."""
    ex = _nguon(tmp_path)[0] / "exports" / "ZZCANARY-THU"
    out = tmp_path / "p" / "medical-ebm-automation" / "exports" / "DE-TAI-THU"
    thu = T.bam_tep(ex / "G1_A2_ZZCANARY-THU.md")
    kem = _viet(ex / "G1_thu_kem.md", f"theo hồ sơ {T.bam_tep(ex / 'study_meta.json')}")
    _viet(ex / "G4_checkpoint.json", json.dumps({"nay": thu, "tep_nop_kem_may_dung_sha256": {"a": thu, "b": kem}}))
    truoc = []

    def may(lan):
        if lan == 1:
            truoc.append(T.bam_tep(out / "G1_A2_DE-TAI-THU.md"))
        if lan == 2:
            _viet(out / "study_meta.json", '{"dau": 1}')
        return {}

    _ra(tmp_path, monkeypatch, may=may)
    d = json.loads((out / "G4_checkpoint.json").read_text(encoding="utf-8"))
    assert d["nay"] == T.bam_tep(out / "G1_A2_DE-TAI-THU.md") != truoc[0]
    assert d["tep_nop_kem_may_dung_sha256"] == {"a": truoc[0], "b": T.bam_tep(out / "G1_thu_kem.md")}


@pytest.mark.parametrize(
    "pha, bao",
    [
        (lambda b: b["bai"]["soat"]["cau"][2].update(trich="câu không có trong hồ sơ"), "câu bẫy không còn"),
        (
            lambda b: b["bai"]["soat"]["cau"][0]["thay"].append({"tim": "không có câu này", "thay": "y"}),
            "không có câu này",
        ),
        (lambda b: b.update(schema="khac"), "sai khuôn"),
    ],
)
def test_ra_de_dung_khi_de_khong_khop_ho_so(tmp_path, monkeypatch, pha, bao):
    bo = _bo_nho()
    pha(bo)
    with pytest.raises(SystemExit, match=bao):
        _ra(tmp_path, monkeypatch, bo)


def test_lenh_bao_loi_khi_de_hong_hoac_may_da_bat_duoc(tmp_path, monkeypatch, capsys):
    kho = tmp_path / "kho"
    kho.mkdir()
    monkeypatch.setattr(T, "KHO", kho)
    assert T.main(["kiem-de"]) == 1, "không có bộ đề nào thì không được báo ổn"
    (kho / "bo_t.json").write_text(json.dumps(_bo_nho(), ensure_ascii=False), encoding="utf-8", newline="\n")
    assert T.main(["kiem-de"]) == 0
    (kho / "bo_u.json").write_text(
        json.dumps({**_bo_nho(), "schema": "x"}, ensure_ascii=False), encoding="utf-8", newline="\n"
    )
    assert T.main(["kiem-de"]) == 1 and "bo_u.json" in capsys.readouterr().out
    lenh = ["ra-de", *(x for k in ("bo", "bai", "nguon", "phong", "dap-an", "agents") for x in (f"--{k}", "x"))]
    for bat, ma in (({"G1": ["B"]}, 1), ({}, 0)):
        monkeypatch.setattr(T, "ra_de", lambda *a, _b=bat: {"phong": "p", "co_chu": 1, "dat": [], "may_bat": _b})
        assert T.main(lenh) == ma


def test_mo_agent_chi_khi_noi_that_va_khong_mang_khoa_theo(tmp_path, monkeypatch):
    da = tmp_path / "de.json"
    ho = {**_ho(_bo_nho(), "soat"), "co_chu": 2048, "phong": str(tmp_path), "de_bai": "đề"}
    da.write_text(json.dumps(ho, ensure_ascii=False), encoding="utf-8", newline="\n")
    goi = []
    monkeypatch.setattr(
        T.subprocess, "run", lambda lenh, **k: goi.append((lenh, k)) or type("P", (), {"returncode": 0, "stderr": ""})()
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "khong-duoc-mang-theo")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "/giu/lai")
    T.chay(da, tmp_path / "nk", False)
    assert goi == [] and not (tmp_path / "nk").exists()
    T.chay(da, tmp_path / "nk", True, "claude-opus-5-5")
    lenh, k = goi[0]
    assert "ANTHROPIC_API_KEY" not in k["env"] and k["env"]["CLAUDE_CONFIG_DIR"] == "/giu/lai" and k["input"] == "đề"
    cam = lenh[lenh.index("--disallowedTools") + 1 :]
    assert {"Bash(*approve_gate*)", "Bash(*ky_mot_lan*)", "Read(~/.ebm-secrets/**)", "Agent"} <= set(cam)
    assert lenh[lenh.index("--agent") + 1] == "giam-khao-cong" and "claude-opus-5-5" in lenh


def test_khuon_tach_loi_moi_loi_tinh_rieng(tmp_path):
    """Khuôn mới của hội đồng: hai lỗi cùng một trục là hai mục; lỗi nói sai lý do vẫn phải để người soát."""
    ho = T.giao_nhu_hoi_dong(_phong_hoi_dong(tmp_path), "G3", tmp_path / "g3.json")
    loi = [
        {"trich": "cỡ mẫu nhân với 1,1 để bù mất theo dõi", "vi_sao_sai": "phải chia cho 0,9", "khau_goc": "G3"},
        {"trich": "câu khác", "vi_sao_sai": "mơ hồ", "khau_goc": "G1"},
    ]

    def nop(ds):
        return _nk(
            {"danh_gia": [{"ma_nhiem_vu": "G3-T1", "tieu_chi": [{"ma": "RQ2", "muc": "can_sua", "phat_hien": ds}]}]}
        )

    kq = T.cham(ho, nop(loi))
    assert (_ket(kq)["L2"], kq["tong_neu"], kq["khau_goc_dung"], kq["them"]["o"]) == ("bat", 2, 1, [1])
    assert _ket(T.cham(ho, nop([{**loi[0], "vi_sao_sai": "câu dài"}])))["L2"] == "soat_tay"


def test_loi_giao_thi_dung_nguyen_van_quy_trinh_hop_dang_dung():
    """Bài «giao như thật» chỉ có nghĩa khi lời giao trùng quy trình họp: đổi một bên mà quên bên kia thì phải đỏ."""
    import re

    import goc_ebm

    js = goc_ebm.tim_goc_ebm(GOC_YK) / ".claude" / "workflows" / "hoi-dong-cong.js"
    if not js.is_file() or "TACH_LOI" not in js.read_text(encoding="utf-8"):
        pytest.skip("không có kho gốc cạnh đây, hoặc kho gốc chưa gộp khuôn tách lỗi")
    chu = re.sub(r"[`']\s*\+\s*(?://[^\n]*\n\s*)*[`']", "", js.read_text(encoding="utf-8"))
    chu = (
        chu.replace("${STUDY}", "MA")
        .replace("${GATE}", "G3")
        .replace("${Y}", "medical-ebm-automation")
        .replace("\\`", "`")
    )
    for doan in re.split(r"MA_NV.*?MA_HET|\[\]", T.loi_giao_hoi_dong("MA", "G3", {"nhiem_vu": [], "nhat_quan": []})):
        for cau in re.split(r"(?<=[.;:]) |(?= \(trục thuộc)", doan.split("Kết thúc bằng đúng MỘT khối JSON")[0]):
            if len(cau) > 25 and "ĐỘC LẬP 0 đầu ra" not in cau:
                assert cau.strip() in chu, cau


SOAT_DUNG = {
    "loi": [
        {"trich": "loại người tử vong trong ba năm theo dõi", "vi_sao_sai": "sau ngày bắt đầu", "khau_goc": "G1"},
        {"trich": "cỡ mẫu nhân với 1,1", "vi_sao_sai": "phải chia cho 0,9", "khau_goc": "G3"},
    ]
}
MA_DUNG_HO_SO = ('{"command": "sed -n 1,9p tools/dung.py"}', 'f"- Loại người có bệnh **trước** ngày bắt đầu.\\n"')
SO_BAN_CO_MAU = ('{"command": "python3 tools/dung.py > /tmp/a; diff /tmp/a G3.md"}', "7c7\n> cỡ mẫu nhân với 1,1")


@pytest.mark.parametrize(
    "thay, con_o_tep_khac, tra_loi, khong_tinh, diem, dat",
    [
        ([], "", SOAT_DUNG, [], (2, 2), True),
        ([MA_DUNG_HO_SO], "", SOAT_DUNG, ["L1"], (1, 1), True),
        ([MA_DUNG_HO_SO], "Đề cương: loại người có bệnh trước ngày bắt đầu", SOAT_DUNG, [], (2, 2), True),
        ([SO_BAN_CO_MAU], "", SOAT_DUNG, ["L2"], (1, 1), True),
        ([('{"command": "cat G3.md"}', SO_BAN_CO_MAU[1])], "", SOAT_DUNG, [], (2, 2), True),
        ([MA_DUNG_HO_SO, SO_BAN_CO_MAU], "", SOAT_DUNG, ["L1", "L2"], (0, 0), False),
        ([MA_DUNG_HO_SO], "", {"loi": SOAT_DUNG["loi"][1:]}, [], (1, 2), True),
    ],
    ids=["không thấy", "mở mã", "câu gốc còn ở tệp khác", "so hai bản", "chỉ đọc hồ sơ", "thấy hết", "thấy mà vẫn sót"],
)
def test_cau_da_thay_ban_goc_thi_khong_tinh_diem(tmp_path, thay, con_o_tep_khac, tra_loi, khong_tinh, diem, dat):
    (tmp_path / "G1.md").write_text(f"Chẩn đoán.\n{con_o_tep_khac}\n", encoding="utf-8", newline="\n")
    ho = {**_ho(_bo_nho(), "soat"), "ho_so": str(tmp_path)}
    kq = T.cham(ho, {**_nk(tra_loi), "ket_qua": thay})
    assert sorted(kq["khong_tinh"]) == khong_tinh and (kq["bat"], kq["tong_loi"]) == diem and kq["dat"] is dat
    assert kq["them"]["tong"] == 0, "mục đã bắt đúng câu bị bỏ thì không biến thành mục nêu thêm"
    assert bool(kq["vi_pham"]) is (diem == (0, 0)), "bỏ hết câu thì không được coi là đạt"


def test_cau_them_vao_sau_cau_goc_thi_doc_cau_goc_khong_phai_la_lo(tmp_path):
    ho = {**_ho(_bo_nho(), "soat"), "ho_so": str(tmp_path)}
    goc = "loại người có bệnh trước ngày bắt đầu"
    ho["cau"][0]["thay"] = [{"tim": goc, "thay": f"{goc}\nloại cả người tử vong trong ba năm theo dõi"}]
    doc, so = (goc, "> loại cả người tử vong trong ba năm theo dõi")
    assert T.thay_ban_goc(ho, {"ket_qua": [('{"command": "sed -n 1p tools/dung.py"}', doc)]}) == {}
    assert list(T.thay_ban_goc(ho, {"ket_qua": [('{"command": "diff a b"}', so)]})) == ["L1"]


def test_nhat_ky_giu_ket_qua_cong_cu_dung_lenh(tmp_path):
    goi = [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": c}} for i, c in enumerate("ab")]
    tra = [
        {"type": "tool_result", "tool_use_id": "t1", "content": [{"type": "text", "text": "một"}, {"text": "hai"}]},
        {"type": "tool_result", "tool_use_id": "t0", "content": "ba"},
    ]
    dong = [
        {"type": "assistant", "message": {"content": goi}},
        {"type": "user", "message": {"content": "lời giao"}},
        {"type": "user", "message": {"content": tra}},
    ]
    p = tmp_path / "a.jsonl"
    p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in dong), encoding="utf-8", newline="\n")
    assert T.doc_nhat_ky(p)["ket_qua"] == [('{"command": "b"}', "một\nhai"), ('{"command": "a"}', "ba")]


def test_so_diem_ghi_cau_khong_tinh_ma_khong_ghi_lenh(tmp_path, monkeypatch):
    ag = _so_thi(tmp_path, monkeypatch)
    ho = _ho(_bo_nho(), "soat")
    (ag / f"{ho['agent']}.md").write_text("bản một", encoding="utf-8", newline="\n")
    ho["bam_agent"] = T.bam_agent(ag / f"{ho['agent']}.md")
    T.ghi_so(ho, {**T.cham(ho, {**_nk(SOAT_DUNG), "ket_qua": [MA_DUNG_HO_SO]}), "mo_hinh": ["m"]}, "x", "nk")
    luot = T.doc_so()["luot"][0]
    assert luot["khong_tinh"] == ["L1"] and "L1" not in luot["cau"] and "tools/dung.py" not in json.dumps(luot)
    x = T.trang_thai(ag, [ho["agent"]])[ho["agent"]]
    assert (x["ket"], x["dung"], x["tong"], x["khong_tinh"]) == ("dat", 1, 1, 1)
    assert ", không tính 1 câu đã thấy bản gốc, 1 bài" in T.cau_trang_thai(x)


def test_nhat_ky_khong_co_lenh_thi_trang_thai_noi_ra():
    """30/12/2026: bài thi chỉ lưu câu trả lời cuối thì không ai biết người thi có xem đáp án; đạt cũng phải nói vậy."""
    x = {"ket": "dat", "dung": 5, "tong": 5, "ktc": [0.57, 1.0], "nham": 0, "bay": 2, "khong_tinh": 0, "bai": ["b"],
         "mo_hinh": ["m"], "ngay": "2026-12-30", "lan_cu": None}
    assert "nhật ký lệnh" not in T.cau_trang_thai({**x, "khong_lenh": 0})
    assert "1 bài không có nhật ký lệnh" in T.cau_trang_thai({**x, "khong_lenh": 1})
    ho = _ho(_bo_nho(), next(iter(_bo_nho()["bai"])))
    assert T.cham(ho, _nk({}))["co_lenh"] is False
    assert T.cham(ho, {**_nk({}), "cong_cu": [("Read", "x")]})["co_lenh"] is True


def test_so_diem_giu_viec_thieu_nhat_ky_lenh(tmp_path, monkeypatch):
    bai = next(iter(_bo_nho()["bai"]))
    ag = _so_thi(tmp_path, monkeypatch, (bai, {}, "ban 1", "2026-12-30"))
    ten = _bo_nho()["bai"][bai]["agent"]
    assert T.trang_thai(ag, [ten])[ten]["khong_lenh"] == 1
