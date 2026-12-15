"""冻结协议与真实探索前缀的隔离。外部历史证据只用于读取与校验。"""

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from nq_research.workbench import corpus, protocol, workspace
from nq_research.workbench.evidence import Invalid, canonical, digest, document, identity, writer

ROOT = Path(__file__).resolve().parents[3] / "artifacts"
ARCHIVE = ROOT / "nq-v108-next-research"
HISTORY = ROOT / "nq-v108-risk-budget-01"
EXPOSURES = [p / "exposure-register.json" for p in (ARCHIVE, HISTORY)]


@pytest.fixture(scope="module")
def registration(tmp_path_factory):
    if not ARCHIVE.exists():
        pytest.skip("本机无外部三年语料")
    target = tmp_path_factory.mktemp("registry") / "one"
    corpus.register(ARCHIVE / "data-manifest.json", corpus.ORIGINAL_SHA, target)
    return target / "registration.json"


def complete(draft):
    draft.update(
        hypothesis="只验证日历和原字节",
        primaryEndpoint="预留日频配对单位，禁止研究计算",
        costAssumptions=dict(feeBps="10", slippageBps="10"),
        design=dict(
            minimumEffect="1",
            alternative="4",
            sigmaFloor="20",
            assumedSigma="20",
            assumedDesignEffect="1",
            alpha="0.05",
            power="0.9",
        ),
        budget=dict(familyId="calendar", comparisons=2, maxAttempts=1),
        seed=20261209,
        stopCondition="读回即止",
        warmupDays=31,
        exploration=["2023-12-02", "2024-12-02"],
    )
    return draft


@pytest.fixture
def prepared(tmp_path_factory, registration):
    # 完整 SHA-256 用作目录名，缩短 Windows 沙箱中的临时根。
    root = tmp_path_factory.mktemp("w") / "space"
    workspace.initialize(root, registration, EXPOSURES)
    workspace.prepare(root)
    with pytest.raises(Invalid, match="DESCRIPTION_REQUIRED"):
        workspace.freeze(root)
    draft = root / "draft.json"
    draft.write_bytes(canonical(complete(document(draft))))
    return root


def test_prior_required_and_determinism(prepared, registration):
    tmp_path = prepared.parent
    state = workspace.verify(prepared)
    for file, original in zip(("archive.json", "extension.json"), EXPOSURES, strict=True):
        assert (prepared / "exposure" / file).read_bytes() == original.read_bytes()
    chain = document(prepared / "exposure/register.json")
    # 固定归档中的全窗质量检查和未知历史暴露必须同时保留，不能误记为收益研究。
    assert identity(chain) == "84ef9c064d38780143420a2165d580eb117c8a6a19b08ce5c2c620dcaa52649d"
    full_window = [item["labelKinds"] for item in chain["entries"]
                   if item["utcHalfOpen"] == ["2023-12-02", "2026-12-02"]]
    assert full_window == [["RAW_QC"], ["UNKNOWN_PRIOR_EXPOSURE"]]
    assert chain["independence"] == "UNKNOWN_PRIOR_EXPOSURE"
    assert {k for e in chain["entries"] for k in e["labelKinds"]} >= {
        "RAW_QC",
        "FEATURE",
        "EVENT",
        "RETURN",
        "UTILITY",
        "CENTERED_STATISTIC",
        "SYNTHETIC",
        "UNKNOWN_PRIOR_EXPOSURE",
    }
    with pytest.raises(Invalid, match="TWO_EXPOSURES_REQUIRED"):
        workspace.initialize(tmp_path / "bad", registration, EXPOSURES[:1])
    bad = document(EXPOSURES[1])
    bad["priorSha256"] = "0" * 64
    with pytest.raises(Invalid, match="EXPOSURE_PRIOR"):
        workspace.exposure_chain(EXPOSURES[0].read_bytes(), canonical(bad))
    with pytest.raises(Invalid, match="EXPOSURE_IDENTITY"):
        workspace.exposure_chain(EXPOSURES[0].read_bytes(), EXPOSURES[1].read_bytes() + b" ")
    pid = workspace.freeze(prepared)["protocolId"]
    parent = prepared / "frozen" / pid / "protocol.json"
    assert pid == digest(parent.read_bytes())
    with pytest.raises(Invalid, match="ALREADY_FROZEN"):
        workspace.freeze(prepared)
    for name, prior in [("same", None), ("child", parent)]:
        root = tmp_path / name
        result = workspace.initialize(root, registration, EXPOSURES, prior)
        assert result["workspaceId"] != state.meta["workspaceId"]
        assert result["exposureRegisterSha256"] == identity(chain)
        workspace.prepare(root)
        draft = complete(document(root / "draft.json"))
        assert draft["parentProtocolSha256"] == (pid if prior else None)
        (root / "draft.json").write_bytes(json.dumps(draft, indent=2).encode())
        new_id = workspace.freeze(root)["protocolId"]
        assert (new_id == pid) == (prior is None)
        assert workspace.verify(root).protocol_id == new_id
    parent.write_bytes(parent.read_bytes() + b"\n")
    with pytest.raises(Invalid, match="FROZEN_MISMATCH"):
        workspace.verify(prepared)


