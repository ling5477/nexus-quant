"""独立演练的来源、预算、证据链及跨进程发布边界。"""

import errno
import io
import json
import multiprocessing
import os
import shutil
import sys
from decimal import Decimal, localcontext
from contextlib import contextmanager, redirect_stderr, redirect_stdout

import pytest

from nq_research.cli import main
from nq_research.workbench import design, evidence, examples, samples, workspace as ws
from nq_research.workbench.evidence import Invalid, canonical, digest, identity


def snapshot(root):
    return {p.relative_to(root).as_posix(): digest(p.read_bytes()) if p.is_file() else None for p in root.rglob("*")}


def begin(root, case="iid"):
    ws.initialize_synthetic(root)
    ws.prepare(root, case)
    ws.freeze(root)
    ws.run_design(root, "requirements")
    return root


def finish(root, case):
    begin(root, case)
    ws.run_design(root, "feasibility", case=case)
    ws.record_disposition(root, "CLOSE_SYNTHETIC")
    return root


@pytest.fixture(scope="module")
def closed(tmp_path_factory):
    return {name: finish(tmp_path_factory.mktemp("s") / "w", name.split("-")[0])
            for name in ("iid", "constant", "overlap", "iid-copy")}


@pytest.mark.parametrize("case", examples.CASES)
def test_kernel_equivalence(closed, case):
    root = closed[case]
    before = snapshot(root)
    state = ws.verify(root, recompute=True)
    assert before == snapshot(root)
    assert len(state.receipts) == 6 and state.disposition["tradingAuthorization"] is False
    assert state.meta["schemaVersion"] == "research-synthetic-workspace.v1"
    assert state.draft["schemaVersion"] == "research-synthetic-protocol.v1"
    assert state.draft["workspaceId"] == state.meta["workspaceId"]
    assert state.draft["budget"] == dict(familyId="synthetic-" + case, comparisons=2, maxAttempts=1)
    assert state.draft["seed"] == 20261209 and state.draft["study"]["generatorSeed"] == 20261214
    # 对照只使用旧内核的内置虚拟模板，不构造注册凭证或提供旧工作区准入。
    old = examples.example_protocol("a" * 64, "b" * 64, None, case)
    for key in ("corpusId", "parentProtocolSha256", "exposureRegisterSha256"):
        assert key not in state.draft
    assert {k: v for k, v in old.items() if k not in (
        "schemaVersion", "corpusId", "parentProtocolSha256", "exposureRegisterSha256"
    )} == {k: v for k, v in state.draft.items() if k not in ("schemaVersion", "workspaceId")}
    sample = samples.parse(old, {}, samples.generate(old))
    actual = samples.stored(state.draft, {}, root / "runs/feasibility")
    assert actual.files["pairs.csv"] == sample.files["pairs.csv"]
    assert len(actual.files["pairs.csv"].splitlines()) == 667 and len(actual.days) == 333
    assert json.loads(actual.files["source.json"]) == dict(json.loads(sample.files["source.json"]),
                                                          protocolId=state.protocol_id)
    assert actual.sample_id != sample.sample_id
    prior = design.requirements(old)
    observed = design.feasibility(old, sample.sample_id, sample.days, sample.columns, sample.states)
    assert canonical(state.results["requirements"]) == canonical(dict(prior, protocolId=state.protocol_id))
    assert canonical(state.results["feasibility"]) == canonical(
        dict(observed, protocolId=state.protocol_id, sampleId=actual.sample_id)
    )
    assert prior["capacity"]["requiredEffective"] == 467 and prior["capacity"]["availableCalendar"] == 729
    if case == "iid":
        for key, effective, projected in (
            ("SYN_A", "283.4897435050386175676499634619244209232", "620.6126817272467033237742443355642728319"),
            ("SYN_B", "283.489743505038617567649963461924420923", "620.6126817272467033237742443355642728314"),
        ):
            stats = observed["series"][key]
            # 上方同环境新旧内核已逐字节比较。不同平台的高斯随机流末位可随数学库变化。
            with localcontext() as ctx:
                ctx.prec = 40
                tolerance = Decimal("0.0000000001")
                assert Decimal(observed["numericalContract"]["absoluteTolerance"]) == tolerance
                assert abs(Decimal(stats["effective"]) - Decimal(effective)) <= tolerance
                assert abs(Decimal(stats["capacity"]["projectedEffective"]) - Decimal(projected)) <= tolerance
            assert stats["capacity"]["requiredCalendar"] == 549
    elif case == "constant":
        assert observed["reasonCodes"] == ["ZERO_VARIANCE"]
    else:
        assert observed["series"] == {} and observed["reasonCodes"] == ["UNSUPPORTED_TIME_STRUCTURE"]
    assert identity(state.receipts[-1]) != state.receipts[-1]["receiptSha256"]


