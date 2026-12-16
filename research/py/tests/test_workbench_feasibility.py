"""从冻结到处置，损坏输入一律拒绝，所有破坏性试验仅触及临时副本。"""

import json
import random
from pathlib import Path

import pytest

from nq_research.cli import main
from nq_research.workbench import corpus, design, examples, protocol, samples, workspace
from nq_research.workbench.evidence import Invalid, canonical, digest, document, identity

LAB = Path(__file__).resolve().parents[4]
ORIGINAL = LAB / "nq-v108-capability-01"
REGISTER = ORIGINAL / "registration-a/registration.json"


def snapshot(path):
    return {p.relative_to(path): digest(p.read_bytes()) for p in path.rglob("*") if p.is_file()}


@pytest.fixture
def ws(tmp_path_factory):
    if not REGISTER.exists():
        pytest.skip("工作区集成使用独立保留的离线注册，不在仓库分发")
    root = tmp_path_factory.mktemp("s") / "lab"
    workspace.initialize(
        root, REGISTER, [ORIGINAL / "workspace/exposure" / f for f in ("archive.json", "extension.json")]
    )
    return root


def run(capsys, ws, command, *args, code=0):
    rc = main(["workbench", *command.split(), "--workspace", str(ws), *args])
    captured = capsys.readouterr()
    assert rc == code, captured.err
    assert len(captured.out.splitlines()) == 1
    assert bool(captured.err) == (code in (1, 2))
    assert str(ws) not in captured.out + captured.err
    return json.loads(captured.out)


@pytest.mark.parametrize(
    "case,code,status",
    [("iid", 0, "FEASIBLE"), ("constant", 3, "INSUFFICIENT_EVIDENCE"), ("overlap", 4, "METHOD_NOT_APPLICABLE")],
)
def test_example_lifecycle(ws, capsys, monkeypatch, case, code, status):
    original = Path.open

    def guard(path, *args, **kwargs):
        assert path.suffix != ".csv" or path.name == "pairs.csv"
        assert "raw" not in path.parts and "normalized" not in path.parts
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guard)
    run(capsys, ws, "design requirements", code=1)
    run(capsys, ws, "protocol prepare", "--example", case)
    run(capsys, ws, "protocol freeze")
    run(capsys, ws, "design feasibility", "--example", case, code=1)
    result = run(capsys, ws, "design requirements")
    assert result["result"]["capacity"]["requiredEffective"] == 467
    assert result["result"]["estimateSource"] == "ASSUMPTION"
    assert result["sourceKind"] == "SYNTHETIC_ONLY"
    run(capsys, ws, "design feasibility", "--example", case, "--sample-manifest", "x", code=2)
    run(capsys, ws, "design feasibility", "--sample-manifest", "source.json", code=1)
    run(capsys, ws, "corpus slice", "--symbol", "BTC-USDT", code=1)
    result = run(capsys, ws, "design feasibility", "--example", case, code=code)
    assert result["status"] == status
    assert result["result"]["tradingAuthorization"] is False
    assert document(ws / "runs/feasibility/request.json")["marketRowsReadForStatistics"] == 0
    assert run(capsys, ws, "design feasibility", "--example", case, code=1)["reasonCodes"] == ["BUDGET_EXHAUSTED"]
    run(capsys, ws, "disposition record", "--decision", "SUBMIT_FOR_REVIEW", code=1)
    run(capsys, ws, "disposition record", "--decision", "CLOSE_SYNTHETIC")
    before = snapshot(ws)
    run(capsys, ws, "design requirements", code=1)
    run(capsys, ws, "design feasibility", "--example", case, code=1)
    run(capsys, ws, "protocol freeze", code=1)
    run(capsys, ws, "disposition record", "--decision", "CLOSE_SYNTHETIC", code=1)
    assert run(capsys, ws, "evidence verify", "--recompute")["result"]["verification"] == "SYNTHETIC_RECOMPUTED"
    assert snapshot(ws) == before
    assert len(list((ws / "evidence").iterdir())) == 6


def test_interrupted_attempt(ws, monkeypatch):
    workspace.prepare(ws, "iid")
    workspace.freeze(ws)
    workspace.run_design(ws, "requirements")

    def fail(*args):
        raise OSError("interrupted")

    with monkeypatch.context() as m:
        m.setattr(workspace, "_calculate", fail)
        with pytest.raises(OSError):
            workspace.run_design(ws, "feasibility", case="iid")
    assert (ws / "evidence/0005.pending/reservation.json").exists()
    assert not (ws / "runs/feasibility").exists()
    before = snapshot(ws)
    with pytest.raises(Invalid, match="INCOMPLETE_OPERATION"):
        workspace.run_design(ws, "feasibility", case="iid")
    assert snapshot(ws) == before


