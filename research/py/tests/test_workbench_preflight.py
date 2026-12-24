"""真实 CLI 验证独立事前设计，数值对照不依赖工作台的计算路径。"""

import errno
import io
import json
import math
import multiprocessing
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from statistics import NormalDist
from types import SimpleNamespace

import pytest

from nq_research.cli import main
from nq_research.workbench import design, evidence, examples, preflight, protocol, workspace


def hypothesis():
    return dict(
        schemaVersion="research-design-input.v1",
        hypothesis="在相同费用口径下，候选规则相对基准的平均日净差高于一个基点",
        primaryEndpoint="按 UTC 日期配对的候选减基准日净差",
        unit="bp/day",
        assumptionBasis="方法演示，波动尺度和设计效应均为事前假设",
        design=dict(
            minimumEffect="1",
            alternative="4",
            assumedSigma="20",
            sigmaFloor="10",
            assumedDesignEffect="1",
            alpha="0.05",
            power="0.9",
        ),
        budget={"comparisons": 2},
        availableCalendarPairs=729,
    )


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def cli(root, *args, code=0, audit=None):
    src = Path(__file__).resolve().parents[1] / "src"
    paths = [str(src)] if audit is None else [str(audit), str(src)]
    run = subprocess.run(
        [sys.executable, "-m", "nq_research", "workbench", *args],
        cwd=root,
        env=dict(os.environ, PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1"),
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )
    assert run.returncode == code, (run.stdout, run.stderr)
    assert bool(run.stderr) == (code in (1, 2))
    assert len(run.stdout.splitlines()) == 1
    answer = json.loads(run.stdout)
    assert answer["schemaVersion"] == "workbench-response.v1"
    assert str(root) not in json.dumps(answer, ensure_ascii=False).replace("\\\\", "\\") + run.stderr
    if "preflight" in args[1]:
        assert answer["sourceKind"] == "ASSUMPTION_ONLY"
    return answer


def calculate(root, data, code=0, out="run", audit=None):
    (root / "input.json").write_bytes(encode(data))
    answer = cli(root, "design", "preflight", "--input", "input.json", "--out", out, code=code, audit=audit)
    assert answer["outputs"] == ["preflight.json"]
    result = answer["result"]
    assert answer["status"] == result["status"] == ("DESIGN_READY" if code == 0 else "INSUFFICIENT_EVIDENCE")
    assert answer["reasonCodes"] == result["reasonCodes"] == ([] if code == 0 else ["CALENDAR_CAPACITY"])
    assert result["mode"] == "PRE_DATA_DESIGN" and result["estimateSource"] == "ASSUMPTION"
    assert result["tradingAuthorization"] is False
    assert all(data[k] not in str(answer) for k in ("hypothesis", "primaryEndpoint", "assumptionBasis"))
    raw = (root / out / "preflight.json").read_bytes()
    assert result["preflightSha256"] == sha256(raw).hexdigest()
    assert result["inputId"] == sha256(encode(data)).hexdigest()
    assert json.loads(raw)["input"] == data
    return result


def verify(root, trusted, code=0, audit=None):
    before = snapshot(root)
    answer = cli(
        root,
        "design",
        "verify-preflight",
        "--file",
        "run/preflight.json",
        "--expect-sha256",
        trusted,
        code=code,
        audit=audit,
    )
    assert before == snapshot(root) and answer["outputs"] == []
    return answer


def oracle(data, result):
    p = data["design"]
    mu0, mu1 = float(p["minimumEffect"]), float(p["alternative"])
    scale = max(float(p["assumedSigma"]), float(p["sigmaFloor"]))
    alpha = float(p["alpha"]) / data["budget"]["comparisons"]
    critical = -NormalDist().inv_cdf(alpha)
    z = critical + NormalDist().inv_cdf(float(p["power"]))
    needed = math.ceil((scale * z / (mu1 - mu0)) ** 2)
    calendar = math.ceil(needed * Decimal(p["assumedDesignEffect"]))
    effective = data["availableCalendarPairs"] / float(p["assumedDesignEffect"])
    standard_error = scale / math.sqrt(effective)
    power = math.erfc((critical - (mu1 - mu0) / standard_error) / math.sqrt(2)) / 2
    table = result["capacity"]
    assert (table["requiredEffective"], table["requiredCalendar"]) == (needed, calendar)
    for key, expected in dict(
        alphaPerComparison=alpha,
        projectedEffective=effective,
        sigmaDesign=scale,
        power=power,
        mdeDifference=z * standard_error,
        mdeEffectLevel=mu0 + z * standard_error,
    ).items():
        assert float(table[key]) == pytest.approx(expected, abs=1e-10, rel=1e-10)
    kernel = design.capacity(
        *(
            Decimal(p[k])
            for k in ("minimumEffect", "alternative", "assumedSigma", "sigmaFloor", "assumedDesignEffect", "alpha")
        ),
        data["budget"]["comparisons"],
        Decimal(p["power"]),
        data["availableCalendarPairs"],
    )
    assert table == design.stable(kernel)


@pytest.mark.parametrize(
    "sd,effect,days,n,calendar,effective,gap",
    [
        ("20", "1", 729, 467, 467, "729", 0),
        ("20", "2", 729, 467, 934, "364.5", 205),
        ("20", "1", 466, 467, 467, "466", 1),
        ("20", "1", 467, 467, 467, "467", 0),
        ("40", "1", 729, 1868, 1868, "729", 1139),
        ("10", "1", 729, 117, 117, "729", 0),
        ("5", "1.25", 730, 117, 147, "584", 0),
        ("20", "1", 1, 467, 467, "1", 466),
        ("20", "1", 4096, 467, 467, "4096", 0),
    ],
)
def test_capacity_vectors(tmp_path, sd, effect, days, n, calendar, effective, gap):
    data = hypothesis()
    data["design"].update(assumedSigma=sd, assumedDesignEffect=effect)
    data["availableCalendarPairs"] = days
    result = calculate(tmp_path, data, 3 if gap else 0)
    oracle(data, result)
    table = result["capacity"]
    assert (table["requiredEffective"], table["requiredCalendar"], table["projectedEffective"]) == (
        n,
        calendar,
        effective,
    )
    assert result["calendarShortfall"] == gap
    assert (f"还差{gap}个" if gap else "核查数据来源和可用日历") in result["explanation"]
    if effect == "2":
        assert "81.70%" in result["explanation"]
        answer = verify(tmp_path, result["preflightSha256"])
        assert answer["status"] == "VERIFIED" and answer["result"] == result


def test_second_hypothesis_and_identity(tmp_path):
    data = dict(
        hypothesis(),
        hypothesis="固定时点再平衡能降低日均滑点",
        primaryEndpoint="基准减候选日滑点",
        assumptionBasis="以人工设定的滑点差尺度作预算",
        budget={"comparisons": 5},
        availableCalendarPairs=900,
        design=dict(
            minimumEffect="0.5",
            alternative="2.5",
            assumedSigma="8",
            sigmaFloor="12",
            assumedDesignEffect="1.35",
            alpha="0.1",
            power="0.8",
        ),
    )
    result = calculate(tmp_path, data)
    oracle(data, result)
    answer = verify(tmp_path, result["preflightSha256"])
    assert answer["status"] == "VERIFIED" and answer["result"] == result
    assert calculate(tmp_path, data, out="repeat") == result
    assert snapshot(tmp_path / "run") == snapshot(tmp_path / "repeat")
    changed = calculate(tmp_path, dict(data, hypothesis="收盘前再平衡能降低日均滑点"), out="another")
    assert changed["inputId"] != result["inputId"] and changed["capacity"] == result["capacity"]


def test_replay_rejections(tmp_path):
    result = calculate(tmp_path, hypothesis())
    path = tmp_path / "run/preflight.json"
    trusted = result["preflightSha256"]
    raw = path.read_bytes()
    assert verify(tmp_path, "0" * 64, 1)["reasonCodes"] == ["IDENTITY_MISMATCH"]
    path.write_bytes(raw + b" ")
    assert verify(tmp_path, trusted, 1)["reasonCodes"] == ["IDENTITY_MISMATCH"]
    for keys, value, reason in (
        (("result", "capacity", "power"), "1", "RECOMPUTE_MISMATCH"),
        (("result", "tradingAuthorization"), 0, "RECOMPUTE_MISMATCH"),
        (("input", "hypothesis"), "改写", "INPUT_ID_MISMATCH"),
        (("runtime", "python"), "3.11.0-fake", "REPLAY_UNAVAILABLE"),
        (("runtime", "numpy"), "0", "REPLAY_UNAVAILABLE"),
        (("packageVersion",), "0", "REPLAY_UNAVAILABLE"),
        (("implementationSha256",), "0" * 64, "REPLAY_UNAVAILABLE"),
        (("schemaVersion",), "other", "PREFLIGHT_FIELDS"),
    ):
        record = json.loads(raw)
        target = record
        for part in keys[:-1]:
            target = target[part]
        target[keys[-1]] = value
        altered = encode(record)
        path.write_bytes(altered)
        answer = verify(tmp_path, sha256(altered).hexdigest(), 1)
        assert answer["reasonCodes"] == [reason]
        assert answer["status"] == (reason if reason == "REPLAY_UNAVAILABLE" else "FAILED")


@pytest.mark.parametrize(
    "field,bad",
    [
        ("availableCalendarPairs", 0),
        ("availableCalendarPairs", 4097),
        ("availableCalendarPairs", True),
        ("budget.comparisons", 0),
        ("budget.comparisons", 10001),
        ("budget.comparisons", False),
        ("budget.extra", "unknown"),
        ("sourceKind", "OFFLINE_CORPUS"),
        ("sample", []),
        ("hypothesis", " "),
        ("primaryEndpoint", "a" * 321),
        ("unit", "../file"),
        ("assumptionBasis", "python"),
        ("design.alpha", "0.0000000000000001"),
        ("design.power", "0.5"),
        ("design.sigmaFloor", "0"),
        ("design.assumedSigma", "-1"),
        ("design.alternative", "1"),
        ("design.assumedDesignEffect", "0.99"),
        ("design.minimumEffect", "-0"),
        ("design.assumedSigma", 20),
        ("design.power", "0.90"),
        ("design.alpha", "5e-2"),
        ("design.assumedSigma", "NaN"),
    ],
)
def test_invalid_parameters(tmp_path, capsys, field, bad):
    data = hypothesis()
    target = data
    for part in field.split(".")[:-1]:
        target = target[part]
    target[field.split(".")[-1]] = bad
    reject(tmp_path, capsys, encode(data))


def reject(root, capsys, raw):
    path = root / "input"
    path.write_bytes(raw)
    before = snapshot(root)
    assert main(["workbench", "design", "preflight", "--input", str(path), "--out", str(root / "absent")]) == 1
    captured = capsys.readouterr()
    answer = json.loads(captured.out)
    assert answer["sourceKind"] == "ASSUMPTION_ONLY" and answer["status"] == "FAILED"
    assert not answer["outputs"] and not answer["result"] and snapshot(root) == before
    return answer


def test_invalid_files(tmp_path, capsys):
    raw = encode(hypothesis())
    for bad in (
        raw.replace(b',"unit":"bp/day"', b""),
        raw.replace(b'"budget":', b'"budget":{},"budget":'),
        raw.replace(b"729", b"NaN"),
        raw.replace(b"729", b"1.0"),
        raw + b" " * 32768,
        b"\xff",
        b"[" * 1000,
        b'{"schemaVersion":"research-workspace.v1"}',
        b'{"schemaVersion":"research-paired-sample.v1"}',
    ):
        assert bad != raw
        reject(tmp_path, capsys, bad)


def test_paths_and_legacy_commands(tmp_path):
    result = calculate(tmp_path, hypothesis())
    (tmp_path / "space/runs").mkdir(parents=True)
    (tmp_path / "space/workspace.json").write_bytes(b'{"schemaVersion":"research-workspace.v1"}')
    before = snapshot(tmp_path)
    for src, dest in (
        ("input.json", "run"),
        ("input.json", "space/runs/other"),
        ("run/../input.json", "other"),
        ("input.json", "run/../other"),
        ("run/preflight.json", "other"),
        ("space", "other"),
        ("space/workspace.json", "other"),
        ("input.json", "other."),
    ):
        cli(tmp_path, "design", "preflight", "--input", src, "--out", dest, code=1)
    if os.name == "nt":
        cli(tmp_path, "design", "preflight", "--input", "INPUT.JSON", "--out", "other", code=1)
    cli(tmp_path, "design", "preflight", "--input", "input.json", code=2)
    cli(tmp_path, "design", "verify-preflight", "--file", "run/preflight.json", code=2)
    cli(tmp_path, "design", "requirements", code=2)
    cli(tmp_path, "design", "requirements", "--workspace", "run", code=1)
    cli(tmp_path, "evidence", "verify", "--workspace", "run", code=1)
    assert before == snapshot(tmp_path)
    assert verify(tmp_path, result["preflightSha256"])["status"] == "VERIFIED"


@pytest.mark.parametrize("error", [OSError, FileExistsError])
def test_interrupted_write(tmp_path, capsys, monkeypatch, error):
    def interrupted(fd):
        raise error("private detail")

    monkeypatch.setattr(os, "fsync", interrupted)
    assert reject(tmp_path, capsys, encode(hypothesis()))["reasonCodes"] == ["IO_ERROR"]


def test_concurrent_publish(tmp_path):
    (tmp_path / "input.json").write_bytes(encode(hypothesis()))
    command = [
        sys.executable,
        "-m",
        "nq_research",
        "workbench",
        "design",
        "preflight",
        "--input",
        "input.json",
        "--out",
        "run",
    ]
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))

    def publish():
        return subprocess.run(command, cwd=tmp_path, capture_output=True, env=env, timeout=30)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(publish) for _ in range(2)]
        first, second = sorted((job.result() for job in futures), key=lambda p: p.returncode)
    assert (first.returncode, second.returncode) == (0, 1)
    assert json.loads(second.stdout)["reasonCodes"] == ["OUTPUT_EXISTS"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["input.json", "run"]
    assert verify(tmp_path, json.loads(first.stdout)["result"]["preflightSha256"])["status"] == "VERIFIED"


def _writer(root, name, pipe):
    # 只在独立进程中暂停，放行后仍执行真实的文件系统操作。
    os.chdir(root)
    rename = preflight._rename_exclusive

    def wait_for_parent(stage, output):
        assert (stage / "preflight.json").is_file() and not os.path.lexists(output)
        pipe.send("ready")
        assert pipe.poll(20) and pipe.recv() == "publish"
        rename(stage, output)

    preflight._rename_exclusive = wait_for_parent
    stdout, stderr = io.StringIO(), io.StringIO()
    with pipe, redirect_stdout(stdout), redirect_stderr(stderr):
        code = main(["workbench", "design", "preflight", "--input", name, "--out", "run"])
        pipe.send((code, json.loads(stdout.getvalue()), stderr.getvalue()))


@contextmanager
def _paused_writer(root, name):
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    process = ctx.Process(target=_writer, args=(root, name, child))
    with parent, child:
        process.start()
        child.close()
        try:
            assert parent.poll(20) and parent.recv() == "ready"
            yield parent
            process.join(10)
            assert process.exitcode == 0
        finally:
            if process.is_alive():
                process.kill()
                process.join(10)
            process.close()


def _response(pipe):
    assert pipe.poll(20)
    code, answer, error = pipe.recv()
    if code == 1:
        assert answer["status"] == "FAILED" and answer["reasonCodes"] == ["OUTPUT_EXISTS"]
        assert not answer["result"] and not answer["outputs"] and not answer["hashes"]
        assert "OUTPUT_EXISTS" in error
    else:
        assert code == 0 and answer["status"] == "DESIGN_READY" and not error
    return code, answer


@pytest.mark.parametrize("populated", [False, True])
def test_directory_claimed_at_publish(tmp_path, populated):
    (tmp_path / "input.json").write_bytes(encode(hypothesis()))
    output = tmp_path / "run"
    with _paused_writer(tmp_path, "input.json") as pipe:
        output.mkdir()
        if populated:
            (output / "preflight.json").write_bytes(b"other writer")
        original, contents = output.stat(), snapshot(output)
        pipe.send("publish")
        code, _ = _response(pipe)
    current = output.stat()
    assert code == 1 and os.path.samestat(original, current)
    assert snapshot(output) == contents
    assert {p.name for p in tmp_path.iterdir()} == {"input.json", "run"}
    print(
        "directory",
        (original.st_dev, original.st_ino),
        (current.st_dev, current.st_ino),
        {str(p): sha256(data).hexdigest() for p, data in contents.items()},
        "OUTPUT_EXISTS",
    )


def test_two_writers_at_publish(tmp_path):
    inputs = [hypothesis(), dict(hypothesis(), hypothesis="另一项假设", availableCalendarPairs=730)]
    names = ["a.json", "b.json"]
    for name, data in zip(names, inputs, strict=True):
        (tmp_path / name).write_bytes(encode(data))
    with ExitStack() as stack:
        writers = [stack.enter_context(_paused_writer(tmp_path, name)) for name in names]
        # 两份独立结果均已落盘，两个进程都在最后的改名边界等待。
        for pipe in writers:
            pipe.send("publish")
        replies = [_response(pipe) for pipe in writers]
    codes = [r[0] for r in replies]
    assert sorted(codes) == [0, 1]
    winner = codes.index(0)
    result = replies[winner][1]["result"]
    assert {p.name for p in tmp_path.iterdir()} == {*names, "run"}
    assert list(snapshot(tmp_path / "run")) == [Path("preflight.json")]
    raw = (tmp_path / "run/preflight.json").read_bytes()
    assert json.loads(raw)["input"] == inputs[winner]
    assert result["inputId"] == sha256(encode(inputs[winner])).hexdigest()
    assert result["preflightSha256"] == sha256(raw).hexdigest()
    answer = verify(tmp_path, result["preflightSha256"])
    assert answer["status"] == "VERIFIED" and answer["result"] == result
    print("two ready", codes, names[winner], result["inputId"], result["preflightSha256"], "VERIFIED")


@pytest.mark.parametrize(
    "fault,reason",
    [
        ("no_symbol", "ATOMIC_PUBLISH_UNAVAILABLE"),
        (errno.ENOSYS, "ATOMIC_PUBLISH_UNAVAILABLE"),
        (errno.EOPNOTSUPP, "ATOMIC_PUBLISH_UNAVAILABLE"),
        (errno.EINVAL, "ATOMIC_PUBLISH_UNAVAILABLE"),
        (errno.EACCES, "IO_ERROR"),
        (errno.ENOSPC, "IO_ERROR"),
        (errno.ENOTEMPTY, "OUTPUT_EXISTS"),
        (errno.EEXIST, "OUTPUT_EXISTS"),
    ],
)
def test_linux_publish_error(tmp_path, monkeypatch, capsys, fault, reason):
    # 故障注入只覆盖系统能力与错误分类。真实竞争由上面的跨进程测试验证。
    def fail(*args):
        assert args[-1] == 1
        preflight.evidence.ctypes.set_errno(fault)
        return -1

    monkeypatch.setattr(preflight, "sys", SimpleNamespace(platform="linux"))
    library = SimpleNamespace() if fault == "no_symbol" else SimpleNamespace(renameat2=fail)
    monkeypatch.setattr(preflight.evidence.ctypes, "CDLL", lambda *a, **kw: library)
    path = tmp_path / "input.json"
    path.write_bytes(encode(hypothesis()))
    before = snapshot(tmp_path)
    assert main(["workbench", "design", "preflight", "--input", str(path), "--out", str(tmp_path / "run")]) == 1
    answer = json.loads(capsys.readouterr().out)
    assert answer["status"] == "FAILED" and answer["reasonCodes"] == [reason]
    assert not answer["outputs"] and snapshot(tmp_path) == before


def test_offline_cli_audit(tmp_path):
    # 仅观测子进程 Python 审计事件，不用替代模块或替换信任常量。
    probe = tmp_path / "probe"
    probe.mkdir()
    lab = tmp_path / "empty"
    lab.mkdir()
    log = probe / "events"
    (probe / "sitecustomize.py").write_text(
        "import sys\n"
        f"stream = open({str(log)!r}, 'a', encoding='utf8')\n"
        "def observe(event, args):\n"
        "    if event.startswith('socket.') or event in ('open', 'os.listdir', 'os.scandir', 'subprocess.Popen'):\n"
        "        print(event, args[0], file=stream, flush=True)\n"
        "sys.addaudithook(observe)\n",
        encoding="utf8",
    )
    result = calculate(lab, hypothesis(), audit=probe)
    assert verify(lab, result["preflightSha256"], audit=probe)["status"] == "VERIFIED"
    events = log.read_text(encoding="utf8").lower().replace("\\", "/")
    assert "input.json" in events and "open run/preflight.json" in events
    # Linux 读取标准库 socket.cpython-*.pyc 也是 open 事件，网络行为须按事件名判断。
    assert not any(line.startswith(("socket.", "subprocess.popen ")) for line in events.splitlines())
    for forbidden in (
        "/artifacts/",
        "nq-v108-",
        "data-manifest.json",
        "registration.json",
        "exposure-register.json",
        "/exposure/",
        "day-index.json",
        ".csv",
    ):
        assert forbidden not in events


def test_legacy_limit_and_foreign_implementation(tmp_path):
    # 只构造旧单次计算回执，证明普通引用检查与严格复算的边界，不模拟注册或工作区准入。
    original = protocol.template("a" * 64, "b" * 64, None, statistical=True)
    original["budget"].update(comparisons=2, maxAttempts=1)
    protocol.validate_study(original)
    with pytest.raises(evidence.Invalid, match="STUDY_RANGE"):
        protocol.validate_study(dict(original, study=dict(original["study"], availableCalendarPairs=730)))
    draft = examples.example_protocol("a" * 64, "b" * 64, None, "iid")
    previous = {"operation": "protocol.freeze"}

    def state():
        return workspace.State({}, {}, {}, draft, [previous], evidence.identity(draft))

    request = workspace._request(
        state(), "requirements", None, "0" * 64, evidence.runtime(), evidence.package_version()
    )
    folder = tmp_path / "runs/requirements"
    folder.mkdir(parents=True)
    outputs = {}
    for name, value in (("request.json", request), ("result.json", design.requirements(draft))):
        (folder / name).write_bytes(encode(value))
        outputs["runs/requirements/" + name] = evidence.identity(value)
    receipt = evidence.receipt(2, "design.requirements", evidence.identity(previous), outputs, request)
    workspace._verify_operation(tmp_path, state(), 2, receipt, False)
    with pytest.raises(evidence.Invalid, match="REPLAY_UNAVAILABLE"):
        workspace._verify_operation(tmp_path, state(), 2, receipt, True)
