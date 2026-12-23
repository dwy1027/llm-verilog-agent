#!/usr/bin/env bash
# Evaluate a local OpenAI-compatible server on the builtin set and a VerilogEval subset.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

BACKEND="${BACKEND:-llamacpp}"
MODEL="${LLM_MODEL:-local-model}"
BASE_URL="${LLM_BASE_URL:-http://127.0.0.1:8080/v1}"
REPAIRS="${REPAIRS:-0,2}"
VE_LIMIT="${VE_LIMIT:-8}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_BUILTIN="results/local_builtin_${STAMP}"
OUT_VE="results/local_verilogeval_${STAMP}"

if [[ -x .venv/bin/verilog-agent ]]; then
  AGENT=".venv/bin/verilog-agent"
else
  AGENT="verilog-agent"
fi

echo "Backend=${BACKEND} model=${MODEL} base_url=${BASE_URL}"
"${AGENT}" eval \
  --dataset builtin \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --base-url "${BASE_URL}" \
  --repairs "${REPAIRS}" \
  --out "${OUT_BUILTIN}"

if [[ ! -d third_party/verilog-eval/dataset_spec-to-rtl ]]; then
  bash scripts/download_verilogeval.sh
fi

"${AGENT}" eval \
  --dataset verilogeval \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --base-url "${BASE_URL}" \
  --repairs "${REPAIRS}" \
  --limit "${VE_LIMIT}" \
  --out "${OUT_VE}"

echo "Wrote ${OUT_BUILTIN} and ${OUT_VE}"