def test_interruption_and_concurrency(prepared, monkeypatch):
    initial = (prepared / "evidence/0002.json").read_bytes()
    with writer(prepared), pytest.raises(Invalid, match="WORKSPACE_BUSY"):
        workspace.freeze(prepared)

    def fail(*args):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(workspace, "put", fail)
        with pytest.raises(OSError):
            workspace.freeze(prepared)
    assert (prepared / "evidence/0003.pending").is_dir()
    with pytest.raises(Invalid, match="INCOMPLETE_OPERATION"):
        workspace.freeze(prepared)
    assert (prepared / "evidence/0002.json").read_bytes() == initial
    assert not list((prepared / "frozen").iterdir())


def test_racing_freeze(prepared):
    barrier = Barrier(2)

    def freeze():
        barrier.wait(timeout=10)
        try:
            workspace.freeze(prepared)
            return "ok"
        except Invalid as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: freeze(), range(2)))
    assert outcomes.count("ok") == 1 and set(outcomes) <= {"ok", "ALREADY_FROZEN", "WORKSPACE_BUSY"}
    assert len(workspace.verify(prepared).receipts) == 3


def test_closure(prepared):
    workspace.freeze(prepared)
    extra = prepared / "inputs/unexpected"
    extra.touch()
    with pytest.raises(Invalid):
        workspace.verify(prepared)
    extra.unlink()
    path = prepared / "evidence/0002.json"
    raw = path.read_bytes()
    path.unlink()
    with pytest.raises(Invalid, match="INCOMPLETE_OPERATION"):
        workspace.verify(prepared)
    path.write_bytes((prepared / "evidence/0001.json").read_bytes())
    with pytest.raises(Invalid, match="RECEIPT_MISMATCH"):
        workspace.verify(prepared)
    path.write_bytes(raw)
    reg = Path(document(prepared / "workspace.json")["registrationFile"])
    copy = prepared.parent / "copy"
    shutil.copytree(reg.parent, copy)
    (copy / "pages.json").write_bytes(b"{}")
    with pytest.raises(Invalid, match="IDENTITY_MISMATCH"):
        corpus.read_registration(copy / "registration.json")


