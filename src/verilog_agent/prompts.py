"""Prompt templates for generation and repair."""

from __future__ import annotations

SYSTEM_PROMPT = """You are a digital hardware engineer. Write synthesizable Verilog.
Rules:
- Output exactly one module that implements the requested interface.
- Use the module name and port list given in the specification. Do not invent extra ports.
- If a signal is assigned inside an always block, declare it as reg (or output reg).
- Use assign for combinational outputs driven by continuous assignment.
- Do not include a testbench, $display, initial blocks for stimulus, or simulation-only code.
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
) -> str:
    return (
        f"The previous `{module_name}` implementation failed verification.\n\n"
        f"Specification:\n{spec.strip()}\n\n"
        f"Previous code:\n```verilog\n{previous_hdl.strip()}\n```\n\n"
        f"Tool feedback:\n{feedback.strip()}\n\n"
        "Fix the module. Return only the corrected module in a ```verilog fenced block."
    )
