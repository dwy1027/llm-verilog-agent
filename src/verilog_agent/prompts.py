"""Prompt templates for generation and repair."""

from __future__ import annotations

import difflib

SYSTEM_PROMPT = """You are a digital hardware engineer. Write synthesizable Verilog.
Rules:
- Output exactly one module that implements the requested interface.
- Use the module name and port list given in the specification. Do not invent extra ports.
- If a signal is assigned inside an always block, declare it as reg (or output reg).
- Use assign for combinational outputs driven by continuous assignment.
- Do not include a testbench, $display, initial blocks for stimulus, delays, or simulation-only code.
- Keep the module short. Always close it with endmodule.
- Prefer IEEE 1364-2001 / 1364-2005 Verilog that Icarus Verilog can compile with -g2012.
- Reply with a single fenced code block and no extra commentary.
"""


def generation_user_prompt(spec: str, module_name: str) -> str:
    return (
        f"Implement a module named `{module_name}` from this specification.\n\n"
        f"{spec.strip()}\n\n"
        f"Return only the `{module_name}` module in a ```verilog fenced block."
    )


def repair_user_prompt(
    spec: str,
    module_name: str,
    previous_hdl: str,
    feedback: str,
    *,
    previous_diff: str | None = None,
) -> str:
    parts = [
        f"The previous `{module_name}` implementation failed verification.",
        "",
        "Specification:",
        spec.strip(),
        "",
        "Previous code:",
        "```verilog",
        _clip(previous_hdl.strip(), 2500),
        "```",
        "",
        "Structured tool feedback:",
        _clip(feedback.strip() or "(no tool output)", 2500),
    ]
    if previous_diff:
        parts.extend(
            [
                "",
                "Diff versus the earlier attempt:",
                "```diff",
                _clip(previous_diff.strip(), 1200),
                "```",
            ]
        )
    parts.extend(
        [
            "",
            "Fix the module using the diagnostics above. Return only the corrected module in a ```verilog fenced block.",
        ]
    )
    return "\n".join(parts)


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]..."


def unified_hdl_diff(before: str, after: str, *, max_lines: int = 80) -> str:
    diff = list(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile="previous.v",
            tofile="current.v",
            lineterm="",
        )
    )
    if not diff:
        return ""
    if len(diff) > max_lines:
        diff = diff[:max_lines] + ["...[diff truncated]..."]
    return "\n".join(diff)
