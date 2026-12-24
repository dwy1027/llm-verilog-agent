"""Compile, lint, simulate, and optionally synthesize a candidate Verilog module."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from verilog_agent.eda.diagnostics import build_structured_feedback
from verilog_agent.eda.sandbox import SandboxLimits, isolation_tools, run_sandboxed
from verilog_agent.eda.synth import SynthResult, synthesize

MISMATCH_RE = re.compile(r"Mismatches:\s+(\d+)\s+in\s+(\d+)\s+samples")
TEST_PASS_RE = re.compile(r"\bTEST PASSED\b")
TEST_FAIL_RE = re.compile(r"\bTEST FAILED\b")


@dataclass
class CheckResult:
    passed: bool
    stage: str
    lint_ok: bool | None
    compile_ok: bool
    sim_ok: bool
    mismatches: int | None = None
    samples: int | None = None
    stdout: str = ""
    stderr: str = ""
    feedback: str = ""
    commands: list[str] = field(default_factory=list)
    synth: SynthResult | None = None
    timed_out: bool = False
    output_capped: bool = False
    sandbox_runner: str = "native"

    @property
    def synth_ok(self) -> bool | None:
        if self.synth is None:
            return None
        return self.synth.synthesizable

    @property
    def cell_count(self) -> int | None:
        if self.synth is None:
            return None
        return self.synth.cell_count

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "stage": self.stage,
            "lint_ok": self.lint_ok,
            "compile_ok": self.compile_ok,
            "sim_ok": self.sim_ok,
            "mismatches": self.mismatches,
            "samples": self.samples,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "feedback": self.feedback,
            "commands": self.commands,
            "synth": None if self.synth is None else self.synth.to_dict(),
            "synth_ok": self.synth_ok,
            "cell_count": self.cell_count,
            "timed_out": self.timed_out,
            "output_capped": self.output_capped,
            "sandbox_runner": self.sandbox_runner,
        }


def tools_available() -> dict[str, bool]:
    tools = {
        "iverilog": shutil.which("iverilog") is not None,
        "vvp": shutil.which("vvp") is not None,
        "verilator": shutil.which("verilator") is not None,
        "yosys": shutil.which("yosys") is not None,
    }
    tools.update({f"sandbox_{k}": v for k, v in isolation_tools().items()})
    return tools


def check_design(
    *,
    dut_source: str,
    testbench: Path,
    work_dir: Path,
    extra_sources: list[Path] | None = None,
    top_module: str = "TopModule",
    compile_timeout_s: float = 20.0,
    sim_timeout_s: float = 15.0,
    lint: bool = True,
    synth: bool = True,
    sandbox: SandboxLimits | None = None,
) -> CheckResult:
    work_dir = work_dir.resolve()
    testbench = testbench.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    dut_path = work_dir / "dut.v"
    dut_path.write_text(dut_source, encoding="utf-8")
    tb_copy = work_dir / testbench.name
    shutil.copy2(testbench, tb_copy)

    extra_copies: list[Path] = []
    for src in extra_sources or []:
        src = src.resolve()
        dest = work_dir / src.name
        shutil.copy2(src, dest)
        extra_copies.append(dest)

    commands: list[str] = []
    lint_ok: bool | None = None
    lint_out = ""
    lint_err = ""
    runner_name = "native"
    timed_out = False
    output_capped = False

    compile_limits = sandbox or SandboxLimits(timeout_s=compile_timeout_s)
    sim_limits = sandbox or SandboxLimits(timeout_s=sim_timeout_s)

    if lint and shutil.which("verilator"):
        lint_cmd = [
            "verilator",
            "--lint-only",
            "-Wno-fatal",
            "--top-module",
            top_module,
            str(dut_path.name),
        ]
        commands.append(" ".join(lint_cmd))
        lint_res = run_sandboxed(lint_cmd, cwd=work_dir, limits=compile_limits)
        runner_name = lint_res.runner
        lint_out, lint_err = lint_res.stdout, lint_res.stderr
        lint_text = f"{lint_out}\n{lint_err}"
        lint_ok = (
            (not lint_res.timed_out)
            and (not lint_res.output_capped)
            and lint_res.returncode == 0
            and "%Error" not in lint_text
        )
        timed_out = timed_out or lint_res.timed_out
        output_capped = output_capped or lint_res.output_capped

    sources = [dut_path.name, tb_copy.name, *[p.name for p in extra_copies]]
    vvp_path = work_dir / "sim.vvp"
    compile_cmd = ["iverilog", "-g2012", "-o", vvp_path.name, *sources]
    commands.append(" ".join(compile_cmd))
    compile_res = run_sandboxed(compile_cmd, cwd=work_dir, limits=compile_limits)
    runner_name = compile_res.runner
    compile_out, compile_err = compile_res.stdout, compile_res.stderr
    timed_out = timed_out or compile_res.timed_out
    output_capped = output_capped or compile_res.output_capped
    if (
        compile_res.timed_out
        or compile_res.output_capped
        or compile_res.returncode != 0
        or not vvp_path.is_file()
    ):
        synth_result = _maybe_synth(synth, dut_path, work_dir, top_module, compile_limits)
        feedback = build_structured_feedback(
            dut_source=dut_source,
            work_dir=work_dir,
            compile_text=f"{compile_out}\n{compile_err}" or "Icarus Verilog compile failed.",
            lint_text=f"{lint_out}\n{lint_err}",
            synth_text="" if synth_result is None else synth_result.feedback_text(),
            timed_out=compile_res.timed_out,
            output_capped=compile_res.output_capped,
        )
        return CheckResult(
            passed=False,
            stage="compile",
            lint_ok=lint_ok,
            compile_ok=False,
            sim_ok=False,
            stdout=compile_out,
            stderr=compile_err,
            feedback=feedback,
            commands=commands,
            synth=synth_result,
            timed_out=timed_out,
            output_capped=output_capped,
            sandbox_runner=runner_name,
        )

    sim_cmd = ["vvp", vvp_path.name]
    commands.append(" ".join(sim_cmd))
    sim_res = run_sandboxed(sim_cmd, cwd=work_dir, limits=sim_limits)
    runner_name = sim_res.runner
    sim_out, sim_err = sim_res.stdout, sim_res.stderr
    timed_out = timed_out or sim_res.timed_out
    output_capped = output_capped or sim_res.output_capped
    sim_text = f"{sim_out}\n{sim_err}"
    mismatches, samples = _parse_mismatches(sim_text)
    passed = _simulation_passed(
        sim_text,
        sim_res.returncode,
        sim_res.timed_out or sim_res.output_capped,
        mismatches,
        samples,
    )
    synth_result = _maybe_synth(synth, dut_path, work_dir, top_module, compile_limits)
    stage = "pass" if passed else "simulate"
    feedback = ""
    if not passed:
        feedback = build_structured_feedback(
            dut_source=dut_source,
            work_dir=work_dir,
            compile_text=compile_err,
            lint_text=f"{lint_out}\n{lint_err}",
            sim_text=sim_text,
            synth_text="" if synth_result is None else synth_result.feedback_text(),
            timed_out=sim_res.timed_out,
            output_capped=sim_res.output_capped,
        )
    elif synth_result is not None and synth_result.synthesizable is False:
        feedback = build_structured_feedback(
            dut_source=dut_source,
            work_dir=work_dir,
            lint_text=f"{lint_out}\n{lint_err}",
            synth_text=synth_result.feedback_text(),
        )
    return CheckResult(
        passed=passed,
        stage=stage,
        lint_ok=lint_ok,
        compile_ok=True,
        sim_ok=passed,
        mismatches=mismatches,
        samples=samples,
        stdout=sim_out,
        stderr=sim_err,
        feedback=feedback,
        commands=commands,
        synth=synth_result,
        timed_out=timed_out,
        output_capped=output_capped,
        sandbox_runner=runner_name,
    )


def _maybe_synth(
    enabled: bool,
    dut_path: Path,
    work_dir: Path,
    top_module: str,
    limits: SandboxLimits,
) -> SynthResult | None:
    if not enabled:
        return None
    return synthesize(
        dut_path=dut_path,
        work_dir=work_dir,
        top_module=top_module,
        timeout_s=limits.timeout_s,
        limits=limits,
    )


def _parse_mismatches(text: str) -> tuple[int | None, int | None]:
    match = MISMATCH_RE.search(text)
    if not match:
        return None, None
    return int(match.group(1)), int(match.group(2))


def _simulation_passed(
    text: str,
    returncode: int,
    timed_out: bool,
    mismatches: int | None,
    samples: int | None,
) -> bool:
    if timed_out or "TIMEOUT" in text:
        return False
    if TEST_FAIL_RE.search(text):
        return False
    if mismatches is not None and samples is not None:
        return mismatches == 0 and samples > 0
    if TEST_PASS_RE.search(text) and returncode == 0:
        return True
    return False
