"""Yosys synthesis check: synthesizable yes/no, cell count, construct flags."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from verilog_agent.eda.sandbox import SandboxLimits, run_sandboxed

CELLS_RE = re.compile(r"Number of cells:\s+(\d+)")
NONSYNTH_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"#\s*(\d+|\()"), "delay control (#)"),
    (re.compile(r"\binitial\b"), "initial block"),
    (re.compile(r"\bfinal\b"), "final block"),
    (re.compile(r"\bfork\b"), "fork/join"),
    (re.compile(r"\bforce\b"), "force/release"),
    (re.compile(r"\brelease\b"), "force/release"),
    (re.compile(r"\$display\b"), "simulation system task $display"),
    (re.compile(r"\$finish\b"), "simulation system task $finish"),
    (re.compile(r"\$dumpfile\b"), "VCD dump system task"),
    (re.compile(r"\breal\b"), "real type"),
    (re.compile(r"\bdeassign\b"), "deassign"),
]


@dataclass
class SynthResult:
    available: bool
    synthesizable: bool | None
    cell_count: int | None = None
    flags: list[str] = field(default_factory=list)
    stdout: str = ""
    stderr: str = ""
    command: str = ""
    skipped_reason: str | None = None

    def to_dict(self) -> dict:
        return {
            "available": self.available,
            "synthesizable": self.synthesizable,
            "cell_count": self.cell_count,
            "flags": self.flags,
            "stdout": _truncate_log(self.stdout),
            "stderr": _truncate_log(self.stderr),
            "command": self.command,
            "skipped_reason": self.skipped_reason,
        }

    def feedback_text(self) -> str:
        if not self.available:
            return self.skipped_reason or "Yosys is not available."
        status = "yes" if self.synthesizable else "no"
        parts = [f"synthesizable: {status}"]
        if self.cell_count is not None:
            parts.append(f"cell_count: {self.cell_count}")
        if self.flags:
            parts.append("flags: " + ", ".join(self.flags))
        log = (self.stderr or self.stdout).strip()
        if log and not self.synthesizable:
            parts.append(log[-1200:])
        return "\n".join(parts)


def flag_nonsynth_constructs(hdl: str) -> list[str]:
    flags: list[str] = []
    stripped = _strip_comments(hdl)
    for pattern, label in NONSYNTH_PATTERNS:
        if pattern.search(stripped) and label not in flags:
            flags.append(label)
    return flags


def synthesize(
    *,
    dut_path: Path,
    work_dir: Path,
    top_module: str = "TopModule",
    timeout_s: float = 20.0,
    limits: SandboxLimits | None = None,
) -> SynthResult:
    flags = flag_nonsynth_constructs(dut_path.read_text(encoding="utf-8", errors="replace"))
    if shutil.which("yosys") is None:
        return SynthResult(
            available=False,
            synthesizable=None,
            flags=flags,
            skipped_reason="yosys is not installed",
        )

    script = (
        f"read_verilog -sv {dut_path.name}; "
        f"hierarchy -check -top {top_module}; "
        f"synth -top {top_module}; "
        "stat"
    )
    cmd = ["yosys", "-p", script]
    sandbox_limits = limits or SandboxLimits(timeout_s=timeout_s)
    result = run_sandboxed(cmd, cwd=work_dir, limits=sandbox_limits)
    text = f"{result.stdout}\n{result.stderr}"
    cells = _parse_cells(text)
    synth_ok = (
        (not result.timed_out)
        and (not result.output_capped)
        and result.returncode == 0
        and "ERROR:" not in text
        and cells is not None
    )
    # Flagged constructs stay unsynthesizable even if Yosys drops them and emits a netlist.
    return SynthResult(
        available=True,
        synthesizable=bool(synth_ok and not flags),
        cell_count=cells,
        flags=flags,
        stdout=result.stdout,
        stderr=result.stderr,
        command=" ".join(cmd),
    )


def _parse_cells(text: str) -> int | None:
    matches = CELLS_RE.findall(text)
    if not matches:
        return None
    return int(matches[-1])


def _strip_comments(hdl: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", "", hdl, flags=re.DOTALL)
    return re.sub(r"//.*?$", "", no_block, flags=re.MULTILINE)


def _truncate_log(text: str, limit: int = 4000) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]..."
