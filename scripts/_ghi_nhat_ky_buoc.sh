#!/bin/bash
# CHẠY MỘT BƯỚC, GHI NHẬT KÝ QUA TỆP TẠM NGOÀI ONEDRIVE — thêm 12/12/2026 (CAPA-20261212-01).
#
# Vì sao: sáng 12/12 mọi lượt tuần sau 06:58 kết thúc «bước (1)=120 (2)=120» dù pipeline đã chạy xong và đã gửi email
# (app.log «Pipeline hoàn tất … live»). Mã 120 là mã CPython trả khi KHÔNG flush được stdout/stderr lúc thoát. Đầu ra
# của bước được chuyển hướng thẳng `>> "$LOG"` vào tệp nằm trong OneDrive (CloudStorage/FileProvider); OneDrive trả
# `[Errno 60] Operation timed out` khi ghi/flush (launchd_weekly.log có 67 dòng lỗi này) ⇒ đầu ra mất sạch và mã thoát
# của bước thành 120 ⇒ trạng thái tuần LỖI ⇒ lưới tự khởi động phóng lại ⇒ email trùng.
#
# Cách làm: bước ghi vào tệp tạm ở `${TMPDIR:-/tmp}` (đĩa máy, ngoài OneDrive), xong mới nối vào $LOG (thử lại vài lần).
# Mã trả về LUÔN là mã của chính bước. Không nối được thì giữ bản đầu ra ở `$EBM_NHAT_KY_CHO` (mặc định
# ~/.ebm-nhat-ky-cho, ngoài OneDrive) và báo ra stderr — không mất đầu ra, không im lặng.
# Đánh đổi: đầu ra của bước hiện trong $LOG khi bước KẾT THÚC, không chảy dần trong lúc chạy.
#
# Dùng (sau khi đã có $LOG):
#   . "$PROJ/scripts/_ghi_nhat_ky_buoc.sh"
#   ghi_buoc "$PY" run.py live-update; rc1=$?

GHI_BUOC_THU_LAI="${GHI_BUOC_THU_LAI:-3}"      # số lần thử nối vào $LOG
GHI_BUOC_CHO_GIAY="${GHI_BUOC_CHO_GIAY:-5}"    # nghỉ giữa hai lần thử

ghi_buoc() {
  local tam rc lan cho
  tam="$(mktemp "${TMPDIR:-/tmp}/ebm-buoc.XXXXXX" 2>/dev/null)"
  if [ -z "$tam" ]; then
    # Không tạo được tệp tạm ⇒ quay về cách cũ (vẫn chạy bước, mã thoát là mã của bước + chuyển hướng).
    "$@" >> "$LOG" 2>&1
    return $?
  fi
  "$@" > "$tam" 2>&1
  rc=$?
  lan=1
  while [ "$lan" -le "$GHI_BUOC_THU_LAI" ]; do
    if cat "$tam" >> "$LOG" 2>/dev/null; then
      rm -f "$tam"
      return "$rc"
    fi
    [ "$lan" -lt "$GHI_BUOC_THU_LAI" ] && sleep "$GHI_BUOC_CHO_GIAY"
    lan=$((lan + 1))
  done
  cho="${EBM_NHAT_KY_CHO:-$HOME/.ebm-nhat-ky-cho}"
  mkdir -p "$cho" 2>/dev/null
  if mv "$tam" "$cho/$(basename "$LOG").$(date '+%Y%m%d-%H%M%S').$$.log" 2>/dev/null; then
    echo "⚠ ghi_buoc: không nối được đầu ra bước vào $LOG — bản giữ ở $cho (mã bước $rc)" >&2
  else
    echo "⚠ ghi_buoc: không nối được đầu ra bước vào $LOG; bản tạm còn ở $tam (mã bước $rc)" >&2
  fi
  return "$rc"
}
