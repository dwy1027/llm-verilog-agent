"""Run EDA tools with timeouts, resource limits, and optional isolation."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence


DEFAULT_MEMORY_BYTES = 2 * 1024 * 1024 * 1024
DEFAULT_OUTPUT_BYTES = 256 * 1024
DEFAULT_FILE_BYTES = 32 * 1024 * 1024


@dataclass
class SandboxLimits:
    timeout_s: float = 20.0
    cpu_s: int | None = None
    memory_bytes: int = DEFAULT_MEMORY_BYTES
    max_output_bytes: int = DEFAULT_OUTPUT_BYTES
    max_file_bytes: int = DEFAULT_FILE_BYTES
    isolate_network: bool = True
    runner: str = "auto"  # auto, native, bwrap, docker
    docker_image: str = "llm-verilog-agent-eda:local"


@dataclass
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    output_capped: bool = False
    killed: bool = False
    runner: str = "native"
    command: list[str] = field(default_factory=list)

    @property
    def combined(self) -> str:
        return f"{self.stdout}\n{self.stderr}"


def isolation_tools() -> dict[str, bool]:
    return {
        "bwrap": shutil.which("bwrap") is not None,
        "docker": shutil.which("docker") is not None,
        "unshare": shutil.which("unshare") is not None,
    }


def run_sandboxed(
    cmd: Sequence[str],
    *,
    cwd: Path,
    limits: SandboxLimits | None = None,
    env: Mapping[str, str] | None = None,
) -> SandboxResult:
    """Execute ``cmd`` in ``cwd`` under wall-clock, CPU, memory, and output limits."""
    limits = limits or SandboxLimits()
    cwd = Path(cwd).resolve()
    cwd.mkdir(parents=True, exist_ok=True)
    runner = _select_runner(limits.runner)
    wrapped = _wrap_command(list(cmd), cwd=cwd, limits=limits, runner=runner)
    child_env = _child_env(env)

    cpu_s = limits.cpu_s if limits.cpu_s is not None else max(1, int(limits.timeout_s) + 1)
    launcher = [
        sys.executable,
        "-m",
        "verilog_agent.eda.limit_exec",
        "--cpu",
        str(cpu_s),
        "--memory",
        str(limits.memory_bytes),
        "--fsize",
        str(limits.max_file_bytes),
        "--",
        *wrapped,
    ]

    try:
        proc = subprocess.Popen(
            launcher,
            cwd=str(cwd),
            env=child_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except FileNotFoundError as exc:
        return SandboxResult(
            returncode=127,
            stdout="",
            stderr=str(exc),
            runner=runner,
            command=list(cmd),
        )

    stdout_buf: list[bytes] = []
    stderr_buf: list[bytes] = []
    overflow = threading.Event()
    readers = [
        threading.Thread(
            target=_read_capped,
            args=(proc.stdout, stdout_buf, limits.max_output_bytes, overflow),
            daemon=True,
        ),
        threading.Thread(
            target=_read_capped,
            args=(proc.stderr, stderr_buf, limits.max_output_bytes, overflow),
            daemon=True,
        ),
    ]
    for thread in readers:
        thread.start()

    timed_out = False
    output_capped = False
    killed = False
    deadline = time.monotonic() + limits.timeout_s
    while True:
        if proc.poll() is not None:
            break
        if overflow.is_set():
            output_capped = True
            killed = True
            _kill_group(proc)
            break
        if time.monotonic() >= deadline:
            timed_out = True
            killed = True
            _kill_group(proc)
            break
        time.sleep(0.02)

    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        proc.wait(timeout=2)

    for thread in readers:
        thread.join(timeout=1)

    stdout = _decode(b"".join(stdout_buf))
    stderr = _decode(b"".join(stderr_buf))
    if output_capped:
        note = f"\n...[output exceeded {limits.max_output_bytes} bytes; process killed]..."
        stderr = (stderr + note).strip()
    if timed_out:
        stderr = (stderr + "\ntimeout").strip()

    rc = proc.returncode if proc.returncode is not None else 124
    if timed_out:
        rc = 124
    elif output_capped:
        rc = 125

    return SandboxResult(
        returncode=rc,
        stdout=stdout,
        stderr=stderr,
        timed_out=timed_out,
        output_capped=output_capped,
        killed=killed,
        runner=runner,
        command=list(cmd),
    )


def apply_limits(*, cpu_s: int, memory_bytes: int, file_bytes: int) -> None:
    import resource

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 1))
    if memory_bytes > 0:
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    if file_bytes > 0:
        resource.setrlimit(resource.RLIMIT_FSIZE, (file_bytes, file_bytes))
    # Generated HDL should not open a large number of descriptors.
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
    except (ValueError, OSError):
        pass


def _select_runner(requested: str) -> str:
    tools = isolation_tools()
    if requested == "auto":
        if tools["bwrap"]:
            return "bwrap"
        return "native"
    if requested == "bwrap" and not tools["bwrap"]:
        return "native"
    if requested == "docker" and not tools["docker"]:
        return "native"
    if requested in {"native", "bwrap", "docker"}:
        return requested
    return "native"


def _wrap_command(
    cmd: list[str], *, cwd: Path, limits: SandboxLimits, runner: str
) -> list[str]:
    if runner == "bwrap":
        return _bwrap_command(cmd, cwd=cwd, isolate_network=limits.isolate_network)
    if runner == "docker":
        return _docker_command(
            cmd,
            cwd=cwd,
            image=limits.docker_image,
            isolate_network=limits.isolate_network,
            memory_bytes=limits.memory_bytes,
        )
    if limits.isolate_network and _unshare_net_works():
        return ["unshare", "--net", "--map-root-user", "--", *cmd]
    return cmd


def _bwrap_command(cmd: list[str], *, cwd: Path, isolate_network: bool) -> list[str]:
    args = [
        "bwrap",
        "--die-with-parent",
        "--unshare-pid",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--chdir",
        str(cwd),
        "--bind",
        str(cwd),
        str(cwd),
    ]
    if isolate_network:
        args.append("--unshare-net")
    for path in ("/usr", "/lib", "/lib64", "/bin", "/sbin", "/etc"):
        if Path(path).exists():
            args.extend(["--ro-bind", path, path])
    args.append("--")
    args.extend(cmd)
    return args


def _docker_command(
    cmd: list[str],
    *,
    cwd: Path,
    image: str,
    isolate_network: bool,
    memory_bytes: int,
) -> list[str]:
    args = [
        "docker",
        "run",
        "--rm",
        "--memory",
        str(memory_bytes),
        "--cpus",
        "1",
        "-v",
        f"{cwd}:{cwd}",
        "-w",
        str(cwd),
    ]
    if isolate_network:
        args.extend(["--network", "none"])
    args.append(image)
    args.extend(cmd)
    return args


_UNSHARE_NET_OK: bool | None = None


def _unshare_net_works() -> bool:
    global _UNSHARE_NET_OK
    if _UNSHARE_NET_OK is not None:
        return _UNSHARE_NET_OK
    if shutil.which("unshare") is None:
        _UNSHARE_NET_OK = False
        return False
    try:
        proc = subprocess.run(
            ["unshare", "--net", "--map-root-user", "--", "true"],
            capture_output=True,
            timeout=5,
            check=False,
        )
        _UNSHARE_NET_OK = proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        _UNSHARE_NET_OK = False
    return _UNSHARE_NET_OK


def _child_env(extra: Mapping[str, str] | None) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "http_proxy",
        "https_proxy",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "all_proxy",
        "ftp_proxy",
        "FTP_PROXY",
    ):
        env.pop(key, None)
    env["NO_PROXY"] = "*"
    env["no_proxy"] = "*"
    if extra:
        env.update(extra)
    return env


def _read_capped(stream, buf: list[bytes], cap: int, overflow: threading.Event) -> None:
    if stream is None:
        return
    total = 0
    try:
        while True:
            chunk = stream.read(4096)
            if not chunk:
                break
            if total < cap:
                buf.append(chunk[: cap - total])
            total += len(chunk)
            if total > cap:
                overflow.set()
                break
    except (ValueError, OSError):
        return


def _kill_group(proc: subprocess.Popen) -> None:
    if proc.pid is None:
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass


def _decode(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