def test_tampering(ws):
    workspace.prepare(ws, "iid")
    workspace.freeze(ws)
    workspace.run_design(ws, "requirements")
    workspace.run_design(ws, "feasibility", case="iid")
    workspace.record_disposition(ws, "CLOSE_SYNTHETIC")
    for file in [
        "runs/feasibility/pairs.csv",
        "runs/feasibility/source.json",
        "runs/requirements/result.json",
        "runs/feasibility/request.json",
        "runs/feasibility/result.json",
        "dispositions/final/disposition.json",
    ]:
        path = ws / file
        data = path.read_bytes()
        path.write_bytes(data + b" ")
        with pytest.raises(ValueError):
            workspace.verify(ws, recompute=True)
        path.write_bytes(data)
    (ws / "evidence/0005.json").write_bytes((ws / "evidence/0004.json").read_bytes())
    with pytest.raises(Invalid):
        workspace.verify(ws)


def real_draft(ws):
    workspace.prepare(ws)
    draft = document(ws / "draft.json")
    fixture = examples.example_protocol("a", "b", None, "iid")
    for key in ["budget", "design", "seed", "hypothesis", "primaryEndpoint", "stopCondition", "costAssumptions"]:
        draft[key] = fixture[key]
    draft.update(warmupDays=31, exploration=["2023-12-02", "2024-12-02"])
    return draft


def test_predata_shortfall_and_disposition(ws, capsys):
    draft = real_draft(ws)
    for field, value in [("comparisons", 1), ("maxAttempts", 2)]:
        invalid = {**draft, "budget": {**draft["budget"], field: value}}
        (ws / "draft.json").write_bytes(canonical(invalid))
        with pytest.raises(Invalid, match="FAMILY_BUDGET"):
            workspace.freeze(ws)
    draft["design"]["assumedDesignEffect"] = "2"
    (ws / "draft.json").write_bytes(canonical(draft))
    workspace.freeze(ws)
    result = run(capsys, ws, "design requirements", code=3)
    assert result["result"]["capacity"]["requiredCalendar"] == 934
    assert (ws / "runs/requirements/result.json").exists()
    run(capsys, ws, "design feasibility", "--example", "iid", code=1)
    run(capsys, ws, "disposition record", "--decision", "CLOSE_NOT_APPLICABLE", code=1)
    run(capsys, ws, "disposition record", "--decision", "CLOSE_INSUFFICIENT")
    assert run(capsys, ws, "evidence verify", "--recompute", code=1)["reasonCodes"] == ["REPLAY_UNAVAILABLE"]
    assert not (ws / "runs/feasibility").exists()


def synthetic_offline_workspace(root, monkeypatch):
    """只在测试进程替换语料和暴露信任锚。临时注册、切片与日对均为人工构造。"""
    names = ("TEST_A", "TEST_B")
    monkeypatch.setattr(corpus, "SYMBOLS", names)
    monkeypatch.setattr(protocol, "SYMBOLS", names)
    archive = root / "fixture"
    registry = root / "registry"
    registry.mkdir()
    (archive / "normalized").mkdir(parents=True)
    window = ["2023-12-02T00:00:00Z", "2026-12-02T00:00:00Z"]
    start, end = [corpus.millis(corpus.instant(x)) for x in window]
    index = []
    data = bytearray(corpus.HEADER)
    for t in range(start, end, 24 * corpus.HOUR):
        day = "".join(f"{t + i * corpus.HOUR},1,1,1,1,0,0,0,1\n" for i in range(24)).encode()
        index.append(dict(startMs=t, firstRow=len(index) * 24, offset=len(data), length=len(day), sha256=digest(day)))
        data.extend(day)
    for symbol in names:
        (archive / "normalized" / (symbol + ".csv")).write_bytes(data)
    days = dict.fromkeys(names, index)
    stub = {"syntheticTestOnly": True}
    core = dict(
        schemaVersion=corpus.REGISTRATION,
        corpusVersion="synthetic-test-only",
        archiveContract=corpus.ARCHIVE,
        fieldContract="OKX_SPOT_9_DECIMAL_V1",
        clockContract="CLOSED_HOURLY_BOUNDARY_V1",
        utcHalfOpen=window,
        hoursPerSymbol=len(index) * 24,
        dayIndexSha256=identity(days),
        qualitySha256=identity(stub),
        pagesSha256=identity(stub),
        csvSha256=dict.fromkeys(names, digest(bytes(data))),
    )
    reg = dict(**core, corpusId=identity(core), sourceDirectory=str(archive))
    for key, value in [("registration", reg), ("day-index", days), ("pages", stub), ("quality", stub)]:
        (registry / (key + ".json")).write_bytes(canonical(value))
    prior = dict(known=[], syntheticTestOnly=True)
    extension = dict(priorRegister=prior, priorSha256=identity(prior))
    monkeypatch.setattr(corpus, "EXPOSURE_CORPUS", identity(core))
    monkeypatch.setattr(workspace, "ARCHIVE_EXPOSURE", identity(prior))
    monkeypatch.setattr(workspace, "EXTENDED_EXPOSURE", identity(extension))
    exposures = [archive / "prior.json", archive / "extension.json"]
    for path, obj in zip(exposures, [prior, extension], strict=True):
        path.write_bytes(canonical(obj))
    ws = root / "lab"
    workspace.initialize(ws, registry / "registration.json", exposures)
    return ws