@pytest.mark.parametrize("other", ["iid-copy", "overlap"])
def test_independent_instances_and_splicing(tmp_path, closed, other):
    root, foreign = closed["iid"], closed[other]
    a, b = ws.verify(root), ws.verify(foreign)
    assert a.meta["workspaceId"] != b.meta["workspaceId"] and a.protocol_id != b.protocol_id
    assert identity(a.receipts[-1]) != identity(b.receipts[-1])
    assert a.results["feasibility"]["sampleId"] != b.results["feasibility"]["sampleId"]
    if other == "iid-copy":
        assert a.results["feasibility"]["series"] == b.results["feasibility"]["series"]
    source = "runs/feasibility/source.json"
    csv = "runs/feasibility/pairs.csv"
    assert (root / csv).read_bytes() == (foreign / csv).read_bytes()
    assert (root / source).read_bytes() != (foreign / source).read_bytes()
    copy = shutil.copytree(root, tmp_path / "copy")
    assert ws.verify(copy).meta == a.meta
    for item in ("frozen/" + a.protocol_id + "/bindings.json", source, "runs/feasibility/result.json",
                 "evidence/0005.json", "runs/feasibility"):
        target = copy / item
        replacement = foreign / item.replace(a.protocol_id, b.protocol_id)
        if target.is_dir():
            shutil.copytree(replacement, target, dirs_exist_ok=True)
        else:
            shutil.copyfile(replacement, target)
        with pytest.raises(Invalid):
            ws.verify(copy)
        if target.is_file():
            shutil.copyfile(root / item, target)


def test_order_and_source_boundary(tmp_path):
    root = tmp_path / "s"
    ws.initialize_synthetic(root)
    assert (root / "draft.json").read_bytes() == b"{}"
    with pytest.raises(Invalid):
        ws.initialize_synthetic(root / "inputs/nested")
    with pytest.raises(Invalid):
        ws.prepare(root)
    with pytest.raises(Invalid):
        ws.run_design(root, "requirements")
    ws.prepare(root, "constant")
    with pytest.raises(Invalid):
        ws.prepare(root, "overlap")
    ws.freeze(root)
    with pytest.raises(Invalid):
        ws.freeze(root)
    with pytest.raises(Invalid):
        ws.run_design(root, "feasibility", case="constant")
    ws.run_design(root, "requirements")
    before = snapshot(root)
    for fn, args, kwargs in [
        (ws.run_design, ("requirements",), {}),
        (ws.run_design, ("feasibility",), {"case": "iid"}),
        (ws.run_design, ("feasibility",), {"manifest": tmp_path / "preflight.json"}),
        (ws.slice_corpus, ("BTC-USDT",), {}),
        (ws.record_disposition, ("CLOSE_SYNTHETIC",), {}),
    ]:
        with pytest.raises(Invalid):
            fn(root, *args, **kwargs)
        assert snapshot(root) == before
    with pytest.raises(Invalid, match="REPLAY_UNAVAILABLE"):
        ws.verify(root, recompute=True)
    ws.run_design(root, "feasibility", case="constant")
    with pytest.raises(Invalid, match="DISPOSITION_MISMATCH"):
        ws.record_disposition(root, "CLOSE_INSUFFICIENT")
    ws.record_disposition(root, "CLOSE_SYNTHETIC")
    before = snapshot(root)
    for operation, args in ((ws.prepare, ["iid"]), (ws.freeze, []), (ws.record_disposition, ["CLOSE_SYNTHETIC"]),
                            (ws.run_design, ["requirements"]), (ws.run_design, ["feasibility"])):
        with pytest.raises(Invalid, match="WORKSPACE_CLOSED"):
            operation(root, *args)
    assert snapshot(root) == before