def test_exploration_only(prepared, monkeypatch):
    reference = document(HISTORY / "window-isolation-report.json")
    old_protocol = json.loads((HISTORY / "research-protocol.json").read_bytes(), parse_float=str)
    assert (
        digest((HISTORY / "window-isolation-report.json").read_bytes())
        == old_protocol["bindings"]["window-isolation-report.json"]
    )
    original = Path.open
    seen = []

    def guard(path, *args, **kwargs):
        if path.is_relative_to(ARCHIVE):
            assert path.parent == ARCHIVE / "normalized" and kwargs["buffering"] == 0
            seen.append(path.stem)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guard)
    with pytest.raises(Invalid, match="^PROTOCOL_NOT_FROZEN$"):
        workspace.slice_corpus(prepared, "BTC-USDT")
    assert not seen and not any((prepared / "inputs").iterdir())
    draft = document(prepared / "draft.json")
    changed = {**draft, "exploration": ["2023-12-02", "2024-12-03"]}
    (prepared / "draft.json").write_bytes(canonical(changed))
    with pytest.raises(Invalid, match="SEALED_WINDOW"):
        workspace.freeze(prepared)
    (prepared / "draft.json").write_bytes(canonical(draft))
    workspace.freeze(prepared)
    assert not seen
    for symbol in corpus.SYMBOLS:
        info = reference["slices"][symbol]
        previous = HISTORY / info["file"]
        result = workspace.slice_corpus(prepared, symbol)
        assert result["csvSha256"] == info["sha256"] == digest(previous.read_bytes())
        assert result["rows"] == 8784 and result["eligibleDays"] == 333
        folder = prepared / "inputs" / symbol
        assert (folder / "bars.csv").read_bytes() == previous.read_bytes()
        plan = document(folder / "calendar.json")
        assert len(plan["excludedDates"]) == 33
        base = plan["warmupStartMs"]
        for old, day in zip(reference["calendar"], plan["calendar"], strict=True):
            assert day["date"] == old["day"] and day["status"] == old["status"]
            assert day["firstCloseIndex"] == old["firstCloseIndex"]
            for key, index in (("decisionMs", "decisionHour"), ("entryMs", "entryIndex"), ("labelEndMs", "exitIndex")):
                assert day[key] == base + old[index] * corpus.HOUR
        assert plan["lastLabelEndMs"] < base + 8784 * corpus.HOUR
        record = workspace.verify(prepared).receipts[-1]
        assert record["reads"]["offset"] + record["reads"]["length"] == previous.stat().st_size
        with pytest.raises(Invalid, match="SLICE_CONFLICT"):
            workspace.slice_corpus(prepared, symbol)
    assert seen == list(corpus.SYMBOLS)
    assert not any((prepared / "runs").iterdir())
    record["reads"]["length"] += 1
    (prepared / "evidence/0005.json").write_bytes(canonical(record))
    with pytest.raises(Invalid, match="RECEIPT_MISMATCH"):
        workspace.verify(prepared)


def test_sentinel_and_strict_label_end(tmp_path, monkeypatch):
    path = tmp_path / "sentinel.csv"
    day = b"exploration\n"
    sealed = corpus.HEADER + day
    path.write_bytes(sealed + b"SEALED_DO_NOT_READ")
    original = Path.open
    positions = []

    class Guard:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.stream.close()

        def read(self, n):
            assert 0 <= n <= len(sealed) - self.stream.tell()
            data = self.stream.read(n)
            positions.append(self.stream.tell())
            return data

        def tell(self):
            return self.stream.tell()

        def seek(self, pos):
            assert 0 <= pos < len(sealed)
            self.stream.seek(pos)

    monkeypatch.setattr(Path, "open", lambda *a, **kw: Guard(original(*a, **kw)))
    entry = dict(offset=len(corpus.HEADER), length=len(day), sha256=digest(day))
    assert workspace._read_days(path, [entry], source=True) == sealed
    assert positions == [len(corpus.HEADER), len(sealed)]
    with pytest.raises(Invalid, match="SEALED_WINDOW"):
        protocol.slice_plan({"exploration": ["2024-01-01", "2024-12-03"]}, "BTC-USDT", {})
    with pytest.raises(Invalid, match="LABEL_END_OUT_OF_RANGE"):
        protocol.check_endpoints([dict(status="PAIR", decisionMs=0, entryMs=1, labelEndMs=24)], 24)


def test_protocol_contract_without_external_data():
    draft = complete(protocol.template("a" * 64, "b" * 64, None))
    reg = dict(corpusId="a" * 64, utcHalfOpen=["2023-12-02T00:00:00Z", "2026-12-02T00:00:00Z"])
    protocol.validate(draft, reg, "b" * 64, None)
    for change in (
        dict(seed=True),
        dict(unknown="expression"),
        dict(hypothesis="python -c"),
        dict(evaluationStatus="OPEN"),
        dict(warmupDays=365),
        dict(parentProtocolSha256="f" * 64),
    ):
        with pytest.raises(Invalid):
            protocol.validate({**draft, **change}, reg, "b" * 64, None)