def test_synthetic_external_import(tmp_path_factory, monkeypatch, capsys):
    root = tmp_path_factory.mktemp("external")
    ws = synthetic_offline_workspace(root, monkeypatch)
    p = real_draft(ws)
    p["study"]["generator"] = "test.synthetic"
    (ws / "draft.json").write_bytes(canonical(p))
    run(capsys, ws, "protocol freeze")
    run(capsys, ws, "design requirements")
    for symbol in p["symbols"]:
        run(capsys, ws, "corpus slice", "--symbol", symbol)
    slices = {s: {key.name: h for key, h in snapshot(ws / "inputs" / s).items()} for s in p["symbols"]}
    dates = samples.calendar(p)
    assert len(dates) == 333 and dates[0].isoformat() == "2024-01-03" and dates[-1].isoformat() == "2024-11-30"
    # 独立人工向量，不从任何行情计算。固定全列和为零。
    values = [-1, 1] * 166 + [0]
    random.Random(42).shuffle(values)
    pairs = samples.HEADER + b"".join(
        f"{day},{symbol},{scale * x},ALL\n".encode()
        for day, x in zip(dates, values, strict=True)
        for scale, symbol in enumerate(p["symbols"], 1)
    )
    upstream = canonical({"syntheticTestOnly": True, "vector": values})
    (root / "upstream.json").write_bytes(upstream)
    source = samples.manifest(p, slices, digest(pairs), digest(upstream))
    path = root / "source.json"
    path.write_bytes(canonical(source))
    (root / "pairs.csv").write_bytes(pairs)
    result = run(capsys, ws, "design feasibility", "--sample-manifest", str(path))
    assert result["status"] == "FEASIBLE" and result["sourceKind"] == "OFFLINE_CORPUS"
    assert [item["days"] for item in result["result"]["series"].values()] == [333, 333]
    assert document(ws / "runs/feasibility/source.json") == source
    assert (ws / "runs/feasibility/pairs.csv").read_bytes() == pairs
    assert document(ws / "runs/feasibility/request.json")["slices"] == slices
    run(capsys, ws, "disposition record", "--decision", "CLOSE_INSUFFICIENT", code=1)
    run(capsys, ws, "disposition record", "--decision", "SUBMIT_FOR_REVIEW")
    assert document(ws / "dispositions/final/disposition.json")["tradingAuthorization"] is False
    assert run(capsys, ws, "evidence verify")["result"]["operations"] == 8
    run(capsys, ws, "evidence verify", "--recompute", code=1)
    run(capsys, ws, "design feasibility", "--sample-manifest", str(path), code=1)


