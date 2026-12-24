from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def pass_at_1(passed_flags: list[bool]) -> float:
    if not passed_flags:
        return 0.0
    return sum(1 for flag in passed_flags if flag) / len(passed_flags)


def repair_success_rate(rows: list[dict[str, Any]]) -> float | None:
    """Fraction of initially failing problems that later passed."""
    initially_failing = [row for row in rows if not row.get("passed_first")]
    if not initially_failing:
        return None
    fixed = sum(1 for row in initially_failing if row.get("passed"))
    return fixed / len(initially_failing)


def mean(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)
