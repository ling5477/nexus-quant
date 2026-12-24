"""跨进程验证独立命令，守卫仅记录 Python 审计事件和显式路径探测。"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


GUARD = r"""
import os, sys
log = open(os.environ["PROBE_LOG"], "a", encoding="utf8")

def note(tag):
    print(tag, file=log, flush=True)

def path_check(value):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return
    name = os.fsdecode(value).replace("\\", "/").lower()
    if any(item in name for item in ("private-sentinel", "registration.json", "exposure-register.json",
                                     "nq-v108-", "data-manifest.json", "day-index.json", "/exposure/", "/normalized/",
                                     "/artifacts/", "preflight.json")) or (
            name.endswith(".csv") and not name.endswith("/pairs.csv")):
        note("blocked-path")
        raise PermissionError("guard")
    if name.endswith("/workspace.json") or name.endswith("/pairs.csv"):
        note(name.split("/")[-1])

def watch(event, args):
    if event.startswith("socket.") or event == "subprocess.Popen":
        note("blocked-network-or-process")
        raise PermissionError("guard")
    if event in ("open", "os.listdir", "os.scandir", "os.mkdir", "os.remove", "os.rmdir", "os.rename"):
        path_check(args[0])
        if event == "os.rename":
            path_check(args[1])

def observe(func):
    def wrapped(path, *args, **kw):
        path_check(path)
        return func(path, *args, **kw)
    return wrapped

os.stat = observe(os.stat)
os.lstat = observe(os.lstat)
sys.addaudithook(watch)
note("active")
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root):
    return {p.relative_to(root).as_posix(): sha(p) if p.is_file() else None for p in root.rglob("*")}


@pytest.fixture(scope="module")
def execute(tmp_path_factory):
    base = tmp_path_factory.mktemp("probe")
    code = base / "code"
    code.mkdir()
    (code / "sitecustomize.py").write_text(GUARD, encoding="utf8")
    empty = base / "empty"
    empty.mkdir()
    log = base / "events.txt"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONNOUSERSITE="1",
               PYTHONPATH=os.pathsep.join((str(code), str(Path(__file__).resolve().parents[1] / "src"))),
               PROBE_LOG=str(log))
    sentinel = base / "private-sentinel"
    sentinel.write_text("guard sample")
    for probe, tag in (
        ("open('../private-sentinel')", "blocked-path"),
        ("import os;os.stat('../private-sentinel')", "blocked-path"),
        ("import os;os.lstat('../private-sentinel')", "blocked-path"),
        ("import socket;socket.socket()", "blocked-network-or-process"),
    ):
        log.write_text("")
        result = subprocess.run([sys.executable, "-c", probe], cwd=empty, env=env, capture_output=True, timeout=30)
        assert result.returncode == 1 and tag in log.read_text()
        print("calibration", probe, tag)
    assert not list(empty.iterdir())

    def run(args, code=0, status=None, reasons=None):
        log.write_text("")
        p = subprocess.run([sys.executable, "-m", "nq_research", "workbench", *args], cwd=empty, env=env,
                           capture_output=True, encoding="utf8", timeout=60)
        events = log.read_text().splitlines()
        assert "active" in events and not any(e.startswith("blocked") for e in events)
        assert p.returncode == code and len(p.stdout.splitlines()) == 1, (args, p.returncode, p.stderr)
        assert "private-sentinel" not in p.stdout + p.stderr and str(base) not in p.stdout + p.stderr
        reply = json.loads(p.stdout)
        assert set(reply) == {"schemaVersion", "operation", "status", "reasonCodes",
                              "sourceKind", "hashes", "outputs", "result"}
        assert reply["schemaVersion"] == "workbench-response.v1"
        if code in (1, 2):
            assert reply["status"] == ("CLI_USAGE_ERROR" if code == 2 else "FAILED")
            assert reply["sourceKind"] in ("UNKNOWN", "SYNTHETIC_ONLY")
            assert reply["reasonCodes"] and not reply["outputs"] and not reply["hashes"] and not reply["result"]
        elif status != "HELP":
            assert not p.stderr and "workspace.json" in events
            assert reply["operation"] == ".".join(args[:2]) and reply["sourceKind"] == "SYNTHETIC_ONLY"
            assert reply["status"] == status and reply["reasonCodes"] == (reasons or [])
            if status in ("FEASIBLE", "INSUFFICIENT_EVIDENCE", "METHOD_NOT_APPLICABLE", "VERIFIED"):
                assert "pairs.csv" in events
        with (base / "responses.jsonl").open("a", encoding="utf8") as out:
            row = dict(args=args, code=p.returncode, reply=reply, events={key: events.count(key) for key in set(events)})
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        return reply

    return empty, run


