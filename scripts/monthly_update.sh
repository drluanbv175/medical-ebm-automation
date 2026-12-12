#!/bin/bash
# Cập nhật EBM HẰNG THÁNG – gọi bởi launchd (com.medicalebm.monthlyupdate), ngày 1 mỗi tháng.
# Luồng: (1) ENGINE quét nguồn thật + lưu DB → (2) CẦU NỐI chắt tín hiệu sang sổ cái EBM_MASTER
# + sinh lại WebApp để bác sĩ duyệt → (3) gói TikTok (tùy chọn).

PROJ="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$PROJ/data/archive/launchd_monthly.log"
# SỬA 16/09/2026: xem chú thích cùng nội dung trong scripts/weekly_safety.sh —
# thiếu nhánh Windows (Scripts/python.exe) khiến script rơi về python hệ thống, thiếu thư viện.
PY="$HOME/.ebm-venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="$HOME/.ebm-venv/Scripts/python.exe"
fi
if [ ! -x "$PY" ]; then
  PY="$(command -v python3 || command -v python)"
fi
TODAY="$(date '+%Y-%m-%d')"
STARTED_AT="$(date '+%Y-%m-%dT%H:%M:%S%z')"

cd "$PROJ" || exit 1


# Canary không ghi DB/Hub, không gửi email: dùng để kiểm nguồn live + cấu hình triển khai.
if [ "${1:-}" = "--canary" ]; then
  exec "$PY" tools/verify_evidence_surveillance_deployment.py --runtime-canary --online
fi
# Chỉ báo cáo (29/09/2026, như weekly_safety.sh): quét thật, DB/watermark ở thư mục tạm, không cảnh báo, không
# nối Hub, không TikTok, không ghi sổ lượt. Cửa sổ mặc định 35 ngày cho lượt tháng; đối số 2 = thư mục ra.
if [ "${1:-}" = "--chi-bao-cao" ]; then
  exec "$PY" tools/bao_cao_giam_sat_chi_doc.py --out "${2:?thiếu thư mục ra}" --ngay 35 "${@:3}"
fi

# Khoá một lượt (29/09/2026) — xem scripts/_khoa_mot_luot.sh: lượt thứ hai trên cùng máy «BỎ QUA», thoát 75.
. "$PROJ/scripts/_khoa_mot_luot.sh"; khoa_mot_luot monthly_update
# Ghi nhật ký từng bước qua tệp tạm ngoài OneDrive (12/12/2026, CAPA-20261212-01) — xem scripts/_ghi_nhat_ky_buoc.sh:
# OneDrive trả ETIMEDOUT khi ghi thẳng ⇒ Python thoát 120 dù bước đã chạy xong.
. "$PROJ/scripts/_ghi_nhat_ky_buoc.sh"

echo "" >> "$LOG"
echo "===== $(date '+%Y-%m-%d %H:%M:%S') : BẮT ĐẦU cập nhật hằng tháng =====" >> "$LOG"

# SỬA 2026-07-22 (vòng lặp kiểm tra-hoàn thiện vòng 10, phát hiện HIGH — cùng lỗi với
# weekly_safety.sh): trước đây không kiểm $? sau từng bước, dòng "KẾT THÚC" chỉ phản ánh
# lệnh cuối (bước 4), tạo false green nếu (1)/(2)/(3) thất bại giữa chừng. Ghi lại + báo cáo
# TRUNG THỰC mã thoát từng bước; cố ý KHÔNG dùng `set -e` (các bước độc lập, vẫn nên chạy
# tiếp với dữ liệu hiện có thay vì dừng hẳn ở lỗi đầu tiên).
rc_all=0

# (1) Engine quét + lưu DB
ghi_buoc "$PY" run.py live-update
rc1=$?; [ "$rc1" -ne 0 ] && { echo "  ⚠ Bước (1) live-update thất bại (mã thoát $rc1)" >> "$LOG"; rc_all=1; }

# (2) Chỉ nối Hub khi lượt quét live PASS; PARTIAL/FAIL không được phát hành tiếp.
if [ "$rc1" -eq 0 ]; then
  ghi_buoc "$PY" scripts/bridge_to_ebm_master.py --today "$TODAY" --regen
  rc2=$?
else
  rc2=20
  echo "  ⚠ Bước (2) bridge_to_ebm_master BỊ CHẶN do live-update không PASS" >> "$LOG"
fi
[ "$rc2" -ne 0 ] && { echo "  ⚠ Bước (2) bridge_to_ebm_master không hoàn tất (mã thoát $rc2)" >> "$LOG"; rc_all=1; }

# (3) Gói TikTok (chỉ khi .env bật ENABLE_TIKTOK_AUTO)
if [ "$rc1" -eq 0 ]; then
  ghi_buoc "$PY" run.py tiktok-auto
  rc3=$?
else
  rc3=20
  echo "  ⚠ Bước (3) tiktok-auto BỊ CHẶN do live-update không PASS" >> "$LOG"
fi
[ "$rc3" -ne 0 ] && [ "$rc3" -ne 20 ] && { echo "  ⚠ Bước (3) tiktok-auto thất bại (mã thoát $rc3)" >> "$LOG"; }
# (4) Dựng lại hub "Antifacts" (EBM theo chuyên khoa: cập nhật + thang điểm) — stdlib, nhẹ
ghi_buoc "$PY" "$PROJ/../tools/build_antifacts.py"
rc4=$?; [ "$rc4" -ne 0 ] && { echo "  ⚠ Bước (4) build_antifacts thất bại (mã thoát $rc4)" >> "$LOG"; rc_all=1; }

ghi_buoc "$PY" tools/record_evidence_surveillance_run.py \
  --cadence monthly --started-at "$STARTED_AT" --log "$LOG" \
  --critical "live_update=$rc1" --critical "hub_bridge=$rc2" \
  --critical "antifacts=$rc4" --optional "tiktok_auto=$rc3"
rc5=$?; [ "$rc5" -ne 0 ] && rc_all=1

echo "===== $(date '+%Y-%m-%d %H:%M:%S') : KẾT THÚC — bước (1)=$rc1 (2)=$rc2 (3)=$rc3 (4)=$rc4, tổng thể=$([ "$rc_all" -eq 0 ] && echo "PASS" || echo "CÓ BƯỚC LỖI") =====" >> "$LOG"
exit "$rc_all"