@pytest.mark.parametrize("case", ["constant", "overlap"])
def test_negative_verdict_spends_attempt(tmp_path, case):
    root = begin(tmp_path / "s", case)
    ws.run_design(root, "feasibility", case=case)
    before = snapshot(root)
    with pytest.raises(Invalid, match="BUDGET_EXHAUSTED"):
        ws.run_design(root, "feasibility", case=case)
    assert snapshot(root) == before
    ws.record_disposition(root, "CLOSE_SYNTHETIC")
    assert ws.verify(root, recompute=True).disposition["decision"] == "CLOSE_SYNTHETIC"


def test_untrusted_metadata_and_drafts(tmp_path):
    root = tmp_path / "s"
    ws.initialize_synthetic(root)
    file = root / "workspace.json"
    good = file.read_bytes()
    body = json.loads(good)
    del body["workspaceId"]
    for fields in (dict(schemaVersion="unknown"), dict(schemaVersion="research-workspace.v1"),
                   dict(sourceKind="OFFLINE_CORPUS"), dict(nonce="a"), dict(extra=1),
                   dict(parentProtocolSha256="a" * 64), dict(registrationFile="external")):
        meta = {**body, **fields}
        file.write_bytes(canonical(dict(meta, workspaceId=identity(meta))))
        with pytest.raises(Invalid):
            ws.prepare(root, "iid")
        assert not (root / ".writer").exists()
    for raw in (b'{"nonce":"x",' + good[1:], b" " * (evidence.DOCUMENT + 1), good + b" "):
        file.write_bytes(raw)
        with pytest.raises(Invalid):
            ws.verify(root)
    file.write_bytes(good)
    ws.prepare(root, "iid")
    file = root / "draft.json"
    good = file.read_bytes()
    for fields in (dict(seed=42), dict(budget={}), dict(example="constant"), dict(parentProtocolSha256=None),
                   dict(sourceKind="OFFLINE_CORPUS"), dict(schemaVersion="research-protocol.v1")):
        file.write_bytes(canonical({**json.loads(good), **fields}))
        with pytest.raises(Invalid):
            ws.freeze(root)
    file.write_bytes(good + b" ")
    with pytest.raises(Invalid):
        ws.verify(root)


def test_links_and_boundaries(tmp_path, closed):
    root = shutil.copytree(closed["constant"], tmp_path / "s")
    (root / "extra").touch()
    with pytest.raises(Invalid):
        ws.verify(root)
    (root / "extra").unlink()
    link = tmp_path / "link"
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(root), str(link))
        alias = tmp_path / "S"
        with pytest.raises(Invalid):
            ws.verify(alias)
    else:
        link.symlink_to(root, target_is_directory=True)
    try:
        with pytest.raises(Invalid):
            ws.verify(link)
    finally:
        if sys.platform == "win32":
            link.rmdir()
        else:
            link.unlink()
    with pytest.raises(Invalid):
        ws.verify(root / "../s")
    with pytest.raises(Invalid):
        ws.initialize_synthetic(tmp_path / "../out")
    (tmp_path / "alias").hardlink_to(root / "workspace.json")
    with pytest.raises(Invalid):
        ws.verify(root)


@pytest.mark.parametrize("attr,substitute", [
    ("implementation_id", "0" * 64), ("package_version", "0.0"), ("runtime", {"python": "3.11.9", "numpy": "0"}),
])
def test_environment_before_reservation(tmp_path, closed, monkeypatch, attr, substitute):
    root = begin(tmp_path / "s")
    before = snapshot(root)
    monkeypatch.setattr(ws, attr, lambda: substitute)
    with pytest.raises(Invalid, match="DESIGN_RUNTIME_MISMATCH"):
        ws.run_design(root, "feasibility", case="iid")
    assert before == snapshot(root)
    assert ws.verify(closed["iid"]).protocol_id
    with pytest.raises(Invalid, match="REPLAY_UNAVAILABLE"):
        ws.verify(closed["iid"], recompute=True)


