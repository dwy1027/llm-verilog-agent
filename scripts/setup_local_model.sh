#!/usr/bin/env bash
# Fetch a small CPU GGUF and print how to serve it. Weights are not stored in git.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL_DIR="${MODEL_DIR:-${ROOT}/models}"
MODEL_NAME="${MODEL_NAME:-qwen2.5-coder-1.5b-instruct-q4_k_m.gguf}"
MODEL_URL="${MODEL_URL:-https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf}"

mkdir -p "${MODEL_DIR}"
TARGET="${MODEL_DIR}/${MODEL_NAME}"

if [[ ! -f "${TARGET}" ]]; then
  echo "Downloading ${MODEL_URL}"
  curl -L --fail --retry 3 -o "${TARGET}" "${MODEL_URL}"
else
  echo "Using existing weights: ${TARGET}"
fi

cat <<EOF
Weights: ${TARGET}

Start an OpenAI-compatible server with llama.cpp:

  llama-server -m ${TARGET} --host 127.0.0.1 --port 8080 -c 4096

Or with Ollama:

  ollama pull qwen2.5-coder:1.5b
  ollama serve

Then run:

  verilog-agent eval --backend llamacpp --model local-model --dataset builtin --repairs 0,2
EOF
