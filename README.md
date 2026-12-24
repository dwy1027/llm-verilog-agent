# llm-verilog-agent

Generate a Verilog module from a natural-language hardware specification, then compile, lint, simulate, and synthesize it. Structured compiler, simulator, and Yosys diagnostics are fed back to the model for iterative repair.

## Motivation

RTL bring-up is a tight loop: write a module, compile it, simulate it, read the failure, and edit. Language models can draft the first version of a module, but a single sample is often syntactically illegal or functionally wrong. This project closes that loop with open-source EDA tools:

1. A model proposes a `TopModule`.
2. Verilator lints the candidate.
3. Icarus Verilog compiles the candidate with a testbench and runs simulation.
4. Yosys attempts synthesis and reports whether the module is synthesizable, plus a cell count.
5. If functional verification fails, structured diagnostics are returned to the model for up to *k* repair rounds.

Functional pass and synthesis pass are recorded as separate metrics. The same loop is used for a small built-in problem set and for the VerilogEval v2 specification-to-RTL benchmark.

## Architecture

```
 spec.txt ──► prompt builder ──► LLM backend ──► extract Verilog
                                      ▲                    │
                                      │                    ▼
                               repair prompt        sandboxed EDA
                                      ▲           Verilator lint
                                      │           Icarus compile + vvp
                                      │           Yosys synth -top
                                      │                    │
                                      └──── structured diagnostics
                                           (line context, lint,
                                            first mismatches,
                                            optional attempt diff)
                                                     │
                                                     ▼
                                           pass / fail + JSONL/CSV
                                           synth yes/no + cell count
```

Backends:

| Backend | How it is selected | Endpoint |
| --- | --- | --- |
| `mock` | `--backend mock` | Deterministic stub for tests, CI, and pipeline plumbing only |
| `openai` | `--backend openai` | Any OpenAI-compatible HTTP API |
| `ollama` | `--backend ollama` | Local Ollama OpenAI-compatible server |
| `llamacpp` | `--backend llamacpp` | Local `llama-server` OpenAI-compatible server |

API keys are read from the environment (`LLM_API_KEY` or `OPENAI_API_KEY`). Nothing secret is stored in the repository.

The mock backend is not a language model. In repair mode it emits a buggy module on the first round and the reference module later. An 8/8 mock score only shows that compile, simulate, feedback, and reporting are wired together.

## Repository layout

```
.
├── src/verilog_agent/     # CLI, pipeline, backends, sandbox, EDA runner, harness
├── problems/builtin/      # Eight original problems with specs, testbenches, and references
├── demo/                  # Short specification used by the demo command
├── scripts/               # Dataset download, CPU/GPU eval, model comparison
├── tests/                 # Unit tests, including sandbox kill tests
├── results/               # Measured outputs from runs in this environment
├── Makefile               # Single entry point
└── .github/workflows/ci.yml
```

