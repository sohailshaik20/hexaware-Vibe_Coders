"""Isolated execution of untrusted candidate code.

Candidate code is NEVER run with exec()/eval() inside the FastAPI process.

DockerExecutor (default, EXECUTION_MODE=docker)
    One short-lived container per test run:
      --network none            no internet access
      --read-only               read-only root filesystem
      --tmpfs /tmp (16 MB)      only writable location
      --memory / --memory-swap  memory limit, no swap
      --cpus                    CPU limit
      --pids-limit              fork-bomb protection
      --cap-drop ALL, no-new-privileges, --user 65534 (nobody)
      per-test `timeout -s KILL` + an overall wall-clock timeout (container killed)
    Code and test INPUTS are streamed in through stdin as a tar archive, so nothing
    from the host filesystem is mounted. Expected outputs never enter the container.

LocalSubprocessExecutor (EXECUTION_MODE=local)
    Dev-only fallback when Docker is not installed. Runs code in a separate OS process
    with a timeout (and rlimits on Linux/macOS). It is NOT isolated: the API marks
    results with execution_mode="local-unsafe-dev". Never use it for real candidates.
"""
from __future__ import annotations

import base64
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from dataclasses import dataclass

from ..config import get_settings

LANGUAGES = {
    "python": {"filename": "solution.py", "cmd": "python3 solution.py"},
    "javascript": {"filename": "solution.js", "cmd": "node solution.js"},
}

MAX_STDOUT = 65536
MAX_STDERR = 4096
MAX_CODE_SIZE = 100_000


class ExecutionError(Exception):
    """Raised when the execution infrastructure itself fails (not the candidate's code)."""


@dataclass
class RawResult:
    test_key: str
    exit_code: int
    stdout: str
    stderr: str
    time_ms: int
    timed_out: bool


RUN_SCRIPT = r"""#!/bin/sh
# Executed INSIDE the sandbox container. Runs the solution once per test input.
T="$1"
for f in tests/*.in; do
  n=$(basename "$f" .in)
  s=$(date +%s%N)
  timeout -s KILL "$T" __CMD__ < "$f" > "o_$n" 2> "e_$n"
  c=$?
  e=$(date +%s%N)
  printf '@@R %s %s %s ' "$n" "$c" $(( (e - s) / 1000000 ))
  head -c __MAXOUT__ "o_$n" | base64 -w0
  printf ' '
  head -c __MAXERR__ "e_$n" | base64 -w0
  printf '\n'
  rm -f "o_$n" "e_$n"
done
"""


def _build_tar(language: str, code: str, inputs: dict[str, str]) -> bytes:
    spec = LANGUAGES[language]
    script = (
        RUN_SCRIPT.replace("__CMD__", spec["cmd"])
        .replace("__MAXOUT__", str(MAX_STDOUT))
        .replace("__MAXERR__", str(MAX_STDERR))
    )
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:

        def add(name: str, content: str, mode: int = 0o444):
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = mode
            info.mtime = int(time.time())
            tar.addfile(info, io.BytesIO(data))

        add(spec["filename"], code)
        add("run.sh", script, 0o555)
        for key, text in inputs.items():
            add(f"tests/{key}.in", text if text.endswith("\n") else text + "\n")
    return buf.getvalue()


def parse_runner_output(stdout: str) -> list[RawResult]:
    results: list[RawResult] = []
    for line in stdout.splitlines():
        if not line.startswith("@@R "):
            continue
        parts = line.split(" ")
        # @@R key code ms b64out b64err  (b64 may be empty strings)
        while len(parts) < 6:
            parts.append("")
        _, key, code, ms, b64out, b64err = parts[:6]
        try:
            exit_code = int(code)
        except ValueError:
            exit_code = -1
        out = base64.b64decode(b64out).decode("utf-8", errors="replace") if b64out else ""
        err = base64.b64decode(b64err).decode("utf-8", errors="replace") if b64err else ""
        results.append(
            RawResult(
                test_key=key,
                exit_code=exit_code,
                stdout=out,
                stderr=err,
                time_ms=int(ms) if ms.isdigit() else 0,
                timed_out=exit_code in (124, 137),
            )
        )
    return results


