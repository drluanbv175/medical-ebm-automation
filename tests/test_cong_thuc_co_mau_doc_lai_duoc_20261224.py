"""24/12/2026 — công thức cỡ mẫu in ra phải tự tính lại được con số đi kèm.

Đọc bài sống còn như phản biện thì thấy «d = (zα/2+zβ)²/ln(HR)² = 387 biến cố»: thay số vào chỉ được 97. Bộ tính nhân 4
(hai nhóm bằng nhau) mà câu chữ bỏ hệ số đó, và không nói giả định hai nhóm bằng nhau — điều thuần tập hiếm khi có. Cùng
chỗ đó, câu kết luận ghép tổng SAU dự phòng với số mỗi nhóm TRƯỚC dự phòng («4300 người, chia đều 1935 mỗi nhóm»)."""
import contextlib
import io
import math
import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC / "tests"))

import cong_song as CS  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: E402


def _z2(alpha=0.05, luc=0.80):
    return (G3.z(alpha / 2) + G3.z(1 - luc)) ** 2


@pytest.mark.parametrize("ma,hr,luc", [("cohort", 1.33, 0.80), ("rct", 0.70, 0.90), ("cohort", 0.5, 0.80)])
def test_thay_so_vao_cong_thuc_in_ra_thi_duoc_dung_so_bien_co(ma, hr, luc):
    """Đọc hệ số ở câu in ra, tự tính, phải bằng số biến cố và N ghi cùng câu — cho cả thuần tập lẫn thử nghiệm."""
    kq = G3.tinh_n_loi(ma, "HR", hr, 0.05, luc, p_event=0.10)
    m = re.search(r"d = (\d*)\(zα/2\+zβ\)²/ln\(HR\)² = (\d+) biến cố → N=(\d+)", kq["formula"])
    assert m, kq["formula"]
    d = math.ceil(int(m[1] or 1) * _z2(luc=luc) / math.log(hr) ** 2)
    assert int(m[2]) == d and int(m[3]) == kq["n_total"]
    assert "hai nhóm bằng nhau" in kq["formula"]


def test_g7_van_doc_duoc_so_bien_co_ke_hoach():
    kq = G3.tinh_n_loi("cohort", "HR", 1.33, 0.05, 0.80, p_event=0.10)
    van = G7._bien_co_so_ke_hoach_g7(kq["formula"], {"survival": {"n_events": 300}})
    assert "387" in van and "300" in van


def test_bang_nhom_lech_khop_cong_thuc_va_dong_bang_nhau_bang_n_chinh():
    """Dòng ψ = 50% bằng N chính; dòng khác theo 1/[ψ(1−ψ)] — đối chiếu với bộ tính nguy cơ cạnh tranh (Latouche) khi
    mọi biến cố đều là biến cố quan tâm: cùng một công thức, hai đường tính khác nhau."""
    import co_mau_bien_the as CMB
    kq = G3.tinh_n_loi("cohort", "HR", 1.33, 0.05, 0.80, p_event=0.10)
    dong = [x for x in G3.dong_nhom_lech(1.33, 0.05, 0.80, 0.10) if re.match(r"\| \d+% ", x)]
    o = {int(re.match(r"\| (\d+)%", x)[1]): [c.strip() for c in x.strip("|").split("|")] for x in dong}
    assert int(o[50][2]) == kq["n_total"] and o[50][3] == "× 1,00"
    for psi in (40, 30, 20, 10):
        khac = CMB.co_mau_canh_tranh(1.33, 0.10, psi / 100, 0.05, 0.80)
        assert abs(int(o[psi][2]) - khac["n"]) <= 0.005 * khac["n"], (psi, o[psi], khac["n"])
    assert int(o[10][1]) > int(o[20][1]) > int(o[30][1]) > int(o[40][1]) > int(o[50][1])


def test_bang_nhom_lech_ap_cung_he_so_cum():
    thuong = G3.dong_nhom_lech(1.33, 0.05, 0.80, 0.10)[6]
    cum = G3.dong_nhom_lech(1.33, 0.05, 0.80, 0.10, icc=0.02, cluster_size=30)[6]
    n_thuong, n_cum = (int(x.split("|")[3]) for x in (thuong, cum))
    assert n_cum == G3.ap_fpc_cum(n_thuong, "cohort", None, 0.02, 30)[0] > n_thuong


@pytest.mark.parametrize("ty_le", [0, 1, -0.2, 1.5])
def test_ty_le_nhom_ngoai_mien_thi_bao_loi(ty_le):
    with pytest.raises(G3.InvalidEffectSizeError):
        G3.he_so_nhom_lech(ty_le)


DEU = {"kieu": "deu", "so_nhom": 2}


