"""Apply resource limits, then exec the requested command."""

from __future__ import annotations

import argparse
import os
import sys

from verilog_agent.eda.sandbox import apply_limits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="verilog_agent.eda.limit_exec")
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--memory", type=int, required=True)
    parser.add_argument("--fsize", type=int, required=True)
    parser.add_argument("cmd", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    cmd = list(args.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print("missing command", file=sys.stderr)
        return 2
    apply_limits(cpu_s=args.cpu, memory_bytes=args.memory, file_bytes=args.fsize)
    os.execvp(cmd[0], cmd)
    return 127


if __name__ == "__main__":
    sys.exit(main())
