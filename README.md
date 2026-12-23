# llm-verilog-agent

Generate a Verilog module from a natural-language hardware specification, then compile, lint, and simulate it. Compiler errors, lint diagnostics, and failing test output are fed back to the model for iterative repair.

## Motivation

RTL bring-up is a tight loop: write a module, compile it, simulate it, read the failure, and edit. Language models can draft the first version of a module, but a single sample is often syntactically illegal or functionally wrong. This project closes that loop with open-source EDA tools:

1. A model proposes a `TopModule`.
2. Verilator lints the candidate.
3. Icarus Verilog compiles the candidate with a testbench and runs simulation.
4. If the run fails, the tool output is returned to the model for up to *k* repair rounds.

The same loop is used for a small built-in problem set and for the VerilogEval specification-to-RTL benchmark.

## Architecture

```
 spec.txt ──► prompt builder ──► LLM backend ──► extract module
                                      ▲                 │
                                      │                 ▼
                               repair prompt     Verilator lint
                                      ▲                 │
                                      │                 ▼
                               tool feedback ◄── Icarus compile + vvp
                                                    │
                                                    ▼
                                              pass / fail + JSONL/CSV
```

Backends:

| Backend | How it is selected | Endpoint |
| --- | --- | --- |
| `mock` | `--backend mock` | Deterministic local stub for tests, CI, and the offline demo |
| `openai` | `--backend openai` | Any OpenAI-compatible HTTP API |
| `ollama` | `--backend ollama` | Local Ollama OpenAI-compatible server |
| `llamacpp` | `--backend llamacpp` | Local `llama-server` OpenAI-compatible server |

API keys are read from the environment (`LLM_API_KEY` or `OPENAI_API_KEY`). Nothing secret is stored in the repository.

## Repository layout

```
.
├── src/verilog_agent/     # CLI, pipeline, backends, EDA runner, benchmark harness
├── problems/builtin/      # Eight original problems with specs, testbenches, and references
├── demo/                  # Short specification used by the demo command
├── scripts/               # VerilogEval download, local model setup, evaluation drivers
├── tests/                 # Unit tests, including the mock repair loop
├── results/               # Measured outputs from runs in this environment
├── Makefile               # Single entry point
└── .github/workflows/ci.yml
```

