#!/usr/bin/env bash
# Full OpenAI-compatible evaluation. Requires LLM_API_KEY or OPENAI_API_KEY.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

if [[ -z "${LLM_API_KEY:-}${OPENAI_API_KEY:-}" ]]; then
  echo "No API key in LLM_API_KEY or OPENAI_API_KEY. Results: not measured." >&2
  exit 2
fi

BACKEND="${BACKEND:-openai}"
MODEL="${LLM_MODEL:-gpt-4o-mini}"
REPAIRS="${REPAIRS:-0,2}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

if [[ -x .venv/bin/verilog-agent ]]; then
  AGENT=".venv/bin/verilog-agent"
else
  AGENT="verilog-agent"
fi

if [[ ! -d third_party/verilog-eval/dataset_spec-to-rtl ]]; then
  bash scripts/download_verilogeval.sh
fi

"${AGENT}" eval \
  --dataset builtin \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --repairs "${REPAIRS}" \
  --out "results/openai_builtin_${STAMP}"

"${AGENT}" eval \
  --dataset verilogeval \
  --backend "${BACKEND}" \
  --model "${MODEL}" \
  --repairs "${REPAIRS}" \
  --out "results/openai_verilogeval_${STAMP}"