def test_usage_and_denials(execute):
    empty, run = execute
    assert "init-synthetic" in run(["workspace", "--help"], status="HELP")["result"]["usage"]
    for args in (
        "workspace init-synthetic", "workspace init-synthetic --workspace s --workspace=private-sentinel",
        "workspace init-synthetic --workspace s --registration private-sentinel",
        "workspace init-synthetic --workspace s --exposure private-sentinel",
        "workspace init-synthetic --workspace s --parent-protocol private-sentinel",
        "workspace init --workspace s", "workspace init --workspace s --registration private-sentinel",
        "protocol prepare --workspace s --template daily-paired --example iid",
        "design feasibility --workspace s --example iid --sample-manifest private-sentinel",
        "design requirements --workspace s --input private-sentinel",
    ):
        run(args.split(), 2)
    assert not (empty / "s").exists()
    run(["workspace", "init", "--workspace", "s", "--registration", "private-sentinel",
         "--exposure", "private-sentinel"], 1)
    run(["workspace", "init-synthetic", "--workspace", "s"], 0, "INITIALIZED")
    before = snapshot(empty / "s")
    for args in ("protocol prepare --workspace s --template daily-paired", "corpus slice --workspace s --symbol BTC-USDT",
                 "workspace init-synthetic --workspace s", "workspace init-synthetic --workspace s/inputs/nested"):
        run(args.split(), 1)
    assert before == snapshot(empty / "s")
    # 旧 schema 缺少双暴露时必须先拒绝，不能循伪造的注册路径外读或降级为演练。
    meta = empty / "s/workspace.json"
    raw = meta.read_bytes().replace(b"research-synthetic-workspace.v1", b"research-workspace.v1")
    meta.write_bytes(raw)
    run(["protocol", "prepare", "--workspace", "s", "--example", "iid"], 1)
    run(["evidence", "verify", "--workspace", "s"], 1)


@pytest.mark.parametrize("case,code,verdict,reasons", [
    ("iid", 0, "FEASIBLE", []),
    ("constant", 3, "INSUFFICIENT_EVIDENCE", ["ZERO_VARIANCE"]),
    ("overlap", 4, "METHOD_NOT_APPLICABLE", ["UNSUPPORTED_TIME_STRUCTURE"]),
])
def test_empty_directory_lifecycle(execute, case, code, verdict, reasons):
    empty, run = execute
    root = empty / case
    root.mkdir()
    path = root / "s"
    args = ["--workspace", case + "/s"]
    operations = [
        (["workspace", "init-synthetic", *args], 0, "INITIALIZED", []),
        (["protocol", "prepare", *args, "--example", case], 0, "PREPARED", []),
        (["protocol", "freeze", *args], 0, "FROZEN", []),
        (["design", "requirements", *args], 0, "DESIGN_READY", []),
        (["design", "feasibility", *args, "--example", case], code, verdict, reasons),
        (["disposition", "record", *args, "--decision", "CLOSE_SYNTHETIC"], 0, "RECORDED", []),
    ]
    replies = []
    previous = None
    for n, command in enumerate(operations, 1):
        if n == 5:
            before = snapshot(path)
            for filename in ("../private-sentinel/source.json", "../preflight.json"):
                run(["design", "feasibility", *args, "--sample-manifest", filename], 1)
            run(["corpus", "slice", *args, "--symbol", "BTC-USDT"], 1)
            assert snapshot(path) == before
        answer = run(*command)
        replies.append(answer["result"])
        receipt = f"evidence/{n:04}.json"
        record = json.loads((path / receipt).read_bytes())
        assert record["previousSha256"] == previous and record["number"] == n
        assert record["operation"] == answer["operation"]
        assert record.pop("receiptSha256") == answer["hashes"]["receiptSha256"]
        body = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        assert hashlib.sha256(body).hexdigest() == answer["hashes"]["receiptSha256"]
        assert set(answer["outputs"]) == {*record["outputs"], receipt}
        for name, value in record["outputs"].items():
            assert sha(path / name) == value
        previous = sha(path / receipt)
        assert answer["hashes"]["evidenceHeadSha256"] == previous
    init, _, frozen, plan, observed, closed = replies
    assert not list((path / "inputs").iterdir()) and len(list((path / "evidence").iterdir())) == 6
    assert plan["tradingAuthorization"] is observed["tradingAuthorization"] is False
    assert observed["explanation"] and "explanation" not in json.loads((path / "runs/feasibility/result.json").read_bytes())
    anchor = root / "head.txt"
    anchor.write_text(previous)
    before = snapshot(path)
    for mode in ("BYTE_AND_REFERENCE_CLOSURE", "SYNTHETIC_RECOMPUTED", "BYTE_AND_REFERENCE_CLOSURE"):
        extra = ["--recompute"] if mode == "SYNTHETIC_RECOMPUTED" else []
        answer = run(["evidence", "verify", *args, *extra], 0, "VERIFIED")
        info = answer["result"]
        assert info["verification"] == mode and info["operations"] == 6 and answer["outputs"] == []
        assert info["workspaceId"] == init["workspaceId"] and info["protocolId"] == frozen["protocolId"]
        assert info["resultHashes"] == dict(requirements=plan["resultSha256"], feasibility=observed["resultSha256"])
        assert info["dispositionSha256"] == closed["dispositionSha256"]
        assert info["evidenceHeadSha256"] == anchor.read_text() != closed["receiptSha256"]
        assert snapshot(path) == before
    print(case, verdict, reasons, previous)
