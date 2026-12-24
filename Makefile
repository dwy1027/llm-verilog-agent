PYTHON ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
PIP := $(BIN)/pip
PY := $(BIN)/python
AGENT := $(BIN)/verilog-agent

.PHONY: venv install test demo tools download-verilogeval eval-mock eval-oracle eval-local eval-openai eval-cpu eval-gpu compare clean

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -e ".[dev]"

install: venv

test: venv
	$(PY) -m pytest -q

tools: venv
	$(AGENT) tools

demo: venv
	$(AGENT) demo --backend mock --mock-mode repair --out work/demo

download-verilogeval:
	bash scripts/download_verilogeval.sh

eval-mock: venv
	$(AGENT) eval --dataset builtin --backend mock --mock-mode repair --repairs 0,2 --out results/mock_builtin

eval-oracle: venv
	$(AGENT) eval --dataset builtin --backend mock --mock-mode oracle --repairs 0 --out results/oracle_builtin

eval-local: venv
	bash scripts/run_local_eval.sh

eval-openai: venv
	bash scripts/run_openai_eval.sh

eval-cpu: venv
	bash scripts/run_cpu_eval.sh

eval-gpu: venv
	bash scripts/run_gpu_eval.sh

compare: venv
	bash scripts/compare_models.sh

clean:
	rm -rf $(VENV) work .pytest_cache src/*.egg-info
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
