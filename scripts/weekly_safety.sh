#!/bin/bash
# Cập nhật AN TOÀN THUỐC hằng TUẦN – gọi bởi launchd (com.medicalebm.weeklysafety), Thứ 7 19:00.
# Nhẹ & nhanh: quét mục MỚI (incremental) → báo cáo an toàn thuốc/kháng sinh → cầu nối tín hiệu
# sang sổ cái EBM_MASTER + sinh lại WebApp. Bổ trợ cho job THÁNG (comprehensive).

PROJ="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$PROJ/data/archive/launchd_weekly.log"
# SỬA 16/09/2026 (audit đồng bộ toàn diện): venv Windows dùng layout Scripts/python.exe,
# không phải bin/python — thiếu nhánh này khiến script LẶNG LẼ rơi về python HỆ THỐNG (thiếu
# numpy/thư viện NCBI...) mỗi khi chạy qua Git Bash trên Windows, dù venv đã cài đủ. Phát hiện
# trực tiếp: chạy thật lần đầu trên Windows lộ "ModuleNotFoundError: No module named 'numpy'"
# ở bước (5b) và "tầng NCBI vắng mặt (thiếu thư viện — python3 hệ thống?)" ở bước (3) — cả hai
# biến mất sau khi trỏ đúng venv.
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
# Chỉ báo cáo (29/09/2026): quét thật nhưng DB/watermark ở thư mục tạm, không cảnh báo, không nối
# Hub, không ghi sổ lượt — dùng cho lượt chạy thêm ngoài Mac (Routine Cloud). Đối số 2 = thư mục ra.
if [ "${1:-}" = "--chi-bao-cao" ]; then
  exec "$PY" tools/bao_cao_giam_sat_chi_doc.py --out "${2:?thiếu thư mục ra}" "${@:3}"
fi

# Khoá một lượt (29/09/2026): lượt thứ hai trên CÙNG máy ghi «BỎ QUA» rồi thoát 75, không gọi nguồn nào — hai lượt
# chồng nhau hôm 29/09 gây 429 hàng loạt. Xem scripts/_khoa_mot_luot.sh.
. "$PROJ/scripts/_khoa_mot_luot.sh"; khoa_mot_luot weekly_safety
# Ghi nhật ký từng bước qua tệp tạm ngoài OneDrive (12/12/2026, CAPA-20261212-01) — xem scripts/_ghi_nhat_ky_buoc.sh:
# OneDrive trả ETIMEDOUT khi ghi thẳng ⇒ Python thoát 120 dù bước đã chạy xong.
. "$PROJ/scripts/_ghi_nhat_ky_buoc.sh"

echo "" >> "$LOG"
echo "===== $(date '+%Y-%m-%d %H:%M:%S') : BẮT ĐẦU an toàn thuốc hằng tuần =====" >> "$LOG"

# SỬA 2026-07-22 (vòng lặp kiểm tra-hoàn thiện vòng 10, phát hiện HIGH): trước đây không có
# `set -e`/không kiểm $? sau từng bước — dòng "KẾT THÚC (mã thoát $?)" cuối cùng chỉ phản ánh
# LỆNH NGAY TRƯỚC ĐÓ (bước 4), không phải cả pipeline. Nếu bước (1)/(2)/(3) thất bại giữa
# chừng, script vẫn chạy tiếp trên dữ liệu có thể cũ/hỏng và log vẫn ghi "mã thoát 0" — false
# green cho routine chạy qua launchd mà không ai theo dõi trực tiếp. Cố ý KHÔNG dùng `set -e`
# (sẽ dừng hẳn ở bước lỗi đầu tiên, bỏ qua các bước sau dù chúng độc lập và vẫn nên chạy với
# dữ liệu hiện có) — thay vào đó ghi lại + báo cáo TRUNG THỰC mã thoát của TỪNG bước.
rc_all=0

