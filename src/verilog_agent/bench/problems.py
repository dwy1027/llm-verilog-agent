from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from pathlib import Path

from verilog_agent.paths import repo_root


@dataclass(frozen=True)
class Problem:
    problem_id: str
    spec: str
    testbench: Path
    module_name: str
    extra_sources: tuple[Path, ...] = ()
    dataset: str = "builtin"
    ref: Path | None = None


def builtin_root() -> Path:
    return repo_root() / "problems" / "builtin"


def verilogeval_root() -> Path:
    return repo_root() / "third_party" / "verilog-eval" / "dataset_spec-to-rtl"


def load_builtin(problem_ids: list[str] | None = None) -> list[Problem]:
    root = builtin_root()
    if not root.is_dir():
        raise FileNotFoundError(f"Builtin problem directory not found: {root}")
    ids = problem_ids or sorted(p.name for p in root.iterdir() if p.is_dir())
    problems: list[Problem] = []
    for pid in ids:
        folder = root / pid
        spec_path = folder / "spec.txt"
        tb_path = folder / "tb.v"
        ref_path = folder / "ref.v"
        if not spec_path.is_file() or not tb_path.is_file():
            raise FileNotFoundError(f"Incomplete builtin problem: {folder}")
        problems.append(
            Problem(
                problem_id=pid,
                spec=spec_path.read_text(encoding="utf-8"),
                testbench=tb_path,
                module_name="TopModule",
                dataset="builtin",
                ref=ref_path if ref_path.is_file() else None,
            )
        )
    return problems


def load_verilogeval(
    problem_ids: list[str] | None = None,
    *,
    limit: int | None = None,
    subset: str | None = None,
) -> list[Problem]:
    root = verilogeval_root()
    if not root.is_dir():
        raise FileNotFoundError(
            "VerilogEval is not downloaded. Run: bash scripts/download_verilogeval.sh"
        )
    listing = root / "problems.txt"
    if listing.is_file():
        ids = [line.strip() for line in listing.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        ids = sorted({p.name[: -len("_prompt.txt")] for p in root.glob("*_prompt.txt")})
    if problem_ids:
        wanted = set(problem_ids)
        ids = [pid for pid in ids if pid in wanted]
    ids = apply_subset(ids, subset)
    if limit is not None:
        ids = ids[:limit]

    problems: list[Problem] = []
    for pid in ids:
        prompt = root / f"{pid}_prompt.txt"
        test = root / f"{pid}_test.sv"
        ref = root / f"{pid}_ref.sv"
        if not prompt.is_file() or not test.is_file() or not ref.is_file():
            raise FileNotFoundError(f"Missing VerilogEval files for {pid}")
        problems.append(
            Problem(
                problem_id=pid,
                spec=prompt.read_text(encoding="utf-8"),
                testbench=test,
                module_name="TopModule",
                extra_sources=(ref,),
                dataset="verilogeval",
                ref=ref,
            )
        )
    return problems


def apply_subset(ids: list[str], subset: str | None) -> list[str]:
    """Filter problem ids.

    Accepted forms:
    - empty / None: unchanged
    - ``first:N``: first N ids
    - ``glob:PATTERN`` or a pattern containing ``*`` / ``?``
    - comma-separated ids
    """
    if not subset:
        return ids
    text = subset.strip()
    if text.startswith("first:"):
        n = int(text.split(":", 1)[1])
        return ids[:n]
    if text.startswith("glob:"):
        pattern = text.split(":", 1)[1]
        return [pid for pid in ids if fnmatch.fnmatch(pid, pattern)]
    if "*" in text or "?" in text:
        return [pid for pid in ids if fnmatch.fnmatch(pid, text)]
    wanted = {part.strip() for part in text.split(",") if part.strip()}
    return [pid for pid in ids if pid in wanted]
