#!/usr/bin/env python3
"""
regenerate_agent_manifest — tái sinh CÓ CHỦ ĐÍCH manifest SHA-256 của
`.claude/agents/*.md` cho AgentRegistry (FULL_SCOPE_A).

Dùng khi đội agent thay đổi hợp lệ (thêm/sửa agent) khiến manifest cũ trôi
(hash mismatch). Quét ĐÚNG cùng bộ lọc với `runtime/agent_registry.py`
(`_load_from_agents_dir_strict`): bỏ file bắt đầu bằng "_" và "README.md".

Từ 09/12/2026 KHÔNG còn bước dán tay mã băm cả manifest vào `runtime/agent_registry.py`: hằng ghim
MANIFEST_SELF_CHECK_SHA256 đã bỏ (mọi PR sửa agent đều đổi cùng dòng đó ⇒ xung đột dây chuyền); registry tự kiểm
manifest TRÙNG TỪNG BYTE bản chuẩn tắc `build_canonical_manifest()`. Bước người xác nhận là duyệt diff manifest trong
PR (mỗi agent đổi = một dòng đổi). Định dạng chuẩn tắc: tiêu đề, rồi mỗi agent một dòng trống + một dòng.

Dùng:
  python3 scripts/regenerate_agent_manifest.py          # preview, không đổi file
  python3 scripts/regenerate_agent_manifest.py --check  # kiểm drift, không đổi file
  python3 scripts/regenerate_agent_manifest.py --write  # ghi manifest thật
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from runtime.agent_registry import (  # noqa: E402
    AGENTS_DIR,
    MINIMUM_AGENT_COUNT,
    SCOPE_A_MANIFEST_PATH,
    agent_source_files,
    build_canonical_manifest,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="kiểm manifest hiện tại có drift không; không ghi file")
    mode.add_argument("--write", action="store_true", help="ghi manifest thật (mặc định chỉ xem trước)")
    args = ap.parse_args()

    if not AGENTS_DIR.exists():
        print(f"LỖI: không thấy {AGENTS_DIR}")
        return 1

    so_agent = len(agent_source_files())
    content = build_canonical_manifest()

    print(f"Quét được {so_agent} agent trong {AGENTS_DIR}")
    print(f"→ Cập nhật MINIMUM_AGENT_COUNT trong runtime/agent_registry.py nếu số agent đổi "
          f"(hiện quét được {so_agent}).")

    if args.check:
        problems = []
        if so_agent < MINIMUM_AGENT_COUNT:
            problems.append(f"agent_count {so_agent} < MINIMUM_AGENT_COUNT {MINIMUM_AGENT_COUNT}")
        try:
            # So TỪNG BYTE (09/12/2026): read_text() dịch CRLF→LF nên manifest CRLF từng lọt --check; trước đây hằng
            # ghim mã băm cả tệp che lỗ này, nay hằng đã bỏ nên phải đọc byte.
            current_content = SCOPE_A_MANIFEST_PATH.read_bytes()
        except OSError as exc:
            problems.append(f"không đọc được manifest hiện tại: {exc}")
            current_content = None
        # Vá 2026-09-06 (audit vòng 34, phát hiện #3 — guard tautology): điều
        # kiện cũ dùng "current_content and current_content != content" — khi
        # file manifest bị ghi đè thành RỖNG (0 byte, do lỗi ghi dở/disk
        # full/thao tác nhầm) thì current_content == "" là falsy, biểu thức
        # short-circuit về False MÀ KHÔNG hề so sánh nội dung, nên một manifest
        # rỗng lọt qua --check thành "CHECK PASS" (đã tái hiện thật: làm rỗng
        # manifest_source rồi chạy --check vẫn báo PASS). current_content=None
        # (thay vì "") đánh dấu riêng ca "không đọc được file", tránh báo trùng.
        if current_content is not None and current_content != content.encode("utf-8"):
            problems.append("manifest hiện tại khác nội dung sinh lại từ .claude/agents")
        if problems:
            print("CHECK FAIL:")
            for problem in problems:
                print(f"- {problem}")
            return 1
        print("CHECK PASS: manifest hiện tại trùng từng byte bản chuẩn tắc sinh từ agent source.")
    elif args.write:
        # SỬA 2026-07-08: Path.write_text() chỉ nhận tham số newline= từ Python
        # 3.10 — venv dự án đang chạy 3.9 (xem ~/.ebm-venv) nên crash TypeError.
        # Dùng open() (luôn hỗ trợ newline=) để giữ đúng ý định gốc: ép LF, tránh
        # Python tự dịch "\n"→os.linesep (sẽ ra CRLF trên Windows, vỡ .gitattributes).
        with open(SCOPE_A_MANIFEST_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"ĐÃ GHI: {SCOPE_A_MANIFEST_PATH}")
    else:
        print("(chế độ xem trước — thêm --write để ghi thật)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