class DockerExecutor:
    mode_name = "docker"

    def __init__(self):
        self.s = get_settings()

    def image_for(self, language: str) -> str:
        return self.s.runner_image_python if language == "python" else self.s.runner_image_javascript

    def run(self, language: str, code: str, inputs: dict[str, str]) -> list[RawResult]:
        if shutil.which(self.s.docker_binary) is None:
            raise ExecutionError(
                "Docker CLI not found. Install Docker Desktop and make sure it is running, "
                "or set EXECUTION_MODE=local for an UNSAFE development-only fallback."
            )
        tar_bytes = _build_tar(language, code, inputs)
        name = f"assess-run-{uuid.uuid4().hex[:12]}"
        per_test = self.s.exec_timeout_seconds
        cmd = [
            self.s.docker_binary, "run", "-i", "--rm", "--name", name,
            "--network", "none",
            "--read-only",
            "--tmpfs", "/tmp:rw,nosuid,size=16m,mode=1777",
            "--memory", f"{self.s.exec_memory_mb}m",
            "--memory-swap", f"{self.s.exec_memory_mb}m",
            "--cpus", str(self.s.exec_cpus),
            "--pids-limit", str(self.s.exec_pids_limit),
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "65534:65534",
            "--workdir", "/tmp",
            "-e", "HOME=/tmp",
            self.image_for(language),
            "sh", "-c", f"mkdir -p /tmp/w && cd /tmp/w && tar -x -f - && sh run.sh {per_test}",
        ]
        overall = per_test * max(1, len(inputs)) + 20
        try:
            proc = subprocess.run(cmd, input=tar_bytes, capture_output=True, timeout=overall)
        except subprocess.TimeoutExpired:
            subprocess.run([self.s.docker_binary, "kill", name], capture_output=True)
            raise ExecutionError("Execution exceeded the overall time limit and was terminated.")
        stdout = proc.stdout.decode("utf-8", errors="replace")
        results = parse_runner_output(stdout)
        if not results and inputs:
            err = proc.stderr.decode("utf-8", errors="replace")[-800:]
            raise ExecutionError(
                f"Sandbox container failed to run (exit {proc.returncode}). "
                f"Is Docker running and is image '{self.image_for(language)}' available? Details: {err}"
            )
        return results


class LocalSubprocessExecutor:
    """UNSAFE development fallback. Separate process + timeout, no real isolation."""

    mode_name = "local-unsafe-dev"

    def __init__(self):
        self.s = get_settings()

    def _command(self, language: str, path: str) -> list[str]:
        if language == "python":
            return [sys.executable, "-I", path]
        node = shutil.which("node")
        if not node:
            raise ExecutionError("Node.js is not installed, cannot run JavaScript in local mode.")
        return [node, path]

    def run(self, language: str, code: str, inputs: dict[str, str]) -> list[RawResult]:
        spec = LANGUAGES[language]
        results: list[RawResult] = []
        with tempfile.TemporaryDirectory(prefix="assess_") as tmp:
            path = os.path.join(tmp, spec["filename"])
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(code)
            preexec = None
            if os.name == "posix":
                import resource

                mem = self.s.exec_memory_mb * 1024 * 1024

                def preexec():  # noqa: F811
                    resource.setrlimit(resource.RLIMIT_AS, (mem * 4, mem * 4))
                    resource.setrlimit(resource.RLIMIT_CPU, (int(self.s.exec_timeout_seconds) + 1,) * 2)

            env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
            for key, text in inputs.items():
                start = time.perf_counter()
                try:
                    p = subprocess.run(
                        self._command(language, path),
                        input=(text if text.endswith("\n") else text + "\n").encode(),
                        capture_output=True,
                        timeout=self.s.exec_timeout_seconds,
                        cwd=tmp,
                        env=env,
                        preexec_fn=preexec,
                    )
                    results.append(
                        RawResult(
                            key, p.returncode,
                            p.stdout[:MAX_STDOUT].decode("utf-8", "replace"),
                            p.stderr[:MAX_STDERR].decode("utf-8", "replace"),
                            int((time.perf_counter() - start) * 1000), False,
                        )
                    )
                except subprocess.TimeoutExpired:
                    results.append(RawResult(key, 137, "", "Time limit exceeded", int(self.s.exec_timeout_seconds * 1000), True))
        return results


def get_executor():
    mode = get_settings().execution_mode.lower().strip()
    if mode == "local":
        return LocalSubprocessExecutor()
    return DockerExecutor()


def validate_code(language: str, code: str) -> None:
    if language not in LANGUAGES:
        raise ExecutionError(f"Unsupported language: {language}")
    if len(code) > MAX_CODE_SIZE:
        raise ExecutionError("Code is too large (max 100 KB).")
    if not code.strip():
        raise ExecutionError("Code is empty.")
