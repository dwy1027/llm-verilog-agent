#!/usr/bin/env bash
# GPU evaluation for an RTX 4090 (24 GB) on Windows + WSL2 Ubuntu 24.04, CUDA 13.2.
# Results from this script are not measured until the owner runs it.
# Saves raw outputs under results/gpu/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

BACKEND="${BACKEND:-ollama}"          # ollama | llamacpp | openai (vLLM OpenAI-compatible)
REPAIRS="${REPAIRS:-0,3}"
DATASET="${DATASET:-verilogeval}"
WORKERS="${WORKERS:-1}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_ROOT="${OUT_ROOT:-results/gpu/${STAMP}}"
mkdir -p "${OUT_ROOT}"

if [[ -x .venv/bin/verilog-agent ]]; then
  AGENT=".venv/bin/verilog-agent"
else
  AGENT="verilog-agent"
fi

if [[ "${DATASET}" == "verilogeval" && ! -d third_party/verilog-eval/dataset_spec-to-rtl ]]; then
  bash scripts/download_verilogeval.sh
fi

# Models that fit in 24 GB at the listed quantization.
# Override MODELS as a space-separated list of backend-specific names.
if [[ -z "${MODELS:-}" ]]; then
  if [[ "${BACKEND}" == "ollama" ]]; then
    MODELS="qwen2.5-coder:1.5b qwen2.5-coder:7b qwen2.5-coder:14b deepseek-coder-v2:16b"
  else
    MODELS="${LLM_MODEL:-local-model}"
  fi
fi

echo "GPU eval backend=${BACKEND} repairs=${REPAIRS} dataset=${DATASET}"
echo "Confirm the GPU is visible:"
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
else
  echo "nvidia-smi not found. On WSL2, install the Windows NVIDIA driver and CUDA support for WSL."
fi

run_one() {
  local model="$1"
  local safe
  safe="$(echo "${model}" | tr '/: ' '___')"
  local out="${OUT_ROOT}/${safe}"
  echo "=== ${model} -> ${out} ==="
  "${AGENT}" eval \
    --dataset "${DATASET}" \
    --backend "${BACKEND}" \
    --model "${model}" \
    --base-url "${LLM_BASE_URL:-}" \
    --repairs "${REPAIRS}" \
    --workers "${WORKERS}" \
    --timeout "${TIMEOUT:-300}" \
    --max-tokens "${MAX_TOKENS:-1536}" \
    --out "${out}"
}

for model in ${MODELS}; do
  if [[ "${BACKEND}" == "ollama" ]]; then
    if command -v ollama >/dev/null 2>&1; then
      ollama pull "${model}"
    fi
  fi
  run_one "${model}"
done

"${AGENT}" compare --runs "${OUT_ROOT}"/* --out "${OUT_ROOT}/compare"
echo "Wrote ${OUT_ROOT}"
echo "These GPU numbers are measured only after this script finishes on the owner machine."
