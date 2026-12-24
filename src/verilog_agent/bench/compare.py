"""Compare evaluation runs and write CSV, Markdown, and a plot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from verilog_agent.bench.report import read_jsonl, write_csv


COMPARE_FIELDS = [
    "run",
    "dataset",
    "backend",
    "model",
    "max_repairs",
    "n_problems",
    "n_passed",
    "pass_at_1",
    "synth_pass_rate",
    "repair_success_rate",
    "avg_prompt_tokens",
    "avg_completion_tokens",
    "avg_latency_s",
    "plumbing_only",
]


def load_run(path: Path) -> dict[str, Any]:
    summary_path = path / "summary.json"
    if not summary_path.is_file():
        raise FileNotFoundError(f"Missing summary.json in {path}")
    payload = json.loads(summary_path.read_text(encoding="utf-8"))
    per_problem = []
    jsonl = path / "per_problem.jsonl"
    if jsonl.is_file():
        per_problem = read_jsonl(jsonl)
    return {"path": str(path), "summary": payload, "per_problem": per_problem}


def comparison_rows(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for run in runs:
        summaries = run["summary"].get("summaries") or []
        plumbing = (run["summary"].get("note") or "").startswith("mock backend")
        for item in summaries:
            backend = item.get("backend") or ""
            rows.append(
                {
                    "run": Path(run["path"]).name,
                    "dataset": item.get("dataset"),
                    "backend": backend,
                    "model": item.get("model") or backend,
                    "max_repairs": item.get("max_repairs"),
                    "n_problems": item.get("n_problems"),
                    "n_passed": item.get("n_passed"),
                    "pass_at_1": item.get("pass_at_1"),
                    "synth_pass_rate": item.get("synth_pass_rate"),
                    "repair_success_rate": item.get("repair_success_rate"),
                    "avg_prompt_tokens": item.get("avg_prompt_tokens"),
                    "avg_completion_tokens": item.get("avg_completion_tokens"),
                    "avg_latency_s": item.get("avg_latency_s"),
                    "plumbing_only": plumbing or backend == "mock",
                }
            )
    return rows


def write_comparison(runs: list[Path], out_dir: Path) -> dict[str, Any]:
    loaded = [load_run(path) for path in runs]
    rows = comparison_rows(loaded)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "comparison.csv", rows, COMPARE_FIELDS)
    markdown = render_markdown(rows)
    (out_dir / "comparison.md").write_text(markdown, encoding="utf-8")
    plot_path = write_plot(rows, out_dir / "comparison.png")
    payload = {
        "runs": [str(p) for p in runs],
        "rows": rows,
        "plot": None if plot_path is None else str(plot_path),
    }
    (out_dir / "comparison.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def render_markdown(rows: list[dict[str, Any]]) -> str:
    lines = [
        "# Model comparison",
        "",
        "Mock rows are pipeline plumbing checks, not model repair scores.",
        "",
        "| Run | Model | Dataset | Repairs | pass@1 | Repair success | Synth pass | Avg tokens | Avg latency s | Plumbing only |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in rows:
        tokens = _fmt_tokens(row.get("avg_prompt_tokens"), row.get("avg_completion_tokens"))
        lines.append(
            "| {run} | {model} | {dataset} | {repairs} | {pass_at_1} | {repair} | {synth} | {tokens} | {lat} | {plumb} |".format(
                run=row.get("run"),
                model=row.get("model"),
                dataset=row.get("dataset"),
                repairs=row.get("max_repairs"),
                pass_at_1=_fmt_rate(row.get("pass_at_1"), row.get("n_passed"), row.get("n_problems")),
                repair=_fmt_optional(row.get("repair_success_rate")),
                synth=_fmt_optional(row.get("synth_pass_rate")),
                tokens=tokens,
                lat=_fmt_optional(row.get("avg_latency_s"), digits=3),
                plumb="yes" if row.get("plumbing_only") else "no",
            )
        )
    lines.append("")
    return "\n".join(lines)


def write_plot(rows: list[dict[str, Any]], path: Path) -> Path | None:
    model_rows = [row for row in rows if not row.get("plumbing_only")]
    if not model_rows:
        model_rows = rows
    labels = [
        f"{row.get('model')}|k={row.get('max_repairs')}"
        for row in model_rows
    ]
    values = [float(row.get("pass_at_1") or 0.0) for row in model_rows]
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(max(6, len(labels) * 0.9), 4))
        ax.bar(range(len(labels)), values, color="#3b6ea5")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha="right")
        ax.set_ylim(0, 1)
        ax.set_ylabel("pass@1")
        ax.set_title("Functional pass@1 by model and repair budget")
        fig.tight_layout()
        fig.savefig(path, dpi=120)
        plt.close(fig)
        return path
    except Exception:
        svg_path = path.with_suffix(".svg")
        svg_path.write_text(_svg_bars(labels, values), encoding="utf-8")
        return svg_path


def _svg_bars(labels: list[str], values: list[float]) -> str:
    width = max(480, 80 * max(1, len(labels)))
    height = 280
    bars = []
    for idx, (label, value) in enumerate(zip(labels, values)):
        x = 40 + idx * 70
        bar_h = int(180 * max(0.0, min(1.0, value)))
        y = 220 - bar_h
        bars.append(f'<rect x="{x}" y="{y}" width="40" height="{bar_h}" fill="#3b6ea5"/>')
        bars.append(
            f'<text x="{x + 20}" y="240" text-anchor="middle" font-size="10">{_escape(label)}</text>'
        )
        bars.append(
            f'<text x="{x + 20}" y="{y - 6}" text-anchor="middle" font-size="10">{value:.2f}</text>'
        )
    body = "\n  ".join(bars)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">\n'
        f'  <text x="16" y="20" font-size="14">pass@1 comparison</text>\n'
        f"  {body}\n"
        f"</svg>\n"
    )


def _fmt_rate(rate: Any, passed: Any, total: Any) -> str:
    if rate is None:
        return ""
    if passed is not None and total is not None:
        return f"{float(rate):.4f} ({passed}/{total})"
    return f"{float(rate):.4f}"


def _fmt_optional(value: Any, digits: int = 4) -> str:
    if value is None or value == "":
        return "n/a"
    return f"{float(value):.{digits}f}"


def _fmt_tokens(prompt: Any, completion: Any) -> str:
    if prompt is None and completion is None:
        return "n/a"
    p = 0.0 if prompt is None else float(prompt)
    c = 0.0 if completion is None else float(completion)
    return f"{p + c:.1f}"


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