def test_rehashed_result_and_external_anchor(tmp_path, closed):
    root = shutil.copytree(closed["iid"], tmp_path / "s")
    result = root / "runs/feasibility/result.json"
    final = root / "dispositions/final/disposition.json"
    five, six = (root / f"evidence/000{i}.json" for i in (5, 6))
    trusted = digest(six.read_bytes())
    result.write_bytes(result.read_bytes().replace(b"283.4897", b"283.4898", 1))
    with pytest.raises(Invalid):
        ws.verify(root)
    value = digest(result.read_bytes())
    record = json.loads(five.read_bytes())
    record["outputs"]["runs/feasibility/result.json"] = value

    def commit(path, obj):
        del obj["receiptSha256"]
        path.write_bytes(canonical(dict(obj, receiptSha256=identity(obj))))

    commit(five, record)
    final.write_bytes(canonical(dict(json.loads(final.read_bytes()), resultSha256=value)))
    last = json.loads(six.read_bytes())
    last["reads"]["resultSha256"] = value
    last["previousSha256"] = digest(five.read_bytes())
    last["outputs"]["dispositions/final/disposition.json"] = digest(final.read_bytes())
    commit(six, last)
    before = snapshot(root)
    assert identity(ws.verify(root).receipts[-1]) != trusted
    with pytest.raises(Invalid, match="RECOMPUTE_MISMATCH"):
        ws.verify(root, recompute=True)
    assert snapshot(root) == before


@pytest.mark.parametrize("point", ["reservation", "payload", "before", "after", "complete"])
def test_interruption(tmp_path, monkeypatch, point):
    root = begin(tmp_path / "s")
    publish, calculate, operation = ws.publish_exclusive, ws._calculate, ws._publish

    def crash():
        raise OSError("controlled interruption")

    def publish_until(stage, target):
        if point == "before" and target.name == "0005.json":
            crash()
        publish(stage, target)
        if (point == "payload" and target.name == "feasibility") or (point == "after" and target.name == "0005.json"):
            crash()

    def stop_after_commit(*args, **kwargs):
        operation(*args, **kwargs)
        crash()

    def stop_after_reservation(state, sample):
        assert (root / "evidence/0005.pending/reservation.json").is_file()
        if point == "reservation":
            crash()
        return calculate(state, sample)

    with monkeypatch.context() as m:
        m.setattr(ws, "_calculate", stop_after_reservation)
        m.setattr(ws, "publish_exclusive", publish_until)
        if point == "complete":
            m.setattr(ws, "_publish", stop_after_commit)
        with pytest.raises(OSError, match="controlled interruption"):
            ws.run_design(root, "feasibility", case="iid")
    before = snapshot(root)
    with pytest.raises(Invalid):
        ws.run_design(root, "feasibility", case="iid")
    if point == "complete":
        assert ws.verify(root, recompute=True).results["feasibility"]["status"] == "FEASIBLE"
        assert snapshot(root) == before
        ws.record_disposition(root, "CLOSE_SYNTHETIC")
    else:
        assert (root / "evidence/0005.pending").is_dir()
        assert (root / "evidence/0005.json").is_file() == (point == "after")
        if point == "reservation":
            assert (root / "evidence/0005.pending/failure.json").is_file()
        for strict in (False, True):
            with pytest.raises(Invalid):
                ws.verify(root, recompute=strict)
        assert snapshot(root) == before


def _die_before_unlock(root):
    publish = ws._publish

    def stop(*args, **kwargs):
        publish(*args, **kwargs)
        os._exit(38)

    ws._publish = stop
    ws.run_design(root, "feasibility", case="constant")


