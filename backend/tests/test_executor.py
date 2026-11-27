import base64

import pytest

from app.services.executor import DockerExecutor, LocalSubprocessExecutor, parse_runner_output
from app.services.test_evaluator import TestSpec, evaluate, normalize_output, public_view


def test_parse_runner_output():
    out = base64.b64encode(b"4\n").decode()
    err = base64.b64encode(b"oops").decode()
    rs = parse_runner_output(f"junk\n@@R 000 0 12 {out} \n@@R 001 137 3000  {err}\n")
    assert rs[0].stdout == "4\n" and rs[0].exit_code == 0 and rs[0].time_ms == 12
    assert rs[1].timed_out and rs[1].stderr == "oops"


def test_normalize_output():
    assert normalize_output("4  \r\n\n\n") == "4"


def test_local_executor_runs_python():
    rs = LocalSubprocessExecutor().run("python", "print(int(input()) * 2)", {"a": "21"})
    assert rs[0].stdout.strip() == "42" and rs[0].exit_code == 0


def test_local_executor_timeout():
    rs = LocalSubprocessExecutor().run("python", "while True: pass", {"a": ""})
    assert rs[0].timed_out


def test_evaluate_and_hidden_protection():
    tests = [TestSpec(1, "public", "p", "2", "4"), TestSpec(2, "hidden", "secret-name", "3", "6"),
             TestSpec(3, "hidden", "h2", "x", "0")]
    ev = evaluate("python", "print(int(input())*2)", tests)
    assert ev.passed == 2 and ev.total == 3
    view = public_view(ev.results)
    assert view[0]["input"] == "2"
    for v in view[1:]:
        assert set(v) == {"kind", "name", "passed", "status", "time_ms"}
        assert "secret" not in v["name"]
    assert view[2]["status"] == "runtime_error"


@pytest.mark.docker
def test_docker_sandbox_isolation():
    code = (
        "import sys, socket\n"
        "cmd = sys.stdin.read().strip()\n"
        "if cmd == 'net':\n    socket.create_connection(('1.1.1.1', 80), timeout=2)\n"
        "elif cmd == 'write':\n    open('/etc/pwned', 'w')\n"
        "elif cmd == 'loop':\n    while True: pass\n"
        "print('ok')\n"
    )
    rs = {r.test_key: r for r in DockerExecutor().run("python", code, {"a": "hi", "b": "net", "c": "write", "d": "loop"})}
    assert rs["a"].stdout.strip() == "ok"
    assert rs["b"].exit_code != 0  # no network
    assert rs["c"].exit_code != 0 and "Read-only" in rs["c"].stderr
    assert rs["d"].timed_out
