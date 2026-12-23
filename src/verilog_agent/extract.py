"""Extract a Verilog/SystemVerilog module from a model response."""

from __future__ import annotations

import re

FENCE_RE = re.compile(
    r"```(?:verilog|systemverilog|sv|v)?\s*\n(.*?)```",
    re.IGNORECASE | re.DOTALL,
)
MODULE_RE = re.compile(
    r"\bmodule\s+([A-Za-z_][A-Za-z0-9_$]*)\b.*?\bendmodule\b",
    re.IGNORECASE | re.DOTALL,
)


def extract_verilog(text: str, expected_module: str | None = None) -> str | None:
    """Return the most likely HDL module from free-form model text."""
    if not text or not text.strip():
        return None

    candidates: list[str] = []
    for match in FENCE_RE.finditer(text):
        block = match.group(1).strip()
        if MODULE_RE.search(block):
            candidates.append(block)

    if not candidates:
        for match in MODULE_RE.finditer(text):
            candidates.append(match.group(0).strip())

    if not candidates:
        truncated = _truncated_module(text)
        if truncated:
            candidates.append(truncated)

    if not candidates:
        return None

    if expected_module:
        for block in candidates:
            names = [m.group(1) for m in MODULE_RE.finditer(block)]
            if expected_module in names:
                return _normalize(block)

    return _normalize(candidates[0])


def module_name(hdl: str) -> str | None:
    match = MODULE_RE.search(hdl)
    return match.group(1) if match else None


def _truncated_module(text: str) -> str | None:
    """Keep a module that started but never reached endmodule, so compile can fail loudly."""
    match = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_$]*\b.*", text, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    block = match.group(0).strip()
    if "endmodule" in block.lower():
        return None
    return block


def _normalize(hdl: str) -> str:
    cleaned = hdl.strip()
    if not cleaned.endswith("\n"):
        cleaned += "\n"
    return cleaned
