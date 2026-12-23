# Đề tài mẫu giả lập cho phép thử

Hai thư mục này thay hồ sơ đề tài thật trong phép thử hành vi của công cụ (hồ sơ thật ở kho riêng tư từ 23/12/2026, xem
`tools/ho_so_rieng.py`). Không có số liệu, tên người hay đơn vị thật. Phép thử chỉ đọc; cần sửa thì chép bằng
`tests/de_tai_mau.py::chep_mau()`.

| Thư mục | Là gì | Dùng cho |
|---|---|---|
| `ZZCANARY-CAT-NGANG-MO-TA/` | Hồ sơ G0, G1, G3, G4 do bộ giả lập trọn vòng sinh (kịch bản `cat_ngang_mo_ta`), G0 và G1 chấm ĐẠT | bộ sinh và bộ chấm G0, G1; xác nhận lại cổng; báo cáo cổng |
| `ZZCANARY-BANG-HOI/` | Bốn tệp viết tay: kế hoạch phân tích có mệnh đề giá trị cấu trúc, từ điển REDCap 29 câu A–E, một biến phái sinh | phân tích nhân tố qua R |

## Sinh lại `ZZCANARY-CAT-NGANG-MO-TA/` (khoảng 4 phút)

Chỉ cần khi bộ sinh hoặc bộ chấm G0/G1 đổi khuôn làm mẫu không còn đạt. Chạy ở gốc repo:

```python
import os, sys, tempfile
from pathlib import Path
os.environ["GIA_LAP_NEN_G0_DIR"] = str(Path("tests/fixtures/gia_lap_nen_g0").resolve())
sys.path.insert(0, "tools")
import gia_lap_tron_vong as TV
repo = TV.dung_ban_sao_tron_vong(Path.cwd(), Path(tempfile.mkdtemp()) / "r")
TV.TronVong("cat_ngang_mo_ta", repo).phan_a_chay()
```

Chép `exports/ZZCANARY-CAT-NGANG-MO-TA/` của bản sao về đây, bỏ `.docx`, `.bak*`, `qms/`, và đổi đường dẫn tuyệt đối trong
`G1_checkpoint.json` về `exports/…`.
