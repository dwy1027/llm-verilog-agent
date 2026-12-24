"""Turn raw EDA tool output into truncated, structured repair feedback."""

from __future__ import annotations

import re
from pathlib import Path

from verilog_agent.eda.vcd import first_mismatch_snapshot

IVERILOG_LOC_RE = re.compile(
    r"^(?P<file>[^:\s]+):(?P<line>\d+):\s*(?P<msg>.*)$"
)
VERILATOR_LOC_RE = re.compile(
    r"^%(?P<kind>Error|Warning)(?:-(?P<code>[A-Z0-9_]+))?:\s*"
    r"(?:(?P<file>[^:]+):(?P<line>\d+):(?:(?P<col>\d+):)?\s*)?(?P<msg>.*)$"
)
MISMATCH_LINE_RE = re.compile(r"mismatch", re.IGNORECASE)
HINT_RE = re.compile(
    r"Hint: Output '(?P<signal>[^']+)' has (?P<count>\d+) mismatches\."
    r"(?: First mismatch occurred at time (?P<time>\d+)\.)?"
)
TOTAL_HINT_RE = re.compile(
    r"Hint: Total mismatched samples is (?P<errors>\d+) out of (?P<samples>\d+) samples"
)
MAX_FEEDBACK_CHARS = 2800
MAX_MISMATCH_LINES = 6
CONTEXT_RADIUS = 2


def build_structured_feedback(
    *,
    dut_source: str,
    work_dir: Path,
    compile_text: str = "",
    lint_text: str = "",
    sim_text: str = "",
    synth_text: str = "",
    extract_error: str | None = None,
    timed_out: bool = False,
    output_capped: bool = False,
) -> str:
    sections: list[str] = []
    if extract_error:
        sections.append("## Extraction\n" + extract_error.strip())

    compile_section = _compile_section(compile_text, dut_source)
    if compile_section:
        sections.append(compile_section)

    lint_section = _lint_section(lint_text, dut_source)
    if lint_section:
        sections.append(lint_section)

    func_section = _functional_section(sim_text, work_dir, timed_out, output_capped)
    if func_section:
        sections.append(func_section)

    if synth_text.strip():
        sections.append("## Synthesis\n" + _truncate(synth_text.strip(), 1200))

    text = "\n\n".join(sections).strip()
    return _truncate(text, MAX_FEEDBACK_CHARS)


def line_context(source: str, line_no: int, radius: int = CONTEXT_RADIUS) -> str:
    lines = source.splitlines()
    if line_no < 1 or line_no > len(lines):
        return ""
    start = max(1, line_no - radius)
    end = min(len(lines), line_no + radius)
    rendered = []
    for idx in range(start, end + 1):
        mark = ">" if idx == line_no else " "
        rendered.append(f"{mark} {idx:4d} | {lines[idx - 1]}")
    return "\n".join(rendered)


def _compile_section(text: str, dut_source: str) -> str:
    if not text.strip():
        return ""
    entries: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        line = raw.rstrip()
        match = IVERILOG_LOC_RE.match(line)
        if not match:
            if "error" in line.lower() or "syntax" in line.lower():
                if line not in seen:
                    entries.append(line)
                    seen.add(line)
            continue
        key = line
        if key in seen:
            continue
        seen.add(key)
        block = line
        ctx = line_context(dut_source, int(match.group("line")))
        if ctx:
            block += "\n" + ctx
        entries.append(block)
        if len(entries) >= 8:
            break
    if not entries:
        snippet = _truncate(text.strip(), 1500)
        return "## Compile errors\n" + snippet if snippet else ""
    return "## Compile errors\n" + "\n\n".join(entries)


def _lint_section(text: str, dut_source: str) -> str:
    if not text.strip():
        return ""
    entries: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        match = VERILATOR_LOC_RE.match(line)
        if not match:
            continue
        block = line
        if match.group("line"):
            ctx = line_context(dut_source, int(match.group("line")))
            if ctx:
                block += "\n" + ctx
        entries.append(block)
        if len(entries) >= 8:
            break
    if not entries:
        return ""
    return "## Lint\n" + "\n\n".join(entries)


def _functional_section(
    sim_text: str,
    work_dir: Path,
    timed_out: bool,
    output_capped: bool,
) -> str:
    lines: list[str] = []
    if timed_out:
        lines.append("Simulation timed out.")
    if output_capped:
        lines.append("Simulation output exceeded the sandbox cap and was killed.")

    mismatch_lines = [
        raw.strip()
        for raw in sim_text.splitlines()
        if MISMATCH_LINE_RE.search(raw) and not raw.strip().startswith("Mismatches:")
    ]
    hints = []
    for raw in sim_text.splitlines():
        hint = HINT_RE.search(raw)
        if hint:
            piece = f"output {hint.group('signal')}: {hint.group('count')} mismatches"
            if hint.group("time"):
                piece += f", first at time {hint.group('time')}"
            hints.append(piece)
        total = TOTAL_HINT_RE.search(raw)
        if total:
            hints.append(
                f"total mismatched samples: {total.group('errors')} / {total.group('samples')}"
            )

    if mismatch_lines:
        lines.append("First mismatch lines (inputs, expected vs got when printed):")
        lines.extend(f"  {item}" for item in mismatch_lines[:MAX_MISMATCH_LINES])
    if hints:
        lines.append("Testbench hints:")
        lines.extend(f"  {item}" for item in hints[:8])

    snapshot = first_mismatch_snapshot(work_dir / "wave.vcd")
    if snapshot:
        pairs = [f"{k}={v}" for k, v in snapshot.items()]
        lines.append("First mismatching VCD sample:")
        lines.append("  " + ", ".join(pairs))
        expected_got = _expected_vs_got(snapshot)
        if expected_got:
            lines.append("  expected vs got:")
            lines.extend(f"    {item}" for item in expected_got)

    summary = [
        raw.strip()
        for raw in sim_text.splitlines()
        if raw.strip().startswith("Mismatches:") or "TEST FAILED" in raw or raw.strip() == "TIMEOUT"
    ]
    if summary:
        lines.append("Summary:")
        lines.extend(f"  {item}" for item in summary[:4])

    if not lines:
        snippet = _truncate(sim_text.strip(), 1500)
        if snippet:
            lines.append(snippet)
    if not lines:
        return ""
    return "## Functional failure\n" + "\n".join(lines)


def _expected_vs_got(snapshot: dict[str, str]) -> list[str]:
    rows = []
    refs = {k[:-4]: v for k, v in snapshot.items() if k.endswith("_ref")}
    duts = {k[:-4]: v for k, v in snapshot.items() if k.endswith("_dut")}
    for name in sorted(set(refs) | set(duts)):
        rows.append(f"{name}: expected {refs.get(name, '?')} got {duts.get(name, '?')}")
    return rows


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]..."
