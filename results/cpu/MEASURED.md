# CPU measurements

Every number in this directory was produced by commands run on CPU in the
evaluation environment. llama.cpp `llama-server` build `b13678` served the
GGUF weights. Temperature was 0. Context size was 8192.

## Models

| Directory prefix | Weights |
| --- | --- |
| `qwen15b_*` | `Qwen2.5-Coder-1.5B-Instruct` Q4_K_M |
| `qwen3b_*` | `Qwen2.5-Coder-3B-Instruct` Q4_K_M |
| `mock_builtin_plumbing` | Deterministic mock stub (pipeline check only) |

The served model id was `local-model` for both GGUF files. Use the directory
name to tell the 1.5B and 3B runs apart.

## Commands

```bash
# 1.5B builtin, structured feedback with diffs
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model \
  --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 \
  --repairs 0,2 --out results/cpu/qwen15b_builtin_diff

# 1.5B builtin, structured feedback without diffs
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model \
  --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 \
  --repairs 0,2 --no-diff --out results/cpu/qwen15b_builtin_nodiff

# 1.5B VerilogEval spec-to-RTL, first 64 problems
.venv/bin/verilog-agent eval --dataset verilogeval --backend llamacpp --model local-model \
  --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 \
  --repairs 0,2 --limit 64 --out results/cpu/qwen15b_verilogeval64_diff

# 3B builtin
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model \
  --base-url http://127.0.0.1:8080/v1 --timeout 240 --max-tokens 1536 \
  --repairs 0,2 --out results/cpu/qwen3b_builtin_diff

# 3B VerilogEval spec-to-RTL, first 32 problems
.venv/bin/verilog-agent eval --dataset verilogeval --backend llamacpp --model local-model \
  --base-url http://127.0.0.1:8080/v1 --timeout 240 --max-tokens 1536 \
  --repairs 0,2 --limit 32 --out results/cpu/qwen3b_verilogeval32_diff

.venv/bin/verilog-agent compare \
  --runs results/cpu/qwen15b_builtin_diff results/cpu/qwen15b_builtin_nodiff \
         results/cpu/qwen15b_verilogeval64_diff results/cpu/qwen3b_builtin_diff \
         results/cpu/qwen3b_verilogeval32_diff \
  --out results/cpu/compare_all
```

The 1.5B VerilogEval-64 run was resumed once after a context-size failure on
`Prob020_mt2015_eq2` with `--resume`. Completed `result.json` files were kept.