@pytest.mark.parametrize("ma,chia,truoc,bo,can", [
    ("rct", DEU, 200, 0.2, " (chia đều 125 mỗi nhóm, đã gồm 20% dự phòng mất theo dõi)"),
    ("cohort", DEU, 3870, 0.1,
     " (tính theo hai nhóm bằng nhau, 2150 mỗi nhóm, đã gồm 10% dự phòng mất theo dõi)"),
    # 250 người / 0,8 = 312,5 ⇒ 313 người thì 63 ca × 5 = 315: lên hẳn bội số của bộ ghép
    ("case_control", {"kieu": "bo_ghep", "so_chung": 4}, 250, 0.2,
     " (63 ca, mỗi ca 4 chứng, đã gồm 20% dự phòng mất theo dõi)"),
    ("rct", DEU, 100, 0, " (chia đều 50 mỗi nhóm)"),
    ("rct", {"kieu": "deu", "so_nhom": 4}, 608, 0.1,
     " (chia đều 169 mỗi nhóm, bốn nhóm, đã gồm 10% dự phòng mất theo dõi)"),
    ("rct", {"kieu": "trinh_tu", "so_nhom": 2}, 66, 0.1,
     " (chia đều 37 mỗi trình tự, đã gồm 10% dự phòng mất theo dõi)"),
    ("cohort", {"kieu": "khong_chia"}, 40, 0.2, " (đã gồm 20% dự phòng mất theo dõi)"),
    # 24/12/2026: bộ tính lấy 30% phơi nhiễm mà câu cũ vẫn ghi «hai nhóm bằng nhau»
    ("cohort", {"kieu": "lech", "ty_le": 0.3}, 5653, 0.1,
     " (tính với 30% thuộc nhóm phơi nhiễm, khoảng 1885 người, đã gồm 10% dự phòng mất theo dõi)"),
])
def test_so_moi_nhom_cung_moc_voi_tong(ma, chia, truoc, bo, can):
    """Số mỗi nhóm lấy ở N SAU dự phòng, và N đó chia hết cho số nhóm (hay số người của một bộ ghép)."""
    import co_mau_bien_the as CMB
    sau = CMB.n_sau_du_phong(truoc, bo, CMB.boi_so(chia))
    so = CMB.so_tung_nhom(chia, sau)
    assert (sum(so) if so else sau) == sau and sau % CMB.boi_so(chia) == 0
    assert G3._chia_nhom_sau_du_phong(ma, chia, sau, bo) == can


def _chay_g3(tmp_path, monkeypatch, ma, *them):
    """Chạy G3 thật trong thư mục tạm (đề tài tổng hợp) rồi trả hồ sơ cỡ mẫu A4."""
    st = f"THU-{ma}"
    monkeypatch.setattr(G3, "BASE", tmp_path)
    d = tmp_path / "exports" / st
    dung_g0_g1_da_chot(d, st, thiet_ke=ma, mau_hieu_qua=[], chot_g1=True)
    CS.xoa_dem()
    monkeypatch.setattr(sys, "argv", ["run_g3_auto.py", "--study", st, *them])
    with contextlib.redirect_stdout(io.StringIO()):
        G3.main()
    return (d / f"G3_A4_SAMPLE_SIZE_{st}.md").read_text(encoding="utf-8")


def test_ho_so_co_mau_thuan_tap_co_bang_nhom_lech_con_thu_nghiem_thi_khong(tmp_path, monkeypatch):
    van = _chay_g3(tmp_path, monkeypatch, "cohort", "--effect-size", "1.33", "--effect-type", "HR", "--p-event", "0.10",
                   "--dropout", "0.10")
    assert "**Khi hai nhóm không bằng nhau.**" in van and "| 30% | 460 |" in van
    assert "cần tuyển **4300 người tham gia** (tính theo hai nhóm bằng nhau, 2150 mỗi nhóm" in van
    rct = _chay_g3(tmp_path, monkeypatch, "rct", "--effect-size", "0.70", "--effect-type", "HR", "--p-event", "0.30")
    assert "Khi hai nhóm không bằng nhau" not in rct and "(chia đều " in rct


GAP = "thiếu thuần tập trên người cao tuổi ngoại trú Việt Nam"


@pytest.mark.parametrize("boi_canh,khoang_trong,con", [
    ("Các phân tích gộp báo nguy cơ tăng vừa phải; chưa có thuần tập trên người cao tuổi ngoại trú Việt Nam.", GAP,
     "Các phân tích gộp báo nguy cơ tăng vừa phải"),
    # vế thêm thông tin (chuỗi thời gian ngắt quãng) thì giữ
    ("Chương trình ở nước khác đạt 80%; chưa có đánh giá chuỗi thời gian ngắt quãng tại Việt Nam",
     "thiếu đánh giá có kiểm soát xu hướng nền tại Việt Nam",
     "Chương trình ở nước khác đạt 80%; chưa có đánh giá chuỗi thời gian ngắt quãng tại Việt Nam"),
    # vế lặp chữ nhưng không phải lời nêu khoảng trống thì không đụng
    ("Đã có thuần tập trên người cao tuổi ngoại trú Việt Nam", GAP,
     "Đã có thuần tập trên người cao tuổi ngoại trú Việt Nam"),
    ("Chưa có thuần tập trên người cao tuổi ngoại trú Việt Nam.", GAP, ""),
])
def test_khong_noi_khoang_trong_hai_lan(boi_canh, khoang_trong, con):
    assert G7._bo_ve_khoang_trong_lap(boi_canh, khoang_trong) == con


def test_diem_hieu_chinh_o_mep_khung_khong_bi_cat(tmp_path, monkeypatch):
    """Ngưỡng đầu và cuối của SAP nằm đúng mép trục: điểm vẽ phải tắt cắt khung, nếu không chỉ còn nửa vòng tròn."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("matplotlib")
    import bieu_do_chan_doan as CD
    import bieu_do_chung as BC
    giu = {}
    monkeypatch.setattr(BC, "luu", lambda fig, dich, so_lieu=None: giu.update(fig=fig))
    rng = np.random.default_rng(5)
    x = rng.normal(size=400)
    p = 1 / (1 + np.exp(1.2 - x))
    y = (rng.random(400) < p).astype(int)
    ng = [0.05, 0.10, 0.20]
    CD.ve_dca(y, {"Mô hình": p}, ng, tmp_path / "dca.png", "vi", diem=(ng, CD.loi_ich_rong(y, p, ng)))
    diem = [ln for ln in giu["fig"].axes[0].lines if ln.get_marker() == "o"]
    assert len(diem) == 1 and diem[0].get_clip_on() is False
    assert list(diem[0].get_xdata()) == ng
