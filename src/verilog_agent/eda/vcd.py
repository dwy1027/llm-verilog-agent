"""Minimal VCD reader used to recover the first mismatching sample."""

from __future__ import annotations

from pathlib import Path


def first_mismatch_snapshot(
    vcd_path: Path,
    *,
    max_signals: int = 16,
) -> dict[str, str] | None:
    """Return signal values at the first time ``tb_mismatch`` is high, if present."""
    if not vcd_path.is_file():
        return None
    try:
        text = vcd_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return snapshot_from_vcd(text, max_signals=max_signals)


def snapshot_from_vcd(text: str, *, max_signals: int = 16) -> dict[str, str] | None:
    id_to_name: dict[str, str] = {}
    values: dict[str, str] = {}
    time = 0
    in_defs = True
    mismatch_ids: set[str] = set()
    pending_mismatch = False

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if in_defs:
            if line.startswith("$var"):
                parts = line.split()
                # $var wire 1 ! clk $end
                if len(parts) >= 5:
                    ident = parts[3]
                    name = parts[4]
                    id_to_name[ident] = name
                    if name == "tb_mismatch":
                        mismatch_ids.add(ident)
            elif line.startswith("$enddefinitions"):
                in_defs = False
            continue

        if line.startswith("#"):
            if pending_mismatch:
                return _format_snapshot(time, values, id_to_name, max_signals)
            try:
                time = int(line[1:])
            except ValueError:
                continue
            pending_mismatch = _mismatch_high(values, mismatch_ids)
            continue

        ident, value = _parse_value_change(line)
        if ident is None:
            continue
        values[ident] = value
        if ident in mismatch_ids and _is_high(value):
            pending_mismatch = True

    if pending_mismatch or _mismatch_high(values, mismatch_ids):
        return _format_snapshot(time, values, id_to_name, max_signals)
    return None


def _parse_value_change(line: str) -> tuple[str | None, str]:
    if line[0] in "01xXzZ" and len(line) >= 2:
        return line[1:], line[0]
    if line[0] in "bBrR":
        parts = line.split()
        if len(parts) == 2:
            return parts[1], parts[0][1:]
    return None, ""


def _mismatch_high(values: dict[str, str], mismatch_ids: set[str]) -> bool:
    return any(_is_high(values.get(ident, "0")) for ident in mismatch_ids)


def _is_high(value: str) -> bool:
    if value in {"1", "1.0"}:
        return True
    bits = value[1:] if value[:1] in {"b", "B"} else value
    return bits != "" and set(bits) <= {"0", "1"} and bits.endswith("1") and "1" in bits


def _format_snapshot(
    time: int,
    values: dict[str, str],
    id_to_name: dict[str, str],
    max_signals: int,
) -> dict[str, str]:
    named: dict[str, str] = {"time": str(time)}
    preferred: list[tuple[str, str]] = []
    others: list[tuple[str, str]] = []
    for ident, name in id_to_name.items():
        if ident not in values:
            continue
        item = (name, values[ident])
        if name.endswith("_ref") or name.endswith("_dut") or name in {"tb_mismatch", "clk"}:
            preferred.append(item)
        else:
            others.append(item)
    for name, value in preferred + others:
        if name in named:
            continue
        named[name] = value
        if len(named) >= max_signals + 1:
            break
    return named