VerilogEval sources are **not** committed. `scripts/download_verilogeval.sh` clones [NVlabs/verilog-eval](https://github.com/NVlabs/verilog-eval) into `third_party/verilog-eval` and keeps that project's MIT license file. The v2 tree contains 156 specification-to-RTL problems in `dataset_spec-to-rtl`.

## Build, run, and test

System packages (Debian/Ubuntu):

```bash
sudo apt-get update
sudo apt-get install -y iverilog verilator yosys python3 python3-venv python3-pip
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

Evaluate the built-in set with the mock backend (plumbing check only):

```bash
make eval-mock
```

Download VerilogEval v2 (MIT; see the cloned `LICENSE`):

```bash
make download-verilogeval
```

Useful evaluation flags:

| Flag | Meaning |
| --- | --- |
| `--repairs 0,2` | Independent pass@1 runs at the listed repair budgets |
| `--limit N` | First N problems |
| `--subset first:16` / `--subset 'Prob00*'` / `--subset id1,id2` | Subset filter |
| `--resume` | Skip problems that already have `result.json` |
| `--workers N` | Parallel problem workers (LLM calls are serialized) |
| `--no-diff` | Omit the previous-attempt unified diff from repair prompts |
| `--no-synth` | Skip the Yosys stage |
| `--sandbox auto\|native\|bwrap\|docker` | Isolation runner |

Each evaluation writes `per_problem.jsonl`, `per_problem.csv`, `summary.csv`, and `summary.json`. Functional `pass_at_1` and `synth_pass_rate` are separate fields.

### Repair feedback

On a failure the model receives truncated structured diagnostics:

- Icarus compile errors with a few lines of source context
- Verilator lint warnings and errors
- For functional failures: the first mismatch lines printed by the testbench, VerilogEval hint lines, and if `wave.vcd` is present the first mismatching sample with `*_ref` versus `*_dut` values
- Yosys synthesizable yes/no, cell count, and flagged non-synthesizable constructs

`--no-diff` disables the optional unified diff against the earlier attempt.

### Sandbox

Icarus, `vvp`, Verilator, and Yosys run in the problem work directory with:

- wall-clock timeouts
- `resource.setrlimit` CPU, address-space, file-size, and descriptor limits
- stdout/stderr caps that kill the process if exceeded
- network isolation through `unshare --net` when the kernel allows it
- optional Bubblewrap (`--sandbox bwrap`) or Docker (`--sandbox docker`) when those tools are installed

Unit tests check that an infinite-loop testbench times out and that a huge `$display` loop is killed by the output cap.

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
llama-server -m models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8080 -c 8192
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model --repairs 0,2
# Built-in set plus a VerilogEval subset:
bash scripts/run_cpu_eval.sh
```

Repair prompts can exceed a 4096-token window. Serve local models with at least 8192 context.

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

### Model comparison

```bash
.venv/bin/verilog-agent compare --runs results/cpu/qwen15b_builtin_diff results/cpu/qwen3b_builtin_diff --out results/cpu/compare
# or drive several models, then write CSV + Markdown + a plot:
DATASET=builtin BACKEND=llamacpp MODELS="local-model" bash scripts/compare_models.sh
```

### GPU evaluation on an RTX 4090 (not measured here)

`scripts/run_gpu_eval.sh` is written for the owner's machine: RTX 4090 24 GB, Windows + WSL2 Ubuntu 24.04, CUDA 13.2. No GPU was available in the environment that produced the CPU numbers below, so every GPU score is **not measured**.

Step-by-step on WSL2 Ubuntu 24.04:

1. Confirm the GPU: `nvidia-smi`. The Windows NVIDIA driver must expose the 4090 to WSL.
2. Install HDL tools: `sudo apt-get install -y iverilog verilator yosys`.
3. Clone this repository and run `make install && make download-verilogeval`.
4. Install one CUDA backend:
   - Ollama: install Ollama for Linux in WSL, then `ollama serve`.
   - llama.cpp: build or download a CUDA `llama-server` matching the installed CUDA toolkit and serve a GGUF with `-ngl 99 -c 8192`.
   - vLLM: start an OpenAI-compatible server and set `BACKEND=openai` plus `LLM_BASE_URL`.
5. Run the full VerilogEval v2 spec-to-RTL set (156 problems) at repair budgets 0 and 3:

```bash
# Ollama defaults: 1.5B baseline, 7B, 14B, and DeepSeek-Coder-V2-Lite
bash scripts/run_gpu_eval.sh

# llama.cpp example after serving one GGUF on port 8080
BACKEND=llamacpp MODELS=local-model LLM_BASE_URL=http://127.0.0.1:8080/v1 bash scripts/run_gpu_eval.sh
```

Suggested models that fit in 24 GB:

| Model | Typical quantization | Notes |
| --- | --- | --- |
| Qwen2.5-Coder-1.5B-Instruct | Q4_K_M or Ollama default | CPU/GPU baseline |
| Qwen2.5-Coder-7B-Instruct | Q4_K_M or Q8 | Fits easily in 24 GB |
| Qwen2.5-Coder-14B-Instruct | Q4_K_M or Q8 | Q8 is about 15 GB of weights |
| DeepSeek-Coder-V2-Lite | Q4 or Ollama `deepseek-coder-v2:16b` | MoE; check VRAM after load |

Raw outputs are written under `results/gpu/`. Until that script is run on the 4090, treat `results/gpu/NOT_MEASURED.md` as the status of those experiments.

## Results

Every number below was produced by a command run in this environment. Raw tables, logs, and per-problem artifacts are under `results/cpu/`. The exact commands are listed in `results/cpu/MEASURED.md`. pass@1 is the fraction of problems whose sample passes simulation (n = 1, temperature 0). Repair budget 0 is one generation. Repair budget 2 allows two extra generations after a functional failure. Repair success rate is the fraction of problems that failed the first attempt of that same run and later passed. Synthesis pass is independent of functional pass.

Budget 0 and budget *k* are separate runs. First-sample pass counts can differ across those runs even at temperature 0.

No OpenAI-compatible API key was available, so hosted-model scores are **not measured**. GPU scores are **not measured**.

### Mock backend (pipeline plumbing only)

The mock backend is a deterministic stub, not a language model. These scores are not evidence of repair ability.

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend mock --mock-mode repair --repairs 0,2 --out results/cpu/mock_builtin_plumbing
```

| Dataset | Backend | Repair rounds | Functional passed | pass@1 |
| --- | --- | ---: | ---: | ---: |
| builtin (8) | mock / repair | 0 | 0/8 | 0.0000 |
| builtin (8) | mock / repair | 2 | 8/8 | 1.0000 |

Unit tests: `29 passed` (`make test`).

### Local CPU models

Hardware: 4 CPU cores, llama.cpp `llama-server` build `b13678`, context 8192. Weights were downloaded from Hugging Face and are not stored in git.

#### Qwen2.5-Coder-1.5B-Instruct Q4_K_M

Built-in set, structured feedback **with** attempt diffs:

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 --repairs 0,2 --out results/cpu/qwen15b_builtin_diff
```

| Dataset | Repair rounds | Functional passed | pass@1 | Synth pass | Repair success |
| --- | ---: | ---: | ---: | ---: | ---: |
| builtin (8) | 0 | 3/8 | 0.3750 | 7/8 = 0.8750 | n/a |
| builtin (8) | 2 | 3/8 | 0.3750 | 7/8 = 0.8750 | 0/5 = 0.0000 |

Passing built-in problems at both budgets: `dff_arst`, `shift4`, `upcount4`.

The same built-in set **without** diffs (`--no-diff`, `results/cpu/qwen15b_builtin_nodiff`) also scored 3/8 at both budgets, with repair success 0. On this small set, adding the diff did not change repair gain.

VerilogEval v2 specification-to-RTL, first 64 problems in `problems.txt` (`Prob001_zero` … `Prob064_vector3`):

```bash
bash scripts/download_verilogeval.sh
.venv/bin/verilog-agent eval --dataset verilogeval --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 180 --max-tokens 1536 --repairs 0,2 --limit 64 --out results/cpu/qwen15b_verilogeval64_diff
```

| Dataset | Repair rounds | Functional passed | pass@1 | Synth pass | Repair success |
| --- | ---: | ---: | ---: | ---: | ---: |
| VerilogEval spec-to-rtl (first 64) | 0 | 17/64 | 0.2656 | 57/64 = 0.8906 | n/a |
| VerilogEval spec-to-rtl (first 64) | 2 | 17/64 | 0.2656 | 57/64 = 0.8906 | 0/47 = 0.0000 |

The first 8 of those 64 problems scored 3/8 at both budgets, matching the earlier 1.5B subset result. Two repair rounds did not raise pass@1 for the 1.5B model. Failures were mostly compile errors (procedural assignment to wires, illegal SystemVerilog), invented ports, or functional mismatches. The repair loop ran and recorded structured feedback; the 1.5B model usually repeated the same mistake.

#### Qwen2.5-Coder-3B-Instruct Q4_K_M

Built-in set:

```bash
.venv/bin/verilog-agent eval --dataset builtin --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 240 --max-tokens 1536 --repairs 0,2 --out results/cpu/qwen3b_builtin_diff
```

| Dataset | Repair rounds | Functional passed | pass@1 | Synth pass | Repair success |
| --- | ---: | ---: | ---: | ---: | ---: |
| builtin (8) | 0 | 1/8 | 0.1250 | 5/8 = 0.6250 | n/a |
| builtin (8) | 2 | 3/8 | 0.3750 | 6/8 = 0.7500 | 0/5 = 0.0000 |

On the k = 2 builtin run, `and2`, `prio_enc4`, and `shift4` passed on the first attempt. Repair success was 0. The 1/8 versus 3/8 difference is across two independent runs, not a measured repair gain.

VerilogEval v2 specification-to-RTL, first 32 problems (`Prob001_zero` … `Prob032_vector0`):

```bash
.venv/bin/verilog-agent eval --dataset verilogeval --backend llamacpp --model local-model --base-url http://127.0.0.1:8080/v1 --timeout 240 --max-tokens 1536 --repairs 0,2 --limit 32 --out results/cpu/qwen3b_verilogeval32_diff
```

| Dataset | Repair rounds | Functional passed | pass@1 | Synth pass | Repair success |
| --- | ---: | ---: | ---: | ---: | ---: |
| VerilogEval spec-to-rtl (first 32) | 0 | 8/32 | 0.2500 | 21/32 = 0.6562 | n/a |
| VerilogEval spec-to-rtl (first 32) | 2 | 13/32 | 0.4062 | 26/32 = 0.8125 | 4/23 = 0.1739 |

On the k = 2 run, 9/32 problems passed on the first attempt and four later repairs succeeded: `Prob011_norgate` (2 repair rounds), `Prob013_m2014_q4e`, `Prob020_mt2015_eq2`, and `Prob021_mux256to1v` (1 repair round each). That is the only measured repair gain in these CPU runs.

A comparison table and plot for the CPU runs are in `results/cpu/compare_all/`.

### Earlier first-version CPU numbers

The previous harness, without Yosys or structured diagnostics, measured Qwen2.5-Coder-1.5B-Instruct Q4_K_M at 2/8 on the built-in set and 3/8 on the first 8 VerilogEval problems, with no repair gain. Those raw files remain under `results/local_builtin/` and `results/local_verilogeval_subset/`.

### Not measured

| Experiment | Status | How to run |
| --- | --- | --- |
| Hosted OpenAI-compatible model, built-in set | not measured (no API key in this environment) | `bash scripts/run_openai_eval.sh` after exporting `LLM_API_KEY` or `OPENAI_API_KEY` |
| Hosted model, full VerilogEval (156 problems) | not measured | same script |
| Local 1.5B or 3B, full VerilogEval (156 problems) | not measured | `VE_LIMIT=156 bash scripts/run_cpu_eval.sh` with a running local server |
| RTX 4090 GPU eval, 7B / 14B / DeepSeek-Coder-V2-Lite, full VerilogEval, repairs 0 and 3 | not measured | `bash scripts/run_gpu_eval.sh` on the owner machine |
| FPGA / ASIC place-and-route, timing, area, power | not measured (no board or backend flow here) | out of scope for the current harness |

## Limitations

- Functional pass/fail is simulation against the supplied testbench. Passing is not a proof of correctness for all inputs.
- Verilator is used as a lint checker. Lint warnings are recorded; simulation still decides functional pass@1.
- Yosys 0.33 accepts a subset of SystemVerilog. A module can pass simulation and still fail synthesis, or the reverse.
- The built-in set is small and original to this repository. It is not a substitute for VerilogEval or RTLLM.
- VerilogEval problems come from HDLBits-derived descriptions in the NVIDIA benchmark. Download them; do not treat this repository as a redistribution of that dataset.
- CPU runs used quantized 1.5B and 3B models and VerilogEval subsets (64 and 32 problems). Full 156-problem and GPU scores were not measured here.
- Repair helps only when the model can use the tool feedback. The measured 1.5B runs did not improve with `k = 2`. The 3B VerilogEval-32 run repaired 4 of 23 initially failing problems.
- Network isolation depends on kernel support for `unshare`, Bubblewrap, or Docker. Resource limits and timeouts still apply when those helpers are unavailable.
- Independent budget-0 and budget-*k* runs can disagree on first-sample pass counts.

## Tech Stack

- Python 3.10+ standard library (CLI, HTTP client, JSON/CSV reporting, `resource.setrlimit`)
- pytest
- Icarus Verilog (`iverilog` / `vvp`) for compile and simulation
- Verilator for lint
- Yosys for synthesis checks and cell counts
- OpenAI-compatible Chat Completions HTTP API
- Optional local servers: Ollama, llama.cpp `llama-server`
- Optional isolation helpers: `unshare`, Bubblewrap, Docker
- Optional plot extra: matplotlib (an SVG fallback is built in)
- GNU Make
- GitHub Actions on `ubuntu-latest`

## References

1. Mingjie Liu, Nathaniel Pinckney, Brucek Khailany, and Haoxing Ren. *VerilogEval: Evaluating Large Language Models for Verilog Code Generation*. IEEE/ACM International Conference on Computer-Aided Design (ICCAD), 2023. [https://arxiv.org/abs/2309.07544](https://arxiv.org/abs/2309.07544)
2. Nathaniel Pinckney, Christopher Batten, Mingjie Liu, Haoxing Ren, and Brucek Khailany. *Revisiting VerilogEval: A Year of Improvements in Large-Language Models for Hardware Code Generation*. arXiv:2408.11053, 2024. [https://arxiv.org/abs/2408.11053](https://arxiv.org/abs/2408.11053). The repository README also titles the 2024 note *Revisiting VerilogEval: Newer LLMs, In-Context Learning, and Specification-to-RTL Tasks*. Benchmark repository: [https://github.com/NVlabs/verilog-eval](https://github.com/NVlabs/verilog-eval)
3. Yao Lu, Shang Liu, Qijun Zhang, and Zhiyao Xie. *RTLLM: An Open-Source Benchmark for Design RTL Generation with Large Language Model*. ASP-DAC, 2024. [https://arxiv.org/abs/2308.05345](https://arxiv.org/abs/2308.05345). [https://github.com/hkust-zhiyao/RTLLM](https://github.com/hkust-zhiyao/RTLLM)
4. Noah Shinn, Federico Cassano, Edward Berman, Ashwin Gopinath, Karthik Narasimhan, and Shunyu Yao. *Reflexion: Language Agents with Verbal Reinforcement Learning*. NeurIPS, 2023. [https://arxiv.org/abs/2303.11366](https://arxiv.org/abs/2303.11366)
5. Xinyun Chen, Maxwell Lin, Nathanael Schärli, and Denny Zhou. *Teaching Large Language Models to Self-Debug*. ICLR, 2024. [https://arxiv.org/abs/2304.05128](https://arxiv.org/abs/2304.05128)
6. Claire Xenia Wolf and contributors. *Yosys Open SYnthesis Suite*. [https://yosyshq.net/yosys/](https://yosyshq.net/yosys/), documentation: [https://yosyshq.readthedocs.io/](https://yosyshq.readthedocs.io/)
7. Stephen Williams and contributors. *Icarus Verilog*. [https://github.com/steveicarus/iverilog](https://github.com/steveicarus/iverilog), documentation: [https://steveicarus.github.io/iverilog/](https://steveicarus.github.io/iverilog/)
8. Wilson Snyder and contributors. *Verilator*. [https://www.veripool.org/verilator/](https://www.veripool.org/verilator/), documentation: [https://verilator.org/guide/latest/](https://verilator.org/guide/latest/)
9. Qwen Team. *Qwen2.5-Coder-1.5B-Instruct-GGUF*. [https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF)
10. Qwen Team. *Qwen2.5-Coder-3B-Instruct-GGUF*. [https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF)
11. Qwen Team. *Qwen2.5-Coder Technical Report*. [https://arxiv.org/abs/2409.12186](https://arxiv.org/abs/2409.12186)
12. DeepSeek-AI. *DeepSeek-Coder-V2: Breaking the Barrier of Closed-Source Models in Code Intelligence*. [https://arxiv.org/abs/2406.11931](https://arxiv.org/abs/2406.11931)
13. Georgi Gerganov and contributors. *llama.cpp*. [https://github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
14. Ollama. [https://github.com/ollama/ollama](https://github.com/ollama/ollama)
15. containers/bubblewrap. [https://github.com/containers/bubblewrap](https://github.com/containers/bubblewrap)

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Wenyu Dong.

VerilogEval is a separate MIT-licensed project (Copyright NVIDIA Research Projects). Its license is preserved in the downloaded tree.