@pytest.mark.parametrize("strict", [False, True])
def test_read_overlaps_commit_with_orphaned_lock(tmp_path, monkeypatch, strict):
    root = begin(tmp_path / "s", "constant")
    folder = ws._folder
    snapshots = []

    def interleave(path, expected):
        folder(path, expected)
        if path == root and not snapshots:
            child = multiprocessing.get_context("spawn").Process(target=_die_before_unlock, args=(root,))
            child.start()
            try:
                child.join(30)
                assert child.exitcode == 38
            finally:
                if child.is_alive():
                    child.kill()
                    child.join(10)
                child.close()
            assert (root / ".writer").is_dir() and (root / "evidence/0005.json").is_file()
            snapshots.append(snapshot(root))

    with monkeypatch.context() as m:
        m.setattr(ws, "_folder", interleave)
        with pytest.raises(Invalid, match="EVIDENCE_MEMBERS"):
            ws.verify(root, recompute=strict)
    with pytest.raises(Invalid):
        ws.verify(root, recompute=strict)
    assert snapshots == [snapshot(root)]


def _terminate_after_reservation(root):
    def terminate(*args):
        os._exit(17)

    ws._calculate = terminate
    ws.run_design(root, "feasibility", case="constant")


def test_process_death_retains_writer_and_slot(tmp_path):
    root = begin(tmp_path / "s", "constant")
    child = multiprocessing.get_context("spawn").Process(target=_terminate_after_reservation, args=(root,))
    child.start()
    try:
        child.join(30)
        assert child.exitcode == 17
    finally:
        if child.is_alive():
            child.kill()
            child.join(10)
        child.close()
    assert (root / ".writer").is_dir() and (root / "evidence/0005.pending/reservation.json").is_file()
    before = snapshot(root)
    with pytest.raises(Invalid, match="WORKSPACE_BUSY"):
        ws.run_design(root, "feasibility", case="constant")
    with pytest.raises(Invalid):
        ws.verify(root, recompute=True)
    assert snapshot(root) == before


def test_residual_lock_missing_number_and_generator(tmp_path, closed):
    root = begin(tmp_path / "s")
    (root / ".writer").mkdir()
    before = snapshot(root)
    with pytest.raises(Invalid, match="WORKSPACE_BUSY"):
        ws.run_design(root, "feasibility", case="iid")
    with pytest.raises(Invalid):
        ws.verify(root)
    assert snapshot(root) == before
    broken = shutil.copytree(closed["constant"], tmp_path / "broken")
    (broken / "evidence/0003.json").unlink()
    with pytest.raises(Invalid):
        ws.verify(broken)
    p = ws.verify(closed["iid"]).draft
    sample = samples.generate(p)
    for fields in (dict(upstreamEvidenceSha256="f" * 64), dict(corpusId="b" * 64), dict(slices={"SYN_A": {}}),
                   dict(generator="external"), dict(generatorVersion="2"), dict(parentProtocolSha256=None),
                   dict(extraUpstream="b" * 64), dict(rows=665), dict(calendarSha256="e" * 64)):
        source = canonical({**json.loads(sample["source.json"]), **fields})
        with pytest.raises(Invalid):
            samples.parse(p, {}, {**sample, "source.json": source})


def _race(root, observe, pipe):
    # 只暂停就绪边界。放行后由子进程调用真实内核和文件系统。
    def ready():
        pipe.send("ready")
        assert pipe.poll(30) and pipe.recv() == "go"

    if observe:
        old = ws._calculate

        def calculate(*args):
            assert (root / "evidence/0005.pending/reservation.json").exists()
            ready()
            return old(*args)

        ws._calculate = calculate
        argv = ["design", "feasibility", "--example", "iid"]
    else:
        rename = evidence.rename_exclusive

        def pause(stage, target):
            assert target == root and (stage / "evidence/0001.json").is_file()
            ready()
            rename(stage, target)

        evidence.rename_exclusive = pause
        argv = ["workspace", "init-synthetic"]
    output = io.StringIO()
    with pipe, redirect_stdout(output), redirect_stderr(io.StringIO()):
        code = main(["workbench", *argv, "--workspace", str(root)])
        pipe.send((code, json.loads(output.getvalue())))