def test_real_source_order(ws, tmp_path, monkeypatch):
    p = real_draft(ws)
    (ws / "draft.json").write_bytes(canonical(p))
    workspace.freeze(ws)
    workspace.run_design(ws, "requirements")
    src = tmp_path / "source.json"
    slices = {k: {"bars.csv": identity(k), "calendar.json": identity([k])} for k in p["symbols"]}
    manifest = samples.manifest(p, slices, "a" * 64, "b" * 64)
    missing = samples.manifest(p, slices, "a" * 64, "b" * 64, missing=["2024-02-29"])
    assert missing["sampleDays"] == 332 and missing["rows"] == 664
    days = samples.calendar(p)
    missing_result = design.feasibility(p, "a" * 64, [d for d in days if d.isoformat() != "2024-02-29"], [], [])
    assert missing_result["reasonCodes"] == ["MISSING_DAYS"] and not missing_result["series"]
    assert manifest["firstDate"] == "2024-01-03" and manifest["lastLabelAvailableAt"] == "2024-12-01T01:00:00Z"
    original = Path.open

    def guard(path, *args, **kwargs):
        assert path.name != "pairs.csv"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guard)
    with pytest.raises(Invalid, match="SLICE_BINDINGS"):
        workspace.run_design(ws, "feasibility", manifest=src)
    for change in [
        dict(lastLabelAvailableAt="2024-12-02T00:00:00Z"),
        dict(firstDate="2024-12-03"),
        dict(sourceKind="SYNTHETIC_ONLY"),
        dict(slices={}),
        dict(protocolId="0" * 64),
        dict(generator="https://invalid"),
        dict(upstreamEvidenceSha256="x"),
        dict(rows=1),
    ]:
        src.write_bytes(canonical({**manifest, **change}))
        with pytest.raises(Invalid):
            samples.external(p, slices, src)
    src.write_bytes(b'{"k":1,"k":2}')
    with pytest.raises(Invalid, match="DUPLICATE_JSON_KEY"):
        samples.external(p, slices, src)


def test_sample_validation(tmp_path):
    p = examples.example_protocol("a" * 64, "b" * 64, None, "iid")
    raw = samples.generate(p)
    for key, content in raw.items():
        (tmp_path / key).write_bytes(content)
    assert samples.stored(p, {}, tmp_path).files == raw
    with (tmp_path / "pairs.csv").open("wb") as f:
        f.truncate(samples.LIMIT)
    with pytest.raises(Invalid, match="LIMIT_EXCEEDED"):
        samples.stored(p, {}, tmp_path)
    manifest = json.loads(raw["source.json"])
    rows = raw["pairs.csv"].splitlines(keepends=True)
    for bad in [
        rows[2:],
        rows[1:-1],
        rows[1:2] + rows[1:],
        rows[2:3] + rows[1:2] + rows[3:],
        [b"2000-01-05,SYN_A,NaN,ALL\n"] + rows[2:],
        [b"2000-01-05,SYN_A,100,ALL\n"] + rows[2:],
        [b"2000-01-05,BTC-USDT,0,ALL\n"] + rows[2:],
    ]:
        csv = rows[0] + b"".join(bad)
        altered = {"source.json": canonical({**manifest, "csvSha256": digest(csv)}), "pairs.csv": csv}
        with pytest.raises(Invalid):
            samples.parse(p, {}, altered)
    with pytest.raises(Invalid, match="VIRTUAL_SERIES"):
        samples.calendar({**p, "symbols": ["ETH-USDT"]})
    with pytest.raises(Invalid, match="EXAMPLE_PROTOCOL"):
        protocol.validate({**p, "seed": 1}, dict(corpusId="a" * 64), "b" * 64, None)


@pytest.mark.parametrize("directory", ["nq-v108-capability-01", "nq-v108-capability-01-acceptance"])
def test_frozen_workspace_compatibility(directory):
    path = LAB / directory / "workspace"
    if not path.exists():
        pytest.skip("原工作区不在仓库分发")
    before = snapshot(path)
    state = workspace.verify(path)
    assert state.protocol_id == "b8f51867bf09e07ac1467c63906da98ab932b0a667c3b1a07528f18af0196ad8"
    assert len(state.receipts) == 5 and not state.results
    assert before == snapshot(path)


def test_recompute_checks_result_beyond_rehashed_receipt(ws):
    workspace.prepare(ws, "iid")
    workspace.freeze(ws)
    workspace.run_design(ws, "requirements")
    workspace.run_design(ws, "feasibility", case="iid")
    output = ws / "runs/feasibility/result.json"
    result = document(output)
    result["series"]["SYN_A"]["effective"] = "999"
    output.write_bytes(canonical(result))
    record = ws / "evidence/0005.json"
    entry = document(record)
    entry["outputs"]["runs/feasibility/result.json"] = identity(result)
    entry.pop("receiptSha256")
    entry["receiptSha256"] = identity(entry)
    record.write_bytes(canonical(entry))
    # 本地闭包自洽仍不能证明计算正确，复算必须独立发现差异。
    workspace.verify(ws)
    with pytest.raises(Invalid, match="RECOMPUTE_MISMATCH"):
        workspace.verify(ws, recompute=True)