# (1) Quét mục MỚI (incremental — chỉ bài mới, gồm tín hiệu an toàn thuốc openFDA)
ghi_buoc "$PY" run.py live-update
rc1=$?; [ "$rc1" -ne 0 ] && { echo "  ⚠ Bước (1) live-update thất bại (mã thoát $rc1)" >> "$LOG"; rc_all=1; }
# (2) Báo cáo an toàn thuốc + kháng sinh tuần
ghi_buoc "$PY" run.py safety
rc2=$?; [ "$rc2" -ne 0 ] && { echo "  ⚠ Bước (2) safety thất bại (mã thoát $rc2)" >> "$LOG"; rc_all=1; }
# (3) Chỉ nối Hub khi lượt quét live PASS. PARTIAL/FAIL phải dừng ở hàng kỹ thuật,
# không được đưa dữ liệu có độ phủ nguồn chưa đủ vào sổ cái như một lượt cập nhật hoàn chỉnh.
if [ "$rc1" -eq 0 ]; then
  ghi_buoc "$PY" scripts/bridge_to_ebm_master.py --today "$TODAY" --regen
  rc3=$?
else
  rc3=20
  echo "  ⚠ Bước (3) bridge_to_ebm_master BỊ CHẶN do live-update không PASS" >> "$LOG"
fi
[ "$rc3" -ne 0 ] && { echo "  ⚠ Bước (3) bridge_to_ebm_master không hoàn tất (mã thoát $rc3)" >> "$LOG"; rc_all=1; }
# (4) Dựng lại hub "Antifacts" (EBM theo chuyên khoa: cập nhật + thang điểm) — stdlib, nhẹ
ghi_buoc "$PY" "$PROJ/../tools/build_antifacts.py"
rc4=$?; [ "$rc4" -ne 0 ] && { echo "  ⚠ Bước (4) build_antifacts thất bại (mã thoát $rc4)" >> "$LOG"; rc_all=1; }

# (5)(6) PHỤ TRỢ — nâng cấp A+D 15/08/2026 (bác sĩ duyệt), CỐ Ý không tính vào
# rc_all/--critical: kho toàn văn OA tươi dần và cầu NC⇄LS canh nền đề tài là
# việc TÍCH LŨY — một tuần lỡ vì mạng PMC không được phép làm lượt giám sát
# an toàn thuốc mang nhãn FAIL (nhiễu đỏ dạy người ta bỏ màu đỏ).
# (5) làm tươi kho toàn văn OA dùng chung (chặn trần 150 PMID/lượt cho nhẹ)
ghi_buoc "$PY" "$PROJ/../tools/gom_toan_van_dashboard.py" --gioi-han 150 \
  || echo "  (5) gom_toan_van phụ trợ không hoàn tất — sẽ tự bù lượt sau" >> "$LOG"
# (5b) chỉ mục RAG ngữ nghĩa phải TƯƠI theo kho — gom thêm bài mà không dựng lại
# thì lớp hỏi-đáp âm thầm mù phần mới (đúng họ BH41: có công cụ mà dây không nối)
ghi_buoc "$PY" "$PROJ/../tools/rag_toan_van.py" --dung-index \
  || echo "  (5b) dựng chỉ mục RAG không hoàn tất — sẽ tự bù lượt sau" >> "$LOG"
# (6) cầu nghiên cứu ⇄ lâm sàng: nền đề tài thật vào sổ canh + cảnh báo rút bài
ghi_buoc "$PY" "$PROJ/../tools/cau_noi_nghien_cuu_lam_sang.py" \
  || echo "  (6) cau_noi phụ trợ không hoàn tất — sẽ tự bù lượt sau" >> "$LOG"

ghi_buoc "$PY" tools/record_evidence_surveillance_run.py \
  --cadence weekly --started-at "$STARTED_AT" --log "$LOG" \
  --critical "live_update=$rc1" --critical "safety_reports=$rc2" \
  --critical "hub_bridge=$rc3" --critical "antifacts=$rc4"
rc5=$?; [ "$rc5" -ne 0 ] && rc_all=1

echo "===== $(date '+%Y-%m-%d %H:%M:%S') : KẾT THÚC — bước (1)=$rc1 (2)=$rc2 (3)=$rc3 (4)=$rc4, tổng thể=$([ "$rc_all" -eq 0 ] && echo "PASS" || echo "CÓ BƯỚC LỖI") =====" >> "$LOG"
exit "$rc_all"
