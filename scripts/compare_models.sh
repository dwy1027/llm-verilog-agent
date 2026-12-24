#!/usr/bin/env bash
# Run several backends/models on the same problem set, then write a comparison table.
# Example:
#   MODELS="mock" BACKENDS="mock" bash scripts/compare_models.sh
#   BACKEND=llamacpp MODELS="local-model" bash scripts/compare_models.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

DATASET="${DATASET:-builtin}"
REPAIRS="${REPAIRS:-0,2}"
LIMIT="${LIMIT:-}"
SUBSET="${SUBSET:-}"
BACKEND="${BACKEND:-mock}"
MODELS="${MODELS:-mock}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_ROOT="${OUT_ROOT:-results/compare_${STAMP}}"
mkdir -p "${OUT_ROOT}"

if [[ -x .venv/bin/verilog-agent ]]; then
  AGENT=".venv/bin/verilog-agent"
else
  AGENT="verilog-agent"
fi

RUN_DIRS=()
for model in ${MODELS}; do
  safe="$(echo "${BACKEND}_${model}" | tr '/: ' '___')"
  out="${OUT_ROOT}/${safe}"
  extra=()
  if [[ -n "${LIMIT}" ]]; then
    extra+=(--limit "${LIMIT}")
  fi
  if [[ -n "${SUBSET}" ]]; then
    extra+=(--subset "${SUBSET}")
  fi
  mock_args=()
  if [[ "${BACKEND}" == "mock" ]]; then
    mock_args+=(--mock-mode "${MOCK_MODE:-repair}")
  fi
  "${AGENT}" eval \
    --dataset "${DATASET}" \
    --backend "${BACKEND}" \
    --model "${model}" \
    --repairs "${REPAIRS}" \
    --out "${out}" \
    "${mock_args[@]}" \
    "${extra[@]}"
  RUN_DIRS+=("${out}")
done

"${AGENT}" compare --runs "${RUN_DIRS[@]}" --out "${OUT_ROOT}/compare"
echo "Comparison written to ${OUT_ROOT}/compare"
