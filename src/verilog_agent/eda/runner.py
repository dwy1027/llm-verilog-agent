"""Compile, lint, and simulate a candidate Verilog module."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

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
        }


def tools_available() -> dict[str, bool]:
    return {
        "iverilog": shutil.which("iverilog") is not None,
        "vvp": shutil.which("vvp") is not None,
        "verilator": shutil.which("verilator") is not None,
    }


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

    if lint and shutil.which("verilator"):
        lint_cmd = [
            "verilator",
            "--lint-only",
            "-Wno-fatal",
            "--top-module",
            top_module,
            str(dut_path),
        ]
        commands.append(" ".join(lint_cmd))
        lint_rc, lint_out, lint_err, lint_timeout = _run(
            lint_cmd, cwd=work_dir, timeout=compile_timeout_s
        )
        lint_text = f"{lint_out}\n{lint_err}"
        lint_ok = (not lint_timeout) and lint_rc == 0 and "%Error" not in lint_text

    sources = [str(dut_path), str(tb_copy), *[str(p) for p in extra_copies]]
    vvp_path = work_dir / "sim.vvp"
    compile_cmd = ["iverilog", "-g2012", "-o", str(vvp_path), *sources]
    commands.append(" ".join(compile_cmd))
    compile_rc, compile_out, compile_err, compile_timeout = _run(
        compile_cmd, cwd=work_dir, timeout=compile_timeout_s
    )
    if compile_timeout or compile_rc != 0 or not vvp_path.is_file():
        feedback = _join_feedback(
            lint_err or lint_out,
            compile_err or compile_out or "Icarus Verilog compile failed.",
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
        )

    sim_cmd = ["vvp", str(vvp_path)]
    commands.append(" ".join(sim_cmd))
    sim_rc, sim_out, sim_err, sim_timeout = _run(
        sim_cmd, cwd=work_dir, timeout=sim_timeout_s
    )
    sim_text = f"{sim_out}\n{sim_err}"
    mismatches, samples = _parse_mismatches(sim_text)
    passed = _simulation_passed(sim_text, sim_rc, sim_timeout, mismatches, samples)
    stage = "pass" if passed else "simulate"
    feedback = ""
    if not passed:
        feedback = _join_feedback(
            lint_err or lint_out,
            compile_err,
            sim_out,
            sim_err,
            "Simulation timed out." if sim_timeout else "",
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
    )


def _run(
    cmd: list[str], *, cwd: Path, timeout: float
) -> tuple[int, str, str, bool]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, stdout, stderr or "timeout", True
    except FileNotFoundError as exc:
        return 127, "", str(exc), False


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


def _join_feedback(*parts: str) -> str:
    chunks = [p.strip() for p in parts if p and p.strip()]
    text = "\n\n".join(chunks)
    if len(text) > 6000:
        return text[:6000] + "\n...[truncated]..."
    return text