VerilogEval sources are **not** committed. `scripts/download_verilogeval.sh` clones [NVlabs/verilog-eval](https://github.com/NVlabs/verilog-eval) into `third_party/verilog-eval` and keeps that project's MIT license file.

## Build, run, and test

System packages (Debian/Ubuntu):

```bash
sudo apt-get update
sudo apt-get install -y iverilog verilator python3 python3-venv python3-pip
```

Python environment and unit tests:

```bash
make install
make test
```

Confirm the HDL tools:

```bash
make tools
```

Offline demo (mock backend, one repair after a deliberately wrong first draft):

```bash
make demo
```

Evaluate the built-in set with the mock backend:

```bash
make eval-mock
```

Download VerilogEval (MIT; see the cloned `LICENSE`):

```bash
make download-verilogeval
```

### OpenAI-compatible API

```bash
export LLM_BASE_URL=https://api.openai.com/v1
export LLM_API_KEY=...          # or OPENAI_API_KEY
export LLM_MODEL=gpt-4o-mini
.venv/bin/verilog-agent eval --dataset builtin --backend openai --repairs 0,2 --out results/openai_builtin
# Full driver, including VerilogEval after download:
bash scripts/run_openai_eval.sh
```

### Local model (Ollama)

```bash
ollama pull qwen2.5-coder:1.5b
ollama serve
.venv/bin/verilog-agent eval --dataset builtin --backend ollama --model qwen2.5-coder:1.5b --repairs 0,2
```

### Local model (llama.cpp)

```bash
bash scripts/setup_local_model.sh
llama-server -m models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8080 -c 4096
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model --repairs 0,2
# Built-in set plus the first 8 VerilogEval problems:
bash scripts/run_local_eval.sh
```

Generate one module from files:

```bash
.venv/bin/verilog-agent generate \
  --spec problems/builtin/mux2/spec.txt \
  --tb problems/builtin/mux2/tb.v \
  --problem-id mux2 \
  --backend mock \
  --repairs 2 \
  --out work/mux2
```

Each evaluation writes `per_problem.jsonl`, `per_problem.csv`, `summary.csv`, and `summary.json`.

## Results

Every number below was produced by a command run in this environment. Raw tables and logs are under `results/`. pass@1 is the fraction of problems whose single sample passes simulation (n = 1, temperature 0). Repair budget 0 is one generation. Repair budget 2 allows two extra generations after a failure.

No OpenAI-compatible API key was available, so hosted-model scores are **not measured**. A small local model was run on CPU instead.

### Mock backend (CI / pipeline check)

The mock backend is a deterministic stub, not a language model. On repair budget 0 it emits a buggy module for each built-in problem. On later rounds it emits the reference module. That checks compile, simulate, feedback, and reporting.

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend mock --mock-mode repair --repairs 0,2 --out results/mock_builtin
```

| Dataset | Backend | Repair rounds | Passed | pass@1 |
| --- | --- | ---: | ---: | ---: |
| builtin (8) | mock / repair | 0 | 0/8 | 0.0000 |
| builtin (8) | mock / repair | 2 | 8/8 | 1.0000 |

Oracle mock (reference module on the first try):

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend mock --mock-mode oracle --repairs 0 --out results/oracle_builtin
```

| Dataset | Backend | Repair rounds | Passed | pass@1 |
| --- | --- | ---: | ---: | ---: |
| builtin (8) | mock / oracle | 0 | 8/8 | 1.0000 |

Unit tests: `13 passed` (`make test`).

### Local CPU model

Model: `Qwen2.5-Coder-1.5B-Instruct` Q4_K_M GGUF, served by llama.cpp `llama-server` build `b13666` on 4 CPU cores. Weights were downloaded from Hugging Face and are not stored in git.

Built-in set:

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 --repairs 0,2 --out results/local_builtin
```

| Dataset | Backend | Repair rounds | Passed | pass@1 |
| --- | --- | ---: | ---: | ---: |
| builtin (8) | llamacpp / Qwen2.5-Coder-1.5B-Instruct Q4_K_M | 0 | 2/8 | 0.2500 |
| builtin (8) | llamacpp / Qwen2.5-Coder-1.5B-Instruct Q4_K_M | 2 | 2/8 | 0.2500 |

Passing built-in problems at both budgets: `dff_arst`, `shift4`.

VerilogEval specification-to-RTL, first 8 problems in `problems.txt` (`Prob001_zero` … `Prob008_m2014_q4h`):

```bash
bash scripts/download_verilogeval.sh
.venv/bin/verilog-agent eval --dataset verilogeval --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 --repairs 0,2 --limit 8 --out results/local_verilogeval_subset
```

| Dataset | Backend | Repair rounds | Passed | pass@1 |
| --- | --- | ---: | ---: | ---: |
| VerilogEval spec-to-rtl (first 8) | llamacpp / Qwen2.5-Coder-1.5B-Instruct Q4_K_M | 0 | 3/8 | 0.3750 |
| VerilogEval spec-to-rtl (first 8) | llamacpp / Qwen2.5-Coder-1.5B-Instruct Q4_K_M | 2 | 3/8 | 0.3750 |

Passing VerilogEval subset problems at both budgets: `Prob005_notgate`, `Prob007_wire`, `Prob008_m2014_q4h`.

On these reduced CPU runs, two repair rounds did not raise pass@1. Failures were mostly illegal procedural assignments to wires, invented ports such as `clk`, or functional mismatches. The repair loop ran and recorded tool feedback; the 1.5B model often repeated the same mistake.

### Not measured

| Experiment | Status | How to run |
| --- | --- | --- |
| Hosted OpenAI-compatible model, built-in set | not measured (no API key in this environment) | `bash scripts/run_openai_eval.sh` after exporting `LLM_API_KEY` or `OPENAI_API_KEY` |
| Hosted model, full VerilogEval (156 problems) | not measured | same script |
| Local model, full VerilogEval (156 problems) | not measured | `VE_LIMIT=156 bash scripts/run_local_eval.sh` with a running local server |
| FPGA / ASIC synthesis, timing, area, power | not measured (no board or synthesis flow here) | out of scope for the current harness |

## Limitations

- Functional pass/fail is simulation against the supplied testbench. Passing is not a proof of correctness for all inputs.
- Verilator is used as a lint checker. Lint warnings are recorded; simulation still decides pass@1.
- The built-in set is small and original to this repository. It is not a substitute for VerilogEval or RTLLM.
- VerilogEval problems come from HDLBits-derived descriptions in the NVIDIA benchmark. Download them; do not treat this repository as a redistribution of that dataset.
- A 1.5B CPU model is a smoke test for the local path. Stronger hosted or larger local models are expected to score higher; those scores were not measured here.
- Repair helps only when the model can use the tool feedback. The measured 1.5B runs did not improve with `k = 2`.

## Tech Stack

- Python 3.10+ standard library (CLI, HTTP client, JSON/CSV reporting)
- pytest
- Icarus Verilog (`iverilog` / `vvp`) for compile and simulation
- Verilator for lint
- OpenAI-compatible Chat Completions HTTP API
- Optional local servers: Ollama, llama.cpp `llama-server`
- GNU Make
- GitHub Actions on `ubuntu-latest`

## References

1. Mingjie Liu, Nathaniel Pinckney, Brucek Khailany, and Haoxing Ren. *VerilogEval: Evaluating Large Language Models for Verilog Code Generation*. IEEE/ACM International Conference on Computer-Aided Design (ICCAD), 2023. [https://arxiv.org/abs/2309.07544](https://arxiv.org/abs/2309.07544)
2. Nathaniel Pinckney, Christopher Batten, Mingjie Liu, Haoxing Ren, and Brucek Khailany. *Revisiting VerilogEval: A Year of Improvements in Large-Language Models for Hardware Code Generation*. arXiv:2408.11053, 2024. [https://arxiv.org/abs/2408.11053](https://arxiv.org/abs/2408.11053). Benchmark repository: [https://github.com/NVlabs/verilog-eval](https://github.com/NVlabs/verilog-eval)
3. Yao Lu, Shang Liu, Qijun Zhang, and Zhiyao Xie. *RTLLM: An Open-Source Benchmark for Design RTL Generation with Large Language Model*. ASP-DAC, 2024. [https://arxiv.org/abs/2308.05345](https://arxiv.org/abs/2308.05345). [https://github.com/hkust-zhiyao/RTLLM](https://github.com/hkust-zhiyao/RTLLM)
4. Noah Shinn, Federico Cassano, Edward Berman, Ashwin Gopinath, Karthik Narasimhan, and Shunyu Yao. *Reflexion: Language Agents with Verbal Reinforcement Learning*. NeurIPS, 2023. [https://arxiv.org/abs/2303.11366](https://arxiv.org/abs/2303.11366)
5. Xinyun Chen, Maxwell Lin, Nathanael Schärli, and Denny Zhou. *Teaching Large Language Models to Self-Debug*. ICLR, 2024. [https://arxiv.org/abs/2304.05128](https://arxiv.org/abs/2304.05128)
6. Stephen Williams and contributors. *Icarus Verilog*. [https://github.com/steveicarus/iverilog](https://github.com/steveicarus/iverilog), documentation: [https://steveicarus.github.io/iverilog/](https://steveicarus.github.io/iverilog/)
7. Wilson Snyder and contributors. *Verilator*. [https://www.veripool.org/verilator/](https://www.veripool.org/verilator/), documentation: [https://verilator.org/guide/latest/](https://verilator.org/guide/latest/)
8. Qwen Team. *Qwen2.5-Coder-1.5B-Instruct-GGUF*. [https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF)
9. Georgi Gerganov and contributors. *llama.cpp*. [https://github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
10. Ollama. [https://github.com/ollama/ollama](https://github.com/ollama/ollama)

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Wenyu Dong.

VerilogEval is a separate MIT-licensed project (Copyright NVIDIA Research Projects). Its license is preserved in the downloaded tree.
