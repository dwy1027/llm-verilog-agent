#!/usr/bin/env bash
# Download the VerilogEval benchmark (MIT License, NVIDIA Research).
# Source: https://github.com/NVlabs/verilog-eval
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${ROOT}/third_party/verilog-eval"
REPO_URL="${VERILOGEVAL_REPO:-https://github.com/NVlabs/verilog-eval.git}"
REF="${VERILOGEVAL_REF:-main}"

mkdir -p "${ROOT}/third_party"

if [[ -d "${DEST}/.git" ]]; then
  echo "Updating existing clone at ${DEST}"
  git -C "${DEST}" fetch --depth 1 origin "${REF}"
  git -C "${DEST}" checkout --force FETCH_HEAD
else
  echo "Cloning ${REPO_URL} (${REF}) into ${DEST}"
  git clone --depth 1 --branch "${REF}" "${REPO_URL}" "${DEST}"
fi

if [[ ! -f "${DEST}/LICENSE" ]]; then
  echo "Downloaded tree is missing LICENSE; refusing to continue." >&2
  exit 1
fi

echo "VerilogEval is available at ${DEST}"
echo "License file: ${DEST}/LICENSE (MIT, Copyright NVIDIA Research Projects)"
echo "Cite: Liu et al., VerilogEval, ICCAD 2023, https://arxiv.org/abs/2309.07544"
echo "Cite: Pinckney et al., Revisiting VerilogEval, https://arxiv.org/abs/2408.11053"
