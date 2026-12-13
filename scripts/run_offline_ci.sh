#!/usr/bin/env bash
# V4.2.1 — Hermetic OFFLINE CI runner.
#
# Chạy toàn bộ deterministic offline tests trong điều kiện hermetic:
#   - KHÔNG dùng API key (fail nếu phát hiện ANTHROPIC_API_KEY/OPENAI_API_KEY).
#   - Network bị chặn ở tầng socket (qua conftest khi MRAQ_OFFLINE_CI=1).
#   - KHÔNG dùng dữ liệu thật/PII; eHospital connector DISABLED mặc định.
#
# Qualification GIỮ NGUYÊN: NO-GO — NOT QUALIFIED FOR RESEARCH WORKFLOW USE.
set -euo pipefail

# 1) Fail-closed sớm nếu có API key trong môi trường.
if [[ -n "${ANTHROPIC_API_KEY:-}" || -n "${OPENAI_API_KEY:-}" ]]; then
  echo "OFFLINE CI HERMETIC VIOLATION: API key đang được set — hủy chạy." >&2
  exit 2
fi

# Giữ hai khóa hiện diện nhưng rỗng trong suốt tiến trình. `app.config` có thể
# nạp `.env` ở máy phát triển; để biến hoàn toàn vắng sẽ cho phép python-dotenv
# đưa secret trở lại sau chốt trên và làm CI local không còn hermetic.
export ANTHROPIC_API_KEY=""
export OPENAI_API_KEY=""

# 2) Bật chế độ hermetic + ép mock sources; KHÔNG bật eHospital synthetic flag.
export MRAQ_OFFLINE_CI=1
export USE_MOCK_SOURCES=true
unset MRAQ_ENABLE_EHOSPITAL_SYNTHETIC_TEST || true

PY="${PYTHON:-python3}"
RESULTS_DIR="${RESULTS_DIR:-results}"
mkdir -p "$RESULTS_DIR"
# 13/12/2026 — chia mảnh: tests/conftest.py ghi "$RESULTS_DIR/chia_manh_ci.json" khi EBM_CI_SHARD="k/N" được đặt.
export RESULTS_DIR
if [[ -n "${EBM_CI_SHARD:-}" ]]; then
  echo "== Chia mảnh CI: mảnh ${EBM_CI_SHARD} (mỗi tệp test đúng một mảnh; ci-ok kiểm hợp các mảnh) =="
fi

echo "== Step 1/4: verify manifest + registry (A5) =="
"$PY" scripts/verify_manifest_registry.py | tee "$RESULTS_DIR/manifest_registry_verify.txt"
MR_RC=${PIPESTATUS[0]}
if [[ "$MR_RC" -ne 0 ]]; then
  echo "FAIL: manifest/registry verify (rc=$MR_RC)" >&2; exit "$MR_RC"
fi

echo "== Step 2/4: verify agent/gate senior governance =="
"$PY" tools/agent_gate_governance.py | tee "$RESULTS_DIR/agent_gate_governance.txt"
AG_RC=${PIPESTATUS[0]}
if [[ "$AG_RC" -ne 0 ]]; then
  echo "FAIL: agent/gate senior governance (rc=$AG_RC)" >&2; exit "$AG_RC"
fi

echo "== Step 3/4: audit/sync check (best-effort, không chặn nếu thiếu tool) =="
if [[ -f ../tools/kiem_suc_khoe_agent.py ]]; then
  "$PY" ../tools/kiem_suc_khoe_agent.py || echo "WARN: kiem_suc_khoe_agent non-zero (xem log)"
fi

echo "== Step 4/4: pytest hermetic (network blocked, no API key) =="
"$PY" -m pytest -q -p no:cacheprovider \
  --junit-xml="$RESULTS_DIR/offline_ci_junit.xml" \
  | tee "$RESULTS_DIR/offline_ci_run.txt"
PYTEST_RC=${PIPESTATUS[0]}
echo "EXIT_CODE=${PYTEST_RC}"
exit "${PYTEST_RC}"
