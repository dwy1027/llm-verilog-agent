#!/usr/bin/env bash
# CPU evaluation with a local OpenAI-compatible server.
# Defaults match the measured runs in results/cpu/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

BACKEND="${BACKEND:-llamacpp}"
MODEL="${LLM_MODEL:-local-model}"
BASE_URL="${LLM_BASE_URL:-http://127.0.0.1:8080/v1}"
REPAIRS="${REPAIRS:-0,2}"
VE_LIMIT="${VE_LIMIT:-32}"
TIMEOUT="${TIMEOUT:-180}"
MAX_TOKENS="${MAX_TOKENS:-1536}"
INCLUDE_DIFF="${INCLUDE_DIFF:-1}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TAG="${TAG:-cpu_${STAMP}}"
OUT_BUILTIN="results/cpu/${TAG}_builtin"
OUT_VE="results/cpu/${TAG}_verilogeval"

if [[ -x .venv/bin/verilog-agent ]]; then
  AGENT=".venv/bin/verilog-agent"
else
  AGENT="verilog-agent"
fi

diff_flag=()
if [[ "${INCLUDE_DIFF}" != "1" ]]; then
  diff_flag+=(--no-diff)
fi

echo "Backend=${BACKEND} model=${MODEL} base_url=${BASE_URL} ve_limit=${VE_LIMIT}"
"${AGENT}" eval \
  --dataset builtin \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --base-url "${BASE_URL}" \
  --timeout "${TIMEOUT}" \
  --max-tokens "${MAX_TOKENS}" \
  --repairs "${REPAIRS}" \
  --out "${OUT_BUILTIN}" \
  "${diff_flag[@]}"

if [[ ! -d third_party/verilog-eval/dataset_spec-to-rtl ]]; then
  bash scripts/download_verilogeval.sh
fi

"${AGENT}" eval \
  --dataset verilogeval \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --base-url "${BASE_URL}" \
  --timeout "${TIMEOUT}" \
  --max-tokens "${MAX_TOKENS}" \
  --repairs "${REPAIRS}" \
  --limit "${VE_LIMIT}" \
  --out "${OUT_VE}" \
  "${diff_flag[@]}"

echo "Wrote ${OUT_BUILTIN} and ${OUT_VE}"