@contextmanager
def paused(root, observe=False):
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    process = ctx.Process(target=_race, args=(root, observe, child))
    with parent, child:
        process.start()
        child.close()
        try:
            assert parent.poll(30) and parent.recv() == "ready"
            yield parent
            process.join(20)
            assert process.exitcode == 0
        finally:
            if process.is_alive():
                process.kill()
                process.join(10)
            process.close()


@pytest.mark.parametrize("populated", [False, True])
def test_occupied_directory_at_publish(tmp_path, populated):
    root = tmp_path / "s"
    with paused(root) as pipe:
        root.mkdir()
        if populated:
            (root / "workspace.json").write_bytes(b"other")
        prior, content = root.stat(), snapshot(root)
        pipe.send("go")
        assert pipe.poll(20)
        code, answer = pipe.recv()
    assert code == 1 and answer["reasonCodes"] == ["OUTPUT_EXISTS"] and not answer["outputs"]
    assert os.path.samestat(prior, root.stat()) and snapshot(root) == content
    assert list(tmp_path.iterdir()) == [root]
    print("occupied", prior.st_ino, root.stat().st_ino, content, answer["reasonCodes"])


def test_process_winners(tmp_path):
    root = tmp_path / "s"
    with paused(root) as a, paused(root) as b:
        a.send("go")
        b.send("go")
        assert a.poll(20) and b.poll(20)
        (ok, winner), (failed, loser) = sorted([a.recv(), b.recv()], key=lambda r: r[0])
    assert (ok, failed) == (0, 1) and loser["reasonCodes"] == ["OUTPUT_EXISTS"]
    assert winner["hashes"]["workspaceId"] == ws.verify(root).meta["workspaceId"]
    ws.prepare(root, "iid")
    ws.freeze(root)
    ws.run_design(root, "requirements")
    with paused(root, True) as p:
        before = snapshot(root)
        with pytest.raises(Invalid, match="WORKSPACE_BUSY"):
            ws.run_design(root, "feasibility", case="iid")
        assert snapshot(root) == before
        p.send("go")
        assert p.poll(30)
        code, response = p.recv()
    state = ws.verify(root, recompute=True)
    assert code == 0 and len(state.receipts) == 5
    assert response["hashes"]["resultSha256"] == identity(state.results["feasibility"])
    assert state.receipts[-1]["reads"]["attempt"] == 1
    print("unique", winner["hashes"]["workspaceId"], response["hashes"]["resultSha256"], "WORKSPACE_BUSY")


@pytest.mark.parametrize("target", ["payload", "receipt"])
def test_exclusive_intermediate_publish(tmp_path, monkeypatch, target):
    root = begin(tmp_path / "s")
    other = root / ("runs/feasibility" if target == "payload" else "evidence/0005.json")
    rename = evidence.rename_exclusive
    identities = []

    def race(stage, output):
        if output == other:
            if target == "payload":
                other.mkdir()
            else:
                other.write_bytes(b"other")
            identities.append(other.stat())
        rename(stage, output)

    monkeypatch.setattr(evidence, "rename_exclusive", race)
    with pytest.raises(Invalid, match="OUTPUT_EXISTS"):
        ws.run_design(root, "feasibility", case="iid")
    assert os.path.samestat(identities[0], other.stat())
    assert (not list(other.iterdir())) if other.is_dir() else other.read_bytes() == b"other"
    with pytest.raises(Invalid):
        ws.verify(root)


@pytest.mark.parametrize("fault", [errno.EACCES, errno.ENOSPC, errno.EIO, errno.EEXIST])
def test_sync_error(tmp_path, monkeypatch, capsys, fault):
    def fail(fd):
        raise OSError(fault, "controlled")

    monkeypatch.setattr(os, "fsync", fail)
    assert main(["workbench", "workspace", "init-synthetic", "--workspace", str(tmp_path / "s")]) == 1
    assert json.loads(capsys.readouterr().out)["reasonCodes"] == ["IO_ERROR"]
    assert not list(tmp_path.iterdir())
